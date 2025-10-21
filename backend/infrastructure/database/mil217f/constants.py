# backend/infrastructure/database/mil217f/constants.py

"""
MIL-HDBK-217F Constants and Reference Data

Static reference data specific to MIL-HDBK-217F standard.
Contains environment definitions, quality grade explanations, etc.

IMPORTANT: π_E values are NOT included here because they vary by component style!
π_E values are stored in MongoDB within each style's calculation pipeline.

Reference: MIL-HDBK-217F Notice 1
"""

from typing import List, Dict, Any


# ============================================================================
# Environmental Factors Reference (Table 3-2)
# ============================================================================
# NO π_E values - those are component-style-specific and stored in MongoDB!

MIL217F_ENVIRONMENTS: List[Dict[str, Any]] = [
    {
        "symbol": "GB",
        "name": "Ground, Benign",
        "description": "Nonmobile, temperature and humidity controlled environments readily accessible to maintenance; includes laboratory instruments and test equipment, medical electronic equipment, business and scientific computer complexes.",
        "category": "Ground",
        "display_order": 1
    },
    {
        "symbol": "GF",
        "name": "Ground, Fixed",
        "description": "Moderately controlled environments such as installation in permanent racks with adequate cooling air; includes permanent installation of air traffic control radar and communications facilities.",
        "category": "Ground",
        "display_order": 2
    },
    {
        "symbol": "GM",
        "name": "Ground, Mobile",
        "description": "Equipment installed on wheeled or tracked vehicles; includes tactical missile ground support equipment, mobile communication equipment, tactical fire direction systems.",
        "category": "Ground",
        "display_order": 3
    },
    {
        "symbol": "NS",
        "name": "Naval, Sheltered",
        "description": "Includes sheltered or below deck conditions on surface ships and equipment installed in submarines.",
        "category": "Naval",
        "display_order": 4
    },
    {
        "symbol": "NU",
        "name": "Naval, Unsheltered",
        "description": "Unprotected surface shipborne equipment exposed to weather conditions and equipment immersed in salt water.",
        "category": "Naval",
        "display_order": 5
    },
    {
        "symbol": "AIC",
        "name": "Airborne, Inhabited, Cargo",
        "description": "Conditions in cargo compartments which can be occupied by aircrew. Minimal environmental extremes. Examples: C130, C5, B52.",
        "category": "Airborne",
        "display_order": 6
    },
    {
        "symbol": "AIF",
        "name": "Airborne, Inhabited, Fighter",
        "description": "Same as AIC but on high performance aircraft. Examples: F15, F16, F/A-18.",
        "category": "Airborne",
        "display_order": 7
    },
    {
        "symbol": "AUC",
        "name": "Airborne, Uninhabited, Cargo",
        "description": "Environmentally uncontrolled areas which cannot be inhabited during flight. Severe environmental extremes.",
        "category": "Airborne",
        "display_order": 8
    },
    {
        "symbol": "AUF",
        "name": "Airborne, Uninhabited, Fighter",
        "description": "Same as AUC but on high performance fighters. Examples: F15, F16, F111.",
        "category": "Airborne",
        "display_order": 9
    },
    {
        "symbol": "ARW",
        "name": "Airborne, Rotary Winged",
        "description": "Equipment installed on helicopters. Applies to both internal and external equipment.",
        "category": "Airborne",
        "display_order": 10
    },
    {
        "symbol": "SF",
        "name": "Space, Flight",
        "description": "Earth orbital. Vehicle neither under powered flight nor in atmospheric reentry. Includes satellites and shuttles.",
        "category": "Space",
        "display_order": 11
    },
    {
        "symbol": "MF",
        "name": "Missile, Flight",
        "description": "Powered flight of air breathing missiles, cruise missiles, and unpowered free flight.",
        "category": "Missile",
        "display_order": 12
    },
    {
        "symbol": "ML",
        "name": "Missile, Launch",
        "description": "Severe conditions during missile launch (air, ground, sea), space vehicle boost, and vehicle reentry/landing.",
        "category": "Missile",
        "display_order": 13
    },
    {
        "symbol": "CL",
        "name": "Cannon, Launch",
        "description": "Extremely severe conditions related to cannon launching of 155mm and 5 inch guided projectiles.",
        "category": "Cannon",
        "display_order": 14
    }
]


def get_environment_by_symbol(symbol: str) -> Dict[str, Any]:
    """
    Get environment details by symbol.
    
    Args:
        symbol: Environment symbol (e.g., "GB", "GF")
    
    Returns:
        Environment dict or None if not found
    """
    return next((env for env in MIL217F_ENVIRONMENTS if env['symbol'] == symbol), None)


def get_environments_by_category(category: str = None) -> List[Dict[str, Any]]:
    """
    Get environments, optionally filtered by category.
    
    Args:
        category: Optional category filter ("Ground", "Naval", "Airborne", etc.)
    
    Returns:
        List of environment dicts
    """
    if category:
        return [env for env in MIL217F_ENVIRONMENTS if env['category'] == category]
    return MIL217F_ENVIRONMENTS


def get_environment_symbols() -> List[str]:
    """
    Get list of all environment symbols.
    
    Returns:
        List of symbols: ["GB", "GF", "GM", ...]
    """
    return [env['symbol'] for env in MIL217F_ENVIRONMENTS]


def validate_environment(symbol: str) -> bool:
    """
    Check if environment symbol is valid.
    
    Args:
        symbol: Environment symbol to validate
    
    Returns:
        True if valid, False otherwise
    """
    return symbol in get_environment_symbols()


# ============================================================================
# Quality Grade Reference
# ============================================================================

QUALITY_GRADES_REFERENCE = {
    "MIL-SPEC": {
        "name": "MIL-SPEC",
        "description": "Meeting MIL specifications.",
        "availability": "Most common for MIL-SPEC parts"
    },
    "Lower": {
        "name": "Lower (Commercial)",
        "description": "Commercial grade, waived requirements. Most conservative estimate.",
        "availability": "Default for commercial off-the-shelf (COTS) parts"
    }
}


def get_quality_grade_info(grade: str) -> Dict[str, Any]:
    """Get explanation for a quality grade"""
    return QUALITY_GRADES_REFERENCE.get(grade, {
        "name": grade,
        "description": "MIL-SPEC specific grade",
        "availability": "Check component specification"
    })