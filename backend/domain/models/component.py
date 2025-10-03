"""
Component domain models for FMEDA analysis with factory pattern.
Represents electronic components parsed from netlists with type-safe subtypes.
"""
from dataclasses import dataclass, field
from typing import Dict, Optional, List, Any, Union
from enum import Enum
from datetime import datetime
from abc import ABC, abstractmethod
import uuid


class ComponentType(Enum):
    """All SPICE component types supported by the system"""
    RESISTOR = "resistor"
    CAPACITOR = "capacitor"
    INDUCTOR = "inductor"
    COUPLED_INDUCTOR = "coupled_inductor"
    SWITCH = "switch"
    VOLTAGE_SOURCE = "voltage_source"
    CURRENT_SOURCE = "current_source"
    LINEAR_VCCS = "linear_voltage_controlled_current_source"  # G
    LINEAR_VCVS = "linear_voltage_controlled_voltage_source"  # E
    LINEAR_CCCS = "linear_current_controlled_current_source"  # F
    LINEAR_CCVS = "linear_current_controlled_voltage_source"  # H
    NON_LINEAR_DEPENDENT = "non_linear_dependent_source"  # B
    LOSSLESS_TRANSMISSION = "lossless_transmission_line"  # T
    LOSSY_TRANSMISSION = "lossy_transmission_line"  # O
    UNIFORM_RC_LINE = "uniform_distributed_rc_line_lossy"  # U
    JUNCTION_DIODE = "junction_diode"
    BJT = "bipolar_junction_transistor"  # Q
    JFET = "junction_field_effect_transistor"  # J
    MOSFET = "mosfet"
    MESFET = "mesfet"  # Z
    SUBCIRCUIT = "subcircuit"  # X
    UNKNOWN = "unknown"  # For unrecognized types

# Separate subtype enums for each component type
class TransistorSubtype(Enum):
    """Transistor subtypes from IEC 62380 Chapter 8."""
    LOW_POWER = "low_power_transistor"
    POWER = "power_transistor"


class CapacitorSubtype(Enum):
    """Capacitor subtypes from IEC 62380 Chapter 10."""
    FIXED_PLASTIC_PAPER = "fixed_plastic_paper"
    FIXED_CERAMIC_CLASS_I = "fixed_ceramic_class_i"
    FIXED_CERAMIC_CLASS_II = "fixed_ceramic_class_ii"
    TANTALUM_SOLID = "tantalum_solid"
    ALUMINUM_NON_SOLID = "aluminum_non_solid"
    ALUMINUM_SOLID = "aluminum_solid"
    ALUMINUM_POLYMER = "aluminum_polymer"
    VARIABLE_CERAMIC = "variable_ceramic"


class ResistorSubtype(Enum):
    """Resistor subtypes from IEC 62380 Chapter 11."""
    FIXED_LOW_DISSIPATION_FILM = "fixed_low_dissipation_film"
    HOT_MOLDED_CARBON = "hot_molded_carbon"
    FIXED_HIGH_DISSIPATION_FILM = "fixed_high_dissipation_film"
    LOW_DISSIPATION_WIREWOUND = "low_dissipation_wirewound"
    HIGH_DISSIPATION_WIREWOUND = "high_dissipation_wirewound"
    SURFACE_MOUNT_LOW_DISSIPATION = "surface_mount_low_dissipation"


class InductorSubtype(Enum):
    """Inductor subtypes from IEC 62380 Chapter 12."""
    STANDARD = "standard_inductor"
    TRANSFORMER = "transformer"


# Type alias for all possible subtypes
ComponentSubtype = Union[
    TransistorSubtype,
    CapacitorSubtype,
    ResistorSubtype,
    InductorSubtype,
    None
]


# Mapping of component types to their valid subtype classes
SUBTYPE_REGISTRY = {
    # Map all transistor types to TransistorSubtype
    ComponentType.BJT: TransistorSubtype,
    ComponentType.MOSFET: TransistorSubtype,
    ComponentType.JFET: TransistorSubtype,
    ComponentType.MESFET: TransistorSubtype,
    # Other components
    ComponentType.CAPACITOR: CapacitorSubtype,
    ComponentType.RESISTOR: ResistorSubtype,
    ComponentType.INDUCTOR: InductorSubtype,
}

# Default subtypes for each component type
DEFAULT_SUBTYPES = {
    # Transistor types
    ComponentType.BJT: TransistorSubtype.LOW_POWER,
    ComponentType.MOSFET: TransistorSubtype.LOW_POWER,
    ComponentType.JFET: TransistorSubtype.LOW_POWER,
    ComponentType.MESFET: TransistorSubtype.LOW_POWER,
    # Other components
    ComponentType.CAPACITOR: CapacitorSubtype.FIXED_PLASTIC_PAPER,
    ComponentType.RESISTOR: ResistorSubtype.FIXED_LOW_DISSIPATION_FILM,
    ComponentType.INDUCTOR: InductorSubtype.STANDARD,
}


@dataclass
class Component:
    """
    Represents an electronic component from a netlist.
    Contains all information needed for FMEDA analysis.
    Uses factory pattern for type-safe component creation.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""  # e.g., "R1", "Q1", "C15"
    type: ComponentType = ComponentType.UNKNOWN
    subtype: Optional[ComponentSubtype] = None  # Type-safe subtype
    subcircuit: Optional[str] = None  # User-defined subcircuit membership
    subcircuit_description: Optional[str] = None  # Role in the subcircuit
    
    # Electrical properties
    value: Optional[float] = None  # Component value (ohms, farads, etc.)
    unit: Optional[str] = None  # Unit of the value
    parameters: Dict[str, Any] = field(default_factory=dict)  # Additional params
    connections: Dict[str, str] = field(default_factory=dict)  # Node connections
    
    # Reliability data
    fit_rate: Optional[float] = None  # User-provided or calculated FIT rate
    delta_tj: Optional[float] = None  # Junction temperature rise (for transistors)
    
    # Analysis flags
    needs_attention: bool = False  # Missing required information
    validation_errors: List[str] = field(default_factory=list)
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self):
        """Set default subtype if not provided and validate subtype."""
        # Set default subtype if not provided
        if self.subtype is None and self.type in DEFAULT_SUBTYPES:
            self.subtype = DEFAULT_SUBTYPES[self.type]
        
        # Validate subtype matches component type
        self._validate_subtype()
    
    def _validate_subtype(self):
        """Internal validation to ensure subtype matches component type."""
        if self.subtype is not None and self.type != ComponentType.UNKNOWN:
            if self.type in SUBTYPE_REGISTRY:
                valid_subtype_class = SUBTYPE_REGISTRY[self.type]
                if not isinstance(self.subtype, valid_subtype_class):
                    self.validation_errors.append(
                        f"Invalid subtype {self.subtype} for component type {self.type}"
                    )
                    self.needs_attention = True
    
    def validate(self) -> List[str]:
        """
        Validate component has all required information for FMEDA.
        Returns list of validation errors.
        """
        errors = []
        
        # Basic validation
        if not self.name:
            errors.append("Component name is required")
        
        if self.type == ComponentType.UNKNOWN:
            errors.append(f"Component type not identified for {self.name}")
        
        # Subtype validation (already done in _validate_subtype)
        # Just check if there were subtype errors
        if self.type != ComponentType.UNKNOWN and self.subtype is None:
            errors.append(f"Subtype not specified for {self.name}")
        
        # FIT rate validation (for MVP, must be user-provided)
        if self.fit_rate is None or self.fit_rate <= 0:
            errors.append(f"FIT rate must be provided for {self.name}")
        
        # Transistor-specific validation
        if self.type == ComponentType.TRANSISTOR and self.delta_tj is None:
            errors.append(f"Junction temperature rise (ΔTj) required for transistor {self.name}")
        
        # Combine with existing validation errors
        all_errors = errors + self.validation_errors
        self.validation_errors = all_errors
        self.needs_attention = len(all_errors) > 0
        return all_errors
    
    def get_subtype_string(self) -> str:
        """Get the string value of the subtype for database storage."""
        if self.subtype is None:
            return ""
        return self.subtype.value if isinstance(self.subtype, Enum) else str(self.subtype)
    
    def set_subtype_from_string(self, subtype_string: str) -> bool:
        """
        Set subtype from a string value (useful for database loading).
        Returns True if successful, False otherwise.
        """
        if not subtype_string:
            self.subtype = None
            return True
        
        if self.type in SUBTYPE_REGISTRY:
            subtype_class = SUBTYPE_REGISTRY[self.type]
            try:
                # Try to find the matching enum value
                for subtype in subtype_class:
                    if subtype.value == subtype_string:
                        self.subtype = subtype
                        return True
            except Exception:
                pass
        
        return False


class ComponentFactory:
    """
    Factory class for creating type-safe components.
    Ensures proper subtype assignment based on component type.
    """
    
    @staticmethod
    def create_transistor(
        name: str,
        transistor_type: ComponentType = ComponentType.BJT,  # Default to BJT
        subtype: Optional[TransistorSubtype] = None,
        delta_tj: Optional[float] = None,
        **kwargs
    ) -> Component:
        """Create a transistor component with type-safe subtype."""
        # Validate it's a transistor type
        valid_types = [ComponentType.BJT, ComponentType.MOSFET, ComponentType.JFET, ComponentType.MESFET]
        if transistor_type not in valid_types:
            transistor_type = ComponentType.BJT  # Default to BJT
        
        return Component(
            name=name,
            type=transistor_type,
            subtype=subtype or TransistorSubtype.LOW_POWER,
            delta_tj=delta_tj,
            **kwargs
        )
        
    @staticmethod
    def create_capacitor(
        name: str,
        subtype: Optional[CapacitorSubtype] = None,
        value: Optional[float] = None,
        **kwargs
    ) -> Component:
        """Create a capacitor component with type-safe subtype."""
        return Component(
            name=name,
            type=ComponentType.CAPACITOR,
            subtype=subtype or CapacitorSubtype.FIXED_PLASTIC_PAPER,
            value=value,
            unit="F" if value else None,
            **kwargs
        )
    
    @staticmethod
    def create_resistor(
        name: str,
        subtype: Optional[ResistorSubtype] = None,
        value: Optional[float] = None,
        **kwargs
    ) -> Component:
        """Create a resistor component with type-safe subtype."""
        return Component(
            name=name,
            type=ComponentType.RESISTOR,
            subtype=subtype or ResistorSubtype.FIXED_LOW_DISSIPATION_FILM,
            value=value,
            unit="Ω" if value else None,
            **kwargs
        )
    
    @staticmethod
    def create_inductor(
        name: str,
        subtype: Optional[InductorSubtype] = None,
        value: Optional[float] = None,
        **kwargs
    ) -> Component:
        """Create an inductor component with type-safe subtype."""
        return Component(
            name=name,
            type=ComponentType.INDUCTOR,
            subtype=subtype or InductorSubtype.STANDARD,
            value=value,
            unit="H" if value else None,
            **kwargs
        )
    
    @staticmethod
    def create_from_netlist(
        name: str,
        component_prefix: str,
        value: Optional[float] = None,
        **kwargs
    ) -> Component:
        """
        Create a component based on netlist naming convention.
        R* = Resistor, C* = Capacitor, L* = Inductor, Q* = Transistor, D* = Diode
        """
        # Map prefixes to factory methods
        prefix_map = {
            'R': ComponentFactory.create_resistor,
            'C': ComponentFactory.create_capacitor,
            'L': ComponentFactory.create_inductor,
            'Q': lambda name, **kwargs: ComponentFactory.create_transistor(
                name=name, 
                transistor_type=ComponentType.BJT,  # Q prefix is typically BJT
                **kwargs
            ),
        }
        
        # Get the appropriate factory method
        factory_method = prefix_map.get(component_prefix.upper())
        
        if factory_method:
            return factory_method(name=name, value=value, **kwargs)
        
        # Unknown component type
        return Component(
            name=name,
            type=ComponentType.UNKNOWN,
            value=value,
            **kwargs
        )


@dataclass
class FailureMode:
    """
    Represents a failure mode for a component.
    Based on IEC 62380 failure mode distributions.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    component_id: str = ""
    
    # Failure mode definition
    mode: str = ""  # e.g., "Open circuit", "Short circuit", "Drift"
    distribution: float = 0.0  # Percentage (0-100)
    description: Optional[str] = None  # Detailed description
    
    # AI-reasoned fields
    cause: Optional[str] = None  # Why this failure occurs
    effect: Optional[str] = None  # Effect on circuit operation
    violates_safety_goal: bool = True  # Default conservative assumption
    
    # Metadata
    source: str = "IEC_62380"  # Data source
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def validate(self) -> List[str]:
        """Validate failure mode data."""
        errors = []
        
        if not self.mode:
            errors.append("Failure mode name is required")
        
        if not (0 < self.distribution <= 100):
            errors.append(f"Distribution must be >0% and <=100%, got {self.distribution}")
        
        return errors


# Helper function to get all valid subtypes for a component type
def get_valid_subtypes(component_type: ComponentType) -> List[str]:
    """
    Get list of valid subtype strings for a given component type.
    Useful for UI dropdowns and validation.
    """
    if component_type in SUBTYPE_REGISTRY:
        subtype_class = SUBTYPE_REGISTRY[component_type]
        return [subtype.value for subtype in subtype_class]
    return []


# Helper function to parse subtype from string
def parse_subtype(component_type: ComponentType, subtype_string: str) -> Optional[ComponentSubtype]:
    """
    Parse a subtype string into the appropriate enum value.
    Returns None if invalid or not found.
    """
    if component_type in SUBTYPE_REGISTRY:
        subtype_class = SUBTYPE_REGISTRY[component_type]
        for subtype in subtype_class:
            if subtype.value == subtype_string:
                return subtype
    return None