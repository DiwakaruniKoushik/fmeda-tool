/**
 * Component Configuration Modal
 * Handles both automatic FIT calculation and manual FIT entry
 * Auto-populates values from parsed netlist
 */

import { useState, useEffect } from 'react';
import {
    Modal,
    Stack,
    Text,
    Button,
    Group,
    Alert,
    NumberInput,
    Select,
    Checkbox,
    Badge,
    Divider,
    Loader,
    Center,
    Card,
    Table,
    TextInput,
} from '@mantine/core';
import { useForm } from '@mantine/form';
import { notifications } from '@mantine/notifications';
import { IconAlertCircle, IconCalculator, IconCheck, IconInfoCircle } from '@tabler/icons-react';
import { Project, Component, MIL217FStyle, MIL217FStyleDetail } from '@/types';
import * as mil217fApi from '@/api/mil217f';
import * as componentsApi from '@/api/components';
import { formatFitRate } from '@/utils/formatting';

interface ComponentConfigModalProps {
    opened: boolean;
    onClose: () => void;
    project: Project;
    component: Component;
    onComponentUpdated: () => void;
}

const ComponentConfigModal = ({
    opened,
    onClose,
    project,
    component,
    onComponentUpdated,
}: ComponentConfigModalProps) => {
    // State
    const [loading, setLoading] = useState(false);
    const [saving, setSaving] = useState(false);
    const [styles, setStyles] = useState<MIL217FStyle[]>([]);
    const [selectedStyleDetail, setSelectedStyleDetail] = useState<MIL217FStyleDetail | null>(null);
    const [calculatedFit, setCalculatedFit] = useState<number | null>(component.fit_rate);
    const [calculationBreakdown, setCalculationBreakdown] = useState<any[]>([]);
    const [useManualFit, setUseManualFit] = useState(false);
    const [projectConfig, setProjectConfig] = useState<any>(null);
    const [subcircuitDescription, setSubcircuitDescription] = useState(component.subcircuit_description || '');
    const [existingCalculation, setExistingCalculation] = useState<any>(null);

    /**
     * Helper: Resolve "MIL-SPEC" to first "MIL-*" quality grade
     * Mirrors backend logic in mil217f_service.py
     */
    const resolveMilSpecQuality = (qualityGrades: string[]): string | null => {
        // Find first quality grade that starts with "MIL-" but is not exactly "MIL-SPEC"
        for (const grade of qualityGrades) {
            if (grade.startsWith('MIL-') && grade !== 'MIL-SPEC') {
                return grade;
            }
        }
        return null;
    };

    // Check if component type is supported
    const isSupportedType = ['resistor', 'capacitor', 'inductor', 'bjt', 'mosfet', 'jfet', 'diode'].includes(
        component.type
    );

    // Get component value from netlist
    const getComponentValue = () => {
        if (component.type === 'resistor') {
            return component.value;
        } else if (component.type === 'capacitor') {
            return component.value;
        } else if (component.type === 'inductor') {
            return component.value;
        }
        return null;
    };

    const componentValue = getComponentValue();

    // Forms
    const autoForm = useForm({
        initialValues: {
            style_code: '',
            ambient_temperature: 25,
            operating_power: 0,
            rated_power: 0,
            operating_voltage: 0,
            rated_voltage: 0,
            quality: '',
        },
    });

    const manualForm = useForm({
        initialValues: {
            manual_fit: component.fit_rate || 0,
        },
        validate: {
            manual_fit: (value) => (value > 0 ? null : 'FIT rate must be greater than 0'),
        },
    });

    /**
     * Handle toggling between manual and calculated FIT
     */
    const handleToggleFitSource = async (useManual: boolean) => {
        // Optimistically update UI
        setUseManualFit(useManual);

        // If component doesn't have a FIT rate yet, just toggle locally
        if (!component.fit_rate) {
            return;
        }

        try {
            const newSource = useManual ? 'manual' : 'calculated';

            const response = await mil217fApi.toggleFitSource(
                project.id,
                component.id,
                { source: newSource }
            );

            // Update the displayed FIT rate based on the response
            setCalculatedFit(response.fit_rate);

            notifications.show({
                title: 'Source Switched',
                message: `Now using ${newSource} FIT rate: ${formatFitRate(response.fit_rate)}`,
                color: 'blue',
            });

            // Don't call onComponentUpdated() - keep modal open!
        } catch (error: any) {
            // Revert UI on error
            setUseManualFit(!useManual);

            notifications.show({
                title: 'Error',
                message: error.detail || 'Failed to toggle FIT source',
                color: 'red',
            });
        }
    };

    /**
     * Load style details when style is selected
     */
    const loadStyleDetail = async (styleCode: string) => {
        setLoading(true);
        try {
            const detail = await mil217fApi.getStyleDetail(styleCode);
            setSelectedStyleDetail(detail);
            // Quality resolution will happen automatically via the useEffect below
        } catch (error: any) {
            notifications.show({
                title: 'Error',
                message: error.detail || 'Failed to load style details',
                color: 'red',
            });
        } finally {
            setLoading(false);
        }
    };

    /**
     * NEW: Auto-resolve MIL-SPEC quality when style is loaded
     * This ensures MIL-SPEC gets resolved whenever style details are available
     */
    useEffect(() => {
        const currentQuality = autoForm.values.quality;

        // Only resolve if quality is exactly "MIL-SPEC" and we have style details
        if (currentQuality === 'MIL-SPEC' && selectedStyleDetail?.quality_grades) {
            const resolved = resolveMilSpecQuality(selectedStyleDetail.quality_grades);

            if (resolved) {
                console.log(`Auto-resolving MIL-SPEC to ${resolved} for style ${selectedStyleDetail.style_code}`);
                autoForm.setFieldValue('quality', resolved);
            } else {
                console.warn(`Style ${selectedStyleDetail.style_code} has no MIL-* quality grades`);
                // Clear the invalid MIL-SPEC value so user must select manually
                autoForm.setFieldValue('quality', '');
            }
        }
    }, [selectedStyleDetail, autoForm.values.quality]);

    /**
     * Fetch project config, styles, and previous configuration
     */
    useEffect(() => {
        const fetchData = async () => {
            if (!isSupportedType || project.reliability_standard !== 'MIL_HDBK_217F') {
                return;
            }

            setLoading(true);
            try {
                // Step 1: Fetch project config for defaults
                let projectConfigData = null;
                try {
                    const configResponse = await mil217fApi.getMil217fConfig(project.id);
                    projectConfigData = configResponse.config;
                    setProjectConfig(configResponse.config);
                } catch (error: any) {
                    console.log('No project config yet');
                }

                // Step 2: Fetch available styles
                const response = await mil217fApi.getStyles(component.type);
                setStyles(response.styles);

                // Step 3: Check if component has existing calculation
                let hasExistingCalculation = false;

                if (component.fit_rate) {
                    try {
                        const calcDetail = await mil217fApi.getCalculationDetail(project.id, component.id);

                        if (calcDetail.calculation) {
                            hasExistingCalculation = true;
                            setExistingCalculation(calcDetail.calculation);

                            const userInputs = calcDetail.calculation.user_inputs;
                            const fitResults = calcDetail.calculation.fit_results;

                            // Set style code and load its details
                            if (calcDetail.calculation.style_code) {
                                autoForm.setFieldValue('style_code', calcDetail.calculation.style_code);
                                await loadStyleDetail(calcDetail.calculation.style_code);
                            }

                            // Set ALL user input fields from existing calculation
                            // This includes the ACTUAL quality grade used (e.g., "MIL-R-11" not "MIL-SPEC")
                            Object.keys(userInputs).forEach((key) => {
                                if (userInputs[key] !== null && userInputs[key] !== undefined) {
                                    autoForm.setFieldValue(key, userInputs[key]);
                                }
                            });

                            // Set FIT value and source based on backend state
                            setCalculatedFit(fitResults.active_fit);

                            if (fitResults.source === 'manual') {
                                setUseManualFit(true);
                                manualForm.setFieldValue('manual_fit', fitResults.manual_fit || fitResults.active_fit);
                                if (fitResults.calculated_fit !== null) {
                                    setCalculationBreakdown([]);
                                }
                            } else if (fitResults.source === 'calculated') {
                                setUseManualFit(false);
                                setCalculatedFit(fitResults.calculated_fit);
                                if (fitResults.manual_fit !== null) {
                                    manualForm.setFieldValue('manual_fit', fitResults.manual_fit);
                                }
                            }
                        }
                    } catch (error: any) {
                        if (error.status_code !== 404) {
                            console.error('Error fetching previous config:', error);
                        }
                    }
                }

                // Step 4: Pre-select style from component.subtype if available
                if (!hasExistingCalculation) {
                    const currentStyle = response.styles.find((s) => s.style_code === component.subtype);
                    if (currentStyle) {
                        autoForm.setFieldValue('style_code', currentStyle.style_code);
                        await loadStyleDetail(currentStyle.style_code);
                    }
                }

                // Step 5: Set quality from project config
                // If it's MIL-SPEC, the auto-resolve useEffect will handle it
                if (!hasExistingCalculation && projectConfigData) {
                    const defaultQuality = projectConfigData.default_quality;
                    autoForm.setFieldValue('quality', defaultQuality);
                    console.log(`Set quality to project default: ${defaultQuality}`);
                }

            } catch (error: any) {
                notifications.show({
                    title: 'Error',
                    message: error.detail || 'Failed to load configuration',
                    color: 'red',
                });
            } finally {
                setLoading(false);
            }
        };

        if (opened) {
            fetchData();
        }
    }, [opened, component.type, component.id, component.fit_rate, isSupportedType, project.reliability_standard]);

    /**
     * Handle automatic configuration submission
     */
    const handleAutoConfigure = async (values: any) => {
        setSaving(true);
        try {
            const configData = {
                ...values,
                environment: projectConfig?.environment,
            };

            const response = await mil217fApi.configureComponent(project.id, component.id, configData);

            setCalculatedFit(response.fit_rate);
            setCalculationBreakdown(response.breakdown);

            notifications.show({
                title: 'Success',
                message: `FIT rate calculated: ${formatFitRate(response.fit_rate)}`,
                color: 'green',
            });

            onComponentUpdated();
        } catch (error: any) {
            notifications.show({
                title: 'Configuration Error',
                message: error.detail || 'Failed to configure component',
                color: 'red',
            });
        } finally {
            setSaving(false);
        }
    };

    /**
 * Handle manual FIT submission
 */
    const handleManualFit = async (values: any) => {
        setSaving(true);
        try {
            // Save subcircuit description if applicable (INDIVIDUAL UPDATE)
            if (component.type === 'subcircuit' && component.model && subcircuitDescription.trim()) {
                try {
                    // ✨ CHANGED: Use individual component endpoint instead of bulk model endpoint
                    await componentsApi.updateComponentSubcircuitDescription(
                        project.id,
                        component.id,
                        subcircuitDescription.trim()
                    );

                    notifications.show({
                        title: 'Description Saved',
                        message: `Description updated for ${component.name}`,
                        color: 'blue',
                    });
                } catch (error: any) {
                    console.error('Failed to update subcircuit description:', error);
                    notifications.show({
                        title: 'Warning',
                        message: 'Failed to save description, but will continue with FIT update',
                        color: 'yellow',
                    });
                }
            }

            // Then save manual FIT (already individual update)
            await mil217fApi.setManualFit(project.id, component.id, {
                manual_fit: values.manual_fit,
            });

            notifications.show({
                title: 'Success',
                message: 'Manual FIT rate saved successfully',
                color: 'green',
            });

            onComponentUpdated();
            onClose();
        } catch (error: any) {
            notifications.show({
                title: 'Error',
                message: error.detail || 'Failed to save manual FIT',
                color: 'red',
            });
        } finally {
            setSaving(false);
        }
    };

    // Render unsupported component type
    if (!isSupportedType || project.reliability_standard !== 'MIL_HDBK_217F') {
        return (
            <Modal opened={opened} onClose={onClose} title={`Configure ${component.name}`} size="md">
                <form onSubmit={manualForm.onSubmit(handleManualFit)}>
                    <Stack gap="md">
                        <Alert icon={<IconAlertCircle size={16} />} color="yellow" title="Manual Configuration Required">
                            <Text size="sm">
                                This component type (<strong>{component.type}</strong>) does not have automatic FIT calculation
                                support. Please enter a manual FIT rate from vendor datasheets or other sources.
                            </Text>
                        </Alert>

                        {component.type === 'subcircuit' && component.model && (
                            <>
                                <Alert icon={<IconInfoCircle size={16} />} color="blue" variant="light">
                                    <Text size="sm">
                                        Subcircuit Model: <strong>{component.model}</strong>
                                    </Text>
                                    <Text size="sm" mt={4}>
                                        Changes made here will only affect <strong>{component.name}</strong>.
                                    </Text>
                                    <Text size="sm" c="dimmed" mt={4}>
                                        To update all subcircuits with this model at once, use the Bulk FIT Calculator.
                                    </Text>
                                </Alert>

                                <TextInput
                                    label="Subcircuit Description"
                                    description={`Describe what this ${component.model} subcircuit represents`}
                                    placeholder="e.g., Operational Amplifier - TL081"
                                    required
                                    value={subcircuitDescription}
                                    onChange={(e) => setSubcircuitDescription(e.currentTarget.value)}
                                />

                                <Divider />
                            </>
                        )}

                        <NumberInput
                            label="Manual FIT Rate"
                            description="Failures in Time (failures per 1 billion hours)"
                            placeholder="0.00001"
                            required
                            min={0}
                            step={0.000001}
                            decimalScale={8}
                            {...manualForm.getInputProps('manual_fit')}
                        />

                        <Group justify="flex-end" mt="md">
                            <Button variant="subtle" onClick={onClose}>
                                Cancel
                            </Button>
                            <Button type="submit" loading={saving} leftSection={<IconCheck size={16} />}>
                                Save Manual FIT
                            </Button>
                        </Group>
                    </Stack>
                </form>
            </Modal>
        );
    }

    // Render supported component
    return (
        <Modal opened={opened} onClose={onClose} title={`Configure ${component.name}`} size="lg">
            <Stack gap="md">
                <Group gap="md">
                    <Badge>{component.type}</Badge>
                    {componentValue !== null && (
                        <Text size="sm" c="dimmed">
                            Value: {componentValue} {component.unit}
                        </Text>
                    )}
                    {component.fit_rate && (
                        <Text size="sm" fw={500}>
                            Current FIT: {formatFitRate(component.fit_rate)}
                        </Text>
                    )}
                </Group>

                {componentValue !== null && (
                    <Alert icon={<IconInfoCircle size={16} />} color="blue">
                        <Text size="sm">
                            Component value from netlist: <strong>{componentValue} {component.unit}</strong>
                            <br />
                            This value is automatically used in calculations.
                        </Text>
                    </Alert>
                )}

                <Divider />

                <Checkbox
                    label="Use manual FIT rate instead of automatic calculation"
                    checked={useManualFit}
                    onChange={(e) => handleToggleFitSource(e.currentTarget.checked)}
                />

                {useManualFit ? (
                    <form onSubmit={manualForm.onSubmit(handleManualFit)}>
                        <Stack gap="md">
                            {component.type === 'subcircuit' && component.model && (
                                <>
                                    <Alert icon={<IconInfoCircle size={16} />} color="blue" variant="light">
                                        <Text size="sm">
                                            Subcircuit Model: <strong>{component.model}</strong>
                                        </Text>
                                        <Text size="sm" mt={4}>
                                            The description you provide will apply to all subcircuits with this model.
                                        </Text>
                                    </Alert>

                                    <TextInput
                                        label="Subcircuit Description"
                                        description={`Describe what this ${component.model} subcircuit represents`}
                                        placeholder="e.g., Operational Amplifier - TL081"
                                        required
                                        value={subcircuitDescription}
                                        onChange={(e) => setSubcircuitDescription(e.currentTarget.value)}
                                    />

                                    <Divider />
                                </>
                            )}

                            <NumberInput
                                label="Manual FIT Rate"
                                description="Failures in Time (failures per 1 billion hours)"
                                placeholder="0.00001"
                                required
                                min={0}
                                step={0.000001}
                                decimalScale={8}
                                {...manualForm.getInputProps('manual_fit')}
                            />

                            <Group justify="flex-end" mt="md">
                                <Button variant="subtle" onClick={onClose}>
                                    Cancel
                                </Button>
                                <Button type="submit" loading={saving} leftSection={<IconCheck size={16} />}>
                                    Save Manual FIT
                                </Button>
                            </Group>
                        </Stack>
                    </form>
                ) : (
                    <form onSubmit={autoForm.onSubmit(handleAutoConfigure)}>
                        <Stack gap="md">
                            {loading && (
                                <Center p="md">
                                    <Loader size="sm" />
                                </Center>
                            )}

                            {!loading && (
                                <>
                                    <Select
                                        label="MIL-217F Style"
                                        description="Component construction and specification"
                                        placeholder="Select a style"
                                        required
                                        data={styles.map((style) => ({
                                            value: style.style_code,
                                            label: `${style.style_code} - ${style.description}`,
                                        }))}
                                        {...autoForm.getInputProps('style_code')}
                                        onChange={(value) => {
                                            autoForm.setFieldValue('style_code', value || '');
                                            if (value) loadStyleDetail(value);
                                        }}
                                    />

                                    {selectedStyleDetail && (
                                        <Card withBorder p="md">
                                            <Stack gap="md">
                                                <Text size="sm" fw={500}>
                                                    Required Inputs
                                                </Text>

                                                {selectedStyleDetail.required_user_inputs
                                                    .filter((input) => {
                                                        if (input.name === 'resistance_value' && componentValue !== null) return false;
                                                        if (input.name === 'capacitance_value' && componentValue !== null) return false;
                                                        if (input.name === 'inductance_value' && componentValue !== null) return false;
                                                        if (input.name === 'quality') return false;
                                                        if (input.name === 'environment') return false;
                                                        return true;
                                                    })
                                                    .map((input) => (
                                                        <NumberInput
                                                            key={input.name}
                                                            label={`${input.symbol} - ${input.description}`}
                                                            description={`Unit: ${input.unit}`}
                                                            placeholder="0"
                                                            required
                                                            {...autoForm.getInputProps(input.name)}
                                                        />
                                                    ))}

                                                <Select
                                                    label="Quality Grade"
                                                    description={
                                                        existingCalculation?.user_inputs?.quality
                                                            ? `Currently using: ${existingCalculation.user_inputs.quality}`
                                                            : projectConfig?.default_quality === 'MIL-SPEC'
                                                                ? `Default from project: MIL-SPEC (will use first MIL-* grade for this style)`
                                                                : projectConfig
                                                                    ? `Default from project: ${projectConfig.default_quality}`
                                                                    : 'Component quality level'
                                                    }
                                                    placeholder="Select quality"
                                                    required
                                                    data={
                                                        selectedStyleDetail.quality_grades?.map((q) => ({
                                                            value: q,
                                                            label: q,
                                                        })) || []
                                                    }
                                                    {...autoForm.getInputProps('quality')}
                                                />
                                            </Stack>
                                        </Card>
                                    )}

                                    {calculatedFit !== null && (
                                        <Alert icon={<IconCalculator size={16} />} color="green" title="Calculation Complete">
                                            <Stack gap="sm">
                                                <Text size="sm" fw={500}>
                                                    Calculated FIT Rate: {formatFitRate(calculatedFit)}
                                                </Text>
                                                {calculationBreakdown.length > 0 && (
                                                    <Card withBorder p="xs">
                                                        <Text size="xs" fw={500} mb="xs">
                                                            Calculation Breakdown:
                                                        </Text>
                                                        <Table fontSize="xs">
                                                            <Table.Tbody>
                                                                {calculationBreakdown.map((step, idx) => (
                                                                    <Table.Tr key={idx}>
                                                                        <Table.Td>{step.name}</Table.Td>
                                                                        <Table.Td ta="right">{step.value}</Table.Td>
                                                                    </Table.Tr>
                                                                ))}
                                                            </Table.Tbody>
                                                        </Table>
                                                    </Card>
                                                )}
                                            </Stack>
                                        </Alert>
                                    )}

                                    <Group justify="flex-end" mt="md">
                                        <Button variant="subtle" onClick={onClose}>
                                            Cancel
                                        </Button>
                                        <Button
                                            type="submit"
                                            loading={saving}
                                            disabled={!selectedStyleDetail}
                                            leftSection={<IconCalculator size={16} />}
                                        >
                                            Calculate FIT
                                        </Button>
                                    </Group>
                                </>
                            )}
                        </Stack>
                    </form>
                )}
            </Stack>
        </Modal>
    );
};

export default ComponentConfigModal;