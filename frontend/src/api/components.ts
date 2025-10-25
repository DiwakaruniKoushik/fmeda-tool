/**
 * Component-related API calls
 */

import apiClient from './client';
import {
    Component,
    ComponentBulkCreateRequest,
    ComponentBulkCreateResponse,
    ComponentUpdate,
    SubcircuitUpdateRequest,
    ValidationStatus,
    ParsedNetlistResponse,
} from '@/types';

/**
 * Parse netlist file
 */
export const parseNetlist = async (
    projectId: string,
    file: File
): Promise<ParsedNetlistResponse> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await apiClient.post<ParsedNetlistResponse>(
        `/projects/${projectId}/parse-netlist`,
        formData,
        {
            headers: {
                'Content-Type': 'multipart/form-data',
            },
        }
    );
    return response.data;
};

/**
 * Bulk create components
 * Note: NO subtype field in request! Backend applies defaults based on standard
 */
export const bulkCreateComponents = async (
    projectId: string,
    data: ComponentBulkCreateRequest
): Promise<ComponentBulkCreateResponse> => {
    const response = await apiClient.post<ComponentBulkCreateResponse>(
        `/projects/${projectId}/components/bulk-create`,
        data
    );
    return response.data;
};

/**
 * Get all components for a project
 * Optional filters: needs_attention, component_type
 */
export const getComponents = async (
    projectId: string,
    filters?: {
        needs_attention?: boolean;
        component_type?: string;
    }
): Promise<Component[]> => {
    const params = new URLSearchParams();
    if (filters?.needs_attention !== undefined) {
        params.append('needs_attention', filters.needs_attention.toString());
    }
    if (filters?.component_type) {
        params.append('component_type', filters.component_type);
    }

    const response = await apiClient.get<Component[]>(
        `/projects/${projectId}/components?${params.toString()}`
    );
    return response.data;
};

/**
 * Get single component
 */
export const getComponent = async (
    projectId: string,
    componentId: string
): Promise<Component> => {
    const response = await apiClient.get<Component>(
        `/projects/${projectId}/components/${componentId}`
    );
    return response.data;
};

/**
 * Update component
 */
export const updateComponent = async (
    projectId: string,
    componentId: string,
    data: ComponentUpdate
): Promise<Component> => {
    const response = await apiClient.put<Component>(
        `/projects/${projectId}/components/${componentId}`,
        data
    );
    return response.data;
};

/**
 * Update subcircuit descriptions (NEW workflow!)
 */
export const updateSubcircuits = async (
    projectId: string,
    data: SubcircuitUpdateRequest
): Promise<Record<string, string>> => {
    const response = await apiClient.post<Record<string, string>>(
        `/projects/${projectId}/subcircuits`,
        data
    );
    return response.data;
};

/**
 * Get validation status
 */
export const getValidationStatus = async (
    projectId: string
): Promise<ValidationStatus> => {
    const response = await apiClient.get<ValidationStatus>(
        `/projects/${projectId}/validation-status`
    );
    return response.data;
};

/**
 * Update description for all subcircuits with a specific model
 */
export const updateSubcircuitDescription = async (
    projectId: string,
    model: string,
    description: string
): Promise<{
    success: boolean;
    model: string;
    description: string;
    updated_count: number;
    component_ids: string[];
}> => {
    const response = await apiClient.patch(
        `/projects/${projectId}/subcircuits/${model}/description`,
        { description }
    );
    return response.data;
};

/**
 * Update FIT rate for all subcircuits with a specific model
 * 
 * This is the model-based bulk update for subcircuit FIT rates,
 * similar to how description updates work.
 */
export async function updateSubcircuitFitRate(
    projectId: string,
    model: string,
    fitRate: number
): Promise<{
    success: boolean;
    model: string;
    fit_rate: number;
    updated_count: number;
    failed_count: number;
    component_ids: string[];
}> {
    const response = await apiClient.patch(
        `/projects/${projectId}/subcircuits/${encodeURIComponent(model)}/fit-rate`,
        { fit_rate: fitRate }
    );
    return response.data;
}

/**
 * Update description for a single subcircuit component
 * 
 * This updates only the specified component, not all subcircuits with the same model.
 * Use this for individual component configuration.
 */
export async function updateComponentSubcircuitDescription(
    projectId: string,
    componentId: string,
    description: string
): Promise<{
    success: boolean;
    component_id: string;
    component_name: string;
    model: string;
    description: string;
}> {
    const response = await apiClient.patch(
        `/projects/${projectId}/components/${componentId}/subcircuit-description`,
        { description }
    );
    return response.data;
}