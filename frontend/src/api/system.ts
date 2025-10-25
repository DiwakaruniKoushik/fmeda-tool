/**
 * System-wide API calls
 */

import apiClient from './client';
import { SystemComponentTypes, TierStatus } from '@/types';

/**
 * Get all component types
 */
export const getComponentTypes = async (): Promise<SystemComponentTypes> => {
    const response = await apiClient.get<SystemComponentTypes>(
        '/component-types'  // Changed from '/system/component-types'
    );
    return response.data;
};

/**
 * Get current tier status
 */
export const getTierStatus = async (): Promise<TierStatus> => {
    const response = await apiClient.get<TierStatus>('/tier-status');  // Changed from '/system/tier-status'
    return response.data;
};