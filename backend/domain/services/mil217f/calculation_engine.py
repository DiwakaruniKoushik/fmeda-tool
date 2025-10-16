# backend/domain/services/mil217f/calculation_engine.py

"""
MIL-HDBK-217F Calculation Engine

Main orchestrator for FIT rate calculations. Coordinates all other services:
- Parameter resolution (3-tier hierarchy)
- Formula evaluation (math engine)
- Lookup table queries (pi factors)

This is the primary entry point for calculating component FIT rates according
to MIL-HDBK-217F standard.
"""

from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from decimal import Decimal
import logging

from infrastructure.database.models import Component, Project
from infrastructure.database.mil217f_models import (
    MIL217FComponentDefinition,
    ComponentFamily
)
from domain.services.mil217f.lookup_service import MIL217FLookupService
from domain.services.mil217f.parameter_resolver import MIL217FParameterResolver
from domain.services.mil217f.formula_evaluator import MIL217FFormulaEvaluator

logger = logging.getLogger(__name__)


class MIL217FCalculationEngine:
    """
    Main calculation engine for MIL-HDBK-217F FIT rate calculations.
    
    Orchestrates the complete calculation pipeline:
    1. Resolve component subtype
    2. Gather all required parameters
    3. Look up pi factors
    4. Calculate FIT rate
    5. Save result to database
    """
    
    def __init__(self, db: Session):
        """
        Initialize calculation engine with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        
        # Initialize all dependent services
        self.lookup_service = MIL217FLookupService(db)
        self.parameter_resolver = MIL217FParameterResolver(db)
        self.formula_evaluator = MIL217FFormulaEvaluator(db)
    
    def calculate_fit(
        self, 
        component_id: UUID, 
        force_recalc: bool = False
    ) -> Dict[str, Any]:
        """
        Calculate FIT rate for a component.
        
        This is the main entry point for FIT calculation. It orchestrates the
        complete pipeline from parameter gathering to final FIT calculation.
        
        Args:
            component_id: Component UUID
            force_recalc: If True, recalculate even if manual FIT is set
        
        Returns:
            Dict containing:
            - success: bool
            - fit_value: Calculated FIT rate (if successful)
            - calculation_details: Breakdown of calculation
            - errors: List of error messages (if failed)
            - warnings: List of warnings
            
        Example:
            >>> engine.calculate_fit(component_id)
            {
                "success": True,
                "fit_value": 2.58e-5,
                "calculation_details": {...},
                "errors": [],
                "warnings": []
            }
        """
        logger.info(f"Starting FIT calculation for component {component_id}")
        
        errors = []
        warnings = []
        
        # Get component
        component = self.db.query(Component).filter(
            Component.id == component_id
        ).first()
        
        if not component:
            return {
                "success": False,
                "errors": [f"Component {component_id} not found"]
            }
        
        # Check if manual FIT is set (don't recalculate unless forced)
        if component.mil217f_manual_fit is not None and not force_recalc:
            logger.info(
                f"Component {component.name} has manual FIT set, skipping calculation"
            )
            return {
                "success": True,
                "fit_value": float(component.mil217f_manual_fit),
                "manual_override": True,
                "warnings": ["Manual FIT value in use - calculation skipped"]
            }
        
        try:
            # Step 1: Get component subtype definition
            subtype_def = self._get_component_subtype(component)
            if not subtype_def:
                return {
                    "success": False,
                    "errors": [
                        f"No MIL-217F subtype defined for component {component.name}"
                    ]
                }
            
            formula_key = subtype_def.formula_key
            required_params = subtype_def.required_parameters
            
            logger.debug(
                f"Using formula '{formula_key}' for component {component.name}"
            )
            
            # Step 2: Gather all parameters
            params_result = self.parameter_resolver.resolve_all_parameters(
                component_id, 
                required_params
            )
            
            # Check for missing parameters
            missing_params = [
                name for name, info in params_result.items()
                if info["value"] is None
            ]
            
            if missing_params:
                return {
                    "success": False,
                    "errors": [
                        f"Missing required parameters: {', '.join(missing_params)}"
                    ],
                    "missing_parameters": missing_params,
                    "formula_key": formula_key
                }
            
            # Extract just the values for calculation
            param_values = {
                name: info["value"]
                for name, info in params_result.items()
            }
            
            # Step 3: Calculate stress ratio if needed
            if "stress_S" in required_params:
                stress = self._calculate_stress_ratio(component, param_values)
                if stress is None:
                    errors.append("Could not calculate stress ratio")
                else:
                    param_values["stress_S"] = stress
                    param_values["S"] = stress  # Alias for formula
            
            # Step 4: Look up pi factors
            pi_factors = self._gather_pi_factors(
                formula_key, 
                param_values, 
                subtype_def
            )
            
            if "errors" in pi_factors:
                return {
                    "success": False,
                    "errors": pi_factors["errors"]
                }
            
            # Merge pi factors into parameters
            param_values.update(pi_factors)
            
            # Add ambient temperature as T (common variable name in formulas)
            if "ambient_temp" in param_values:
                param_values["T"] = param_values["ambient_temp"]
            
            # Step 5: Validate all parameters present
            validation = self.formula_evaluator.validate_parameters(
                formula_key, 
                param_values
            )
            
            if not validation["valid"]:
                return {
                    "success": False,
                    "errors": [
                        f"Missing parameters for calculation: {', '.join(validation['missing_parameters'])}"
                    ],
                    "validation": validation
                }
            
            # Step 6: Calculate FIT
            calc_result = self.formula_evaluator.calculate_lambda_p(
                formula_key, 
                param_values
            )
            
            fit_value = calc_result["lambda_p"]
            
            # Step 7: Save to database
            component.mil217f_calculated_fit = Decimal(str(fit_value))
            component.mil217f_calculation_timestamp = datetime.utcnow()
            self.db.commit()
            
            logger.info(
                f"✓ Calculated FIT for {component.name}: {fit_value:.6e}"
            )
            
            return {
                "success": True,
                "fit_value": fit_value,
                "calculation_details": {
                    "formula_key": formula_key,
                    "parameters_used": param_values,
                    "parameter_sources": params_result,
                    "breakdown": calc_result["breakdown"],
                    "lambda_b": calc_result["lambda_b"],
                    "timestamp": datetime.utcnow().isoformat()
                },
                "errors": errors,
                "warnings": warnings
            }
            
        except Exception as e:
            logger.error(f"Error calculating FIT: {e}", exc_info=True)
            return {
                "success": False,
                "errors": [f"Calculation error: {str(e)}"]
            }
    
    def batch_calculate_fit(
        self, 
        component_ids: List[UUID],
        skip_manual_overrides: bool = True
    ) -> Dict[str, Any]:
        """
        Calculate FIT for multiple components (batch operation).
        
        Args:
            component_ids: List of component UUIDs
            skip_manual_overrides: If True, skip components with manual FIT set
        
        Returns:
            Dict with:
            - total: Total components processed
            - successful: Number of successful calculations
            - failed: Number of failed calculations
            - skipped: Number skipped (manual overrides)
            - results: List of individual results
            - errors: List of errors
        """
        logger.info(f"Starting batch FIT calculation for {len(component_ids)} components")
        
        results = []
        successful = 0
        failed = 0
        skipped = 0
        
        for comp_id in component_ids:
            result = self.calculate_fit(
                comp_id, 
                force_recalc=not skip_manual_overrides
            )
            
            results.append({
                "component_id": str(comp_id),
                **result
            })
            
            if result.get("manual_override"):
                skipped += 1
            elif result.get("success"):
                successful += 1
            else:
                failed += 1
        
        logger.info(
            f"Batch calculation complete: {successful} successful, "
            f"{failed} failed, {skipped} skipped"
        )
        
        return {
            "total": len(component_ids),
            "successful": successful,
            "failed": failed,
            "skipped": skipped,
            "results": results
        }
    
    def set_manual_fit(
        self, 
        component_id: UUID, 
        manual_fit: float
    ) -> Dict[str, Any]:
        """
        Set a manual FIT override for a component.
        
        Args:
            component_id: Component UUID
            manual_fit: Manual FIT value to set
        
        Returns:
            Dict with success status and message
        """
        component = self.db.query(Component).filter(
            Component.id == component_id
        ).first()
        
        if not component:
            return {
                "success": False,
                "error": f"Component {component_id} not found"
            }
        
        component.mil217f_manual_fit = Decimal(str(manual_fit))
        self.db.commit()
        
        logger.info(
            f"Set manual FIT for {component.name}: {manual_fit}"
        )
        
        return {
            "success": True,
            "message": f"Manual FIT set to {manual_fit}",
            "component_name": component.name
        }
    
    def clear_manual_fit(self, component_id: UUID) -> Dict[str, Any]:
        """
        Clear manual FIT override and use calculated value.
        
        Args:
            component_id: Component UUID
        
        Returns:
            Dict with success status
        """
        component = self.db.query(Component).filter(
            Component.id == component_id
        ).first()
        
        if not component:
            return {
                "success": False,
                "error": f"Component {component_id} not found"
            }
        
        component.mil217f_manual_fit = None
        self.db.commit()
        
        logger.info(f"Cleared manual FIT for {component.name}")
        
        return {
            "success": True,
            "message": "Manual FIT override cleared",
            "component_name": component.name
        }
    
    def get_fit_value(self, component_id: UUID) -> Optional[float]:
        """
        Get the effective FIT value for a component.
        
        Returns manual FIT if set, otherwise calculated FIT.
        
        Args:
            component_id: Component UUID
        
        Returns:
            FIT value or None if not available
        """
        component = self.db.query(Component).filter(
            Component.id == component_id
        ).first()
        
        if not component:
            return None
        
        # Manual FIT takes precedence
        if component.mil217f_manual_fit is not None:
            return float(component.mil217f_manual_fit)
        
        # Otherwise use calculated
        if component.mil217f_calculated_fit is not None:
            return float(component.mil217f_calculated_fit)
        
        return None
    
    # Private helper methods
    
    def _get_component_subtype(
        self, 
        component: Component
    ) -> Optional[MIL217FComponentDefinition]:
        """
        Get the effective subtype definition for a component.
        
        Checks component-level override first, then family-level configuration.
        """
        # Component-level override
        if component.mil217f_subtype_override_id:
            return self.db.query(MIL217FComponentDefinition).filter(
                MIL217FComponentDefinition.id == component.mil217f_subtype_override_id
            ).first()
        
        # Family-level configuration
        if component.family_id:
            family = self.db.query(ComponentFamily).filter(
                ComponentFamily.id == component.family_id
            ).first()
            
            if family and family.mil217f_subtype_id:
                return self.db.query(MIL217FComponentDefinition).filter(
                    MIL217FComponentDefinition.id == family.mil217f_subtype_id
                ).first()
        
        return None
    
    def _calculate_stress_ratio(
        self, 
        component: Component, 
        param_values: Dict[str, Any]
    ) -> Optional[float]:
        """
        Calculate stress ratio (S = operating / rated).
        
        For resistors: S = operating_power / rated_power
        For capacitors: S = operating_voltage / rated_voltage
        """
        # Power stress (resistors, transistors)
        if "operating_power" in param_values and "rated_power" in param_values:
            operating = param_values["operating_power"]
            rated = param_values["rated_power"]
            
            if rated and rated > 0:
                stress = operating / rated
                logger.debug(
                    f"Calculated power stress: {operating}W / {rated}W = {stress}"
                )
                return stress
        
        # Voltage stress (capacitors)
        if "operating_voltage" in param_values and "rated_voltage" in param_values:
            operating = param_values["operating_voltage"]
            rated = param_values["rated_voltage"]
            
            if rated and rated > 0:
                stress = operating / rated
                logger.debug(
                    f"Calculated voltage stress: {operating}V / {rated}V = {stress}"
                )
                return stress
        
        return None
    
    def _gather_pi_factors(
        self, 
        formula_key: str, 
        param_values: Dict[str, Any],
        subtype_def: MIL217FComponentDefinition
    ) -> Dict[str, Any]:
        """
        Look up all pi factors needed for calculation.
        
        Returns dict of pi_factor_name: value, or dict with "errors" key if failed.
        """
        pi_factors = {}
        errors = []
        
        # Get required parameters from subtype definition
        required_params = subtype_def.required_parameters
        
        # Identify which are pi factors (need lookup)
        pi_param_names = [p for p in required_params if p.startswith("pi_")]
        
        for pi_name in pi_param_names:
            # Determine lookup value based on parameter
            lookup_value = self._get_lookup_value_for_pi_factor(
                pi_name, 
                param_values
            )
            
            if not lookup_value:
                errors.append(
                    f"Could not determine lookup value for {pi_name}"
                )
                continue
            
            # Query lookup table
            pi_value = self.lookup_service.get_pi_factor(
                formula_key, 
                pi_name, 
                lookup_value
            )
            
            if pi_value is None:
                errors.append(
                    f"Pi factor {pi_name} not found for value '{lookup_value}'"
                )
            else:
                pi_factors[pi_name] = float(pi_value)
        
        if errors:
            return {"errors": errors}
        
        return pi_factors
    
    def _get_lookup_value_for_pi_factor(
        self, 
        pi_name: str, 
        param_values: Dict[str, Any]
    ) -> Optional[str]:
        """
        Determine the lookup value for a pi factor.
        
        Maps pi factor names to their corresponding parameter values.
        """
        mapping = {
            "pi_E": "environment",
            "pi_Q": "quality",
            "pi_R": self._get_resistance_range(param_values),
            "pi_V": self._get_voltage_range(param_values),
            "pi_C": "construction_class",
            "pi_T": "tap_count"
        }
        
        if pi_name in mapping:
            lookup_key = mapping[pi_name]
            
            # If it's a direct string, return it
            if isinstance(lookup_key, str) and not callable(lookup_key):
                return param_values.get(lookup_key)
            
            # If it's a computed value, return it directly
            return lookup_key
        
        return None
    
    def _get_resistance_range(self, param_values: Dict[str, Any]) -> Optional[str]:
        """Determine resistance range for pi_R lookup."""
        if "resistance" in param_values:
            resistance = param_values["resistance"]
            return self.lookup_service.determine_resistance_range(resistance)
        return None
    
    def _get_voltage_range(self, param_values: Dict[str, Any]) -> Optional[str]:
        """Determine voltage ratio range for pi_V lookup."""
        if "voltage_ratio" in param_values:
            ratio = param_values["voltage_ratio"]
            if ratio < 0.8:
                return "< 0.8"
            elif ratio <= 0.9:
                return "0.8 - 0.9"
            else:
                return "> 0.9"
        return None