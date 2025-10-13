import { Title, Text, Stack, Card, Badge, Alert, List, Group, Paper, Switch } from '@mantine/core';
import { useMantineColorScheme } from '@mantine/core';
import { IconInfoCircle, IconMoon, IconSun } from '@tabler/icons-react';
import { useTierStatus } from '../hooks/useTierStatus';
import { TIERS } from '../utils/constants';

/**
 * Settings Page
 * 
 * Displays system settings including:
 * - Theme toggle (Light/Dark mode)
 * - Current tier information and features
 * - Tier history and comparison
 */
function Settings() {
    const { tierInfo, tierLevel, tierStatus } = useTierStatus();
    const { colorScheme, setColorScheme } = useMantineColorScheme();

    const isDark = colorScheme === 'dark';

    const toggleTheme = () => {
        setColorScheme(isDark ? 'light' : 'dark');
    };

    // Get current tier info from TIERS constant
    const currentTierInfo = Object.values(TIERS).find(t => t.level === tierLevel) || TIERS.CORE;

    if (!tierStatus) {
        return (
            <Stack gap="lg">
                <Title order={1}>Settings</Title>
                <Text c="dimmed">Loading...</Text>
            </Stack>
        );
    }

    return (
        <Stack gap="lg">
            <Title order={1}>Settings</Title>

            {/* Appearance Settings */}
            <Card withBorder>
                <Stack gap="md">
                    <div>
                        <Text fw={500} size="lg">
                            Appearance
                        </Text>
                        <Text size="sm" c="dimmed" mt={4}>
                            Customize the look and feel of the application
                        </Text>
                    </div>

                    <Paper p="md" withBorder>
                        <Group justify="space-between">
                            <Group gap="sm">
                                {isDark ? (
                                    <IconMoon size={20} />
                                ) : (
                                    <IconSun size={20} />
                                )}
                                <div>
                                    <Text fw={500} size="sm">
                                        Theme
                                    </Text>
                                    <Text size="xs" c="dimmed">
                                        {isDark ? 'Dark mode enabled' : 'Light mode enabled'}
                                    </Text>
                                </div>
                            </Group>

                            <Switch
                                size="md"
                                onLabel={<IconSun size={16} />}
                                offLabel={<IconMoon size={16} />}
                                checked={isDark}
                                onChange={toggleTheme}
                            />
                        </Group>
                    </Paper>
                </Stack>
            </Card>

            {/* Current Tier Status */}
            <Card withBorder>
                <Stack gap="md">
                    <Group justify="space-between">
                        <div>
                            <Text fw={500} size="lg">
                                Current Tier
                            </Text>
                            <Text size="sm" c="dimmed" mt={4}>
                                Your active product tier and capabilities
                            </Text>
                        </div>
                        <Badge size="xl" variant="filled" color={currentTierInfo.color}>
                            Tier {tierLevel}: {currentTierInfo.displayName}
                        </Badge>
                    </Group>

                    <Text size="sm">{currentTierInfo.description}</Text>

                    <div>
                        <Text size="sm" fw={500} mb="xs">
                            ENABLED FEATURES:
                        </Text>
                        <List size="sm" spacing="xs">
                            {currentTierInfo.features.map((feature, idx) => (
                                <List.Item key={idx}>{feature}</List.Item>
                            ))}
                        </List>
                    </div>

                    {tierStatus.tier_history && (
                        <Alert color="blue" variant="light">
                            <Stack gap="xs">
                                {tierStatus.tier_history.residual_enabled_at && (
                                    <Text size="xs">
                                        <strong>Tier 2 enabled:</strong>{' '}
                                        {new Date(tierStatus.tier_history.residual_enabled_at).toLocaleDateString()}
                                    </Text>
                                )}
                                {tierStatus.tier_history.latent_enabled_at && (
                                    <Text size="xs">
                                        <strong>Tier 3 enabled:</strong>{' '}
                                        {new Date(tierStatus.tier_history.latent_enabled_at).toLocaleDateString()}
                                    </Text>
                                )}
                            </Stack>
                        </Alert>
                    )}
                </Stack>
            </Card>

            {/* All Tiers Comparison */}
            <Card withBorder>
                <Stack gap="md">
                    <div>
                        <Text fw={500} size="lg">
                            Available Tiers
                        </Text>
                        <Text size="sm" c="dimmed" mt={4}>
                            Compare features across all product tiers
                        </Text>
                    </div>

                    <Stack gap="md">
                        {Object.values(TIERS).map((tier) => (
                            <Card
                                key={tier.level}
                                withBorder
                                style={{
                                    borderColor: tier.level === tierLevel ? `var(--mantine-color-${tier.color}-6)` : undefined,
                                    borderWidth: tier.level === tierLevel ? 2 : 1,
                                }}
                            >
                                <Stack gap="sm">
                                    <Group justify="space-between">
                                        <Group>
                                            <Badge color={tier.color} variant="filled">
                                                Tier {tier.level}
                                            </Badge>
                                            <Text fw={500}>{tier.displayName}</Text>
                                            {tier.level === tierLevel && (
                                                <Badge color="green" variant="light">
                                                    Current
                                                </Badge>
                                            )}
                                        </Group>
                                    </Group>

                                    <Text size="sm" c="dimmed">
                                        {tier.description}
                                    </Text>

                                    <div>
                                        <Text size="xs" fw={500} c="dimmed" mb="xs">
                                            KEY FEATURES:
                                        </Text>
                                        <List size="xs" spacing={4}>
                                            {tier.features.slice(0, 3).map((feature, idx) => (
                                                <List.Item key={idx}>{feature}</List.Item>
                                            ))}
                                        </List>
                                    </div>
                                </Stack>
                            </Card>
                        ))}
                    </Stack>
                </Stack>
            </Card>

            {/* System Info */}
            <Alert icon={<IconInfoCircle size={16} />} title="System Information" color="blue">
                <Stack gap="xs">
                    <Text size="sm">
                        <strong>Note:</strong> Tier upgrades are permanent and cannot be downgraded.
                        Contact your administrator to upgrade to a higher tier.
                    </Text>
                    <Text size="sm">
                        All projects in the system use the current tier level for analysis.
                    </Text>
                </Stack>
            </Alert>
        </Stack>
    );
}

export default Settings;