import { Card, Text, Group, Button, ActionIcon, Stack, Badge } from '@mantine/core';
import { IconEye, IconTrash } from '@tabler/icons-react';
import { useNavigate } from 'react-router-dom';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import { formatDate } from '../../utils/helpers';

function ProjectCard({ project, onDelete, onRefresh }) {
    const navigate = useNavigate();

    const handleDelete = () => {
        modals.openConfirmModal({
            title: 'Delete Project',
            children: (
                <Text size="sm">
                    Are you sure you want to delete <strong>{project.name}</strong>? This action cannot be
                    undone.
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

    return (
        <Card shadow="sm" padding="lg" radius="md" withBorder>
            <Stack gap="sm">
                <Group justify="space-between">
                    <Text fw={500} size="lg">
                        {project.name}
                    </Text>
                    <ActionIcon variant="subtle" color="red" onClick={handleDelete}>
                        <IconTrash size={18} />
                    </ActionIcon>
                </Group>

                {project.description && (
                    <Text size="sm" c="dimmed" lineClamp={2}>
                        {project.description}
                    </Text>
                )}

                <Group gap="xs">
                    {project.component_count > 0 && (
                        <Badge size="sm" variant="light">
                            {project.component_count} components
                        </Badge>
                    )}
                    {project.safety_goal_count > 0 && (
                        <Badge size="sm" variant="light" color="blue">
                            {project.safety_goal_count} goals
                        </Badge>
                    )}
                    {project.safety_mechanism_count > 0 && (
                        <Badge size="sm" variant="light" color="cyan">
                            {project.safety_mechanism_count} mechanisms
                        </Badge>
                    )}
                </Group>

                <Text size="xs" c="dimmed">
                    Created: {formatDate(project.created_at)}
                </Text>

                <Button
                    fullWidth
                    variant="light"
                    leftSection={<IconEye size={16} />}
                    onClick={() => navigate(`/projects/${project.id}`)}
                >
                    View Project
                </Button>
            </Stack>
        </Card>
    );
}

export default ProjectCard;