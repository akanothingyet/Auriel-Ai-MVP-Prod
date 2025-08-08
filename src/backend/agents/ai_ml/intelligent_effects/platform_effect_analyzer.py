"""
Platform Effect Analyzer
========================

Analyzes platform-specific preferences for video effects.
Learns optimal effects, intensities, and timing for different platforms.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
from collections import defaultdict
import json
import logging
from dataclasses import dataclass
from enum import Enum

from .effect_engagement_mapper import EffectType, EffectApplication, EngagementMetrics

logger = logging.getLogger(__name__)


class Platform(Enum):
    """Supported platforms"""
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    TWITTER = "twitter"
    SNAPCHAT = "snapchat"
    LINKEDIN = "linkedin"


@dataclass
class PlatformProfile:
    """Platform-specific preferences"""
    name: str
    preferred_effects: List[EffectType]
    avoided_effects: List[EffectType]
    optimal_intensity_range: Tuple[float, float]
    preferred_duration_range: Tuple[float, float]
    audience_demographics: Dict[str, Any]
    algorithm_preferences: Dict[str, Any]
    trending_patterns: Dict[str, Any]


class PlatformEffectModel(nn.Module):
    """Neural network for platform-specific effect prediction"""
    
    def __init__(self, input_dim: int = 32, hidden_dim: int = 64):
        super().__init__()
        self.platform_encoder = nn.Embedding(8, 16)  # 8 platforms, 16 dim embedding
        self.effect_encoder = nn.Embedding(20, 16)   # 20 effect types, 16 dim embedding
        
        self.network = nn.Sequential(
            nn.Linear(input_dim + 32, hidden_dim),  # input + embeddings
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 3)  # intensity, duration, engagement prediction
        )
        
    def forward(self, features, platform_id, effect_id):
        platform_emb = self.platform_encoder(platform_id)
        effect_emb = self.effect_encoder(effect_id)
        
        combined = torch.cat([features, platform_emb, effect_emb], dim=-1)
        return torch.sigmoid(self.network(combined))


class PlatformEffectAnalyzer:
    """Analyzes platform-specific effect preferences"""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize platform effect analyzer.
        
        Args:
            model_path: Path to pre-trained model
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = PlatformEffectModel().to(self.device)
        
        # Platform profiles
        self.platform_profiles = self._initialize_platform_profiles()
        
        # Performance tracking
        self.platform_performance = defaultdict(lambda: defaultdict(list))
        self.effect_trends = defaultdict(lambda: defaultdict(list))
        
        # Platform mappings
        self.platform_to_id = {platform.value: i for i, platform in enumerate(Platform)}
        self.effect_to_id = {effect.value: i for i, effect in enumerate(EffectType)}
        
        if model_path:
            self.load_model(model_path)
            
        logger.info("Platform effect analyzer initialized")
    
    def _initialize_platform_profiles(self) -> Dict[str, PlatformProfile]:
        """Initialize platform-specific profiles"""
        profiles = {}
        
        # TikTok Profile
        profiles[Platform.TIKTOK.value] = PlatformProfile(
            name="TikTok",
            preferred_effects=[
                EffectType.COLOR_FILTER, EffectType.SPEED_UP, EffectType.REVERSE,
                EffectType.TRANSITION, EffectType.ZOOM, EffectType.MIRROR
            ],
            avoided_effects=[EffectType.BLUR, EffectType.SLOW_MOTION],
            optimal_intensity_range=(0.7, 0.9),
            preferred_duration_range=(0.5, 3.0),
            audience_demographics={
                'age_range': (16, 24),
                'attention_span': 'very_short',
                'engagement_style': 'high_energy'
            },
            algorithm_preferences={
                'completion_rate_weight': 0.8,
                'replay_weight': 0.9,
                'share_weight': 0.7
            },
            trending_patterns={
                'effect_cycles': 'fast',
                'saturation_point': 'low',
                'viral_threshold': 0.8
            }
        )
        
        # YouTube Profile
        profiles[Platform.YOUTUBE.value] = PlatformProfile(
            name="YouTube",
            preferred_effects=[
                EffectType.BRIGHTNESS, EffectType.CONTRAST, EffectType.AUDIO_FILTER,
                EffectType.TEXT, EffectType.CROP
            ],
            avoided_effects=[EffectType.SHAKE, EffectType.MIRROR],
            optimal_intensity_range=(0.5, 0.7),
            preferred_duration_range=(5.0, 30.0),
            audience_demographics={
                'age_range': (18, 35),
                'attention_span': 'medium',
                'engagement_style': 'informative'
            },
            algorithm_preferences={
                'watch_time_weight': 0.9,
                'retention_weight': 0.8,
                'click_through_weight': 0.6
            },
            trending_patterns={
                'effect_cycles': 'medium',
                'saturation_point': 'medium',
                'viral_threshold': 0.6
            }
        )
        
        # Instagram Profile
        profiles[Platform.INSTAGRAM.value] = PlatformProfile(
            name="Instagram",
            preferred_effects=[
                EffectType.COLOR_FILTER, EffectType.VIGNETTE, EffectType.SATURATION,
                EffectType.BRIGHTNESS, EffectType.OVERLAY
            ],
            avoided_effects=[EffectType.SHAKE, EffectType.REVERSE],
            optimal_intensity_range=(0.6, 0.8),
            preferred_duration_range=(3.0, 15.0),
            audience_demographics={
                'age_range': (18, 32),
                'attention_span': 'short',
                'engagement_style': 'aesthetic'
            },
            algorithm_preferences={
                'engagement_rate_weight': 0.8,
                'save_weight': 0.7,
                'share_weight': 0.6
            },
            trending_patterns={
                'effect_cycles': 'medium',
                'saturation_point': 'medium',
                'viral_threshold': 0.7
            }
        )
        
        return profiles
    
    def analyze_platform_preferences(self, platform: str, 
                                   content_type: str) -> Dict[str, Any]:
        """Analyze preferences for specific platform and content type"""
        platform_key = platform.lower()
        profile = self.platform_profiles.get(platform_key)
        
        if not profile:
            logger.warning(f"Unknown platform: {platform}")
            return self._get_default_preferences()
        
        # Get historical performance data
        historical_data = self.platform_performance[platform_key]
        
        analysis = {
            'platform': platform,
            'content_type': content_type,
            'preferred_effects': self._rank_effects_by_performance(
                profile.preferred_effects, historical_data, content_type
            ),
            'optimal_settings': self._calculate_optimal_settings(
                profile, historical_data, content_type
            ),
            'trend_alignment': self._analyze_trend_alignment(
                platform_key, content_type
            ),
            'algorithm_optimization': self._get_algorithm_optimization(profile),
            'confidence_scores': self._calculate_confidence_scores(
                platform_key, historical_data
            )
        }
        
        return analysis
    
    def _rank_effects_by_performance(self, preferred_effects: List[EffectType],
                                   historical_data: Dict[str, List],
                                   content_type: str) -> List[Dict[str, Any]]:
        """Rank effects by performance for content type"""
        ranked_effects = []
        
        for effect in preferred_effects:
            effect_data = historical_data.get(effect.value, [])
            
            # Filter by content type
            content_data = [
                entry for entry in effect_data 
                if entry.get('content_type', '').lower() == content_type.lower()
            ]
            
            if content_data:
                avg_performance = np.mean([
                    entry['engagement_metrics'].viral_score 
                    for entry in content_data
                ])
                data_points = len(content_data)
            else:
                avg_performance = 0.5  # Default score
                data_points = 0
            
            ranked_effects.append({
                'effect': effect,
                'performance_score': avg_performance,
                'data_points': data_points,
                'confidence': min(0.9, data_points / 10),
                'recommended_intensity': self._get_recommended_intensity(
                    effect, content_data
                )
            })
        
        # Sort by performance
        ranked_effects.sort(key=lambda x: x['performance_score'], reverse=True)
        return ranked_effects
    
    def _calculate_optimal_settings(self, profile: PlatformProfile,
                                  historical_data: Dict[str, List],
                                  content_type: str) -> Dict[str, Any]:
        """Calculate optimal effect settings"""
        settings = {
            'intensity_range': profile.optimal_intensity_range,
            'duration_range': profile.preferred_duration_range,
            'timing_preferences': {},
            'parameter_optimization': {}
        }
        
        # Analyze timing preferences
        all_data = []
        for effect_data in historical_data.values():
            all_data.extend([
                entry for entry in effect_data
                if entry.get('content_type', '').lower() == content_type.lower()
            ])
        
        if all_data:
            # Optimal timing
            high_performance = [
                entry for entry in all_data
                if entry['engagement_metrics'].viral_score > 0.7
            ]
            
            if high_performance:
                optimal_start_times = [
                    entry['effect_application'].start_time 
                    for entry in high_performance
                ]
                optimal_durations = [
                    entry['effect_application'].duration 
                    for entry in high_performance
                ]
                
                settings['timing_preferences'] = {
                    'optimal_start_time': np.median(optimal_start_times),
                    'optimal_duration': np.median(optimal_durations),
                    'timing_variance': np.std(optimal_start_times)
                }
        
        return settings
    
    def _analyze_trend_alignment(self, platform: str, 
                               content_type: str) -> Dict[str, Any]:
        """Analyze alignment with current trends"""
        trends = self.effect_trends[platform]
        
        trend_analysis = {
            'trending_effects': [],
            'declining_effects': [],
            'emerging_effects': [],
            'trend_score': 0.0
        }
        
        for effect, trend_data in trends.items():
            if len(trend_data) < 2:
                continue
                
            # Calculate trend direction
            recent_performance = trend_data[-5:]  # Last 5 data points
            older_performance = trend_data[-10:-5]  # Previous 5 data points
            
            if recent_performance and older_performance:
                recent_avg = np.mean(recent_performance)
                older_avg = np.mean(older_performance)
                trend_direction = recent_avg - older_avg
                
                if trend_direction > 0.1:
                    trend_analysis['trending_effects'].append({
                        'effect': effect,
                        'trend_strength': trend_direction,
                        'current_performance': recent_avg
                    })
                elif trend_direction < -0.1:
                    trend_analysis['declining_effects'].append({
                        'effect': effect,
                        'decline_rate': abs(trend_direction),
                        'current_performance': recent_avg
                    })
        
        # Calculate overall trend alignment score
        if trend_analysis['trending_effects']:
            trend_analysis['trend_score'] = np.mean([
                effect['current_performance'] 
                for effect in trend_analysis['trending_effects']
            ])
        
        return trend_analysis
    
    def _get_algorithm_optimization(self, profile: PlatformProfile) -> Dict[str, Any]:
        """Get algorithm-specific optimization recommendations"""
        return {
            'focus_metrics': profile.algorithm_preferences,
            'optimization_strategy': self._determine_optimization_strategy(profile),
            'timing_recommendations': self._get_timing_recommendations(profile),
            'engagement_targets': self._calculate_engagement_targets(profile)
        }
    
    def _determine_optimization_strategy(self, profile: PlatformProfile) -> str:
        """Determine optimization strategy based on platform"""
        prefs = profile.algorithm_preferences
        
        if prefs.get('completion_rate_weight', 0) > 0.7:
            return 'completion_focused'
        elif prefs.get('watch_time_weight', 0) > 0.7:
            return 'retention_focused'
        elif prefs.get('engagement_rate_weight', 0) > 0.7:
            return 'engagement_focused'
        else:
            return 'balanced'
    
    def _get_timing_recommendations(self, profile: PlatformProfile) -> Dict[str, Any]:
        """Get timing recommendations for platform"""
        duration_range = profile.preferred_duration_range
        
        return {
            'optimal_duration': np.mean(duration_range),
            'duration_variance': duration_range[1] - duration_range[0],
            'effect_timing': {
                'early_hooks': duration_range[0] * 0.2,
                'mid_effects': duration_range[0] * 0.5,
                'late_effects': duration_range[0] * 0.8
            }
        }
    
    def _calculate_engagement_targets(self, profile: PlatformProfile) -> Dict[str, float]:
        """Calculate engagement targets for platform"""
        viral_threshold = profile.trending_patterns.get('viral_threshold', 0.7)
        
        return {
            'minimum_engagement': viral_threshold * 0.6,
            'target_engagement': viral_threshold * 0.8,
            'viral_threshold': viral_threshold,
            'excellence_threshold': viral_threshold * 1.2
        }
    
    def _calculate_confidence_scores(self, platform: str,
                                   historical_data: Dict[str, List]) -> Dict[str, float]:
        """Calculate confidence scores for recommendations"""
        total_data_points = sum(len(data) for data in historical_data.values())
        
        confidence = {
            'overall_confidence': min(0.9, total_data_points / 100),
            'effect_confidence': {},
            'trend_confidence': min(0.8, len(self.effect_trends[platform]) / 10)
        }
        
        for effect, data in historical_data.items():
            confidence['effect_confidence'][effect] = min(0.9, len(data) / 20)
        
        return confidence
    
    def _get_recommended_intensity(self, effect: EffectType,
                                 content_data: List[Dict]) -> float:
        """Get recommended intensity for effect"""
        if not content_data:
            return 0.7  # Default intensity
        
        # Find optimal intensity from high-performing examples
        high_performance = [
            entry for entry in content_data
            if entry['engagement_metrics'].viral_score > 0.7
        ]
        
        if high_performance:
            intensities = [
                entry['effect_application'].intensity 
                for entry in high_performance
            ]
            return np.median(intensities)
        else:
            return 0.7
    
    def _get_default_preferences(self) -> Dict[str, Any]:
        """Get default preferences for unknown platforms"""
        return {
            'platform': 'unknown',
            'preferred_effects': [
                {'effect': EffectType.BRIGHTNESS, 'performance_score': 0.6},
                {'effect': EffectType.CONTRAST, 'performance_score': 0.6},
                {'effect': EffectType.SATURATION, 'performance_score': 0.5}
            ],
            'optimal_settings': {
                'intensity_range': (0.5, 0.7),
                'duration_range': (5.0, 15.0)
            },
            'confidence_scores': {'overall_confidence': 0.3}
        }
    
    def learn_platform_performance(self, platform: str, effect: EffectApplication,
                                 metrics: EngagementMetrics, content_type: str):
        """Learn from platform-specific performance"""
        platform_key = platform.lower()
        
        # Store performance data
        self.platform_performance[platform_key][effect.effect_type.value].append({
            'effect_application': effect,
            'engagement_metrics': metrics,
            'content_type': content_type,
            'timestamp': np.datetime64('now')
        })
        
        # Update trend data
        self.effect_trends[platform_key][effect.effect_type.value].append(
            metrics.viral_score
        )
        
        # Limit trend data to recent entries
        if len(self.effect_trends[platform_key][effect.effect_type.value]) > 50:
            self.effect_trends[platform_key][effect.effect_type.value] = \
                self.effect_trends[platform_key][effect.effect_type.value][-50:]
        
        logger.info(f"Updated platform performance for {platform} - {effect.effect_type}")
    
    def compare_platforms(self, effect_type: EffectType,
                         content_type: str) -> Dict[str, Any]:
        """Compare effect performance across platforms"""
        comparison = {
            'effect_type': effect_type,
            'content_type': content_type,
            'platform_rankings': [],
            'best_platform': None,
            'performance_differences': {}
        }
        
        platform_scores = {}
        
        for platform in Platform:
            platform_key = platform.value
            effect_data = self.platform_performance[platform_key].get(
                effect_type.value, []
            )
            
            content_data = [
                entry for entry in effect_data
                if entry.get('content_type', '').lower() == content_type.lower()
            ]
            
            if content_data:
                avg_score = np.mean([
                    entry['engagement_metrics'].viral_score 
                    for entry in content_data
                ])
                platform_scores[platform_key] = {
                    'score': avg_score,
                    'data_points': len(content_data)
                }
        
        # Rank platforms
        sorted_platforms = sorted(
            platform_scores.items(),
            key=lambda x: x[1]['score'],
            reverse=True
        )
        
        comparison['platform_rankings'] = sorted_platforms
        if sorted_platforms:
            comparison['best_platform'] = sorted_platforms[0][0]
        
        return comparison
    
    def get_cross_platform_strategy(self, content_type: str) -> Dict[str, Any]:
        """Get strategy for multi-platform content"""
        strategy = {
            'universal_effects': [],
            'platform_specific': {},
            'adaptation_required': [],
            'optimization_priority': []
        }
        
        # Find effects that work well across platforms
        effect_performance = defaultdict(list)
        
        for platform in Platform:
            platform_key = platform.value
            for effect_type in EffectType:
                effect_data = self.platform_performance[platform_key].get(
                    effect_type.value, []
                )
                
                content_data = [
                    entry for entry in effect_data
                    if entry.get('content_type', '').lower() == content_type.lower()
                ]
                
                if content_data:
                    avg_score = np.mean([
                        entry['engagement_metrics'].viral_score 
                        for entry in content_data
                    ])
                    effect_performance[effect_type.value].append(avg_score)
        
        # Identify universal effects (perform well across platforms)
        for effect, scores in effect_performance.items():
            if len(scores) >= 3 and np.mean(scores) > 0.6 and np.std(scores) < 0.2:
                strategy['universal_effects'].append({
                    'effect': effect,
                    'avg_performance': np.mean(scores),
                    'consistency': 1.0 - np.std(scores)
                })
        
        return strategy