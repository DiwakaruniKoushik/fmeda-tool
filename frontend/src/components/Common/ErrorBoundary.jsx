import React from 'react';
import { Alert, Button, Stack, Text, Container } from '@mantine/core';
import { IconAlertCircle } from '@tabler/icons-react';

/**
 * Error boundary to catch React errors and display fallback UI
 */
class ErrorBoundary extends React.Component {
    constructor(props) {
        super(props);
        this.state = { hasError: false, error: null, errorInfo: null };
    }

    static getDerivedStateFromError(error) {
        // Update state so the next render will show the fallback UI
        return { hasError: true };
    }

    componentDidCatch(error, errorInfo) {
        // Log error details
        console.error('ErrorBoundary caught an error:', error, errorInfo);
        this.setState({
            error,
            errorInfo,
        });
    }

    handleReset = () => {
        this.setState({ hasError: false, error: null, errorInfo: null });
    };

    render() {
        if (this.state.hasError) {
            return (
                <Container size="sm" mt="xl">
                    <Stack gap="md">
                        <Alert
                            icon={<IconAlertCircle size={24} />}
                            title="Something went wrong"
                            color="red"
                            variant="filled"
                        >
                            <Text size="sm" mb="md">
                                An unexpected error occurred. Please try refreshing the page or contact support if
                                the problem persists.
                            </Text>
                            {this.state.error && (
                                <Text size="xs" ff="monospace" c="red.1">
                                    {this.state.error.toString()}
                                </Text>
                            )}
                        </Alert>

                        <Stack gap="xs">
                            <Button onClick={this.handleReset} variant="light">
                                Try Again
                            </Button>
                            <Button onClick={() => window.location.reload()} variant="subtle">
                                Reload Page
                            </Button>
                        </Stack>

                        {process.env.NODE_ENV === 'development' && this.state.errorInfo && (
                            <Alert color="gray" variant="light">
                                <Text size="xs" fw={500} mb="xs">
                                    Component Stack (Development Only):
                                </Text>
                                <Text size="xs" ff="monospace" style={{ whiteSpace: 'pre-wrap' }}>
                                    {this.state.errorInfo.componentStack}
                                </Text>
                            </Alert>
                        )}
                    </Stack>
                </Container>
            );
        }

        return this.props.children;
    }
}

export default ErrorBoundary;