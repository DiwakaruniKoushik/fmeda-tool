import { useState, useMemo } from 'react';
import {
    Stack,
    Text,
    Title,
    Table,
    Badge,
    Button,
    Modal,
    TextInput,
    NumberInput,
    Group,
    Card,
    Alert,
    ScrollArea,
    Grid,
    Paper,
    Checkbox,
    UnstyledButton,
    Center,
    ActionIcon,
    Textarea,
    Select,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
    IconEdit,
    IconAlertCircle,
    IconCheck,
    IconSearch,
    IconFilter,
    IconChevronUp,
    IconChevronDown,
    IconSelector,
    IconPlus,
    IconTrash,
} from '@tabler/icons-react';
import { projectsAPI } from '../../api/client';
import { useComponentSubtypes } from '../../hooks/useComponentSubtypes';

/**
 * ComponentConfiguration Component
 * 
 * Comprehensive component configuration with filtering, sorting, and validation.
 * 
 * Features:
 * - Search by component name
 * - Filter by component type (multi-select)
 * - Sort by FIT Rate or Failure Modes count
 * - Edit FIT rates, failure modes, and subcircuit descriptions
 * - Dynamic failure mode management
 * - Inline validation before API submission
 */
function ComponentConfiguration({ projectId, components, netlistFilename, onRefresh }) {
    // Fetch available subtypes
    const { getSubtypesForType, loading: subtypesLoading } = useComponentSubtypes();

    // Modal state
    const [editingComponent, setEditingComponent] = useState(null);
    const [modalOpen, setModalOpen] = useState(false);
    const [saving, setSaving] = useState(false);

    // Form state
    const [fitRate, setFitRate] = useState(0);
    const [subtype, setSubtype] = useState('');
    const [subcircuitDesc, setSubcircuitDesc] = useState('');
    const [failureModes, setFailureModes] = useState([]); // Array of {id, name, value}

    // Validation state
    const [attemptedSave, setAttemptedSave] = useState(false);

    // Filter and sort state
    const [searchQuery, setSearchQuery] = useState('');
    const [selectedTypes, setSelectedTypes] = useState([]);
    const [sortBy, setSortBy] = useState(null); // 'fit_rate', 'failure_modes', or 'status'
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
                } else if (sortBy === 'failure_modes') {
                    aValue = a.failure_modes ? Object.keys(a.failure_modes).length : 0;
                    bValue = b.failure_modes ? Object.keys(b.failure_modes).length : 0;
                } else if (sortBy === 'status') {
                    // Status: Ready = 1, Needs Attention = 0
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
        if (!c.failure_modes || Object.keys(c.failure_modes).length === 0) return true;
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

    // Filtering
    const handleTypeToggle = (type) => {
        setSelectedTypes(prev =>
            prev.includes(type) ? prev.filter(t => t !== type) : [...prev, type]
        );
    };

    const handleClearFilters = () => {
        setSearchQuery('');
        setSelectedTypes([]);
        setSortBy(null);
        setSortDirection('asc');
    };

    // Open edit modal
    const handleEdit = (component) => {
        setEditingComponent(component);
        setFitRate(component.fit_rate || 0);
        setSubtype(component.subtype || 'standard');
        setSubcircuitDesc(component.subcircuit_description || '');

        // Convert failure modes object to array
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

    // Calculate total distribution
    const totalDistribution = failureModes.reduce((sum, mode) => sum + (mode.value || 0), 0);

    // Validation functions
    const validateForm = () => {
        const errors = [];

        // FIT Rate validation
        if (!fitRate || fitRate <= 0) {
            errors.push('FIT Rate must be greater than 0');
        }

        // Failure modes validation
        if (failureModes.length === 0) {
            errors.push('At least one failure mode is required');
        } else {
            // Check all failure modes have names
            const unnamedModes = failureModes.filter(m => !m.name || !m.name.trim());
            if (unnamedModes.length > 0) {
                errors.push('All failure modes must have a name');
            }

            // Check all failure modes have values
            const invalidValues = failureModes.filter(m => m.value === null || m.value === undefined || m.value === '');
            if (invalidValues.length > 0) {
                errors.push('All failure modes must have a distribution value');
            }

            // Check distribution sums to 100%
            if (Math.abs(totalDistribution - 100) > 0.01) {
                errors.push(`Failure modes must sum to 100% (current: ${totalDistribution.toFixed(1)}%)`);
            }
        }

        // Subcircuit description validation
        if (editingComponent?.subcircuit && (!subcircuitDesc || !subcircuitDesc.trim())) {
            errors.push('Subcircuit description is required');
        }

        return errors;
    };

    // Save handler
    const handleSave = async () => {
        setAttemptedSave(true);

        // Validate form
        const errors = validateForm();
        if (errors.length > 0) {
            console.log('Validation errors:', errors);
            // Errors will show inline on fields
            return;
        }

        try {
            setSaving(true);

            // Convert failure modes array to object
            const failureModesObject = {};
            failureModes.forEach(mode => {
                if (mode.name && mode.name.trim()) {
                    failureModesObject[mode.name] = parseFloat(mode.value);
                }
            });

            // Build request body
            const requestBody = {
                subtype: subtype,
                subcircuit_description: subcircuitDesc || null,
                fit_rate: parseFloat(fitRate),
                delta_tj: 0,
                failure_modes: failureModesObject,
            };

            console.log('Sending request:', requestBody);

            await projectsAPI.updateComponent(projectId, editingComponent.id, requestBody);

            notifications.show({
                title: 'Success',
                message: 'Component updated successfully',
                color: 'green',
            });

            setModalOpen(false);
            setEditingComponent(null);
            setAttemptedSave(false);
            onRefresh();
        } catch (error) {
            console.error('Save error:', error);
            console.error('Error response:', error.response?.data);

            let errorMessage = 'Failed to update component';
            try {
                if (error.response?.data?.detail) {
                    const detail = error.response.data.detail;
                    if (Array.isArray(detail)) {
                        errorMessage = detail.map(err => `${err.msg}`).join('; ');
                    } else if (typeof detail === 'string') {
                        errorMessage = detail;
                    }
                }
            } catch (e) {
                console.error('Error parsing error:', e);
            }

            notifications.show({
                title: 'Save Failed',
                message: errorMessage,
                color: 'red',
            });
        } finally {
            setSaving(false);
        }
    };

    const handleCancel = () => {
        setModalOpen(false);
        setEditingComponent(null);
        setAttemptedSave(false);
    };

    // Validation error helpers
    const getFitRateError = () => {
        if (!attemptedSave) return null;
        if (!fitRate || fitRate <= 0) return 'Please fill out this field';
        return null;
    };

    const getSubcircuitDescError = () => {
        if (!attemptedSave) return null;
        if (editingComponent?.subcircuit && (!subcircuitDesc || !subcircuitDesc.trim())) {
            return 'Please fill out this field';
        }
        return null;
    };

    const getFailureModeNameError = (mode) => {
        if (!attemptedSave) return null;
        if (!mode.name || !mode.name.trim()) return 'Please fill out this field';
        return null;
    };

    const getFailureModeValueError = (mode) => {
        if (!attemptedSave) return null;
        if (mode.value === null || mode.value === undefined || mode.value === '') {
            return 'Please fill out this field';
        }
        return null;
    };

    const hasActiveFilters = searchQuery !== '' || selectedTypes.length > 0 || sortBy !== null;

    // Sortable header component
    const SortableHeader = ({ column, children }) => {
        const isSorted = sortBy === column;
        const Icon = isSorted
            ? (sortDirection === 'asc' ? IconChevronUp : IconChevronDown)
            : IconSelector;

        return (
            <Table.Th>
                <UnstyledButton onClick={() => handleSort(column)} style={{ width: '100%' }}>
                    <Group gap={4} justify="space-between" wrap="nowrap">
                        <Text fw={500} size="sm">{children}</Text>
                        <Center>
                            <Icon size={14} stroke={1.5} style={{
                                opacity: isSorted ? 1 : 0.5,
                                transition: 'opacity 0.2s',
                            }} />
                        </Center>
                    </Group>
                </UnstyledButton>
            </Table.Th>
        );
    };

    return (
        <Stack gap="lg">
            {/* Header */}
            <div>
                <Title order={3}>
                    Component configuration
                    {netlistFilename && (
                        <Text component="span" c="dimmed" fw={400} size="lg">
                            {' '}for {netlistFilename}
                        </Text>
                    )}
                </Title>
                <Text size="sm" c="dimmed" mt={4}>
                    Configure FIT rates and failure mode distributions for each component
                </Text>
            </div>

            {/* Status Summary */}
            {components.length > 0 && (
                <Group gap="md" justify="space-between">
                    <Group gap="md">
                        <Badge size="lg" variant="light" color={ready === filteredComponents.length ? 'green' : 'yellow'}>
                            {ready} / {filteredComponents.length} Ready
                        </Badge>
                        {needsAttention.length > 0 && (
                            <Badge size="lg" variant="light" color="orange">
                                {needsAttention.length} Need Attention
                            </Badge>
                        )}
                        {hasActiveFilters && (
                            <Badge size="lg" variant="light" color="blue">
                                Showing {filteredComponents.length} of {components.length}
                            </Badge>
                        )}
                        {sortBy && (
                            <Badge size="lg" variant="light" color="grape">
                                {sortBy === 'status' ? (
                                    sortDirection === 'asc' ? 'Needs Attention First' : 'Ready First'
                                ) : (
                                    `Sorted by ${sortBy === 'fit_rate' ? 'FIT Rate' : 'Failure Modes'
                                    } (${sortDirection === 'asc' ? 'Ascending' : 'Descending'})`
                                )}
                            </Badge>
                        )}
                    </Group>

                    {hasActiveFilters && (
                        <Button variant="light" color="gray" onClick={handleClearFilters}>
                            Clear All
                        </Button>
                    )}
                </Group>
            )}

            {/* Table with Filters */}
            {components.length === 0 ? (
                <Alert icon={<IconAlertCircle size={16} />} color="gray">
                    No components found. Upload a netlist first.
                </Alert>
            ) : (
                <Grid gutter="md">
                    {/* Left Panel: Type Filter */}
                    <Grid.Col span={{ base: 12, md: 3 }}>
                        <Paper p="md" withBorder>
                            <Group justify="space-between" mb="md">
                                <Group gap="xs">
                                    <IconFilter size={18} />
                                    <Text fw={500}>Filter by Type</Text>
                                </Group>
                                {selectedTypes.length > 0 && (
                                    <Button size="xs" variant="subtle" onClick={() => setSelectedTypes([])}>
                                        Clear
                                    </Button>
                                )}
                            </Group>
                            <Stack gap="xs">
                                {componentTypes.map((type) => {
                                    const typeCount = components.filter(c => c.type === type).length;
                                    return (
                                        <Checkbox
                                            key={type}
                                            label={
                                                <Group gap="xs" justify="space-between" style={{ width: '100%' }}>
                                                    <Text size="sm">{type}</Text>
                                                    <Badge size="xs" variant="light">{typeCount}</Badge>
                                                </Group>
                                            }
                                            checked={selectedTypes.includes(type)}
                                            onChange={() => handleTypeToggle(type)}
                                        />
                                    );
                                })}
                            </Stack>
                        </Paper>
                    </Grid.Col>

                    {/* Right Panel: Search and Table */}
                    <Grid.Col span={{ base: 12, md: 9 }}>
                        <Stack gap="md">
                            {/* Search Box */}
                            <TextInput
                                placeholder="Search by component name..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                leftSection={<IconSearch size={16} />}
                                style={{ flex: 1 }}
                                rightSection={
                                    searchQuery && (
                                        <Button size="xs" variant="subtle" onClick={() => setSearchQuery('')}>
                                            Clear
                                        </Button>
                                    )
                                }
                                rightSectionWidth={searchQuery ? 70 : 0}
                            />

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
                                                    <SortableHeader column="fit_rate">FIT Rate</SortableHeader>
                                                    <SortableHeader column="failure_modes">Failure Modes</SortableHeader>
                                                    <SortableHeader column="status">Status</SortableHeader>
                                                    <Table.Th>Actions</Table.Th>
                                                </Table.Tr>
                                            </Table.Thead>
                                            <Table.Tbody>
                                                {filteredComponents.map((component) => {
                                                    const isReady = component.fit_rate > 0 &&
                                                        component.failure_modes &&
                                                        Object.keys(component.failure_modes).length > 0 &&
                                                        (!component.subcircuit || component.subcircuit_description);

                                                    return (
                                                        <Table.Tr key={component.id}>
                                                            <Table.Td>
                                                                <Text fw={500}>{component.name}</Text>
                                                            </Table.Td>
                                                            <Table.Td>
                                                                <Text size="sm">{component.type}</Text>
                                                            </Table.Td>
                                                            <Table.Td>
                                                                <Text size="sm" c="dimmed">
                                                                    {component.subtype || '-'}
                                                                </Text>
                                                            </Table.Td>
                                                            <Table.Td>
                                                                {component.fit_rate ? (
                                                                    <Text size="sm">{component.fit_rate} FIT</Text>
                                                                ) : (
                                                                    <Text size="sm" c="dimmed">Not set</Text>
                                                                )}
                                                            </Table.Td>
                                                            <Table.Td>
                                                                {component.failure_modes && Object.keys(component.failure_modes).length > 0 ? (
                                                                    <Text size="sm">{Object.keys(component.failure_modes).length} modes</Text>
                                                                ) : (
                                                                    <Text size="sm" c="dimmed">Not configured</Text>
                                                                )}
                                                            </Table.Td>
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
                        </Stack>
                    </Grid.Col>
                </Grid>
            )}

            {/* Edit Modal */}
            <Modal
                opened={modalOpen}
                onClose={handleCancel}
                title={`Configure ${editingComponent?.name}`}
                size="lg"
            >
                <Stack gap="md">
                    {/* Subcircuit Description (if applicable) */}
                    {editingComponent?.subcircuit && (
                        <Textarea
                            label="Subcircuit Description"
                            description="Required for subcircuit components"
                            placeholder="Describe the function of this subcircuit..."
                            value={subcircuitDesc}
                            onChange={(e) => setSubcircuitDesc(e.target.value)}
                            minRows={3}
                            disabled={saving}
                            required
                            error={getSubcircuitDescError()}
                        />
                    )}

                    {/* Subtype Selection */}
                    <Select
                        label="Component Subtype"
                        description="Specific subtype for reliability calculation per IEC 62380"
                        placeholder="Select subtype"
                        value={subtype}
                        onChange={setSubtype}
                        data={getSubtypesForType(editingComponent?.type).map(st => ({
                            value: st,
                            label: st.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
                        }))}
                        disabled={saving || subtypesLoading}
                        searchable
                        clearable={false}
                    />

                    {/* FIT Rate */}
                    <NumberInput
                        label="FIT Rate"
                        description="Failure rate in FIT (Failures In Time) - must be greater than 0"
                        placeholder="Enter FIT rate"
                        value={fitRate}
                        onChange={(value) => setFitRate(value)}
                        min={0}
                        step={0.1}
                        decimalScale={2}
                        disabled={saving}
                        required
                        error={getFitRateError()}
                    />

                    {/* Failure Modes Section */}
                    <div>
                        <Group justify="space-between" mb="xs">
                            <Text fw={500} size="sm">
                                Failure Mode Distributions
                            </Text>
                            <Badge color={Math.abs(totalDistribution - 100) < 0.01 ? 'green' : 'red'}>
                                Total: {totalDistribution.toFixed(1)}%
                            </Badge>
                        </Group>

                        <Text size="xs" c="dimmed" mb="md">
                            At least one failure mode required. Total must sum to 100%.
                        </Text>

                        {attemptedSave && failureModes.length === 0 && (
                            <Alert icon={<IconAlertCircle size={16} />} color="red" mb="md">
                                At least one failure mode is required
                            </Alert>
                        )}

                        {attemptedSave && Math.abs(totalDistribution - 100) > 0.01 && failureModes.length > 0 && (
                            <Alert icon={<IconAlertCircle size={16} />} color="red" mb="md">
                                Failure modes must sum to 100% (current: {totalDistribution.toFixed(1)}%)
                            </Alert>
                        )}

                        <Stack gap="xs">
                            {failureModes.map((mode) => (
                                <Group key={mode.id} gap="xs" align="flex-start">
                                    <TextInput
                                        label="Failure Mode Name"
                                        placeholder="e.g., open_circuit, short_circuit, thermal_runaway"
                                        value={mode.name}
                                        onChange={(e) => updateFailureModeName(mode.id, e.target.value)}
                                        style={{ flex: 1 }}
                                        disabled={saving}
                                        required
                                        error={getFailureModeNameError(mode)}
                                    />
                                    <NumberInput
                                        label="Distribution (%)"
                                        placeholder="0-100%"
                                        value={mode.value}
                                        onChange={(val) => updateFailureModeValue(mode.id, val)}
                                        min={0}
                                        max={100}
                                        step={0.1}
                                        decimalScale={2}
                                        style={{ flex: 1 }}
                                        disabled={saving}
                                        required
                                        error={getFailureModeValueError(mode)}
                                    />
                                    <ActionIcon
                                        color="red"
                                        variant="subtle"
                                        onClick={() => removeFailureMode(mode.id)}
                                        disabled={saving}
                                        style={{ marginTop: 20 }}
                                    >
                                        <IconTrash size={18} />
                                    </ActionIcon>
                                </Group>
                            ))}

                            <Button
                                variant="light"
                                leftSection={<IconPlus size={16} />}
                                onClick={addFailureMode}
                                disabled={saving}
                                fullWidth
                            >
                                Add Failure Mode
                            </Button>
                        </Stack>
                    </div>

                    {/* Action Buttons */}
                    <Group justify="flex-end" mt="md">
                        <Button variant="subtle" onClick={handleCancel} disabled={saving}>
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