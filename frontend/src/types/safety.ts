/**
 * Safety-related types
 */

export interface SafetyGoal {
    id: string;
    name: string;
    description: string;
}

export interface SafetyGoalCreate {
    name: string;
    description: string;
}

export interface SafetyMechanism {
    id: string;
    name: string;
    description: string;
}

export interface SafetyMechanismCreate {
    name: string;
    description: string;
}