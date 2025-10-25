/**
 * Component Filters - Advanced filtering UI
 */

import { Stack, Group, TextInput, Select, MultiSelect, Badge, Button } from '@mantine/core';
import { IconSearch, IconFilter, IconX } from '@tabler/icons-react';
import { Component } from '@/types';
import { useMemo } from 'react';

interface ComponentFiltersProps {
    components: Component[];
    filters: any;
    onFiltersChange: (filters: any) => void;
}

const ComponentFilters = ({ components, filters, onFiltersChange }: ComponentFiltersProps) => {
    // Get unique component types
    const componentTypes = useMemo(() => {
        const types = new Set(components.map((c) => c.type));
        return Array.from(types).map((type) => ({
            value: type,
            label: type.charAt(0).toUpperCase() + type.slice(1),
        }));
    }, [components]);

    // Get unique subtypes
    const subtypes = useMemo(() => {
        const types = new Set(components.map((c) => c.subtype));
        return Array.from(types).map((subtype) => ({
            value: subtype,
            label: subtype,
        }));
    }, [components]);

    const hasActiveFilters =
        filters.searchText ||
        filters.componentType ||
        filters.needsAttention !== undefined ||
        filters.hasConfiguredFit !== undefined;

    const clearFilters = () => {
        onFiltersChange({});
    };

    return (
        <Stack gap="md">
            {/* Search and quick filters */}
            <Group gap="md" grow>
                <TextInput
                    placeholder="Search by component name..."
                    leftSection={<IconSearch size={16} />}
                    value={filters.searchText || ''}
                    onChange={(e) =>
                        onFiltersChange({ ...filters, searchText: e.currentTarget.value })
                    }
                    rightSection={
                        filters.searchText && (
                            <IconX
                                size={16}
                                style={{ cursor: 'pointer' }}
                                onClick={() => onFiltersChange({ ...filters, searchText: '' })}
                            />
                        )
                    }
                />

                <Select
                    placeholder="Filter by type"
                    data={componentTypes}
                    value={filters.componentType || null}
                    onChange={(value) => onFiltersChange({ ...filters, componentType: value })}
                    clearable
                />

                <Select
                    placeholder="Filter by status"
                    data={[
                        { value: 'needs_attention', label: 'Needs Attention' },
                        { value: 'configured', label: 'Configured' },
                        { value: 'unconfigured', label: 'Not Configured' },
                    ]}
                    value={
                        filters.needsAttention === true
                            ? 'needs_attention'
                            : filters.hasConfiguredFit === true
                                ? 'configured'
                                : filters.hasConfiguredFit === false
                                    ? 'unconfigured'
                                    : null
                    }
                    onChange={(value) => {
                        if (value === 'needs_attention') {
                            onFiltersChange({
                                ...filters,
                                needsAttention: true,
                                hasConfiguredFit: undefined,
                            });
                        } else if (value === 'configured') {
                            onFiltersChange({
                                ...filters,
                                needsAttention: undefined,
                                hasConfiguredFit: true,
                            });
                        } else if (value === 'unconfigured') {
                            onFiltersChange({
                                ...filters,
                                needsAttention: undefined,
                                hasConfiguredFit: false,
                            });
                        } else {
                            onFiltersChange({
                                ...filters,
                                needsAttention: undefined,
                                hasConfiguredFit: undefined,
                            });
                        }
                    }}
                    clearable
                />
            </Group>

            {/* Active filters indicator */}
            {hasActiveFilters && (
                <Group gap="xs">
                    <Badge leftSection={<IconFilter size={12} />} variant="light">
                        Filters Active
                    </Badge>
                    <Button size="xs" variant="subtle" onClick={clearFilters}>
                        Clear All
                    </Button>
                </Group>
            )}
        </Stack>
    );
};

export default ComponentFilters;