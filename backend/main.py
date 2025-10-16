"""
FastAPI main application entry point.
Sets up the API server with all middleware and routers.
"""
import logging
from contextlib import asynccontextmanager
from typing import Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from config.settings import settings
from infrastructure.database.connection import db_manager
from api.routers import health, projects, processing, system, mil_hdbk

from datetime import datetime
from infrastructure.database.models import SystemConfig
from infrastructure.database.seeds import mil_hdbk_environmental_factors

from infrastructure.database.mil217f_models import (
    ComponentFamily,
    MIL217FComponentDefinition,
    MIL217FFormula,
    MIL217FLookupTable,
    MIL217FParameterDefault
)

from api.routers.reliability_standards import standards_list_router, mil217f_router

# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.is_production else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifecycle with tier progression validation.
    """
    logger.info("Starting FMEDA Automation Tool API...")
    
    # Check database connection
    if not db_manager.check_connection():
        logger.error("Failed to connect to database")
        raise RuntimeError("Database connection failed")

    # REBUILD TABLES FROM SCRATCH IN DEVELOPMENT
    # if settings.is_development:
    #     logger.warning("Dropping and recreating all database tables...")
    #     from infrastructure.database.models import Base
    #     from sqlalchemy import text
        
    #     # First, drop all tables with CASCADE to handle dependencies
    #     with db_manager.engine.connect() as conn:
    #         conn.execute(text("DROP TABLE IF EXISTS mil_hdbk_project_config CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS mil_hdbk_environmental_factors CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS mil217f_parameter_defaults CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS mil217f_lookup_tables CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS mil217f_formulas CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS mil217f_component_definitions CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS component_families CASCADE"))
            
    #         # Drop all existing tables
    #         conn.execute(text("DROP TABLE IF EXISTS fmeda_rows CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS component_failure_modes CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS components CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS safety_goals CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS safety_mechanisms CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS projects CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS mission_profiles CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS iec_parameters CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS failure_mode_library CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS system_config CASCADE"))  # NEW
            
    #         # Drop any old tables from previous schema
    #         conn.execute(text("DROP TABLE IF EXISTS safety_mechanism_components CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS safety_mechanism_failure_modes CASCADE"))
    #         conn.execute(text("DROP TABLE IF EXISTS project_safety_mechanisms CASCADE"))

    #         conn.commit()
        
    #     logger.info("Old tables dropped successfully")
        
    #     # Now create new tables
    #     Base.metadata.create_all(bind=db_manager.engine)
    #     logger.info("Database tables recreated successfully")
    if settings.is_development:
        logger.warning("Dropping and recreating all database tables...")
        from infrastructure.database.models import Base
        from sqlalchemy import text
        
        # First, drop all tables with CASCADE to handle dependencies
        with db_manager.engine.connect() as conn:
            # Drop the entire public schema and recreate it (nuclear option)
            # This ensures ALL tables, indexes, and constraints are gone
            conn.execute(text("DROP SCHEMA public CASCADE"))
            conn.execute(text("CREATE SCHEMA public"))
            conn.execute(text("GRANT ALL ON SCHEMA public TO fmeda_user"))
            conn.execute(text("GRANT ALL ON SCHEMA public TO public"))
            conn.commit()
    
        logger.info("Schema dropped and recreated successfully")
        
        # Now create new tables
        Base.metadata.create_all(bind=db_manager.engine)
        logger.info("Database tables recreated successfully")

        from infrastructure.database.seeds.seed_mil217f_resistors import seed_all_resistor_data
        session = db_manager.SessionLocal()
        try:
            result = seed_all_resistor_data(session)
            logger.info(f"Seeded {result['definitions']} resistor definitions")
        except Exception as e:
            logger.error(f"Error seeding resistor data: {e}")
        finally:
            session.close()

        # NEW: Seed MIL-HDBK-217F environmental factors after table creation
        session = db_manager.SessionLocal()
        try:
            mil_hdbk_environmental_factors.seed_mil_hdbk_environmental_factors(session)
        except Exception as e:
            logger.error(f"Error seeding MIL-HDBK-217F data: {e}")
        finally:
            session.close()
    
    # RULE 2: One-way tier progression validation (warning + override)
    validate_and_enforce_tier_progression()
    
    logger.info(f"API started successfully in {settings.environment} mode")
    logger.info(f"Current tier: Tier {settings.get_tier_level()} ({settings.get_current_tier()})")
    
    yield
    
    # Shutdown
    logger.info("Shutting down API...")
    db_manager.close()
    logger.info("API shutdown complete")

def validate_and_enforce_tier_progression():
    """
    Validate product tiers against database state.
    Enforces one-way progression: once a tier is enabled, cannot downgrade.
    """
    from infrastructure.database.models import SystemConfig
    from config.settings import settings
    
    with db_manager.get_session() as db:
        # Get or create system config
        config = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
        if not config:
            # First startup - initialize based on current env
            current_tier = settings.get_current_tier()
            config = SystemConfig(
                id=1,
                highest_tier_enabled=current_tier
            )
            
            # Set timestamps if starting at higher tiers
            if current_tier in ["residual", "latent"]:
                config.residual_enabled_at = datetime.utcnow()
            if current_tier == "latent":
                config.latent_enabled_at = datetime.utcnow()
            
            db.add(config)
            db.commit()
            logger.info(f"Initialized system config: highest_tier={config.highest_tier_enabled}")
            return
        
        # Determine current env tier level
        env_tier = settings.get_current_tier()
        env_level = settings.get_tier_level()
        db_highest_tier = config.highest_tier_enabled
        
        # Map tier names to numbers
        tier_hierarchy = {"core": 1, "residual": 2, "latent": 3}
        db_level = tier_hierarchy[db_highest_tier]
        
        if env_level < db_level:
            # DOWNGRADE ATTEMPT - Block with warning
            logger.warning(
                f"⚠️  Cannot downgrade from Tier {db_level} ('{db_highest_tier}') "
                f"to Tier {env_level} ('{env_tier}'). "
                f"One-way tier progression enforced. Ignoring .env changes."
            )
            
            # Override settings to match database (keep tiers enabled)
            if db_highest_tier in ["residual", "latent"]:
                settings.enable_residual_analysis = True
                logger.warning("  → ENABLE_RESIDUAL_ANALYSIS forced to True (Tier 2+)")
            
            if db_highest_tier == "latent":
                settings.enable_latent_analysis = True
                logger.warning("  → ENABLE_LATENT_ANALYSIS forced to True (Tier 3)")
            
        elif env_level > db_level:
            # TIER UPGRADE - Update database and log timestamps
            config.highest_tier_enabled = env_tier
            
            if env_tier in ["residual", "latent"] and not config.residual_enabled_at:
                config.residual_enabled_at = datetime.utcnow()
                logger.info(f"✅ Tier 2 (Residual Analysis) enabled at {config.residual_enabled_at}")
            
            if env_tier == "latent" and not config.latent_enabled_at:
                config.latent_enabled_at = datetime.utcnow()
                logger.info(f"✅ Tier 3 (Latent Analysis) enabled at {config.latent_enabled_at}")
            
            db.commit()
            logger.info(
                f"Tier progression: Tier {db_level} ({db_highest_tier}) → "
                f"Tier {env_level} ({env_tier})"
            )
        
        else:
            # Same level - no change needed
            logger.debug(f"Tier unchanged: Tier {db_level} ({db_highest_tier})")

# Create FastAPI application
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="Automated FMEDA analysis tool for functional safety compliance",
    lifespan=lifespan,
    debug=settings.debug,
    docs_url="/docs" if settings.is_development else None,  # Disable in production
    redoc_url="/redoc" if settings.is_development else None,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Handle uncaught exceptions globally.
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    # Don't expose internal errors in production
    if settings.is_production:
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal error occurred"}
        )
    
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)}
    )


# Include routers
# app.include_router(health.router, tags=["health"])
app.include_router(health.router, prefix="/api/v1")
app.include_router(projects.router, prefix="/api/v1")
app.include_router(processing.router, prefix="/api/v1")
app.include_router(system.router, prefix="/api/v1")
app.include_router(mil_hdbk.router, prefix="/api/v1/reliability-standards")

# Register the MIL-HDBK router (add after other router registrations)
app.include_router(
    standards_list_router,
    prefix="/api/v1/reliability-standards",
    tags=["reliability-standards"]
)

app.include_router(
    mil217f_router,
    prefix="/api/v1/reliability-standards",
    tags=["MIL-HDBK-217F"]
)
# Will add more routers here as we build them:
# app.include_router(projects.router, prefix=f"{settings.api_prefix}/projects", tags=["projects"])
# app.include_router(components.router, prefix=f"{settings.api_prefix}/components", tags=["components"])
# app.include_router(processing.router, prefix=f"{settings.api_prefix}/processing", tags=["processing"])


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "message": "FMEDA Automation Tool API",
        "version": settings.api_version,
        "docs": "/docs" if settings.is_development else "Disabled in production"
    }

if __name__ == "__main__":
    """Run the application directly for development."""
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.is_development,
        log_level="debug" if settings.is_development else "info"
    )