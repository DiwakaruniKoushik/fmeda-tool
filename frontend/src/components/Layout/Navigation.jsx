import { useState } from 'react';
import {
    Group,
    Title,
    ActionIcon,
    Drawer,
    Stack,
    Burger,
    NavLink,
    Divider,
    UnstyledButton,
    Text,
    Kbd,
} from '@mantine/core';
import { spotlight } from '@mantine/spotlight';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { IconSettings, IconSearch, IconHome } from '@tabler/icons-react';

/**
 * Navigation Component
 * 
 * Top navigation bar with branding, hamburger menu, and Spotlight search trigger.
 * Press Cmd+K or click search to open project search.
 */
function Navigation() {
    const location = useLocation();
    const navigate = useNavigate();
    const [drawerOpen, setDrawerOpen] = useState(false);

    // Handle navigation from drawer
    const handleDrawerNavigation = (path) => {
        navigate(path);
        setDrawerOpen(false);
    };

    return (
        <>
            <Group h="100%" px="md" justify="space-between">
                {/* Left Section: Hamburger Menu + Branding */}
                <Group gap="md">
                    <Burger
                        opened={drawerOpen}
                        onClick={() => setDrawerOpen(!drawerOpen)}
                        color='blue'
                        aria-label="Open navigation menu"
                    />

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

                {/* Center Section: Spotlight Search Trigger */}
                <UnstyledButton
                    onClick={() => spotlight.open()}
                    style={{
                        width: '100%',
                        maxWidth: 800,
                        padding: 'var(--mantine-spacing-xs) var(--mantine-spacing-md)',
                        borderRadius: 'var(--mantine-radius-md)',
                        border: '1px solid var(--mantine-color-default-border)',
                        backgroundColor: 'var(--mantine-color-default)',
                        cursor: 'pointer',
                        transition: 'border-color 0.2s',
                    }}
                    onMouseEnter={(e) => {
                        e.currentTarget.style.borderColor = 'var(--mantine-color-blue-6)';
                    }}
                    onMouseLeave={(e) => {
                        e.currentTarget.style.borderColor = 'var(--mantine-color-default-border)';
                    }}
                >
                    <Group justify="space-between" wrap="nowrap">
                        <Group gap="xs">
                            <IconSearch size={16} style={{ opacity: 0.6 }} />
                            <Text size="sm" c="dimmed">
                                Search projects...
                            </Text>
                        </Group>
                        <Group gap={4}>
                            <Kbd size="xs">⌘</Kbd>
                            <Kbd size="xs">K</Kbd>
                        </Group>
                    </Group>
                </UnstyledButton>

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
                    <Title order={4} c="blue">
                        SLIKWORKS
                    </Title>
                }
                padding="md"
                size="sm"
            >
                <Stack justify="space-between" h="calc(100vh - 80px)">
                    {/* Top Navigation Items */}
                    <Stack gap="xs">
                        <NavLink
                            label="Projects"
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