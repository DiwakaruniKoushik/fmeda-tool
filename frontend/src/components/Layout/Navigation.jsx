import { useState, useMemo } from 'react';
import {
    Group,
    Title,
    ActionIcon,
    Autocomplete,
    Loader,
    Drawer,
    Stack,
    Burger,
    NavLink,
    Divider,
} from '@mantine/core';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { IconSettings, IconSearch, IconHome } from '@tabler/icons-react';
import { useProjects } from '../../hooks/useProjects';
import TierStatusBadge from '../TierStatus/TierStatusBadge';

/**
 * Navigation Component
 * 
 * Top navigation bar with branding, hamburger menu, project search, and quick links.
 * Includes drawer navigation menu and real-time project search functionality.
 */
function Navigation() {
    const location = useLocation();
    const navigate = useNavigate();
    const { projects, loading: projectsLoading } = useProjects();
    const [searchValue, setSearchValue] = useState('');
    const [drawerOpen, setDrawerOpen] = useState(false);

    // Prepare autocomplete data from projects
    const searchData = useMemo(() => {
        if (!projects || projects.length === 0) return [];

        return projects.map((project) => ({
            value: project.name,
            label: project.name,
            id: project.id,
            description: project.description || '',
        }));
    }, [projects]);

    // Handle project selection from search
    const handleProjectSelect = (value) => {
        const selectedProject = searchData.find((item) => item.value === value);
        if (selectedProject) {
            navigate(`/projects/${selectedProject.id}`);
            setSearchValue(''); // Clear search after navigation
        }
    };

    // Handle navigation from drawer
    const handleDrawerNavigation = (path) => {
        navigate(path);
        setDrawerOpen(false); // Close drawer after navigation
    };

    return (
        <>
            <Group h="100%" px="md" justify="space-between">
                {/* Left Section: Hamburger Menu + Branding */}
                <Group gap="md">
                    {/* Hamburger Menu */}
                    <Burger
                        opened={drawerOpen}
                        onClick={() => setDrawerOpen(!drawerOpen)}
                        color='blue'
                        aria-label="Open navigation menu"
                    />

                    {/* Branding */}
                    <Group gap="xs">
                        <Title
                            order={3}
                            component={Link}
                            to="/dashboard"
                            aria-label="Dashboard"
                            c="blue"
                            style={{ textDecoration: 'none', cursor: 'pointer' }}
                        >
                            SLIKWORKS
                        </Title>
                        <Title order={4} c="blue">
                            FMEDA
                        </Title>
                    </Group>
                </Group>

                {/* Center Section: Search */}
                <Autocomplete
                    placeholder="Search projects..."
                    data={searchData}
                    value={searchValue}
                    onChange={setSearchValue}
                    onOptionSubmit={handleProjectSelect}
                    leftSection={<IconSearch size={16} />}
                    rightSection={projectsLoading ? <Loader size={16} /> : null}
                    limit={5}
                    maxDropdownHeight={300}
                    style={{ width: '100%', maxWidth: 800 }}
                    disabled={projectsLoading || projects.length === 0}
                    comboboxProps={{
                        transitionProps: { transition: 'pop', duration: 200 },
                    }}
                />

                {/* Right Section: Empty spacer to keep search centered */}
                <Group gap="md" style={{ visibility: 'hidden' }}>
                    <Burger />
                    <Group gap="xs">
                        <Title order={3}>SPACE</Title>
                        <Title order={4}>HOLDER</Title>
                    </Group>
                </Group>
            </Group>

            {/* Navigation Drawer */}
            <Drawer
                opened={drawerOpen}
                onClose={() => setDrawerOpen(false)}
                title={
                    <Group gap="xs">
                        <Title order={4} c="blue">
                            SLIKWORKS
                        </Title>
                    </Group>
                }
                padding="md"
                size="sm"
            >
                <Stack justify="space-between" h="calc(100vh - 80px)">
                    {/* Top Navigation Items */}
                    <Stack gap="xs">
                        <NavLink
                            label="Dashboard"
                            leftSection={<IconHome size={20} />}
                            active={location.pathname === '/dashboard'}
                            onClick={() => handleDrawerNavigation('/dashboard')}
                            style={{ borderRadius: 'var(--mantine-radius-sm)' }}
                        />
                    </Stack>

                    {/* Bottom Section: Settings */}
                    <Stack gap="xs">
                        <Divider />
                        <NavLink
                            label="Settings"
                            leftSection={<IconSettings size={20} />}
                            active={location.pathname === '/settings'}
                            onClick={() => handleDrawerNavigation('/settings')}
                            style={{ borderRadius: 'var(--mantine-radius-sm)' }}
                        />
                    </Stack>
                </Stack>
            </Drawer>
        </>
    );
}

export default Navigation;