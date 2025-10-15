// frontend/src/components/ReliabilityStandards/MilHdbk/MilHdbkSetup.jsx

/**
 * MilHdbkSetup Component
 * 
 * Main setup component for MIL-HDBK-217F projects.
 * Displays environmental factor selector.
 * 
 * This is the entry point component that gets conditionally rendered
 * in ProjectDetail when reliability_standard === "MIL_HDBK_217F"
 */

import { Paper, Stack, Title, Text, Group } from '@mantine/core';
import { IconCloudStorm } from '@tabler/icons-react';
import EnvironmentalFactorSelector from './EnvironmentalFactorSelector';

function MilHdbkSetup({ project, onUpdate }) {
    return (
        <Stack gap="md">
            {/* Header */}
            <div>
                <Title order={3}>
                    <Group gap="xs">
                        <IconCloudStorm size={20} />
                        <span>Environmental Factor (π_E)</span>
                    </Group>
                </Title>
                <Text size="sm" c="dimmed" mt={4}>
                    Select the operational environment for π_E calculation
                </Text>
            </div>

            {/* Environmental Factor Selector */}
            <EnvironmentalFactorSelector
                project={project}
                onUpdate={onUpdate}
            />
        </Stack>
    );
}

export default MilHdbkSetup;