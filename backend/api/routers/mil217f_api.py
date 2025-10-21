# backend/api/routers/mil217f_api.py

"""
MIL-HDBK-217F API Endpoints

REST API for System 2 (Reliability Calculation).
Exposes MIL217FService functionality to the frontend.
"""

from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, Path, Body
from sqlalchemy.orm import Session
from motor.motor_asyncio import AsyncIOMotorDatabase
from uuid import UUID
from pydantic import BaseModel, Field

from infrastructure.database.common.connection import get_db
from infrastructure.database.common.mongo_connection import get_mongo_db
from domain.services.mil217f.mil217f_service import MIL217FService
from domain.services.project_config_service import ProjectConfigService
from infrastructure.database.mil217f.constants import (
    MIL217F_ENVIRONMENTS,
    get_environment_by_symbol,
    get_environments_by_category,
    validate_environment
)
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# Helper Functions
# ============================================================================

def convert_mongo_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert MongoDB document to JSON-serializable dict.
    Removes ObjectId fields that can't be serialized.
    
    Args:
        doc: MongoDB document
    
    Returns:
        JSON-serializable dict
    """
    if doc and '_id' in doc:
        doc.pop('_id')
    return doc


# ============================================================================
# Request/Response Schemas
# ============================================================================

class ConfigureComponentRequest(BaseModel):
    """Request to configure a component with MIL-217F parameters"""
    style_code: str = Field(..., description="MIL-217F style code (e.g., 'RC_RCR')")
    operating_temperature: Optional[float] = Field(None, description="Operating temperature in °C")
    operating_power: Optional[float] = Field(None, description="Operating power in W", ge=0)
    rated_power: Optional[float] = Field(None, description="Rated power in W", ge=0)
    operating_voltage: Optional[float] = Field(None, description="Operating voltage in V", ge=0)
    rated_voltage: Optional[float] = Field(None, description="Rated voltage in V", ge=0)
    quality: Optional[str] = Field(None, description="Quality grade override (S/R/P/M/MIL-SPEC/Lower)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "style_code": "RC_RCR",
                "operating_temperature": 50,
                "operating_power": 0.1,
                "rated_power": 0.25,
                "quality": "P"
            }
        }


class ManualFitRequest(BaseModel):
    """Request to set manual FIT override"""
    manual_fit: float = Field(..., description="Manual FIT value", gt=0)
    source_description: Optional[str] = Field(None, description="Where manual FIT came from")
    
    class Config:
        json_schema_extra = {
            "example": {
                "manual_fit": 0.0025,
                "source_description": "Vendor datasheet at 40°C"
            }
        }


class ToggleFitSourceRequest(BaseModel):
    """Request to toggle between calculated and manual FIT"""
    source: str = Field(..., description="FIT source to use", pattern="^(calculated|manual)$")


class BatchConfigureRequest(BaseModel):
    """Request to configure multiple components in a family"""
    family_pattern: str = Field(..., description="Family pattern (e.g., 'R*', 'C*')")
    style_code: str = Field(..., description="MIL-217F style code")
    operating_temperature: Optional[float] = None
    operating_power: Optional[float] = Field(None, ge=0)
    rated_power: Optional[float] = Field(None, ge=0)
    quality: Optional[str] = None


class ProjectConfigRequest(BaseModel):
    """Request to configure MIL-217F project settings"""
    environment: str = Field(..., description="Environment symbol (GB, GF, GM, etc.)")
    default_quality: str = Field(default="Lower", description="Default quality grade")
    ambient_temp: float = Field(default=25.0, description="Default ambient temperature in °C")


# ============================================================================
# Reference Data Endpoints
# ============================================================================

@router.get("/environments")
async def get_environments(category: Optional[str] = None):
    """
    Get MIL-217F environmental factors for project setup.
    
    Query Parameters:
    - category: Optional filter ("Ground", "Naval", "Airborne", "Space", "Missile", "Cannon")
    
    Returns:
        List of environment reference data (NO π_E values - those are style-specific!)
    
    Example Response:
        {
            "environments": [
                {
                    "symbol": "GB",
                    "name": "Ground, Benign",
                    "description": "Nonmobile, temperature controlled...",
                    "category": "Ground"
                },
                ...
            ],
            "count": 14
        }
    """
    environments = get_environments_by_category(category) if category else MIL217F_ENVIRONMENTS
    
    return {
        "environments": environments,
        "count": len(environments),
        "note": "π_E values are component-style-specific and stored in each style's calculation pipeline"
    }


@router.get("/environments/{symbol}")
async def get_environment(symbol: str = Path(..., description="Environment symbol (e.g., 'GB', 'GF')")):
    """
    Get details for a specific environment.
    
    Returns:
        Environment details
    """
    env = get_environment_by_symbol(symbol)
    
    if not env:
        raise HTTPException(
            status_code=404,
            detail=f"Environment '{symbol}' not found. Valid symbols: {', '.join([e['symbol'] for e in MIL217F_ENVIRONMENTS])}"
        )
    
    return env


# ============================================================================
# Project Configuration Endpoints
# ============================================================================

@router.post("/projects/{project_id}/config")
async def create_project_config(
    project_id: UUID = Path(..., description="Project ID"),
    request: ProjectConfigRequest = Body(...),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Configure MIL-217F settings for a project.
    
    This stores MIL-217F specific configuration in MongoDB (NOT in PostgreSQL).
    Should be called once during project setup.
    
    Request Body:
        {
            "environment": "GB",
            "default_quality": "Lower",
            "ambient_temp": 25.0
        }
    
    Response:
        {
            "project_id": "uuid",
            "config": {
                "environment": "GB",
                "default_quality": "Lower",
                "ambient_temp": 25.0,
                "created_at": "..."
            }
        }
    """
    config_service = ProjectConfigService(db, mongo_db)
    
    # Validate environment is valid
    if not validate_environment(request.environment):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid environment '{request.environment}'. Use /api/mil217f/environments to see valid options."
        )
    
    config_data = request.model_dump()
    
    try:
        config = await config_service.create_project_config(project_id, config_data)
        return {
            "project_id": str(project_id),
            "config": config
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/projects/{project_id}/config")
async def get_project_config(
    project_id: UUID = Path(..., description="Project ID"),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Get MIL-217F configuration for a project.
    
    Response:
        {
            "project_id": "uuid",
            "standard": "MIL_HDBK_217F",
            "config": {
                "environment": "GB",
                "default_quality": "Lower",
                "ambient_temp": 25.0
            }
        }
    """
    config_service = ProjectConfigService(db, mongo_db)
    
    config_data = await config_service.get_project_config(project_id)
    
    if not config_data:
        raise HTTPException(
            status_code=404,
            detail="Project configuration not found. Create config first using POST /projects/{id}/config"
        )
    
    return {
        "project_id": str(project_id),
        **config_data
    }


@router.patch("/projects/{project_id}/config")
async def update_project_config(
    project_id: UUID = Path(..., description="Project ID"),
    updates: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Update MIL-217F project configuration.
    
    Request Body:
        {
            "environment": "GF",  // Change environment
            "default_quality": "P"  // Change default quality
        }
    """
    config_service = ProjectConfigService(db, mongo_db)
    
    # Validate environment if being updated
    if 'environment' in updates and not validate_environment(updates['environment']):
        raise HTTPException(status_code=400, detail=f"Invalid environment '{updates['environment']}'")
    
    try:
        updated_config = await config_service.update_project_config(project_id, updates)
        return {
            "project_id": str(project_id),
            "config": updated_config
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# Component Style Endpoints
# ============================================================================

@router.get("/styles")
async def get_mil217f_styles(
    component_type: Optional[str] = None,
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Get available MIL-217F styles.
    
    Query Parameters:
    - component_type: Filter by type (e.g., "Resistor", "Capacitor")
    
    Returns:
        List of style metadata for UI dropdown
    """
    from infrastructure.database.mil217f.schemas import CollectionNames
    
    query = {}
    if component_type:
        query['component_type'] = component_type
    
    # Exclude _id to avoid ObjectId serialization issues
    projection = {
        '_id': 0,
        'style_code': 1,
        'component_type': 1,
        'description': 1,
        'specification': 1,
        'section': 1,
        'quality_grades': 1,
        'formula_description': 1,
        'alternate_codes': 1
    }
    
    cursor = mongo_db[CollectionNames.STYLES].find(query, projection)
    styles = await cursor.to_list(length=100)
    
    return {
        "styles": styles,
        "count": len(styles)
    }


@router.get("/styles/{style_code}")
async def get_style_metadata(
    style_code: str = Path(..., description="Style code or alternate code"),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Get complete metadata for a specific style.
    
    Supports both primary style codes and alternate codes.
    For example: "RC", "RCR", or "RC_RCR" all return the same style.
    
    Returns:
        Complete style metadata including calculation pipeline
    """
    from infrastructure.database.mil217f.schemas import CollectionNames
    
    # Search by primary style_code OR in alternate_codes array
    style = await mongo_db[CollectionNames.STYLES].find_one(
        {
            '$or': [
                {'style_code': style_code},
                {'alternate_codes': style_code}
            ]
        },
        {'_id': 0}  # Exclude ObjectId
    )
    
    if not style:
        raise HTTPException(
            status_code=404, 
            detail=f"Style '{style_code}' not found. Use /api/mil217f/styles to see available styles."
        )
    
    return style

@router.post("/projects/{project_id}/components/{component_id}/configure")
async def configure_component(
    project_id: UUID = Path(..., description="Project ID"),
    component_id: UUID = Path(..., description="Component ID"),
    request: ConfigureComponentRequest = Body(...),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Configure a component with MIL-217F parameters and calculate FIT.
    
    This is the main endpoint for System 2 integration.
    
    Request Body:
        {
            "style_code": "RC_RCR",
            "operating_temperature": 50,
            "operating_power": 0.1,
            "rated_power": 0.25,
            "quality": "P"
        }
    
    Response:
        {
            "success": true,
            "component_id": "uuid",
            "component_name": "R1",
            "style_code": "RC_RCR",
            "fit_rate": 0.00036,
            "source": "calculated",
            "breakdown": {
                "lambda_b": 0.0012,
                "pi_R": 1.0,
                "pi_Q": 0.3,
                "pi_E": 1.0,
                ...
            },
            "warnings": [],
            "is_overstressed": false
        }
    """
    service = MIL217FService(db, mongo_db)
    
    # Convert request to dict
    user_inputs = request.model_dump(exclude_none=True, exclude={'style_code'})
    
    result = await service.configure_component(
        component_id=component_id,
        style_code=request.style_code,
        user_inputs=user_inputs
    )
    
    if not result['success']:
        raise HTTPException(
            status_code=400,
            detail=result.get('error', 'Configuration failed')
        )
    
    return result


@router.post("/projects/{project_id}/components/{component_id}/manual-fit")
async def set_manual_fit(
    project_id: UUID = Path(..., description="Project ID"),
    component_id: UUID = Path(..., description="Component ID"),
    request: ManualFitRequest = Body(...),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Set manual FIT override for a component.
    
    Use when:
    - Calculation not possible (e.g., subcircuits, unsupported environment)
    - User has better data (vendor testing, field data)
    - Conservative estimate needed
    
    Request Body:
        {
            "manual_fit": 0.0025,
            "source_description": "TI LM324 datasheet at 40°C"
        }
    
    Response:
        {
            "success": true,
            "component_id": "uuid",
            "fit_rate": 0.0025,
            "source": "manual"
        }
    """
    service = MIL217FService(db, mongo_db)
    
    result = await service.set_manual_fit(
        component_id=component_id,
        manual_fit=request.manual_fit,
        source_description=request.source_description
    )
    
    if not result['success']:
        raise HTTPException(status_code=400, detail=result['error'])
    
    return result


@router.post("/projects/{project_id}/components/{component_id}/toggle-source")
async def toggle_fit_source(
    project_id: UUID = Path(..., description="Project ID"),
    component_id: UUID = Path(..., description="Component ID"),
    request: ToggleFitSourceRequest = Body(...),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Toggle between calculated and manual FIT.
    
    Request Body:
        {
            "source": "calculated" or "manual"
        }
    
    Response:
        {
            "success": true,
            "component_id": "uuid",
            "source": "manual",
            "fit_rate": 0.0025
        }
    """
    service = MIL217FService(db, mongo_db)
    
    result = await service.toggle_fit_source(
        component_id=component_id,
        source=request.source
    )
    
    if not result['success']:
        raise HTTPException(status_code=400, detail=result['error'])
    
    return result


@router.get("/projects/{project_id}/components/{component_id}/calculation")
async def get_component_calculation(
    project_id: UUID = Path(..., description="Project ID"),
    component_id: UUID = Path(..., description="Component ID"),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Get complete calculation state for a component.
    
    Returns combined data from PostgreSQL and MongoDB:
    - Component info (PostgreSQL)
    - Calculation state (MongoDB)
    - Final FIT rate (PostgreSQL)
    
    Response:
        {
            "component_id": "uuid",
            "component_name": "R1",
            "component_type": "resistor",
            "resistance_value": 10000,
            "unit": "Ω",
            "fit_rate": 0.00036,  ← From PostgreSQL (single source of truth)
            "calculation": {       ← From MongoDB (full state)
                "style_code": "RC_RCR",
                "user_inputs": {...},
                "calculated_values": {...},
                "fit_results": {
                    "calculated_fit": 0.00036,
                    "manual_fit": null,
                    "active_fit": 0.00036,
                    "source": "calculated"
                },
                "status": {...}
            }
        }
    """
    service = MIL217FService(db, mongo_db)
    
    result = await service.get_component_calculation(component_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Component not found")
    
    return result
