/**
 * Custom hook for tier status management
 */

import { useState, useCallback, useEffect } from 'react';
import { TierStatus, ApiError } from '@/types';
import * as systemApi from '@/api/system';

export const useTierStatus = () => {
    const [tierStatus, setTierStatus] = useState<TierStatus | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<ApiError | null>(null);

    /**
     * Fetch tier status
     */
    const fetchTierStatus = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const data = await systemApi.getTierStatus();
            setTierStatus(data);
            return data;
        } catch (err) {
            const apiError = err as ApiError;
            setError(apiError);
            console.error('Failed to fetch tier status:', apiError);
            throw err;
        } finally {
            setLoading(false);
        }
    }, []);

    /**
     * Fetch on mount
     */
    useEffect(() => {
        fetchTierStatus();
    }, [fetchTierStatus]);

    return {
        tierStatus,
        loading,
        error,
        fetchTierStatus,
        // Convenience getters
        currentTier: tierStatus?.current_tier || 'core',
        features: tierStatus?.available_features,
        tierInfo: tierStatus?.tier_info,
    };
};