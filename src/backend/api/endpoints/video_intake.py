"""
API endpoints for intelligent video intake
"""

import os
import json
import asyncio
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging

from fastapi import APIRouter, File, UploadFile, HTTPException, Depends, Form, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend.video_processing.input.intelligent_intake import (
    IntelligentIntakeSystem, 
    IntakeAnalysis,
    ContentAnalysis,
    SimilarityMatch,
    OptimizationSuggestion
)
from backend.core.filesystem import SafePath
from backend.api.auth import require_auth, check_rate_limit
from backend.python.core.security.rate_limiter import RateLimiter
from backend.video_processing.security.video_validator import VideoSecurityValidator
from backend.core.security.audit_logger import get_audit_logger, AuditEventType

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/video-intake", tags=["video-intake"])

# Initialize components
intake_system = IntelligentIntakeSystem()
safe_path = SafePath()
video_validator = VideoSecurityValidator()
rate_limiter = RateLimiter(max_calls=10, time_window=60)
audit_logger = get_audit_logger()

# Response models
class ContentAnalysisResponse(BaseModel):
    content_type: str
    primary_category: str
    secondary_categories: List[str]
    detected_patterns: List[str]
    confidence_scores: Dict[str, float]
    
class SimilarVideoResponse(BaseModel):
    video_id: str
    similarity_score: float
    performance_metrics: Dict[str, float]
    successful: bool
    matched_patterns: List[str]
    
class OptimizationResponse(BaseModel):
    category: str
    suggestion: str
    impact_score: float
    confidence: float
    reference_examples: List[str]
    
class IntakeAnalysisResponse(BaseModel):
    video_id: str
    filename: str
    content_analysis: ContentAnalysisResponse
    success_prediction: float
    similar_videos: List[SimilarVideoResponse]
    optimization_suggestions: List[OptimizationResponse]
    warnings: List[str]
    success_factors: List[str]
    processing_priority: int
    resource_allocation: Dict[str, Any]
    upload_timestamp: datetime
    
class BatchAnalysisRequest(BaseModel):
    video_paths: List[str] = Field(..., description="List of video file paths to analyze")
    
class BatchAnalysisResponse(BaseModel):
    total_videos: int
    analyzed: int
    failed: int
    analyses: List[IntakeAnalysisResponse]
    batch_patterns: List[str]
    processing_time: float

@router.post("/analyze", response_model=IntakeAnalysisResponse)
async def analyze_video_upload(
    file: UploadFile = File(..., description="Video file to analyze"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    auth=Depends(require_auth)
):
    """
    Analyze uploaded video with intelligent pattern analysis
    """
    # Rate limiting
    if not rate_limiter.check_limit(auth['user_id']):
        audit_logger.log_event(
            AuditEventType.RATE_LIMIT_EXCEEDED,
            {"endpoint": "video_analyze", "filename": file.filename},
            user_id=auth['user_id']
        )
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
        
    # Validate file extension
    if not intake_system.video_handler.is_supported_format(file.filename):
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file format. Supported formats: {', '.join(intake_system.video_handler.SUPPORTED_FORMATS)}"
        )
        
    # Create temporary file path
    temp_dir = safe_path.get_temp_dir() / "video_intake"
    temp_dir.mkdir(exist_ok=True)
    temp_path = temp_dir / file.filename
    
    try:
        # Save uploaded file
        content = await file.read()
        with open(temp_path, 'wb') as f:
            f.write(content)
            
        # Log file upload
        audit_logger.log_file_operation(
            "upload",
            str(temp_path),
            auth['user_id'],
            success=True,
            metadata={"filename": file.filename, "size": len(content)}
        )
            
        # Validate video security
        is_safe, security_report = video_validator.validate_video(str(temp_path))
        
        audit_logger.log_event(
            AuditEventType.VIDEO_SECURITY_CHECK,
            {
                "filename": file.filename,
                "is_safe": is_safe,
                "security_issues": security_report.get('security_issues', [])
            },
            user_id=auth['user_id'],
            severity="INFO" if is_safe else "WARNING"
        )
        
        if not is_safe:
            audit_logger.log_file_operation(
                "quarantine",
                str(temp_path),
                auth['user_id'],
                success=True,
                metadata={"reason": security_report.get('reason', 'Unknown')}
            )
            raise HTTPException(
                status_code=400,
                detail=f"Video failed security validation: {security_report.get('reason', 'Unknown')}"
            )
            
        # Perform intelligent analysis
        import time
        start_time = time.time()
        analysis = await intake_system.analyze_video_intake(temp_path)
        analysis_duration = int((time.time() - start_time) * 1000)
        
        if not analysis:
            raise HTTPException(status_code=500, detail="Failed to analyze video")
            
        # Log successful analysis
        audit_logger.log_video_analysis(
            str(temp_path),
            "intelligent_intake",
            {
                "patterns_found": len(analysis.content_analysis.detected_patterns),
                "security_validated": True,
                "quality_score": analysis.success_prediction,
                "similar_videos_found": len(analysis.similar_videos)
            },
            auth['user_id'],
            duration_ms=analysis_duration
        )
            
        # Schedule cleanup
        background_tasks.add_task(cleanup_temp_file, temp_path)
        
        # Convert to response model
        response = IntakeAnalysisResponse(
            video_id=analysis.video_metadata.checksum[:12],
            filename=file.filename,
            content_analysis=ContentAnalysisResponse(**analysis.content_analysis.__dict__),
            success_prediction=analysis.success_prediction,
            similar_videos=[SimilarVideoResponse(**v.__dict__) for v in analysis.similar_videos],
            optimization_suggestions=[OptimizationResponse(**s.__dict__) for s in analysis.optimization_suggestions],
            warnings=analysis.warnings,
            success_factors=analysis.success_factors,
            processing_priority=analysis.processing_priority,
            resource_allocation=analysis.resource_allocation,
            upload_timestamp=datetime.now()
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error analyzing video upload: {e}")
        # Ensure cleanup on error
        if temp_path.exists():
            temp_path.unlink()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/analyze-url")
async def analyze_video_url(
    video_url: str = Form(..., description="URL of video to analyze"),
    auth=Depends(require_auth)
):
    """
    Analyze video from URL with intelligent pattern analysis
    """
    # Rate limiting
    if not rate_limiter.check_limit(auth['user_id']):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
        
    # Download video to temp location
    try:
        temp_path = await download_video_from_url(video_url)
        
        # Validate video security
        is_safe, security_report = video_validator.validate_video(str(temp_path))
        if not is_safe:
            temp_path.unlink()
            raise HTTPException(
                status_code=400,
                detail=f"Video failed security validation: {security_report.get('reason', 'Unknown')}"
            )
            
        # Perform analysis
        analysis = await intake_system.analyze_video_intake(temp_path)
        
        if not analysis:
            raise HTTPException(status_code=500, detail="Failed to analyze video")
            
        # Clean up
        temp_path.unlink()
        
        # Convert to response
        return IntakeAnalysisResponse(
            video_id=analysis.video_metadata.checksum[:12],
            filename=Path(video_url).name,
            content_analysis=ContentAnalysisResponse(**analysis.content_analysis.__dict__),
            success_prediction=analysis.success_prediction,
            similar_videos=[SimilarVideoResponse(**v.__dict__) for v in analysis.similar_videos],
            optimization_suggestions=[OptimizationResponse(**s.__dict__) for s in analysis.optimization_suggestions],
            warnings=analysis.warnings,
            success_factors=analysis.success_factors,
            processing_priority=analysis.processing_priority,
            resource_allocation=analysis.resource_allocation,
            upload_timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Error analyzing video from URL: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/batch-analyze", response_model=BatchAnalysisResponse)
async def batch_analyze_videos(
    request: BatchAnalysisRequest,
    auth=Depends(require_auth)
):
    """
    Analyze multiple videos with pattern sharing across batch
    """
    # Rate limiting (higher limit for batch)
    if not rate_limiter.check_limit(auth['user_id'], max_requests=5):
        raise HTTPException(status_code=429, detail="Rate limit exceeded for batch analysis")
        
    start_time = datetime.now()
    analyzed_count = 0
    failed_count = 0
    analyses = []
    
    try:
        # Validate all paths first
        valid_paths = []
        for path_str in request.video_paths:
            try:
                path = safe_path.validate(path_str)
                if path.exists() and intake_system.video_handler.is_supported_format(path):
                    valid_paths.append(path)
                else:
                    failed_count += 1
            except Exception:
                failed_count += 1
                
        # Perform batch analysis
        batch_results = await intake_system.batch_analyze(valid_paths)
        
        # Convert results
        for analysis in batch_results:
            if analysis:
                analyzed_count += 1
                analyses.append(IntakeAnalysisResponse(
                    video_id=analysis.video_metadata.checksum[:12],
                    filename=Path(analysis.video_metadata.file_path).name,
                    content_analysis=ContentAnalysisResponse(**analysis.content_analysis.__dict__),
                    success_prediction=analysis.success_prediction,
                    similar_videos=[SimilarVideoResponse(**v.__dict__) for v in analysis.similar_videos],
                    optimization_suggestions=[OptimizationResponse(**s.__dict__) for s in analysis.optimization_suggestions],
                    warnings=analysis.warnings,
                    success_factors=analysis.success_factors,
                    processing_priority=analysis.processing_priority,
                    resource_allocation=analysis.resource_allocation,
                    upload_timestamp=datetime.now()
                ))
            else:
                failed_count += 1
                
        # Extract common patterns across batch
        batch_patterns = extract_batch_patterns(analyses)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return BatchAnalysisResponse(
            total_videos=len(request.video_paths),
            analyzed=analyzed_count,
            failed=failed_count,
            analyses=analyses,
            batch_patterns=batch_patterns,
            processing_time=processing_time
        )
        
    except Exception as e:
        logger.error(f"Error in batch analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/similar/{video_id}")
async def find_similar_videos(
    video_id: str,
    limit: int = 10,
    auth=Depends(require_auth)
):
    """
    Find videos similar to a previously analyzed video
    """
    # This would query the pattern database for similar videos
    # Implementation depends on pattern database structure
    raise HTTPException(status_code=501, detail="Not implemented yet")

@router.get("/content-types")
async def get_content_types(auth=Depends(require_auth)):
    """
    Get list of supported content types and their subtypes
    """
    return JSONResponse(content=IntelligentIntakeSystem.CONTENT_TYPES)

@router.get("/optimization-tips/{content_type}")
async def get_optimization_tips(
    content_type: str,
    auth=Depends(require_auth)
):
    """
    Get optimization tips for specific content type
    """
    tips = {
        'gaming': [
            "Focus on highlight moments and action sequences",
            "Include commentary for context",
            "Use dynamic editing with quick cuts",
            "Add engaging thumbnails with action shots"
        ],
        'tutorial': [
            "Create clear chapter markers",
            "Use step-by-step progression",
            "Include visual demonstrations",
            "Add text overlays for key points"
        ],
        'vlog': [
            "Start with a strong hook",
            "Maintain consistent pacing",
            "Use b-roll footage for variety",
            "Include personal stories and emotions"
        ],
        'entertainment': [
            "Lead with the best moment",
            "Use humor and surprise elements",
            "Keep energy high throughout",
            "Include reaction shots"
        ]
    }
    
    if content_type not in tips:
        raise HTTPException(status_code=404, detail="Content type not found")
        
    return JSONResponse(content={
        "content_type": content_type,
        "optimization_tips": tips[content_type]
    })

# Helper functions

async def cleanup_temp_file(file_path: Path):
    """Clean up temporary file"""
    try:
        if file_path.exists():
            file_path.unlink()
    except Exception as e:
        logger.error(f"Error cleaning up temp file: {e}")

async def download_video_from_url(url: str) -> Path:
    """Download video from URL to temporary location"""
    # This is a placeholder - actual implementation would use
    # appropriate library like youtube-dl or direct download
    raise NotImplementedError("URL download not implemented yet")

def extract_batch_patterns(analyses: List[IntakeAnalysisResponse]) -> List[str]:
    """Extract common patterns from batch analysis results"""
    all_patterns = []
    for analysis in analyses:
        all_patterns.extend(analysis.content_analysis.detected_patterns)
        
    # Count pattern occurrences
    pattern_counts = {}
    for pattern in all_patterns:
        pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
        
    # Return patterns that appear in >50% of videos
    threshold = len(analyses) * 0.5
    common_patterns = [p for p, count in pattern_counts.items() if count >= threshold]
    
    return common_patterns