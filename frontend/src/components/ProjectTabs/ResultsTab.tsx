// frontend/src/components/ProjectTabs/ResultsTab.tsx
/**
 * Results Tab - Display FMEDA analysis results
 */

import { Stack, Text, Alert, Badge } from '@mantine/core';
import { IconAlertCircle, IconInfoCircle } from '@tabler/icons-react';
import { Project } from '@/types';

interface ResultsTabProps {
    project: Project;
    hasComponents: boolean; // ✅ NEW: Check if components exist
}

const ResultsTab = ({ project, hasComponents }: ResultsTabProps) => {
    // ✅ NEW: Show message if no components yet
    if (!hasComponents) {
        return (
            <Alert
                icon={<IconAlertCircle size={20} />}
                title="No Components Available"
                color="blue"
                variant="light"
            >
                <Stack gap="sm">
                    <Text size="sm">
                        You need to upload and process a netlist file before results can be generated.
                    </Text>
                    <Text size="sm">
                        Go to the <strong>Netlist</strong> tab to get started with your FMEDA analysis.
                    </Text>
                </Stack>
            </Alert>
        );
    }

    // ✅ NEW: Check analysis status
    if (project.status === 'created') {
        return (
            <Alert
                icon={<IconInfoCircle size={20} />}
                title="Analysis Not Started"
                color="blue"
                variant="light"
            >
                <Stack gap="sm">
                    <Text size="sm">
                        The FMEDA analysis has not been initiated yet.
                    </Text>
                    <Text size="sm">
                        To start the analysis:
                    </Text>
                    <ol style={{ marginTop: 8, paddingLeft: 20 }}>
                        <li><Text size="sm">Configure your components in the <strong>Components</strong> tab</Text></li>
                        <li><Text size="sm">Define safety goals in the <strong>Safety</strong> tab</Text></li>
                        <li><Text size="sm">Initiate the FMEDA analysis</Text></li>
                    </ol>
                </Stack>
            </Alert>
        );
    }

    if (project.status === 'processing') {
        return (
            <Alert
                icon={<IconInfoCircle size={20} />}
                title="Analysis In Progress"
                color="yellow"
                variant="light"
            >
                <Stack gap="sm">
                    <Text size="sm">
                        Your FMEDA analysis is currently being processed.
                    </Text>
                    <Text size="sm">
                        Progress: <Badge>{project.progress}%</Badge>
                    </Text>
                    {project.current_step && (
                        <Text size="sm" c="dimmed">
                            Current step: {project.current_step}
                        </Text>
                    )}
                </Stack>
            </Alert>
        );
    }

    if (project.status === 'error') {
        return (
            <Alert
                icon={<IconAlertCircle size={20} />}
                title="Analysis Error"
                color="red"
                variant="light"
            >
                <Stack gap="sm">
                    <Text size="sm">
                        An error occurred during the FMEDA analysis.
                    </Text>
                    <Text size="sm">
                        Please check your component configurations and try again, or contact support if the problem persists.
                    </Text>
                </Stack>
            </Alert>
        );
    }

    if (project.status !== 'completed') {
        return (
            <Alert
                icon={<IconAlertCircle size={20} />}
                title="Analysis Not Complete"
                color="yellow"
                variant="light"
            >
                <Stack gap="sm">
                    <Text size="sm">
                        The FMEDA analysis has not been completed yet.
                    </Text>
                    <Text size="sm">
                        Current status: <Badge>{project.status}</Badge>
                    </Text>
                    <Text size="sm">
                        Please ensure all components are configured and the analysis has been initiated in the <strong>Safety</strong> tab.
                    </Text>
                </Stack>
            </Alert>
        );
    }

    // TODO: Actual results display will go here
    return (
        <Stack gap="md">
            <Text>FMEDA results display - Coming soon</Text>
            <Text size="sm" c="dimmed">
                This tab will show:
            </Text>
            <ul>
                <li><Text size="sm" c="dimmed">Complete FMEDA table with all analyzed failure modes</Text></li>
                <li><Text size="sm" c="dimmed">Safety metrics (SPFM, LFM, PMHF)</Text></li>
                <li><Text size="sm" c="dimmed">Component-level failure analysis</Text></li>
                <li><Text size="sm" c="dimmed">Export options (PDF, Excel)</Text></li>
            </ul>
        </Stack>
    );
};

export default ResultsTab;