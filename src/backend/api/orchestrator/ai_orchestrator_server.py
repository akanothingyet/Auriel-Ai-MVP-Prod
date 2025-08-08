"""
AI Orchestrator FastAPI Server
Runs on port 8002 and coordinates all AI systems for video processing
"""

import os
import sys
import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn
import httpx

# Add project root to path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.api.orchestrator.ai_orchestrator import get_ai_orchestrator, ProcessingStage
from backend.api.orchestrator.ai_orchestrator_full import get_full_ai_orchestrator
from backend.core.video_processor import VideoProcessor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Auriel AI Orchestrator",
    description="AI orchestration service for video processing",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class ProcessVideoRequest(BaseModel):
    video_id: str
    video_url: Optional[str] = None
    video_path: Optional[str] = None
    storage_path: Optional[str] = None
    user_id: str = "anonymous"
    target_platform: Optional[str] = None
    target_duration: Optional[float] = None
    processing_options: Optional[Dict[str, Any]] = None

class JobStatusResponse(BaseModel):
    job_id: str
    video_id: str
    user_id: str
    stage: str
    progress: float
    start_time: str
    estimated_completion: Optional[str] = None
    error_message: Optional[str] = None
    results_available: bool
    current_stage_description: str

class HealthResponse(BaseModel):
    status: str
    orchestrator_ready: bool
    systems_loaded: int
    total_systems: int
    database_connected: bool
    timestamp: str

# Global instances
ai_orchestrator = None
full_ai_orchestrator = None
video_processor = None
temp_dir = Path("/tmp/auriel_ai_orchestrator")
temp_dir.mkdir(exist_ok=True)

# Flag to use full AI orchestrator with all 52 systems
USE_FULL_AI_ORCHESTRATOR = True

@app.on_event("startup")
async def startup_event():
    """Initialize AI orchestrator and systems on startup"""
    global ai_orchestrator, full_ai_orchestrator, video_processor
    
    try:
        logger.info("🚀 Starting AI Orchestrator server...")
        
        if USE_FULL_AI_ORCHESTRATOR:
            # Initialize Full AI orchestrator with all 52 systems
            logger.info("🧠 Initializing Full AI Orchestrator with all 52 systems...")
            full_ai_orchestrator = get_full_ai_orchestrator()
            init_result = await full_ai_orchestrator.initialize()
            
            if not init_result['success']:
                logger.error(f"Failed to initialize Full AI orchestrator: {init_result.get('error')}")
                raise Exception("Full AI orchestrator initialization failed")
            
            logger.info(f"✅ Full AI Orchestrator ready with {init_result['systems_loaded']}/{init_result['total_systems']} systems")
        else:
            # Initialize standard AI orchestrator (3 systems)
            ai_orchestrator = get_ai_orchestrator()
            init_result = await ai_orchestrator.initialize()
            
            if not init_result['success']:
                logger.error(f"Failed to initialize AI orchestrator: {init_result.get('error')}")
                raise Exception("AI orchestrator initialization failed")
            
            logger.info(f"✅ AI Orchestrator ready with {init_result['systems_loaded']} systems")
        
        # Initialize video processor
        video_processor = VideoProcessor(
            working_directory=str(temp_dir / "video_processing"),
            max_workers=4
        )
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}")
        raise

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    try:
        orchestrator = full_ai_orchestrator if USE_FULL_AI_ORCHESTRATOR else ai_orchestrator
        
        if not orchestrator:
            return HealthResponse(
                status="unhealthy",
                orchestrator_ready=False,
                systems_loaded=0,
                total_systems=52,
                database_connected=False,
                timestamp=datetime.now().isoformat()
            )
        
        health_status = await orchestrator.health_check()
        system_status = orchestrator.get_system_status()
        
        return HealthResponse(
            status=health_status['overall_health'],
            orchestrator_ready=system_status['system_ready'],
            systems_loaded=system_status['systems_loaded'],
            total_systems=system_status['total_systems_target'],
            database_connected=health_status['database'],
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="error",
            orchestrator_ready=False,
            systems_loaded=0,
            total_systems=52,
            database_connected=False,
            timestamp=datetime.now().isoformat()
        )

@app.post("/process")
async def process_video(
    request: ProcessVideoRequest,
    background_tasks: BackgroundTasks
):
    """Process video through AI orchestrator pipeline"""
    try:
        orchestrator = full_ai_orchestrator if USE_FULL_AI_ORCHESTRATOR else ai_orchestrator
        
        if not orchestrator or not orchestrator.system_status['ready']:
            raise HTTPException(
                status_code=503,
                detail="AI orchestrator not ready"
            )
        
        # Determine video source
        video_path = None
        
        if request.video_path:
            video_path = request.video_path
        elif request.video_url:
            # Download video from URL
            video_path = await download_video(request.video_url, request.video_id)
        elif request.storage_path:
            # Construct Supabase URL and download
            supabase_url = os.getenv("SUPABASE_URL", "http://localhost:54321")
            video_url = f"{supabase_url}/storage/v1/object/public/videos/{request.storage_path}"
            video_path = await download_video(video_url, request.video_id)
        else:
            raise HTTPException(
                status_code=400,
                detail="Must provide video_path, video_url, or storage_path"
            )
        
        # Submit to AI orchestrator
        job_id = await orchestrator.process_video_full_pipeline(
            video_id=request.video_id,
            video_path=video_path,
            user_id=request.user_id,
            target_platform=request.target_platform,
            target_duration=request.target_duration,
            processing_options=request.processing_options
        )
        
        logger.info(f"✅ Started processing job {job_id} for video {request.video_id}")
        
        return {
            "success": True,
            "job_id": job_id,
            "video_id": request.video_id,
            "message": "Video processing started successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to process video: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process video: {str(e)}"
        )

@app.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get status of a processing job"""
    try:
        orchestrator = full_ai_orchestrator if USE_FULL_AI_ORCHESTRATOR else ai_orchestrator
        
        if not orchestrator:
            raise HTTPException(
                status_code=503,
                detail="AI orchestrator not ready"
            )
        
        job_status = orchestrator.get_job_status(job_id)
        
        if not job_status:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )
        
        return JobStatusResponse(**job_status)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get job status: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get job status: {str(e)}"
        )

@app.get("/jobs/{job_id}/results")
async def get_job_results(job_id: str):
    """Get processing results for a completed job"""
    try:
        orchestrator = full_ai_orchestrator if USE_FULL_AI_ORCHESTRATOR else ai_orchestrator
        
        if not orchestrator:
            raise HTTPException(
                status_code=503,
                detail="AI orchestrator not ready"
            )
        
        job_status = orchestrator.get_job_status(job_id)
        
        if not job_status:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )
        
        if job_status['stage'] != ProcessingStage.COMPLETED.value:
            raise HTTPException(
                status_code=202,
                detail=f"Job still processing: {job_status['stage']}"
            )
        
        # Get job from active jobs
        job = orchestrator.active_jobs.get(job_id)
        if not job or not job.results:
            raise HTTPException(
                status_code=404,
                detail="Results not found"
            )
        
        return {
            "success": True,
            "job_id": job_id,
            "video_id": job.video_id,
            "results": job.results,
            "processing_time": (datetime.now() - job.start_time).total_seconds()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get job results: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get job results: {str(e)}"
        )

@app.get("/system/status")
async def get_system_status():
    """Get overall system status"""
    try:
        orchestrator = full_ai_orchestrator if USE_FULL_AI_ORCHESTRATOR else ai_orchestrator
        
        if not orchestrator:
            return {
                "system_ready": False,
                "message": "AI orchestrator not initialized"
            }
        
        return orchestrator.get_system_status()
        
    except Exception as e:
        logger.error(f"Failed to get system status: {e}")
        return {
            "system_ready": False,
            "error": str(e)
        }

# Helper functions

async def download_video(video_url: str, video_id: str) -> str:
    """Download video from URL to temporary location"""
    try:
        video_path = temp_dir / f"{video_id}.mp4"
        
        async with httpx.AsyncClient() as client:
            logger.info(f"📥 Downloading video from {video_url}")
            
            response = await client.get(
                video_url,
                follow_redirects=True,
                timeout=300.0  # 5 minute timeout
            )
            
            if response.status_code != 200:
                raise Exception(f"Failed to download video: {response.status_code}")
            
            # Save to temporary file
            with open(video_path, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"✅ Downloaded video to {video_path}")
            return str(video_path)
            
    except Exception as e:
        logger.error(f"Failed to download video: {e}")
        raise

@app.get("/system/ai-health")
async def get_ai_systems_health():
    """Get detailed health status of all AI systems"""
    try:
        if USE_FULL_AI_ORCHESTRATOR and full_ai_orchestrator:
            return await full_ai_orchestrator.get_ai_systems_health()
        else:
            return {
                "status": "limited",
                "message": "Using standard orchestrator with limited AI systems"
            }
    except Exception as e:
        logger.error(f"Failed to get AI systems health: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get AI systems health: {str(e)}"
        )

@app.post("/system/restart-ai-systems")
async def restart_ai_systems():
    """Attempt to restart failed AI systems"""
    try:
        if USE_FULL_AI_ORCHESTRATOR and full_ai_orchestrator:
            result = await full_ai_orchestrator.restart_failed_systems()
            return result
        else:
            return {
                "status": "unavailable",
                "message": "System restart only available with full AI orchestrator"
            }
    except Exception as e:
        logger.error(f"Failed to restart AI systems: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to restart AI systems: {str(e)}"
        )

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down AI Orchestrator server...")
    
    # Cleanup temporary files
    import shutil
    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)

if __name__ == "__main__":
    # Run server on port 8002
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8002,
        log_level="info",
        reload=False
    )