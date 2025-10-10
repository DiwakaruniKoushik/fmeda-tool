import { useState } from 'react';
import {
    Stack,
    Text,
    Table,
    Badge,
    Button,
    Modal,
    TextInput,
    NumberInput,
    Group,
    Card,
    Alert,
    ScrollArea,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconEdit, IconAlertCircle, IconCheck } from '@tabler/icons-react';
import { projectsAPI } from '../../api/client';
import { componentNeedsAttention, getComponentAttentionMessage, validateFailureModeDistributions } from '../../utils/helpers';

function ComponentConfiguration({ projectId, components, onRefresh }) {
    const [editingComponent, setEditingComponent] = useState(null);
    const [modalOpen, setModalOpen] = useState(false);
    const [saving, setSaving] = useState(false);
    const [formData, setFormData] = useState({});

    const handleEdit = (component) => {
        setEditingComponent(component);
        setFormData({
            failure_rate_fit: component.fit_rate || 0,
            failure_modes: component.failure_modes || {},
        });
        setModalOpen(true);
    };

    const handleSave = async () => {
        // Validate failure modes
        const validation = validateFailureModeDistributions(formData.failure_modes);
        if (!validation.valid) {
            notifications.show({
                title: 'Validation Error',
                message: validation.error,
                color: 'red',
            });
            return;
        }

        try {
            setSaving(true);
            await projectsAPI.updateComponent(projectId, editingComponent.id, formData);

            notifications.show({
                title: 'Success',
                message: 'Component updated successfully',
                color: 'green',
            });

            setModalOpen(false);
            setEditingComponent(null);
            onRefresh();
        } catch (error) {
            notifications.show({
                title: 'Error',
                message: error.response?.data?.detail || 'Failed to update component',
                color: 'red',
            });
        } finally {
            setSaving(false);
        }
    };

    const handleFailureModeChange = (mode, value) => {
        setFormData({
            ...formData,
            failure_modes: {
                ...formData.failure_modes,
                [mode]: value,
            },
        });
    };

    const totalDistribution = Object.values(formData.failure_modes || {}).reduce(
        (sum, val) => sum + (val || 0),
        0
    );

    const needsAttentionCount = components.filter(componentNeedsAttention).length;

    return (
        <Stack gap="md">
            {/* <Card padding="md" withBorder> */}
            <Group justify="space-between">
                <div>
                    <Text fw={500} size="lg">
                        Component Configuration
                    </Text>
                    <Text size="sm" c="dimmed">
                        Configure FIT rates and failure mode distributions for each component
                    </Text>
                </div>
                {/* <Group>
                    <Badge size="lg" variant="light" color="blue">
                        {components.length} Total
                    </Badge>
                    {needsAttentionCount > 0 && (
                        <Badge size="lg" variant="filled" color="orange">
                            {needsAttentionCount} Need Attention
                        </Badge>
                    )}
                </Group> */}
            </Group>
            {/* </Card> */}

            {needsAttentionCount > 0 && (
                <Alert icon={<IconAlertCircle size={16} />} color="orange">
                    <Text size="sm">
                        {needsAttentionCount} component(s) need attention before processing.
                        Components must have valid FIT rates and failure mode distributions that sum to 100%.
                    </Text>
                </Alert>
            )}

            {components.length === 0 ? (
                <Card padding="lg" withBorder>
                    <Stack align="center" gap="sm">
                        <Text c="dimmed">No components yet</Text>
                        <Text size="sm" c="dimmed">
                            Upload and parse a netlist to add components
                        </Text>
                    </Stack>
                </Card>
            ) : (
                <ScrollArea>
                    <Table striped highlightOnHover>
                        <Table.Thead>
                            <Table.Tr>
                                <Table.Th>Component</Table.Th>
                                <Table.Th>Type</Table.Th>
                                <Table.Th>FIT Rate</Table.Th>
                                <Table.Th>Failure Modes</Table.Th>
                                <Table.Th>Status</Table.Th>
                                <Table.Th>Actions</Table.Th>
                            </Table.Tr>
                        </Table.Thead>
                        <Table.Tbody>
                            {components.map((component) => {
                                const needsAttention = componentNeedsAttention(component);
                                const failureModeCount = component.failure_modes
                                    ? Object.keys(component.failure_modes).length
                                    : 0;

                                return (
                                    <Table.Tr key={component.id}>
                                        <Table.Td>
                                            <Text fw={500}>{component.name}</Text>
                                        </Table.Td>
                                        <Table.Td>
                                            <Text size="sm">
                                                {component.type}
                                                {component.subtype && ` (${component.subtype})`}
                                            </Text>
                                        </Table.Td>
                                        <Table.Td>
                                            <Text size="sm">{component.fit_rate || 'Not set'}</Text>
                                        </Table.Td>
                                        <Table.Td>
                                            <Text size="sm">{failureModeCount} mode(s)</Text>
                                        </Table.Td>
                                        <Table.Td>
                                            {needsAttention ? (
                                                <Badge color="orange" variant="filled">
                                                    Needs Attention
                                                </Badge>
                                            ) : (
                                                <Badge color="green" variant="light" leftSection={<IconCheck size={12} />}>
                                                    OK
                                                </Badge>
                                            )}
                                        </Table.Td>
                                        <Table.Td>
                                            <Button
                                                size="xs"
                                                variant="light"
                                                leftSection={<IconEdit size={14} />}
                                                onClick={() => handleEdit(component)}
                                            >
                                                Configure
                                            </Button>
                                        </Table.Td>
                                    </Table.Tr>
                                );
                            })}
                        </Table.Tbody>
                    </Table>
                </ScrollArea>
            )}

            {/* Edit Modal */}
            <Modal
                opened={modalOpen}
                onClose={() => setModalOpen(false)}
                title={`Configure ${editingComponent?.component_name}`}
                size="lg"
            >
                <Stack gap="md">
                    <NumberInput
                        label="FIT Rate"
                        description="Failure rate in FIT (Failures In Time)"
                        placeholder="Enter FIT rate"
                        value={formData.failure_rate_fit}
                        onChange={(value) => setFormData({ ...formData, failure_rate_fit: value })}
                        min={0}
                        step={0.1}
                        decimalScale={2}
                        disabled={saving}
                    />

                    <div>
                        <Text fw={500} size="sm" mb="xs">
                            Failure Mode Distributions (must sum to 100%)
                        </Text>
                        <Stack gap="xs">
                            <NumberInput
                                label="Open Circuit"
                                placeholder="0-100%"
                                value={formData.failure_modes?.open_circuit || 0}
                                onChange={(value) => handleFailureModeChange('open_circuit', value)}
                                min={0}
                                max={100}
                                step={0.1}
                                decimalScale={2}
                                disabled={saving}
                                suffix="%"
                            />
                            <NumberInput
                                label="Short Circuit"
                                placeholder="0-100%"
                                value={formData.failure_modes?.short_circuit || 0}
                                onChange={(value) => handleFailureModeChange('short_circuit', value)}
                                min={0}
                                max={100}
                                step={0.1}
                                decimalScale={2}
                                disabled={saving}
                                suffix="%"
                            />
                            <NumberInput
                                label="Parametric Drift"
                                placeholder="0-100%"
                                value={formData.failure_modes?.parametric_drift || 0}
                                onChange={(value) => handleFailureModeChange('parametric_drift', value)}
                                min={0}
                                max={100}
                                step={0.1}
                                decimalScale={2}
                                disabled={saving}
                                suffix="%"
                            />
                        </Stack>
                        <Text size="sm" mt="xs" c={Math.abs(totalDistribution - 100) < 0.01 ? 'green' : 'red'}>
                            Total: {totalDistribution.toFixed(2)}%
                            {Math.abs(totalDistribution - 100) < 0.01 ? ' ✓' : ' (must be 100%)'}
                        </Text>
                    </div>

                    <Group justify="flex-end" mt="md">
                        <Button variant="subtle" onClick={() => setModalOpen(false)} disabled={saving}>
                            Cancel
                        </Button>
                        <Button onClick={handleSave} loading={saving}>
                            Save Changes
                        </Button>
                    </Group>
                </Stack>
            </Modal>
        </Stack>
    );
}

export default ComponentConfiguration;