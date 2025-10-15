// frontend/src/api/reliabilityStandards/milHdbk.js

/**
 * API client for MIL-HDBK-217F reliability standard.
 * Namespaced under /reliability-standards/mil-hdbk-217f/
 */

import axios from 'axios';

// Create axios instance (reuse from main client or create new one)
const api = axios.create({
    baseURL: '/api/v1/reliability-standards/mil-hdbk-217f',
    headers: {
        'Content-Type': 'application/json',
    },
});

// Request interceptor for logging
api.interceptors.request.use(
    (config) => {
        console.log(`[MIL-HDBK API] ${config.method.toUpperCase()} ${config.url}`);
        return config;
    },
    (error) => {
        return Promise.reject(error);
    }
);

// Response interceptor for error handling
api.interceptors.response.use(
    (response) => response,
    (error) => {
        console.error('[MIL-HDBK API Error]', error.response?.data || error.message);
        return Promise.reject(error);
    }
);


// ============= Environmental Factors API =============

export const milHdbkEnvironmentalFactorsAPI = {
    /**
     * Get list of all MIL-HDBK-217F environmental factors
     * @returns {Promise<Array>} List of environmental factors
     */
    list: async () => {
        const response = await api.get('/environmental-factors');
        return response.data;
    },

    /**
     * Get a specific environmental factor by ID
     * @param {string} factorId - UUID of the environmental factor
     * @returns {Promise<Object>} Environmental factor details
     */
    getById: async (factorId) => {
        const response = await api.get(`/environmental-factors/${factorId}`);
        return response.data;
    }
};


// ============= Project Configuration API =============

export const milHdbkProjectConfigAPI = {
    /**
     * Get MIL-HDBK-217F configuration for a project
     * @param {string} projectId - UUID of the project
     * @returns {Promise<Object>} Project configuration with environmental factor
     */
    get: async (projectId) => {
        const response = await api.get(`/project-config/${projectId}`);
        return response.data;
    },

    /**
     * Create or update MIL-HDBK-217F configuration for a project
     * @param {string} projectId - UUID of the project
     * @param {string} environmentalFactorId - UUID of selected environmental factor
     * @returns {Promise<Object>} Updated project configuration
     */
    update: async (projectId, environmentalFactorId) => {
        const response = await api.put(`/project-config/${projectId}`, {
            environmental_factor_id: environmentalFactorId
        });
        return response.data;
    },

    /**
     * Delete MIL-HDBK-217F configuration for a project
     * @param {string} projectId - UUID of the project
     * @returns {Promise<void>}
     */
    delete: async (projectId) => {
        await api.delete(`/project-config/${projectId}`);
    }
};


// Export everything as a single object for convenience
export const milHdbkAPI = {
    environmentalFactors: milHdbkEnvironmentalFactorsAPI,
    projectConfig: milHdbkProjectConfigAPI
};

export default milHdbkAPI;