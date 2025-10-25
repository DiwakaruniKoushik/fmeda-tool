/**
 * Type definitions for components
 * Matches backend ComponentType enum exactly
 */

export type ComponentType =
    // Basic passive components
    | 'resistor'
    | 'capacitor'
    | 'inductor'
    | 'coupled_inductor'
    // Switching elements
    | 'switch'
    // Sources
    | 'voltage_source'
    | 'current_source'
    // Dependent sources (linear)
    | 'linear_voltage_controlled_current_source'
    | 'linear_voltage_controlled_voltage_source'
    | 'linear_current_controlled_current_source'
    | 'linear_current_controlled_voltage_source'
    // Non-linear dependent source
    | 'non_linear_dependent_source'
    // Transmission lines
    | 'lossless_transmission_line'
    | 'lossy_transmission_line'
    | 'uniform_distributed_rc_line_lossy'
    // Semiconductors
    | 'junction_diode'
    | 'bipolar_junction_transistor'
    | 'junction_field_effect_transistor'
    | 'mosfet'
    | 'mesfet'
    // Subcircuits
    | 'subcircuit'
    // Unknown/unrecognized
    | 'unknown';

export interface Component {
    id: string;
    name: string;
    type: ComponentType;
    value: number | null;
    unit: string | null;
    nodes: string[];
    model: string | null;
    subtype: string;
    fit_rate: number | null;
    needs_attention: boolean;
    needs_attention_reasons?: string[];
    is_subcircuit: boolean;
    is_unknown: boolean;
    validation_errors?: string[];
    subcircuit_description?: string;  // ← ADD THIS LINE
}

export interface ComponentCreateData {
    name: string;
    type: string;
    nodes: string[];
    value?: number | null;
    unit?: string | null;
    model?: string | null;
    is_subcircuit: boolean;
    is_unknown: boolean;
    needs_attention: boolean;
    needs_attention_reasons: string[];
}

export interface ComponentBulkCreateRequest {
    components: ComponentCreateData[];
    node_component_dependency: Record<string, Record<string, number>>;
    replace_existing: boolean;
}

export interface ComponentBulkCreateResponse {
    created: Component[];
    created_count: number;
    errors: string[];
}

export interface ComponentUpdate {
    name?: string;
    description?: string;
}

export interface SubcircuitDefinition {
    component_name: string;
    description: string;
    type?: string;
}

export interface SubcircuitUpdateRequest {
    definitions: SubcircuitDefinition[];
}

export interface ValidationStatus {
    total_components: number;
    ready_for_analysis: number;
    needing_attention: number;
    issues: {
        missing_fit_rate: number;
        missing_subtype: number;
    };
    ready_to_process: boolean;
}

export interface ParsedNetlistResponse {
    components: Record<string, ComponentCreateData>;
    node_component_dependency: Record<string, Record<string, number>>;
    statistics: {
        total_components: number;
        components_needing_attention: number;
        subcircuits: number;
        unknown_types: number;
    };
    parse_warnings: string[];
}