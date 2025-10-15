// frontend/src/components/ReliabilityStandards/MilHdbk/EnvironmentalFactorSelector.jsx

/**
 * EnvironmentalFactorSelector Component
 * 
 * Displays:
 * 1. Dropdown to select environmental factor (format: "Environment - Symbol")
 * 2. Button to view full table of environmental factors in a drawer
 * 
 * Auto-saves selection when changed.
 */

import { useState, useEffect } from 'react';
import { Stack, Select, Button, Loader, Alert, Text } from '@mantine/core';
import { IconAlertCircle, IconBook } from '@tabler/icons-react';
import { notifications } from '@mantine/notifications';
import milHdbkAPI from '../../../api/reliabilityStandards/milHdbk';
import EnvironmentalFactorsDrawer from './EnvironmentalFactorsDrawer';

function EnvironmentalFactorSelector({ project, onUpdate }) {
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [factors, setFactors] = useState([]);
    const [selectedFactorId, setSelectedFactorId] = useState(null);
    const [drawerOpen, setDrawerOpen] = useState(false);
    const [error, setError] = useState(null);

    // Fetch environmental factors and current config on mount
    useEffect(() => {
        fetchData();
    }, [project.id]);

    const fetchData = async () => {
        try {
            setLoading(true);
            setError(null);

            // Fetch all available environmental factors
            const factorsData = await milHdbkAPI.environmentalFactors.list();
            setFactors(factorsData);

            // Try to fetch existing project config
            try {
                const configData = await milHdbkAPI.projectConfig.get(project.id);
                setSelectedFactorId(configData.environmental_factor_id);
            } catch (configError) {
                // Config doesn't exist yet - that's okay
                if (configError.response?.status !== 404) {
                    console.error('Error fetching project config:', configError);
                }
            }
        } catch (err) {
            console.error('Failed to fetch environmental factors:', err);
            setError('Failed to load environmental factors');
        } finally {
            setLoading(false);
        }
    };

    const handleFactorChange = async (value) => {
        if (!value) return;

        try {
            setSaving(true);

            // Update project configuration with selected environmental factor
            await milHdbkAPI.projectConfig.update(project.id, value);

            setSelectedFactorId(value);

            notifications.show({
                title: 'Success',
                message: 'Environmental factor updated successfully',
                color: 'green',
            });

            // Call parent callback to refresh project data if needed
            if (onUpdate) {
                onUpdate();
            }
        } catch (err) {
            console.error('Failed to update environmental factor:', err);
            notifications.show({
                title: 'Error',
                message: err.response?.data?.detail || 'Failed to update environmental factor',
                color: 'red',
            });
        } finally {
            setSaving(false);
        }
    };

    if (loading) {
        return (
            <Stack align="center" gap="md" py="xl">
                <Loader size="sm" />
                <Text size="sm" c="dimmed">Loading environmental factors...</Text>
            </Stack>
        );
    }

    if (error) {
        return (
            <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">
                {error}
            </Alert>
        );
    }

    // Prepare select data: "Environment - Symbol" format
    const selectData = factors.map(factor => ({
        value: factor.id,
        label: `${factor.environment} - ${factor.symbol}`
    }));

    // Find selected factor details for displaying π_E value
    const selectedFactor = factors.find(f => f.id === selectedFactorId);

    return (
        <>
            <Stack gap="md">
                {/* Environment Factor Dropdown */}
                <Select
                    label="Operational Environment"
                    placeholder="Select environmental factor"
                    data={selectData}
                    value={selectedFactorId}
                    onChange={handleFactorChange}
                    disabled={saving}
                    searchable
                    required
                />

                {/* View All Button */}
                <Button
                    variant="light"
                    leftSection={<IconBook size={16} />}
                    onClick={() => setDrawerOpen(true)}
                    fullWidth
                >
                    View Environmental Symbols and Descriptions
                </Button>
            </Stack>

            {/* Drawer with full table */}
            <EnvironmentalFactorsDrawer
                opened={drawerOpen}
                onClose={() => setDrawerOpen(false)}
                factors={factors}
            />
        </>
    );
}

export default EnvironmentalFactorSelector;