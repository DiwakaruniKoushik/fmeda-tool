import { Loader, Center, Stack, Text, Overlay } from '@mantine/core';

/**
 * Reusable loading overlay component
 */
function LoadingOverlay({ message = 'Loading...', visible = true, fullScreen = false }) {
    if (!visible) return null;

    const content = (
        <Center h={fullScreen ? '100vh' : 300}>
            <Stack align="center" gap="md">
                <Loader size="lg" />
                <Text size="sm" c="dimmed">
                    {message}
                </Text>
            </Stack>
        </Center>
    );

    if (fullScreen) {
        return (
            <>
                <Overlay opacity={0.6} color="#000" zIndex={1000} />
                <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, zIndex: 1001 }}>
                    {content}
                </div>
            </>
        );
    }

    return content;
}

export default LoadingOverlay;