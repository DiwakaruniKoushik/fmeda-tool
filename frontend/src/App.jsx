import { Routes, Route, Navigate } from 'react-router-dom';
import { AppShell, Container } from '@mantine/core';
import Navigation from './components/Layout/Navigation';
import Dashboard from './pages/Dashboard';
import ProjectDetail from './pages/ProjectDetail';
import Settings from './pages/Settings';
import ErrorBoundary from './components/Common/ErrorBoundary';

function App() {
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
                    <Container size="xl" p="md">
                        <Routes>
                            <Route path="/" element={<Navigate to="/dashboard" replace />} />
                            <Route path="/dashboard" element={<Dashboard />} />
                            <Route path="/projects/:projectId" element={<ProjectDetail />} />
                            <Route path="/settings" element={<Settings />} />
                        </Routes>
                    </Container>
                </AppShell.Main>
            </AppShell>
        </ErrorBoundary>
    );
}

export default App;