# backend/domain/services/mil217f/formula_evaluator.py

"""
MIL-HDBK-217F Formula Evaluator

Parses and evaluates mathematical formulas stored in the database.
Formulas are stored as JSON with expression strings that need to be safely evaluated.

This service provides:
- Safe mathematical expression evaluation
- Step-by-step calculation breakdown
- Variable substitution
- Support for standard mathematical functions (exp, log, sqrt, etc.)
"""

from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from decimal import Decimal
import math
import logging

from infrastructure.database.mil217f_models import MIL217FFormula

logger = logging.getLogger(__name__)


class MIL217FFormulaEvaluator:
    """
    Evaluates MIL-HDBK-217F formulas safely.
    
    Parses formula expressions from database and evaluates them with provided
    variable values. Includes comprehensive math function support and provides
    step-by-step calculation breakdowns for transparency.
    """
    
    def __init__(self, db: Session):
        """
        Initialize formula evaluator with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self._formula_cache: Dict[str, Dict] = {}
    
    def get_formula(self, formula_key: str) -> Optional[Dict]:
        """
        Retrieve formula from database.
        
        Args:
            formula_key: Formula identifier (e.g., "resistor_fixed_composition")
        
        Returns:
            Formula expression dict or None if not found
        """
        # Check cache
        if formula_key in self._formula_cache:
            return self._formula_cache[formula_key]
        
        # Query database
        formula = self.db.query(MIL217FFormula).filter(
            MIL217FFormula.formula_key == formula_key
        ).first()
        
        if not formula:
            logger.error(f"Formula '{formula_key}' not found in database")
            return None
        
        # Cache and return
        self._formula_cache[formula_key] = formula.formula_expression
        logger.debug(f"Loaded formula: {formula_key}")
        return formula.formula_expression
    
    def evaluate_expression(
        self, 
        expression: str, 
        variables: Dict[str, Any]
    ) -> float:
        """
        Safely evaluate a mathematical expression with given variables.
        
        Supports:
        - Basic arithmetic: +, -, *, /, **
        - Functions: exp, log, log10, sqrt, abs
        - Constants: pi, e
        
        Args:
            expression: Mathematical expression string
            variables: Dict of variable names to values
        
        Returns:
            Evaluated result as float
        
        Raises:
            ValueError: If expression is invalid or variables are missing
            
        Example:
            >>> evaluator.evaluate_expression(
            ...     "0.00086 * ((S / 4) ** 5 + 1)",
            ...     {"S": 0.5}
            ... )
            0.00086
        """
        # Create safe evaluation namespace with math functions
        safe_dict = {
            # Math functions
            'exp': math.exp,
            'log': math.log,
            'log10': math.log10,
            'sqrt': math.sqrt,
            'abs': abs,
            'pow': pow,
            # Constants
            'pi': math.pi,
            'e': math.e,
            # Built-in functions needed for formulas
            '__builtins__': {}
        }
        
        # Add provided variables (convert Decimal to float)
        for var_name, var_value in variables.items():
            if isinstance(var_value, Decimal):
                safe_dict[var_name] = float(var_value)
            elif var_value is None:
                raise ValueError(f"Variable '{var_name}' is None - cannot evaluate")
            else:
                safe_dict[var_name] = var_value
        
        try:
            # Evaluate expression safely
            result = eval(expression, {"__builtins__": {}}, safe_dict)
            
            # Convert result to float
            if isinstance(result, Decimal):
                result = float(result)
            
            logger.debug(f"Evaluated: {expression} = {result}")
            return result
            
        except NameError as e:
            # Missing variable
            raise ValueError(f"Missing variable in expression: {e}")
        except Exception as e:
            # Other evaluation errors
            raise ValueError(f"Error evaluating expression '{expression}': {e}")
    
    def calculate_lambda_p(
        self, 
        formula_key: str, 
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate final FIT rate (lambda_p) using complete formula.
        
        This is the main entry point for FIT calculation. It:
        1. Retrieves the formula from database
        2. Calculates lambda_b (base failure rate)
        3. Multiplies by all pi factors to get lambda_p
        4. Returns breakdown of all intermediate calculations
        
        Args:
            formula_key: Formula identifier
            parameters: Dict of all required parameters
        
        Returns:
            Dict containing:
            - lambda_p: Final FIT value
            - lambda_b: Base failure rate
            - breakdown: Dict of all intermediate calculations
            - formula_used: Formula key
            
        Raises:
            ValueError: If formula not found or parameters missing
            
        Example:
            >>> evaluator.calculate_lambda_p(
            ...     "resistor_fixed_composition",
            ...     {
            ...         "S": 0.5,
            ...         "T": 25,
            ...         "pi_R": 1.0,
            ...         "pi_Q": 0.03,
            ...         "pi_E": 1.0
            ...     }
            ... )
            {
                "lambda_p": 2.58e-5,
                "lambda_b": 0.00086,
                "breakdown": {...},
                "formula_used": "resistor_fixed_composition"
            }
        """
        # Get formula
        formula = self.get_formula(formula_key)
        if not formula:
            raise ValueError(f"Formula '{formula_key}' not found")
        
        breakdown = {}
        
        # Step 1: Calculate lambda_b (base failure rate)
        lambda_b_def = formula.get("lambda_b", {})
        lambda_b_expr = lambda_b_def.get("expression")
        
        if not lambda_b_expr:
            raise ValueError(f"Formula '{formula_key}' missing lambda_b expression")
        
        try:
            lambda_b = self.evaluate_expression(lambda_b_expr, parameters)
            breakdown["lambda_b"] = {
                "expression": lambda_b_expr,
                "value": lambda_b,
                "description": lambda_b_def.get("description", "")
            }
        except Exception as e:
            raise ValueError(f"Error calculating lambda_b: {e}")
        
        # Step 2: Calculate lambda_p (part failure rate)
        lambda_p_def = formula.get("lambda_p", {})
        lambda_p_expr = lambda_p_def.get("expression")
        
        if not lambda_p_expr:
            raise ValueError(f"Formula '{formula_key}' missing lambda_p expression")
        
        # Add lambda_b to parameters for lambda_p calculation
        params_with_lambda_b = {**parameters, "lambda_b": lambda_b}
        
        try:
            lambda_p = self.evaluate_expression(lambda_p_expr, params_with_lambda_b)
            breakdown["lambda_p"] = {
                "expression": lambda_p_expr,
                "value": lambda_p,
                "description": lambda_p_def.get("description", "")
            }
        except Exception as e:
            raise ValueError(f"Error calculating lambda_p: {e}")
        
        # Add individual pi factors to breakdown
        for param_name, param_value in parameters.items():
            if param_name.startswith("pi_"):
                breakdown[param_name] = {
                    "value": param_value,
                    "description": f"{param_name} factor"
                }
        
        logger.info(
            f"Calculated FIT for {formula_key}: lambda_p = {lambda_p:.6e}"
        )
        
        return {
            "lambda_p": lambda_p,
            "lambda_b": lambda_b,
            "breakdown": breakdown,
            "formula_used": formula_key
        }
    
    def validate_parameters(
        self, 
        formula_key: str, 
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate that all required parameters are present for a formula.
        
        Args:
            formula_key: Formula identifier
            parameters: Dict of provided parameters
        
        Returns:
            Dict with:
            - valid: bool
            - missing_parameters: List of missing parameter names
            - provided_parameters: List of provided parameter names
            
        Example:
            >>> evaluator.validate_parameters(
            ...     "resistor_fixed_composition",
            ...     {"S": 0.5, "T": 25}
            ... )
            {
                "valid": False,
                "missing_parameters": ["pi_R", "pi_Q", "pi_E"],
                "provided_parameters": ["S", "T"]
            }
        """
        formula = self.get_formula(formula_key)
        if not formula:
            return {
                "valid": False,
                "error": f"Formula '{formula_key}' not found"
            }
        
        # Get required variables from lambda_b and lambda_p
        required_vars = set()
        
        lambda_b_vars = formula.get("lambda_b", {}).get("variables", [])
        lambda_p_vars = formula.get("lambda_p", {}).get("variables", [])
        
        required_vars.update(lambda_b_vars)
        required_vars.update(lambda_p_vars)
        
        # Remove lambda_b from required (it's calculated)
        required_vars.discard("lambda_b")
        
        # Check what's provided
        provided_vars = set(parameters.keys())
        missing_vars = required_vars - provided_vars
        
        return {
            "valid": len(missing_vars) == 0,
            "missing_parameters": list(missing_vars),
            "provided_parameters": list(provided_vars),
            "required_parameters": list(required_vars)
        }
    
    def get_formula_info(self, formula_key: str) -> Optional[Dict]:
        """
        Get complete information about a formula (for debugging/UI display).
        
        Args:
            formula_key: Formula identifier
        
        Returns:
            Dict with formula details including expressions, variables, notes
        """
        formula_obj = self.db.query(MIL217FFormula).filter(
            MIL217FFormula.formula_key == formula_key
        ).first()
        
        if not formula_obj:
            return None
        
        return {
            "formula_key": formula_obj.formula_key,
            "formula_expression": formula_obj.formula_expression,
            "calculation_notes": formula_obj.calculation_notes,
            "temperature_rating": formula_obj.temperature_rating
        }
    
    def format_calculation_breakdown(self, breakdown: Dict) -> str:
        """
        Format calculation breakdown as human-readable string.
        
        Args:
            breakdown: Breakdown dict from calculate_lambda_p
        
        Returns:
            Formatted string showing step-by-step calculation
            
        Example output:
            λb = 0.00086 (Base failure rate)
            π_R = 1.0 (pi_R factor)
            π_Q = 0.03 (pi_Q factor)
            π_E = 1.0 (pi_E factor)
            λp = 2.58e-05 (Part failure rate)
        """
        lines = []
        
        # Lambda_b first
        if "lambda_b" in breakdown:
            lb = breakdown["lambda_b"]
            lines.append(f"λb = {lb['value']:.6e} ({lb.get('description', '')})")
        
        # Pi factors
        for key in sorted(breakdown.keys()):
            if key.startswith("pi_"):
                factor = breakdown[key]
                symbol = key.replace("_", "").replace("pi", "π_")
                lines.append(f"{symbol} = {factor['value']} ({factor.get('description', '')})")
        
        # Lambda_p last
        if "lambda_p" in breakdown:
            lp = breakdown["lambda_p"]
            lines.append(f"λp = {lp['value']:.6e} ({lp.get('description', '')})")
        
        return "\n".join(lines)
    
    def clear_cache(self):
        """Clear the formula cache."""
        self._formula_cache.clear()
        logger.debug("Formula cache cleared")