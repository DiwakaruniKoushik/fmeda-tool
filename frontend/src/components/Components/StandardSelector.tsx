/**
 * Standard Selector - Choose or switch reliability standard
 * After selection, shows MIL-217F project configuration
 */

import { Stack, Card, Text, Select, Group, Button, Badge, Alert, Divider } from '@mantine/core';
import { IconSwitchHorizontal, IconAlertCircle } from '@tabler/icons-react';
import { Project, ReliabilityStandard } from '@/types';
import MIL217FProjectConfigComponent from '../MIL217F/MIL217FConfigSection';

interface StandardSelectorProps {
    project: Project;
    onStandardChange: (standard: ReliabilityStandard) => void;
    switching: boolean;
    onConfigSaved: () => void;
}

const StandardSelector = ({
    project,
    onStandardChange,
    switching,
    onConfigSaved,
}: StandardSelectorProps) => {
    // If no standard selected yet
    if (!project.reliability_standard) {
        return (
            <Alert icon={<IconAlertCircle size={16} />} color="blue" title="Select Reliability Standard">
                <Stack gap="md">
                    <Text size="sm">
                        Please select a reliability standard to begin configuring components. This determines how FIT
                        rates will be calculated.
                    </Text>

                    <Select
                        label="Reliability Standard"
                        placeholder="Choose a standard"
                        data={[
                            { value: 'MIL_HDBK_217F', label: 'MIL-HDBK-217F' },
                            { value: 'IEC_62380', label: 'IEC 62380 (Coming Soon)', disabled: true },
                            { value: 'SIEMENS_SN29500', label: 'Siemens SN29500 (Coming Soon)', disabled: true },
                        ]}
                        onChange={(value) => onStandardChange(value as ReliabilityStandard)}
                        disabled={switching}
                        maxDropdownHeight={200}
                    />

                    <Text size="xs" c="dimmed">
                        Note: You can switch standards later to compare FIT calculations.
                    </Text>
                </Stack>
            </Alert>
        );
    }

    // If standard already selected
    return (
        <Stack gap="md">
            {/* Current Standard Badge */}
            <Card withBorder>
                <Group justify="space-between">
                    <div>
                        <Text size="sm" c="dimmed" mb={4}>
                            Current Reliability Standard
                        </Text>
                        <Group gap="xs">
                            <Badge size="lg" color="blue">
                                {project.reliability_standard}
                            </Badge>
                            <Text size="sm" c="dimmed">
                                Component subtypes have been automatically assigned
                            </Text>
                        </Group>
                    </div>

                    <Button
                        variant="light"
                        leftSection={<IconSwitchHorizontal size={16} />}
                        onClick={() => {
                            const newStandard =
                                project.reliability_standard === 'MIL_HDBK_217F' ? 'IEC_62380' : 'MIL_HDBK_217F';
                            onStandardChange(newStandard);
                        }}
                        loading={switching}
                        disabled={true} // Disabled until we have multiple standards
                    >
                        Switch Standard
                    </Button>
                </Group>
            </Card>

            {/* MIL-217F Project Configuration */}
            {project.reliability_standard === 'MIL_HDBK_217F' && (
                <MIL217FProjectConfigComponent project={project} onConfigSaved={onConfigSaved} />
            )}
        </Stack>
    );
};

export default StandardSelector;