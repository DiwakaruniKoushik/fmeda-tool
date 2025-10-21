# backend/infrastructure/database/common/base.py

"""
SQLAlchemy declarative base for all models.
Imported by all model files to avoid circular imports.
"""

from sqlalchemy.orm import declarative_base

Base = declarative_base()