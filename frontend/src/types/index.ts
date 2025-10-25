/**
 * Central export for all types
 */

export * from './project';
export * from './component';
export * from './mil217f';
export * from './safety';
export * from './system';
export * from './api';

// Add these to frontend/src/types/index.ts

export interface ComponentTypeCount {
    type: string;
    count: number;
    model?: string;  // Present for subcircuits
    display: string; // Formatted display string
    description?: string;  // Add this - existing description for subcircuits
}

export interface ComponentTypeCounts {
    counts: ComponentTypeCount[];
}

export interface BulkConfigureByTypeRequest {
    component_type: string;
    style_code: string;
    operating_temperature?: number;
    operating_power?: number;
    rated_power?: number;
    operating_voltage?: number;
    rated_voltage?: number;
    quality?: string;
    junction_temp?: number;
    hotspot_temp?: number;
}

export interface ComponentConfigResult {
    component_id: string;
    component_name: string;
    success: boolean;
    fit_rate?: number;
    source?: string;
    error?: string;
}

export interface BulkConfigureResponse {
    success: boolean;
    total_components: number;
    configured_successfully: number;
    failed: number;
    results: ComponentConfigResult[];
}

export interface BulkManualFitRequest {
    component_type: string;
    manual_fit: number;
}

export interface SubcircuitDescriptionRequest {
    description: string;
}