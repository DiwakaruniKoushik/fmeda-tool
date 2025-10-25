/**
 * Custom hook for handling reliability standard switching
 * Encapsulates the hot-swap functionality
 */

import { useState, useCallback } from 'react';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import { Text, Stack, List } from '@mantine/core';
import { ReliabilityStandard, SwitchStandardResponse, ApiError } from '@/types';
import * as projectsApi from '@/api/projects';

export const useStandardSwitch = () => {
    const [switching, setSwitching] = useState(false);
    const [lastSwitchResult, setLastSwitchResult] = useState<SwitchStandardResponse | null>(null);

    /**
     * Switch reliability standard with confirmation modal
     */
    const switchStandard = useCallback(
        async (
            projectId: string,
            currentStandard: ReliabilityStandard,
            newStandard: ReliabilityStandard,
            onSuccess?: (result: SwitchStandardResponse) => void
        ) => {
            // Show confirmation modal if standard already set
            if (currentStandard) {
                const confirmed = await new Promise<boolean>((resolve) => {
                    modals.openConfirmModal({
                        title: 'Switch Reliability Standard',
                        children: (
                            <Stack gap="md" >
                                <Text>
                                    Switch from<strong>{currentStandard}</strong> to{' '}
                                    < strong > {newStandard} </strong>?
                                </Text>
                                < Text size="sm" c="dimmed" >
                                    This will update component subtypes.Existing FIT calculations will be
                                    preserved where possible.
                                </Text>
                            </Stack>
                        ),
                        labels: { confirm: 'Switch Standard', cancel: 'Cancel' },
                        confirmProps: { color: 'blue' },
                        onConfirm: () => resolve(true),
                        onCancel: () => resolve(false),
                    });
                });

                if (!confirmed) return null;
            }

            setSwitching(true);
            try {
                const result = await projectsApi.switchReliabilityStandard(projectId, {
                    reliability_standard: newStandard,
                });

                setLastSwitchResult(result);

                // Show success notification
                notifications.show({
                    title: 'Standard Switched',
                    message: `Successfully switched to ${newStandard}. ${result.components_updated} component(s) updated.`,
                    color: 'green',
                });

                // Show warnings if any
                if (result.warnings.length > 0) {
                    modals.open({
                        title: 'Attention Required',
                        children: (
                            <Stack gap="md" >
                                <Text>The standard was switched successfully, but some components need attention: </Text>
                                < List size="sm" >
                                    {
                                        result.warnings.map((warning, idx) => (
                                            <List.Item key={idx} > {warning} </List.Item>
                                        ))
                                    }
                                </List>
                            </Stack>
                        ),
                    });
                }

                onSuccess?.(result);
                return result;
            } catch (err) {
                const apiError = err as ApiError;
                notifications.show({
                    title: 'Error',
                    message: apiError.detail || 'Failed to switch standard',
                    color: 'red',
                });
                throw err;
            } finally {
                setSwitching(false);
            }
        },
        []
    );

    return {
        switching,
        lastSwitchResult,
        switchStandard,
    };
};