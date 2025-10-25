/**
 * Project-related API calls
 */

import apiClient from './client';
import {
    Project,
    ProjectCreate,
    ProjectUpdate,
    SwitchStandardRequest,
    SwitchStandardResponse,
} from '@/types';

/**
 * Get all projects
 */
export const getAllProjects = async (): Promise<Project[]> => {
    const response = await apiClient.get<Project[]>('/projects');
    return response.data;
};

/**
 * Get project by ID
 */
export const getProject = async (projectId: string): Promise<Project> => {
    const response = await apiClient.get<Project>(`/projects/${projectId}`);
    return response.data;
};

/**
 * Create new project
 * Note: reliability_standard is now OPTIONAL in the new API!
 */
export const createProject = async (data: ProjectCreate): Promise<Project> => {
    const response = await apiClient.post<Project>('/projects', data);
    return response.data;
};

/**
 * Update project
 */
export const updateProject = async (
    projectId: string,
    data: ProjectUpdate
): Promise<Project> => {
    const response = await apiClient.put<Project>(`/projects/${projectId}`, data);
    return response.data;
};

/**
 * Delete project
 */
export const deleteProject = async (projectId: string): Promise<void> => {
    await apiClient.delete(`/projects/${projectId}`);
};

/**
 * Switch reliability standard (NEW in backend v2!)
 * This is the hot-swap feature
 */
export const switchReliabilityStandard = async (
    projectId: string,
    data: SwitchStandardRequest
): Promise<SwitchStandardResponse> => {
    const response = await apiClient.patch<SwitchStandardResponse>(
        `/projects/${projectId}/reliability-standard`,
        data
    );
    return response.data;
};

/**
 * Check if a project name is available (case-insensitive)
 */
export const checkProjectNameAvailability = async (
    name: string
): Promise<{ available: boolean; message?: string }> => {
    const response = await apiClient.get<{ available: boolean; message?: string }>(
        '/projects/check-name',
        { params: { name } }
    );
    return response.data;
};