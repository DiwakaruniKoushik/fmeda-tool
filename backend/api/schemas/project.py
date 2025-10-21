# backend/api/schemas/project.py

"""
Project API Schemas (Universal - works with all reliability standards)
"""

from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime
from enum import Enum


class ReliabilityStandard(str, Enum):
    """Supported reliability standards"""
    MIL_HDBK_217F = "MIL_HDBK_217F"
    IEC_62380 = "IEC_62380"
    SIEMENS_SN29500 = "SIEMENS_SN29500"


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
    reliability_standard: ReliabilityStandard = Field(
        default=ReliabilityStandard.MIL_HDBK_217F,
        description="Which reliability standard to use for FIT calculations"
    )


class ProjectUpdate(BaseModel):
    """Request to update a project"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    # Cannot change reliability_standard after creation!


class ProjectResponse(BaseModel):
    """Project response (universal fields only)"""
    id: UUID
    name: str
    description: Optional[str]
    reliability_standard: str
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