// frontend/src/components/Projects/ProjectCard.jsx

import { Card, Text, Group, Button, ActionIcon, Stack, Badge } from '@mantine/core';
import { IconEye, IconTrash } from '@tabler/icons-react';
import { useNavigate } from 'react-router-dom';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import { formatDate, formatReliabilityStandard, getReliabilityStandardColor } from '../../utils/helpers';

/**
 * ProjectCard Component
 * 
 * Card displaying project information with actions.
 * Shows project name, description, status, reliability standard, and creation date.
 * 
 * @param {Object} project - Project object
 * @param {Function} onDelete - Callback when project is deleted
 * @param {Function} onRefresh - Callback to refresh project list
 */
function ProjectCard({ project, onDelete, onRefresh }) {
    const navigate = useNavigate();

    const handleDelete = () => {
        modals.openConfirmModal({
            title: 'Delete Project',
            children: (
                <Text size="sm">
                    Are you sure you want to delete <strong>{project.name}</strong>?
                    This action cannot be undone.
                </Text>
            ),
            labels: { confirm: 'Delete', cancel: 'Cancel' },
            confirmProps: { color: 'red' },
            onConfirm: async () => {
                try {
                    await onDelete(project.id);
                    notifications.show({
                        title: 'Success',
                        message: 'Project deleted successfully',
                        color: 'green',
                    });
                    onRefresh();
                } catch (error) {
                    notifications.show({
                        title: 'Error',
                        message: 'Failed to delete project',
                        color: 'red',
                    });
                }
            },
        });
    };

    // Map status to badge color
    const getStatusColor = (status) => {
        const statusColors = {
            created: 'gray',
            components_loaded: 'blue',
            configuration_complete: 'cyan',
            processing: 'yellow',
            completed: 'green',
            error: 'red',
        };
        return statusColors[status] || 'gray';
    };

    return (
        <Card shadow="sm" padding="lg" radius="md" withBorder>
            <Stack gap="md">
                {/* Header with project name and badges */}
                <div>
                    <Group justify="space-between" mb="xs">
                        <Text fw={500} size="lg">
                            {project.name}
                        </Text>
                    </Group>

                    {/* Badges: Status and Reliability Standard */}
                    <Group gap="xs" mb="sm">
                        <Badge color={getStatusColor(project.status)} variant="light">
                            {project.status.replace(/_/g, ' ')}
                        </Badge>
                        <Badge
                            color={getReliabilityStandardColor(project.reliability_standard)}
                            variant="dot"
                        >
                            {formatReliabilityStandard(project.reliability_standard)}
                        </Badge>
                    </Group>

                    {/* Description */}
                    {project.description && (
                        <Text size="sm" c="dimmed" lineClamp={2}>
                            {project.description}
                        </Text>
                    )}
                </div>

                {/* Metadata */}
                <Stack gap={4}>
                    <Text size="xs" c="dimmed">
                        Created: {formatDate(project.created_at)}
                    </Text>
                    {project.created_by && (
                        <Text size="xs" c="dimmed">
                            By: {project.created_by}
                        </Text>
                    )}
                </Stack>

                {/* Actions */}
                <Group justify="space-between" mt="md">
                    <Button
                        variant="light"
                        leftSection={<IconEye size={16} />}
                        onClick={() => navigate(`/projects/${project.id}`)}
                    >
                        View Details
                    </Button>
                    <ActionIcon
                        color="red"
                        variant="subtle"
                        onClick={handleDelete}
                        aria-label="Delete project"
                    >
                        <IconTrash size={18} />
                    </ActionIcon>
                </Group>
            </Stack>
        </Card>
    );
}

export default ProjectCard;