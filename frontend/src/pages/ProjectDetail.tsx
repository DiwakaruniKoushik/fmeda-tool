// frontend/src/pages/ProjectDetail.tsx
/**
 * Project detail page - main project workspace
 * 
 * Allows free navigation between all tabs with helpful guidance messages
 * when prerequisites haven't been met yet.
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
    Container,
    Title,
    Text,
    Loader,
    Center,
    Group,
    Button,
    Badge,
    Tabs,
    Stack,
} from '@mantine/core';
import {
    IconArrowLeft,
    IconUpload,
    IconSettings,
    IconShield,
    IconChartBar,
} from '@tabler/icons-react';
import { useProjects, useComponents } from '@/hooks';
import { addRecentProject } from '@/utils/recentProjects';
import NetlistTab from '@/components/ProjectTabs/NetlistTab';
import ComponentsTab from '@/components/ProjectTabs/ComponentsTab';
import SafetyTab from '@/components/ProjectTabs/SafetyTab';
import ResultsTab from '@/components/ProjectTabs/ResultsTab';

const ProjectDetail = () => {
    const { projectId } = useParams<{ projectId: string }>();
    const navigate = useNavigate();
    const { currentProject, loading, fetchProject } = useProjects();
    const { components, fetchComponents } = useComponents(projectId || '');
    const [activeTab, setActiveTab] = useState<string>('netlist');

    // Fetch project and components on mount
    useEffect(() => {
        if (projectId) {
            fetchProject(projectId);
            fetchComponents();
            // Track this project as recently accessed
            addRecentProject(projectId);
        }
    }, [projectId, fetchProject, fetchComponents]);

    // Show loading state
    if (loading) {
        return (
            <Center h={400}>
                <Loader size="lg" />
            </Center>
        );
    }

    // Show error if project not found
    if (!currentProject) {
        return (
            <Container>
                <Stack align="center" gap="md" mt="xl">
                    <Title order={2}>Project not found</Title>
                    <Text c="dimmed">The project you're looking for doesn't exist.</Text>
                    <Button onClick={() => navigate('/')}>Back to Dashboard</Button>
                </Stack>
            </Container>
        );
    }

    // Helper function to get status badge color
    const getStatusColor = (status: string) => {
        const colors: Record<string, string> = {
            created: 'gray',
            netlist_parsed: 'blue',
            components_configured: 'cyan',
            ready_for_analysis: 'blue',
            processing: 'yellow',
            completed: 'green',
            error: 'red',
        };
        return colors[status] || 'gray';
    };

    // Helper function to format status label
    const getStatusLabel = (status: string) => {
        const labels: Record<string, string> = {
            created: 'Created',
            netlist_parsed: 'Netlist Parsed',
            components_configured: 'Components Configured',
            ready_for_analysis: 'Ready for Analysis',
            processing: 'Processing',
            completed: 'Completed',
            error: 'Error',
        };
        return labels[status] || status;
    };

    const hasComponents = components.length > 0;

    // Handle tab change
    const handleTabChange = (value: string | null) => {
        if (value) {
            setActiveTab(value);
        }
    };

    return (
        <Container size="xl" py="xl">
            <Stack gap="lg">
                {/* Header */}
                <Group justify="space-between" align="flex-start">
                    <div>
                        <Group mb="xs">
                            <Button
                                variant="subtle"
                                leftSection={<IconArrowLeft size={16} />}
                                onClick={() => navigate('/')}
                            >
                                Back to Projects
                            </Button>
                        </Group>
                        <Title order={2}>{currentProject.name}</Title>
                        {currentProject.description && (
                            <Text c="dimmed" size="sm" mt={4}>
                                {currentProject.description}
                            </Text>
                        )}
                        {currentProject.reliability_standard && (
                            <Badge variant="light" size="lg" mt="xs">
                                {currentProject.reliability_standard}
                            </Badge>
                        )}
                    </div>
                    <Badge
                        size="lg"
                        variant="dot"
                        color={getStatusColor(currentProject.status)}
                    >
                        {getStatusLabel(currentProject.status)}
                    </Badge>
                </Group>

                {/* Tabs - All tabs are now accessible */}
                <Tabs value={activeTab} onChange={handleTabChange}>
                    <Tabs.List grow>
                        <Tabs.Tab
                            value="netlist"
                            leftSection={<IconUpload size={16} />}
                        >
                            Netlist
                        </Tabs.Tab>
                        <Tabs.Tab
                            value="components"
                            leftSection={<IconSettings size={16} />}
                        >
                            Components
                        </Tabs.Tab>
                        <Tabs.Tab
                            value="safety"
                            leftSection={<IconShield size={16} />}
                        >
                            Safety
                        </Tabs.Tab>
                        <Tabs.Tab
                            value="results"
                            leftSection={<IconChartBar size={16} />}
                        >
                            Results
                        </Tabs.Tab>
                    </Tabs.List>

                    <Tabs.Panel value="netlist" pt="md">
                        {activeTab === 'netlist' && (
                            <NetlistTab
                                project={currentProject}
                                hasExistingComponents={hasComponents}
                                onNetlistUploaded={() => {
                                    fetchProject(projectId!);
                                    fetchComponents();
                                }}
                            />
                        )}
                    </Tabs.Panel>

                    <Tabs.Panel value="components" pt="md">
                        {activeTab === 'components' && (
                            <ComponentsTab
                                project={currentProject}
                                hasComponents={hasComponents}
                                onProjectUpdate={() => {
                                    fetchProject(projectId!);
                                    fetchComponents();
                                }}
                            />
                        )}
                    </Tabs.Panel>

                    <Tabs.Panel value="safety" pt="md">
                        {activeTab === 'safety' && (
                            <SafetyTab
                                project={currentProject}
                                hasComponents={hasComponents}
                            />
                        )}
                    </Tabs.Panel>

                    <Tabs.Panel value="results" pt="md">
                        {activeTab === 'results' && (
                            <ResultsTab
                                project={currentProject}
                                hasComponents={hasComponents}
                            />
                        )}
                    </Tabs.Panel>
                </Tabs>
            </Stack>
        </Container>
    );
};

export default ProjectDetail;