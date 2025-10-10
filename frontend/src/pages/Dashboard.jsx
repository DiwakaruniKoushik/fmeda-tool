import { useState } from 'react';
import {
    Title,
    Text,
    Button,
    Group,
    Stack,
    SimpleGrid,
    Loader,
    Center,
    Alert,
    SegmentedControl,
    Paper,
} from '@mantine/core';
import {
    IconPlus,
    IconAlertCircle,
    IconFileSad,
    IconLayoutGrid,
    IconTable,
} from '@tabler/icons-react';
import { useProjects } from '../hooks/useProjects';
import ProjectCard from '../components/Projects/ProjectCard';
import ProjectTable from '../components/Projects/ProjectTable';
import CreateProjectModal from '../components/Projects/CreateProjectModal';

function Dashboard() {
    const { projects, loading, error, refresh, deleteProject } = useProjects();
    const [createModalOpen, setCreateModalOpen] = useState(false);
    const [viewMode, setViewMode] = useState('cards'); // 'cards' or 'table'

    if (loading) {
        return (
            <Center h={400}>
                <Loader size="lg" />
            </Center>
        );
    }

    if (error) {
        return (
            <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">
                {error}
            </Alert>
        );
    }

    return (
        <Stack gap="lg">
            {/* Header with title and action buttons */}
            <Group justify="space-between">
                <div>
                    <Title order={1}>Projects</Title>
                    <Text c="dimmed" size="sm" mt={4}>
                        Manage your FMEDA projects
                    </Text>
                </div>

                <Group>
                    {/* View mode toggle and project count */}
                    {projects.length > 0 && (
                        <Group justify="right">
                            <SegmentedControl
                                value={viewMode}
                                onChange={setViewMode}
                                data={[
                                    {
                                        value: 'cards',
                                        label: (
                                            <span>Card View</span>
                                        ),
                                    },
                                    {
                                        value: 'table',
                                        label: (
                                            <span>Table View</span>
                                        ),
                                    },
                                ]}
                            />
                        </Group>
                    )}
                    <Button
                        leftSection={<IconPlus size={16} />}
                        onClick={() => setCreateModalOpen(true)}
                    >
                        New Project
                    </Button>
                </Group>
            </Group>


            {/* Empty state */}
            {projects.length === 0 ? (
                <Center h={300}>
                    <Stack align="center" gap="md">
                        <IconFileSad size={48} stroke={1.5} color="var(--mantine-color-dimmed)" />
                        <div style={{ textAlign: 'center' }}>
                            <Text size="lg" fw={500}>
                                No projects yet
                            </Text>
                            <Text c="dimmed" size="sm" mt={4}>
                                Create your first FMEDA project to get started
                            </Text>
                        </div>
                        <Button
                            leftSection={<IconPlus size={16} />}
                            onClick={() => setCreateModalOpen(true)}
                            mt="sm"
                        >
                            Create Project
                        </Button>
                    </Stack>
                </Center>
            ) : (
                <>
                    {/* Card View */}
                    {viewMode === 'cards' && (
                        <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }} spacing="lg">
                            {projects.map((project) => (
                                <ProjectCard
                                    key={project.id}
                                    project={project}
                                    onDelete={deleteProject}
                                    onRefresh={refresh}
                                />
                            ))}
                        </SimpleGrid>
                    )}

                    {/* Table View */}
                    {viewMode === 'table' && (
                        <ProjectTable
                            projects={projects}
                            onDelete={deleteProject}
                            onRefresh={refresh}
                        />
                    )}
                </>
            )}

            {/* Create Project Modal */}
            <CreateProjectModal
                opened={createModalOpen}
                onClose={() => setCreateModalOpen(false)}
                onSuccess={refresh}
            />
        </Stack>
    );
}

export default Dashboard;