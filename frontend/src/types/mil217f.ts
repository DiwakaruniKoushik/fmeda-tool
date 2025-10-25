/**
 * MIL-HDBK-217F specific types
 */

export interface MIL217FProjectConfig {
    environment: string;  // "GB", "GM", "AIC", etc.
    default_quality: string;  // "Lower" or "MIL-SPEC"
    ambient_temp: number;
}

export interface MIL217FConfigResponse {
    project_id: string;
    config: {
        environment: string;
        default_quality: string;
        ambient_temp: number;
    };
    recalculation_summary?: {
        attempted: number;
        successful: number;
        failed: number;
        skipped_manual: number;
    };
}

export interface MIL217FConfigureRequest {
    style_code: string;
    ambient_temperature: number;
    operating_power: number;
    rated_power: number;
    quality: string;
}

export interface CalculationStep {
    step: number;
    name: string;
    value: number;
    formula: string;
}

export interface MIL217FConfigureResponse {
    success: boolean;
    component_id: string;
    component_name: string;
    style_code: string;
    fit_rate: number;
    breakdown: CalculationStep[];
    user_inputs: Record<string, any>;
    calculated_values: Record<string, any>;
}

export interface MIL217FStyle {
    style_code: string;
    component_type: string;
    description: string;
    section: string;
    quality_grades?: string[];
}

export interface MIL217FStyleDetail extends MIL217FStyle {
    required_user_inputs: Array<{
        name: string;
        symbol: string;
        type: string;
        unit: string;
        description: string;
    }>;
    calculation_pipeline: any[];
}

export interface MIL217FEnvironment {
    symbol: string;  // "GB", "GM", etc.
    name: string;
    description: string;
    category: string;
}

export interface ManualFitRequest {
    manual_fit: number;
}

export interface ToggleFitSourceRequest {
    source: 'calculated' | 'manual';
}

export interface FitToggleResponse {
    success: boolean;
    component_id: string;
    source: 'calculated' | 'manual';
    fit_rate: number;
}

export interface ComponentCalculationDetail {
    component_id: string;
    component_name: string;
    component_type: string;
    resistance_value: number;
    unit: string;
    fit_rate: number;
    calculation: {
        style_code: string;
        user_inputs: Record<string, any>;
        calculated_values: Record<string, any>;
        fit_results: {
            calculated_fit: number;
            manual_fit: number | null;
            active_fit: number;
            source: 'calculated' | 'manual';
        };
    };
}