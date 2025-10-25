// frontend/src/components/MIL217F/BulkCalculatorModal.tsx

/**
 * BulkCalculatorModal - Modal wrapper for BulkFitCalculator
 * Replaces the accordion for bulk FIT calculation
 */

import { Modal, Text } from '@mantine/core';
import { BulkFitCalculator } from './BulkFitCalculator';

interface BulkCalculatorModalProps {
    opened: boolean;
    onClose: () => void;
    projectId: string;
    onComponentsUpdated: () => void;
}

const BulkCalculatorModal = ({
    opened,
    onClose,
    projectId,
    onComponentsUpdated,
}: BulkCalculatorModalProps) => {
    return (
        <Modal
            opened={opened}
            onClose={onClose}
            title={
                <Text size="lg" fw={600}>
                    Bulk FIT Calculator
                </Text>
            }
            size="xl"
            centered
        >
            <BulkFitCalculator
                projectId={projectId}
                onComponentsUpdated={onComponentsUpdated}
            />
        </Modal>
    );
};

export default BulkCalculatorModal;