# backend/api/schemas.py

from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum

from typing import Union


# ============= Enums =============

class ReliabilityStandard(str, Enum):
    IEC_62380 = "IEC_62380"
    MIL_HDBK_217F = "MIL_HDBK_217F"
    TELCORDIA = "TELCORDIA"


class ProjectStatus(str, Enum):
    CREATED = "created"
    COMPONENTS_LOADED = "components_loaded"
    CONFIGURATION_COMPLETE = "configuration_complete"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


# ============= Project Schemas =============

class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    reliability_standard: Optional[ReliabilityStandard] = ReliabilityStandard.IEC_62380
    mission_profile_id: Optional[UUID] = None
    created_by: Optional[str] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    reliability_standard: Optional[ReliabilityStandard] = None
    mission_profile_id: Optional[UUID] = None


class ProjectResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    reliability_standard: str
    mission_profile_id: Optional[UUID]
    status: str
    created_by: str
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# ============= Component Schemas =============

class ComponentBase(BaseModel):
    name: str
    type: str
    subtype: Optional[str] = None
    subcircuit: Optional[str] = None
    subcircuit_description: Optional[str] = None
    nodes: List[str]  # Changed to nodes
    parameters: Optional[Dict[str, Any]] = {}
    fit_rate: Optional[float] = None
    delta_tj: Optional[float] = None
    failure_modes: Optional[Dict[str, float]] = {}  # Added failure modes


class ComponentCreate(ComponentBase):
    is_subcircuit: bool = False
    needs_attention: bool = True
    validation_errors: Optional[List[str]] = []


class ComponentUpdate(BaseModel):
    type: Optional[str] = None
    subtype: Optional[str] = None
    subcircuit_description: Optional[str] = None  # Updated field name
    fit_rate: Optional[float] = None
    delta_tj: Optional[float] = None
    failure_modes: Optional[Dict[str, float]] = None
    
    @validator('failure_modes')
    def validate_failure_modes(cls, v):
        if v is not None:
            total = sum(v.values())
            if abs(total - 100.0) > 0.01:
                raise ValueError(f"Failure mode distributions must sum to 100%, got {total}%")
        return v


class ComponentResponse(BaseModel):
    id: UUID
    project_id: UUID
    name: str
    type: str  # Will be converted from enum
    subtype: Optional[str]
    subcircuit: Optional[str]
    subcircuit_description: Optional[str]
    value: Optional[float]
    unit: Optional[str]
    parameters: Dict[str, Any]
    nodes: List[str]  # Changed from connections to nodes
    fit_rate: Optional[float]
    delta_tj: Optional[float]
    failure_modes: Dict[str, float]  # Added failure modes as JSON
    needs_attention: bool
    validation_errors: Optional[List[str]]
    
    class Config:
        from_attributes = True


class ComponentBulkUpdateItem(BaseModel):
    id: UUID
    # type: Optional[str] = None
    subtype: Optional[str] = None
    description: Optional[str] = None
    fit_rate: Optional[float] = None
    delta_tj: Optional[float] = None
    failure_modes: Optional[Dict[str, float]] = None


class ComponentBulkUpdate(BaseModel):
    updates: List[ComponentBulkUpdateItem]


# ============= Netlist Parsing Schemas =============

class ParsedComponentData(BaseModel):
    """Data for a single parsed component"""
    name: str  # Add this back
    type: str  # Raw SPICE type (resistor, capacitor, etc.)
    nodes: List[str]
    is_subcircuit: bool = False
    is_unknown: bool = False
    needs_attention: bool = False
    needs_attention_reasons: List[str] = []
    subtype: Optional[str] = None
    description: Optional[str] = None

class NetlistParseResponse(BaseModel):
    """Response from parsing a netlist file"""
    components: Dict[str, ParsedComponentData]
    node_component_dependency: Dict[str, Dict[str, int]]
    statistics: Dict[str, int]
    parse_warnings: List[str]

# Add a new schema for bulk create that includes the name
class ComponentCreateData(BaseModel):
    """Component data with name for bulk creation"""
    name: str
    type: str
    nodes: List[str]
    is_subcircuit: bool = False
    is_unknown: bool = False
    needs_attention: bool = False
    needs_attention_reasons: List[str] = []
    subtype: Optional[str] = None
    description: Optional[str] = None


class ComponentBulkCreate(BaseModel):
    """Request to create multiple components from parsed data"""
    components: Union[List[ComponentCreateData], Dict[str, ComponentCreateData]]  # Accept both formats
    node_component_dependency: Dict[str, Dict[str, int]]
    replace_existing: bool = False
    
    @validator('components')
    def convert_dict_to_list(cls, v):
        """Convert dict format to list if needed"""
        if isinstance(v, dict):
            # Convert dict values to list
            return list(v.values())
        return v


# ============= Safety Configuration Schemas =============

class SafetyMechanismCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str
    typical_coverage_hints: Optional[str] = None


class SafetyMechanismResponse(BaseModel):
    id: UUID
    project_id: UUID
    name: str
    description: str
    typical_coverage_hints: Optional[str]
    
    class Config:
        from_attributes = True


class SafetyRequirementCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str


class SafetyRequirementResponse(BaseModel):
    id: UUID
    project_id: UUID
    name: str
    description: str
    
    class Config:
        from_attributes = True


# ============= Subcircuit Definition =============

class SubcircuitDefinition(BaseModel):
    component_name: str
    description: str
    type: Optional[str] = None  # Optional type override


# ============= Mission Profile Schemas =============

class MissionProfileResponse(BaseModel):
    id: UUID
    name: str
    category: str
    description: Optional[str]
    phases: List[Dict[str, Any]]
    is_custom: bool
    
    class Config:
        from_attributes = True


# ============= FMEDA Processing Schemas =============

class ProcessingRequest(BaseModel):
    """Request to start FMEDA processing"""
    use_cached_results: bool = False
    parallel_processing: bool = False


class ProcessingStatus(BaseModel):
    """Status of FMEDA processing"""
    status: str
    progress: float  # 0-100
    current_component: Optional[str] = None
    message: Optional[str] = None
    errors: List[str] = []


# ============= Export Schemas =============

class ExportRequest(BaseModel):
    """Request to export FMEDA results"""
    format: str = "excel"  # Only excel for now
    include_metadata: bool = True
    custom_columns: Optional[List[str]] = None