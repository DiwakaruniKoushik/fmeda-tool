# backend/tests/test_sympy_calculator.py

"""
Tests for SymPyCalculator

These tests demonstrate how the calculator works and validate
that it correctly executes calculation pipelines from MongoDB.
"""

import pytest
from domain.services.mil217f.sympy_calculator import SymPyCalculator, CalculationResult


# ============================================================================
# Test Data: RC/RCR Style (Fixed Composition Resistor)
# ============================================================================

RCR_STYLE_METADATA = {
    "style_code": "RC_RCR",
    "component_type": "Resistor",
    "section": "9.1",
    "description": "Fixed, Composition (Insulated)",
    "specification": "MIL-R-39008",
    "alternate_codes": ["RC", "RCR"],
    
    "required_user_inputs": [
        {
            "name": "operating_temperature",
            "symbol": "T",
            "type": "float",
            "unit": "°C",
            "min": None,
            "max": None,
            "description": "Ambient operating temperature",
            "help_text": "From thermal analysis or estimate",
            "source": "user"
        },
        {
            "name": "operating_power",
            "symbol": "P_op",
            "type": "float",
            "unit": "W",
            "min": 0,
            "max": None,
            "description": "Operating power",
            "help_text": "Actual power dissipated",
            "source": "user"
        },
        {
            "name": "rated_power",
            "symbol": "P_rated",
            "type": "float",
            "unit": "W",
            "min": 0,
            "max": None,
            "description": "Rated power",
            "help_text": "From datasheet",
            "source": "user"
        },
        {
            "name": "resistance_value",
            "symbol": "R",
            "type": "float",
            "unit": "Ω",
            "min": 0,
            "max": None,
            "description": "Resistance value",
            "help_text": "From netlist",
            "source": "netlist"
        },
        {
            "name": "quality",
            "symbol": "quality",
            "type": "string",
            "description": "Quality grade",
            "help_text": "Component quality level",
            "source": "project_or_user"
        },
        {
            "name": "environment",
            "symbol": "environment",
            "type": "string",
            "description": "Environmental factor",
            "help_text": "From project configuration",
            "source": "project"
        }
    ],
    
    "calculation_pipeline": [
        # Step 1: Calculate power stress ratio
        {
            "step": 1,
            "name": "power_stress_ratio",
            "type": "equation",
            "formula": "P_op / P_rated",
            "inputs": ["P_op", "P_rated"],
            "output": "S",
            "description": "Power stress ratio"
        },
        # Step 2: Calculate base failure rate
        {
            "step": 2,
            "name": "lambda_b",
            "type": "equation",
            "formula": "4.5e-9 * exp(12 * ((T + 273) / 343)) * exp((S / 0.6) * ((T + 273) / 273))",
            "inputs": ["S", "T"],
            "output": "lambda_b",
            "description": "Base failure rate"
        },
        # Step 3: Lookup resistance factor (πR)
        {
            "step": 3,
            "name": "pi_R",
            "type": "lookup_range",
            "input": "R",
            "output": "pi_R",
            "lookup_table": [
                {"min": 0, "max": 100000, "value": 1.0},
                {"min": 100000, "max": 1000000, "value": 1.1},
                {"min": 1000000, "max": 10000000, "value": 1.6},
                {"min": 10000000, "max": 1e15, "value": 2.5}
            ],
            "description": "Resistance factor"
        },
        # Step 4: Lookup quality factor (πQ)
        {
            "step": 4,
            "name": "pi_Q",
            "type": "lookup_discrete",
            "input": "quality",
            "output": "pi_Q",
            "lookup_table": {
                "S": 0.03,
                "R": 0.1,
                "P": 0.3,
                "M": 1.0,
                "MIL-R-11": 5.0,
                "Lower": 15
            },
            "description": "Quality factor"
        },
        # Step 5: Lookup environment factor (πE)
        {
            "step": 5,
            "name": "pi_E",
            "type": "lookup_discrete",
            "input": "environment",
            "output": "pi_E",
            "lookup_table": {
                "GB": 1.0,
                "GF": 3.0,
                "GM": 8.0,
                "NS": 5.0,
                "NU": 13,
                "AIC": 4.0,
                "AIF": 5.0,
                "AUC": 7.0,
                "AUF": 11,
                "ARW": 19,
                "SF": 0.50,
                "MF": 11,
                "ML": 27,
                "CL": 490
            },
            "description": "Environmental factor"
        },
        # Step 6: Calculate final FIT
        {
            "step": 6,
            "name": "final_fit",
            "type": "equation",
            "formula": "lambda_b * pi_R * pi_Q * pi_E",
            "inputs": ["lambda_b", "pi_R", "pi_Q", "pi_E"],
            "output": "fit_rate",
            "description": "Part failure rate (FIT)"
        }
    ],
    
    "unsupported_environments": [],
    "quality_grades": ["S", "R", "P", "M", "MIL-R-11", "Lower"],
    "formula_description": "λp = λb × πR × πQ × πE"
}


# ============================================================================
# Tests
# ============================================================================

class TestSymPyCalculator:
    """Test suite for SymPyCalculator"""
    
    def test_calculator_initialization(self):
        """Test that calculator initializes correctly"""
        calculator = SymPyCalculator(RCR_STYLE_METADATA)
        
        assert calculator.style_code == "RC_RCR"
        assert calculator.component_type == "Resistor"
        assert len(calculator.calculation_pipeline) == 6
        assert calculator._compiled_functions == {}
    
    def test_successful_calculation(self):
        """Test complete FIT calculation with valid inputs"""
        calculator = SymPyCalculator(RCR_STYLE_METADATA)
        
        user_inputs = {
            'operating_temperature': 50,  # °C
            'operating_power': 0.1,       # W
            'rated_power': 0.25,          # W
            'resistance_value': 10000,    # Ω (10kΩ)
            'quality': 'P',               # Premium grade
            'environment': 'GB'           # Ground, Benign
        }
        
        result = calculator.calculate_fit(user_inputs)
        
        # Assert calculation succeeded
        assert result.can_calculate is True
        assert result.calculated_fit is not None
        assert result.calculated_fit > 0
        assert len(result.validation_errors) == 0
        
        # Check breakdown contains all steps
        assert 'power_stress_ratio' in result.breakdown
        assert 'lambda_b' in result.breakdown
        assert 'pi_R' in result.breakdown
        assert 'pi_Q' in result.breakdown
        assert 'pi_E' in result.breakdown
        assert 'final_fit' in result.breakdown
        
        # Verify specific values
        assert result.breakdown['power_stress_ratio']['value'] == 0.4  # 0.1 / 0.25
        assert result.breakdown['pi_R']['value'] == 1.0  # 10kΩ < 100kΩ
        assert result.breakdown['pi_Q']['value'] == 0.3  # 'P' grade
        assert result.breakdown['pi_E']['value'] == 1.0  # 'GB' environment
    
    def test_missing_input_validation(self):
        """Test that missing inputs are caught"""
        calculator = SymPyCalculator(RCR_STYLE_METADATA)
        
        # Missing 'rated_power'
        user_inputs = {
            'operating_temperature': 50,
            'operating_power': 0.1,
            'resistance_value': 10000,
            'quality': 'P',
            'environment': 'GB'
        }
        
        result = calculator.calculate_fit(user_inputs)
        
        assert result.can_calculate is False
        assert len(result.validation_errors) > 0
        assert any('rated_power' in err for err in result.validation_errors)
    
    def test_invalid_lookup_value(self):
        """Test that invalid lookup values are caught"""
        calculator = SymPyCalculator(RCR_STYLE_METADATA)
        
        user_inputs = {
            'operating_temperature': 50,
            'operating_power': 0.1,
            'rated_power': 0.25,
            'resistance_value': 10000,
            'quality': 'INVALID',  # Not in lookup table!
            'environment': 'GB'
        }
        
        result = calculator.calculate_fit(user_inputs)
        
        assert result.can_calculate is False
        assert any('not found in lookup table' in err for err in result.validation_errors)
    
    def test_overstress_detection(self):
        """Test that overstressed components are flagged"""
        calculator = SymPyCalculator(RCR_STYLE_METADATA)
        
        # Operating power exceeds rated power
        user_inputs = {
            'operating_temperature': 50,
            'operating_power': 0.5,   # EXCEEDS rated!
            'rated_power': 0.25,
            'resistance_value': 10000,
            'quality': 'P',
            'environment': 'GB'
        }
        
        result = calculator.calculate_fit(user_inputs)
        
        # Still calculates, but warns
        assert result.can_calculate is True
        assert result.is_overstressed is True
        assert len(result.warnings) > 0
    
    def test_function_caching(self):
        """Test that compiled functions are cached"""
        calculator = SymPyCalculator(RCR_STYLE_METADATA)
        
        user_inputs = {
            'operating_temperature': 50,
            'operating_power': 0.1,
            'rated_power': 0.25,
            'resistance_value': 10000,
            'quality': 'P',
            'environment': 'GB'
        }
        
        # First calculation - functions compiled
        result1 = calculator.calculate_fit(user_inputs)
        assert len(calculator._compiled_functions) > 0
        
        # Second calculation - functions reused from cache
        cache_size_before = len(calculator._compiled_functions)
        result2 = calculator.calculate_fit(user_inputs)
        cache_size_after = len(calculator._compiled_functions)
        
        # Cache size shouldn't grow
        assert cache_size_after == cache_size_before
        
        # Results should be identical
        assert result1.calculated_fit == result2.calculated_fit
    
    def test_different_environments(self):
        """Test calculations with different environments"""
        calculator = SymPyCalculator(RCR_STYLE_METADATA)
        
        base_inputs = {
            'operating_temperature': 50,
            'operating_power': 0.1,
            'rated_power': 0.25,
            'resistance_value': 10000,
            'quality': 'P',
        }
        
        # Ground Benign (πE = 1.0)
        result_gb = calculator.calculate_fit({**base_inputs, 'environment': 'GB'})
        
        # Ground Fixed (πE = 3.0)
        result_gf = calculator.calculate_fit({**base_inputs, 'environment': 'GF'})
        
        # GF should have 3x higher FIT than GB
        assert result_gb.can_calculate is True
        assert result_gf.can_calculate is True
        assert result_gf.calculated_fit == pytest.approx(result_gb.calculated_fit * 3.0)
    
    def test_get_required_inputs(self):
        """Test getting required inputs for UI generation"""
        calculator = SymPyCalculator(RCR_STYLE_METADATA)
        
        required_inputs = calculator.get_required_inputs()
        
        # Should return only user-provided inputs
        assert len(required_inputs) > 0
        assert all(inp['source'] in ['user', 'project_or_user'] for inp in required_inputs)
        
        # Should include temperature, power, quality
        input_names = [inp['name'] for inp in required_inputs]
        assert 'operating_temperature' in input_names
        assert 'operating_power' in input_names
        assert 'quality' in input_names


# ============================================================================
# Integration Test Example
# ============================================================================

def test_real_world_scenario():
    """
    Test a real-world calculation scenario.
    
    Scenario: 10kΩ resistor in benign environment
    - Temperature: 25°C (room temperature)
    - Operating: 0.05W, Rated: 0.25W (20% stress)
    - Quality: Premium (P)
    - Environment: Ground Benign (GB)
    """
    calculator = SymPyCalculator(RCR_STYLE_METADATA)
    
    user_inputs = {
        'operating_temperature': 25,
        'operating_power': 0.05,
        'rated_power': 0.25,
        'resistance_value': 10000,
        'quality': 'P',
        'environment': 'GB'
    }
    
    result = calculator.calculate_fit(user_inputs)
    
    print("\n" + "="*60)
    print("REAL-WORLD FIT CALCULATION")
    print("="*60)
    print(f"Component: {RCR_STYLE_METADATA['description']}")
    print(f"Value: 10kΩ")
    print(f"Operating: 0.05W @ 25°C")
    print(f"Rated: 0.25W")
    print(f"Quality: Premium (P)")
    print(f"Environment: Ground Benign (GB)")
    print("="*60)
    
    if result.can_calculate:
        print(f"\n✓ FIT Rate: {result.calculated_fit:.6e} failures/billion hours")
        print("\nCalculation Breakdown:")
        for name, data in result.breakdown.items():
            print(f"  {name:20s} = {data['value']:.6e}")
        
        if result.warnings:
            print("\n⚠ Warnings:")
            for warning in result.warnings:
                print(f"  - {warning}")
    else:
        print("\n✗ Calculation Failed")
        for error in result.validation_errors:
            print(f"  - {error}")
    
    print("="*60 + "\n")
    
    assert result.can_calculate is True


if __name__ == "__main__":
    # Run real-world scenario
    test_real_world_scenario()