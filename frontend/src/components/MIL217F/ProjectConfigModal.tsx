// frontend/src/components/MIL217F/ProjectConfigModal.tsx

/**
 * ProjectConfigModal - Modal for configuring MIL-217F project settings
 * Replaces the accordion for project configuration
 */

import { useState, useEffect } from 'react';
import {
    Modal,
    Stack,
    Text,
    Select,
    Button,
    Alert,
    Loader,
    NumberInput,
    Group,
} from '@mantine/core';
import { useForm } from '@mantine/form';
import { notifications } from '@mantine/notifications';
import { IconCheck, IconAlertCircle } from '@tabler/icons-react';
import { Project, MIL217FEnvironment, MIL217FProjectConfig } from '@/types';
import * as mil217fApi from '@/api/mil217f';

interface ProjectConfigModalProps {
    opened: boolean;
    onClose: () => void;
    project: Project;
    onConfigUpdated: () => void;
}

const ProjectConfigModal = ({ opened, onClose, project, onConfigUpdated }: ProjectConfigModalProps) => {
    const [loading, setLoading] = useState(false);
    const [saving, setSaving] = useState(false);
    const [environments, setEnvironments] = useState<MIL217FEnvironment[]>([]);
    const [hasConfig, setHasConfig] = useState(false);

    // Form for project configuration
    const form = useForm<MIL217FProjectConfig>({
        initialValues: {
            environment: 'GB',
            default_quality: 'Lower',
            ambient_temp: 25,
        },
        validate: {
            environment: (value) => (value ? null : 'Environment is required'),
            default_quality: (value) => (value ? null : 'Quality is required'),
            ambient_temp: (value) => (value ? null : 'Ambient temperature is required'),
        },
    });

    /**
     * Load configuration data when modal opens
     */
    useEffect(() => {
        if (!opened) return;

        const fetchData = async () => {
            setLoading(true);
            try {
                // Fetch available environments
                const envResponse = await mil217fApi.getEnvironments();
                setEnvironments(envResponse.environments);

                // Try to fetch existing config
                try {
                    const configResponse = await mil217fApi.getMil217fConfig(project.id);
                    form.setValues(configResponse.config);
                    setHasConfig(true);
                } catch (error: any) {
                    // Config doesn't exist yet - that's okay
                    if (error.status_code !== 404) {
                        console.error('Error fetching config:', error);
                    }
                }
            } catch (error: any) {
                notifications.show({
                    title: 'Error',
                    message: error.detail || 'Failed to load configuration options',
                    color: 'red',
                });
            } finally {
                setLoading(false);
            }
        };

        fetchData();
    }, [opened, project.id]);

    /**
     * Save project configuration
     */
    const handleSubmit = async (values: any) => {
        if (!project) return;

        setSaving(true);
        try {
            let response;

            if (hasConfig) {
                // Config exists - UPDATE it
                response = await mil217fApi.updateMil217fConfig(project.id, {
                    environment: values.environment,
                    default_quality: values.default_quality,
                    ambient_temp: values.ambient_temp,
                    recalculate_all: true
                });
            } else {
                // Config doesn't exist - CREATE it
                response = await mil217fApi.configureMil217fProject(project.id, {
                    environment: values.environment,
                    default_quality: values.default_quality,
                    ambient_temp: values.ambient_temp
                });
                setHasConfig(true);
            }

            // Show success with recalculation summary (only for updates)
            if (response.recalculation_summary) {
                const summary = response.recalculation_summary;

                notifications.show({
                    title: 'Configuration Updated',
                    message: (
                        <Stack gap="xs">
                            <Text size="sm">Project settings updated successfully.</Text>
                            {summary.attempted > 0 && (
                                <>
                                    <Text size="sm" fw={500}>Recalculation Results:</Text>
                                    <Text size="xs">{summary.successful} component(s) updated successfully</Text>
                                    {summary.failed > 0 && (
                                        <Text size="xs" c="orange">{summary.failed} component(s) need attention</Text>
                                    )}
                                    {summary.skipped_manual > 0 && (
                                        <Text size="xs" c="dimmed">{summary.skipped_manual} manual FIT rate(s) preserved</Text>
                                    )}
                                </>
                            )}
                        </Stack>
                    ),
                    color: summary.failed > 0 ? 'yellow' : 'green',
                    autoClose: 8000,
                });
            } else {
                notifications.show({
                    title: 'Success',
                    message: hasConfig ? 'Configuration updated successfully' : 'Configuration saved successfully',
                    color: 'green',
                });
            }

            form.resetDirty();
            onConfigUpdated();
        } catch (error: any) {
            notifications.show({
                title: 'Error',
                message: error.detail || 'Failed to save configuration',
                color: 'red',
            });
        } finally {
            setSaving(false);
        }
    };

    return (
        <Modal
            opened={opened}
            onClose={onClose}
            title={
                <Text size="lg" fw={600}>
                    MIL-217F Project Configuration
                </Text>
            }
            size="lg"
            centered
        >
            {loading ? (
                <Stack align="center" p="xl">
                    <Loader />
                    <Text size="sm" c="dimmed">
                        Loading configuration...
                    </Text>
                </Stack>
            ) : (
                <form onSubmit={form.onSubmit(handleSubmit)}>
                    <Stack gap="md">
                        <Alert icon={<IconAlertCircle size={16} />} color="blue" variant="light">
                            <Text size="sm">
                                These settings apply to all components by default. You can override
                                these values for individual components later.
                            </Text>
                        </Alert>

                        {/* Environment Selection */}
                        <Select
                            label="Environment"
                            description="Operating environment for the system"
                            placeholder="Select environment"
                            data={environments.map((env) => ({
                                value: env.symbol,
                                label: `${env.symbol} - ${env.name}`,
                            }))}
                            required
                            searchable
                            {...form.getInputProps('environment')}
                        />

                        {/* Quality Grade Selection */}
                        <Select
                            label="Default Quality Grade"
                            description="Default quality level for components"
                            placeholder="Select quality"
                            data={[
                                { value: 'Lower', label: 'Lower (Commercial/Industrial)' },
                                { value: 'MIL-SPEC', label: 'MIL-SPEC (Military Specification)' },
                            ]}
                            required
                            {...form.getInputProps('default_quality')}
                        />

                        {/* Ambient Temperature */}
                        <NumberInput
                            label="Ambient Temperature (Ta)"
                            description="Operating temperature of the environment. This value is typically used in calculating the base failure rates for resistors and capacitors."
                            placeholder="25"
                            required
                            step={5}
                            suffix=" °C"
                            {...form.getInputProps('ambient_temp')}
                        />

                        {/* Action Buttons */}
                        <Group justify="flex-end" mt="md">
                            <Button variant="subtle" onClick={onClose} disabled={saving}>
                                Cancel
                            </Button>
                            <Button
                                type="submit"
                                loading={saving}
                                leftSection={<IconCheck size={16} />}
                            >
                                {hasConfig ? 'Update Configuration' : 'Save Configuration'}
                            </Button>
                        </Group>
                    </Stack>
                </form>
            )}
        </Modal>
    );
};

export default ProjectConfigModal;