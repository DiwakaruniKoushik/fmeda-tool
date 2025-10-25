/**
 * Type definitions for projects
 * Based on backend API responses after refactoring
 */

export type ReliabilityStandard =
    | 'MIL_HDBK_217F'
    | 'IEC_62380'
    | null;

export type ProjectStatus =
    | 'created'
    | 'ready_for_analysis'
    | 'processing'
    | 'completed'
    | 'error';

export interface Project {
    id: string;
    name: string;
    description: string | null;
    reliability_standard: ReliabilityStandard;
    status: ProjectStatus;
    netlist_filename: string | null;
    total_fit: number | null;
    single_point_fit: number | null;
    latent_fit: number | null;
    created_at: string;
    updated_at: string | null;
    completed_at: string | null;
}

export interface ProjectCreate {
    name: string;
    description?: string;
    reliability_standard?: ReliabilityStandard; // Optional in new API!
}

export interface ProjectUpdate {
    name?: string;
    description?: string;
}

export interface SwitchStandardRequest {
    reliability_standard: ReliabilityStandard;
}

export interface SwitchStandardResponse {
    project_id: string;
    old_standard: ReliabilityStandard;
    new_standard: ReliabilityStandard;
    components_updated: number;
    summary: {
        subtypes_changed: number;
        fit_rates_synced: number;
        fit_rates_cleared: number;
        needs_reconfiguration: number;
    };
    warnings: string[];
}