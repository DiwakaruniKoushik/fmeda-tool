// Product tier information
export const TIERS = {
    CORE: {
        name: 'core',
        level: 1,
        displayName: 'Core Product',
        description: 'Basic FMEDA analysis without safety mechanism coverage',
        color: 'blue',
        features: [
            'Project and component management',
            'Safety goal configuration (1-3 goals)',
            'Netlist parsing and component setup',
            'FIT rate input',
            'AI-generated failure analysis',
        ],
        notIncluded: [
            'Safety mechanism coverage analysis',
            'Latent fault analysis',
        ],
    },
    RESIDUAL: {
        name: 'residual',
        level: 2,
        displayName: 'Residual Analysis',
        description: 'Includes safety mechanism coverage and advanced residual FIT calculations',
        color: 'cyan',
        features: [
            'All Core Product features',
            'Safety mechanism management (1-5 required)',
            'AI-powered mechanism selection',
            'Coverage assessment (None/Low/Medium/High)',
            'Advanced residual FIT calculation with coverage',
        ],
        notIncluded: [
            'Latent fault analysis',
        ],
    },
    LATENT: {
        name: 'latent',
        level: 3,
        displayName: 'Latent Analysis',
        description: 'Complete functional safety analysis per ISO 26262',
        color: 'teal',
        features: [
            'All Residual Analysis features',
            'Latent fault analysis',
            'AI-powered latent mechanism selection',
            'Latent coverage calculation',
            'Complete safety metric calculations (SPFM + LFM)',
        ],
        notIncluded: [],
    },
};

// Coverage levels and their percentages
export const COVERAGE_LEVELS = {
    PRIMARY: {
        None: { value: 0, color: 'gray', label: 'None (0%)' },
        Low: { value: 60, color: 'orange', label: 'Low (60%)' },
        Medium: { value: 90, color: 'yellow', label: 'Medium (90%)' },
        High: { value: 99, color: 'green', label: 'High (99%)' },
    },
    LATENT: {
        None: { value: 0, color: 'gray', label: 'None (0%)' },
        Low: { value: 60, color: 'orange', label: 'Low (60%)' },
        Medium: { value: 80, color: 'yellow', label: 'Medium (80%)' },
        High: { value: 90, color: 'green', label: 'High (90%)' },
    },
};

// Component types
export const COMPONENT_TYPES = {
    RESISTOR: 'Resistor',
    CAPACITOR: 'Capacitor',
    INDUCTOR: 'Inductor',
    DIODE: 'Diode',
    TRANSISTOR: 'Transistor',
    IC: 'IC',
    CONNECTOR: 'Connector',
    SUBCIRCUIT: 'Subcircuit',
};

// Validation limits
export const LIMITS = {
    SAFETY_GOALS: { min: 1, max: 3 },
    SAFETY_MECHANISMS: { min: 1, max: 5 },
    COMPONENTS_PER_PROJECT: 1000,
};

// Processing status
export const PROCESSING_STATUS = {
    IDLE: 'idle',
    PROCESSING: 'processing',
    COMPLETED: 'completed',
    ERROR: 'error',
};

// Table columns by tier
export const FMEDA_COLUMNS = {
    CORE: [
        'component_name',
        'component_type',
        'failure_rate_fit',
        'failure_mode',
        'failure_mode_distribution',
        'failure_cause',
        'effect_of_failure',
        'violates_safety_goal',
        'residual_fit',
    ],
    RESIDUAL: [
        'component_name',
        'component_type',
        'failure_rate_fit',
        'failure_mode',
        'failure_mode_distribution',
        'failure_cause',
        'effect_of_failure',
        'safety_mechanism_id',
        'failure_mode_coverage',
        'violates_safety_goal',
        'residual_fit',
    ],
    LATENT: [
        'component_name',
        'component_type',
        'failure_rate_fit',
        'failure_mode',
        'failure_mode_distribution',
        'failure_cause',
        'effect_of_failure',
        'safety_mechanism_id',
        'failure_mode_coverage',
        'violates_safety_goal',
        'residual_fit',
        'latent_failure_cause',
        'latent_safety_mechanism_id',
        'latent_coverage',
        'latent_fit',
    ],
};

// Column display names
export const COLUMN_LABELS = {
    component_name: 'Component',
    component_type: 'Type',
    failure_rate_fit: 'FIT Rate',
    failure_mode: 'Failure Mode',
    failure_mode_distribution: 'Distribution %',
    failure_cause: 'Failure Cause',
    effect_of_failure: 'Effect',
    safety_mechanism_id: 'Safety Mechanism',
    failure_mode_coverage: 'Coverage',
    violates_safety_goal: 'Violates Goal',
    residual_fit: 'Residual FIT',
    latent_failure_cause: 'Latent Cause',
    latent_safety_mechanism_id: 'Latent Mechanism',
    latent_coverage: 'Latent Coverage',
    latent_fit: 'Latent FIT',
};