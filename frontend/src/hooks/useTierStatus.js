import { useState, useEffect } from 'react';
import { systemAPI } from '../api/client';
import { getTierInfo } from '../utils/helpers';

/**
 * Custom hook to fetch and manage tier status
 */
export const useTierStatus = () => {
    const [tierStatus, setTierStatus] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const fetchTierStatus = async () => {
        try {
            setLoading(true);
            setError(null);
            const data = await systemAPI.getTierStatus();
            setTierStatus(data);
        } catch (err) {
            console.error('Error fetching tier status:', err);
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchTierStatus();
    }, []);

    // Get tier information with display data
    const tierInfo = tierStatus ? getTierInfo(tierStatus.current_tier) : null;

    return {
        tierStatus,
        tierInfo,
        tierLevel: tierStatus?.tier_level || 1,
        loading,
        error,
        refresh: fetchTierStatus,
    };
};