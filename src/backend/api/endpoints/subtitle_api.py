"""
Subtitle Generation API Endpoints
=================================

RESTful API for intelligent subtitle generation with word-level timing,
viral optimization, and karaoke-style highlighting support.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Path, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
import asyncio
import os
from pathlib import Path as PathLib

logger = logging.getLogger(__name__)

# Initialize router
router = APIRouter(prefix="/api", tags=["subtitles"])

# Request/Response Models
class SubtitleGenerationRequest(BaseModel):
    """Request model for subtitle generation"""
    video_path: str = Field(..., description="Path to the video file")
    priority: str = Field("medium", regex="^(high|medium|low)$", description="Processing priority")
    generate_subtitles: bool = Field(True, description="Whether to generate subtitle-ready output")
    platform_optimization: Optional[str] = Field(None, description="Platform-specific optimization")
    language: str = Field("en", description="Expected language")

class SubtitleResponse(BaseModel):
    """Response model for subtitle data"""
    success: bool
    video_id: str
    subtitle_chunks: List[Dict[str, Any]]
    config: Dict[str, Any]
    metadata: Dict[str, Any]

class TranscriptionTriggerResponse(BaseModel):
    """Response model for transcription trigger"""
    success: bool
    message: str
    video_id: str
    task_id: Optional[str] = None
    estimated_completion: Optional[str] = None

@router.get("/video/{video_id}/subtitles")
async def get_video_subtitles(
    video_id: str = Path(..., description="Video ID"),
    force_regenerate: bool = Query(False, description="Force regeneration of subtitles")
):
    """
    Get subtitles for a specific video with word-level timing for karaoke-style highlighting.
    
    Returns subtitle data optimized for frontend consumption with:
    - 2-3 word chunks for optimal readability
    - Word-level timing for precise highlighting
    - Viral optimization and emphasis detection
    """
    try:
        logger.info(f"Fetching subtitles for video {video_id}")
        
        # Import required components
        try:
            from backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine import SubtitleIntelligenceEngine
            from backend.core.integrations.supabase_client import get_supabase_client
        except ImportError as e:
            logger.error(f"Failed to import required components: {e}")
            raise HTTPException(status_code=500, detail="Subtitle service temporarily unavailable")
        
        # Get database client
        supabase = get_supabase_client()
        if not supabase:
            logger.error("Supabase client not available")
            raise HTTPException(status_code=500, detail="Database service unavailable")
        
        # Get video information
        video_response = supabase.table('videos').select('*').eq('id', video_id).execute()
        if not video_response.data:
            raise HTTPException(status_code=404, detail="Video not found")
        
        video_info = video_response.data[0]
        video_path = video_info.get('file_path')
        
        if not video_path or not os.path.exists(video_path):
            logger.warning(f"Video file not found: {video_path}")
            raise HTTPException(status_code=404, detail="Video file not found")
        
        # Check for existing transcription data unless force regenerate
        if not force_regenerate:
            transcription_response = supabase.table('analysis_results')\
                .select('*')\
                .eq('video_id', video_id)\
                .eq('analysis_type', 'transcription')\
                .order('created_at', desc=True)\
                .limit(1)\
                .execute()
            
            if transcription_response.data:
                logger.info(f"Found existing transcription for video {video_id}")
                transcription_data = transcription_response.data[0]
                
                # Initialize subtitle engine
                subtitle_engine = SubtitleIntelligenceEngine({
                    'subtitle_config': {
                        'max_words_per_chunk': 3,
                        'target_words_per_chunk': 2,
                        'enable_word_highlighting': True
                    }
                })
                
                # Generate subtitles from existing transcription
                transcription_result = transcription_data['results']
                subtitle_segments = await subtitle_engine.generate_subtitles_from_transcription_engine(
                    transcription_result, 
                    video_path
                )
                
                # Export for frontend
                frontend_data = subtitle_engine.export_for_frontend(subtitle_segments)
                
                # Update metadata
                frontend_data['metadata'].update({
                    'video_id': video_id,
                    'source': 'existing_transcription',
                    'transcription_created_at': transcription_data.get('created_at'),
                    'subtitle_generated_at': datetime.now().isoformat()
                })
                
                return JSONResponse(content=frontend_data)
        
        # No existing transcription or force regenerate - create new subtitles
        logger.info(f"Generating new subtitles for video {video_id}")
        
        # Initialize subtitle engine
        subtitle_engine = SubtitleIntelligenceEngine({
            'subtitle_config': {
                'max_words_per_chunk': 3,
                'target_words_per_chunk': 2,
                'enable_word_highlighting': True,
                'viral_optimization': True,
                'platform_specific': True
            }
        })
        
        # Generate subtitles directly from video
        subtitle_segments = await subtitle_engine.generate_subtitles(
            audio_path=video_path,
            video_path=video_path
        )
        
        if not subtitle_segments:
            logger.error(f"Failed to generate subtitles for video {video_id}")
            raise HTTPException(status_code=500, detail="Failed to generate subtitles")
        
        # Export for frontend
        frontend_data = subtitle_engine.export_for_frontend(subtitle_segments)
        
        # Update metadata
        frontend_data['metadata'].update({
            'video_id': video_id,
            'source': 'direct_generation',
            'subtitle_generated_at': datetime.now().isoformat()
        })
        
        # Store transcription data for future use
        try:
            # Convert subtitle segments back to transcription format for storage
            transcription_segments = []
            for segment in subtitle_segments:
                transcription_segments.append({
                    'text': segment.text,
                    'start_time': segment.start_time,
                    'end_time': segment.end_time,
                    'confidence': segment.confidence,
                    'words': segment.words,
                    'viral_score': segment.viral_score
                })
            
            storage_data = {
                'segments': transcription_segments,
                'language': frontend_data['config']['language'],
                'total_duration': frontend_data['metadata']['total_speech_duration'],
                'avg_confidence': frontend_data['metadata']['avg_confidence']
            }
            
            # Store in database
            supabase.table('analysis_results').insert({
                'video_id': video_id,
                'analysis_type': 'transcription',
                'results': storage_data,
                'confidence_score': frontend_data['metadata']['avg_confidence'],
                'processing_time_ms': 0,  # Will be updated if we track processing time
                'created_at': datetime.now().isoformat()
            }).execute()
            
            logger.info(f"Stored transcription data for video {video_id}")
            
        except Exception as storage_error:
            logger.warning(f"Failed to store transcription data: {storage_error}")
            # Don't fail the request if storage fails
        
        return JSONResponse(content=frontend_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating subtitles for video {video_id}: {e}", exc_info=True)
        
        # Log detailed error information for debugging
        error_details = {
            'video_id': video_id,
            'error_type': type(e).__name__,
            'error_message': str(e),
            'timestamp': datetime.now().isoformat()
        }
        logger.error(f"Subtitle generation error details: {error_details}")
        
        raise HTTPException(
            status_code=500, 
            detail=f"Internal server error: {type(e).__name__}"
        )

@router.post("/video/{video_id}/generate-transcription")
async def trigger_transcription_generation(
    video_id: str = Path(..., description="Video ID"),
    request: SubtitleGenerationRequest,
    background_tasks: BackgroundTasks
):
    """
    Trigger background transcription generation for a video.
    
    This endpoint starts transcription processing in the background and returns immediately.
    The transcription will be available via the GET /subtitles endpoint once complete.
    """
    try:
        logger.info(f"Triggering transcription generation for video {video_id}")
        
        # Import required components
        try:
            from backend.core.integrations.supabase_client import get_supabase_client
        except ImportError as e:
            logger.error(f"Failed to import required components: {e}")
            raise HTTPException(status_code=500, detail="Transcription service temporarily unavailable")
        
        # Get database client
        supabase = get_supabase_client()
        if not supabase:
            logger.error("Supabase client not available")
            raise HTTPException(status_code=500, detail="Database service unavailable")
        
        # Validate video exists
        video_response = supabase.table('videos').select('*').eq('id', video_id).execute()
        if not video_response.data:
            raise HTTPException(status_code=404, detail="Video not found")
        
        video_info = video_response.data[0]
        video_path = video_info.get('file_path', request.video_path)
        
        # Add background task for transcription generation
        background_tasks.add_task(
            _generate_transcription_background,
            video_id,
            video_path,
            request.priority,
            request.generate_subtitles,
            request.platform_optimization,
            request.language
        )
        
        # Estimate completion time based on priority
        import datetime as dt
        if request.priority == "high":
            estimated_minutes = 2
        elif request.priority == "medium":
            estimated_minutes = 5
        else:
            estimated_minutes = 10
        
        estimated_completion = (dt.datetime.now() + dt.timedelta(minutes=estimated_minutes)).isoformat()
        
        return JSONResponse(content={
            "success": True,
            "message": "Transcription generation started",
            "video_id": video_id,
            "task_id": f"transcribe_{video_id}_{datetime.now().timestamp()}",
            "estimated_completion": estimated_completion
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error triggering transcription for video {video_id}: {e}", exc_info=True)
        
        # Log detailed error information for debugging
        error_details = {
            'video_id': video_id,
            'error_type': type(e).__name__,
            'error_message': str(e),
            'timestamp': datetime.now().isoformat(),
            'endpoint': 'trigger_transcription_generation'
        }
        logger.error(f"Transcription trigger error details: {error_details}")
        
        raise HTTPException(
            status_code=500, 
            detail=f"Internal server error: {type(e).__name__}"
        )

async def _generate_transcription_background(
    video_id: str,
    video_path: str, 
    priority: str,
    generate_subtitles: bool,
    platform_optimization: Optional[str],
    language: str
):
    """
    Background task for generating transcription and subtitles.
    """
    try:
        logger.info(f"Starting background transcription generation for video {video_id}")
        
        # Import required components
        from backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine import SubtitleIntelligenceEngine
        from backend.core.integrations.supabase_client import get_supabase_client
        
        # Get database client
        supabase = get_supabase_client()
        if not supabase:
            logger.error("Supabase client not available in background task")
            return
        
        # Check if video file exists
        if not os.path.exists(video_path):
            logger.error(f"Video file not found: {video_path}")
            return
        
        # Initialize subtitle engine
        config = {
            'subtitle_config': {
                'max_words_per_chunk': 3,
                'target_words_per_chunk': 2,
                'enable_word_highlighting': True,
                'viral_optimization': True,
                'platform_specific': platform_optimization is not None,
                'language': language
            }
        }
        
        subtitle_engine = SubtitleIntelligenceEngine(config)
        
        # Generate subtitles
        subtitle_segments = await subtitle_engine.generate_subtitles(
            audio_path=video_path,
            video_path=video_path
        )
        
        if not subtitle_segments:
            logger.error(f"Failed to generate subtitles in background for video {video_id}")
            return
        
        # Convert subtitle segments to transcription format for storage
        transcription_segments = []
        for segment in subtitle_segments:
            transcription_segments.append({
                'text': segment.text,
                'start_time': segment.start_time,
                'end_time': segment.end_time,
                'confidence': segment.confidence,
                'words': segment.words if hasattr(segment, 'words') else [],
                'viral_score': segment.viral_score if hasattr(segment, 'viral_score') else 0.0
            })
        
        # Calculate metrics
        total_duration = sum([segment.end_time - segment.start_time for segment in subtitle_segments])
        avg_confidence = sum([segment.confidence for segment in subtitle_segments]) / len(subtitle_segments)
        
        storage_data = {
            'segments': transcription_segments,
            'language': language,
            'total_duration': total_duration,
            'avg_confidence': avg_confidence,
            'platform_optimization': platform_optimization,
            'subtitle_ready': generate_subtitles
        }
        
        # Store transcription results
        supabase.table('analysis_results').insert({
            'video_id': video_id,
            'analysis_type': 'transcription',
            'results': storage_data,
            'confidence_score': avg_confidence,
            'processing_time_ms': 0,  # Could track this if needed
            'created_at': datetime.now().isoformat()
        }).execute()
        
        logger.info(f"Successfully generated and stored transcription for video {video_id} with {len(subtitle_segments)} segments")
        
        # Update video status if needed
        try:
            supabase.table('videos').update({
                'updated_at': datetime.now().isoformat()
            }).eq('id', video_id).execute()
        except Exception as update_error:
            logger.warning(f"Failed to update video status: {update_error}")
        
    except Exception as e:
        logger.error(f"Background transcription generation failed for video {video_id}: {e}")

@router.get("/video/{video_id}/transcription-status")
async def get_transcription_status(
    video_id: str = Path(..., description="Video ID")
):
    """
    Get the status of transcription for a video.
    """
    try:
        from backend.core.integrations.supabase_client import get_supabase_client
        
        supabase = get_supabase_client()
        if not supabase:
            raise HTTPException(status_code=500, detail="Database service unavailable")
        
        # Check for existing transcription
        transcription_response = supabase.table('analysis_results')\
            .select('created_at, confidence_score')\
            .eq('video_id', video_id)\
            .eq('analysis_type', 'transcription')\
            .order('created_at', desc=True)\
            .limit(1)\
            .execute()
        
        if transcription_response.data:
            return JSONResponse(content={
                "video_id": video_id,
                "transcription_available": True,
                "created_at": transcription_response.data[0]['created_at'],
                "confidence_score": transcription_response.data[0]['confidence_score'],
                "status": "completed"
            })
        else:
            return JSONResponse(content={
                "video_id": video_id,
                "transcription_available": False,
                "status": "not_found"
            })
            
    except Exception as e:
        logger.error(f"Error checking transcription status for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Export router for inclusion in main API
__all__ = ["router"]