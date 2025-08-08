"""API endpoints for retrieving video clips from the database."""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional, Dict, Any, List
import httpx
import os
from datetime import datetime

from ..auth import require_auth
from ...python.core.logging.logger import get_logger

router = APIRouter(prefix="/api/clips", tags=["clips"])
logger = get_logger(__name__)


@router.get("/{video_id}")
async def get_clips_for_video(
    video_id: str,
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get all clips for a specific video.
    
    Returns clips with AI analysis data and engagement predictions.
    """
    user_id = current_user['user_id']
    
    try:
        supabase_url = os.getenv("SUPABASE_URL", "http://localhost:54321")
        supabase_key = os.getenv("SUPABASE_ANON_KEY", "")
        
        async with httpx.AsyncClient() as client:
            headers = {
                "apikey": supabase_key,
                "Authorization": f"Bearer {supabase_key}",
                "Content-Type": "application/json"
            }
            
            # Get clips for the video
            response = await client.get(
                f"{supabase_url}/rest/v1/video_clips?video_id=eq.{video_id}&order=created_at.desc",
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to fetch clips for video {video_id}: {response.status_code}")
                raise HTTPException(status_code=500, detail="Failed to fetch clips")
            
            clips_data = response.json()
            
            # Transform data for frontend
            clips = []
            for clip in clips_data:
                # Map database fields to expected API format
                engagement_prediction = clip.get('platform_optimizations', {})
                ai_insights = engagement_prediction.get('ai_insights', {})
                metadata = clip.get('metadata', {})
                
                clip_formatted = {
                    'id': clip['id'],
                    'title': clip.get('name', 'Untitled Clip'),  # Map 'name' to 'title'
                    'description': metadata.get('description', ''),
                    'startTime': float(clip['start_time']),
                    'endTime': float(clip['end_time']),
                    'duration': float(clip['duration'] or 0),
                    'viralScore': int((clip.get('viral_prediction_score', 0.0) or 0.0) * 100),  # Map viral_prediction_score
                    'engagement': {
                        'views': engagement_prediction.get('views', 0),
                        'likes': engagement_prediction.get('likes', 0),
                        'shares': engagement_prediction.get('shares', 0),
                        'comments': engagement_prediction.get('comments', 0)
                    },
                    'platforms': engagement_prediction.get('platform_scores', {
                        'tiktok': {'score': 75, 'optimal': False, 'reason': 'No platform analysis available'},
                        'instagram': {'score': 70, 'optimal': False, 'reason': 'No platform analysis available'},
                        'youtube': {'score': 65, 'optimal': False, 'reason': 'No platform analysis available'},
                        'twitter': {'score': 60, 'optimal': False, 'reason': 'No platform analysis available'}
                    }),
                    'aiInsights': {
                        'hook_strength': int((ai_insights.get('hook_strength', 0.0) or 0.0) * 100),
                        'emotional_impact': int((ai_insights.get('emotional_impact', 0.0) or 0.0) * 100),
                        'trend_alignment': int((ai_insights.get('trend_alignment', 0.0) or 0.0) * 100),
                        'audio_quality': int((ai_insights.get('audio_quality', 0.0) or 0.0) * 100),
                        'visual_appeal': int((ai_insights.get('visual_appeal', 0.0) or 0.0) * 100),
                        'pacing_score': int((ai_insights.get('pacing_score', 0.0) or 0.0) * 100)
                    },
                    'thumbnailUrl': clip.get('thumbnail_path', f'/api/thumbnail/{clip["id"]}'),
                    'selected': False,
                    'tags': metadata.get('tags', ['ai-generated']),
                    'moments': [],  # TODO: Add viral moments detection
                    'recommended_hashtags': _extract_hashtags_from_tags(metadata.get('tags', [])),
                    'optimal_posting_time': '7:00 PM - 9:00 PM',  # TODO: Add AI-based optimal timing
                    'target_audience': ['AI-curated audience'],  # TODO: Add audience analysis
                    'ai_generated': metadata.get('ai_generated', True),
                    'confidence_score': float(clip.get('ai_confidence_score', 0.0) or 0.0),
                    'created_at': clip['created_at']
                }
                clips.append(clip_formatted)
            
            # Calculate analytics
            analytics = _calculate_clips_analytics(clips)
            
            return JSONResponse(content={
                'success': True,
                'data': {
                    'clips': clips,
                    'analytics': analytics,
                    'total_clips': len(clips),
                    'video_id': video_id
                }
            })
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching clips for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch clips")


@router.get("/user/{user_id}")
async def get_clips_for_user(
    user_id: str,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get all clips created by a specific user.
    
    Supports pagination with limit and offset.
    """
    # Ensure user can only access their own clips or admin can access any
    if current_user['user_id'] != user_id and 'admin' not in current_user.get('roles', []):
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        supabase_url = os.getenv("SUPABASE_URL", "http://localhost:54321")
        supabase_key = os.getenv("SUPABASE_ANON_KEY", "")
        
        async with httpx.AsyncClient() as client:
            headers = {
                "apikey": supabase_key,
                "Authorization": f"Bearer {supabase_key}",
                "Content-Type": "application/json"
            }
            
            # Get clips for the user with pagination
            response = await client.get(
                f"{supabase_url}/rest/v1/video_clips?created_by=eq.{user_id}&order=created_at.desc&limit={limit}&offset={offset}",
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to fetch clips for user {user_id}: {response.status_code}")
                raise HTTPException(status_code=500, detail="Failed to fetch clips")
            
            clips_data = response.json()
            
            # Also get video information for each clip
            video_ids = list(set([clip['video_id'] for clip in clips_data]))
            videos_info = {}
            
            if video_ids:
                video_response = await client.get(
                    f"{supabase_url}/rest/v1/videos?id=in.({','.join(video_ids)})&select=id,title,upload_date",
                    headers=headers
                )
                
                if video_response.status_code == 200:
                    videos_list = video_response.json()
                    videos_info = {v['id']: v for v in videos_list}
            
            # Format clips with video information
            clips = []
            for clip in clips_data:
                video_info = videos_info.get(clip['video_id'], {})
                engagement_prediction = clip.get('engagement_prediction', {})
                ai_insights = engagement_prediction.get('ai_insights', {})
                
                clip_formatted = {
                    'id': clip['id'],
                    'video_id': clip['video_id'],
                    'video_title': video_info.get('title', 'Unknown Video'),
                    'video_upload_date': video_info.get('upload_date', ''),
                    'title': clip['title'],
                    'description': clip.get('description', ''),
                    'startTime': clip['start_time'],
                    'endTime': clip['end_time'],
                    'duration': clip['end_time'] - clip['start_time'],
                    'viralScore': int((clip.get('viral_score', 0.0) or 0.0) * 100),
                    'engagement': {
                        'views': engagement_prediction.get('views', 0),
                        'likes': engagement_prediction.get('likes', 0),
                        'shares': engagement_prediction.get('shares', 0),
                        'comments': engagement_prediction.get('comments', 0)
                    },
                    'aiInsights': {
                        'hook_strength': int((ai_insights.get('hook_strength', 0.0) or 0.0) * 100),
                        'emotional_impact': int((ai_insights.get('emotional_impact', 0.0) or 0.0) * 100),
                        'trend_alignment': int((ai_insights.get('trend_alignment', 0.0) or 0.0) * 100),
                        'audio_quality': int((ai_insights.get('audio_quality', 0.0) or 0.0) * 100),
                        'visual_appeal': int((ai_insights.get('visual_appeal', 0.0) or 0.0) * 100),
                        'pacing_score': int((ai_insights.get('pacing_score', 0.0) or 0.0) * 100)
                    },
                    'thumbnailUrl': f'/api/thumbnail/{clip["id"]}',
                    'tags': clip.get('tags', ['ai-generated']),
                    'ai_generated': clip.get('ai_generated', True),
                    'confidence_score': clip.get('ai_confidence_score', 0.0),
                    'created_at': clip['created_at']
                }
                clips.append(clip_formatted)
            
            return JSONResponse(content={
                'success': True,
                'data': {
                    'clips': clips,
                    'total_clips': len(clips),
                    'user_id': user_id,
                    'pagination': {
                        'limit': limit,
                        'offset': offset,
                        'has_more': len(clips) == limit
                    }
                }
            })
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching clips for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch clips")


@router.get("/recent")
async def get_recent_clips(
    limit: int = Query(default=20, le=50),
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get recent clips from all users (for discovery/inspiration).
    
    Returns recent high-scoring clips for user inspiration.
    """
    user_id = current_user['user_id']
    
    try:
        supabase_url = os.getenv("SUPABASE_URL", "http://localhost:54321")
        supabase_key = os.getenv("SUPABASE_ANON_KEY", "")
        
        async with httpx.AsyncClient() as client:
            headers = {
                "apikey": supabase_key,
                "Authorization": f"Bearer {supabase_key}",
                "Content-Type": "application/json"
            }
            
            # Get recent clips with high viral scores
            response = await client.get(
                f"{supabase_url}/rest/v1/video_clips?viral_score=gte.0.7&order=created_at.desc&limit={limit}",
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to fetch recent clips: {response.status_code}")
                raise HTTPException(status_code=500, detail="Failed to fetch recent clips")
            
            clips_data = response.json()
            
            # Format clips (anonymized for discovery)
            clips = []
            for clip in clips_data:
                engagement_prediction = clip.get('engagement_prediction', {})
                ai_insights = engagement_prediction.get('ai_insights', {})
                
                clip_formatted = {
                    'id': clip['id'],
                    'title': clip['title'],
                    'duration': clip['end_time'] - clip['start_time'],
                    'viralScore': int((clip.get('viral_score', 0.0) or 0.0) * 100),
                    'engagement': {
                        'views': engagement_prediction.get('views', 0),
                        'likes': engagement_prediction.get('likes', 0),
                        'shares': engagement_prediction.get('shares', 0),
                        'comments': engagement_prediction.get('comments', 0)
                    },
                    'aiInsights': {
                        'hook_strength': int((ai_insights.get('hook_strength', 0.0) or 0.0) * 100),
                        'emotional_impact': int((ai_insights.get('emotional_impact', 0.0) or 0.0) * 100),
                        'trend_alignment': int((ai_insights.get('trend_alignment', 0.0) or 0.0) * 100)
                    },
                    'tags': clip.get('tags', ['ai-generated']),
                    'created_at': clip['created_at'][:10]  # Only date, not full timestamp
                }
                clips.append(clip_formatted)
            
            return JSONResponse(content={
                'success': True,
                'data': {
                    'clips': clips,
                    'total_clips': len(clips)
                }
            })
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching recent clips: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch recent clips")


def _extract_hashtags_from_tags(tags: List[str]) -> List[str]:
    """Extract hashtag-style tags from the tags list."""
    hashtags = []
    for tag in tags:
        if not tag.startswith('#'):
            hashtags.append(f'#{tag}')
        else:
            hashtags.append(tag)
    return hashtags[:10]  # Limit to 10 hashtags


def _calculate_clips_analytics(clips: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate analytics for a list of clips."""
    if not clips:
        return {
            'total_clips': 0,
            'avg_viral_score': 0,
            'best_platform': 'N/A',
            'estimated_reach': 0,
            'optimal_duration': 0.0,
            'trending_elements': []
        }
    
    total_viral_score = sum(clip['viralScore'] for clip in clips)
    avg_viral_score = int(total_viral_score / len(clips))
    
    total_views = sum(clip['engagement']['views'] for clip in clips)
    avg_duration = sum(clip['duration'] for clip in clips) / len(clips)
    
    # Find most common tags as trending elements
    all_tags = []
    for clip in clips:
        all_tags.extend(clip.get('tags', []))
    
    tag_counts = {}
    for tag in all_tags:
        tag_counts[tag] = tag_counts.get(tag, 0) + 1
    
    trending_elements = sorted(tag_counts.keys(), key=lambda x: tag_counts[x], reverse=True)[:4]
    
    return {
        'total_clips': len(clips),
        'avg_viral_score': avg_viral_score,
        'best_platform': 'TikTok',  # TODO: Calculate from platform scores
        'estimated_reach': total_views,
        'optimal_duration': round(avg_duration, 1),
        'trending_elements': trending_elements or ['AI-generated', 'Viral moments', 'Optimized clips', 'Smart editing']
    }