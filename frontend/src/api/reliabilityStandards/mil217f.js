// frontend/src/api/reliabilityStandards/mil217f.js

/**
 * API client for MIL-HDBK-217F reliability standard calculations.
 * 
 * Provides methods for:
 * - Component definitions (subtypes, quality options)
 * - Project configuration (ambient temp, environment)
 * - Family configuration (batch operations)
 * - Component parameters (operating power, voltage, temps)
 * - FIT calculations (single and batch)
 * - Manual FIT overrides
 * - Utilities (pi factors, parameter tracing)
 * 
 * All endpoints are namespaced under:
 * /api/v1/reliability-standards/mil-hdbk-217f/
 */

import axios from 'axios';

// Create axios instance
const api = axios.create({
    baseURL: '/api/v1/reliability-standards/mil-hdbk-217f',
    headers: {
        'Content-Type': 'application/json',
    },
});

// Request interceptor for logging
api.interceptors.request.use(
    (config) => {
        console.log(`[MIL-217F API] ${config.method.toUpperCase()} ${config.url}`);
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
        console.error('[MIL-217F API Error]', error.response?.data || error.message);
        return Promise.reject(error);
    }
);


// ============= Component Definitions API =============

export const mil217fComponentDefinitionsAPI = {
    /**
     * Get all subtype definitions for a component type
     * @param {string} componentType - 'resistor', 'capacitor', 'transistor', 'inductor'
     * @returns {Promise<Object>} Component definitions with subtypes array
     */
    list: async (componentType) => {
        const response = await api.get('/component-definitions', {
            params: { component_type: componentType }
        });
        return response.data;
    },

    /**
     * Get a specific component definition by ID
     * @param {string} definitionId - UUID of the definition
     * @returns {Promise<Object>} Component definition details
     */
    getById: async (definitionId) => {
        const response = await api.get(`/component-definitions/${definitionId}`);
        return response.data;
    }
};


// ============= Project Configuration API =============

export const mil217fProjectConfigAPI = {
    /**
     * Get MIL-217F configuration for a project
     * @param {string} projectId - UUID of the project
     * @returns {Promise<Object>} Project configuration (ambient_temp, environment)
     */
    get: async (projectId) => {
        const response = await api.get(`/projects/${projectId}/config`);
        return response.data;
    },

    /**
     * Update MIL-217F project configuration
     * @param {string} projectId - UUID of the project
     * @param {Object} config - Configuration to update
     * @param {boolean} config.mil217f_enabled - Enable/disable MIL-217F
     * @param {number} config.mil217f_ambient_temp - Ambient temperature in °C
     * @param {string} config.mil217f_environment - Environment code (GB, GF, etc.)
     * @returns {Promise<Object>} Updated configuration
     */
    update: async (projectId, config) => {
        const response = await api.patch(`/projects/${projectId}/config`, config);
        return response.data;
    }
};


// ============= Family Configuration API =============

export const mil217fFamilyAPI = {
    /**
     * Auto-create families for a project
     * @param {string} projectId - UUID of the project
     * @returns {Promise<Object>} List of created families
     */
    autoCreate: async (projectId) => {
        const response = await api.post(`/projects/${projectId}/families/auto-create`);
        return response.data;
    },

    /**
     * Get all families for a project
     * @param {string} projectId - UUID of the project
     * @returns {Promise<Object>} List of families
     */
    listForProject: async (projectId) => {
        const response = await api.get(`/projects/${projectId}/families`);
        return response.data;
    },

    /**
     * Get configuration for a component family
     * @param {string} familyId - UUID of the family
     * @returns {Promise<Object>} Family configuration
     */
    get: async (familyId) => {
        const response = await api.get(`/families/${familyId}/config`);
        return response.data;
    },

    /**
     * Update family configuration
     * @param {string} familyId - UUID of the family
     * @param {Object} config - Configuration to update
     * @param {string} config.mil217f_subtype_id - Subtype definition ID
     * @param {string} config.mil217f_quality - Quality level (S, R, P, M, Lower)
     * @param {number} config.mil217f_rated_power - Rated power in Watts
     * @param {number} config.mil217f_rated_voltage - Rated voltage in Volts
     * @returns {Promise<Object>} Updated configuration
     */
    update: async (familyId, config) => {
        const response = await api.patch(`/families/${familyId}/config`, config);
        return response.data;
    },

    /**
     * Calculate FIT for all components in a family
     * @param {string} familyId - UUID of the family
     * @param {boolean} skipManualOverrides - Skip components with manual FIT set
     * @returns {Promise<Object>} Batch calculation results
     */
    calculateBatch: async (familyId, skipManualOverrides = true) => {
        const response = await api.post(`/families/${familyId}/calculate`, {
            skip_manual_overrides: skipManualOverrides
        });
        return response.data;
    }
};


// ============= Component Parameters API =============

export const mil217fComponentAPI = {
    /**
     * Update component parameters (operating power, voltage, temps)
     * @param {string} componentId - UUID of the component
     * @param {Object} params - Parameters to update
     * @param {number} params.operating_power - Operating power in Watts
     * @param {number} params.operating_voltage - Operating voltage in Volts
     * @param {number} params.junction_temp - Junction temperature in °C (transistors)
     * @param {number} params.hotspot_temp - Hot spot temperature in °C (inductors)
     * @param {string} params.apply_to - 'component' or 'family'
     * @returns {Promise<Object>} Update result
     */
    updateParameters: async (componentId, params) => {
        const response = await api.patch(`/components/${componentId}/parameters`, params);
        return response.data;
    },

    /**
     * Update component subtype
     * @param {string} componentId - UUID of the component
     * @param {string} subtypeId - UUID of the subtype definition
     * @param {string} applyTo - 'component' or 'family'
     * @returns {Promise<Object>} Update result
     */
    updateSubtype: async (componentId, subtypeId, applyTo = 'component') => {
        const response = await api.patch(`/components/${componentId}/subtype`, {
            subtype_id: subtypeId,
            apply_to: applyTo
        });
        return response.data;
    }
};


// ============= Calculation API =============

export const mil217fCalculationAPI = {
    /**
     * Calculate FIT for a single component
     * @param {string} componentId - UUID of the component
     * @param {boolean} forceRecalc - Force recalculation even if manual FIT set
     * @returns {Promise<Object>} Calculation result with breakdown
     */
    calculate: async (componentId, forceRecalc = false) => {
        const response = await api.post(`/components/${componentId}/calculate`, {
            force_recalc: forceRecalc
        });
        return response.data;
    },

    /**
     * Batch calculate FIT for multiple components
     * @param {Array<string>} componentIds - Array of component UUIDs
     * @param {boolean} skipManualOverrides - Skip components with manual FIT
     * @returns {Promise<Object>} Batch calculation results
     */
    batchCalculate: async (componentIds, skipManualOverrides = true) => {
        const response = await api.post('/batch/calculate', {
            component_ids: componentIds,
            skip_manual_overrides: skipManualOverrides
        });
        return response.data;
    }
};


// ============= Manual FIT API =============

export const mil217fManualFitAPI = {
    /**
     * Set manual FIT override for a component
     * @param {string} componentId - UUID of the component
     * @param {number} manualFit - Manual FIT value
     * @returns {Promise<Object>} Result with message
     */
    set: async (componentId, manualFit) => {
        const response = await api.put(`/components/${componentId}/manual-fit`, {
            manual_fit: manualFit
        });
        return response.data;
    },

    /**
     * Clear manual FIT override
     * @param {string} componentId - UUID of the component
     * @returns {Promise<Object>} Result with message
     */
    clear: async (componentId) => {
        const response = await api.delete(`/components/${componentId}/manual-fit`);
        return response.data;
    },

    /**
     * Get FIT information for a component
     * @param {string} componentId - UUID of the component
     * @returns {Promise<Object>} FIT info (manual, calculated, effective)
     */
    getInfo: async (componentId) => {
        const response = await api.get(`/components/${componentId}/fit-info`);
        return response.data;
    }
};


// ============= Utility API =============

export const mil217fUtilsAPI = {
    /**
     * Get all options for a pi factor (for dropdowns)
     * @param {string} formulaKey - Formula identifier (e.g., 'resistor_fixed_composition')
     * @param {string} factorName - Factor name (e.g., 'pi_E', 'pi_Q')
     * @returns {Promise<Object>} Pi factor options
     */
    getPiFactorOptions: async (formulaKey, factorName) => {
        const response = await api.get(`/lookup-tables/${formulaKey}/${factorName}`);
        return response.data;
    },

    /**
     * Trace parameter resolution for debugging
     * @param {string} componentId - UUID of the component
     * @param {string} parameterName - Name of parameter to trace
     * @returns {Promise<Object>} Parameter values at each tier
     */
    traceParameter: async (componentId, parameterName) => {
        const response = await api.get(`/components/${componentId}/parameter-trace/${parameterName}`);
        return response.data;
    }
};


// Export everything as a single object for convenience
export const mil217fAPI = {
    componentDefinitions: mil217fComponentDefinitionsAPI,
    projectConfig: mil217fProjectConfigAPI,
    family: mil217fFamilyAPI,
    component: mil217fComponentAPI,
    calculation: mil217fCalculationAPI,
    manualFit: mil217fManualFitAPI,
    utils: mil217fUtilsAPI,
};

export default mil217fAPI;