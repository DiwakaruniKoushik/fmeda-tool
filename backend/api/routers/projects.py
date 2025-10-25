# backend/api/routers/projects.py

from typing import List, Dict, Any, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Body, Path, status
from sqlalchemy.orm import Session
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy import text, func
from sqlalchemy.exc import IntegrityError
import json
import logging
from pydantic import BaseModel, Field

from domain.services.standard_switcher import switch_reliability_standard

from infrastructure.database.common.connection import get_db
from infrastructure.database.common.mongo_connection import get_mongo_db
from infrastructure.database.models import (
    Project, Component, SafetyMechanism, SafetyGoal
)
from infrastructure.database.mil217f.schemas import CollectionNames
from domain.services.netlist_parser import parse_netlist_content
from domain.models.component import ComponentFactory, ComponentType

# Import from reorganized schemas
from api.schemas.project import (
    ProjectCreate, 
    ProjectResponse, 
    ProjectUpdate,
    ProjectDetailResponse,
    SwitchReliabilityStandardRequest,
    SwitchReliabilityStandardResponse
)
from api.schemas.component import (
    ComponentBasicResponse,
    ComponentConfiguredResponse,
    ComponentDetailResponse,
    ComponentBulkCreate,
    ComponentBulkCreateResponse,
    ComponentUpdateRequest,
    ParsedComponentData,
    NetlistParseResponse,
    SubcircuitDefinition
)
from api.schemas.safety import (
    SafetyMechanismCreate,
    SafetyMechanismResponse,
    SafetyGoalCreate,
    SafetyGoalResponse
)
from api.schemas.fmeda import (
    ProjectAIConfigUpdate,
    ProjectAIConfigResponse
)

from config.settings import settings

logger = logging.getLogger(__name__)
router = APIRouter()

# ============= Project CRUD Endpoints =============

@router.get("/check-name", response_model=Dict[str, Any])
async def check_project_name_availability(
    name: str,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Check if a project name is available (case-insensitive).
    Used for real-time validation in frontend.
    
    Args:
        name: Project name to check
        
    Returns:
        Dict with 'available' (bool) and optional 'message' (str)
    """
    # Case-insensitive lookup
    existing = db.query(Project).filter(
        func.lower(Project.name) == func.lower(name)
    ).first()
    
    if existing:
        return {
            "available": False,
            "message": f"A project with the name '{name}' already exists"
        }
    
    return {
        "available": True,
        "message": None
    }


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db)
) -> ProjectResponse:
    """Create a new FMEDA project"""
    try:
        # Create project with AI config initialized from global defaults
        db_project = Project(
            name=project.name,
            description=project.description,
            reliability_standard=project.reliability_standard,
            status="created",
            ai_enabled_fields=settings.default_ai_enabled_fields.copy()
        )
        
        db.add(db_project)
        db.commit()
        db.refresh(db_project)
        
        logger.info(f"Created project {db_project.id}: {db_project.name}")
        
        return ProjectResponse.model_validate(db_project)
    
    # NEW: Handle duplicate name constraint violation
    except IntegrityError as e:
        db.rollback()
        logger.warning(f"Duplicate project name attempted: {project.name}")
        raise HTTPException(
            status_code=409,
            detail=f"A project with the name '{project.name}' already exists"
        )
    
    except Exception as e:
        logger.error(f"Error creating project: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    skip: int = 0,
    limit: int = 100,
    reliability_standard: Optional[str] = None,
    db: Session = Depends(get_db)
) -> List[ProjectResponse]:
    """List all FMEDA projects with optional filtering"""
    query = db.query(Project)
    
    if reliability_standard:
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
    
    for field, value in project_update.dict(exclude_unset=True).items():
        setattr(project, field, value)
    
    db.commit()
    db.refresh(project)
    
    return ProjectResponse.model_validate(project)

@router.patch("/{project_id}/reliability-standard", response_model=SwitchReliabilityStandardResponse)
async def switch_project_reliability_standard(
    project_id: UUID,
    request: SwitchReliabilityStandardRequest,
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
) -> SwitchReliabilityStandardResponse:
    """
    Switch project's reliability standard (hot-swap).
    
    This allows comparing different reliability standards for the same circuit:
    - Parse netlist once
    - Calculate with MIL-217F
    - Switch to IEC 62380 and compare
    - Switch back to MIL-217F (calculations preserved!)
    
    Process:
    1. Updates project.reliability_standard
    2. Re-applies subtype defaults for new standard
    3. Syncs FIT rates from new standard's MongoDB (if exist)
    4. Components without calculations for new standard marked needs_attention
    
    All previous calculations preserved in MongoDB!
    - MIL-217F calculations stay in mil217f_component_calculations
    - IEC calculations stay in iec62380_component_calculations
    
    Request Body:
        {
            "reliability_standard": "IEC_62380"
        }
    
    Response:
        {
            "project_id": "uuid",
            "old_standard": "MIL_HDBK_217F",
            "new_standard": "IEC_62380",
            "components_updated": 15,
            "summary": {
                "subtypes_changed": 10,
                "fit_rates_synced": 5,
                "fit_rates_cleared": 10,
                "needs_reconfiguration": 10
            },
            "warnings": [
                "10 components need reconfiguration with IEC 62380"
            ]
        }
    """
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    try:
        result = await switch_reliability_standard(
            project_id=project_id,
            new_standard=request.reliability_standard,
            pg_session=db,
            mongo_db=mongo_db
        )
        
        # Generate warnings
        warnings = []
        
        if result['summary'].get('needs_reconfiguration', 0) > 0:
            count = result['summary']['needs_reconfiguration']
            warnings.append(
                f"{count} component(s) need reconfiguration with {request.reliability_standard}"
            )
        
        if result['summary'].get('fit_rates_synced', 0) > 0:
            count = result['summary']['fit_rates_synced']
            warnings.append(
                f"{count} component(s) restored from previous {request.reliability_standard} calculations"
            )
        
        logger.info(f"Switched project {project_id} from {result['old_standard']} to {result['new_standard']}")
        
        return SwitchReliabilityStandardResponse(
            project_id=project_id,
            old_standard=result['old_standard'],
            new_standard=result['new_standard'],
            components_updated=result['components_updated'],
            summary=result['summary'],
            warnings=warnings
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error switching standard: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to switch standard: {str(e)}")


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
    """Parse a netlist file without saving to database"""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not file.filename.endswith('.net'):
        raise HTTPException(status_code=400, detail="Only .net files are allowed")
    
    if file.size > settings.max_upload_size:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size is {settings.max_upload_size} bytes"
        )
    
    try:
        content = await file.read()
        
        try:
            content_str = content.decode('utf-8')
        except UnicodeDecodeError:
            content_str = content.decode('cp1252')
        
        parsed_data = parse_netlist_content(content_str, file.filename)
        
        project.status = "netlist_parsed"
        db.commit()
        
        logger.info(f"Parsed netlist for project {project_id}: "
                    f"{parsed_data['statistics']['total_components']} components found")
        
        return NetlistParseResponse(**parsed_data)
        
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail=f"File encoding error in {file.filename}"
        )
    except Exception as e:
        logger.error(f"Error parsing netlist: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error parsing netlist: {str(e)}")


@router.post("/{project_id}/components/bulk-create", response_model=ComponentBulkCreateResponse)
async def bulk_create_components(
    project_id: UUID,
    components_data: ComponentBulkCreate,
    db: Session = Depends(get_db)
) -> ComponentBulkCreateResponse:
    """
    Create multiple components from parsed netlist data.
    
    Subtype Assignment:
    - ALWAYS uses Settings defaults (ignores any parsed subtype)
    - MIL-217F: resistor → "RC_RCR", others → "standard"
    - IEC 62380: resistor → "fixed_low_dissipation_film", etc.
    - Configure in config/settings.py: DEFAULT_SUBTYPES_MIL217F
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if hasattr(components_data, 'netlist_filename') and components_data.netlist_filename:
        project.netlist_filename = components_data.netlist_filename
    
    if components_data.replace_existing:
        db.query(Component).filter(Component.project_id == project_id).delete()
        logger.info(f"Deleted existing components for project {project_id}")
    
    try:
        created_components = []
        errors = []
        
        components_list = components_data.components
        if isinstance(components_list, dict):
            components_list = list(components_list.values())
        
        for comp_data in components_list:
            try:
                # ✅ Handle null reliability_standard (user hasn't selected yet)
                if not project.reliability_standard:
                    # No standard selected - use neutral default
                    subtype = "standard"
                    logger.debug(f"No reliability standard selected for project, using 'standard' for {comp_data.name}")
                else:
                    # Standard selected - apply Settings defaults
                    component_type_lower = comp_data.type.lower()
                    subtype = settings.get_default_subtype(
                        project.reliability_standard,
                        component_type_lower
                    )
                    logger.debug(f"Set default subtype '{subtype}' for {comp_data.name} "
                            f"(standard={project.reliability_standard}, type={component_type_lower})") 

                # Convert to enum
                try:
                    # ✨ FIXED: Convert by enum VALUE, not by enum KEY
                    # The parsed type is the enum value (e.g., "bipolar_junction_transistor")
                    # We need to find the enum member with that value
                    component_type = None
                    for member in ComponentType:
                        if member.value == comp_data.type.lower():
                            component_type = member
                            break
                    
                    if component_type is None:
                        logger.warning(f"Unknown component type '{comp_data.type}' for {comp_data.name}")
                        component_type = ComponentType.UNKNOWN
                        
                except Exception as e:
                    logger.warning(f"Error converting component type '{comp_data.type}' for {comp_data.name}: {e}")
                    component_type = ComponentType.UNKNOWN
                

                # Handle optional subcircuit description
                subcircuit_desc = getattr(comp_data, 'description', None) if comp_data.is_subcircuit else None
                
                # Create component
                db_component = Component(
                    project_id=project_id,
                    name=comp_data.name,
                    type=component_type,
                    subtype=subtype,  # ✅ From Settings!
                    subcircuit=comp_data.name if comp_data.is_subcircuit else None,
                    subcircuit_description=subcircuit_desc,
                    value=comp_data.value,
                    unit=comp_data.unit,
                    model=comp_data.model,
                    nodes=comp_data.nodes,
                    needs_attention=True,
                    validation_errors=[]
                )
                
                db.add(db_component)
                db.flush()
                
                # ✅ Validate and update needs_attention
                db_component.needs_attention = _validate_component_needs_attention(db_component)
                
                created_components.append(db_component)
            
            except Exception as e:
                error_msg = f"Failed to create component {comp_data.name}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        if components_data.node_component_dependency:
            project.node_dependencies = components_data.node_component_dependency
        
        project.status = "components_loaded"
        db.commit()
        
        for comp in created_components:
            db.refresh(comp)
        
        logger.info(f"Created {len(created_components)} components for project {project_id}")
        
        return ComponentBulkCreateResponse(
            created=[ComponentBasicResponse.model_validate(c) for c in created_components],
            created_count=len(created_components),
            errors=errors
        )
        
    except Exception as e:
        logger.error(f"Error creating components: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error creating components: {str(e)}")


# ============= Component Management Endpoints =============

@router.get("/{project_id}/components", response_model=List[ComponentConfiguredResponse])
async def get_project_components(
    project_id: UUID,
    needs_attention: Optional[bool] = None,
    component_type: Optional[str] = None,
    db: Session = Depends(get_db)
) -> List[ComponentConfiguredResponse]:
    """Get all components for a project with optional filtering"""
    query = db.query(Component).filter(Component.project_id == project_id)
    
    if needs_attention is not None:
        query = query.filter(Component.needs_attention == needs_attention)
    
    if component_type:
        # ✅ Convert string to ComponentType enum
        try:
            component_type_enum = ComponentType[component_type.upper()]
            query = query.filter(Component.type == component_type_enum)
        except KeyError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid component type: '{component_type}'. Valid types: {[t.value for t in ComponentType]}"
            )
    
    components = query.all()
    return [ComponentConfiguredResponse.model_validate(c) for c in components]


@router.put("/{project_id}/components/{component_id}", response_model=ComponentConfiguredResponse)
async def update_component(
    project_id: UUID,
    component_id: UUID,
    component_update: ComponentUpdateRequest,
    db: Session = Depends(get_db)
) -> ComponentConfiguredResponse:
    """Update a component's configuration"""
    component = db.query(Component).filter(
        Component.id == component_id,
        Component.project_id == project_id
    ).first()
    
    if not component:
        raise HTTPException(status_code=404, detail="Component not found")
    
    update_data = component_update.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(component, field, value)
    
    component.needs_attention = _validate_component_needs_attention(component)
    
    db.commit()
    db.refresh(component)
    
    logger.info(f"Updated component {component_id}")
    
    return ComponentConfiguredResponse.model_validate(component)


# ============= Safety Configuration Endpoints =============

@router.post("/{project_id}/safety-mechanisms", response_model=SafetyMechanismResponse)
async def create_safety_mechanism(
    project_id: UUID,
    mechanism: SafetyMechanismCreate,
    db: Session = Depends(get_db)
) -> SafetyMechanismResponse:
    """Add a safety mechanism to the project"""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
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
    
    if settings.get_current_tier() == "core":
        logger.warning(
            f"Safety mechanism created in Tier 1 for project {project_id}"
        )
    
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
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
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
    """Update descriptions for subcircuit components (does not create new components)"""
    updated = {}
    
    for definition in definitions:
        component = db.query(Component).filter(
            Component.project_id == project_id,
            Component.name == definition.component_name,
            Component.type == ComponentType.SUBCIRCUIT
        ).first()
        
        if component:
            component.subcircuit_description = definition.description
            if definition.type:
                component.subtype = definition.type
            
            component.needs_attention = _validate_component_needs_attention(component)
            
            updated[component.name] = definition.description
        else:
            logger.warning(f"Subcircuit {definition.component_name} not found in project {project_id}")
    
    db.commit()
    
    logger.info(f"Updated {len(updated)} subcircuit descriptions")
    
    return updated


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
    
    missing_fit = sum(1 for c in components if not c.fit_rate)
    missing_subtype = sum(1 for c in components if not c.subcircuit and not c.subtype)
    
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


@router.get("/{project_id}/ai-config", response_model=ProjectAIConfigResponse)
async def get_project_ai_config(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> ProjectAIConfigResponse:
    """Get AI field configuration for a project"""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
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
    """Update AI field configuration for a project"""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project.ai_enabled_fields = config_update.ai_enabled_fields
    db.commit()
    
    warnings = []
    current_tier = settings.get_current_tier()
    
    if current_tier == "core":
        tier2_fields = ["safety_mechanism_analysis"]
        for field in tier2_fields:
            if config_update.ai_enabled_fields.get(field, False):
                warnings.append(
                    f"Field '{field}' requires Tier 2 (Residual Analysis)"
                )
    
    if current_tier in ["core", "residual"]:
        tier3_fields = ["latent_failure_cause", "latent_safety_mechanism_analysis"]
        for field in tier3_fields:
            if config_update.ai_enabled_fields.get(field, False):
                warnings.append(
                    f"Field '{field}' requires Tier 3 (Latent Analysis)"
                )
    
    return ProjectAIConfigResponse(
        project_id=project.id,
        ai_enabled_fields=config_update.ai_enabled_fields,
        warnings=warnings
    )


@router.put("/{project_id}/safety-goals/{goal_id}", response_model=SafetyGoalResponse)
async def update_safety_goal(
    project_id: UUID,
    goal_id: UUID,
    goal_update: SafetyGoalCreate,
    db: Session = Depends(get_db)
) -> SafetyGoalResponse:
    """Update a safety goal"""
    goal = db.query(SafetyGoal).filter(
        SafetyGoal.id == goal_id,
        SafetyGoal.project_id == project_id
    ).first()
    
    if not goal:
        raise HTTPException(status_code=404, detail="Safety goal not found")
    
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


@router.put("/{project_id}/safety-mechanisms/{mechanism_id}", response_model=SafetyMechanismResponse)
async def update_safety_mechanism(
    project_id: UUID,
    mechanism_id: UUID,
    mechanism_update: SafetyMechanismCreate,
    db: Session = Depends(get_db)
) -> SafetyMechanismResponse:
    """Update a safety mechanism"""
    mechanism = db.query(SafetyMechanism).filter(
        SafetyMechanism.id == mechanism_id,
        SafetyMechanism.project_id == project_id
    ).first()
    
    if not mechanism:
        raise HTTPException(status_code=404, detail="Safety mechanism not found")
    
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

class SubcircuitDescriptionRequest(BaseModel):
    """Request to update subcircuit model description."""
    description: str = Field(..., description="Description for this subcircuit model")


@router.patch("/{project_id}/subcircuits/{model}/description")
async def update_subcircuit_description(
    project_id: UUID = Path(..., description="Project ID"),
    model: str = Path(..., description="Subcircuit model name"),
    request: SubcircuitDescriptionRequest = Body(...),
    db: Session = Depends(get_db)
):
    """
    Update description for all subcircuits with a specific model name.
    
    This applies the same description to all component instances that share
    the same subcircuit model. For example, all "OPAMP_MODEL" subcircuits
    will get the same description.
    
    Args:
        project_id: UUID of the project
        model: Subcircuit model name (e.g., "OPAMP_MODEL")
        request: Contains the description to apply
    
    Returns:
        Dict with success status and count of updated components
    
    Example:
        PATCH /projects/{id}/subcircuits/OPAMP_MODEL/description
        Body: {"description": "Operational Amplifier - TL081"}
    """
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Find all subcircuits with this model
    components = db.query(Component).filter(
        Component.project_id == project_id,
        Component.type == ComponentType.SUBCIRCUIT,
        Component.model == model
    ).all()
    
    if not components:
        raise HTTPException(
            status_code=404,
            detail=f"No subcircuits with model '{model}' found in project"
        )
    
    # Update all matching subcircuits
    update_count = 0
    for component in components:
        component.subcircuit_description = request.description
        update_count += 1
    
    db.commit()
    
    logger.info(f"Updated description for {update_count} subcircuits with model '{model}'")
    
    return {
        "success": True,
        "model": model,
        "description": request.description,
        "updated_count": update_count,
        "component_ids": [str(c.id) for c in components]
    }


class SubcircuitFitRateRequest(BaseModel):
    """Request to update subcircuit model FIT rate."""
    fit_rate: float = Field(..., gt=0, description="FIT rate for this subcircuit model")


@router.patch("/{project_id}/subcircuits/{model}/fit-rate")
async def update_subcircuit_fit_rate_by_model(
    project_id: UUID = Path(..., description="Project ID"),
    model: str = Path(..., description="Subcircuit model name"),
    request: SubcircuitFitRateRequest = Body(...),
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
):
    """
    Update FIT rate for all subcircuits with a specific model name.
    
    This applies the same FIT rate to all component instances that share
    the same subcircuit model. For example, all "OPAMP_MODEL" subcircuits
    will get the same FIT rate.
    
    This is similar to the description endpoint but for FIT rates.
    Like individual component updates, this only affects the specific model
    and leaves other subcircuit models untouched.
    
    Args:
        project_id: UUID of the project
        model: Subcircuit model name (e.g., "OPAMP_MODEL")
        request: Contains the FIT rate to apply
    
    Returns:
        Dict with success status and count of updated components
    
    Example:
        PATCH /projects/{id}/subcircuits/OPAMP_MODEL/fit-rate
        Body: {"fit_rate": 0.0005}
    """
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Find all subcircuits with this model
    components = db.query(Component).filter(
        Component.project_id == project_id,
        Component.type == ComponentType.SUBCIRCUIT,
        Component.model == model
    ).all()
    
    if not components:
        raise HTTPException(
            status_code=404,
            detail=f"No subcircuits with model '{model}' found in project"
        )
    
    # Import MIL217FService to update MongoDB and PostgreSQL
    from domain.services.mil217f.mil217f_service import MIL217FService
    service = MIL217FService(db, mongo_db)
    
    # Update all matching subcircuits
    update_count = 0
    failed_count = 0
    
    for component in components:
        try:
            # Use the service to update both MongoDB and PostgreSQL
            await service.set_manual_fit(
                component_id=component.id,
                manual_fit=request.fit_rate,
                source_description=None  # No metadata as per requirements
            )
            update_count += 1
            
        except Exception as e:
            logger.error(f"Failed to update FIT for component {component.name}: {e}")
            failed_count += 1
    
    # Commit all changes (service already commits, but ensure it's done)
    db.commit()
    
    logger.info(
        f"Updated FIT rate for {update_count} subcircuits with model '{model}' "
        f"({failed_count} failed)"
    )
    
    return {
        "success": update_count > 0,
        "model": model,
        "fit_rate": request.fit_rate,
        "updated_count": update_count,
        "failed_count": failed_count,
        "component_ids": [str(c.id) for c in components]
    }

@router.patch("/{project_id}/components/{component_id}/subcircuit-description")
async def update_component_subcircuit_description(
    project_id: UUID = Path(..., description="Project ID"),
    component_id: UUID = Path(..., description="Component ID"),
    request: SubcircuitDescriptionRequest = Body(...),
    db: Session = Depends(get_db)
):
    """
    Update description for a SINGLE subcircuit component.
    
    This updates only the specified component, regardless of its model.
    Other subcircuits with the same model are NOT affected.
    
    This is for individual component configuration, while the
    /subcircuits/{model}/description endpoint is for bulk updates.
    
    Args:
        project_id: UUID of the project
        component_id: UUID of the specific component to update
        request: Contains the description to apply
    
    Returns:
        Dict with success status
    
    Example:
        PATCH /projects/{id}/components/{component_id}/subcircuit-description
        Body: {"description": "Operational Amplifier - TL081"}
    """
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Find the specific component
    component = db.query(Component).filter(
        Component.id == component_id,
        Component.project_id == project_id
    ).first()
    
    if not component:
        raise HTTPException(
            status_code=404,
            detail=f"Component {component_id} not found in project"
        )
    
    # Verify it's a subcircuit
    if component.type != ComponentType.SUBCIRCUIT:
        raise HTTPException(
            status_code=400,
            detail=f"Component {component.name} is not a subcircuit"
        )
    
    # Update only this component
    component.subcircuit_description = request.description
    
    # Revalidate component
    component.needs_attention = _validate_component_needs_attention(component)
    
    db.commit()
    
    logger.info(
        f"Updated description for individual subcircuit {component.name} "
        f"(model: {component.model})"
    )
    
    return {
        "success": True,
        "component_id": str(component_id),
        "component_name": component.name,
        "model": component.model,
        "description": request.description
    }


# ============= Helper Functions =============

def _validate_component_needs_attention(component: Component) -> bool:
    """
    Validate component and return needs_attention status.
    
    Components need attention if:
    - Missing FIT rate
    - Subcircuits missing description
    """
    validation_errors = []
    
    # All components need FIT rate
    if not component.fit_rate or component.fit_rate <= 0:
        validation_errors.append("Component requires FIT rate")
    
    # Subcircuits need description
    if component.type == ComponentType.SUBCIRCUIT and not component.subcircuit_description:
        validation_errors.append("Subcircuit requires description")
    
    component.validation_errors = validation_errors
    
    return len(validation_errors) > 0