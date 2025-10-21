// frontend/src/components/ReliabilityStandards/MilHdbk/Mil217fSetup.jsx

/**
 * Mil217fSetup Component
 * 
 * Enhanced setup component for MIL-HDBK-217F reliability calculations.
 * 
 * Features:
 * - Ambient temperature configuration (used for resistors and capacitors)
 * - Environment selection (pi_E factor for all components)
 * - Real-time updates to project configuration
 * - Tooltips explaining each parameter
 */

import { useState, useEffect } from 'react';
import {
    Stack,
    Title,
    Text,
    Group,
    NumberInput,
    Select,
    Paper,
    Tooltip,
    ActionIcon,
    Alert,
    Loader,
} from '@mantine/core';
import {
    IconTemperature,
    IconWorld,
    IconInfoCircle,
    IconAlertCircle,
} from '@tabler/icons-react';
import { notifications } from '@mantine/notifications';
import { mil217fAPI } from '../../../api/reliabilityStandards/mil217f';

/**
 * Environment options for MIL-HDBK-217F
 * These are the standard pi_E environment codes
 */
const ENVIRONMENT_OPTIONS = [
    { value: 'GB', label: 'GB - Ground, Benign', description: 'Controlled environment, minimal stress' },
    { value: 'GF', label: 'GF - Ground, Fixed', description: 'Fixed ground installation' },
    { value: 'GM', label: 'GM - Ground, Mobile', description: 'Mobile ground equipment' },
    { value: 'NS', label: 'NS - Naval, Sheltered', description: 'Naval, sheltered environment' },
    { value: 'NU', label: 'NU - Naval, Unsheltered', description: 'Naval, unsheltered environment' },
    { value: 'AIC', label: 'AIC - Airborne, Inhabited, Cargo', description: 'Cargo aircraft, inhabited' },
    { value: 'AIF', label: 'AIF - Airborne, Inhabited, Fighter', description: 'Fighter aircraft, inhabited' },
    { value: 'AUC', label: 'AUC - Airborne, Uninhabited, Cargo', description: 'Cargo aircraft, uninhabited' },
    { value: 'AUF', label: 'AUF - Airborne, Uninhabited, Fighter', description: 'Fighter aircraft, uninhabited' },
    { value: 'ARW', label: 'ARW - Airborne, Rotary Wing', description: 'Helicopter/rotary wing aircraft' },
    { value: 'SF', label: 'SF - Space, Flight', description: 'Space flight environment' },
    { value: 'MF', label: 'MF - Missile, Flight', description: 'Missile during flight' },
    { value: 'ML', label: 'ML - Missile, Launch', description: 'Missile during launch' },
    { value: 'CL', label: 'CL - Cannon, Launch', description: 'Cannon launch environment' },
];

function Mil217fSetup({ project, onUpdate }) {
    // Local state
    const [config, setConfig] = useState(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);

    // Form state
    const [ambientTemp, setAmbientTemp] = useState(25.0);
    const [environment, setEnvironment] = useState('GB');

    // Load configuration on mount
    useEffect(() => {
        if (project?.id) {
            loadConfiguration();
        }
    }, [project?.id]);

    /**
     * Load project configuration from API
     */
    const loadConfiguration = async () => {
        try {
            setLoading(true);
            const data = await mil217fAPI.projectConfig.get(project.id);

            setConfig(data);
            setAmbientTemp(parseFloat(data.mil217f_ambient_temp) || 25.0);
            setEnvironment(data.mil217f_environment || 'GB');
        } catch (error) {
            console.error('Failed to load MIL-217F config:', error);
            notifications.show({
                title: 'Error',
                message: 'Failed to load project configuration',
                color: 'red',
                icon: <IconAlertCircle size={16} />,
            });
        } finally {
            setLoading(false);
        }
    };

    /**
     * Update configuration (debounced for temperature, immediate for environment)
     */
    const updateConfiguration = async (updates) => {
        try {
            setSaving(true);

            const updatedConfig = await mil217fAPI.projectConfig.update(
                project.id,
                updates
            );

            setConfig(updatedConfig);

            notifications.show({
                title: 'Configuration Updated',
                message: 'MIL-217F settings saved successfully',
                color: 'green',
                icon: <IconInfoCircle size={16} />,
            });

            // Notify parent component
            if (onUpdate) {
                onUpdate();
            }
        } catch (error) {
            console.error('Failed to update config:', error);
            notifications.show({
                title: 'Update Failed',
                message: error.response?.data?.detail || 'Failed to update configuration',
                color: 'red',
                icon: <IconAlertCircle size={16} />,
            });
        } finally {
            setSaving(false);
        }
    };

    /**
     * Handle ambient temperature change (with debounce)
     */
    const handleTempChange = (value) => {
        setAmbientTemp(value);

        // Debounce the API call
        clearTimeout(window.tempUpdateTimeout);
        window.tempUpdateTimeout = setTimeout(() => {
            if (value !== null && value >= -55 && value <= 200) {
                updateConfiguration({ mil217f_ambient_temp: value });
            }
        }, 1000); // 1 second debounce
    };

    /**
     * Handle environment change (immediate update)
     */
    const handleEnvironmentChange = (value) => {
        setEnvironment(value);
        updateConfiguration({ mil217f_environment: value });
    };

    if (loading) {
        return (
            <Paper p="md" withBorder>
                <Group>
                    <Loader size="sm" />
                    <Text size="sm" c="dimmed">Loading configuration...</Text>
                </Group>
            </Paper>
        );
    }

    return (
        <Stack gap="lg">
            {/* Informational Alert */}
            <Alert icon={<IconInfoCircle size={16} />} color="blue" variant="light">
                <Text size="sm">
                    Configure project-level parameters for MIL-HDBK-217F calculations.
                    Ambient temperature is used for resistors and capacitors.
                    Component-specific temperatures (junction, hot spot) are collected as needed.
                </Text>
            </Alert>

            {/* Ambient Temperature */}
            <Paper p="md" withBorder>
                <Stack gap="md">
                    <Group justify="space-between">
                        <div>
                            <Title order={4}>
                                <Group gap="xs">
                                    <IconTemperature size={20} />
                                    <span>Ambient Temperature</span>
                                </Group>
                            </Title>
                            <Text size="sm" c="dimmed" mt={4}>
                                Used for calculating FIT rates for resistors and capacitors
                            </Text>
                        </div>

                        <Tooltip
                            label="Transistors and inductors require component-specific temperature inputs (junction temp, hot spot temp) which are collected during configuration."
                            multiline
                            w={300}
                        >
                            <ActionIcon variant="subtle" color="gray">
                                <IconInfoCircle size={16} />
                            </ActionIcon>
                        </Tooltip>
                    </Group>

                    <NumberInput
                        value={ambientTemp}
                        onChange={handleTempChange}
                        label="Temperature"
                        description="Typical range: -55°C to 125°C"
                        placeholder="25.0"
                        suffix=" °C"
                        min={-55}
                        max={200}
                        step={5}
                        decimalScale={1}
                        disabled={saving}
                        styles={{
                            input: {
                                fontWeight: 500,
                            }
                        }}
                    />
                </Stack>
            </Paper>

            {/* Environment Selection */}
            <Paper p="md" withBorder>
                <Stack gap="md">
                    <Group justify="space-between">
                        <div>
                            <Title order={4}>
                                <Group gap="xs">
                                    <IconWorld size={20} />
                                    <span>Operational Environment (π<sub>E</sub>)</span>
                                </Group>
                            </Title>
                            <Text size="sm" c="dimmed" mt={4}>
                                Select the environment for pi_E factor calculation
                            </Text>
                        </div>
                    </Group>

                    <Select
                        value={environment}
                        onChange={handleEnvironmentChange}
                        data={ENVIRONMENT_OPTIONS}
                        label="Environment Code"
                        description="Affects the environmental stress factor (π_E) for all components"
                        placeholder="Select environment"
                        searchable
                        disabled={saving}
                        styles={{
                            input: {
                                fontWeight: 500,
                            }
                        }}
                    />

                    {/* Show selected environment description */}
                    {environment && (
                        <Alert color="blue" variant="light" p="xs">
                            <Text size="sm">
                                {ENVIRONMENT_OPTIONS.find(opt => opt.value === environment)?.description}
                            </Text>
                        </Alert>
                    )}
                </Stack>
            </Paper>

            {/* Current Configuration Summary */}
            <Paper p="md" withBorder bg="gray.0">
                <Stack gap="xs">
                    <Text size="sm" fw={600} c="dimmed">Current Configuration:</Text>
                    <Group gap="lg">
                        <div>
                            <Text size="xs" c="dimmed">Ambient Temperature</Text>
                            <Text size="sm" fw={500}>{ambientTemp}°C</Text>
                        </div>
                        <div>
                            <Text size="xs" c="dimmed">Environment</Text>
                            <Text size="sm" fw={500}>
                                {ENVIRONMENT_OPTIONS.find(opt => opt.value === environment)?.label || environment}
                            </Text>
                        </div>
                    </Group>
                </Stack>
            </Paper>
        </Stack>
    );
}

export default Mil217fSetup;