"""
AI Learning Integration
=======================

Main integration module that connects MCP, Supabase, and AI systems for learning from successful content.
"""

import os
import sys
import logging
import asyncio
import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime
from enum import Enum
from pathlib import Path

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from backend.core.mcp_client import get_mcp_client
from backend.video_processing.training_video_processor import TrainingVideoProcessor
from backend.video_processing.learning_pipeline_integration import LearningPipelineIntegration

logger = logging.getLogger(__name__)


class ProcessingPriority(Enum):
    """Processing priority levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AILearningIntegration:
    """Main class for AI learning integration with Supabase."""
    
    def __init__(self):
        self.mcp_client = get_mcp_client()
        self.training_processor = TrainingVideoProcessor()
        self.learning_pipeline = LearningPipelineIntegration()
        self.initialized = False
        
        # Processing state
        self.active_jobs = {}
        self.completed_jobs = {}
        
        logger.info("AI Learning Integration initialized")
    
    async def initialize(self, user_id: str) -> Dict[str, Any]:
        """Initialize the AI learning system for a user."""
        
        logger.info(f"Initializing AI Learning Integration for user {user_id}")
        
        try:
            # Test MCP connection
            if not self.mcp_client.test_connection():
                raise Exception("MCP connection failed")
            
            # Initialize learning pipeline
            result = await self.learning_pipeline.initialize_user_learning(user_id)
            
            if result['status'] in ['initialized', 'already_initialized']:
                self.initialized = True
                logger.info(f"AI Learning Integration ready for user {user_id}")
                
                return {
                    'status': 'success',
                    'message': 'AI Learning Integration initialized successfully',
                    'patterns_loaded': result.get('patterns_loaded', 0),
                    'ready': True
                }
            else:
                return {
                    'status': 'error',
                    'message': 'Failed to initialize learning pipeline',
                    'error': result.get('error', 'Unknown error'),
                    'ready': False
                }
                
        except Exception as e:
            logger.error(f"Error initializing AI Learning Integration: {e}")
            return {
                'status': 'error',
                'message': str(e),
                'ready': False
            }
    
    async def process_video_with_learning(self, 
                                        user_id: str,
                                        video_path: str,
                                        platform: str,
                                        options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Process a video using learned patterns from user's successful content."""
        
        job_id = f"job_{uuid.uuid4().hex[:12]}"
        
        logger.info(f"Starting job {job_id} for user {user_id} on platform {platform}")
        
        # Initialize if not already done
        if not self.initialized:
            init_result = await self.initialize(user_id)
            if not init_result['ready']:
                return {
                    'job_id': job_id,
                    'status': 'failed',
                    'error': 'Failed to initialize AI learning system',
                    'details': init_result
                }
        
        # Create job entry
        self.active_jobs[job_id] = {
            'user_id': user_id,
            'video_path': video_path,
            'platform': platform,
            'status': 'processing',
            'started_at': datetime.now(),
            'progress': 0
        }
        
        try:
            # Get user's learned patterns
            patterns = self.learning_pipeline.get_user_patterns(user_id)
            
            logger.info(f"Found {len(patterns)} learned patterns for user {user_id}")
            
            # Process video with patterns
            result = await self._process_video_with_patterns(
                video_path, platform, patterns, user_id, options or {}
            )
            
            # Update job status
            self.active_jobs[job_id]['status'] = 'completed'
            self.active_jobs[job_id]['progress'] = 100
            
            # Move to completed
            self.completed_jobs[job_id] = {
                **self.active_jobs[job_id],
                'completed_at': datetime.now(),
                'result': result
            }
            del self.active_jobs[job_id]
            
            return {
                'job_id': job_id,
                'status': 'success',
                'result': result,
                'patterns_used': len(patterns),
                'processing_time': (datetime.now() - self.completed_jobs[job_id]['started_at']).total_seconds()
            }
            
        except Exception as e:
            logger.error(f"Error processing video in job {job_id}: {e}")
            
            # Update job status
            if job_id in self.active_jobs:
                self.active_jobs[job_id]['status'] = 'failed'
                self.active_jobs[job_id]['error'] = str(e)
            
            return {
                'job_id': job_id,
                'status': 'failed',
                'error': str(e)
            }
    
    async def _process_video_with_patterns(self,
                                         video_path: str,
                                         platform: str,
                                         patterns: List[Dict],
                                         user_id: str,
                                         options: Dict[str, Any]) -> Dict[str, Any]:
        """Process video using learned patterns."""
        
        # Extract base features from video
        video_features = {
            'video_path': video_path,
            'platform': platform,
            'user_id': user_id,
            'timestamp': datetime.now().isoformat()
        }
        
        # Apply learned patterns
        optimized_features = self.learning_pipeline.apply_learned_patterns(video_features, user_id)
        
        # Generate clips based on patterns
        clips = self._generate_clips_from_patterns(optimized_features, patterns, platform)
        
        # Score and rank clips
        scored_clips = self._score_clips(clips, patterns, platform)
        
        # Select best clips
        best_clips = self._select_best_clips(scored_clips, options.get('max_clips', 5))
        
        return {
            'clips': best_clips,
            'total_clips_generated': len(clips),
            'optimization_applied': optimized_features,
            'platform': platform,
            'patterns_applied': len(patterns)
        }
    
    def _generate_clips_from_patterns(self, 
                                    features: Dict[str, Any],
                                    patterns: List[Dict],
                                    platform: str) -> List[Dict[str, Any]]:
        """Generate clip suggestions based on learned patterns."""
        
        clips = []
        
        # Group patterns by type
        pattern_groups = {}
        for pattern in patterns:
            ptype = pattern.get('pattern_type', 'unknown')
            if ptype not in pattern_groups:
                pattern_groups[ptype] = []
            pattern_groups[ptype].append(pattern)
        
        # Generate clips based on viral patterns
        if 'viral' in pattern_groups:
            viral_clips = self._generate_viral_clips(features, pattern_groups['viral'], platform)
            clips.extend(viral_clips)
        
        # Generate clips based on engagement patterns
        if 'engagement' in pattern_groups:
            engagement_clips = self._generate_engagement_clips(features, pattern_groups['engagement'], platform)
            clips.extend(engagement_clips)
        
        # Generate platform-specific clips
        platform_clips = self._generate_platform_clips(features, patterns, platform)
        clips.extend(platform_clips)
        
        # Remove duplicates
        unique_clips = []
        seen = set()
        for clip in clips:
            clip_id = f"{clip['start_time']}_{clip['end_time']}"
            if clip_id not in seen:
                seen.add(clip_id)
                unique_clips.append(clip)
        
        return unique_clips
    
    def _generate_viral_clips(self, features: Dict, viral_patterns: List[Dict], platform: str) -> List[Dict]:
        """Generate clips optimized for virality."""
        
        clips = []
        
        # Get average viral score from patterns
        avg_viral_score = sum(p.get('success_rate', 0) for p in viral_patterns) / len(viral_patterns)
        
        # Generate clips with viral characteristics
        if platform == 'tiktok':
            # TikTok prefers 15-30 second clips
            clips.append({
                'clip_id': f"viral_tiktok_{uuid.uuid4().hex[:8]}",
                'start_time': 0,
                'end_time': 15,
                'duration': 15,
                'platform': 'tiktok',
                'optimization_type': 'viral',
                'predicted_viral_score': avg_viral_score,
                'characteristics': ['short_form', 'high_energy', 'trending_audio']
            })
            
            clips.append({
                'clip_id': f"viral_tiktok_{uuid.uuid4().hex[:8]}",
                'start_time': 10,
                'end_time': 30,
                'duration': 20,
                'platform': 'tiktok',
                'optimization_type': 'viral',
                'predicted_viral_score': avg_viral_score * 0.9,
                'characteristics': ['hook_focused', 'quick_cuts', 'mobile_optimized']
            })
        
        elif platform == 'instagram':
            # Instagram Reels up to 90 seconds
            clips.append({
                'clip_id': f"viral_instagram_{uuid.uuid4().hex[:8]}",
                'start_time': 0,
                'end_time': 30,
                'duration': 30,
                'platform': 'instagram',
                'optimization_type': 'viral',
                'predicted_viral_score': avg_viral_score,
                'characteristics': ['visually_appealing', 'story_driven', 'reel_format']
            })
        
        elif platform == 'youtube':
            # YouTube Shorts up to 60 seconds
            clips.append({
                'clip_id': f"viral_youtube_{uuid.uuid4().hex[:8]}",
                'start_time': 0,
                'end_time': 60,
                'duration': 60,
                'platform': 'youtube',
                'optimization_type': 'viral',
                'predicted_viral_score': avg_viral_score * 0.85,
                'characteristics': ['youtube_shorts', 'vertical_format', 'engaging_thumbnail']
            })
        
        return clips
    
    def _generate_engagement_clips(self, features: Dict, engagement_patterns: List[Dict], platform: str) -> List[Dict]:
        """Generate clips optimized for engagement."""
        
        clips = []
        
        # Get average engagement rate from patterns
        avg_engagement = sum(p.get('success_rate', 0) for p in engagement_patterns) / len(engagement_patterns)
        
        # Generate engagement-focused clips
        base_clip = {
            'optimization_type': 'engagement',
            'predicted_engagement_rate': avg_engagement,
            'platform': platform
        }
        
        # Create multiple variations
        if platform in ['tiktok', 'instagram']:
            # Short engaging clips
            clips.append({
                **base_clip,
                'clip_id': f"engage_{platform}_{uuid.uuid4().hex[:8]}",
                'start_time': 5,
                'end_time': 20,
                'duration': 15,
                'characteristics': ['call_to_action', 'interactive', 'question_based']
            })
        
        # Story-based engagement
        clips.append({
            **base_clip,
            'clip_id': f"engage_story_{uuid.uuid4().hex[:8]}",
            'start_time': 0,
            'end_time': 45,
            'duration': 45,
            'characteristics': ['narrative', 'emotional_hook', 'cliffhanger']
        })
        
        return clips
    
    def _generate_platform_clips(self, features: Dict, patterns: List[Dict], platform: str) -> List[Dict]:
        """Generate platform-specific optimized clips."""
        
        clips = []
        
        platform_configs = {
            'tiktok': {
                'durations': [15, 30, 60],
                'aspect_ratio': '9:16',
                'features': ['music_sync', 'effects', 'text_overlay']
            },
            'instagram': {
                'durations': [15, 30, 60, 90],
                'aspect_ratio': '9:16',
                'features': ['filters', 'stickers', 'music']
            },
            'youtube': {
                'durations': [60],
                'aspect_ratio': '9:16',
                'features': ['clear_audio', 'subtitles', 'thumbnail']
            },
            'twitter': {
                'durations': [30, 45],
                'aspect_ratio': '16:9',
                'features': ['concise', 'newsworthy', 'shareable']
            }
        }
        
        config = platform_configs.get(platform, platform_configs['tiktok'])
        
        # Generate clips for each preferred duration
        for duration in config['durations']:
            clips.append({
                'clip_id': f"{platform}_{duration}s_{uuid.uuid4().hex[:8]}",
                'start_time': 0,
                'end_time': duration,
                'duration': duration,
                'platform': platform,
                'optimization_type': 'platform_specific',
                'aspect_ratio': config['aspect_ratio'],
                'recommended_features': config['features'],
                'confidence': 0.8
            })
        
        return clips
    
    def _score_clips(self, clips: List[Dict], patterns: List[Dict], platform: str) -> List[Dict]:
        """Score clips based on learned patterns."""
        
        scored_clips = []
        
        for clip in clips:
            # Base score from optimization type
            base_scores = {
                'viral': 0.9,
                'engagement': 0.85,
                'platform_specific': 0.8
            }
            
            score = base_scores.get(clip.get('optimization_type', 'platform_specific'), 0.7)
            
            # Adjust score based on pattern confidence
            if patterns:
                pattern_confidence = min(len(patterns) / 50, 1.0)  # More patterns = higher confidence
                score *= (0.5 + 0.5 * pattern_confidence)
            
            # Platform-specific adjustments
            if clip.get('platform') == platform:
                score *= 1.1  # Bonus for matching platform
            
            # Duration scoring
            duration = clip.get('duration', 30)
            if platform == 'tiktok' and duration <= 30:
                score *= 1.05  # TikTok prefers shorter content
            elif platform == 'instagram' and 30 <= duration <= 60:
                score *= 1.05  # Instagram sweet spot
            
            clip['final_score'] = min(score, 1.0)
            scored_clips.append(clip)
        
        return sorted(scored_clips, key=lambda c: c['final_score'], reverse=True)
    
    def _select_best_clips(self, scored_clips: List[Dict], max_clips: int) -> List[Dict]:
        """Select the best clips based on scores."""
        
        selected = []
        used_time_ranges = []
        
        for clip in scored_clips:
            if len(selected) >= max_clips:
                break
            
            # Check for overlap with already selected clips
            start = clip['start_time']
            end = clip['end_time']
            
            overlap = False
            for used_start, used_end in used_time_ranges:
                if not (end <= used_start or start >= used_end):
                    overlap = True
                    break
            
            if not overlap:
                selected.append(clip)
                used_time_ranges.append((start, end))
        
        return selected
    
    async def add_successful_video(self, user_id: str, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add a new successful video to learn from."""
        
        logger.info(f"Adding successful video for user {user_id}")
        
        try:
            result = await self.learning_pipeline.update_patterns_from_new_video(user_id, video_data)
            
            # Re-initialize to load new patterns
            if result['status'] == 'success':
                await self.learning_pipeline.initialize_user_learning(user_id)
            
            return result
            
        except Exception as e:
            logger.error(f"Error adding successful video: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get status of a processing job."""
        
        if job_id in self.active_jobs:
            job = self.active_jobs[job_id]
            return {
                'job_id': job_id,
                'status': job['status'],
                'progress': job['progress'],
                'started_at': job['started_at'].isoformat()
            }
        elif job_id in self.completed_jobs:
            job = self.completed_jobs[job_id]
            return {
                'job_id': job_id,
                'status': 'completed',
                'started_at': job['started_at'].isoformat(),
                'completed_at': job['completed_at'].isoformat(),
                'result_summary': {
                    'clips_generated': len(job['result']['clips']),
                    'patterns_applied': job['result']['patterns_applied']
                }
            }
        else:
            return {
                'job_id': job_id,
                'status': 'not_found'
            }
    
    def get_learning_stats(self, user_id: str) -> Dict[str, Any]:
        """Get learning statistics for a user."""
        
        patterns = self.learning_pipeline.get_user_patterns(user_id)
        pattern_summary = self.learning_pipeline._summarize_patterns(patterns)
        
        return {
            'user_id': user_id,
            'total_patterns': len(patterns),
            'pattern_breakdown': pattern_summary,
            'learning_confidence': min(len(patterns) / 100, 1.0),
            'top_performing_platforms': self._get_top_platforms(patterns),
            'last_updated': datetime.now().isoformat()
        }
    
    def _get_top_platforms(self, patterns: List[Dict]) -> List[Dict[str, Any]]:
        """Get top performing platforms from patterns."""
        
        platform_scores = {}
        platform_counts = {}
        
        for pattern in patterns:
            platform = pattern.get('metadata', {}).get('platform', 'unknown')
            score = pattern.get('success_rate', 0)
            
            if platform not in platform_scores:
                platform_scores[platform] = 0
                platform_counts[platform] = 0
            
            platform_scores[platform] += score
            platform_counts[platform] += 1
        
        results = []
        for platform, total_score in platform_scores.items():
            if platform_counts[platform] > 0:
                results.append({
                    'platform': platform,
                    'average_score': total_score / platform_counts[platform],
                    'pattern_count': platform_counts[platform]
                })
        
        return sorted(results, key=lambda p: p['average_score'], reverse=True)[:3]