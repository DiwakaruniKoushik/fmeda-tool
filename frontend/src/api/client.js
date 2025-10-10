import axios from 'axios';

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
    // Project CRUD
    getAll: async () => {
        const response = await api.get('/projects');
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

    // Safety Mechanisms
    getSafetyMechanisms: async (projectId) => {
        const response = await api.get(`/projects/${projectId}/safety-mechanisms`);
        return response.data;
    },

    createSafetyMechanism: async (projectId, data) => {
        const response = await api.post(`/projects/${projectId}/safety-mechanisms`, data);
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

// ============= WebSocket Helper =============

export const createWebSocket = (projectId) => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    const wsUrl = `${protocol}//${host}/api/v1/projects/${projectId}/ws/progress`;

    return new WebSocket(wsUrl);
};

export default api;