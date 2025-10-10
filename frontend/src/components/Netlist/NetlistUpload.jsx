import { useState } from 'react';
import { Stack, Text, Button, Group, Card, Alert, Badge, List } from '@mantine/core';
import { Dropzone } from '@mantine/dropzone';
import { notifications } from '@mantine/notifications';
import { IconUpload, IconX, IconFileText, IconCheck, IconAlertCircle } from '@tabler/icons-react';
import { projectsAPI } from '../../api/client';

function NetlistUpload({ projectId, onSuccess }) {
    const [file, setFile] = useState(null);
    const [parsing, setParsing] = useState(false);
    const [parseResult, setParseResult] = useState(null);
    const [saving, setSaving] = useState(false);

    const handleDrop = (files) => {
        if (files.length > 0) {
            setFile(files[0]);
            setParseResult(null);
        }
    };

    const handleParse = async () => {
        if (!file) return;

        try {
            setParsing(true);
            const result = await projectsAPI.parseNetlist(projectId, file);

            console.log('Parse result:', result); // Debug log

            // API returns components as an object/dictionary, not array
            if (!result.components) {
                throw new Error('No components found in response');
            }

            setParseResult(result);

            // Count components (keys in the object)
            const componentCount = Object.keys(result.components).length;

            notifications.show({
                title: 'Success',
                message: `Parsed ${componentCount} components successfully`,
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
            notifications.show({
                title: 'Parse Error',
                message: error.response?.data?.detail || error.message || 'Failed to parse netlist',
                color: 'red',
            });
        } finally {
            setParsing(false);
        }
    };

    const handleSave = async () => {
        if (!parseResult || !parseResult.components) return;

        try {
            setSaving(true);

            // Convert components object to array format expected by API
            const componentsArray = Object.entries(parseResult.components).map(([name, data]) => ({
                name: data.name || name,
                type: data.type,
                subtype: data.subtype,
                description: data.description,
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
                replace_existing: false,
                netlist_filename: file.name,  // ADD THIS LINE - Send the original filename
            };

            await projectsAPI.saveComponents(projectId, requestBody);

            notifications.show({
                title: 'Success',
                message: 'Components saved successfully',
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

    return (
        <Stack gap="lg">
            <Card padding="lg" withBorder>
                <Stack gap="md">
                    <div>
                        <Text fw={500} size="lg" mb="xs">
                            Upload SPICE Netlist
                        </Text>
                        <Text size="sm" c="dimmed">
                            Upload a .net file to automatically parse components and their connections
                        </Text>
                    </div>

                    <Dropzone
                        onDrop={handleDrop}
                        accept={['.net']}
                        maxSize={5 * 1024 ** 2} // 5MB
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

                    {file && !parseResult && (
                        <Alert color="blue">
                            <Group justify="space-between">
                                <Group>
                                    <IconFileText size={20} />
                                    <Text size="sm">{file.name}</Text>
                                </Group>
                                <Button onClick={handleParse} loading={parsing}>
                                    Parse Netlist
                                </Button>
                            </Group>
                        </Alert>
                    )}
                </Stack>
            </Card >

            {parseResult && componentsArray.length > 0 && (
                <Card padding="lg" withBorder>
                    <Stack gap="md">
                        <Group justify="space-between">
                            <div>
                                <Group gap="xs">
                                    <IconCheck size={20} color="green" />
                                    <Text fw={500} size="lg">
                                        Parse Successful
                                    </Text>
                                </Group>
                                <Text size="sm" c="dimmed" mt="xs">
                                    Review the parsed components below before saving
                                </Text>
                            </div>
                            <Badge size="lg" color="green">
                                {componentsArray.length} components
                            </Badge>
                        </Group>

                        {parseResult.parse_warnings && parseResult.parse_warnings.length > 0 && (
                            <Alert icon={<IconAlertCircle size={16} />} color="yellow">
                                <Text size="sm" fw={500} mb="xs">
                                    Parse Warnings:
                                </Text>
                                <List size="sm" spacing="xs">
                                    {parseResult.parse_warnings.map((warning, idx) => (
                                        <List.Item key={idx}>{warning}</List.Item>
                                    ))}
                                </List>
                            </Alert>
                        )}

                        <Alert icon={<IconAlertCircle size={16} />} color="blue">
                            <Text size="sm" fw={500} mb="xs">
                                Parsed Components:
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

                        {parseResult.statistics && (
                            <Alert color="gray" variant="light">
                                <Text size="sm" fw={500} mb="xs">
                                    Statistics:
                                </Text>
                                <Group gap="md">
                                    {Object.entries(parseResult.statistics).map(([key, value]) => (
                                        <Badge key={key} variant="light">
                                            {key}: {value}
                                        </Badge>
                                    ))}
                                </Group>
                            </Alert>
                        )}

                        <Group justify="flex-end">
                            <Button variant="subtle" onClick={() => {
                                setFile(null);
                                setParseResult(null);
                            }}>
                                Cancel
                            </Button>
                            <Button onClick={handleSave} loading={saving}>
                                Save Components
                            </Button>
                        </Group>
                    </Stack>
                </Card>
            )
            }
        </Stack >
    );
}

export default NetlistUpload;