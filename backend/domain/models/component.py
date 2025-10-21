# backend/domain/models/component.py

"""
Universal Component Domain Model

This module contains TRULY UNIVERSAL component models that work across ALL reliability standards.

KEY PRINCIPLE: The Component model is 100% standard-agnostic.
- Component.subtype is a simple string field (no enum enforcement)
- Each standard defines its own subtype vocabulary
- Standard-specific calculation data lives in MongoDB

Standard-Specific Subtype Examples:
┌──────────────────┬────────────────────────────────────────────┐
│ Standard         │ Subtype/Style System                       │
├──────────────────┼────────────────────────────────────────────┤
│ MIL-HDBK-217F    │ Style codes: "RC_RCR", "CC_CKR", "RL_RLR" │
│                  │ Stored in MongoDB as style_code            │
├──────────────────┼────────────────────────────────────────────┤
│ IEC 62380        │ Descriptive: "low_power_transistor",       │
│                  │ "fixed_plastic_capacitor"                  │
├──────────────────┼────────────────────────────────────────────┤
│ Siemens SN29500  │ Would have its own categorization          │
└──────────────────┴────────────────────────────────────────────┘

Component-Specific Parameters (delta_tj, etc.):
These belong in MongoDB standard-specific collections, NOT in Component model.

Example: Junction temperature rise (delta_tj) for transistors
- MIL-217F: Stored in mil217f_component_calculations.user_inputs.delta_tj
- IEC 62380: Stored in iec62380_component_calculations.thermal_data.delta_tj
- Different standards may calculate or use it differently

The Component model only stores FINAL RESULTS (fit_rate) and circuit topology.

Timestamps: Only tracked at Project level, not per-component.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional, List, Any
from enum import Enum
import uuid


# ============================================================================
# Component Types (Universal - SPICE-based)
# ============================================================================

class ComponentType(Enum):
    """
    All SPICE component types supported by the system.
    
    These are UNIVERSAL and recognized by all reliability standards.
    Based on standard SPICE notation (R=resistor, C=capacitor, etc.)
    """
    # Basic passive components
    RESISTOR = "resistor"
    CAPACITOR = "capacitor"
    INDUCTOR = "inductor"
    COUPLED_INDUCTOR = "coupled_inductor"
    
    # Switching elements
    SWITCH = "switch"
    
    # Sources
    VOLTAGE_SOURCE = "voltage_source"
    CURRENT_SOURCE = "current_source"
    
    # Dependent sources (linear)
    LINEAR_VCCS = "linear_voltage_controlled_current_source"  # G
    LINEAR_VCVS = "linear_voltage_controlled_voltage_source"  # E
    LINEAR_CCCS = "linear_current_controlled_current_source"  # F
    LINEAR_CCVS = "linear_current_controlled_voltage_source"  # H
    
    # Non-linear dependent source
    NON_LINEAR_DEPENDENT = "non_linear_dependent_source"  # B
    
    # Transmission lines
    LOSSLESS_TRANSMISSION = "lossless_transmission_line"  # T
    LOSSY_TRANSMISSION = "lossy_transmission_line"  # O
    UNIFORM_RC_LINE = "uniform_distributed_rc_line_lossy"  # U
    
    # Semiconductors
    JUNCTION_DIODE = "junction_diode"
    BJT = "bipolar_junction_transistor"  # Q
    JFET = "junction_field_effect_transistor"  # J
    MOSFET = "mosfet"
    MESFET = "mesfet"  # Z
    
    # Subcircuits
    SUBCIRCUIT = "subcircuit"  # X
    
    # Unknown/unrecognized
    UNKNOWN = "unknown"


# ============================================================================
# Universal Component Model
# ============================================================================

@dataclass
class Component:
    """
    Universal electronic component model.
    
    This model contains ONLY fields that are truly universal across ALL standards.
    Everything else goes in MongoDB standard-specific collections.
    
    ┌────────────────────────────────────────────────────────────────────┐
    │ Component Model (PostgreSQL)                                       │
    ├────────────────────────────────────────────────────────────────────┤
    │ • Basic identification: id, name, type                             │
    │ • Circuit topology: value, unit, nodes, connections                │
    │ • Final reliability result: fit_rate                               │
    │ • Status: needs_attention, validation_errors                       │
    └────────────────────────────────────────────────────────────────────┘
                                  │
                                  ↓
    ┌────────────────────────────────────────────────────────────────────┐
    │ Standard-Specific Data (MongoDB)                                   │
    ├────────────────────────────────────────────────────────────────────┤
    │ MIL-217F:        mil217f_component_calculations                    │
    │   • style_code (e.g., "RC_RCR")                                    │
    │   • user_inputs (temp, power, quality, delta_tj for transistors)   │
    │   • calculated_values (pi_R, pi_Q, pi_E, etc.)                     │
    │   • fit_results                                                    │
    ├────────────────────────────────────────────────────────────────────┤
    │ IEC 62380:       iec62380_component_calculations (future)          │
    │   • subtype_iec (IEC-specific categorization)                      │
    │   • mission_profile_phases                                         │
    │   • thermal_data (including delta_tj for transistors)              │
    │   • stress_factors                                                 │
    └────────────────────────────────────────────────────────────────────┘
    
    Field Explanations:
    
    • id: Unique identifier (UUID)
    
    • name: Component designator from netlist (e.g., "R1", "Q5", "C12")
    
    • type: ComponentType enum - universal SPICE-based type
    
    • subtype: Optional[str] - Human-readable categorization
        - NO enum enforcement - just a string
        - Meaning varies by standard:
            * MIL-217F: Might store style description or leave empty
            * IEC 62380: Might store IEC category
            * Standards manage their real taxonomy in MongoDB
    
    • subcircuit: Optional[str] - User-defined functional grouping
        - Example: "Power Supply", "Signal Processing", "Motor Control"
        - Helps organize large circuits for analysis
    
    • subcircuit_description: Optional[str] - Role in subcircuit
    
    • value: Optional[float] - Component electrical value
        - Resistor: Ohms
        - Capacitor: Farads
        - Inductor: Henrys
        - Transistor: Often None (no single "value")
    
    • unit: Optional[str] - Unit of the value ("Ω", "F", "H", etc.)
    
    • parameters: Dict[str, Any] - Additional electrical parameters
        - From SPICE netlist
        - Example: {"model": "2N2222", "temp": 27}
    
    • nodes: List[str] - Circuit node connections
        - Example: ["n1", "n2"] for a 2-terminal component
        - Used for circuit topology analysis
    
    • fit_rate: Optional[float] - FINAL FAILURE RATE (FIT)
        - Single source of truth for reliability
        - Calculated by standard-specific service (MIL217FService, IEC62380Service)
        - Or manually provided by user
        - Lives in PostgreSQL for fast FMEDA queries
    
    • needs_attention: bool - Requires user input
        - True if missing required configuration
        - False once FIT rate is calculated/provided
    
    • validation_errors: List[str] - What needs to be fixed
    
    NOTE: No timestamps at component level - tracked at Project level instead.
    Project.created_at = when project created
    Project.updated_at = when any project data changed
    Project.completed_at = when FMEDA analysis completed
    
    ❌ REMOVED FIELDS:
    • delta_tj - Component-specific, goes in standard calculation data
    • Subtype enums - No enum enforcement, just use string
    • created_at, updated_at - Only tracked at Project level
    • Any standard-specific parameters
    """
    
    # Basic identification
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""  # e.g., "R1", "Q1", "C15"
    type: ComponentType = ComponentType.UNKNOWN
    
    # Subtype - simple string, no enum enforcement!
    subtype: Optional[str] = None  # e.g., "RC_RCR" (MIL-217F) or "low_power" (IEC)
    
    # User-defined organization
    subcircuit: Optional[str] = None  # Functional grouping
    subcircuit_description: Optional[str] = None  # Role in subcircuit
    
    # Electrical properties (from netlist)
    value: Optional[float] = None  # Component value (Ω, F, H)
    unit: Optional[str] = None  # Unit of the value
    parameters: Dict[str, Any] = field(default_factory=dict)  # SPICE parameters
    nodes: List[str] = field(default_factory=list)  # Node connections
    
    # Reliability data (FINAL RESULT ONLY)
    fit_rate: Optional[float] = None  # Final FIT rate (single source of truth)
    
    # Status flags
    needs_attention: bool = False  # Missing required information
    validation_errors: List[str] = field(default_factory=list)
    
    # NO timestamps - tracked at Project level only
    
    def validate(self) -> List[str]:
        """
        Validate component has minimum required information.
        
        Note: This only checks UNIVERSAL requirements.
        Standard-specific validation happens in service layer.
        
        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        
        # Basic validation
        if not self.name:
            errors.append("Component name is required")
        
        if self.type == ComponentType.UNKNOWN:
            errors.append(f"Component type not identified for {self.name}")
        
        # FIT rate validation
        if self.fit_rate is None or self.fit_rate <= 0:
            errors.append(f"FIT rate must be calculated or provided for {self.name}")
            self.needs_attention = True
        else:
            self.needs_attention = False
        
        self.validation_errors = errors
        return errors
    
    def is_passive(self) -> bool:
        """Check if component is a passive element (R, L, C)."""
        return self.type in [
            ComponentType.RESISTOR,
            ComponentType.CAPACITOR,
            ComponentType.INDUCTOR,
        ]
    
    def is_active(self) -> bool:
        """Check if component is an active semiconductor device."""
        return self.type in [
            ComponentType.BJT,
            ComponentType.MOSFET,
            ComponentType.JFET,
            ComponentType.MESFET,
            ComponentType.JUNCTION_DIODE,
        ]
    
    def is_transistor(self) -> bool:
        """Check if component is a transistor."""
        return self.type in [
            ComponentType.BJT,
            ComponentType.MOSFET,
            ComponentType.JFET,
            ComponentType.MESFET,
        ]


# ============================================================================
# Component Factory (Simple Creation Helpers)
# ============================================================================

class ComponentFactory:
    """
    Factory class for creating components.
    Simplified - no subtype enums, just basic component creation.
    """
    
    @staticmethod
    def create_from_spice(
        name: str,
        spice_type: str,
        value: Optional[float] = None,
        nodes: Optional[List[str]] = None,
        **kwargs
    ) -> Component:
        """
        Create a component from SPICE netlist data.
        
        Args:
            name: Component name (e.g., "R1", "Q5")
            spice_type: SPICE type letter (R, C, L, Q, etc.)
            value: Component value if applicable
            nodes: Node connections
            **kwargs: Additional parameters
        
        Returns:
            Component instance
        """
        # Map SPICE prefixes to ComponentType
        spice_type_map = {
            'R': ComponentType.RESISTOR,
            'C': ComponentType.CAPACITOR,
            'L': ComponentType.INDUCTOR,
            'K': ComponentType.COUPLED_INDUCTOR,
            'S': ComponentType.SWITCH,
            'V': ComponentType.VOLTAGE_SOURCE,
            'I': ComponentType.CURRENT_SOURCE,
            'G': ComponentType.LINEAR_VCCS,
            'E': ComponentType.LINEAR_VCVS,
            'F': ComponentType.LINEAR_CCCS,
            'H': ComponentType.LINEAR_CCVS,
            'B': ComponentType.NON_LINEAR_DEPENDENT,
            'T': ComponentType.LOSSLESS_TRANSMISSION,
            'O': ComponentType.LOSSY_TRANSMISSION,
            'U': ComponentType.UNIFORM_RC_LINE,
            'D': ComponentType.JUNCTION_DIODE,
            'Q': ComponentType.BJT,
            'J': ComponentType.JFET,
            'M': ComponentType.MOSFET,
            'Z': ComponentType.MESFET,
            'X': ComponentType.SUBCIRCUIT,
        }
        
        component_type = spice_type_map.get(spice_type.upper(), ComponentType.UNKNOWN)
        
        # Determine unit based on component type
        unit = None
        if component_type == ComponentType.RESISTOR and value is not None:
            unit = "Ω"
        elif component_type == ComponentType.CAPACITOR and value is not None:
            unit = "F"
        elif component_type == ComponentType.INDUCTOR and value is not None:
            unit = "H"
        
        return Component(
            name=name,
            type=component_type,
            value=value,
            unit=unit,
            nodes=nodes or [],
            parameters=kwargs.get('parameters', {}),
            subtype=kwargs.get('subtype'),  # Optional string
            subcircuit=kwargs.get('subcircuit'),
            subcircuit_description=kwargs.get('subcircuit_description'),
        )
    
    @staticmethod
    def create_resistor(name: str, value: float, **kwargs) -> Component:
        """Create a resistor component."""
        return Component(
            name=name,
            type=ComponentType.RESISTOR,
            value=value,
            unit="Ω",
            **kwargs
        )
    
    @staticmethod
    def create_capacitor(name: str, value: float, **kwargs) -> Component:
        """Create a capacitor component."""
        return Component(
            name=name,
            type=ComponentType.CAPACITOR,
            value=value,
            unit="F",
            **kwargs
        )
    
    @staticmethod
    def create_inductor(name: str, value: float, **kwargs) -> Component:
        """Create an inductor component."""
        return Component(
            name=name,
            type=ComponentType.INDUCTOR,
            value=value,
            unit="H",
            **kwargs
        )
    
    @staticmethod
    def create_transistor(name: str, transistor_type: str = "BJT", **kwargs) -> Component:
        """Create a transistor component."""
        type_map = {
            "BJT": ComponentType.BJT,
            "MOSFET": ComponentType.MOSFET,
            "JFET": ComponentType.JFET,
            "MESFET": ComponentType.MESFET,
        }
        
        return Component(
            name=name,
            type=type_map.get(transistor_type.upper(), ComponentType.BJT),
            **kwargs
        )


# ============================================================================
# Failure Mode (Universal)
# ============================================================================

@dataclass
class FailureMode:
    """
    Represents a failure mode for a component.
    
    Failure modes describe HOW a component can fail.
    The distribution and data source vary by standard:
    
    - IEC 62380: Has predefined failure mode distributions per component type
    - MIL-HDBK-217F: May use different categorization
    - User-defined: Custom failure modes for special analysis
    
    The structure is universal, but the data comes from different sources.
    
    NOTE: No timestamps - failure modes are typically:
    - Defined by standards (IEC 62380 predefined distributions)
    - Generated during FMEDA analysis (tracked at project/FMEDA level)
    - Failure mode creation time is not relevant - what matters is when
      FMEDA analysis was run (tracked via Project.completed_at)
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    component_id: str = ""
    
    # Failure mode definition
    mode: str = ""  # e.g., "Open circuit", "Short circuit", "Drift"
    distribution: float = 0.0  # Percentage (0-100)
    description: Optional[str] = None
    
    # AI-reasoned fields (ISO 26262 FMEDA analysis)
    cause: Optional[str] = None  # Why this failure occurs
    effect: Optional[str] = None  # Effect on circuit operation
    violates_safety_goal: bool = True  # Default conservative
    
    # Metadata
    source: str = "user_defined"  # "IEC_62380", "MIL_HDBK_217F", "user_defined"
    
    # NO timestamps - not needed at failure mode level
    
    def validate(self) -> List[str]:
        """Validate failure mode data."""
        errors = []
        
        if not self.mode:
            errors.append("Failure mode name is required")
        
        if not (0 < self.distribution <= 100):
            errors.append(f"Distribution must be >0% and <=100%, got {self.distribution}")
        
        return errors


# ============================================================================
# Helper Functions
# ============================================================================

def get_component_type_display_name(component_type: ComponentType) -> str:
    """
    Get human-readable display name for component type.
    
    Args:
        component_type: ComponentType enum value
    
    Returns:
        Display name (e.g., "Resistor", "BJT Transistor")
    """
    display_names = {
        ComponentType.RESISTOR: "Resistor",
        ComponentType.CAPACITOR: "Capacitor",
        ComponentType.INDUCTOR: "Inductor",
        ComponentType.BJT: "BJT Transistor",
        ComponentType.MOSFET: "MOSFET",
        ComponentType.JFET: "JFET",
        ComponentType.MESFET: "MESFET",
        ComponentType.JUNCTION_DIODE: "Diode",
        ComponentType.SUBCIRCUIT: "Subcircuit",
        ComponentType.UNKNOWN: "Unknown",
    }
    return display_names.get(component_type, component_type.value)