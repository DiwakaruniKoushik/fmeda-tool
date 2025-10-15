import { useState } from 'react';
import { Stack, Text, Button, Group, Alert, Badge, List, Tooltip, ActionIcon } from '@mantine/core';
import { Dropzone } from '@mantine/dropzone';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import { IconUpload, IconX, IconFileText, IconCheck, IconAlertCircle, IconAlertTriangle, IconQuestionMark } from '@tabler/icons-react';
import { projectsAPI } from '../../api/client';

/**
 * NetlistUpload Component
 * 
 * Handles netlist file upload, parsing, and component creation.
 * Warns users if overwriting existing components and requires confirmation.
 * Shows inline error display for parsing failures.
 * 
 * @param {string} projectId - Project UUID
 * @param {boolean} hasExistingComponents - Whether project already has components
 * @param {number} existingComponentCount - Number of existing components
 * @param {Function} onSuccess - Callback after successful save
 */
function NetlistUpload({ projectId, hasExistingComponents, existingComponentCount, onSuccess }) {
    const [file, setFile] = useState(null);
    const [parsing, setParsing] = useState(false);
    const [parseResult, setParseResult] = useState(null);
    const [parseError, setParseError] = useState(null);
    const [saving, setSaving] = useState(false);

    const handleDrop = (files) => {
        if (files.length > 0) {
            setFile(files[0]);
            setParseResult(null);
            setParseError(null);
        }
    };

    const handleParse = async () => {
        if (!file) return;

        try {
            setParsing(true);
            setParseError(null);

            const result = await projectsAPI.parseNetlist(projectId, file);

            if (!result.components) {
                throw new Error('No components found in response');
            }

            setParseResult(result);

            const componentCount = Object.keys(result.components).length;

            notifications.show({
                title: 'Netlist Parsed',
                message: `Found ${componentCount} components`,
                color: 'green',
            });

            // Show warnings if any
            if (result.parse_warnings && result.parse_warnings.length > 0) {
                result.parse_warnings.forEach(warning => {
                    notifications.show({
                        title: 'Warning',
                        message: warning,
                        color: 'yellow',
                    });
                });
            }
        } catch (error) {
            console.error('Parse error:', error);

            const errorMessage = error.response?.data?.detail || error.message || 'Failed to parse netlist';
            setParseError(errorMessage);

            notifications.show({
                title: 'Parse Error',
                message: errorMessage,
                color: 'red',
            });
        } finally {
            setParsing(false);
        }
    };

    const handleSaveClick = () => {
        // If components already exist, show confirmation dialog
        if (hasExistingComponents) {
            modals.openConfirmModal({
                title: 'Overwrite Existing Components?',
                centered: true,
                children: (
                    <Stack gap="sm">
                        <Alert icon={<IconAlertTriangle size={16} />} color="orange">
                            <Text size="sm" fw={500}>
                                Warning: This action cannot be undone
                            </Text>
                        </Alert>
                        <Text size="sm">
                            This project currently has <strong>{existingComponentCount} component(s)</strong>.
                            Uploading this new netlist will permanently delete all existing components and their configurations.
                        </Text>
                        <Text size="sm">
                            This includes:
                        </Text>
                        <List size="sm" spacing="xs">
                            <List.Item>All component FIT rates</List.Item>
                            <List.Item>All failure mode distributions</List.Item>
                            <List.Item>All subcircuit descriptions</List.Item>
                            <List.Item>Any FMEDA analysis results</List.Item>
                        </List>
                        <Text size="sm" fw={500}>
                            Are you absolutely sure you want to continue?
                        </Text>
                    </Stack>
                ),
                labels: { confirm: 'Yes, Overwrite Components', cancel: 'Cancel' },
                confirmProps: { color: 'red' },
                onConfirm: () => handleSave(true),
            });
        } else {
            // No existing components, save directly
            handleSave(false);
        }
    };

    const handleSave = async (replaceExisting) => {
        if (!parseResult || !parseResult.components) return;

        try {
            setSaving(true);

            // Convert components object to array format expected by API
            const componentsArray = Object.entries(parseResult.components).map(([name, data]) => ({
                name: data.name || name,
                type: data.type,
                subtype: data.subtype,
                description: data.description,
                value: data.value,          // ✅ ADD THIS LINE
                unit: data.unit,            // ✅ ADD THIS LINE
                model: data.model,
                nodes: data.nodes,
                is_subcircuit: data.is_subcircuit,
                is_unknown: data.is_unknown,
                needs_attention: data.needs_attention,
                needs_attention_reasons: data.needs_attention_reasons || [],
            }));

            // Prepare full request body with all required fields
            const requestBody = {
                components: componentsArray,
                node_component_dependency: parseResult.node_component_dependency || {},
                replace_existing: replaceExisting,
                netlist_filename: file.name,
            };

            await projectsAPI.saveComponents(projectId, requestBody);

            notifications.show({
                title: 'Success',
                message: replaceExisting
                    ? 'Components replaced successfully'
                    : 'Components saved successfully',
                color: 'green',
            });

            // Reset state and refresh parent
            setFile(null);
            setParseResult(null);
            onSuccess();
        } catch (error) {
            console.error('Save error:', error);
            notifications.show({
                title: 'Save Error',
                message: error.response?.data?.detail || 'Failed to save components',
                color: 'red',
            });
        } finally {
            setSaving(false);
        }
    };

    // Convert components object to array for display
    const getComponentsArray = () => {
        if (!parseResult || !parseResult.components) return [];
        return Object.entries(parseResult.components).map(([name, data]) => ({
            name: data.name || name,
            type: data.type,
            subtype: data.subtype,
        }));
    };

    const componentsArray = getComponentsArray();

    const handleChangeFile = () => {
        setFile(null);
        setParseResult(null);
        setParseError(null);
    };

    return (
        <Stack gap="lg">
            {/* Warning if components already exist */}
            {hasExistingComponents && (
                <Alert icon={<IconAlertTriangle size={16} />} color="orange" title="Components Already Exist">
                    <Text size="sm">
                        This project has <strong>{existingComponentCount} existing component(s)</strong>.
                        Uploading a new netlist will <strong>permanently delete</strong> all existing
                        components and their configurations. You will be asked to confirm before overwriting.
                    </Text>
                </Alert>
            )}

            {/* Only show upload section if no file selected */}
            {!file && (
                <Stack gap="md">
                    <Group gap="xs">
                        <Text fw={500} size="lg">
                            Upload SPICE Netlist
                        </Text>
                        <Tooltip
                            label="In LTSpice, use the View and Edit SPICE Netlist format"
                            multiline
                            w={300}
                            withArrow
                        >
                            <ActionIcon variant="subtle" color="gray" size="sm">
                                <IconQuestionMark size={16} />
                            </ActionIcon>
                        </Tooltip>
                    </Group>
                    <Text size="sm" c="dimmed">
                        Upload a .net file to automatically parse components and their connections
                    </Text>

                    <Dropzone
                        onDrop={handleDrop}
                        accept={['.net']}
                        maxSize={5 * 1024 ** 2}
                        multiple={false}
                    >
                        <Group justify="center" gap="xl" style={{ minHeight: 120, pointerEvents: 'none' }}>
                            <Dropzone.Accept>
                                <IconUpload size={50} stroke={1.5} />
                            </Dropzone.Accept>
                            <Dropzone.Reject>
                                <IconX size={50} stroke={1.5} />
                            </Dropzone.Reject>
                            <Dropzone.Idle>
                                <IconFileText size={50} stroke={1.5} />
                            </Dropzone.Idle>

                            <div>
                                <Text size="xl" inline>
                                    Drag .net file here or click to select
                                </Text>
                                <Text size="sm" c="dimmed" inline mt={7}>
                                    Maximum file size: 5MB
                                </Text>
                            </div>
                        </Group>
                    </Dropzone>
                </Stack>
            )}

            {/* File selected, waiting to parse */}
            {file && !parseResult && !parseError && (
                <Alert color="blue">
                    <Group justify="space-between">
                        <Group>
                            <IconFileText size={20} />
                            <Text size="sm">{file.name}</Text>
                        </Group>
                        <Group gap="xs">
                            <Button variant="subtle" onClick={handleChangeFile}>
                                Change File
                            </Button>
                            <Button onClick={handleParse} loading={parsing}>
                                Parse Netlist
                            </Button>
                        </Group>
                    </Group>
                </Alert>
            )}

            {/* Parsing Error Display */}
            {parseError && (
                <Stack gap="md">
                    <Group>
                        <IconAlertCircle size={24} color="red" />
                        <div>
                            <Text fw={500} size="lg">
                                Parsing Unsuccessful
                            </Text>
                            <Text size="sm" c="dimmed">
                                {file?.name}
                            </Text>
                        </div>
                    </Group>

                    <Alert icon={<IconAlertCircle size={16} />} color="red" variant="light">
                        <Text size="sm">
                            {parseError}
                        </Text>
                    </Alert>

                    <Group justify="flex-end">
                        <Button variant="subtle" onClick={handleChangeFile}>
                            Try Different File
                        </Button>
                        <Button onClick={handleParse} loading={parsing} variant="light">
                            Retry Parse
                        </Button>
                    </Group>
                </Stack>
            )}

            {/* Parsing Success Display */}
            {parseResult && (
                <Stack gap="md">
                    <Group>
                        <IconCheck size={24} color="green" />
                        <div>
                            <Text fw={500} size="lg">
                                Netlist Parsed Successfully
                            </Text>
                            <Text size="sm" c="dimmed">
                                {file.name}
                            </Text>
                        </div>
                    </Group>

                    <Alert color="green" variant="light">
                        <Text size="sm" fw={500} mb="xs">
                            Found {componentsArray.length} components:
                        </Text>
                        <List size="sm" spacing="xs">
                            {componentsArray.slice(0, 10).map((comp, idx) => (
                                <List.Item key={idx}>
                                    <strong>{comp.name}</strong> - {comp.type}
                                    {comp.subtype && ` (${comp.subtype})`}
                                </List.Item>
                            ))}
                            {componentsArray.length > 10 && (
                                <List.Item>
                                    <Text fs="italic">
                                        ... and {componentsArray.length - 10} more
                                    </Text>
                                </List.Item>
                            )}
                        </List>
                    </Alert>

                    <Group justify="flex-end">
                        <Button variant="subtle" onClick={handleChangeFile}>
                            Change File
                        </Button>
                        <Button
                            onClick={handleSaveClick}
                            loading={saving}
                            color={hasExistingComponents ? 'red' : 'blue'}
                        >
                            {hasExistingComponents ? 'Replace Existing Components' : 'Save Components'}
                        </Button>
                    </Group>
                </Stack>
            )}
        </Stack>
    );
}

export default NetlistUpload;