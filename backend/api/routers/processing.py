"""
FMEDA processing API endpoints.
Handles processing requests, progress updates via WebSocket, and results management.
"""
from typing import List, Dict, Any
from uuid import UUID, uuid4
from datetime import datetime
import logging
import asyncio

from fastapi import APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from infrastructure.database.connection import get_db
from infrastructure.database.models import (
    Project, Component, SafetyRequirement, SafetyMechanism,
    FMEDARow as DBFMEDARow
)
from domain.services.fmeda_processor import FMEDAProcessor
from api.schemas import (
    ProcessingStartResponse,
    ProcessingProgressUpdate,
    ProcessingCompleteMessage,
    ProcessingError,
    FMEDARowCreate,
    FMEDARowResponse,
    CommitFMEDARequest,
    CommitFMEDAResponse
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/projects", tags=["processing"])

# Track active processing tasks
active_processing: Dict[str, asyncio.Task] = {}


@router.post("/{project_id}/process", response_model=ProcessingStartResponse)
async def start_processing(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> ProcessingStartResponse:
    """
    Start FMEDA processing for a project.
    Returns connection info for WebSocket progress updates.
    
    Prerequisites:
    - Project must have components with FIT rates and failure modes
    - Project must have 1-3 safety requirements
    - Project must have exactly 1-5 safety mechanisms
    """
    # Validate project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get project data for validation
    components = db.query(Component).filter(
        Component.project_id == project_id
    ).all()
    
    requirements = db.query(SafetyRequirement).filter(
        SafetyRequirement.project_id == project_id
    ).all()
    
    mechanisms = db.query(SafetyMechanism).filter(
        SafetyMechanism.project_id == project_id
    ).all()
    
    # Validate prerequisites
    if not components:
        raise HTTPException(
            status_code=400,
            detail="Project has no components"
        )
    
    if not (1 <= len(requirements) <= 3):
        raise HTTPException(
            status_code=400,
            detail=f"Project must have 1-3 safety requirements, found {len(requirements)}"
        )
    
    if not (1 <= len(mechanisms) <= 5):
        raise HTTPException(
            status_code=400,
            detail=f"Project must have 1-5 safety mechanisms, found {len(mechanisms)}"
        )

    # Calculate estimates
    total_failure_modes = sum(
        len(c.failure_modes) for c in components if c.failure_modes
    )
    
    if total_failure_modes == 0:
        raise HTTPException(
            status_code=400,
            detail="No components have failure modes defined"
        )
    
    estimated_calls = total_failure_modes * len(requirements)
    
    # Rough estimate: 10 seconds per AI call
    estimated_duration = (estimated_calls * 10) / 60  # minutes
    
    # Generate processing ID
    processing_id = str(uuid4())
    
    logger.info(
        f"Starting processing for project {project_id}: "
        f"{len(components)} components, {total_failure_modes} failure modes, "
        f"{len(requirements)} requirements = {estimated_calls} AI calls"
    )
    
    return ProcessingStartResponse(
        processing_id=processing_id,
        websocket_url=f"/api/v1/projects/{project_id}/ws/progress",
        total_components=len(components),
        total_failure_modes=total_failure_modes,
        total_safety_requirements=len(requirements),
        estimated_ai_calls=estimated_calls,
        estimated_duration_minutes=estimated_duration
    )


@router.websocket("/{project_id}/ws/progress")
async def processing_progress_websocket(
    websocket: WebSocket,
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """
    WebSocket endpoint for real-time FMEDA processing progress updates.
    
    Flow:
    1. Client connects
    2. Server starts processing
    3. Server sends progress updates as processing continues
    4. Server sends completion message with results
    5. Connection closes
    
    Disconnect handling:
    - If client disconnects >3 minutes into processing, stop processing
    - If database timeout, stop and notify client
    """
    await websocket.accept()
    
    last_activity = datetime.utcnow()
    processing_start = datetime.utcnow()
    
    try:
        # Create processor
        processor = FMEDAProcessor(db)
        
        # Track if we should continue processing
        should_continue = True
        disconnect_timeout = 180  # 3 minutes in seconds
        
        # Define progress callback
        async def send_progress(data: dict):
            nonlocal last_activity, should_continue
            
            # Check if connection is still alive
            try:
                # Update last activity
                last_activity = datetime.utcnow()
                
                # Send progress update
                await websocket.send_json({
                    "type": "progress",
                    **data
                })
                
            except Exception as e:
                # Connection lost
                elapsed = (datetime.utcnow() - processing_start).total_seconds()
                
                if elapsed > disconnect_timeout:
                    logger.warning(
                        f"WebSocket disconnected after {elapsed:.0f}s (>{disconnect_timeout}s), "
                        f"stopping processing"
                    )
                    should_continue = False
                else:
                    logger.info(
                        f"WebSocket disconnected after {elapsed:.0f}s (<{disconnect_timeout}s), "
                        f"continuing processing"
                    )
                raise
        
        logger.info(f"Starting FMEDA processing for project {project_id}")
        
        # Start processing with progress callback
        try:
            results, errors = await processor.process_project(
                project_id,
                progress_callback=send_progress
            )
            
            total_duration = (datetime.utcnow() - processing_start).total_seconds()
            
            # Convert UUIDs to strings for JSON serialization
            results_json = []
            for row in results:
                row_dict = row.model_dump()
                # Convert UUID fields to strings
                if row_dict.get("component_id"):
                    row_dict["component_id"] = str(row_dict["component_id"])
                if row_dict.get("safety_requirement_id"):
                    row_dict["safety_requirement_id"] = str(row_dict["safety_requirement_id"])
                if row_dict.get("safety_mechanism_id"):
                    row_dict["safety_mechanism_id"] = str(row_dict["safety_mechanism_id"])
                if row_dict.get("latent_safety_mechanism_id"):
                    row_dict["latent_safety_mechanism_id"] = str(row_dict["latent_safety_mechanism_id"])
                results_json.append(row_dict)
            
            # Send completion message
            await websocket.send_json({
                "type": "complete",
                "total_rows": len(results),
                "total_errors": len(errors),
                "errors": errors,
                "total_duration_seconds": total_duration,
                "results": results_json
            })
            
            logger.info(
                f"Processing complete for project {project_id}: "
                f"{len(results)} rows, {len(errors)} errors, {total_duration:.1f}s"
            )
            
        except Exception as e:
            logger.error(f"Processing error for project {project_id}: {e}", exc_info=True)
            
            # Try to send error message
            try:
                await websocket.send_json({
                    "type": "error",
                    "message": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                })
            except:
                pass
            
            raise
        
    except WebSocketDisconnect:
        elapsed = (datetime.utcnow() - processing_start).total_seconds()
        logger.info(
            f"WebSocket disconnected for project {project_id} after {elapsed:.0f}s"
        )
        
    except Exception as e:
        logger.error(f"WebSocket error for project {project_id}: {e}", exc_info=True)
        
    finally:
        try:
            await websocket.close()
        except:
            pass


@router.post("/{project_id}/fmeda-rows/commit", response_model=CommitFMEDAResponse)
async def commit_fmeda_rows(
    project_id: UUID,
    request: CommitFMEDARequest,
    db: Session = Depends(get_db)
) -> CommitFMEDAResponse:
    """
    Commit reviewed FMEDA rows to database.
    
    User may have edited coverage levels during review.
    This endpoint recalculates FIT values based on user's chosen coverage levels
    (prioritizing user intent over AI suggestions).
    """
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    logger.info(f"Committing {len(request.rows)} FMEDA rows for project {project_id}")
    
    # Delete existing rows for this project
    deleted_count = db.query(DBFMEDARow).filter(
        DBFMEDARow.project_id == project_id
    ).delete()
    
    if deleted_count > 0:
        logger.info(f"Deleted {deleted_count} existing FMEDA rows")
    
    # Create processor for FIT recalculation
    processor = FMEDAProcessor(db)
    
    # Create new rows with recalculated FIT values
    committed_rows = []
    for row_data in request.rows:
        # Recalculate FIT based on user's chosen coverage levels
        # This respects user edits made during review
        residual_fit, latent_fit = processor._calculate_fit_values(
            row_data.failure_rate_fit,
            row_data.failure_mode_distribution,
            row_data.failure_mode_coverage,
            row_data.latent_coverage
        )
        
        # Create database row
        db_row = DBFMEDARow(
            project_id=project_id,
            component_id=row_data.component_id,
            safety_requirement_id=row_data.safety_requirement_id,
            component_name=row_data.component_name,
            component_type=row_data.component_type,
            component_subtype=row_data.component_subtype,
            failure_rate_fit=row_data.failure_rate_fit,
            failure_mode=row_data.failure_mode,
            failure_mode_distribution=row_data.failure_mode_distribution,
            failure_cause=row_data.failure_cause,
            violates_safety_goal=row_data.violates_safety_goal,
            effect_of_failure=row_data.effect_of_failure,
            safety_mechanism_id=row_data.safety_mechanism_id,
            failure_mode_coverage=row_data.failure_mode_coverage,
            residual_fit=residual_fit,  # Recalculated
            latent_fault_possible=row_data.latent_fault_possible,
            latent_failure_cause=row_data.latent_failure_cause,
            latent_safety_mechanism_id=row_data.latent_safety_mechanism_id,
            latent_coverage=row_data.latent_coverage,
            latent_fit=latent_fit  # Recalculated
        )
        
        db.add(db_row)
        committed_rows.append(db_row)
    
    # Update project status
    project.status = "completed"
    project.completed_at = datetime.utcnow()
    
    # Calculate project-level metrics
    total_fit = sum(row.failure_rate_fit for row in committed_rows)
    single_point_fit = sum(row.residual_fit for row in committed_rows)
    latent_fit = sum(row.latent_fit for row in committed_rows)
    
    project.total_fit = total_fit
    project.single_point_fit = single_point_fit
    project.latent_fit = latent_fit
    
    # Commit transaction
    db.commit()
    
    logger.info(
        f"Committed {len(committed_rows)} rows for project {project_id}: "
        f"Total FIT={total_fit:.2f}, SP FIT={single_point_fit:.2f}, "
        f"Latent FIT={latent_fit:.2f}"
    )
    
    # Calculate metrics
    spfm = ((total_fit - single_point_fit) / total_fit * 100) if total_fit > 0 else 0
    lfm = ((total_fit - latent_fit) / total_fit * 100) if total_fit > 0 else 0
    
    return CommitFMEDAResponse(
        success=True,
        rows_committed=len(committed_rows),
        project_id=project_id,
        metrics={
            "total_fit": total_fit,
            "single_point_fit": single_point_fit,
            "latent_fit": latent_fit,
            "spfm_percent": spfm,
            "lfm_percent": lfm
        }
    )


@router.get("/{project_id}/fmeda-rows", response_model=List[FMEDARowResponse])
async def get_fmeda_rows(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> List[FMEDARowResponse]:
    """
    Get all committed FMEDA rows for a project.
    Returns empty list if no rows have been committed yet.
    """
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get all FMEDA rows
    rows = db.query(DBFMEDARow).filter(
        DBFMEDARow.project_id == project_id
    ).all()
    
    logger.info(f"Retrieved {len(rows)} FMEDA rows for project {project_id}")
    
    return [FMEDARowResponse.model_validate(row) for row in rows]


@router.get("/{project_id}/fmeda-summary")
async def get_fmeda_summary(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get summary statistics for committed FMEDA results.
    """
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get all FMEDA rows
    rows = db.query(DBFMEDARow).filter(
        DBFMEDARow.project_id == project_id
    ).all()
    
    if not rows:
        return {
            "has_results": False,
            "total_rows": 0
        }
    
    # Calculate statistics
    total_fit = sum(row.failure_rate_fit for row in rows)
    single_point_fit = sum(row.residual_fit for row in rows)
    latent_fit = sum(row.latent_fit for row in rows)
    
    spfm = ((total_fit - single_point_fit) / total_fit * 100) if total_fit > 0 else 0
    lfm = ((total_fit - latent_fit) / total_fit * 100) if total_fit > 0 else 0
    
    # Count by coverage level
    coverage_stats = {
        "None": 0,
        "Low": 0,
        "Medium": 0,
        "High": 0
    }
    
    for row in rows:
        coverage_stats[row.failure_mode_coverage] += 1
    
    return {
        "has_results": True,
        "total_rows": len(rows),
        "metrics": {
            "total_fit": total_fit,
            "single_point_fit": single_point_fit,
            "latent_fit": latent_fit,
            "spfm_percent": spfm,
            "lfm_percent": lfm
        },
        "coverage_distribution": coverage_stats,
        "completed_at": project.completed_at.isoformat() if project.completed_at else None
    }

@router.get("/{project_id}/ws/test")
async def test_websocket_path(project_id: UUID):
    """Test endpoint to verify WebSocket path routing"""
    return {
        "message": "If you can see this, the WebSocket should work",
        "project_id": str(project_id),
        "websocket_path": f"/api/v1/projects/{project_id}/ws/progress"
    }