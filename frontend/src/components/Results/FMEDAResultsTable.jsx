import { useState, useEffect } from 'react';
import {
    Stack,
    Text,
    Card,
    Group,
    Button,
    Badge,
    Table,
    ScrollArea,
    Loader,
    Center,
    Alert,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconDownload, IconAlertCircle } from '@tabler/icons-react';
import { processingAPI } from '../../api/client';
import { useTierStatus } from '../../hooks/useTierStatus';
import { formatFIT, getCoverageBadgeColor, downloadBlob, truncate } from '../../utils/helpers';
import { FMEDA_COLUMNS, COLUMN_LABELS } from '../../utils/constants';
import ExportButton from './ExportButton';

function FMEDAResultsTable({ projectId, mechanisms }) {
    const [rows, setRows] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const { tierLevel, tierInfo } = useTierStatus();

    useEffect(() => {
        fetchResults();
    }, [projectId]);

    const fetchResults = async () => {
        try {
            setLoading(true);
            setError(null);
            const data = await processingAPI.getFMEDARows(projectId);
            setRows(data);
        } catch (err) {
            console.error('Error fetching results:', err);
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    // Get mechanism name by ID
    const getMechanismName = (mechanismId) => {
        if (!mechanismId || !mechanisms) return 'N/A';
        const mechanism = mechanisms.find((m) => m.id === mechanismId);
        return mechanism ? mechanism.name : 'N/A';
    };

    // Get visible columns based on tier
    const getVisibleColumns = () => {
        if (tierLevel === 3) return FMEDA_COLUMNS.LATENT;
        if (tierLevel === 2) return FMEDA_COLUMNS.RESIDUAL;
        return FMEDA_COLUMNS.CORE;
    };

    const visibleColumns = getVisibleColumns();

    // Calculate summary statistics
    const totalResidualFIT = rows.reduce((sum, row) => sum + (row.residual_fit || 0), 0);
    const totalLatentFIT = rows.reduce((sum, row) => sum + (row.latent_fit || 0), 0);

    if (loading) {
        return (
            <Center h={200}>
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

    if (rows.length === 0) {
        return (
            <Card padding="lg" withBorder>
                <Stack align="center" gap="sm">
                    <Text c="dimmed" size="lg">
                        No results yet
                    </Text>
                    <Text size="sm" c="dimmed">
                        Process the project to generate FMEDA results
                    </Text>
                </Stack>
            </Card>
        );
    }

    return (
        <Stack gap="lg">
            {/* Summary Card */}
            <Card padding="lg" withBorder>
                <Group justify="space-between">
                    <div>
                        <Text fw={500} size="lg">
                            FMEDA Results Summary
                        </Text>
                        <Text size="sm" c="dimmed">
                            Tier {tierLevel}: {tierInfo?.displayName}
                        </Text>
                    </div>
                    <Group>
                        <div>
                            <Text size="xs" c="dimmed" ta="right">
                                Total Residual FIT
                            </Text>
                            <Text size="xl" fw={700} ta="right">
                                {formatFIT(totalResidualFIT)}
                            </Text>
                        </div>
                        {tierLevel >= 3 && (
                            <div>
                                <Text size="xs" c="dimmed" ta="right">
                                    Total Latent FIT
                                </Text>
                                <Text size="xl" fw={700} ta="right">
                                    {formatFIT(totalLatentFIT)}
                                </Text>
                            </div>
                        )}
                        <Badge size="lg" color="blue">
                            {rows.length} Rows
                        </Badge>
                    </Group>
                </Group>
            </Card>

            {/* Actions */}
            <Group justify="space-between">
                <Text size="sm" c="dimmed">
                    Showing all {rows.length} FMEDA analysis rows
                </Text>
                <ExportButton projectId={projectId} />
            </Group>

            {/* Results Table */}
            <Card padding="md" withBorder>
                <ScrollArea>
                    <Table highlightOnHover withTableBorder withColumnBorders>
                        <Table.Thead>
                            <Table.Tr>
                                {visibleColumns.map((column) => (
                                    <Table.Th key={column}>
                                        <Text size="xs" fw={700}>
                                            {COLUMN_LABELS[column]}
                                        </Text>
                                    </Table.Th>
                                ))}
                            </Table.Tr>
                        </Table.Thead>
                        <Table.Tbody>
                            {rows.map((row, idx) => (
                                <Table.Tr key={idx}>
                                    {visibleColumns.map((column) => (
                                        <Table.Td key={column}>
                                            {column === 'component_name' && (
                                                <Text size="sm" fw={500}>
                                                    {row[column]}
                                                </Text>
                                            )}
                                            {column === 'component_type' && (
                                                <Text size="sm">{row[column]}</Text>
                                            )}
                                            {column === 'failure_rate_fit' && (
                                                <Text size="sm">{formatFIT(row[column])}</Text>
                                            )}
                                            {column === 'failure_mode' && (
                                                <Text size="sm">{row[column]}</Text>
                                            )}
                                            {column === 'failure_mode_distribution' && (
                                                <Text size="sm">{row[column]}%</Text>
                                            )}
                                            {column === 'failure_cause' && (
                                                <Text size="sm" style={{ maxWidth: 200 }}>
                                                    {truncate(row[column], 80)}
                                                </Text>
                                            )}
                                            {column === 'effect_of_failure' && (
                                                <Text size="sm" style={{ maxWidth: 200 }}>
                                                    {truncate(row[column], 80)}
                                                </Text>
                                            )}
                                            {column === 'safety_mechanism_id' && (
                                                <Text size="sm">{getMechanismName(row[column])}</Text>
                                            )}
                                            {column === 'failure_mode_coverage' && (
                                                <Badge color={getCoverageBadgeColor(row[column])} variant="filled">
                                                    {row[column]}
                                                </Badge>
                                            )}
                                            {column === 'violates_safety_goal' && (
                                                <Badge color={row[column] ? 'red' : 'green'} variant="light">
                                                    {row[column] ? 'Yes' : 'No'}
                                                </Badge>
                                            )}
                                            {column === 'residual_fit' && (
                                                <Text size="sm" fw={500}>
                                                    {formatFIT(row[column])}
                                                </Text>
                                            )}
                                            {column === 'latent_failure_cause' && (
                                                <Text size="sm" style={{ maxWidth: 200 }}>
                                                    {truncate(row[column], 80)}
                                                </Text>
                                            )}
                                            {column === 'latent_safety_mechanism_id' && (
                                                <Text size="sm">{getMechanismName(row[column])}</Text>
                                            )}
                                            {column === 'latent_coverage' && (
                                                <Badge color={getCoverageBadgeColor(row[column])} variant="filled">
                                                    {row[column]}
                                                </Badge>
                                            )}
                                            {column === 'latent_fit' && (
                                                <Text size="sm" fw={500}>
                                                    {formatFIT(row[column])}
                                                </Text>
                                            )}
                                        </Table.Td>
                                    ))}
                                </Table.Tr>
                            ))}
                        </Table.Tbody>
                    </Table>
                </ScrollArea>
            </Card>
        </Stack>
    );
}

export default FMEDAResultsTable;