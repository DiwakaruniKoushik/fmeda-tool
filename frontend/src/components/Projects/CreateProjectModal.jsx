import { useState } from 'react';
import { Modal, TextInput, Textarea, Button, Stack } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { useNavigate } from 'react-router-dom';
import { projectsAPI } from '../../api/client';

function CreateProjectModal({ opened, onClose, onSuccess }) {
    const navigate = useNavigate();
    const [loading, setLoading] = useState(false);
    const [formData, setFormData] = useState({
        name: '',
        description: '',
    });

    const handleSubmit = async (e) => {
        e.preventDefault();

        if (!formData.name.trim()) {
            notifications.show({
                title: 'Validation Error',
                message: 'Project name is required',
                color: 'red',
            });
            return;
        }

        try {
            setLoading(true);
            const newProject = await projectsAPI.create(formData);

            notifications.show({
                title: 'Success',
                message: 'Project created successfully',
                color: 'green',
            });

            // Reset form
            setFormData({ name: '', description: '' });
            onClose();
            onSuccess();

            // Navigate to the new project
            navigate(`/projects/${newProject.id}`);
        } catch (error) {
            notifications.show({
                title: 'Error',
                message: error.response?.data?.detail || 'Failed to create project',
                color: 'red',
            });
        } finally {
            setLoading(false);
        }
    };

    return (
        <Modal opened={opened} onClose={onClose} title="Create New Project" size="md">
            <form onSubmit={handleSubmit}>
                <Stack gap="md">
                    <TextInput
                        label="Project Name"
                        placeholder="Enter project name"
                        required
                        value={formData.name}
                        onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                        disabled={loading}
                    />

                    <Textarea
                        label="Description"
                        placeholder="Enter project description (optional)"
                        minRows={3}
                        value={formData.description}
                        onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                        disabled={loading}
                    />

                    <Button type="submit" loading={loading} fullWidth>
                        Create Project
                    </Button>
                </Stack>
            </form>
        </Modal>
    );
}

export default CreateProjectModal;