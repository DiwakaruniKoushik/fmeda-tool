/**
 * Settings page - displays tier information
 */

import { Container, Title, Text, Stack, Card, Group, Badge, List, ActionIcon, useMantineColorScheme } from '@mantine/core';
import { IconMoon, IconSun } from '@tabler/icons-react';
import { useTierStatus } from '@/hooks';

const Settings = () => {
    const { tierStatus } = useTierStatus();

    const { colorScheme, toggleColorScheme } = useMantineColorScheme();

    const isDark = colorScheme === 'dark';

    if (!tierStatus) {
        return null;
    }

    const tierColors = {
        core: 'blue',
        residual: 'cyan',
        latent: 'teal',
    };

    const tierNames = {
        core: 'Core Product',
        residual: 'Residual Analysis',
        latent: 'Latent Analysis',
    };

    const tierDescriptions = {
        core: 'Basic FMEDA analysis with failure cause and effect',
        residual: 'Adds safety mechanism coverage analysis',
        latent: 'Adds latent fault analysis and multi-point detection',
    };

    return (
        <Container size="md">
            <Stack gap="xl">
                <div>
                    <Title order={1}>Settings</Title>
                    <Text c="dimmed" size="sm">
                        System configuration and tier information
                    </Text>
                </div>

                {/* Theme toggle */}
                <ActionIcon
                    variant="default"
                    onClick={toggleColorScheme}
                    size="lg"
                    title={`Switch to ${isDark ? 'light' : 'dark'} mode`}
                    fullWidth
                >
                    {isDark ? <IconSun size={18} /> : <IconMoon size={18} />}
                </ActionIcon>

                {/* Current Tier */}
                <Card withBorder>
                    <Stack gap="md">
                        <Group justify="space-between">
                            <Text fw={500} size="lg">
                                Current Tier
                            </Text>
                            <Badge size="lg" color={tierColors[tierStatus.current_tier]}>
                                Tier {tierStatus.tier_level}: {tierNames[tierStatus.current_tier]}
                            </Badge>
                        </Group>
                        <Text size="sm" c="dimmed">
                            {tierDescriptions[tierStatus.current_tier]}
                        </Text>
                    </Stack>
                </Card>

                {/* Available Features */}
                <Card withBorder>
                    <Stack gap="md">
                        <Text fw={500} size="lg">
                            Available Features
                        </Text>
                        <List spacing="xs" size="sm">
                            <List.Item>
                                <strong>Failure Cause & Effect:</strong>{' '}
                                {tierStatus.features.failure_cause ? '✓ Available' : '✗ Not available'}
                            </List.Item>
                            <List.Item>
                                <strong>Safety Mechanism Analysis:</strong>{' '}
                                {tierStatus.features.safety_mechanism_analysis ? '✓ Available' : '✗ Not available'}
                            </List.Item>
                            <List.Item>
                                <strong>Latent Fault Analysis:</strong>{' '}
                                {tierStatus.features.latent_failure_cause ? '✓ Available' : '✗ Not available'}
                            </List.Item>
                            <List.Item>
                                <strong>Latent Safety Mechanism Analysis:</strong>{' '}
                                {tierStatus.features.latent_safety_mechanism_analysis ? '✓ Available' : '✗ Not available'}
                            </List.Item>
                        </List>
                    </Stack>
                </Card>

                {/* Tier History */}
                <Card withBorder>
                    <Stack gap="md">
                        <Text fw={500} size="lg">
                            Tier History
                        </Text>
                        <List spacing="xs" size="sm">
                            {Object.entries(tierStatus.tier_history).map(([tier, enabledAt]) => (
                                <List.Item key={tier}>
                                    <Group gap="xs">
                                        <strong>{tierNames[tier as keyof typeof tierNames]}:</strong>
                                        {enabledAt ? (
                                            <Text size="sm" c="dimmed">
                                                Enabled on {new Date(enabledAt).toLocaleDateString()}
                                            </Text>
                                        ) : (
                                            <Text size="sm" c="dimmed">
                                                {tier === 'core' ? 'Always available' : 'Not enabled'}
                                            </Text>
                                        )}
                                    </Group>
                                </List.Item>
                            ))}
                        </List>
                    </Stack>
                </Card>

                {/* All Tiers Overview */}
                <Stack gap="md">
                    <Text fw={500} size="lg">
                        All Tiers
                    </Text>
                    {(['core', 'residual', 'latent'] as const).map((tier) => {
                        const isEnabled = tierStatus.tier_level >= { core: 1, residual: 2, latent: 3 }[tier];

                        return (
                            <Card
                                key={tier}
                                withBorder
                                style={{
                                    borderColor: isEnabled ? tierColors[tier] : undefined,
                                    borderWidth: isEnabled ? 2 : 1,
                                }}
                            >
                                <Group justify="space-between" mb="xs">
                                    <Text fw={500}>
                                        Tier {({ core: 1, residual: 2, latent: 3 })[tier]}: {tierNames[tier]}
                                    </Text>
                                    <Badge color={isEnabled ? 'green' : 'gray'}>
                                        {isEnabled ? 'Enabled' : 'Not Enabled'}
                                    </Badge>
                                </Group>
                                <Text size="sm" c="dimmed">
                                    {tierDescriptions[tier]}
                                </Text>
                                {tierStatus.tier_history[tier] && (
                                    <Text size="xs" c="dimmed" mt="xs">
                                        Enabled: {new Date(tierStatus.tier_history[tier]!).toLocaleDateString()}
                                    </Text>
                                )}
                            </Card>
                        );
                    })}
                </Stack>

                {/* Global AI Defaults */}
                <Card withBorder>
                    <Stack gap="md">
                        <Text fw={500} size="lg">
                            Global AI Defaults
                        </Text>
                        <Text size="sm" c="dimmed" mb="xs">
                            Default AI-enabled fields for new projects
                        </Text>
                        <List spacing="xs" size="sm">
                            {Object.entries(tierStatus.global_ai_defaults).map(([field, enabled]) => (
                                <List.Item key={field}>
                                    <Group gap="xs">
                                        <Text tt="capitalize">{field.replace(/_/g, ' ')}:</Text>
                                        <Badge size="sm" color={enabled ? 'green' : 'gray'}>
                                            {enabled ? 'Enabled' : 'Disabled'}
                                        </Badge>
                                    </Group>
                                </List.Item>
                            ))}
                        </List>
                    </Stack>
                </Card>
            </Stack>
        </Container>
    );
};

export default Settings;