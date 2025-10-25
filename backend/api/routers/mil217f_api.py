# backend/api/routers/mil217f_api.py

"""
MIL-HDBK-217F API Endpoints

REST API for System 2 (Reliability Calculation).
Exposes MIL217FService functionality to the frontend.
"""

from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, Path, Body, Query
from sqlalchemy.orm import Session
from motor.motor_asyncio import AsyncIOMotorDatabase
from uuid import UUID
from pydantic import BaseModel, Field

from domain.models.component import ComponentType

from infrastructure.database.common.connection import get_db
from infrastructure.database.common.mongo_connection import get_mongo_db
from infrastructure.database.models import Component, Project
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

async def _recalculate_all_components(
    project_id: UUID,
    updates: Dict[str, Any],
    db: Session,
    mongo_db: AsyncIOMotorDatabase
) -> Dict[str, int]:
    """
    Recalculate all components in a project with new configuration.
    
    This is a shared helper used by both POST (create/update) and PATCH (update) endpoints.
    
    Args:
        project_id: Project UUID
        updates: Config updates (environment, default_quality, ambient_temp, etc.)
        db: PostgreSQL session
        mongo_db: MongoDB database
    
    Returns:
        Dictionary with recalculation statistics:
        {
            "attempted": 10,
            "successful": 8,
            "failed": 2,
            "skipped_manual": 3
        }
    """
    logger.info(f"Recalculating all components for project {project_id} with new config")
    
    service = MIL217FService(db, mongo_db)
    
    # Get all components with MongoDB calculations
    from infrastructure.database.mil217f.schemas import CollectionNames
    
    # Find all components that have calculations
    calculations = await mongo_db[CollectionNames.COMPONENT_CALCULATIONS].find(
        {},
        {"component_id": 1, "fit_results": 1, "user_inputs": 1, "style_code": 1}
    ).to_list(length=None)
    
    attempted = 0
    successful = 0
    failed = 0
    skipped_manual = 0
    
    for calc in calculations:
        component_id_str = calc['component_id']
        
        # Check if component belongs to this project
        component = db.query(Component).filter(
            Component.id == UUID(component_id_str),
            Component.project_id == project_id
        ).first()
        
        if not component:
            continue
        
        attempted += 1
        
        # Skip if using manual FIT (preserve user's manual values)
        if calc.get('fit_results', {}).get('source') == 'manual':
            skipped_manual += 1
            logger.debug(f"Skipping {component.name} - using manual FIT")
            continue
        
        try:
            # Get existing user inputs
            user_inputs = calc.get('user_inputs', {}).copy()
            
            # CRITICAL: Remove project-level settings from user_inputs so they're taken from new config
            # These should ALWAYS come from project config, not be stored per-component
            user_inputs.pop('environment', None)  # Always use project environment
            user_inputs.pop('ambient_temp', None)  # Shouldn't be here anyway
            user_inputs.pop('ambient_temperature', None)  # NEW: Always use project ambient_temp
            user_inputs.pop('operating_temperature', None)  # LEGACY: Remove old name if exists
            
            # Update quality if project default changed
            if 'default_quality' in updates and 'quality' in user_inputs:
                user_inputs['quality'] = updates['default_quality']
            
            # Recalculate with cleaned inputs + new config
            style_code = calc.get('style_code')
            if style_code:
                result = await service.configure_component(
                    component_id=component.id,
                    style_code=style_code,
                    user_inputs=user_inputs
                )
            
            if result['success']:
                successful += 1
                logger.debug(f"Recalculated {component.name}: {result['fit_rate']}")
            else:
                failed += 1
                component.needs_attention = True
                logger.warning(f"Failed to recalculate {component.name}: {result.get('error')}")
        
        except Exception as e:
            failed += 1
            component.needs_attention = True
            logger.error(f"Error recalculating component {component.name}: {e}")
    
    # Commit any needs_attention updates
    db.commit()
    
    recalculation_summary = {
        "attempted": attempted,
        "successful": successful,
        "failed": failed,
        "skipped_manual": skipped_manual
    }
    
    logger.info(
        f"Recalculation complete for project {project_id}: "
        f"{successful} successful, {failed} failed, {skipped_manual} skipped (manual)"
    )
    
    return recalculation_summary


# ============================================================================
# Request/Response Schemas
# ============================================================================
# NOTE: Order matters! Schemas must be defined before they're referenced.
# ============================================================================

# ---------------------------------------------------------------------------
# Basic Request Schemas (no dependencies)
# ---------------------------------------------------------------------------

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


class BulkConfigureByTypeRequest(BaseModel):
    """Request to bulk configure all components of a specific type."""
    component_type: str = Field(..., description="Component type (e.g., 'resistor', 'capacitor')")
    style_code: str = Field(..., description="MIL-217F style code to apply")
    # User inputs (flat structure, same as regular configure)
    operating_temperature: Optional[float] = None
    operating_power: Optional[float] = None
    rated_power: Optional[float] = None
    operating_voltage: Optional[float] = None
    rated_voltage: Optional[float] = None
    quality: Optional[str] = None
    junction_temp: Optional[float] = None
    hotspot_temp: Optional[float] = None


class BulkManualFitRequest(BaseModel):
    """Request to bulk apply manual FIT to all components of a type."""
    component_type: str = Field(..., description="Component type (e.g., 'resistor', 'capacitor', 'subcircuit')")
    manual_fit: float = Field(..., description="Manual FIT value to apply", gt=0)


# ---------------------------------------------------------------------------
# Result/Response Schemas (define base result schemas first)
# ---------------------------------------------------------------------------

class ComponentConfigResult(BaseModel):
    """Result for a single component configuration."""
    component_id: str
    component_name: str
    success: bool
    fit_rate: Optional[float] = None
    source: Optional[str] = None
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# Response Schemas that depend on ComponentConfigResult
# ---------------------------------------------------------------------------

class BulkConfigureResponse(BaseModel):
    """Response from bulk configuration."""
    success: bool
    total_components: int
    configured_successfully: int
    failed: int
    results: List[ComponentConfigResult]


class BulkManualFitResponse(BaseModel):
    """Response from bulk manual FIT operation."""
    success: bool
    total_components: int
    configured_successfully: int
    failed: int
    results: List[ComponentConfigResult]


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
    
    If config already exists, updates it and recalculates all components.
    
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
            },
            "recalculation_summary": {  // Only if config existed and was updated
                "attempted": 10,
                "successful": 8,
                "failed": 2,
                "skipped_manual": 3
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
        # Check if config already exists
        existing_config = await config_service.get_project_config(project_id)
        
        if existing_config:
            # Config exists - update it and recalculate components
            logger.info(f"Config already exists for project {project_id}, updating and recalculating components")
            updated_config = await config_service.update_project_config(project_id, config_data)
            
            # Recalculate all components with new config
            recalculation_summary = await _recalculate_all_components(
                project_id=project_id,
                updates=config_data,
                db=db,
                mongo_db=mongo_db
            )
            
            return {
                "project_id": str(project_id),
                "config": updated_config,
                "updated": True,
                "recalculation_summary": recalculation_summary
            }
        else:
            # Config doesn't exist - create it (no recalculation needed)
            config = await config_service.create_project_config(project_id, config_data)
            return {
                "project_id": str(project_id),
                "config": config,
                "created": True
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
    recalculate_all: bool = Query(default=True, description="Recalculate all components with new settings"),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Update MIL-217F project configuration and optionally recalculate all components.
    
    When recalculate_all=True (default):
    - Updates all components that have existing calculations
    - Preserves manual FIT rates (doesn't override them)
    - Marks components as "needs attention" if recalculation fails
    
    Request:
        PATCH /projects/{id}/config?recalculate_all=true
        Body: {
            "environment": "GF",
            "default_quality": "P"
        }
    
    Response:
        {
            "project_id": "uuid",
            "config": {...},
            "recalculation_summary": {
                "attempted": 10,
                "successful": 8,
                "failed": 2,
                "skipped_manual": 3
            }
        }
    """
    config_service = ProjectConfigService(db, mongo_db)
    
    # Validate environment if being updated
    if 'environment' in updates and not validate_environment(updates['environment']):
        raise HTTPException(status_code=400, detail=f"Invalid environment '{updates['environment']}'")
    
    try:
        # Update the config
        updated_config = await config_service.update_project_config(project_id, updates)
        
        recalculation_summary = None
        
        # Recalculate all components if requested
        if recalculate_all:
            recalculation_summary = await _recalculate_all_components(
                project_id=project_id,
                updates=updates,
                db=db,
                mongo_db=mongo_db
            )
        
        response = {
            "project_id": str(project_id),
            "config": updated_config
        }
        
        if recalculation_summary:
            response["recalculation_summary"] = recalculation_summary
        
        return response
        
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


# ============================================================================
# Component Configuration Endpoints
# ============================================================================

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


# ============================================================================
# Bulk Configuration Endpoints
# ============================================================================

@router.get("/projects/{project_id}/component-type-counts")
async def get_component_type_counts(
    project_id: UUID = Path(..., description="Project ID"),
    db: Session = Depends(get_db)
):
    """
    Get count of components grouped by type for this project.
    
    Special handling for subcircuits: Groups by model instead of just type.
    This allows users to configure subcircuits with different models separately.
    Also includes existing description for subcircuits.
    
    Used by the frontend to populate the component type dropdown
    with counts in descending order.
    
    Returns:
        {
            "counts": [
                {"type": "resistor", "count": 7, "display": "Resistor (7)"},
                {
                    "type": "subcircuit", 
                    "model": "AD8630", 
                    "count": 2, 
                    "display": "Subcircuit - AD8630 (2)",
                    "description": "Operational Amplifier - TL081"
                },
                {"type": "capacitor", "count": 5, "display": "Capacitor (5)"}
            ]
        }
    """
    from sqlalchemy import func
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Query regular components (non-subcircuits) grouped by type
    regular_counts = db.query(
        Component.type,
        func.count(Component.id).label('count')
    ).filter(
        Component.project_id == project_id,
        Component.type != ComponentType.SUBCIRCUIT
    ).group_by(
        Component.type
    ).all()
    
    # Query subcircuits grouped by type AND model
    # Also get one description per model (they should all be the same for a given model)
    subcircuit_counts = db.query(
        Component.type,
        Component.model,
        func.count(Component.id).label('count'),
        func.max(Component.subcircuit_description).label('description')  # Get description
    ).filter(
        Component.project_id == project_id,
        Component.type == ComponentType.SUBCIRCUIT
    ).group_by(
        Component.type,
        Component.model
    ).all()
    
    # Build result list
    results = []
    
    # Add regular components
    for type_enum, count in regular_counts:
        type_str = type_enum.value
        results.append({
            "type": type_str,
            "count": count,
            "display": f"{type_str.capitalize()} ({count})"
        })
    
    # Add subcircuits (grouped by model)
    for type_enum, model, count, description in subcircuit_counts:
        type_str = type_enum.value
        model_display = model if model else "Unknown"
        results.append({
            "type": type_str,
            "model": model,
            "count": count,
            "description": description,  # Include description
            "display": f"Subcircuit - {model_display} ({count})"
        })
    
    # Sort by count (descending)
    results.sort(key=lambda x: x['count'], reverse=True)
    
    return {
        "counts": results
    }


@router.post("/projects/{project_id}/components/bulk-configure-by-type")
async def bulk_configure_by_type(
    project_id: UUID = Path(..., description="Project ID"),
    request: BulkConfigureByTypeRequest = Body(...),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Bulk configure all components of a specific type with the same MIL-217F settings.
    
    This is a best-effort operation: configures as many components as possible,
    reporting failures individually without stopping the entire operation.
    
    Example Request:
        {
            "component_type": "resistor",
            "style_code": "RC_RCR",
            "operating_temperature": 50,
            "operating_power": 0.1,
            "rated_power": 0.25,
            "quality": "P"
        }
    
    Response includes per-component results showing which succeeded and which failed.
    """
    logger.info(f"Bulk configuring {request.component_type} components for project {project_id}")
    
    # Step 1: Get all components of the specified type
    try:
        component_type_enum = ComponentType[request.component_type.upper()]
    except KeyError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid component type: {request.component_type}"
        )

    components = db.query(Component).filter(
        Component.project_id == project_id,
        Component.type == component_type_enum
    ).all()
    
    if not components:
        raise HTTPException(
            status_code=404,
            detail=f"No components of type '{request.component_type}' found in project"
        )
    
    # Step 2: Extract user inputs from request
    user_inputs = request.model_dump(
        exclude_none=True,
        exclude={'component_type', 'style_code'}
    )
    
    # Step 3: Configure each component (best-effort)
    service = MIL217FService(db, mongo_db)
    results = []
    success_count = 0
    fail_count = 0
    
    for component in components:
        try:
            result = await service.configure_component(
                component_id=component.id,
                style_code=request.style_code,
                user_inputs=user_inputs
            )
            
            if result['success']:
                results.append(ComponentConfigResult(
                    component_id=str(component.id),
                    component_name=component.name,
                    success=True,
                    fit_rate=result['fit_rate'],
                    source=result['source']
                ))
                success_count += 1
            else:
                results.append(ComponentConfigResult(
                    component_id=str(component.id),
                    component_name=component.name,
                    success=False,
                    error=result.get('error', 'Unknown error')
                ))
                fail_count += 1
                
        except Exception as e:
            logger.error(f"Failed to configure component {component.name}: {str(e)}")
            results.append(ComponentConfigResult(
                component_id=str(component.id),
                component_name=component.name,
                success=False,
                error=str(e)
            ))
            fail_count += 1
    
    # Step 4: Commit all changes
    db.commit()
    
    logger.info(
        f"Bulk configuration complete: {success_count} succeeded, "
        f"{fail_count} failed out of {len(components)} total"
    )
    
    return BulkConfigureResponse(
        success=True,
        total_components=len(components),
        configured_successfully=success_count,
        failed=fail_count,
        results=results
    )


@router.post("/projects/{project_id}/components/bulk-manual-fit")
async def bulk_manual_fit(
    project_id: UUID = Path(..., description="Project ID"),
    request: BulkManualFitRequest = Body(...),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Bulk apply manual FIT rate to all components of a specific type.
    
    This endpoint allows users to set a manual FIT rate for all components
    of a given type at once. Useful for:
    - Unsupported component types that have no automatic calculation
    - Overriding automatic calculations with vendor-provided values
    - Quick configuration when detailed parameters aren't available
    
    Example Request:
        {
            "component_type": "subcircuit",
            "manual_fit": 0.0005
        }
    
    Response includes per-component results showing success/failure.
    """
    logger.info(f"Bulk applying manual FIT to {request.component_type} components for project {project_id}")
    
    # Step 1: Get all components of the specified type
    try:
        component_type_enum = ComponentType[request.component_type.upper()]
    except KeyError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid component type: {request.component_type}"
        )

    components = db.query(Component).filter(
        Component.project_id == project_id,
        Component.type == component_type_enum
    ).all()
    
    if not components:
        raise HTTPException(
            status_code=404,
            detail=f"No components of type '{request.component_type}' found in project"
        )
    
    logger.info(f"Found {len(components)} components of type {request.component_type}")
    
    # Step 2: Apply manual FIT to each component
    service = MIL217FService(db, mongo_db)
    results = []
    success_count = 0
    failed_count = 0
    
    for component in components:
        try:
            # Use existing set_manual_fit service method
            result = await service.set_manual_fit(
                component_id=component.id,
                manual_fit=request.manual_fit,
                source_description=None  # No metadata as per requirements
            )
            
            results.append(ComponentConfigResult(
                component_id=str(component.id),
                component_name=component.name,
                success=True,
                fit_rate=result['fit_rate'],
                source='manual',
                error=None
            ))
            success_count += 1
            
        except Exception as e:
            logger.error(f"Failed to set manual FIT for component {component.name}: {e}")
            results.append(ComponentConfigResult(
                component_id=str(component.id),
                component_name=component.name,
                success=False,
                fit_rate=None,
                source=None,
                error=str(e)
            ))
            failed_count += 1
    
    # Commit all changes
    db.commit()
    
    logger.info(f"Bulk manual FIT complete: {success_count} success, {failed_count} failed")
    
    return BulkManualFitResponse(
        success=success_count > 0,
        total_components=len(components),
        configured_successfully=success_count,
        failed=failed_count,
        results=results
    )