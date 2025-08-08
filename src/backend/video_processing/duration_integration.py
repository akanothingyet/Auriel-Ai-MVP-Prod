"""Duration Intelligence Integration for Video Processing Pipeline.

Integrates duration analysis and optimization into the main video processing workflow.
"""

import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from pathlib import Path
import json
from datetime import datetime

from ..agents.ai_ml.duration_intelligence.duration_intelligence import ContentAwareDurationIntelligence
from ..agents.ai_ml.duration_intelligence.security.secure_duration_intelligence import (
    SecureDurationIntelligence, DurationSecurityConfig
)


class DurationProcessingIntegration:
    """Integrates duration intelligence into video processing pipeline."""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Initialize duration intelligence
        self.duration_intelligence = ContentAwareDurationIntelligence(config)
        
        # Initialize secure wrapper if security is enabled
        if self.config.get('enable_security', True):
            security_config = DurationSecurityConfig(
                require_authentication=self.config.get('require_auth', False),
                enable_audit_logging=self.config.get('audit_logging', True)
            )
            self.secure_duration = SecureDurationIntelligence(
                self.duration_intelligence,
                security_config
            )
        else:
            self.secure_duration = None
            
    def process_video_duration(
        self,
        video_path: str,
        video_metadata: Dict[str, Any],
        detected_clips: List[Dict[str, Any]],
        target_platforms: List[str],
        enable_ab_testing: bool = True
    ) -> Dict[str, Any]:
        """Process video for duration optimization."""
        try:
            # Extract video features from metadata
            video_features = self._extract_video_features(video_metadata)
            
            # Extract video frames for analysis
            video_frames = self._extract_key_frames(video_path, video_metadata)
            
            # Convert clips to hooks
            detected_hooks = self._clips_to_hooks(detected_clips)
            
            # Create audience profile from metadata
            audience_profile = self._create_audience_profile(video_metadata)
            
            # Perform duration analysis
            if self.secure_duration:
                # Use secure wrapper
                result = self.secure_duration.secure_analyze_duration(
                    video_id=video_metadata.get('video_id', 'unknown'),
                    video_features=video_features,
                    video_frames=video_frames,
                    detected_hooks=detected_hooks,
                    target_platforms=target_platforms,
                    audience_profile=audience_profile,
                    enable_ab_testing=enable_ab_testing,
                    auth_token=video_metadata.get('auth_token')
                )
            else:
                # Direct analysis
                result = self.duration_intelligence.analyze_video_duration(
                    video_id=video_metadata.get('video_id', 'unknown'),
                    video_features=video_features,
                    video_frames=video_frames,
                    detected_hooks=detected_hooks,
                    target_platforms=target_platforms,
                    audience_profile=audience_profile,
                    enable_ab_testing=enable_ab_testing
                )
                
            # Process results for pipeline
            processed_result = self._process_duration_result(result, detected_clips)
            
            return processed_result
            
        except Exception as e:
            self.logger.error(f"Duration processing failed: {e}")
            return self._get_fallback_duration_result(video_metadata, detected_clips)
            
    def optimize_clip_durations(
        self,
        clips: List[Dict[str, Any]],
        duration_analysis: Dict[str, Any],
        target_platform: str
    ) -> List[Dict[str, Any]]:
        """Optimize clip durations based on analysis."""
        optimized_clips = []
        
        for clip in clips:
            optimized_clip = clip.copy()
            
            # Get platform-specific recommendation
            platform_duration = duration_analysis['platform_recommendations'].get(
                target_platform, duration_analysis['optimal_duration']
            )
            
            # Check if clip needs trimming
            if clip['end_time'] > platform_duration:
                # Find best story endpoint within platform limit
                story_endpoints = duration_analysis.get('story_endpoints', [])
                valid_endpoints = [ep for ep in story_endpoints if ep <= platform_duration]
                
                if valid_endpoints:
                    # Use closest valid story endpoint
                    optimized_clip['end_time'] = max(valid_endpoints)
                    optimized_clip['duration_optimized'] = True
                    optimized_clip['optimization_reason'] = 'Trimmed to story endpoint'
                else:
                    # Use platform limit
                    optimized_clip['end_time'] = platform_duration
                    optimized_clip['duration_optimized'] = True
                    optimized_clip['optimization_reason'] = f'Trimmed to {target_platform} limit'
                    
                # Update duration
                optimized_clip['duration'] = optimized_clip['end_time'] - optimized_clip['start_time']
                
            # Add engagement prediction for this duration
            engagement_curve = duration_analysis.get('engagement_curve', [])
            if engagement_curve:
                # Estimate engagement for clip duration
                time_ratio = optimized_clip['duration'] / duration_analysis['optimal_duration']
                curve_index = min(int(time_ratio * len(engagement_curve)), len(engagement_curve) - 1)
                optimized_clip['predicted_engagement'] = engagement_curve[curve_index]
                
            # Add platform-specific metadata
            optimized_clip['platform_optimized_for'] = target_platform
            optimized_clip['confidence_score'] = duration_analysis.get('confidence_score', 0.5)
            
            optimized_clips.append(optimized_clip)
            
        return optimized_clips
        
    def apply_duration_to_video(
        self,
        video_path: str,
        duration: float,
        output_path: str,
        fade_out: bool = True
    ) -> bool:
        """Apply duration to video file."""
        try:
            from ..video_processing.core.processor import VideoProcessor
            
            processor = VideoProcessor()
            
            # Trim video to specified duration
            trim_params = {
                'start_time': 0,
                'end_time': duration,
                'fade_out': fade_out,
                'fade_duration': 0.5 if fade_out else 0
            }
            
            success = processor.trim_video(video_path, output_path, trim_params)
            
            if success:
                self.logger.info(f"Successfully trimmed video to {duration}s")
            else:
                self.logger.error("Failed to trim video")
                
            return success
            
        except Exception as e:
            self.logger.error(f"Failed to apply duration: {e}")
            return False
            
    def _extract_video_features(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Extract features for duration analysis."""
        features = {
            'content_type': metadata.get('content_type', 'general'),
            'content_complexity': metadata.get('complexity_score', 0.5),
            'hook_strength': metadata.get('hook_strength', 0.5),
            'platform_preference': 0.5,
            'audience_type': 0.5,
            'time_of_day': datetime.now().hour,
            'day_of_week': datetime.now().weekday(),
            'trending_score': metadata.get('trending_score', 0.5)
        }
        
        # Add feature vector if available
        if 'feature_vector' in metadata:
            features['feature_vector'] = np.array(metadata['feature_vector'])
        else:
            # Create dummy feature vector
            features['feature_vector'] = np.random.randn(64)
            
        return features
        
    def _extract_key_frames(
        self,
        video_path: str,
        metadata: Dict[str, Any]
    ) -> List[np.ndarray]:
        """Extract key frames for analysis."""
        # This would use actual video frame extraction
        # For now, return dummy frames
        
        duration = metadata.get('duration', 300)
        num_frames = min(int(duration), 120)  # Max 120 frames
        
        # Create dummy frame features
        frames = [np.random.randn(64) for _ in range(num_frames)]
        
        return frames
        
    def _clips_to_hooks(self, clips: List[Dict[str, Any]]) -> List[Tuple[float, float]]:
        """Convert detected clips to hook format."""
        hooks = []
        
        for clip in clips:
            # Use clip start as hook time
            hook_time = clip.get('start_time', 0)
            hook_strength = clip.get('viral_score', 0.5)
            
            # Only include strong hooks
            if hook_strength > 0.6:
                hooks.append((hook_time, hook_strength))
                
        return sorted(hooks, key=lambda x: x[0])
        
    def _create_audience_profile(self, metadata: Dict[str, Any]) -> Dict[str, float]:
        """Create audience profile from metadata."""
        profile = {
            'age_group': metadata.get('target_age_group', 3),
            'attention_span': metadata.get('audience_attention_span', 0.5),
            'content_preference': 0.5,
            'platform_usage': 0.7,
            'viewing_time': 12,  # Default noon
            'device_type': 0.7,  # Mostly mobile
            'connection_speed': 0.8,
            'previous_completion_rate': metadata.get('avg_completion_rate', 0.6),
            'engagement_history': metadata.get('avg_engagement', 0.5),
            'subscription_status': 0.3,
            'notification_enabled': 0.5,
            'repeat_viewer': 0.4
        }
        
        return profile
        
    def _process_duration_result(
        self,
        result,
        clips: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Process duration result for pipeline consumption."""
        processed = {
            'optimal_duration': result.optimal_duration,
            'confidence_score': result.confidence_score,
            'platform_recommendations': result.platform_recommendations,
            'story_endpoints': result.duration_prediction.story_endpoints,
            'engagement_curve': result.duration_analysis.engagement_curve,
            'insights': result.insights,
            'optimization_path': result.optimization_path,
            'ab_test_created': result.ab_test_variants is not None
        }
        
        # Add A/B test info if created
        if result.ab_test_variants:
            processed['ab_test_variants'] = [
                {
                    'variant_id': v.variant_id,
                    'duration': v.duration,
                    'rationale': v.rationale,
                    'platform': v.platform
                }
                for v in result.ab_test_variants
            ]
            
        # Add clip-specific recommendations
        processed['clip_recommendations'] = []
        for clip in clips:
            clip_rec = {
                'clip_id': clip.get('id'),
                'original_duration': clip.get('duration', 0),
                'recommended_duration': min(
                    clip.get('end_time', 0),
                    result.optimal_duration
                )
            }
            
            # Check story alignment
            if result.duration_prediction.story_endpoints:
                closest_endpoint = min(
                    result.duration_prediction.story_endpoints,
                    key=lambda x: abs(x - clip.get('end_time', 0))
                )
                clip_rec['nearest_story_endpoint'] = closest_endpoint
                clip_rec['story_aligned'] = abs(
                    closest_endpoint - clip.get('end_time', 0)
                ) < 5.0
                
            processed['clip_recommendations'].append(clip_rec)
            
        return processed
        
    def _get_fallback_duration_result(
        self,
        metadata: Dict[str, Any],
        clips: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Get fallback duration result for error cases."""
        # Use simple heuristics
        content_type = metadata.get('content_type', 'general')
        
        # Default durations by content type
        default_durations = {
            'tutorial': 480.0,  # 8 minutes
            'vlog': 600.0,  # 10 minutes
            'shorts': 30.0,  # 30 seconds
            'comedy': 180.0,  # 3 minutes
            'general': 300.0  # 5 minutes
        }
        
        optimal_duration = default_durations.get(content_type, 300.0)
        
        return {
            'optimal_duration': optimal_duration,
            'confidence_score': 0.3,  # Low confidence
            'platform_recommendations': {
                'youtube': optimal_duration,
                'tiktok': min(optimal_duration, 60.0),
                'instagram_reels': min(optimal_duration, 30.0)
            },
            'story_endpoints': [optimal_duration / 3, optimal_duration * 2/3, optimal_duration],
            'engagement_curve': [0.8, 0.7, 0.6, 0.5],
            'insights': ['Using default duration due to analysis error'],
            'optimization_path': ['Apply standard duration for content type'],
            'ab_test_created': False,
            'clip_recommendations': [
                {
                    'clip_id': clip.get('id'),
                    'original_duration': clip.get('duration', 0),
                    'recommended_duration': min(clip.get('duration', 0), optimal_duration)
                }
                for clip in clips
            ]
        }


class BatchDurationProcessor:
    """Process multiple videos for duration optimization."""
    
    def __init__(self, duration_integration: DurationProcessingIntegration):
        self.duration_integration = duration_integration
        self.logger = logging.getLogger(__name__)
        
    def process_batch(
        self,
        video_batch: List[Dict[str, Any]],
        target_platforms: List[str],
        enable_ab_testing: bool = False
    ) -> List[Dict[str, Any]]:
        """Process batch of videos for duration optimization."""
        results = []
        
        # Group by content type for better learning
        content_groups = {}
        for video in video_batch:
            content_type = video.get('metadata', {}).get('content_type', 'general')
            if content_type not in content_groups:
                content_groups[content_type] = []
            content_groups[content_type].append(video)
            
        # Process each group
        for content_type, videos in content_groups.items():
            self.logger.info(f"Processing {len(videos)} {content_type} videos")
            
            for video in videos:
                try:
                    result = self.duration_integration.process_video_duration(
                        video_path=video['path'],
                        video_metadata=video.get('metadata', {}),
                        detected_clips=video.get('clips', []),
                        target_platforms=target_platforms,
                        enable_ab_testing=enable_ab_testing
                    )
                    
                    results.append({
                        'video_id': video.get('id'),
                        'status': 'success',
                        'duration_analysis': result
                    })
                    
                except Exception as e:
                    self.logger.error(f"Failed to process video {video.get('id')}: {e}")
                    results.append({
                        'video_id': video.get('id'),
                        'status': 'error',
                        'error': str(e)
                    })
                    
        return results