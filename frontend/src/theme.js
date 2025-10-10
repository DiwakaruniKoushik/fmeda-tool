// Mantine theme configuration
export const theme = {
    colorScheme: 'light',
    primaryColor: 'blue',
    fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
    headings: {
        fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
        fontWeight: 600,
    },
    colors: {
        // Tier colors
        tier: [
            '#e7f5ff', // Lightest
            '#d0ebff',
            '#a5d8ff',
            '#74c0fc',
            '#4dabf7',
            '#339af0', // Core tier
            '#228be6',
            '#1c7ed6',
            '#1971c2',
            '#1864ab', // Darkest
        ],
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
};