# backend/infrastructure/database/common/__init__.py

"""
Common database infrastructure shared across all reliability standards.

Contains:
- Database connections (PostgreSQL, MongoDB)
- Base SQLAlchemy setup
"""

from infrastructure.database.common.base import Base
from infrastructure.database.common.connection import db_manager, get_db
from infrastructure.database.common.mongo_connection import mongo_manager, get_mongo_db, get_mongo_db_sync

__all__ = [
    'Base',
    'db_manager',
    'get_db',
    'mongo_manager',
    'get_mongo_db',
    'get_mongo_db_sync',
]