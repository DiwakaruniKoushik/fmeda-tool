# backend/api/schemas/mil217f.py

"""
MIL-HDBK-217F API Schemas (NEW System 2)

Schemas for MIL-217F specific API endpoints.
These are for the NEW MongoDB + SymPy based System 2.
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from uuid import UUID


# ============================================================================
# Project Configuration Schemas
# ============================================================================

class MIL217FProjectConfigCreate(BaseModel):
    """Request to configure MIL-217F settings for a project"""
    environment: str = Field(..., description="Environment symbol (GB, GF, GM, etc.)")
    default_quality: str = Field(default="Lower", description="Default quality grade")
    ambient_temp: float = Field(default=25.0, description="Default ambient temperature in °C")


class MIL217FProjectConfigResponse(BaseModel):
    """MIL-217F project configuration response"""
    project_id: str
    environment: str
    default_quality: str
    ambient_temp: float


# ============================================================================
# Component Configuration Schemas
# ============================================================================

class ComponentConfigureRequest(BaseModel):
    """Request to configure a component with MIL-217F"""
    style_code: str = Field(..., description="MIL-217F style code (RC_RCR, RL_RLR, etc.)")
    operating_temperature: Optional[float] = Field(None, description="Operating temperature in °C")
    operating_power: Optional[float] = Field(None, description="Operating power in W", ge=0)
    rated_power: Optional[float] = Field(None, description="Rated power in W", ge=0)
    operating_voltage: Optional[float] = Field(None, description="Operating voltage in V", ge=0)
    rated_voltage: Optional[float] = Field(None, description="Rated voltage in V", ge=0)
    quality: Optional[str] = Field(None, description="Quality grade override")
    
    # Transistor-specific
    junction_temp: Optional[float] = Field(None, description="Junction temperature in °C (transistors)")
    
    # Inductor-specific  
    hotspot_temp: Optional[float] = Field(None, description="Hot spot temperature in °C (inductors)")


class ComponentConfigureResponse(BaseModel):
    """Response after configuring component"""
    success: bool
    component_id: str
    component_name: str
    style_code: str
    fit_rate: float
    source: str  # "calculated" or "manual"
    breakdown: Dict[str, Dict[str, Any]]  # Calculation breakdown
    warnings: List[str] = Field(default_factory=list)
    is_overstressed: bool = False


# ============================================================================
# Manual FIT Schemas
# ============================================================================

class ManualFitRequest(BaseModel):
    """Request to set manual FIT override"""
    manual_fit: float = Field(..., description="Manual FIT value", gt=0)
    source_description: Optional[str] = Field(
        None,
        description="Where manual FIT came from (e.g., 'Vendor datasheet')"
    )


class ManualFitResponse(BaseModel):
    """Response after setting manual FIT"""
    success: bool
    component_id: str
    fit_rate: float
    source: str  # "manual"


class ToggleFitSourceRequest(BaseModel):
    """Request to toggle between calculated and manual FIT"""
    source: str = Field(..., pattern="^(calculated|manual)$")


class ToggleFitSourceResponse(BaseModel):
    """Response after toggling FIT source"""
    success: bool
    component_id: str
    source: str
    fit_rate: float


# ============================================================================
# Calculation State Schemas
# ============================================================================

class ComponentCalculationResponse(BaseModel):
    """Complete component calculation state"""
    component_id: str
    component_name: str
    component_type: str
    resistance_value: Optional[float] = None
    capacitance_value: Optional[float] = None
    inductance_value: Optional[float] = None
    unit: Optional[str] = None
    fit_rate: Optional[float]  # From PostgreSQL (single source of truth)
    calculation: Optional[Dict[str, Any]]  # From MongoDB (full state)


# ============================================================================
# Batch Configuration Schemas
# ============================================================================

class BatchConfigureRequest(BaseModel):
    """Request to configure multiple components in a family"""
    family_pattern: str = Field(..., description="Family pattern (R*, C*, etc.)")
    style_code: str = Field(..., description="MIL-217F style code")
    operating_temperature: Optional[float] = None
    operating_power: Optional[float] = Field(None, ge=0)
    rated_power: Optional[float] = Field(None, ge=0)
    operating_voltage: Optional[float] = Field(None, ge=0)
    rated_voltage: Optional[float] = Field(None, ge=0)
    quality: Optional[str] = None


class BatchComponentResult(BaseModel):
    """Result for a single component in batch operation"""
    component_name: str
    success: bool
    fit_rate: Optional[float] = None
    error: Optional[str] = None


class BatchConfigureResponse(BaseModel):
    """Response from batch configuration"""
    success: bool
    total: int
    configured: int
    failed: int
    details: List[BatchComponentResult]


# ============================================================================
# Style Metadata Schemas
# ============================================================================

class StyleSummary(BaseModel):
    """Summary of a style for dropdown/selection"""
    style_code: str
    component_type: str
    description: str
    specification: Optional[str]
    section: str
    quality_grades: List[str]
    formula_description: str
    alternate_codes: Optional[List[str]] = Field(default_factory=list)


class StyleListResponse(BaseModel):
    """Response with list of styles"""
    styles: List[StyleSummary]
    count: int


class RequiredInput(BaseModel):
    """Definition of a required input for a style"""
    name: str
    symbol: str
    type: str
    unit: str
    min: Optional[float]
    max: Optional[float]
    description: str
    help_text: str
    source: str


class CalculationStep(BaseModel):
    """A single step in the calculation pipeline"""
    step: int
    name: str
    type: str
    description: Optional[str] = None
    # Other fields vary by step type, so use Dict for flexibility
    details: Dict[str, Any] = Field(default_factory=dict)


class StyleDetailResponse(BaseModel):
    """Complete style metadata with calculation pipeline"""
    style_code: str
    component_type: str
    section: str
    description: str
    specification: Optional[str]
    alternate_codes: List[str]
    required_user_inputs: List[RequiredInput]
    calculation_pipeline: List[Dict[str, Any]]  # Full pipeline from MongoDB
    unsupported_environments: List[str]
    quality_grades: List[str]
    formula_description: str
    notes: Optional[str] = None


# ============================================================================
# Environment Reference Schemas
# ============================================================================

class EnvironmentReference(BaseModel):
    """Environmental factor reference data"""
    symbol: str
    name: str
    description: str
    category: str
    display_order: int


class EnvironmentListResponse(BaseModel):
    """List of environments"""
    environments: List[EnvironmentReference]
    count: int
    note: str