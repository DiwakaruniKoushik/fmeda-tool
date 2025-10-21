# backend/api/schemas/__init__.py

"""
API Schemas Package

Organized by domain:
- project.py: Universal project schemas
- component.py: Universal component schemas
- safety.py: Safety goals and mechanisms (ISO 26262)
- fmeda.py: FMEDA processing schemas
- mil217f.py: MIL-HDBK-217F specific schemas (NEW System 2)

Standard-specific calculation details are in MongoDB, not exposed in API.
"""

# ============================================================================
# Universal Schemas
# ============================================================================

# Project
from api.schemas.project import (
    ReliabilityStandard,
    ProjectStatus,
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectDetailResponse
)

# Component
from api.schemas.component import (
    ComponentBasicResponse,
    ComponentConfiguredResponse,
    ComponentDetailResponse,
    ComponentCreateData,
    ComponentBulkCreate,
    ComponentBulkCreateResponse,
    ComponentUpdateRequest,
    ParsedComponentData,
    NetlistParseResponse,
    SubcircuitDefinition
)

# Safety (ISO 26262)
from api.schemas.safety import (
    SafetyGoalCreate,
    SafetyGoalResponse,
    SafetyMechanismCreate,
    SafetyMechanismResponse
)

# FMEDA Processing
from api.schemas.fmeda import (
    FMEDARowCreate,
    FMEDARowResponse,
    ProcessingStartResponse,
    ProcessingProgressUpdate,
    ProcessingError,
    ProcessingCompleteMessage,
    CommitFMEDARequest,
    CommitFMEDAResponse,
    TierStatusResponse,
    ProjectAIConfigUpdate,
    ProjectAIConfigResponse
)

# ============================================================================
# Standard-Specific Schemas
# ============================================================================

# MIL-HDBK-217F (NEW System 2)
from api.schemas.mil217f import (
    # Project config
    MIL217FProjectConfigCreate,
    MIL217FProjectConfigResponse,
    # Component config
    ComponentConfigureRequest,
    ComponentConfigureResponse,
    # Manual FIT
    ManualFitRequest,
    ManualFitResponse,
    ToggleFitSourceRequest,
    ToggleFitSourceResponse,
    # Calculation state
    ComponentCalculationResponse,
    # Batch operations
    BatchConfigureRequest,
    BatchComponentResult,
    BatchConfigureResponse,
    # Style metadata
    StyleSummary,
    StyleListResponse,
    RequiredInput,
    StyleDetailResponse,
    # Environment reference
    EnvironmentReference,
    EnvironmentListResponse
)

# ============================================================================
# Exports (Organized)
# ============================================================================

__all__ = [
    # Universal - Project
    'ReliabilityStandard',
    'ProjectStatus',
    'ProjectCreate',
    'ProjectUpdate',
    'ProjectResponse',
    'ProjectDetailResponse',
    
    # Universal - Component
    'ComponentBasicResponse',
    'ComponentConfiguredResponse',
    'ComponentDetailResponse',
    'ComponentCreateData',
    'ComponentBulkCreate',
    'ComponentBulkCreateResponse',
    'ComponentUpdateRequest',
    'ParsedComponentData',
    'NetlistParseResponse',
    'SubcircuitDefinition',
    
    # Universal - Safety
    'SafetyGoalCreate',
    'SafetyGoalResponse',
    'SafetyMechanismCreate',
    'SafetyMechanismResponse',
    
    # Universal - FMEDA
    'FMEDARowCreate',
    'FMEDARowResponse',
    'ProcessingStartResponse',
    'ProcessingProgressUpdate',
    'ProcessingError',
    'ProcessingCompleteMessage',
    'CommitFMEDARequest',
    'CommitFMEDAResponse',
    'TierStatusResponse',
    'ProjectAIConfigUpdate',
    'ProjectAIConfigResponse',
    
    # MIL-217F Specific
    'MIL217FProjectConfigCreate',
    'MIL217FProjectConfigResponse',
    'ComponentConfigureRequest',
    'ComponentConfigureResponse',
    'ManualFitRequest',
    'ManualFitResponse',
    'ToggleFitSourceRequest',
    'ToggleFitSourceResponse',
    'ComponentCalculationResponse',
    'BatchConfigureRequest',
    'BatchComponentResult',
    'BatchConfigureResponse',
    'StyleSummary',
    'StyleListResponse',
    'RequiredInput',
    'StyleDetailResponse',
    'EnvironmentReference',
    'EnvironmentListResponse',
]