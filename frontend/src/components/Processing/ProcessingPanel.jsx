import { useState, useEffect } from 'react';
import {
    Stack,
    Text,
    Button,
    Progress,
    Alert,
    Group,
    Badge,
    Accordion,
    Timeline,
    ThemeIcon,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
    IconPlayerPlay,
    IconCheck,
    IconAlertCircle,
    IconX,
    IconHourglass,
} from '@tabler/icons-react';
import { processingAPI, createWebSocket } from '../../api/client';
import { PROCESSING_STATUS } from '../../utils/constants';

/**
 * ProcessingPanel Component
 * 
 * Displays FMEDA processing progress with real-time WebSocket updates.
 * Features flat design with accordion for log viewing.
 */
function ProcessingPanel({ projectId, project, readyForProcessing, onComplete }) {
    const [status, setStatus] = useState(PROCESSING_STATUS.IDLE);
    const [progress, setProgress] = useState(0);
    const [currentItem, setCurrentItem] = useState(null); // {component, failure_mode, goal}
    const [logEntries, setLogEntries] = useState([]); // Array of {text, status, timestamp}
    const [websocket, setWebsocket] = useState(null);

    // Cleanup WebSocket on unmount
    useEffect(() => {
        return () => {
            if (websocket) {
                websocket.close();
            }
        };
    }, [websocket]);

    // Helper function to convert present tense to past tense
    const toPastTense = (text) => {
        return text
            .replace(/^Connecting to/, 'Connected to')
            .replace(/^Processing /, 'Processed ')
            .replace(/^Analyzing /, 'Analyzed ')
            .replace(/^Computing /, 'Computed ')
            .replace(/^Generating /, 'Generated ')
            .replace(/^Evaluating /, 'Evaluated ');
    };

    // Add new log entry and update previous entries to past tense
    const addLogEntry = (text, entryStatus = 'processing') => {
        setLogEntries((prev) => {
            // Convert all previous entries to completed/past tense
            const updatedPrev = prev.map((entry) => {
                if (entry.status === 'processing') {
                    return {
                        ...entry,
                        text: toPastTense(entry.text),
                        status: 'completed',
                    };
                }
                return entry;
            });

            // Add new entry
            return [
                ...updatedPrev,
                {
                    text,
                    status: entryStatus,
                    timestamp: new Date().toISOString(),
                },
            ];
        });
    };

    // Get icon based on log entry status
    const getLogIcon = (entryStatus) => {
        switch (entryStatus) {
            case 'completed':
                return <ThemeIcon color="rgba(255, 255, 255, 0)"><IconCheck size={16} color="green" /></ThemeIcon>;
            case 'error':
                return <ThemeIcon color="rgba(255, 255, 255, 0)"><IconX size={16} color="red" /></ThemeIcon>;
            case 'processing':
                return <ThemeIcon color="rgba(255, 255, 255, 0)"><IconHourglass size={16} color="blue" /></ThemeIcon>;
            default:
                return <ThemeIcon color="rgba(255, 255, 255, 0)"><IconCheck size={16} /></ThemeIcon>;
        }
    };

    const handleStartProcessing = async () => {
        try {
            // Start processing
            await processingAPI.startProcessing(projectId);
            setStatus(PROCESSING_STATUS.PROCESSING);
            setProgress(0);
            setLogEntries([]);
            setCurrentItem(null);

            notifications.show({
                title: 'Processing Started',
                message: 'FMEDA analysis has begun',
                color: 'blue',
            });

            // Connect to WebSocket for progress updates
            const ws = createWebSocket(projectId);
            setWebsocket(ws);

            ws.onopen = () => {
                console.log('WebSocket connected');
                addLogEntry('Connecting to processing server', 'processing');
            };

            ws.onmessage = (event) => {
                try {
                    const message = JSON.parse(event.data);
                    console.log('WebSocket message:', message);

                    if (message.type === 'progress') {
                        // Update progress
                        setProgress(message.percent);

                        // Update current item being processed
                        if (message.current_component && message.current_failure_mode && message.current_goal) {
                            setCurrentItem({
                                component: message.current_component,
                                failure_mode: message.current_failure_mode,
                                goal: message.current_goal,
                            });

                            // Add log entry for this processing step
                            addLogEntry(
                                `Processing ${message.current_component} - ${message.current_failure_mode}`,
                                'processing'
                            );
                        }
                    } else if (message.type === 'complete') {
                        // Processing completed successfully
                        setStatus(PROCESSING_STATUS.COMPLETED);
                        setProgress(100);
                        setCurrentItem(null);

                        // Mark all entries as completed
                        setLogEntries((prev) =>
                            prev.map((entry) => ({
                                ...entry,
                                text: toPastTense(entry.text),
                                status: 'completed',
                            }))
                        );

                        // Add final completion entry
                        addLogEntry('Processing complete!', 'completed');

                        notifications.show({
                            title: 'Processing Complete',
                            message: `Successfully processed ${message.total_rows} rows`,
                            color: 'green',
                        });

                        // Close WebSocket
                        ws.close();
                        setWebsocket(null);

                        // Notify parent component
                        onComplete();
                    } else if (message.type === 'error') {
                        // Processing error occurred
                        setStatus(PROCESSING_STATUS.ERROR);
                        setCurrentItem(null);

                        // Add error log entry
                        addLogEntry(`Error: ${message.message}`, 'error');

                        notifications.show({
                            title: 'Processing Error',
                            message: message.message,
                            color: 'red',
                        });

                        ws.close();
                        setWebsocket(null);
                    }
                } catch (error) {
                    console.error('Error parsing WebSocket message:', error);
                }
            };

            ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                setStatus(PROCESSING_STATUS.ERROR);
                setCurrentItem(null);
                addLogEntry('WebSocket error occurred', 'error');

                notifications.show({
                    title: 'Connection Error',
                    message: 'Lost connection to processing server',
                    color: 'red',
                });
            };

            ws.onclose = () => {
                console.log('WebSocket closed');
                if (status === PROCESSING_STATUS.PROCESSING) {
                    // Unexpected close during processing
                    addLogEntry('Connection closed unexpectedly', 'error');
                }
            };
        } catch (error) {
            console.error('Error starting processing:', error);
            notifications.show({
                title: 'Error',
                message: error.response?.data?.detail || 'Failed to start processing',
                color: 'red',
            });
            setStatus(PROCESSING_STATUS.ERROR);
        }
    };

    // Format current item for accordion title
    const getCurrentItemTitle = () => {
        if (!currentItem) return 'Initializing...';
        return `${currentItem.component} with Failure Mode: ${currentItem.failure_mode} for Safety Goal: ${currentItem.goal}`;
    };

    return (
        <Stack gap="lg">
            {/* Header Section */}
            <Stack gap="md">
                <Group justify="space-between" align="center">
                    <div>
                        <Text fw={500} size="lg">
                            FMEDA Processing
                        </Text>
                        <Text size="sm" c="dimmed">
                            Run AI-powered failure mode and effects diagnostic analysis
                        </Text>
                    </div>
                    <Badge
                        size="lg"
                        color={
                            status === PROCESSING_STATUS.IDLE
                                ? 'gray'
                                : status === PROCESSING_STATUS.PROCESSING
                                    ? 'blue'
                                    : status === PROCESSING_STATUS.COMPLETED
                                        ? 'green'
                                        : 'red'
                        }
                    >
                        {status.toUpperCase()}
                    </Badge>
                </Group>

                {/* Not ready warning */}
                {!readyForProcessing && (
                    <Alert icon={<IconAlertCircle size={16} />} color="orange">
                        <Text size="sm">
                            Project is not ready for processing. Please complete setup first.
                        </Text>
                    </Alert>
                )}

                {/* Start button */}
                {readyForProcessing && status === PROCESSING_STATUS.IDLE && (
                    <Button
                        size="lg"
                        leftSection={<IconPlayerPlay size={20} />}
                        onClick={handleStartProcessing}
                        fullWidth
                    >
                        Start Processing
                    </Button>
                )}
            </Stack>

            {/* Progress Section - Flat Design (No Card) */}
            {status === PROCESSING_STATUS.PROCESSING && (
                <Stack gap="md">
                    <Group justify="space-between">
                        <Text fw={500} size="md">
                            Progress
                        </Text>
                        <Text size="sm" c="dimmed" fw={500}>
                            {progress.toFixed(1)}%
                        </Text>
                    </Group>

                    <Progress value={progress} size="xl" animated striped />

                    {/* Accordion with Current Item */}
                    {currentItem && (
                        <Accordion variant="contained">
                            <Accordion.Item value="log">
                                <Accordion.Control icon={<IconHourglass size={20} />}>
                                    <Text size="sm" fw={500}>
                                        {getCurrentItemTitle()}
                                    </Text>
                                </Accordion.Control>
                                <Accordion.Panel>
                                    <Stack gap="sm">
                                        <Text size="sm" fw={500} c="dimmed">
                                            Log
                                        </Text>
                                        {logEntries.length > 0 ? (
                                            <Timeline active={logEntries.length - 1} bulletSize={24} lineWidth={2}>
                                                {logEntries.map((entry, idx) => (
                                                    <Timeline.Item
                                                        key={idx}
                                                        bullet={getLogIcon(entry.status)}
                                                        title={
                                                            <Text
                                                                size="sm"
                                                                fw={entry.status === 'processing' ? 500 : 400}
                                                            >
                                                                {entry.text}
                                                            </Text>
                                                        }
                                                    >
                                                        <Text size="xs" c="dimmed" mt={4}>
                                                            Step {idx + 1}
                                                        </Text>
                                                    </Timeline.Item>
                                                ))}
                                            </Timeline>
                                        ) : (
                                            <Text size="sm" c="dimmed">
                                                No log entries yet
                                            </Text>
                                        )}
                                    </Stack>
                                </Accordion.Panel>
                            </Accordion.Item>
                        </Accordion>
                    )}
                </Stack>
            )}

            {/* Completion Message */}
            {status === PROCESSING_STATUS.COMPLETED && (
                <Alert icon={<IconCheck size={16} />} color="green" title="Processing Complete">
                    <Text size="sm">
                        FMEDA analysis completed successfully. View results in the Results tab.
                    </Text>
                </Alert>
            )}

            {/* Error Message */}
            {status === PROCESSING_STATUS.ERROR && (
                <Alert icon={<IconAlertCircle size={16} />} color="red" title="Processing Error">
                    <Text size="sm">
                        An error occurred during processing. Please check the logs and try again.
                    </Text>
                </Alert>
            )}

            {/* Log after completion/error (outside accordion, flat) */}
            {(status === PROCESSING_STATUS.COMPLETED || status === PROCESSING_STATUS.ERROR) &&
                logEntries.length > 0 && (
                    <Stack gap="sm">
                        <Text fw={500} size="md">
                            Log
                        </Text>
                        <Timeline active={logEntries.length - 1} bulletSize={24} lineWidth={2}>
                            {logEntries.map((entry, idx) => (
                                <Timeline.Item
                                    key={idx}
                                    bullet={getLogIcon(entry.status)}
                                    title={
                                        <Text size="sm" fw={entry.status === 'error' ? 500 : 400}>
                                            {entry.text}
                                        </Text>
                                    }
                                >
                                    <Text size="xs" c="dimmed" mt={4}>
                                        Step {idx + 1}
                                    </Text>
                                </Timeline.Item>
                            ))}
                        </Timeline>
                    </Stack>
                )}
        </Stack>
    );
}

export default ProcessingPanel;