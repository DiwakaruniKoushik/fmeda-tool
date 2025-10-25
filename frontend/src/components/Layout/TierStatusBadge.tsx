/**
 * Badge showing current tier status
 */

import { Badge, Loader } from '@mantine/core';
import { useTierStatus } from '@/hooks';

export const TierStatusBadge = () => {
    const { tierStatus, loading } = useTierStatus();

    if (loading || !tierStatus) {
        return <Loader size="sm" />;
    }

    const tierColors = {
        core: 'blue',
        residual: 'cyan',
        latent: 'teal',
    };

    const tierLabels = {
        core: 'Tier 1: Core',
        residual: 'Tier 2: Residual',
        latent: 'Tier 3: Latent',
    };

    return (
        <Badge
            size="lg"
            variant="light"
            color={tierColors[tierStatus.current_tier]}
        >
            {tierLabels[tierStatus.current_tier]}
        </Badge>
    );
};