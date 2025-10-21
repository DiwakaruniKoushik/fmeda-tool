# backend/api/routers/health.py

"""
Health check endpoints for monitoring and status.
Checks both PostgreSQL and MongoDB connections.
"""
from typing import Dict, Any
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from motor.motor_asyncio import AsyncIOMotorDatabase

from infrastructure.database.common.connection import get_db
from infrastructure.database.common.mongo_connection import get_mongo_db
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
        "tier": settings.get_current_tier(),
        "tier_level": settings.get_tier_level(),
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/health/ready")
async def readiness_check(
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
) -> Dict[str, Any]:
    """
    Readiness check that verifies all dependencies.
    Used for Kubernetes readiness probes.
    
    Checks:
    - PostgreSQL connection
    - MongoDB connection
    - Storage directories
    - LLM configuration
    """
    checks = {
        "postgresql": False,
        "mongodb": False,
        "storage": False,
        "llm": False
    }
    
    # Check PostgreSQL
    try:
        db.execute(text("SELECT 1"))
        checks["postgresql"] = True
    except Exception as e:
        logger.error(f"PostgreSQL health check failed: {e}")
    
    # Check MongoDB
    try:
        await mongo_db.command("ping")
        checks["mongodb"] = True
    except Exception as e:
        logger.error(f"MongoDB health check failed: {e}")
    
    # Check storage directories exist
    import os
    checks["storage"] = (
        os.path.exists(settings.upload_dir) and 
        os.path.exists(settings.results_dir)
    )
    
    # Check LLM configuration
    if settings.llm_provider == "ollama":
        checks["llm"] = bool(settings.ollama_host)
    elif settings.llm_provider == "openai":
        checks["llm"] = bool(settings.openai_api_key)
    elif settings.llm_provider == "anthropic":
        checks["llm"] = bool(settings.anthropic_api_key)
    else:
        checks["llm"] = False
    
    all_ready = all(checks.values())
    
    return {
        "status": "ready" if all_ready else "not ready",
        "checks": checks,
        "databases": {
            "postgresql": {
                "connected": checks["postgresql"],
                "purpose": "Layer 1 (Circuit Data) & Layer 3 (FMEDA Results)"
            },
            "mongodb": {
                "connected": checks["mongodb"],
                "purpose": "Layer 2 (MIL-HDBK-217F Calculation Data)",
                "database": settings.mongodb_database
            }
        },
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/health/live")
async def liveness_check() -> Dict[str, str]:
    """
    Liveness check endpoint.
    Used for Kubernetes liveness probes.
    Simply returns alive status without checking dependencies.
    """
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/health/databases")
async def database_details(
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db)
) -> Dict[str, Any]:
    """
    Detailed database health information.
    Only available in development mode.
    """
    if not settings.is_development:
        return {"error": "Only available in development mode"}
    
    details = {
        "postgresql": {
            "connected": False,
            "url_masked": settings.database_url.split('@')[1] if '@' in settings.database_url else "unknown",
            "tables": [],
            "layer": "1 (Circuit Data) & 3 (FMEDA Results)"
        },
        "mongodb": {
            "connected": False,
            "database": settings.mongodb_database,
            "collections": [],
            "layer": "2 (MIL-HDBK-217F Calculation Data)"
        }
    }
    
    # PostgreSQL details
    try:
        result = db.execute(text("SELECT 1"))
        details["postgresql"]["connected"] = True
        
        # Get table names
        table_result = db.execute(text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """))
        details["postgresql"]["tables"] = [row[0] for row in table_result]
        
    except Exception as e:
        details["postgresql"]["error"] = str(e)
    
    # MongoDB details
    try:
        await mongo_db.command("ping")
        details["mongodb"]["connected"] = True
        
        # Get collection names
        collections = await mongo_db.list_collection_names()
        details["mongodb"]["collections"] = collections
        
        # Get document counts per collection
        collection_stats = {}
        for collection in collections:
            count = await mongo_db[collection].count_documents({})
            collection_stats[collection] = count
        
        details["mongodb"]["collection_stats"] = collection_stats
        
    except Exception as e:
        details["mongodb"]["error"] = str(e)
    
    return details


import logging
logger = logging.getLogger(__name__)