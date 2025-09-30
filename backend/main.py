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
from api.routers import health

# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.is_production else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifecycle.
    Runs on startup and shutdown.
    """
    # Startup
    logger.info("Starting FMEDA Automation Tool API...")
    
    # Check database connection
    if not db_manager.check_connection():
        logger.error("Failed to connect to database")
        raise RuntimeError("Database connection failed")
    
    # Create tables if in development
    if settings.is_development:
        db_manager.create_tables()
        logger.info("Database tables created/verified")
    
    logger.info(f"API started successfully in {settings.environment} mode")
    
    yield
    
    # Shutdown
    logger.info("Shutting down API...")
    db_manager.close()
    logger.info("API shutdown complete")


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
app.include_router(health.router, tags=["health"])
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