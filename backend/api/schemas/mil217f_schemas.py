# backend/api/schemas/mil217f_schemas.py

"""
Pydantic schemas for MIL-HDBK-217F API endpoints.

These models define the structure of API requests and responses,
providing automatic validation and documentation.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime
from decimal import Decimal


# ============= Component Definition Schemas =============

class ComponentDefinitionResponse(BaseModel):
    """Response model for component subtype definition"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    component_type: str = Field(..., description="Component type (resistor, capacitor, etc.)")
    subtype_name: str = Field(..., description="Subtype name (e.g., 'Fixed, Composition')")
    specification: Optional[str] = Field(None, description="MIL spec (e.g., 'MIL-R-39017')")
    formula_key: str = Field(..., description="Formula identifier")
    quality_options: List[str] = Field(..., description="Available quality levels")
    required_parameters: List[str] = Field(..., description="Required parameters for calculation")
    parameter_definitions: Dict[str, Any] = Field(..., description="Parameter metadata")
    notes: Optional[str] = None
    display_order: int


class ComponentDefinitionListResponse(BaseModel):
    """Response model for list of component definitions"""
    component_type: str
    subtypes: List[ComponentDefinitionResponse]
    total_count: int


# ============= Project Configuration Schemas =============

class ProjectConfigResponse(BaseModel):
    """Response model for project MIL-217F configuration"""
    model_config = ConfigDict(from_attributes=True)
    
    project_id: UUID
    mil217f_enabled: bool
    mil217f_ambient_temp: Decimal = Field(..., description="Ambient temperature in °C")
    mil217f_environment: str = Field(..., description="Environment code (GB, GF, etc.)")


class ProjectConfigUpdate(BaseModel):
    """Request model for updating project MIL-217F configuration"""
    mil217f_enabled: Optional[bool] = None
    mil217f_ambient_temp: Optional[Decimal] = Field(None, description="Ambient temperature in °C", ge=-55, le=200)
    mil217f_environment: Optional[str] = Field(None, description="Environment code")


# ============= Family Configuration Schemas =============

class FamilyConfigResponse(BaseModel):
    """Response model for component family MIL-217F configuration"""
    model_config = ConfigDict(from_attributes=True)
    
    family_id: UUID
    pattern: str = Field(..., description="Family pattern (e.g., 'R*')")
    component_type: str
    mil217f_subtype_id: Optional[UUID] = None
    mil217f_quality: Optional[str] = None
    mil217f_rated_power: Optional[Decimal] = None
    mil217f_rated_voltage: Optional[Decimal] = None
    component_count: Optional[int] = Field(None, description="Number of components in family")


class FamilyConfigUpdate(BaseModel):
    """Request model for updating family MIL-217F configuration"""
    mil217f_subtype_id: Optional[UUID] = Field(None, description="Component subtype definition ID")
    mil217f_quality: Optional[str] = Field(None, description="Quality level (S, R, P, M, Lower)")
    mil217f_rated_power: Optional[Decimal] = Field(None, description="Rated power in Watts", gt=0)
    mil217f_rated_voltage: Optional[Decimal] = Field(None, description="Rated voltage in Volts", gt=0)


class FamilyBatchCalculateRequest(BaseModel):
    """Request model for batch calculating all components in a family"""
    skip_manual_overrides: bool = Field(True, description="Skip components with manual FIT set")


# ============= Component Parameter Schemas =============

class ComponentParameterUpdate(BaseModel):
    """Request model for updating component parameters"""
    operating_power: Optional[Decimal] = Field(None, description="Operating power in Watts", ge=0)
    operating_voltage: Optional[Decimal] = Field(None, description="Operating voltage in Volts", ge=0)
    junction_temp: Optional[Decimal] = Field(None, description="Junction temperature in °C", ge=-55, le=200)
    hotspot_temp: Optional[Decimal] = Field(None, description="Hot spot temperature in °C", ge=-55, le=200)
    apply_to: str = Field("component", description="Apply to 'component' or 'family'", pattern="^(component|family)$")


class ComponentSubtypeUpdate(BaseModel):
    """Request model for updating component subtype"""
    subtype_id: UUID = Field(..., description="Component subtype definition ID")
    apply_to: str = Field("component", description="Apply to 'component' or 'family'", pattern="^(component|family)$")


# ============= Calculation Schemas =============

class CalculationRequest(BaseModel):
    """Request model for FIT calculation"""
    force_recalc: bool = Field(False, description="Force recalculation even if manual FIT is set")


class ParameterSource(BaseModel):
    """Parameter value with source information"""
    value: Any
    source: str = Field(..., description="Source tier: component, family, project, or default")


class CalculationBreakdown(BaseModel):
    """Detailed breakdown of calculation steps"""
    expression: Optional[str] = None
    value: float
    description: Optional[str] = None


class CalculationDetails(BaseModel):
    """Detailed calculation information"""
    formula_key: str
    parameters_used: Dict[str, Any]
    parameter_sources: Dict[str, ParameterSource]
    breakdown: Dict[str, CalculationBreakdown]
    lambda_b: float = Field(..., description="Base failure rate")
    timestamp: str


class CalculationResponse(BaseModel):
    """Response model for FIT calculation"""
    success: bool
    component_id: UUID
    component_name: Optional[str] = None
    fit_value: Optional[float] = Field(None, description="Calculated FIT value")
    manual_override: bool = Field(False, description="True if using manual FIT value")
    calculation_details: Optional[CalculationDetails] = None
    missing_parameters: Optional[List[str]] = None
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class BatchCalculationRequest(BaseModel):
    """Request model for batch FIT calculation"""
    component_ids: List[UUID] = Field(..., description="List of component IDs to calculate")
    skip_manual_overrides: bool = Field(True, description="Skip components with manual FIT set")


class BatchCalculationResponse(BaseModel):
    """Response model for batch FIT calculation"""
    total: int
    successful: int
    failed: int
    skipped: int
    results: List[CalculationResponse]


# ============= Manual FIT Schemas =============

class ManualFitUpdate(BaseModel):
    """Request model for setting manual FIT override"""
    manual_fit: Decimal = Field(..., description="Manual FIT value", gt=0)


class ManualFitResponse(BaseModel):
    """Response model for manual FIT operations"""
    success: bool
    message: str
    component_id: UUID
    component_name: str
    fit_value: Optional[Decimal] = None


# ============= Component FIT Info Schemas =============

class ComponentFitInfo(BaseModel):
    """Response model for component FIT information"""
    model_config = ConfigDict(from_attributes=True)
    
    component_id: UUID
    component_name: str
    component_type: str
    
    # FIT values
    mil217f_calculated_fit: Optional[Decimal] = Field(None, description="System calculated FIT")
    mil217f_manual_fit: Optional[Decimal] = Field(None, description="User override FIT")
    effective_fit: Optional[Decimal] = Field(None, description="Effective FIT (manual or calculated)")
    
    # Calculation metadata
    mil217f_calculation_timestamp: Optional[datetime] = None
    is_manual_override: bool = Field(..., description="True if using manual FIT")
    
    # Configuration
    subtype_name: Optional[str] = None
    quality: Optional[str] = None
    operating_power: Optional[Decimal] = None
    rated_power: Optional[Decimal] = None


# ============= Lookup Table Schemas =============

class PiFactorOption(BaseModel):
    """Response model for pi factor option"""
    lookup_value: str = Field(..., description="Lookup value (e.g., 'GB', 'S')")
    factor_value: Decimal = Field(..., description="Pi factor value")
    notes: Optional[str] = Field(None, description="Description of this option")


class PiFactorOptionsResponse(BaseModel):
    """Response model for all options of a pi factor"""
    formula_key: str
    factor_name: str
    options: List[PiFactorOption]


# ============= Parameter Trace Schema =============

class ParameterTraceResponse(BaseModel):
    """Response model for parameter trace (debugging)"""
    parameter_name: str
    component_value: Optional[Any] = None
    family_value: Optional[Any] = None
    project_value: Optional[Any] = None
    default_value: Optional[Any] = None
    resolved_value: Optional[Any] = None
    resolved_source: str


# ============= Validation Schemas =============

class ValidationResponse(BaseModel):
    """Response model for parameter validation"""
    valid: bool
    formula_key: str
    missing_parameters: List[str]
    provided_parameters: List[str]
    required_parameters: List[str]


# ============= Error Response Schema =============

class ErrorDetail(BaseModel):
    """Detailed error information"""
    field: Optional[str] = None
    message: str
    error_type: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standard error response"""
    detail: str
    errors: Optional[List[ErrorDetail]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)