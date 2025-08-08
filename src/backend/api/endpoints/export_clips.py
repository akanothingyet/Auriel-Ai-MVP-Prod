"""
Export Clips API Endpoints
=========================

FastAPI endpoints for exporting AI-processed clips with platform presets,
watermarking, and download functionality.
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Query
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime
import os
import logging
from pathlib import Path

from ...services.export_integration_service import (
    ExportIntegrationService,
    ExportAPIHandlers,
    Platform
)
from ..auth import get_current_user

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(
    prefix="/api/v1/export",
    tags=["export"],
    responses={404: {"description": "Not found"}}
)

# Initialize export service
export_service = ExportIntegrationService(
    supabase_url=os.getenv('SUPABASE_URL'),
    supabase_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY'),
    working_directory=os.getenv('EXPORT_WORKING_DIR', './exports')
)

# Initialize API handlers
api_handlers = ExportAPIHandlers(export_service)


# Request/Response Models
class WatermarkConfig(BaseModel):
    """Watermark configuration model."""
    enabled: bool = False
    text: Optional[str] = None
    image_path: Optional[str] = None
    position: str = Field(default="bottom_right", pattern="^(top_left|top_right|bottom_left|bottom_right|center)$")
    opacity: float = Field(default=0.7, ge=0.0, le=1.0)
    scale: float = Field(default=0.1, ge=0.01, le=1.0)
    margin: int = Field(default=20, ge=0)


class ExportSettings(BaseModel):
    """Export settings model."""
    quality: str = Field(default="standard", pattern="^(draft|standard|high|premium)$")
    optimize_audio: bool = True
    enhance_quality: bool = False
    metadata: Optional[Dict[str, Any]] = None


class SingleExportRequest(BaseModel):
    """Single clip export request model."""
    clip_id: str
    clip_path: str
    platform: str = Field(default="tiktok", pattern="^(tiktok|youtube_shorts|instagram_reels|instagram_story|twitter|linkedin|facebook|snapchat|custom)$")
    watermark: Optional[WatermarkConfig] = None
    settings: Optional[ExportSettings] = None


class BatchExportRequest(BaseModel):
    """Batch export request model."""
    clips: List[Dict[str, Any]]
    platform: str = Field(default="tiktok", pattern="^(tiktok|youtube_shorts|instagram_reels|instagram_story|twitter|linkedin|facebook|snapchat|custom)$")
    watermark: Optional[WatermarkConfig] = None
    settings: Optional[ExportSettings] = None


class ExportResponse(BaseModel):
    """Export response model."""
    success: bool
    export_job_id: Optional[str] = None
    output_path: Optional[str] = None
    file_size: Optional[int] = None
    duration: Optional[float] = None
    resolution: Optional[tuple] = None
    quality_score: Optional[float] = None
    processing_time: Optional[float] = None
    download_url: Optional[str] = None
    error: Optional[str] = None


class BatchExportResponse(BaseModel):
    """Batch export response model."""
    success: bool
    results: List[ExportResponse]
    total: int
    successful: int
    error: Optional[str] = None


class ExportStatusResponse(BaseModel):
    """Export status response model."""
    success: bool
    status: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class PlatformPresetsResponse(BaseModel):
    """Platform presets response model."""
    success: bool
    presets: Optional[Dict[str, Dict[str, Any]]] = None
    error: Optional[str] = None


# Endpoints
@router.post("/single", response_model=ExportResponse)
async def export_single_clip(
    request: SingleExportRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """
    Export a single AI-processed clip.
    
    - **clip_id**: ID of the clip in database
    - **clip_path**: Path to the clip file
    - **platform**: Target platform (tiktok, youtube_shorts, etc.)
    - **watermark**: Optional watermark configuration
    - **settings**: Optional export settings
    """
    try:
        # Prepare request data
        request_data = {
            'clip_id': request.clip_id,
            'clip_path': request.clip_path,
            'platform': request.platform,
            'user_id': current_user['id'],
            'team_id': current_user.get('team_id', current_user['id']),  # Fallback to user_id if no team
            'watermark': request.watermark.dict() if request.watermark else None,
            'quality': request.settings.quality if request.settings else 'standard',
            'custom_settings': request.settings.dict() if request.settings else None
        }
        
        # Process export
        result = await api_handlers.handle_export_request(request_data)
        
        if result['success']:
            return ExportResponse(**result)
        else:
            raise HTTPException(status_code=400, detail=result.get('error', 'Export failed'))
            
    except Exception as e:
        logger.error(f"Export single clip failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch", response_model=BatchExportResponse)
async def export_batch_clips(
    request: BatchExportRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """
    Export multiple clips in batch.
    
    - **clips**: List of clips with id and path
    - **platform**: Default platform for all clips
    - **watermark**: Optional watermark for all clips
    - **settings**: Optional export settings for all clips
    """
    try:
        # Prepare request data
        request_data = {
            'clips': request.clips,
            'platform': request.platform,
            'user_id': current_user['id'],
            'team_id': current_user.get('team_id', current_user['id']),
            'watermark': request.watermark.dict() if request.watermark else None
        }
        
        # Process batch export
        result = await api_handlers.handle_batch_export(request_data)
        
        if result['success']:
            return BatchExportResponse(**result)
        else:
            raise HTTPException(status_code=400, detail=result.get('error', 'Batch export failed'))
            
    except Exception as e:
        logger.error(f"Batch export failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{export_job_id}", response_model=ExportStatusResponse)
async def get_export_status(
    export_job_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get status of an export job.
    
    - **export_job_id**: ID of the export job
    """
    try:
        result = await api_handlers.handle_status_request(export_job_id)
        
        if result['success']:
            return ExportStatusResponse(**result)
        else:
            raise HTTPException(status_code=404, detail=result.get('error', 'Export job not found'))
            
    except Exception as e:
        logger.error(f"Get export status failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/presets", response_model=PlatformPresetsResponse)
async def get_platform_presets():
    """
    Get available platform export presets.
    
    Returns preset configurations for all supported platforms.
    """
    try:
        result = await api_handlers.handle_platform_presets_request()
        
        if result['success']:
            return PlatformPresetsResponse(**result)
        else:
            raise HTTPException(status_code=500, detail=result.get('error', 'Failed to get presets'))
            
    except Exception as e:
        logger.error(f"Get platform presets failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download/{file_name}")
async def download_exported_clip(
    file_name: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Download an exported clip.
    
    - **file_name**: Name of the exported file
    """
    try:
        # Construct file path
        export_path = Path(export_service.working_dir) / "exports" / file_name
        
        # Security check - ensure file is in exports directory
        if not export_path.is_file() or not str(export_path).startswith(str(export_service.working_dir)):
            raise HTTPException(status_code=404, detail="File not found")
            
        # Check if user has access to this file
        # In production, verify against database records
        
        # Return file
        return FileResponse(
            path=str(export_path),
            media_type='video/mp4',
            filename=file_name,
            headers={
                "Content-Disposition": f"attachment; filename={file_name}"
            }
        )
        
    except Exception as e:
        logger.error(f"Download failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/process-and-export")
async def process_and_export_video(
    video_id: str,
    platforms: List[str] = Query(..., description="List of target platforms"),
    watermark_enabled: bool = Query(False, description="Enable watermark"),
    watermark_text: Optional[str] = Query(None, description="Watermark text"),
    quality: str = Query("standard", description="Export quality"),
    background_tasks: BackgroundTasks = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Process a video through AI pipeline and export clips.
    
    This endpoint connects the AI processing pipeline with export functionality.
    
    - **video_id**: ID of the video to process
    - **platforms**: List of target platforms for export
    - **watermark_enabled**: Enable watermark on exported clips
    - **watermark_text**: Text for watermark (if enabled)
    - **quality**: Export quality level
    """
    try:
        # Get video information from database
        # This would be replaced with actual database query
        video_info = {
            'id': video_id,
            'path': f'/path/to/video/{video_id}.mp4',
            'team_id': current_user.get('team_id', current_user['id'])
        }
        
        # Trigger AI processing to get clips
        # This would connect to the AI orchestrator
        ai_processing_result = {
            'clips': [
                {
                    'id': f'clip-{i}',
                    'path': f'/path/to/clip-{i}.mp4',
                    'start_time': i * 30,
                    'end_time': (i + 1) * 30,
                    'viral_score': 0.85 - (i * 0.1)
                }
                for i in range(3)  # Example: 3 clips
            ]
        }
        
        # Prepare watermark config if enabled
        watermark_config = None
        if watermark_enabled:
            watermark_config = {
                'enabled': True,
                'text': watermark_text or 'Auriel AI',
                'position': 'bottom_right',
                'opacity': 0.7
            }
            
        # Export each clip to requested platforms
        export_results = []
        for clip in ai_processing_result['clips']:
            for platform in platforms:
                try:
                    platform_enum = Platform(platform)
                    result = await export_service.process_clip_export(
                        clip_id=clip['id'],
                        clip_path=clip['path'],
                        platform=platform_enum,
                        user_id=current_user['id'],
                        team_id=video_info['team_id'],
                        watermark_config=watermark_config,
                        quality=quality
                    )
                    export_results.append({
                        'clip_id': clip['id'],
                        'platform': platform,
                        'result': result
                    })
                except Exception as e:
                    logger.error(f"Failed to export clip {clip['id']} to {platform}: {e}")
                    export_results.append({
                        'clip_id': clip['id'],
                        'platform': platform,
                        'result': {'success': False, 'error': str(e)}
                    })
                    
        # Summary
        total_exports = len(export_results)
        successful_exports = sum(1 for r in export_results if r['result'].get('success'))
        
        return {
            'success': True,
            'video_id': video_id,
            'clips_processed': len(ai_processing_result['clips']),
            'total_exports': total_exports,
            'successful_exports': successful_exports,
            'export_results': export_results
        }
        
    except Exception as e:
        logger.error(f"Process and export failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.websocket("/progress/{export_job_id}")
async def export_progress_websocket(
    websocket,
    export_job_id: str
):
    """
    WebSocket endpoint for real-time export progress updates.
    
    - **export_job_id**: ID of the export job to monitor
    """
    await websocket.accept()
    
    try:
        # Register progress callback
        async def progress_callback(job_id: str, progress: float, status: str):
            if job_id == export_job_id:
                await websocket.send_json({
                    'job_id': job_id,
                    'progress': progress,
                    'status': status,
                    'timestamp': datetime.utcnow().isoformat()
                })
                
        export_service.register_progress_callback(progress_callback)
        
        # Keep connection alive and send updates
        while True:
            # Check job status periodically
            status = await export_service.get_export_status(export_job_id)
            if status and status.get('status') in ['completed', 'failed', 'cancelled']:
                await websocket.send_json({
                    'job_id': export_job_id,
                    'final_status': status,
                    'timestamp': datetime.utcnow().isoformat()
                })
                break
                
            # Wait before next check
            await asyncio.sleep(1)
            
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.send_json({
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        })
    finally:
        export_service.unregister_progress_callback(progress_callback)
        await websocket.close()


# Health check endpoint
@router.get("/health")
async def health_check():
    """Check if export service is healthy."""
    try:
        # Check if export service is initialized
        presets = await export_service.get_platform_presets()
        
        return {
            'status': 'healthy',
            'service': 'export',
            'platforms_available': len(presets),
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            'status': 'unhealthy',
            'service': 'export',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }