// frontend/src/api/client.js

import axios from 'axios';
export { mil217fAPI } from './reliabilityStandards/mil217f';

// Create axios instance with default config
const api = axios.create({
    baseURL: '/api/v1',
    headers: {
        'Content-Type': 'application/json',
    },
});

// Request interceptor for logging
api.interceptors.request.use(
    (config) => {
        console.log(`[API] ${config.method.toUpperCase()} ${config.url}`);
        return config;
    },
    (error) => {
        return Promise.reject(error);
    }
);

// Response interceptor for error handling
api.interceptors.response.use(
    (response) => {
        return response;
    },
    (error) => {
        console.error('[API Error]', error.response?.data || error.message);
        return Promise.reject(error);
    }
);

// ============= System API =============

export const systemAPI = {
    getTierStatus: async () => {
        const response = await api.get('/system/tier-status');
        return response.data;
    },

    getComponentSubtypes: async () => {
        const response = await api.get('/system/component-subtypes');
        return response.data;
    },
};

// ============= Projects API =============

export const projectsAPI = {
    /**
     * Get all projects with optional filtering
     * @param {Object} params - Query parameters
     * @param {Array<string>} params.reliability_standards - Optional array of reliability standards to filter by
     * @returns {Promise<Array>} List of projects
     */
    getAll: async (params = {}) => {
        // Convert reliability_standards array to comma-separated string if provided
        const queryParams = {};
        if (params.reliability_standards && params.reliability_standards.length > 0) {
            queryParams.reliability_standard = params.reliability_standards.join(',');
        }

        const response = await api.get('/projects', { params: queryParams });
        return response.data;
    },

    getById: async (id) => {
        const response = await api.get(`/projects/${id}`);
        return response.data;
    },

    create: async (data) => {
        const response = await api.post('/projects', data);
        return response.data;
    },

    update: async (id, data) => {
        const response = await api.put(`/projects/${id}`, data);
        return response.data;
    },

    delete: async (id) => {
        const response = await api.delete(`/projects/${id}`);
        return response.data;
    },

    // Safety Goals
    getSafetyGoals: async (projectId) => {
        const response = await api.get(`/projects/${projectId}/safety-goals`);
        return response.data;
    },

    createSafetyGoal: async (projectId, data) => {
        const response = await api.post(`/projects/${projectId}/safety-goals`, data);
        return response.data;
    },

    // NEW: Update safety goal
    updateSafetyGoal: async (projectId, goalId, data) => {
        const response = await api.put(`/projects/${projectId}/safety-goals/${goalId}`, data);
        return response.data;
    },

    // NEW: Delete safety goal
    deleteSafetyGoal: async (projectId, goalId) => {
        const response = await api.delete(`/projects/${projectId}/safety-goals/${goalId}`);
        return response.data;
    },

    // Safety Mechanisms
    getSafetyMechanisms: async (projectId) => {
        const response = await api.get(`/projects/${projectId}/safety-mechanisms`);
        return response.data;
    },

    createSafetyMechanism: async (projectId, data) => {
        const response = await api.post(`/projects/${projectId}/safety-mechanisms`, data);
        return response.data;
    },

    // NEW: Update safety mechanism
    updateSafetyMechanism: async (projectId, mechanismId, data) => {
        const response = await api.put(`/projects/${projectId}/safety-mechanisms/${mechanismId}`, data);
        return response.data;
    },

    // NEW: Delete safety mechanism
    deleteSafetyMechanism: async (projectId, mechanismId) => {
        const response = await api.delete(`/projects/${projectId}/safety-mechanisms/${mechanismId}`);
        return response.data;
    },

    // Components
    getComponents: async (projectId) => {
        const response = await api.get(`/projects/${projectId}/components`);
        return response.data;
    },

    updateComponent: async (projectId, componentId, data) => {
        const response = await api.put(`/projects/${projectId}/components/${componentId}`, data);
        return response.data;
    },

    bulkUpdateComponents: async (projectId, updates) => {
        const response = await api.put(`/projects/${projectId}/components/bulk`, { updates });
        return response.data;
    },

    // Netlist operations
    parseNetlist: async (projectId, file) => {
        const formData = new FormData();
        formData.append('file', file);

        const response = await api.post(`/projects/${projectId}/parse-netlist`, formData, {
            headers: {
                'Content-Type': 'multipart/form-data',
            },
        });
        return response.data;
    },

    saveComponents: async (projectId, requestBody) => {
        const response = await api.post(`/projects/${projectId}/components/bulk-create`, requestBody);
        return response.data;
    },

    // AI Configuration
    getAIConfig: async (projectId) => {
        const response = await api.get(`/projects/${projectId}/ai-config`);
        return response.data;
    },

    updateAIConfig: async (projectId, config) => {
        const response = await api.put(`/projects/${projectId}/ai-config`, config);
        return response.data;
    },
};

// ============= Processing API =============

export const processingAPI = {
    // Start processing
    startProcessing: async (projectId) => {
        const response = await api.post(`/projects/${projectId}/process`);
        return response.data;
    },

    // Get FMEDA results
    getFMEDARows: async (projectId) => {
        const response = await api.get(`/projects/${projectId}/fmeda-rows`);
        return response.data;
    },

    // Get summary
    getSummary: async (projectId) => {
        const response = await api.get(`/projects/${projectId}/fmeda-summary`);
        return response.data;
    },

    // Export results
    exportResults: async (projectId, format = 'excel') => {
        const response = await api.get(`/projects/${projectId}/export`, {
            params: { format },
            responseType: 'blob',
        });
        return response;
    },
};

// ============= Reliability Standards API =============

export const reliabilityStandardsAPI = {
    /**
     * Get list of available reliability standards
     * @returns {Promise<Array>} List of reliability standards
     */
    list: async () => {
        const response = await api.get('/reliability-standards');
        return response.data;
    }
};

// ============= WebSocket Helper =============

const getBackendHost = () => {
    // In development, explicitly use backend port
    if (import.meta.env.DEV) {
        return 'localhost:8000';
    }
    // In production, use the same host as frontend
    return window.location.host;
};

export const createWebSocket = (projectId) => {
    const host = getBackendHost();
    const wsUrl = `ws://${host}/api/v1/projects/${projectId}/ws/progress`;

    console.log('WebSocket URL:', wsUrl); // Debug log

    return new WebSocket(wsUrl);
};

export default api;