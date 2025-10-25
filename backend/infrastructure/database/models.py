# backend/infrastructure/database/models.py

"""
SQLAlchemy ORM models for PostgreSQL database.

This file contains UNIVERSAL models used across ALL reliability standards:
- Layer 1: Circuit data (Project, Component)
- Layer 3: FMEDA results (FMEDARow, SafetyGoal, SafetyMechanism)
- System: Configuration

ARCHITECTURE PRINCIPLES:
1. Component model is 100% standard-agnostic
2. Standard-specific data lives in MongoDB
3. Timestamps only at Project level
4. fit_rate is single source of truth in PostgreSQL
5. Component grouping via type/subtype filtering, not foreign keys

NO standard-specific PostgreSQL models - all standard-specific data in MongoDB!
"""

from sqlalchemy import (
    Column, String, Float, Boolean, JSON, Text,
    ForeignKey, DateTime, Integer, Enum as SQLEnum,
    UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

# Import Base from common
from infrastructure.database.common.base import Base

# Import ComponentType enum
from domain.models.component import ComponentType


# ============================================================================
# System Configuration
# ============================================================================

class SystemConfig(Base):
    """
    System configuration for tier progression tracking.
    Single-row table (id=1 always) to track highest tier enabled.
    """
    __tablename__ = "system_config"
    
    id = Column(Integer, primary_key=True, default=1)  # Always 1
    highest_tier_enabled = Column(String(20), nullable=False, default="core")
    residual_enabled_at = Column(DateTime, nullable=True)
    latent_enabled_at = Column(DateTime, nullable=True)
    
    __table_args__ = (
        Index('idx_system_config_singleton', 'id', unique=True),
    )


# ============================================================================
# Layer 1: Universal Circuit Description (Standard-Agnostic)
# ============================================================================

class Project(Base):
    """
    Universal FMEDA project model.
    
    Works with ANY reliability standard (MIL-217F, IEC 62380, Siemens, etc.)
    Standard-specific configuration is stored in MongoDB, not here.
    
    This model ONLY contains fields that are universal across all standards.
    """
    __tablename__ = "projects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # ========================================================================
    # Universal Project Information
    # ========================================================================
    
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Which reliability standard to use. It can be null initially because the user selects in Components tab.
    reliability_standard = Column(
        String(50), 
        nullable=True,
        default=None
    )  # "MIL_HDBK_217F", "IEC_62380", etc.
    
    # ========================================================================
    # Netlist Data (Universal - all standards need circuit description)
    # ========================================================================
    
    netlist_filename = Column(String(255), nullable=True)
    subcircuits = Column(JSON, default=dict)  # {subcircuit_name: description}
    node_dependencies = Column(JSON, default=dict)  # Parsed node-component mapping
    
    # ========================================================================
    # Processing State (Universal - all projects have processing lifecycle)
    # ========================================================================
    
    status = Column(String(50), default="created")
    # Status values: "created", "netlist_parsed", "components_configured", 
    #                "processing", "completed", "error"
    
    progress = Column(Integer, default=0)  # 0-100
    current_step = Column(String(255))  # Human-readable current step
    
    # ========================================================================
    # Safety Analysis Configuration (Universal - ISO 26262 applies to all)
    # ========================================================================
    
    # AI field configuration - which fields AI should populate
    # This is universal because ISO 26262 FMEDA structure is same regardless of reliability standard
    ai_enabled_fields = Column(JSON, default=None, nullable=True)
    # Example: {
    #   "failure_cause": true,
    #   "effect_of_failure": true,
    #   "safety_mechanism_analysis": true,  # Tier 2+
    #   "latent_failure_cause": true,  # Tier 3+
    # }
    
    # ========================================================================
    # Calculated Metrics (Universal - all standards calculate FIT)
    # ========================================================================
    
    total_fit = Column(Float)  # Sum of all component FIT rates
    single_point_fit = Column(Float)  # FIT for single-point faults
    latent_fit = Column(Float)  # FIT for latent faults
    
    # ========================================================================
    # User & Organization (Universal)
    # ========================================================================
    
    created_by = Column(String(255))  # User email or ID
    organization = Column(String(255))  # Company/organization name
    
    # ========================================================================
    # Timestamps (Universal - ONLY at Project level)
    # ========================================================================
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    completed_at = Column(DateTime)  # When FMEDA processing completed
    
    # ========================================================================
    # Relationships (Universal)
    # ========================================================================
    
    components = relationship(
        "Component", 
        back_populates="project", 
        cascade="all, delete-orphan"
    )
    fmeda_rows = relationship(
        "FMEDARow", 
        back_populates="project", 
        cascade="all, delete-orphan"
    )
    safety_mechanisms = relationship(
        "SafetyMechanism", 
        back_populates="project", 
        cascade="all, delete-orphan"
    )
    safety_goals = relationship(
        "SafetyGoal", 
        back_populates="project", 
        cascade="all, delete-orphan"
    )
    
    # ========================================================================
    # Indexes
    # ========================================================================
    
    __table_args__ = (
        Index('idx_project_status', 'status'),
        Index('idx_project_created_by', 'created_by'),
        Index('idx_project_reliability_standard', 'reliability_standard'),
    )
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    def get_reliability_standard_name(self) -> str:
        """Get human-readable name, handle null"""
        if not self.reliability_standard:
            return "Not Selected"
        
        standards_map = {
            "MIL_HDBK_217F": "MIL-HDBK-217F",
            "IEC_62380": "IEC 62380"
        }
        return standards_map.get(self.reliability_standard, self.reliability_standard)
    
    def is_mil217f(self) -> bool:
        """Check if project uses MIL-HDBK-217F"""
        return self.reliability_standard == "MIL_HDBK_217F"
    
    def is_iec62380(self) -> bool:
        """Check if project uses IEC 62380"""
        return self.reliability_standard == "IEC_62380"


class Component(Base):
    """
    Universal electronic component model.
    
    This model is 100% STANDARD-AGNOSTIC. It contains ONLY:
    - Circuit topology (name, type, value, nodes)
    - Final reliability result (fit_rate)
    - User organization (subcircuit grouping)
    - Validation status
    
    Component Grouping:
    Use SQLAlchemy filtering instead of foreign keys:
    - By type: Component.type == ComponentType.RESISTOR
    - By subtype: Component.subtype == "RC_RCR"  
    - By pattern: Component.name.like('R%')
    
    Standard-specific data lives in MongoDB:
    - MIL-217F: mil217f_component_calculations
    - IEC 62380: iec62380_component_calculations (future)
    """
    __tablename__ = "components"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    
    # ========================================================================
    # Component Identification (Universal)
    # ========================================================================
    
    name = Column(String(100), nullable=False)  # R1, C1, Q1, etc.
    type = Column(SQLEnum(ComponentType), nullable=False)
    subtype = Column(String(100))  # Simple string, meaning varies by standard
    
    # ========================================================================
    # Circuit Topology (Universal)
    # ========================================================================
    
    value = Column(Float)  # Component value (Ω, F, H)
    unit = Column(String(20))  # Unit of the value
    parameters = Column(JSON, default=dict)  # SPICE parameters
    nodes = Column(JSON, default=list)  # Node connections
    
    # ========================================================================
    # User Organization (Universal)
    # ========================================================================
    
    subcircuit = Column(String(255))  # User-defined functional grouping
    subcircuit_description = Column(Text)  # Role in subcircuit
    model = Column(String(255))  # For SPICE subcircuits (X components)
    
    # ========================================================================
    # Reliability Result (Universal - SINGLE SOURCE OF TRUTH)
    # ========================================================================
    
    fit_rate = Column(Float)  # Final FIT rate
    
    # ========================================================================
    # Validation Status (Universal)
    # ========================================================================
    
    needs_attention = Column(Boolean, default=False)  # Requires user input
    validation_errors = Column(JSON, default=list)  # List of error messages
    
    # ========================================================================
    # Relationships
    # ========================================================================
    
    project = relationship("Project", back_populates="components")
    
    # ========================================================================
    # Indexes
    # ========================================================================
    
    __table_args__ = (
        UniqueConstraint('project_id', 'name'),
        Index('unique_project_name_lower', func.lower(name), unique=True),
        Index('idx_component_project', 'project_id'),
        Index('idx_component_type', 'type'),
        Index('idx_component_subtype', 'subtype'),  # For filtering by subtype
        Index('idx_component_needs_attention', 'needs_attention'),
    )


# ============================================================================
# Layer 3: Safety Analysis (ISO 26262 - Universal)
# ============================================================================

class SafetyMechanism(Base):
    """
    Safety mechanism for detecting/mitigating failures.
    
    ISO 26262 concept - universal across all reliability standards.
    """
    __tablename__ = "safety_mechanisms"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    # Relationships
    project = relationship("Project", back_populates="safety_mechanisms")
    
    __table_args__ = (
        UniqueConstraint('project_id', 'name'),
        Index('idx_safety_mechanism_project', 'project_id'),
    )


class SafetyGoal(Base):
    """
    Safety goal for the system.
    
    ISO 26262 concept - universal across all reliability standards.
    """
    __tablename__ = "safety_goals"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    # Relationships
    project = relationship("Project", back_populates="safety_goals")
    
    __table_args__ = (
        UniqueConstraint('project_id', 'name'),
        Index('idx_safety_goal_project', 'project_id'),
    )


class FMEDARow(Base):
    """
    Individual FMEDA analysis result.
    
    ISO 26262 FMEDA table - universal structure regardless of reliability standard.
    """
    __tablename__ = "fmeda_rows"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    component_id = Column(UUID(as_uuid=True), ForeignKey("components.id"), nullable=False)
    safety_goal_id = Column(UUID(as_uuid=True), ForeignKey("safety_goals.id"), nullable=False)
    
    # ========================================================================
    # Component Information (Duplicated for Performance)
    # ========================================================================
    
    component_name = Column(String(100), nullable=False)
    component_type = Column(String(50), nullable=False)
    component_subtype = Column(String(100))
    
    # ========================================================================
    # Failure Rate Data
    # ========================================================================
    
    failure_rate_fit = Column(Float, nullable=False)
    failure_mode = Column(String(255), nullable=False)
    failure_mode_distribution = Column(Float, nullable=False)
    
    # ========================================================================
    # Single-Point Fault Analysis (ISO 26262)
    # ========================================================================
    
    failure_cause = Column(Text, nullable=False)
    violates_safety_goal = Column(Boolean, default=True, nullable=False)
    effect_of_failure = Column(Text, nullable=False)
    safety_mechanism_id = Column(UUID(as_uuid=True), ForeignKey("safety_mechanisms.id"), nullable=True)
    failure_mode_coverage = Column(String(20), default="None", nullable=False)
    residual_fit = Column(Float, default=0.0, nullable=False)
    
    # ========================================================================
    # Latent Fault Analysis (ISO 26262)
    # ========================================================================
    
    latent_fault_possible = Column(Boolean, default=True, nullable=False)
    latent_failure_cause = Column(Text, nullable=True)
    latent_safety_mechanism_id = Column(UUID(as_uuid=True), ForeignKey("safety_mechanisms.id"), nullable=True)
    latent_coverage = Column(String(20), default="None", nullable=False)
    latent_fit = Column(Float, default=0.0, nullable=False)
    
    # ========================================================================
    # Additional Data
    # ========================================================================
    
    custom_columns = Column(JSON, default=dict)
    
    # ========================================================================
    # Relationships
    # ========================================================================
    
    project = relationship("Project", back_populates="fmeda_rows")
    component = relationship("Component")
    safety_goal = relationship("SafetyGoal")
    safety_mechanism = relationship(
        "SafetyMechanism",
        foreign_keys=[safety_mechanism_id],
        backref="primary_fmeda_rows"
    )
    latent_safety_mechanism = relationship(
        "SafetyMechanism",
        foreign_keys=[latent_safety_mechanism_id],
        backref="latent_fmeda_rows"
    )
    
    # ========================================================================
    # Indexes
    # ========================================================================
    
    __table_args__ = (
        Index('idx_fmeda_project', 'project_id'),
        Index('idx_fmeda_component', 'component_id'),
        Index('idx_fmeda_goal', 'safety_goal_id'),
    )


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    # System
    'Base',
    'SystemConfig',
    
    # Layer 1: Circuit Data (Universal)
    'Project',
    'Component',
    
    # Layer 3: FMEDA Analysis (ISO 26262 - Universal)
    'SafetyMechanism',
    'SafetyGoal',
    'FMEDARow',
]