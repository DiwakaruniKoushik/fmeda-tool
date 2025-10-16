# backend/infrastructure/database/mil217f_models.py

"""
SQLAlchemy ORM models for MIL-HDBK-217F reliability calculations.
These models are completely separate from IEC 62380 to prevent cross-contamination.
"""

from sqlalchemy import (
    Column, String, Float, Integer, JSON, Text,
    ForeignKey, DateTime, Index, Numeric, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from infrastructure.database.base import Base


class ComponentFamily(Base):
    """
    Component family grouping for batch operations.
    Components with similar patterns (e.g., R*, C*) are grouped into families.
    This allows applying configuration to multiple components at once.
    """
    __tablename__ = "component_families"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    
    # Family identification
    pattern = Column(String(100), nullable=False)  # e.g., "R*", "C*", "Q*"
    component_type = Column(String(50), nullable=False)  # "resistor", "capacitor", etc.
    description = Column(Text)
    
    # MIL-HDBK-217F family-level configuration
    mil217f_subtype_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("mil217f_component_definitions.id"),
        nullable=True
    )
    mil217f_quality = Column(String(20), nullable=True)  # e.g., "S", "R", "P"
    mil217f_rated_power = Column(Numeric(10, 6), nullable=True)  # Watts
    mil217f_rated_voltage = Column(Numeric(10, 6), nullable=True)  # Volts
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    
    # Relationships
    # Note: Components will reference families via a separate query pattern
    project = relationship("Project", back_populates="component_families")
    components = relationship("Component", back_populates="family")
    mil217f_subtype = relationship("MIL217FComponentDefinition")
    
    __table_args__ = (
        # Unique pattern per project
        UniqueConstraint('project_id', 'pattern', name='uq_family_pattern'),
        Index('idx_family_project', 'project_id'),
        Index('idx_family_type', 'component_type'),
    )


class MIL217FComponentDefinition(Base):
    """
    Master reference data for MIL-HDBK-217F component subtypes.
    One row per component subtype (e.g., "Resistor - Fixed, Composition").
    This is seed data that never changes.
    """
    __tablename__ = "mil217f_component_definitions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Component classification
    component_type = Column(String(50), nullable=False)  # 'resistor', 'capacitor', 'transistor', 'inductor'
    subtype_name = Column(String(255), nullable=False)  # e.g., "Fixed, Composition"
    specification = Column(String(100), nullable=True)  # e.g., "MIL-R-39017"
    
    # Formula reference
    formula_key = Column(String(100), nullable=False)  # e.g., "resistor_fixed_composition"
    
    # Available options for this subtype
    quality_options = Column(JSON, nullable=False)  # e.g., ["S", "R", "P", "M", "Lower"]
    
    # Required and optional parameters
    required_parameters = Column(JSON, nullable=False)  # e.g., ["ambient_temp", "stress_S", "pi_Q", "pi_E"]
    parameter_definitions = Column(JSON, nullable=False)  # Describes each parameter with types, ranges, units
    
    # Metadata
    notes = Column(Text, nullable=True)
    display_order = Column(Integer, default=0)  # For UI ordering
    
    __table_args__ = (
        Index('idx_mil217f_comp_type', 'component_type'),
        Index('idx_mil217f_formula_key', 'formula_key'),
        UniqueConstraint('component_type', 'subtype_name', name='uq_subtype_name'),
    )


class MIL217FFormula(Base):
    """
    Formula storage for MIL-HDBK-217F calculations.
    Stores formulas as structured JSON for programmatic evaluation.
    """
    __tablename__ = "mil217f_formulas"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Formula identification
    formula_key = Column(String(100), unique=True, nullable=False)  # Matches component_definitions.formula_key
    
    # Formula expressions stored as structured JSON
    # Example structure:
    # {
    #   "lambda_b": {
    #     "expression": "0.00086 * ((S/4)^5 + 1) * exp(2.5 * ((T+273)/358)^18)",
    #     "variables": ["S", "T"],
    #     "description": "Base failure rate calculation"
    #   },
    #   "lambda_p": {
    #     "expression": "lambda_b * pi_R * pi_Q * pi_E",
    #     "variables": ["lambda_b", "pi_R", "pi_Q", "pi_E"],
    #     "description": "Part failure rate calculation"
    #   }
    # }
    formula_expression = Column(JSON, nullable=False)
    
    # Metadata
    calculation_notes = Column(Text, nullable=True)
    temperature_rating = Column(String(50), nullable=True)  # e.g., "85°C Max Rated"
    
class MIL217FLookupTable(Base):
    """
    Pi factor lookup values for MIL-HDBK-217F calculations.
    These are the tabulated values from the standard (e.g., pi_E values for environments).
    """
    __tablename__ = "mil217f_lookup_tables"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Lookup identification
    formula_key = Column(String(100), nullable=False)  # e.g., "resistor_fixed_composition"
    factor_name = Column(String(50), nullable=False)  # e.g., "pi_E", "pi_Q", "pi_R"
    
    # Lookup key and value
    lookup_key = Column(String(50), nullable=False)  # e.g., "environment", "quality", "resistance_range"
    lookup_value = Column(String(100), nullable=False)  # e.g., "GB", "S", "< 0.1M"
    
    # The actual factor value
    factor_value = Column(Numeric(15, 10), nullable=False)  # e.g., 1.0, 0.03, 2.5
    
    # Metadata
    notes = Column(Text, nullable=True)
    
    __table_args__ = (
        Index('idx_mil217f_lookup', 'formula_key', 'factor_name', 'lookup_key'),
        UniqueConstraint(
            'formula_key', 'factor_name', 'lookup_value',
            name='uq_lookup_entry'
        ),
    )


class MIL217FParameterDefault(Base):
    """
    Cascading parameter storage for three-tier hierarchy.
    Stores parameters at project, family, or component scope.
    
    Resolution order: component > family > project > system default
    """
    __tablename__ = "mil217f_parameter_defaults"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Scope definition
    scope = Column(String(20), nullable=False)  # 'project', 'family', 'component'
    scope_id = Column(UUID(as_uuid=True), nullable=False)  # References projects.id, component_families.id, or components.id
    
    # Parameter data
    parameter_name = Column(String(100), nullable=False)  # e.g., "operating_power", "quality"
    parameter_value = Column(String(255), nullable=False)  # Can be numeric or string (stored as string)
    
    # Metadata
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    
    __table_args__ = (
        UniqueConstraint('scope', 'scope_id', 'parameter_name', name='uq_parameter_scope'),
        Index('idx_mil217f_param_scope', 'scope', 'scope_id'),
    )