/**
 * Custom hook for component management
 * Handles fetching, filtering, and updating components
 */

import { useState, useCallback, useMemo } from 'react';
import { notifications } from '@mantine/notifications';
import {
    Component,
    ComponentBulkCreateRequest,
    ValidationStatus,
    ApiError,
} from '@/types';
import * as componentsApi from '@/api/components';

interface ComponentFilters {
    searchText?: string;
    componentType?: string;
    needsAttention?: boolean;
    hasConfiguredFit?: boolean;
    minFit?: number;
    maxFit?: number;
}

export const useComponents = (projectId: string) => {
    const [components, setComponents] = useState<Component[]>([]);
    const [validationStatus, setValidationStatus] = useState<ValidationStatus | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<ApiError | null>(null);
    const [filters, setFilters] = useState<ComponentFilters>({});

    /**
     * Fetch all components for the project
     */
    const fetchComponents = useCallback(async () => {
        if (!projectId) return;

        setLoading(true);
        setError(null);
        try {
            const data = await componentsApi.getComponents(projectId);
            setComponents(data);
            return data;
        } catch (err) {
            const apiError = err as ApiError;
            setError(apiError);
            notifications.show({
                title: 'Error',
                message: apiError.detail || 'Failed to fetch components',
                color: 'red',
            });
            throw err;
        } finally {
            setLoading(false);
        }
    }, [projectId]);

    /**
     * Fetch validation status
     */
    const fetchValidationStatus = useCallback(async () => {
        if (!projectId) return;

        try {
            const data = await componentsApi.getValidationStatus(projectId);
            setValidationStatus(data);
            return data;
        } catch (err) {
            const apiError = err as ApiError;
            console.error('Failed to fetch validation status:', apiError);
            throw err;
        }
    }, [projectId]);

    /**
     * Bulk create components from parsed netlist
     */
    const bulkCreateComponents = useCallback(
        async (data: ComponentBulkCreateRequest) => {
            setLoading(true);
            setError(null);
            try {
                const result = await componentsApi.bulkCreateComponents(projectId, data);

                // Refresh components list
                await fetchComponents();

                notifications.show({
                    title: 'Success',
                    message: `Created ${result.created_count} component(s)`,
                    color: 'green',
                });

                // Show errors if any
                if (result.errors.length > 0) {
                    notifications.show({
                        title: 'Warning',
                        message: `${result.errors.length} component(s) had errors`,
                        color: 'yellow',
                    });
                }

                return result;
            } catch (err) {
                const apiError = err as ApiError;
                setError(apiError);
                notifications.show({
                    title: 'Error',
                    message: apiError.detail || 'Failed to create components',
                    color: 'red',
                });
                throw err;
            } finally {
                setLoading(false);
            }
        },
        [projectId, fetchComponents]
    );

    /**
     * Update component
     */
    const updateComponent = useCallback(
        async (componentId: string, data: { name?: string; description?: string }) => {
            setLoading(true);
            setError(null);
            try {
                const updated = await componentsApi.updateComponent(
                    projectId,
                    componentId,
                    data
                );

                setComponents((prev) =>
                    prev.map((c) => (c.id === componentId ? updated : c))
                );

                notifications.show({
                    title: 'Success',
                    message: 'Component updated successfully',
                    color: 'green',
                });

                return updated;
            } catch (err) {
                const apiError = err as ApiError;
                setError(apiError);
                notifications.show({
                    title: 'Error',
                    message: apiError.detail || 'Failed to update component',
                    color: 'red',
                });
                throw err;
            } finally {
                setLoading(false);
            }
        },
        [projectId]
    );

    /**
     * Client-side filtered components based on current filters
     */
    const filteredComponents = useMemo(() => {
        let filtered = [...components];

        // Search by name
        if (filters.searchText) {
            const search = filters.searchText.toLowerCase();
            filtered = filtered.filter((c) =>
                c.name.toLowerCase().includes(search)
            );
        }

        // Filter by type
        if (filters.componentType) {
            filtered = filtered.filter((c) => c.type === filters.componentType);
        }

        // Filter by needs attention
        if (filters.needsAttention !== undefined) {
            filtered = filtered.filter((c) => c.needs_attention === filters.needsAttention);
        }

        // Filter by configured FIT
        if (filters.hasConfiguredFit !== undefined) {
            filtered = filtered.filter((c) =>
                filters.hasConfiguredFit ? c.fit_rate !== null : c.fit_rate === null
            );
        }

        // Filter by FIT range
        if (filters.minFit !== undefined || filters.maxFit !== undefined) {
            filtered = filtered.filter((c) => {
                if (c.fit_rate === null) return false;
                if (filters.minFit !== undefined && c.fit_rate < filters.minFit) return false;
                if (filters.maxFit !== undefined && c.fit_rate > filters.maxFit) return false;
                return true;
            });
        }

        return filtered;
    }, [components, filters]);

    /**
     * Get components by type
     */
    const getComponentsByType = useCallback(
        (type: string) => {
            return components.filter((c) => c.type === type);
        },
        [components]
    );

    /**
     * Get components needing attention
     */
    const getComponentsNeedingAttention = useCallback(() => {
        return components.filter((c) => c.needs_attention);
    }, [components]);

    /**
     * Get configured components (have FIT rate)
     */
    const getConfiguredComponents = useCallback(() => {
        return components.filter((c) => c.fit_rate !== null);
    }, [components]);

    /**
     * Statistics
     */
    const stats = useMemo(
        () => ({
            total: components.length,
            configured: components.filter((c) => c.fit_rate !== null).length,
            needingAttention: components.filter((c) => c.needs_attention).length,
            subcircuits: components.filter((c) => c.is_subcircuit).length,
            unknown: components.filter((c) => c.is_unknown).length,
            totalFit: components.reduce((sum, c) => sum + (c.fit_rate || 0), 0), // NEW: Sum of all FIT rates
        }),
        [components]
    );

    return {
        components,
        filteredComponents,
        validationStatus,
        loading,
        error,
        filters,
        stats,
        setFilters,
        fetchComponents,
        fetchValidationStatus,
        bulkCreateComponents,
        updateComponent,
        getComponentsByType,
        getComponentsNeedingAttention,
        getConfiguredComponents,
    };
};