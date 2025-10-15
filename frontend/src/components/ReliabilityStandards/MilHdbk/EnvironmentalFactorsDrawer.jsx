// frontend/src/components/ReliabilityStandards/MilHdbk/EnvironmentalFactorsDrawer.jsx

/**
 * EnvironmentalFactorsDrawer Component
 * 
 * Displays a comprehensive table of all MIL-HDBK-217F environmental factors
 * in a right-side drawer. Shows Environment, π_E Symbol, and Description columns.
 */

import { Drawer, Table, Text, ScrollArea, Badge, Stack, Group } from '@mantine/core';

function EnvironmentalFactorsDrawer({ opened, onClose, factors }) {
    // Generate table rows
    const rows = factors.map((factor) => (
        <Table.Tr key={factor.id}>
            {/* Environment Column */}
            <Table.Td>
                <Text fw={500} size="sm">
                    {factor.environment}
                </Text>
            </Table.Td>

            {/* π_E Symbol Column */}
            <Table.Td>
                <Group gap="xs">
                    <Badge variant="light" size="lg" color="blue">
                        {factor.symbol}
                    </Badge>
                    <Text size="xs" c="dimmed">
                        π_E = {factor.pi_e_value}
                    </Text>
                </Group>
            </Table.Td>

            {/* Description Column */}
            <Table.Td>
                <Text size="sm">
                    {factor.description}
                </Text>
            </Table.Td>
        </Table.Tr>
    ));

    return (
        <Drawer
            opened={opened}
            onClose={onClose}
            title="MIL-HDBK-217F Environmental Factors"
            position="right"
            size="xl"
            overlayProps={{ opacity: 0.5, blur: 4 }}
        >
            <Stack gap="md">
                {/* Description */}
                <Text size="sm" c="dimmed">
                    Environmental factors (π_E) are multipliers used in MIL-HDBK-217F to adjust
                    component failure rates based on operational environment. These factors account
                    for the stress conditions equipment experiences in different environments.
                </Text>

                {/* Table */}
                <ScrollArea>
                    <Table striped highlightOnHover>
                        <Table.Thead>
                            <Table.Tr>
                                <Table.Th w={180}>Environment</Table.Th>
                                <Table.Th w={180}>π_E Symbol</Table.Th>
                                <Table.Th>Description</Table.Th>
                            </Table.Tr>
                        </Table.Thead>
                        <Table.Tbody>{rows}</Table.Tbody>
                    </Table>
                </ScrollArea>

                {/* Footer Note */}
                <Text size="xs" c="dimmed" ta="center" mt="md">
                    Source: MIL-HDBK-217F Notice 1, Table 3-2: Environmental Symbol and Description
                </Text>
            </Stack>
        </Drawer>
    );
}

export default EnvironmentalFactorsDrawer;