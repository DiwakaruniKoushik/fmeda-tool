
/**
 * Base API client configuration
 * Handles axios setup, interceptors, and error handling
 */

import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import { ApiError } from '@/types';

// Get API base URL from environment or use default
const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

/**
 * Create axios instance with base configuration
 */
const apiClient: AxiosInstance = axios.create({
    baseURL: API_BASE_URL,
    timeout: 30000, // 30 seconds
    headers: {
        'Content-Type': 'application/json',
    },
});

/**
 * Request interceptor
 * Add any auth tokens or custom headers here
 */
apiClient.interceptors.request.use(
    (config: InternalAxiosRequestConfig) => {
        // Future: Add authentication token here
        // const token = localStorage.getItem('auth_token');
        // if (token) {
        //   config.headers.Authorization = `Bearer ${token}`;
        // }

        return config;
    },
    (error: AxiosError) => {
        return Promise.reject(error);
    }
);

/**
 * Response interceptor
 * Handle common errors and transform responses
 */
apiClient.interceptors.response.use(
    (response) => {
        // Return the data directly for successful responses
        return response;
    },
    (error: AxiosError<ApiError>) => {
        // Handle common error scenarios
        if (error.response) {
            // Server responded with error status
            const apiError: ApiError = {
                detail: error.response.data?.detail || 'An error occurred',
                status_code: error.response.status,
            };

            // Log error for debugging
            console.error('API Error:', apiError);

            return Promise.reject(apiError);
        } else if (error.request) {
            // Request made but no response received
            const apiError: ApiError = {
                detail: 'No response from server. Please check your connection.',
                status_code: 0,
            };
            return Promise.reject(apiError);
        } else {
            // Something else happened
            const apiError: ApiError = {
                detail: error.message || 'An unexpected error occurred',
            };
            return Promise.reject(apiError);
        }
    }
);

export default apiClient;