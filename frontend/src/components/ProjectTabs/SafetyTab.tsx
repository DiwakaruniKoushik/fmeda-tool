// frontend/src/components/ProjectTabs/SafetyTab.tsx
/**
 * Safety Tab - Manage safety goals and mechanisms
 */

import { Stack, Text, Alert } from '@mantine/core';
import { IconAlertCircle } from '@tabler/icons-react';
import { Project } from '@/types';

interface SafetyTabProps {
    project: Project;
    hasComponents: boolean; // ✅ NEW: Check if components exist
}

const SafetyTab = ({ project, hasComponents }: SafetyTabProps) => {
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
                        You need to upload and process a netlist file before you can perform safety analysis.
                    </Text>
                    <Text size="sm">
                        Go to the <strong>Netlist</strong> tab to upload your <code>.net</code> file and create components.
                    </Text>
                    <Text size="sm" c="dimmed" mt="xs">
                        Once you have components, you'll be able to:
                    </Text>
                    <ul style={{ marginTop: 8, paddingLeft: 20 }}>
                        <li><Text size="sm" c="dimmed">Define safety goals for your system</Text></li>
                        <li><Text size="sm" c="dimmed">Configure safety mechanisms</Text></li>
                        <li><Text size="sm" c="dimmed">Run ISO 26262 FMEDA analysis</Text></li>
                    </ul>
                </Stack>
            </Alert>
        );
    }

    // ✅ NEW: Check if components are configured (have reliability standard selected)
    const hasStandard = !!project.reliability_standard;

    if (!hasStandard) {
        return (
            <Alert
                icon={<IconAlertCircle size={20} />}
                title="Reliability Standard Not Selected"
                color="yellow"
                variant="light"
            >
                <Stack gap="sm">
                    <Text size="sm">
                        You need to select a reliability standard for your components before performing safety analysis.
                    </Text>
                    <Text size="sm">
                        Go to the <strong>Components</strong> tab to select a standard (MIL-HDBK-217F or IEC 62380) and configure your components.
                    </Text>
                </Stack>
            </Alert>
        );
    }

    // TODO: Actual safety analysis UI will go here
    return (
        <Stack gap="md">
            <Text>Safety goals and mechanisms - Coming soon</Text>
            <Text size="sm" c="dimmed">
                This tab will allow you to:
            </Text>
            <ul>
                <li><Text size="sm" c="dimmed">Define safety goals and ASIL levels</Text></li>
                <li><Text size="sm" c="dimmed">Configure safety mechanisms for each component</Text></li>
                <li><Text size="sm" c="dimmed">Initiate FMEDA analysis</Text></li>
                <li><Text size="sm" c="dimmed">View safety metrics (SPFM, LFM)</Text></li>
            </ul>
        </Stack>
    );
};

export default SafetyTab;