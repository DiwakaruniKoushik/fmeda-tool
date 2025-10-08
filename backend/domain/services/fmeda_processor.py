"""
Main FMEDA processing service.
Orchestrates AI analysis for all components and failure modes.
"""
import logging
import time
from typing import List, Dict, Tuple, Optional, Callable
from uuid import UUID
import asyncio

from sqlalchemy.orm import Session
from infrastructure.database.models import (
    Project, Component, SafetyRequirement, SafetyMechanism
)
from infrastructure.llm.client_factory import get_llm_client
from infrastructure.llm.base_client import ProcessingError
from .prompt_builder import FMEDAPromptBuilder
from api.schemas import FMEDARowCreate

logger = logging.getLogger(__name__)

# Coverage level to percentage mappings per ISO 26262
SINGLE_POINT_COVERAGE_PERCENTAGES = {
    "None": 0.0,
    "Low": 0.60,
    "Medium": 0.90,
    "High": 0.99
}

LATENT_COVERAGE_PERCENTAGES = {
    "None": 0.0,
    "Low": 0.60,
    "Medium": 0.80,  # Note: Different from single-point
    "High": 0.90     # Note: Different from single-point
}


class FMEDAProcessor:
    """
    Processes FMEDA analysis using AI reasoning.
    Coordinates component analysis, mechanism selection, and FIT calculations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize FMEDA processor.
        
        Args:
            db: Database session
        """
        self.db = db
        self.llm_client = get_llm_client()
        self.prompt_builder = FMEDAPromptBuilder()
        
        logger.info(f"Initialized FMEDA processor with LLM client: {type(self.llm_client).__name__}")
    
    async def process_project(
        self,
        project_id: UUID,
        progress_callback: Optional[Callable] = None
    ) -> Tuple[List[FMEDARowCreate], List[Dict]]:
        """
        Process entire project for FMEDA analysis.
        
        This is the main entry point that:
        1. Loads all project data
        2. Validates prerequisites
        3. Processes each component/failure mode/requirement combination
        4. Collects results and errors
        
        Args:
            project_id: UUID of project to process
            progress_callback: Optional async function to call with progress updates
            
        Returns:
            Tuple of (fmeda_rows, errors)
            - fmeda_rows: List of successfully analyzed FMEDA rows
            - errors: List of error dictionaries for failed analyses
            
        Raises:
            ValueError: If project data is invalid or missing
        """
        start_time = time.time()
        
        # Load project data
        logger.info(f"Loading project data for {project_id}")
        project = self.db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        components = self.db.query(Component).filter(
            Component.project_id == project_id
        ).all()
        
        requirements = self.db.query(SafetyRequirement).filter(
            SafetyRequirement.project_id == project_id
        ).all()
        
        mechanisms = self.db.query(SafetyMechanism).filter(
            SafetyMechanism.project_id == project_id
        ).all()
        
        # Validate prerequisites
        if not components:
            raise ValueError("Project has no components to analyze")

        if not (1 <= len(requirements) <= 3):
            raise ValueError(
                f"Project must have 1-3 safety requirements, found {len(requirements)}"
            )
        
        if not (1 <= len(mechanisms) <= 5):
            raise ValueError(
                f"Project must have 1-5 safety mechanisms, found {len(mechanisms)}"
            )
        
        # Calculate total work
        total_failure_modes = sum(
            len(c.failure_modes) for c in components if c.failure_modes
        )
        total_calls = total_failure_modes * len(requirements)
        
        logger.info(
            f"Processing {len(components)} components, "
            f"{total_failure_modes} failure modes, "
            f"{len(requirements)} requirements = {total_calls} AI calls"
        )
        
        # Initialize results
        results = []
        errors = []
        completed = 0
        
        # Process each combination
        for requirement in requirements:
            for component in components:
                if not component.failure_modes:
                    logger.warning(f"Component {component.name} has no failure modes, skipping")
                    continue
                
                for failure_mode, distribution in component.failure_modes.items():
                    call_start = time.time()
                    
                    try:
                        # Build circuit context
                        circuit_context = self.prompt_builder.build_circuit_context(
                            component, 
                            components, 
                            project.node_dependencies or {}
                        )
                        
                        # Build prompt
                        prompt = self.prompt_builder.build_fmeda_prompt(
                            component=component,
                            failure_mode=failure_mode,
                            failure_distribution=distribution,
                            safety_requirement=requirement,
                            safety_mechanisms=mechanisms,
                            circuit_context=circuit_context
                        )
                        
                        # Call LLM with retry logic
                        logger.debug(
                            f"Calling LLM for {component.name}/{failure_mode}/{requirement.name}"
                        )
                        ai_response = await self.llm_client.generate_json(prompt)
                        
                        # Validate response structure
                        self._validate_ai_response(ai_response, mechanisms)
                        
                        # Select best mechanisms using short-circuit logic
                        primary_mech_id, primary_coverage = self._select_best_mechanism(
                            ai_response["safety_mechanism_analysis"]
                        )
                        
                        latent_mech_id, latent_coverage = self._select_best_mechanism(
                            ai_response["latent_safety_mechanism_analysis"]
                        )
                        
                        # Calculate FIT values
                        residual_fit, latent_fit = self._calculate_fit_values(
                            component.fit_rate,
                            distribution,
                            primary_coverage,
                            latent_coverage
                        )
                        
                        # Create FMEDA row
                        fmeda_row = FMEDARowCreate(
                            component_id=component.id,
                            safety_requirement_id=requirement.id,
                            component_name=component.name,
                            component_type=component.type.value,
                            component_subtype=component.subtype,
                            failure_rate_fit=component.fit_rate,
                            failure_mode=failure_mode,
                            failure_mode_distribution=distribution,
                            failure_cause=ai_response["failure_cause"],
                            violates_safety_goal=ai_response.get("violates_safety_goal", True),
                            effect_of_failure=ai_response["effect_of_failure"],
                            safety_mechanism_id=primary_mech_id,
                            failure_mode_coverage=primary_coverage,
                            residual_fit=residual_fit,
                            latent_fault_possible=ai_response.get("latent_fault_possible", True),
                            latent_failure_cause=ai_response.get("latent_failure_cause"),
                            latent_safety_mechanism_id=latent_mech_id,
                            latent_coverage=latent_coverage,
                            latent_fit=latent_fit
                        )
                        
                        results.append(fmeda_row)
                        
                        call_elapsed = time.time() - call_start
                        logger.info(
                            f"✓ Processed {component.name}/{failure_mode}/{requirement.name} "
                            f"in {call_elapsed:.2f}s"
                        )
                        
                    except ProcessingError as e:
                        # LLM-specific error
                        error_info = {
                            "component": component.name,
                            "failure_mode": failure_mode,
                            "requirement": requirement.name,
                            "error": f"LLM processing failed: {str(e)}"
                        }
                        errors.append(error_info)
                        logger.error(f"✗ Processing failed: {error_info}")
                        
                    except Exception as e:
                        # Unexpected error
                        error_info = {
                            "component": component.name,
                            "failure_mode": failure_mode,
                            "requirement": requirement.name,
                            "error": f"Unexpected error: {str(e)}"
                        }
                        errors.append(error_info)
                        logger.error(
                            f"✗ Unexpected error: {error_info}",
                            exc_info=True
                        )
                    
                    # Update progress
                    completed += 1
                    elapsed_total = time.time() - start_time
                    
                    if progress_callback:
                        try:
                            avg_time_per_call = elapsed_total / completed
                            remaining_calls = total_calls - completed
                            estimated_remaining = avg_time_per_call * remaining_calls
                            
                            await progress_callback({
                                "completed": completed,
                                "total": total_calls,
                                "percent": (completed / total_calls) * 100,
                                "current_component": component.name,
                                "current_failure_mode": failure_mode,
                                "current_requirement": requirement.name,
                                "elapsed_seconds": elapsed_total,
                                "estimated_remaining_seconds": estimated_remaining
                            })
                        except Exception as e:
                            logger.error(f"Progress callback error: {e}")
        
        total_elapsed = time.time() - start_time
        logger.info(
            f"Processing complete: {len(results)} rows generated, "
            f"{len(errors)} errors, took {total_elapsed:.1f}s"
        )
        
        return results, errors
    
    def _validate_ai_response(
        self, 
        response: Dict, 
        mechanisms: List[SafetyMechanism]
    ) -> None:
        """
        Validate AI response has all required fields.
        
        Args:
            response: Parsed JSON from AI
            mechanisms: List of safety mechanisms for validation
            
        Raises:
            ValueError: If response is missing required fields or has invalid data
        """
        required_fields = [
            "failure_cause",
            "effect_of_failure",
            "safety_mechanism_analysis",
            "latent_safety_mechanism_analysis"
        ]
        
        for field in required_fields:
            if field not in response:
                raise ValueError(f"AI response missing required field: {field}")
        
        # Validate mechanism analysis arrays match the number of mechanisms
        expected_count = len(mechanisms)
        
        if len(response["safety_mechanism_analysis"]) != expected_count:
            raise ValueError(
                f"Expected {expected_count} mechanism analyses, "
                f"got {len(response['safety_mechanism_analysis'])}"
            )
        
        if len(response["latent_safety_mechanism_analysis"]) != expected_count:
            raise ValueError(
                f"Expected {expected_count} latent analyses, "
                f"got {len(response['latent_safety_mechanism_analysis'])}"
            )

        
        # Validate mechanism IDs exist
        mech_ids = {str(m.id) for m in mechanisms}
        for analysis in response["safety_mechanism_analysis"]:
            if analysis["mechanism_id"] not in mech_ids:
                raise ValueError(f"Unknown mechanism ID: {analysis['mechanism_id']}")
        
        # Validate coverage levels
        valid_coverages = {"None", "Low", "Medium", "High"}
        for analysis in response["safety_mechanism_analysis"] + response["latent_safety_mechanism_analysis"]:
            if analysis["coverage"] not in valid_coverages:
                raise ValueError(f"Invalid coverage level: {analysis['coverage']}")
    
    def _select_best_mechanism(
        self,
        mechanism_analysis: List[Dict]
    ) -> Tuple[Optional[UUID], str]:
        """
        Select best mechanism using short-circuit logic.
        Prioritizes: High > Medium > Low > None
        Returns first mechanism with highest coverage level found.
        
        Args:
            mechanism_analysis: List of {"mechanism_id": UUID, "coverage": str}
            
        Returns:
            Tuple of (mechanism_id, coverage)
            - mechanism_id is None if all coverage is "None"
        """
        # First pass: Look for High
        for mech in mechanism_analysis:
            if mech["coverage"] == "High":
                return UUID(mech["mechanism_id"]), "High"
        
        # Second pass: Look for Medium
        for mech in mechanism_analysis:
            if mech["coverage"] == "Medium":
                return UUID(mech["mechanism_id"]), "Medium"
        
        # Third pass: Look for Low
        for mech in mechanism_analysis:
            if mech["coverage"] == "Low":
                return UUID(mech["mechanism_id"]), "Low"
        
        # All None - no mechanism selected
        return None, "None"
    
    def _calculate_fit_values(
        self,
        fit_rate: float,
        distribution: float,
        primary_coverage: str,
        latent_coverage: str
    ) -> Tuple[float, float]:
        """
        Calculate residual (single-point) and latent (multi-point) FIT values.
        
        Formulas per ISO 26262:
        - Residual FIT = FIT × Distribution% × (1 - Primary Coverage%)
        - Latent FIT = FIT × Distribution% × Primary Coverage% × (1 - Latent Coverage%)
        
        Args:
            fit_rate: Base failure rate in FIT
            distribution: Failure mode distribution percentage (0-100)
            primary_coverage: Coverage level string (None/Low/Medium/High)
            latent_coverage: Latent coverage level string
            
        Returns:
            Tuple of (residual_fit, latent_fit)
        """
        # Get coverage percentages
        primary_pct = SINGLE_POINT_COVERAGE_PERCENTAGES[primary_coverage]
        latent_pct = LATENT_COVERAGE_PERCENTAGES[latent_coverage]
        
        # Calculate mode-specific FIT
        mode_fit = fit_rate * (distribution / 100.0)
        
        # Calculate residual FIT (undetected by primary mechanism)
        residual_fit = mode_fit * (1 - primary_pct)
        
        # Calculate latent FIT (detected by primary but not latent mechanism)
        latent_fit = mode_fit * primary_pct * (1 - latent_pct)
        
        return residual_fit, latent_fit