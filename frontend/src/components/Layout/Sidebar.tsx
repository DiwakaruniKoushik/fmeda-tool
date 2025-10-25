/**
 * Collapsible sidebar navigation
 */

import { Stack, NavLink, Divider } from '@mantine/core';
import { IconSettings } from '@tabler/icons-react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useEffect } from 'react';
import { useProjects } from '@/hooks';

interface SidebarProps {
    onClose: () => void;
}

export const Sidebar = ({ onClose }: SidebarProps) => {
    const navigate = useNavigate();
    const location = useLocation();
    const { projects, fetchProjects } = useProjects();

    // Fetch projects on mount
    useEffect(() => {
        fetchProjects();
    }, [fetchProjects]);

    // Show all projects sorted by name
    const allProjects = [...projects].sort((a, b) => a.name.localeCompare(b.name));

    const handleProjectClick = (projectId: string) => {
        navigate(`/projects/${projectId}`);
        onClose();
    };

    const handleSettingsClick = () => {
        navigate('/settings');
        onClose();
    };

    return (
        <Stack h="100%" justify="space-between">
            {/* Top section - All Projects (scrollable) */}
            <Stack gap="xs" p="md" style={{ flex: 1, overflow: 'auto' }}>
                <NavLink
                    label="Projects"
                    variant="subtle"
                    disabled
                    styles={{ label: { fontSize: '12px', fontWeight: 600, textTransform: 'uppercase' } }}
                />

                {allProjects.length === 0 ? (
                    <NavLink
                        label="No projects"
                        variant="subtle"
                        disabled
                        styles={{ label: { fontSize: '14px', color: 'dimmed' } }}
                    />
                ) : (
                    allProjects.map(project => (
                        <NavLink
                            key={project.id}
                            label={project.name}
                            onClick={() => handleProjectClick(project.id)}
                            active={location.pathname === `/projects/${project.id}`}
                        />
                    ))
                )}
            </Stack>

            {/* Bottom section - Settings */}
            <Stack gap="md" p="md">
                <Divider />

                {/* Settings button */}
                <NavLink
                    label="Settings"
                    leftSection={<IconSettings size={18} />}
                    onClick={handleSettingsClick}
                    active={location.pathname === '/settings'}
                />
            </Stack>
        </Stack>
    );
};