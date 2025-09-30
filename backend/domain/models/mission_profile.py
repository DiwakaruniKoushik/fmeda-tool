"""
Mission profile models for environmental conditions.
Based on IEC 62380 and automotive industry standards.
"""
from dataclasses import dataclass, field
from typing import List, Optional
import uuid


@dataclass
class MissionPhase:
    """
    Represents a phase in a mission profile.
    Each phase has different environmental conditions.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""  # e.g., "Night Starts", "Day Starts", "Dormant"
    
    # Temperature conditions (user-configurable)
    t_ambient_external: float = 25.0  # External ambient temperature (°C)
    t_ambient_component: float = 40.0  # Component ambient temperature (°C)
    
    # Duration and cycles (user-configurable)
    tau: float = 0.01  # Time fraction of mission profile
    tau_on: float = 0.05  # On-time fraction within phase
    cycles_per_year: int = 1000  # Number of cycles per year


@dataclass
class MissionProfile:
    """
    Complete mission profile for reliability calculations.
    Predefined profiles for automotive applications or custom user-defined.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""  # e.g., "Motor Control", "Passenger Compartment"
    description: Optional[str] = None
    category: str = "automotive"  # automotive, custom
    
    # Mission phases
    phases: List[MissionPhase] = field(default_factory=list)
    
    # Standard compliance
    standard: str = "IEC_62380"
    
    # Flag to distinguish predefined vs user-created
    is_custom: bool = False

    def __post_init__(self):
        """Normalize fields for case-insensitive operations."""
        # Store original for display, normalized for comparison
        self._name_normalized = self.name.lower() if self.name else ""
        self._category_normalized = self.category.lower() if self.category else ""
    
    def matches_name(self, name: str) -> bool:
        """Case-insensitive name matching."""
        return self._name_normalized == name.lower()
    
    def matches_category(self, category: str) -> bool:
        """Case-insensitive category matching."""
        return self._category_normalized == category.lower()
    
    @classmethod
    def motor_control_default(cls) -> 'MissionProfile':
        """Create default motor control mission profile."""
        profile = cls(
            name="Motor Control",
            description="Standard automotive motor control mission profile",
            category="automotive",
            is_custom=False
        )
        
        # Night starts phase
        profile.phases.append(MissionPhase(
            name="Night Starts",
            t_ambient_external=5.0,
            t_ambient_component=32.0,
            tau=0.020,
            tau_on=0.058,
            cycles_per_year=670
        ))
        
        # Day starts phase
        profile.phases.append(MissionPhase(
            name="Day Starts",
            t_ambient_external=15.0,
            t_ambient_component=60.0,
            tau=0.015,
            tau_on=0.058,
            cycles_per_year=1340
        ))
        
        # Dormant phase
        profile.phases.append(MissionPhase(
            name="Dormant",
            t_ambient_external=14.0,
            t_ambient_component=85.0,
            tau=0.023,
            tau_on=0.0,
            cycles_per_year=30
        ))
        
        return profile
    
    @classmethod
    def passenger_compartment_default(cls) -> 'MissionProfile':
        """Create default passenger compartment mission profile."""
        profile = cls(
            name="Passenger Compartment",
            description="Standard automotive passenger compartment mission profile",
            category="automotive",
            is_custom=False
        )
        
        # Night starts phase
        profile.phases.append(MissionPhase(
            name="Night Starts",
            t_ambient_external=5.0,
            t_ambient_component=27.0,
            tau=0.006,
            tau_on=0.058,
            cycles_per_year=670
        ))
        
        # Day starts phase
        profile.phases.append(MissionPhase(
            name="Day Starts",
            t_ambient_external=15.0,
            t_ambient_component=30.0,
            tau=0.046,
            tau_on=0.058,
            cycles_per_year=1340
        ))
        
        # Dormant phase
        profile.phases.append(MissionPhase(
            name="Dormant",
            t_ambient_external=14.0,
            t_ambient_component=85.0,
            tau=0.006,
            tau_on=0.0,
            cycles_per_year=30
        ))
        
        return profile
    
    @classmethod
    def create_custom(cls, name: str, description: str = "", category: str = "") -> 'MissionProfile':
        """Create a custom mission profile template."""
        return cls(
            name=name,
            description=description,
            category=category or "custom",
            is_custom=True,
            phases=[]  # User will add phases
        )