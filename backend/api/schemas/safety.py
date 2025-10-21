# backend/api/schemas/safety.py

"""
Safety Goal and Safety Mechanism Schemas (ISO 26262)
Universal - applies to all reliability standards
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
from uuid import UUID


class SafetyGoalCreate(BaseModel):
    """Request to create a safety goal"""
    name: str = Field(..., min_length=1, max_length=255, description="Safety goal name")
    description: str = Field(..., min_length=1, description="Detailed description")
    
    @field_validator('name', 'description')
    @classmethod
    def validate_not_empty(cls, v: str, info) -> str:
        """Ensure fields are not empty or whitespace-only"""
        if not v or not v.strip():
            raise ValueError(f"{info.field_name} cannot be empty")
        return v.strip()


class SafetyGoalResponse(BaseModel):
    """Safety goal response"""
    id: UUID
    project_id: UUID
    name: str
    description: str
    
    class Config:
        from_attributes = True


class SafetyMechanismCreate(BaseModel):
    """Request to create a safety mechanism"""
    name: str = Field(..., min_length=1, max_length=255, description="Safety mechanism name")
    description: str = Field(..., min_length=1, description="Detailed description")
    
    @field_validator('name', 'description')
    @classmethod
    def validate_not_empty(cls, v: str, info) -> str:
        """Ensure fields are not empty"""
        if not v or not v.strip():
            raise ValueError(f"{info.field_name} cannot be empty")
        return v.strip()


class SafetyMechanismResponse(BaseModel):
    """Safety mechanism response"""
    id: UUID
    project_id: UUID
    name: str
    description: str
    
    class Config:
        from_attributes = True