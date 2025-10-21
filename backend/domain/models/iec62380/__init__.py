# backend/domain/models/iec62380/__init__.py

"""
IEC 62380 Reliability Standard Models

Models specific to IEC 62380 reliability calculations:
- Mission profiles and phases
- Thermal stress calculations
- IEC-specific parameters

These models are ONLY used when project.reliability_standard == "IEC_62380"
"""

from .mission_profile import (
    MissionPhase,
    MissionProfile,
    get_predefined_profiles,
    get_profile_by_name
)

__all__ = [
    # Mission profile models
    "MissionPhase",
    "MissionProfile",
    
    # Helper functions
    "get_predefined_profiles",
    "get_profile_by_name",
]