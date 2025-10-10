import { useState } from 'react';
import { Stack, Button, Card, Text, Group, Badge } from '@mantine/core';
import { IconPlus } from '@tabler/icons-react';
import SafetyGoalForm from './SafetyGoalForm';
import { LIMITS } from '../../utils/constants';

function SafetyGoalsList({ projectId, goals, onRefresh }) {
    const [showForm, setShowForm] = useState(false);
    const canAddMore = goals.length < LIMITS.SAFETY_GOALS.max;

    return (
        <Stack gap="md">
            {goals.length === 0 && !showForm && (
                <Card padding="lg" withBorder>
                    <Stack align="center" gap="sm">
                        <Text c="dimmed">No safety goals defined yet</Text>
                        <Text size="sm" c="dimmed">
                            Add 1-3 safety goals to define what failures to prevent
                        </Text>
                    </Stack>
                </Card>
            )}

            {goals.map((goal) => (
                <Card key={goal.id} padding="md" withBorder>
                    <Stack gap="xs">
                        <Group justify="space-between">
                            <Text fw={500}>{goal.name}</Text>
                            <Badge variant="light" color="blue">
                                Goal {goals.indexOf(goal) + 1}
                            </Badge>
                        </Group>
                        <Text size="sm" c="dimmed">
                            {goal.description}
                        </Text>
                    </Stack>
                </Card>
            ))}

            {showForm ? (
                <SafetyGoalForm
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
                        onClick={() => setShowForm(true)}
                    >
                        Add Safety Goal ({goals.length}/{LIMITS.SAFETY_GOALS.max})
                    </Button>
                )
            )}

            {!canAddMore && (
                <Text size="sm" c="dimmed" ta="center">
                    Maximum of {LIMITS.SAFETY_GOALS.max} safety goals reached
                </Text>
            )}
        </Stack>
    );
}

export default SafetyGoalsList;