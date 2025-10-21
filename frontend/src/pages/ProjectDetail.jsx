// frontend/src/pages/ProjectDetail.jsx

import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
    Title,
    Text,
    Button,
    Group,
    Stack,
    Tabs,
    Loader,
    Center,
    Alert,
    Paper,
    Badge,
    Tooltip,
    Box,
} from '@mantine/core';
import {
    IconArrowLeft,
    IconAlertCircle,
    IconTarget,
    IconShield,
    IconUpload,
    IconSettings,
    IconPlayerPlay,
    IconChartBar,
    IconInfoCircle,
} from '@tabler/icons-react';
import { useProject } from '../hooks/useProjects';
import { useTierStatus } from '../hooks/useTierStatus';
import SafetyGoalsList from '../components/SafetyGoals/SafetyGoalsList';
import SafetyMechanismsList from '../components/SafetyMechanisms/SafetyMechanismsList';
import NetlistUpload from '../components/Netlist/NetlistUpload';
import ComponentConfiguration from '../components/Netlist/ComponentConfiguration';
import ProcessingPanel from '../components/Processing/ProcessingPanel';
import FMEDAResultsTable from '../components/Results/FMEDAResultsTable';
import MilHdbkSetup from '../components/ReliabilityStandards/MilHdbk/MilHdbkSetup';
import Mil217fSetup from '../components/ReliabilityStandards/MilHdbk/Mil217fSetup';
import Mil217fComponentConfig from '../components/ReliabilityStandards/MilHdbk/Mil217fComponentConfig';

/**
 * Get the appropriate setup component for the project's reliability standard
 * @param {string} reliabilityStandard - The reliability standard enum value
 * @returns {React.Component|null} Component for that standard, or null if none
 */
function getStandardSetupComponent(reliabilityStandard) {
    const components = {
        'MIL_HDBK_217F': MilHdbkSetup,
        // Future standards:
        // 'IEC_62380': IecSetup,
        // 'TELCORDIA': TelcordiaSetup,
    };

    return components[reliabilityStandard] || null;
}

function ProjectDetail() {
    const { projectId } = useParams();
    const navigate = useNavigate();
    const [activeTab, setActiveTab] = useState('setup');

    const { project, components, safetyGoals, safetyMechanisms, loading, error, refresh } =
        useProject(projectId);
    const { tierLevel } = useTierStatus();

    if (loading) {
        return (
            <Center h={400}>
                <Loader size="lg" />
            </Center>
        );
    }

    if (error) {
        return (
            <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">
                {error}
            </Alert>
        );
    }

    if (!project) {
        return (
            <Alert icon={<IconAlertCircle size={16} />} title="Not Found" color="yellow">
                Project not found
            </Alert>
        );
    }

    // Check if project is ready for processing
    const hasComponents = components.length > 0;
    const hasValidComponents = components.every(c => !c.needs_attention);
    const hasGoals = safetyGoals.length >= 1 && safetyGoals.length <= 3;
    const hasMechanisms = safetyMechanisms.length >= 1 && safetyMechanisms.length <= 5;

    // For Tier 1, mechanisms are optional
    const mechanismsRequired = tierLevel >= 2;
    const readyForProcessing = hasComponents && hasValidComponents && hasGoals &&
        (!mechanismsRequired || hasMechanisms);

    // Tab configuration
    const tabConfig = [
        {
            value: 'setup',
            label: 'Setup',
            icon: <IconTarget size={20} />,
            description: 'Configure safety goals and mechanisms',
        },
        {
            value: 'netlist',
            label: 'Netlist',
            icon: <IconUpload size={20} />,
            description: 'Upload and parse schematic',
        },
        {
            value: 'components',
            label: 'Components',
            icon: <IconSettings size={20} />,
            description: 'Configure FIT rates and failure modes',
        },
        {
            value: 'process',
            label: 'Process',
            icon: <IconPlayerPlay size={20} />,
            description: 'Run FMEDA analysis',
        },
        {
            value: 'results',
            label: 'Results',
            icon: <IconChartBar size={20} />,
            description: 'View and export analysis',
        },
    ];

    // Render tab content based on active tab
    const renderTabContent = () => {
        switch (activeTab) {
            case 'setup':
                // Get standard-specific setup component
                const StandardSetupComponent = getStandardSetupComponent(project.reliability_standard);

                return (
                    <Stack gap="lg" pt="md">
                        {/* Safety Goals - Always shown */}
                        <div>
                            <Title order={3} mb="md">
                                <Group gap="xs">
                                    <IconTarget size={20} />
                                    <span>Safety Goals</span>
                                </Group>
                            </Title>
                            <SafetyGoalsList
                                projectId={projectId}
                                goals={safetyGoals}
                                onRefresh={refresh}
                            />
                        </div>

                        {/* Safety Mechanisms - Only shown in Tier 2+ */}
                        {tierLevel >= 2 && (
                            <div>
                                <Group justify="space-between" mb="md">
                                    <Title order={3}>
                                        <Group gap="xs">
                                            <IconShield size={20} />
                                            <span>Safety Mechanisms</span>
                                        </Group>
                                    </Title>
                                    <Text size="sm" c="dimmed">
                                        Required
                                    </Text>
                                </Group>
                                <SafetyMechanismsList
                                    projectId={projectId}
                                    mechanisms={safetyMechanisms}
                                    onRefresh={refresh}
                                />
                            </div>
                        )}

                        {/* Environmental Factor - Shown if standard requires it */}
                        {StandardSetupComponent && (
                            <div>
                                <StandardSetupComponent
                                    project={project}
                                    onUpdate={refresh}
                                />
                            </div>
                        )}

                        {/* Info note if mechanisms exist in Tier 1 */}
                        {tierLevel === 1 && safetyMechanisms.length > 0 && (
                            <Alert icon={<IconInfoCircle size={16} />} color="blue">
                                <Text size="sm">
                                    <strong>Note:</strong> You have created {safetyMechanisms.length} safety
                                    mechanism(s), but they are hidden and not used in Tier 1 (Core Product).
                                    Upgrade to Tier 2 (Residual Analysis) to view and use mechanisms in analysis.
                                </Text>
                            </Alert>
                        )}
                    </Stack>
                );

            case 'netlist':
                return (
                    <div style={{ paddingTop: 'var(--mantine-spacing-md)' }}>
                        <NetlistUpload
                            projectId={projectId}
                            hasExistingComponents={hasComponents}
                            existingComponentCount={components.length}
                            onSuccess={refresh}
                        />
                    </div>
                );

            case 'components':
                // Check if MIL-HDBK-217F for enhanced component config
                const isMil217f = project.reliability_standard === 'MIL_HDBK_217F';

                return (
                    <div style={{ paddingTop: 'var(--mantine-spacing-md)' }}>
                        {isMil217f ? (
                            <Mil217fComponentConfig
                                projectId={projectId}
                                components={components}
                                onRefresh={refresh}
                            />
                        ) : (
                            <ComponentConfiguration
                                projectId={projectId}
                                project={project}
                                components={components}
                                netlistFilename={project?.netlist_filename}
                                onRefresh={refresh}
                            />
                        )}
                    </div>
                );

            case 'process':
                return (
                    <div style={{ paddingTop: 'var(--mantine-spacing-md)' }}>
                        <ProcessingPanel
                            projectId={projectId}
                            project={project}
                            readyForProcessing={readyForProcessing}
                            onComplete={() => setActiveTab('results')}
                        />
                    </div>
                );

            case 'results':
                return (
                    <div style={{ paddingTop: 'var(--mantine-spacing-md)' }}>
                        <FMEDAResultsTable projectId={projectId} mechanisms={safetyMechanisms} />
                    </div>
                );

            default:
                return null;
        }
    };

    return (
        <Stack gap="lg">
            {/* Header */}
            <div>
                <Group justify='space-between'>
                    <Group>
                        <Button
                            variant="subtle"
                            onClick={() => navigate('/dashboard')}
                        >
                            <IconArrowLeft />
                        </Button>
                        <div>
                            <Title order={1}>
                                {project.name}
                            </Title>
                            {project.description && (
                                <Text c="dimmed" size="sm" mt="xs">
                                    {project.description}
                                </Text>
                            )}
                        </div>
                    </Group>
                    <Group>
                        <Badge size="lg" variant="light">
                            {components.length} Components
                        </Badge>
                        <Badge size="lg" variant="light" color="blue">
                            {safetyGoals.length}/3 Goals
                        </Badge>
                        {/* Only show mechanisms badge in Tier 2+ */}
                        {mechanismsRequired && (
                            <Badge size="lg" variant="light" color="cyan">
                                {safetyMechanisms.length}/5 Mechanisms
                            </Badge>
                        )}
                    </Group>
                </Group>
            </div>

            {/* Ready for processing indicator */}
            {!readyForProcessing && (
                <Alert icon={<IconAlertCircle size={16} />} color="yellow">
                    <Text size="sm" fw={500}>Project setup incomplete:</Text>
                    <ul style={{ margin: '0.5rem 0 0 0', paddingLeft: '1.5rem' }}>
                        {!hasComponents && <li>Upload and parse a netlist</li>}
                        {hasComponents && !hasValidComponents && <li>Fix component validation issues</li>}
                        {!hasGoals && <li>Add 1-3 safety goals</li>}
                        {mechanismsRequired && !hasMechanisms && <li>Add 1-5 safety mechanisms</li>}
                    </ul>
                </Alert>
            )}

            {/* Main Tabs Interface */}
            <Paper shadow="sm" p="md" withBorder>
                <Tabs value={activeTab} onChange={setActiveTab}>
                    <Tabs.List grow>
                        {tabConfig.map((tab) => (
                            <Tabs.Tab
                                key={tab.value}
                                value={tab.value}
                                leftSection={tab.icon}
                            >
                                <Group gap="xs">
                                    <span>{tab.label}</span>
                                    <Tooltip
                                        label={tab.description}
                                        position="top"
                                        withArrow
                                    >
                                        <Box
                                            component="span"
                                            style={{
                                                display: 'inline-flex',
                                                alignItems: 'center',
                                                cursor: 'help',
                                            }}
                                        >
                                            <IconInfoCircle size={14} opacity={0.6} />
                                        </Box>
                                    </Tooltip>
                                </Group>
                            </Tabs.Tab>
                        ))}
                    </Tabs.List>

                    {/* Tab Panels */}
                    <Tabs.Panel value="setup" pt="md">
                        {renderTabContent()}
                    </Tabs.Panel>
                    <Tabs.Panel value="netlist" pt="md">
                        {renderTabContent()}
                    </Tabs.Panel>
                    <Tabs.Panel value="components" pt="md">
                        {renderTabContent()}
                    </Tabs.Panel>
                    <Tabs.Panel value="process" pt="md">
                        {renderTabContent()}
                    </Tabs.Panel>
                    <Tabs.Panel value="results" pt="md">
                        {renderTabContent()}
                    </Tabs.Panel>
                </Tabs>
            </Paper>
        </Stack>
    );
}

export default ProjectDetail;