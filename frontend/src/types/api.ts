/**
 * Generic API response wrappers
 */

export interface ApiError {
    detail: string;
    status_code?: number;
}

export interface PaginatedResponse<T> {
    items: T[];
    total: number;
    page: number;
    page_size: number;
    has_next: boolean;
    has_prev: boolean;
}

export interface ApiResponse<T> {
    data?: T;
    error?: ApiError;
    success: boolean;
}