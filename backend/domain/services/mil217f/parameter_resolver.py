# backend/domain/services/mil217f/parameter_resolver.py

"""
MIL-HDBK-217F Parameter Resolver

Implements the three-tier parameter hierarchy:
    Component Level (highest priority) → Family Level → Project Level → System Default

This service resolves parameters needed for FIT calculations by checking each tier
in order until a value is found. It also provides methods for setting parameters
at any tier and tracking parameter sources for transparency.
"""

from typing import Dict, Optional, Any, Tuple
from sqlalchemy.orm import Session
from uuid import UUID
import logging

from infrastructure.database.models import Project, Component
from infrastructure.database.mil217f_models import (
    ComponentFamily, 
    MIL217FParameterDefault
)

logger = logging.getLogger(__name__)


class MIL217FParameterResolver:
    """
    Resolves parameters through three-tier hierarchy: component → family → project → default.
    
    This service handles all parameter resolution logic for MIL-HDBK-217F calculations,
    ensuring parameters cascade correctly through the hierarchy.
    """
    
    # System-wide defaults (lowest priority)
    SYSTEM_DEFAULTS = {
        "ambient_temp": 25.0,  # °C
        "environment": "GB",    # Ground, Benign
    }
    
    def __init__(self, db: Session):
        """
        Initialize parameter resolver with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def resolve_parameter(
        self, 
        component_id: UUID, 
        parameter_name: str
    ) -> Tuple[Optional[Any], str]:
        """
        Resolve a single parameter through the 3-tier hierarchy.
        
        Resolution order:
        1. Component-level override (mil217f_parameter_defaults where scope='component')
        2. Family-level configuration (mil217f_parameter_defaults where scope='family')
        3. Project-level setting (projects.mil217f_* columns or mil217f_parameter_defaults)
        4. System default (hardcoded)
        
        Args:
            component_id: Component UUID
            parameter_name: Name of parameter to resolve
        
        Returns:
            Tuple of (parameter_value, source) where source is:
            "component", "family", "project", "default", or "not_found"
            
        Example:
            >>> resolver.resolve_parameter(component_id, "ambient_temp")
            (30.0, "family")
        """
        # Get component with relationships
        component = self.db.query(Component).filter(
            Component.id == component_id
        ).first()
        
        if not component:
            logger.error(f"Component {component_id} not found")
            return None, "not_found"
        
        # TIER 1: Component-level override (highest priority)
        component_param = self._get_parameter_from_defaults(
            scope="component",
            scope_id=component_id,
            parameter_name=parameter_name
        )
        if component_param is not None:
            logger.debug(
                f"Parameter '{parameter_name}' resolved from component: {component_param}"
            )
            return component_param, "component"
        
        # Check component direct columns (for specific MIL-217F fields)
        component_direct = self._get_parameter_from_component_columns(
            component, 
            parameter_name
        )
        if component_direct is not None:
            return component_direct, "component"
        
        # TIER 2: Family-level configuration
        if component.family_id:
            family_param = self._get_parameter_from_defaults(
                scope="family",
                scope_id=component.family_id,
                parameter_name=parameter_name
            )
            if family_param is not None:
                logger.debug(
                    f"Parameter '{parameter_name}' resolved from family: {family_param}"
                )
                return family_param, "family"
            
            # Check family direct columns
            family = self.db.query(ComponentFamily).filter(
                ComponentFamily.id == component.family_id
            ).first()
            if family:
                family_direct = self._get_parameter_from_family_columns(
                    family, 
                    parameter_name
                )
                if family_direct is not None:
                    return family_direct, "family"
        
        # TIER 3: Project-level setting
        project_param = self._get_parameter_from_defaults(
            scope="project",
            scope_id=component.project_id,
            parameter_name=parameter_name
        )
        if project_param is not None:
            logger.debug(
                f"Parameter '{parameter_name}' resolved from project: {project_param}"
            )
            return project_param, "project"
        
        # Check project direct columns
        project = self.db.query(Project).filter(
            Project.id == component.project_id
        ).first()
        if project:
            project_direct = self._get_parameter_from_project_columns(
                project, 
                parameter_name
            )
            if project_direct is not None:
                return project_direct, "project"
        
        # TIER 4: System default (lowest priority)
        if parameter_name in self.SYSTEM_DEFAULTS:
            default_value = self.SYSTEM_DEFAULTS[parameter_name]
            logger.debug(
                f"Parameter '{parameter_name}' resolved from system default: {default_value}"
            )
            return default_value, "default"
        
        # Not found at any tier
        logger.warning(f"Parameter '{parameter_name}' not found in any tier")
        return None, "not_found"
    
    def resolve_all_parameters(
        self, 
        component_id: UUID, 
        required_parameters: list[str]
    ) -> Dict[str, Dict[str, Any]]:
        """
        Resolve all required parameters for a component.
        
        Args:
            component_id: Component UUID
            required_parameters: List of parameter names needed
        
        Returns:
            Dict mapping parameter_name to {value, source}
            
        Example:
            >>> resolver.resolve_all_parameters(
            ...     component_id,
            ...     ["ambient_temp", "environment", "quality"]
            ... )
            {
                "ambient_temp": {"value": 25.0, "source": "project"},
                "environment": {"value": "GB", "source": "project"},
                "quality": {"value": "S", "source": "family"}
            }
        """
        results = {}
        
        for param_name in required_parameters:
            value, source = self.resolve_parameter(component_id, param_name)
            results[param_name] = {
                "value": value,
                "source": source
            }
        
        logger.info(
            f"Resolved {len(results)} parameters for component {component_id}"
        )
        return results
    
    def set_parameter(
        self, 
        scope: str, 
        scope_id: UUID, 
        parameter_name: str, 
        parameter_value: Any
    ) -> None:
        """
        Set a parameter at a specific tier in the hierarchy.
        
        Args:
            scope: "project", "family", or "component"
            scope_id: UUID of the scope (project_id, family_id, or component_id)
            parameter_name: Name of parameter
            parameter_value: Value to set (will be converted to string for storage)
        
        Raises:
            ValueError: If scope is invalid
        """
        if scope not in ["project", "family", "component"]:
            raise ValueError(f"Invalid scope: {scope}")
        
        # Check if parameter already exists
        existing = self.db.query(MIL217FParameterDefault).filter(
            MIL217FParameterDefault.scope == scope,
            MIL217FParameterDefault.scope_id == scope_id,
            MIL217FParameterDefault.parameter_name == parameter_name
        ).first()
        
        if existing:
            # Update existing
            existing.parameter_value = str(parameter_value)
            logger.debug(
                f"Updated parameter '{parameter_name}' at {scope} level: {parameter_value}"
            )
        else:
            # Create new
            new_param = MIL217FParameterDefault(
                scope=scope,
                scope_id=scope_id,
                parameter_name=parameter_name,
                parameter_value=str(parameter_value)
            )
            self.db.add(new_param)
            logger.debug(
                f"Created parameter '{parameter_name}' at {scope} level: {parameter_value}"
            )
        
        self.db.commit()
    
    def delete_parameter(
        self, 
        scope: str, 
        scope_id: UUID, 
        parameter_name: str
    ) -> bool:
        """
        Delete a parameter from a specific tier.
        
        Args:
            scope: "project", "family", or "component"
            scope_id: UUID of the scope
            parameter_name: Name of parameter to delete
        
        Returns:
            True if deleted, False if not found
        """
        deleted = self.db.query(MIL217FParameterDefault).filter(
            MIL217FParameterDefault.scope == scope,
            MIL217FParameterDefault.scope_id == scope_id,
            MIL217FParameterDefault.parameter_name == parameter_name
        ).delete()
        
        self.db.commit()
        
        if deleted:
            logger.info(
                f"Deleted parameter '{parameter_name}' from {scope} level"
            )
        return deleted > 0
    
    def get_parameter_trace(
        self, 
        component_id: UUID, 
        parameter_name: str
    ) -> Dict[str, Optional[Any]]:
        """
        Get parameter values at ALL tiers for debugging/transparency.
        
        Shows what value exists at each tier, useful for understanding
        why a particular value was resolved.
        
        Args:
            component_id: Component UUID
            parameter_name: Name of parameter
        
        Returns:
            Dict showing value at each tier
            
        Example:
            >>> resolver.get_parameter_trace(component_id, "quality")
            {
                "component": "R",
                "family": "S",
                "project": None,
                "default": None,
                "resolved_value": "R",
                "resolved_source": "component"
            }
        """
        component = self.db.query(Component).filter(
            Component.id == component_id
        ).first()
        
        if not component:
            return {"error": "Component not found"}
        
        trace = {
            "component": None,
            "family": None,
            "project": None,
            "default": None
        }
        
        # Component tier
        trace["component"] = self._get_parameter_from_defaults(
            "component", component_id, parameter_name
        )
        
        # Family tier
        if component.family_id:
            trace["family"] = self._get_parameter_from_defaults(
                "family", component.family_id, parameter_name
            )
        
        # Project tier
        trace["project"] = self._get_parameter_from_defaults(
            "project", component.project_id, parameter_name
        )
        
        # Default tier
        if parameter_name in self.SYSTEM_DEFAULTS:
            trace["default"] = self.SYSTEM_DEFAULTS[parameter_name]
        
        # Add resolved value
        resolved_value, resolved_source = self.resolve_parameter(
            component_id, parameter_name
        )
        trace["resolved_value"] = resolved_value
        trace["resolved_source"] = resolved_source
        
        return trace
    
    # Private helper methods
    
    def _get_parameter_from_defaults(
        self, 
        scope: str, 
        scope_id: UUID, 
        parameter_name: str
    ) -> Optional[Any]:
        """Query mil217f_parameter_defaults table."""
        result = self.db.query(MIL217FParameterDefault).filter(
            MIL217FParameterDefault.scope == scope,
            MIL217FParameterDefault.scope_id == scope_id,
            MIL217FParameterDefault.parameter_name == parameter_name
        ).first()
        
        if result:
            # Try to convert to appropriate type
            return self._convert_parameter_value(result.parameter_value)
        return None
    
    def _get_parameter_from_component_columns(
        self, 
        component: Component, 
        parameter_name: str
    ) -> Optional[Any]:
        """Check component direct columns for MIL-217F specific fields."""
        column_mapping = {
            "operating_power": component.mil217f_operating_power,
            "operating_voltage": component.mil217f_operating_voltage,
            "junction_temp": component.mil217f_junction_temp,
            "hotspot_temp": component.mil217f_hotspot_temp,
        }
        return column_mapping.get(parameter_name)
    
    def _get_parameter_from_family_columns(
        self, 
        family: ComponentFamily, 
        parameter_name: str
    ) -> Optional[Any]:
        """Check family direct columns."""
        column_mapping = {
            "quality": family.mil217f_quality,
            "rated_power": family.mil217f_rated_power,
            "rated_voltage": family.mil217f_rated_voltage,
        }
        return column_mapping.get(parameter_name)
    
    def _get_parameter_from_project_columns(
        self, 
        project: Project, 
        parameter_name: str
    ) -> Optional[Any]:
        """Check project direct columns."""
        column_mapping = {
            "ambient_temp": project.mil217f_ambient_temp,
            "environment": project.mil217f_environment,
        }
        return column_mapping.get(parameter_name)
    
    def _convert_parameter_value(self, value_str: str) -> Any:
        """
        Convert string parameter value to appropriate type.
        
        Tries: float → int → original string
        """
        try:
            # Try float first (handles decimals and integers)
            float_val = float(value_str)
            # If it's an integer, return as int
            if float_val.is_integer():
                return int(float_val)
            return float_val
        except ValueError:
            # Return as string
            return value_str