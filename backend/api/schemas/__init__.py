# backend/api/schemas/__init__.py

from typing import Union, List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, validator, field_validator
from enum import Enum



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
    
    # NEW: Include netlist filename in response
    netlist_filename: Optional[str] = None  # ADD THIS LINE
    
    class Config:
        from_attributes = True


# ============= Component Schemas =============

class ComponentBase(BaseModel):
    name: str
    type: str
    value: Optional[float] = None  # For regular components
    unit: Optional[str] = None  # For regular components
    model: Optional[str] = None  # NEW: For subcircuits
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
    subcircuit_description: Optional[str] = None
    value: Optional[float] = None  # Component value (resistance, capacitance, etc.)
    unit: Optional[str] = None  # Unit (Ω, F, H, V, A, etc.)
    model: Optional[str] = None  # NEW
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
    model: Optional[str] = None  # NEW: For subcircuits - ADD THIS LINE
    parameters: Dict[str, Any]
    nodes: List[str]
    fit_rate: Optional[float]
    delta_tj: Optional[float]
    failure_modes: Dict[str, float]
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
    name: str
    type: str  # Raw SPICE type (resistor, capacitor, etc.)
    nodes: List[str] = []
    value: Optional[float] = None  # Component value
    unit: Optional[str] = None  # Unit string
    model: Optional[str] = None  # NEW: For subcircuits - ADD THIS LINE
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

class ComponentCreateData(BaseModel):
    """Component data with name for bulk creation"""
    name: str
    type: str
    nodes: List[str]
    value: Optional[float] = None
    unit: Optional[str] = None
    model: Optional[str] = None  # NEW: For subcircuits - ADD THIS LINE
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
    
    # NEW: Add netlist filename field
    netlist_filename: Optional[str] = None  # ADD THIS LINE
    
    @validator('components')
    def convert_dict_to_list(cls, v):
        """Convert dict format to list if needed"""
        if isinstance(v, dict):
            # Convert dict values to list
            return list(v.values())
        return v


# ============= Safety Configuration Schemas =============

class SafetyMechanismCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Safety mechanism name")
    description: str = Field(..., min_length=1, description="Detailed description of the safety mechanism")
    
    @field_validator('name', 'description')
    @classmethod
    def validate_not_empty(cls, v: str, info) -> str:
        """Ensure fields are not empty or whitespace-only"""
        if not v or not v.strip():
            raise ValueError(f"{info.field_name} cannot be empty or contain only whitespace")
        return v.strip()


class SafetyMechanismResponse(BaseModel):
    id: UUID
    project_id: UUID
    name: str
    description: str
    
    class Config:
        from_attributes = True


class SafetyGoalCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Safety goal name")
    description: str = Field(..., min_length=1, description="Detailed description of the safety goal")
    
    @field_validator('name', 'description')
    @classmethod
    def validate_not_empty(cls, v: str, info) -> str:
        """Ensure fields are not empty or whitespace-only"""
        if not v or not v.strip():
            raise ValueError(f"{info.field_name} cannot be empty or contain only whitespace")
        return v.strip()


class SafetyGoalResponse(BaseModel):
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
    notify_email: Optional[str] = None  # For future use


class ProcessingStatusResponse(BaseModel):
    """Status of FMEDA processing (for polling, not WebSocket)"""
    project_id: UUID
    status: str  # "idle", "processing", "completed", "error"
    progress: float  # 0-100
    current_component: Optional[str] = None
    message: Optional[str] = None
    errors: List[str] = []
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


# ============= Export Schemas =============

class ExportRequest(BaseModel):
    """Request to export FMEDA results"""
    format: str = "excel"  # Only excel for now
    include_metadata: bool = True
    custom_columns: Optional[List[str]] = None

# ============= FMEDA Processing Schemas =============

class FMEDARowCreate(BaseModel):
    """Schema for creating FMEDA row (used for temporary results before commit)"""
    component_id: UUID
    safety_goal_id: UUID
    component_name: str
    component_type: str
    component_subtype: Optional[str] = None
    failure_rate_fit: float = Field(..., gt=0, description="FIT rate must be positive")
    failure_mode: str = Field(..., min_length=1)
    failure_mode_distribution: float = Field(..., ge=0, le=100, description="Distribution 0-100%")
    failure_cause: str = Field(..., min_length=1)
    violates_safety_goal: bool = True
    effect_of_failure: str = Field(..., min_length=1)
    safety_mechanism_id: Optional[UUID] = None
    failure_mode_coverage: str = Field(..., pattern="^(None|Low|Medium|High)$")
    residual_fit: float = Field(..., ge=0)
    latent_fault_possible: bool = True
    latent_failure_cause: Optional[str] = None
    latent_safety_mechanism_id: Optional[UUID] = None
    latent_coverage: str = Field(..., pattern="^(None|Low|Medium|High)$")
    latent_fit: float = Field(..., ge=0)


class FMEDARowResponse(BaseModel):
    """Schema for FMEDA row response"""
    id: UUID
    project_id: UUID
    component_id: UUID
    safety_goal_id: UUID
    component_name: str
    component_type: str
    component_subtype: Optional[str]
    failure_rate_fit: float
    failure_mode: str
    failure_mode_distribution: float
    failure_cause: str
    violates_safety_goal: bool
    effect_of_failure: str
    safety_mechanism_id: Optional[UUID]
    failure_mode_coverage: str
    residual_fit: float
    latent_fault_possible: bool
    latent_failure_cause: Optional[str]
    latent_safety_mechanism_id: Optional[UUID]
    latent_coverage: str
    latent_fit: float
    custom_columns: Dict[str, Any] = {}
    
    class Config:
        from_attributes = True


class ProcessingStartResponse(BaseModel):
    """Response when starting FMEDA processing"""
    processing_id: str
    websocket_url: str
    total_components: int
    total_failure_modes: int
    total_safety_goals: int
    estimated_ai_calls: int
    estimated_duration_minutes: Optional[float] = None
    
    @field_validator('estimated_ai_calls')
    @classmethod
    def validate_ai_calls(cls, v: int) -> int:
        """Ensure AI calls is reasonable"""
        if v > 10000:
            raise ValueError("Estimated AI calls exceeds maximum (10000)")
        return v


class ProcessingProgressUpdate(BaseModel):
    """WebSocket progress update message"""
    type: str = "progress"
    completed: int
    total: int
    percent: float
    current_component: str
    current_failure_mode: str
    current_goal: str
    elapsed_seconds: Optional[float] = None
    estimated_remaining_seconds: Optional[float] = None


class ProcessingError(BaseModel):
    """Error during processing"""
    component: str
    failure_mode: str
    goal: str
    error: str


class ProcessingCompleteMessage(BaseModel):
    """WebSocket completion message"""
    type: str = "complete"
    total_rows: int
    total_errors: int
    errors: List[ProcessingError]
    total_duration_seconds: float


class ProcessingResultResponse(BaseModel):
    """Complete processing results (sent via WebSocket)"""
    rows: List[FMEDARowCreate]
    errors: List[ProcessingError]
    statistics: Dict[str, Any]


class CommitFMEDARequest(BaseModel):
    """Request to commit reviewed FMEDA rows"""
    rows: List[FMEDARowCreate]
    user_reviewed: bool = Field(default=True, description="Indicates user reviewed results")


class CommitFMEDAResponse(BaseModel):
    """Response after committing FMEDA rows"""
    success: bool
    rows_committed: int
    project_id: UUID
    metrics: Dict[str, float]

# ============= Tier and AI-Enablement Processing Schemas =============

# NEW: Tier Status Schemas
class TierStatusResponse(BaseModel):
    """System tier status information"""
    current_tier: str  # "core", "residual", "latent"
    tier_level: int    # 1, 2, 3
    features: Dict[str, bool]  # residual_analysis_enabled, latent_analysis_enabled
    tier_history: Dict[str, Optional[datetime]]  # residual_enabled_at, latent_enabled_at
    global_ai_defaults: Dict[str, bool]  # DEFAULT_AI_ENABLED_FIELDS


# NEW: Project AI Config Schemas
class ProjectAIConfigUpdate(BaseModel):
    """Update project AI field configuration"""
    ai_enabled_fields: Dict[str, bool]


class ProjectAIConfigResponse(BaseModel):
    """Project AI configuration with warnings"""
    project_id: UUID
    ai_enabled_fields: Dict[str, bool]
    warnings: List[str] = []

# ============= MIL-HDBK-217F Schemas =============

class MilHdbkEnvironmentalFactorResponse(BaseModel):
    """Response model for a MIL-HDBK-217F environmental factor"""
    id: UUID
    environment: str
    symbol: str
    description: str
    pi_e_value: float
    display_order: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class MilHdbkProjectConfigCreate(BaseModel):
    """Request to create/update MIL-HDBK-217F project configuration"""
    environmental_factor_id: UUID = Field(..., description="Selected environmental factor")


class MilHdbkProjectConfigResponse(BaseModel):
    """Response model for MIL-HDBK-217F project configuration"""
    id: UUID
    project_id: UUID
    environmental_factor_id: UUID
    created_at: datetime
    updated_at: Optional[datetime]
    
    # Include the actual environmental factor details for convenience
    environmental_factor: MilHdbkEnvironmentalFactorResponse
    
    class Config:
        from_attributes = True