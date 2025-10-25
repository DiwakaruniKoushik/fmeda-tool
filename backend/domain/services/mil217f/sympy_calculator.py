# backend/domain/services/mil217f/sympy_calculator.py

"""
Generic SymPy-based Calculator for MIL-HDBK-217F

This is THE calculator that works for ALL 44+ component styles.
It reads calculation pipelines from MongoDB and executes them safely using SymPy.

Key Features:
- Safe equation parsing (no eval(), uses SymPy parse_expr + lambdify)
- Step-by-step pipeline execution
- Function caching for performance
- Supports all step types (equation, lookup, conditional, etc.)
- Detailed calculation breakdown for transparency

Usage:
    style_metadata = mongo_db.mil217f_styles.find_one({'style_code': 'RCR'})
    calculator = SymPyCalculator(style_metadata)
    result = calculator.calculate_fit({
        'operating_temperature': 50,
        'operating_power': 0.1,
        'rated_power': 0.25,
        'resistance_value': 10000,
        'quality': 'P',
        'environment': 'GB'
    })
"""

from typing import Dict, Any, List, Optional, Union
from sympy import symbols, lambdify, sympify
from sympy.parsing.sympy_parser import parse_expr
from decimal import Decimal
import math
import logging

logger = logging.getLogger(__name__)


class CalculationResult:
    """
    Result of a FIT calculation.
    
    Attributes:
        can_calculate: Whether calculation was possible
        calculated_fit: Final FIT value (if successful)
        breakdown: Dict of all intermediate calculations
        validation_errors: List of error messages
        warnings: List of warning messages
        is_overstressed: Whether component exceeds rated limits
    """
    
    def __init__(
        self,
        can_calculate: bool = False,
        calculated_fit: Optional[float] = None,
        breakdown: Optional[Dict[str, Any]] = None,
        validation_errors: Optional[List[str]] = None,
        warnings: Optional[List[str]] = None,
        is_overstressed: bool = False
    ):
        self.can_calculate = can_calculate
        self.calculated_fit = calculated_fit
        self.breakdown = breakdown or {}
        self.validation_errors = validation_errors or []
        self.warnings = warnings or []
        self.is_overstressed = is_overstressed
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses."""
        return {
            'can_calculate': self.can_calculate,
            'calculated_fit': self.calculated_fit,
            'breakdown': self.breakdown,
            'validation_errors': self.validation_errors,
            'warnings': self.warnings,
            'is_overstressed': self.is_overstressed
        }


class SymPyCalculator:
    """
    Generic calculator that works for ALL MIL-HDBK-217F component styles.
    
    Reads calculation pipeline from MongoDB and executes it using SymPy.
    Each style has its own pipeline, but this ONE calculator handles them all!
    
    The "polymorphism" comes from MongoDB data, not Python subclasses.
    """
    
    def __init__(self, style_metadata: Dict[str, Any]):
        """
        Initialize calculator with style metadata from MongoDB.
        
        Args:
            style_metadata: Complete style document from mil217f_styles collection
        """
        self.style_metadata = style_metadata
        self.style_code = style_metadata['style_code']
        self.component_type = style_metadata['component_type']
        self.calculation_pipeline = style_metadata['calculation_pipeline']
        self.required_user_inputs = style_metadata['required_user_inputs']
        self.unsupported_environments = style_metadata.get('unsupported_environments', [])
        
        # Cache for compiled SymPy functions (for performance)
        self._compiled_functions: Dict[str, Any] = {}
        
        logger.debug(f"SymPyCalculator initialized for style: {self.style_code}")
    
    def calculate_fit(self, user_inputs: Dict[str, Any]) -> CalculationResult:
        """
        Execute complete calculation pipeline to get FIT rate.
        
        This is the main entry point. It:
        1. Validates all required inputs are provided
        2. Checks environment is supported
        3. Initializes value_store with user inputs
        4. Executes each pipeline step in order
        5. Returns final FIT with complete breakdown
        
        Args:
            user_inputs: Dict of user-provided values (temperature, power, quality, etc.)
        
        Returns:
            CalculationResult with FIT value and breakdown
        
        Example:
            >>> calculator.calculate_fit({
            ...     'operating_temperature': 50,
            ...     'operating_power': 0.1,
            ...     'rated_power': 0.25,
            ...     'resistance_value': 10000,
            ...     'quality': 'P',
            ...     'environment': 'GB'
            ... })
            CalculationResult(
                can_calculate=True,
                calculated_fit=0.00036,
                breakdown={'lambda_b': 0.0012, 'pi_R': 1.0, ...}
            )
        """
        logger.info(f"Starting FIT calculation for style: {self.style_code}")
        
        # Step 1: Validate inputs
        validation_errors = self._validate_inputs(user_inputs)
        if validation_errors:
            logger.warning(f"Validation failed: {validation_errors}")
            return CalculationResult(
                can_calculate=False,
                validation_errors=validation_errors
            )
        
        # Step 2: Check environment support
        environment = user_inputs.get('environment')
        if environment and environment in self.unsupported_environments:
            reason = self.style_metadata.get(
                'unsupported_reason',
                f"Environment '{environment}' not supported for {self.style_code}"
            )
            logger.warning(f"Environment not supported: {reason}")
            return CalculationResult(
                can_calculate=False,
                validation_errors=[reason]
            )
        
        # Step 3: Initialize value store (all calculations happen here)
        value_store = self._initialize_value_store(user_inputs)
        
        # Step 4: Execute pipeline step by step
        breakdown = {}
        warnings = []
        
        try:
            for step in sorted(self.calculation_pipeline, key=lambda x: x['step']):
                logger.debug(f"Executing step {step['step']}: {step['name']}")
                
                # Execute step and get result
                result = self._execute_step(step, value_store)
                
                # Store result in value_store for use by later steps
                output_symbol = step['output']
                value_store[output_symbol] = result
                
                # Add to breakdown for transparency
                breakdown[step['name']] = {
                    'value': result,
                    'description': step.get('description', ''),
                    'type': step['type'],
                    'step': step['step']
                }
                
                logger.debug(f"Step {step['step']} result: {output_symbol} = {result}")
        
        except Exception as e:
            logger.error(f"Calculation failed: {e}", exc_info=True)
            return CalculationResult(
                can_calculate=False,
                validation_errors=[f"Calculation error: {str(e)}"]
            )
        
        # Step 5: Extract final FIT
        final_fit = value_store.get('fit_rate')
        if final_fit is None:
            return CalculationResult(
                can_calculate=False,
                validation_errors=["Calculation pipeline did not produce 'fit_rate'"]
            )
        
        # Step 6: Check for overstress
        is_overstressed = self._check_overstress(user_inputs, value_store)
        if is_overstressed:
            warnings.append(
                "Component may be overstressed (operating values exceed rated limits)"
            )
        
        logger.info(f"✓ Calculation successful: FIT = {final_fit:.6e}")
        
        return CalculationResult(
            can_calculate=True,
            calculated_fit=final_fit,
            breakdown=breakdown,
            warnings=warnings,
            is_overstressed=is_overstressed
        )
    
    def _validate_inputs(self, user_inputs: Dict[str, Any]) -> List[str]:
        """
        Validate that all required inputs are provided.
        
        Checks against SYMBOLS (T, P_op, etc.) since inputs are pre-mapped.
        
        Args:
            user_inputs: User-provided values (already mapped to formula symbols)
        
        Returns:
            List of error messages (empty if valid)
        """
        errors = []
        
        for input_def in self.required_user_inputs:
            symbol = input_def['symbol']  # ✅ CHANGED from 'name'
            source = input_def['source']
            
            # Only check inputs that user must provide
            if source not in ['user', 'project_or_user']:
                continue
            
            if symbol not in user_inputs or user_inputs[symbol] is None:  # ✅ Check symbol
                errors.append(
                    f"Missing required input: {symbol} ({input_def['description']})"
                )
            else:
                # Validate range if specified
                value = user_inputs[symbol]  # ✅ Use symbol
                if isinstance(value, (int, float)):
                    min_val = input_def.get('min')
                    max_val = input_def.get('max')
                    
                    if min_val is not None and value < min_val:
                        errors.append(
                            f"{symbol} ({value}) below minimum ({min_val})"  # ✅ Use symbol
                        )
                    if max_val is not None and value > max_val:
                        errors.append(
                            f"{symbol} ({value}) exceeds maximum ({max_val})"  # ✅ Use symbol
                        )
        
        return errors
    
    def _initialize_value_store(self, user_inputs: Dict[str, Any]) -> Dict[str, float]:
        """
        Initialize value store with user inputs.
        
        Converts all values to float and handles common aliases.
        
        Args:
            user_inputs: Raw user inputs
        
        Returns:
            Value store with float values
        """
        value_store = {}
        
        for key, value in user_inputs.items():
            if value is not None:
                # Convert Decimal to float
                if isinstance(value, Decimal):
                    value_store[key] = float(value)
                # Convert string numbers to float
                elif isinstance(value, str) and value.replace('.', '').replace('-', '').isdigit():
                    value_store[key] = float(value)
                else:
                    value_store[key] = value
        
        # Add common aliases (formulas use short variable names)
        # Temperature aliases
        if 'operating_temperature' in value_store:
            value_store['T'] = value_store['operating_temperature']
        
        # Power aliases
        if 'operating_power' in value_store:
            value_store['P_op'] = value_store['operating_power']
        if 'rated_power' in value_store:
            value_store['P_rated'] = value_store['rated_power']
        
        # Voltage aliases
        if 'operating_voltage' in value_store:
            value_store['V_op'] = value_store['operating_voltage']
        if 'rated_voltage' in value_store:
            value_store['V_rated'] = value_store['rated_voltage']
        
        # Resistance alias
        if 'resistance_value' in value_store:
            value_store['R'] = value_store['resistance_value']
        
        # Capacitance alias
        if 'capacitance_value' in value_store:
            value_store['C'] = value_store['capacitance_value']
        
        # Inductance alias
        if 'inductance_value' in value_store:
            value_store['L'] = value_store['inductance_value']
        
        return value_store
    
    def _execute_step(self, step: Dict[str, Any], value_store: Dict[str, Any]) -> float:
        """
        Execute a single calculation step.
        
        Dispatches to appropriate handler based on step type.
        
        Args:
            step: Step definition from calculation_pipeline
            value_store: Current calculation state
        
        Returns:
            Calculated result for this step
        
        Raises:
            ValueError: If step type unknown or execution fails
        """
        step_type = step['type']
        
        if step_type == 'equation':
            return self._execute_equation(step, value_store)
        elif step_type == 'conditional_equation':
            return self._execute_conditional_equation(step, value_store)
        elif step_type == 'lookup_discrete':
            return self._execute_lookup_discrete(step, value_store)
        elif step_type == 'lookup_range':
            return self._execute_lookup_range(step, value_store)
        elif step_type == 'constant':
            return step['value']
        elif step_type == 'direct_value':
            input_name = step['input']
            if input_name not in value_store:
                raise ValueError(f"Input '{input_name}' not found for direct_value step")
            return value_store[input_name]
        elif step_type == 'lookup_table_2d':
            return self._execute_lookup_table_2d(step, value_store)
        else:
            raise ValueError(f"Unknown step type: {step_type}")
    
    def _execute_equation(self, step: Dict[str, Any], value_store: Dict[str, float]) -> float:
        """
        Execute mathematical equation using SymPy.
        
        This is the core of the calculator! It:
        1. Checks if function is cached
        2. If not, parses with SymPy and compiles with lambdify
        3. Executes with values from value_store
        4. Returns result
        
        Args:
            step: Step with 'formula' and 'inputs'
            value_store: Current values
        
        Returns:
            Calculated result
        
        Example:
            step = {
                'formula': 'P_op / P_rated',
                'inputs': ['P_op', 'P_rated']
            }
            # Returns: 0.4 (if P_op=0.1, P_rated=0.25)
        """
        formula = step['formula']
        input_symbols = step.get('inputs', [])
        
        # Create cache key
        cache_key = f"{formula}_{','.join(input_symbols)}"
        
        # Check cache
        if cache_key not in self._compiled_functions:
            # Parse and compile formula
            if len(input_symbols) == 0:
                # Constant expression (no variables)
                expr = parse_expr(formula)
                func = lambdify([], expr, modules=['math'])
            else:
                # Expression with variables
                # IMPORTANT: Create local_dict to avoid conflicts with SymPy's built-in symbols
                syms = symbols(' '.join(input_symbols))
                local_dict = {name: symbols(name) for name in input_symbols}
                
                # Parse with local_dict to prevent S from being interpreted as SymPy singleton
                expr = parse_expr(formula, local_dict=local_dict)
                func = lambdify(syms, expr, modules=['math'])
            
            # Cache compiled function
            self._compiled_functions[cache_key] = func
            logger.debug(f"Compiled and cached formula: {formula}")
        
        # Get cached function
        func = self._compiled_functions[cache_key]
        
        # Get input values
        input_values = []
        for sym in input_symbols:
            if sym not in value_store:
                raise ValueError(f"Variable '{sym}' not found in value_store for formula: {formula}")
            input_values.append(value_store[sym])
        
        # Execute
        try:
            if len(input_values) == 0:
                result = float(func())
            else:
                result = float(func(*input_values))
            
            return result
        except Exception as e:
            raise ValueError(f"Error executing formula '{formula}': {e}")
    
    def _execute_conditional_equation(
        self, 
        step: Dict[str, Any], 
        value_store: Dict[str, float]
    ) -> float:
        """
        Execute conditional equation (if/else logic).
        
        Evaluates conditions in order, uses first matching condition.
        
        Args:
            step: Step with 'conditions' list
            value_store: Current values
        
        Returns:
            Result from first matching condition
        
        Example:
            step = {
                'conditions': [
                    {'condition_check': 'Pr <= 0.1', 'value': 0.43},
                    {'condition_check': 'Pr > 0.1', 'formula': 'Pr**0.37', 'inputs': ['Pr']}
                ]
            }
        """
        conditions = step['conditions']
        
        for condition in conditions:
            # Evaluate condition
            condition_check = condition['condition_check']
            
            # Parse condition (e.g., "Pr <= 0.1")
            # Use SymPy to safely evaluate
            syms_in_condition = [s for s in value_store.keys() if s in condition_check]
            if syms_in_condition:
                condition_syms = symbols(' '.join(syms_in_condition))
                condition_expr = parse_expr(condition_check)
                condition_func = lambdify(condition_syms, condition_expr, modules=['math'])
                
                condition_values = [value_store[s] for s in syms_in_condition]
                if condition_func(*condition_values):
                    # Condition met!
                    if 'value' in condition:
                        return condition['value']
                    elif 'formula' in condition:
                        # Execute formula
                        return self._execute_equation(condition, value_store)
        
        raise ValueError(f"No condition met for conditional_equation")
    
    def _execute_lookup_discrete(
        self, 
        step: Dict[str, Any], 
        value_store: Dict[str, Any]
    ) -> float:
        """
        Look up value from discrete lookup table.
        
        Args:
            step: Step with 'input' and 'lookup_table' dict
            value_store: Current values
        
        Returns:
            Looked up value
        
        Example:
            step = {
                'input': 'quality',
                'lookup_table': {'S': 0.03, 'R': 0.1, 'P': 0.3, 'M': 1.0}
            }
            # Returns: 0.3 (if quality='P')
        """
        input_name = step['input']
        lookup_table = step['lookup_table']
        
        if input_name not in value_store:
            raise ValueError(f"Input '{input_name}' not found for lookup")
        
        input_value = value_store[input_name]
        
        if input_value not in lookup_table:
            raise ValueError(
                f"Value '{input_value}' not found in lookup table for '{input_name}'. "
                f"Valid values: {list(lookup_table.keys())}"
            )
        
        return lookup_table[input_value]
    
    def _execute_lookup_range(
        self, 
        step: Dict[str, Any], 
        value_store: Dict[str, float]
    ) -> float:
        """
        Look up value from numeric range table.
        
        Args:
            step: Step with 'input' and 'lookup_table' list of ranges
            value_store: Current values
        
        Returns:
            Value from matching range
        
        Example:
            step = {
                'input': 'R',
                'lookup_table': [
                    {'min': 0, 'max': 100000, 'value': 1.0},
                    {'min': 100000, 'max': 1000000, 'value': 1.1}
                ]
            }
            # Returns: 1.0 (if R=50000)
        """
        input_name = step['input']
        lookup_table = step['lookup_table']
        
        if input_name not in value_store:
            raise ValueError(f"Input '{input_name}' not found for range lookup")
        
        input_value = value_store[input_name]
        
        # Find matching range
        for range_entry in lookup_table:
            min_val = range_entry['min']
            max_val = range_entry['max']
            
            if min_val <= input_value <= max_val:
                return range_entry['value']
        
        raise ValueError(
            f"Value {input_value} for '{input_name}' not found in any range"
        )
    
    def _execute_lookup_table_2d(
        self, 
        step: Dict[str, Any], 
        value_store: Dict[str, float]
    ) -> float:
        """
        2D lookup table with interpolation (fallback, rarely used).
        
        This is only used when no equation is available from the standard.
        """
        # Placeholder for 2D interpolation
        # Would implement bilinear interpolation here
        raise NotImplementedError("2D lookup tables not yet implemented")
    
    def _check_overstress(
        self, 
        user_inputs: Dict[str, Any], 
        value_store: Dict[str, float]
    ) -> bool:
        """
        Check if component is overstressed.
        
        Returns True if operating values exceed rated values.
        
        Args:
            user_inputs: Mapped inputs (with formula symbols)
            value_store: Calculated values
        
        Returns:
            True if overstressed
        """
        # Check power stress (using formula symbols)
        if 'P_op' in user_inputs and 'P_rated' in user_inputs:  # ✅ CHANGED
            if user_inputs['P_op'] > user_inputs['P_rated']:
                return True
        
        # Check voltage stress (using formula symbols)
        if 'V_op' in user_inputs and 'V_rated' in user_inputs:  # ✅ CHANGED
            if user_inputs['V_op'] > user_inputs['V_rated']:
                return True
        
        # Check stress ratio if calculated
        if 'power_stress_ratio' in value_store:
            if value_store['power_stress_ratio'] > 1.0:
                return True
        
        if 'voltage_stress_ratio' in value_store:
            if value_store['voltage_stress_ratio'] > 1.0:
                return True
        
        return False
    
    def get_required_inputs(self) -> List[Dict[str, Any]]:
        """
        Get list of required user inputs for this style.
        
        Returns:
            List of input definitions (for UI form generation)
        """
        return [
            inp for inp in self.required_user_inputs 
            if inp['source'] in ['user', 'project_or_user']
        ]
    
    def clear_cache(self):
        """Clear the compiled function cache."""
        self._compiled_functions.clear()
        logger.debug(f"Cache cleared for {self.style_code}")