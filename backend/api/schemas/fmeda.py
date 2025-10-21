# backend/api/schemas/fmeda.py

"""
FMEDA Processing Schemas (ISO 26262)
Universal - applies to all reliability standards
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime


# ============================================================================
# FMEDA Row Schemas
# ============================================================================

class FMEDARowCreate(BaseModel):
    """Schema for creating FMEDA row"""
    component_id: UUID
    safety_goal_id: UUID
    component_name: str
    component_type: str
    component_subtype: Optional[str] = None
    failure_rate_fit: float = Field(..., gt=0)
    failure_mode: str = Field(..., min_length=1)
    failure_mode_distribution: float = Field(..., ge=0, le=100)
    
    # Single-point fault analysis
    failure_cause: str = Field(..., min_length=1)
    violates_safety_goal: bool = True
    effect_of_failure: str = Field(..., min_length=1)
    safety_mechanism_id: Optional[UUID] = None
    failure_mode_coverage: str = Field(..., pattern="^(None|Low|Medium|High)$")
    residual_fit: float = Field(..., ge=0)
    
    # Latent fault analysis
    latent_fault_possible: bool = True
    latent_failure_cause: Optional[str] = None
    latent_safety_mechanism_id: Optional[UUID] = None
    latent_coverage: str = Field(..., pattern="^(None|Low|Medium|High)$")
    latent_fit: float = Field(..., ge=0)


class FMEDARowResponse(BaseModel):
    """FMEDA row response"""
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
    custom_columns: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        from_attributes = True


# ============================================================================
# Processing Schemas
# ============================================================================

class ProcessingStartResponse(BaseModel):
    """Response when starting FMEDA processing"""
    processing_id: str
    websocket_url: str
    total_components: int
    total_failure_modes: int
    total_safety_goals: int
    estimated_ai_calls: int
    estimated_duration_minutes: Optional[float] = None


class ProcessingProgressUpdate(BaseModel):
    """WebSocket progress update"""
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


class CommitFMEDARequest(BaseModel):
    """Request to commit reviewed FMEDA rows"""
    rows: List[FMEDARowCreate]
    user_reviewed: bool = Field(default=True)


class CommitFMEDAResponse(BaseModel):
    """Response after committing FMEDA rows"""
    success: bool
    rows_committed: int
    project_id: UUID
    metrics: Dict[str, float]


# ============================================================================
# Tier Configuration
# ============================================================================

class TierStatusResponse(BaseModel):
    """System tier status"""
    current_tier: str
    tier_level: int
    features: Dict[str, bool]
    tier_history: Dict[str, Optional[datetime]]
    global_ai_defaults: Dict[str, bool]


class ProjectAIConfigUpdate(BaseModel):
    """Update project AI field configuration"""
    ai_enabled_fields: Dict[str, bool]


class ProjectAIConfigResponse(BaseModel):
    """Project AI configuration"""
    project_id: UUID
    ai_enabled_fields: Dict[str, bool]
    warnings: List[str] = Field(default_factory=list)