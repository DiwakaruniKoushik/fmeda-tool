# backend/api/routers/system.py

"""
System-level API endpoints including tier status and component reference data.

UPDATED: No longer provides subtype enums (removed in refactoring).
Subtypes are now standard-specific:
- MIL-217F: Query /api/mil217f/styles to get available styles
- IEC 62380: Will have its own endpoint for IEC subtypes
"""
from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from infrastructure.database.common.connection import get_db
from infrastructure.database.models import SystemConfig
from api.schemas.fmeda import TierStatusResponse
from config.settings import settings
import logging

from domain.models.component import ComponentType

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/component-types")
async def get_component_types() -> Dict[str, Any]:
    """
    Get available component types.
    
    Returns universal component types (SPICE-based).
    For subtypes/styles, query standard-specific endpoints:
    - MIL-217F: GET /api/mil217f/styles
    - IEC 62380: GET /api/iec62380/subtypes (future)
    
    Returns:
        Dictionary with component type information
    """
    component_types = {}
    
    for comp_type in ComponentType:
        component_types[comp_type.value] = {
            "value": comp_type.value,
            "name": comp_type.name,
            "display_name": _get_component_type_display_name(comp_type)
        }
    
    return {
        "component_types": component_types,
        "count": len(component_types),
        "note": "For subtypes/styles, query standard-specific endpoints (e.g., /api/mil217f/styles)"
    }


@router.get("/tier-status", response_model=TierStatusResponse)
async def get_tier_status(db: Session = Depends(get_db)) -> TierStatusResponse:
    """
    Get current system tier status and configuration.
    
    Returns information about which tier is currently enabled and
    what features are available at the current tier.
    
    Tiers:
    - core: Basic FMEDA (failure cause, effect)
    - residual: Adds safety mechanism analysis
    - latent: Adds latent fault analysis
    
    Returns:
        TierStatusResponse with current tier and feature flags
    """
    # Get system config from database
    config = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
    
    if not config:
        config = SystemConfig(
            id=1,
            highest_tier_enabled="core"
        )
        db.add(config)
        db.commit()
        db.refresh(config)
    
    current_tier = config.highest_tier_enabled
    tier_levels = {"core": 1, "residual": 2, "latent": 3}
    
    # Match the schema exactly
    return TierStatusResponse(
        current_tier=current_tier,
        tier_level=tier_levels[current_tier],
        features={
            "failure_cause": True,
            "effect_of_failure": True,
            "safety_mechanism_analysis": current_tier in ["residual", "latent"],
            "latent_failure_cause": current_tier == "latent",
            "latent_safety_mechanism_analysis": current_tier == "latent",
        },
        tier_history={
            "core": None,  # Core is always available
            "residual": config.residual_enabled_at.isoformat() if config.residual_enabled_at else None,
            "latent": config.latent_enabled_at.isoformat() if config.latent_enabled_at else None,
        },
        global_ai_defaults=settings.default_ai_enabled_fields
    )

# ============================================================================
# Helper Functions
# ============================================================================

def _get_component_type_display_name(component_type: ComponentType) -> str:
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
        ComponentType.COUPLED_INDUCTOR: "Coupled Inductor",
        ComponentType.BJT: "BJT Transistor",
        ComponentType.MOSFET: "MOSFET",
        ComponentType.JFET: "JFET",
        ComponentType.MESFET: "MESFET",
        ComponentType.JUNCTION_DIODE: "Diode",
        ComponentType.SWITCH: "Switch",
        ComponentType.VOLTAGE_SOURCE: "Voltage Source",
        ComponentType.CURRENT_SOURCE: "Current Source",
        ComponentType.SUBCIRCUIT: "Subcircuit",
        ComponentType.UNKNOWN: "Unknown",
    }
    return display_names.get(component_type, component_type.value)