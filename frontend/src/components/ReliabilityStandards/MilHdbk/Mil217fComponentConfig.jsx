// frontend/src/components/ReliabilityStandards/MilHdbk/Mil217fComponentConfig.jsx

/**
 * Mil217fComponentConfig Component
 * 
 * Enhanced component configuration for MIL-HDBK-217F projects.
 * Features family-based grouping and batch FIT calculations.
 */

import { useState, useEffect } from 'react';
import {
    Stack,
    Text,
    Button,
    Group,
    Card,
    Table,
    Badge,
    ActionIcon,
    Alert,
    ScrollArea,
    Select,
    Tooltip,
    NumberInput,
    Menu,
    Loader,
    Collapse,
    Title,
} from '@mantine/core';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import {
    IconCalculator,
    IconEdit,
    IconLock,
    IconLockOpen,
    IconAlertCircle,
    IconCheck,
    IconChevronDown,
    IconChevronRight,
    IconSettings,
    IconBolt,
    IconInfoCircle,
    IconListDetails,
} from '@tabler/icons-react';
import { mil217fAPI } from '../../../api/reliabilityStandards/mil217f';

// Component types that don't support automated FIT calculation
const NON_CALCULABLE_TYPES = ['voltage_source', 'subcircuit', 'current_source'];


function Mil217fComponentConfig({ projectId, components, onRefresh }) {
    // State
    const [families, setFamilies] = useState([]);
    const [loadingFamilies, setLoadingFamilies] = useState(true);
    const [expandedFamilies, setExpandedFamilies] = useState(new Set());
    const [calculating, setCalculating] = useState(new Set());
    const [resistorSubtypes, setResistorSubtypes] = useState([]);

    /**
     * Get the effective subtype name for a component
     */
    const getSubtypeName = (component, family) => {
        let subtypeId = null;

        // Component override takes priority
        if (component.mil217f_subtype_override_id) {
            subtypeId = component.mil217f_subtype_override_id;
        }
        // Otherwise use family subtype
        else if (family?.mil217f_subtype_id) {
            subtypeId = family.mil217f_subtype_id;
        }

        if (!subtypeId) return null;

        // Look up subtype name from loaded subtypes
        const subtype = resistorSubtypes.find(st => st.id === subtypeId);
        return subtype?.subtype_name || null;
    };

    // Load families and subtypes on mount
    useEffect(() => {
        if (projectId && components.length > 0) {
            initializeFamilies();
            loadResistorSubtypes();
        }
    }, [projectId, components.length]);

    /**
     * Load resistor subtype definitions
     */
    const loadResistorSubtypes = async () => {
        try {
            const data = await mil217fAPI.componentDefinitions.list('resistor');
            setResistorSubtypes(data.subtypes || []);
        } catch (error) {
            console.error('Failed to load resistor subtypes:', error);
        }
    };

    /**
     * Initialize families - auto-create if needed
     */
    const initializeFamilies = async () => {
        try {
            setLoadingFamilies(true);

            // Try to get existing families
            let familyData = await mil217fAPI.family.listForProject(projectId);

            // If no families exist, auto-create them
            if (!familyData.families || familyData.families.length === 0) {
                console.log('No families found, auto-creating...');
                familyData = await mil217fAPI.family.autoCreate(projectId);

                notifications.show({
                    title: 'Families Created',
                    message: `Created ${familyData.total_families} component families`,
                    color: 'blue',
                    icon: <IconCheck size={16} />,
                });

                // Refresh components to get updated family_id
                if (onRefresh) {
                    await onRefresh();
                }
            }

            setFamilies(familyData.families || []);
        } catch (error) {
            console.error('Failed to initialize families:', error);
            notifications.show({
                title: 'Error',
                message: 'Failed to load component families',
                color: 'red',
                icon: <IconAlertCircle size={16} />,
            });
        } finally {
            setLoadingFamilies(false);
        }
    };

    /**
     * Toggle family expansion
     */
    const toggleFamily = (pattern) => {
        const newExpanded = new Set(expandedFamilies);
        if (newExpanded.has(pattern)) {
            newExpanded.delete(pattern);
        } else {
            newExpanded.add(pattern);
        }
        setExpandedFamilies(newExpanded);
    };

    /**
     * Get components for a family (with pattern fallback)
     */
    const getComponentsInFamily = (family) => {
        if (!family) return [];

        // Try by family_id first
        let familyComps = components.filter(c => c.family_id === family.family_id);

        // Fall back to pattern matching if no family_id matches
        if (familyComps.length === 0 && family.pattern) {
            const prefix = family.pattern.replace('*', '').toUpperCase();
            familyComps = components.filter(c => {
                if (!c.name) return false;
                const match = c.name.match(/^([A-Za-z]+)/);
                return match && match[1].toUpperCase().charAt(0) === prefix.charAt(0);
            });
        }

        return familyComps;
    };

    /**
     * Check if component type supports calculation
     */
    const isCalculable = (component) => {
        return !NON_CALCULABLE_TYPES.includes(component.type);
    };

    /**
     * Calculate FIT for a component
     */
    const calculateComponentFit = async (component) => {
        try {
            setCalculating(prev => new Set(prev).add(component.id));

            const result = await mil217fAPI.calculation.calculate(component.id);

            if (result.success) {
                notifications.show({
                    title: 'FIT Calculated',
                    message: `${component.name}: ${result.fit_value?.toExponential(2)} FIT`,
                    color: 'green',
                    icon: <IconCheck size={16} />,
                });

                // Refresh to show updated values
                if (onRefresh) {
                    await onRefresh();
                }
            } else {
                // Handle missing parameters
                if (result.missing_parameters && result.missing_parameters.length > 0) {
                    openMissingParametersDialog(component, result.missing_parameters);
                } else {
                    throw new Error(result.errors?.join(', ') || 'Calculation failed');
                }
            }
        } catch (error) {
            console.error('Calculation error:', error);

            const errorMessage = error.response?.data?.detail || error.message || 'Failed to calculate FIT';

            notifications.show({
                title: 'Calculation Failed',
                message: errorMessage,
                color: 'red',
                icon: <IconAlertCircle size={16} />,
                autoClose: 5000,
            });
        } finally {
            setCalculating(prev => {
                const newSet = new Set(prev);
                newSet.delete(component.id);
                return newSet;
            });
        }
    };

    /**
     * Open subtype selector dialog
     */
    const openSubtypeSelector = (component, family) => {
        modals.open({
            title: `Select Subtype - ${component.name}`,
            size: 'lg',
            children: (
                <SubtypeSelectorForm
                    component={component}
                    family={family}
                    subtypes={resistorSubtypes}
                    onSubmit={async (subtypeId, applyTo) => {
                        try {
                            await mil217fAPI.component.updateSubtype(component.id, subtypeId, applyTo);

                            notifications.show({
                                title: 'Subtype Updated',
                                message: `Updated subtype for ${applyTo === 'family' ? 'family' : component.name}`,
                                color: 'green',
                                icon: <IconCheck size={16} />,
                            });

                            modals.closeAll();
                            if (onRefresh) await onRefresh();
                        } catch (error) {
                            notifications.show({
                                title: 'Failed to Update Subtype',
                                message: error.response?.data?.detail || error.message,
                                color: 'red',
                            });
                        }
                    }}
                    onCancel={() => modals.closeAll()}
                />
            ),
        });
    };

    /**
     * Open missing parameters dialog
     */
    const openMissingParametersDialog = (component, missingParams) => {
        modals.open({
            title: `Missing Parameters - ${component.name}`,
            size: 'lg',
            children: (
                <MissingParametersForm
                    component={component}
                    missingParameters={missingParams}
                    onSubmit={async (params) => {
                        try {
                            await mil217fAPI.component.updateParameters(component.id, params);
                            modals.closeAll();
                            await calculateComponentFit(component);
                        } catch (error) {
                            notifications.show({
                                title: 'Failed to Save Parameters',
                                message: error.response?.data?.detail || error.message,
                                color: 'red',
                            });
                        }
                    }}
                    onCancel={() => modals.closeAll()}
                />
            ),
        });
    };

    /**
     * Open manual FIT dialog
     */
    const openManualFitDialog = (component) => {
        const currentFit = component.mil217f_manual_fit || component.mil217f_calculated_fit;

        modals.open({
            title: `Set Manual FIT - ${component.name}`,
            size: 'md',
            children: (
                <ManualFitForm
                    component={component}
                    currentFit={currentFit}
                    onSubmit={async (manualFit) => {
                        try {
                            await mil217fAPI.manualFit.set(component.id, manualFit);

                            notifications.show({
                                title: 'Manual FIT Set',
                                message: `${component.name}: ${Number(manualFit).toExponential(2)} FIT`,
                                color: 'green',
                                icon: <IconLock size={16} />,
                            });

                            modals.closeAll();
                            if (onRefresh) await onRefresh();
                        } catch (error) {
                            notifications.show({
                                title: 'Failed to Set Manual FIT',
                                message: error.response?.data?.detail || error.message,
                                color: 'red',
                            });
                        }
                    }}
                    onCancel={() => modals.closeAll()}
                />
            ),
        });
    };

    /**
     * Clear manual FIT override
     */
    const clearManualFit = async (component) => {
        try {
            await mil217fAPI.manualFit.clear(component.id);

            notifications.show({
                title: 'Manual Override Cleared',
                message: `${component.name} will now use calculated FIT`,
                color: 'blue',
                icon: <IconLockOpen size={16} />,
            });

            if (onRefresh) await onRefresh();
        } catch (error) {
            notifications.show({
                title: 'Failed to Clear Override',
                message: error.response?.data?.detail || error.message,
                color: 'red',
            });
        }
    };

    /**
     * Open edit parameters dialog
     */
    const openEditParametersDialog = (component) => {
        modals.open({
            title: `Edit Parameters - ${component.name}`,
            size: 'lg',
            children: (
                <EditParametersForm
                    component={component}
                    onSubmit={async (params) => {
                        try {
                            await mil217fAPI.component.updateParameters(component.id, params);

                            notifications.show({
                                title: 'Parameters Updated',
                                message: `Updated parameters for ${component.name}`,
                                color: 'green',
                                icon: <IconCheck size={16} />,
                            });

                            modals.closeAll();
                            if (onRefresh) await onRefresh();
                        } catch (error) {
                            notifications.show({
                                title: 'Failed to Update Parameters',
                                message: error.response?.data?.detail || error.message,
                                color: 'red',
                            });
                        }
                    }}
                    onCancel={() => modals.closeAll()}
                />
            ),
        });
    };

    /**
     * Render component row
     */
    const renderComponentRow = (component) => {
        const isCalculating = calculating.has(component.id);
        const hasManualFit = component.mil217f_manual_fit !== null && component.mil217f_manual_fit !== undefined;
        const effectiveFit = hasManualFit
            ? component.mil217f_manual_fit
            : component.mil217f_calculated_fit;

        const canCalculate = isCalculable(component);

        return (
            <Table.Tr key={component.id}>
                <Table.Td>
                    <Group gap="xs">
                        <Text fw={500} size="sm">{component.name}</Text>
                        {hasManualFit && (
                            <Tooltip label="Manual FIT override">
                                <Badge size="xs" color="orange" leftSection={<IconLock size={10} />}>
                                    Manual
                                </Badge>
                            </Tooltip>
                        )}
                        {!canCalculate && (
                            <Tooltip label="Type not supported for automated calculation">
                                <Badge size="xs" color="gray">
                                    Manual only
                                </Badge>
                            </Tooltip>
                        )}
                    </Group>
                </Table.Td>
                <Table.Td>
                    <Text size="sm">{component.type}</Text>
                </Table.Td>
                <Table.Td>
                    {(() => {
                        // Find the family for this component
                        const componentFamily = families.find(f =>
                            getComponentsInFamily(f).some(c => c.id === component.id)
                        );
                        const subtypeName = getSubtypeName(component, componentFamily);

                        return subtypeName ? (
                            <Tooltip label={subtypeName} multiline w={300}>
                                <Text size="xs" lineClamp={1}>
                                    {subtypeName}
                                </Text>
                            </Tooltip>
                        ) : (
                            <Text size="xs" c="dimmed" fs="italic">Not configured</Text>
                        );
                    })()}
                </Table.Td>
                <Table.Td>
                    {effectiveFit ? (
                        <Text size="sm" fw={500}>
                            {parseFloat(effectiveFit).toExponential(2)} FIT
                        </Text>
                    ) : (
                        <Text size="sm" c="dimmed">Not calculated</Text>
                    )}
                </Table.Td>
                <Table.Td>
                    {component.mil217f_operating_power ? (
                        <Text size="sm">{parseFloat(component.mil217f_operating_power).toFixed(3)} W</Text>
                    ) : (
                        <Text size="sm" c="dimmed">-</Text>
                    )}
                </Table.Td>
                <Table.Td>
                    <Group gap="xs" justify="flex-end">
                        {/* Calculate Button - only for calculable types */}
                        {canCalculate && (
                            <Tooltip label={hasManualFit ? "Recalculate (override manual FIT)" : "Calculate FIT"}>
                                <ActionIcon
                                    variant="light"
                                    color="blue"
                                    onClick={() => calculateComponentFit(component)}
                                    loading={isCalculating}
                                    size="sm"
                                >
                                    <IconCalculator size={16} />
                                </ActionIcon>
                            </Tooltip>
                        )}

                        {/* Menu */}
                        <Menu shadow="md" width={220} position="bottom-end">
                            <Menu.Target>
                                <ActionIcon variant="light" color="gray" size="sm">
                                    <IconEdit size={16} />
                                </ActionIcon>
                            </Menu.Target>
                            <Menu.Dropdown>
                                {canCalculate && (
                                    <>
                                        <Menu.Item
                                            leftSection={<IconListDetails size={14} />}
                                            onClick={() => openSubtypeSelector(component, families.find(f =>
                                                getComponentsInFamily(f).some(c => c.id === component.id)
                                            ))}
                                        >
                                            Select Subtype
                                        </Menu.Item>
                                        <Menu.Item
                                            leftSection={<IconEdit size={14} />}
                                            onClick={() => openEditParametersDialog(component)}
                                        >
                                            Edit Parameters
                                        </Menu.Item>
                                        <Menu.Divider />
                                    </>
                                )}
                                <Menu.Item
                                    leftSection={<IconLock size={14} />}
                                    onClick={() => openManualFitDialog(component)}
                                >
                                    Set Manual FIT
                                </Menu.Item>
                                {hasManualFit && (
                                    <Menu.Item
                                        leftSection={<IconLockOpen size={14} />}
                                        color="orange"
                                        onClick={() => clearManualFit(component)}
                                    >
                                        Clear Manual Override
                                    </Menu.Item>
                                )}
                            </Menu.Dropdown>
                        </Menu>
                    </Group>
                </Table.Td>
            </Table.Tr>
        );
    };

    /**
     * Render family section
     */
    const renderFamily = (family) => {
        const familyComponents = getComponentsInFamily(family);
        const isExpanded = expandedFamilies.has(family.pattern);

        const configuredCount = familyComponents.filter(c =>
            c.mil217f_manual_fit || c.mil217f_calculated_fit
        ).length;

        const needsAttentionCount = familyComponents.filter(c => c.needs_attention).length;

        return (
            <Stack key={family.pattern} gap="xs">
                {/* Family Header */}
                <Card withBorder p="sm" bg="gray.0">
                    <Group justify="space-between">
                        <Group gap="xs">
                            <ActionIcon
                                variant="subtle"
                                size="sm"
                                onClick={() => toggleFamily(family.pattern)}
                            >
                                {isExpanded ? <IconChevronDown size={16} /> : <IconChevronRight size={16} />}
                            </ActionIcon>

                            <Text fw={600} size="sm">{family.pattern}</Text>

                            <Badge size="sm" variant="light">
                                {familyComponents.length} components
                            </Badge>

                            {configuredCount > 0 && (
                                <Badge size="sm" color="green" variant="light">
                                    {configuredCount} with FIT
                                </Badge>
                            )}

                            {needsAttentionCount > 0 && (
                                <Badge size="sm" color="orange" variant="light">
                                    {needsAttentionCount} need attention
                                </Badge>
                            )}
                        </Group>

                        <Group gap="xs">
                            <Tooltip label="Configure family settings">
                                <ActionIcon
                                    variant="light"
                                    color="blue"
                                    size="sm"
                                    onClick={() => alert('Family configuration coming soon!')}
                                >
                                    <IconSettings size={14} />
                                </ActionIcon>
                            </Tooltip>

                            <Tooltip label="Calculate all in family">
                                <ActionIcon
                                    variant="light"
                                    color="green"
                                    size="sm"
                                    onClick={() => alert('Batch calculation coming soon!')}
                                >
                                    <IconBolt size={14} />
                                </ActionIcon>
                            </Tooltip>
                        </Group>
                    </Group>
                </Card>

                {/* Family Components Table */}
                <Collapse in={isExpanded}>
                    <ScrollArea>
                        <Table striped highlightOnHover size="sm">
                            <Table.Thead>
                                <Table.Tr>
                                    <Table.Th>Component</Table.Th>
                                    <Table.Th>Type</Table.Th>
                                    <Table.Th>Subtype</Table.Th>
                                    <Table.Th>FIT Value</Table.Th>
                                    <Table.Th>Operating Power</Table.Th>
                                    <Table.Th style={{ width: 120 }}>Actions</Table.Th>
                                </Table.Tr>
                            </Table.Thead>
                            <Table.Tbody>
                                {familyComponents.map(renderComponentRow)}
                            </Table.Tbody>
                        </Table>
                    </ScrollArea>
                </Collapse>
            </Stack>
        );
    };

    // Loading state
    if (loadingFamilies) {
        return (
            <Group>
                <Loader size="sm" />
                <Text size="sm" c="dimmed">Loading component families...</Text>
            </Group>
        );
    }

    // No components state
    if (!components || components.length === 0) {
        return (
            <Alert icon={<IconAlertCircle size={16} />} color="gray">
                No components loaded. Upload a netlist first.
            </Alert>
        );
    }

    return (
        <Stack gap="md">
            {/* Header */}
            <Group justify="space-between">
                <div>
                    <Title order={4}>MIL-HDBK-217F Component Configuration</Title>
                    <Text size="sm" c="dimmed">
                        {families.length} families • {components.length} total components
                    </Text>
                </div>

                <Group gap="xs">
                    <Button
                        size="xs"
                        variant="light"
                        onClick={() => setExpandedFamilies(new Set(families.map(f => f.pattern)))}
                    >
                        Expand All
                    </Button>
                    <Button
                        size="xs"
                        variant="light"
                        onClick={() => setExpandedFamilies(new Set())}
                    >
                        Collapse All
                    </Button>
                </Group>
            </Group>

            {/* Info Alert */}
            <Alert icon={<IconInfoCircle size={16} />} color="blue" variant="light">
                <Text size="sm">
                    Components are grouped into families for batch configuration.
                    Click the calculator icon to calculate FIT for individual components.
                </Text>
            </Alert>

            {/* Family Sections */}
            <Stack gap="md">
                {families.map(renderFamily)}
            </Stack>
        </Stack>
    );
}


/**
 * Subtype Selector Form
 */
function SubtypeSelectorForm({ component, family, subtypes, onSubmit, onCancel }) {
    // Get current subtype (component override or family default)
    const currentSubtypeId = component.mil217f_subtype_override_id || family?.mil217f_subtype_id;
    const currentSubtype = currentSubtypeId
        ? subtypes.find(st => st.id === currentSubtypeId)
        : null;

    const [selectedSubtype, setSelectedSubtype] = useState(
        currentSubtypeId ? String(currentSubtypeId) : null
    );
    const [applyTo, setApplyTo] = useState('component');

    const subtypeOptions = subtypes.map(st => ({
        value: st.id,
        label: st.subtype_name,
        description: st.specification || st.notes
    }));

    return (
        <Stack gap="md">
            <Alert color="blue" variant="light">
                <Text size="sm">
                    Select the MIL-HDBK-217F subtype that best matches this component.
                    This determines which calculation formula and quality options are available.
                </Text>
            </Alert>

            {/* Show current selection */}
            {currentSubtype && (
                <Alert color="gray" variant="light" p="sm">
                    <Text size="xs" fw={600} c="dimmed">Currently Selected:</Text>
                    <Text size="sm">{currentSubtype.subtype_name}</Text>
                    {currentSubtype.specification && (
                        <Text size="xs" c="dimmed">{currentSubtype.specification}</Text>
                    )}
                </Alert>
            )}

            <Select
                label="Component Subtype"
                description="Select the specific resistor subtype from MIL-HDBK-217F"
                placeholder="Select subtype..."
                data={subtypeOptions}
                value={selectedSubtype}
                onChange={setSelectedSubtype}
                searchable
                required
                autoFocus
            />

            <Select
                label="Apply to"
                description="Apply this subtype to just this component or all in family"
                data={[
                    { value: 'component', label: `Only ${component.name}` },
                    { value: 'family', label: `All components in ${family?.pattern || 'family'}` },
                ]}
                value={applyTo}
                onChange={setApplyTo}
            />

            <Group justify="flex-end" mt="md">
                <Button onClick={onCancel} variant="subtle">
                    Cancel
                </Button>
                <Button
                    onClick={() => onSubmit(selectedSubtype, applyTo)}
                    disabled={!selectedSubtype}
                    leftSection={<IconCheck size={16} />}
                >
                    Apply Subtype
                </Button>
            </Group>
        </Stack>
    );
}

/**
 * Missing Parameters Form
 */
function MissingParametersForm({ component, missingParameters, onSubmit, onCancel }) {
    const [operatingPower, setOperatingPower] = useState(null);
    const [operatingVoltage, setOperatingVoltage] = useState(null);
    const [junctionTemp, setJunctionTemp] = useState(null);
    const [hotspotTemp, setHotspotTemp] = useState(null);
    const [applyTo, setApplyTo] = useState('component');

    const handleSubmit = () => {
        const params = {
            apply_to: applyTo
        };

        if (operatingPower !== null) params.operating_power = operatingPower;
        if (operatingVoltage !== null) params.operating_voltage = operatingVoltage;
        if (junctionTemp !== null) params.junction_temp = junctionTemp;
        if (hotspotTemp !== null) params.hotspot_temp = hotspotTemp;

        onSubmit(params);
    };

    const canSubmit = operatingPower !== null || operatingVoltage !== null ||
        junctionTemp !== null || hotspotTemp !== null;

    return (
        <Stack gap="md">
            <Alert icon={<IconAlertCircle size={16} />} color="orange" variant="light">
                <Text size="sm" fw={500}>Missing parameters for FIT calculation</Text>
                <Text size="xs" mt={4}>
                    Required: {missingParameters.join(', ')}
                </Text>
            </Alert>

            {missingParameters.some(p => p.includes('power') || p.includes('stress')) && (
                <NumberInput
                    label="Operating Power"
                    description="Actual operating power in Watts"
                    placeholder="0.1"
                    value={operatingPower}
                    onChange={setOperatingPower}
                    min={0}
                    step={0.01}
                    decimalScale={6}
                    suffix=" W"
                    autoFocus
                />
            )}

            {missingParameters.some(p => p.includes('voltage')) && (
                <NumberInput
                    label="Operating Voltage"
                    description="Actual operating voltage in Volts"
                    placeholder="5.0"
                    value={operatingVoltage}
                    onChange={setOperatingVoltage}
                    min={0}
                    step={0.1}
                    decimalScale={3}
                    suffix=" V"
                />
            )}

            {missingParameters.some(p => p.includes('junction')) && (
                <NumberInput
                    label="Junction Temperature"
                    description="For transistors - if unknown, estimate as Ambient + 25°C"
                    placeholder="50"
                    value={junctionTemp}
                    onChange={setJunctionTemp}
                    min={-55}
                    max={200}
                    step={5}
                    suffix=" °C"
                />
            )}

            {missingParameters.some(p => p.includes('hotspot')) && (
                <NumberInput
                    label="Hot Spot Temperature"
                    description="For inductors/transformers"
                    placeholder="65"
                    value={hotspotTemp}
                    onChange={setHotspotTemp}
                    min={-55}
                    max={200}
                    step={5}
                    suffix=" °C"
                />
            )}

            <Select
                label="Apply to"
                description="Apply these parameters to just this component or all in family"
                data={[
                    { value: 'component', label: `Only ${component.name}` },
                    { value: 'family', label: 'All components in family' },
                ]}
                value={applyTo}
                onChange={setApplyTo}
            />

            <Group justify="flex-end" mt="md">
                <Button onClick={onCancel} variant="subtle">
                    Cancel
                </Button>
                <Button
                    onClick={handleSubmit}
                    disabled={!canSubmit}
                    leftSection={<IconCheck size={16} />}
                >
                    Save & Calculate
                </Button>
            </Group>
        </Stack>
    );
}


/**
 * Manual FIT Form
 */
function ManualFitForm({ component, currentFit, onSubmit, onCancel }) {
    const [manualFit, setManualFit] = useState(
        currentFit ? parseFloat(currentFit) : null
    );

    return (
        <Stack gap="md">
            <Alert color="blue" variant="light">
                <Text size="sm">
                    Enter a manual FIT value to override calculations.
                    The system will not recalculate this component unless you clear the override.
                </Text>
            </Alert>

            <NumberInput
                label="Manual FIT Value"
                description="Failure rate in FIT (failures per billion hours)"
                placeholder="Enter FIT value (e.g., 0.000025 or 2.5e-5)"
                value={manualFit}
                onChange={setManualFit}
                min={0}
                step={0.000001}
                decimalScale={9}
                required
                autoFocus
            />

            {currentFit && (
                <Alert color="gray" variant="light" p="xs">
                    <Text size="xs">
                        Current FIT: {parseFloat(currentFit).toExponential(2)}
                    </Text>
                </Alert>
            )}

            <Group justify="flex-end" mt="md">
                <Button onClick={onCancel} variant="subtle">
                    Cancel
                </Button>
                <Button
                    onClick={() => onSubmit(manualFit)}
                    disabled={manualFit === null || manualFit <= 0}
                    leftSection={<IconLock size={16} />}
                >
                    Set Manual FIT
                </Button>
            </Group>
        </Stack>
    );
}


/**
 * Edit Parameters Form
 */
function EditParametersForm({ component, onSubmit, onCancel }) {
    const [operatingPower, setOperatingPower] = useState(
        component.mil217f_operating_power ? parseFloat(component.mil217f_operating_power) : null
    );
    const [operatingVoltage, setOperatingVoltage] = useState(
        component.mil217f_operating_voltage ? parseFloat(component.mil217f_operating_voltage) : null
    );
    const [junctionTemp, setJunctionTemp] = useState(
        component.mil217f_junction_temp ? parseFloat(component.mil217f_junction_temp) : null
    );
    const [hotspotTemp, setHotspotTemp] = useState(
        component.mil217f_hotspot_temp ? parseFloat(component.mil217f_hotspot_temp) : null
    );
    const [applyTo, setApplyTo] = useState('component');

    const handleSubmit = () => {
        const params = { apply_to: applyTo };

        if (operatingPower !== null) params.operating_power = operatingPower;
        if (operatingVoltage !== null) params.operating_voltage = operatingVoltage;
        if (junctionTemp !== null) params.junction_temp = junctionTemp;
        if (hotspotTemp !== null) params.hotspot_temp = hotspotTemp;

        onSubmit(params);
    };

    return (
        <Stack gap="md">
            <NumberInput
                label="Operating Power"
                description="Actual operating power in Watts"
                placeholder="0.1"
                value={operatingPower}
                onChange={setOperatingPower}
                min={0}
                step={0.01}
                decimalScale={6}
                suffix=" W"
            />

            <NumberInput
                label="Operating Voltage"
                description="Actual operating voltage in Volts"
                placeholder="5.0"
                value={operatingVoltage}
                onChange={setOperatingVoltage}
                min={0}
                step={0.1}
                decimalScale={3}
                suffix=" V"
            />

            <NumberInput
                label="Junction Temperature (Optional)"
                description="For transistors only"
                placeholder="50"
                value={junctionTemp}
                onChange={setJunctionTemp}
                min={-55}
                max={200}
                step={5}
                suffix=" °C"
            />

            <NumberInput
                label="Hot Spot Temperature (Optional)"
                description="For inductors/transformers only"
                placeholder="65"
                value={hotspotTemp}
                onChange={setHotspotTemp}
                min={-55}
                max={200}
                step={5}
                suffix=" °C"
            />

            <Select
                label="Apply to"
                data={[
                    { value: 'component', label: `Only ${component.name}` },
                    { value: 'family', label: 'All components in family' },
                ]}
                value={applyTo}
                onChange={setApplyTo}
            />

            <Group justify="flex-end" mt="md">
                <Button onClick={onCancel} variant="subtle">
                    Cancel
                </Button>
                <Button
                    onClick={handleSubmit}
                    leftSection={<IconCheck size={16} />}
                >
                    Save Parameters
                </Button>
            </Group>
        </Stack>
    );
}


export default Mil217fComponentConfig;