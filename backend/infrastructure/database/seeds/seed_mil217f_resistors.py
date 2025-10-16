# backend/infrastructure/database/seeds/seed_mil217f_resistors.py

"""
Seed data for MIL-HDBK-217F resistor calculations.
This includes all resistor subtypes, formulas, and lookup tables.

Reference: MIL-HDBK-217F, Section 9 - Resistors
"""

from sqlalchemy.orm import Session
from infrastructure.database.mil217f_models import (
    MIL217FComponentDefinition,
    MIL217FFormula,
    MIL217FLookupTable
)
import logging

logger = logging.getLogger(__name__)


def seed_resistor_definitions(db: Session):
    """
    Seed all resistor subtype definitions.
    Total: 14 resistor subtypes from MIL-HDBK-217F.
    """
    
    resistor_subtypes = [
        # Fixed Resistors
        {
            "component_type": "resistor",
            "subtype_name": "Fixed, Composition (RC, RCR)",
            "specification": "MIL-R-39017, MIL-R-11",
            "formula_key": "resistor_fixed_composition",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"}
            },
            "notes": "Includes RC and RCR types",
            "display_order": 1
        },
        {
            "component_type": "resistor",
            "subtype_name": "Fixed, Film (RL, RLR, RN, RNR)",
            "specification": "MIL-R-39017, MIL-R-55182",
            "formula_key": "resistor_fixed_film",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"}
            },
            "notes": "Includes RL, RLR, RN, RNR types",
            "display_order": 2
        },
        {
            "component_type": "resistor",
            "subtype_name": "Fixed, Film Power (RD)",
            "specification": "MIL-R-39017",
            "formula_key": "resistor_fixed_film_power",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"}
            },
            "notes": "Power film resistors (RD type)",
            "display_order": 3
        },
        {
            "component_type": "resistor",
            "subtype_name": "Fixed, Wirewound (RW, RWR)",
            "specification": "MIL-R-39005",
            "formula_key": "resistor_fixed_wirewound",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"}
            },
            "notes": "Wirewound resistors, non-power",
            "display_order": 4
        },
        {
            "component_type": "resistor",
            "subtype_name": "Fixed, Wirewound Power (RWR)",
            "specification": "MIL-R-39005, MIL-R-26",
            "formula_key": "resistor_fixed_wirewound_power",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"}
            },
            "notes": "Power wirewound resistors",
            "display_order": 5
        },
        {
            "component_type": "resistor",
            "subtype_name": "Fixed, Wirewound Power, Chassis Mounted",
            "specification": "MIL-R-39009",
            "formula_key": "resistor_fixed_wirewound_chassis",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_Q", "pi_E"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"}
            },
            "notes": "Large chassis-mounted power resistors",
            "display_order": 6
        },
        {
            "component_type": "resistor",
            "subtype_name": "Networks, Fixed Film (RZ)",
            "specification": "MIL-R-83401",
            "formula_key": "resistor_network_fixed_film",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_Q", "pi_E", "n_resistors"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"},
                "n_resistors": {"type": "integer", "unit": "count", "description": "Number of resistors in network"}
            },
            "notes": "Resistor networks",
            "display_order": 7
        },
        {
            "component_type": "resistor",
            "subtype_name": "Thermistor",
            "specification": "Various",
            "formula_key": "resistor_thermistor",
            "quality_options": ["Lower"],  # Only one quality level
            "required_parameters": ["ambient_temp", "stress_S", "pi_E"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"}
            },
            "notes": "Temperature-sensitive resistors",
            "display_order": 8
        },
        
        # Variable Resistors
        {
            "component_type": "resistor",
            "subtype_name": "Variable, Wirewound (RT, RTR)",
            "specification": "MIL-R-19",
            "formula_key": "resistor_variable_wirewound",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E", "pi_V", "pi_C"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"},
                "pi_V": {"type": "lookup", "factor": "Voltage stress factor"},
                "pi_C": {"type": "lookup", "factor": "Construction class factor"}
            },
            "notes": "Variable wirewound potentiometers",
            "display_order": 9
        },
        {
            "component_type": "resistor",
            "subtype_name": "Variable, Wirewound, Precision",
            "specification": "MIL-R-12934",
            "formula_key": "resistor_variable_wirewound_precision",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E", "pi_V"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"},
                "pi_V": {"type": "lookup", "factor": "Voltage stress factor"}
            },
            "notes": "Precision variable wirewound",
            "display_order": 10
        },
        {
            "component_type": "resistor",
            "subtype_name": "Variable, Wirewound, Semiprecision",
            "specification": "MIL-R-22097",
            "formula_key": "resistor_variable_wirewound_semiprecision",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E", "pi_V"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"},
                "pi_V": {"type": "lookup", "factor": "Voltage stress factor"}
            },
            "notes": "Semiprecision variable wirewound",
            "display_order": 11
        },
        {
            "component_type": "resistor",
            "subtype_name": "Variable, Wirewound, Power",
            "specification": "MIL-R-19",
            "formula_key": "resistor_variable_wirewound_power",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E", "pi_V"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"},
                "pi_V": {"type": "lookup", "factor": "Voltage stress factor"}
            },
            "notes": "Power variable wirewound",
            "display_order": 12
        },
        {
            "component_type": "resistor",
            "subtype_name": "Variable, Nonwirewound (Composition)",
            "specification": "MIL-R-94",
            "formula_key": "resistor_variable_composition",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E", "pi_V", "pi_T"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"},
                "pi_V": {"type": "lookup", "factor": "Voltage stress factor"},
                "pi_T": {"type": "lookup", "factor": "Tap factor"}
            },
            "notes": "Composition variable resistors",
            "display_order": 13
        },
        {
            "component_type": "resistor",
            "subtype_name": "Variable, Nonwirewound (Film)",
            "specification": "MIL-R-23285",
            "formula_key": "resistor_variable_film",
            "quality_options": ["S", "R", "P", "M", "Lower"],
            "required_parameters": ["ambient_temp", "stress_S", "pi_R", "pi_Q", "pi_E", "pi_V"],
            "parameter_definitions": {
                "ambient_temp": {"type": "float", "unit": "°C", "description": "Ambient temperature"},
                "stress_S": {"type": "float", "unit": "ratio", "description": "Operating power / Rated power"},
                "pi_R": {"type": "lookup", "factor": "Resistance factor"},
                "pi_Q": {"type": "lookup", "factor": "Quality factor"},
                "pi_E": {"type": "lookup", "factor": "Environmental factor"},
                "pi_V": {"type": "lookup", "factor": "Voltage stress factor"}
            },
            "notes": "Film variable resistors",
            "display_order": 14
        }
    ]
    
    created_count = 0
    for subtype_data in resistor_subtypes:
        # Check if already exists
        existing = db.query(MIL217FComponentDefinition).filter_by(
            component_type=subtype_data["component_type"],
            subtype_name=subtype_data["subtype_name"]
        ).first()
        
        if not existing:
            definition = MIL217FComponentDefinition(**subtype_data)
            db.add(definition)
            created_count += 1
    
    db.commit()
    logger.info(f"Seeded {created_count} resistor subtype definitions")
    return created_count


def seed_resistor_formulas(db: Session):
    """
    Seed formulas for resistor calculations.
    Each formula_key corresponds to a resistor subtype.
    """
    
    # Common fixed resistor formula (used by most types)
    fixed_resistor_formula = {
        "formula_key": "resistor_fixed_composition",
        "formula_expression": {
            "lambda_b": {
                "expression": "0.00086 * (((S / 4) ** 5) + 1) * exp(2.5 * (((T + 273) / 358) ** 18))",
                "variables": ["S", "T"],
                "description": "Base failure rate for fixed composition resistors",
                "notes": "S = stress ratio (operating power / rated power), T = ambient temp in °C"
            },
            "lambda_p": {
                "expression": "lambda_b * pi_R * pi_Q * pi_E",
                "variables": ["lambda_b", "pi_R", "pi_Q", "pi_E"],
                "description": "Part failure rate (FIT)",
                "notes": "Final FIT calculation"
            }
        },
        "calculation_notes": "Standard formula for fixed composition resistors per MIL-HDBK-217F",
        "temperature_rating": "85°C Max Rated"
    }
    
    formulas = [
        # Fixed resistors (similar formulas)
        fixed_resistor_formula,
        {**fixed_resistor_formula, "formula_key": "resistor_fixed_film"},
        {**fixed_resistor_formula, "formula_key": "resistor_fixed_film_power"},
        {**fixed_resistor_formula, "formula_key": "resistor_fixed_wirewound"},
        {**fixed_resistor_formula, "formula_key": "resistor_fixed_wirewound_power"},
        
        # Chassis-mounted (no pi_R factor)
        {
            "formula_key": "resistor_fixed_wirewound_chassis",
            "formula_expression": {
                "lambda_b": {
                    "expression": "0.00121 * (((S / 4) ** 4) + 1) * exp(2.63 * (((T + 273) / 358) ** 18))",
                    "variables": ["S", "T"],
                    "description": "Base failure rate for chassis-mounted resistors"
                },
                "lambda_p": {
                    "expression": "lambda_b * pi_Q * pi_E",
                    "variables": ["lambda_b", "pi_Q", "pi_E"],
                    "description": "Part failure rate (FIT) - no pi_R for chassis mount"
                }
            },
            "calculation_notes": "Chassis-mounted power resistors have different lambda_b",
            "temperature_rating": "85°C Max Rated"
        },
        
        # Resistor networks
        {
            "formula_key": "resistor_network_fixed_film",
            "formula_expression": {
                "lambda_b": {
                    "expression": "0.000097 * (((S / 4) ** 5) + 1) * exp(2.5 * (((T + 273) / 358) ** 18))",
                    "variables": ["S", "T"],
                    "description": "Base failure rate per resistor in network"
                },
                "lambda_p": {
                    "expression": "lambda_b * pi_Q * pi_E * n",
                    "variables": ["lambda_b", "pi_Q", "pi_E", "n"],
                    "description": "Part failure rate (FIT) for network, n = number of resistors"
                }
            },
            "calculation_notes": "Multiply by number of resistors in network",
            "temperature_rating": "85°C Max Rated"
        },
        
        # Thermistor
        {
            "formula_key": "resistor_thermistor",
            "formula_expression": {
                "lambda_b": {
                    "expression": "0.0011 * (((S / 4) ** 5) + 1) * exp(2.5 * (((T + 273) / 358) ** 18))",
                    "variables": ["S", "T"],
                    "description": "Base failure rate for thermistors"
                },
                "lambda_p": {
                    "expression": "lambda_b * pi_E",
                    "variables": ["lambda_b", "pi_E"],
                    "description": "Part failure rate (FIT) - thermistors have no quality grades"
                }
            },
            "calculation_notes": "Thermistors have single quality level",
            "temperature_rating": "85°C Max Rated"
        },
        
        # Variable resistors (more complex with pi_V, pi_C, pi_T factors)
        {
            "formula_key": "resistor_variable_wirewound",
            "formula_expression": {
                "lambda_b": {
                    "expression": "0.00053 * (((S / 4) ** 5) + 1) * exp(2.5 * (((T + 273) / 358) ** 18))",
                    "variables": ["S", "T"],
                    "description": "Base failure rate for variable wirewound"
                },
                "lambda_p": {
                    "expression": "lambda_b * pi_R * pi_V * pi_C * pi_Q * pi_E",
                    "variables": ["lambda_b", "pi_R", "pi_V", "pi_C", "pi_Q", "pi_E"],
                    "description": "Part failure rate (FIT) with voltage and construction factors"
                }
            },
            "calculation_notes": "Variable resistors include voltage stress and construction factors",
            "temperature_rating": "85°C Max Rated"
        },
        
        # Other variable types (similar structure)
        {
            "formula_key": "resistor_variable_wirewound_precision",
            "formula_expression": {
                "lambda_b": {
                    "expression": "0.00054 * (((S / 4) ** 5) + 1) * exp(2.5 * (((T + 273) / 358) ** 18))",
                    "variables": ["S", "T"],
                    "description": "Base failure rate for precision variable wirewound"
                },
                "lambda_p": {
                    "expression": "lambda_b * pi_R * pi_V * pi_Q * pi_E",
                    "variables": ["lambda_b", "pi_R", "pi_V", "pi_Q", "pi_E"],
                    "description": "Part failure rate (FIT)"
                }
            },
            "calculation_notes": "Precision variable wirewound resistors",
            "temperature_rating": "85°C Max Rated"
        },
        {
            "formula_key": "resistor_variable_wirewound_semiprecision",
            "formula_expression": {
                "lambda_b": {
                    "expression": "0.00049 * (((S / 4) ** 5) + 1) * exp(2.5 * (((T + 273) / 358) ** 18))",
                    "variables": ["S", "T"],
                    "description": "Base failure rate for semiprecision variable wirewound"
                },
                "lambda_p": {
                    "expression": "lambda_b * pi_R * pi_V * pi_Q * pi_E",
                    "variables": ["lambda_b", "pi_R", "pi_V", "pi_Q", "pi_E"],
                    "description": "Part failure rate (FIT)"
                }
            },
            "calculation_notes": "Semiprecision variable wirewound resistors",
            "temperature_rating": "85°C Max Rated"
        },
        {
            "formula_key": "resistor_variable_wirewound_power",
            "formula_expression": {
                "lambda_b": {
                    "expression": "0.00064 * (((S / 4) ** 5) + 1) * exp(2.5 * (((T + 273) / 358) ** 18))",
                    "variables": ["S", "T"],
                    "description": "Base failure rate for power variable wirewound"
                },
                "lambda_p": {
                    "expression": "lambda_b * pi_R * pi_V * pi_Q * pi_E",
                    "variables": ["lambda_b", "pi_R", "pi_V", "pi_Q", "pi_E"],
                    "description": "Part failure rate (FIT)"
                }
            },
            "calculation_notes": "Power variable wirewound resistors",
            "temperature_rating": "85°C Max Rated"
        },
        {
            "formula_key": "resistor_variable_composition",
            "formula_expression": {
                "lambda_b": {
                    "expression": "0.0016 * (((S / 4) ** 5) + 1) * exp(2.5 * (((T + 273) / 358) ** 18))",
                    "variables": ["S", "T"],
                    "description": "Base failure rate for variable composition"
                },
                "lambda_p": {
                    "expression": "lambda_b * pi_R * pi_V * pi_T * pi_Q * pi_E",
                    "variables": ["lambda_b", "pi_R", "pi_V", "pi_T", "pi_Q", "pi_E"],
                    "description": "Part failure rate (FIT) with tap factor"
                }
            },
            "calculation_notes": "Composition variable resistors include tap factor",
            "temperature_rating": "85°C Max Rated"
        },
        {
            "formula_key": "resistor_variable_film",
            "formula_expression": {
                "lambda_b": {
                    "expression": "0.00056 * (((S / 4) ** 5) + 1) * exp(2.5 * (((T + 273) / 358) ** 18))",
                    "variables": ["S", "T"],
                    "description": "Base failure rate for variable film"
                },
                "lambda_p": {
                    "expression": "lambda_b * pi_R * pi_V * pi_Q * pi_E",
                    "variables": ["lambda_b", "pi_R", "pi_V", "pi_Q", "pi_E"],
                    "description": "Part failure rate (FIT)"
                }
            },
            "calculation_notes": "Film variable resistors",
            "temperature_rating": "85°C Max Rated"
        }
    ]
    
    created_count = 0
    for formula_data in formulas:
        existing = db.query(MIL217FFormula).filter_by(
            formula_key=formula_data["formula_key"]
        ).first()
        
        if not existing:
            formula = MIL217FFormula(**formula_data)
            db.add(formula)
            created_count += 1
    
    db.commit()
    logger.info(f"Seeded {created_count} resistor formulas")
    return created_count


def seed_resistor_lookup_tables(db: Session):
    """
    Seed lookup tables for resistor pi factors.
    This includes pi_E (environment), pi_Q (quality), pi_R (resistance), etc.
    """
    
    # pi_E values (Environmental Factor) - applies to ALL resistor types
    pi_e_values = [
        ("GB", 1.0, "Ground, Benign"),
        ("GF", 3.0, "Ground, Fixed"),
        ("GM", 8.0, "Ground, Mobile"),
        ("NS", 3.0, "Naval, Sheltered"),
        ("NU", 5.0, "Naval, Unsheltered"),
        ("AIC", 4.0, "Airborne, Inhabited, Cargo"),
        ("AIF", 4.0, "Airborne, Inhabited, Fighter"),
        ("AUC", 6.0, "Airborne, Uninhabited, Cargo"),
        ("AUF", 9.0, "Airborne, Uninhabited, Fighter"),
        ("ARW", 9.0, "Airborne, Rotary Wing"),
        ("SF", 3.0, "Space, Flight"),
        ("MF", 13.0, "Missile, Flight"),
        ("ML", 13.0, "Missile, Launch"),
        ("CL", 430.0, "Cannon, Launch")
    ]
    
    # pi_Q values (Quality Factor) - for most resistor types
    pi_q_values = [
        ("S", 0.03, "Established reliability S level"),
        ("R", 0.1, "Established reliability R level"),
        ("P", 0.3, "Established reliability P level"),
        ("M", 1.0, "Established reliability M level"),
        ("Lower", 3.0, "Lower quality/commercial")
    ]
    
    # pi_R values (Resistance Factor) - depends on resistance value
    # Simplified version - actual MIL-HDBK has more granular ranges
    pi_r_values = [
        ("< 100K", 1.0, "Resistance < 100 kilohms"),
        ("100K - 1M", 1.1, "Resistance 100K to 1M ohms"),
        ("> 1M", 1.6, "Resistance > 1 megohm")
    ]
    
    # pi_V values (Voltage Stress Factor) for variable resistors
    pi_v_values = [
        ("< 0.8", 1.0, "Voltage ratio < 0.8"),
        ("0.8 - 0.9", 1.1, "Voltage ratio 0.8 to 0.9"),
        ("> 0.9", 1.3, "Voltage ratio > 0.9")
    ]
    
    # pi_C values (Construction Class) for certain variable resistors
    pi_c_values = [
        ("1", 1.0, "Highest quality construction"),
        ("2", 2.0, "Intermediate quality"),
        ("3", 3.0, "Commercial quality")
    ]
    
    # pi_T values (Tap Factor) for composition variable resistors
    pi_t_values = [
        ("1", 1.0, "Single tap"),
        ("2", 1.2, "Two taps"),
        ("3+", 1.5, "Three or more taps")
    ]
    
    # List of all resistor formula keys
    fixed_resistor_keys = [
        "resistor_fixed_composition",
        "resistor_fixed_film", 
        "resistor_fixed_film_power",
        "resistor_fixed_wirewound",
        "resistor_fixed_wirewound_power"
    ]
    
    variable_resistor_keys = [
        "resistor_variable_wirewound",
        "resistor_variable_wirewound_precision",
        "resistor_variable_wirewound_semiprecision",
        "resistor_variable_wirewound_power",
        "resistor_variable_composition",
        "resistor_variable_film"
    ]
    
    all_resistor_keys = fixed_resistor_keys + variable_resistor_keys + [
        "resistor_fixed_wirewound_chassis",
        "resistor_network_fixed_film",
        "resistor_thermistor"
    ]
    
    lookup_entries = []
    
    # Add pi_E for all resistor types
    for formula_key in all_resistor_keys:
        for env_code, factor_val, notes in pi_e_values:
            lookup_entries.append({
                "formula_key": formula_key,
                "factor_name": "pi_E",
                "lookup_key": "environment",
                "lookup_value": env_code,
                "factor_value": factor_val,
                "notes": notes
            })
    
    # Add pi_Q for resistors with quality grades
    for formula_key in fixed_resistor_keys + variable_resistor_keys:
        for quality_code, factor_val, notes in pi_q_values:
            lookup_entries.append({
                "formula_key": formula_key,
                "factor_name": "pi_Q",
                "lookup_key": "quality",
                "lookup_value": quality_code,
                "factor_value": factor_val,
                "notes": notes
            })
    
    # Add pi_Q for chassis mount (same values)
    for quality_code, factor_val, notes in pi_q_values:
        lookup_entries.append({
            "formula_key": "resistor_fixed_wirewound_chassis",
            "factor_name": "pi_Q",
            "lookup_key": "quality",
            "lookup_value": quality_code,
            "factor_value": factor_val,
            "notes": notes
        })
    
    # Add pi_Q for networks
    for quality_code, factor_val, notes in pi_q_values:
        lookup_entries.append({
            "formula_key": "resistor_network_fixed_film",
            "factor_name": "pi_Q",
            "lookup_key": "quality",
            "lookup_value": quality_code,
            "factor_value": factor_val,
            "notes": notes
        })
    
    # Add pi_R for fixed and variable resistors
    for formula_key in fixed_resistor_keys + variable_resistor_keys:
        for resistance_range, factor_val, notes in pi_r_values:
            lookup_entries.append({
                "formula_key": formula_key,
                "factor_name": "pi_R",
                "lookup_key": "resistance_range",
                "lookup_value": resistance_range,
                "factor_value": factor_val,
                "notes": notes
            })
    
    # Add pi_V for variable resistors
    for formula_key in variable_resistor_keys:
        for voltage_range, factor_val, notes in pi_v_values:
            lookup_entries.append({
                "formula_key": formula_key,
                "factor_name": "pi_V",
                "lookup_key": "voltage_ratio",
                "lookup_value": voltage_range,
                "factor_value": factor_val,
                "notes": notes
            })
    
    # Add pi_C for standard variable wirewound
    for construction_class, factor_val, notes in pi_c_values:
        lookup_entries.append({
            "formula_key": "resistor_variable_wirewound",
            "factor_name": "pi_C",
            "lookup_key": "construction_class",
            "lookup_value": construction_class,
            "factor_value": factor_val,
            "notes": notes
        })
    
    # Add pi_T for composition variable resistors
    for tap_count, factor_val, notes in pi_t_values:
        lookup_entries.append({
            "formula_key": "resistor_variable_composition",
            "factor_name": "pi_T",
            "lookup_key": "tap_count",
            "lookup_value": tap_count,
            "factor_value": factor_val,
            "notes": notes
        })
    
    # Insert all lookup entries
    created_count = 0
    for entry in lookup_entries:
        existing = db.query(MIL217FLookupTable).filter_by(
            formula_key=entry["formula_key"],
            factor_name=entry["factor_name"],
            lookup_value=entry["lookup_value"]
        ).first()
        
        if not existing:
            lookup = MIL217FLookupTable(**entry)
            db.add(lookup)
            created_count += 1
    
    db.commit()
    logger.info(f"Seeded {created_count} resistor lookup table entries")
    return created_count


def seed_all_resistor_data(db: Session):
    """
    Seed all resistor data: definitions, formulas, and lookup tables.
    This is the main entry point for resistor seeding.
    """
    logger.info("Starting resistor data seeding...")
    
    def_count = seed_resistor_definitions(db)
    formula_count = seed_resistor_formulas(db)
    lookup_count = seed_resistor_lookup_tables(db)
    
    logger.info(f"Resistor seeding complete:")
    logger.info(f"  - {def_count} component definitions")
    logger.info(f"  - {formula_count} formulas")
    logger.info(f"  - {lookup_count} lookup table entries")
    
    return {
        "definitions": def_count,
        "formulas": formula_count,
        "lookups": lookup_count
    }