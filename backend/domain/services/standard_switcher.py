# backend/domain/services/standard_switcher.py

"""
Reliability Standard Switcher Service

Handles switching reliability standards for a project.
Preserves all calculation history in MongoDB while updating active standard.

Key Feature: Hot-swappable standards!
- User can switch from MIL-217F to IEC 62380
- All MIL-217F calculations preserved in mil217f_component_calculations
- All IEC calculations preserved in iec62380_component_calculations
- component.fit_rate shows active standard's result
"""

from typing import Dict, Any, List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from infrastructure.database.models import Project, Component
from domain.models.component import ComponentType
from config.settings import settings

logger = logging.getLogger(__name__)


def get_calculation_collection_name(reliability_standard: str) -> str:
    """
    Get MongoDB collection name for a reliability standard's calculations.
    
    Args:
        reliability_standard: Standard code (MIL_HDBK_217F, IEC_62380, etc.)
    
    Returns:
        MongoDB collection name
    """
    collection_map = {
        "MIL_HDBK_217F": "mil217f_component_calculations",
        "IEC_62380": "iec62380_component_calculations",
    }
    return collection_map.get(reliability_standard, "unknown_calculations")


async def switch_reliability_standard(
    project_id: UUID,
    new_standard: str,
    pg_session: Session,
    mongo_db: AsyncIOMotorDatabase
) -> Dict[str, Any]:
    """
    Switch project to a different reliability standard.
    
    Process:
    1. Update project.reliability_standard
    2. For each component:
       - Apply new default subtype (from Settings)
       - Check if MongoDB has calculations for new standard
       - If yes: Sync fit_rate from new standard's MongoDB
       - If no: Set fit_rate=null, needs_attention=true
    3. Return summary of changes
    
    Args:
        project_id: Project UUID
        new_standard: New standard code (MIL_HDBK_217F, IEC_62380, etc.)
        pg_session: PostgreSQL session
        mongo_db: MongoDB database
    
    Returns:
        Summary of changes
    
    Example:
        >>> result = await switch_reliability_standard(
        ...     project_id=uuid,
        ...     new_standard="IEC_62380",
        ...     pg_session=db,
        ...     mongo_db=mongo
        ... )
        {
            "old_standard": "MIL_HDBK_217F",
            "new_standard": "IEC_62380",
            "components_updated": 15,
            "summary": {
                "subtypes_changed": 10,
                "fit_rates_synced": 5,
                "fit_rates_cleared": 10,
                "needs_reconfiguration": 10
            }
        }
    """
    logger.info(f"Switching project {project_id} to standard: {new_standard}")
    
    # Get project
    project = pg_session.query(Project).filter(Project.id == project_id).first()
    
    if not project:
        raise ValueError(f"Project {project_id} not found")
    
    old_standard = project.reliability_standard
    
    # Validate new standard
    valid_standards = ["MIL_HDBK_217F", "IEC_62380"]
    if new_standard not in valid_standards:
        raise ValueError(f"Invalid standard: {new_standard}. Valid: {valid_standards}")
    
    # If same standard, nothing to do
    if old_standard == new_standard:
        logger.info(f"Project already using {new_standard}, no changes needed")
        return {
            "old_standard": old_standard,
            "new_standard": new_standard,
            "components_updated": 0,
            "summary": {"no_change": True}
        }
    
    # Update project standard
    project.reliability_standard = new_standard
    
    # Get all components
    components = pg_session.query(Component).filter(
        Component.project_id == project_id
    ).all()
    
    # Track changes
    summary = {
        "subtypes_changed": 0,
        "fit_rates_synced": 0,
        "fit_rates_cleared": 0,
        "needs_reconfiguration": 0
    }
    
    # Get MongoDB collection for new standard
    new_calc_collection = get_calculation_collection_name(new_standard)
    
    for component in components:
        # Skip subcircuits and unknown types
        if component.type in [ComponentType.SUBCIRCUIT, ComponentType.UNKNOWN]:
            continue
        
        # Step 1: Apply new default subtype
        old_subtype = component.subtype
        new_subtype = settings.get_default_subtype(
            new_standard,
            component.type.value
        )
        
        if old_subtype != new_subtype:
            component.subtype = new_subtype
            summary["subtypes_changed"] += 1
            logger.debug(f"{component.name}: subtype {old_subtype} → {new_subtype}")
        
        # Step 2: Check if new standard has calculations
        calc = await mongo_db[new_calc_collection].find_one({
            'component_id': str(component.id)
        })
        
        if calc and 'fit_results' in calc:
            # New standard has calculations - sync FIT
            active_fit = calc['fit_results'].get('active_fit')
            
            if active_fit:
                component.fit_rate = active_fit
                component.needs_attention = False
                component.validation_errors = []
                summary["fit_rates_synced"] += 1
                logger.info(f"{component.name}: Synced FIT from {new_standard}: {active_fit}")
            else:
                # Calculation exists but no FIT
                component.fit_rate = None
                component.needs_attention = True
                component.validation_errors = ["Component requires FIT rate"]
                summary["fit_rates_cleared"] += 1
                summary["needs_reconfiguration"] += 1
        else:
            # No calculations for new standard
            component.fit_rate = None
            component.needs_attention = True
            component.validation_errors = ["Component requires FIT rate"]
            summary["fit_rates_cleared"] += 1
            summary["needs_reconfiguration"] += 1
            logger.debug(f"{component.name}: No {new_standard} calculation found, needs configuration")
    
    # Commit all changes
    pg_session.commit()
    
    logger.info(f"✅ Switched from {old_standard} to {new_standard}")
    logger.info(f"   Subtypes changed: {summary['subtypes_changed']}")
    logger.info(f"   FIT rates synced: {summary['fit_rates_synced']}")
    logger.info(f"   Needs reconfiguration: {summary['needs_reconfiguration']}")
    
    return {
        "old_standard": old_standard or "None",
        "new_standard": new_standard,
        "components_updated": len(components),
        "summary": summary
    }


async def get_standard_comparison(
    project_id: UUID,
    component_id: UUID,
    mongo_db: AsyncIOMotorDatabase
) -> Dict[str, Any]:
    """
    Get FIT calculations from ALL standards for a component.
    
    Useful for comparing: "MIL-217F says 0.00036, IEC says 0.00042"
    
    Args:
        project_id: Project UUID
        component_id: Component UUID
        mongo_db: MongoDB database
    
    Returns:
        Dict with calculations from all standards
    
    Example:
        {
            "component_id": "uuid",
            "component_name": "R1",
            "calculations": {
                "MIL_HDBK_217F": {
                    "fit_rate": 0.00036,
                    "source": "calculated",
                    "configured": true
                },
                "IEC_62380": {
                    "fit_rate": 0.00042,
                    "source": "calculated", 
                    "configured": true
                }            }
        }
    """
    standards = ["MIL_HDBK_217F", "IEC_62380"]
    calculations = {}
    
    for standard in standards:
        collection = get_calculation_collection_name(standard)
        calc = await mongo_db[collection].find_one({
            'component_id': str(component_id)
        })
        
        if calc and 'fit_results' in calc:
            calc.pop('_id', None)  # Remove ObjectId
            calculations[standard] = {
                "fit_rate": calc['fit_results'].get('active_fit'),
                "source": calc['fit_results'].get('source', 'calculated'),
                "configured": True,
                "style_code": calc.get('style_code'),  # MIL-217F
                "subtype": calc.get('iec_subtype'),    # IEC (future)
            }
        else:
            calculations[standard] = {
                "fit_rate": None,
                "configured": False
            }
    
    return {
        "component_id": str(component_id),
        "calculations": calculations
    }