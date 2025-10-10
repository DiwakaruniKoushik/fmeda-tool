import { useState, useEffect } from 'react';
import { systemAPI } from '../api/client';

/**
 * Hook to fetch and manage component subtypes
 * 
 * Fetches available subtypes for each component type from the backend.
 * Component types with defined subtypes (e.g., resistors, capacitors) will
 * return their specific options. Types without defined subtypes return ["standard"].
 * 
 * @returns {Object} Subtypes data and utility functions
 */
export function useComponentSubtypes() {
    const [subtypes, setSubtypes] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchSubtypes = async () => {
            try {
                setLoading(true);
                const data = await systemAPI.getComponentSubtypes();
                setSubtypes(data);
                setError(null);
            } catch (err) {
                console.error('Error fetching component subtypes:', err);
                setError(err.message);
                // Set fallback data so UI doesn't break
                setSubtypes({});
            } finally {
                setLoading(false);
            }
        };

        fetchSubtypes();
    }, []);

    /**
     * Get subtypes for a specific component type
     * 
     * @param {string} componentType - Component type (e.g., "resistor", "capacitor")
     * @returns {Array<string>} Array of subtype strings
     */
    const getSubtypesForType = (componentType) => {
        if (!subtypes || !componentType) return ['standard'];
        return subtypes[componentType] || ['standard'];
    };

    /**
     * Format subtype string for display
     * Converts "fixed_low_dissipation_film" to "Fixed Low Dissipation Film"
     * 
     * @param {string} subtypeValue - Subtype value to format
     * @returns {string} Formatted label
     */
    const formatSubtypeLabel = (subtypeValue) => {
        if (!subtypeValue) return 'Standard';
        return subtypeValue
            .replace(/_/g, ' ')
            .replace(/\b\w/g, c => c.toUpperCase());
    };

    return {
        subtypes,
        loading,
        error,
        getSubtypesForType,
        formatSubtypeLabel,
    };
}