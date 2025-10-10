import { Group, Title, ActionIcon } from '@mantine/core';
import { Link, useLocation } from 'react-router-dom';
import { IconAssembly, IconHome, IconMinusVertical, IconSettings } from '@tabler/icons-react';
import TierStatusBadge from '../TierStatus/TierStatusBadge';

function Navigation() {
    const location = useLocation();

    return (
        <Group h="100%" px="md" justify="space-between">
            <Group>
                <Title
                    order={3}
                    component={Link}
                    to="/dashboard"
                    aria-label="Dashboard"
                    c="blue"
                    style={{ textDecoration: 'none' }}
                >
                    SLIKWORKS
                </Title>
                <Title order={4} c="blue">
                    FMEDA
                </Title>
            </Group>

            <Group>
                {/* <TierStatusBadge /> */}

                {/* <ActionIcon
                    component={Link}
                    to="/dashboard"
                    variant={location.pathname === '/dashboard' ? 'filled' : 'subtle'}
                    size="lg"
                    aria-label="Dashboard"
                >
                    <IconHome size={20} />
                </ActionIcon> */}

                <ActionIcon
                    component={Link}
                    to="/settings"
                    variant={location.pathname === '/settings' ? 'filled' : 'subtle'}
                    aria-label="Settings"
                >
                    <IconSettings size={20} />
                </ActionIcon>
            </Group>
        </Group >
    );
}

export default Navigation;