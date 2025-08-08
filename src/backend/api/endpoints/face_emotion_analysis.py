"""
Face & Emotion Analysis API Endpoints

Secure API endpoints for face and emotion intelligence analysis with
comprehensive security controls.
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, validator
import asyncio
from datetime import datetime
from pathlib import Path
import tempfile
import os

from ..auth import require_auth, get_current_user
from ...python.core.security.rate_limiter import RateLimiter
from ...agents.ai_ml.face_emotion_intelligence.secure_face_emotion_system import (
    SecureFaceEmotionSystem, FaceEmotionSecurityConfig
)
from ...agents.ai_ml.face_emotion_intelligence.face_emotion_validator import FaceEmotionValidator


# Rate limiters for different operations
analysis_rate_limiter = RateLimiter(max_calls=10, time_window=60)  # 10 per minute
insights_rate_limiter = RateLimiter(max_calls=30, time_window=60)  # 30 per minute
learning_rate_limiter = RateLimiter(max_calls=5, time_window=60)   # 5 per minute

# Initialize secure system
security_config = FaceEmotionSecurityConfig(
    require_authentication=True,
    max_requests_per_hour=100,
    enable_adversarial_detection=True,
    anonymize_faces=True
)
secure_face_system = SecureFaceEmotionSystem(security_config)
validator = FaceEmotionValidator()

router = APIRouter(prefix="/api/v1/face-emotion", tags=["face-emotion"])


class FaceEmotionAnalysisRequest(BaseModel):
    """Request model for face emotion analysis"""
    platform: str = Field(default="default", description="Target platform")
    content_type: str = Field(default="general", description="Content type")
    performance_data: Optional[Dict[str, float]] = Field(default=None, description="Performance metrics")
    skip_privacy_check: bool = Field(default=False, description="Skip privacy protection (requires admin)")
    enable_learning: bool = Field(default=True, description="Enable learning from this analysis")
    
    @validator('platform')
    def validate_platform(cls, v):
        allowed = ['default', 'youtube', 'tiktok', 'instagram', 'twitter', 'facebook', 'linkedin']
        if v.lower() not in allowed:
            raise ValueError(f"Platform must be one of {allowed}")
        return v.lower()
    
    @validator('content_type')
    def validate_content_type(cls, v):
        allowed = ['general', 'tutorial', 'entertainment', 'vlog', 'news', 
                  'educational', 'commercial', 'reaction']
        if v.lower() not in allowed:
            raise ValueError(f"Content type must be one of {allowed}")
        return v.lower()
    
    @validator('performance_data')
    def validate_performance_data(cls, v):
        if v is not None:
            for key, value in v.items():
                if not isinstance(value, (int, float)) or value < 0 or value > 1:
                    raise ValueError(f"Performance metric {key} must be between 0 and 1")
        return v


class FaceEmotionAnalysisResponse(BaseModel):
    """Response model for face emotion analysis"""
    success: bool
    video_id: str
    timestamp: datetime
    emotion_engagement_score: float
    face_quality_score: float
    viral_potential: float
    key_insights: List[str]
    optimization_suggestions: List[str]
    platform_specific_advice: List[str]
    privacy_protected: bool
    processing_time_seconds: float
    security_warnings: Optional[List[str]] = None


class FaceEmotionLearningRequest(BaseModel):
    """Request model for learning from performance"""
    video_id: str
    actual_performance: Dict[str, float]
    platform: str
    
    @validator('actual_performance')
    def validate_performance(cls, v):
        required_metrics = ['engagement_rate']
        for metric in required_metrics:
            if metric not in v:
                raise ValueError(f"Missing required metric: {metric}")
        
        for key, value in v.items():
            if not isinstance(value, (int, float)) or value < 0 or value > 1:
                raise ValueError(f"Performance metric {key} must be between 0 and 1")
        return v


class PlatformInsightsResponse(BaseModel):
    """Response model for platform insights"""
    platform: str
    total_analyses: int
    average_viral_potential: float
    top_patterns: List[str]
    common_issues: List[str]
    recommendations: Dict[str, Any]


class SecurityStatusResponse(BaseModel):
    """Response model for security status"""
    authentication_enabled: bool
    adversarial_detection_enabled: bool
    privacy_protection_enabled: bool
    active_analyses: int
    active_users: int
    rate_limit_config: Dict[str, int]
    retention_policy: Dict[str, Any]


@router.post("/analyze", response_model=FaceEmotionAnalysisResponse)
async def analyze_face_emotion(
    file: UploadFile = File(...),
    request: FaceEmotionAnalysisRequest = FaceEmotionAnalysisRequest(),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    auth=Depends(require_auth)
):
    """
    Analyze face and emotion patterns in uploaded video.
    
    Requires authentication. Rate limited to 10 requests per minute.
    """
    start_time = datetime.now()
    temp_path = None
    
    try:
        # Rate limiting
        user_id = auth.get('user_id', 'unknown')
        if not analysis_rate_limiter.check_limit(user_id):
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Max 10 analyses per minute."
            )
        
        # Check file type
        if not file.filename.lower().endswith(('.mp4', '.avi', '.mov', '.webm', '.mkv')):
            raise HTTPException(
                status_code=400,
                detail="Invalid file type. Supported: mp4, avi, mov, webm, mkv"
            )
        
        # Check file size (basic check)
        file_size = 0
        chunk_size = 1024 * 1024  # 1MB chunks
        max_size = security_config.max_video_size_mb * 1024 * 1024
        
        # Save uploaded file
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp:
            temp_path = tmp.name
            while chunk := await file.read(chunk_size):
                file_size += len(chunk)
                if file_size > max_size:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large. Maximum size: {security_config.max_video_size_mb}MB"
                    )
                tmp.write(chunk)
        
        # Check admin permission for privacy skip
        if request.skip_privacy_check:
            user_roles = auth.get('roles', [])
            if 'admin' not in user_roles:
                raise HTTPException(
                    status_code=403,
                    detail="Admin role required to skip privacy protection"
                )
        
        # Get session ID
        session_id = auth.get('session_id', str(user_id))
        
        # Perform analysis
        result = secure_face_system.analyze_video(
            video_path=temp_path,
            session_id=session_id,
            platform=request.platform,
            content_type=request.content_type,
            performance_data=request.performance_data,
            skip_privacy_check=request.skip_privacy_check
        )
        
        # Schedule cleanup
        background_tasks.add_task(cleanup_temp_file, temp_path)
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Prepare response
        response = FaceEmotionAnalysisResponse(
            success=True,
            video_id=result.video_id,
            timestamp=result.timestamp,
            emotion_engagement_score=result.emotion_engagement_score,
            face_quality_score=result.face_quality_score,
            viral_potential=result.viral_potential,
            key_insights=result.key_insights[:10],  # Limit to 10
            optimization_suggestions=result.optimization_suggestions[:5],  # Limit to 5
            platform_specific_advice=result.platform_specific_advice[:3],  # Limit to 3
            privacy_protected=getattr(result, 'privacy_protected', True),
            processing_time_seconds=processing_time,
            security_warnings=getattr(result, 'security_warnings', None)
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        # Clean up on error
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except:
                pass
        
        # Log error securely (without exposing internal details)
        import logging
        logging.error(f"Face emotion analysis error: {str(e)}")
        
        raise HTTPException(
            status_code=500,
            detail="Analysis failed. Please try again or contact support."
        )


@router.post("/learn")
async def learn_from_performance(
    request: FaceEmotionLearningRequest,
    auth=Depends(require_auth)
):
    """
    Submit actual performance data for learning.
    
    Requires authentication. Rate limited to 5 requests per minute.
    """
    try:
        # Rate limiting
        user_id = auth.get('user_id', 'unknown')
        if not learning_rate_limiter.check_limit(user_id):
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Max 5 learning requests per minute."
            )
        
        # Get session ID
        session_id = auth.get('session_id', str(user_id))
        
        # Submit learning data
        secure_face_system.learn_from_feedback(
            session_id=session_id,
            video_id=request.video_id,
            actual_performance=request.actual_performance,
            platform=request.platform
        )
        
        return JSONResponse(
            content={
                "success": True,
                "message": "Performance data recorded for learning",
                "video_id": request.video_id
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail="Failed to record performance data"
        )


@router.get("/insights/{platform}", response_model=PlatformInsightsResponse)
async def get_platform_insights(
    platform: str,
    auth=Depends(require_auth)
):
    """
    Get insights for a specific platform.
    
    Requires authentication. Rate limited to 30 requests per minute.
    """
    try:
        # Rate limiting
        user_id = auth.get('user_id', 'unknown')
        if not insights_rate_limiter.check_limit(user_id):
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Max 30 requests per minute."
            )
        
        # Validate platform
        allowed_platforms = ['youtube', 'tiktok', 'instagram', 'twitter', 'facebook', 'linkedin']
        if platform.lower() not in allowed_platforms:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid platform. Must be one of {allowed_platforms}"
            )
        
        # Get session ID
        session_id = auth.get('session_id', str(user_id))
        
        # Get insights
        insights = secure_face_system.get_platform_insights(
            session_id=session_id,
            platform=platform.lower()
        )
        
        return PlatformInsightsResponse(**insights)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve platform insights"
        )


@router.get("/security/status", response_model=SecurityStatusResponse)
async def get_security_status(
    auth=Depends(require_auth)
):
    """
    Get current security status of the face emotion system.
    
    Requires authentication with admin role.
    """
    # Check admin permission
    user_roles = auth.get('roles', [])
    if 'admin' not in user_roles:
        raise HTTPException(
            status_code=403,
            detail="Admin role required to view security status"
        )
    
    try:
        status = secure_face_system.get_security_status()
        return SecurityStatusResponse(**status)
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve security status"
        )


@router.post("/security/cleanup")
async def cleanup_expired_data(
    auth=Depends(require_auth)
):
    """
    Trigger cleanup of expired face emotion data.
    
    Requires authentication with admin role.
    """
    # Check admin permission
    user_roles = auth.get('roles', [])
    if 'admin' not in user_roles:
        raise HTTPException(
            status_code=403,
            detail="Admin role required to trigger cleanup"
        )
    
    try:
        secure_face_system.cleanup_expired_data()
        
        return JSONResponse(
            content={
                "success": True,
                "message": "Cleanup completed successfully",
                "timestamp": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail="Cleanup failed"
        )


@router.get("/health")
async def health_check():
    """
    Health check endpoint for the face emotion analysis service.
    
    No authentication required.
    """
    try:
        # Basic health checks
        health_status = {
            "service": "face-emotion-analysis",
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "components": {
                "secure_system": secure_face_system is not None,
                "validator": validator is not None,
                "rate_limiters": all([
                    analysis_rate_limiter is not None,
                    insights_rate_limiter is not None,
                    learning_rate_limiter is not None
                ])
            }
        }
        
        return JSONResponse(content=health_status)
        
    except Exception as e:
        return JSONResponse(
            content={
                "service": "face-emotion-analysis",
                "status": "unhealthy",
                "timestamp": datetime.now().isoformat(),
                "error": "Health check failed"
            },
            status_code=503
        )


# Helper functions
async def cleanup_temp_file(file_path: str):
    """Clean up temporary file after processing"""
    try:
        if os.path.exists(file_path):
            os.unlink(file_path)
    except Exception as e:
        import logging
        logging.warning(f"Failed to cleanup temp file {file_path}: {e}")


# Include router in main API
def include_router(app):
    """Include face emotion routes in the main application"""
    app.include_router(router)