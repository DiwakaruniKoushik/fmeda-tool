import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { MantineProvider } from '@mantine/core';
import { Notifications } from '@mantine/notifications';
import { ModalsProvider } from '@mantine/modals';
import App from './App';
import { theme } from './theme';

// Import Mantine styles
import '@mantine/core/styles.css';
import '@mantine/notifications/styles.css';
import '@mantine/dropzone/styles.css';
import '@mantine/spotlight/styles.css';

ReactDOM.createRoot(document.getElementById('root')).render(
    <React.StrictMode>
        <BrowserRouter>
            {/* Remove defaultColorScheme - let Mantine handle it automatically */}
            <MantineProvider theme={theme}>
                <Notifications position="bottom-center" />
                <ModalsProvider>
                    <App />
                </ModalsProvider>
            </MantineProvider>
        </BrowserRouter>
    </React.StrictMode>
);