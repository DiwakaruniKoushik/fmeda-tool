# backend/api/schemas/project.py

"""
Project API Schemas (Universal - works with all reliability standards)
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from uuid import UUID
from datetime import datetime
from enum import Enum


class ReliabilityStandard(str, Enum):
    """Supported reliability standards"""
    MIL_HDBK_217F = "MIL_HDBK_217F"
    IEC_62380 = "IEC_62380"


class ProjectStatus(str, Enum):
    """Project lifecycle status"""
    CREATED = "created"
    COMPONENTS_LOADED = "components_loaded"
    CONFIGURATION_COMPLETE = "configuration_complete"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


class ProjectCreate(BaseModel):
    """Request to create a new project"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    reliability_standard: Optional[ReliabilityStandard] = Field(
        default=None,  # ✅ Changed from required to optional with None default
        description="Reliability standard (can be selected later in Components tab)"
    )


class ProjectUpdate(BaseModel):
    """Request to update a project"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    # NOTE: Use /reliability-standard endpoint to change standard (safer)


class SwitchReliabilityStandardRequest(BaseModel):
    """Request to switch project's reliability standard"""
    reliability_standard: ReliabilityStandard = Field(
        ...,
        description="New reliability standard to use"
    )


class SwitchReliabilityStandardResponse(BaseModel):
    """Response after switching reliability standard"""
    project_id: UUID
    old_standard: Optional[str]
    new_standard: str
    components_updated: int
    summary: Dict[str, int]
    warnings: List[str] = Field(default_factory=list)


class ProjectResponse(BaseModel):
    """Project response (universal fields only)"""
    id: UUID
    name: str
    description: Optional[str]
    reliability_standard: Optional[str]  # ✅ Can be null
    status: str
    
    # Netlist
    netlist_filename: Optional[str] = None
    
    # Metrics (after FMEDA)
    total_fit: Optional[float] = None
    single_point_fit: Optional[float] = None
    latent_fit: Optional[float] = None
    
    # Timestamps
    created_at: datetime
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class ProjectDetailResponse(ProjectResponse):
    """Detailed project response with statistics"""
    progress: int  # 0-100
    current_step: Optional[str] = None
    
    # Component statistics
    total_components: Optional[int] = None
    configured_components: Optional[int] = None
    components_needing_attention: Optional[int] = None
    
    # FMEDA statistics
    total_fmeda_rows: Optional[int] = None
    total_safety_goals: Optional[int] = None
    total_safety_mechanisms: Optional[int] = None
    
    # Reliability standard info
    reliability_standard_name: Optional[str] = None  # Human-readable name
    can_switch_standard: bool = False  # Whether switching is safe