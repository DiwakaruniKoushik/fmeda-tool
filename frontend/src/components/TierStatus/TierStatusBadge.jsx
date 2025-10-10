import { Badge, Tooltip } from '@mantine/core';
import { useTierStatus } from '../../hooks/useTierStatus';

function TierStatusBadge() {
    const { tierInfo, tierLevel, loading } = useTierStatus();

    if (loading || !tierInfo) {
        return (
            <Badge variant="light" color="gray">
                Loading...
            </Badge>
        );
    }

    return (
        <Tooltip
            label={`${tierInfo.displayName} - ${tierInfo.description}`}
            multiline
            w={300}
            withArrow
        >
            <Badge
                variant="filled"
                color={tierInfo.color}
                size="lg"
                style={{ cursor: 'help' }}
            >
                Tier {tierLevel}: {tierInfo.displayName}
            </Badge>
        </Tooltip>
    );
}

export default TierStatusBadge;