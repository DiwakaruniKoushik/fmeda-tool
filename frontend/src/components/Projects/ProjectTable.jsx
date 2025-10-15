// frontend/src/components/Projects/ProjectTable.jsx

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
import { formatDate, formatReliabilityStandard, getReliabilityStandardColor } from '../../utils/helpers';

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

            {/* Reliability Standard */}
            <Table.Td>
                <Badge
                    color={getReliabilityStandardColor(project.reliability_standard)}
                    variant="light"
                >
                    {formatReliabilityStandard(project.reliability_standard)}
                </Badge>
            </Table.Td>

            {/* Status */}
            <Table.Td>
                <Badge color={getStatusColor(project.status)} variant="light">
                    {project.status.replace(/_/g, ' ')}
                </Badge>
            </Table.Td>

            {/* Created Date */}
            <Table.Td>
                <Text size="sm">{formatDate(project.created_at)}</Text>
            </Table.Td>

            {/* Created By */}
            <Table.Td>
                <Text size="sm">{project.created_by || '-'}</Text>
            </Table.Td>

            {/* Actions */}
            <Table.Td>
                <Group gap="xs" justify="flex-end">
                    <Tooltip label="View details">
                        <ActionIcon
                            variant="subtle"
                            onClick={() => navigate(`/projects/${project.id}`)}
                        >
                            <IconEye size={18} />
                        </ActionIcon>
                    </Tooltip>
                    <Tooltip label="Delete project">
                        <ActionIcon
                            color="red"
                            variant="subtle"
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
        <Paper withBorder radius="md">
            <Table highlightOnHover>
                <Table.Thead>
                    <Table.Tr>
                        <Table.Th>Project</Table.Th>
                        <Table.Th>Reliability Standard</Table.Th>
                        <Table.Th>Status</Table.Th>
                        <Table.Th>Created</Table.Th>
                        <Table.Th>Created By</Table.Th>
                        <Table.Th style={{ textAlign: 'right' }}>Actions</Table.Th>
                    </Table.Tr>
                </Table.Thead>
                <Table.Tbody>{rows}</Table.Tbody>
            </Table>
        </Paper>
    );
}

export default ProjectTable;