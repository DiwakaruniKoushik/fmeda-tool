import {
    Stack,
    Title,
    Text,
    Card,
    Badge,
    Group,
    List,
    Alert,
    Divider,
    ThemeIcon,
} from '@mantine/core';
import { IconCheck, IconX, IconInfoCircle } from '@tabler/icons-react';
import { useTierStatus } from '../hooks/useTierStatus';
import { formatDate } from '../utils/helpers';
import { TIERS } from '../utils/constants';

function Settings() {
    const { tierStatus, tierInfo, tierLevel } = useTierStatus();

    if (!tierStatus || !tierInfo) {
        return <Text>Loading...</Text>;
    }

    return (
        <Stack gap="lg">
            <div>
                <Title order={1}>Settings</Title>
                <Text c="dimmed" size="sm">
                    System configuration and tier information
                </Text>
            </div>

            {/* Current Tier Card */}
            <Card padding="xl" withBorder>
                <Stack gap="md">
                    <Group justify="space-between">
                        <div>
                            <Text size="sm" c="dimmed" mb="xs">
                                Current Product Tier
                            </Text>
                            <Group>
                                <Title order={2}>{tierInfo.displayName}</Title>
                                <Badge size="xl" color={tierInfo.color} variant="filled">
                                    Tier {tierLevel}
                                </Badge>
                            </Group>
                        </div>
                    </Group>

                    <Text size="sm" c="dimmed">
                        {tierInfo.description}
                    </Text>

                    <Divider />

                    <div>
                        <Text fw={500} mb="xs">
                            Enabled Features:
                        </Text>
                        <List
                            spacing="xs"
                            size="sm"
                            icon={
                                <ThemeIcon color="green" size={20} radius="xl">
                                    <IconCheck size={12} />
                                </ThemeIcon>
                            }
                        >
                            {tierInfo.features.map((feature, idx) => (
                                <List.Item key={idx}>{feature}</List.Item>
                            ))}
                        </List>
                    </div>

                    {tierInfo.notIncluded.length > 0 && (
                        <div>
                            <Text fw={500} mb="xs">
                                Not Included:
                            </Text>
                            <List
                                spacing="xs"
                                size="sm"
                                icon={
                                    <ThemeIcon color="gray" size={20} radius="xl">
                                        <IconX size={12} />
                                    </ThemeIcon>
                                }
                            >
                                {tierInfo.notIncluded.map((feature, idx) => (
                                    <List.Item key={idx}>{feature}</List.Item>
                                ))}
                            </List>
                        </div>
                    )}
                </Stack>
            </Card>

            {/* Tier History */}
            {tierStatus.tier_history && (
                <Card padding="lg" withBorder>
                    <Stack gap="md">
                        <Text fw={500} size="lg">
                            Tier History
                        </Text>

                        <div>
                            <Text size="sm" c="dimmed">
                                Residual Analysis Enabled At:
                            </Text>
                            <Text size="sm">
                                {tierStatus.tier_history.residual_enabled_at
                                    ? formatDate(tierStatus.tier_history.residual_enabled_at)
                                    : 'Not enabled'}
                            </Text>
                        </div>

                        <div>
                            <Text size="sm" c="dimmed">
                                Latent Analysis Enabled At:
                            </Text>
                            <Text size="sm">
                                {tierStatus.tier_history.latent_enabled_at
                                    ? formatDate(tierStatus.tier_history.latent_enabled_at)
                                    : 'Not enabled'}
                            </Text>
                        </div>
                    </Stack>
                </Card>
            )}

            {/* All Tiers Information */}
            <Card padding="lg" withBorder>
                <Stack gap="xl">
                    <div>
                        <Text fw={500} size="lg" mb="xs">
                            Available Product Tiers
                        </Text>
                        <Text size="sm" c="dimmed">
                            Learn about each tier's capabilities
                        </Text>
                    </div>

                    <Stack gap="lg">
                        {Object.values(TIERS).map((tier) => (
                            <Card
                                key={tier.name}
                                padding="md"
                                withBorder
                                style={{
                                    borderColor: tier.level === tierLevel ? tier.color : undefined,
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