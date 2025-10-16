# backend/api/routers/reliability_standards/mil217f_router.py

"""
API Router for MIL-HDBK-217F reliability calculations.

Provides RESTful endpoints for:
- Component subtype definitions
- Project configuration
- Family configuration  
- Component parameter management
- FIT calculations (single and batch)
- Manual FIT overrides
- Debugging utilities

All endpoints are namespaced under:
/api/v1/reliability-standards/mil-hdbk-217f/
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
import logging

from infrastructure.database.connection import get_db
from infrastructure.database.models import Component, Project
from infrastructure.database.mil217f_models import (
    MIL217FComponentDefinition,
    ComponentFamily
)
from domain.services.mil217f import (
    MIL217FCalculationEngine,
    MIL217FLookupService,
    MIL217FParameterResolver
)
from api.schemas.mil217f_schemas import (
    ComponentDefinitionResponse,
    ComponentDefinitionListResponse,
    ProjectConfigResponse,
    ProjectConfigUpdate,
    FamilyConfigResponse,
    FamilyConfigUpdate,
    FamilyBatchCalculateRequest,
    ComponentParameterUpdate,
    ComponentSubtypeUpdate,
    CalculationRequest,
    CalculationResponse,
    BatchCalculationRequest,
    BatchCalculationResponse,
    ManualFitUpdate,
    ManualFitResponse,
    ComponentFitInfo,
    PiFactorOptionsResponse,
    PiFactorOption,
    ParameterTraceResponse,
    ValidationResponse,
    ErrorResponse
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/mil-hdbk-217f", tags=["MIL-HDBK-217F"])


# ============= Component Definitions Endpoints =============

@router.get(
    "/component-definitions",
    response_model=ComponentDefinitionListResponse,
    summary="Get component subtype definitions",
    description="Retrieve all available component subtypes for a given component type"
)
async def get_component_definitions(
    component_type: str = Query(..., description="Component type (resistor, capacitor, transistor, inductor)"),
    db: Session = Depends(get_db)
) -> ComponentDefinitionListResponse:
    """
    Get all subtype definitions for a component type.
    
    Returns list of available subtypes with their formula keys, quality options,
    and required parameters.
    """
    definitions = db.query(MIL217FComponentDefinition).filter(
        MIL217FComponentDefinition.component_type == component_type
    ).order_by(MIL217FComponentDefinition.display_order).all()
    
    if not definitions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No definitions found for component type: {component_type}"
        )
    
    return ComponentDefinitionListResponse(
        component_type=component_type,
        subtypes=[ComponentDefinitionResponse.model_validate(d) for d in definitions],
        total_count=len(definitions)
    )


@router.get(
    "/component-definitions/{definition_id}",
    response_model=ComponentDefinitionResponse,
    summary="Get specific component definition",
    description="Retrieve details for a specific component subtype definition"
)
async def get_component_definition(
    definition_id: UUID,
    db: Session = Depends(get_db)
) -> ComponentDefinitionResponse:
    """Get a specific component definition by ID."""
    definition = db.query(MIL217FComponentDefinition).filter(
        MIL217FComponentDefinition.id == definition_id
    ).first()
    
    if not definition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component definition {definition_id} not found"
        )
    
    return ComponentDefinitionResponse.model_validate(definition)


# ============= Project Configuration Endpoints =============

@router.get(
    "/projects/{project_id}/config",
    response_model=ProjectConfigResponse,
    summary="Get project MIL-217F configuration",
    description="Retrieve MIL-217F settings for a project (ambient temp, environment)"
)
async def get_project_config(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> ProjectConfigResponse:
    """Get MIL-217F configuration for a project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found"
        )
    
    return ProjectConfigResponse(
        project_id=project.id,
        mil217f_enabled=project.mil217f_enabled,
        mil217f_ambient_temp=project.mil217f_ambient_temp,
        mil217f_environment=project.mil217f_environment
    )


@router.patch(
    "/projects/{project_id}/config",
    response_model=ProjectConfigResponse,
    summary="Update project MIL-217F configuration",
    description="Update ambient temperature and environment settings for a project"
)
async def update_project_config(
    project_id: UUID,
    config: ProjectConfigUpdate,
    db: Session = Depends(get_db)
) -> ProjectConfigResponse:
    """Update MIL-217F configuration for a project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found"
        )
    
    # Update fields if provided
    if config.mil217f_enabled is not None:
        project.mil217f_enabled = config.mil217f_enabled
    if config.mil217f_ambient_temp is not None:
        project.mil217f_ambient_temp = config.mil217f_ambient_temp
    if config.mil217f_environment is not None:
        project.mil217f_environment = config.mil217f_environment
    
    db.commit()
    db.refresh(project)
    
    logger.info(f"Updated MIL-217F config for project {project_id}")
    
    return ProjectConfigResponse(
        project_id=project.id,
        mil217f_enabled=project.mil217f_enabled,
        mil217f_ambient_temp=project.mil217f_ambient_temp,
        mil217f_environment=project.mil217f_environment
    )


# ============= Family Configuration Endpoints =============

@router.get(
    "/families/{family_id}/config",
    response_model=FamilyConfigResponse,
    summary="Get family MIL-217F configuration",
    description="Retrieve MIL-217F settings for a component family"
)
async def get_family_config(
    family_id: UUID,
    db: Session = Depends(get_db)
) -> FamilyConfigResponse:
    """Get MIL-217F configuration for a component family."""
    family = db.query(ComponentFamily).filter(
        ComponentFamily.id == family_id
    ).first()
    
    if not family:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component family {family_id} not found"
        )
    
    # Count components in family
    component_count = db.query(Component).filter(
        Component.family_id == family_id
    ).count()
    
    return FamilyConfigResponse(
        family_id=family.id,
        pattern=family.pattern,
        component_type=family.component_type,
        mil217f_subtype_id=family.mil217f_subtype_id,
        mil217f_quality=family.mil217f_quality,
        mil217f_rated_power=family.mil217f_rated_power,
        mil217f_rated_voltage=family.mil217f_rated_voltage,
        component_count=component_count
    )


@router.patch(
    "/families/{family_id}/config",
    response_model=FamilyConfigResponse,
    summary="Update family MIL-217F configuration",
    description="Update subtype, quality, and rated values for a component family"
)
async def update_family_config(
    family_id: UUID,
    config: FamilyConfigUpdate,
    db: Session = Depends(get_db)
) -> FamilyConfigResponse:
    """Update MIL-217F configuration for a component family."""
    family = db.query(ComponentFamily).filter(
        ComponentFamily.id == family_id
    ).first()
    
    if not family:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component family {family_id} not found"
        )
    
    # Update fields if provided
    if config.mil217f_subtype_id is not None:
        # Validate subtype exists
        subtype = db.query(MIL217FComponentDefinition).filter(
            MIL217FComponentDefinition.id == config.mil217f_subtype_id
        ).first()
        if not subtype:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Subtype {config.mil217f_subtype_id} not found"
            )
        family.mil217f_subtype_id = config.mil217f_subtype_id
    
    if config.mil217f_quality is not None:
        family.mil217f_quality = config.mil217f_quality
    if config.mil217f_rated_power is not None:
        family.mil217f_rated_power = config.mil217f_rated_power
    if config.mil217f_rated_voltage is not None:
        family.mil217f_rated_voltage = config.mil217f_rated_voltage
    
    db.commit()
    db.refresh(family)
    
    logger.info(f"Updated MIL-217F config for family {family_id}")
    
    # Get component count
    component_count = db.query(Component).filter(
        Component.family_id == family_id
    ).count()
    
    return FamilyConfigResponse(
        family_id=family.id,
        pattern=family.pattern,
        component_type=family.component_type,
        mil217f_subtype_id=family.mil217f_subtype_id,
        mil217f_quality=family.mil217f_quality,
        mil217f_rated_power=family.mil217f_rated_power,
        mil217f_rated_voltage=family.mil217f_rated_voltage,
        component_count=component_count
    )


@router.post(
    "/families/{family_id}/calculate",
    response_model=BatchCalculationResponse,
    summary="Calculate FIT for all components in family",
    description="Batch calculate FIT rates for all components in a family"
)
async def calculate_family_batch(
    family_id: UUID,
    request: FamilyBatchCalculateRequest,
    db: Session = Depends(get_db)
) -> BatchCalculationResponse:
    """Calculate FIT for all components in a family."""
    family = db.query(ComponentFamily).filter(
        ComponentFamily.id == family_id
    ).first()
    
    if not family:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component family {family_id} not found"
        )
    
    # Get all components in family
    components = db.query(Component).filter(
        Component.family_id == family_id
    ).all()
    
    if not components:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No components found in family {family_id}"
        )
    
    component_ids = [c.id for c in components]
    
    # Use calculation engine for batch operation
    engine = MIL217FCalculationEngine(db)
    result = engine.batch_calculate_fit(
        component_ids,
        skip_manual_overrides=request.skip_manual_overrides
    )
    
    # Convert to response format
    return BatchCalculationResponse(
        total=result["total"],
        successful=result["successful"],
        failed=result["failed"],
        skipped=result["skipped"],
        results=[
            CalculationResponse(**r) for r in result["results"]
        ]
    )


# ============= Component Parameter Endpoints =============

@router.patch(
    "/components/{component_id}/parameters",
    response_model=dict,
    summary="Update component parameters",
    description="Update operating power, voltage, or temperature for a component"
)
async def update_component_parameters(
    component_id: UUID,
    params: ComponentParameterUpdate,
    db: Session = Depends(get_db)
) -> dict:
    """Update MIL-217F parameters for a component."""
    component = db.query(Component).filter(
        Component.id == component_id
    ).first()
    
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component {component_id} not found"
        )
    
    # Determine scope (component or family)
    scope = params.apply_to
    
    if scope == "component":
        # Update component directly
        if params.operating_power is not None:
            component.mil217f_operating_power = params.operating_power
        if params.operating_voltage is not None:
            component.mil217f_operating_voltage = params.operating_voltage
        if params.junction_temp is not None:
            component.mil217f_junction_temp = params.junction_temp
        if params.hotspot_temp is not None:
            component.mil217f_hotspot_temp = params.hotspot_temp
        
        db.commit()
        
        return {
            "success": True,
            "message": f"Parameters updated for component {component.name}",
            "applied_to": "component"
        }
    
    elif scope == "family":
        # Update all components in family
        if not component.family_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Component is not part of a family"
            )
        
        # Get all components in family
        family_components = db.query(Component).filter(
            Component.family_id == component.family_id
        ).all()
        
        updated_count = 0
        for comp in family_components:
            if params.operating_power is not None:
                comp.mil217f_operating_power = params.operating_power
            if params.operating_voltage is not None:
                comp.mil217f_operating_voltage = params.operating_voltage
            if params.junction_temp is not None:
                comp.mil217f_junction_temp = params.junction_temp
            if params.hotspot_temp is not None:
                comp.mil217f_hotspot_temp = params.hotspot_temp
            updated_count += 1
        
        db.commit()
        
        return {
            "success": True,
            "message": f"Parameters updated for {updated_count} components in family",
            "applied_to": "family",
            "updated_count": updated_count
        }


@router.patch(
    "/components/{component_id}/subtype",
    response_model=dict,
    summary="Update component subtype",
    description="Change the component subtype (and optionally apply to entire family)"
)
async def update_component_subtype(
    component_id: UUID,
    update: ComponentSubtypeUpdate,
    db: Session = Depends(get_db)
) -> dict:
    """Update component subtype."""
    component = db.query(Component).filter(
        Component.id == component_id
    ).first()
    
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component {component_id} not found"
        )
    
    # Validate subtype exists
    subtype = db.query(MIL217FComponentDefinition).filter(
        MIL217FComponentDefinition.id == update.subtype_id
    ).first()
    
    if not subtype:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Subtype {update.subtype_id} not found"
        )
    
    if update.apply_to == "component":
        # Update component override
        component.mil217f_subtype_override_id = update.subtype_id
        db.commit()
        
        return {
            "success": True,
            "message": f"Subtype updated for component {component.name}",
            "applied_to": "component"
        }
    
    elif update.apply_to == "family":
        # Update family configuration
        if not component.family_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Component is not part of a family"
            )
        
        family = db.query(ComponentFamily).filter(
            ComponentFamily.id == component.family_id
        ).first()
        
        family.mil217f_subtype_id = update.subtype_id
        db.commit()
        
        # Count affected components
        affected_count = db.query(Component).filter(
            Component.family_id == component.family_id,
            Component.mil217f_subtype_override_id.is_(None)  # Only those without overrides
        ).count()
        
        return {
            "success": True,
            "message": f"Subtype updated for family, affecting {affected_count} components",
            "applied_to": "family",
            "affected_count": affected_count
        }


# ============= Calculation Endpoints =============

@router.post(
    "/components/{component_id}/calculate",
    response_model=CalculationResponse,
    summary="Calculate FIT for component",
    description="Calculate FIT rate for a single component using MIL-HDBK-217F"
)
async def calculate_component_fit(
    component_id: UUID,
    request: CalculationRequest,
    db: Session = Depends(get_db)
) -> CalculationResponse:
    """Calculate FIT for a single component."""
    component = db.query(Component).filter(
        Component.id == component_id
    ).first()
    
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component {component_id} not found"
        )
    
    # Use calculation engine
    engine = MIL217FCalculationEngine(db)
    result = engine.calculate_fit(
        component_id,
        force_recalc=request.force_recalc
    )
    
    return CalculationResponse(
        component_id=component_id,
        component_name=component.name,
        **result
    )


@router.post(
    "/batch/calculate",
    response_model=BatchCalculationResponse,
    summary="Batch calculate FIT",
    description="Calculate FIT rates for multiple components at once"
)
async def batch_calculate_fit(
    request: BatchCalculationRequest,
    db: Session = Depends(get_db)
) -> BatchCalculationResponse:
    """Batch calculate FIT for multiple components."""
    # Use calculation engine
    engine = MIL217FCalculationEngine(db)
    result = engine.batch_calculate_fit(
        request.component_ids,
        skip_manual_overrides=request.skip_manual_overrides
    )
    
    return BatchCalculationResponse(
        total=result["total"],
        successful=result["successful"],
        failed=result["failed"],
        skipped=result["skipped"],
        results=[
            CalculationResponse(**r) for r in result["results"]
        ]
    )


# ============= Manual FIT Endpoints =============

@router.put(
    "/components/{component_id}/manual-fit",
    response_model=ManualFitResponse,
    summary="Set manual FIT override",
    description="Set a manual FIT value for a component (overrides calculated value)"
)
async def set_manual_fit(
    component_id: UUID,
    fit_data: ManualFitUpdate,
    db: Session = Depends(get_db)
) -> ManualFitResponse:
    """Set manual FIT override for a component."""
    component = db.query(Component).filter(
        Component.id == component_id
    ).first()
    
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component {component_id} not found"
        )
    
    # Use calculation engine
    engine = MIL217FCalculationEngine(db)
    result = engine.set_manual_fit(component_id, float(fit_data.manual_fit))
    
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.get("error", "Failed to set manual FIT")
        )
    
    return ManualFitResponse(
        success=True,
        message=result["message"],
        component_id=component_id,
        component_name=component.name,
        fit_value=fit_data.manual_fit
    )


@router.delete(
    "/components/{component_id}/manual-fit",
    response_model=ManualFitResponse,
    summary="Clear manual FIT override",
    description="Remove manual FIT override and use calculated value"
)
async def clear_manual_fit(
    component_id: UUID,
    db: Session = Depends(get_db)
) -> ManualFitResponse:
    """Clear manual FIT override for a component."""
    component = db.query(Component).filter(
        Component.id == component_id
    ).first()
    
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component {component_id} not found"
        )
    
    # Use calculation engine
    engine = MIL217FCalculationEngine(db)
    result = engine.clear_manual_fit(component_id)
    
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.get("error", "Failed to clear manual FIT")
        )
    
    return ManualFitResponse(
        success=True,
        message=result["message"],
        component_id=component_id,
        component_name=component.name
    )


@router.get(
    "/components/{component_id}/fit-info",
    response_model=ComponentFitInfo,
    summary="Get component FIT information",
    description="Get complete FIT information for a component including manual/calculated values"
)
async def get_component_fit_info(
    component_id: UUID,
    db: Session = Depends(get_db)
) -> ComponentFitInfo:
    """Get FIT information for a component."""
    component = db.query(Component).filter(
        Component.id == component_id
    ).first()
    
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component {component_id} not found"
        )
    
    # Get effective FIT (manual or calculated)
    engine = MIL217FCalculationEngine(db)
    effective_fit = engine.get_fit_value(component_id)
    
    # Get subtype name if configured
    subtype_name = None
    quality = None
    
    if component.mil217f_subtype_override_id:
        subtype = db.query(MIL217FComponentDefinition).filter(
            MIL217FComponentDefinition.id == component.mil217f_subtype_override_id
        ).first()
        if subtype:
            subtype_name = subtype.subtype_name
    elif component.family_id:
        family = db.query(ComponentFamily).filter(
            ComponentFamily.id == component.family_id
        ).first()
        if family and family.mil217f_subtype_id:
            subtype = db.query(MIL217FComponentDefinition).filter(
                MIL217FComponentDefinition.id == family.mil217f_subtype_id
            ).first()
            if subtype:
                subtype_name = subtype.subtype_name
            quality = family.mil217f_quality
    
    return ComponentFitInfo(
        component_id=component.id,
        component_name=component.name,
        component_type=str(component.type.value) if component.type else "unknown",
        mil217f_calculated_fit=component.mil217f_calculated_fit,
        mil217f_manual_fit=component.mil217f_manual_fit,
        effective_fit=effective_fit,
        mil217f_calculation_timestamp=component.mil217f_calculation_timestamp,
        is_manual_override=component.mil217f_manual_fit is not None,
        subtype_name=subtype_name,
        quality=quality,
        operating_power=component.mil217f_operating_power,
        rated_power=None  # Would come from family if needed
    )


# ============= Utility Endpoints =============

@router.get(
    "/lookup-tables/{formula_key}/{factor_name}",
    response_model=PiFactorOptionsResponse,
    summary="Get pi factor options",
    description="Get all available options for a pi factor (for dropdowns)"
)
async def get_pi_factor_options(
    formula_key: str,
    factor_name: str,
    db: Session = Depends(get_db)
) -> PiFactorOptionsResponse:
    """Get all options for a pi factor."""
    lookup_service = MIL217FLookupService(db)
    options_dict = lookup_service.get_all_factor_options(formula_key, factor_name)
    
    if not options_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No options found for {formula_key}.{factor_name}"
        )
    
    # Convert to response format
    options = [
        PiFactorOption(
            lookup_value=key,
            factor_value=value,
            notes=None  # Could fetch from database if needed
        )
        for key, value in options_dict.items()
    ]
    
    return PiFactorOptionsResponse(
        formula_key=formula_key,
        factor_name=factor_name,
        options=options
    )


@router.get(
    "/components/{component_id}/parameter-trace/{parameter_name}",
    response_model=ParameterTraceResponse,
    summary="Trace parameter resolution",
    description="Debug endpoint showing parameter value at each hierarchy tier"
)
async def trace_parameter(
    component_id: UUID,
    parameter_name: str,
    db: Session = Depends(get_db)
) -> ParameterTraceResponse:
    """Trace parameter resolution through hierarchy (debugging)."""
    component = db.query(Component).filter(
        Component.id == component_id
    ).first()
    
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component {component_id} not found"
        )
    
    resolver = MIL217FParameterResolver(db)
    trace = resolver.get_parameter_trace(component_id, parameter_name)
    
    if "error" in trace:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=trace["error"]
        )
    
    return ParameterTraceResponse(
        parameter_name=parameter_name,
        component_value=trace.get("component"),
        family_value=trace.get("family"),
        project_value=trace.get("project"),
        default_value=trace.get("default"),
        resolved_value=trace.get("resolved_value"),
        resolved_source=trace.get("resolved_source", "not_found")
    )