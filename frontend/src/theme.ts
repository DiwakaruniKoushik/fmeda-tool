import { createTheme, MantineColorsTuple } from '@mantine/core';

/**
 * Custom Mantine theme configuration
 * Ported from JavaScript version with TypeScript types
 */

// Custom tier colors
const tierColors: MantineColorsTuple = [
    '#e7f5ff', // Lightest
    '#d0ebff',
    '#a5d8ff',
    '#74c0fc',
    '#4dabf7',
    '#339af0', // Core tier (500)
    '#228be6',
    '#1c7ed6',
    '#1971c2',
    '#1864ab', // Darkest
];

export const theme = createTheme({
    primaryColor: 'blue',

    fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',

    headings: {
        fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
        fontWeight: '600',
    },

    colors: {
        tier: tierColors,
    },

    components: {
        Button: {
            defaultProps: {
                radius: 'md',
            },
        },
        Card: {
            defaultProps: {
                shadow: 'sm',
                padding: 'lg',
                radius: 'md',
                withBorder: true,
            },
        },
        Table: {
            defaultProps: {
                striped: true,
                highlightOnHover: true,
            },
        },
    },
});