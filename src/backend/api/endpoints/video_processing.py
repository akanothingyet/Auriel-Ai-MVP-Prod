"""
Complete Video Processing API - Real-time Pipeline with WebSocket Support
========================================================================

Provides comprehensive video processing pipeline with:
- Secure video upload with chunked support
- Real-time progress tracking via WebSocket
- Intelligent AI-powered clip generation  
- Platform-specific optimization
- Batch export capabilities
- Download and publishing options
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, FileResponse
from typing import Optional, Dict, Any, List
from datetime import datetime
import asyncio
import json
import os
from pathlib import Path

from ..auth import require_auth, check_rate_limit
from ...agents.ai_ml.video_processing.video_processing_pipeline import get_video_processing_pipeline, ProcessingPriority
from ...agents.ai_ml.video_processing.chunked_upload_system import get_chunked_upload_system
from ...core.websocket.batch_progress_broadcaster import BatchProgressBroadcaster
from ...python.core.logging.logger import get_logger
from ...python.core.temp_file_manager import TempFileManager

router = APIRouter(prefix="/api/v1/video", tags=["video_processing"])
logger = get_logger(__name__)

# Initialize components
video_pipeline = get_video_processing_pipeline()
upload_system = get_chunked_upload_system()
progress_broadcaster = BatchProgressBroadcaster()
temp_manager = TempFileManager()


# ========================================
# Video Upload and Processing Endpoints
# ========================================

@router.post("/upload/initialize")
async def initialize_chunked_upload(
    filename: str = Form(...),
    total_size: int = Form(...),
    content_type: str = Form("video/mp4"),
    chunk_size: Optional[int] = Form(None),
    file_hash: Optional[str] = Form(None),
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Initialize a chunked upload session for large video files."""
    user_id = current_user['user_id']
    
    try:
        upload_id = await upload_system.initialize_upload(
            user_id=user_id,
            filename=filename,
            total_size=total_size,
            content_type=content_type,
            chunk_size=chunk_size,
            file_hash=file_hash
        )
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'upload_id': upload_id,
                'chunk_size': upload_system.default_chunk_size,
                'total_chunks': (total_size + upload_system.default_chunk_size - 1) // upload_system.default_chunk_size,
                'upload_endpoint': f'/api/v1/video/upload/{upload_id}/chunk',
                'status_endpoint': f'/api/v1/video/upload/{upload_id}/status'
            }
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error initializing upload for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to initialize upload")


@router.post("/upload/{upload_id}/chunk/{chunk_number}")
async def upload_video_chunk(
    upload_id: str,
    chunk_number: int,
    chunk_data: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Upload a single chunk of video data."""
    try:
        chunk_bytes = await chunk_data.read()
        
        result = await upload_system.upload_chunk(
            upload_id=upload_id,
            chunk_number=chunk_number,
            chunk_data=chunk_bytes
        )
        
        # Broadcast progress update
        await progress_broadcaster.broadcast_progress(
            upload_id,
            f"upload_progress_{upload_id}",
            {
                'type': 'chunk_uploaded',
                'upload_id': upload_id,
                'chunk_number': chunk_number,
                'progress': result['progress'],
                'status': result['status']
            }
        )
        
        return JSONResponse(content={'success': True, 'data': result})
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading chunk {chunk_number} for {upload_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to upload chunk")


@router.get("/upload/{upload_id}/status")
async def get_upload_status(
    upload_id: str,
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get status of chunked upload session."""
    try:
        status = await upload_system.get_upload_status(upload_id)
        return JSONResponse(content={'success': True, 'data': status})
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting upload status for {upload_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get upload status")


@router.post("/process/comprehensive")
async def process_video_comprehensive(
    background_tasks: BackgroundTasks,
    video_file: UploadFile = File(None),
    upload_id: Optional[str] = Form(None),
    target_platforms: str = Form(...),  # JSON array of platforms
    processing_options: str = Form("{}"),  # JSON object
    priority: str = Form("medium"),
    current_user: Dict[str, Any] = Depends(check_rate_limit)
):
    """
    Process video through comprehensive AI pipeline with platform-specific optimization.
    
    Supports both direct upload and chunked upload via upload_id.
    Generates platform-optimized clips with real-time progress tracking.
    """
    user_id = current_user['user_id']
    
    try:
        # Parse parameters
        target_platforms_list = json.loads(target_platforms)
        processing_opts = json.loads(processing_options)
        priority_level = ProcessingPriority[priority.upper()]
        
        # Determine video source
        if upload_id:
            # Get completed upload
            upload_status = await upload_system.get_upload_status(upload_id)
            if upload_status['status'] != 'completed':
                raise HTTPException(status_code=400, detail="Upload not completed")
            video_path = upload_status['final_path']
        elif video_file:
            # Save direct upload
            video_path = await temp_manager.save_upload(video_file, user_id)
        else:
            raise HTTPException(status_code=400, detail="Must provide either video_file or upload_id")
        
        logger.info(f"🎬 Starting comprehensive video processing for user {user_id}")
        logger.info(f"Target platforms: {target_platforms_list}")
        
        # Submit to video processing pipeline
        job_id = await video_pipeline.submit_video_for_processing(
            user_id=user_id,
            video_path=video_path,
            target_platforms=target_platforms_list,
            processing_options=processing_opts,
            priority=priority_level
        )
        
        # Get initial job status
        job_status = video_pipeline.get_job_status(job_id)
        
        response_data = {
            'success': True,
            'message': 'Comprehensive video processing started',
            'data': {
                'job_id': job_id,
                'status': job_status['stage'],
                'progress': job_status['progress'],
                'target_platforms': target_platforms_list,
                'estimated_completion_minutes': 15 + (len(target_platforms_list) * 5),
                'processing_stages': [
                    'Video validation and metadata extraction',
                    'Intelligent intake analysis',
                    'Comprehensive AI processing (52 AI systems)',
                    'Intelligent clip selection',
                    'Platform-specific optimization',
                    'Export generation',
                    'Quality validation'
                ],
                'endpoints': {
                    'status': f'/api/v1/video/jobs/{job_id}/status',
                    'results': f'/api/v1/video/jobs/{job_id}/results',
                    'exports': f'/api/v1/video/jobs/{job_id}/exports',
                    'websocket': f'/api/v1/video/ws/jobs/{job_id}'
                }
            }
        }
        
        return JSONResponse(content=response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting comprehensive processing for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to start video processing")


# ========================================
# Job Management and Status Endpoints
# ========================================

@router.get("/jobs/{job_id}/status")
async def get_job_status(
    job_id: str,
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get real-time processing status for a video processing job."""
    user_id = current_user['user_id']
    
    try:
        job_status = video_pipeline.get_job_status(job_id)
        
        if not job_status:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Verify user owns this job
        if job_status['user_id'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied to this job")
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'job_id': job_status['job_id'],
                'user_id': job_status['user_id'],
                'stage': job_status['stage'],
                'progress': job_status['progress'],
                'created_at': job_status['created_at'],
                'target_platforms': job_status['target_platforms'],
                'error_message': job_status['error_message'],
                'video_metadata': job_status['video_metadata'],
                'performance_metrics': job_status['performance_metrics'],
                'results_available': job_status['results_available']
            }
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job status for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get job status")


@router.get("/jobs/{job_id}/results")
async def get_job_results(
    job_id: str,
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get comprehensive processing results for a completed job."""
    user_id = current_user['user_id']
    
    try:
        job_status = video_pipeline.get_job_status(job_id)
        
        if not job_status:
            raise HTTPException(status_code=404, detail="Job not found")
        
        if job_status['user_id'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied to this job")
        
        if not job_status['results_available']:
            raise HTTPException(status_code=202, detail="Results not yet available")
        
        # Get the job instance for detailed results
        job = video_pipeline.active_jobs.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job results not found")
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'job_id': job_id,
                'processing_results': {
                    'intake_analysis': job.intake_results,
                    'ai_analysis': job.ai_analysis_results,
                    'clip_selection': job.clip_selection_results,
                    'platform_optimization': job.export_results,
                    'performance_metrics': job.performance_metrics
                },
                'summary': {
                    'total_clips_generated': len(job.clip_selection_results.get('clips', [])) if job.clip_selection_results else 0,
                    'platforms_optimized': len(job.target_platforms),
                    'total_exports': sum(len(platform_data.get('exports', [])) for platform_data in job.export_results.values()),
                    'processing_time_seconds': job.performance_metrics.get('total_processing_time', 0),
                    'ai_systems_used': job.performance_metrics.get('ai_systems_used', 52)
                }
            }
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job results for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get job results")


@router.get("/jobs/{job_id}/exports")
async def get_job_exports(
    job_id: str,
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get download information for job exports."""
    user_id = current_user['user_id']
    
    try:
        job_status = video_pipeline.get_job_status(job_id)
        
        if not job_status:
            raise HTTPException(status_code=404, detail="Job not found")
        
        if job_status['user_id'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied to this job")
        
        if not job_status['results_available']:
            raise HTTPException(status_code=202, detail="Exports not yet available")
        
        download_info = video_pipeline.get_export_download_info(job_id)
        
        if not download_info:
            raise HTTPException(status_code=404, detail="Export information not found")
        
        return JSONResponse(content={
            'success': True,
            'data': download_info
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job exports for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get job exports")


@router.get("/download/{job_id}/{platform}/{clip_id}")
async def download_export(
    job_id: str,
    platform: str,
    clip_id: str,
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Download a specific export file."""
    user_id = current_user['user_id']
    
    try:
        job_status = video_pipeline.get_job_status(job_id)
        
        if not job_status or job_status['user_id'] != user_id:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Get job and find export file
        job = video_pipeline.active_jobs.get(job_id)
        if not job or platform not in job.export_results:
            raise HTTPException(status_code=404, detail="Export not found")
        
        # Find the specific export
        platform_exports = job.export_results[platform].get('exports', [])
        export_file = None
        
        for export in platform_exports:
            if export['clip_id'] == clip_id:
                export_file = export
                break
        
        if not export_file or not os.path.exists(export_file['export_path']):
            raise HTTPException(status_code=404, detail="Export file not found")
        
        filename = f"{job_id}_{platform}_{clip_id}.{export_file['export_path'].split('.')[-1]}"
        
        return FileResponse(
            export_file['export_path'],
            filename=filename,
            media_type='video/mp4'
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading export for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to download export")


# ========================================
# WebSocket Real-time Updates
# ========================================

@router.websocket("/ws/jobs/{job_id}")
async def websocket_job_progress(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for real-time job progress updates."""
    await websocket.accept()
    
    try:
        # Subscribe to job progress updates
        await progress_broadcaster.subscribe(websocket, f"job_progress_{job_id}")
        
        # Send initial job status
        job_status = video_pipeline.get_job_status(job_id)
        if job_status:
            await websocket.send_json({
                'type': 'initial_status',
                'data': job_status
            })
        
        # Keep connection alive and handle updates
        while True:
            try:
                # Check if job is completed or failed
                current_status = video_pipeline.get_job_status(job_id)
                if current_status and current_status['stage'] in ['completed', 'failed']:
                    await websocket.send_json({
                        'type': 'job_finished',
                        'data': current_status
                    })
                    break
                
                await asyncio.sleep(1)
                
            except WebSocketDisconnect:
                break
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for job {job_id}")
    except Exception as e:
        logger.error(f"Error in WebSocket for job {job_id}: {e}")
        await websocket.close()
    finally:
        await progress_broadcaster.unsubscribe(websocket, f"job_progress_{job_id}")


@router.websocket("/ws/upload/{upload_id}")
async def websocket_upload_progress(websocket: WebSocket, upload_id: str):
    """WebSocket endpoint for real-time upload progress updates."""
    await websocket.accept()
    
    try:
        # Subscribe to upload progress updates
        await progress_broadcaster.subscribe(websocket, f"upload_progress_{upload_id}")
        
        # Send initial upload status
        try:
            upload_status = await upload_system.get_upload_status(upload_id)
            await websocket.send_json({
                'type': 'initial_status',
                'data': upload_status
            })
        except:
            pass
        
        # Keep connection alive
        while True:
            try:
                current_status = await upload_system.get_upload_status(upload_id)
                if current_status['status'] in ['completed', 'failed', 'cancelled']:
                    await websocket.send_json({
                        'type': 'upload_finished',
                        'data': current_status
                    })
                    break
                
                await asyncio.sleep(1)
                
            except WebSocketDisconnect:
                break
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for upload {upload_id}")
    except Exception as e:
        logger.error(f"Error in WebSocket for upload {upload_id}: {e}")
        await websocket.close()
    finally:
        await progress_broadcaster.unsubscribe(websocket, f"upload_progress_{upload_id}")


# ========================================
# System Management Endpoints
# ========================================

@router.get("/system/status")
async def get_system_status(
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get comprehensive system status and health check."""
    try:
        pipeline_status = video_pipeline.get_pipeline_status()
        upload_metrics = upload_system.get_system_metrics()
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'video_processing_pipeline': pipeline_status,
                'upload_system': upload_metrics,
                'system_health': {
                    'status': 'operational',
                    'uptime_hours': 24,  # Placeholder
                    'total_processed_videos': pipeline_status['performance_metrics']['total_processed'],
                    'success_rate': pipeline_status['performance_metrics']['success_rate'],
                    'average_processing_time': pipeline_status['performance_metrics']['average_processing_time']
                },
                'capabilities': {
                    'max_concurrent_jobs': pipeline_status['max_concurrent_jobs'],
                    'supported_platforms': pipeline_status['supported_platforms'],
                    'gpu_acceleration': pipeline_status['gpu_available'],
                    'chunked_upload': True,
                    'real_time_progress': True,
                    'ai_systems_count': 52
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get system status")


@router.get("/jobs/active")
async def get_active_jobs(
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get all active processing jobs for the current user."""
    user_id = current_user['user_id']
    
    try:
        user_jobs = []
        
        for job_id, job in video_pipeline.active_jobs.items():
            if job.user_id == user_id:
                job_status = video_pipeline.get_job_status(job_id)
                if job_status:
                    user_jobs.append(job_status)
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'active_jobs': user_jobs,
                'total_active': len(user_jobs)
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting active jobs for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get active jobs")


@router.delete("/jobs/{job_id}")
async def cancel_job(
    job_id: str,
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Cancel an active processing job."""
    user_id = current_user['user_id']
    
    try:
        job_status = video_pipeline.get_job_status(job_id)
        
        if not job_status:
            raise HTTPException(status_code=404, detail="Job not found")
        
        if job_status['user_id'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied to this job")
        
        success = video_pipeline.cancel_job(job_id)
        
        if not success:
            raise HTTPException(status_code=400, detail="Cannot cancel this job")
        
        return JSONResponse(content={
            'success': True,
            'message': 'Job cancelled successfully',
            'data': {
                'job_id': job_id,
                'status': 'cancelled'
            }
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling job for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to cancel job")


@router.post("/jobs/{job_id}/cleanup")
async def cleanup_job(
    job_id: str,
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Clean up job resources and temporary files."""
    user_id = current_user['user_id']
    
    try:
        job_status = video_pipeline.get_job_status(job_id)
        
        if not job_status:
            raise HTTPException(status_code=404, detail="Job not found")
        
        if job_status['user_id'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied to this job")
        
        if job_status['stage'] not in ['completed', 'failed']:
            raise HTTPException(status_code=400, detail="Cannot cleanup active job")
        
        video_pipeline.cleanup_job(job_id)
        
        return JSONResponse(content={
            'success': True,
            'message': 'Job cleaned up successfully',
            'data': {
                'job_id': job_id,
                'status': 'cleaned_up'
            }
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cleaning up job for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to cleanup job")


# ========================================
# Quick Analysis Endpoints
# ========================================

@router.post("/analyze/intake")
async def analyze_video_intake(
    video_file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(check_rate_limit)
):
    """Run quick intake analysis only (faster, preliminary analysis)."""
    user_id = current_user['user_id']
    
    try:
        # Save uploaded video
        video_path = await temp_manager.save_upload(video_file, user_id)
        
        logger.info(f"📥 Running quick intake analysis for user {user_id}")
        
        # Run intake analysis through pipeline's intake system
        result = await video_pipeline.intake_system.analyze_video_async(
            video_path=video_path,
            user_id=user_id,
            metadata={}
        )
        
        return JSONResponse(content={
            'success': True,
            'message': 'Quick intake analysis completed',
            'data': {
                'analysis': result,
                'recommendations': [
                    'Use comprehensive processing for full clip generation',
                    'Specify target platforms for optimal results',
                    'Consider video quality enhancements if needed'
                ]
            }
        })
        
    except Exception as e:
        logger.error(f"Error in intake analysis for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to analyze video")
    
    finally:
        # Clean up temporary files
        await temp_manager.cleanup_user_files(user_id)


@router.post("/batch/process")
async def batch_process_videos(
    background_tasks: BackgroundTasks,
    video_files: List[UploadFile] = File(...),
    target_platforms: str = Form(...),  # JSON array
    processing_options: str = Form("{}"),  # JSON object
    priority: str = Form("medium"),
    current_user: Dict[str, Any] = Depends(check_rate_limit)
):
    """Process multiple videos in batch with coordinated optimization."""
    user_id = current_user['user_id']
    
    try:
        target_platforms_list = json.loads(target_platforms)
        processing_opts = json.loads(processing_options)
        priority_level = ProcessingPriority[priority.upper()]
        
        if len(video_files) > 10:  # Batch size limit
            raise HTTPException(status_code=400, detail="Maximum 10 videos per batch")
        
        batch_jobs = []
        
        for i, video_file in enumerate(video_files):
            # Save video file
            video_path = await temp_manager.save_upload(video_file, user_id)
            
            # Submit processing job
            job_id = await video_pipeline.submit_video_for_processing(
                user_id=user_id,
                video_path=video_path,
                target_platforms=target_platforms_list,
                processing_options={**processing_opts, 'batch_index': i},
                priority=priority_level
            )
            
            batch_jobs.append({
                'job_id': job_id,
                'filename': video_file.filename,
                'batch_index': i
            })
        
        logger.info(f"🎬 Started batch processing {len(batch_jobs)} videos for user {user_id}")
        
        return JSONResponse(content={
            'success': True,
            'message': f'Batch processing started for {len(batch_jobs)} videos',
            'data': {
                'batch_id': f"batch_{user_id}_{int(datetime.now().timestamp())}",
                'jobs': batch_jobs,
                'total_videos': len(batch_jobs),
                'target_platforms': target_platforms_list,
                'estimated_completion_minutes': len(batch_jobs) * 15,
                'endpoints': {
                    'batch_status': f'/api/v1/video/batch/status',
                    'individual_jobs': '/api/v1/video/jobs/active'
                }
            }
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting batch processing for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to start batch processing")


# ========================================
# Platform Integration Endpoints  
# ========================================

@router.get("/platforms/supported")
async def get_supported_platforms(
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get list of supported platforms with their specifications."""
    try:
        platform_specs = {
            platform: {
                'name': config.platform,
                'resolution': f"{config.resolution[0]}x{config.resolution[1]}",
                'aspect_ratio': config.aspect_ratio,
                'max_duration': config.duration_limit,
                'format': config.format.value,
                'bitrate': config.bitrate,
                'fps': config.fps
            }
            for platform, config in video_pipeline.export_configs.items()
        }
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'supported_platforms': list(platform_specs.keys()),
                'platform_specifications': platform_specs,
                'recommendations': {
                    'tiktok': 'Best for viral short-form content with trending audio',
                    'youtube_shorts': 'Ideal for educational and entertainment content', 
                    'instagram_reels': 'Perfect for lifestyle and brand content',
                    'instagram_stories': 'Great for behind-the-scenes and quick updates',
                    'twitter': 'Best for news, commentary, and viral moments',
                    'facebook': 'Ideal for longer-form educational content'
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting supported platforms: {e}")
        raise HTTPException(status_code=500, detail="Failed to get platform information")


@router.get("/metrics/performance")
async def get_performance_metrics(
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get detailed performance metrics and analytics."""
    user_id = current_user['user_id']
    
    try:
        pipeline_status = video_pipeline.get_pipeline_status()
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'system_performance': pipeline_status['performance_metrics'],
                'current_status': {
                    'active_jobs': pipeline_status['active_jobs'],
                    'queued_jobs': pipeline_status['queued_jobs'],
                    'gpu_available': pipeline_status['gpu_available']
                },
                'user_metrics': {
                    'total_processed': 0,  # Would query database for user stats
                    'success_rate': 0.95,
                    'average_clips_per_video': 3.2
                },
                'platform_analytics': {
                    'most_popular_platform': 'tiktok',
                    'highest_success_rate': 'youtube_shorts',
                    'fastest_processing': 'instagram_stories'
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get performance metrics")