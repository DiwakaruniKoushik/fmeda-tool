# backend/domain/models/iec62380/mission_profile.py

"""
IEC 62380 Mission Profile Models

These models are SPECIFIC TO IEC 62380 reliability standard.
Mission profiles define environmental operating conditions over time
as specified in IEC 62380 for reliability calculations.

NOTE: MIL-HDBK-217F does NOT use mission profiles!
MIL-HDBK-217F uses:
- Environment categories (GB, GF, GM, NS, etc.)
- Single ambient temperature value
- Quality grades
See domain/models/mil217f/ for MIL-217F specific models.

Mission Profile Concept (IEC 62380):
- Component operates through different phases (startup, running, dormant)
- Each phase has different temperatures, durations, and power cycling
- Reliability calculation considers cumulative stress across all phases
- Common in automotive: "Motor Control", "Passenger Compartment" profiles
"""

from dataclasses import dataclass, field
from typing import List, Optional
import uuid


@dataclass
class MissionPhase:
    """
    Represents a single phase in an IEC 62380 mission profile.
    
    Each phase defines environmental conditions for a period of operation:
    - Temperature conditions (external ambient vs component ambient)
    - Duration as fraction of total mission time (tau)
    - On-time fraction when component is powered (tau_on)
    - Number of thermal cycles per year
    
    Example: "Night Starts" phase
    - External temp: 5°C (cold weather)
    - Component temp: 32°C (under-hood temperature)
    - Duration: 2% of mission time
    - On-time: 5.8% when powered
    - Cycles: 670/year (2 cold starts per day average)
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""  # e.g., "Night Starts", "Day Starts", "Dormant"
    
    # Temperature conditions (°C)
    t_ambient_external: float = 25.0  # External ambient temperature
    t_ambient_component: float = 40.0  # Component ambient temperature (near component)
    
    # Duration and cycling parameters
    tau: float = 0.01  # Time fraction of mission profile (0.0 to 1.0)
    tau_on: float = 0.05  # On-time fraction within phase (0.0 to 1.0)
    cycles_per_year: int = 1000  # Number of thermal cycles per year in this phase


@dataclass
class MissionProfile:
    """
    Complete IEC 62380 mission profile for reliability calculations.
    
    A mission profile describes how a component operates over its lifetime:
    - Multiple operating phases with different conditions
    - Used to calculate stress factors per IEC 62380
    - Predefined profiles available for common automotive applications
    - Custom profiles can be created by users
    
    Standard IEC 62380 Automotive Profiles:
    1. Motor Control: Under-hood, high temperature variations
    2. Passenger Compartment: Inside cabin, moderate temperatures
    3. Custom: User-defined for special applications
    
    This concept is UNIQUE to IEC 62380 and NOT used by MIL-HDBK-217F.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""  # e.g., "Motor Control", "Passenger Compartment"
    description: Optional[str] = None
    category: str = "automotive"  # automotive, industrial, aerospace, custom
    
    # Mission phases (typically 3-5 phases)
    phases: List[MissionPhase] = field(default_factory=list)
    
    # Standard compliance
    standard: str = "IEC_62380"  # Always IEC 62380 for this model
    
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
        """
        Create default IEC 62380 motor control mission profile.
        
        Typical for under-hood automotive applications:
        - High temperature variations (5°C to 85°C)
        - Frequent thermal cycling (startup/shutdown)
        - 3 distinct operational phases
        
        Per IEC 62380 automotive reference data.
        """
        profile = cls(
            name="Motor Control",
            description="Standard IEC 62380 automotive motor control mission profile - under-hood application with high thermal stress",
            category="automotive",
            is_custom=False
        )
        
        # Night starts phase - Cold weather startup
        profile.phases.append(MissionPhase(
            name="Night Starts",
            t_ambient_external=5.0,  # °C - Cold weather
            t_ambient_component=32.0,  # °C - Under-hood during cold start
            tau=0.020,  # 2% of mission time
            tau_on=0.058,  # 5.8% powered on
            cycles_per_year=670  # ~2 cold starts per day
        ))
        
        # Day starts phase - Warm weather startup
        profile.phases.append(MissionPhase(
            name="Day Starts",
            t_ambient_external=15.0,  # °C - Moderate weather
            t_ambient_component=60.0,  # °C - Under-hood during warm operation
            tau=0.015,  # 1.5% of mission time
            tau_on=0.058,  # 5.8% powered on
            cycles_per_year=1340  # ~4 warm starts per day
        ))
        
        # Dormant phase - Vehicle parked
        profile.phases.append(MissionPhase(
            name="Dormant",
            t_ambient_external=14.0,  # °C - Average parking temperature
            t_ambient_component=85.0,  # °C - Heat soak after operation
            tau=0.023,  # 2.3% of mission time
            tau_on=0.0,  # Not powered
            cycles_per_year=30  # Monthly deep cycles
        ))
        
        return profile
    
    @classmethod
    def passenger_compartment_default(cls) -> 'MissionProfile':
        """
        Create default IEC 62380 passenger compartment mission profile.
        
        Typical for in-cabin automotive applications:
        - Lower temperature variations (5°C to 30°C)
        - Less severe thermal cycling
        - 3 operational phases
        
        Per IEC 62380 automotive reference data.
        """
        profile = cls(
            name="Passenger Compartment",
            description="Standard IEC 62380 automotive passenger compartment mission profile - in-cabin application with moderate thermal stress",
            category="automotive",
            is_custom=False
        )
        
        # Night starts phase - Cold weather operation
        profile.phases.append(MissionPhase(
            name="Night Starts",
            t_ambient_external=5.0,  # °C - Cold weather
            t_ambient_component=27.0,  # °C - In-cabin during cold start
            tau=0.006,  # 0.6% of mission time
            tau_on=0.058,  # 5.8% powered on
            cycles_per_year=670  # ~2 cold starts per day
        ))
        
        # Day starts phase - Warm weather operation
        profile.phases.append(MissionPhase(
            name="Day Starts",
            t_ambient_external=15.0,  # °C - Moderate weather
            t_ambient_component=30.0,  # °C - In-cabin during operation
            tau=0.046,  # 4.6% of mission time
            tau_on=0.058,  # 5.8% powered on
            cycles_per_year=1340  # ~4 warm starts per day
        ))
        
        # Dormant phase - Vehicle parked
        profile.phases.append(MissionPhase(
            name="Dormant",
            t_ambient_external=14.0,  # °C - Average parking temperature
            t_ambient_component=85.0,  # °C - Summer heat soak
            tau=0.006,  # 0.6% of mission time
            tau_on=0.0,  # Not powered
            cycles_per_year=30  # Monthly deep cycles
        ))
        
        return profile
    
    @classmethod
    def create_custom(cls, name: str, description: str = "", category: str = "custom") -> 'MissionProfile':
        """
        Create a custom IEC 62380 mission profile template.
        User must add phases manually.
        
        Args:
            name: Profile name (e.g., "Aerospace High Altitude")
            description: Detailed description
            category: Category (default: "custom")
        
        Returns:
            Empty mission profile ready for user to add phases
        """
        return cls(
            name=name,
            description=description,
            category=category,
            is_custom=True,
            phases=[]
        )
    
    def validate(self) -> List[str]:
        """
        Validate mission profile has required data.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        if not self.name:
            errors.append("Mission profile name is required")
        
        if len(self.phases) == 0:
            errors.append("At least one mission phase is required")
        
        # Validate each phase
        for i, phase in enumerate(self.phases):
            if not phase.name:
                errors.append(f"Phase {i+1} name is required")
            
            if not (0.0 <= phase.tau <= 1.0):
                errors.append(f"Phase '{phase.name}' tau must be between 0.0 and 1.0")
            
            if not (0.0 <= phase.tau_on <= 1.0):
                errors.append(f"Phase '{phase.name}' tau_on must be between 0.0 and 1.0")
            
            if phase.cycles_per_year < 0:
                errors.append(f"Phase '{phase.name}' cycles_per_year must be >= 0")
        
        # Validate total tau sums to ~1.0 (allow some tolerance)
        total_tau = sum(phase.tau for phase in self.phases)
        if not (0.95 <= total_tau <= 1.05):
            errors.append(f"Sum of phase tau values should be ~1.0, got {total_tau:.3f}")
        
        return errors
    
    def get_total_annual_cycles(self) -> int:
        """Calculate total thermal cycles per year across all phases."""
        return sum(phase.cycles_per_year for phase in self.phases)
    
    def get_average_component_temperature(self) -> float:
        """
        Calculate weighted average component temperature.
        Weighted by tau (time fraction) of each phase.
        """
        if not self.phases:
            return 0.0
        
        total_tau = sum(phase.tau for phase in self.phases)
        if total_tau == 0:
            return 0.0
        
        weighted_sum = sum(
            phase.t_ambient_component * phase.tau 
            for phase in self.phases
        )
        return weighted_sum / total_tau


# ============================================================================
# Helper Functions
# ============================================================================

def get_predefined_profiles() -> List[MissionProfile]:
    """
    Get all predefined IEC 62380 mission profiles.
    
    Returns:
        List of standard automotive mission profiles
    """
    return [
        MissionProfile.motor_control_default(),
        MissionProfile.passenger_compartment_default()
    ]


def get_profile_by_name(name: str) -> Optional[MissionProfile]:
    """
    Get a predefined IEC 62380 mission profile by name.
    Case-insensitive search.
    
    Args:
        name: Profile name (e.g., "motor control", "passenger compartment")
    
    Returns:
        MissionProfile if found, None otherwise
    """
    profiles = get_predefined_profiles()
    for profile in profiles:
        if profile.matches_name(name):
            return profile
    return None