/**
 * Formatting utilities
 */

/**
 * Smart FIT rate display
 * Uses regular notation if <= 7 characters, otherwise scientific notation
 */
export const formatFitRate = (value: number | null): string => {
    if (value === null || value === undefined) {
        return 'Not set';
    }

    // Try regular notation first
    const regularNotation = value.toString();

    // If it fits in 10 characters, use it
    if (regularNotation.length <= 10) {
        return regularNotation;
    }

    // Try with limited decimal places
    const fixedNotation = value.toFixed(5);
    if (fixedNotation.length <= 10) {
        return fixedNotation;
    }

    // Otherwise, use scientific notation
    return value.toExponential(2);
};