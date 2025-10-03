# backend/domain/services/validation_service.py

from typing import List, Dict, Optional, Set, Tuple
from uuid import UUID
import logging

from domain.models.component import ComponentType
from infrastructure.database.models import Component, Project

logger = logging.getLogger(__name__)


class ValidationResult:
    """Result of validating a single component"""
    def __init__(self, component_name: str):
        self.component_name = component_name
        self.is_valid = True
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.missing_fields: Set[str] = set()
    
    def add_error(self, error: str, field: Optional[str] = None):
        """Add a validation error"""
        self.errors.append(error)
        if field:
            self.missing_fields.add(field)
        self.is_valid = False
    
    def add_warning(self, warning: str):
        """Add a validation warning"""
        self.warnings.append(warning)
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "component_name": self.component_name,
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "missing_fields": list(self.missing_fields)
        }


class ProjectValidationResult:
    """Result of validating an entire project"""
    def __init__(self, project_id: UUID):
        self.project_id = project_id
        self.is_ready = False
        self.component_results: Dict[str, ValidationResult] = {}
        self.summary = {
            "total_components": 0,
            "valid_components": 0,
            "invalid_components": 0,
            "components_needing_attention": 0
        }
        self.project_errors: List[str] = []
        self.project_warnings: List[str] = []
    
    def add_component_result(self, result: ValidationResult):
        """Add a component validation result"""
        self.component_results[result.component_name] = result
        self.summary["total_components"] += 1
        if result.is_valid:
            self.summary["valid_components"] += 1
        else:
            self.summary["invalid_components"] += 1
            self.summary["components_needing_attention"] += 1
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "project_id": str(self.project_id),
            "is_ready": self.is_ready,
            "summary": self.summary,
            "project_errors": self.project_errors,
            "project_warnings": self.project_warnings,
            "component_results": {
                name: result.to_dict() 
                for name, result in self.component_results.items()
            }
        }


class ValidationService:
    """
    Service for validating components and projects for FMEDA processing readiness
    """
    
    def __init__(self):
        self.logger = logger
    
    def validate_component(self, component: Component) -> ValidationResult:
        """
        Validate a single component for FMEDA processing readiness
        
        Args:
            component: Component to validate
            
        Returns:
            ValidationResult with errors and warnings
        """
        result = ValidationResult(component.name)
        
        # 1. Check FIT rate (required for all)
        if not component.fit_rate or component.fit_rate <= 0:
            result.add_error(
                f"FIT rate is required and must be positive (current: {component.fit_rate})",
                "fit_rate"
            )
        elif component.fit_rate > 10000:
            result.add_warning(f"FIT rate seems unusually high: {component.fit_rate}")
        
        # 2. Check failure modes (required for all)
        if not component.failure_modes:
            result.add_error(
                "At least one failure mode with distribution is required",
                "failure_modes"
            )
        else:
            # Validate failure mode distributions sum to 100%
            total_distribution = sum(component.failure_modes.values())
            if abs(total_distribution - 100.0) > 0.01:
                result.add_error(
                    f"Failure mode distributions must sum to 100%, currently {total_distribution}%",
                    "failure_modes"
                )
            
            # Check for individual invalid distributions
            for mode, distribution in component.failure_modes.items():
                if distribution < 0:
                    result.add_error(
                        f"Failure mode '{mode}' has negative distribution: {distribution}%"
                    )
                elif distribution == 0:
                    result.add_warning(
                        f"Failure mode '{mode}' has 0% distribution - consider removing"
                    )
        
        # 3. Component-type specific validation
        if component.subcircuit:  # Check if it's a subcircuit
            # Subcircuits need description
            if not component.subcircuit_description or len(component.subcircuit_description.strip()) < 10:
                result.add_error(
                    "Subcircuits require a meaningful description (at least 10 characters)",
                    "subcircuit_description"
                )
        else:
            # Standard components need subtype
            if not component.subtype:
                result.add_error(
                    "Component subtype must be specified for IEC 62380 classification",
                    "subtype"
                )
        
        # 4. Check nodes
        if not component.nodes or len(component.nodes) < 2:
            result.add_warning(
                f"Component has fewer than 2 nodes: {len(component.nodes) if component.nodes else 0}"
            )
        
        # 5. Unknown type validation
        if component.type.lower() in ['unknown', 'undefined']:
            result.add_error(
                "Component type must be classified before processing",
                "type"
            )
        
        return result
    
    def validate_project(self, project: Project, components: List[Component]) -> ProjectValidationResult:
        """
        Validate an entire project for FMEDA processing readiness
        
        Args:
            project: Project to validate
            components: List of components in the project
            
        Returns:
            ProjectValidationResult with complete validation status
        """
        result = ProjectValidationResult(project.id)
        
        # 1. Validate project-level requirements
        if not components:
            result.project_errors.append("Project has no components")
            return result
        
        if len(components) > 500:
            result.project_warnings.append(
                f"Project has {len(components)} components, which may exceed processing limits"
            )
        
        # 2. Check for safety configuration
        # Note: Safety mechanisms and requirements are stored as relationships
        # You would need to query them separately if needed
        # For now, we'll skip this check since it requires DB access
        
        # 3. Validate each component
        for component in components:
            comp_result = self.validate_component(component)
            result.add_component_result(comp_result)
        
        # 4. Check for duplicate component names
        component_names = [c.name for c in components]
        duplicates = self._find_duplicates(component_names)
        if duplicates:
            result.project_errors.append(
                f"Duplicate component names found: {', '.join(duplicates)}"
            )
        
        # 5. Determine if project is ready
        result.is_ready = (
            result.summary["invalid_components"] == 0 and
            len(result.project_errors) == 0
        )
        
        if result.is_ready:
            self.logger.info(f"Project {project.id} is ready for FMEDA processing")
        else:
            self.logger.warning(
                f"Project {project.id} has {result.summary['invalid_components']} "
                f"invalid components and {len(result.project_errors)} project errors"
            )
        
        return result
    
    def validate_failure_distribution(self, failure_modes: Dict[str, float]) -> Tuple[bool, Optional[str]]:
        """
        Validate that failure mode distributions are valid
        
        Args:
            failure_modes: Dictionary of failure mode -> distribution percentage
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not failure_modes:
            return False, "No failure modes defined"
        
        total = sum(failure_modes.values())
        if abs(total - 100.0) > 0.01:
            return False, f"Distributions must sum to 100%, got {total}%"
        
        for mode, dist in failure_modes.items():
            if dist < 0:
                return False, f"Negative distribution for {mode}: {dist}%"
            if dist > 100:
                return False, f"Distribution exceeds 100% for {mode}: {dist}%"
        
        return True, None
    
    def get_validation_summary(self, components: List[Component]) -> Dict[str, int]:
        """
        Get a summary of validation issues across all components
        
        Args:
            components: List of components to summarize
            
        Returns:
            Dictionary with counts of different issues
        """
        summary = {
            "total": len(components),
            "valid": 0,
            "missing_fit_rate": 0,
            "missing_subtype": 0,
            "missing_failure_modes": 0,
            "invalid_distributions": 0,
            "missing_description": 0,
            "unknown_type": 0,
            "subcircuits": 0
        }
        
        for comp in components:
            result = self.validate_component(comp)
            
            if result.is_valid:
                summary["valid"] += 1
            
            if comp.is_subcircuit:
                summary["subcircuits"] += 1
            
            if "fit_rate" in result.missing_fields:
                summary["missing_fit_rate"] += 1
            
            if "subtype" in result.missing_fields:
                summary["missing_subtype"] += 1
            
            if "failure_modes" in result.missing_fields:
                summary["missing_failure_modes"] += 1
            elif comp.failure_modes:
                is_valid, _ = self.validate_failure_distribution(comp.failure_modes)
                if not is_valid:
                    summary["invalid_distributions"] += 1
            
            if "description" in result.missing_fields:
                summary["missing_description"] += 1
            
            if comp.type.lower() in ['unknown', 'undefined']:
                summary["unknown_type"] += 1
        
        return summary
    
    def _find_duplicates(self, items: List[str]) -> Set[str]:
        """Find duplicate items in a list"""
        seen = set()
        duplicates = set()
        for item in items:
            if item in seen:
                duplicates.add(item)
            seen.add(item)
        return duplicates
    
    def _find_isolated_nodes(
        self, 
        node_dependencies: Dict[str, Dict[str, int]], 
        component_names: List[str]
    ) -> List[str]:
        """
        Find nodes that only connect to a single component
        (potential issues in the circuit)
        """
        isolated = []
        for node, connections in node_dependencies.items():
            # Skip ground and power nodes
            if node in ['0', 'GND', 'VCC', 'VDD', 'VSS']:
                continue
            
            # Check if node only connects to one component
            if len(connections) == 1:
                isolated.append(node)
        
        return isolated


# Convenience function for use in API
def validate_project_ready(project: Project, components: List[Component]) -> Dict[str, any]:
    """
    Quick validation check for project readiness
    
    Returns:
        Dictionary with is_ready flag and summary
    """
    service = ValidationService()
    result = service.validate_project(project, components)
    return result.to_dict()