import { format } from 'date-fns';
import { TIERS, COVERAGE_LEVELS } from './constants';

/**
 * Format a date to a readable string
 */
export const formatDate = (date) => {
    if (!date) return 'N/A';
    return format(new Date(date), 'MMM dd, yyyy HH:mm');
};

/**
 * Get tier information by tier name
 */
export const getTierInfo = (tierName) => {
    const tierKey = tierName?.toUpperCase();
    return TIERS[tierKey] || TIERS.CORE;
};

/**
 * Get coverage level information
 */
export const getCoverageInfo = (coverage, type = 'PRIMARY') => {
    const levels = COVERAGE_LEVELS[type];
    return levels[coverage] || levels.None;
};

/**
 * Format FIT rate for display
 */
export const formatFIT = (fit) => {
    if (fit === null || fit === undefined) return 'N/A';
    return fit.toFixed(2);
};

/**
 * Calculate total FIT from FMEDA rows
 */
export const calculateTotalFIT = (rows, column = 'residual_fit') => {
    if (!rows || rows.length === 0) return 0;
    return rows.reduce((sum, row) => sum + (row[column] || 0), 0);
};

/**
 * Check if tier upgrade is available
 */
export const canUpgradeTier = (currentTier) => {
    const current = getTierInfo(currentTier);
    return current.level < 3;
};

/**
 * Get next tier name
 */
export const getNextTier = (currentTier) => {
    const current = getTierInfo(currentTier);
    if (current.level === 1) return TIERS.RESIDUAL;
    if (current.level === 2) return TIERS.LATENT;
    return null;
};

/**
 * Validate failure mode distributions sum to 100%
 */
export const validateFailureModeDistributions = (failureModes) => {
    if (!failureModes || Object.keys(failureModes).length === 0) {
        return { valid: false, error: 'No failure modes defined' };
    }

    const total = Object.values(failureModes).reduce((sum, val) => sum + val, 0);

    if (Math.abs(total - 100) > 0.01) {
        return { valid: false, error: `Total must be 100%, got ${total.toFixed(2)}%` };
    }

    return { valid: true, error: null };
};

/**
 * Download blob as file
 */
export const downloadBlob = (blob, filename) => {
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
};

/**
 * Get color for coverage badge
 */
export const getCoverageBadgeColor = (coverage) => {
    switch (coverage) {
        case 'High':
            return 'green';
        case 'Medium':
            return 'yellow';
        case 'Low':
            return 'orange';
        case 'None':
            return 'gray';
        default:
            return 'gray';
    }
};

/**
 * Check if component needs attention
 */
export const componentNeedsAttention = (component) => {
    if (!component.fit_rate || component.fit_rate === 0) {
        return true;
    }

    if (!component.failure_modes || Object.keys(component.failure_modes).length === 0) {
        return true;
    }

    const validation = validateFailureModeDistributions(component.failure_modes);
    if (!validation.valid) {
        return true;
    }

    return false;
};

/**
 * Get component attention message
 */
export const getComponentAttentionMessage = (component) => {
    const messages = [];

    if (!component.fit_rate || component.fit_rate === 0) {
        messages.push('Missing FIT rate');
    }

    if (!component.failure_modes || Object.keys(component.failure_modes).length === 0) {
        messages.push('No failure modes defined');
    } else {
        const validation = validateFailureModeDistributions(component.failure_modes);
        if (!validation.valid) {
            messages.push(validation.error);
        }
    }

    return messages.length > 0 ? messages.join(', ') : 'Component OK';
};

/**
 * Format number with thousands separator
 */
export const formatNumber = (num) => {
    if (num === null || num === undefined) return 'N/A';
    return num.toLocaleString();
};

/**
 * Truncate text with ellipsis
 */
export const truncate = (text, maxLength = 50) => {
    if (!text) return '';
    if (text.length <= maxLength) return text;
    return text.substring(0, maxLength) + '...';
};

/**
 * Get tier requirements message
 */
export const getTierRequirementsMessage = (tierLevel, mechanismCount) => {
    if (tierLevel === 1) {
        return 'Safety mechanisms are optional in Core tier but not used in analysis.';
    }

    if (tierLevel >= 2 && mechanismCount === 0) {
        return 'This tier requires 1-5 safety mechanisms for processing.';
    }

    return null;
};

/**
 * Format reliability standard enum value to human-readable label
 * @param {string} value - Enum value (e.g., "IEC_62380" or "MIL_HDBK_217F")
 * @returns {string} Human-readable label (e.g., "IEC 62380" or "MIL-HDBK-217F")
 */
export function formatReliabilityStandard(value) {
    if (!value) return 'Unknown';

    const mapping = {
        'IEC_62380': 'IEC 62380',
        'MIL_HDBK_217F': 'MIL-HDBK-217F',
        'TELCORDIA': 'Telcordia'
    };

    return mapping[value] || value;
}

/**
 * Get color for reliability standard badge
 * @param {string} value - Enum value
 * @returns {string} Mantine color name
 */
export function getReliabilityStandardColor(value) {
    const colorMapping = {
        'IEC_62380': 'blue',
        'MIL_HDBK_217F': 'green',
        'TELCORDIA': 'purple'
    };

    return colorMapping[value] || 'gray';
}