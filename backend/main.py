# backend/main.py

"""
FastAPI main application - Updated imports for new structure
"""
import logging
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from config.settings import settings

# Updated imports for new structure
from infrastructure.database.common.connection import db_manager
from infrastructure.database.common.mongo_connection import mongo_manager
from infrastructure.database.models import SystemConfig  # Re-exported from central models.py

# No more environmental_factors seed - it's now static constants!

# Import routers
from api.routers import health, projects, processing, system
from api.routers import mil217f_api

# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.is_production else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    logger.info("Starting FMEDA Automation Tool API...")
    
    # PostgreSQL connection
    if not db_manager.check_connection():
        raise RuntimeError("PostgreSQL connection failed")
    logger.info("✓ PostgreSQL connected")
    
    # MongoDB connection
    if not mongo_manager.check_connection_sync():
        raise RuntimeError("MongoDB connection failed")
    logger.info("✓ MongoDB connected")
    
    # Development mode setup
    if settings.is_development:
        logger.warning("🔧 Development mode: Rebuilding databases...")
        from infrastructure.database.models import Base  # Still works via central import
        from sqlalchemy import text
        
        # Rebuild PostgreSQL
        with db_manager.engine.connect() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE"))
            conn.execute(text("CREATE SCHEMA public"))
            conn.execute(text("GRANT ALL ON SCHEMA public TO fmeda_user"))
            conn.execute(text("GRANT ALL ON SCHEMA public TO public"))
            conn.commit()
        
        Base.metadata.create_all(bind=db_manager.engine)
        logger.info("✓ PostgreSQL rebuilt")
        
        # MongoDB indexes
        mongo_manager.create_indexes_sync()
        logger.info("✓ MongoDB indexes created")
        
        # No PostgreSQL seeding needed - environmental factors are now static constants!
        # MongoDB styles are seeded separately via:
        # python -m infrastructure.database.mil217f.seeds.resistor_styles
        
        logger.info("🔧 Database rebuild complete")
    else:
        await mongo_manager.create_indexes()
    
    # Tier validation
    validate_and_enforce_tier_progression()
    
    logger.info(f"✓ API started: {settings.environment} mode, Tier {settings.get_tier_level()}")
    
    yield
    
    # Shutdown
    db_manager.close()
    mongo_manager.close()
    logger.info("API shutdown complete")


def validate_and_enforce_tier_progression():
    """Validate tier progression"""
    session = db_manager.SessionLocal()
    try:
        config = session.query(SystemConfig).filter_by(id=1).first()
        if not config:
            config = SystemConfig(id=1, highest_tier_enabled="core")
            session.add(config)
            session.commit()
            return
        
        current_tier = settings.get_current_tier()
        db_tier = config.highest_tier_enabled
        tier_levels = {"core": 1, "residual": 2, "latent": 3}
        
        if tier_levels[current_tier] > tier_levels[db_tier]:
            config.highest_tier_enabled = current_tier
            if current_tier == "residual":
                config.residual_enabled_at = datetime.utcnow()
            elif current_tier == "latent":
                config.latent_enabled_at = datetime.utcnow()
            session.commit()
    finally:
        session.close()


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="FMEDA Automation Tool API",
    version=settings.api_version,
    lifespan=lifespan,
    docs_url="/docs" if settings.is_development else None,
    redoc_url="/redoc" if settings.is_development else None,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc) if settings.is_development else "An unexpected error occurred"
        }
    )

# ============================================================================
# API Router Registration
# ============================================================================

app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(system.router, prefix="/api", tags=["System"])  
app.include_router(projects.router, prefix="/api/projects", tags=["Projects"])
app.include_router(processing.router, prefix="/api", tags=["Processing"])
app.include_router(mil217f_api.router, prefix="/api/mil217f", tags=["MIL-217F"])

@app.get("/")
async def root():
    """API information"""
    return {
        "service": "FMEDA Automation Tool API",
        "version": settings.api_version,
        "environment": settings.environment,
        "tier": f"Tier {settings.get_tier_level()} ({settings.get_current_tier()})",
        "docs": "/docs" if settings.is_development else "disabled",
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.is_development,
        log_level=settings.log_level.lower(),
    )