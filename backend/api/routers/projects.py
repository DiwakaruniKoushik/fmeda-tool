# backend/api/routers/projects.py

from typing import List, Dict, Any, Optional
from uuid import UUID
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, status
from sqlalchemy.orm import Session
from sqlalchemy import text
import json
import logging

from infrastructure.database.connection import get_db
from infrastructure.database.models import (
    Project, Component, SafetyMechanism, SafetyGoal,
    FailureModeLibrary, MissionProfile
)
from domain.services.netlist_parser import parse_netlist_content
from domain.models.component import ComponentFactory, ComponentType
from api.schemas import (
    ProjectCreate, ProjectResponse, ProjectUpdate,
    ComponentResponse, ComponentUpdate, ComponentBulkUpdate,
    SafetyMechanismCreate, SafetyMechanismResponse,
    SafetyGoalCreate, SafetyGoalResponse,
    NetlistParseResponse, ComponentBulkCreate,
    SubcircuitDefinition
)
from config.settings import settings

from api.schemas import ProjectAIConfigUpdate, ProjectAIConfigResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/projects", tags=["projects"])


# ============= Project CRUD Endpoints =============

@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db)
) -> ProjectResponse:
    """Create a new FMEDA project"""
    try:
        # Check if mission profile exists
        mission_profile = None
        if project.mission_profile_id:
            mission_profile = db.query(MissionProfile).filter(
                MissionProfile.id == project.mission_profile_id
            ).first()
            if not mission_profile:
                raise HTTPException(
                    status_code=404,
                    detail=f"Mission profile {project.mission_profile_id} not found"
                )
        
        # Create project with AI config initialized from global defaults
        db_project = Project(
            name=project.name,
            description=project.description,
            reliability_standard=project.reliability_standard or "IEC_62380",
            mission_profile_id=project.mission_profile_id,
            status="created",
            created_by=project.created_by or "system",
            ai_enabled_fields=settings.default_ai_enabled_fields  # NEW: Initialize from global defaults
        )
        
        db.add(db_project)
        db.commit()
        db.refresh(db_project)
        
        logger.info(f"Created project {db_project.id}: {db_project.name}")
        
        return ProjectResponse.model_validate(db_project)
        
    except Exception as e:
        logger.error(f"Error creating project: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    skip: int = 0,
    limit: int = 100,
    reliability_standard: Optional[str] = None,  # NEW: Add filter parameter
    db: Session = Depends(get_db)
) -> List[ProjectResponse]:
    """
    List all FMEDA projects with optional filtering.
    
    Args:
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        reliability_standard: Optional filter by reliability standard.
                            Can be a comma-separated list (e.g., "IEC_62380,MIL_HDBK_217F")
                            If None or empty, returns all projects.
        db: Database session
    
    Returns:
        List of projects matching the filter criteria
    """
    query = db.query(Project)
    
    # Apply reliability standard filter if provided
    if reliability_standard:
        # Support multiple standards separated by comma
        standards = [s.strip() for s in reliability_standard.split(",")]
        if standards:
            query = query.filter(Project.reliability_standard.in_(standards))
    
    projects = query.offset(skip).limit(limit).all()
    return [ProjectResponse.model_validate(p) for p in projects]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> ProjectResponse:
    """Get a specific FMEDA project"""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectResponse.model_validate(project)


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: UUID,
    project_update: ProjectUpdate,
    db: Session = Depends(get_db)
) -> ProjectResponse:
    """Update a project's basic information"""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Update fields
    for field, value in project_update.dict(exclude_unset=True).items():
        setattr(project, field, value)
    
    db.commit()
    db.refresh(project)
    
    return ProjectResponse.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """Delete a project and all its associated data"""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    db.delete(project)
    db.commit()
    
    logger.info(f"Deleted project {project_id}")


# ============= Netlist Parsing Endpoints =============

@router.post("/{project_id}/parse-netlist", response_model=NetlistParseResponse)
async def parse_netlist(
    project_id: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
) -> NetlistParseResponse:
    """
    Parse a netlist file without saving to database.
    Returns parsed component data and validation status.
    """
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Verify file extension
    if not file.filename.endswith('.net'):
        raise HTTPException(
            status_code=400,
            detail="Only .net files are allowed"
        )
    
    # Check file size
    if file.size > settings.max_upload_size:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size is {settings.max_upload_size} bytes"
        )
    
    try:
        # Read file content
        content = await file.read()
        
        # First, try to decode as UTF-8. If it fails, the except block will try cp1252.
        try:
            content_str = content.decode('utf-8')
        except UnicodeDecodeError:
            # If UTF-8 decoding fails, try again with Windows-1252 (cp1252).
            # If this also fails, it will raise a UnicodeDecodeError that is
            # caught by the outer exception handler below.
            content_str = content.decode('cp1252')
        
        # Parse the netlist
        parsed_data = parse_netlist_content(content_str, file.filename)
        
        # Update project status
        project.status = "netlist_parsed"
        db.commit()
        
        logger.info(f"Parsed netlist for project {project_id}: "
                    f"{parsed_data['statistics']['total_components']} components found")
        
        return NetlistParseResponse(**parsed_data)
        
    except UnicodeDecodeError:
        # This block is now only reached if both UTF-8 and cp1252 decoding fail.
        raise HTTPException(
            status_code=400,
            detail=f"File encoding error in {file.filename}. Cannot read it using UTF-8 and Windows-1252 (CP 1252) encodings."
        )
    except Exception as e:
        logger.error(f"Error parsing netlist: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error parsing netlist: {str(e)}"
        )


@router.post("/{project_id}/components/bulk-create", response_model=List[ComponentResponse])
async def bulk_create_components(
    project_id: UUID,
    components_data: ComponentBulkCreate,
    db: Session = Depends(get_db)
) -> List[ComponentResponse]:
    """
    Create multiple components from parsed netlist data.
    This is called after parse-netlist to save components to database.
    Sets default subtype to "standard" for components without a subtype.
    """
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Store netlist filename if provided
    if hasattr(components_data, 'netlist_filename') and components_data.netlist_filename:
        project.netlist_filename = components_data.netlist_filename
    
    # Check if replacing existing components
    if components_data.replace_existing:
        db.query(Component).filter(Component.project_id == project_id).delete()
        logger.info(f"Deleted existing components for project {project_id}")
    
    try:
        created_components = []
        
        # Convert components to list if it's a dict
        components_list = components_data.components
        if isinstance(components_list, dict):
            components_list = list(components_list.values())
        
        for comp_data in components_list:
            # Set default subtype to "standard" if not provided
            subtype = comp_data.subtype
            if not subtype:
                subtype = "standard"
                logger.debug(f"Set default subtype 'standard' for component {comp_data.name}")
            
            # Convert string type to ComponentType enum
            try:
                component_type = ComponentType[comp_data.type.upper()]
            except KeyError:
                logger.warning(f"Unknown component type '{comp_data.type}' for {comp_data.name}")
                # Handle unknown types gracefully
                component_type = ComponentType.RESISTOR  # fallback, adjust as needed
            
            # Create Component model instance
            db_component = Component(
                project_id=project_id,
                name=comp_data.name,
                type=component_type,
                subtype=subtype,  # Use the processed subtype with default
                subcircuit=comp_data.name if comp_data.is_subcircuit else None,
                subcircuit_description=comp_data.description if comp_data.is_subcircuit else None,
                value=comp_data.value,  # ✅ ADD THIS
                unit=comp_data.unit,  # ✅ ADD THIS
                model=comp_data.model,
                nodes=comp_data.nodes,
                needs_attention=comp_data.needs_attention,
                validation_errors=comp_data.needs_attention_reasons if comp_data.needs_attention else []
            )
            
            db.add(db_component)
            created_components.append(db_component)
        
        # Store node dependencies if provided
        if components_data.node_component_dependency:
            project.node_dependencies = components_data.node_component_dependency
        
        # Update project status
        project.status = "components_loaded"
        
        db.commit()
        
        # Refresh all components to get IDs
        for comp in created_components:
            db.refresh(comp)
        
        logger.info(f"Created {len(created_components)} components for project {project_id}")
        
        return [ComponentResponse.model_validate(c) for c in created_components]
        
    except Exception as e:
        logger.error(f"Error creating components: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error creating components: {str(e)}"
        )

# ============= Component Management Endpoints =============

@router.get("/{project_id}/components", response_model=List[ComponentResponse])
async def get_project_components(
    project_id: UUID,
    needs_attention: Optional[bool] = None,
    component_type: Optional[str] = None,
    db: Session = Depends(get_db)
) -> List[ComponentResponse]:
    """Get all components for a project with optional filtering"""
    query = db.query(Component).filter(Component.project_id == project_id)
    
    if needs_attention is not None:
        query = query.filter(Component.needs_attention == needs_attention)
    
    if component_type:
        query = query.filter(Component.type == component_type)
    
    components = query.all()
    return [ComponentResponse.model_validate(c) for c in components]

@router.put("/{project_id}/components/bulk-update", response_model=List[ComponentResponse])
async def bulk_update_components(
    project_id: UUID,
    updates: ComponentBulkUpdate,
    db: Session = Depends(get_db)
) -> List[ComponentResponse]:
    """Update multiple components at once"""
    updated_components = []
    
    for update in updates.updates:
        component = db.query(Component).filter(
            Component.id == update.id,
            Component.project_id == project_id
        ).first()
        
        if not component:
            logger.warning(f"Component {update.id} not found, skipping")
            continue
        
        # Update fields
        for field, value in update.dict(exclude_unset=True, exclude={'id'}).items():
            # Skip updating the type field - components shouldn't change type after creation
            if field == "type":
                logger.debug(f"Skipping type update for component {component.name}")
                continue
                
            if field == "failure_modes" and value:
                # Validate failure mode distributions
                total = sum(value.values())
                if abs(total - 100.0) > 0.01:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Component {component.name}: Failure mode distributions must sum to 100%, got {total}%"
                    )
                    
            # For description field on subcircuits, map to subcircuit_description
            if field == "description" and component.subcircuit:
                setattr(component, "subcircuit_description", value)
            else:
                setattr(component, field, value)
        
        # Re-validate and update validation_errors
        component.needs_attention = _validate_component_needs_attention(component)
        updated_components.append(component)
    
    db.commit()
    
    for comp in updated_components:
        db.refresh(comp)
    
    logger.info(f"Bulk updated {len(updated_components)} components")
    
    return [ComponentResponse.model_validate(c) for c in updated_components]

@router.put("/{project_id}/components/{component_id}", response_model=ComponentResponse)
async def update_component(
    project_id: UUID,
    component_id: UUID,
    component_update: ComponentUpdate,
    db: Session = Depends(get_db)
) -> ComponentResponse:
    """Update a component's configuration"""
    component = db.query(Component).filter(
        Component.id == component_id,
        Component.project_id == project_id
    ).first()
    
    if not component:
        raise HTTPException(status_code=404, detail="Component not found")
    
    # Update fields from request
    update_data = component_update.model_dump(exclude_unset=True)
    
    # NEW: If subtype is being set to None or empty string, use "standard" instead
    if 'subtype' in update_data and not update_data['subtype']:
        update_data['subtype'] = 'standard'
        logger.debug(f"Set default subtype 'standard' for component {component.name}")
    
    for field, value in update_data.items():
        setattr(component, field, value)
    
    # Validate component after update
    component.needs_attention = _validate_component_needs_attention(component)
    
    db.commit()
    db.refresh(component)
    
    logger.info(f"Updated component {component_id}")
    
    return ComponentResponse.model_validate(component)


# ============= Safety Configuration Endpoints =============

@router.post("/{project_id}/safety-mechanisms", response_model=SafetyMechanismResponse)
async def create_safety_mechanism(
    project_id: UUID,
    mechanism: SafetyMechanismCreate,
    db: Session = Depends(get_db)
) -> SafetyMechanismResponse:
    """Add a safety mechanism to the project"""
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check mechanism count limit (max 5 per project)
    existing_count = db.query(SafetyMechanism).filter(
        SafetyMechanism.project_id == project_id
    ).count()
    
    if existing_count >= 5:
        raise HTTPException(
            status_code=400,
            detail="Maximum 5 safety mechanisms allowed per project"
        )
    
    db_mechanism = SafetyMechanism(
        project_id=project_id,
        name=mechanism.name,
        description=mechanism.description,
    )
    
    db.add(db_mechanism)
    db.commit()
    db.refresh(db_mechanism)
    
    # NEW: Add warning if creating mechanism in Tier 1
    if settings.get_current_tier() == "core":
        logger.warning(
            f"Safety mechanism created in Tier 1 (Core Product) for project {project_id}. "
            f"Mechanisms are not used in analysis at this tier level."
        )
        # Note: We return the mechanism normally, frontend can display warning
        # based on tier status check
    
    return SafetyMechanismResponse.model_validate(db_mechanism)

@router.get("/{project_id}/safety-mechanisms", response_model=List[SafetyMechanismResponse])
async def get_safety_mechanisms(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> List[SafetyMechanismResponse]:
    """Get all safety mechanisms for a project"""
    mechanisms = db.query(SafetyMechanism).filter(
        SafetyMechanism.project_id == project_id
    ).all()
    return [SafetyMechanismResponse.model_validate(m) for m in mechanisms]


@router.post("/{project_id}/safety-goals", response_model=SafetyGoalResponse)
async def create_safety_goal(
    project_id: UUID,
    goal: SafetyGoalCreate,
    db: Session = Depends(get_db)
) -> SafetyGoalResponse:
    """Add a safety goal to the project"""
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check goal count limit (max 3 per project)
    existing_count = db.query(SafetyGoal).filter(
        SafetyGoal.project_id == project_id
    ).count()
    
    if existing_count >= 3:
        raise HTTPException(
            status_code=400,
            detail="Maximum 3 safety goals allowed per project"
        )
    
    db_goal = SafetyGoal(
        project_id=project_id,
        name=goal.name,
        description=goal.description
    )
    
    db.add(db_goal)
    db.commit()
    db.refresh(db_goal)
    
    return SafetyGoalResponse.model_validate(db_goal)


@router.get("/{project_id}/safety-goals", response_model=List[SafetyGoalResponse])
async def get_safety_goals(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> List[SafetyGoalResponse]:
    """Get all safety goals for a project"""
    goals = db.query(SafetyGoal).filter(
        SafetyGoal.project_id == project_id
    ).all()
    return [SafetyGoalResponse.model_validate(r) for r in goals]


@router.post("/{project_id}/subcircuits", response_model=Dict[str, str])
async def define_subcircuits(
    project_id: UUID,
    definitions: List[SubcircuitDefinition],
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """
    Define descriptions for subcircuit components.
    This updates the description field for subcircuit components.
    """
    updated = {}
    
    for definition in definitions:
        component = db.query(Component).filter(
            Component.project_id == project_id,
            Component.name == definition.component_name,
            Component.is_subcircuit == True
        ).first()
        
        if component:
            component.description = definition.description
            if definition.type:
                component.type = definition.type
            updated[component.name] = definition.description
        else:
            logger.warning(f"Subcircuit {definition.component_name} not found")
    
    db.commit()
    
    return updated


# ============= Validation Status Endpoint =============

@router.get("/{project_id}/validation-status")
async def get_validation_status(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """Get the validation status of all components in the project"""
    components = db.query(Component).filter(Component.project_id == project_id).all()
    
    total = len(components)
    needing_attention = sum(1 for c in components if c.needs_attention)
    ready = total - needing_attention
    
    # Group by issue type
    missing_fit = sum(1 for c in components if not c.fit_rate)
    missing_subtype = sum(1 for c in components if not c.subcircuit and not c.subtype)
    # Note: failure_modes would need to be queried from ComponentFailureMode table
    
    return {
        "total_components": total,
        "ready_for_analysis": ready,
        "needing_attention": needing_attention,
        "issues": {
            "missing_fit_rate": missing_fit,
            "missing_subtype": missing_subtype
        },
        "ready_to_process": ready == total
    }


# ============= Helper Functions =============

def _validate_component_needs_attention(component: Component) -> bool:
    """
    Check if a component needs attention and update validation errors
    
    Returns:
        True if component needs attention, False if ready
    """
    validation_errors = []
    
    # All components need FIT rate
    if not component.fit_rate or component.fit_rate <= 0:
        validation_errors.append("Component requires FIT rate")
    
    # All components need failure modes
    if not component.failure_modes:
        validation_errors.append("Component requires failure modes and distributions")
    elif isinstance(component.failure_modes, dict):
        # Validate failure modes sum to 100%
        total = sum(component.failure_modes.values())
        if abs(total - 100.0) > 0.01:
            validation_errors.append(f"Failure mode distributions must sum to 100% (currently {total}%)")
    
    # Subcircuits need description
    if component.subcircuit and not component.subcircuit_description:
        validation_errors.append("Subcircuit requires description")
    
    # Standard components need subtype
    if not component.subcircuit and not component.subtype and component.type != ComponentType.UNKNOWN:
        validation_errors.append("Component requires subtype selection")
    
    # MOSFETs and other transistors need delta_tj
    # if component.type in [ComponentType.MOSFET, ComponentType.BJT, ComponentType.JFET]:
    #     if not component.delta_tj:
    #         validation_errors.append("Transistor requires junction temperature rise (ΔTj)")
    
    # Update the component's validation_errors field
    component.validation_errors = validation_errors
    
    # Return whether component needs attention
    return len(validation_errors) > 0

@router.get("/{project_id}/ai-config", response_model=ProjectAIConfigResponse)
async def get_project_ai_config(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> ProjectAIConfigResponse:
    """
    Get AI field configuration for a project.
    
    Returns the project's ai_enabled_fields or global defaults if not set.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Use project-specific config or fall back to global defaults
    ai_config = project.ai_enabled_fields or settings.default_ai_enabled_fields
    
    return ProjectAIConfigResponse(
        project_id=project.id,
        ai_enabled_fields=ai_config,
        warnings=[]
    )


@router.put("/{project_id}/ai-config", response_model=ProjectAIConfigResponse)
async def update_project_ai_config(
    project_id: UUID,
    config_update: ProjectAIConfigUpdate,
    db: Session = Depends(get_db)
) -> ProjectAIConfigResponse:
    """
    Update AI field configuration for a project.
    
    Allows optimistic configuration - fields beyond current tier can be set
    but will only take effect when tier is enabled. Returns warnings for
    fields that are currently not supported by the active tier.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Update project config
    project.ai_enabled_fields = config_update.ai_enabled_fields
    db.commit()
    
    # Generate warnings for fields beyond current tier
    warnings = []
    current_tier = settings.get_current_tier()
    
    # Check for Tier 2 fields when in Tier 1
    if current_tier == "core":
        tier2_fields = ["safety_mechanism_analysis"]
        for field in tier2_fields:
            if config_update.ai_enabled_fields.get(field, False):
                warnings.append(
                    f"Field '{field}' requires Tier 2 (Residual Analysis). "
                    f"This setting will take effect when tier is upgraded."
                )
    
    # Check for Tier 3 fields when in Tier 1 or 2
    if current_tier in ["core", "residual"]:
        tier3_fields = ["latent_failure_cause", "latent_safety_mechanism_analysis"]
        for field in tier3_fields:
            if config_update.ai_enabled_fields.get(field, False):
                warnings.append(
                    f"Field '{field}' requires Tier 3 (Latent Analysis). "
                    f"This setting will take effect when tier is upgraded."
                )
    
    return ProjectAIConfigResponse(
        project_id=project.id,
        ai_enabled_fields=config_update.ai_enabled_fields,
        warnings=warnings
    )

# ============= Safety Goals CRUD =============

@router.put("/{project_id}/safety-goals/{goal_id}", response_model=SafetyGoalResponse)
async def update_safety_goal(
    project_id: UUID,
    goal_id: UUID,
    goal_update: SafetyGoalCreate,  # Reuse create schema
    db: Session = Depends(get_db)
) -> SafetyGoalResponse:
    """Update a safety goal"""
    goal = db.query(SafetyGoal).filter(
        SafetyGoal.id == goal_id,
        SafetyGoal.project_id == project_id
    ).first()
    
    if not goal:
        raise HTTPException(status_code=404, detail="Safety goal not found")
    
    # Update fields
    goal.name = goal_update.name
    goal.description = goal_update.description
    
    db.commit()
    db.refresh(goal)
    
    logger.info(f"Updated safety goal {goal_id} for project {project_id}")
    
    return SafetyGoalResponse.model_validate(goal)


@router.delete("/{project_id}/safety-goals/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_safety_goal(
    project_id: UUID,
    goal_id: UUID,
    db: Session = Depends(get_db)
):
    """Delete a safety goal"""
    goal = db.query(SafetyGoal).filter(
        SafetyGoal.id == goal_id,
        SafetyGoal.project_id == project_id
    ).first()
    
    if not goal:
        raise HTTPException(status_code=404, detail="Safety goal not found")
    
    db.delete(goal)
    db.commit()
    
    logger.info(f"Deleted safety goal {goal_id} from project {project_id}")


# ============= Safety Mechanisms CRUD =============

@router.put("/{project_id}/safety-mechanisms/{mechanism_id}", response_model=SafetyMechanismResponse)
async def update_safety_mechanism(
    project_id: UUID,
    mechanism_id: UUID,
    mechanism_update: SafetyMechanismCreate,  # Reuse create schema
    db: Session = Depends(get_db)
) -> SafetyMechanismResponse:
    """Update a safety mechanism"""
    mechanism = db.query(SafetyMechanism).filter(
        SafetyMechanism.id == mechanism_id,
        SafetyMechanism.project_id == project_id
    ).first()
    
    if not mechanism:
        raise HTTPException(status_code=404, detail="Safety mechanism not found")
    
    # Update fields
    mechanism.name = mechanism_update.name
    mechanism.description = mechanism_update.description
    
    db.commit()
    db.refresh(mechanism)
    
    logger.info(f"Updated safety mechanism {mechanism_id} for project {project_id}")
    
    return SafetyMechanismResponse.model_validate(mechanism)


@router.delete("/{project_id}/safety-mechanisms/{mechanism_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_safety_mechanism(
    project_id: UUID,
    mechanism_id: UUID,
    db: Session = Depends(get_db)
):
    """Delete a safety mechanism"""
    mechanism = db.query(SafetyMechanism).filter(
        SafetyMechanism.id == mechanism_id,
        SafetyMechanism.project_id == project_id
    ).first()
    
    if not mechanism:
        raise HTTPException(status_code=404, detail="Safety mechanism not found")
    
    db.delete(mechanism)
    db.commit()
    
    logger.info(f"Deleted safety mechanism {mechanism_id} from project {project_id}")