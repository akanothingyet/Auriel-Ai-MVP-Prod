"""
Visual Learning API Endpoints
============================

REST API endpoints for the Visual Learning System integration.
Provides access to visual analysis, optimization, and performance prediction
capabilities through HTTP endpoints.
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
import asyncio
import logging
import tempfile
import os
from pathlib import Path
import json
from datetime import datetime

from ..integrations.visual_learning_integration import VisualLearningVideoIntegration
from ...core.security import validate_upload, sanitize_filename
from ...core.rate_limiting import RateLimiter

logger = logging.getLogger(__name__)

# Initialize router and integration
router = APIRouter(prefix="/api/v1/visual-learning", tags=["visual-learning"])
visual_integration = VisualLearningVideoIntegration()
rate_limiter = RateLimiter()

# Pydantic models for request/response validation
class VisualAnalysisRequest(BaseModel):
    """Request model for visual analysis."""
    platform: str = Field(default="general", description="Target platform")
    content_type: str = Field(default="general", description="Content type")
    optimization_level: str = Field(default="standard", description="Optimization level")
    apply_optimizations: bool = Field(default=False, description="Apply optimizations")
    
class VisualAnalysisResponse(BaseModel):
    """Response model for visual analysis."""
    success: bool
    session_id: str
    analysis_summary: Dict[str, Any]
    optimization_recommendations: List[Dict[str, Any]]
    performance_insights: Dict[str, Any]
    processing_time: float
    optimized_video_url: Optional[str] = None

class BatchProcessingRequest(BaseModel):
    """Request model for batch processing."""
    platform: str = Field(default="general")
    optimization_level: str = Field(default="standard") 
    apply_optimizations: bool = Field(default=True)

class BatchProcessingResponse(BaseModel):
    """Response model for batch processing."""
    batch_id: str
    total_videos: int
    status: str
    results: List[Dict[str, Any]]

# Store for async processing tasks
processing_tasks = {}

@router.post("/analyze", response_model=VisualAnalysisResponse)
async def analyze_video(
    video_file: UploadFile = File(...),
    platform: str = Form("general"),
    content_type: str = Form("general"),
    optimization_level: str = Form("standard"),
    apply_optimizations: bool = Form(False)
):
    """
    Analyze a video with the Visual Learning System.
    
    - **video_file**: Video file to analyze
    - **platform**: Target platform (tiktok, instagram, youtube, general)
    - **content_type**: Content type (general, educational, entertainment)
    - **optimization_level**: Optimization level (light, standard, aggressive)
    - **apply_optimizations**: Whether to apply visual optimizations
    """
    
    # Rate limiting
    client_ip = "127.0.0.1"  # In real implementation, get from request
    if not rate_limiter.check_rate_limit(client_ip, "visual_analysis"):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    
    temp_file_path = None
    
    try:
        # Validate upload
        validation_result = await validate_upload(video_file)
        if not validation_result["valid"]:
            raise HTTPException(status_code=400, detail=validation_result["error"])
        
        # Save uploaded file temporarily
        temp_file_path = await _save_uploaded_file(video_file)
        
        # Process with visual learning integration
        result = await visual_integration.process_video_with_visual_learning(
            video_path=temp_file_path,
            platform=platform,
            content_type=content_type,
            optimization_level=optimization_level,
            apply_optimizations=apply_optimizations
        )
        
        if not result["success"]:
            raise HTTPException(status_code=500, detail=result.get("error", "Processing failed"))
        
        # Prepare response
        response_data = {
            "success": True,
            "session_id": result["session_id"],
            "analysis_summary": result["visual_analysis"]["analysis_summary"],
            "optimization_recommendations": result["optimization_recommendations"]["recommendations"],
            "performance_insights": result["performance_insights"],
            "processing_time": result["processing_metadata"]["processing_time"]
        }
        
        # Add optimized video URL if available
        if result["applied_optimizations"] and result["processing_metadata"]["optimized_video_path"]:
            # In real implementation, upload to cloud storage and return URL
            response_data["optimized_video_url"] = f"/api/v1/visual-learning/download/{result['session_id']}"
        
        return JSONResponse(content=response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in video analysis: {e}")
        raise HTTPException(status_code=500, detail=f"Internal processing error: {str(e)}")
    
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                logger.warning(f"Failed to clean up temp file: {e}")

@router.post("/analyze-url")
async def analyze_video_from_url(
    video_url: str,
    platform: str = "general",
    content_type: str = "general",
    optimization_level: str = "standard",
    apply_optimizations: bool = False
):
    """
    Analyze a video from URL with the Visual Learning System.
    
    - **video_url**: URL of video to analyze
    - **platform**: Target platform (tiktok, instagram, youtube, general)
    - **content_type**: Content type (general, educational, entertainment)
    - **optimization_level**: Optimization level (light, standard, aggressive)
    - **apply_optimizations**: Whether to apply visual optimizations
    """
    
    # Rate limiting
    client_ip = "127.0.0.1"  # In real implementation, get from request
    if not rate_limiter.check_rate_limit(client_ip, "visual_analysis"):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    
    temp_file_path = None
    
    try:
        # Download video from URL (simplified implementation)
        temp_file_path = await _download_video_from_url(video_url)
        
        # Process with visual learning integration
        result = await visual_integration.process_video_with_visual_learning(
            video_path=temp_file_path,
            platform=platform,
            content_type=content_type,
            optimization_level=optimization_level,
            apply_optimizations=apply_optimizations
        )
        
        if not result["success"]:
            raise HTTPException(status_code=500, detail=result.get("error", "Processing failed"))
        
        # Prepare response
        response_data = {
            "success": True,
            "session_id": result["session_id"],
            "analysis_summary": result["visual_analysis"]["analysis_summary"],
            "optimization_recommendations": result["optimization_recommendations"]["recommendations"],
            "performance_insights": result["performance_insights"],
            "processing_time": result["processing_metadata"]["processing_time"],
            "source_url": video_url
        }
        
        return JSONResponse(content=response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in URL video analysis: {e}")
        raise HTTPException(status_code=500, detail=f"URL processing error: {str(e)}")
    
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                logger.warning(f"Failed to clean up temp file: {e}")

@router.post("/batch-analyze", response_model=BatchProcessingResponse)
async def batch_analyze_videos(
    background_tasks: BackgroundTasks,
    video_files: List[UploadFile] = File(...),
    platform: str = Form("general"),
    optimization_level: str = Form("standard"),
    apply_optimizations: bool = Form(True)
):
    """
    Batch analyze multiple videos with the Visual Learning System.
    
    - **video_files**: List of video files to analyze
    - **platform**: Target platform for all videos
    - **optimization_level**: Optimization level for all videos
    - **apply_optimizations**: Whether to apply optimizations to all videos
    """
    
    # Rate limiting for batch operations
    client_ip = "127.0.0.1"  # In real implementation, get from request
    if not rate_limiter.check_rate_limit(client_ip, "batch_analysis", multiplier=len(video_files)):
        raise HTTPException(status_code=429, detail="Batch rate limit exceeded")
    
    if len(video_files) > 10:  # Limit batch size
        raise HTTPException(status_code=400, detail="Maximum 10 videos per batch")
    
    try:
        # Generate batch ID
        batch_id = f"batch_{datetime.now().timestamp()}"
        
        # Save all uploaded files temporarily
        temp_file_paths = []
        for video_file in video_files:
            validation_result = await validate_upload(video_file)
            if not validation_result["valid"]:
                raise HTTPException(status_code=400, detail=f"Invalid file {video_file.filename}: {validation_result['error']}")
            
            temp_path = await _save_uploaded_file(video_file)
            temp_file_paths.append(temp_path)
        
        # Start background processing
        task = asyncio.create_task(
            _process_batch_videos(
                batch_id=batch_id,
                video_paths=temp_file_paths,
                platform=platform,
                optimization_level=optimization_level,
                apply_optimizations=apply_optimizations
            )
        )
        
        # Store task for status checking
        processing_tasks[batch_id] = {
            "task": task,
            "status": "processing",
            "total_videos": len(video_files),
            "temp_paths": temp_file_paths
        }
        
        return JSONResponse(content={
            "batch_id": batch_id,
            "total_videos": len(video_files),
            "status": "processing",
            "results": []
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting batch analysis: {e}")
        raise HTTPException(status_code=500, detail=f"Batch processing error: {str(e)}")

@router.get("/batch-status/{batch_id}")
async def get_batch_status(batch_id: str):
    """
    Get the status of a batch processing operation.
    
    - **batch_id**: ID of the batch processing operation
    """
    
    if batch_id not in processing_tasks:
        raise HTTPException(status_code=404, detail="Batch ID not found")
    
    task_info = processing_tasks[batch_id]
    
    if task_info["task"].done():
        try:
            result = task_info["task"].result()
            task_info["status"] = "completed"
            return JSONResponse(content={
                "batch_id": batch_id,
                "status": "completed",
                "total_videos": result["total_videos"],
                "processed_videos": result["processed_videos"],
                "successful_processes": result["successful_processes"],
                "failed_processes": result["failed_processes"],
                "results": result["results"],
                "batch_summary": result["batch_summary"]
            })
        except Exception as e:
            task_info["status"] = "failed"
            return JSONResponse(content={
                "batch_id": batch_id,
                "status": "failed",
                "error": str(e)
            })
    else:
        return JSONResponse(content={
            "batch_id": batch_id,
            "status": task_info["status"],
            "total_videos": task_info["total_videos"],
            "message": "Processing in progress..."
        })

@router.get("/download/{session_id}")
async def download_optimized_video(session_id: str):
    """
    Download the optimized video from a processing session.
    
    - **session_id**: Session ID from video analysis
    """
    
    # In real implementation, retrieve from storage based on session_id
    # This is a simplified placeholder
    
    # Check if session exists and has optimized video
    if session_id not in visual_integration.active_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session_data = visual_integration.active_sessions[session_id]
    output_path = session_data.get("output_path")
    
    if not output_path or not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail="Optimized video not found")
    
    return FileResponse(
        path=output_path,
        media_type="video/mp4",
        filename=f"optimized_video_{session_id}.mp4"
    )

@router.get("/recommendations/{platform}")
async def get_platform_recommendations(platform: str):
    """
    Get general optimization recommendations for a specific platform.
    
    - **platform**: Platform name (tiktok, instagram, youtube)
    """
    
    platform_recommendations = {
        "tiktok": {
            "aspect_ratio": "9:16 (vertical)",
            "resolution": "1080x1920",
            "duration": "15-60 seconds",
            "visual_tips": [
                "Use bright, vibrant colors",
                "High energy and movement",
                "Center important content",
                "Quick cuts and transitions",
                "Bold text overlays"
            ],
            "style_preferences": {
                "saturation": "high",
                "contrast": "high",
                "brightness": "bright",
                "color_palette": "vibrant"
            }
        },
        "instagram": {
            "aspect_ratio": "1:1 (square) or 4:5 (portrait)",
            "resolution": "1080x1080 or 1080x1350",
            "duration": "15-90 seconds",
            "visual_tips": [
                "Aesthetic and polished look",
                "Consistent color palette",
                "Good lighting",
                "High-quality visuals",
                "Brand consistency"
            ],
            "style_preferences": {
                "saturation": "medium-high",
                "contrast": "medium",
                "brightness": "well-lit",
                "color_palette": "cohesive"
            }
        },
        "youtube": {
            "aspect_ratio": "16:9 (landscape)",
            "resolution": "1920x1080",
            "duration": "variable",
            "visual_tips": [
                "Professional appearance",
                "Good audio quality",
                "Clear thumbnails",
                "Consistent branding",
                "Engaging visuals"
            ],
            "style_preferences": {
                "saturation": "natural",
                "contrast": "balanced",
                "brightness": "professional",
                "color_palette": "brand-aligned"
            }
        }
    }
    
    if platform not in platform_recommendations:
        raise HTTPException(status_code=404, detail="Platform not supported")
    
    return JSONResponse(content=platform_recommendations[platform])

@router.get("/status")
async def get_integration_status():
    """Get the current status of the Visual Learning integration."""
    
    status = visual_integration.get_integration_status()
    
    return JSONResponse(content={
        "integration_status": "active",
        "active_sessions": status["active_sessions"],
        "performance_metrics": status["performance_metrics"],
        "components_status": status["components_status"],
        "supported_platforms": ["tiktok", "instagram", "youtube", "general"],
        "supported_formats": ["mp4", "avi", "mov", "mkv", "webm"],
        "max_file_size": "500MB",
        "max_batch_size": 10
    })

# Helper functions

async def _save_uploaded_file(upload_file: UploadFile) -> str:
    """Save uploaded file to temporary location."""
    
    # Create temporary file
    suffix = Path(upload_file.filename).suffix if upload_file.filename else ".mp4"
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    
    try:
        # Read and write file content
        content = await upload_file.read()
        temp_file.write(content)
        temp_file.flush()
        
        return temp_file.name
    finally:
        temp_file.close()

async def _download_video_from_url(video_url: str) -> str:
    """Download video from URL to temporary file."""
    
    # Simplified implementation - in real scenario, use proper download library
    # with security validation, size limits, etc.
    
    import aiohttp
    
    # Create temporary file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(video_url) as response:
                if response.status != 200:
                    raise HTTPException(status_code=400, detail="Failed to download video")
                
                content = await response.read()
                temp_file.write(content)
                temp_file.flush()
                
                return temp_file.name
    finally:
        temp_file.close()

async def _process_batch_videos(batch_id: str, video_paths: List[str], 
                              platform: str, optimization_level: str,
                              apply_optimizations: bool) -> Dict[str, Any]:
    """Process batch of videos in background."""
    
    try:
        result = await visual_integration.batch_process_videos(
            video_paths=video_paths,
            platform=platform,
            optimization_level=optimization_level
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error in batch processing {batch_id}: {e}")
        raise
    
    finally:
        # Clean up temporary files
        for temp_path in video_paths:
            if os.path.exists(temp_path):
                try:
                    os.unlink(temp_path)
                except Exception as e:
                    logger.warning(f"Failed to clean up temp file {temp_path}: {e}")
        
        # Clean up task from tracking
        if batch_id in processing_tasks:
            del processing_tasks[batch_id]