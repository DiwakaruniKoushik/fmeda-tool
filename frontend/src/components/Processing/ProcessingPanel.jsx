import { useState, useEffect } from 'react';
import {
    Stack,
    Text,
    Button,
    Progress,
    Card,
    Alert,
    Group,
    Badge,
    List,
    Timeline,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
    IconPlayerPlay,
    IconCheck,
    IconAlertCircle,
    IconLoader,
} from '@tabler/icons-react';
import { processingAPI, createWebSocket } from '../../api/client';
import { PROCESSING_STATUS } from '../../utils/constants';

function ProcessingPanel({ projectId, project, readyForProcessing, onComplete }) {
    const [status, setStatus] = useState(PROCESSING_STATUS.IDLE);
    const [progress, setProgress] = useState(0);
    const [currentComponent, setCurrentComponent] = useState('');
    const [processingInfo, setProcessingInfo] = useState(null);
    const [progressLog, setProgressLog] = useState([]);
    const [websocket, setWebsocket] = useState(null);

    // Cleanup WebSocket on unmount
    useEffect(() => {
        return () => {
            if (websocket) {
                websocket.close();
            }
        };
    }, [websocket]);

    const handleStartProcessing = async () => {
        try {
            // Start processing
            const startInfo = await processingAPI.startProcessing(projectId);
            setProcessingInfo(startInfo);
            setStatus(PROCESSING_STATUS.PROCESSING);
            setProgress(0);
            setProgressLog([]);

            notifications.show({
                title: 'Processing Started',
                message: `Processing ${startInfo.total_failure_modes} failure modes...`,
                color: 'blue',
            });

            // Connect to WebSocket for progress updates
            const ws = createWebSocket(projectId);
            setWebsocket(ws);

            ws.onopen = () => {
                console.log('WebSocket connected');
                setProgressLog((prev) => [...prev, 'Connected to processing server']);
            };

            ws.onmessage = (event) => {
                try {
                    const message = JSON.parse(event.data);
                    console.log('WebSocket message:', message);

                    if (message.type === 'progress') {
                        setProgress(message.progress);
                        setCurrentComponent(message.current_component || '');
                        setProgressLog((prev) => [
                            ...prev,
                            `Processing ${message.current_component} (${message.progress.toFixed(1)}%)`,
                        ]);
                    } else if (message.type === 'complete') {
                        setStatus(PROCESSING_STATUS.COMPLETED);
                        setProgress(100);
                        setProgressLog((prev) => [...prev, 'Processing complete!']);

                        notifications.show({
                            title: 'Processing Complete',
                            message: 'FMEDA analysis completed successfully',
                            color: 'green',
                        });

                        // Close WebSocket
                        ws.close();
                        setWebsocket(null);

                        // Notify parent
                        onComplete();
                    } else if (message.type === 'error') {
                        setStatus(PROCESSING_STATUS.ERROR);
                        setProgressLog((prev) => [...prev, `Error: ${message.message}`]);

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
                setProgressLog((prev) => [...prev, 'WebSocket error occurred']);

                notifications.show({
                    title: 'Connection Error',
                    message: 'Lost connection to processing server',
                    color: 'red',
                });
            };

            ws.onclose = () => {
                console.log('WebSocket closed');
                if (status === PROCESSING_STATUS.PROCESSING) {
                    // Unexpected close
                    setProgressLog((prev) => [...prev, 'Connection closed unexpectedly']);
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

    return (
        <Stack gap="lg">
            <Card padding="lg" withBorder>
                <Stack gap="md">
                    <Group justify="space-between">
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
                                status === PROCESSING_STATUS.IDLE ? 'gray' :
                                    status === PROCESSING_STATUS.PROCESSING ? 'blue' :
                                        status === PROCESSING_STATUS.COMPLETED ? 'green' :
                                            'red'
                            }
                        >
                            {status.toUpperCase()}
                        </Badge>
                    </Group>

                    {!readyForProcessing && (
                        <Alert icon={<IconAlertCircle size={16} />} color="orange">
                            <Text size="sm">
                                Project is not ready for processing. Please complete setup first.
                            </Text>
                        </Alert>
                    )}

                    {readyForProcessing && status === PROCESSING_STATUS.IDLE && (
                        <Button
                            size="lg"
                            leftSection={<IconPlayerPlay size={20} />}
                            onClick={handleStartProcessing}
                        >
                            Start Processing
                        </Button>
                    )}
                </Stack>
            </Card>

            {processingInfo && (
                <Card padding="lg" withBorder>
                    <Stack gap="md">
                        <Text fw={500}>Processing Information</Text>
                        <List size="sm">
                            <List.Item>
                                <strong>Components:</strong> {processingInfo.total_components}
                            </List.Item>
                            <List.Item>
                                <strong>Failure Modes:</strong> {processingInfo.total_failure_modes}
                            </List.Item>
                            <List.Item>
                                <strong>Safety Goals:</strong> {processingInfo.total_safety_goals}
                            </List.Item>
                            <List.Item>
                                <strong>Estimated AI Calls:</strong> {processingInfo.estimated_ai_calls}
                            </List.Item>
                            <List.Item>
                                <strong>Estimated Duration:</strong>{' '}
                                {processingInfo.estimated_duration_minutes.toFixed(1)} minutes
                            </List.Item>
                        </List>
                    </Stack>
                </Card>
            )}

            {status === PROCESSING_STATUS.PROCESSING && (
                <Card padding="lg" withBorder>
                    <Stack gap="md">
                        <Group justify="space-between">
                            <Text fw={500}>Processing Progress</Text>
                            <Text size="sm" c="dimmed">
                                {progress.toFixed(1)}%
                            </Text>
                        </Group>

                        <Progress value={progress} size="xl" animated />

                        {currentComponent && (
                            <Alert icon={<IconLoader size={16} />} color="blue">
                                <Text size="sm">
                                    Current: <strong>{currentComponent}</strong>
                                </Text>
                            </Alert>
                        )}
                    </Stack>
                </Card>
            )}

            {status === PROCESSING_STATUS.COMPLETED && (
                <Alert icon={<IconCheck size={16} />} color="green" title="Processing Complete">
                    <Text size="sm">
                        FMEDA analysis completed successfully. View results in the Results tab.
                    </Text>
                </Alert>
            )}

            {status === PROCESSING_STATUS.ERROR && (
                <Alert icon={<IconAlertCircle size={16} />} color="red" title="Processing Error">
                    <Text size="sm">
                        An error occurred during processing. Please check the logs below and try again.
                    </Text>
                </Alert>
            )}

            {progressLog.length > 0 && (
                <Card padding="lg" withBorder>
                    <Stack gap="md">
                        <Text fw={500}>Processing Log</Text>
                        <Timeline active={progressLog.length - 1} bulletSize={20} lineWidth={2}>
                            {progressLog.map((log, idx) => (
                                <Timeline.Item key={idx} title={log}>
                                    <Text size="xs" c="dimmed">
                                        Step {idx + 1}
                                    </Text>
                                </Timeline.Item>
                            ))}
                        </Timeline>
                    </Stack>
                </Card>
            )}
        </Stack>
    );
}

export default ProcessingPanel;