import { useNavigate } from 'react-router-dom';
import {
    Table,
    Text,
    Badge,
    Group,
    ActionIcon,
    Tooltip,
    Paper,
} from '@mantine/core';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import {
    IconEye,
    IconTrash,
} from '@tabler/icons-react';
import { formatDate } from '../../utils/helpers';

/**
 * ProjectTable Component
 * 
 * Displays projects in a table format with actions.
 * Provides a compact view of project information with sortable columns.
 * 
 * @param {Array} projects - List of project objects
 * @param {Function} onDelete - Callback when project is deleted
 * @param {Function} onRefresh - Callback to refresh project list
 */
function ProjectTable({ projects, onDelete, onRefresh }) {
    const navigate = useNavigate();

    const handleDelete = (project) => {
        modals.openConfirmModal({
            title: 'Delete Project',
            centered: true,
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

    const rows = projects.map((project) => (
        <Table.Tr key={project.id}>
            {/* Project Name */}
            <Table.Td>
                <div>
                    <Text fw={500} size="sm">
                        {project.name}
                    </Text>
                    {project.description && (
                        <Text size="xs" c="dimmed" lineClamp={1} mt={2}>
                            {project.description}
                        </Text>
                    )}
                </div>
            </Table.Td>

            {/* Created Date */}
            <Table.Td>
                <Text size="sm" c="dimmed">
                    {formatDate(project.created_at)}
                </Text>
            </Table.Td>

            {/* Actions */}
            <Table.Td>
                <Group gap={4} justify="flex-end">
                    <Tooltip label="View Project" position="left">
                        <ActionIcon
                            variant="subtle"
                            color="blue"
                            onClick={() => navigate(`/projects/${project.id}`)}
                        >
                            <IconEye size={18} />
                        </ActionIcon>
                    </Tooltip>

                    <Tooltip label="Delete Project" position="left">
                        <ActionIcon
                            variant="subtle"
                            color="red"
                            onClick={() => handleDelete(project)}
                        >
                            <IconTrash size={18} />
                        </ActionIcon>
                    </Tooltip>
                </Group>
            </Table.Td>
        </Table.Tr>
    ));

    return (
        <Paper withBorder>
            <Table.ScrollContainer minWidth={800}>
                <Table striped highlightOnHover verticalSpacing="sm">
                    <Table.Thead>
                        <Table.Tr>
                            <Table.Th>Project Name</Table.Th>
                            <Table.Th>Created</Table.Th>
                            <Table.Th style={{ width: 100, textAlign: 'right' }}>
                                Actions
                            </Table.Th>
                        </Table.Tr>
                    </Table.Thead>
                    <Table.Tbody>{rows}</Table.Tbody>
                </Table>
            </Table.ScrollContainer>
        </Paper>
    );
}

export default ProjectTable;