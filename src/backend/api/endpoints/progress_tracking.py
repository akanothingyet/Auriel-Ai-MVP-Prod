"""
Progress Tracking API Endpoints
==============================

Provides real-time progress tracking for video processing with time estimates
"""

import os
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
import httpx
from sqlalchemy import text

from backend.database.connection import get_db_connection
from backend.api.auth import get_current_user
from backend.api.websocket_server import get_websocket_server

logger = logging.getLogger(__name__)

# Router
router = APIRouter(prefix="/api/v1/progress", tags=["progress"])

# Models
class ProgressUpdate(BaseModel):
    """Progress update request"""
    upload_id: str
    job_id: Optional[str] = None
    stage: str
    stage_progress: float = Field(ge=0, le=100)
    overall_progress: Optional[float] = Field(None, ge=0, le=100)
    metadata: Optional[Dict[str, Any]] = None

class StageMetric(BaseModel):
    """Stage performance metric"""
    stage_name: str
    video_duration_seconds: float
    video_file_size_bytes: int
    actual_duration_seconds: float
    success: bool = True
    metadata: Optional[Dict[str, Any]] = None

class ProgressResponse(BaseModel):
    """Progress response with estimates"""
    upload_id: str
    job_id: Optional[str]
    current_stage: str
    stage_display_name: str
    stage_icon: Optional[str]
    stage_color: Optional[str]
    stage_progress: float
    overall_progress: float
    stage_elapsed_seconds: float
    estimated_time_remaining_seconds: Optional[float]
    estimated_completion_at: Optional[datetime]
    video_duration_seconds: Optional[float]
    created_at: datetime
    updated_at: datetime

class ProgressHistoryItem(BaseModel):
    """Progress history item"""
    stage: str
    completed_at: datetime
    duration_seconds: float

class DetailedProgressResponse(ProgressResponse):
    """Detailed progress with history"""
    stage_history: List[ProgressHistoryItem]
    processing_params: Optional[Dict[str, Any]]


@router.post("/update")
async def update_progress(
    update: ProgressUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update video processing progress"""
    try:
        async with get_db_connection() as conn:
            # Check if progress record exists
            result = await conn.fetchone(
                """
                SELECT id, user_id, current_stage, stage_history, 
                       video_duration_seconds, video_file_size_bytes
                FROM video_processing_progress
                WHERE upload_id = $1
                ORDER BY created_at DESC
                LIMIT 1
                """,
                update.upload_id
            )
            
            if not result:
                # Create new progress record
                progress_id = await conn.fetchval(
                    """
                    INSERT INTO video_processing_progress 
                    (upload_id, job_id, user_id, current_stage, stage_progress, overall_progress)
                    VALUES ($1, $2, $3, $4, $5, $6)
                    RETURNING id
                    """,
                    update.upload_id,
                    update.job_id,
                    current_user['user_id'],
                    update.stage,
                    update.stage_progress,
                    update.overall_progress or 0
                )
            else:
                # Verify user owns this upload
                if result['user_id'] != current_user['user_id'] and 'admin' not in current_user.get('roles', []):
                    raise HTTPException(status_code=403, detail="Access denied")
                
                # Record stage transition if stage changed
                if result['current_stage'] != update.stage:
                    await conn.execute(
                        "SELECT record_stage_transition($1, $2, $3, $4)",
                        update.upload_id,
                        update.stage,
                        update.stage_progress,
                        update.overall_progress
                    )
                else:
                    # Update existing progress
                    await conn.execute(
                        """
                        UPDATE video_processing_progress
                        SET stage_progress = $2,
                            overall_progress = COALESCE($3, calculate_overall_progress(current_stage, $2, stage_history)),
                            job_id = COALESCE($4, job_id)
                        WHERE upload_id = $1
                        """,
                        update.upload_id,
                        update.stage_progress,
                        update.overall_progress,
                        update.job_id
                    )
                
                # Estimate remaining time
                if result['video_duration_seconds'] and result['video_file_size_bytes']:
                    remaining_time = await estimate_remaining_time(
                        conn,
                        update.stage,
                        update.stage_progress,
                        result['video_duration_seconds'],
                        result['video_file_size_bytes']
                    )
                    
                    if remaining_time:
                        await conn.execute(
                            """
                            UPDATE video_processing_progress
                            SET estimated_time_remaining_seconds = $2,
                                estimated_completion_at = CURRENT_TIMESTAMP + interval '$2 seconds'
                            WHERE upload_id = $1
                            """,
                            update.upload_id,
                            remaining_time
                        )
            
            # Emit WebSocket update
            ws_server = get_websocket_server()
            if ws_server:
                progress_data = await get_progress(update.upload_id, current_user)
                await ws_server.emit_progress(update.upload_id, {
                    'status': update.stage,
                    'progress_percent': update.overall_progress or update.stage_progress,
                    'stage': update.stage,
                    'stage_progress': update.stage_progress,
                    'overall_progress': update.overall_progress,
                    'estimated_time_remaining': progress_data.estimated_time_remaining_seconds,
                    'metadata': update.metadata
                })
            
            logger.info(f"Updated progress for {update.upload_id}: {update.stage} {update.stage_progress}%")
            
            return {"success": True, "message": "Progress updated"}
            
    except Exception as e:
        logger.error(f"Failed to update progress: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{upload_id}", response_model=ProgressResponse)
async def get_progress(
    upload_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get current progress for an upload"""
    try:
        async with get_db_connection() as conn:
            result = await conn.fetchone(
                """
                SELECT 
                    p.upload_id,
                    p.job_id,
                    p.user_id,
                    p.current_stage,
                    s.display_name as stage_display_name,
                    s.icon as stage_icon,
                    s.color as stage_color,
                    p.stage_progress,
                    p.overall_progress,
                    p.stage_elapsed_seconds,
                    p.estimated_time_remaining_seconds,
                    p.estimated_completion_at,
                    p.video_duration_seconds,
                    p.created_at,
                    p.updated_at
                FROM video_processing_progress p
                LEFT JOIN processing_stages_config s ON p.current_stage = s.stage_name
                WHERE p.upload_id = $1
                ORDER BY p.created_at DESC
                LIMIT 1
                """,
                upload_id
            )
            
            if not result:
                raise HTTPException(status_code=404, detail="Progress not found")
            
            # Verify access
            if result['user_id'] != current_user['user_id'] and 'admin' not in current_user.get('roles', []):
                raise HTTPException(status_code=403, detail="Access denied")
            
            return ProgressResponse(**dict(result))
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get progress: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{upload_id}/detailed", response_model=DetailedProgressResponse)
async def get_detailed_progress(
    upload_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get detailed progress with history"""
    try:
        async with get_db_connection() as conn:
            # Get basic progress
            progress = await get_progress(upload_id, current_user)
            
            # Get stage history
            result = await conn.fetchone(
                """
                SELECT stage_history, processing_params
                FROM video_processing_progress
                WHERE upload_id = $1
                ORDER BY created_at DESC
                LIMIT 1
                """,
                upload_id
            )
            
            stage_history = []
            if result and result['stage_history']:
                for stage in result['stage_history']:
                    stage_history.append(ProgressHistoryItem(
                        stage=stage['stage'],
                        completed_at=stage['completed_at'],
                        duration_seconds=stage['duration_seconds']
                    ))
            
            return DetailedProgressResponse(
                **progress.dict(),
                stage_history=stage_history,
                processing_params=result['processing_params'] if result else None
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get detailed progress: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/user/active", response_model=List[ProgressResponse])
async def get_user_active_progress(
    current_user: Dict[str, Any] = Depends(get_current_user),
    limit: int = Query(10, ge=1, le=50)
):
    """Get all active processing jobs for the current user"""
    try:
        async with get_db_connection() as conn:
            results = await conn.fetch(
                """
                SELECT 
                    p.upload_id,
                    p.job_id,
                    p.current_stage,
                    s.display_name as stage_display_name,
                    s.icon as stage_icon,
                    s.color as stage_color,
                    p.stage_progress,
                    p.overall_progress,
                    p.stage_elapsed_seconds,
                    p.estimated_time_remaining_seconds,
                    p.estimated_completion_at,
                    p.video_duration_seconds,
                    p.created_at,
                    p.updated_at
                FROM video_processing_progress p
                LEFT JOIN processing_stages_config s ON p.current_stage = s.stage_name
                LEFT JOIN processing_jobs j ON p.job_id = j.job_id
                WHERE p.user_id = $1
                    AND (j.status IS NULL OR j.status NOT IN ('completed', 'failed', 'cancelled'))
                ORDER BY p.updated_at DESC
                LIMIT $2
                """,
                current_user['user_id'],
                limit
            )
            
            return [ProgressResponse(**dict(row)) for row in results]
            
    except Exception as e:
        logger.error(f"Failed to get user active progress: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/metrics/record")
async def record_stage_metric(
    metric: StageMetric,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Record stage performance metric for improving estimates"""
    try:
        # Only admin or service accounts can record metrics
        user_roles = current_user.get('roles', [])
        if not any(role in ['admin', 'service'] for role in user_roles):
            raise HTTPException(status_code=403, detail="Access denied")
        
        async with get_db_connection() as conn:
            await conn.execute(
                """
                INSERT INTO processing_stage_metrics
                (stage_name, video_duration_seconds, video_file_size_bytes,
                 actual_duration_seconds, success, processing_params)
                VALUES ($1, $2, $3, $4, $5, $6)
                """,
                metric.stage_name,
                metric.video_duration_seconds,
                metric.video_file_size_bytes,
                metric.actual_duration_seconds,
                metric.success,
                metric.metadata
            )
            
            logger.info(f"Recorded metric for stage {metric.stage_name}: {metric.actual_duration_seconds}s")
            
            return {"success": True, "message": "Metric recorded"}
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to record metric: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/estimate/{stage_name}")
async def estimate_stage_duration(
    stage_name: str,
    video_duration_seconds: float = Query(..., gt=0),
    video_file_size_bytes: int = Query(..., gt=0)
):
    """Estimate duration for a processing stage"""
    try:
        async with get_db_connection() as conn:
            estimate = await conn.fetchval(
                "SELECT estimate_processing_time($1, $2, $3)",
                stage_name,
                video_duration_seconds,
                video_file_size_bytes
            )
            
            return {
                "stage": stage_name,
                "estimated_duration_seconds": estimate,
                "confidence": "high" if estimate else "low"
            }
            
    except Exception as e:
        logger.error(f"Failed to estimate duration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Helper functions

async def estimate_remaining_time(
    conn,
    current_stage: str,
    stage_progress: float,
    video_duration: float,
    file_size: int
) -> Optional[float]:
    """Estimate remaining processing time"""
    try:
        # Get remaining stages
        remaining_stages = await conn.fetch(
            """
            SELECT stage_name, stage_order
            FROM processing_stages_config
            WHERE stage_order > (
                SELECT stage_order FROM processing_stages_config WHERE stage_name = $1
            )
            ORDER BY stage_order
            """,
            current_stage
        )
        
        total_remaining = 0.0
        
        # Estimate current stage remaining time
        current_estimate = await conn.fetchval(
            "SELECT estimate_processing_time($1, $2, $3)",
            current_stage,
            video_duration,
            file_size
        )
        
        if current_estimate:
            total_remaining += current_estimate * (100 - stage_progress) / 100.0
        
        # Estimate remaining stages
        for stage in remaining_stages:
            stage_estimate = await conn.fetchval(
                "SELECT estimate_processing_time($1, $2, $3)",
                stage['stage_name'],
                video_duration,
                file_size
            )
            if stage_estimate:
                total_remaining += stage_estimate
        
        return total_remaining if total_remaining > 0 else None
        
    except Exception as e:
        logger.error(f"Failed to estimate remaining time: {e}")
        return None


async def initialize_progress_for_upload(
    upload_id: str,
    user_id: str,
    video_duration: Optional[float] = None,
    file_size: Optional[int] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> bool:
    """Initialize progress tracking for a new upload"""
    try:
        async with get_db_connection() as conn:
            await conn.execute(
                """
                INSERT INTO video_processing_progress
                (upload_id, user_id, current_stage, video_duration_seconds, 
                 video_file_size_bytes, processing_params)
                VALUES ($1, $2, 'upload', $3, $4, $5)
                """,
                upload_id,
                user_id,
                video_duration,
                file_size,
                metadata or {}
            )
            
            logger.info(f"Initialized progress tracking for upload {upload_id}")
            return True
            
    except Exception as e:
        logger.error(f"Failed to initialize progress: {e}")
        return False