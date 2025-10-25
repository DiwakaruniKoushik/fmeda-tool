/**
 * Dashboard - Project listing page
 */

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
    Container,
    Title,
    Text,
    Button,
    Card,
    Group,
    Stack,
    Modal,
    TextInput,
    Textarea,
    Grid,
    Loader,
    ActionIcon,
    Center,
    Table,
    Divider,
} from '@mantine/core';
import { useForm } from '@mantine/form';
import { useDebouncedValue } from '@mantine/hooks';
import { notifications } from '@mantine/notifications';
import {
    IconPlus,
    IconArrowRight,
    IconTrash,
    IconCheck,
    IconX,
} from '@tabler/icons-react';
import {
    getAllProjects,
    createProject as apiCreateProject,
    deleteProject as apiDeleteProject,
    checkProjectNameAvailability,
} from '@/api/projects';
import { Project, ProjectCreate } from '@/types';

/**
 * Get recently accessed project IDs from localStorage
 */
const getRecentProjects = (): string[] => {
    try {
        const recent = localStorage.getItem('recentProjects');
        return recent ? JSON.parse(recent) : [];
    } catch {
        return [];
    }
};

/**
 * Save recently accessed project ID to localStorage
 */
const saveRecentProject = (projectId: string) => {
    try {
        const recent = getRecentProjects();
        const updated = [projectId, ...recent.filter(id => id !== projectId)].slice(0, 5);
        localStorage.setItem('recentProjects', JSON.stringify(updated));
    } catch (error) {
        console.error('Failed to save recent project:', error);
    }
};

const Dashboard = () => {
    const navigate = useNavigate();

    // ========================================================================
    // State Management
    // ========================================================================

    const [projects, setProjects] = useState<Project[]>([]);
    const [loading, setLoading] = useState(false);
    const [modalOpened, setModalOpened] = useState(false);

    // Form must be defined BEFORE using it in useDebouncedValue
    const form = useForm<ProjectCreate>({
        initialValues: {
            name: '',
            description: '',
        },
        validate: {
            name: (value) => (value.trim().length > 0 ? null : 'Name is required'),
        },
    });

    // Validation state for project name
    const [nameValidation, setNameValidation] = useState<{
        checking: boolean;
        available: boolean | null;
        message: string | null;
    }>({
        checking: false,
        available: null,
        message: null,
    });

    // Debounced project name for real-time validation
    const [debouncedName] = useDebouncedValue(form.values.name, 400);

    // ========================================================================
    // Data Fetching
    // ========================================================================

    const fetchProjects = async () => {
        setLoading(true);
        try {
            const data = await getAllProjects();
            setProjects(data);
        } catch (error) {
            console.error('Error fetching projects:', error);
            notifications.show({
                title: 'Error',
                message: 'Failed to load projects',
                color: 'red',
            });
        } finally {
            setLoading(false);
        }
    };

    // Fetch projects on mount
    useEffect(() => {
        fetchProjects();
    }, []);

    // ========================================================================
    // Real-time Name Validation
    // ========================================================================

    useEffect(() => {
        const validateName = async () => {
            // Don't validate empty names
            if (!debouncedName || debouncedName.trim().length === 0) {
                setNameValidation({
                    checking: false,
                    available: null,
                    message: null,
                });
                return;
            }

            // Start checking
            setNameValidation((prev) => ({ ...prev, checking: true }));

            try {
                const result = await checkProjectNameAvailability(debouncedName);
                setNameValidation({
                    checking: false,
                    available: result.available,
                    message: result.message || null,
                });
            } catch (error) {
                console.error('Error checking name availability:', error);
                // On error, allow the user to proceed (fail open)
                setNameValidation({
                    checking: false,
                    available: null,
                    message: null,
                });
            }
        };

        validateName();
    }, [debouncedName]);

    // ========================================================================
    // Event Handlers
    // ========================================================================

    const handleCreateProject = async (values: { name: string; description?: string }) => {
        setLoading(true);
        try {
            const newProject = await apiCreateProject({
                name: values.name,
                description: values.description || '',
            });

            notifications.show({
                title: 'Success',
                message: `Project "${newProject.name}" created successfully`,
                color: 'green',
            });

            // Save to recent projects
            saveRecentProject(newProject.id);

            // Close modal and reset
            setModalOpened(false);
            form.reset();
            setNameValidation({
                checking: false,
                available: null,
                message: null,
            });

            // Refresh project list
            fetchProjects();
        } catch (error: any) {
            console.error('Error creating project:', error);

            // Handle duplicate name error specifically
            if (error.response?.status === 409) {
                notifications.show({
                    title: 'Duplicate Name',
                    message:
                        error.response?.data?.detail ||
                        'A project with this name already exists',
                    color: 'red',
                });
            } else {
                notifications.show({
                    title: 'Error',
                    message: 'Failed to create project',
                    color: 'red',
                });
            }
        } finally {
            setLoading(false);
        }
    };

    const handleDeleteProject = async (projectId: string, projectName: string) => {
        if (window.confirm(`Delete project "${projectName}"?`)) {
            try {
                await apiDeleteProject(projectId);

                notifications.show({
                    title: 'Success',
                    message: `Project "${projectName}" deleted`,
                    color: 'green',
                });

                // Refresh project list
                fetchProjects();
            } catch (error) {
                console.error('Failed to delete project:', error);
                notifications.show({
                    title: 'Error',
                    message: 'Failed to delete project',
                    color: 'red',
                });
            }
        }
    };

    const handleOpenProject = (projectId: string) => {
        saveRecentProject(projectId);
        navigate(`/projects/${projectId}`);
    };

    // ========================================================================
    // Data Formatting
    // ========================================================================

    const recentProjectIds = getRecentProjects();
    const recentProjects = projects
        .filter((p) => recentProjectIds.includes(p.id))
        .sort((a, b) => recentProjectIds.indexOf(a.id) - recentProjectIds.indexOf(b.id))
        .slice(0, 5);

    const formatDate = (dateString: string | null) => {
        if (!dateString) return '—';
        return new Date(dateString).toLocaleDateString();
    };

    const formatStandard = (standard: string | null) => {
        if (!standard) return 'Not Selected';

        const standardMap: Record<string, string> = {
            'MIL_HDBK_217F': 'MIL-HDBK-217F',
            'IEC_62380': 'IEC 62380',
        };

        return standardMap[standard] || standard;
    };

    // ========================================================================
    // Render
    // ========================================================================

    // Loading state - initial load
    if (loading && projects.length === 0) {
        return (
            <Center h={400}>
                <Loader size="lg" />
            </Center>
        );
    }

    return (
        <Container size="xl" py="xl">
            <Stack gap="xl">
                {/* Header */}
                <Group justify="space-between">
                    <div>
                        <Title order={1}>Projects</Title>
                        <Text c="dimmed" size="sm">
                            Manage your FMEDA analysis projects
                        </Text>
                    </div>
                    <Button
                        leftSection={<IconPlus size={16} />}
                        onClick={() => setModalOpened(true)}
                    >
                        New Project
                    </Button>
                </Group>

                {/* No projects state */}
                {projects.length === 0 && (
                    <Card withBorder p="xl">
                        <Stack align="center" gap="md">
                            <Text size="lg" c="dimmed">
                                No projects yet
                            </Text>
                            <Text size="sm" c="dimmed">
                                Create your first project to get started
                            </Text>
                            <Button
                                leftSection={<IconPlus size={16} />}
                                onClick={() => setModalOpened(true)}
                            >
                                Create Project
                            </Button>
                        </Stack>
                    </Card>
                )}

                {/* Recent Projects - Cards */}
                {recentProjects.length > 0 && (
                    <Stack gap="md">
                        <Title order={3}>Recent Projects</Title>
                        <Grid>
                            {recentProjects.map((project) => (
                                <Grid.Col key={project.id} span={{ base: 12, md: 6, lg: 4 }}>
                                    <Card withBorder shadow="sm" padding="lg" h="100%">
                                        <Stack gap="md" h="100%">
                                            {/* Header with delete button */}
                                            <Group justify="space-between" wrap="nowrap">
                                                <Text
                                                    fw={600}
                                                    size="lg"
                                                    lineClamp={1}
                                                    style={{ flex: 1 }}
                                                >
                                                    {project.name}
                                                </Text>
                                                <ActionIcon
                                                    color="red"
                                                    variant="subtle"
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        handleDeleteProject(
                                                            project.id,
                                                            project.name
                                                        );
                                                    }}
                                                >
                                                    <IconTrash size={18} />
                                                </ActionIcon>
                                            </Group>

                                            {/* Description */}
                                            <Text
                                                size="sm"
                                                c="dimmed"
                                                lineClamp={2}
                                                style={{ flex: 1, minHeight: '40px' }}
                                            >
                                                {project.description || 'No description'}
                                            </Text>

                                            {/* Standard */}
                                            <Group gap="xs">
                                                <Text size="sm" c="dimmed">
                                                    Standard:
                                                </Text>
                                                <Text size="sm" fw={500}>
                                                    {formatStandard(project.reliability_standard)}
                                                </Text>
                                            </Group>

                                            {/* Created date */}
                                            <Group gap="xs">
                                                <Text size="sm" c="dimmed">
                                                    Created:
                                                </Text>
                                                <Text size="xs" c="dimmed">
                                                    {formatDate(project.created_at)}
                                                </Text>
                                            </Group>

                                            {/* Open button */}
                                            <Button
                                                fullWidth
                                                variant="light"
                                                rightSection={<IconArrowRight size={16} />}
                                                onClick={() => handleOpenProject(project.id)}
                                            >
                                                Open Project
                                            </Button>
                                        </Stack>
                                    </Card>
                                </Grid.Col>
                            ))}
                        </Grid>
                    </Stack>
                )}

                {/* Divider between sections */}
                {recentProjects.length > 0 && projects.length > 0 && <Divider />}

                {/* All Projects - Table */}
                {projects.length > 0 && (
                    <Stack gap="md">
                        <Title order={3}>All Projects</Title>
                        <Card withBorder>
                            <Table highlightOnHover>
                                <Table.Thead>
                                    <Table.Tr>
                                        <Table.Th>Name</Table.Th>
                                        <Table.Th>Description</Table.Th>
                                        <Table.Th>Standard</Table.Th>
                                        <Table.Th>Created</Table.Th>
                                        <Table.Th></Table.Th>
                                    </Table.Tr>
                                </Table.Thead>
                                <Table.Tbody>
                                    {projects.map((project) => (
                                        <Table.Tr
                                            key={project.id}
                                            style={{ cursor: 'pointer' }}
                                            onClick={() => handleOpenProject(project.id)}
                                        >
                                            <Table.Td>
                                                <Text fw={500}>{project.name}</Text>
                                            </Table.Td>
                                            <Table.Td>
                                                <Text size="sm" c="dimmed" lineClamp={1}>
                                                    {project.description || '—'}
                                                </Text>
                                            </Table.Td>
                                            <Table.Td>
                                                <Text size="sm">
                                                    {formatStandard(project.reliability_standard)}
                                                </Text>
                                            </Table.Td>
                                            <Table.Td>
                                                <Text size="sm">{formatDate(project.created_at)}</Text>
                                            </Table.Td>
                                            <Table.Td>
                                                <ActionIcon
                                                    color="red"
                                                    variant="subtle"
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        handleDeleteProject(
                                                            project.id,
                                                            project.name
                                                        );
                                                    }}
                                                >
                                                    <IconTrash size={18} />
                                                </ActionIcon>
                                            </Table.Td>
                                        </Table.Tr>
                                    ))}
                                </Table.Tbody>
                            </Table>
                        </Card>
                    </Stack>
                )}
            </Stack>

            {/* Create Project Modal */}
            <Modal
                opened={modalOpened}
                onClose={() => {
                    setModalOpened(false);
                    form.reset();
                    // Reset validation state when closing
                    setNameValidation({
                        checking: false,
                        available: null,
                        message: null,
                    });
                }}
                title="Create New Project"
                size="md"
            >
                <form onSubmit={form.onSubmit(handleCreateProject)}>
                    <Stack gap="md">
                        <TextInput
                            label="Project Name"
                            placeholder="My FMEDA Project"
                            required
                            {...form.getInputProps('name')}
                            error={
                                nameValidation.available === false
                                    ? nameValidation.message
                                    : form.errors.name
                            }
                            rightSection={
                                nameValidation.checking ? (
                                    <Loader size="xs" />
                                ) : nameValidation.available === true ? (
                                    <IconCheck size={16} color="green" />
                                ) : nameValidation.available === false ? (
                                    <IconX size={16} color="red" />
                                ) : null
                            }
                        />

                        <Textarea
                            label="Description"
                            placeholder="Optional description"
                            minRows={3}
                            {...form.getInputProps('description')}
                        />

                        <Text size="xs" c="dimmed">
                            After creating the project, you'll upload your netlist and
                            configure the reliability standard.
                        </Text>

                        <Group justify="flex-end" mt="md">
                            <Button
                                variant="subtle"
                                onClick={() => {
                                    setModalOpened(false);
                                    form.reset();
                                    setNameValidation({
                                        checking: false,
                                        available: null,
                                        message: null,
                                    });
                                }}
                            >
                                Cancel
                            </Button>
                            <Button
                                type="submit"
                                loading={loading}
                                disabled={
                                    nameValidation.checking ||
                                    nameValidation.available === false
                                }
                            >
                                Create Project
                            </Button>
                        </Group>
                    </Stack>
                </form>
            </Modal>
        </Container>
    );
};

export default Dashboard;