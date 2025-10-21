# backend/infrastructure/database/mil217f/seeds/resistor_styles.py

"""
Seed MongoDB with MIL-HDBK-217F resistor styles.

This populates the mil217f_styles collection with calculation pipelines
for all resistor types.

Reference: MIL-HDBK-217F Notice 1, Section 9 - Resistors
"""

from infrastructure.database.common.mongo_connection import get_mongo_db_sync
from infrastructure.database.mil217f.schemas import CollectionNames
import logging

logger = logging.getLogger(__name__)


def seed_rc_rcr_style(db):
    """
    RC/RCR: Fixed, Composition (Insulated)
    Section 9.1
    λp = λb × πR × πQ × πE
    
    Note: Both RC and RCR style codes use the same calculation
    """
    style = {
        "style_code": "RC_RCR",  # Combined style code
        "component_type": "Resistor",
        "section": "9.1",
        "description": "Fixed, Composition (Insulated)",
        "specification": "MIL-R-39008",
        "alternate_codes": ["RC", "RCR"],  # Both are valid
        
        "required_user_inputs": [
            {
                "name": "operating_temperature",
                "symbol": "T",
                "type": "float",
                "unit": "°C",
                "min": None,
                "max": None,
                "description": "Ambient operating temperature",
                "help_text": "From thermal analysis or estimate as ambient temperature",
                "source": "user"
            },
            {
                "name": "operating_power",
                "symbol": "P_op",
                "type": "float",
                "unit": "W",
                "min": 0,
                "max": None,
                "description": "Operating power (actual dissipation)",
                "help_text": "Power dissipated during operation",
                "source": "user"
            },
            {
                "name": "rated_power",
                "symbol": "P_rated",
                "type": "float",
                "unit": "W",
                "min": 0,
                "max": None,
                "description": "Rated power at reference temperature",
                "help_text": "From datasheet (typically at 25°C or 70°C)",
                "source": "user"
            },
            {
                "name": "resistance_value",
                "symbol": "R",
                "type": "float",
                "unit": "Ω",
                "min": 0,
                "max": None,
                "description": "Resistance value in ohms",
                "help_text": "Automatically from netlist",
                "source": "netlist"
            },
            {
                "name": "quality",
                "symbol": "quality",
                "type": "string",
                "description": "Quality grade",
                "help_text": "S/R/P/M for ER parts, or Lower for commercial",
                "source": "project_or_user"
            },
            {
                "name": "environment",
                "symbol": "environment",
                "type": "string",
                "description": "Environmental factor",
                "help_text": "GB, GF, GM, etc. - from project configuration",
                "source": "project"
            }
        ],
        
        "calculation_pipeline": [
            {
                "step": 1,
                "name": "power_stress_ratio",
                "type": "equation",
                "formula": "P_op / P_rated",
                "inputs": ["P_op", "P_rated"],
                "output": "S",
                "description": "Calculate power stress ratio (operating/rated)"
            },
            {
                "step": 2,
                "name": "lambda_b",
                "type": "equation",
                "formula": "4.5e-9 * exp(12 * ((T + 273) / 343)) * exp((S / 0.6) * ((T + 273) / 273))",
                "inputs": ["S", "T"],
                "output": "lambda_b",
                "description": "Base failure rate per MIL-HDBK-217F Section 9.1"
            },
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
                "description": "Resistance factor πR from Table 9.1-2"
            },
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
                "description": "Quality factor πQ from Table 9.1-3"
            },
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
                "description": "Environmental factor πE from Table 9.1-4"
            },
            {
                "step": 6,
                "name": "final_fit",
                "type": "equation",
                "formula": "lambda_b * pi_R * pi_Q * pi_E",
                "inputs": ["lambda_b", "pi_R", "pi_Q", "pi_E"],
                "output": "fit_rate",
                "description": "Calculate final part failure rate"
            }
        ],
        
        "unsupported_environments": [],  # RC/RCR supports all environments
        "quality_grades": ["S", "R", "P", "M", "MIL-R-11", "Lower"],
        "formula_description": "λp = λb × πR × πQ × πE",
        "notes": "Most common composition resistor type, insulated construction. Both RC and RCR codes valid."
    }
    
    # Insert or update
    db[CollectionNames.STYLES].update_one(
        {"style_code": "RC_RCR"},
        {"$set": style},
        upsert=True
    )
    logger.info("✓ Seeded RC/RCR style")


def seed_rl_rlr_style(db):
    """
    RL/RLR: Fixed, Film (MIL-R-22684 and MIL-R-39017)
    Section 9.2
    λp = λb × πR × πQ × πE
    
    Uses first base failure rate equation
    """
    style = {
        "style_code": "RL_RLR",
        "component_type": "Resistor",
        "section": "9.2",
        "description": "Fixed, Film (RL: MIL-R-22684, RLR: MIL-R-39017)",
        "specification": "MIL-R-22684 / MIL-R-39017",
        "alternate_codes": ["RL", "RLR"],
        
        "required_user_inputs": [
            {
                "name": "operating_temperature",
                "symbol": "T",
                "type": "float",
                "unit": "°C",
                "min": None,
                "max": None,
                "description": "Ambient operating temperature",
                "help_text": "From thermal analysis",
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
                "help_text": "Actual power dissipation",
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
                "help_text": "S/R/P/M/MIL-R-22684/Lower",
                "source": "project_or_user"
            },
            {
                "name": "environment",
                "symbol": "environment",
                "type": "string",
                "description": "Environmental factor",
                "help_text": "From project",
                "source": "project"
            }
        ],
        
        "calculation_pipeline": [
            {
                "step": 1,
                "name": "power_stress_ratio",
                "type": "equation",
                "formula": "P_op / P_rated",
                "inputs": ["P_op", "P_rated"],
                "output": "S",
                "description": "Power stress ratio"
            },
            {
                "step": 2,
                "name": "lambda_b",
                "type": "equation",
                "formula": "3.25e-4 * exp(((T + 273) / 343) ** 3) * exp(S * ((T + 273) / 273))",
                "inputs": ["S", "T"],
                "output": "lambda_b",
                "description": "Base failure rate for RL/RLR (MIL-R-22684/39017)"
            },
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
                "description": "Resistance factor πR"
            },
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
                    "MIL-R-22684": 5.0,
                    "Lower": 15
                },
                "description": "Quality factor πQ"
            },
            {
                "step": 5,
                "name": "pi_E",
                "type": "lookup_discrete",
                "input": "environment",
                "output": "pi_E",
                "lookup_table": {
                    "GB": 1.0,
                    "GF": 2.0,
                    "GM": 8.0,
                    "NS": 4.0,
                    "NU": 14,
                    "AIC": 4.0,
                    "AIF": 8.0,
                    "AUC": 10,
                    "AUF": 18,
                    "ARW": 19,
                    "SF": 0.20,
                    "MF": 10,
                    "ML": 28,
                    "CL": 510
                },
                "description": "Environmental factor πE"
            },
            {
                "step": 6,
                "name": "final_fit",
                "type": "equation",
                "formula": "lambda_b * pi_R * pi_Q * pi_E",
                "inputs": ["lambda_b", "pi_R", "pi_Q", "pi_E"],
                "output": "fit_rate",
                "description": "Final FIT rate"
            }
        ],
        
        "unsupported_environments": [],
        "quality_grades": ["S", "R", "P", "M", "MIL-R-22684", "Lower"],
        "formula_description": "λp = λb × πR × πQ × πE",
        "notes": "Film resistors - RL (MIL-R-22684) or RLR (MIL-R-39017)"
    }
    
    db[CollectionNames.STYLES].update_one(
        {"style_code": "RL_RLR"},
        {"$set": style},
        upsert=True
    )
    logger.info("✓ Seeded RL/RLR style")


def seed_rn_style(db):
    """
    RN/RNR/RNC: Fixed, Film (MIL-R-10509 and MIL-R-55182)
    Section 9.2
    λp = λb × πR × πQ × πE
    
    Uses second base failure rate equation
    """
    style = {
        "style_code": "RN",
        "component_type": "Resistor",
        "section": "9.2",
        "description": "Fixed, Film (RN: MIL-R-10509/55182)",
        "specification": "MIL-R-10509 / MIL-R-55182",
        "alternate_codes": ["RN", "RNR", "RNC"],
        
        "required_user_inputs": [
            {
                "name": "operating_temperature",
                "symbol": "T",
                "type": "float",
                "unit": "°C",
                "min": None,
                "max": None,
                "description": "Ambient operating temperature",
                "help_text": "From thermal analysis",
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
                "help_text": "Actual power dissipation",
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
                "help_text": "S/R/P/M/MIL-R-10509/Lower",
                "source": "project_or_user"
            },
            {
                "name": "environment",
                "symbol": "environment",
                "type": "string",
                "description": "Environmental factor",
                "help_text": "From project",
                "source": "project"
            }
        ],
        
        "calculation_pipeline": [
            {
                "step": 1,
                "name": "power_stress_ratio",
                "type": "equation",
                "formula": "P_op / P_rated",
                "inputs": ["P_op", "P_rated"],
                "output": "S",
                "description": "Power stress ratio"
            },
            {
                "step": 2,
                "name": "lambda_b",
                "type": "equation",
                "formula": "5e-5 * exp(3.5 * ((T + 273) / 398)) * exp(S * ((T + 273) / 273))",
                "inputs": ["S", "T"],
                "output": "lambda_b",
                "description": "Base failure rate for RN (MIL-R-10509/55182)"
            },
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
                "description": "Resistance factor πR"
            },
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
                    "MIL-R-10509": 5.0,
                    "Lower": 15
                },
                "description": "Quality factor πQ"
            },
            {
                "step": 5,
                "name": "pi_E",
                "type": "lookup_discrete",
                "input": "environment",
                "output": "pi_E",
                "lookup_table": {
                    "GB": 1.0,
                    "GF": 2.0,
                    "GM": 8.0,
                    "NS": 4.0,
                    "NU": 14,
                    "AIC": 4.0,
                    "AIF": 8.0,
                    "AUC": 10,
                    "AUF": 18,
                    "ARW": 19,
                    "SF": 0.20,
                    "MF": 10,
                    "ML": 28,
                    "CL": 510
                },
                "description": "Environmental factor πE"
            },
            {
                "step": 6,
                "name": "final_fit",
                "type": "equation",
                "formula": "lambda_b * pi_R * pi_Q * pi_E",
                "inputs": ["lambda_b", "pi_R", "pi_Q", "pi_E"],
                "output": "fit_rate",
                "description": "Final FIT rate"
            }
        ],
        
        "unsupported_environments": [],
        "quality_grades": ["S", "R", "P", "M", "MIL-R-10509", "Lower"],
        "formula_description": "λp = λb × πR × πQ × πE",
        "notes": "Film resistors - RN (R, C, or N designator) per MIL-R-10509 or MIL-R-55182"
    }
    
    db[CollectionNames.STYLES].update_one(
        {"style_code": "RN"},
        {"$set": style},
        upsert=True
    )
    logger.info("✓ Seeded RN style")


def seed_all_resistor_styles(db):
    """
    Seed all resistor styles to MongoDB.
    
    Currently seeding 3 styles:
    - RC/RCR: Fixed Composition (both codes)
    - RL/RLR: Fixed Film (MIL-R-22684/39017)
    - RN: Fixed Film (MIL-R-10509/55182)
    
    Future: Add remaining 12 resistor styles
    """
    logger.info("Seeding resistor styles to MongoDB...")
    
    seed_rc_rcr_style(db)
    seed_rl_rlr_style(db)
    seed_rn_style(db)
    
    # Count total styles
    count = db[CollectionNames.STYLES].count_documents({"component_type": "Resistor"})
    logger.info(f"✓ Total resistor styles in MongoDB: {count}")
    
    return count


def main():
    """Run seeding as standalone script"""
    import sys
    sys.path.append('.')  # Add backend to path
    
    from config.settings import settings
    
    logger.info(f"Connecting to MongoDB: {settings.mongodb_database}")
    
    db = get_mongo_db_sync()
    
    # Seed resistors
    count = seed_all_resistor_styles(db)
    
    logger.info(f"\n✓ MongoDB seeding complete: {count} resistor styles")
    
    # Show what was seeded
    styles = list(db[CollectionNames.STYLES].find({"component_type": "Resistor"}))
    print("\nSeeded Styles:")
    print("=" * 70)
    for style in styles:
        print(f"  {style['style_code']:15s} - {style['description']}")
        print(f"  {'':15s}   Section {style['section']}, {len(style['calculation_pipeline'])} steps")
        print(f"  {'':15s}   Spec: {style['specification']}")
    print("=" * 70)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()