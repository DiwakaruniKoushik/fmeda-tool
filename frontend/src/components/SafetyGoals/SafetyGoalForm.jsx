import { useState } from 'react';
import { Card, TextInput, Textarea, Button, Group, Stack } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { projectsAPI } from '../../api/client';

function SafetyGoalForm({ projectId, onSuccess, onCancel }) {
    const [loading, setLoading] = useState(false);
    const [formData, setFormData] = useState({
        name: '',
        description: '',
    });

    const handleSubmit = async (e) => {
        e.preventDefault();

        if (!formData.name.trim() || !formData.description.trim()) {
            notifications.show({
                title: 'Validation Error',
                message: 'All fields are required',
                color: 'red',
            });
            return;
        }

        try {
            setLoading(true);
            await projectsAPI.createSafetyGoal(projectId, formData);

            notifications.show({
                title: 'Success',
                message: 'Safety goal added successfully',
                color: 'green',
            });

            onSuccess();
        } catch (error) {
            notifications.show({
                title: 'Error',
                message: error.response?.data?.detail || 'Failed to add safety goal',
                color: 'red',
            });
        } finally {
            setLoading(false);
        }
    };

    return (
        <Card padding="md" withBorder>
            <form onSubmit={handleSubmit}>
                <Stack gap="md">
                    <TextInput
                        label="Goal Name"
                        placeholder="e.g., SG1: No unintended acceleration"
                        required
                        value={formData.name}
                        onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                        disabled={loading}
                    />

                    <Textarea
                        label="Description"
                        placeholder="Detailed description of what this safety goal prevents..."
                        required
                        minRows={3}
                        value={formData.description}
                        onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                        disabled={loading}
                    />

                    <Group justify="flex-end">
                        <Button variant="subtle" onClick={onCancel} disabled={loading}>
                            Cancel
                        </Button>
                        <Button type="submit" loading={loading}>
                            Add Goal
                        </Button>
                    </Group>
                </Stack>
            </form>
        </Card>
    );
}

export default SafetyGoalForm;