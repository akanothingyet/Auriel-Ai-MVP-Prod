"""
Training Video Processor
=======================

Processes training videos to extract patterns for AI learning.
"""

from typing import Dict, List, Any, Optional
import asyncio
import logging
import os
import json
import uuid
from datetime import datetime
from pathlib import Path
import requests
import tempfile

# Add parent directory to path
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from backend.core.mcp_client import get_mcp_client

logger = logging.getLogger(__name__)


class TrainingVideoProcessor:
    """Process training videos to extract patterns for AI learning."""
    
    def __init__(self):
        self.mcp_client = get_mcp_client()
        self.temp_dir = tempfile.mkdtemp()
        logger.info(f"TrainingVideoProcessor initialized with temp dir: {self.temp_dir}")
        
    async def process_training_videos(self, user_id: str) -> Dict[str, Any]:
        """Process all training videos for a user to extract patterns."""
        
        try:
            # Fetch training videos from Supabase via MCP
            training_videos = self.mcp_client.get_training_videos(user_id)
            
            if not training_videos:
                logger.warning(f"No training videos found for user {user_id}")
                return {"status": "no_videos", "patterns_extracted": 0}
            
            logger.info(f"Found {len(training_videos)} training videos for user {user_id}")
            
            total_patterns = 0
            processed_videos = 0
            pattern_summary = {
                'visual': 0,
                'audio': 0,
                'engagement': 0,
                'viral': 0,
                'timing': 0
            }
            
            for video in training_videos:
                try:
                    # Process each video
                    patterns = await self._process_single_video(video, user_id)
                    
                    if patterns:
                        processed_videos += 1
                        for pattern_type, count in patterns.items():
                            pattern_summary[pattern_type] = pattern_summary.get(pattern_type, 0) + count
                            total_patterns += count
                    
                except Exception as e:
                    logger.error(f"Error processing video {video.get('id', 'unknown')}: {e}")
                    continue
            
            return {
                "status": "success",
                "videos_processed": processed_videos,
                "videos_total": len(training_videos),
                "patterns_extracted": total_patterns,
                "pattern_summary": pattern_summary,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in process_training_videos: {e}")
            return {
                "status": "error",
                "error": str(e),
                "patterns_extracted": 0
            }
    
    async def _process_single_video(self, video: Dict[str, Any], user_id: str) -> Dict[str, int]:
        """Process a single training video."""
        
        video_id = video.get('id', str(uuid.uuid4()))
        storage_path = video.get('storage_path', '')
        
        logger.info(f"Processing video {video_id} from {storage_path}")
        
        # Download video if it's a URL
        if storage_path.startswith('http'):
            video_path = await self._download_video(storage_path, video_id)
        else:
            video_path = storage_path
        
        # Extract patterns based on performance metrics
        patterns = self._extract_patterns_from_metrics(video, user_id)
        
        # Store patterns in database
        pattern_counts = {}
        
        for pattern_type, pattern_list in patterns.items():
            if pattern_list:
                try:
                    # Store via MCP
                    self.mcp_client.call_tool('store_extracted_patterns', {
                        'video_id': video_id,
                        'patterns': pattern_list,
                        'pattern_type': pattern_type,
                        'user_id': user_id
                    })
                    pattern_counts[pattern_type] = len(pattern_list)
                except Exception as e:
                    logger.error(f"Error storing {pattern_type} patterns: {e}")
        
        return pattern_counts
    
    async def _download_video(self, url: str, video_id: str) -> str:
        """Download video from URL to temp directory."""
        try:
            local_path = os.path.join(self.temp_dir, f"{video_id}.mp4")
            
            # Simple download (in production, use async download)
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            with open(local_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            return local_path
            
        except Exception as e:
            logger.error(f"Error downloading video: {e}")
            # Return a placeholder path
            return os.path.join(self.temp_dir, "placeholder.mp4")
    
    def _extract_patterns_from_metrics(self, video: Dict[str, Any], user_id: str) -> Dict[str, List]:
        """Extract patterns based on video performance metrics."""
        
        patterns = {
            'visual': [],
            'audio': [],
            'engagement': [],
            'viral': [],
            'timing': []
        }
        
        # Extract engagement patterns
        engagement_rate = video.get('engagement_rate', 0)
        if engagement_rate > 0.1:  # High engagement
            patterns['engagement'].append({
                'user_id': user_id,
                'pattern_id': f"engagement_{video.get('id')}_{uuid.uuid4().hex[:8]}",
                'features': [engagement_rate, video.get('likes', 0), video.get('shares', 0)],
                'embedding': self._create_mock_embedding('engagement', engagement_rate),
                'success_rate': engagement_rate,
                'metrics': {
                    'likes': video.get('likes', 0),
                    'shares': video.get('shares', 0),
                    'views': video.get('views', 0),
                    'platform': video.get('platform', 'unknown')
                },
                'metadata': {
                    'source_video': video.get('id'),
                    'timestamp': datetime.now().isoformat()
                }
            })
        
        # Extract viral patterns
        viral_score = video.get('viral_score', 0)
        if viral_score > 0.7:  # Viral content
            patterns['viral'].append({
                'user_id': user_id,
                'pattern_id': f"viral_{video.get('id')}_{uuid.uuid4().hex[:8]}",
                'features': [viral_score, engagement_rate, video.get('views', 0) / 1000],
                'embedding': self._create_mock_embedding('viral', viral_score),
                'success_rate': viral_score,
                'metrics': {
                    'viral_score': viral_score,
                    'reach': video.get('views', 0),
                    'velocity': video.get('views', 0) / max(1, video.get('days_since_upload', 1))
                },
                'metadata': {
                    'source_video': video.get('id'),
                    'platform': video.get('platform', 'unknown')
                }
            })
        
        # Extract platform-specific patterns
        platform = video.get('platform', 'unknown')
        if platform in ['tiktok', 'instagram', 'youtube']:
            patterns['visual'].append({
                'user_id': user_id,
                'pattern_id': f"platform_{platform}_{video.get('id')}_{uuid.uuid4().hex[:8]}",
                'features': self._get_platform_features(platform, video),
                'embedding': self._create_mock_embedding('platform', engagement_rate),
                'success_rate': engagement_rate,
                'metrics': video,
                'metadata': {
                    'platform': platform,
                    'source_video': video.get('id')
                }
            })
        
        # Extract timing patterns (when the video was posted)
        if video.get('posted_at'):
            patterns['timing'].append({
                'user_id': user_id,
                'pattern_id': f"timing_{video.get('id')}_{uuid.uuid4().hex[:8]}",
                'features': [engagement_rate],  # Simplified
                'embedding': self._create_mock_embedding('timing', engagement_rate),
                'success_rate': engagement_rate,
                'metrics': {
                    'posted_hour': 12,  # Would extract from posted_at
                    'posted_day': 'monday',  # Would extract from posted_at
                    'engagement': engagement_rate
                },
                'metadata': {
                    'source_video': video.get('id')
                }
            })
        
        return patterns
    
    def _create_mock_embedding(self, pattern_type: str, score: float) -> List[float]:
        """Create a mock embedding vector for testing."""
        # In production, this would be a real embedding from the AI model
        import random
        random.seed(hash(f"{pattern_type}_{score}"))
        
        # Create a 128-dimensional embedding
        embedding = [random.gauss(score, 0.1) for _ in range(128)]
        
        # Normalize
        norm = sum(x**2 for x in embedding) ** 0.5
        if norm > 0:
            embedding = [x / norm for x in embedding]
        
        return embedding
    
    def _get_platform_features(self, platform: str, video: Dict) -> List[float]:
        """Get platform-specific features."""
        features = []
        
        if platform == 'tiktok':
            features = [
                1.0,  # Platform indicator
                min(video.get('duration_seconds', 30) / 60, 1.0),  # Short videos preferred
                video.get('has_music', 1.0),
                video.get('engagement_rate', 0)
            ]
        elif platform == 'instagram':
            features = [
                0.5,  # Platform indicator
                min(video.get('duration_seconds', 60) / 90, 1.0),  # Reels up to 90s
                video.get('has_music', 0.8),
                video.get('engagement_rate', 0)
            ]
        elif platform == 'youtube':
            features = [
                0.0,  # Platform indicator
                min(video.get('duration_seconds', 600) / 600, 1.0),  # Longer videos OK
                video.get('has_music', 0.5),
                video.get('engagement_rate', 0)
            ]
        else:
            features = [0.25, 0.5, 0.5, video.get('engagement_rate', 0)]
        
        # Pad to standard length
        while len(features) < 10:
            features.append(0.0)
        
        return features[:10]
    
    def cleanup(self):
        """Clean up temporary files."""
        try:
            import shutil
            shutil.rmtree(self.temp_dir)
            logger.info("Cleaned up temporary directory")
        except Exception as e:
            logger.error(f"Error cleaning up temp dir: {e}")