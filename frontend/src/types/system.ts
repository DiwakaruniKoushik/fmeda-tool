/**
 * System-wide types
 */

export interface ComponentTypeInfo {
    value: string;
    name: string;
    display_name: string;
}

export interface SystemComponentTypes {
    component_types: Record<string, ComponentTypeInfo>;
    count: number;
    note: string;
}

/**
 * Tier features as returned by backend /api/system/tier-status
 * Maps directly to backend feature flags
 */
export interface TierFeatures {
    failure_cause: boolean;                        // Always true (Tier 1+)
    effect_of_failure: boolean;                    // Always true (Tier 1+)
    safety_mechanism_analysis: boolean;            // True in Tier 2+
    latent_failure_cause: boolean;                 // True in Tier 3 only
    latent_safety_mechanism_analysis: boolean;     // True in Tier 3 only
}

export interface TierInfo {
    name: string;
    description: string;
    enabled: boolean;
    enabled_at?: string | null;
}

export interface TierStatus {
    current_tier: 'core' | 'residual' | 'latent';
    tier_level: number;
    features: TierFeatures;
    tier_history: {
        core: string | null;
        residual: string | null;
        latent: string | null;
    };
    global_ai_defaults: Record<string, boolean>;
}