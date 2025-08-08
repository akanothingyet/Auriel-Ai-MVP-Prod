"""Platform-Specific Optimization Module.

This module optimizes clip selection and characteristics for specific social media platforms.
"""

import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import logging
from datetime import datetime

from ..core.base_model import BaseModel


@dataclass
class PlatformProfile:
    """Profile for a specific platform's preferences."""
    platform_name: str
    optimal_duration: Tuple[float, float]  # (min, max) in seconds
    aspect_ratio: str
    max_file_size: int  # in MB
    preferred_fps: int
    audio_requirements: Dict[str, Any]
    visual_preferences: Dict[str, Any]
    engagement_patterns: Dict[str, float]
    algorithm_factors: Dict[str, float]
    trending_elements: List[str]
    restrictions: List[str]


class PlatformOptimizer(BaseModel):
    """Optimizes clips for specific platforms."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        
        # Initialize platform profiles
        self.platform_profiles = self._initialize_platform_profiles()
        
        # Platform-specific models would be loaded here
        self.platform_models = {}
        
    def _initialize_platform_profiles(self) -> Dict[str, PlatformProfile]:
        """Initialize profiles for different platforms."""
        profiles = {
            'tiktok': PlatformProfile(
                platform_name='tiktok',
                optimal_duration=(15.0, 60.0),
                aspect_ratio='9:16',
                max_file_size=287,  # MB
                preferred_fps=30,
                audio_requirements={
                    'trending_audio': True,
                    'music_sync': True,
                    'voice_clarity': 'high',
                    'background_music_level': 0.6
                },
                visual_preferences={
                    'fast_cuts': True,
                    'text_overlays': True,
                    'effects_density': 'high',
                    'color_saturation': 1.2,
                    'face_prominence': 0.8
                },
                engagement_patterns={
                    'peak_hours': 0.8,  # 6-10am, 7-11pm
                    'scroll_stop_time': 3.0,  # seconds
                    'replay_trigger': 0.7,
                    'share_threshold': 0.8
                },
                algorithm_factors={
                    'completion_rate': 0.3,
                    'replay_rate': 0.2,
                    'share_rate': 0.2,
                    'comment_rate': 0.15,
                    'like_rate': 0.15
                },
                trending_elements=['transitions', 'challenges', 'duets', 'effects'],
                restrictions=['no_explicit_content', 'copyright_music']
            ),
            
            'youtube_shorts': PlatformProfile(
                platform_name='youtube_shorts',
                optimal_duration=(15.0, 60.0),
                aspect_ratio='9:16',
                max_file_size=128,  # MB
                preferred_fps=30,
                audio_requirements={
                    'trending_audio': False,
                    'music_sync': False,
                    'voice_clarity': 'very_high',
                    'background_music_level': 0.4
                },
                visual_preferences={
                    'fast_cuts': False,
                    'text_overlays': True,
                    'effects_density': 'medium',
                    'color_saturation': 1.0,
                    'face_prominence': 0.6
                },
                engagement_patterns={
                    'peak_hours': 0.7,
                    'scroll_stop_time': 5.0,
                    'replay_trigger': 0.6,
                    'share_threshold': 0.7
                },
                algorithm_factors={
                    'watch_time': 0.4,
                    'ctr': 0.25,
                    'engagement': 0.2,
                    'session_duration': 0.15
                },
                trending_elements=['tutorials', 'facts', 'reactions', 'shorts_shelf'],
                restrictions=['community_guidelines', 'copyright_content']
            ),
            
            'instagram_reels': PlatformProfile(
                platform_name='instagram_reels',
                optimal_duration=(15.0, 90.0),
                aspect_ratio='9:16',
                max_file_size=100,  # MB
                preferred_fps=30,
                audio_requirements={
                    'trending_audio': True,
                    'music_sync': True,
                    'voice_clarity': 'medium',
                    'background_music_level': 0.7
                },
                visual_preferences={
                    'fast_cuts': True,
                    'text_overlays': True,
                    'effects_density': 'high',
                    'color_saturation': 1.3,
                    'face_prominence': 0.9
                },
                engagement_patterns={
                    'peak_hours': 0.75,
                    'scroll_stop_time': 3.5,
                    'replay_trigger': 0.65,
                    'share_threshold': 0.75
                },
                algorithm_factors={
                    'engagement_rate': 0.3,
                    'shares': 0.25,
                    'saves': 0.2,
                    'comments': 0.15,
                    'profile_visits': 0.1
                },
                trending_elements=['reels_audio', 'filters', 'remix', 'collab'],
                restrictions=['music_copyright', 'branded_content_rules']
            )
        }
        
        return profiles
        
    def optimize_clip(self, clip_data: Dict[str, Any], 
                     target_platform: str) -> Dict[str, Any]:
        """Optimize a clip for a specific platform.
        
        Args:
            clip_data: Clip information including features and metrics
            target_platform: Target platform name
            
        Returns:
            Optimization recommendations and adjustments
        """
        if target_platform not in self.platform_profiles:
            self.logger.warning(f"Unknown platform: {target_platform}")
            return {}
            
        profile = self.platform_profiles[target_platform]
        
        optimizations = {
            'platform': target_platform,
            'duration_adjustment': self._optimize_duration(clip_data, profile),
            'visual_adjustments': self._optimize_visuals(clip_data, profile),
            'audio_adjustments': self._optimize_audio(clip_data, profile),
            'content_suggestions': self._get_content_suggestions(clip_data, profile),
            'timing_recommendations': self._get_timing_recommendations(profile),
            'export_settings': self._get_export_settings(profile)
        }
        
        return optimizations
        
    def _optimize_duration(self, clip_data: Dict[str, Any], 
                         profile: PlatformProfile) -> Dict[str, Any]:
        """Optimize clip duration for platform."""
        current_duration = clip_data.get('duration', 30.0)
        min_duration, max_duration = profile.optimal_duration
        
        adjustments = {
            'current': current_duration,
            'recommended': current_duration,
            'adjustment_needed': False
        }
        
        if current_duration < min_duration:
            adjustments['recommended'] = min_duration
            adjustments['adjustment_needed'] = True
            adjustments['suggestion'] = f"Extend clip to at least {min_duration}s"
        elif current_duration > max_duration:
            adjustments['recommended'] = max_duration
            adjustments['adjustment_needed'] = True
            adjustments['suggestion'] = f"Trim clip to maximum {max_duration}s"
        else:
            # Platform-specific optimal durations
            if profile.platform_name == 'tiktok':
                if 15 <= current_duration <= 30:
                    adjustments['suggestion'] = "Optimal duration for TikTok"
                else:
                    adjustments['recommended'] = 15.0 if current_duration < 45 else 30.0
                    adjustments['suggestion'] = f"Consider {adjustments['recommended']}s for better engagement"
                    
        return adjustments
        
    def _optimize_visuals(self, clip_data: Dict[str, Any], 
                         profile: PlatformProfile) -> List[Dict[str, Any]]:
        """Get visual optimization recommendations."""
        adjustments = []
        visual_prefs = profile.visual_preferences
        
        # Check for text overlays
        if visual_prefs.get('text_overlays') and not clip_data.get('has_text_overlays'):
            adjustments.append({
                'type': 'add_text_overlays',
                'priority': 'high',
                'description': 'Add engaging text overlays or captions',
                'impact': 0.15
            })
            
        # Check effects density
        current_effects = clip_data.get('effects_count', 0)
        if visual_prefs.get('effects_density') == 'high' and current_effects < 3:
            adjustments.append({
                'type': 'add_effects',
                'priority': 'medium',
                'description': 'Add more visual effects or transitions',
                'impact': 0.10
            })
            
        # Color saturation
        if visual_prefs.get('color_saturation', 1.0) > 1.1:
            adjustments.append({
                'type': 'increase_saturation',
                'priority': 'low',
                'description': f"Increase color saturation by {(visual_prefs['color_saturation']-1)*100:.0f}%",
                'impact': 0.05
            })
            
        # Face prominence
        if visual_prefs.get('face_prominence', 0) > 0.7 and not clip_data.get('has_faces'):
            adjustments.append({
                'type': 'add_human_element',
                'priority': 'high',
                'description': 'Include human faces for better engagement',
                'impact': 0.20
            })
            
        return adjustments
        
    def _optimize_audio(self, clip_data: Dict[str, Any], 
                       profile: PlatformProfile) -> List[Dict[str, Any]]:
        """Get audio optimization recommendations."""
        adjustments = []
        audio_reqs = profile.audio_requirements
        
        # Trending audio
        if audio_reqs.get('trending_audio') and not clip_data.get('uses_trending_audio'):
            adjustments.append({
                'type': 'use_trending_audio',
                'priority': 'high',
                'description': 'Use trending audio or music',
                'impact': 0.25
            })
            
        # Music sync
        if audio_reqs.get('music_sync') and clip_data.get('music_sync_score', 0) < 0.7:
            adjustments.append({
                'type': 'improve_music_sync',
                'priority': 'medium',
                'description': 'Better sync cuts and transitions to music beats',
                'impact': 0.15
            })
            
        # Voice clarity
        if audio_reqs.get('voice_clarity') in ['high', 'very_high'] and clip_data.get('has_voice'):
            adjustments.append({
                'type': 'enhance_voice_clarity',
                'priority': 'medium',
                'description': 'Improve voice clarity and reduce background noise',
                'impact': 0.10
            })
            
        return adjustments
        
    def _get_content_suggestions(self, clip_data: Dict[str, Any], 
                               profile: PlatformProfile) -> List[str]:
        """Get content-specific suggestions for platform."""
        suggestions = []
        
        # Platform-specific trending elements
        for element in profile.trending_elements:
            if element == 'transitions' and clip_data.get('transition_count', 0) < 3:
                suggestions.append("Add smooth transitions between scenes")
            elif element == 'challenges' and profile.platform_name == 'tiktok':
                suggestions.append("Consider participating in trending challenges")
            elif element == 'tutorials' and profile.platform_name == 'youtube_shorts':
                suggestions.append("Structure content as mini-tutorial or how-to")
            elif element == 'filters' and profile.platform_name == 'instagram_reels':
                suggestions.append("Use Instagram's trending filters or effects")
                
        return suggestions
        
    def _get_timing_recommendations(self, profile: PlatformProfile) -> Dict[str, Any]:
        """Get platform-specific timing recommendations."""
        return {
            'best_posting_times': self._get_best_posting_times(profile.platform_name),
            'peak_engagement_hours': profile.engagement_patterns.get('peak_hours', 0.7),
            'day_of_week_factors': self._get_day_factors(profile.platform_name)
        }
        
    def _get_best_posting_times(self, platform: str) -> List[str]:
        """Get best posting times for platform."""
        posting_times = {
            'tiktok': ['6:00-10:00', '19:00-23:00'],
            'youtube_shorts': ['12:00-15:00', '19:00-21:00'],
            'instagram_reels': ['11:00-13:00', '19:00-21:00']
        }
        return posting_times.get(platform, ['12:00-13:00', '19:00-20:00'])
        
    def _get_day_factors(self, platform: str) -> Dict[str, float]:
        """Get engagement factors by day of week."""
        if platform == 'tiktok':
            return {
                'monday': 0.9, 'tuesday': 1.0, 'wednesday': 1.0,
                'thursday': 1.1, 'friday': 1.2, 'saturday': 1.0, 'sunday': 0.9
            }
        else:
            return {
                'monday': 0.9, 'tuesday': 0.95, 'wednesday': 1.0,
                'thursday': 1.0, 'friday': 1.1, 'saturday': 1.05, 'sunday': 0.95
            }
            
    def _get_export_settings(self, profile: PlatformProfile) -> Dict[str, Any]:
        """Get optimal export settings for platform."""
        return {
            'resolution': '1080x1920' if profile.aspect_ratio == '9:16' else '1920x1080',
            'fps': profile.preferred_fps,
            'bitrate': '8000k',  # 8 Mbps
            'audio_bitrate': '256k',
            'codec': 'h264',
            'audio_codec': 'aac',
            'max_file_size_mb': profile.max_file_size,
            'format': 'mp4'
        }
        
    def predict_platform_performance(self, clip_features: Dict[str, Any],
                                   platform: str) -> Dict[str, float]:
        """Predict clip performance on specific platform.
        
        Args:
            clip_features: Features of the clip
            platform: Target platform
            
        Returns:
            Performance predictions
        """
        if platform not in self.platform_profiles:
            return {}
            
        profile = self.platform_profiles[platform]
        
        # Base predictions
        predictions = {
            'estimated_views': 0.0,
            'estimated_engagement': 0.0,
            'viral_probability': 0.0,
            'algorithm_score': 0.0
        }
        
        # Calculate algorithm score based on platform factors
        algorithm_score = 0.0
        for factor, weight in profile.algorithm_factors.items():
            factor_score = clip_features.get(f'predicted_{factor}', 0.5)
            algorithm_score += factor_score * weight
            
        predictions['algorithm_score'] = algorithm_score
        
        # Estimate performance
        predictions['estimated_views'] = self._estimate_views(algorithm_score, platform)
        predictions['estimated_engagement'] = algorithm_score * 0.1  # 10% engagement rate at max
        predictions['viral_probability'] = self._calculate_viral_probability(
            algorithm_score, clip_features, platform
        )
        
        return predictions
        
    def _estimate_views(self, algorithm_score: float, platform: str) -> float:
        """Estimate view count based on algorithm score."""
        base_views = {
            'tiktok': 10000,
            'youtube_shorts': 5000,
            'instagram_reels': 7500
        }
        
        base = base_views.get(platform, 5000)
        multiplier = algorithm_score ** 2  # Exponential growth for high scores
        
        return base * multiplier
        
    def _calculate_viral_probability(self, algorithm_score: float,
                                   clip_features: Dict[str, Any],
                                   platform: str) -> float:
        """Calculate probability of going viral on platform."""
        # Base probability from algorithm score
        base_prob = algorithm_score
        
        # Platform-specific boosts
        if platform == 'tiktok':
            if clip_features.get('uses_trending_audio'):
                base_prob *= 1.3
            if clip_features.get('hook_strength', 0) > 0.8:
                base_prob *= 1.2
                
        elif platform == 'youtube_shorts':
            if clip_features.get('educational_value', 0) > 0.7:
                base_prob *= 1.2
            if clip_features.get('thumbnail_quality', 0) > 0.8:
                base_prob *= 1.1
                
        return min(1.0, base_prob)