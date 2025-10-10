import { Stack, Text, Button, ThemeIcon, Center } from '@mantine/core';
import { IconInbox } from '@tabler/icons-react';

/**
 * Reusable empty state component
 */
function EmptyState({
    icon: Icon = IconInbox,
    title = 'No data',
    description = 'There is nothing here yet',
    actionLabel = null,
    onAction = null,
    minHeight = 200,
}) {
    return (
        <Center style={{ minHeight }}>
            <Stack align="center" gap="md">
                <ThemeIcon size={60} radius="xl" variant="light" color="gray">
                    <Icon size={30} />
                </ThemeIcon>

                <Stack align="center" gap="xs">
                    <Text fw={500} size="lg" c="dimmed">
                        {title}
                    </Text>
                    <Text size="sm" c="dimmed" ta="center" maw={400}>
                        {description}
                    </Text>
                </Stack>

                {actionLabel && onAction && (
                    <Button onClick={onAction} variant="light" mt="xs">
                        {actionLabel}
                    </Button>
                )}
            </Stack>
        </Center>
    );
}

export default EmptyState;