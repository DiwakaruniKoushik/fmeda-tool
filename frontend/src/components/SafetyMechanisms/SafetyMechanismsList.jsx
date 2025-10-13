import { useState } from 'react';
import { Stack, Button, Card, Text, Group, Badge, Alert, ActionIcon, Tooltip, Modal, TextInput, Textarea } from '@mantine/core';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import { IconPlus, IconAlertCircle, IconEdit, IconTrash } from '@tabler/icons-react';
import { projectsAPI } from '../../api/client';
import { LIMITS } from '../../utils/constants';

/**
 * SafetyMechanismsList Component
 * 
 * Displays and manages safety mechanisms with full CRUD operations.
 * 
 * @param {string} projectId - Project UUID
 * @param {Array} mechanisms - List of safety mechanism objects
 * @param {Function} onRefresh - Callback to refresh mechanisms list
 * @param {number} tierLevel - Current system tier level
 */
function SafetyMechanismsList({ projectId, mechanisms, onRefresh, tierLevel }) {
    const [showAddForm, setShowAddForm] = useState(false);
    const [editingMechanism, setEditingMechanism] = useState(null);
    const [formData, setFormData] = useState({ name: '', description: '' });
    const [saving, setSaving] = useState(false);

    const canAddMore = mechanisms.length < LIMITS.SAFETY_MECHANISMS.max;
    const isOptional = tierLevel === 1;

    const handleAdd = () => {
        setEditingMechanism(null);
        setFormData({ name: '', description: '' });
        setShowAddForm(true);
    };

    const handleEdit = (mechanism) => {
        setEditingMechanism(mechanism);
        setFormData({ name: mechanism.name, description: mechanism.description });
        setShowAddForm(true);
    };

    const handleDelete = (mechanism) => {
        modals.openConfirmModal({
            title: 'Delete Safety Mechanism',
            centered: true,
            children: (
                <Text size="sm">
                    Are you sure you want to delete <strong>{mechanism.name}</strong>?
                    This action cannot be undone.
                </Text>
            ),
            labels: { confirm: 'Delete', cancel: 'Cancel' },
            confirmProps: { color: 'red' },
            onConfirm: async () => {
                try {
                    await projectsAPI.deleteSafetyMechanism(projectId, mechanism.id);
                    notifications.show({
                        title: 'Success',
                        message: 'Safety mechanism deleted successfully',
                        color: 'green',
                    });
                    onRefresh();
                } catch (error) {
                    notifications.show({
                        title: 'Error',
                        message: 'Failed to delete safety mechanism',
                        color: 'red',
                    });
                }
            },
        });
    };

    const handleSave = async () => {
        if (!formData.name || !formData.description) {
            notifications.show({
                title: 'Validation Error',
                message: 'Name and description are required',
                color: 'red',
            });
            return;
        }

        try {
            setSaving(true);

            if (editingMechanism) {
                // Update existing mechanism
                await projectsAPI.updateSafetyMechanism(projectId, editingMechanism.id, formData);
                notifications.show({
                    title: 'Success',
                    message: 'Safety mechanism updated successfully',
                    color: 'green',
                });
            } else {
                // Create new mechanism
                await projectsAPI.createSafetyMechanism(projectId, formData);
                notifications.show({
                    title: 'Success',
                    message: 'Safety mechanism created successfully',
                    color: 'green',
                });
            }

            setShowAddForm(false);
            setFormData({ name: '', description: '' });
            onRefresh();
        } catch (error) {
            notifications.show({
                title: 'Error',
                message: error.response?.data?.detail || 'Failed to save safety mechanism',
                color: 'red',
            });
        } finally {
            setSaving(false);
        }
    };

    const handleCancel = () => {
        setShowAddForm(false);
        setEditingMechanism(null);
        setFormData({ name: '', description: '' });
    };

    return (
        <Stack gap="md">
            {isOptional && mechanisms.length > 0 && (
                <Alert icon={<IconAlertCircle size={16} />} color="blue" variant="light">
                    <Text size="sm">
                        You have {mechanisms.length} mechanism(s), but they won't be used in Tier 1 analysis.
                    </Text>
                </Alert>
            )}

            {mechanisms.length === 0 && !showAddForm && (
                <Card padding="lg" withBorder>
                    <Stack align="center" gap="sm">
                        <Text c="dimmed">No safety mechanisms defined yet</Text>
                        <Text size="sm" c="dimmed">
                            {isOptional
                                ? 'Safety mechanisms are optional in Tier 1 (not used in analysis)'
                                : 'Add 1-5 safety mechanisms for coverage analysis'
                            }
                        </Text>
                    </Stack>
                </Card>
            )}

            {mechanisms.map((mechanism, index) => (
                <Card key={mechanism.id} padding="md" withBorder>
                    <Stack gap="xs">
                        <Group justify="space-between">
                            <Group gap="xs">
                                <Text fw={500}>{mechanism.name}</Text>
                                <Badge variant="light" color="cyan">
                                    Mechanism {index + 1}
                                </Badge>
                            </Group>
                            <Group gap={4}>
                                <Tooltip label="Edit mechanism">
                                    <ActionIcon
                                        variant="subtle"
                                        color="blue"
                                        onClick={() => handleEdit(mechanism)}
                                    >
                                        <IconEdit size={18} />
                                    </ActionIcon>
                                </Tooltip>
                                <Tooltip label="Delete mechanism">
                                    <ActionIcon
                                        variant="subtle"
                                        color="red"
                                        onClick={() => handleDelete(mechanism)}
                                    >
                                        <IconTrash size={18} />
                                    </ActionIcon>
                                </Tooltip>
                            </Group>
                        </Group>
                        <Text size="sm" c="dimmed">
                            {mechanism.description}
                        </Text>
                    </Stack>
                </Card>
            ))}

            {canAddMore && !showAddForm && (
                <Button
                    leftSection={<IconPlus size={16} />}
                    variant="light"
                    color="cyan"
                    onClick={handleAdd}
                >
                    Add Safety Mechanism ({mechanisms.length}/{LIMITS.SAFETY_MECHANISMS.max})
                </Button>
            )}

            {!canAddMore && !showAddForm && (
                <Text size="sm" c="dimmed" ta="center">
                    Maximum of {LIMITS.SAFETY_MECHANISMS.max} safety mechanisms reached
                </Text>
            )}

            {/* Add/Edit Modal */}
            <Modal
                opened={showAddForm}
                onClose={handleCancel}
                title={editingMechanism ? 'Edit Safety Mechanism' : 'Add Safety Mechanism'}
                size="lg"
            >
                <Stack gap="md">
                    <TextInput
                        label="Mechanism Name"
                        placeholder="e.g., Watchdog Timer"
                        value={formData.name}
                        onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                        required
                        disabled={saving}
                    />

                    <Textarea
                        label="Description"
                        placeholder="Detailed description of this safety mechanism..."
                        value={formData.description}
                        onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                        minRows={3}
                        required
                        disabled={saving}
                    />

                    <Group justify="flex-end">
                        <Button variant="subtle" onClick={handleCancel} disabled={saving}>
                            Cancel
                        </Button>
                        <Button onClick={handleSave} loading={saving}>
                            {editingMechanism ? 'Update Mechanism' : 'Add Mechanism'}
                        </Button>
                    </Group>
                </Stack>
            </Modal>
        </Stack>
    );
}

export default SafetyMechanismsList;