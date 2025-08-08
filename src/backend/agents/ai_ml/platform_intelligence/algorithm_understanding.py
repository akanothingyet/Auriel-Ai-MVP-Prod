"""
Algorithm Understanding Module
==============================

Deep learning system to understand and model platform algorithms for optimal content optimization.
Analyzes how each platform's algorithm works and predicts content performance.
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

logger = logging.getLogger(__name__)


class Platform(Enum):
    """Supported platforms for algorithm understanding."""
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    LINKEDIN = "linkedin"
    SNAPCHAT = "snapchat"
    PINTEREST = "pinterest"


@dataclass
class AlgorithmProfile:
    """Profile of a platform's algorithm characteristics."""
    platform: Platform
    ranking_factors: Dict[str, float]
    engagement_weights: Dict[str, float]
    content_preferences: Dict[str, Any]
    timing_patterns: Dict[str, Any]
    audience_signals: Dict[str, float]
    distribution_logic: Dict[str, Any]
    penalty_factors: Dict[str, float]
    boost_factors: Dict[str, float]
    update_frequency: timedelta
    confidence_score: float
    last_analyzed: datetime


@dataclass
class AlgorithmInsight:
    """Insight about algorithm behavior."""
    platform: Platform
    factor_name: str
    importance: float
    trend_direction: str  # 'increasing', 'decreasing', 'stable'
    impact_score: float
    confidence: float
    evidence: List[str]
    recommendation: str
    timestamp: datetime


class AlgorithmAnalysisNetwork(nn.Module):
    """Neural network for analyzing platform algorithm patterns."""
    
    def __init__(self, feature_dim: int = 512, num_platforms: int = 8):
        super().__init__()
        self.feature_dim = feature_dim
        self.num_platforms = num_platforms
        
        # Platform-specific encoders
        self.platform_encoders = nn.ModuleDict({
            platform.value: nn.Sequential(
                nn.Linear(feature_dim, 256),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.Linear(256, 128),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.Linear(128, 64)
            ) for platform in Platform
        })
        
        # Algorithm factor predictors
        self.ranking_predictor = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 8),  # 8 key ranking factors
            nn.Softmax(dim=-1)
        )
        
        self.engagement_predictor = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 6),  # 6 engagement metrics
            nn.Sigmoid()
        )
        
        self.performance_predictor = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()
        )
        
        # Attention mechanism for factor importance
        self.attention = nn.MultiheadAttention(embed_dim=64, num_heads=8)
        
    def forward(self, content_features: torch.Tensor, platform: str) -> Dict[str, torch.Tensor]:
        """Forward pass through algorithm analysis network."""
        # Platform-specific encoding
        if platform in self.platform_encoders:
            encoded = self.platform_encoders[platform](content_features)
        else:
            # Use a generic encoder for unknown platforms
            encoded = self.platform_encoders['tiktok'](content_features)
        
        # Apply attention mechanism
        attended, attention_weights = self.attention(
            encoded.unsqueeze(0), encoded.unsqueeze(0), encoded.unsqueeze(0)
        )
        attended = attended.squeeze(0)
        
        # Predict algorithm factors
        ranking_factors = self.ranking_predictor(attended)
        engagement_prediction = self.engagement_predictor(attended)
        performance_score = self.performance_predictor(attended)
        
        return {
            'ranking_factors': ranking_factors,
            'engagement_prediction': engagement_prediction,
            'performance_score': performance_score,
            'attention_weights': attention_weights,
            'encoded_features': attended
        }


class AlgorithmLearningSystem(nn.Module):
    """System for learning algorithm patterns from performance data."""
    
    def __init__(self, feature_dim: int = 512):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Pattern recognition network
        self.pattern_network = nn.Sequential(
            nn.Linear(feature_dim + 16, 256),  # +16 for performance metrics
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.BatchNorm1d(128),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32)
        )
        
        # Success pattern classifier
        self.success_classifier = nn.Sequential(
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 8),
            nn.ReLU(),
            nn.Linear(8, 1),
            nn.Sigmoid()
        )
        
        # Algorithm update detector
        self.update_detector = nn.Sequential(
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 8),
            nn.ReLU(),
            nn.Linear(8, 1),
            nn.Sigmoid()
        )
        
    def forward(self, content_features: torch.Tensor, performance_metrics: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Learn algorithm patterns from content and performance data."""
        # Combine content and performance features
        combined = torch.cat([content_features, performance_metrics], dim=-1)
        
        # Extract patterns
        patterns = self.pattern_network(combined)
        
        # Predict success probability
        success_prob = self.success_classifier(patterns)
        
        # Detect algorithm updates
        update_prob = self.update_detector(patterns)
        
        return {
            'patterns': patterns,
            'success_probability': success_prob,
            'update_probability': update_prob
        }


class AlgorithmUnderstanding(BaseModel):
    """Main algorithm understanding system."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Configuration
        self.feature_dim = config.custom_params.get('feature_dim', 512)
        self.num_platforms = len(Platform)
        
        # Build networks
        self.analysis_network = AlgorithmAnalysisNetwork(self.feature_dim, self.num_platforms)
        self.learning_system = AlgorithmLearningSystem(self.feature_dim)
        
        # Platform profiles
        self.platform_profiles = self._initialize_platform_profiles()
        
        # Learning history
        self.learning_history = defaultdict(list)
        
        # Performance tracking
        self.performance_data = defaultdict(list)
        
        # Algorithm insights
        self.algorithm_insights = defaultdict(list)
        
        # Initialize
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="AlgorithmUnderstanding",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Platform algorithm understanding and analysis",
            input_shape=(512,),
            output_dim=128,
            feature_dim=512,
            hidden_dims=[256, 128, 64],
            dropout_rate=0.2,
            custom_params={
                'feature_dim': 512,
                'learning_rate': 1e-4,
                'update_threshold': 0.7,
                'confidence_threshold': 0.8
            }
        )
    
    def _initialize_platform_profiles(self) -> Dict[Platform, AlgorithmProfile]:
        """Initialize platform algorithm profiles with known characteristics."""
        profiles = {}
        
        # TikTok Algorithm Profile
        profiles[Platform.TIKTOK] = AlgorithmProfile(
            platform=Platform.TIKTOK,
            ranking_factors={
                'user_interaction': 0.35,  # Likes, shares, comments
                'video_information': 0.25,  # Audio, effects, text
                'device_settings': 0.15,   # Language, location
                'completion_rate': 0.25    # Watch time percentage
            },
            engagement_weights={
                'likes': 0.20,
                'shares': 0.25,
                'comments': 0.20,
                'watch_time': 0.35
            },
            content_preferences={
                'vertical_format': 0.95,
                'music_sync': 0.85,
                'trending_sounds': 0.80,
                'quick_hooks': 0.90,
                'visual_effects': 0.75,
                'text_overlay': 0.70
            },
            timing_patterns={
                'optimal_length': {'min': 15, 'max': 60, 'sweet_spot': 30},
                'hook_window': 3,  # seconds
                'peak_engagement': 0.3,  # 30% into video
                'posting_times': [9, 12, 15, 18, 21]  # Peak hours
            },
            audience_signals={
                'age_preference': 0.8,  # Younger demographics
                'interest_matching': 0.9,
                'behavioral_patterns': 0.7,
                'location_relevance': 0.6,
                'language_preference': 0.8
            },
            distribution_logic={
                'initial_push': 100,  # Initial viewer count
                'performance_gates': [0.7, 0.8, 0.9],  # Engagement thresholds
                'viral_threshold': 0.85,
                'decay_rate': 0.1,  # Performance decay over time
                'boost_multiplier': 10  # Viral boost factor
            },
            penalty_factors={
                'low_completion': -0.3,
                'poor_engagement': -0.2,
                'spam_reports': -0.8,
                'copyright_issues': -0.9,
                'duplicate_content': -0.4
            },
            boost_factors={
                'trending_participation': 0.3,
                'original_content': 0.2,
                'high_engagement': 0.4,
                'creator_program': 0.1,
                'verified_account': 0.15
            },
            update_frequency=timedelta(days=7),
            confidence_score=0.85,
            last_analyzed=datetime.now()
        )
        
        # YouTube Algorithm Profile
        profiles[Platform.YOUTUBE] = AlgorithmProfile(
            platform=Platform.YOUTUBE,
            ranking_factors={
                'watch_time': 0.40,
                'click_through_rate': 0.25,
                'audience_retention': 0.20,
                'engagement_rate': 0.15
            },
            engagement_weights={
                'watch_time': 0.40,
                'likes': 0.15,
                'comments': 0.20,
                'shares': 0.10,
                'subscribers': 0.15
            },
            content_preferences={
                'thumbnail_quality': 0.85,
                'title_optimization': 0.80,
                'description_seo': 0.75,
                'tags_relevance': 0.70,
                'chapter_markers': 0.65,
                'end_screens': 0.60
            },
            timing_patterns={
                'optimal_length': {'min': 60, 'max': 600, 'sweet_spot': 300},
                'hook_window': 15,
                'peak_engagement': 0.4,
                'posting_times': [14, 17, 20, 22]
            },
            audience_signals={
                'subscriber_loyalty': 0.9,
                'return_viewer_rate': 0.8,
                'session_duration': 0.7,
                'playlist_addition': 0.6,
                'notification_clicks': 0.8
            },
            distribution_logic={
                'initial_push': 1000,
                'performance_gates': [0.6, 0.7, 0.8],
                'viral_threshold': 0.8,
                'decay_rate': 0.05,
                'boost_multiplier': 5
            },
            penalty_factors={
                'low_retention': -0.4,
                'clickbait_reports': -0.3,
                'copyright_strikes': -0.9,
                'community_violations': -0.8,
                'spam_comments': -0.2
            },
            boost_factors={
                'trending_topics': 0.25,
                'educational_content': 0.2,
                'high_ctr': 0.3,
                'monetization_eligible': 0.1,
                'community_posts': 0.15
            },
            update_frequency=timedelta(days=14),
            confidence_score=0.80,
            last_analyzed=datetime.now()
        )
        
        # Instagram Algorithm Profile
        profiles[Platform.INSTAGRAM] = AlgorithmProfile(
            platform=Platform.INSTAGRAM,
            ranking_factors={
                'engagement_rate': 0.30,
                'content_quality': 0.25,
                'hashtag_relevance': 0.20,
                'posting_consistency': 0.15,
                'story_interaction': 0.10
            },
            engagement_weights={
                'likes': 0.25,
                'comments': 0.30,
                'shares': 0.20,
                'saves': 0.25
            },
            content_preferences={
                'visual_aesthetics': 0.90,
                'story_telling': 0.80,
                'hashtag_strategy': 0.75,
                'carousel_posts': 0.70,
                'reels_format': 0.85,
                'igtv_content': 0.60
            },
            timing_patterns={
                'optimal_length': {'min': 15, 'max': 90, 'sweet_spot': 45},
                'hook_window': 5,
                'peak_engagement': 0.35,
                'posting_times': [8, 11, 13, 17, 19]
            },
            audience_signals={
                'follower_engagement': 0.85,
                'profile_visits': 0.70,
                'story_views': 0.75,
                'dm_interactions': 0.65,
                'shopping_clicks': 0.60
            },
            distribution_logic={
                'initial_push': 500,
                'performance_gates': [0.65, 0.75, 0.85],
                'viral_threshold': 0.82,
                'decay_rate': 0.08,
                'boost_multiplier': 8
            },
            penalty_factors={
                'low_engagement': -0.25,
                'shadowban_risk': -0.6,
                'fake_followers': -0.5,
                'spam_behavior': -0.7,
                'policy_violations': -0.8
            },
            boost_factors={
                'trending_hashtags': 0.2,
                'original_content': 0.25,
                'collaboration': 0.15,
                'story_highlights': 0.1,
                'business_tools': 0.1
            },
            update_frequency=timedelta(days=10),
            confidence_score=0.78,
            last_analyzed=datetime.now()
        )
        
        # Twitter Algorithm Profile
        profiles[Platform.TWITTER] = AlgorithmProfile(
            platform=Platform.TWITTER,
            ranking_factors={
                'recency': 0.25,
                'engagement_velocity': 0.30,
                'relevance': 0.25,
                'user_relationship': 0.20
            },
            engagement_weights={
                'retweets': 0.35,
                'likes': 0.25,
                'replies': 0.25,
                'quote_tweets': 0.15
            },
            content_preferences={
                'trending_topics': 0.85,
                'hashtag_usage': 0.75,
                'media_content': 0.70,
                'thread_format': 0.65,
                'poll_interaction': 0.60,
                'live_tweeting': 0.80
            },
            timing_patterns={
                'optimal_length': {'min': 10, 'max': 280, 'sweet_spot': 120},
                'hook_window': 2,
                'peak_engagement': 0.2,
                'posting_times': [7, 9, 12, 15, 18]
            },
            audience_signals={
                'follower_interaction': 0.80,
                'mention_frequency': 0.75,
                'list_inclusion': 0.60,
                'notification_enabled': 0.85,
                'direct_messages': 0.70
            },
            distribution_logic={
                'initial_push': 200,
                'performance_gates': [0.6, 0.7, 0.8],
                'viral_threshold': 0.85,
                'decay_rate': 0.15,
                'boost_multiplier': 15
            },
            penalty_factors={
                'low_engagement': -0.2,
                'spam_reports': -0.8,
                'bot_activity': -0.9,
                'policy_violations': -0.7,
                'duplicate_tweets': -0.4
            },
            boost_factors={
                'trending_participation': 0.4,
                'verified_status': 0.2,
                'high_engagement': 0.3,
                'news_relevance': 0.35,
                'influencer_retweets': 0.25
            },
            update_frequency=timedelta(days=3),
            confidence_score=0.75,
            last_analyzed=datetime.now()
        )
        
        # Add default profiles for other platforms
        for platform in Platform:
            if platform not in profiles:
                profiles[platform] = self._create_default_profile(platform)
        
        return profiles
    
    def _create_default_profile(self, platform: Platform) -> AlgorithmProfile:
        """Create a default algorithm profile for unknown platforms."""
        return AlgorithmProfile(
            platform=platform,
            ranking_factors={
                'engagement_rate': 0.30,
                'content_quality': 0.25,
                'user_interaction': 0.25,
                'recency': 0.20
            },
            engagement_weights={
                'likes': 0.25,
                'shares': 0.25,
                'comments': 0.25,
                'views': 0.25
            },
            content_preferences={
                'quality_content': 0.8,
                'original_content': 0.7,
                'trending_topics': 0.6,
                'user_generated': 0.5
            },
            timing_patterns={
                'optimal_length': {'min': 30, 'max': 120, 'sweet_spot': 60},
                'hook_window': 5,
                'peak_engagement': 0.4,
                'posting_times': [9, 12, 15, 18, 21]
            },
            audience_signals={
                'follower_engagement': 0.8,
                'user_interaction': 0.7,
                'content_preference': 0.6,
                'demographic_match': 0.5
            },
            distribution_logic={
                'initial_push': 500,
                'performance_gates': [0.6, 0.7, 0.8],
                'viral_threshold': 0.8,
                'decay_rate': 0.1,
                'boost_multiplier': 5
            },
            penalty_factors={
                'low_engagement': -0.3,
                'spam_reports': -0.8,
                'policy_violations': -0.7
            },
            boost_factors={
                'high_engagement': 0.3,
                'trending_content': 0.2,
                'original_content': 0.2
            },
            update_frequency=timedelta(days=7),
            confidence_score=0.6,
            last_analyzed=datetime.now()
        )
    
    def analyze_algorithm_compatibility(self, content_features: Dict[str, Any], 
                                      platform: Platform) -> Dict[str, Any]:
        """Analyze how well content aligns with platform algorithm."""
        profile = self.platform_profiles[platform]
        
        # Convert content features to tensor
        feature_tensor = self._extract_algorithm_features(content_features, platform)
        
        # Run through analysis network
        self.eval()
        with torch.no_grad():
            analysis_results = self.analysis_network(feature_tensor, platform.value)
        
        # Calculate compatibility scores
        compatibility_scores = self._calculate_compatibility_scores(
            content_features, profile, analysis_results
        )
        
        # Generate optimization recommendations
        recommendations = self._generate_algorithm_recommendations(
            content_features, profile, compatibility_scores
        )
        
        # Create algorithm insights
        insights = self._generate_algorithm_insights(
            platform, analysis_results, compatibility_scores
        )
        
        return {
            'platform': platform.value,
            'overall_compatibility': compatibility_scores['overall'],
            'ranking_compatibility': compatibility_scores['ranking'],
            'engagement_prediction': compatibility_scores['engagement'],
            'performance_prediction': analysis_results['performance_score'].item(),
            'algorithm_insights': insights,
            'optimization_recommendations': recommendations,
            'confidence_score': profile.confidence_score,
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    def _extract_algorithm_features(self, content_features: Dict[str, Any], 
                                  platform: Platform) -> torch.Tensor:
        """Extract algorithm-relevant features from content."""
        features = []
        
        # Basic content features
        features.extend([
            content_features.get('duration', 60) / 300.0,  # Normalized duration
            content_features.get('aspect_ratio_score', 0.5),
            content_features.get('video_quality', 0.5),
            content_features.get('audio_quality', 0.5),
            content_features.get('visual_appeal', 0.5)
        ])
        
        # Platform-specific features
        profile = self.platform_profiles[platform]
        
        # Engagement features
        features.extend([
            content_features.get('hook_strength', 0.5),
            content_features.get('retention_prediction', 0.5),
            content_features.get('viral_potential', 0.5),
            content_features.get('engagement_triggers', 0.5)
        ])
        
        # Content type features
        features.extend([
            content_features.get('trending_alignment', 0.5),
            content_features.get('original_content_score', 0.5),
            content_features.get('educational_value', 0.5),
            content_features.get('entertainment_value', 0.5)
        ])
        
        # Technical features
        features.extend([
            content_features.get('compression_quality', 0.5),
            content_features.get('frame_rate_score', 0.5),
            content_features.get('resolution_score', 0.5),
            content_features.get('loading_speed', 0.5)
        ])
        
        # Pad to target dimension
        while len(features) < self.feature_dim:
            features.append(0.0)
        features = features[:self.feature_dim]
        
        return torch.tensor(features, dtype=torch.float32, device=self.device).unsqueeze(0)
    
    def _calculate_compatibility_scores(self, content_features: Dict[str, Any],
                                      profile: AlgorithmProfile,
                                      analysis_results: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Calculate algorithm compatibility scores."""
        scores = {}
        
        # Ranking factor compatibility
        ranking_scores = []
        for factor, importance in profile.ranking_factors.items():
            content_score = content_features.get(factor, 0.5)
            weighted_score = content_score * importance
            ranking_scores.append(weighted_score)
        scores['ranking'] = np.mean(ranking_scores)
        
        # Engagement prediction compatibility
        engagement_scores = []
        for metric, weight in profile.engagement_weights.items():
            predicted_score = content_features.get(f'predicted_{metric}', 0.5)
            weighted_score = predicted_score * weight
            engagement_scores.append(weighted_score)
        scores['engagement'] = np.mean(engagement_scores)
        
        # Content preference compatibility
        preference_scores = []
        for pref, importance in profile.content_preferences.items():
            content_score = content_features.get(pref, 0.5)
            weighted_score = content_score * importance
            preference_scores.append(weighted_score)
        scores['content_preferences'] = np.mean(preference_scores)
        
        # Overall compatibility (weighted average)
        scores['overall'] = (
            scores['ranking'] * 0.4 +
            scores['engagement'] * 0.3 +
            scores['content_preferences'] * 0.3
        )
        
        return scores
    
    def _generate_algorithm_recommendations(self, content_features: Dict[str, Any],
                                          profile: AlgorithmProfile,
                                          compatibility_scores: Dict[str, float]) -> List[Dict[str, Any]]:
        """Generate algorithm-specific optimization recommendations."""
        recommendations = []
        
        # Ranking optimization
        if compatibility_scores['ranking'] < 0.7:
            recommendations.append({
                'category': 'ranking',
                'priority': 'high',
                'title': f'Optimize for {profile.platform.value} ranking factors',
                'description': f'Focus on {", ".join(profile.ranking_factors.keys())}',
                'impact': 'high',
                'difficulty': 'medium'
            })
        
        # Engagement optimization
        if compatibility_scores['engagement'] < 0.6:
            recommendations.append({
                'category': 'engagement',
                'priority': 'high',
                'title': f'Improve engagement signals for {profile.platform.value}',
                'description': f'Optimize {", ".join(profile.engagement_weights.keys())}',
                'impact': 'high',
                'difficulty': 'medium'
            })
        
        # Platform-specific recommendations
        if profile.platform == Platform.TIKTOK:
            recommendations.extend([
                {
                    'category': 'format',
                    'priority': 'high',
                    'title': 'Optimize for TikTok algorithm',
                    'description': 'Use trending sounds, create strong hooks, sync to music',
                    'impact': 'high',
                    'difficulty': 'low'
                }
            ])
        elif profile.platform == Platform.YOUTUBE:
            recommendations.extend([
                {
                    'category': 'retention',
                    'priority': 'high',
                    'title': 'Optimize for YouTube watch time',
                    'description': 'Improve thumbnail, title, and audience retention',
                    'impact': 'high',
                    'difficulty': 'medium'
                }
            ])
        
        return recommendations
    
    def _generate_algorithm_insights(self, platform: Platform,
                                   analysis_results: Dict[str, torch.Tensor],
                                   compatibility_scores: Dict[str, float]) -> List[AlgorithmInsight]:
        """Generate insights about algorithm behavior."""
        insights = []
        
        # Performance insight
        performance_score = analysis_results['performance_score'].item()
        insights.append(AlgorithmInsight(
            platform=platform,
            factor_name='performance_prediction',
            importance=performance_score,
            trend_direction='stable',
            impact_score=performance_score * 0.8,
            confidence=0.85,
            evidence=[f'ML model prediction: {performance_score:.2f}'],
            recommendation='Optimize content based on algorithm preferences',
            timestamp=datetime.now()
        ))
        
        # Ranking factors insight
        ranking_score = compatibility_scores['ranking']
        insights.append(AlgorithmInsight(
            platform=platform,
            factor_name='ranking_factors',
            importance=ranking_score,
            trend_direction='increasing' if ranking_score > 0.7 else 'decreasing',
            impact_score=ranking_score,
            confidence=0.8,
            evidence=[f'Ranking compatibility: {ranking_score:.2f}'],
            recommendation='Focus on platform-specific ranking factors',
            timestamp=datetime.now()
        ))
        
        return insights
    
    def learn_from_performance(self, content_features: Dict[str, Any],
                              platform: Platform,
                              performance_data: Dict[str, Any]) -> None:
        """Learn algorithm patterns from performance data."""
        # Convert features to tensors
        feature_tensor = self._extract_algorithm_features(content_features, platform)
        
        # Extract performance metrics
        perf_metrics = [
            performance_data.get('engagement_rate', 0.0),
            performance_data.get('click_through_rate', 0.0),
            performance_data.get('watch_time', 0.0),
            performance_data.get('shares', 0.0),
            performance_data.get('comments', 0.0),
            performance_data.get('likes', 0.0),
            performance_data.get('retention_rate', 0.0),
            performance_data.get('viral_score', 0.0)
        ]
        
        # Pad to 16 metrics
        while len(perf_metrics) < 16:
            perf_metrics.append(0.0)
        
        perf_tensor = torch.tensor(perf_metrics[:16], dtype=torch.float32, device=self.device).unsqueeze(0)
        
        # Learn patterns
        self.train()
        learning_results = self.learning_system(feature_tensor, perf_tensor)
        
        # Store learning data
        self.learning_history[platform].append({
            'timestamp': datetime.now(),
            'content_features': content_features,
            'performance_data': performance_data,
            'learning_results': {
                'success_probability': learning_results['success_probability'].item(),
                'update_probability': learning_results['update_probability'].item()
            }
        })
        
        # Update platform profile if significant learning detected
        if learning_results['update_probability'].item() > 0.7:
            self._update_platform_profile(platform, performance_data)
    
    def _update_platform_profile(self, platform: Platform, performance_data: Dict[str, Any]) -> None:
        """Update platform profile based on new performance data."""
        profile = self.platform_profiles[platform]
        
        # Update confidence score
        profile.confidence_score = min(1.0, profile.confidence_score + 0.01)
        
        # Update last analyzed timestamp
        profile.last_analyzed = datetime.now()
        
        # Store performance data
        self.performance_data[platform].append(performance_data)
        
        logger.info(f"Updated {platform.value} algorithm profile")
    
    def get_platform_insights(self, platform: Platform) -> Dict[str, Any]:
        """Get comprehensive insights about a platform's algorithm."""
        profile = self.platform_profiles[platform]
        
        return {
            'platform': platform.value,
            'algorithm_profile': {
                'ranking_factors': profile.ranking_factors,
                'engagement_weights': profile.engagement_weights,
                'content_preferences': profile.content_preferences,
                'timing_patterns': profile.timing_patterns
            },
            'learning_stats': {
                'total_analyses': len(self.learning_history[platform]),
                'confidence_score': profile.confidence_score,
                'last_updated': profile.last_analyzed.isoformat(),
                'update_frequency': profile.update_frequency.total_seconds()
            },
            'recent_insights': self.algorithm_insights[platform][-10:],  # Last 10 insights
            'performance_trends': self._calculate_performance_trends(platform)
        }
    
    def _calculate_performance_trends(self, platform: Platform) -> Dict[str, Any]:
        """Calculate performance trends for a platform."""
        performance_data = self.performance_data[platform]
        
        if len(performance_data) < 2:
            return {'trend': 'insufficient_data'}
        
        # Calculate recent performance averages
        recent_data = performance_data[-10:]  # Last 10 entries
        older_data = performance_data[-20:-10] if len(performance_data) >= 20 else performance_data[:-10]
        
        if not older_data:
            return {'trend': 'insufficient_data'}
        
        # Calculate average engagement rates
        recent_avg = np.mean([d.get('engagement_rate', 0) for d in recent_data])
        older_avg = np.mean([d.get('engagement_rate', 0) for d in older_data])
        
        # Determine trend
        if recent_avg > older_avg * 1.1:
            trend = 'improving'
        elif recent_avg < older_avg * 0.9:
            trend = 'declining'
        else:
            trend = 'stable'
        
        return {
            'trend': trend,
            'recent_average': recent_avg,
            'historical_average': older_avg,
            'improvement_rate': (recent_avg - older_avg) / older_avg if older_avg > 0 else 0.0
        }
    
    def compare_platforms(self, content_features: Dict[str, Any]) -> Dict[str, Any]:
        """Compare content compatibility across all platforms."""
        comparisons = {}
        
        for platform in Platform:
            analysis = self.analyze_algorithm_compatibility(content_features, platform)
            comparisons[platform.value] = analysis
        
        # Rank platforms by compatibility
        ranked_platforms = sorted(
            comparisons.items(),
            key=lambda x: x[1]['overall_compatibility'],
            reverse=True
        )
        
        return {
            'comparisons': comparisons,
            'best_platform': ranked_platforms[0][0],
            'worst_platform': ranked_platforms[-1][0],
            'platform_rankings': [
                {
                    'platform': platform,
                    'compatibility': data['overall_compatibility'],
                    'performance_prediction': data['performance_prediction']
                }
                for platform, data in ranked_platforms
            ]
        }
    
    def detect_algorithm_updates(self, platform: Platform) -> Dict[str, Any]:
        """Detect potential algorithm updates based on performance changes."""
        performance_data = self.performance_data[platform]
        
        if len(performance_data) < 10:
            return {'update_detected': False, 'reason': 'insufficient_data'}
        
        # Analyze recent performance patterns
        recent_data = performance_data[-5:]
        historical_data = performance_data[-15:-5]
        
        # Calculate performance metrics
        recent_avg = np.mean([d.get('engagement_rate', 0) for d in recent_data])
        historical_avg = np.mean([d.get('engagement_rate', 0) for d in historical_data])
        
        # Check for significant change
        change_threshold = 0.3  # 30% change
        if abs(recent_avg - historical_avg) / historical_avg > change_threshold:
            return {
                'update_detected': True,
                'change_magnitude': abs(recent_avg - historical_avg) / historical_avg,
                'change_direction': 'increase' if recent_avg > historical_avg else 'decrease',
                'confidence': 0.8,
                'recommendation': 'Monitor content performance and adjust strategy'
            }
        
        return {'update_detected': False, 'reason': 'no_significant_change'}
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for algorithm understanding."""
        # Extract batch data
        content_features = batch['content_features'].to(self.device)
        platform_labels = batch['platform_labels'].to(self.device)
        performance_labels = batch['performance_labels'].to(self.device)
        
        # Forward pass through analysis network
        analysis_outputs = {}
        total_loss = 0.0
        
        for i, platform_idx in enumerate(platform_labels):
            platform = list(Platform)[platform_idx.item()]
            content_feature = content_features[i:i+1]
            
            # Get analysis results
            analysis_result = self.analysis_network(content_feature, platform.value)
            
            # Calculate loss
            performance_loss = F.mse_loss(
                analysis_result['performance_score'],
                performance_labels[i:i+1]
            )
            
            total_loss += performance_loss
        
        # Backward pass
        total_loss.backward()
        
        return {'loss': total_loss.item() / len(platform_labels)}
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for algorithm understanding."""
        return self.train_step(batch)