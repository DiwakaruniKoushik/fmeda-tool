# backend/api/routers/reliability_standards/standards_list.py

"""
Router for reliability standards endpoints.
Provides list of available reliability standards for FIT calculation.
"""

from fastapi import APIRouter
from typing import List
from pydantic import BaseModel

router = APIRouter(prefix="/reliability-standards", tags=["reliability-standards"])


class ReliabilityStandardResponse(BaseModel):
    """Response model for a reliability standard"""
    value: str  # Enum value (e.g., "IEC_62380")
    label: str  # Human-readable label (e.g., "IEC 62380")
    description: str  # Brief description of the standard


@router.get("/", response_model=List[ReliabilityStandardResponse])
async def list_reliability_standards() -> List[ReliabilityStandardResponse]:
    """
    Get list of available reliability standards.
    
    Returns:
        List of reliability standards with their display labels
    """
    # Define available standards
    # Order matters: MIL-HDBK-217F is listed first per requirement
    standards = [
        {
            "value": "MIL_HDBK_217F",
            "label": "MIL-HDBK-217F",
            "description": "Military Handbook 217F - Reliability Prediction of Electronic Equipment"
        },
        {
            "value": "IEC_62380",
            "label": "IEC 62380",
            "description": "IEC 62380 - Reliability data handbook - Universal model for reliability prediction"
        }
    ]
    
    return [ReliabilityStandardResponse(**std) for std in standards]