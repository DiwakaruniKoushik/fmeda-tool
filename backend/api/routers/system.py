# backend/api/routers/system.py
"""
System-level API endpoints including tier status.
"""
from typing import Dict, Any, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from infrastructure.database.connection import get_db
from infrastructure.database.models import SystemConfig
from api.schemas import TierStatusResponse
from config.settings import settings
import logging

from domain.models.component import (
    ComponentType,
    SUBTYPE_REGISTRY,
    TransistorSubtype,
    CapacitorSubtype,
    ResistorSubtype,
    InductorSubtype,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/system", tags=["system"])

@router.get("/component-subtypes")
async def get_component_subtypes() -> Dict[str, List[str]]:
    """
    Get available subtypes for each component type.
    Returns a mapping of component type to list of available subtype values.
    Component types without defined subtypes will return ["standard"].
    
    Returns:
        Dictionary mapping component type strings to lists of subtype strings
        
    Example:
        {
            "resistor": ["fixed_low_dissipation_film", "hot_molded_carbon", ...],
            "capacitor": ["fixed_plastic_paper", "fixed_ceramic_class_i", ...],
            "junction_diode": ["standard"],
            ...
        }
    """
    subtypes_map = {}
    
    # Iterate through all component types
    for component_type in ComponentType:
        type_key = component_type.value  # e.g., "resistor", "capacitor"
        
        if component_type in SUBTYPE_REGISTRY:
            # This type has defined subtypes - get all enum values
            subtype_enum_class = SUBTYPE_REGISTRY[component_type]
            subtypes_map[type_key] = [subtype.value for subtype in subtype_enum_class]
        else:
            # This type has no defined subtypes - default to "standard"
            subtypes_map[type_key] = ["standard"]
    
    return subtypes_map

@router.get("/tier-status", response_model=TierStatusResponse)
async def get_tier_status(db: Session = Depends(get_db)) -> TierStatusResponse:
    """
    Get current system tier status and configuration.
    
    Returns:
        Current tier level, enabled features, tier history, and global AI defaults
    """
    # Get system config from database
    config = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
    
    if not config:
        # Should not happen if startup validation ran, but handle gracefully
        logger.warning("SystemConfig not found, initializing defaults")
        config = SystemConfig(
            id=1,
            highest_tier_enabled=settings.get_current_tier()
        )
        db.add(config)
        db.commit()
        db.refresh(config)
    
    return TierStatusResponse(
        current_tier=settings.get_current_tier(),
        tier_level=settings.get_tier_level(),
        features={
            "residual_analysis_enabled": settings.enable_residual_analysis,
            "latent_analysis_enabled": settings.enable_latent_analysis
        },
        tier_history={
            "residual_enabled_at": config.residual_enabled_at,
            "latent_enabled_at": config.latent_enabled_at
        },
        global_ai_defaults=settings.default_ai_enabled_fields
    )