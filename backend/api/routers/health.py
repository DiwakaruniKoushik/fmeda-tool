# backend/api/routers/health.py

"""
Health check endpoints for monitoring and status.
"""
from typing import Dict, Any
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import text  # Added text import
from sqlalchemy.orm import Session

from infrastructure.database.connection import get_db
from config.settings import settings

router = APIRouter()


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Basic health check endpoint.
    Returns service status without checking dependencies.
    """
    return {
        "status": "healthy",
        "service": "FMEDA Automation Tool API",
        "version": settings.api_version,
        "environment": settings.environment,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/health/ready")
async def readiness_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Readiness check that verifies all dependencies.
    Used for Kubernetes readiness probes.
    """
    checks = {
        "database": False,
        "storage": False,
        "llm": False
    }
    
    # Check database
    try:
        db.execute(text("SELECT 1"))  # Fixed: wrapped in text()
        checks["database"] = True
    except Exception as e:
        pass
    
    # Check storage (simplified for now)
    import os
    checks["storage"] = os.path.exists(settings.upload_dir) and os.path.exists(settings.results_dir)
    
    # Check LLM connection (will implement when we add LLM client)
    # For now, just check if configuration exists
    checks["llm"] = bool(settings.ollama_host) if settings.llm_provider == "ollama" else True
    
    all_ready = all(checks.values())
    
    return {
        "status": "ready" if all_ready else "not ready",
        "checks": checks,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/health/live")
async def liveness_check() -> Dict[str, str]:
    """
    Liveness check endpoint.
    Used for Kubernetes liveness probes.
    """
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat()
    }