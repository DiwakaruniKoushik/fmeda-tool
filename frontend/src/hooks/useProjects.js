import { useState, useEffect, useCallback } from 'react';
import { projectsAPI } from '../api/client';

/**
 * Custom hook to manage projects
 */
export const useProjects = () => {
    const [projects, setProjects] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const fetchProjects = useCallback(async () => {
        try {
            setLoading(true);
            setError(null);
            const data = await projectsAPI.getAll();
            setProjects(data);
        } catch (err) {
            console.error('Error fetching projects:', err);
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchProjects();
    }, [fetchProjects]);

    const createProject = async (projectData) => {
        try {
            const newProject = await projectsAPI.create(projectData);
            setProjects((prev) => [...prev, newProject]);
            return newProject;
        } catch (err) {
            console.error('Error creating project:', err);
            throw err;
        }
    };

    const deleteProject = async (projectId) => {
        try {
            await projectsAPI.delete(projectId);
            setProjects((prev) => prev.filter((p) => p.id !== projectId));
        } catch (err) {
            console.error('Error deleting project:', err);
            throw err;
        }
    };

    return {
        projects,
        loading,
        error,
        refresh: fetchProjects,
        createProject,
        deleteProject,
    };
};

/**
 * Custom hook to manage a single project
 */
export const useProject = (projectId) => {
    const [project, setProject] = useState(null);
    const [components, setComponents] = useState([]);
    const [safetyGoals, setSafetyGoals] = useState([]);
    const [safetyMechanisms, setSafetyMechanisms] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const fetchProject = useCallback(async () => {
        if (!projectId) return;

        try {
            setLoading(true);
            setError(null);

            // Fetch all project data in parallel
            const [projectData, componentsData, goalsData, mechanismsData] = await Promise.all([
                projectsAPI.getById(projectId),
                projectsAPI.getComponents(projectId),
                projectsAPI.getSafetyGoals(projectId),
                projectsAPI.getSafetyMechanisms(projectId),
            ]);

            setProject(projectData);
            setComponents(componentsData);
            setSafetyGoals(goalsData);
            setSafetyMechanisms(mechanismsData);
        } catch (err) {
            console.error('Error fetching project:', err);
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }, [projectId]);

    useEffect(() => {
        fetchProject();
    }, [fetchProject]);

    // Helper methods
    const addSafetyGoal = async (goalData) => {
        try {
            const newGoal = await projectsAPI.createSafetyGoal(projectId, goalData);
            setSafetyGoals((prev) => [...prev, newGoal]);
            return newGoal;
        } catch (err) {
            console.error('Error adding safety goal:', err);
            throw err;
        }
    };

    const addSafetyMechanism = async (mechanismData) => {
        try {
            const newMechanism = await projectsAPI.createSafetyMechanism(projectId, mechanismData);
            setSafetyMechanisms((prev) => [...prev, newMechanism]);
            return newMechanism;
        } catch (err) {
            console.error('Error adding safety mechanism:', err);
            throw err;
        }
    };

    const updateComponent = async (componentId, updates) => {
        try {
            const updated = await projectsAPI.updateComponent(projectId, componentId, updates);
            setComponents((prev) =>
                prev.map((c) => (c.id === componentId ? updated : c))
            );
            return updated;
        } catch (err) {
            console.error('Error updating component:', err);
            throw err;
        }
    };

    return {
        project,
        components,
        safetyGoals,
        safetyMechanisms,
        loading,
        error,
        refresh: fetchProject,
        addSafetyGoal,
        addSafetyMechanism,
        updateComponent,
    };
};