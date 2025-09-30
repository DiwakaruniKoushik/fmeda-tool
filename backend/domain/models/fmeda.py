"""
FMEDA (Failure Mode Effects and Diagnostic Analysis) domain models.
Core models for safety analysis per ISO 26262.
"""
from dataclasses import dataclass, field
from typing import Dict, Optional, List, Any
from enum import Enum
from datetime import datetime
import uuid

from domain.models.component import Component


class SinglePointCoverageLevel(Enum):
    """ISO 26262 diagnostic coverage levels for single-point/residual faults."""
    NONE = ("None", 0.0)
    LOW = ("Low", 0.60)
    MEDIUM = ("Medium", 0.90)
    HIGH = ("High", 0.99)
    
    def __init__(self, label: str, percentage: float):
        self.label = label
        self.percentage = percentage
    
    @classmethod
    def from_string(cls, value: str) -> 'SinglePointCoverageLevel':
        """Convert string representation to enum."""
        value_upper = value.upper()
        for level in cls:
            if level.label.upper() == value_upper:
                return level
        raise ValueError(f"Invalid single-point coverage level: {value}")


class LatentCoverageLevel(Enum):
    """ISO 26262 diagnostic coverage levels for latent faults."""
    NONE = ("None", 0.0)
    LOW = ("Low", 0.60)
    MEDIUM = ("Medium", 0.80)  # Note: 80% for latent, not 90%
    HIGH = ("High", 0.90)      # Note: 90% for latent, not 99%
    
    def __init__(self, label: str, percentage: float):
        self.label = label
        self.percentage = percentage
    
    @classmethod
    def from_string(cls, value: str) -> 'LatentCoverageLevel':
        """Convert string representation to enum."""
        value_upper = value.upper()
        for level in cls:
            if level.label.upper() == value_upper:
                return level
        raise ValueError(f"Invalid latent coverage level: {value}")


@dataclass
class SafetyMechanism:
    """
    Represents a safety mechanism that can detect/mitigate failures.
    Based on ISO 26262 Appendix D examples.
    AI will determine applicability based on mechanism description.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""  # e.g., "Voltage monitoring", "CRC check"
    description: str = ""  # Detailed description of how it works
    typical_single_point_coverage: Optional[str] = None  # "None", "Low", "Medium", "High"
    typical_latent_coverage: Optional[str] = None  # "None", "Low", "Medium", "High"


@dataclass
class SafetyRequirement:
    """
    Represents a safety requirement/goal for the system.
    AI will determine if failures violate this requirement based on descriptions.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""  # e.g., "No unintended acceleration"
    description: str = ""  # Detailed requirement description


@dataclass
class FMEDARow:
    """
    Represents a single row in the FMEDA analysis table.
    Contains all columns required for ISO 26262 compliance.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str = ""
    component_id: str = ""
    
    # Basic component information
    component_name: str = ""  # e.g., "R1"
    component_type: str = ""  # e.g., "Resistor"
    component_subtype: str = ""  # e.g., "Fixed low dissipation film"
    
    # Failure rate data
    failure_rate_fit: float = 0.0  # Base failure rate
    failure_mode: str = ""  # e.g., "Open circuit"
    failure_mode_distribution: float = 0.0  # Percentage
    
    # Single-point fault analysis
    failure_cause: str = ""  # AI-reasoned cause
    violates_safety_goal: bool = True  # Conservative default
    effect_of_failure: str = ""  # AI-reasoned effect
    safety_mechanism: Optional[str] = None  # Selected mechanism
    failure_mode_coverage: str = "None"  # Single-point coverage level
    residual_fit: float = 0.0  # Calculated single-point FIT
    
    # Latent fault analysis
    latent_fault_possible: bool = True  # Conservative default
    latent_failure_cause: Optional[str] = None  # AI-reasoned
    latent_safety_mechanism: Optional[str] = None  # Selected mechanism
    latent_coverage: str = "None"  # Latent coverage level
    latent_fit: float = 0.0  # Calculated multi-point FIT
    
    # Additional custom columns
    custom_columns: Dict[str, Any] = field(default_factory=dict)
    
    def calculate_residual_fit(self) -> float:
        """
        Calculate single-point/residual FIT.
        Formula: FIT × Distribution × (1 - Single-Point Coverage)
        
        Uses SinglePointCoverageLevel percentages:
        - None: 0%, Low: 60%, Medium: 90%, High: 99%
        """
        coverage = SinglePointCoverageLevel.from_string(self.failure_mode_coverage)
        distribution_factor = self.failure_mode_distribution / 100.0
        self.residual_fit = (
            self.failure_rate_fit * 
            distribution_factor * 
            (1 - coverage.percentage)
        )
        return self.residual_fit
    
    def calculate_latent_fit(self) -> float:
        """
        Calculate multi-point/latent FIT.
        Formula: FIT x Distribution x Single-Point Coverage x (1 - Latent Coverage)
        
        Uses different coverage percentages:
        - Single-Point: None: 0%, Low: 60%, Medium: 90%, High: 99%
        - Latent: None: 0%, Low: 60%, Medium: 80%, High: 90%
        """
        primary_coverage = SinglePointCoverageLevel.from_string(self.failure_mode_coverage)
        latent_coverage = LatentCoverageLevel.from_string(self.latent_coverage)
        distribution_factor = self.failure_mode_distribution / 100.0
        
        self.latent_fit = (
            self.failure_rate_fit * 
            distribution_factor * 
            primary_coverage.percentage *
            (1 - latent_coverage.percentage)
        )
        return self.latent_fit
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Excel export."""
        return {
            "Component Name": self.component_name,
            "Component Type": self.component_type,
            "Component Subtype": self.component_subtype,
            "Failure Rate (FIT)": self.failure_rate_fit,
            "Failure Mode": self.failure_mode,
            "Failure Mode Distribution (%)": self.failure_mode_distribution,
            "Failure Cause": self.failure_cause,
            "Violates Safety Goal": "Yes" if self.violates_safety_goal else "No",
            "Effect of Failure": self.effect_of_failure,
            "Safety Mechanism": self.safety_mechanism or "None",
            "Failure Mode Coverage": self.failure_mode_coverage,
            "Residual/Single-Point FIT": self.residual_fit,
            "Latent Fault Possible": "Yes" if self.latent_fault_possible else "No",
            "Latent Failure Cause": self.latent_failure_cause or "",
            "Latent Safety Mechanism": self.latent_safety_mechanism or "None",
            "Latent Coverage": self.latent_coverage,
            "Latent/Multi-Point FIT": self.latent_fit,
            **self.custom_columns  # Include any custom columns
        }


@dataclass
class FMEDAProject:
    """
    Represents a complete FMEDA analysis project.
    Container for all components, safety mechanisms, and results.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: Optional[str] = None
    
    # Configuration
    reliability_standard: str = "IEC_62380"
    safety_standard: str = "ISO_26262"
    mission_profile_id: Optional[str] = None
    
    # Collections
    components: List[Component] = field(default_factory=list)
    safety_mechanisms: List[SafetyMechanism] = field(default_factory=list)
    safety_requirements: List[SafetyRequirement] = field(default_factory=list)
    fmeda_rows: List[FMEDARow] = field(default_factory=list)
    
    # Subcircuit definitions
    subcircuits: Dict[str, str] = field(default_factory=dict)  # name: description
    
    # Processing state
    status: str = "created"  # created, parsing, processing, completed, error
    progress: int = 0  # 0-100 percentage
    current_step: Optional[str] = None  # Current processing step
    
    # Metrics (calculated after processing)
    total_fit: Optional[float] = None
    single_point_fit: Optional[float] = None
    latent_fit: Optional[float] = None
    
    # User information
    created_by: Optional[str] = None  # User email or ID
    organization: Optional[str] = None
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    
    def calculate_metrics(self) -> Dict[str, float]:
        """Calculate overall FMEDA metrics."""
        total = sum(row.failure_rate_fit for row in self.fmeda_rows)
        single_point = sum(row.residual_fit for row in self.fmeda_rows)
        latent = sum(row.latent_fit for row in self.fmeda_rows)
        
        self.total_fit = total
        self.single_point_fit = single_point
        self.latent_fit = latent
        
        return {
            "total_fit": total,
            "single_point_fit": single_point,
            "latent_fit": latent,
            "spfm": (1 - single_point / total) * 100 if total > 0 else 0,
            "lfm": (1 - latent / total) * 100 if total > 0 else 0
        }


# Helper functions for coverage levels
def get_coverage_levels() -> Dict[str, List[str]]:
    """
    Get all available coverage levels for UI dropdowns.
    Returns both single-point and latent coverage options.
    """
    return {
        "single_point": [level.label for level in SinglePointCoverageLevel],
        "latent": [level.label for level in LatentCoverageLevel]
    }


def get_coverage_percentage(coverage_type: str, level: str) -> float:
    """
    Get the percentage value for a coverage level.
    
    Args:
        coverage_type: "single_point" or "latent"
        level: "None", "Low", "Medium", or "High"
    
    Returns:
        The percentage as a float (0.0 to 1.0)
    """
    if coverage_type == "single_point":
        return SinglePointCoverageLevel.from_string(level).percentage
    elif coverage_type == "latent":
        return LatentCoverageLevel.from_string(level).percentage
    else:
        raise ValueError(f"Invalid coverage type: {coverage_type}")