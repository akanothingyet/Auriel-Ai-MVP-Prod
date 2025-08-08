"""
Supabase Storage Integration for Video Upload
Handles video uploads to Supabase storage with JWT authentication
"""

import os
import json
import time
import uuid
import hashlib
import logging
from pathlib import Path
from typing import Dict, Optional, List, Any
from datetime import datetime

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, BackgroundTasks, Request, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import httpx
import aiofiles

# Configure logging first
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import commented out for now - these modules need to be created or paths fixed
# from backend.api.endpoints.progress_tracking import initialize_progress_for_upload, ProgressUpdate
# from backend.services.progress_estimator import get_progress_estimator, VideoCharacteristics
try:
    from backend.api.websocket_server import get_websocket_server
except ImportError as e:
    logger.warning(f"WebSocket server import failed: {e}")
    def get_websocket_server():
        return None

# Models
class UploadInitRequest(BaseModel):
    filename: str
    file_size: int
    content_type: str = "video/mp4"
    metadata: Optional[Dict[str, Any]] = None
    user_id: Optional[str] = None
    target_platform: Optional[str] = None
    target_duration: Optional[float] = None

class UploadResponse(BaseModel):
    upload_id: str
    storage_path: str
    public_url: Optional[str] = None
    signed_url: Optional[str] = None
    expires_at: Optional[str] = None

class UploadStatusResponse(BaseModel):
    upload_id: str
    status: str
    progress: float
    storage_path: Optional[str] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

# Router
router = APIRouter(prefix="/api/v1/storage", tags=["storage"])

# Processing status tracking
class ProcessingStatusResponse(BaseModel):
    upload_id: str
    job_id: Optional[str] = None
    processing_status: str
    processing_progress: Optional[float] = None
    processing_error: Optional[str] = None
    results_available: bool = False
    results_url: Optional[str] = None

# Supabase configuration
SUPABASE_URL = os.getenv("SUPABASE_URL", "http://localhost:54321")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
STORAGE_BUCKET = "videos"
MAX_FILE_SIZE = 10 * 1024 * 1024 * 1024  # 10GB

# Temporary upload tracking (in production, use Redis or database)
upload_sessions = {}

@router.post("/upload/init", response_model=UploadResponse)
async def initialize_upload(
    request: UploadInitRequest,
    authorization: Optional[str] = Header(None)
):
    """
    Initialize a video upload session with Supabase storage
    """
    try:
        # Validate file size
        if request.file_size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"File size exceeds maximum limit of {MAX_FILE_SIZE // (1024**3)}GB"
            )
        
        # Validate content type
        allowed_types = ["video/mp4", "video/avi", "video/mov", "video/mkv", "video/webm", "video/quicktime"]
        if request.content_type not in allowed_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid content type. Allowed types: {', '.join(allowed_types)}"
            )
        
        # Generate upload ID and storage path
        upload_id = f"upload_{uuid.uuid4().hex[:12]}"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = "".join(c for c in request.filename if c.isalnum() or c in "._-")
        storage_path = f"uploads/{timestamp}_{upload_id}_{safe_filename}"
        
        # Store upload session with user info
        upload_sessions[upload_id] = {
            "upload_id": upload_id,
            "filename": request.filename,
            "file_size": request.file_size,
            "content_type": request.content_type,
            "storage_path": storage_path,
            "status": "initialized",
            "progress": 0.0,
            "created_at": datetime.now().isoformat(),
            "metadata": request.metadata or {},
            "user_id": request.user_id or "anonymous",
            "target_platform": request.target_platform,
            "target_duration": request.target_duration
        }
        
        # Initialize progress tracking (commented out until module is available)
        # await initialize_progress_for_upload(
        #     upload_id=upload_id,
        #     user_id=request.user_id or "anonymous", 
        #     video_duration=request.metadata.get("duration_seconds") if request.metadata else None,
        #     file_size=request.file_size,
        #     metadata={
        #         "filename": request.filename,
        #         "target_platform": request.target_platform,
        #         "target_duration": request.target_duration
        #     }
        # )
        
        # Get JWT token from authorization header
        jwt_token = None
        if authorization and authorization.startswith("Bearer "):
            jwt_token = authorization.replace("Bearer ", "")
        
        # Create signed upload URL using Supabase storage API
        signed_url = await create_signed_upload_url(storage_path, jwt_token)
        
        logger.info(f"Initialized upload session: {upload_id} for file {request.filename}")
        
        return UploadResponse(
            upload_id=upload_id,
            storage_path=storage_path,
            signed_url=signed_url,
            expires_at=(datetime.now().timestamp() + 3600) * 1000  # 1 hour expiry
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to initialize upload: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/upload/debug")
async def debug_upload():
    """Debug endpoint to test upload configuration"""
    try:
        import os
        current_dir = os.getcwd()
        uploads_dir = os.path.join(current_dir, "uploads")
        
        # Test file creation
        test_content = b"debug test"
        test_file = os.path.join(uploads_dir, "debug_test.txt")
        
        os.makedirs(uploads_dir, exist_ok=True)
        with open(test_file, 'wb') as f:
            f.write(test_content)
        
        return {
            "status": "success",
            "current_dir": current_dir,
            "uploads_dir": uploads_dir,
            "test_file": test_file,
            "supabase_url": SUPABASE_URL,
            "supabase_key_set": bool(SUPABASE_ANON_KEY),
            "file_exists": os.path.exists(test_file)
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "current_dir": os.getcwd() if 'os' in locals() else "unknown"
        }

@router.post("/upload/direct")
async def direct_upload(
    file: UploadFile = File(...),
    authorization: Optional[str] = Header(None),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    user_id: Optional[str] = Form(None),
    target_platform: Optional[str] = Form(None),
    target_duration: Optional[str] = Form(None)
):
    """
    Direct file upload with AI processing integration
    """
    try:
        # Validate file exists
        if not file or not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Read file content
        content = await file.read()
        file_size = len(content)
        
        if file_size == 0:
            raise HTTPException(status_code=400, detail="Empty file")
        
        if file_size > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail=f"File too large: {file_size} bytes")
        
        # Generate simple storage info
        upload_id = f"upload_{uuid.uuid4().hex[:12]}"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = "".join(c for c in file.filename if c.isalnum() or c in "._-")
        storage_filename = f"{timestamp}_{upload_id}_{safe_filename}"
        
        # Simple local storage
        import os
        uploads_dir = os.path.join(os.getcwd(), "uploads")
        os.makedirs(uploads_dir, exist_ok=True)
        
        file_path = os.path.join(uploads_dir, storage_filename)
        
        # Write file
        with open(file_path, 'wb') as f:
            f.write(content)
        
        # Parse target duration if provided
        target_duration_float = None
        if target_duration:
            try:
                target_duration_float = float(target_duration)
            except (ValueError, TypeError):
                pass
        
        # Create upload record with AI processing metadata
        upload_record = {
            "upload_id": upload_id,
            "filename": file.filename,
            "file_size": file_size,
            "content_type": file.content_type,
            "storage_path": storage_filename,
            "local_path": file_path,
            "status": "uploaded",
            "progress": 100.0,
            "created_at": datetime.now().isoformat(),
            "completed_at": datetime.now().isoformat(),
            "user_id": user_id or "anonymous",
            "target_platform": target_platform,
            "target_duration": target_duration_float,
            "metadata": {
                "processing_enabled": True,
                "ai_systems_target": 52
            }
        }
        
        upload_sessions[upload_id] = upload_record
        
        # Trigger AI processing in background
        background_tasks.add_task(
            trigger_ai_processing, 
            upload_id, 
            file_path,
            user_id or "anonymous",
            target_platform,
            target_duration_float
        )
        logger.info("AI processing enabled and triggered in background - reloaded")
        
        logger.info(f"Upload completed successfully for {upload_id}")
        
        return {
            "success": True,
            "upload_id": upload_id,
            "filename": file.filename,
            "storage_path": storage_filename,
            "file_size": file_size,
            "message": "File uploaded successfully - AI processing started",
            "ai_processing": True,
            "processing_status": "starting"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed with detailed error: {e}", exc_info=True)
        # Return the actual error for debugging
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.get("/upload/status/{upload_id}", response_model=UploadStatusResponse)
async def get_upload_status(upload_id: str):
    """
    Get upload status
    """
    if upload_id not in upload_sessions:
        raise HTTPException(status_code=404, detail="Upload session not found")
    
    session = upload_sessions[upload_id]
    
    return UploadStatusResponse(
        upload_id=upload_id,
        status=session["status"],
        progress=session["progress"],
        storage_path=session.get("storage_path"),
        metadata=session.get("metadata")
    )


@router.get("/upload/{upload_id}/processing", response_model=ProcessingStatusResponse)
async def get_processing_status(upload_id: str):
    """
    Get AI processing status for an uploaded video with graceful fallback
    """
    # If upload session not found, return a graceful response instead of 404
    if upload_id not in upload_sessions:
        logger.warning(f"Upload session {upload_id} not found in memory - likely from previous server instance")
        
        # Check if this looks like a valid upload ID format
        if upload_id.startswith("upload_") and len(upload_id) > 10:
            # Return a "completed without AI" status to stop polling
            return ProcessingStatusResponse(
                upload_id=upload_id,
                job_id=None,
                processing_status="upload_completed_no_processing",
                processing_error="Upload session expired - file was uploaded successfully but AI processing is not available",
                results_available=False
            )
        else:
            # Invalid format, return error
            raise HTTPException(status_code=404, detail="Invalid upload ID format")
    
    session = upload_sessions[upload_id]
    job_id = session.get("job_id")
    
    processing_response = ProcessingStatusResponse(
        upload_id=upload_id,
        job_id=job_id,
        processing_status=session.get("status", "unknown"),
        processing_error=session.get("error"),
        results_available=False
    )
    
    # If we have a job ID, check with AI orchestrator directly
    if job_id:
        try:
            from enhanced_ai_orchestrator import EnhancedAIOrchestrator
            orchestrator = EnhancedAIOrchestrator()
            
            # Enhanced orchestrator handles processing differently
            # Status tracking is managed through active_jobs if available
            if hasattr(orchestrator, 'active_jobs') and job_id in orchestrator.active_jobs:
                job_info = orchestrator.active_jobs[job_id]
                processing_response.processing_status = "processing"
                processing_response.processing_progress = 75.0  # Assume in progress
            else:
                processing_response.processing_status = "completed"
                processing_response.processing_progress = 100.0
                
                # Check if results are available for completed jobs
                processing_response.results_available = True
                processing_response.results_url = f"/api/v1/storage/upload/{upload_id}/results"
                    
                # Update session with latest status
                session["ai_processing_stage"] = processing_response.processing_status
                session["ai_processing_progress"] = processing_response.processing_progress
                session["last_status_check"] = datetime.now().isoformat()
                        
        except Exception as e:
            logger.warning(f"Failed to get job status from AI orchestrator: {e}")
            processing_response.processing_error = f"Status check failed: {str(e)}"
    
    return processing_response

@router.get("/upload/{upload_id}/results")
async def get_processing_results(upload_id: str):
    """
    Get AI processing results for an uploaded video
    """
    if upload_id not in upload_sessions:
        raise HTTPException(status_code=404, detail="Upload session not found")
    
    session = upload_sessions[upload_id]
    job_id = session.get("job_id")
    
    if not job_id:
        raise HTTPException(status_code=404, detail="No processing job found for this upload")
    
    try:
        from enhanced_ai_orchestrator import EnhancedAIOrchestrator
        orchestrator = EnhancedAIOrchestrator()
        
        # Enhanced orchestrator uses different job tracking
        # For now, assume processing is complete if clips directory exists
        clips_dir = Path("clips")
        if not clips_dir.exists() or not any(clips_dir.glob("*")):
            raise HTTPException(status_code=404, detail="Processing not yet completed")
        
        # Return results data structure
        return {
            "upload_id": upload_id,
            "job_id": job_id,
            "status": "completed",
            "stage": "completed", 
            "progress": 100.0,
            "results": {
                "clips_generated": len(list(clips_dir.glob("*.mp4"))),
                "clips_directory": str(clips_dir.absolute())
            }
        }
        
    except ImportError:
        raise HTTPException(status_code=503, detail="AI orchestrator not available")
    except Exception as e:
        logger.error(f"Failed to get processing results: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve results: {str(e)}")

@router.post("/upload/complete/{upload_id}")
async def complete_upload(
    upload_id: str,
    background_tasks: BackgroundTasks
):
    """
    Mark upload as complete and trigger processing
    """
    if upload_id not in upload_sessions:
        raise HTTPException(status_code=404, detail="Upload session not found")
    
    session = upload_sessions[upload_id]
    
    # Update session status
    session["status"] = "completed"
    session["progress"] = 100.0
    session["completed_at"] = datetime.now().isoformat()
    
    # Trigger video processing
    background_tasks.add_task(
        trigger_video_processing, 
        upload_id, 
        session["storage_path"]
    )
    
    return {
        "success": True,
        "upload_id": upload_id,
        "message": "Upload completed successfully",
        "storage_path": session["storage_path"]
    }

@router.delete("/upload/{upload_id}")
async def cancel_upload(upload_id: str):
    """
    Cancel an upload session
    """
    if upload_id not in upload_sessions:
        raise HTTPException(status_code=404, detail="Upload session not found")
    
    session = upload_sessions[upload_id]
    
    # Update status
    session["status"] = "cancelled"
    
    # TODO: Clean up any partial uploads from Supabase storage
    
    return {
        "success": True,
        "upload_id": upload_id,
        "message": "Upload cancelled"
    }

# Helper functions

async def create_signed_upload_url(storage_path: str, jwt_token: Optional[str] = None) -> str:
    """
    Create a signed URL for uploading to Supabase storage
    """
    try:
        # Use service key for creating signed URLs
        headers = {
            "apikey": SUPABASE_SERVICE_KEY or SUPABASE_ANON_KEY,
            "Authorization": f"Bearer {jwt_token or SUPABASE_SERVICE_KEY or SUPABASE_ANON_KEY}"
        }
        
        # Create signed URL endpoint
        url = f"{SUPABASE_URL}/storage/v1/object/upload/sign/{STORAGE_BUCKET}/{storage_path}"
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                return data.get("signedURL", "")
            else:
                logger.error(f"Failed to create signed URL: {response.text}")
                return ""
                
    except Exception as e:
        logger.error(f"Error creating signed URL: {e}")
        return ""

async def upload_to_supabase(
    storage_path: str, 
    content: bytes, 
    content_type: str,
    jwt_token: Optional[str] = None
) -> bool:
    """
    Upload file content to Supabase storage with local fallback
    """
    logger.info(f"Upload function called - SUPABASE_URL: {SUPABASE_URL}, SUPABASE_ANON_KEY: {'[SET]' if SUPABASE_ANON_KEY else '[EMPTY]'}")
    
    # First try Supabase if properly configured
    if SUPABASE_URL and SUPABASE_URL != "http://localhost:54321" and SUPABASE_ANON_KEY:
        logger.info("Attempting Supabase upload")
        try:
            headers = {
                "apikey": SUPABASE_ANON_KEY,
                "Authorization": f"Bearer {jwt_token or SUPABASE_ANON_KEY}",
                "Content-Type": content_type
            }
            
            url = f"{SUPABASE_URL}/storage/v1/object/{STORAGE_BUCKET}/{storage_path}"
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url, 
                    content=content, 
                    headers=headers,
                    timeout=30.0  # Reduced timeout for quicker fallback
                )
                
                if response.status_code in [200, 201]:
                    logger.info(f"Successfully uploaded to Supabase: {storage_path}")
                    return True
                else:
                    logger.warning(f"Supabase upload failed: {response.status_code} - {response.text}")
        except Exception as e:
            logger.warning(f"Supabase upload error, falling back to local storage: {e}")
    else:
        logger.info("Skipping Supabase upload - using local storage directly")
    
    # Fallback to local storage
    logger.info("Starting local storage upload")
    try:
        # Simple approach - just use current directory uploads folder
        import os
        current_dir = os.getcwd()
        uploads_dir = os.path.join(current_dir, "uploads")
        
        # Ensure uploads directory exists
        os.makedirs(uploads_dir, exist_ok=True)
        
        logger.info(f"Current directory: {current_dir}")
        logger.info(f"Uploads directory: {uploads_dir}")
        logger.info(f"Storage path: {storage_path}")
        logger.info(f"Content size: {len(content)} bytes")
        
        # Simple filename - just use the last part of storage_path
        filename = os.path.basename(storage_path)
        file_path = os.path.join(uploads_dir, filename)
        
        logger.info(f"Final file path: {file_path}")
        
        # Write file
        with open(file_path, 'wb') as f:
            f.write(content)
        
        logger.info(f"Successfully uploaded to local storage: {file_path}")
        return True
        
    except Exception as e:
        logger.error(f"Local storage upload failed: {e}", exc_info=True)
        return False

async def trigger_ai_processing(
    upload_id: str, 
    video_path: str,
    user_id: str,
    target_platform: Optional[str] = None,
    target_duration: Optional[float] = None
):
    """
    Trigger AI processing using the local AI orchestrator
    """
    try:
        logger.info(f"🤖 Starting AI processing for upload {upload_id}")
        
        # Update session status
        if upload_id in upload_sessions:
            upload_sessions[upload_id]["status"] = "ai_processing"
            upload_sessions[upload_id]["processing_started_at"] = datetime.now().isoformat()
        
        # Try to get the AI orchestrator - but don't fail upload if it's not available
        orchestrator = None
        try:
            from enhanced_ai_orchestrator import EnhancedAIOrchestrator
            orchestrator = EnhancedAIOrchestrator()
            
            # Check if orchestrator is ready
            status = orchestrator.get_system_status()
            if not status.get('system_ready', False):
                logger.warning("AI orchestrator not ready, will queue for later processing")
                orchestrator = None
        except Exception as e:
            logger.warning(f"AI orchestrator not available: {e}")
            orchestrator = None
        
        # If orchestrator is available, start AI processing
        if orchestrator:
            try:
                # Start video processing through the full AI pipeline
                logger.info(f"🚀 Processing video through 52 AI systems for {upload_id}")
                
                status = orchestrator.get_system_status()
                
                # Initialize the orchestrator with real AI systems
                await orchestrator.initialize()
                
                # Process video with pre-transcription and real AI systems
                result = await orchestrator.process_video(
                    video_path=video_path,
                    user_id=user_id
                )
                
                job_id = f"enhanced_{upload_id}_{int(datetime.now().timestamp())}"
                
                # Update session with job ID
                if upload_id in upload_sessions:
                    upload_sessions[upload_id]["job_id"] = job_id
                    upload_sessions[upload_id]["status"] = "ai_processing_active"
                    upload_sessions[upload_id]["ai_systems_count"] = status.get('systems_loaded', 0)
                    
                logger.info(f"✅ AI processing started with job ID: {job_id}")
                logger.info(f"🎯 Using {status.get('systems_loaded', 0)} AI systems")
                
                # Emit progress update via WebSocket if available
                ws_server = get_websocket_server()
                if ws_server:
                    try:
                        await ws_server.emit_progress(upload_id, {
                            'status': 'ai_processing_started',
                            'progress_percent': 10.0,
                            'stage': 'intake',
                            'job_id': job_id,
                            'ai_systems_active': status.get('systems_loaded', 0),
                            'estimated_time_remaining': 600  # 10 minutes for full pipeline
                        })
                    except Exception as e:
                        logger.warning(f"Failed to emit progress: {e}")
                
                return job_id
                
            except Exception as ai_error:
                logger.error(f"❌ AI processing failed: {ai_error}")
                # Update session with error but don't raise - upload should still succeed
                if upload_id in upload_sessions:
                    upload_sessions[upload_id]["status"] = "uploaded_ai_failed"
                    upload_sessions[upload_id]["ai_error"] = str(ai_error)
                return None
        else:
            # No orchestrator available, just mark as uploaded without AI processing
            logger.info(f"📁 File uploaded successfully but AI processing not available for {upload_id}")
            if upload_id in upload_sessions:
                upload_sessions[upload_id]["status"] = "uploaded_no_ai"
            return None
    
    except Exception as e:
        logger.error(f"❌ Unexpected error in AI processing: {e}", exc_info=True)
        # Update session with error
        if upload_id in upload_sessions:
            upload_sessions[upload_id]["status"] = "ai_processing_failed"
            upload_sessions[upload_id]["ai_error"] = str(e)
        return None

async def trigger_video_processing(upload_id: str, storage_path: str):
    """
    Legacy trigger function - redirects to AI processing
    """
    if upload_id not in upload_sessions:
        logger.error(f"Upload session {upload_id} not found")
        return
        
    upload_session = upload_sessions[upload_id]
    video_path = upload_session.get("local_path", storage_path)
    user_id = upload_session.get("user_id", "anonymous")
    target_platform = upload_session.get("target_platform")
    target_duration = upload_session.get("target_duration")
    
    await trigger_ai_processing(
        upload_id=upload_id,
        video_path=video_path,
        user_id=user_id,
        target_platform=target_platform,
        target_duration=target_duration
    )


async def store_job_mapping(upload_id: str, job_id: str, user_id: str, storage_path: str):
    """
    Store the mapping between upload ID and processing job ID
    """
    try:
        # Store in Supabase database
        async with httpx.AsyncClient() as client:
            headers = {
                "apikey": SUPABASE_ANON_KEY,
                "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
                "Content-Type": "application/json"
            }
            
            # Insert into processing_jobs table
            response = await client.post(
                f"{SUPABASE_URL}/rest/v1/processing_jobs",
                headers=headers,
                json={
                    "upload_id": upload_id,
                    "job_id": job_id,
                    "user_id": user_id,
                    "storage_path": storage_path,
                    "status": "processing",
                    "created_at": datetime.now().isoformat(),
                    "metadata": {
                        "source": "supabase_upload",
                        "storage_bucket": STORAGE_BUCKET
                    }
                }
            )
            
            if response.status_code in [200, 201]:
                logger.info(f"Stored job mapping: {upload_id} -> {job_id}")
            else:
                logger.warning(f"Failed to store job mapping: {response.status_code}")
                
    except Exception as e:
        logger.error(f"Error storing job mapping: {e}")
        # Non-critical error, continue processing

# CORS configuration helper
def configure_cors(app):
    """
    Configure CORS for the upload endpoints
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://localhost:3001",
            "http://localhost:54321",  # Supabase Studio
            "https://localhost:3000",
        ],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "X-Requested-With",
            "X-Upload-Content-Length",
            "X-Upload-Content-Type",
            "tus-resumable",
            "upload-length",
            "upload-metadata",
        ],
        expose_headers=[
            "Location",
            "Upload-Offset",
            "Upload-Length",
        ],
    )