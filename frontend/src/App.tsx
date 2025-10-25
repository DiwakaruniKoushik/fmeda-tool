import { useState } from 'react';
import { Routes, Route } from 'react-router-dom';
import { AppShell } from '@mantine/core';
import { Navigation } from './components/Layout/Navigation';
import { Sidebar } from './components/Layout/Sidebar';
import Dashboard from './pages/Dashboard';
import ProjectDetail from './pages/ProjectDetail';
import Settings from './pages/Settings';

function App() {
    const [navbarOpened, setNavbarOpened] = useState(false);

    return (
        <AppShell
            header={{ height: 60 }}
            navbar={{
                width: 250,
                breakpoint: 'sm',
                collapsed: { mobile: !navbarOpened, desktop: !navbarOpened }
            }}
            padding="md"
        >
            <AppShell.Header>
                <Navigation onToggleNavbar={() => setNavbarOpened(prev => !prev)} />
            </AppShell.Header>

            <AppShell.Navbar>
                <Sidebar onClose={() => setNavbarOpened(false)} />
            </AppShell.Navbar>

            <AppShell.Main>
                <Routes>
                    <Route path="/" element={<Dashboard />} />
                    <Route path="/projects/:projectId" element={<ProjectDetail />} />
                    <Route path="/settings" element={<Settings />} />
                </Routes>
            </AppShell.Main>
        </AppShell>
    );
}

export default App;