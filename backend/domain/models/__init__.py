# ============================================================================
# backend/domain/models/__init__.py (UPDATED)
# ============================================================================

"""
Domain Models

UNIVERSAL models (used by all reliability standards):
- Component: Electronic component with properties
- FailureMode: Component failure modes
- FMEDA models: ISO 26262 safety analysis (FMEDARow, SafetyGoal, SafetyMechanism)

STANDARD-SPECIFIC models:
- IEC 62380: domain.models.iec62380 (mission profiles)

Import Universal Models:
    from domain.models import Component, ComponentType, FMEDARow

Import Standard-Specific Models:
    from domain.models.iec62380 import MissionProfile
    from domain.models.mil217f import MIL217FEnvironment
"""

# Universal component models
from .component import (
    Component,
    ComponentType,
    ComponentFactory,
    FailureMode,
    get_component_type_display_name,
)

# Universal FMEDA models (ISO 26262)
from .fmeda import (
    FMEDARow,
    SafetyMechanism,
    SafetyGoal,
    SinglePointCoverageLevel,
    LatentCoverageLevel,
    get_coverage_levels,
    get_coverage_percentage,
)

__all__ = [
    # ========================================================================
    # Universal Component Models
    # ========================================================================
    "Component",
    "ComponentType",
    "ComponentFactory",
    "FailureMode",
    "get_component_type_display_name",
    
    # ========================================================================
    # Universal FMEDA Models (ISO 26262)
    # ========================================================================
    "FMEDARow",
    "SafetyMechanism",
    "SafetyGoal",
    "SinglePointCoverageLevel",
    "LatentCoverageLevel",
    "get_coverage_levels",
    "get_coverage_percentage",
]

# NOTE: Standard-specific models are NOT exported from here.
# Import them directly from their packages:
#   from domain.models.iec62380 import MissionProfile