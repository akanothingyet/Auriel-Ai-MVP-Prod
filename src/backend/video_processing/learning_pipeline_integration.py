"""
Learning Pipeline Integration
============================

Integrates learning from successful content into video processing.
"""

import os
import sys
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import asyncio
import json

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from backend.core.mcp_client import get_mcp_client
from backend.video_processing.training_video_processor import TrainingVideoProcessor

logger = logging.getLogger(__name__)


class LearningPipelineIntegration:
    """Integrates learning from successful content into video processing."""
    
    def __init__(self):
        self.mcp_client = get_mcp_client()
        self.training_processor = TrainingVideoProcessor()
        self.initialized_users = set()
        self.pattern_cache = {}
        
    async def initialize_user_learning(self, user_id: str) -> Dict[str, Any]:
        """Initialize learning from user's successful content."""
        
        logger.info(f"Initializing learning for user {user_id}")
        
        try:
            # Check if already initialized
            if user_id in self.initialized_users:
                logger.info(f"User {user_id} already initialized")
                return {
                    'status': 'already_initialized',
                    'cached_patterns': len(self.pattern_cache.get(user_id, [])),
                    'ready_for_processing': True
                }
            
            # Process all training videos
            result = await self.training_processor.process_training_videos(user_id)
            
            if result['status'] != 'success':
                return {
                    'status': 'failed',
                    'error': result.get('error', 'Unknown error'),
                    'ready_for_processing': False
                }
            
            # Load patterns into cache
            patterns = self.mcp_client.call_tool('get_learned_patterns', {
                'user_id': user_id,
                'limit': 1000
            })
            
            # Cache patterns for quick access
            self.pattern_cache[user_id] = patterns
            self.initialized_users.add(user_id)
            
            logger.info(f"Successfully initialized learning for user {user_id} with {len(patterns)} patterns")
            
            return {
                'status': 'initialized',
                'patterns_loaded': len(patterns),
                'pattern_summary': self._summarize_patterns(patterns),
                'ready_for_processing': True,
                'initialization_time': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error initializing learning for user {user_id}: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'ready_for_processing': False
            }
    
    def get_user_patterns(self, user_id: str, pattern_type: Optional[str] = None) -> List[Dict]:
        """Get cached patterns for a user."""
        
        # Check cache first
        if user_id in self.pattern_cache:
            patterns = self.pattern_cache[user_id]
            
            if pattern_type and pattern_type != 'all':
                patterns = [p for p in patterns if p.get('pattern_type') == pattern_type]
            
            return patterns
        
        # Fetch from database if not cached
        try:
            patterns = self.mcp_client.call_tool('get_learned_patterns', {
                'user_id': user_id,
                'pattern_type': pattern_type or 'all',
                'limit': 500
            })
            
            # Update cache
            if user_id not in self.pattern_cache:
                self.pattern_cache[user_id] = patterns
            
            return patterns
            
        except Exception as e:
            logger.error(f"Error fetching patterns for user {user_id}: {e}")
            return []
    
    def apply_learned_patterns(self, video_features: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Apply learned patterns to optimize video processing."""
        
        patterns = self.get_user_patterns(user_id)
        
        if not patterns:
            logger.warning(f"No patterns found for user {user_id}")
            return video_features
        
        # Group patterns by type
        pattern_groups = self._group_patterns_by_type(patterns)
        
        # Apply each pattern type
        optimized_features = video_features.copy()
        
        # Apply engagement patterns
        if 'engagement' in pattern_groups:
            optimized_features = self._apply_engagement_patterns(
                optimized_features, pattern_groups['engagement']
            )
        
        # Apply viral patterns
        if 'viral' in pattern_groups:
            optimized_features = self._apply_viral_patterns(
                optimized_features, pattern_groups['viral']
            )
        
        # Apply platform patterns
        if 'visual' in pattern_groups:
            optimized_features = self._apply_platform_patterns(
                optimized_features, pattern_groups['visual']
            )
        
        # Apply timing patterns
        if 'timing' in pattern_groups:
            optimized_features = self._apply_timing_patterns(
                optimized_features, pattern_groups['timing']
            )
        
        optimized_features['patterns_applied'] = len(patterns)
        optimized_features['optimization_timestamp'] = datetime.now().isoformat()
        
        return optimized_features
    
    def _group_patterns_by_type(self, patterns: List[Dict]) -> Dict[str, List[Dict]]:
        """Group patterns by their type."""
        grouped = {}
        
        for pattern in patterns:
            pattern_type = pattern.get('pattern_type', 'unknown')
            if pattern_type not in grouped:
                grouped[pattern_type] = []
            grouped[pattern_type].append(pattern)
        
        return grouped
    
    def _apply_engagement_patterns(self, features: Dict, patterns: List[Dict]) -> Dict:
        """Apply engagement optimization patterns."""
        
        # Find highest performing engagement patterns
        top_patterns = sorted(patterns, key=lambda p: p.get('success_rate', 0), reverse=True)[:5]
        
        if top_patterns:
            avg_engagement = sum(p.get('success_rate', 0) for p in top_patterns) / len(top_patterns)
            
            features['engagement_optimization'] = {
                'target_engagement_rate': avg_engagement,
                'optimization_confidence': min(len(patterns) / 10, 1.0),
                'key_metrics': {
                    'likes_ratio': self._extract_metric(top_patterns, 'likes'),
                    'shares_ratio': self._extract_metric(top_patterns, 'shares'),
                    'comments_ratio': self._extract_metric(top_patterns, 'comments')
                }
            }
        
        return features
    
    def _apply_viral_patterns(self, features: Dict, patterns: List[Dict]) -> Dict:
        """Apply viral optimization patterns."""
        
        viral_patterns = [p for p in patterns if p.get('success_rate', 0) > 0.7]
        
        if viral_patterns:
            features['viral_optimization'] = {
                'viral_score_target': max(p.get('success_rate', 0) for p in viral_patterns),
                'viral_indicators': self._extract_viral_indicators(viral_patterns),
                'viral_confidence': len(viral_patterns) / max(len(patterns), 1)
            }
        
        return features
    
    def _apply_platform_patterns(self, features: Dict, patterns: List[Dict]) -> Dict:
        """Apply platform-specific patterns."""
        
        platform_data = {}
        
        for pattern in patterns:
            platform = pattern.get('metadata', {}).get('platform', 'unknown')
            if platform not in platform_data:
                platform_data[platform] = []
            platform_data[platform].append(pattern)
        
        features['platform_optimization'] = {}
        
        for platform, platform_patterns in platform_data.items():
            if platform_patterns:
                features['platform_optimization'][platform] = {
                    'success_rate': sum(p.get('success_rate', 0) for p in platform_patterns) / len(platform_patterns),
                    'pattern_count': len(platform_patterns),
                    'confidence': min(len(platform_patterns) / 5, 1.0)
                }
        
        return features
    
    def _apply_timing_patterns(self, features: Dict, patterns: List[Dict]) -> Dict:
        """Apply timing optimization patterns."""
        
        if patterns:
            # Extract best posting times
            timing_data = []
            
            for pattern in patterns:
                metrics = pattern.get('metrics', {})
                if 'posted_hour' in metrics:
                    timing_data.append({
                        'hour': metrics['posted_hour'],
                        'day': metrics.get('posted_day', 'unknown'),
                        'engagement': pattern.get('success_rate', 0)
                    })
            
            if timing_data:
                features['timing_optimization'] = {
                    'best_posting_times': sorted(timing_data, key=lambda t: t['engagement'], reverse=True)[:3],
                    'timing_confidence': min(len(timing_data) / 10, 1.0)
                }
        
        return features
    
    def _extract_metric(self, patterns: List[Dict], metric_name: str) -> float:
        """Extract average metric value from patterns."""
        values = []
        
        for pattern in patterns:
            metrics = pattern.get('metrics', {})
            if metric_name in metrics:
                values.append(metrics[metric_name])
        
        return sum(values) / len(values) if values else 0.0
    
    def _extract_viral_indicators(self, patterns: List[Dict]) -> List[str]:
        """Extract common viral indicators from patterns."""
        indicators = set()
        
        for pattern in patterns:
            metadata = pattern.get('metadata', {})
            
            # Add various indicators based on metadata
            if metadata.get('has_trending_audio'):
                indicators.add('trending_audio')
            if metadata.get('has_text_overlay'):
                indicators.add('text_overlay')
            if metadata.get('vertical_format'):
                indicators.add('vertical_video')
            if metadata.get('hook_in_first_3s'):
                indicators.add('strong_hook')
        
        return list(indicators)
    
    def _summarize_patterns(self, patterns: List[Dict]) -> Dict[str, int]:
        """Summarize patterns by type."""
        summary = {}
        
        for pattern in patterns:
            pattern_type = pattern.get('pattern_type', 'unknown')
            summary[pattern_type] = summary.get(pattern_type, 0) + 1
        
        return summary
    
    async def update_patterns_from_new_video(self, user_id: str, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update patterns when a new successful video is added."""
        
        try:
            # Upload the training video
            result = self.mcp_client.call_tool('upload_training_video', {
                'user_id': user_id,
                'storage_path': video_data['storage_path'],
                'original_filename': video_data['filename'],
                'platform': video_data['platform'],
                'views': video_data.get('views', 0),
                'likes': video_data.get('likes', 0),
                'shares': video_data.get('shares', 0),
                'engagement_rate': video_data.get('engagement_rate', 0),
                'viral_score': video_data.get('viral_score', 0)
            })
            
            # Process the new video
            process_result = await self.training_processor._process_single_video(result, user_id)
            
            # Clear cache to force reload
            if user_id in self.pattern_cache:
                del self.pattern_cache[user_id]
            
            return {
                'status': 'success',
                'video_id': result.get('id'),
                'patterns_extracted': sum(process_result.values()),
                'pattern_breakdown': process_result
            }
            
        except Exception as e:
            logger.error(f"Error updating patterns from new video: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }