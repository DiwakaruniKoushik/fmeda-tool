# backend/infrastructure/database/mil217f/__init__.py

"""
MIL-HDBK-217F database package.

Contains:
- MongoDB schemas (TypedDicts)
- Reference constants (environments, quality grades)
- Seed data scripts

NOTE: No PostgreSQL models needed for MIL-217F.
Component grouping is done by filtering Component.type or Component.subtype.
"""

from infrastructure.database.mil217f.schemas import (
    MIL217FStyle,
    MIL217FComponentCalculation,
    MIL217FProjectConfig,
    CollectionNames
)

from infrastructure.database.mil217f.constants import (
    MIL217F_ENVIRONMENTS,
    QUALITY_GRADES_REFERENCE,
    get_environment_by_symbol,
    get_environments_by_category,
    get_environment_symbols,
    validate_environment,
    get_quality_grade_info
)

__all__ = [
    # MongoDB Schemas
    'MIL217FStyle',
    'MIL217FComponentCalculation',
    'MIL217FProjectConfig',
    'CollectionNames',
    
    # Constants
    'MIL217F_ENVIRONMENTS',
    'QUALITY_GRADES_REFERENCE',
    'get_environment_by_symbol',
    'get_environments_by_category',
    'get_environment_symbols',
    'validate_environment',
    'get_quality_grade_info',
]