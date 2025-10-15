# backend/infrastructure/database/seeds/mil_hdbk_environmental_factors.py

"""
Seed script to populate MIL-HDBK-217F environmental factors.
Data from MIL-HDBK-217F Notice 1, Table 3-2.

Run this script once to populate the database with initial data.
"""

from sqlalchemy.orm import Session
from infrastructure.database.mil_hdbk import MilHdbkEnvironmentalFactor
import uuid
import logging

logger = logging.getLogger(__name__)


def get_mil_hdbk_environmental_factors_data():
    """
    Return the complete list of MIL-HDBK-217F environmental factors.
    Data from Table 3-2: Environmental Symbol and Description.
    """
    return [
        {
            "environment": "Ground, Benign",
            "symbol": "GB",
            "description": "Nonmobile, temperature and humidity controlled environments readily accessible to maintenance; includes laboratory instruments and test equipment, medical electronic equipment, business and scientific computer complexes, and missiles and support equipment in ground silos.",
            "pi_e_value": 1.0,
            "display_order": 1
        },
        {
            "environment": "Ground, Fixed",
            "symbol": "GF",
            "description": "Moderately controlled environments such as installation in permanent racks with adequate cooling air and possible installation in unheated buildings; includes permanent installation of air traffic control radar and communications facilities.",
            "pi_e_value": 2.0,
            "display_order": 2
        },
        {
            "environment": "Ground, Mobile",
            "symbol": "GM",
            "description": "Equipment installed on wheeled or tracked vehicles and equipment manually transported; includes tactical missile ground support equipment, mobile communication equipment, tactical fire direction systems, handheld communications equipment, laser designations and range finders.",
            "pi_e_value": 5.0,
            "display_order": 3
        },
        {
            "environment": "Naval, Sheltered",
            "symbol": "NS",
            "description": "Includes sheltered or below deck conditions on surface ships and equipment installed in submarines.",
            "pi_e_value": 4.0,
            "display_order": 4
        },
        {
            "environment": "Naval, Unsheltered",
            "symbol": "NU",
            "description": "Unprotected surface shipborne equipment exposed to weather conditions and equipment immersed in salt water. Includes sonar equipment and equipment installed on hydrofoil vessels.",
            "pi_e_value": 6.0,
            "display_order": 5
        },
        {
            "environment": "Airborne, Inhabited, Cargo",
            "symbol": "AIC",
            "description": "Typical conditions in cargo compartments which can be occupied by an aircrew. Environment extremes of pressure, temperature, shock and vibration are minimal. Examples include long mission aircraft such as the C130, C5, B52, and C141. This category also applies to inhabited areas in lower performance smaller aircraft such as the T38.",
            "pi_e_value": 4.0,
            "display_order": 6
        },
        {
            "environment": "Airborne, Inhabited, Fighter",
            "symbol": "AIF",
            "description": "Same as AIC but installed on high performance aircraft such as fighters and interceptors. Examples include the F15, F16, F111, F/A 18 and A10 aircraft.",
            "pi_e_value": 5.0,
            "display_order": 7
        },
        {
            "environment": "Airborne, Uninhabited, Cargo",
            "symbol": "AUC",
            "description": "Environmentally uncontrolled areas which cannot be inhabited by an aircrew during flight. Environmental extremes of pressure, temperature and shock may be severe. Examples include uninhabited areas of long mission aircraft such as the C130, C5, B52 and C141. This category also applies to uninhabited area of lower performance smaller aircraft such as the T38.",
            "pi_e_value": 5.0,
            "display_order": 8
        },
        {
            "environment": "Airborne, Uninhabited, Fighter",
            "symbol": "AUF",
            "description": "Same as AUC but installed on high performance aircraft such as fighters and interceptors. Examples include the F15, F16, F111 and A10 aircraft.",
            "pi_e_value": 6.0,
            "display_order": 9
        },
        {
            "environment": "Airborne, Rotary Winged",
            "symbol": "ARW",
            "description": "Equipment installed on helicopters. Applies to both internally and externally mounted equipment such as laser designators, fire control systems, and communications equipment.",
            "pi_e_value": 9.0,
            "display_order": 10
        },
        {
            "environment": "Space, Flight",
            "symbol": "SF",
            "description": "Earth orbital. Approaches benign ground conditions. Vehicle neither under powered flight nor in atmospheric reentry; includes satellites and shuttles.",
            "pi_e_value": 0.5,
            "display_order": 11
        },
        {
            "environment": "Missile, Flight",
            "symbol": "MF",
            "description": "Conditions related to powered flight of air breathing missiles, cruise missiles, and missiles in unpowered free flight.",
            "pi_e_value": 12.0,
            "display_order": 12
        },
        {
            "environment": "Missile, Launch",
            "symbol": "ML",
            "description": "Severe conditions related to missile launch (air, ground and sea), space vehicle boost into orbit, and vehicle re-entry and landing by parachute. Also applies to solid rocket motor propulsion powered flight, and torpedo and missile launch from submarines.",
            "pi_e_value": 13.0,
            "display_order": 13
        },
        {
            "environment": "Cannon, Launch",
            "symbol": "CL",
            "description": "Extremely severe conditions related to cannon launching of 155 mm. and 5 inch guided projectiles. Conditions apply to the projectile from launch to target impact.",
            "pi_e_value": 24.0,
            "display_order": 14
        }
    ]


def seed_mil_hdbk_environmental_factors(db: Session) -> None:
    """
    Populate the database with MIL-HDBK-217F environmental factors.
    
    Args:
        db: Database session
    """
    logger.info("Seeding MIL-HDBK-217F environmental factors...")
    
    # Check if data already exists
    existing_count = db.query(MilHdbkEnvironmentalFactor).count()
    if existing_count > 0:
        logger.info(f"MIL-HDBK-217F environmental factors already exist ({existing_count} records). Skipping seed.")
        return
    
    # Get factor data
    factors_data = get_mil_hdbk_environmental_factors_data()
    
    # Insert all factors
    for factor_data in factors_data:
        factor = MilHdbkEnvironmentalFactor(
            id=uuid.uuid4(),
            environment=factor_data["environment"],
            symbol=factor_data["symbol"],
            description=factor_data["description"],
            pi_e_value=factor_data["pi_e_value"],
            display_order=factor_data["display_order"]
        )
        db.add(factor)
    
    db.commit()
    logger.info(f"Successfully seeded {len(factors_data)} MIL-HDBK-217F environmental factors")


def run_seed(db_session: Session = None) -> None:
    """
    Main function to run the seed script.
    Can be called from main.py on startup or run independently.
    
    Args:
        db_session: Optional database session. If not provided, creates one.
    """
    if db_session:
        seed_mil_hdbk_environmental_factors(db_session)
    else:
        from infrastructure.database.connection import db_manager
        session = db_manager.SessionLocal()
        try:
            seed_mil_hdbk_environmental_factors(session)
        except Exception as e:
            logger.error(f"Error seeding MIL-HDBK-217F environmental factors: {e}")
            session.rollback()
            raise
        finally:
            session.close()


if __name__ == "__main__":
    # Run seed script directly
    run_seed()