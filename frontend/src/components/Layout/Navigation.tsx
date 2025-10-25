// /**
//  * Simplified top navigation bar - hamburger menu, logo, and search
//  */

// import { useEffect, useState } from 'react';
// import { Group, Text, ActionIcon, Autocomplete } from '@mantine/core';
// import { IconMenu2, IconSearch } from '@tabler/icons-react';
// import { useNavigate } from 'react-router-dom';
// import { useProjects } from '@/hooks';

// interface NavigationProps {
//     onToggleNavbar: () => void;
// }

// export const Navigation = ({ onToggleNavbar }: NavigationProps) => {
//     const navigate = useNavigate();
//     const { projects, fetchProjects } = useProjects();
//     const [searchValue, setSearchValue] = useState('');

//     // Fetch projects on mount
//     useEffect(() => {
//         fetchProjects();
//     }, [fetchProjects]);

//     // Filter projects based on search
//     const filteredProjects = projects
//         .filter(p => p.name.toLowerCase().includes(searchValue.toLowerCase()))
//         .map(p => ({ value: p.id, label: p.name }));

//     const handleSearchSelect = (value: string) => {
//         const project = projects.find(p => p.id === value);
//         if (project) {
//             navigate(`/projects/${project.id}`);
//             setSearchValue('');
//         }
//     };

//     return (
//         <Group h="100%" px="md" justify="space-between">
//             <Group justify='flex-start'>
//                 {/* Left: Hamburger menu */}
//                 <ActionIcon
//                     variant="default"
//                     onClick={onToggleNavbar}
//                     size="lg"
//                     title="Toggle navigation"
//                 >
//                     <IconMenu2 size={18} />
//                 </ActionIcon>

//                 {/* Center: Logo/Title */}
//                 <Group gap="sm" style={{ cursor: 'pointer' }} onClick={() => navigate('/')}>
//                     <Text size="xl" fw={700} c="blue">
//                         FMEDA Tool
//                     </Text>
//                 </Group>
//             </Group>


//             {/* Right: Search bar */}
//             <Autocomplete
//                 placeholder="Search projects..."
//                 leftSection={<IconSearch size={16} />}
//                 data={filteredProjects}
//                 value={searchValue}
//                 onChange={setSearchValue}
//                 onOptionSubmit={handleSearchSelect}
//                 limit={5}
//                 style={{ width: 500 }}
//             />
//         </Group>
//     );
// };

/**
 * Simplified top navigation bar - hamburger menu, logo, and search
 */
import { useEffect, useState } from 'react';
import { Group, Text, ActionIcon, Autocomplete, Box } from '@mantine/core';
import { IconMenu2, IconSearch } from '@tabler/icons-react';
import { useNavigate } from 'react-router-dom';
import { useProjects } from '@/hooks';

interface NavigationProps {
    onToggleNavbar: () => void;
}

export const Navigation = ({ onToggleNavbar }: NavigationProps) => {
    const navigate = useNavigate();
    const { projects, fetchProjects } = useProjects();
    const [searchValue, setSearchValue] = useState('');

    // Fetch projects on mount
    useEffect(() => {
        fetchProjects();
    }, [fetchProjects]);

    // Filter projects based on search
    const filteredProjects = projects
        .filter(p => p.name.toLowerCase().includes(searchValue.toLowerCase()))
        .map(p => ({ value: p.id, label: p.name }));

    const handleSearchSelect = (value: string) => {
        const project = projects.find(p => p.id === value);
        if (project) {
            navigate(`/projects/${project.id}`);
            setSearchValue('');
        }
    };

    return (
        <Group h="100%" px="md" justify="space-between" wrap="nowrap">
            {/* Left section: Hamburger menu + Logo */}
            <Group justify='flex-start' style={{ flex: 1 }}>
                <ActionIcon
                    variant="default"
                    onClick={onToggleNavbar}
                    size="lg"
                    title="Toggle navigation"
                >
                    <IconMenu2 size={18} />
                </ActionIcon>
                <Group gap="sm" style={{ cursor: 'pointer' }} onClick={() => navigate('/')}>
                    <Text size="xl" fw={700} c="blue">
                        FMEDA Tool
                    </Text>
                </Group>
            </Group>

            {/* Center section: Search bar */}
            <Box style={{ flex: 1, display: 'flex', justifyContent: 'center' }}>
                <Autocomplete
                    placeholder="Search projects..."
                    leftSection={<IconSearch size={16} />}
                    data={filteredProjects}
                    value={searchValue}
                    onChange={setSearchValue}
                    onOptionSubmit={handleSearchSelect}
                    limit={5}
                    style={{ width: 500 }}
                />
            </Box>

            {/* Right section: Empty (for balance) */}
            <Box style={{ flex: 1 }} />
        </Group>
    );
};