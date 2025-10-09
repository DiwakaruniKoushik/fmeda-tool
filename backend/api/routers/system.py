# backend/api/routers/system.py
"""
System-level API endpoints including tier status.
"""
from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from infrastructure.database.connection import get_db
from infrastructure.database.models import SystemConfig
from api.schemas import TierStatusResponse
from config.settings import settings
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/system", tags=["system"])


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