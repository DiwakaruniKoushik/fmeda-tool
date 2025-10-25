# backend/api/schemas/component.py

"""
Component API Schemas (Universal - works with all reliability standards)

Only exposes universal component fields in API responses.
Standard-specific data (delta_tj, failure_modes, etc.) is in MongoDB.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Union
from uuid import UUID


# ============================================================================
# Component Response Models
# ============================================================================

class ComponentBasicResponse(BaseModel):
    """
    Component after netlist parsing (System 1).
    Minimal info - just circuit topology.
    """
    id: UUID
    name: str = Field(..., description="Component designator (R1, C3, etc.)")
    type: str = Field(..., description="Component type (resistor, capacitor, etc.)")
    value: Optional[float] = Field(None, description="Component value")
    unit: Optional[str] = Field(None, description="Unit (Ω, F, H, etc.)")
    nodes: List[str] = Field(default_factory=list, description="Node connections")
    model: Optional[str] = Field(None, description="Subcircuit model (if applicable)")
    
    class Config:
        from_attributes = True


class ComponentConfiguredResponse(BaseModel):
    """
    Component after reliability configuration (System 2).
    Includes FIT and subtype.
    """
    id: UUID
    name: str
    type: str
    value: Optional[float]
    unit: Optional[str]
    nodes: List[str]
    model: Optional[str] = Field(None, description="Subcircuit model (if applicable)")
    subcircuit_description: Optional[str] = Field(None, description="Subcircuit description (if applicable)")  # ← ADD THIS LINE
    
    # Reliability data (populated after configuration)
    subtype: Optional[str] = Field(
        None,
        description="MIL-217F: style code. IEC 62380: IEC subtype. Null until configured."
    )
    fit_rate: Optional[float] = Field(None, description="Final FIT rate")
    
    # Status
    needs_attention: bool = Field(False, description="Needs user attention")
    
    class Config:
        from_attributes = True


class ComponentDetailResponse(BaseModel):
    """
    Detailed component info.
    Only universal fields - no standard-specific internals!
    """
    id: UUID
    project_id: UUID
    name: str
    type: str
    value: Optional[float]
    unit: Optional[str]
    nodes: List[str]
    model: Optional[str]
    parameters: Dict[str, Any] = Field(default_factory=dict)
    
    # Reliability
    subtype: Optional[str]
    fit_rate: Optional[float]
    
    # Status
    needs_attention: bool
    validation_errors: List[str] = Field(default_factory=list)
    
    # Component family (for batch operations)
    family_id: Optional[UUID] = None
    
    class Config:
        from_attributes = True


# ============================================================================
# Component Creation/Update Models
# ============================================================================

class ComponentCreateData(BaseModel):
    """Component data for bulk creation (from netlist parse)"""
    name: str
    type: str
    nodes: List[str]
    value: Optional[float] = None
    unit: Optional[str] = None
    model: Optional[str] = None  # For subcircuits
    is_subcircuit: bool = False
    is_unknown: bool = False
    needs_attention: bool = False
    needs_attention_reasons: List[str] = Field(default_factory=list)
    description: Optional[str] = None # Optional description (for subcircuits)
    # NO subtype! Assigned during configuration
    # NO fit_rate! Calculated during configuration


class ComponentBulkCreate(BaseModel):
    """Request to create multiple components"""
    components: Union[List[ComponentCreateData], Dict[str, ComponentCreateData]]
    node_component_dependency: Dict[str, Dict[str, int]]
    replace_existing: bool = False
    netlist_filename: Optional[str] = None
    
    @validator('components')
    def convert_dict_to_list(cls, v):
        """Convert dict format to list if needed"""
        if isinstance(v, dict):
            return list(v.values())
        return v


class ComponentBulkCreateResponse(BaseModel):
    """Response from bulk component creation"""
    created: List[ComponentBasicResponse]
    created_count: int
    errors: List[str] = Field(default_factory=list)


class ComponentUpdateRequest(BaseModel):
    """Request to update component (limited fields)"""
    name: Optional[str] = None
    description: Optional[str] = None
    # Add other universal fields that users should be able to update
    
    class Config:
        extra = "forbid"  # Don't allow updating arbitrary fields


# ============================================================================
# Netlist Parsing
# ============================================================================

class ParsedComponentData(BaseModel):
    """Data for a single parsed component"""
    name: str
    type: str
    nodes: List[str] = Field(default_factory=list)
    value: Optional[float] = None
    unit: Optional[str] = None
    model: Optional[str] = None
    is_subcircuit: bool = False
    is_unknown: bool = False
    needs_attention: bool = False
    needs_attention_reasons: List[str] = Field(default_factory=list)
    description: Optional[str] = None


class NetlistParseResponse(BaseModel):
    """Response from parsing a netlist file"""
    components: Dict[str, ParsedComponentData]
    node_component_dependency: Dict[str, Dict[str, int]]
    statistics: Dict[str, int]
    parse_warnings: List[str]


# ============================================================================
# Subcircuit Definition
# ============================================================================

class SubcircuitDefinition(BaseModel):
    """Subcircuit definition for user input"""
    component_name: str
    description: str
    type: Optional[str] = None