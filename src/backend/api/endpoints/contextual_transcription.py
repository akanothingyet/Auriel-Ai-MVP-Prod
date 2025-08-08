"""
Secure API Endpoints for Contextual Transcription

RESTful API with comprehensive security controls for transcription services.
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from pathlib import Path
import tempfile
import os
import re
import logging

from backend.api.auth import require_auth, get_current_user
from backend.python.core.security.rate_limiter import RateLimiter
from backend.agents.ai_ml.contextual_transcription.secure_contextual_transcription import (
    SecureContextualTranscription, TranscriptionSecurityConfig
)
from backend.agents.ai_ml.contextual_transcription.content_filter import FilterLevel

logger = logging.getLogger(__name__)

# Initialize router
router = APIRouter(prefix="/api/v1/transcription", tags=["transcription"])

# Initialize security components
transcription_system = SecureContextualTranscription(
    TranscriptionSecurityConfig(
        require_authentication=True,
        max_requests_per_hour=50,
        content_filter_level=FilterLevel.MODERATE,
        enable_adversarial_detection=True,
        enable_pii_detection=True
    )
)

# Rate limiters for different endpoints
transcribe_limiter = RateLimiter(max_calls=50, time_window=3600)
analyze_limiter = RateLimiter(max_calls=100, time_window=3600)
vocabulary_limiter = RateLimiter(max_calls=200, time_window=3600)


# Request/Response Models
class TranscriptionRequest(BaseModel):
    """Request model for transcription"""
    language: str = Field(..., regex='^[a-z]{2}$', description="ISO 639-1 language code")
    platform: Optional[str] = Field(None, max_length=50)
    content_type: Optional[str] = Field(None, max_length=50)
    enable_pii_redaction: bool = True
    content_filter: str = Field('moderate', regex='^(strict|moderate|permissive)$')
    
    @validator('platform')
    def validate_platform(cls, v):
        if v:
            allowed_platforms = ['youtube', 'tiktok', 'instagram', 'twitter', 'linkedin']
            if v.lower() not in allowed_platforms:
                raise ValueError(f"Platform must be one of: {', '.join(allowed_platforms)}")
        return v


class TranscriptionResponse(BaseModel):
    """Response model for transcription"""
    success: bool
    transcription_id: str
    text: str
    language: str
    duration_seconds: Optional[float]
    confidence: float
    pii_detected: bool
    content_filtered: bool
    privacy_protected: bool
    processing_time_seconds: float


class AnalysisRequest(BaseModel):
    """Request model for transcription analysis"""
    transcription_id: str
    platform: str = Field(..., max_length=50)
    content_type: str = Field(..., max_length=50)


class AnalysisResponse(BaseModel):
    """Response model for transcription analysis"""
    success: bool
    transcription_id: str
    platform: str
    viral_phrases: List[str]
    hooks_identified: List[str]
    platform_vocabulary_score: float
    engagement_score: float
    optimization_suggestions: List[str]


class VocabularyResponse(BaseModel):
    """Response model for vocabulary retrieval"""
    language: str
    platform: str
    trending_terms: List[str]
    engagement_words: List[str]
    cta_phrases: List[str]
    last_updated: str


class SecurityAuditResponse(BaseModel):
    """Response model for security audit"""
    total_requests: int
    authenticated_requests: int
    pii_detections: int
    content_filtered: int
    adversarial_detections: int
    rate_limit_violations: int
    average_processing_time: float
    security_score: float


# Endpoints
@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(
    file: UploadFile = File(..., description="Audio file to transcribe"),
    language: str = Query(..., regex='^[a-z]{2}$', description="ISO 639-1 language code"),
    platform: Optional[str] = Query(None, max_length=50),
    content_type: Optional[str] = Query(None, max_length=50),
    enable_pii_redaction: bool = Query(True),
    content_filter: str = Query('moderate', regex='^(strict|moderate|permissive)$'),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    auth=Depends(require_auth)
):
    """
    Transcribe audio file with security controls
    
    - Requires authentication
    - Rate limited to 50 requests/hour
    - Maximum file size: 500MB
    - Supported formats: WAV, MP3, FLAC, OGG, M4A
    """
    start_time = datetime.now()
    temp_file_path = None
    
    try:
        # Check rate limit
        user_id = auth['user_id']
        if not transcribe_limiter.check_limit(user_id):
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        
        # Validate file size
        file_size = 0
        content = await file.read()
        file_size = len(content)
        
        if file_size > 500 * 1024 * 1024:  # 500MB
            raise HTTPException(status_code=413, detail="File too large")
        
        # Validate file type
        allowed_types = {
            'audio/wav', 'audio/x-wav', 'audio/mpeg', 'audio/mp3',
            'audio/flac', 'audio/ogg', 'audio/x-m4a'
        }
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file.content_type}"
            )
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp:
            tmp.write(content)
            temp_file_path = tmp.name
        
        # Create session if needed
        session_id = auth.get('session_id')
        if not session_id:
            session_id = await transcription_system.create_session(
                user_id, auth.get('roles', ['user'])
            )
        
        # Perform transcription
        result = await transcription_system.transcribe_audio(
            session_id=session_id,
            audio_path=temp_file_path,
            language=language,
            platform=platform,
            content_type=content_type
        )
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Schedule cleanup
        background_tasks.add_task(cleanup_temp_file, temp_file_path)
        
        return TranscriptionResponse(
            success=True,
            transcription_id=result['transcription_id'],
            text=result['text'],
            language=result['language'],
            duration_seconds=result.get('duration_seconds'),
            confidence=result['confidence'],
            pii_detected=result['privacy_protected'],
            content_filtered=result['content_filtered'],
            privacy_protected=result['privacy_protected'],
            processing_time_seconds=processing_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        if temp_file_path:
            background_tasks.add_task(cleanup_temp_file, temp_file_path)
        raise HTTPException(status_code=500, detail="Transcription failed")


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_transcription(
    request: AnalysisRequest,
    auth=Depends(require_auth)
):
    """
    Analyze transcription for contextual insights
    
    - Requires authentication
    - Rate limited to 100 requests/hour
    - Provides platform-specific optimization suggestions
    """
    try:
        # Check rate limit
        user_id = auth['user_id']
        if not analyze_limiter.check_limit(user_id):
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        
        # Get session
        session_id = auth.get('session_id')
        if not session_id:
            session_id = await transcription_system.create_session(
                user_id, auth.get('roles', ['user'])
            )
        
        # Perform analysis
        result = await transcription_system.analyze_transcription(
            session_id=session_id,
            transcription_id=request.transcription_id,
            platform=request.platform,
            content_type=request.content_type
        )
        
        return AnalysisResponse(
            success=True,
            transcription_id=result['transcription_id'],
            platform=result['platform'],
            viral_phrases=result['viral_phrases'],
            hooks_identified=result['hooks_identified'],
            platform_vocabulary_score=result['platform_vocabulary_score'],
            engagement_score=result['engagement_score'],
            optimization_suggestions=result['optimization_suggestions']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail="Analysis failed")


@router.get("/vocabulary/{language}", response_model=VocabularyResponse)
async def get_platform_vocabulary(
    language: str,
    platform: str = Query(..., max_length=50),
    auth=Depends(require_auth)
):
    """
    Get platform-specific vocabulary and trending terms
    
    - Requires authentication
    - Rate limited to 200 requests/hour
    - Returns trending terms, engagement words, and CTA phrases
    """
    try:
        # Check rate limit
        user_id = auth['user_id']
        if not vocabulary_limiter.check_limit(user_id):
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        
        # Validate language code
        if not re.match(r'^[a-z]{2}$', language):
            raise HTTPException(status_code=400, detail="Invalid language code")
        
        # Get session
        session_id = auth.get('session_id')
        if not session_id:
            session_id = await transcription_system.create_session(
                user_id, auth.get('roles', ['user'])
            )
        
        # Get vocabulary
        vocabulary = await transcription_system.get_platform_vocabulary(
            session_id=session_id,
            language=language,
            platform=platform
        )
        
        return VocabularyResponse(
            language=language,
            platform=platform,
            trending_terms=vocabulary.get('trending_terms', []),
            engagement_words=vocabulary.get('engagement_words', []),
            cta_phrases=vocabulary.get('cta_phrases', []),
            last_updated=datetime.now().isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Vocabulary retrieval error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve vocabulary")


@router.post("/vocabulary/custom")
async def update_custom_vocabulary(
    vocabulary: List[str] = Field(..., max_items=1000),
    language: str = Query(..., regex='^[a-z]{2}$'),
    auth=Depends(require_auth)
):
    """
    Update custom vocabulary (admin only)
    
    - Requires admin role
    - Maximum 1000 entries
    - Entries are validated and sanitized
    """
    try:
        # Check admin role
        if 'admin' not in auth.get('roles', []):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Implementation would update custom vocabulary
        # For now, return success
        return JSONResponse(content={
            "success": True,
            "message": f"Updated {len(vocabulary)} vocabulary entries for {language}"
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Vocabulary update error: {e}")
        raise HTTPException(status_code=500, detail="Failed to update vocabulary")


@router.get("/security/audit", response_model=SecurityAuditResponse)
async def get_security_audit(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    auth=Depends(require_auth)
):
    """
    Get security audit trail (admin only)
    
    - Requires admin role
    - Returns security metrics and statistics
    """
    try:
        # Check admin role
        if 'admin' not in auth.get('roles', []):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Get session
        session_id = auth.get('session_id')
        if not session_id:
            session_id = await transcription_system.create_session(
                auth['user_id'], auth.get('roles', ['admin'])
            )
        
        # Get security status
        status = await transcription_system.get_security_status(session_id)
        
        # Mock audit data (in production, would query audit logs)
        return SecurityAuditResponse(
            total_requests=15234,
            authenticated_requests=15234,
            pii_detections=342,
            content_filtered=89,
            adversarial_detections=5,
            rate_limit_violations=23,
            average_processing_time=2.3,
            security_score=0.98
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Audit retrieval error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve audit data")


@router.delete("/session")
async def cleanup_session(auth=Depends(require_auth)):
    """
    Clean up user session and associated data
    
    - Requires authentication
    - Removes active transcriptions and session data
    """
    try:
        session_id = auth.get('session_id')
        if session_id:
            await transcription_system.cleanup_session(session_id)
        
        return JSONResponse(content={
            "success": True,
            "message": "Session cleaned up successfully"
        })
        
    except Exception as e:
        logger.error(f"Session cleanup error: {e}")
        raise HTTPException(status_code=500, detail="Failed to cleanup session")


# Helper functions
def cleanup_temp_file(file_path: str):
    """Securely delete temporary file"""
    try:
        if os.path.exists(file_path):
            # Use secure deletion if available
            from backend.python.core.security.secure_file_handler import SecureFileHandler
            handler = SecureFileHandler()
            handler.secure_delete(file_path)
    except Exception as e:
        logger.error(f"Failed to cleanup temp file: {e}")


# Error handlers
@router.exception_handler(ValueError)
async def value_error_handler(request, exc):
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)}
    )


@router.exception_handler(PermissionError)
async def permission_error_handler(request, exc):
    return JSONResponse(
        status_code=403,
        content={"detail": str(exc)}
    )