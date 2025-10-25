/**
 * Custom hook for safety goals and mechanisms
 */

import { useState, useCallback } from 'react';
import { notifications } from '@mantine/notifications';
import {
    SafetyGoal,
    SafetyGoalCreate,
    SafetyMechanism,
    SafetyMechanismCreate,
    ApiError,
} from '@/types';
import * as safetyApi from '@/api/safety';

export const useSafety = (projectId: string) => {
    const [goals, setGoals] = useState<SafetyGoal[]>([]);
    const [mechanisms, setMechanisms] = useState<SafetyMechanism[]>([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<ApiError | null>(null);

    /**
     * Fetch safety goals
     */
    const fetchGoals = useCallback(async () => {
        if (!projectId) return;

        setLoading(true);
        setError(null);
        try {
            const data = await safetyApi.getSafetyGoals(projectId);
            setGoals(data);
            return data;
        } catch (err) {
            const apiError = err as ApiError;
            setError(apiError);
            throw err;
        } finally {
            setLoading(false);
        }
    }, [projectId]);

    /**
     * Create safety goal
     */
    const createGoal = useCallback(
        async (data: SafetyGoalCreate) => {
            setLoading(true);
            setError(null);
            try {
                const newGoal = await safetyApi.createSafetyGoal(projectId, data);
                setGoals((prev) => [...prev, newGoal]);
                notifications.show({
                    title: 'Success',
                    message: 'Safety goal created',
                    color: 'green',
                });
                return newGoal;
            } catch (err) {
                const apiError = err as ApiError;
                setError(apiError);
                notifications.show({
                    title: 'Error',
                    message: apiError.detail || 'Failed to create safety goal',
                    color: 'red',
                });
                throw err;
            } finally {
                setLoading(false);
            }
        },
        [projectId]
    );

    /**
     * Delete safety goal
     */
    const deleteGoal = useCallback(
        async (goalId: string) => {
            setLoading(true);
            setError(null);
            try {
                await safetyApi.deleteSafetyGoal(projectId, goalId);
                setGoals((prev) => prev.filter((g) => g.id !== goalId));
                notifications.show({
                    title: 'Success',
                    message: 'Safety goal deleted',
                    color: 'green',
                });
            } catch (err) {
                const apiError = err as ApiError;
                setError(apiError);
                notifications.show({
                    title: 'Error',
                    message: apiError.detail || 'Failed to delete safety goal',
                    color: 'red',
                });
                throw err;
            } finally {
                setLoading(false);
            }
        },
        [projectId]
    );

    /**
     * Fetch safety mechanisms
     */
    const fetchMechanisms = useCallback(async () => {
        if (!projectId) return;

        setLoading(true);
        setError(null);
        try {
            const data = await safetyApi.getSafetyMechanisms(projectId);
            setMechanisms(data);
            return data;
        } catch (err) {
            const apiError = err as ApiError;
            setError(apiError);
            throw err;
        } finally {
            setLoading(false);
        }
    }, [projectId]);

    /**
     * Create safety mechanism
     */
    const createMechanism = useCallback(
        async (data: SafetyMechanismCreate) => {
            setLoading(true);
            setError(null);
            try {
                const newMechanism = await safetyApi.createSafetyMechanism(projectId, data);
                setMechanisms((prev) => [...prev, newMechanism]);
                notifications.show({
                    title: 'Success',
                    message: 'Safety mechanism created',
                    color: 'green',
                });
                return newMechanism;
            } catch (err) {
                const apiError = err as ApiError;
                setError(apiError);
                notifications.show({
                    title: 'Error',
                    message: apiError.detail || 'Failed to create safety mechanism',
                    color: 'red',
                });
                throw err;
            } finally {
                setLoading(false);
            }
        },
        [projectId]
    );

    /**
     * Delete safety mechanism
     */
    const deleteMechanism = useCallback(
        async (mechanismId: string) => {
            setLoading(true);
            setError(null);
            try {
                await safetyApi.deleteSafetyMechanism(projectId, mechanismId);
                setMechanisms((prev) => prev.filter((m) => m.id !== mechanismId));
                notifications.show({
                    title: 'Success',
                    message: 'Safety mechanism deleted',
                    color: 'green',
                });
            } catch (err) {
                const apiError = err as ApiError;
                setError(apiError);
                notifications.show({
                    title: 'Error',
                    message: apiError.detail || 'Failed to delete safety mechanism',
                    color: 'red',
                });
                throw err;
            } finally {
                setLoading(false);
            }
        },
        [projectId]
    );

    return {
        goals,
        mechanisms,
        loading,
        error,
        fetchGoals,
        createGoal,
        deleteGoal,
        fetchMechanisms,
        createMechanism,
        deleteMechanism,
    };
};