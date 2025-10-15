// frontend/src/components/Netlist/ComponentConfiguration.jsx
// Key changes marked with // FIXED or // NEW

import { useState, useMemo } from 'react';
import {
    Stack,
    Text,
    Button,
    Group,
    Card,
    Table,
    Badge,
    Modal,
    TextInput,
    Textarea,
    NumberInput,
    ActionIcon,
    Alert,
    ScrollArea,
    Select,
    MultiSelect,
    Tooltip,
    Divider,
} from '@mantine/core';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import {
    IconEdit,
    IconCheck,
    IconAlertCircle,
    IconPlus,
    IconTrash,
    IconSearch,
    IconFilter,
    IconSortAscending,
    IconSortDescending,
    IconX,
} from '@tabler/icons-react';
import { projectsAPI } from '../../api/client';
import { useComponentSubtypes } from '../../hooks/useComponentSubtypes';

function ComponentConfiguration({ projectId, project, components, netlistFilename, onRefresh }) {
    const { getSubtypesForType, loading: subtypesLoading } = useComponentSubtypes();

    // Check if using MIL-HDBK-217F (no failure modes needed)
    const isMilHdbk = project?.reliability_standard === 'MIL_HDBK_217F';

    // Modal state
    const [editingComponent, setEditingComponent] = useState(null);
    const [modalOpen, setModalOpen] = useState(false);
    const [saving, setSaving] = useState(false);

    // Form state
    const [componentValue, setComponentValue] = useState(null);
    const [componentUnit, setComponentUnit] = useState('');
    const [componentModel, setComponentModel] = useState(''); // NEW: State for model
    const [fitRate, setFitRate] = useState(0);
    const [subtype, setSubtype] = useState('');
    const [subcircuitDesc, setSubcircuitDesc] = useState('');
    const [failureModes, setFailureModes] = useState([]);

    // Validation state
    const [attemptedSave, setAttemptedSave] = useState(false);

    // Filter and sort state
    const [searchQuery, setSearchQuery] = useState('');
    const [selectedTypes, setSelectedTypes] = useState([]);
    const [sortBy, setSortBy] = useState(null);
    const [sortDirection, setSortDirection] = useState('asc');

    // Get unique component types
    const componentTypes = useMemo(() => {
        const types = new Set(components.map(c => c.type));
        return Array.from(types).sort();
    }, [components]);

    // Filter and sort components
    const filteredComponents = useMemo(() => {
        let filtered = components.filter(component => {
            const matchesSearch = component.name.toLowerCase().includes(searchQuery.toLowerCase());
            const matchesType = selectedTypes.length === 0 || selectedTypes.includes(component.type);
            return matchesSearch && matchesType;
        });

        if (sortBy) {
            filtered = [...filtered].sort((a, b) => {
                let aValue, bValue;

                if (sortBy === 'fit_rate') {
                    aValue = a.fit_rate || 0;
                    bValue = b.fit_rate || 0;
                } else if (sortBy === 'value') {
                    aValue = a.value || 0;
                    bValue = b.value || 0;
                } else if (sortBy === 'failure_modes') {
                    aValue = a.failure_modes ? Object.keys(a.failure_modes).length : 0;
                    bValue = b.failure_modes ? Object.keys(b.failure_modes).length : 0;
                } else if (sortBy === 'status') {
                    const isReadyA = a.fit_rate > 0 &&
                        a.failure_modes &&
                        Object.keys(a.failure_modes).length > 0 &&
                        (!a.subcircuit || a.subcircuit_description);
                    const isReadyB = b.fit_rate > 0 &&
                        b.failure_modes &&
                        Object.keys(b.failure_modes).length > 0 &&
                        (!b.subcircuit || b.subcircuit_description);
                    aValue = isReadyA ? 1 : 0;
                    bValue = isReadyB ? 1 : 0;
                }

                return sortDirection === 'asc' ? aValue - bValue : bValue - aValue;
            });
        }

        return filtered;
    }, [components, searchQuery, selectedTypes, sortBy, sortDirection]);

    // Component status
    const needsAttention = filteredComponents.filter(c => {
        if (!c.fit_rate || c.fit_rate <= 0) return true;
        // Only check failure modes for non-MIL-HDBK standards
        if (!isMilHdbk && (!c.failure_modes || Object.keys(c.failure_modes).length === 0)) return true;
        if (c.subcircuit && !c.subcircuit_description) return true;
        return false;
    });
    const ready = filteredComponents.length - needsAttention.length;

    // Sorting
    const handleSort = (column) => {
        if (sortBy === column) {
            if (sortDirection === 'asc') {
                setSortDirection('desc');
            } else {
                setSortBy(null);
                setSortDirection('asc');
            }
        } else {
            setSortBy(column);
            setSortDirection('asc');
        }
    };

    const SortableHeader = ({ column, children }) => {
        const isSorted = sortBy === column;
        return (
            <Table.Th
                onClick={() => handleSort(column)}
                style={{ cursor: 'pointer', userSelect: 'none' }}
            >
                <Group gap="xs">
                    <span>{children}</span>
                    {isSorted && (
                        sortDirection === 'asc' ? <IconSortAscending size={14} /> : <IconSortDescending size={14} />
                    )}
                </Group>
            </Table.Th>
        );
    };

    const handleClearFilters = () => {
        setSearchQuery('');
        setSelectedTypes([]);
        setSortBy(null);
        setSortDirection('asc');
    };

    // FIXED: Open edit modal with model support
    const handleEdit = (component) => {
        setEditingComponent(component);
        setComponentValue(component.value || null);
        setComponentUnit(component.unit || '');
        setComponentModel(component.model || ''); // NEW: Load model
        setFitRate(component.fit_rate || 0);
        setSubtype(component.subtype || 'standard');
        setSubcircuitDesc(component.subcircuit_description || '');

        const modesArray = Object.entries(component.failure_modes || {}).map(([name, value]) => ({
            id: `mode_${Date.now()}_${Math.random()}`,
            name: name,
            value: value
        }));
        setFailureModes(modesArray);

        setAttemptedSave(false);
        setModalOpen(true);
    };

    // Failure mode management
    const addFailureMode = () => {
        const newMode = {
            id: `new_${Date.now()}`,
            name: '',
            value: 0
        };
        setFailureModes([...failureModes, newMode]);
    };

    const updateFailureModeName = (id, newName) => {
        setFailureModes(failureModes.map(mode =>
            mode.id === id ? { ...mode, name: newName } : mode
        ));
    };

    const updateFailureModeValue = (id, newValue) => {
        setFailureModes(failureModes.map(mode =>
            mode.id === id ? { ...mode, value: newValue } : mode
        ));
    };

    const removeFailureMode = (id) => {
        setFailureModes(failureModes.filter(mode => mode.id !== id));
    };

    const totalDistribution = failureModes.reduce((sum, mode) => sum + (mode.value || 0), 0);

    // Validation functions
    const validateForm = () => {
        const errors = [];

        if (!fitRate || fitRate <= 0) {
            errors.push('FIT Rate must be greater than 0');
        }

        // Only validate failure modes for non-MIL-HDBK standards
        if (!isMilHdbk) {
            if (failureModes.length === 0) {
                errors.push('At least one failure mode is required');
            } else {
                const unnamedModes = failureModes.filter(m => !m.name || !m.name.trim());
                if (unnamedModes.length > 0) {
                    errors.push('All failure modes must have a name');
                }

                const invalidValues = failureModes.filter(m => m.value === null || m.value === undefined || m.value === '');
                if (invalidValues.length > 0) {
                    errors.push('All failure modes must have a distribution value');
                }

                if (Math.abs(totalDistribution - 100) > 0.01) {
                    errors.push(`Failure modes must sum to 100% (current: ${totalDistribution.toFixed(1)}%)`);
                }
            }
        }

        if (editingComponent?.subcircuit && (!subcircuitDesc || !subcircuitDesc.trim())) {
            errors.push('Subcircuit description is required');
        }

        return errors;
    };

    // FIXED: Save handler with model support
    const handleSave = async () => {
        setAttemptedSave(true);

        const errors = validateForm();
        if (errors.length > 0) {
            notifications.show({
                title: 'Validation Error',
                message: errors[0],
                color: 'red',
            });
            return;
        }

        try {
            setSaving(true);

            const failureModesObj = {};
            failureModes.forEach(mode => {
                failureModesObj[mode.name] = mode.value;
            });

            // FIXED: Include model in update payload
            const updateData = {
                subtype,
                fit_rate: fitRate,
                failure_modes: failureModesObj,
                value: componentValue,
                unit: componentUnit,
                model: componentModel, // NEW: Include model
            };

            if (editingComponent.subcircuit) {
                updateData.subcircuit_description = subcircuitDesc;
            }

            await projectsAPI.updateComponent(projectId, editingComponent.id, updateData);

            notifications.show({
                title: 'Success',
                message: `${editingComponent.name} updated successfully`,
                color: 'green',
            });

            setModalOpen(false);
            onRefresh();
        } catch (error) {
            console.error('Error updating component:', error);
            notifications.show({
                title: 'Error',
                message: error.response?.data?.detail || 'Failed to update component',
                color: 'red',
            });
        } finally {
            setSaving(false);
        }
    };

    const formatValue = (value, unit) => {
        if (!value) return '-';
        if (value >= 1000000 || value <= 0.000001) {
            return `${value.toExponential(2)} ${unit || ''}`.trim();
        }
        return `${value} ${unit || ''}`.trim();
    };

    return (
        <Stack gap="lg">
            <Group justify="space-between" align="start">
                <div>
                    <Text fw={500} size="lg">
                        Component Configuration
                    </Text>
                    <Text size="sm" c="dimmed">
                        Configure FIT rates, values, and failure modes for each component
                    </Text>
                    {netlistFilename && (
                        <Text size="xs" c="dimmed" mt="xs">
                            Parsed from: {netlistFilename}
                        </Text>
                    )}
                </div>
                <Group>
                    <Badge color="green" size="lg">
                        {ready} Ready
                    </Badge>
                    <Badge color="orange" size="lg">
                        {needsAttention.length} Need Attention
                    </Badge>
                </Group>
            </Group>

            {/* Filters */}
            <Card padding="md" withBorder>
                <Stack gap="md">
                    <Group grow>
                        <TextInput
                            placeholder="Search components..."
                            leftSection={<IconSearch size={16} />}
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            rightSection={
                                searchQuery && (
                                    <ActionIcon variant="subtle" onClick={() => setSearchQuery('')}>
                                        <IconX size={16} />
                                    </ActionIcon>
                                )
                            }
                        />
                        <MultiSelect
                            placeholder="Filter by type"
                            data={componentTypes}
                            value={selectedTypes}
                            onChange={setSelectedTypes}
                            leftSection={<IconFilter size={16} />}
                            clearable
                            searchable
                        />
                    </Group>
                    {(searchQuery || selectedTypes.length > 0) && (
                        <Group justify="space-between">
                            <Text size="sm" c="dimmed">
                                Showing {filteredComponents.length} of {components.length} components
                            </Text>
                            <Button variant="subtle" size="xs" onClick={handleClearFilters}>
                                Clear filters
                            </Button>
                        </Group>
                    )}
                </Stack>
            </Card>

            {needsAttention.length > 0 && (
                <Alert icon={<IconAlertCircle size={16} />} color="orange">
                    <Text size="sm">
                        {needsAttention.length} component{needsAttention.length !== 1 ? 's' : ''} need{needsAttention.length === 1 ? 's' : ''} configuration
                        before processing can begin
                    </Text>
                </Alert>
            )}

            {/* Components Table */}
            {filteredComponents.length === 0 ? (
                <Alert icon={<IconAlertCircle size={16} />} color="gray">
                    No components match your filters.
                </Alert>
            ) : (
                <Card withBorder>
                    <ScrollArea>
                        <Table striped highlightOnHover>
                            <Table.Thead>
                                <Table.Tr>
                                    <Table.Th>Component</Table.Th>
                                    <Table.Th>Type</Table.Th>
                                    <Table.Th>Subtype</Table.Th>
                                    <SortableHeader column="value">Value/Model</SortableHeader>
                                    <Table.Th>Unit</Table.Th>
                                    <SortableHeader column="fit_rate">FIT Rate</SortableHeader>
                                    {/* Only show Failure Modes column for non-MIL-HDBK standards */}
                                    {!isMilHdbk && <SortableHeader column="failure_modes">Failure Modes</SortableHeader>}
                                    <SortableHeader column="status">Status</SortableHeader>
                                    <Table.Th>Actions</Table.Th>
                                </Table.Tr>
                            </Table.Thead>
                            <Table.Tbody>
                                {filteredComponents.map((component) => {
                                    const isReady = component.fit_rate > 0 &&
                                        (isMilHdbk || (component.failure_modes && Object.keys(component.failure_modes).length > 0)) &&
                                        (!component.subcircuit || component.subcircuit_description);

                                    return (
                                        <Table.Tr key={component.id}>
                                            <Table.Td>
                                                <Group gap="xs">
                                                    <Text fw={500}>{component.name}</Text>
                                                    {component.type === 'subcircuit' && (
                                                        <Badge size="xs" color="purple" variant="light">
                                                            Subcircuit
                                                        </Badge>
                                                    )}
                                                </Group>
                                            </Table.Td>
                                            <Table.Td>
                                                <Text size="sm">{component.type}</Text>
                                            </Table.Td>
                                            <Table.Td>
                                                <Text size="sm" c="dimmed">
                                                    {component.subtype || '-'}
                                                </Text>
                                            </Table.Td>
                                            {/* FIXED: Show value or model */}
                                            <Table.Td>
                                                {component.type === 'subcircuit' ? (
                                                    <Text size="sm" c={component.model ? undefined : 'dimmed'}>
                                                        {component.model || 'Not set'}
                                                    </Text>
                                                ) : (
                                                    <Text size="sm">
                                                        {formatValue(component.value, component.unit)}
                                                    </Text>
                                                )}
                                            </Table.Td>
                                            {/* FIXED: Show unit or dash */}
                                            <Table.Td>
                                                {component.type === 'subcircuit' ? (
                                                    <Text c="dimmed" size="sm">-</Text>
                                                ) : (
                                                    <Text size="sm">{component.unit || '-'}</Text>
                                                )}
                                            </Table.Td>
                                            <Table.Td>
                                                {component.fit_rate ? (
                                                    <Text size="sm">{component.fit_rate} FIT</Text>
                                                ) : (
                                                    <Text size="sm" c="dimmed">Not set</Text>
                                                )}
                                            </Table.Td>
                                            {/* Only show Failure Modes cell for non-MIL-HDBK standards */}
                                            {!isMilHdbk && (
                                                <Table.Td>
                                                    {component.failure_modes && Object.keys(component.failure_modes).length > 0 ? (
                                                        <Text size="sm">{Object.keys(component.failure_modes).length} modes</Text>
                                                    ) : (
                                                        <Text size="sm" c="dimmed">Not configured</Text>
                                                    )}
                                                </Table.Td>
                                            )}
                                            <Table.Td>
                                                {isReady ? (
                                                    <Badge color="green" variant="light">
                                                        <Group gap={4}>
                                                            <IconCheck size={14} />
                                                            Ready
                                                        </Group>
                                                    </Badge>
                                                ) : (
                                                    <Badge color="orange" variant="light">
                                                        Needs attention
                                                    </Badge>
                                                )}
                                            </Table.Td>
                                            <Table.Td>
                                                <Button
                                                    size="xs"
                                                    variant="light"
                                                    leftSection={<IconEdit size={14} />}
                                                    onClick={() => handleEdit(component)}
                                                >
                                                    Edit
                                                </Button>
                                            </Table.Td>
                                        </Table.Tr>
                                    );
                                })}
                            </Table.Tbody>
                        </Table>
                    </ScrollArea>
                </Card>
            )}

            {/* FIXED: Edit Modal with Model Support */}
            <Modal
                opened={modalOpen}
                onClose={() => setModalOpen(false)}
                title={<Text fw={600} size="lg">Edit Component: {editingComponent?.name}</Text>}
                size="xl"
            >
                <Stack gap="md">
                    {/* Component Value or Model */}
                    <Divider label="Component Value" labelPosition="left" />
                    {editingComponent?.type === 'subcircuit' ? (
                        // NEW: Show model field for subcircuits
                        <TextInput
                            label="Model"
                            description="Component model name (e.g., AD8630, LM358)"
                            placeholder="Enter model name"
                            value={componentModel}
                            onChange={(e) => setComponentModel(e.target.value)}
                        />
                    ) : (
                        // Show value and unit for regular components
                        <Group grow>
                            <NumberInput
                                label="Value"
                                description="Component value from netlist (optional)"
                                placeholder="Enter value"
                                value={componentValue}
                                onChange={setComponentValue}
                                min={0}
                                step={0.0001}
                                decimalScale={10}
                                allowNegative={false}
                            />
                            <TextInput
                                label="Unit"
                                description="e.g., Ω, F, H, V, A"
                                placeholder="Unit"
                                value={componentUnit}
                                onChange={(e) => setComponentUnit(e.target.value)}
                            />
                        </Group>
                    )}

                    {/* Reliability Data */}
                    <Divider label="Reliability Data" labelPosition="left" />
                    <Group grow>
                        <Select
                            label="Subtype"
                            description="Component subtype for IEC 62380"
                            placeholder="Select subtype"
                            data={getSubtypesForType(editingComponent?.type) || []}
                            value={subtype}
                            onChange={setSubtype}
                            searchable
                            required
                            error={attemptedSave && !subtype}
                        />
                        <NumberInput
                            label="FIT Rate"
                            description="Failure rate in FIT (1 FIT = 1 failure per 10⁹ hours)"
                            placeholder="Enter FIT rate"
                            value={fitRate}
                            onChange={setFitRate}
                            min={0}
                            required
                            error={attemptedSave && (!fitRate || fitRate <= 0)}
                        />
                    </Group>

                    {/* Subcircuit Description */}
                    {editingComponent?.subcircuit && (
                        <>
                            <Divider label="Subcircuit Information" labelPosition="left" />
                            <Textarea
                                label="Subcircuit Description"
                                description="Describe the purpose and functionality of this subcircuit"
                                placeholder="Enter description"
                                value={subcircuitDesc}
                                onChange={(e) => setSubcircuitDesc(e.target.value)}
                                minRows={3}
                                required
                                error={attemptedSave && (!subcircuitDesc || !subcircuitDesc.trim())}
                            />
                        </>
                    )}

                    {/* Failure Modes - Only shown for non-MIL-HDBK standards */}
                    {!isMilHdbk && (
                        <>
                            <Divider label="Failure Modes" labelPosition="left" />
                            <Stack gap="sm">
                                {failureModes.map((mode, index) => (
                                    <Group key={mode.id} align="start">
                                        <TextInput
                                            placeholder="Failure mode name"
                                            value={mode.name}
                                            onChange={(e) => updateFailureModeName(mode.id, e.target.value)}
                                            style={{ flex: 2 }}
                                            error={attemptedSave && (!mode.name || !mode.name.trim())}
                                        />
                                        <NumberInput
                                            placeholder="Distribution %"
                                            value={mode.value}
                                            onChange={(val) => updateFailureModeValue(mode.id, val)}
                                            min={0}
                                            max={100}
                                            style={{ flex: 1 }}
                                            error={attemptedSave && (mode.value === null || mode.value === undefined || mode.value === '')}
                                        />
                                        <ActionIcon
                                            color="red"
                                            variant="light"
                                            onClick={() => removeFailureMode(mode.id)}
                                            disabled={failureModes.length === 1}
                                        >
                                            <IconTrash size={16} />
                                        </ActionIcon>
                                    </Group>
                                ))}

                                <Group justify="space-between">
                                    <Button
                                        variant="light"
                                        leftSection={<IconPlus size={16} />}
                                        onClick={addFailureMode}
                                    >
                                        Add Failure Mode
                                    </Button>
                                    <Text
                                        size="sm"
                                        fw={500}
                                        c={Math.abs(totalDistribution - 100) > 0.01 ? 'red' : 'green'}
                                    >
                                        Total: {totalDistribution.toFixed(1)}% {Math.abs(totalDistribution - 100) > 0.01 && '(must equal 100%)'}
                                    </Text>
                                </Group>
                            </Stack>
                        </>
                    )}

                    {/* Action Buttons */}
                    <Group justify="flex-end" mt="md">
                        <Button variant="default" onClick={() => setModalOpen(false)}>
                            Cancel
                        </Button>
                        <Button onClick={handleSave} loading={saving}>
                            Save Changes
                        </Button>
                    </Group>
                </Stack>
            </Modal>
        </Stack>
    );
}

export default ComponentConfiguration;