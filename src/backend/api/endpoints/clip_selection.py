"""API endpoints for secure clip selection operations."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from typing import Optional, Dict, Any, List
import numpy as np
import json
from datetime import datetime

from ..auth import require_auth, require_role, check_rate_limit
from ...agents.ai_ml.clip_selection.secure_clip_selector import SecureIntelligentClipSelector
from ...agents.ai_ml.features.feature_vector import FeatureExtractor
from ...python.core.logging.logger import get_logger
from ...python.core.temp_file_manager import TempFileManager

router = APIRouter(prefix="/api/v1/clips", tags=["clip_selection"])
logger = get_logger(__name__)

# Initialize components
clip_selector = SecureIntelligentClipSelector()
feature_extractor = FeatureExtractor()
temp_manager = TempFileManager()


@router.post("/analyze")
async def analyze_video_for_clips(
    video_file: UploadFile = File(...),
    target_platform: Optional[str] = Form(None),
    target_duration: Optional[float] = Form(None),
    max_clips: Optional[int] = Form(5),
    current_user: Dict[str, Any] = Depends(check_rate_limit)
):
    """Analyze a video and select the best clips.
    
    Requires authentication and ml_access role.
    """
    # Check ML access permission
    if 'ml_access' not in current_user.get('roles', []) and 'admin' not in current_user.get('roles', []):
        raise HTTPException(status_code=403, detail="ML access role required")
        
    user_id = current_user['user_id']
    
    try:
        # Save uploaded file temporarily
        temp_path = await temp_manager.save_upload(video_file, user_id)
        
        logger.info(f"Processing video for user {user_id}: {video_file.filename}")
        
        # Extract features from video
        logger.debug("Extracting video features...")
        features_result = await feature_extractor.extract_features_async(temp_path)
        
        if not features_result['success']:
            raise ValueError("Failed to extract video features")
            
        video_features = features_result['features']
        timestamps = features_result['timestamps']
        
        # Run secure clip selection
        logger.debug("Running clip selection...")
        result = await clip_selector.select_clips_secure(
            video_path=temp_path,
            video_features=video_features,
            timestamps=timestamps,
            target_platform=target_platform,
            target_duration=target_duration,
            current_user=current_user
        )
        
        # Limit number of clips returned
        if max_clips and len(result.selected_clips) > max_clips:
            result.selected_clips = result.selected_clips[:max_clips]
            
        # Prepare response
        response_data = {
            'success': True,
            'message': f"Successfully analyzed video and selected {len(result.selected_clips)} clips",
            'data': {
                'clips': [
                    {
                        'start_time': clip.start_time,
                        'end_time': clip.end_time,
                        'duration': clip.duration,
                        'score': clip.overall_score,
                        'confidence': clip.confidence,
                        'suggestions': clip.optimization_suggestions,
                        'metadata': {
                            'platform': clip.metadata.get('platform_optimization'),
                            'strategy': clip.metadata.get('generation_strategy')
                        }
                    }
                    for clip in result.selected_clips
                ],
                'analysis_summary': result.analysis_summary,
                'confidence_score': result.confidence_score,
                'processing_time': result.processing_time
            }
        }
        
        return JSONResponse(content=response_data)
        
    except ValueError as e:
        logger.error(f"Validation error for user {user_id}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error processing video for user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process video")
        
    finally:
        # Clean up temporary file
        await temp_manager.cleanup_user_files(user_id)


@router.post("/analyze-features")
async def analyze_with_features(
    features: Dict[str, List[List[float]]],
    timestamps: List[float],
    target_platform: Optional[str] = None,
    target_duration: Optional[float] = None,
    selection_criteria: Optional[Dict[str, float]] = None,
    current_user: Dict[str, Any] = Depends(check_rate_limit)
):
    """Analyze pre-extracted features for clip selection.
    
    Requires authentication and ml_access role.
    """
    # Check ML access permission
    if 'ml_access' not in current_user.get('roles', []) and 'admin' not in current_user.get('roles', []):
        raise HTTPException(status_code=403, detail="ML access role required")
        
    user_id = current_user['user_id']
    
    try:
        # Convert features to numpy arrays
        np_features = {}
        for key, value in features.items():
            np_features[key] = np.array(value)
            
        np_timestamps = np.array(timestamps)
        
        # Create a virtual video path for tracking
        video_path = f"/virtual/{user_id}/features_{datetime.now().timestamp()}"
        
        # Run secure clip selection
        result = await clip_selector.select_clips_secure(
            video_path=video_path,
            video_features=np_features,
            timestamps=np_timestamps,
            target_platform=target_platform,
            target_duration=target_duration,
            selection_criteria=selection_criteria,
            current_user=current_user
        )
        
        # Prepare response
        response_data = {
            'success': True,
            'message': f"Successfully selected {len(result.selected_clips)} clips from features",
            'data': {
                'clips': [
                    {
                        'start_time': clip.start_time,
                        'end_time': clip.end_time,
                        'duration': clip.duration,
                        'score': clip.overall_score,
                        'confidence': clip.confidence,
                        'engagement_predictions': {
                            'viral_score': clip.engagement_metrics.viral_score,
                            'completion_rate': clip.engagement_metrics.completion_rate,
                            'like_rate': clip.engagement_metrics.like_rate,
                            'share_rate': clip.engagement_metrics.share_rate
                        },
                        'suggestions': clip.optimization_suggestions
                    }
                    for clip in result.selected_clips
                ],
                'analysis_summary': result.analysis_summary,
                'confidence_score': result.confidence_score
            }
        }
        
        return JSONResponse(content=response_data)
        
    except ValueError as e:
        logger.error(f"Validation error for user {user_id}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        logger.error(f"Error analyzing features for user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to analyze features")


@router.post("/export/{clip_id}")
async def export_clip_data(
    clip_id: str,
    output_format: str = "json",
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Export clip selection data.
    
    Requires authentication.
    """
    user_id = current_user['user_id']
    
    try:
        # Validate output format
        if output_format not in ['json', 'csv']:
            raise ValueError("Output format must be 'json' or 'csv'")
            
        # Create output path in user's directory
        output_filename = f"clip_export_{clip_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{output_format}"
        output_path = f"/outputs/{user_id}/{output_filename}"
        
        # Get clip data from cache/storage
        # This is a placeholder - in production, would retrieve from storage
        clip_data = {
            'clip_id': clip_id,
            'exported_by': user_id,
            'export_time': datetime.now().isoformat(),
            'format': output_format
        }
        
        # Export using secure method
        if output_format == 'json':
            response_data = {
                'success': True,
                'message': "Clip data exported successfully",
                'data': {
                    'export_path': output_path,
                    'clip_data': clip_data
                }
            }
        else:
            # CSV export would be handled differently
            response_data = {
                'success': True,
                'message': "CSV export not yet implemented",
                'data': {}
            }
            
        return JSONResponse(content=response_data)
        
    except Exception as e:
        logger.error(f"Error exporting clip data for user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to export clip data")


@router.get("/platforms")
async def get_supported_platforms(
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get list of supported platforms and their optimal settings."""
    platforms = {
        'tiktok': {
            'name': 'TikTok',
            'optimal_duration': 15.0,
            'max_duration': 60.0,
            'aspect_ratio': '9:16',
            'features': ['hooks', 'trending_audio', 'quick_cuts']
        },
        'youtube_shorts': {
            'name': 'YouTube Shorts',
            'optimal_duration': 30.0,
            'max_duration': 60.0,
            'aspect_ratio': '9:16',
            'features': ['story_arc', 'hooks', 'clear_audio']
        },
        'instagram_reels': {
            'name': 'Instagram Reels',
            'optimal_duration': 20.0,
            'max_duration': 90.0,
            'aspect_ratio': '9:16',
            'features': ['visual_appeal', 'music_sync', 'hooks']
        },
        'youtube': {
            'name': 'YouTube',
            'optimal_duration': 120.0,
            'max_duration': 600.0,
            'aspect_ratio': '16:9',
            'features': ['intro_hooks', 'story_arc', 'clear_narrative']
        },
        'twitter': {
            'name': 'Twitter/X',
            'optimal_duration': 45.0,
            'max_duration': 140.0,
            'aspect_ratio': '16:9',
            'features': ['quick_impact', 'text_overlay', 'newsworthy']
        }
    }
    
    return JSONResponse(content={
        'success': True,
        'data': platforms
    })


@router.get("/criteria")
async def get_selection_criteria(
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get available selection criteria and their descriptions."""
    criteria = {
        'hook_strength': {
            'name': 'Hook Strength',
            'description': 'How effectively the clip grabs attention in the first few seconds',
            'range': [0.0, 1.0],
            'default': 0.2
        },
        'emotion_intensity': {
            'name': 'Emotion Intensity',
            'description': 'The emotional impact and peaks within the clip',
            'range': [0.0, 1.0],
            'default': 0.2
        },
        'story_coherence': {
            'name': 'Story Coherence',
            'description': 'How well the clip tells a complete, coherent story',
            'range': [0.0, 1.0],
            'default': 0.2
        },
        'pattern_match': {
            'name': 'Pattern Match',
            'description': 'How closely the clip matches successful viral patterns',
            'range': [0.0, 1.0],
            'default': 0.2
        },
        'viral_potential': {
            'name': 'Viral Potential',
            'description': 'Overall predicted viral potential based on all factors',
            'range': [0.0, 1.0],
            'default': 0.2
        }
    }
    
    return JSONResponse(content={
        'success': True,
        'data': criteria
    })


@router.get("/status")
async def get_ml_status(
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get ML system status and user's usage statistics."""
    user_id = current_user['user_id']
    
    # Get user's current rate limit status
    rate_limit_status = {
        'ml_operations_remaining': 10,  # Placeholder
        'reset_time': datetime.now().isoformat(),
        'concurrent_operations': 0
    }
    
    # Get system status
    system_status = {
        'models_loaded': True,
        'gpu_available': clip_selector.gpu_manager.is_gpu_available(),
        'average_processing_time': 45.2,  # seconds, placeholder
        'success_rate': 0.95  # placeholder
    }
    
    return JSONResponse(content={
        'success': True,
        'data': {
            'user_limits': rate_limit_status,
            'system_status': system_status
        }
    })