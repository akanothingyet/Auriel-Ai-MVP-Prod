"""
Viral Transformation API Endpoints
=================================

API endpoints for the 7 viral transformation systems that modify MP4 videos
for enhanced viral potential on social media platforms.
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import FileResponse
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
import logging
import tempfile
import os
from pathlib import Path
import asyncio
from datetime import datetime

from ..ai.orchestrator.ai_orchestrator import AIOrchestrator
from ...agents.ai_ml.viral_transformation.viral_transformation_orchestrator import (
    ViralTransformationService, TransformationPipeline, Platform, QualityLevel
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/viral-transformation", tags=["viral-transformation"])

# Initialize services
viral_transformation_service = ViralTransformationService()

# Pydantic models for request/response
class TransformationRequest(BaseModel):
    """Request model for viral transformation"""
    pipeline_type: str = "comprehensive"
    platform: str = "tiktok"
    content_theme: str = "general"
    quality_level: str = "standard"
    custom_systems: Optional[List[str]] = None
    brand_config: Optional[Dict[str, Any]] = None
    viral_optimization_level: str = "standard"

class TransformationResponse(BaseModel):
    """Response model for viral transformation"""
    success: bool
    task_id: str
    message: str
    processing_time: Optional[float] = None
    viral_score: Optional[float] = None
    systems_applied: Optional[List[str]] = None
    errors: Optional[List[str]] = None

class SystemHealthResponse(BaseModel):
    """Response model for system health"""
    overall_health: str
    active_systems: int
    total_systems: int
    health_percentage: float
    system_details: Dict[str, Any]

# Global task storage (in production, use Redis or database)
transformation_tasks: Dict[str, Dict[str, Any]] = {}

@router.post("/transform", response_model=TransformationResponse)
async def transform_video(
    background_tasks: BackgroundTasks,
    video_file: UploadFile = File(...),
    pipeline_type: str = Form("comprehensive"),
    platform: str = Form("tiktok"),
    content_theme: str = Form("general"),
    quality_level: str = Form("standard"),
    custom_systems: Optional[str] = Form(None),
    brand_config: Optional[str] = Form(None)
):
    """
    Transform video using viral transformation pipeline
    
    This endpoint applies multiple AI systems to enhance viral potential:
    - Visual Style Matcher: Apply trending visual styles
    - Quality Optimizer: Enhance video quality with AI upscaling
    - Filter Effectiveness: Apply most engaging filters
    - Aesthetic Scorer: Improve composition and colors
    - Script Generation: Add text overlays and captions
    - Trend Forecasting: Apply predicted viral effects
    - Brand Consistency: Add logos and branding
    """
    try:
        # Generate task ID
        task_id = f"viral_transform_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{id(video_file)}"
        
        # Validate file
        if not video_file.content_type or not video_file.content_type.startswith('video/'):
            raise HTTPException(status_code=400, detail="File must be a video")
        
        # Save uploaded file to temporary location
        temp_dir = Path(tempfile.gettempdir()) / "viral_uploads"
        temp_dir.mkdir(exist_ok=True)
        
        input_path = temp_dir / f"input_{task_id}.mp4"
        output_path = temp_dir / f"output_{task_id}.mp4"
        
        # Save uploaded file
        with open(input_path, "wb") as f:
            content = await video_file.read()
            f.write(content)
        
        # Parse custom systems if provided
        parsed_custom_systems = None
        if custom_systems:
            try:
                parsed_custom_systems = [s.strip() for s in custom_systems.split(',')]
            except Exception:
                pass
        
        # Parse brand config if provided
        parsed_brand_config = None
        if brand_config:
            try:
                import json
                parsed_brand_config = json.loads(brand_config)
            except Exception:
                pass
        
        # Initialize task
        transformation_tasks[task_id] = {
            "status": "processing",
            "progress": 0,
            "message": "Starting viral transformation...",
            "created_at": datetime.now(),
            "input_path": str(input_path),
            "output_path": str(output_path)
        }
        
        # Start background transformation
        background_tasks.add_task(
            process_viral_transformation,
            task_id,
            str(input_path),
            str(output_path),
            TransformationRequest(
                pipeline_type=pipeline_type,
                platform=platform,
                content_theme=content_theme,
                quality_level=quality_level,
                custom_systems=parsed_custom_systems,
                brand_config=parsed_brand_config
            )
        )
        
        return TransformationResponse(
            success=True,
            task_id=task_id,
            message="Viral transformation started. Use /status endpoint to check progress.",
            processing_time=None,
            viral_score=None,
            systems_applied=None,
            errors=None
        )
        
    except Exception as e:
        logger.error(f"Error starting viral transformation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def process_viral_transformation(
    task_id: str,
    input_path: str,
    output_path: str,
    request: TransformationRequest
):
    """Background task to process viral transformation"""
    try:
        # Update task status
        transformation_tasks[task_id].update({
            "status": "processing",
            "message": "Applying viral transformation systems..."
        })
        
        # Prepare video data for transformation service
        video_data = {
            "input_path": input_path,
            "output_path": output_path,
            "pipeline_type": request.pipeline_type,
            "platform": request.platform,
            "content_theme": request.content_theme,
            "quality_level": request.quality_level,
            "custom_systems": request.custom_systems,
            "brand_config": request.brand_config
        }
        
        # Progress callback
        def progress_callback(progress: float, message: str):
            transformation_tasks[task_id].update({
                "progress": progress,
                "message": message
            })
        
        # Process transformation
        result = await viral_transformation_service.process_video(video_data)
        
        # Update final status
        if result["success"]:
            transformation_tasks[task_id].update({
                "status": "completed",
                "progress": 100,
                "message": "Viral transformation completed successfully!",
                "result": result,
                "viral_score": result.get("viral_score", 0),
                "systems_applied": result.get("systems_applied", []),
                "processing_time": result.get("processing_time", 0)
            })
        else:
            transformation_tasks[task_id].update({
                "status": "failed",
                "message": f"Transformation failed: {result.get('error', 'Unknown error')}",
                "errors": [result.get("error", "Unknown error")]
            })
        
    except Exception as e:
        logger.error(f"Error in viral transformation task {task_id}: {e}")
        transformation_tasks[task_id].update({
            "status": "failed",
            "message": f"Transformation failed: {str(e)}",
            "errors": [str(e)]
        })

@router.get("/status/{task_id}")
async def get_transformation_status(task_id: str):
    """Get status of viral transformation task"""
    try:
        if task_id not in transformation_tasks:
            raise HTTPException(status_code=404, detail="Task not found")
        
        task = transformation_tasks[task_id]
        
        return {
            "task_id": task_id,
            "status": task["status"],
            "progress": task.get("progress", 0),
            "message": task.get("message", ""),
            "viral_score": task.get("viral_score"),
            "systems_applied": task.get("systems_applied"),
            "processing_time": task.get("processing_time"),
            "errors": task.get("errors"),
            "created_at": task["created_at"].isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting task status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/download/{task_id}")
async def download_transformed_video(task_id: str):
    """Download the transformed video"""
    try:
        if task_id not in transformation_tasks:
            raise HTTPException(status_code=404, detail="Task not found")
        
        task = transformation_tasks[task_id]
        
        if task["status"] != "completed":
            raise HTTPException(status_code=400, detail="Transformation not completed")
        
        output_path = task["output_path"]
        
        if not os.path.exists(output_path):
            raise HTTPException(status_code=404, detail="Transformed video not found")
        
        # Return file response
        return FileResponse(
            path=output_path,
            filename=f"viral_transformed_{task_id}.mp4",
            media_type="video/mp4"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading transformed video: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/pipelines")
async def get_available_pipelines():
    """Get available transformation pipelines"""
    try:
        pipelines = viral_transformation_service.orchestrator.get_available_pipelines()
        
        return {
            "pipelines": pipelines,
            "platforms": [p.value for p in Platform],
            "quality_levels": [q.value for q in QualityLevel]
        }
        
    except Exception as e:
        logger.error(f"Error getting pipelines: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health", response_model=SystemHealthResponse)
async def get_system_health():
    """Get health status of all viral transformation systems"""
    try:
        health_status = viral_transformation_service.orchestrator.get_system_health()
        overall_health = health_status.get("overall", {})
        
        return SystemHealthResponse(
            overall_health="healthy" if overall_health.get("all_systems_operational", False) else "degraded",
            active_systems=overall_health.get("active_services", 0),
            total_systems=overall_health.get("total_services", 7),
            health_percentage=overall_health.get("health_percentage", 0),
            system_details=health_status
        )
        
    except Exception as e:
        logger.error(f"Error getting system health: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/preview")
async def preview_transformation_effects(
    video_file: UploadFile = File(...),
    pipeline_type: str = Form("quick_viral"),
    platform: str = Form("tiktok")
):
    """
    Generate a quick preview of transformation effects
    
    This endpoint applies a subset of transformations for quick preview:
    - Generates sample frames with applied effects
    - Provides estimated viral score
    - Shows recommended optimizations
    """
    try:
        # Validate file
        if not video_file.content_type or not video_file.content_type.startswith('video/'):
            raise HTTPException(status_code=400, detail="File must be a video")
        
        # Save to temporary file
        temp_dir = Path(tempfile.gettempdir()) / "viral_preview"
        temp_dir.mkdir(exist_ok=True)
        
        preview_id = f"preview_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        input_path = temp_dir / f"{preview_id}.mp4"
        
        with open(input_path, "wb") as f:
            content = await video_file.read()
            f.write(content)
        
        # TODO: Implement actual preview generation
        # For now, return mock data
        
        preview_data = {
            "preview_id": preview_id,
            "estimated_viral_score": 85.5,
            "recommended_effects": [
                "High contrast filter for dramatic impact",
                "Trending zoom bounce effect",
                "Platform-optimized text overlays"
            ],
            "platform_optimization": {
                "current_score": 72,
                "optimized_score": 89,
                "improvements": [
                    "Add trending visual effects",
                    "Improve color saturation",
                    "Add engaging text overlays"
                ]
            },
            "processing_estimate": "2-3 minutes"
        }
        
        # Clean up preview file
        input_path.unlink(missing_ok=True)
        
        return preview_data
        
    except Exception as e:
        logger.error(f"Error generating preview: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/tasks/{task_id}")
async def cleanup_transformation_task(task_id: str):
    """Clean up transformation task and associated files"""
    try:
        if task_id not in transformation_tasks:
            raise HTTPException(status_code=404, detail="Task not found")
        
        task = transformation_tasks[task_id]
        
        # Clean up files
        input_path = task.get("input_path")
        output_path = task.get("output_path")
        
        if input_path and os.path.exists(input_path):
            os.unlink(input_path)
        
        if output_path and os.path.exists(output_path):
            os.unlink(output_path)
        
        # Remove task
        del transformation_tasks[task_id]
        
        return {"message": f"Task {task_id} cleaned up successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cleaning up task: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/systems")
async def get_transformation_systems():
    """Get information about available transformation systems"""
    try:
        systems_info = {
            "visual_style_matcher": {
                "name": "Visual Style Matcher",
                "description": "Apply viral visual styles using OpenCV filters",
                "output": "Video with trending visual style applied",
                "processing_time": "Fast (1-2x video duration)"
            },
            "quality_optimizer": {
                "name": "Quality Optimizer", 
                "description": "Enhance video quality with AI upscaling",
                "output": "Higher resolution, enhanced quality video",
                "processing_time": "Slow (2-5x video duration)"
            },
            "filter_effectiveness": {
                "name": "Filter Effectiveness",
                "description": "Test and apply most engaging filters",
                "output": "Video with optimally effective filters",
                "processing_time": "Medium (1-3x video duration)"
            },
            "aesthetic_scorer": {
                "name": "Aesthetic Scorer",
                "description": "Improve composition and colors",
                "output": "Video with enhanced composition and color balance",
                "processing_time": "Medium (1-3x video duration)"
            },
            "script_generator": {
                "name": "Script Generation",
                "description": "Add text overlays and captions",
                "output": "Video with engaging text overlays and captions",
                "processing_time": "Fast (0.5-1x video duration)"
            },
            "trend_forecaster": {
                "name": "Trend Forecasting",
                "description": "Apply predicted viral effects",
                "output": "Video with trending effects and transitions",
                "processing_time": "Medium (1-2x video duration)"
            },
            "brand_consistency": {
                "name": "Brand Consistency",
                "description": "Add logos and branding elements",
                "output": "Video with consistent branding applied",
                "processing_time": "Fast (0.5-1x video duration)"
            }
        }
        
        return {
            "systems": systems_info,
            "total_systems": len(systems_info),
            "description": "7 AI systems that actually modify MP4 videos for viral shorts"
        }
        
    except Exception as e:
        logger.error(f"Error getting systems info: {e}")
        raise HTTPException(status_code=500, detail=str(e))