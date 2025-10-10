import { useState } from 'react';
import { Stack, Button, Card, Text, Group, Badge, Alert } from '@mantine/core';
import { IconPlus, IconAlertCircle } from '@tabler/icons-react';
import SafetyMechanismForm from './SafetyMechanismForm';
import { LIMITS } from '../../utils/constants';

function SafetyMechanismsList({ projectId, mechanisms, onRefresh, tierLevel }) {
    const [showForm, setShowForm] = useState(false);
    const canAddMore = mechanisms.length < LIMITS.SAFETY_MECHANISMS.max;
    const isOptional = tierLevel === 1;

    return (
        <Stack gap="md">
            {isOptional && mechanisms.length > 0 && (
                <Alert icon={<IconAlertCircle size={16} />} color="blue" variant="light">
                    <Text size="sm">
                        You have {mechanisms.length} mechanism(s), but they won't be used in Tier 1 analysis.
                    </Text>
                </Alert>
            )}

            {mechanisms.length === 0 && !showForm && (
                <Card padding="lg" withBorder>
                    <Stack align="center" gap="sm">
                        <Text c="dimmed">No safety mechanisms defined yet</Text>
                        <Text size="sm" c="dimmed">
                            {isOptional
                                ? 'Safety mechanisms are optional in Tier 1 (not used in analysis)'
                                : 'Add 1-5 safety mechanisms for coverage analysis'
                            }
                        </Text>
                    </Stack>
                </Card>
            )}

            {mechanisms.map((mechanism) => (
                <Card key={mechanism.id} padding="md" withBorder>
                    <Stack gap="xs">
                        <Group justify="space-between">
                            <Text fw={500}>{mechanism.name}</Text>
                            <Badge variant="light" color="cyan">
                                Mechanism {mechanisms.indexOf(mechanism) + 1}
                            </Badge>
                        </Group>
                        <Text size="sm" c="dimmed">
                            {mechanism.description}
                        </Text>
                    </Stack>
                </Card>
            ))}

            {showForm ? (
                <SafetyMechanismForm
                    projectId={projectId}
                    onSuccess={() => {
                        setShowForm(false);
                        onRefresh();
                    }}
                    onCancel={() => setShowForm(false)}
                />
            ) : (
                canAddMore && (
                    <Button
                        leftSection={<IconPlus size={16} />}
                        variant="light"
                        color="cyan"
                        onClick={() => setShowForm(true)}
                    >
                        Add Safety Mechanism ({mechanisms.length}/{LIMITS.SAFETY_MECHANISMS.max})
                    </Button>
                )
            )}

            {!canAddMore && (
                <Text size="sm" c="dimmed" ta="center">
                    Maximum of {LIMITS.SAFETY_MECHANISMS.max} safety mechanisms reached
                </Text>
            )}
        </Stack>
    );
}

export default SafetyMechanismsList;