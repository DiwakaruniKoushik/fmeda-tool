/**
 * Custom hook for MIL-HDBK-217F operations
 */

import { useState, useCallback, useEffect } from 'react';
import { notifications } from '@mantine/notifications';
import {
  MIL217FProjectConfig,
  MIL217FConfigResponse,
  MIL217FStyle,
  MIL217FEnvironment,
  ApiError,
} from '@/types';
import * as mil217fApi from '@/api/mil217f';

export const useMil217f = (projectId?: string) => {
  const [config, setConfig] = useState<MIL217FConfigResponse | null>(null);
  const [styles, setStyles] = useState<MIL217FStyle[]>([]);
  const [environments, setEnvironments] = useState<MIL217FEnvironment[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  /**
   * Fetch project config
   */
  const fetchConfig = useCallback(async () => {
    if (!projectId) return;

    setLoading(true);
    setError(null);
    try {
      const data = await mil217fApi.getMil217fConfig(projectId);
      setConfig(data);
      return data;
    } catch (err) {
      const apiError = err as ApiError;
      // Don't show error notification if config doesn't exist yet (404)
      if (apiError.status_code !== 404) {
        setError(apiError);
      }
      return null;
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  /**
   * Configure project
   */
  const configureProject = useCallback(
    async (data: MIL217FProjectConfig) => {
      if (!projectId) return;

      setLoading(true);
      setError(null);
      try {
        const result = await mil217fApi.configureMil217fProject(projectId, data);
        setConfig(result);
        notifications.show({
          title: 'Success',
          message: 'MIL-217F configuration saved',
          color: 'green',
        });
        return result;
      } catch (err) {
        const apiError = err as ApiError;
        setError(apiError);
        notifications.show({
          title: 'Error',
          message: apiError.detail || 'Failed to save configuration',
          color: 'red',
        });
        throw err;
      } finally {
        setLoading(false);
      }
    },
    [projectId]
  );

  /**
   * Fetch available styles
   */
  const fetchStyles = useCallback(async (componentType?: string) => {
    setLoading(true);
    try {
      const data = await mil217fApi.getStyles(componentType);
      setStyles(data.styles);
      return data.styles;
    } catch (err) {
      const apiError = err as ApiError;
      setError(apiError);
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  /**
   * Fetch environments on mount
   */
  useEffect(() => {
    const fetchEnvironments = async () => {
      try {
        const data = await mil217fApi.getEnvironments();
        setEnvironments(data.environments);
      } catch (err) {
        console.error('Failed to fetch environments:', err);
      }
    };

    fetchEnvironments();
  }, []);

  return {
    config,
    styles,
    environments,
    loading,
    error,
    fetchConfig,
    configureProject,
    fetchStyles,
  };
};