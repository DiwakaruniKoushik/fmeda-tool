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
} from '@mantine/core';
import { IconPlus, IconAlertCircle, IconFileSad } from '@tabler/icons-react';
import { useProjects } from '../hooks/useProjects';
import ProjectCard from '../components/Projects/ProjectCard';
import CreateProjectModal from '../components/Projects/CreateProjectModal';

function Dashboard() {
    const { projects, loading, error, refresh, deleteProject } = useProjects();
    const [createModalOpen, setCreateModalOpen] = useState(false);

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
            <Group justify="space-between">
                <div>
                    <Title order={1}>Projects</Title>
                </div>

                <Button
                    leftSection={<IconPlus size={16} />}
                    onClick={() => setCreateModalOpen(true)}
                >
                    New Project
                </Button>
            </Group>

            {projects.length === 0 ? (
                <Center h={300}>
                    <Group align="center">
                        <IconFileSad />
                        <Text c="dimmed" size="lg">
                            No projects yet
                        </Text>
                    </Group>
                </Center>
            ) : (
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

            <CreateProjectModal
                opened={createModalOpen}
                onClose={() => setCreateModalOpen(false)}
                onSuccess={refresh}
            />
        </Stack>
    );
}

export default Dashboard;