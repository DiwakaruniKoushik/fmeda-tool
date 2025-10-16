# backend/infrastructure/database/models.py
# Updated Component model with nodes and failure_modes

"""
SQLAlchemy ORM models for PostgreSQL database.
Maps domain models to database tables.
"""
from sqlalchemy import (
    Column, String, Float, Boolean, JSON, Text,
    ForeignKey, DateTime, Integer, Numeric, Enum as SQLEnum,
    UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func

import uuid

# Import Base from the new base.py file
from infrastructure.database.base import Base

# Import the updated ComponentType enum with all SPICE types
from domain.models.component import ComponentType

# Add new SystemConfig table (add this class to the file)
class SystemConfig(Base):
    """
    System configuration for tier progression tracking.
    Single-row table (id=1 always) to track highest tier enabled.
    """
    __tablename__ = "system_config"
    
    id = Column(Integer, primary_key=True, default=1)  # Always 1
    highest_tier_enabled = Column(String(20), nullable=False, default="core")  # "core", "residual", "latent"
    residual_enabled_at = Column(DateTime, nullable=True)  # When Tier 2 was enabled
    latent_enabled_at = Column(DateTime, nullable=True)   # When Tier 3 was enabled
    
    __table_args__ = (
        # Ensure only one row exists
        Index('idx_system_config_singleton', 'id', unique=True),
    )


class Project(Base):
    """FMEDA analysis project."""
    __tablename__ = "projects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Configuration
    reliability_standard = Column(String(50), default="IEC_62380")
    safety_standard = Column(String(50), default="ISO_26262")
    mission_profile_id = Column(UUID(as_uuid=True), ForeignKey("mission_profiles.id"))

    component_families = relationship(
        "ComponentFamily", 
        back_populates="project", 
        cascade="all, delete-orphan"
    )

    # MIL-HDBK-217F project-level settings
    mil217f_enabled = Column(Boolean, default=False)
    mil217f_ambient_temp = Column(Numeric(5, 2), default=25.0)  # Default 25°C
    mil217f_environment = Column(String(10), default='GB')  # Default: Ground, Benign
    
    # NEW: Store original netlist filename
    netlist_filename = Column(String(255), nullable=True)  # ADD THIS LINE
    
    # Per-project AI field configuration (JSON)
    ai_enabled_fields = Column(JSON, default=None, nullable=True)
    
    # Subcircuit definitions (JSON)
    subcircuits = Column(JSON, default=dict)  # {name: description}
    
    # Processing state
    status = Column(String(50), default="created")
    progress = Column(Integer, default=0)
    current_step = Column(String(255))
    
    # Metrics
    total_fit = Column(Float)
    single_point_fit = Column(Float)
    latent_fit = Column(Float)
    
    # User information
    created_by = Column(String(255))
    organization = Column(String(255))
    
    # Timestamps (only at project level)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    completed_at = Column(DateTime)
    
    # Node dependencies (store the parsed netlist node-component mapping)
    node_dependencies = Column(JSON, default=dict)
    
    # Relationships
    components = relationship("Component", back_populates="project", cascade="all, delete-orphan")
    fmeda_rows = relationship("FMEDARow", back_populates="project", cascade="all, delete-orphan")
    safety_mechanisms = relationship("SafetyMechanism", back_populates="project", cascade="all, delete-orphan")
    safety_goals = relationship("SafetyGoal", back_populates="project", cascade="all, delete-orphan")
    mission_profile = relationship("MissionProfile", back_populates="projects")
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_project_status', 'status'),
        Index('idx_project_created_by', 'created_by'),
    )


class Component(Base):
    """Electronic component from netlist."""
    __tablename__ = "components"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    
    # Component identification
    name = Column(String(100), nullable=False)  # R1, C1, etc.
    type = Column(SQLEnum(ComponentType), nullable=False)
    subtype = Column(String(100))  # Store as string for flexibility
    subcircuit = Column(String(255))  # Name of subcircuit if applicable
    subcircuit_description = Column(Text)  # Description of subcircuit
    model = Column(String(255))  # NEW: For subcircuits - model name
    
    # Electrical properties
    value = Column(Float)
    unit = Column(String(20))
    parameters = Column(JSON, default=dict)
    
    # Node connections - CHANGED from connections to nodes
    nodes = Column(JSON, default=list)  # List of node names this component connects to
    
    # Reliability data
    fit_rate = Column(Float)
    delta_tj = Column(Float)  # Junction temperature rise (for transistors)
    
    # Failure modes - ADDED as JSON field for MVP
    failure_modes = Column(JSON, default=dict)  # {failure_mode: distribution_percentage}
    
    # Validation
    needs_attention = Column(Boolean, default=False)
    validation_errors = Column(JSON, default=list)
    
    # Component family membership (for batch operations)
    family_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("component_families.id"),
        nullable=True
    )

    # MIL-HDBK-217F component-level data
    mil217f_subtype_override_id = Column(
        UUID(as_uuid=True),
        ForeignKey("mil217f_component_definitions.id"),
        nullable=True
    )
    mil217f_operating_power = Column(Numeric(10, 6), nullable=True)  # Watts
    mil217f_operating_voltage = Column(Numeric(10, 6), nullable=True)  # Volts
    mil217f_junction_temp = Column(Numeric(5, 2), nullable=True)  # °C - For transistors
    mil217f_hotspot_temp = Column(Numeric(5, 2), nullable=True)  # °C - For inductors
    mil217f_manual_fit = Column(Numeric(15, 6), nullable=True)  # User override FIT
    mil217f_calculated_fit = Column(Numeric(15, 6), nullable=True)  # System calculated FIT
    mil217f_calculation_timestamp = Column(DateTime, nullable=True)
    
    # No timestamps at component level
    
    # Relationships
    project = relationship("Project", back_populates="components")
    
    family = relationship("ComponentFamily", back_populates="components")
    mil217f_subtype_override = relationship("MIL217FComponentDefinition")
    
    # Unique constraint on project + name
    __table_args__ = (
        UniqueConstraint('project_id', 'name'),
        Index('idx_component_type', 'type'),
        Index('idx_component_needs_attention', 'needs_attention'),
        Index('idx_component_family', 'family_id')
    )


class ComponentFailureMode(Base):
    """DEPRECATED - Keeping for future use when we move away from JSON storage.
    Currently failure modes are stored as JSON in Component.failure_modes field."""
    __tablename__ = "component_failure_modes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    component_id = Column(UUID(as_uuid=True), ForeignKey("components.id"), nullable=False)
    
    # Failure mode data
    mode = Column(String(255), nullable=False)
    distribution = Column(Float, nullable=False)  # Percentage 0-100
    description = Column(Text)
    
    # AI-reasoned fields
    cause = Column(Text)
    effect = Column(Text)
    violates_safety_goal = Column(Boolean, default=True)
    
    # Source
    source = Column(String(50), default="IEC_62380")
    
    # No timestamps
    
    __table_args__ = (
        UniqueConstraint('component_id', 'mode'),
    )


class SafetyMechanism(Base):
    """Project-specific safety mechanisms."""
    __tablename__ = "safety_mechanisms"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    
    # Safety mechanism fields
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    # Relationships
    project = relationship("Project", back_populates="safety_mechanisms")
    
    __table_args__ = (
        UniqueConstraint('project_id', 'name'),
    )


class SafetyGoal(Base):
    """Safety goals for the project."""
    __tablename__ = "safety_goals"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    # Removed: asil_level, critical_components, critical_subcircuits
    # AI will determine criticality from descriptions
    
    # No timestamps
    
    # Relationships
    project = relationship("Project", back_populates="safety_goals")
    
    __table_args__ = (
        UniqueConstraint('project_id', 'name'),
    )


class FMEDARow(Base):
    """Individual FMEDA analysis results."""
    __tablename__ = "fmeda_rows"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    component_id = Column(UUID(as_uuid=True), ForeignKey("components.id"), nullable=False)
    safety_goal_id = Column(UUID(as_uuid=True), ForeignKey("safety_goals.id"), nullable=False)
    
    # Component information (duplicated for query performance)
    component_name = Column(String(100), nullable=False)
    component_type = Column(String(50), nullable=False)
    component_subtype = Column(String(100))
    
    # Failure rate data
    failure_rate_fit = Column(Float, nullable=False)
    failure_mode = Column(String(255), nullable=False)
    failure_mode_distribution = Column(Float, nullable=False)
    
    # Single-point fault analysis
    failure_cause = Column(Text, nullable=False)
    violates_safety_goal = Column(Boolean, default=True, nullable=False)
    effect_of_failure = Column(Text, nullable=False)
    safety_mechanism_id = Column(UUID(as_uuid=True), ForeignKey("safety_mechanisms.id"), nullable=True)
    failure_mode_coverage = Column(String(20), default="None", nullable=False)
    residual_fit = Column(Float, default=0.0, nullable=False)
    
    # Latent fault analysis
    latent_fault_possible = Column(Boolean, default=True, nullable=False)
    latent_failure_cause = Column(Text, nullable=True)
    latent_safety_mechanism_id = Column(UUID(as_uuid=True), ForeignKey("safety_mechanisms.id"), nullable=True)
    latent_coverage = Column(String(20), default="None", nullable=False)
    latent_fit = Column(Float, default=0.0, nullable=False)
    
    # Additional columns
    custom_columns = Column(JSON, default=dict)
    
    # Relationships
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
    
    __table_args__ = (
        Index('idx_fmeda_project', 'project_id'),
        Index('idx_fmeda_component', 'component_id'),
        Index('idx_fmeda_goal', 'safety_goal_id'),
    )


class MissionProfile(Base):
    """Mission profiles for reliability calculations."""
    __tablename__ = "mission_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text)
    category = Column(String(50), default="automotive")  # automotive, custom, etc.
    
    # Mission phases (stored as JSON)
    phases = Column(JSON, nullable=False)
    
    # Removed: lifetime_years, operating_hours_per_year, reference
    
    # Standard compliance
    standard = Column(String(50), default="IEC_62380")
    
    # Flag to distinguish predefined vs user-created
    is_custom = Column(Boolean, default=False)
    
    # Removed: created_by, created_at, updated_at
    
    # Relationships
    projects = relationship("Project", back_populates="mission_profile")


class IEC62380Parameters(Base):
    """IEC 62380 standard parameters for FIT calculations."""
    __tablename__ = "iec_parameters"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    component_type = Column(String(50), nullable=False)
    component_subtype = Column(String(100), nullable=False)
    parameter_name = Column(String(100), nullable=False)
    parameter_value = Column(JSON, nullable=False)  # Can store formulas or values
    description = Column(Text)
    unit = Column(String(50))
    
    # No timestamps
    
    __table_args__ = (
        UniqueConstraint('component_type', 'component_subtype', 'parameter_name'),
        Index('idx_iec_component', 'component_type', 'component_subtype'),
    )


class FailureModeLibrary(Base):
    """Library of failure modes and distributions from IEC 62380."""
    __tablename__ = "failure_mode_library"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    component_type = Column(String(50), nullable=False)
    component_subtype = Column(String(100))
    failure_mode = Column(String(255), nullable=False)
    distribution_percentage = Column(Float, nullable=False)
    description = Column(Text)
    source = Column(String(50), default="IEC_62380")
    
    # No timestamps
    
    __table_args__ = (
        UniqueConstraint('component_type', 'component_subtype', 'failure_mode'),
        Index('idx_failure_mode_component', 'component_type', 'component_subtype'),
    )