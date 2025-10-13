import { Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { AppShell, Container } from '@mantine/core';
import { Spotlight, spotlight } from '@mantine/spotlight';
import { IconSearch, IconFileText } from '@tabler/icons-react';
import Navigation from './components/Layout/Navigation';
import Dashboard from './pages/Dashboard';
import ProjectDetail from './pages/ProjectDetail';
import Settings from './pages/Settings';
import ErrorBoundary from './components/Common/ErrorBoundary';
import { useProjects } from './hooks/useProjects';

function App() {
    const containerSize = 'xxl';
    const navigate = useNavigate();
    const { projects } = useProjects();

    // Prepare spotlight actions from projects
    const actions = projects.map((project) => ({
        id: project.id,
        label: project.name,
        description: project.description || `${project.component_count || 0} components`,
        onClick: () => {
            navigate(`/projects/${project.id}`);
            spotlight.close();
        },
        leftSection: <IconFileText size={18} />,
    }));

    return (
        <ErrorBoundary>
            <AppShell
                header={{ height: 60 }}
                padding="md"
            >
                <AppShell.Header>
                    <Navigation />
                </AppShell.Header>

                <AppShell.Main>
                    <Container size={containerSize} p="md">
                        <Routes>
                            <Route path="/" element={<Navigate to="/dashboard" replace />} />
                            <Route path="/dashboard" element={<Dashboard />} />
                            <Route path="/projects/:projectId" element={<ProjectDetail />} />
                            <Route path="/settings" element={<Settings />} />
                        </Routes>
                    </Container>
                </AppShell.Main>
            </AppShell>

            {/* Spotlight Search */}
            <Spotlight
                actions={actions}
                nothingFound="No projects found"
                highlightQuery
                searchProps={{
                    leftSection: <IconSearch size={20} />,
                    placeholder: 'Search projects...',
                }}
                shortcut="mod+K"
                limit={10}
            />
        </ErrorBoundary>
    );
}

export default App;