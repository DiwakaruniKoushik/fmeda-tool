# backend/api/routers/reliability_standards/__init__.py
"""
Reliability Standards routers package.

Contains routers for:
- List of available reliability standards
- MIL-HDBK-217F specific endpoints
- Future: IEC 62380, Telcordia, etc.
"""

from api.routers.reliability_standards.standards_list import router as standards_list_router
from api.routers.reliability_standards.mil217f_router import router as mil217f_router

__all__ = [
    "standards_list_router",
    "mil217f_router",
]