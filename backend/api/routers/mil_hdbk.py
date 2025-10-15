# backend/api/routers/reliability_standards/mil_hdbk.py

"""
API router for MIL-HDBK-217F reliability standard.
Namespaced under /api/v1/reliability-standards/mil-hdbk-217f/

Handles:
- Environmental factors (list and get)
- Project configuration (get, create, update)
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
import logging

from infrastructure.database.connection import get_db
from infrastructure.database.mil_hdbk import (
    MilHdbkEnvironmentalFactor, 
    MilHdbkProjectConfig
)
from infrastructure.database.models import Project
from api.schemas import (
    MilHdbkEnvironmentalFactorResponse,
    MilHdbkProjectConfigCreate,
    MilHdbkProjectConfigResponse
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/mil-hdbk-217f", tags=["MIL-HDBK-217F"])


# ============= Environmental Factors Endpoints =============

@router.get("/environmental-factors", response_model=List[MilHdbkEnvironmentalFactorResponse])
async def list_environmental_factors(
    db: Session = Depends(get_db)
) -> List[MilHdbkEnvironmentalFactorResponse]:
    """
    Get list of all MIL-HDBK-217F environmental factors.
    
    Returns factors ordered by display_order for consistent UI presentation.
    """
    factors = db.query(MilHdbkEnvironmentalFactor).order_by(
        MilHdbkEnvironmentalFactor.display_order
    ).all()
    
    logger.info(f"Retrieved {len(factors)} MIL-HDBK-217F environmental factors")
    
    return [MilHdbkEnvironmentalFactorResponse.model_validate(f) for f in factors]


@router.get("/environmental-factors/{factor_id}", response_model=MilHdbkEnvironmentalFactorResponse)
async def get_environmental_factor(
    factor_id: UUID,
    db: Session = Depends(get_db)
) -> MilHdbkEnvironmentalFactorResponse:
    """
    Get a specific environmental factor by ID.
    """
    factor = db.query(MilHdbkEnvironmentalFactor).filter(
        MilHdbkEnvironmentalFactor.id == factor_id
    ).first()
    
    if not factor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Environmental factor {factor_id} not found"
        )
    
    return MilHdbkEnvironmentalFactorResponse.model_validate(factor)


# ============= Project Configuration Endpoints =============

@router.get("/project-config/{project_id}", response_model=MilHdbkProjectConfigResponse)
async def get_project_config(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> MilHdbkProjectConfigResponse:
    """
    Get MIL-HDBK-217F configuration for a specific project.
    
    Returns the project's selected environmental factor.
    """
    # Verify project exists and uses MIL-HDBK-217F
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found"
        )
    
    if project.reliability_standard != "MIL_HDBK_217F":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Project uses {project.reliability_standard}, not MIL-HDBK-217F"
        )
    
    # Get config
    config = db.query(MilHdbkProjectConfig).filter(
        MilHdbkProjectConfig.project_id == project_id
    ).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No MIL-HDBK-217F configuration found for project {project_id}"
        )
    
    return MilHdbkProjectConfigResponse.model_validate(config)


@router.put(
    "/project-config/{project_id}", 
    response_model=MilHdbkProjectConfigResponse,
    status_code=status.HTTP_200_OK
)
async def update_project_config(
    project_id: UUID,
    config_data: MilHdbkProjectConfigCreate,
    db: Session = Depends(get_db)
) -> MilHdbkProjectConfigResponse:
    """
    Create or update MIL-HDBK-217F configuration for a project.
    
    Sets the environmental factor for the project.
    If config doesn't exist, creates it. If it exists, updates it.
    """
    # Verify project exists and uses MIL-HDBK-217F
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found"
        )
    
    if project.reliability_standard != "MIL_HDBK_217F":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Project uses {project.reliability_standard}, not MIL-HDBK-217F"
        )
    
    # Verify environmental factor exists
    env_factor = db.query(MilHdbkEnvironmentalFactor).filter(
        MilHdbkEnvironmentalFactor.id == config_data.environmental_factor_id
    ).first()
    
    if not env_factor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Environmental factor {config_data.environmental_factor_id} not found"
        )
    
    # Check if config already exists
    config = db.query(MilHdbkProjectConfig).filter(
        MilHdbkProjectConfig.project_id == project_id
    ).first()
    
    if config:
        # Update existing config
        config.environmental_factor_id = config_data.environmental_factor_id
        logger.info(f"Updated MIL-HDBK-217F config for project {project_id}")
    else:
        # Create new config
        config = MilHdbkProjectConfig(
            project_id=project_id,
            environmental_factor_id=config_data.environmental_factor_id
        )
        db.add(config)
        logger.info(f"Created MIL-HDBK-217F config for project {project_id}")
    
    db.commit()
    db.refresh(config)
    
    return MilHdbkProjectConfigResponse.model_validate(config)


@router.delete("/project-config/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project_config(
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Delete MIL-HDBK-217F configuration for a project.
    
    Used when switching to a different reliability standard.
    """
    config = db.query(MilHdbkProjectConfig).filter(
        MilHdbkProjectConfig.project_id == project_id
    ).first()
    
    if config:
        db.delete(config)
        db.commit()
        logger.info(f"Deleted MIL-HDBK-217F config for project {project_id}")
    
    # Return 204 even if config didn't exist (idempotent)
    return None