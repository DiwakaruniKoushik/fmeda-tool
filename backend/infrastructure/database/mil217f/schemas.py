# backend/infrastructure/database/mil217f/schemas.py

"""
MongoDB collection schemas for MIL-HDBK-217F calculation data.

These are TypedDicts that define the structure of MongoDB documents.
They serve as documentation and can be used for validation.

Collection Structure (per Architecture Doc):
1. mil217f_styles - Reference data for component styles (44+ styles)
2. mil217f_component_calculations - Current calculation state per component
3. mil217f_project_config - Project-level MIL-217F configuration
"""

from typing import TypedDict, List, Dict, Any, Optional, Union, Literal
from datetime import datetime


# ============================================================================
# Collection 1: mil217f_styles (Reference Data - Seed Once)
# ============================================================================

class RequiredUserInput(TypedDict):
    """Definition of a required user input parameter."""
    name: str  # Parameter name (e.g., "operating_temperature")
    symbol: str  # Mathematical symbol (e.g., "T")
    type: Literal["float", "int", "string"]  # Data type
    unit: str  # Unit of measurement (e.g., "°C", "W")
    min: Optional[float]  # Minimum valid value
    max: Optional[float]  # Maximum valid value
    description: str  # Human-readable description
    help_text: str  # UI help text
    source: Literal["user", "netlist", "project", "project_or_user"]  # Where value comes from


class CalculationStep(TypedDict, total=False):
    """
    A single step in the calculation pipeline.
    
    Step types:
    - equation: Evaluate mathematical expression
    - conditional_equation: Choose equation based on condition
    - lookup_discrete: Look up from discrete values
    - lookup_range: Look up from numeric ranges
    - constant: Use fixed value
    - direct_value: Pass through input value
    - lookup_table_2d: 2D interpolation (fallback)
    """
    step: int  # Execution order
    name: str  # Step identifier
    type: Literal[
        "equation", 
        "conditional_equation", 
        "lookup_discrete", 
        "lookup_range",
        "constant",
        "direct_value",
        "lookup_table_2d"
    ]
    
    # For equation type
    formula: Optional[str]  # Math expression (e.g., "P_op / P_rated")
    inputs: Optional[List[str]]  # Input variable names
    output: str  # Output variable name
    description: Optional[str]  # What this step calculates
    
    # For conditional_equation type
    conditions: Optional[List[Dict[str, Any]]]  # Condition checks
    
    # For lookup types
    input: Optional[str]  # Input variable for lookup
    lookup_table: Optional[Union[Dict[str, float], List[Dict[str, Any]]]]  # Lookup data
    
    # For constant type
    value: Optional[float]  # Constant value


class MIL217FStyle(TypedDict):
    """
    Complete definition of a MIL-HDBK-217F component style.
    
    This is reference data that defines how to calculate FIT for a specific
    component style (e.g., "RCR - Fixed Composition Resistor").
    
    One document per component style (44+ total across all component types).
    """
    style_code: str  # Unique identifier (e.g., "RCR", "RLR", "CSR")
    component_type: Literal["Resistor", "Capacitor", "Transistor", "Inductor"]
    section: str  # MIL-HDBK-217F section reference (e.g., "9.1")
    description: str  # Full description from standard
    specification: Optional[str]  # MIL spec number (e.g., "MIL-R-39008")
    
    # What user must provide
    required_user_inputs: List[RequiredUserInput]
    
    # Calculation pipeline (executed in order)
    calculation_pipeline: List[CalculationStep]
    
    # Environment support
    unsupported_environments: List[str]  # Empty = all supported
    unsupported_reason: Optional[str]  # Why certain environments not supported
    
    # Quality grades available
    quality_grades: List[str]  # e.g., ["S", "R", "P", "M", "Lower"]
    
    # Metadata
    formula_description: str  # Human-readable formula (e.g., "λp = λb × πR × πQ × πE")
    notes: Optional[str]  # Additional notes from standard


# ============================================================================
# Collection 2: mil217f_component_calculations (Per-Component State)
# ============================================================================

class UserInputs(TypedDict, total=False):
    """User-provided raw inputs for calculation."""
    # Common inputs
    operating_temperature: Optional[float]  # °C
    operating_power: Optional[float]  # Watts
    rated_power: Optional[float]  # Watts
    operating_voltage: Optional[float]  # Volts
    rated_voltage: Optional[float]  # Volts
    resistance_value: Optional[float]  # Ohms (from netlist)
    capacitance_value: Optional[float]  # Farads (from netlist)
    inductance_value: Optional[float]  # Henrys (from netlist)
    quality: Optional[str]  # Quality grade (component override)
    environment: Optional[str]  # Environment (from project)
    
    # Transistor-specific
    junction_temp: Optional[float]  # °C
    operating_vce: Optional[float]  # Volts
    rated_vceo: Optional[float]  # Volts
    
    # Inductor-specific
    hotspot_temp: Optional[float]  # °C
    
    # Subcircuit-specific (for manual FIT)
    manual_fit: Optional[float]  # User-provided FIT
    source_description: Optional[str]  # Where manual FIT came from


class CalculatedValues(TypedDict, total=False):
    """Intermediate calculated values during calculation."""
    power_stress_ratio: Optional[float]  # S = P_op / P_rated
    voltage_stress_ratio: Optional[float]  # S = V_op / V_rated
    lambda_b: Optional[float]  # Base failure rate
    pi_R: Optional[float]  # Resistance factor
    pi_Q: Optional[float]  # Quality factor
    pi_E: Optional[float]  # Environment factor
    pi_T: Optional[float]  # Temperature factor
    pi_V: Optional[float]  # Voltage stress factor
    pi_C: Optional[float]  # Construction factor
    # ... more pi factors as needed


class FITResults(TypedDict):
    """Final FIT calculation results."""
    calculated_fit: Optional[float]  # System calculated this
    manual_fit: Optional[float]  # User provided this
    active_fit: float  # Which one is being used
    source: Literal["calculated", "manual", "none"]  # Where active_fit came from


class CalculationStatus(TypedDict):
    """Status of calculation for this component."""
    can_calculate: bool  # Whether calculation is possible
    is_overstressed: bool  # Whether component is overstressed
    validation_errors: List[str]  # Error messages
    warnings: List[str]  # Warning messages


class MIL217FComponentCalculation(TypedDict):
    """
    Current calculation state for a component.
    
    Links to PostgreSQL component via component_id (UUID).
    NO timestamp - this is current state only.
    """
    component_id: str  # UUID from PostgreSQL (as string)
    style_code: str  # Which style this component uses
    
    # User-provided raw inputs
    user_inputs: UserInputs
    
    # Calculated intermediate values
    calculated_values: CalculatedValues
    
    # Final FIT values
    fit_results: FITResults
    
    # Calculation status
    status: CalculationStatus


class SubcircuitCalculation(TypedDict):
    """
    Calculation data for subcircuits (MVP: manual only).
    
    Future: May support sum_of_parts or hybrid_model.
    """
    component_id: str  # UUID from PostgreSQL
    component_type: Literal["Subcircuit"]
    subcircuit_model: str  # Model name (e.g., "OPAMP_MODEL")
    
    fit_calculation_method: Literal["manual", "sum_of_parts", "hybrid_model"]
    
    # If manual (MVP)
    user_inputs: UserInputs  # Contains manual_fit and source_description
    
    # If sum_of_parts (future)
    internal_components: Optional[List[Dict[str, Any]]]
    
    # Results
    fit_results: FITResults
    status: CalculationStatus


# ============================================================================
# Collection 3: mil217f_project_config (Per-Project Configuration)
# ============================================================================

class MIL217FProjectConfig(TypedDict):
    """
    Project-level MIL-217F configuration.
    
    Links to PostgreSQL project via project_id (UUID).
    """
    project_id: str  # UUID from PostgreSQL
    environmental_factor_id: str  # UUID from PostgreSQL (mil_hdbk_environmental_factors)
    default_quality: str  # Project-wide default quality ("Lower" or "MIL-SPEC")
    created_at: datetime  # When config was created


# ============================================================================
# Helper Types
# ============================================================================

# Type for any MIL-217F calculation document
MIL217FCalculationDocument = Union[
    MIL217FComponentCalculation,
    SubcircuitCalculation
]


# Collection names as constants
class CollectionNames:
    """MongoDB collection names."""
    STYLES = "mil217f_styles"
    COMPONENT_CALCULATIONS = "mil217f_component_calculations"
    PROJECT_CONFIG = "mil217f_project_config"