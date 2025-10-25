// frontend/src/components/ProjectTabs/NetlistTab.tsx
/**
 * Netlist Tab - Upload and parse LTSpice netlist files
 */

import { useState } from 'react';
import {
    Stack,
    Text,
    Card,
    Group,
    Button,
    Alert,
    Badge,
    Table,
    Loader,
    Center,
    ScrollArea,
    List,
} from '@mantine/core';
import { Dropzone, MIME_TYPES } from '@mantine/dropzone';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import {
    IconUpload,
    IconX,
    IconFile,
    IconAlertCircle,
    IconCheck,
    IconInfoCircle,
} from '@tabler/icons-react';
import { Project, ParsedNetlistResponse, ComponentCreateData } from '@/types';
import * as componentsApi from '@/api/components';

interface NetlistTabProps {
    project: Project;
    hasExistingComponents: boolean;
    onNetlistUploaded: () => void;
}

const NetlistTab = ({ project, hasExistingComponents, onNetlistUploaded }: NetlistTabProps) => {
    const [uploading, setUploading] = useState(false);
    const [parsing, setParsing] = useState(false);
    const [creating, setCreating] = useState(false);
    const [parsedData, setParsedData] = useState<ParsedNetlistResponse | null>(null);
    const [selectedFile, setSelectedFile] = useState<File | null>(null);

    /**
     * Handle file selection
     */
    const handleFileSelect = async (files: File[]) => {
        if (files.length === 0) return;

        const file = files[0];

        // Validate file extension
        if (!file.name.endsWith('.net')) {
            notifications.show({
                title: 'Invalid File',
                message: 'Please upload a .net file',
                color: 'red',
            });
            return;
        }

        setSelectedFile(file);

        // Auto-parse the file
        await handleParse(file);
    };

    /**
     * Parse netlist file
     */
    const handleParse = async (file: File) => {
        setParsing(true);
        try {
            const response = await componentsApi.parseNetlist(project.id, file);
            setParsedData(response);

            notifications.show({
                title: 'Netlist Parsed',
                message: `Found ${response.statistics.total_components} component(s)`,
                color: 'green',
            });

            // Show warnings if any
            if (response.parse_warnings.length > 0) {
                notifications.show({
                    title: 'Parse Warnings',
                    message: `${response.parse_warnings.length} warning(s) - check details below`,
                    color: 'yellow',
                });
            }
        } catch (error: any) {
            notifications.show({
                title: 'Parse Error',
                message: error.detail || 'Failed to parse netlist',
                color: 'red',
            });
            setSelectedFile(null);
        } finally {
            setParsing(false);
        }
    };

    /**
     * Create components from parsed data
     */
    const handleCreateComponents = async () => {
        if (!parsedData) return;

        // Warn if replacing existing components
        if (hasExistingComponents) {
            const confirmed = await new Promise<boolean>((resolve) => {
                modals.openConfirmModal({
                    title: 'Replace Existing Components?',
                    children: (
                        <Stack gap="md">
                            <Text>
                                This will <strong>replace all existing components</strong> in this project.
                            </Text>
                            <Text size="sm" c="dimmed">
                                Any configured FIT rates and component settings will be lost. This action cannot be undone.
                            </Text>
                        </Stack>
                    ),
                    labels: { confirm: 'Replace Components', cancel: 'Cancel' },
                    confirmProps: { color: 'red' },
                    onConfirm: () => resolve(true),
                    onCancel: () => resolve(false),
                });
            });

            if (!confirmed) return;
        }

        setCreating(true);
        try {
            // ✅ Convert parsed components object to array
            const componentsArray: ComponentCreateData[] = Object.values(parsedData.components);

            // ✅ Call the correct function with correct field names
            const result = await componentsApi.bulkCreateComponents(project.id, {
                components: componentsArray,
                node_component_dependency: parsedData.node_component_dependency,  // ✅ Correct field name
                replace_existing: true,  // ✅ Required flag
            });

            notifications.show({
                title: 'Success',
                message: `Created ${result.created_count} component(s)`,
                color: 'green',
            });

            // Show errors if any
            if (result.errors.length > 0) {
                notifications.show({
                    title: 'Some Components Failed',
                    message: `${result.errors.length} component(s) had errors`,
                    color: 'yellow',
                });
            }

            // Clear parsed data and refresh project
            setParsedData(null);
            setSelectedFile(null);
            onNetlistUploaded();
        } catch (error: any) {
            console.error('Create components error:', error);  // ✅ Log to console for debugging
            notifications.show({
                title: 'Error',
                message: error.detail || error.message || 'Failed to create components',
                color: 'red',
            });
        } finally {
            setCreating(false);
        }
    };

    /**
     * Reset/cancel parse
     */
    const handleReset = () => {
        setParsedData(null);
        setSelectedFile(null);
    };

    return (
        <Stack gap="md">
            {/* ✅ ENHANCED: Warning if components already exist */}
            {hasExistingComponents && !parsedData && (
                <Alert
                    icon={<IconAlertCircle size={20} />}
                    color="red"
                    title="Warning: Existing Components"
                    variant="light"
                >
                    <Stack gap="xs">
                        <Text size="sm">
                            This project already has configured components. Uploading a new netlist will <strong>permanently delete all existing components</strong> and their configurations.
                        </Text>
                        <Text size="sm" fw={600}>
                            This will erase:
                        </Text>
                        <ul style={{ marginTop: 4, marginBottom: 4, paddingLeft: 20 }}>
                            <li><Text size="sm">All component FIT rate calculations</Text></li>
                            <li><Text size="sm">Subcircuit descriptions</Text></li>
                            <li><Text size="sm">Manual overrides and custom configurations</Text></li>
                            <li><Text size="sm">Component-specific reliability parameters</Text></li>
                        </ul>
                        <Text size="sm" c="red" fw={500}>
                            This action cannot be undone.
                        </Text>
                    </Stack>
                </Alert>
            )}

            {/* Upload area */}
            {!parsedData && (
                <Card shadow="sm" padding="lg" radius="md" withBorder>
                    <Stack gap="md">
                        <div>
                            <Text size="lg" fw={600} mb="xs">
                                Upload Netlist
                            </Text>
                            <Text size="sm" c="dimmed">
                                Upload an LTSpice netlist file (.net) to extract circuit components
                            </Text>
                        </div>

                        <Dropzone
                            onDrop={handleFileSelect}
                            accept={[MIME_TYPES.txt, '.net']}
                            loading={parsing}
                            multiple={false}
                        >
                            <Group justify="center" gap="xl" mih={220} style={{ pointerEvents: 'none' }}>
                                <Dropzone.Accept>
                                    <IconUpload size={52} stroke={1.5} />
                                </Dropzone.Accept>
                                <Dropzone.Reject>
                                    <IconX size={52} stroke={1.5} />
                                </Dropzone.Reject>
                                <Dropzone.Idle>
                                    <IconFile size={52} stroke={1.5} />
                                </Dropzone.Idle>

                                <div>
                                    <Text size="xl" inline>
                                        Drag netlist file here or click to select
                                    </Text>
                                    <Text size="sm" c="dimmed" inline mt={7}>
                                        File should be an LTSpice .net file
                                    </Text>
                                </div>
                            </Group>
                        </Dropzone>

                        {parsing && (
                            <Center>
                                <Loader size="sm" />
                                <Text size="sm" ml="md">
                                    Parsing netlist...
                                </Text>
                            </Center>
                        )}
                    </Stack>
                </Card>
            )}

            {/* Parsed data preview */}
            {parsedData && (
                <>
                    {/* Parse Statistics */}
                    <Card shadow="sm" padding="lg" radius="md" withBorder>
                        <Group justify="space-between" align="flex-start">
                            <div>
                                <Text size="lg" fw={600}>
                                    {selectedFile?.name}
                                </Text>
                                <Text size="sm" c="dimmed">
                                    Netlist parsed successfully
                                </Text>
                            </div>
                            <Group gap="xs">
                                <Badge size="lg" variant="light">
                                    {parsedData.statistics.total_components} Total
                                </Badge>
                                {parsedData.statistics.subcircuits > 0 && (
                                    <Badge size="lg" color="blue" variant="light">
                                        {parsedData.statistics.subcircuits} Subcircuits
                                    </Badge>
                                )}
                                {parsedData.statistics.unknown_types > 0 && (
                                    <Badge size="lg" color="red" variant="light">
                                        {parsedData.statistics.unknown_types} Unknown
                                    </Badge>
                                )}
                            </Group>
                        </Group>
                    </Card>

                    {/* Warnings */}
                    {parsedData.parse_warnings.length > 0 && (
                        <Alert icon={<IconAlertCircle size={16} />} color="yellow" title="Parse Warnings">
                            <List size="sm">
                                {parsedData.parse_warnings.map((warning, idx) => (
                                    <List.Item key={idx}>{warning}</List.Item>
                                ))}
                            </List>
                        </Alert>
                    )}

                    {/* ✅ ENHANCED: Warning if replacing existing components */}
                    {hasExistingComponents && (
                        <Alert
                            icon={<IconAlertCircle size={20} />}
                            color="red"
                            title="⚠️ Warning: You Will Lose All Existing Data"
                            variant="filled"
                        >
                            <Stack gap="xs">
                                <Text size="sm" fw={600}>
                                    Creating these components will permanently delete:
                                </Text>
                                <ul style={{ marginTop: 4, marginBottom: 8, paddingLeft: 20 }}>
                                    <li><Text size="sm">All existing component FIT rate calculations</Text></li>
                                    <li><Text size="sm">All subcircuit descriptions</Text></li>
                                    <li><Text size="sm">All manual overrides and custom configurations</Text></li>
                                    <li><Text size="sm">All component-specific reliability parameters</Text></li>
                                </ul>
                                <Text size="sm" fw={600}>
                                    This action cannot be undone!
                                </Text>
                            </Stack>
                        </Alert>
                    )}

                    {/* Component Preview Table */}
                    <Card withBorder>
                        <Stack gap="md">
                            <Group justify="space-between">
                                <Text fw={500}>Component Preview</Text>
                                <Text size="sm" c="dimmed">
                                    {Object.keys(parsedData.components).length} component(s)
                                </Text>
                            </Group>

                            {/* ✅ Fixed ScrollArea with proper height */}
                            <ScrollArea h={400} type="auto">
                                <Table striped highlightOnHover>
                                    <Table.Thead>
                                        <Table.Tr>
                                            <Table.Th>Name</Table.Th>
                                            <Table.Th>Type</Table.Th>
                                            <Table.Th>Value</Table.Th>
                                            <Table.Th>Nodes</Table.Th>
                                            {/* ✅ Removed Status column */}
                                        </Table.Tr>
                                    </Table.Thead>
                                    <Table.Tbody>
                                        {Object.entries(parsedData.components).map(([name, component]) => (
                                            <Table.Tr key={name}>
                                                <Table.Td>
                                                    <Text size="sm" fw={500}>
                                                        {component.name}
                                                    </Text>
                                                </Table.Td>
                                                <Table.Td>
                                                    <Badge size="sm" variant="light">
                                                        {component.type}
                                                    </Badge>
                                                </Table.Td>
                                                <Table.Td>
                                                    <Text size="sm">
                                                        {component.value !== null && component.value !== undefined
                                                            ? `${component.value} ${component.unit || ''}`
                                                            : component.model || '—'}
                                                    </Text>
                                                </Table.Td>
                                                <Table.Td>
                                                    <Text size="xs" c="dimmed">
                                                        {component.nodes.join(', ')}
                                                    </Text>
                                                </Table.Td>
                                                {/* ✅ Removed Status column cell */}
                                            </Table.Tr>
                                        ))}
                                    </Table.Tbody>
                                </Table>
                            </ScrollArea>
                        </Stack>
                    </Card>

                    {/* Info about next steps */}
                    <Alert icon={<IconInfoCircle size={16} />} color="blue" title="Next Steps">
                        <Text size="sm">
                            After creating components, you'll be able to configure them in the Components tab.
                            Component subtypes will be automatically assigned based on the reliability standard you select.
                        </Text>
                    </Alert>

                    {/* Action Buttons */}
                    <Group justify="flex-end">
                        <Button variant="subtle" onClick={handleReset} disabled={creating}>
                            Cancel
                        </Button>
                        <Button
                            onClick={handleCreateComponents}
                            loading={creating}
                            leftSection={<IconCheck size={16} />}
                            color={hasExistingComponents ? 'red' : 'blue'}
                        >
                            {hasExistingComponents ? 'Replace Components' : 'Create Components'}
                        </Button>
                    </Group>
                </>
            )}
        </Stack>
    );
};

export default NetlistTab;