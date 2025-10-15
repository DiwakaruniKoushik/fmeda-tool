# backend/infrastructure/database/mil_hdbk.py

"""
Database models specific to MIL-HDBK-217F reliability standard.
Isolated namespace - does not affect other standards.
"""

from sqlalchemy import Column, String, Float, Integer, Text, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from infrastructure.database.base import Base


class MilHdbkEnvironmentalFactor(Base):
    """
    Environmental factors (π_E) for MIL-HDBK-217F.
    Each factor represents a different operational environment with 
    associated multiplier for FIT calculations.
    
    Data from MIL-HDBK-217F Notice 1, Table 3-2.
    """
    __tablename__ = "mil_hdbk_environmental_factors"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Environment details
    environment = Column(String(100), nullable=False)  # "Ground, Benign", "Airborne, Inhabited, Cargo"
    symbol = Column(String(20), nullable=False)  # "GB", "AIC", "GF"
    description = Column(Text, nullable=False)  # Full description from standard
    
    # π_E multiplier value used in FIT calculations
    pi_e_value = Column(Float, nullable=False)
    
    # For ordering in UI dropdowns/tables
    display_order = Column(Integer, default=0, nullable=False)
    
    # Metadata
    created_at = Column(DateTime, server_default=func.now())
    
    # Relationship to project configs
    project_configs = relationship("MilHdbkProjectConfig", back_populates="environmental_factor")
    
    # Indexes for efficient queries
    __table_args__ = (
        Index('idx_mil_hdbk_env_factors_symbol', 'symbol'),
        Index('idx_mil_hdbk_env_factors_order', 'display_order'),
    )


class MilHdbkProjectConfig(Base):
    """
    MIL-HDBK-217F specific configuration for a project.
    Links a project to its selected environmental factor.
    
    This is separate from the main Project table to maintain isolation
    between different reliability standards.
    """
    __tablename__ = "mil_hdbk_project_config"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Link to main project (one-to-one relationship)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), 
                       nullable=False, unique=True)
    
    # Selected environmental factor
    environmental_factor_id = Column(UUID(as_uuid=True), 
                                    ForeignKey("mil_hdbk_environmental_factors.id"),
                                    nullable=False)
    
    # Metadata
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    
    # Relationships
    environmental_factor = relationship("MilHdbkEnvironmentalFactor", back_populates="project_configs")
    
    # Indexes
    __table_args__ = (
        Index('idx_mil_hdbk_config_project', 'project_id', unique=True),
        Index('idx_mil_hdbk_config_env_factor', 'environmental_factor_id'),
    )