/**
 * Safety goals and mechanisms API calls
 */

import apiClient from './client';
import {
    SafetyGoal,
    SafetyGoalCreate,
    SafetyMechanism,
    SafetyMechanismCreate,
} from '@/types';

/**
 * Get all safety goals for a project
 */
export const getSafetyGoals = async (projectId: string): Promise<SafetyGoal[]> => {
    const response = await apiClient.get<SafetyGoal[]>(
        `/projects/${projectId}/safety-goals`
    );
    return response.data;
};

/**
 * Create safety goal
 */
export const createSafetyGoal = async (
    projectId: string,
    data: SafetyGoalCreate
): Promise<SafetyGoal> => {
    const response = await apiClient.post<SafetyGoal>(
        `/projects/${projectId}/safety-goals`,
        data
    );
    return response.data;
};

/**
 * Delete safety goal
 */
export const deleteSafetyGoal = async (
    projectId: string,
    goalId: string
): Promise<void> => {
    await apiClient.delete(`/projects/${projectId}/safety-goals/${goalId}`);
};

/**
 * Get all safety mechanisms for a project
 */
export const getSafetyMechanisms = async (
    projectId: string
): Promise<SafetyMechanism[]> => {
    const response = await apiClient.get<SafetyMechanism[]>(
        `/projects/${projectId}/safety-mechanisms`
    );
    return response.data;
};

/**
 * Create safety mechanism
 */
export const createSafetyMechanism = async (
    projectId: string,
    data: SafetyMechanismCreate
): Promise<SafetyMechanism> => {
    const response = await apiClient.post<SafetyMechanism>(
        `/projects/${projectId}/safety-mechanisms`,
        data
    );
    return response.data;
};

/**
 * Delete safety mechanism
 */
export const deleteSafetyMechanism = async (
    projectId: string,
    mechanismId: string
): Promise<void> => {
    await apiClient.delete(
        `/projects/${projectId}/safety-mechanisms/${mechanismId}`
    );
};