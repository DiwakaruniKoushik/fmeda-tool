import { useState } from 'react';
import { Stack, Button, Card, Text, Group, Badge, ActionIcon, Tooltip, Modal, TextInput, Textarea } from '@mantine/core';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import { IconPlus, IconEdit, IconTrash } from '@tabler/icons-react';
import { projectsAPI } from '../../api/client';
import { LIMITS } from '../../utils/constants';

/**
 * SafetyGoalsList Component
 * 
 * Displays and manages safety goals with full CRUD operations.
 * 
 * @param {string} projectId - Project UUID
 * @param {Array} goals - List of safety goal objects
 * @param {Function} onRefresh - Callback to refresh goals list
 */
function SafetyGoalsList({ projectId, goals, onRefresh }) {
    const [showAddForm, setShowAddForm] = useState(false);
    const [editingGoal, setEditingGoal] = useState(null);
    const [formData, setFormData] = useState({ name: '', description: '' });
    const [saving, setSaving] = useState(false);

    const canAddMore = goals.length < LIMITS.SAFETY_GOALS.max;

    const handleAdd = () => {
        setEditingGoal(null);
        setFormData({ name: '', description: '' });
        setShowAddForm(true);
    };

    const handleEdit = (goal) => {
        setEditingGoal(goal);
        setFormData({ name: goal.name, description: goal.description });
        setShowAddForm(true);
    };

    const handleDelete = (goal) => {
        modals.openConfirmModal({
            title: 'Delete Safety Goal',
            centered: true,
            children: (
                <Text size="sm">
                    Are you sure you want to delete <strong>{goal.name}</strong>?
                    This action cannot be undone.
                </Text>
            ),
            labels: { confirm: 'Delete', cancel: 'Cancel' },
            confirmProps: { color: 'red' },
            onConfirm: async () => {
                try {
                    await projectsAPI.deleteSafetyGoal(projectId, goal.id);
                    notifications.show({
                        title: 'Success',
                        message: 'Safety goal deleted successfully',
                        color: 'green',
                    });
                    onRefresh();
                } catch (error) {
                    notifications.show({
                        title: 'Error',
                        message: 'Failed to delete safety goal',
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

            if (editingGoal) {
                // Update existing goal
                await projectsAPI.updateSafetyGoal(projectId, editingGoal.id, formData);
                notifications.show({
                    title: 'Success',
                    message: 'Safety goal updated successfully',
                    color: 'green',
                });
            } else {
                // Create new goal
                await projectsAPI.createSafetyGoal(projectId, formData);
                notifications.show({
                    title: 'Success',
                    message: 'Safety goal created successfully',
                    color: 'green',
                });
            }

            setShowAddForm(false);
            setFormData({ name: '', description: '' });
            onRefresh();
        } catch (error) {
            notifications.show({
                title: 'Error',
                message: error.response?.data?.detail || 'Failed to save safety goal',
                color: 'red',
            });
        } finally {
            setSaving(false);
        }
    };

    const handleCancel = () => {
        setShowAddForm(false);
        setEditingGoal(null);
        setFormData({ name: '', description: '' });
    };

    return (
        <Stack gap="md">
            {goals.length === 0 && !showAddForm && (
                <Card padding="lg" withBorder>
                    <Stack align="center" gap="sm">
                        <Text c="dimmed">No safety goals defined yet</Text>
                        <Text size="sm" c="dimmed">
                            Add 1-3 safety goals that this system must satisfy
                        </Text>
                    </Stack>
                </Card>
            )}

            {goals.map((goal, index) => (
                <Card key={goal.id} padding="md" withBorder>
                    <Stack gap="xs">
                        <Group justify="space-between">
                            <Group gap="xs">
                                <Text fw={500}>{goal.name}</Text>
                                <Badge variant="light" color="blue">
                                    Goal {index + 1}
                                </Badge>
                            </Group>
                            <Group gap={4}>
                                <Tooltip label="Edit goal">
                                    <ActionIcon
                                        variant="subtle"
                                        color="blue"
                                        onClick={() => handleEdit(goal)}
                                    >
                                        <IconEdit size={18} />
                                    </ActionIcon>
                                </Tooltip>
                                <Tooltip label="Delete goal">
                                    <ActionIcon
                                        variant="subtle"
                                        color="red"
                                        onClick={() => handleDelete(goal)}
                                    >
                                        <IconTrash size={18} />
                                    </ActionIcon>
                                </Tooltip>
                            </Group>
                        </Group>
                        <Text size="sm" c="dimmed">
                            {goal.description}
                        </Text>
                    </Stack>
                </Card>
            ))}

            {canAddMore && !showAddForm && (
                <Button
                    leftSection={<IconPlus size={16} />}
                    variant="light"
                    color="blue"
                    onClick={handleAdd}
                >
                    Add Safety Goal ({goals.length}/{LIMITS.SAFETY_GOALS.max})
                </Button>
            )}

            {!canAddMore && !showAddForm && (
                <Text size="sm" c="dimmed" ta="center">
                    Maximum of {LIMITS.SAFETY_GOALS.max} safety goals reached
                </Text>
            )}

            {/* Add/Edit Modal */}
            <Modal
                opened={showAddForm}
                onClose={handleCancel}
                title={editingGoal ? 'Edit Safety Goal' : 'Add Safety Goal'}
                size="lg"
            >
                <Stack gap="md">
                    <TextInput
                        label="Goal Name"
                        placeholder="e.g., SR1: No unintended acceleration"
                        value={formData.name}
                        onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                        required
                        disabled={saving}
                    />

                    <Textarea
                        label="Description"
                        placeholder="Detailed description of this safety goal..."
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
                            {editingGoal ? 'Update Goal' : 'Add Goal'}
                        </Button>
                    </Group>
                </Stack>
            </Modal>
        </Stack>
    );
}

export default SafetyGoalsList;