"""
Optimal Timing Detector
=======================

Detects optimal timing patterns for content publishing across platforms,
analyzing engagement patterns, audience activity, and platform algorithms.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta, time
import logging
from collections import defaultdict
import pytz

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from .algorithm_understanding import Platform
from .audience_behavior_analyzer import AudienceSegment

logger = logging.getLogger(__name__)


class TimeWindow(Enum):
    """Time window classifications."""
    PEAK = "peak"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    DEAD = "dead"


@dataclass
class TimingProfile:
    """Profile of optimal timing patterns."""
    platform: Platform
    audience_segment: Optional[AudienceSegment]
    optimal_hours: List[int]
    peak_days: List[str]
    time_zone: str
    hourly_engagement: Dict[int, float]
    daily_engagement: Dict[str, float]
    seasonal_patterns: Dict[str, float]
    content_type_timing: Dict[str, Dict[str, Any]]
    competition_levels: Dict[int, float]
    algorithm_boost_times: List[int]
    audience_activity_curve: List[float]
    confidence_score: float
    sample_size: int
    last_updated: datetime


@dataclass
class TimingRecommendation:
    """Timing recommendation for content publishing."""
    platform: Platform
    recommended_time: datetime
    confidence: float
    expected_engagement: float
    competition_level: float
    audience_activity: float
    algorithm_boost: float
    reasoning: str
    alternative_times: List[datetime]
    optimal_window_minutes: int
    timezone: str


class TemporalPatternNetwork(nn.Module):
    """Neural network for temporal pattern analysis."""
    
    def __init__(self, feature_dim: int = 256, sequence_length: int = 168):  # 168 hours = 1 week
        super().__init__()
        self.feature_dim = feature_dim
        self.sequence_length = sequence_length
        
        # LSTM for temporal sequence modeling
        self.temporal_lstm = nn.LSTM(
            input_size=feature_dim,
            hidden_size=128,
            num_layers=3,
            batch_first=True,
            dropout=0.2,
            bidirectional=True
        )
        
        # Attention mechanism for important time periods
        self.temporal_attention = nn.MultiheadAttention(
            embed_dim=256,  # bidirectional LSTM output
            num_heads=8,
            dropout=0.1
        )
        
        # Engagement prediction heads
        self.engagement_predictor = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Time window classifier
        self.time_window_classifier = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, len(TimeWindow)),
            nn.Softmax(dim=-1)
        )
        
        # Competition level predictor
        self.competition_predictor = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
    def forward(self, temporal_sequence: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass through temporal pattern network."""
        
        # LSTM processing
        lstm_out, (hidden, cell) = self.temporal_lstm(temporal_sequence)
        
        # Apply attention mechanism
        attended_out, attention_weights = self.temporal_attention(
            lstm_out, lstm_out, lstm_out
        )
        
        # Use mean pooling for sequence summarization
        pooled_features = attended_out.mean(dim=1)
        
        # Predictions
        engagement_pred = self.engagement_predictor(pooled_features)
        time_window_probs = self.time_window_classifier(pooled_features)
        competition_pred = self.competition_predictor(pooled_features)
        
        return {
            'engagement_prediction': engagement_pred,
            'time_window_probabilities': time_window_probs,
            'competition_prediction': competition_pred,
            'attention_weights': attention_weights,
            'temporal_features': pooled_features
        }


class AudienceActivityPredictor(nn.Module):
    """Predicts audience activity patterns."""
    
    def __init__(self, feature_dim: int = 256):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Day-of-week encoder
        self.day_encoder = nn.Embedding(7, 32)
        
        # Hour-of-day encoder
        self.hour_encoder = nn.Embedding(24, 32)
        
        # Seasonal encoder
        self.seasonal_encoder = nn.Sequential(
            nn.Linear(4, 32),  # 4 seasons
            nn.ReLU()
        )
        
        # Combined feature processor
        self.feature_processor = nn.Sequential(
            nn.Linear(feature_dim + 96, 256),  # +96 for encodings
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU()
        )
        
        # Activity level predictor
        self.activity_predictor = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Peak probability predictor
        self.peak_predictor = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
    def forward(self, features: torch.Tensor, day_of_week: torch.Tensor, 
                hour: torch.Tensor, seasonal_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Predict audience activity patterns."""
        
        # Encode temporal features
        day_emb = self.day_encoder(day_of_week)
        hour_emb = self.hour_encoder(hour)
        seasonal_emb = self.seasonal_encoder(seasonal_features)
        
        # Combine all features
        combined_features = torch.cat([
            features, day_emb, hour_emb, seasonal_emb
        ], dim=-1)
        
        # Process features
        processed = self.feature_processor(combined_features)
        
        # Predictions
        activity_level = self.activity_predictor(processed)
        peak_probability = self.peak_predictor(processed)
        
        return {
            'activity_level': activity_level,
            'peak_probability': peak_probability,
            'processed_features': processed
        }


class OptimalTimingDetector(BaseModel):
    """Main optimal timing detection system."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Configuration
        self.feature_dim = config.custom_params.get('feature_dim', 256)
        self.sequence_length = config.custom_params.get('sequence_length', 168)
        self.prediction_horizon = config.custom_params.get('prediction_horizon', 24)
        
        # Build models
        self.temporal_network = TemporalPatternNetwork(self.feature_dim, self.sequence_length)
        self.activity_predictor = AudienceActivityPredictor(self.feature_dim)
        
        # Timing profiles
        self.timing_profiles: Dict[Tuple[Platform, Optional[AudienceSegment]], TimingProfile] = {}
        
        # Historical timing data
        self.timing_data: Dict[Platform, List[Dict[str, Any]]] = defaultdict(list)
        
        # Performance tracking
        self.prediction_accuracy: Dict[Platform, float] = {platform: 0.0 for platform in Platform}
        
        # Time zone handling
        self.supported_timezones = [
            'UTC', 'US/Eastern', 'US/Central', 'US/Mountain', 'US/Pacific',
            'Europe/London', 'Europe/Paris', 'Europe/Berlin', 'Asia/Tokyo',
            'Asia/Shanghai', 'Australia/Sydney'
        ]
        
        # Initialize timing profiles
        self._initialize_timing_profiles()
        
        # Initialize
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="OptimalTimingDetector",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Optimal timing detection and recommendation",
            input_shape=(256,),
            output_dim=128,
            feature_dim=256,
            hidden_dims=[128, 64],
            dropout_rate=0.2,
            custom_params={
                'feature_dim': 256,
                'sequence_length': 168,
                'prediction_horizon': 24,
                'learning_rate': 1e-4,
                'confidence_threshold': 0.75
            }
        )
    
    def _initialize_timing_profiles(self) -> None:
        """Initialize platform-specific timing profiles."""
        
        # TikTok timing profiles
        self._create_tiktok_timing_profiles()
        
        # YouTube timing profiles
        self._create_youtube_timing_profiles()
        
        # Instagram timing profiles
        self._create_instagram_timing_profiles()
        
        # Twitter timing profiles
        self._create_twitter_timing_profiles()
        
        # Default profiles for other platforms
        for platform in Platform:
            if not any(key[0] == platform for key in self.timing_profiles.keys()):
                self.timing_profiles[(platform, None)] = self._create_default_timing_profile(platform)
    
    def _create_tiktok_timing_profiles(self) -> None:
        """Create TikTok-specific timing profiles."""
        
        # General TikTok profile
        self.timing_profiles[(Platform.TIKTOK, None)] = TimingProfile(
            platform=Platform.TIKTOK,
            audience_segment=None,
            optimal_hours=[15, 16, 17, 18, 19, 20, 21, 22],
            peak_days=['Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
            time_zone='UTC',
            hourly_engagement={
                6: 0.3, 7: 0.4, 8: 0.5, 9: 0.6, 10: 0.7, 11: 0.8, 12: 0.9,
                13: 0.85, 14: 0.9, 15: 0.95, 16: 1.0, 17: 0.98, 18: 0.96,
                19: 0.94, 20: 0.92, 21: 0.88, 22: 0.84, 23: 0.7, 0: 0.5,
                1: 0.3, 2: 0.2, 3: 0.15, 4: 0.1, 5: 0.2
            },
            daily_engagement={
                'Monday': 0.8, 'Tuesday': 0.9, 'Wednesday': 0.95, 'Thursday': 1.0,
                'Friday': 0.98, 'Saturday': 0.92, 'Sunday': 0.85
            },
            seasonal_patterns={
                'spring': 1.0, 'summer': 1.2, 'fall': 0.95, 'winter': 0.9
            },
            content_type_timing={
                'dance': {'peak_hours': [16, 17, 18, 19, 20], 'boost_multiplier': 1.2},
                'comedy': {'peak_hours': [18, 19, 20, 21, 22], 'boost_multiplier': 1.1},
                'educational': {'peak_hours': [9, 10, 11, 19, 20], 'boost_multiplier': 1.0},
                'music': {'peak_hours': [15, 16, 17, 18, 19], 'boost_multiplier': 1.3}
            },
            competition_levels={
                hour: 0.7 + 0.3 * (hour - 15) / 7 if 15 <= hour <= 22 else 0.3
                for hour in range(24)
            },
            algorithm_boost_times=[16, 17, 18, 19, 20, 21],
            audience_activity_curve=[
                0.2, 0.15, 0.1, 0.08, 0.06, 0.1, 0.25, 0.4, 0.6, 0.7, 0.8, 0.85,
                0.9, 0.85, 0.9, 0.95, 1.0, 0.98, 0.96, 0.94, 0.92, 0.88, 0.7, 0.4
            ],
            confidence_score=0.85,
            sample_size=50000,
            last_updated=datetime.now()
        )
        
        # Gen Z TikTok profile
        self.timing_profiles[(Platform.TIKTOK, AudienceSegment.GEN_Z)] = TimingProfile(
            platform=Platform.TIKTOK,
            audience_segment=AudienceSegment.GEN_Z,
            optimal_hours=[15, 16, 17, 18, 19, 20, 21, 22, 23],
            peak_days=['Friday', 'Saturday', 'Sunday'],
            time_zone='UTC',
            hourly_engagement={
                6: 0.2, 7: 0.25, 8: 0.3, 9: 0.4, 10: 0.5, 11: 0.6, 12: 0.7,
                13: 0.75, 14: 0.8, 15: 0.9, 16: 0.95, 17: 1.0, 18: 0.98,
                19: 0.96, 20: 0.94, 21: 0.92, 22: 0.9, 23: 0.85, 0: 0.7,
                1: 0.5, 2: 0.3, 3: 0.2, 4: 0.1, 5: 0.15
            },
            daily_engagement={
                'Monday': 0.7, 'Tuesday': 0.8, 'Wednesday': 0.85, 'Thursday': 0.9,
                'Friday': 1.0, 'Saturday': 0.95, 'Sunday': 0.9
            },
            seasonal_patterns={
                'spring': 1.0, 'summer': 1.3, 'fall': 0.9, 'winter': 0.85
            },
            content_type_timing={
                'dance': {'peak_hours': [16, 17, 18, 19, 20, 21], 'boost_multiplier': 1.4},
                'comedy': {'peak_hours': [18, 19, 20, 21, 22, 23], 'boost_multiplier': 1.3},
                'lifestyle': {'peak_hours': [17, 18, 19, 20, 21], 'boost_multiplier': 1.2}
            },
            competition_levels={
                hour: 0.8 + 0.2 * (hour - 15) / 8 if 15 <= hour <= 23 else 0.4
                for hour in range(24)
            },
            algorithm_boost_times=[16, 17, 18, 19, 20, 21, 22],
            audience_activity_curve=[
                0.15, 0.1, 0.08, 0.06, 0.05, 0.08, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7,
                0.8, 0.75, 0.8, 0.9, 0.95, 1.0, 0.98, 0.96, 0.94, 0.92, 0.88, 0.8
            ],
            confidence_score=0.9,
            sample_size=35000,
            last_updated=datetime.now()
        )
    
    def _create_youtube_timing_profiles(self) -> None:
        """Create YouTube-specific timing profiles."""
        
        # General YouTube profile
        self.timing_profiles[(Platform.YOUTUBE, None)] = TimingProfile(
            platform=Platform.YOUTUBE,
            audience_segment=None,
            optimal_hours=[14, 15, 16, 17, 18, 19, 20, 21, 22],
            peak_days=['Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
            time_zone='UTC',
            hourly_engagement={
                6: 0.3, 7: 0.4, 8: 0.5, 9: 0.6, 10: 0.7, 11: 0.8, 12: 0.85,
                13: 0.9, 14: 0.95, 15: 0.98, 16: 1.0, 17: 0.98, 18: 0.95,
                19: 0.93, 20: 0.9, 21: 0.88, 22: 0.85, 23: 0.7, 0: 0.5,
                1: 0.3, 2: 0.2, 3: 0.15, 4: 0.1, 5: 0.2
            },
            daily_engagement={
                'Monday': 0.8, 'Tuesday': 0.85, 'Wednesday': 0.9, 'Thursday': 0.95,
                'Friday': 1.0, 'Saturday': 0.98, 'Sunday': 0.92
            },
            seasonal_patterns={
                'spring': 1.0, 'summer': 0.95, 'fall': 1.05, 'winter': 1.1
            },
            content_type_timing={
                'tutorial': {'peak_hours': [14, 15, 16, 19, 20], 'boost_multiplier': 1.2},
                'entertainment': {'peak_hours': [18, 19, 20, 21, 22], 'boost_multiplier': 1.1},
                'gaming': {'peak_hours': [16, 17, 18, 19, 20, 21], 'boost_multiplier': 1.3},
                'educational': {'peak_hours': [10, 11, 14, 15, 16], 'boost_multiplier': 1.0}
            },
            competition_levels={
                hour: 0.6 + 0.4 * (hour - 14) / 8 if 14 <= hour <= 22 else 0.3
                for hour in range(24)
            },
            algorithm_boost_times=[14, 15, 16, 17, 18, 19, 20, 21],
            audience_activity_curve=[
                0.25, 0.2, 0.15, 0.1, 0.08, 0.15, 0.3, 0.5, 0.7, 0.8, 0.85, 0.9,
                0.92, 0.95, 0.98, 1.0, 0.98, 0.95, 0.93, 0.9, 0.88, 0.85, 0.7, 0.5
            ],
            confidence_score=0.82,
            sample_size=75000,
            last_updated=datetime.now()
        )
    
    def _create_instagram_timing_profiles(self) -> None:
        """Create Instagram-specific timing profiles."""
        
        # General Instagram profile
        self.timing_profiles[(Platform.INSTAGRAM, None)] = TimingProfile(
            platform=Platform.INSTAGRAM,
            audience_segment=None,
            optimal_hours=[8, 11, 12, 13, 17, 18, 19, 20, 21],
            peak_days=['Tuesday', 'Wednesday', 'Thursday', 'Friday'],
            time_zone='UTC',
            hourly_engagement={
                6: 0.4, 7: 0.6, 8: 0.8, 9: 0.7, 10: 0.75, 11: 0.9, 12: 0.95,
                13: 0.9, 14: 0.8, 15: 0.85, 16: 0.9, 17: 0.95, 18: 1.0,
                19: 0.98, 20: 0.95, 21: 0.9, 22: 0.8, 23: 0.6, 0: 0.4,
                1: 0.2, 2: 0.15, 3: 0.1, 4: 0.08, 5: 0.2
            },
            daily_engagement={
                'Monday': 0.85, 'Tuesday': 0.95, 'Wednesday': 1.0, 'Thursday': 0.98,
                'Friday': 0.92, 'Saturday': 0.88, 'Sunday': 0.8
            },
            seasonal_patterns={
                'spring': 1.1, 'summer': 1.3, 'fall': 1.0, 'winter': 0.9
            },
            content_type_timing={
                'lifestyle': {'peak_hours': [8, 11, 12, 18, 19], 'boost_multiplier': 1.2},
                'fashion': {'peak_hours': [11, 12, 13, 17, 18], 'boost_multiplier': 1.3},
                'food': {'peak_hours': [12, 13, 18, 19, 20], 'boost_multiplier': 1.1},
                'travel': {'peak_hours': [8, 11, 17, 18, 19], 'boost_multiplier': 1.2}
            },
            competition_levels={
                hour: 0.8 if hour in [8, 11, 12, 13, 17, 18, 19, 20, 21] else 0.4
                for hour in range(24)
            },
            algorithm_boost_times=[8, 11, 12, 13, 17, 18, 19, 20],
            audience_activity_curve=[
                0.3, 0.2, 0.15, 0.1, 0.08, 0.2, 0.4, 0.6, 0.8, 0.7, 0.75, 0.9,
                0.95, 0.9, 0.8, 0.85, 0.9, 0.95, 1.0, 0.98, 0.95, 0.9, 0.7, 0.5
            ],
            confidence_score=0.88,
            sample_size=40000,
            last_updated=datetime.now()
        )
    
    def _create_twitter_timing_profiles(self) -> None:
        """Create Twitter-specific timing profiles."""
        
        # General Twitter profile
        self.timing_profiles[(Platform.TWITTER, None)] = TimingProfile(
            platform=Platform.TWITTER,
            audience_segment=None,
            optimal_hours=[7, 8, 9, 12, 13, 18, 19, 20, 21],
            peak_days=['Tuesday', 'Wednesday', 'Thursday'],
            time_zone='UTC',
            hourly_engagement={
                6: 0.5, 7: 0.8, 8: 0.9, 9: 0.85, 10: 0.7, 11: 0.75, 12: 0.9,
                13: 0.85, 14: 0.7, 15: 0.75, 16: 0.8, 17: 0.85, 18: 0.95,
                19: 1.0, 20: 0.95, 21: 0.9, 22: 0.7, 23: 0.5, 0: 0.3,
                1: 0.2, 2: 0.15, 3: 0.1, 4: 0.08, 5: 0.3
            },
            daily_engagement={
                'Monday': 0.9, 'Tuesday': 1.0, 'Wednesday': 0.98, 'Thursday': 0.95,
                'Friday': 0.85, 'Saturday': 0.7, 'Sunday': 0.75
            },
            seasonal_patterns={
                'spring': 1.0, 'summer': 0.9, 'fall': 1.1, 'winter': 1.05
            },
            content_type_timing={
                'news': {'peak_hours': [7, 8, 9, 12, 13, 18, 19], 'boost_multiplier': 1.4},
                'entertainment': {'peak_hours': [18, 19, 20, 21], 'boost_multiplier': 1.1},
                'business': {'peak_hours': [8, 9, 12, 13, 17, 18], 'boost_multiplier': 1.2},
                'sports': {'peak_hours': [7, 8, 18, 19, 20, 21], 'boost_multiplier': 1.3}
            },
            competition_levels={
                hour: 0.9 if hour in [7, 8, 9, 12, 13, 18, 19, 20, 21] else 0.3
                for hour in range(24)
            },
            algorithm_boost_times=[7, 8, 9, 12, 13, 18, 19, 20],
            audience_activity_curve=[
                0.2, 0.15, 0.1, 0.08, 0.06, 0.3, 0.5, 0.8, 0.9, 0.85, 0.7, 0.75,
                0.9, 0.85, 0.7, 0.75, 0.8, 0.85, 0.95, 1.0, 0.95, 0.9, 0.6, 0.4
            ],
            confidence_score=0.78,
            sample_size=30000,
            last_updated=datetime.now()
        )
    
    def _create_default_timing_profile(self, platform: Platform) -> TimingProfile:
        """Create a default timing profile for unknown platforms."""
        return TimingProfile(
            platform=platform,
            audience_segment=None,
            optimal_hours=[9, 12, 15, 18, 21],
            peak_days=['Tuesday', 'Wednesday', 'Thursday'],
            time_zone='UTC',
            hourly_engagement={hour: 0.5 + 0.3 * np.sin((hour - 6) * np.pi / 12) for hour in range(24)},
            daily_engagement={
                'Monday': 0.8, 'Tuesday': 0.9, 'Wednesday': 1.0, 'Thursday': 0.95,
                'Friday': 0.9, 'Saturday': 0.8, 'Sunday': 0.75
            },
            seasonal_patterns={
                'spring': 1.0, 'summer': 1.0, 'fall': 1.0, 'winter': 1.0
            },
            content_type_timing={
                'general': {'peak_hours': [9, 12, 15, 18, 21], 'boost_multiplier': 1.0}
            },
            competition_levels={hour: 0.5 for hour in range(24)},
            algorithm_boost_times=[9, 12, 15, 18, 21],
            audience_activity_curve=[0.5] * 24,
            confidence_score=0.6,
            sample_size=1000,
            last_updated=datetime.now()
        )
    
    def detect_optimal_timing(self, content_data: Dict[str, Any], 
                            platform: Platform,
                            audience_segment: Optional[AudienceSegment] = None,
                            timezone: str = 'UTC') -> TimingRecommendation:
        """Detect optimal timing for content publishing."""
        
        # Get timing profile
        profile_key = (platform, audience_segment)
        if profile_key not in self.timing_profiles:
            profile_key = (platform, None)
        
        timing_profile = self.timing_profiles.get(profile_key)
        if not timing_profile:
            timing_profile = self._create_default_timing_profile(platform)
        
        # Extract timing features
        timing_features = self._extract_timing_features(content_data, timing_profile)
        
        # Convert to tensors
        feature_tensor = torch.tensor(timing_features, dtype=torch.float32, device=self.device)
        
        # Create temporal sequence (simulate historical data)
        sequence = feature_tensor.unsqueeze(0).expand(1, self.sequence_length, -1)
        
        # Predict optimal timing
        self.eval()
        with torch.no_grad():
            temporal_results = self.temporal_network(sequence)
            
            # Get current time info
            current_time = datetime.now(pytz.timezone(timezone))
            
            # Create feature tensors for activity prediction
            activity_features = feature_tensor.unsqueeze(0)
            day_of_week = torch.tensor([current_time.weekday()], device=self.device)
            hour = torch.tensor([current_time.hour], device=self.device)
            seasonal_features = torch.tensor([
                1.0 if current_time.month in [3, 4, 5] else 0.0,  # Spring
                1.0 if current_time.month in [6, 7, 8] else 0.0,  # Summer
                1.0 if current_time.month in [9, 10, 11] else 0.0,  # Fall
                1.0 if current_time.month in [12, 1, 2] else 0.0   # Winter
            ], dtype=torch.float32, device=self.device).unsqueeze(0)
            
            activity_results = self.activity_predictor(
                activity_features, day_of_week, hour, seasonal_features
            )
        
        # Calculate optimal timing
        optimal_timing = self._calculate_optimal_timing(
            content_data, timing_profile, temporal_results, activity_results, timezone
        )
        
        return optimal_timing
    
    def _extract_timing_features(self, content_data: Dict[str, Any], 
                                timing_profile: TimingProfile) -> List[float]:
        """Extract timing-relevant features from content data."""
        features = []
        
        # Content type features
        content_type = content_data.get('content_type', 'general')
        content_timing = timing_profile.content_type_timing.get(content_type, {})
        
        features.extend([
            content_timing.get('boost_multiplier', 1.0),
            len(content_timing.get('peak_hours', [])) / 24.0,  # Normalized
            content_data.get('urgency_score', 0.5),
            content_data.get('evergreen_score', 0.5)
        ])
        
        # Audience features
        features.extend([
            content_data.get('target_age_group', 25) / 100.0,  # Normalized age
            content_data.get('global_content', 0.5),
            content_data.get('local_relevance', 0.5),
            content_data.get('cultural_sensitivity', 0.5)
        ])
        
        # Engagement features
        features.extend([
            content_data.get('expected_engagement', 0.5),
            content_data.get('viral_potential', 0.5),
            content_data.get('shareability', 0.5),
            content_data.get('comment_likelihood', 0.5)
        ])
        
        # Competition features
        features.extend([
            content_data.get('competition_level', 0.5),
            content_data.get('trending_topic', 0.0),
            content_data.get('seasonal_relevance', 0.5),
            content_data.get('event_alignment', 0.0)
        ])
        
        # Platform-specific features
        features.extend([
            timing_profile.confidence_score,
            timing_profile.sample_size / 100000.0,  # Normalized
            len(timing_profile.optimal_hours) / 24.0,  # Normalized
            len(timing_profile.peak_days) / 7.0  # Normalized
        ])
        
        # Temporal context features
        current_time = datetime.now()
        features.extend([
            current_time.hour / 24.0,  # Normalized hour
            current_time.weekday() / 7.0,  # Normalized day of week
            current_time.month / 12.0,  # Normalized month
            (current_time.timetuple().tm_yday) / 365.0  # Normalized day of year
        ])
        
        # Seasonal features
        season_map = {1: 'winter', 2: 'winter', 3: 'spring', 4: 'spring', 5: 'spring',
                     6: 'summer', 7: 'summer', 8: 'summer', 9: 'fall', 10: 'fall', 11: 'fall', 12: 'winter'}
        current_season = season_map[current_time.month]
        seasonal_boost = timing_profile.seasonal_patterns.get(current_season, 1.0)
        features.append(seasonal_boost)
        
        # Historical performance features
        features.extend([
            content_data.get('historical_performance', 0.5),
            content_data.get('creator_following', 0.0) / 1000000.0,  # Normalized
            content_data.get('brand_recognition', 0.0),
            content_data.get('influencer_boost', 0.0)
        ])
        
        # Pad to feature dimension
        while len(features) < self.feature_dim:
            features.append(0.0)
        
        return features[:self.feature_dim]
    
    def _calculate_optimal_timing(self, content_data: Dict[str, Any],
                                timing_profile: TimingProfile,
                                temporal_results: Dict[str, torch.Tensor],
                                activity_results: Dict[str, torch.Tensor],
                                timezone: str) -> TimingRecommendation:
        """Calculate optimal timing recommendation."""
        
        # Get current time in specified timezone
        current_time = datetime.now(pytz.timezone(timezone))
        
        # Calculate scores for each hour in the next 24 hours
        hour_scores = []
        candidate_times = []
        
        for hour_offset in range(24):
            candidate_time = current_time + timedelta(hours=hour_offset)
            
            # Base engagement score from profile
            base_engagement = timing_profile.hourly_engagement.get(candidate_time.hour, 0.5)
            
            # Day-of-week adjustment
            day_name = candidate_time.strftime('%A')
            day_adjustment = timing_profile.daily_engagement.get(day_name, 1.0)
            
            # Seasonal adjustment
            season_map = {1: 'winter', 2: 'winter', 3: 'spring', 4: 'spring', 5: 'spring',
                         6: 'summer', 7: 'summer', 8: 'summer', 9: 'fall', 10: 'fall', 11: 'fall', 12: 'winter'}
            season = season_map[candidate_time.month]
            seasonal_adjustment = timing_profile.seasonal_patterns.get(season, 1.0)
            
            # Algorithm boost
            algorithm_boost = 1.2 if candidate_time.hour in timing_profile.algorithm_boost_times else 1.0
            
            # Competition level
            competition_level = timing_profile.competition_levels.get(candidate_time.hour, 0.5)
            
            # Content type boost
            content_type = content_data.get('content_type', 'general')
            content_timing = timing_profile.content_type_timing.get(content_type, {})
            content_boost = content_timing.get('boost_multiplier', 1.0) if candidate_time.hour in content_timing.get('peak_hours', []) else 1.0
            
            # Calculate composite score
            composite_score = (
                base_engagement * day_adjustment * seasonal_adjustment * 
                algorithm_boost * content_boost * (1.0 - competition_level * 0.3)
            )
            
            hour_scores.append(composite_score)
            candidate_times.append(candidate_time)
        
        # Find optimal time
        best_score_idx = np.argmax(hour_scores)
        optimal_time = candidate_times[best_score_idx]
        optimal_score = hour_scores[best_score_idx]
        
        # Calculate confidence
        confidence = min(1.0, timing_profile.confidence_score * 
                        (temporal_results['engagement_prediction'].item() + 
                         activity_results['activity_level'].item()) / 2.0)
        
        # Find alternative times (top 3 excluding optimal)
        sorted_indices = np.argsort(hour_scores)[::-1]
        alternative_times = [candidate_times[i] for i in sorted_indices[1:4]]
        
        # Calculate metrics for optimal time
        competition_level = timing_profile.competition_levels.get(optimal_time.hour, 0.5)
        audience_activity = timing_profile.audience_activity_curve[optimal_time.hour]
        algorithm_boost = 1.2 if optimal_time.hour in timing_profile.algorithm_boost_times else 1.0
        
        # Generate reasoning
        reasoning = self._generate_timing_reasoning(
            optimal_time, timing_profile, content_data, optimal_score
        )
        
        return TimingRecommendation(
            platform=timing_profile.platform,
            recommended_time=optimal_time,
            confidence=confidence,
            expected_engagement=optimal_score,
            competition_level=competition_level,
            audience_activity=audience_activity,
            algorithm_boost=algorithm_boost,
            reasoning=reasoning,
            alternative_times=alternative_times,
            optimal_window_minutes=30,  # 30-minute window
            timezone=timezone
        )
    
    def _generate_timing_reasoning(self, optimal_time: datetime,
                                 timing_profile: TimingProfile,
                                 content_data: Dict[str, Any],
                                 optimal_score: float) -> str:
        """Generate human-readable reasoning for timing recommendation."""
        
        reasons = []
        
        # Hour-based reasoning
        if optimal_time.hour in timing_profile.optimal_hours:
            reasons.append(f"Peak engagement hour for {timing_profile.platform.value}")
        
        # Day-based reasoning
        day_name = optimal_time.strftime('%A')
        if day_name in timing_profile.peak_days:
            reasons.append(f"High-engagement day ({day_name})")
        
        # Algorithm boost reasoning
        if optimal_time.hour in timing_profile.algorithm_boost_times:
            reasons.append(f"Algorithm boost period")
        
        # Content type reasoning
        content_type = content_data.get('content_type', 'general')
        if content_type in timing_profile.content_type_timing:
            content_timing = timing_profile.content_type_timing[content_type]
            if optimal_time.hour in content_timing.get('peak_hours', []):
                reasons.append(f"Optimal for {content_type} content")
        
        # Audience activity reasoning
        activity_level = timing_profile.audience_activity_curve[optimal_time.hour]
        if activity_level > 0.8:
            reasons.append("High audience activity period")
        
        # Competition reasoning
        competition_level = timing_profile.competition_levels.get(optimal_time.hour, 0.5)
        if competition_level < 0.5:
            reasons.append("Lower competition window")
        
        # Combine reasoning
        if reasons:
            return f"Recommended based on: {', '.join(reasons)}. Expected engagement: {optimal_score:.2f}"
        else:
            return f"Optimized timing based on platform patterns. Expected engagement: {optimal_score:.2f}"
    
    def analyze_timing_patterns(self, historical_data: List[Dict[str, Any]], 
                              platform: Platform) -> Dict[str, Any]:
        """Analyze timing patterns from historical data."""
        
        if not historical_data:
            return {'status': 'no_data'}
        
        # Group data by time periods
        hourly_performance = defaultdict(list)
        daily_performance = defaultdict(list)
        
        for data_point in historical_data:
            publish_time = datetime.fromisoformat(data_point['publish_time'])
            engagement = data_point.get('engagement_rate', 0.0)
            
            hourly_performance[publish_time.hour].append(engagement)
            daily_performance[publish_time.strftime('%A')].append(engagement)
        
        # Calculate averages
        hourly_avg = {hour: np.mean(engagements) for hour, engagements in hourly_performance.items()}
        daily_avg = {day: np.mean(engagements) for day, engagements in daily_performance.items()}
        
        # Find patterns
        best_hours = sorted(hourly_avg.items(), key=lambda x: x[1], reverse=True)[:5]
        best_days = sorted(daily_avg.items(), key=lambda x: x[1], reverse=True)[:3]
        
        # Calculate pattern strength
        engagement_values = [data['engagement_rate'] for data in historical_data if 'engagement_rate' in data]
        pattern_strength = np.std(engagement_values) / np.mean(engagement_values) if engagement_values else 0
        
        return {
            'platform': platform.value,
            'data_points': len(historical_data),
            'best_hours': [{'hour': hour, 'avg_engagement': avg} for hour, avg in best_hours],
            'best_days': [{'day': day, 'avg_engagement': avg} for day, avg in best_days],
            'hourly_performance': hourly_avg,
            'daily_performance': daily_avg,
            'pattern_strength': pattern_strength,
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    def update_timing_profile(self, platform: Platform, 
                            audience_segment: Optional[AudienceSegment],
                            performance_data: Dict[str, Any]) -> None:
        """Update timing profile based on new performance data."""
        
        profile_key = (platform, audience_segment)
        if profile_key not in self.timing_profiles:
            profile_key = (platform, None)
        
        if profile_key in self.timing_profiles:
            profile = self.timing_profiles[profile_key]
            
            # Update with new data
            publish_time = datetime.fromisoformat(performance_data['publish_time'])
            engagement = performance_data.get('engagement_rate', 0.0)
            
            # Update hourly engagement (exponential moving average)
            current_hour_engagement = profile.hourly_engagement.get(publish_time.hour, 0.5)
            alpha = 0.1  # Learning rate
            profile.hourly_engagement[publish_time.hour] = (
                (1 - alpha) * current_hour_engagement + alpha * engagement
            )
            
            # Update daily engagement
            day_name = publish_time.strftime('%A')
            current_day_engagement = profile.daily_engagement.get(day_name, 1.0)
            profile.daily_engagement[day_name] = (
                (1 - alpha) * current_day_engagement + alpha * engagement
            )
            
            # Update sample size and confidence
            profile.sample_size += 1
            profile.confidence_score = min(1.0, profile.confidence_score + 0.001)
            profile.last_updated = datetime.now()
            
            # Store performance data
            self.timing_data[platform].append(performance_data)
    
    def get_timing_insights(self, platform: Platform,
                           audience_segment: Optional[AudienceSegment] = None) -> Dict[str, Any]:
        """Get timing insights for a platform and audience segment."""
        
        profile_key = (platform, audience_segment)
        if profile_key not in self.timing_profiles:
            profile_key = (platform, None)
        
        if profile_key not in self.timing_profiles:
            return {'platform': platform.value, 'status': 'no_profile'}
        
        profile = self.timing_profiles[profile_key]
        
        # Calculate timing statistics
        peak_hours = sorted(profile.hourly_engagement.items(), key=lambda x: x[1], reverse=True)[:5]
        peak_days = sorted(profile.daily_engagement.items(), key=lambda x: x[1], reverse=True)[:3]
        
        # Calculate seasonal trends
        seasonal_ranking = sorted(profile.seasonal_patterns.items(), key=lambda x: x[1], reverse=True)
        
        return {
            'platform': platform.value,
            'audience_segment': audience_segment.value if audience_segment else None,
            'peak_hours': [{'hour': hour, 'engagement': eng} for hour, eng in peak_hours],
            'peak_days': [{'day': day, 'engagement': eng} for day, eng in peak_days],
            'seasonal_trends': [{'season': season, 'multiplier': mult} for season, mult in seasonal_ranking],
            'algorithm_boost_times': profile.algorithm_boost_times,
            'confidence_score': profile.confidence_score,
            'sample_size': profile.sample_size,
            'last_updated': profile.last_updated.isoformat()
        }
    
    def compare_timing_across_platforms(self, content_data: Dict[str, Any],
                                      target_platforms: List[Platform]) -> Dict[str, Any]:
        """Compare optimal timing across multiple platforms."""
        
        comparisons = {}
        
        for platform in target_platforms:
            timing_recommendation = self.detect_optimal_timing(content_data, platform)
            
            comparisons[platform.value] = {
                'recommended_time': timing_recommendation.recommended_time.isoformat(),
                'expected_engagement': timing_recommendation.expected_engagement,
                'confidence': timing_recommendation.confidence,
                'competition_level': timing_recommendation.competition_level,
                'reasoning': timing_recommendation.reasoning
            }
        
        # Rank platforms by expected engagement
        ranked_platforms = sorted(
            comparisons.items(),
            key=lambda x: x[1]['expected_engagement'],
            reverse=True
        )
        
        return {
            'content_analysis': content_data.get('content_type', 'general'),
            'platform_comparisons': comparisons,
            'best_platform': ranked_platforms[0][0] if ranked_platforms else None,
            'platform_rankings': [p[0] for p in ranked_platforms],
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for optimal timing detector."""
        
        # Extract batch data
        temporal_sequences = batch['temporal_sequences'].to(self.device)
        engagement_labels = batch['engagement_labels'].to(self.device)
        time_window_labels = batch['time_window_labels'].to(self.device)
        
        # Forward pass
        temporal_outputs = self.temporal_network(temporal_sequences)
        
        # Calculate losses
        engagement_loss = F.mse_loss(temporal_outputs['engagement_prediction'], engagement_labels)
        time_window_loss = F.cross_entropy(temporal_outputs['time_window_probabilities'], time_window_labels)
        
        total_loss = engagement_loss + time_window_loss
        
        # Backward pass
        total_loss.backward()
        
        return {
            'total_loss': total_loss.item(),
            'engagement_loss': engagement_loss.item(),
            'time_window_loss': time_window_loss.item()
        }
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for optimal timing detector."""
        return self.train_step(batch)