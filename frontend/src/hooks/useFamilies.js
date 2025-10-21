// frontend/src/hooks/useFamilies.js

/**
 * Custom hook for managing component families.
 * 
 * Families group components by pattern (R*, C*, Q*, etc.) for batch operations.
 * This hook provides methods to:
 * - Auto-detect and create families from components
 * - Get family configuration
 * - Update family settings
 * - Calculate FIT for entire families
 */

import { useState, useEffect, useCallback } from 'react';

/**
 * Extract family pattern from component name
 * @param {string} name - Component name (e.g., "R1", "R2", "C10")
 * @returns {string} Family pattern (e.g., "R*", "C*")
 */
function extractFamilyPattern(name) {
    // Match one or more letters at the start
    const match = name.match(/^([A-Z]+)/i);
    return match ? `${match[1].toUpperCase()}*` : null;
}

/**
 * Group components into families by pattern
 * @param {Array} components - List of components
 * @returns {Object} Map of family pattern to component list
 */
function groupComponentsByFamily(components) {
    const families = {};

    components.forEach(component => {
        const pattern = extractFamilyPattern(component.name);
        if (pattern) {
            if (!families[pattern]) {
                families[pattern] = {
                    pattern,
                    components: [],
                    component_type: component.type,
                };
            }
            families[pattern].components.push(component);
        }
    });

    return families;
}

/**
 * Hook for component family management
 * @param {Array} components - List of components
 * @returns {Object} Family management methods and state
 */
export function useFamilies(components = []) {
    const [families, setFamilies] = useState({});
    const [loading, setLoading] = useState(false);

    // Auto-detect families when components change
    useEffect(() => {
        if (components && components.length > 0) {
            const detectedFamilies = groupComponentsByFamily(components);
            setFamilies(detectedFamilies);
        }
    }, [components]);

    /**
     * Get components for a specific family pattern
     * @param {string} pattern - Family pattern (e.g., "R*")
     * @returns {Array} Components in that family
     */
    const getComponentsInFamily = useCallback((pattern) => {
        return families[pattern]?.components || [];
    }, [families]);

    /**
     * Get family statistics
     * @param {string} pattern - Family pattern
     * @returns {Object} Statistics about the family
     */
    const getFamilyStats = useCallback((pattern) => {
        const familyComponents = getComponentsInFamily(pattern);

        return {
            total: familyComponents.length,
            configured: familyComponents.filter(c => c.fit_rate > 0).length,
            needsAttention: familyComponents.filter(c => c.needs_attention).length,
            withManualFit: familyComponents.filter(c => c.mil217f_manual_fit).length,
            withCalculatedFit: familyComponents.filter(c => c.mil217f_calculated_fit).length,
        };
    }, [getComponentsInFamily]);

    /**
     * Get all family patterns
     * @returns {Array} List of family patterns
     */
    const getAllPatterns = useCallback(() => {
        return Object.keys(families).sort();
    }, [families]);

    /**
     * Check if all components in a family have the same subtype
     * @param {string} pattern - Family pattern
     * @returns {boolean} True if all have same subtype
     */
    const hasSameSubtype = useCallback((pattern) => {
        const familyComponents = getComponentsInFamily(pattern);
        if (familyComponents.length === 0) return true;

        const firstSubtype = familyComponents[0].mil217f_subtype_override_id;
        return familyComponents.every(c => c.mil217f_subtype_override_id === firstSubtype);
    }, [getComponentsInFamily]);

    return {
        families,
        loading,
        getComponentsInFamily,
        getFamilyStats,
        getAllPatterns,
        hasSameSubtype,
        totalFamilies: Object.keys(families).length,
    };
}

export default useFamilies;