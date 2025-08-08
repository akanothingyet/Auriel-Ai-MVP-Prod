"""
Audience Behavior Analyzer
==========================

Analyzes audience behavior patterns across platforms to understand engagement preferences,
viewing habits, and content consumption patterns for optimal content optimization.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import logging
from collections import defaultdict

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from .algorithm_understanding import Platform

logger = logging.getLogger(__name__)


class AudienceSegment(Enum):
    """Audience demographic segments."""
    GEN_Z = "gen_z"  # 16-24
    MILLENNIALS = "millennials"  # 25-40
    GEN_X = "gen_x"  # 41-56
    BOOMERS = "boomers"  # 57+
    TEENS = "teens"  # 13-17
    ADULTS = "adults"  # 18-65
    SENIORS = "seniors"  # 65+


class ContentCategory(Enum):
    """Content categories for behavior analysis."""
    ENTERTAINMENT = "entertainment"
    EDUCATIONAL = "educational"
    NEWS = "news"
    LIFESTYLE = "lifestyle"
    SPORTS = "sports"
    MUSIC = "music"
    GAMING = "gaming"
    TECHNOLOGY = "technology"
    FASHION = "fashion"
    FOOD = "food"
    TRAVEL = "travel"
    BUSINESS = "business"


@dataclass
class AudienceBehaviorProfile:
    """Profile of audience behavior patterns."""
    segment: AudienceSegment
    platform: Platform
    engagement_patterns: Dict[str, float]
    content_preferences: Dict[ContentCategory, float]
    viewing_habits: Dict[str, Any]
    interaction_patterns: Dict[str, float]
    timing_preferences: Dict[str, Any]
    attention_span: Dict[str, float]
    sharing_behavior: Dict[str, float]
    discovery_methods: Dict[str, float]
    device_preferences: Dict[str, float]
    language_preferences: List[str]
    geographic_patterns: Dict[str, Any]
    seasonal_variations: Dict[str, float]
    confidence_score: float
    sample_size: int
    last_updated: datetime


@dataclass
class BehaviorInsight:
    """Insight about audience behavior."""
    segment: AudienceSegment
    platform: Platform
    insight_type: str
    description: str
    confidence: float
    impact_score: float
    trend_direction: str
    supporting_data: Dict[str, Any]
    recommendations: List[str]
    timestamp: datetime


class AudienceSegmentationNetwork(nn.Module):
    """Neural network for audience segmentation."""
    
    def __init__(self, feature_dim: int = 512, num_segments: int = 7):
        super().__init__()
        self.feature_dim = feature_dim
        self.num_segments = num_segments
        
        # Demographic encoder
        self.demographic_encoder = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64)
        )
        
        # Behavior pattern encoder
        self.behavior_encoder = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64)
        )
        
        # Segment classifier
        self.segment_classifier = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, num_segments),
            nn.Softmax(dim=-1)
        )
        
        # Engagement predictor
        self.engagement_predictor = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Content preference predictor
        self.content_preference_predictor = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, len(ContentCategory)),
            nn.Softmax(dim=-1)
        )
        
    def forward(self, demographic_features: torch.Tensor, 
                behavior_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass through audience segmentation network."""
        
        # Encode features
        demo_encoded = self.demographic_encoder(demographic_features)
        behavior_encoded = self.behavior_encoder(behavior_features)
        
        # Combine encodings
        combined = torch.cat([demo_encoded, behavior_encoded], dim=-1)
        
        # Predictions
        segment_probs = self.segment_classifier(combined)
        engagement_pred = self.engagement_predictor(combined)
        content_prefs = self.content_preference_predictor(combined)
        
        return {
            'segment_probabilities': segment_probs,
            'engagement_prediction': engagement_pred,
            'content_preferences': content_prefs,
            'combined_features': combined
        }


class BehaviorPredictionNetwork(nn.Module):
    """Network for predicting audience behavior patterns."""
    
    def __init__(self, feature_dim: int = 512):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Attention mechanism for behavior patterns
        self.attention = nn.MultiheadAttention(embed_dim=feature_dim, num_heads=8)
        
        # Behavior pattern predictors
        self.viewing_duration_predictor = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.ReLU()
        )
        
        self.interaction_rate_predictor = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        self.sharing_probability_predictor = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        self.retention_predictor = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
    def forward(self, audience_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Predict audience behavior patterns."""
        
        # Apply attention mechanism
        attended_features, attention_weights = self.attention(
            audience_features, audience_features, audience_features
        )
        
        # Flatten for prediction
        flattened = attended_features.mean(dim=1)
        
        # Behavior predictions
        viewing_duration = self.viewing_duration_predictor(flattened)
        interaction_rate = self.interaction_rate_predictor(flattened)
        sharing_probability = self.sharing_probability_predictor(flattened)
        retention_rate = self.retention_predictor(flattened)
        
        return {
            'viewing_duration': viewing_duration,
            'interaction_rate': interaction_rate,
            'sharing_probability': sharing_probability,
            'retention_rate': retention_rate,
            'attention_weights': attention_weights
        }


class AudienceBehaviorAnalyzer(BaseModel):
    """Main audience behavior analysis system."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Configuration
        self.feature_dim = config.custom_params.get('feature_dim', 512)
        self.num_segments = len(AudienceSegment)
        
        # Build networks
        self.segmentation_network = AudienceSegmentationNetwork(self.feature_dim, self.num_segments)
        self.behavior_prediction_network = BehaviorPredictionNetwork(self.feature_dim)
        
        # Audience profiles
        self.audience_profiles: Dict[Tuple[AudienceSegment, Platform], AudienceBehaviorProfile] = {}
        
        # Behavior data storage
        self.behavior_data: Dict[Platform, List[Dict[str, Any]]] = defaultdict(list)
        
        # Insights storage
        self.behavior_insights: Dict[Platform, List[BehaviorInsight]] = defaultdict(list)
        
        # Initialize default profiles
        self._initialize_audience_profiles()
        
        # Initialize
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="AudienceBehaviorAnalyzer",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Audience behavior analysis and segmentation",
            input_shape=(512,),
            output_dim=128,
            feature_dim=512,
            hidden_dims=[256, 128, 64],
            dropout_rate=0.2,
            custom_params={
                'feature_dim': 512,
                'learning_rate': 1e-4,
                'min_sample_size': 100,
                'confidence_threshold': 0.75
            }
        )
    
    def _initialize_audience_profiles(self) -> None:
        """Initialize default audience behavior profiles."""
        
        # TikTok audience profiles
        self._create_tiktok_profiles()
        
        # YouTube audience profiles
        self._create_youtube_profiles()
        
        # Instagram audience profiles
        self._create_instagram_profiles()
        
        # Twitter audience profiles
        self._create_twitter_profiles()
        
        # Default profiles for other platforms
        for platform in Platform:
            for segment in AudienceSegment:
                key = (segment, platform)
                if key not in self.audience_profiles:
                    self.audience_profiles[key] = self._create_default_profile(segment, platform)
    
    def _create_tiktok_profiles(self) -> None:
        """Create TikTok-specific audience profiles."""
        
        # Gen Z on TikTok
        self.audience_profiles[(AudienceSegment.GEN_Z, Platform.TIKTOK)] = AudienceBehaviorProfile(
            segment=AudienceSegment.GEN_Z,
            platform=Platform.TIKTOK,
            engagement_patterns={
                'like_rate': 0.15,
                'comment_rate': 0.08,
                'share_rate': 0.12,
                'save_rate': 0.06,
                'follow_rate': 0.03
            },
            content_preferences={
                ContentCategory.ENTERTAINMENT: 0.35,
                ContentCategory.MUSIC: 0.25,
                ContentCategory.LIFESTYLE: 0.20,
                ContentCategory.EDUCATIONAL: 0.10,
                ContentCategory.NEWS: 0.05,
                ContentCategory.SPORTS: 0.05
            },
            viewing_habits={
                'average_session_duration': 45,  # minutes
                'videos_per_session': 30,
                'peak_usage_hours': [15, 16, 17, 18, 19, 20, 21, 22],
                'weekly_patterns': {
                    'weekday_usage': 0.6,
                    'weekend_boost': 0.4
                },
                'binge_watching_tendency': 0.8
            },
            interaction_patterns={
                'immediate_like_rate': 0.25,
                'watch_to_end_rate': 0.65,
                'replay_rate': 0.30,
                'profile_visit_rate': 0.08,
                'quick_scroll_rate': 0.20
            },
            timing_preferences={
                'optimal_posting_hours': [16, 17, 18, 19, 20, 21],
                'weekend_preference': 0.6,
                'seasonal_variations': {
                    'summer': 1.2,
                    'winter': 0.9,
                    'spring': 1.0,
                    'fall': 1.1
                }
            },
            attention_span={
                'average_attention_seconds': 8,
                'hook_window_seconds': 3,
                'retention_curve_slope': -0.1,
                'drop_off_points': [5, 10, 15]
            },
            sharing_behavior={
                'share_to_friends_rate': 0.6,
                'share_to_stories_rate': 0.3,
                'external_share_rate': 0.1,
                'duet_rate': 0.05,
                'remix_rate': 0.03
            },
            discovery_methods={
                'for_you_page': 0.70,
                'following_feed': 0.15,
                'hashtag_browsing': 0.10,
                'sound_discovery': 0.05
            },
            device_preferences={
                'mobile_phone': 0.95,
                'tablet': 0.04,
                'desktop': 0.01
            },
            language_preferences=['en', 'es', 'fr', 'de', 'pt'],
            geographic_patterns={
                'urban_preference': 0.75,
                'time_zone_sensitivity': 0.8,
                'cultural_content_preference': 0.6
            },
            seasonal_variations={
                'summer_boost': 0.15,
                'school_year_pattern': 0.8,
                'holiday_engagement': 0.25
            },
            confidence_score=0.85,
            sample_size=100000,
            last_updated=datetime.now()
        )
        
        # Millennials on TikTok
        self.audience_profiles[(AudienceSegment.MILLENNIALS, Platform.TIKTOK)] = AudienceBehaviorProfile(
            segment=AudienceSegment.MILLENNIALS,
            platform=Platform.TIKTOK,
            engagement_patterns={
                'like_rate': 0.10,
                'comment_rate': 0.05,
                'share_rate': 0.08,
                'save_rate': 0.12,
                'follow_rate': 0.02
            },
            content_preferences={
                ContentCategory.LIFESTYLE: 0.25,
                ContentCategory.EDUCATIONAL: 0.20,
                ContentCategory.ENTERTAINMENT: 0.20,
                ContentCategory.NEWS: 0.15,
                ContentCategory.FOOD: 0.10,
                ContentCategory.BUSINESS: 0.10
            },
            viewing_habits={
                'average_session_duration': 25,
                'videos_per_session': 15,
                'peak_usage_hours': [19, 20, 21, 22, 23],
                'weekly_patterns': {
                    'weekday_usage': 0.4,
                    'weekend_boost': 0.6
                },
                'binge_watching_tendency': 0.5
            },
            interaction_patterns={
                'immediate_like_rate': 0.15,
                'watch_to_end_rate': 0.70,
                'replay_rate': 0.20,
                'profile_visit_rate': 0.12,
                'quick_scroll_rate': 0.15
            },
            timing_preferences={
                'optimal_posting_hours': [19, 20, 21, 22],
                'weekend_preference': 0.7,
                'seasonal_variations': {
                    'summer': 1.1,
                    'winter': 0.95,
                    'spring': 1.0,
                    'fall': 1.05
                }
            },
            attention_span={
                'average_attention_seconds': 12,
                'hook_window_seconds': 5,
                'retention_curve_slope': -0.08,
                'drop_off_points': [8, 15, 25]
            },
            sharing_behavior={
                'share_to_friends_rate': 0.4,
                'share_to_stories_rate': 0.3,
                'external_share_rate': 0.2,
                'duet_rate': 0.02,
                'remix_rate': 0.01
            },
            discovery_methods={
                'for_you_page': 0.60,
                'following_feed': 0.25,
                'hashtag_browsing': 0.10,
                'sound_discovery': 0.05
            },
            device_preferences={
                'mobile_phone': 0.85,
                'tablet': 0.10,
                'desktop': 0.05
            },
            language_preferences=['en', 'es', 'fr', 'de'],
            geographic_patterns={
                'urban_preference': 0.65,
                'time_zone_sensitivity': 0.7,
                'cultural_content_preference': 0.5
            },
            seasonal_variations={
                'summer_boost': 0.10,
                'school_year_pattern': 0.3,
                'holiday_engagement': 0.20
            },
            confidence_score=0.80,
            sample_size=75000,
            last_updated=datetime.now()
        )
    
    def _create_youtube_profiles(self) -> None:
        """Create YouTube-specific audience profiles."""
        
        # Millennials on YouTube
        self.audience_profiles[(AudienceSegment.MILLENNIALS, Platform.YOUTUBE)] = AudienceBehaviorProfile(
            segment=AudienceSegment.MILLENNIALS,
            platform=Platform.YOUTUBE,
            engagement_patterns={
                'like_rate': 0.05,
                'comment_rate': 0.03,
                'share_rate': 0.04,
                'save_rate': 0.08,
                'subscribe_rate': 0.02
            },
            content_preferences={
                ContentCategory.EDUCATIONAL: 0.30,
                ContentCategory.ENTERTAINMENT: 0.25,
                ContentCategory.LIFESTYLE: 0.15,
                ContentCategory.NEWS: 0.10,
                ContentCategory.TECHNOLOGY: 0.10,
                ContentCategory.BUSINESS: 0.10
            },
            viewing_habits={
                'average_session_duration': 60,
                'videos_per_session': 8,
                'peak_usage_hours': [18, 19, 20, 21, 22],
                'weekly_patterns': {
                    'weekday_usage': 0.6,
                    'weekend_boost': 0.4
                },
                'binge_watching_tendency': 0.7
            },
            interaction_patterns={
                'immediate_like_rate': 0.08,
                'watch_to_end_rate': 0.45,
                'replay_rate': 0.15,
                'profile_visit_rate': 0.10,
                'quick_scroll_rate': 0.25
            },
            timing_preferences={
                'optimal_posting_hours': [18, 19, 20, 21],
                'weekend_preference': 0.5,
                'seasonal_variations': {
                    'summer': 0.95,
                    'winter': 1.1,
                    'spring': 1.0,
                    'fall': 1.05
                }
            },
            attention_span={
                'average_attention_seconds': 180,
                'hook_window_seconds': 15,
                'retention_curve_slope': -0.02,
                'drop_off_points': [30, 120, 300]
            },
            sharing_behavior={
                'share_to_friends_rate': 0.3,
                'share_to_social_rate': 0.4,
                'external_share_rate': 0.2,
                'playlist_add_rate': 0.15
            },
            discovery_methods={
                'recommendations': 0.50,
                'subscriptions': 0.30,
                'search': 0.15,
                'trending': 0.05
            },
            device_preferences={
                'mobile_phone': 0.60,
                'desktop': 0.25,
                'tablet': 0.10,
                'tv': 0.05
            },
            language_preferences=['en', 'es', 'fr', 'de', 'it'],
            geographic_patterns={
                'urban_preference': 0.60,
                'time_zone_sensitivity': 0.6,
                'cultural_content_preference': 0.4
            },
            seasonal_variations={
                'summer_boost': 0.05,
                'school_year_pattern': 0.2,
                'holiday_engagement': 0.15
            },
            confidence_score=0.82,
            sample_size=120000,
            last_updated=datetime.now()
        )
    
    def _create_instagram_profiles(self) -> None:
        """Create Instagram-specific audience profiles."""
        
        # Gen Z on Instagram
        self.audience_profiles[(AudienceSegment.GEN_Z, Platform.INSTAGRAM)] = AudienceBehaviorProfile(
            segment=AudienceSegment.GEN_Z,
            platform=Platform.INSTAGRAM,
            engagement_patterns={
                'like_rate': 0.12,
                'comment_rate': 0.06,
                'share_rate': 0.08,
                'save_rate': 0.15,
                'follow_rate': 0.04
            },
            content_preferences={
                ContentCategory.LIFESTYLE: 0.30,
                ContentCategory.FASHION: 0.25,
                ContentCategory.ENTERTAINMENT: 0.20,
                ContentCategory.EDUCATIONAL: 0.10,
                ContentCategory.FOOD: 0.10,
                ContentCategory.TRAVEL: 0.05
            },
            viewing_habits={
                'average_session_duration': 35,
                'posts_per_session': 25,
                'peak_usage_hours': [17, 18, 19, 20, 21, 22],
                'weekly_patterns': {
                    'weekday_usage': 0.55,
                    'weekend_boost': 0.45
                },
                'story_viewing_rate': 0.8
            },
            interaction_patterns={
                'immediate_like_rate': 0.20,
                'story_completion_rate': 0.60,
                'dm_response_rate': 0.40,
                'profile_visit_rate': 0.15,
                'explore_usage_rate': 0.70
            },
            timing_preferences={
                'optimal_posting_hours': [17, 18, 19, 20, 21],
                'weekend_preference': 0.6,
                'seasonal_variations': {
                    'summer': 1.3,
                    'winter': 0.85,
                    'spring': 1.1,
                    'fall': 1.0
                }
            },
            attention_span={
                'average_attention_seconds': 15,
                'hook_window_seconds': 3,
                'retention_curve_slope': -0.05,
                'drop_off_points': [5, 10, 20]
            },
            sharing_behavior={
                'share_to_story_rate': 0.5,
                'share_to_dm_rate': 0.3,
                'external_share_rate': 0.2,
                'repost_rate': 0.1
            },
            discovery_methods={
                'explore_page': 0.45,
                'following_feed': 0.25,
                'hashtag_browsing': 0.15,
                'stories': 0.15
            },
            device_preferences={
                'mobile_phone': 0.98,
                'tablet': 0.02,
                'desktop': 0.00
            },
            language_preferences=['en', 'es', 'fr', 'de', 'pt', 'it'],
            geographic_patterns={
                'urban_preference': 0.80,
                'time_zone_sensitivity': 0.75,
                'cultural_content_preference': 0.65
            },
            seasonal_variations={
                'summer_boost': 0.25,
                'school_year_pattern': 0.7,
                'holiday_engagement': 0.30
            },
            confidence_score=0.88,
            sample_size=90000,
            last_updated=datetime.now()
        )
    
    def _create_twitter_profiles(self) -> None:
        """Create Twitter-specific audience profiles."""
        
        # Millennials on Twitter
        self.audience_profiles[(AudienceSegment.MILLENNIALS, Platform.TWITTER)] = AudienceBehaviorProfile(
            segment=AudienceSegment.MILLENNIALS,
            platform=Platform.TWITTER,
            engagement_patterns={
                'like_rate': 0.08,
                'retweet_rate': 0.05,
                'reply_rate': 0.03,
                'quote_tweet_rate': 0.02,
                'follow_rate': 0.01
            },
            content_preferences={
                ContentCategory.NEWS: 0.35,
                ContentCategory.ENTERTAINMENT: 0.20,
                ContentCategory.TECHNOLOGY: 0.15,
                ContentCategory.BUSINESS: 0.15,
                ContentCategory.SPORTS: 0.10,
                ContentCategory.LIFESTYLE: 0.05
            },
            viewing_habits={
                'average_session_duration': 20,
                'tweets_per_session': 50,
                'peak_usage_hours': [7, 8, 9, 12, 13, 18, 19, 20, 21],
                'weekly_patterns': {
                    'weekday_usage': 0.75,
                    'weekend_boost': 0.25
                },
                'real_time_engagement': 0.9
            },
            interaction_patterns={
                'immediate_like_rate': 0.12,
                'thread_completion_rate': 0.40,
                'link_click_rate': 0.25,
                'profile_visit_rate': 0.08,
                'trending_engagement': 0.60
            },
            timing_preferences={
                'optimal_posting_hours': [7, 8, 9, 12, 13, 18, 19, 20],
                'weekend_preference': 0.3,
                'seasonal_variations': {
                    'summer': 0.9,
                    'winter': 1.05,
                    'spring': 1.0,
                    'fall': 1.1
                }
            },
            attention_span={
                'average_attention_seconds': 5,
                'hook_window_seconds': 2,
                'retention_curve_slope': -0.2,
                'drop_off_points': [3, 7, 15]
            },
            sharing_behavior={
                'retweet_rate': 0.4,
                'quote_tweet_rate': 0.3,
                'external_share_rate': 0.2,
                'dm_share_rate': 0.1
            },
            discovery_methods={
                'timeline': 0.50,
                'trending': 0.25,
                'search': 0.15,
                'notifications': 0.10
            },
            device_preferences={
                'mobile_phone': 0.70,
                'desktop': 0.25,
                'tablet': 0.05
            },
            language_preferences=['en', 'es', 'fr', 'de', 'ja', 'pt'],
            geographic_patterns={
                'urban_preference': 0.70,
                'time_zone_sensitivity': 0.9,
                'cultural_content_preference': 0.5
            },
            seasonal_variations={
                'summer_boost': 0.0,
                'school_year_pattern': 0.1,
                'holiday_engagement': 0.05
            },
            confidence_score=0.78,
            sample_size=65000,
            last_updated=datetime.now()
        )
    
    def _create_default_profile(self, segment: AudienceSegment, platform: Platform) -> AudienceBehaviorProfile:
        """Create a default audience behavior profile."""
        return AudienceBehaviorProfile(
            segment=segment,
            platform=platform,
            engagement_patterns={
                'like_rate': 0.08,
                'comment_rate': 0.04,
                'share_rate': 0.06,
                'save_rate': 0.10,
                'follow_rate': 0.02
            },
            content_preferences={
                ContentCategory.ENTERTAINMENT: 0.25,
                ContentCategory.EDUCATIONAL: 0.20,
                ContentCategory.LIFESTYLE: 0.15,
                ContentCategory.NEWS: 0.15,
                ContentCategory.TECHNOLOGY: 0.10,
                ContentCategory.SPORTS: 0.10,
                ContentCategory.MUSIC: 0.05
            },
            viewing_habits={
                'average_session_duration': 30,
                'content_per_session': 20,
                'peak_usage_hours': [18, 19, 20, 21],
                'weekly_patterns': {
                    'weekday_usage': 0.6,
                    'weekend_boost': 0.4
                },
                'binge_watching_tendency': 0.6
            },
            interaction_patterns={
                'immediate_like_rate': 0.15,
                'completion_rate': 0.50,
                'replay_rate': 0.20,
                'profile_visit_rate': 0.10,
                'quick_scroll_rate': 0.20
            },
            timing_preferences={
                'optimal_posting_hours': [18, 19, 20, 21],
                'weekend_preference': 0.5,
                'seasonal_variations': {
                    'summer': 1.0,
                    'winter': 1.0,
                    'spring': 1.0,
                    'fall': 1.0
                }
            },
            attention_span={
                'average_attention_seconds': 30,
                'hook_window_seconds': 5,
                'retention_curve_slope': -0.1,
                'drop_off_points': [10, 20, 40]
            },
            sharing_behavior={
                'share_to_friends_rate': 0.4,
                'share_to_social_rate': 0.3,
                'external_share_rate': 0.2,
                'private_share_rate': 0.1
            },
            discovery_methods={
                'main_feed': 0.50,
                'recommendations': 0.30,
                'search': 0.15,
                'trending': 0.05
            },
            device_preferences={
                'mobile_phone': 0.80,
                'desktop': 0.15,
                'tablet': 0.05
            },
            language_preferences=['en'],
            geographic_patterns={
                'urban_preference': 0.60,
                'time_zone_sensitivity': 0.7,
                'cultural_content_preference': 0.5
            },
            seasonal_variations={
                'summer_boost': 0.1,
                'school_year_pattern': 0.3,
                'holiday_engagement': 0.15
            },
            confidence_score=0.60,
            sample_size=1000,
            last_updated=datetime.now()
        )
    
    def analyze_audience_behavior(self, audience_data: Dict[str, Any], 
                                platform: Platform) -> Dict[str, Any]:
        """Analyze audience behavior patterns from data."""
        
        # Extract demographic and behavior features
        demographic_features = self._extract_demographic_features(audience_data)
        behavior_features = self._extract_behavior_features(audience_data)
        
        # Convert to tensors
        demo_tensor = torch.tensor(demographic_features, dtype=torch.float32, device=self.device).unsqueeze(0)
        behavior_tensor = torch.tensor(behavior_features, dtype=torch.float32, device=self.device).unsqueeze(0)
        
        # Analyze with segmentation network
        self.eval()
        with torch.no_grad():
            segmentation_results = self.segmentation_network(demo_tensor, behavior_tensor)
            
            # Predict behavior patterns
            combined_features = segmentation_results['combined_features'].unsqueeze(0)
            behavior_predictions = self.behavior_prediction_network(combined_features)
        
        # Determine audience segment
        segment_probs = segmentation_results['segment_probabilities'].squeeze()
        predicted_segment = AudienceSegment(list(AudienceSegment)[torch.argmax(segment_probs).item()])
        
        # Get audience profile
        profile_key = (predicted_segment, platform)
        audience_profile = self.audience_profiles.get(profile_key)
        
        if not audience_profile:
            audience_profile = self._create_default_profile(predicted_segment, platform)
        
        # Calculate behavior compatibility
        behavior_compatibility = self._calculate_behavior_compatibility(
            audience_data, audience_profile, behavior_predictions
        )
        
        # Generate insights
        insights = self._generate_behavior_insights(
            audience_data, audience_profile, behavior_predictions, behavior_compatibility
        )
        
        # Generate recommendations
        recommendations = self._generate_audience_recommendations(
            audience_profile, behavior_compatibility, insights
        )
        
        return {
            'platform': platform.value,
            'predicted_segment': predicted_segment.value,
            'segment_confidence': torch.max(segment_probs).item(),
            'audience_profile': {
                'engagement_patterns': audience_profile.engagement_patterns,
                'content_preferences': {k.value: v for k, v in audience_profile.content_preferences.items()},
                'viewing_habits': audience_profile.viewing_habits,
                'timing_preferences': audience_profile.timing_preferences,
                'attention_span': audience_profile.attention_span
            },
            'behavior_predictions': {
                'viewing_duration': behavior_predictions['viewing_duration'].item(),
                'interaction_rate': behavior_predictions['interaction_rate'].item(),
                'sharing_probability': behavior_predictions['sharing_probability'].item(),
                'retention_rate': behavior_predictions['retention_rate'].item()
            },
            'behavior_compatibility': behavior_compatibility,
            'insights': insights,
            'recommendations': recommendations,
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    def _extract_demographic_features(self, audience_data: Dict[str, Any]) -> List[float]:
        """Extract demographic features from audience data."""
        features = []
        
        # Age distribution
        age_distribution = audience_data.get('age_distribution', {})
        features.extend([
            age_distribution.get('13-17', 0.0),
            age_distribution.get('18-24', 0.0),
            age_distribution.get('25-34', 0.0),
            age_distribution.get('35-44', 0.0),
            age_distribution.get('45-54', 0.0),
            age_distribution.get('55-64', 0.0),
            age_distribution.get('65+', 0.0)
        ])
        
        # Gender distribution
        gender_distribution = audience_data.get('gender_distribution', {})
        features.extend([
            gender_distribution.get('male', 0.5),
            gender_distribution.get('female', 0.5),
            gender_distribution.get('other', 0.0)
        ])
        
        # Geographic distribution
        geo_distribution = audience_data.get('geographic_distribution', {})
        features.extend([
            geo_distribution.get('urban', 0.6),
            geo_distribution.get('suburban', 0.3),
            geo_distribution.get('rural', 0.1)
        ])
        
        # Income distribution
        income_distribution = audience_data.get('income_distribution', {})
        features.extend([
            income_distribution.get('low', 0.3),
            income_distribution.get('medium', 0.5),
            income_distribution.get('high', 0.2)
        ])
        
        # Education level
        education_distribution = audience_data.get('education_distribution', {})
        features.extend([
            education_distribution.get('high_school', 0.3),
            education_distribution.get('college', 0.5),
            education_distribution.get('graduate', 0.2)
        ])
        
        # Device usage
        device_usage = audience_data.get('device_usage', {})
        features.extend([
            device_usage.get('mobile', 0.8),
            device_usage.get('desktop', 0.15),
            device_usage.get('tablet', 0.05)
        ])
        
        # Language preferences
        language_data = audience_data.get('language_preferences', {})
        features.extend([
            language_data.get('english', 0.8),
            language_data.get('spanish', 0.1),
            language_data.get('other', 0.1)
        ])
        
        # Pad to target dimension
        while len(features) < self.feature_dim:
            features.append(0.0)
        
        return features[:self.feature_dim]
    
    def _extract_behavior_features(self, audience_data: Dict[str, Any]) -> List[float]:
        """Extract behavior features from audience data."""
        features = []
        
        # Engagement metrics
        engagement_metrics = audience_data.get('engagement_metrics', {})
        features.extend([
            engagement_metrics.get('like_rate', 0.0),
            engagement_metrics.get('comment_rate', 0.0),
            engagement_metrics.get('share_rate', 0.0),
            engagement_metrics.get('save_rate', 0.0),
            engagement_metrics.get('follow_rate', 0.0)
        ])
        
        # Viewing patterns
        viewing_patterns = audience_data.get('viewing_patterns', {})
        features.extend([
            viewing_patterns.get('average_session_duration', 0.0) / 60.0,  # Normalized
            viewing_patterns.get('content_per_session', 0.0) / 50.0,  # Normalized
            viewing_patterns.get('completion_rate', 0.0),
            viewing_patterns.get('replay_rate', 0.0),
            viewing_patterns.get('skip_rate', 0.0)
        ])
        
        # Timing patterns
        timing_patterns = audience_data.get('timing_patterns', {})
        peak_hours = timing_patterns.get('peak_hours', [])
        for hour in range(24):
            features.append(1.0 if hour in peak_hours else 0.0)
        
        # Weekly patterns
        weekly_patterns = timing_patterns.get('weekly_patterns', {})
        features.extend([
            weekly_patterns.get('weekday_usage', 0.6),
            weekly_patterns.get('weekend_usage', 0.4)
        ])
        
        # Content preferences
        content_preferences = audience_data.get('content_preferences', {})
        for category in ContentCategory:
            features.append(content_preferences.get(category.value, 0.0))
        
        # Interaction patterns
        interaction_patterns = audience_data.get('interaction_patterns', {})
        features.extend([
            interaction_patterns.get('immediate_reaction_rate', 0.0),
            interaction_patterns.get('delayed_reaction_rate', 0.0),
            interaction_patterns.get('profile_visit_rate', 0.0),
            interaction_patterns.get('follow_through_rate', 0.0)
        ])
        
        # Discovery methods
        discovery_methods = audience_data.get('discovery_methods', {})
        features.extend([
            discovery_methods.get('main_feed', 0.5),
            discovery_methods.get('recommendations', 0.3),
            discovery_methods.get('search', 0.15),
            discovery_methods.get('trending', 0.05)
        ])
        
        # Sharing behavior
        sharing_behavior = audience_data.get('sharing_behavior', {})
        features.extend([
            sharing_behavior.get('public_share_rate', 0.0),
            sharing_behavior.get('private_share_rate', 0.0),
            sharing_behavior.get('external_share_rate', 0.0)
        ])
        
        # Pad to target dimension
        while len(features) < self.feature_dim:
            features.append(0.0)
        
        return features[:self.feature_dim]
    
    def _calculate_behavior_compatibility(self, audience_data: Dict[str, Any],
                                        audience_profile: AudienceBehaviorProfile,
                                        behavior_predictions: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Calculate compatibility between content and audience behavior."""
        
        compatibility_scores = {}
        
        # Engagement compatibility
        expected_engagement = audience_profile.engagement_patterns
        actual_engagement = audience_data.get('engagement_metrics', {})
        
        engagement_scores = []
        for metric in ['like_rate', 'comment_rate', 'share_rate']:
            expected = expected_engagement.get(metric, 0.0)
            actual = actual_engagement.get(metric, 0.0)
            score = 1.0 - abs(expected - actual)
            engagement_scores.append(max(0.0, score))
        
        compatibility_scores['engagement'] = np.mean(engagement_scores)
        
        # Content preference compatibility
        expected_prefs = audience_profile.content_preferences
        actual_prefs = audience_data.get('content_preferences', {})
        
        pref_scores = []
        for category in ContentCategory:
            expected = expected_prefs.get(category, 0.0)
            actual = actual_prefs.get(category.value, 0.0)
            score = 1.0 - abs(expected - actual)
            pref_scores.append(max(0.0, score))
        
        compatibility_scores['content_preferences'] = np.mean(pref_scores)
        
        # Timing compatibility
        expected_timing = audience_profile.timing_preferences
        actual_timing = audience_data.get('timing_patterns', {})
        
        timing_score = 1.0  # Default high compatibility
        if 'peak_hours' in actual_timing and 'optimal_posting_hours' in expected_timing:
            expected_hours = set(expected_timing['optimal_posting_hours'])
            actual_hours = set(actual_timing['peak_hours'])
            overlap = len(expected_hours.intersection(actual_hours))
            timing_score = overlap / max(len(expected_hours), 1)
        
        compatibility_scores['timing'] = timing_score
        
        # Attention span compatibility
        expected_attention = audience_profile.attention_span
        actual_attention = audience_data.get('attention_metrics', {})
        
        attention_score = 1.0
        if 'average_attention_seconds' in actual_attention:
            expected_span = expected_attention['average_attention_seconds']
            actual_span = actual_attention['average_attention_seconds']
            attention_score = 1.0 - abs(expected_span - actual_span) / max(expected_span, actual_span)
        
        compatibility_scores['attention_span'] = max(0.0, attention_score)
        
        # Overall compatibility
        compatibility_scores['overall'] = np.mean(list(compatibility_scores.values()))
        
        return compatibility_scores
    
    def _generate_behavior_insights(self, audience_data: Dict[str, Any],
                                  audience_profile: AudienceBehaviorProfile,
                                  behavior_predictions: Dict[str, torch.Tensor],
                                  behavior_compatibility: Dict[str, float]) -> List[BehaviorInsight]:
        """Generate insights about audience behavior."""
        
        insights = []
        
        # Engagement insight
        engagement_score = behavior_compatibility['engagement']
        if engagement_score < 0.7:
            insights.append(BehaviorInsight(
                segment=audience_profile.segment,
                platform=audience_profile.platform,
                insight_type='engagement',
                description=f"Engagement patterns don't match {audience_profile.segment.value} expectations",
                confidence=0.8,
                impact_score=0.7,
                trend_direction='concerning',
                supporting_data={'engagement_score': engagement_score},
                recommendations=[
                    "Adjust content style to match segment preferences",
                    "Optimize posting times for better engagement",
                    "Include more interactive elements"
                ],
                timestamp=datetime.now()
            ))
        
        # Content preference insight
        content_score = behavior_compatibility['content_preferences']
        if content_score > 0.8:
            insights.append(BehaviorInsight(
                segment=audience_profile.segment,
                platform=audience_profile.platform,
                insight_type='content_preferences',
                description=f"Content aligns well with {audience_profile.segment.value} preferences",
                confidence=0.9,
                impact_score=0.8,
                trend_direction='positive',
                supporting_data={'content_score': content_score},
                recommendations=[
                    "Continue current content strategy",
                    "Double down on successful content types",
                    "Explore similar content categories"
                ],
                timestamp=datetime.now()
            ))
        
        # Timing insight
        timing_score = behavior_compatibility['timing']
        if timing_score < 0.6:
            insights.append(BehaviorInsight(
                segment=audience_profile.segment,
                platform=audience_profile.platform,
                insight_type='timing',
                description=f"Posting times not optimal for {audience_profile.segment.value}",
                confidence=0.85,
                impact_score=0.6,
                trend_direction='suboptimal',
                supporting_data={'timing_score': timing_score},
                recommendations=[
                    f"Post during {audience_profile.timing_preferences['optimal_posting_hours']}",
                    "Experiment with different posting schedules",
                    "Consider time zone differences"
                ],
                timestamp=datetime.now()
            ))
        
        # Attention span insight
        attention_score = behavior_compatibility['attention_span']
        if attention_score < 0.5:
            insights.append(BehaviorInsight(
                segment=audience_profile.segment,
                platform=audience_profile.platform,
                insight_type='attention_span',
                description=f"Content length doesn't match {audience_profile.segment.value} attention span",
                confidence=0.75,
                impact_score=0.8,
                trend_direction='misaligned',
                supporting_data={'attention_score': attention_score},
                recommendations=[
                    f"Optimize content for {audience_profile.attention_span['average_attention_seconds']} second attention span",
                    "Improve hook within first few seconds",
                    "Consider shorter content formats"
                ],
                timestamp=datetime.now()
            ))
        
        return insights
    
    def _generate_audience_recommendations(self, audience_profile: AudienceBehaviorProfile,
                                         behavior_compatibility: Dict[str, float],
                                         insights: List[BehaviorInsight]) -> List[Dict[str, Any]]:
        """Generate recommendations for audience optimization."""
        
        recommendations = []
        
        # Engagement optimization
        if behavior_compatibility['engagement'] < 0.7:
            recommendations.append({
                'category': 'engagement',
                'priority': 'high',
                'title': f'Optimize engagement for {audience_profile.segment.value}',
                'description': f'Tailor content to match {audience_profile.segment.value} engagement patterns',
                'specific_actions': [
                    f"Target {audience_profile.engagement_patterns['like_rate']:.1%} like rate",
                    f"Encourage {audience_profile.engagement_patterns['comment_rate']:.1%} comment rate",
                    f"Optimize for {audience_profile.engagement_patterns['share_rate']:.1%} share rate"
                ],
                'expected_impact': 'medium'
            })
        
        # Content optimization
        top_content_categories = sorted(
            audience_profile.content_preferences.items(),
            key=lambda x: x[1],
            reverse=True
        )[:3]
        
        recommendations.append({
            'category': 'content',
            'priority': 'medium',
            'title': f'Focus on preferred content types for {audience_profile.segment.value}',
            'description': f'Prioritize content categories that resonate with {audience_profile.segment.value}',
            'specific_actions': [
                f"Increase {cat.value} content ({pref:.1%} preference)" 
                for cat, pref in top_content_categories
            ],
            'expected_impact': 'high'
        })
        
        # Timing optimization
        optimal_hours = audience_profile.timing_preferences['optimal_posting_hours']
        recommendations.append({
            'category': 'timing',
            'priority': 'medium',
            'title': f'Optimize posting schedule for {audience_profile.segment.value}',
            'description': f'Post during peak engagement hours for {audience_profile.segment.value}',
            'specific_actions': [
                f"Post between {min(optimal_hours)}:00 and {max(optimal_hours)}:00",
                f"{'Focus on weekends' if audience_profile.timing_preferences['weekend_preference'] > 0.6 else 'Focus on weekdays'}",
                "Consider seasonal engagement patterns"
            ],
            'expected_impact': 'medium'
        })
        
        # Attention span optimization
        attention_span = audience_profile.attention_span
        recommendations.append({
            'category': 'attention',
            'priority': 'high',
            'title': f'Optimize content length for {audience_profile.segment.value}',
            'description': f'Match content duration to {audience_profile.segment.value} attention patterns',
            'specific_actions': [
                f"Create hook within {attention_span['hook_window_seconds']} seconds",
                f"Target {attention_span['average_attention_seconds']} second average viewing time",
                f"Place key information before {attention_span['drop_off_points'][0]} seconds"
            ],
            'expected_impact': 'high'
        })
        
        # Platform-specific recommendations
        if audience_profile.platform == Platform.TIKTOK:
            recommendations.append({
                'category': 'platform_specific',
                'priority': 'medium',
                'title': f'TikTok-specific optimization for {audience_profile.segment.value}',
                'description': 'Leverage TikTok features preferred by this segment',
                'specific_actions': [
                    "Use trending sounds and effects",
                    "Create vertical 9:16 content",
                    "Participate in relevant challenges",
                    "Optimize for mobile viewing"
                ],
                'expected_impact': 'medium'
            })
        
        return recommendations
    
    def compare_audience_segments(self, platform: Platform) -> Dict[str, Any]:
        """Compare audience segments across a platform."""
        
        segment_comparisons = {}
        
        for segment in AudienceSegment:
            profile_key = (segment, platform)
            if profile_key in self.audience_profiles:
                profile = self.audience_profiles[profile_key]
                
                # Calculate segment metrics
                avg_engagement = np.mean(list(profile.engagement_patterns.values()))
                attention_span = profile.attention_span['average_attention_seconds']
                top_content = max(profile.content_preferences.items(), key=lambda x: x[1])
                
                segment_comparisons[segment.value] = {
                    'average_engagement': avg_engagement,
                    'attention_span_seconds': attention_span,
                    'top_content_category': top_content[0].value,
                    'top_content_preference': top_content[1],
                    'peak_usage_hours': profile.timing_preferences['optimal_posting_hours'],
                    'confidence_score': profile.confidence_score,
                    'sample_size': profile.sample_size
                }
        
        # Rank segments by engagement
        ranked_segments = sorted(
            segment_comparisons.items(),
            key=lambda x: x[1]['average_engagement'],
            reverse=True
        )
        
        return {
            'platform': platform.value,
            'segment_comparisons': segment_comparisons,
            'highest_engagement_segment': ranked_segments[0][0] if ranked_segments else None,
            'segment_rankings': [s[0] for s in ranked_segments]
        }
    
    def get_audience_insights(self, platform: Platform, segment: Optional[AudienceSegment] = None) -> Dict[str, Any]:
        """Get comprehensive audience insights."""
        
        if segment:
            # Get insights for specific segment
            profile_key = (segment, platform)
            if profile_key in self.audience_profiles:
                profile = self.audience_profiles[profile_key]
                
                return {
                    'platform': platform.value,
                    'segment': segment.value,
                    'profile': profile,
                    'recent_insights': [
                        insight for insight in self.behavior_insights[platform]
                        if insight.segment == segment
                    ][-10:]  # Last 10 insights
                }
        else:
            # Get insights for all segments on platform
            platform_insights = {}
            
            for segment in AudienceSegment:
                profile_key = (segment, platform)
                if profile_key in self.audience_profiles:
                    profile = self.audience_profiles[profile_key]
                    platform_insights[segment.value] = {
                        'profile': profile,
                        'insights_count': len([
                            insight for insight in self.behavior_insights[platform]
                            if insight.segment == segment
                        ])
                    }
            
            return {
                'platform': platform.value,
                'segment_insights': platform_insights,
                'total_insights': len(self.behavior_insights[platform])
            }
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for audience behavior analyzer."""
        
        # Extract batch data
        demographic_features = batch['demographic_features'].to(self.device)
        behavior_features = batch['behavior_features'].to(self.device)
        segment_labels = batch['segment_labels'].to(self.device)
        engagement_labels = batch['engagement_labels'].to(self.device)
        
        # Forward pass
        segmentation_outputs = self.segmentation_network(demographic_features, behavior_features)
        
        # Calculate losses
        segment_loss = F.cross_entropy(segmentation_outputs['segment_probabilities'], segment_labels)
        engagement_loss = F.mse_loss(segmentation_outputs['engagement_prediction'], engagement_labels)
        
        total_loss = segment_loss + engagement_loss
        
        # Backward pass
        total_loss.backward()
        
        return {
            'total_loss': total_loss.item(),
            'segment_loss': segment_loss.item(),
            'engagement_loss': engagement_loss.item()
        }
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for audience behavior analyzer."""
        return self.train_step(batch)