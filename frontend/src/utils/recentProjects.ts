/**
 * Utility functions for tracking recently accessed projects
 */

const RECENT_PROJECTS_KEY = 'fmeda_recent_projects';
const MAX_RECENT_PROJECTS = 5;

/**
 * Get list of recent project IDs
 */
export const getRecentProjects = (): string[] => {
    try {
        const stored = localStorage.getItem(RECENT_PROJECTS_KEY);
        return stored ? JSON.parse(stored) : [];
    } catch {
        return [];
    }
};

/**
 * Add a project to recent projects list
 * Moves it to the front if already exists
 */
export const addRecentProject = (projectId: string): void => {
    try {
        const recent = getRecentProjects();

        // Remove if already exists
        const filtered = recent.filter(id => id !== projectId);

        // Add to front
        const updated = [projectId, ...filtered].slice(0, MAX_RECENT_PROJECTS);

        localStorage.setItem(RECENT_PROJECTS_KEY, JSON.stringify(updated));
    } catch (error) {
        console.error('Failed to update recent projects:', error);
    }
};