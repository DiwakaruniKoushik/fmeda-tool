// frontend/src/pages/Dashboard.jsx

import { useState, useEffect } from 'react';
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
    MultiSelect,
} from '@mantine/core';
import {
    IconPlus,
    IconAlertCircle,
    IconFileSad,
    IconFilter,
} from '@tabler/icons-react';
import { useProjects } from '../hooks/useProjects';
import { reliabilityStandardsAPI } from '../api/client';
import ProjectCard from '../components/Projects/ProjectCard';
import ProjectTable from '../components/Projects/ProjectTable';
import CreateProjectModal from '../components/Projects/CreateProjectModal';

/**
 * Dashboard Component
 * 
 * Main dashboard page showing all projects with filtering and view options.
 * Supports filtering by reliability standard and toggling between card/table views.
 */
function Dashboard() {
    const { projects, loading, error, refresh, deleteProject } = useProjects();
    const [createModalOpen, setCreateModalOpen] = useState(false);
    const [viewMode, setViewMode] = useState('cards'); // 'cards' or 'table'

    // Filter state
    const [selectedStandards, setSelectedStandards] = useState([]);
    const [availableStandards, setAvailableStandards] = useState([]);
    const [loadingStandards, setLoadingStandards] = useState(true);

    // Fetch available reliability standards on mount
    useEffect(() => {
        fetchReliabilityStandards();
    }, []);

    const fetchReliabilityStandards = async () => {
        try {
            setLoadingStandards(true);
            const standards = await reliabilityStandardsAPI.list();
            setAvailableStandards(standards);
        } catch (error) {
            console.error('Failed to fetch reliability standards:', error);
        } finally {
            setLoadingStandards(false);
        }
    };

    // Filter projects based on selected standards
    const filteredProjects = selectedStandards.length === 0
        ? projects
        : projects.filter(project =>
            selectedStandards.includes(project.reliability_standard)
        );

    // Prepare data for MultiSelect
    const standardSelectData = availableStandards.map(std => ({
        value: std.value,
        label: std.label
    }));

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
            <Group justify="space-between" align="flex-start">
                <div>
                    <Title order={1}>Projects</Title>
                    <Text c="dimmed" size="sm" mt={4}>
                        Manage your FMEDA projects
                    </Text>
                </div>

                <Button
                    leftSection={<IconPlus size={16} />}
                    onClick={() => setCreateModalOpen(true)}
                >
                    New Project
                </Button>
            </Group>

            {/* Filters and View Controls */}
            {projects.length > 0 && (
                <Group justify="space-between">
                    {/* Reliability Standard Filter */}
                    <MultiSelect
                        placeholder="Filter by reliability standard"
                        data={standardSelectData}
                        value={selectedStandards}
                        onChange={setSelectedStandards}
                        leftSection={<IconFilter size={16} />}
                        clearable
                        searchable
                        w={300}
                        disabled={loadingStandards}
                        label={null}
                        checkIconPosition="right"
                    />

                    {/* View Mode Toggle */}
                    <SegmentedControl
                        value={viewMode}
                        onChange={setViewMode}
                        data={[
                            {
                                value: 'cards',
                                label: 'Card View',
                            },
                            {
                                value: 'table',
                                label: 'Table View',
                            },
                        ]}
                    />
                </Group>
            )}

            {/* Empty state when no projects exist */}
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
            ) : filteredProjects.length === 0 ? (
                // Empty state when filters return no results
                <Center h={300}>
                    <Stack align="center" gap="md">
                        <IconFilter size={48} stroke={1.5} color="var(--mantine-color-dimmed)" />
                        <div style={{ textAlign: 'center' }}>
                            <Text size="lg" fw={500}>
                                No projects match your filters
                            </Text>
                            <Text c="dimmed" size="sm" mt={4}>
                                Try adjusting your filter criteria
                            </Text>
                        </div>
                        <Button
                            variant="light"
                            onClick={() => setSelectedStandards([])}
                        >
                            Clear Filters
                        </Button>
                    </Stack>
                </Center>
            ) : (
                <>
                    {/* Card View */}
                    {viewMode === 'cards' && (
                        <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }} spacing="lg">
                            {filteredProjects.map((project) => (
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
                            projects={filteredProjects}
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