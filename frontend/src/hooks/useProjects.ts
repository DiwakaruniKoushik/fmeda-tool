/**
 * Custom hook for project management
 * Handles CRUD operations for projects
 */

import { useState, useCallback } from 'react';
import { notifications } from '@mantine/notifications';
import {
    Project,
    ProjectCreate,
    ProjectUpdate,
    ApiError,
} from '@/types';
import * as projectsApi from '@/api/projects';

export const useProjects = () => {
    const [projects, setProjects] = useState<Project[]>([]);
    const [currentProject, setCurrentProject] = useState<Project | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<ApiError | null>(null);

    /**
     * Fetch all projects
     */
    const fetchProjects = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const data = await projectsApi.getAllProjects();
            setProjects(data);
            return data;
        } catch (err) {
            const apiError = err as ApiError;
            setError(apiError);
            notifications.show({
                title: 'Error',
                message: apiError.detail || 'Failed to fetch projects',
                color: 'red',
            });
            throw err;
        } finally {
            setLoading(false);
        }
    }, []);

    /**
     * Fetch single project by ID
     */
    const fetchProject = useCallback(async (projectId: string) => {
        setLoading(true);
        setError(null);
        try {
            const data = await projectsApi.getProject(projectId);
            setCurrentProject(data);
            return data;
        } catch (err) {
            const apiError = err as ApiError;
            setError(apiError);
            notifications.show({
                title: 'Error',
                message: apiError.detail || 'Failed to fetch project',
                color: 'red',
            });
            throw err;
        } finally {
            setLoading(false);
        }
    }, []);

    /**
     * Create new project
     */
    const createProject = useCallback(async (data: ProjectCreate) => {
        setLoading(true);
        setError(null);
        try {
            const newProject = await projectsApi.createProject(data);
            setProjects((prev) => [...prev, newProject]);
            notifications.show({
                title: 'Success',
                message: 'Project created successfully',
                color: 'green',
            });
            return newProject;
        } catch (err) {
            const apiError = err as ApiError;
            setError(apiError);
            notifications.show({
                title: 'Error',
                message: apiError.detail || 'Failed to create project',
                color: 'red',
            });
            throw err;
        } finally {
            setLoading(false);
        }
    }, []);

    /**
     * Update project
     */
    const updateProject = useCallback(
        async (projectId: string, data: ProjectUpdate) => {
            setLoading(true);
            setError(null);
            try {
                const updated = await projectsApi.updateProject(projectId, data);
                setProjects((prev) =>
                    prev.map((p) => (p.id === projectId ? updated : p))
                );
                if (currentProject?.id === projectId) {
                    setCurrentProject(updated);
                }
                notifications.show({
                    title: 'Success',
                    message: 'Project updated successfully',
                    color: 'green',
                });
                return updated;
            } catch (err) {
                const apiError = err as ApiError;
                setError(apiError);
                notifications.show({
                    title: 'Error',
                    message: apiError.detail || 'Failed to update project',
                    color: 'red',
                });
                throw err;
            } finally {
                setLoading(false);
            }
        },
        [currentProject]
    );

    /**
     * Delete project
     */
    const deleteProject = useCallback(async (projectId: string) => {
        setLoading(true);
        setError(null);
        try {
            await projectsApi.deleteProject(projectId);
            setProjects((prev) => prev.filter((p) => p.id !== projectId));
            if (currentProject?.id === projectId) {
                setCurrentProject(null);
            }
            notifications.show({
                title: 'Success',
                message: 'Project deleted successfully',
                color: 'green',
            });
        } catch (err) {
            const apiError = err as ApiError;
            setError(apiError);
            notifications.show({
                title: 'Error',
                message: apiError.detail || 'Failed to delete project',
                color: 'red',
            });
            throw err;
        } finally {
            setLoading(false);
        }
    }, [currentProject]);

    return {
        projects,
        currentProject,
        loading,
        error,
        fetchProjects,
        fetchProject,
        createProject,
        updateProject,
        deleteProject,
        setCurrentProject,
    };
};