import { useState, useEffect } from 'react';
import { Modal, TextInput, Textarea, Button, Stack, Select } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { useNavigate } from 'react-router-dom';
import { projectsAPI, reliabilityStandardsAPI } from '../../api/client';

function CreateProjectModal({ opened, onClose, onSuccess }) {
    const navigate = useNavigate();
    const [loading, setLoading] = useState(false);
    const [loadingStandards, setLoadingStandards] = useState(true);
    const [reliabilityStandards, setReliabilityStandards] = useState([]);
    const [formData, setFormData] = useState({
        name: '',
        description: '',
        reliability_standard: 'MIL_HDBK_217F', // Default to MIL-HDBK-217F
    });

    // Fetch reliability standards when modal opens
    useEffect(() => {
        if (opened) {
            fetchReliabilityStandards();
        }
    }, [opened]);

    const fetchReliabilityStandards = async () => {
        try {
            setLoadingStandards(true);
            const standards = await reliabilityStandardsAPI.list();
            setReliabilityStandards(standards);

            // Set default to first standard (MIL-HDBK-217F) if not already set
            if (!formData.reliability_standard && standards.length > 0) {
                setFormData(prev => ({
                    ...prev,
                    reliability_standard: standards[0].value
                }));
            }
        } catch (error) {
            console.error('Failed to fetch reliability standards:', error);
            notifications.show({
                title: 'Warning',
                message: 'Failed to load reliability standards. Using default.',
                color: 'yellow',
            });
        } finally {
            setLoadingStandards(false);
        }
    };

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

        if (!formData.reliability_standard) {
            notifications.show({
                title: 'Validation Error',
                message: 'Reliability standard is required',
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
            setFormData({
                name: '',
                description: '',
                reliability_standard: 'MIL_HDBK_217F'
            });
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

    // Prepare select data for Mantine Select component
    const selectData = reliabilityStandards.map(std => ({
        value: std.value,
        label: std.label,
        description: std.description
    }));

    return (
        <Modal
            opened={opened}
            onClose={onClose}
            title="Create New Project"
            size="md"
        >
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

                    <Select
                        label="Reliability Standard"
                        placeholder="Select reliability standard"
                        required
                        data={selectData}
                        value={formData.reliability_standard}
                        onChange={(value) => setFormData({ ...formData, reliability_standard: value })}
                        disabled={loading || loadingStandards}
                        searchable
                        description="Standard used for FIT rate calculations"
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