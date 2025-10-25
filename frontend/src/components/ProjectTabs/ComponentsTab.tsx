// // frontend/src/components/ProjectTabs/ComponentsTab.tsx
// /**
//  * Components Tab - Clean Architecture
//  * Handles standard selection, configuration, and component management
//  */

// import { useEffect, useState, useMemo } from 'react';
// import {
//     Stack,
//     Card,
//     Text,
//     Group,
//     Badge,
//     Alert,
//     Table,
//     ScrollArea,
//     ActionIcon,
//     Tooltip,
//     Loader,
//     Center,
//     Paper,
//     Select,
//     Button,
// } from '@mantine/core';
// import {
//     IconAlertCircle,
//     IconSettings,
//     IconArrowUp,
//     IconArrowDown,
//     IconRefresh,
// } from '@tabler/icons-react';
// import { notifications } from '@mantine/notifications';
// import { modals } from '@mantine/modals';
// import { Project, Component } from '@/types';
// import { useComponents } from '@/hooks';
// import { formatFitRate } from '@/utils/formatting';
// import ComponentFilters from '@/components/Components/ComponentFilters';
// import ComponentConfigModal from '@/components/Components/ComponentConfigModal';
// import MIL217FConfigSection from '@/components/MIL217F/MIL217FConfigSection';
// import * as projectsApi from '@/api/projects';

// interface ComponentsTabProps {
//     project: Project | null;
//     hasComponents: boolean; // ✅ NEW: Prop to check if components exist
//     onProjectUpdate: () => void;
// }

// const ComponentsTab = ({ project, hasComponents, onProjectUpdate }: ComponentsTabProps) => {
//     const {
//         components,
//         filteredComponents,
//         loading,
//         stats,
//         filters,
//         setFilters,
//         fetchComponents,
//     } = useComponents(project?.id || '');

//     const [selectedComponent, setSelectedComponent] = useState<Component | null>(null);
//     const [configModalOpened, setConfigModalOpened] = useState(false);
//     const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
//     const [switchingStandard, setSwitchingStandard] = useState(false);

//     // Check if standard is selected
//     const hasStandard = !!project?.reliability_standard;

//     // Fetch components when project loads
//     useEffect(() => {
//         if (project?.id && hasComponents) {
//             fetchComponents();
//         }
//     }, [project?.id, hasComponents, fetchComponents]);

//     // ✅ NEW: Show message if no components yet
//     if (!hasComponents) {
//         return (
//             <Alert
//                 icon={<IconAlertCircle size={20} />}
//                 title="No Components Yet"
//                 color="blue"
//                 variant="light"
//             >
//                 <Stack gap="sm">
//                     <Text size="sm">
//                         You need to upload and process a netlist file before you can configure components.
//                     </Text>
//                     <Text size="sm">
//                         Go to the <strong>Netlist</strong> tab to upload your <code>.net</code> file and create components from it.
//                     </Text>
//                     <Text size="sm" c="dimmed">
//                         Once your netlist is processed, you'll be able to:
//                     </Text>
//                     <ul style={{ marginTop: 8, paddingLeft: 20 }}>
//                         <li><Text size="sm" c="dimmed">Select a reliability standard (MIL-HDBK-217F or IEC 62380)</Text></li>
//                         <li><Text size="sm" c="dimmed">Configure component-level reliability parameters</Text></li>
//                         <li><Text size="sm" c="dimmed">Calculate FIT rates for each component</Text></li>
//                     </ul>
//                 </Stack>
//             </Alert>
//         );
//     }

//     /**
//      * Handle initial standard selection (first time)
//      */
//     const handleSelectStandard = async (standard: string) => {
//         if (!project) return;

//         setSwitchingStandard(true);
//         try {
//             await projectsApi.switchReliabilityStandard(project.id, {
//                 reliability_standard: standard,
//             });

//             notifications.show({
//                 title: 'Standard Selected',
//                 message: `${standard} has been set for this project`,
//                 color: 'green',
//             });

//             onProjectUpdate();
//             fetchComponents();
//         } catch (error: any) {
//             notifications.show({
//                 title: 'Error',
//                 message: error.detail || 'Failed to set reliability standard',
//                 color: 'red',
//             });
//         } finally {
//             setSwitchingStandard(false);
//         }
//     };

//     /**
//      * Handle switching to a different standard (with confirmation)
//      */
//     const handleSwitchStandard = () => {
//         if (!project) return;

//         modals.openConfirmModal({
//             title: 'Change Reliability Standard',
//             children: (
//                 <Stack gap="sm">
//                     <Text size="sm">
//                         Change the reliability standard for this project?
//                     </Text>
//                     <Text size="sm" c="dimmed">
//                         Current: <strong>{project.reliability_standard}</strong>
//                     </Text>
//                     <Text size="sm" c="dimmed">
//                         This will update component subtypes. Existing FIT calculations will be preserved where possible.
//                     </Text>
//                     <Select
//                         label="New Standard"
//                         data={[
//                             { value: 'MIL_HDBK_217F', label: 'MIL-HDBK-217F' },
//                             { value: 'IEC_62380', label: 'IEC 62380 (Coming Soon)', disabled: true },
//                         ]}
//                         onChange={(value) => {
//                             if (value) {
//                                 modals.closeAll();
//                                 performStandardSwitch(value);
//                             }
//                         }}
//                     />
//                 </Stack>
//             ),
//             labels: { confirm: 'Change', cancel: 'Cancel' },
//             confirmProps: { style: { display: 'none' } }, // Hide confirm, use select onChange
//         });
//     };

//     /**
//      * Actually perform the standard switch
//      */
//     const performStandardSwitch = async (newStandard: string) => {
//         if (!project) return;

//         setSwitchingStandard(true);
//         try {
//             await projectsApi.switchReliabilityStandard(project.id, {
//                 reliability_standard: newStandard,
//             });

//             notifications.show({
//                 title: 'Standard Changed',
//                 message: `Successfully switched to ${newStandard}`,
//                 color: 'green',
//             });

//             onProjectUpdate();
//             fetchComponents();
//         } catch (error: any) {
//             notifications.show({
//                 title: 'Error',
//                 message: error.detail || 'Failed to switch standard',
//                 color: 'red',
//             });
//         } finally {
//             setSwitchingStandard(false);
//         }
//     };

//     /**
//      * Sort components by FIT rate
//      */
//     const sortedComponents = useMemo(() => {
//         return [...filteredComponents].sort((a, b) => {
//             if (a.fit_rate === null && b.fit_rate === null) return 0;
//             if (a.fit_rate === null) return 1;
//             if (b.fit_rate === null) return -1;
//             return sortOrder === 'asc' ? a.fit_rate - b.fit_rate : b.fit_rate - a.fit_rate;
//         });
//     }, [filteredComponents, sortOrder]);

//     /**
//      * Handle configure component click
//      */
//     const handleConfigureComponent = (component: Component) => {
//         setSelectedComponent(component);
//         setConfigModalOpened(true);
//     };

//     /**
//      * Handle component update
//      */
//     const handleComponentUpdated = () => {
//         fetchComponents();
//         onProjectUpdate();
//     };

//     return (
//         <Stack gap="md">
//             {/* Standard Selection (if not yet selected) */}
//             {!hasStandard && (
//                 <Alert
//                     icon={<IconAlertCircle size={16} />}
//                     title="Select Reliability Standard"
//                     color="blue"
//                 >
//                     <Stack gap="md">
//                         <Text size="sm">
//                             Choose which reliability standard to use for calculating component failure rates.
//                         </Text>
//                         <Select
//                             label="Reliability Standard"
//                             placeholder="Select standard"
//                             data={[
//                                 { value: 'MIL_HDBK_217F', label: 'MIL-HDBK-217F' },
//                                 { value: 'IEC_62380', label: 'IEC 62380 (Coming Soon)', disabled: true },
//                             ]}
//                             onChange={(value) => value && handleSelectStandard(value)}
//                             disabled={switchingStandard}
//                         />
//                     </Stack>
//                 </Alert>
//             )}

//             {/* Standard switcher (if already selected) */}
//             {hasStandard && (
//                 <Card shadow="sm" padding="md" radius="md" withBorder>
//                     <Group justify="space-between">
//                         <div>
//                             <Text size="sm" fw={500} component="div">
//                                 Current Standard: <Badge size="lg" variant='light'>{project.reliability_standard}</Badge>
//                             </Text>
//                             {/* <Badge size="lg" variant="light" mt={4}>
//                                 {project.reliability_standard}
//                             </Badge> */}
//                         </div>
//                         <Button
//                             variant="light"
//                             size="xs"
//                             leftSection={<IconRefresh size={14} />}
//                             onClick={handleSwitchStandard}
//                             loading={switchingStandard}
//                         >
//                             Change Standard
//                         </Button>
//                     </Group>
//                 </Card>
//             )}

//             {/* Standard-Specific Configuration Section */}
//             {hasStandard && project.reliability_standard === 'MIL_HDBK_217F' && (
//                 <MIL217FConfigSection project={project} onConfigUpdated={handleComponentUpdated} />
//             )}

//             {/* Statistics */}
//             {hasStandard && (
//                 <Group grow>
//                     <Paper shadow="xs" p="md" withBorder>
//                         <Text size="xs" c="dimmed" tt="uppercase" mb={4}>
//                             Total Components
//                         </Text>
//                         <Text size="xl" fw={700}>
//                             {stats.total}
//                         </Text>
//                     </Paper>
//                     <Paper shadow="xs" p="md" withBorder>
//                         <Text size="xs" c="dimmed" tt="uppercase" mb={4}>
//                             Configured
//                         </Text>
//                         <Text size="xl" fw={700} c="green">
//                             {stats.configured}
//                         </Text>
//                     </Paper>
//                     <Paper shadow="xs" p="md" withBorder>
//                         <Text size="xs" c="dimmed" tt="uppercase" mb={4}>
//                             Needs Attention
//                         </Text>
//                         <Text size="xl" fw={700} c="orange">
//                             {stats.needingAttention}
//                         </Text>
//                     </Paper>
//                     <Paper shadow="xs" p="md" withBorder>
//                         <Text size="xs" c="dimmed" tt="uppercase" mb={4}>
//                             Total FIT
//                         </Text>
//                         <Text size="xl" fw={700}>
//                             {stats.totalFit ? formatFitRate(stats.totalFit) : '—'}
//                         </Text>
//                     </Paper>
//                 </Group>
//             )}

//             {/* Component Table */}
//             <Card shadow="sm" padding="lg" radius="md" withBorder>
//                 <Stack gap="md">
//                     <Group justify="space-between">
//                         <div>
//                             <Text size="lg" fw={600}>
//                                 Components
//                             </Text>
//                             <Text size="sm" c="dimmed">
//                                 {hasStandard
//                                     ? 'Configure individual components'
//                                     : 'Select a reliability standard to configure components'}
//                             </Text>
//                         </div>
//                     </Group>

//                     {/* Filters */}
//                     {hasStandard && (
//                         <ComponentFilters
//                             filters={filters}
//                             onFiltersChange={setFilters}
//                             components={components}
//                         />
//                     )}

//                     {/* Loading */}
//                     {loading && (
//                         <Center p="xl">
//                             <Loader />
//                         </Center>
//                     )}

//                     {/* Components Table */}
//                     {!loading && components.length > 0 && (
//                         <ScrollArea>
//                             <Table highlightOnHover striped>
//                                 <Table.Thead>
//                                     <Table.Tr>
//                                         <Table.Th>Name</Table.Th>
//                                         <Table.Th>Type</Table.Th>
//                                         <Table.Th>Subtype</Table.Th>
//                                         <Table.Th>Value</Table.Th>
//                                         <Table.Th>
//                                             <Group gap="xs">
//                                                 FIT Rate
//                                                 {hasStandard && (
//                                                     <Tooltip label={`Sort ${sortOrder === 'asc' ? 'descending' : 'ascending'}`}>
//                                                         <ActionIcon
//                                                             size="sm"
//                                                             variant="subtle"
//                                                             onClick={() => setSortOrder(prev => prev === 'asc' ? 'desc' : 'asc')}
//                                                         >
//                                                             {sortOrder === 'asc' ? (
//                                                                 <IconArrowUp size={14} />
//                                                             ) : (
//                                                                 <IconArrowDown size={14} />
//                                                             )}
//                                                         </ActionIcon>
//                                                     </Tooltip>
//                                                 )}
//                                             </Group>
//                                         </Table.Th>
//                                         <Table.Th>Status</Table.Th>
//                                         <Table.Th>Actions</Table.Th>
//                                     </Table.Tr>
//                                 </Table.Thead>
//                                 <Table.Tbody>
//                                     {sortedComponents.map((component) => (
//                                         <Table.Tr key={component.id}>
//                                             <Table.Td>
//                                                 <Text size="sm" fw={500}>
//                                                     {component.name}
//                                                 </Text>
//                                             </Table.Td>
//                                             <Table.Td>
//                                                 <Badge size="sm" variant="light">
//                                                     {component.type}
//                                                 </Badge>
//                                             </Table.Td>
//                                             <Table.Td>
//                                                 <Text size="sm" c="dimmed">
//                                                     {component.subtype}
//                                                 </Text>
//                                             </Table.Td>
//                                             <Table.Td>
//                                                 <Text size="sm">
//                                                     {component.value !== null
//                                                         ? `${component.value} ${component.unit || ''}`
//                                                         : component.model || '—'}
//                                                 </Text>
//                                             </Table.Td>
//                                             <Table.Td>
//                                                 <Text size="sm" fw={500}>
//                                                     {component.fit_rate !== null
//                                                         ? formatFitRate(component.fit_rate)
//                                                         : '—'}
//                                                 </Text>
//                                             </Table.Td>
//                                             <Table.Td>
//                                                 {component.fit_rate !== null ? (
//                                                     <Badge size="sm" color="green">
//                                                         Configured
//                                                     </Badge>
//                                                 ) : (
//                                                     <Badge size="sm" color="orange">
//                                                         Needs Config
//                                                     </Badge>
//                                                 )}
//                                             </Table.Td>
//                                             <Table.Td>
//                                                 <Tooltip label={hasStandard ? 'Configure component' : 'Select a standard first'}>
//                                                     <ActionIcon
//                                                         variant="light"
//                                                         onClick={() => handleConfigureComponent(component)}
//                                                         disabled={!hasStandard}
//                                                     >
//                                                         <IconSettings size={16} />
//                                                     </ActionIcon>
//                                                 </Tooltip>
//                                             </Table.Td>
//                                         </Table.Tr>
//                                     ))}
//                                 </Table.Tbody>
//                             </Table>
//                         </ScrollArea>
//                     )}
//                 </Stack>
//             </Card>

//             {/* Component Configuration Modal */}
//             {selectedComponent && hasStandard && (
//                 <ComponentConfigModal
//                     opened={configModalOpened}
//                     onClose={() => {
//                         setConfigModalOpened(false);
//                         setSelectedComponent(null);
//                     }}
//                     project={project}
//                     component={selectedComponent}
//                     onComponentUpdated={handleComponentUpdated}
//                 />
//             )}
//         </Stack>
//     );
// };

// export default ComponentsTab;



// frontend/src/components/ProjectTabs/ComponentsTab.tsx

/**
 * Components Tab - Clean Architecture with Modal-Based Configuration
 * Handles standard selection, configuration, and component management
 */

import { useEffect, useState, useMemo } from 'react';
import {
    Stack,
    Card,
    Text,
    Group,
    Badge,
    Alert,
    Table,
    ScrollArea,
    ActionIcon,
    Tooltip,
    Loader,
    Center,
    Paper,
    Select,
    Button,
} from '@mantine/core';
import {
    IconAlertCircle,
    IconSettings,
    IconArrowUp,
    IconArrowDown,
    IconRefresh,
    IconCalculator,
} from '@tabler/icons-react';
import { notifications } from '@mantine/notifications';
import { modals } from '@mantine/modals';
import { Project, Component } from '@/types';
import { useComponents } from '@/hooks';
import { formatFitRate } from '@/utils/formatting';
import ComponentFilters from '@/components/Components/ComponentFilters';
import ComponentConfigModal from '@/components/Components/ComponentConfigModal';
import ProjectConfigModal from '@/components/MIL217F/ProjectConfigModal';
import BulkCalculatorModal from '@/components/MIL217F/BulkCalculatorModal';
import * as projectsApi from '@/api/projects';
import * as mil217fApi from '@/api/mil217f';

interface ComponentsTabProps {
    project: Project | null;
    hasComponents: boolean;
    onProjectUpdate: () => void;
}

const ComponentsTab = ({ project, hasComponents, onProjectUpdate }: ComponentsTabProps) => {
    const {
        components,
        filteredComponents,
        loading,
        stats,
        filters,
        setFilters,
        fetchComponents,
    } = useComponents(project?.id || '');

    const [selectedComponent, setSelectedComponent] = useState<Component | null>(null);
    const [configModalOpened, setConfigModalOpened] = useState(false);
    const [projectConfigModalOpened, setProjectConfigModalOpened] = useState(false);
    const [bulkCalculatorModalOpened, setBulkCalculatorModalOpened] = useState(false);
    const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
    const [switchingStandard, setSwitchingStandard] = useState(false);
    const [hasProjectConfig, setHasProjectConfig] = useState(false);

    // Check if standard is selected
    const hasStandard = !!project?.reliability_standard;

    // Fetch components when project loads
    useEffect(() => {
        if (project?.id && hasComponents) {
            fetchComponents();
        }
    }, [project?.id, hasComponents, fetchComponents]);

    /**
     * Check if project has configuration and auto-open modal if not
     */
    useEffect(() => {
        if (!project?.id || !hasStandard || project.reliability_standard !== 'MIL_HDBK_217F') {
            return;
        }

        const checkProjectConfig = async () => {
            try {
                await mil217fApi.getMil217fConfig(project.id);
                setHasProjectConfig(true);
            } catch (error: any) {
                if (error.status_code === 404) {
                    // No config exists - auto-open the modal
                    setHasProjectConfig(false);
                    setProjectConfigModalOpened(true);
                }
            }
        };

        checkProjectConfig();
    }, [project?.id, hasStandard, project?.reliability_standard]);

    // Show message if no components yet
    if (!hasComponents) {
        return (
            <Alert
                icon={<IconAlertCircle size={20} />}
                title="No Components Yet"
                color="blue"
                variant="light"
            >
                <Stack gap="sm">
                    <Text size="sm">
                        You need to upload and process a netlist file before you can configure components.
                    </Text>
                    <Text size="sm">
                        Go to the <strong>Netlist</strong> tab to upload your <code>.net</code> file and
                        create components from it.
                    </Text>
                </Stack>
            </Alert>
        );
    }

    // Prompt for standard selection if not set
    if (!hasStandard) {
        return (
            <Alert
                icon={<IconAlertCircle size={20} />}
                title="Select Reliability Standard"
                color="blue"
                variant="light"
            >
                <Stack gap="md">
                    <Text size="sm">
                        Please select a reliability standard to begin component configuration.
                    </Text>
                    <Select
                        label="Reliability Standard"
                        placeholder="Choose a standard"
                        data={[
                            {
                                value: 'MIL_HDBK_217F',
                                label: 'MIL-HDBK-217F (Military Handbook)',
                            },
                            {
                                value: 'IEC_62380',
                                label: 'IEC 62380 (Coming Soon)',
                                disabled: true,
                            },
                        ]}
                        onChange={async (value) => {
                            if (!value || !project) return;
                            setSwitchingStandard(true);
                            try {
                                await projectsApi.switchReliabilityStandard(project.id, {
                                    reliability_standard: value as any,
                                });
                                notifications.show({
                                    title: 'Standard Selected',
                                    message: `Switched to ${value}`,
                                    color: 'green',
                                });
                                onProjectUpdate();
                            } catch (error: any) {
                                notifications.show({
                                    title: 'Error',
                                    message: error.detail || 'Failed to switch standard',
                                    color: 'red',
                                });
                            } finally {
                                setSwitchingStandard(false);
                            }
                        }}
                        disabled={switchingStandard}
                    />
                </Stack>
            </Alert>
        );
    }

    /**
     * Handle standard change confirmation
     */
    const handleStandardChange = (newStandard: string) => {
        modals.openConfirmModal({
            title: 'Switch Reliability Standard?',
            children: (
                <Stack gap="sm">
                    <Text size="sm">
                        Switching standards will update all component subtypes and clear any
                        standard-specific configuration data.
                    </Text>
                    <Text size="sm" fw={600}>
                        This action cannot be undone.
                    </Text>
                </Stack>
            ),
            labels: { confirm: 'Switch Standard', cancel: 'Cancel' },
            confirmProps: { color: 'orange' },
            onConfirm: async () => {
                if (!project) return;
                setSwitchingStandard(true);
                try {
                    const response = await projectsApi.switchReliabilityStandard(project.id, {
                        reliability_standard: newStandard as any,
                    });
                    notifications.show({
                        title: 'Standard Switched',
                        message: `Updated ${response.components_updated} components to ${newStandard}`,
                        color: 'green',
                    });
                    onProjectUpdate();
                    fetchComponents();
                } catch (error: any) {
                    notifications.show({
                        title: 'Error',
                        message: error.detail || 'Failed to switch standard',
                        color: 'red',
                    });
                } finally {
                    setSwitchingStandard(false);
                }
            },
        });
    };

    /**
     * Handle component configuration
     */
    const handleConfigureComponent = (component: Component) => {
        setSelectedComponent(component);
        setConfigModalOpened(true);
    };

    /**
     * Handle component update callback
     */
    const handleComponentUpdated = () => {
        fetchComponents();
        onProjectUpdate();
    };

    /**
     * Sort components by FIT rate
     */
    const sortedComponents = useMemo(() => {
        const sorted = [...filteredComponents];
        sorted.sort((a, b) => {
            const aFit = a.fit_rate ?? -Infinity;
            const bFit = b.fit_rate ?? -Infinity;
            return sortOrder === 'asc' ? aFit - bFit : bFit - aFit;
        });
        return sorted;
    }, [filteredComponents, sortOrder]);

    return (
        <Stack gap="md">
            {/* Standard Selection Card */}
            <Card shadow="sm" padding="lg" radius="md" withBorder>
                <Stack gap="md">
                    <div>
                        <Text size="lg" fw={600}>
                            Reliability Standard
                        </Text>
                        <Text size="sm" c="dimmed">
                            Select the standard for FIT rate calculations
                        </Text>
                    </div>

                    <Group>
                        <Select
                            label="Active Standard"
                            placeholder="Select standard"
                            data={[
                                {
                                    value: 'MIL_HDBK_217F',
                                    label: 'MIL-HDBK-217F (Military Handbook)',
                                },
                                {
                                    value: 'IEC_62380',
                                    label: 'IEC 62380 (Coming Soon)',
                                    disabled: true,
                                },
                            ]}
                            value={project?.reliability_standard || ''}
                            onChange={(value) => value && handleStandardChange(value)}
                            disabled={switchingStandard}
                            style={{ flex: 1 }}
                        />
                        {switchingStandard && <Loader size="sm" />}
                    </Group>

                    {/* MIL-217F Configuration Buttons */}
                    {project?.reliability_standard === 'MIL_HDBK_217F' && (
                        <>
                            <Alert
                                icon={<IconAlertCircle size={16} />}
                                color="blue"
                                variant="light"
                            >
                                <Text size="sm">
                                    Configure your project settings and use the bulk calculator to set FIT
                                    rates for all components at once.
                                </Text>
                            </Alert>

                            <Group grow>
                                <Button
                                    leftSection={<IconSettings size={16} />}
                                    variant="light"
                                    onClick={() => setProjectConfigModalOpened(true)}
                                >
                                    Project Configuration
                                </Button>
                                <Button
                                    leftSection={<IconCalculator size={16} />}
                                    variant="light"
                                    onClick={() => setBulkCalculatorModalOpened(true)}
                                    disabled={!hasProjectConfig}
                                >
                                    Bulk FIT Calculator
                                </Button>
                            </Group>
                        </>
                    )}
                </Stack>
            </Card>


            {/* Component Stats */}
            <Group justify='space-between' preventGrowOverflow={false} grow>
                <Paper shadow="xs" p="md" radius="md" withBorder>
                    <Group justify="space-between">
                        <div>
                            <Text size="xs" c="dimmed" tt="uppercase" fw={700}>
                                Total Components
                            </Text>
                            <Text size="xl" fw={700}>
                                {stats.total}
                            </Text>
                        </div>
                        <div>
                            <Text size="xs" c="dimmed" tt="uppercase" fw={700}>
                                Configured
                            </Text>
                            <Text size="xl" fw={700} c="green">
                                {stats.configured}
                            </Text>
                        </div>
                        <div>
                            <Text size="xs" c="dimmed" tt="uppercase" fw={700}>
                                Needs Attention
                            </Text>
                            <Text size="xl" fw={700} c="red">
                                {stats.needingAttention}
                            </Text>
                        </div>
                    </Group>
                </Paper>
                <Paper shadow="xs" p="md" radius="md" withBorder>
                    <div>
                        <Text size="xs" c="dimmed" tt="uppercase" fw={700}>
                            Total FIT
                        </Text>
                        <Text size="xl" fw={700} c="blue">
                            {stats.totalFit ? formatFitRate(stats.totalFit) : '—'}
                        </Text>
                    </div>
                </Paper>
            </Group>
            {/* Filters */}
            <ComponentFilters filters={filters} onFiltersChange={setFilters} components={components} />

            {/* Components Table */}
            <Card shadow="sm" padding="lg" radius="md" withBorder>
                <Stack gap="md">
                    <Group justify="space-between">
                        <div>
                            <Text size="lg" fw={600}>
                                Components
                            </Text>
                            <Text size="sm" c="dimmed">
                                {filteredComponents.length} of {components.length} components
                            </Text>
                        </div>
                        {/* <Tooltip label="Refresh components">
                            <ActionIcon
                                variant="light"
                                onClick={() => fetchComponents()}
                                loading={loading}
                            >
                                <IconRefresh size={16} />
                            </ActionIcon>
                        </Tooltip> */}
                    </Group>

                    {loading ? (
                        <Center p="xl">
                            <Loader />
                        </Center>
                    ) : filteredComponents.length === 0 ? (
                        <Alert icon={<IconAlertCircle size={16} />} color="blue" variant="light">
                            No components match the current filters.
                        </Alert>
                    ) : (
                        // <ScrollArea>
                        <Table.ScrollContainer minWidth={1000} maxHeight={500}>

                            <Table striped highlightOnHover stickyHeader>
                                <Table.Thead>
                                    <Table.Tr>
                                        <Table.Th>Name</Table.Th>
                                        <Table.Th>Type</Table.Th>
                                        <Table.Th>Subtype</Table.Th>
                                        <Table.Th>Value</Table.Th>
                                        <Table.Th>
                                            <Group gap={4}>
                                                FIT Rate
                                                {hasStandard && (
                                                    <Tooltip
                                                        label={`Sort ${sortOrder === 'asc'
                                                            ? 'descending'
                                                            : 'ascending'
                                                            }`}
                                                    >
                                                        <ActionIcon
                                                            size="sm"
                                                            variant="subtle"
                                                            onClick={() =>
                                                                setSortOrder((prev) =>
                                                                    prev === 'asc' ? 'desc' : 'asc'
                                                                )
                                                            }
                                                        >
                                                            {sortOrder === 'asc' ? (
                                                                <IconArrowUp size={14} />
                                                            ) : (
                                                                <IconArrowDown size={14} />
                                                            )}
                                                        </ActionIcon>
                                                    </Tooltip>
                                                )}
                                            </Group>
                                        </Table.Th>
                                        <Table.Th>Status</Table.Th>
                                        <Table.Th>Actions</Table.Th>
                                    </Table.Tr>
                                </Table.Thead>
                                <Table.Tbody>
                                    {sortedComponents.map((component) => (
                                        <Table.Tr key={component.id}>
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
                                                <Text size="sm" c="dimmed">
                                                    {component.subtype}
                                                </Text>
                                            </Table.Td>
                                            <Table.Td>
                                                <Text size="sm">
                                                    {component.value !== null
                                                        ? `${component.value} ${component.unit || ''}`
                                                        : component.model || '—'}
                                                </Text>
                                            </Table.Td>
                                            <Table.Td>
                                                <Text size="sm" fw={500}>
                                                    {formatFitRate(component.fit_rate)}
                                                </Text>
                                            </Table.Td>
                                            <Table.Td>
                                                {component.needs_attention ? (
                                                    <Badge color="red" size="sm">
                                                        Needs Attention
                                                    </Badge>
                                                ) : component.fit_rate !== null ? (
                                                    <Badge color="green" size="sm">
                                                        Configured
                                                    </Badge>
                                                ) : (
                                                    <Badge color="gray" size="sm">
                                                        Pending
                                                    </Badge>
                                                )}
                                            </Table.Td>
                                            <Table.Td>
                                                <Tooltip
                                                    label={
                                                        hasStandard
                                                            ? 'Configure component'
                                                            : 'Select a standard first'
                                                    }
                                                >
                                                    <ActionIcon
                                                        variant="light"
                                                        onClick={() =>
                                                            handleConfigureComponent(component)
                                                        }
                                                        disabled={!hasProjectConfig}
                                                    >
                                                        <IconSettings size={16} />
                                                    </ActionIcon>
                                                </Tooltip>
                                            </Table.Td>
                                        </Table.Tr>
                                    ))}
                                </Table.Tbody>
                            </Table>
                        </Table.ScrollContainer>
                    )}
                </Stack>
            </Card>

            {/* Component Configuration Modal */}
            {selectedComponent && hasStandard && (
                <ComponentConfigModal
                    opened={configModalOpened}
                    onClose={() => {
                        setConfigModalOpened(false);
                        setSelectedComponent(null);
                    }}
                    project={project}
                    component={selectedComponent}
                    onComponentUpdated={handleComponentUpdated}
                />
            )}

            {/* Project Configuration Modal */}
            {project && project.reliability_standard === 'MIL_HDBK_217F' && (
                <ProjectConfigModal
                    opened={projectConfigModalOpened}
                    onClose={() => setProjectConfigModalOpened(false)}
                    project={project}
                    onConfigUpdated={() => {
                        handleComponentUpdated();
                        setHasProjectConfig(true);
                    }}
                />
            )}

            {/* Bulk Calculator Modal */}
            {project && project.reliability_standard === 'MIL_HDBK_217F' && (
                <BulkCalculatorModal
                    opened={bulkCalculatorModalOpened}
                    onClose={() => setBulkCalculatorModalOpened(false)}
                    projectId={project.id}
                    onComponentsUpdated={handleComponentUpdated}
                />
            )}
        </Stack>
    );
};

export default ComponentsTab;