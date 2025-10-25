/**
 * MIL-HDBK-217F specific API calls
 */

import apiClient from './client';
import {
    MIL217FProjectConfig,
    MIL217FConfigResponse,
    MIL217FConfigureRequest,
    MIL217FConfigureResponse,
    MIL217FStyle,
    MIL217FStyleDetail,
    MIL217FEnvironment,
    ManualFitRequest,
    ToggleFitSourceRequest,
    FitToggleResponse,
    ComponentCalculationDetail,
} from '@/types';


import {
    BulkConfigureByTypeRequest,
    BulkConfigureResponse,
    ComponentTypeCounts,
} from '@/types';

/**
 * Get component type counts for a project
 */
export const getComponentTypeCounts = async (
    projectId: string
): Promise<ComponentTypeCounts> => {
    const response = await apiClient.get<ComponentTypeCounts>(
        `/mil217f/projects/${projectId}/component-type-counts`
    );
    return response.data;
};

/**
 * Bulk configure all components of a specific type
 */
export const bulkConfigureByType = async (
    projectId: string,
    data: BulkConfigureByTypeRequest
): Promise<BulkConfigureResponse> => {
    const response = await apiClient.post<BulkConfigureResponse>(
        `/mil217f/projects/${projectId}/components/bulk-configure-by-type`,
        data
    );
    return response.data;
};

/**
 * Get available styles for a component type
 */
export const getStyles = async (componentType?: string): Promise<{
    styles: MIL217FStyle[];
    count: number;
}> => {
    const params = componentType ? `?component_type=${componentType}` : '';
    const response = await apiClient.get<{ styles: MIL217FStyle[]; count: number }>(
        `/mil217f/styles${params}`
    );
    return response.data;
};

/**
 * Get style details including required inputs
 */
export const getStyleDetail = async (
    styleCode: string
): Promise<MIL217FStyleDetail> => {
    const response = await apiClient.get<MIL217FStyleDetail>(
        `/mil217f/styles/${styleCode}`
    );
    return response.data;
};

/**
 * Configure MIL-217F project settings
 */
export const configureMil217fProject = async (
    projectId: string,
    data: MIL217FProjectConfig
): Promise<MIL217FConfigResponse> => {
    const response = await apiClient.post<MIL217FConfigResponse>(
        `/mil217f/projects/${projectId}/config`,
        data
    );
    return response.data;
};

/**
 * Get MIL-217F project config
 */
export const getMil217fConfig = async (
    projectId: string
): Promise<MIL217FConfigResponse> => {
    const response = await apiClient.get<MIL217FConfigResponse>(
        `/mil217f/projects/${projectId}/config`
    );
    return response.data;
};

/**
 * Configure component with MIL-217F
 * Note: Flat request body (not wrapped in user_inputs)
 */
export const configureComponent = async (
    projectId: string,
    componentId: string,
    data: MIL217FConfigureRequest
): Promise<MIL217FConfigureResponse> => {
    const response = await apiClient.post<MIL217FConfigureResponse>(
        `/mil217f/projects/${projectId}/components/${componentId}/configure`,
        data
    );
    return response.data;
};

/**
 * Set manual FIT rate override
 */
export const setManualFit = async (
    projectId: string,
    componentId: string,
    data: ManualFitRequest
): Promise<FitToggleResponse> => {
    const response = await apiClient.post<FitToggleResponse>(
        `/mil217f/projects/${projectId}/components/${componentId}/manual-fit`,
        data
    );
    return response.data;
};

/**
 * Toggle FIT source (calculated vs manual)
 */
export const toggleFitSource = async (
    projectId: string,
    componentId: string,
    data: ToggleFitSourceRequest
): Promise<FitToggleResponse> => {
    const response = await apiClient.post<FitToggleResponse>(
        `/mil217f/projects/${projectId}/components/${componentId}/toggle-source`,
        data
    );
    return response.data;
};

/**
 * Get component calculation details
 */
export const getCalculationDetail = async (
    projectId: string,
    componentId: string
): Promise<ComponentCalculationDetail> => {
    const response = await apiClient.get<ComponentCalculationDetail>(
        `/mil217f/projects/${projectId}/components/${componentId}/calculation`
    );
    return response.data;
};

/**
 * Get available environments
 */
export const getEnvironments = async (): Promise<{
    environments: MIL217FEnvironment[];
    count: number;
}> => {
    const response = await apiClient.get<{
        environments: MIL217FEnvironment[];
        count: number;
    }>('/mil217f/environments');
    return response.data;
};

/**
 * Bulk apply manual FIT to all components of a specific type
 */
export const bulkSetManualFit = async (
    projectId: string,
    componentType: string,
    manualFit: number
): Promise<BulkConfigureResponse> => {
    const response = await apiClient.post<BulkConfigureResponse>(
        `/mil217f/projects/${projectId}/components/bulk-manual-fit`,
        {
            component_type: componentType,
            manual_fit: manualFit,
        }
    );
    return response.data;
};

/**
 * Update MIL-217F project config
 */
export const updateMil217fConfig = async (
    projectId: string,
    data: {
        environment?: string;
        default_quality?: string;
        ambient_temp?: number;
        recalculate_all?: boolean;
    }
): Promise<MIL217FConfigResponse> => {
    const { recalculate_all, ...bodyData } = data;

    const params = new URLSearchParams();
    if (recalculate_all !== undefined) {
        params.append('recalculate_all', recalculate_all.toString());
    }

    const response = await apiClient.patch<MIL217FConfigResponse>(
        `/mil217f/projects/${projectId}/config?${params.toString()}`,
        bodyData
    );
    return response.data;
};