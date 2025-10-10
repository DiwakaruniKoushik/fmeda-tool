import { useState } from 'react';
import { Button } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconDownload } from '@tabler/icons-react';
import { processingAPI } from '../../api/client';
import { downloadBlob } from '../../utils/helpers';

function ExportButton({ projectId }) {
    const [loading, setLoading] = useState(false);

    const handleExport = async () => {
        try {
            setLoading(true);
            const response = await processingAPI.exportResults(projectId, 'excel');

            // Extract filename from Content-Disposition header if available
            const contentDisposition = response.headers['content-disposition'];
            let filename = 'fmeda_results.xlsx';

            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="?(.+)"?/);
                if (filenameMatch) {
                    filename = filenameMatch[1];
                }
            }

            // Download the file
            downloadBlob(response.data, filename);

            notifications.show({
                title: 'Success',
                message: 'Results exported successfully',
                color: 'green',
            });
        } catch (error) {
            console.error('Export error:', error);
            notifications.show({
                title: 'Export Error',
                message: error.response?.data?.detail || 'Failed to export results',
                color: 'red',
            });
        } finally {
            setLoading(false);
        }
    };

    return (
        <Button
            leftSection={<IconDownload size={16} />}
            onClick={handleExport}
            loading={loading}
        >
            Export to Excel
        </Button>
    );
}

export default ExportButton;