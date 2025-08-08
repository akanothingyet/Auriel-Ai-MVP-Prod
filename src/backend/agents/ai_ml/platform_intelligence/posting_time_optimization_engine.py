"""
Posting Time Optimization Engine
================================

Advanced system for optimizing content posting times to maximize engagement through:
- Audience activity pattern learning
- Geographic time zone optimization  
- Platform-specific timing analysis
- Event-based timing optimization
- Competition analysis for posting slots

This is the core engine for Checkpoint 5.3 of the Auriel AI MVP.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta, timezone
import pytz
import logging
from collections import defaultdict
import json
from scipy import stats
import holidays

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from .optimal_timing_detector import Platform, TimingRecommendation, TimingProfile, AudienceSegment

logger = logging.getLogger(__name__)


class EngagementPattern(Enum):
    """Types of engagement patterns."""
    MORNING_PEAK = "morning_peak"
    LUNCH_PEAK = "lunch_peak"
    EVENING_PEAK = "evening_peak"
    WEEKEND_WARRIOR = "weekend_warrior" 
    NIGHT_OWL = "night_owl"
    BUSINESS_HOURS = "business_hours"
    GLOBAL_24_7 = "global_24_7"
    EVENT_DRIVEN = "event_driven"


class CompetitionLevel(Enum):
    """Competition levels for posting slots."""
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"
    SATURATED = "saturated"


@dataclass
class AudienceActivityData:
    """Audience activity data for pattern learning."""
    user_id: str
    platform: Platform
    timestamp: datetime
    engagement_level: float  # 0.0 to 1.0
    content_type: str
    geographic_location: str
    timezone: str
    device_type: str
    session_duration: float
    interaction_type: str  # view, like, share, comment
    demographic_segment: Optional[str] = None
    weather_condition: Optional[str] = None
    local_events: List[str] = field(default_factory=list)


@dataclass
class GeographicTimingProfile:
    """Geographic-specific timing profile."""
    region: str
    country: str
    timezone: str
    population: int
    primary_languages: List[str]
    cultural_events: List[str]
    optimal_hours_local: List[int]
    peak_days_local: List[str]
    seasonal_adjustments: Dict[str, float]
    competition_by_hour: Dict[int, float]
    audience_activity_curve: List[float]  # 24-hour curve
    confidence_score: float
    last_updated: datetime


@dataclass 
class EventTimingOpportunity:
    """Event-based timing opportunity."""
    event_name: str
    event_type: str  # holiday, trending, breaking_news, cultural
    start_time: datetime
    end_time: datetime
    geographic_scope: str  # global, national, regional, local
    relevance_score: float
    competition_multiplier: float
    engagement_boost_potential: float
    target_platforms: List[Platform]
    recommended_posting_offset: timedelta  # before/during/after event
    content_themes: List[str]
    audience_segments: List[str]


@dataclass
class PostingTimeRecommendation:
    """Comprehensive posting time recommendation."""
    platform: Platform
    recommended_time: datetime
    confidence: float
    expected_engagement_boost: float  # percentage increase
    reasoning: List[str]
    geographic_breakdown: Dict[str, Dict[str, Any]]
    competition_analysis: Dict[str, Any]
    event_opportunities: List[EventTimingOpportunity]
    alternative_times: List[Tuple[datetime, float, str]]  # time, score, reason
    optimal_content_types: List[str]
    audience_segments_active: List[str]
    risk_factors: List[str]
    success_probability: float
    
    
class AudienceActivityLearner(nn.Module):
    """Neural network for learning audience activity patterns."""
    
    def __init__(self, feature_dim: int = 256, num_timezones: int = 50):
        super().__init__()
        self.feature_dim = feature_dim
        self.num_timezones = num_timezones
        
        # Temporal embedding layers
        self.hour_embedding = nn.Embedding(24, 32)
        self.day_embedding = nn.Embedding(7, 16)
        self.month_embedding = nn.Embedding(12, 16)
        self.timezone_embedding = nn.Embedding(num_timezones, 32)
        
        # Geographic embeddings
        self.country_embedding = nn.Embedding(200, 32)  # Support for 200 countries
        self.region_embedding = nn.Embedding(500, 16)   # Support for 500 regions
        
        # Content type embeddings
        self.content_type_embedding = nn.Embedding(50, 16)  # 50 content types
        self.platform_embedding = nn.Embedding(len(Platform), 16)
        
        # Demographic embeddings
        self.age_group_embedding = nn.Embedding(10, 8)
        self.device_embedding = nn.Embedding(10, 8)
        
        # LSTM for temporal sequence modeling
        self.temporal_lstm = nn.LSTM(
            input_size=feature_dim + 192,  # feature_dim + all embeddings
            hidden_size=256,
            num_layers=3,
            batch_first=True,
            dropout=0.2,
            bidirectional=True
        )
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(
            embed_dim=512,  # bidirectional LSTM output
            num_heads=8,
            dropout=0.1
        )
        
        # Activity prediction heads
        self.activity_predictor = nn.Sequential(
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Engagement pattern classifier
        self.pattern_classifier = nn.Sequential(
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, len(EngagementPattern)),
            nn.Softmax(dim=-1)
        )
        
        # Peak time predictor
        self.peak_predictor = nn.Sequential(
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 24),  # 24 hours
            nn.Softmax(dim=-1)
        )
        
    def forward(self, batch_data: Dict[str, torch.Tensor]) -> Dict[str, torch.Tensor]:
        """Forward pass for audience activity learning."""
        
        # Extract embeddings
        hour_emb = self.hour_embedding(batch_data['hour'])
        day_emb = self.day_embedding(batch_data['day_of_week'])
        month_emb = self.month_embedding(batch_data['month'])
        timezone_emb = self.timezone_embedding(batch_data['timezone_id'])
        country_emb = self.country_embedding(batch_data['country_id'])
        region_emb = self.region_embedding(batch_data['region_id'])
        content_emb = self.content_type_embedding(batch_data['content_type_id'])
        platform_emb = self.platform_embedding(batch_data['platform_id'])
        age_emb = self.age_group_embedding(batch_data['age_group'])
        device_emb = self.device_embedding(batch_data['device_type'])
        
        # Combine all embeddings
        temporal_features = torch.cat([
            batch_data['features'],
            hour_emb, day_emb, month_emb, timezone_emb,
            country_emb, region_emb, content_emb, platform_emb,
            age_emb, device_emb
        ], dim=-1)
        
        # LSTM processing
        lstm_out, _ = self.temporal_lstm(temporal_features)
        
        # Attention mechanism
        attended_out, attention_weights = self.attention(lstm_out, lstm_out, lstm_out)
        
        # Pool sequence
        pooled_features = attended_out.mean(dim=1)
        
        # Predictions
        activity_level = self.activity_predictor(pooled_features)
        engagement_pattern = self.pattern_classifier(pooled_features)
        peak_times = self.peak_predictor(pooled_features)
        
        return {
            'activity_level': activity_level,
            'engagement_pattern': engagement_pattern,
            'peak_times': peak_times,
            'attention_weights': attention_weights,
            'learned_features': pooled_features
        }


class CompetitionAnalyzer(nn.Module):
    """Analyzes competition levels for posting slots."""
    
    def __init__(self, feature_dim: int = 256):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Competition feature extractor
        self.feature_extractor = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.BatchNorm1d(128),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU()
        )
        
        # Competition level classifier
        self.competition_classifier = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, len(CompetitionLevel)),
            nn.Softmax(dim=-1)
        )
        
        # Saturation detector
        self.saturation_detector = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Optimal slot finder
        self.slot_optimizer = nn.Sequential(
            nn.Linear(64, 128),
            nn.ReLU(),
            nn.Linear(128, 256),
            nn.ReLU(),
            nn.Linear(256, 24),  # 24 hours
            nn.Softmax(dim=-1)
        )
        
    def forward(self, competition_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze competition for posting slots."""
        
        # Extract features
        features = self.feature_extractor(competition_features)
        
        # Competition analysis
        competition_level = self.competition_classifier(features)
        saturation_level = self.saturation_detector(features)
        optimal_slots = self.slot_optimizer(features)
        
        return {
            'competition_level': competition_level,
            'saturation_level': saturation_level,
            'optimal_slots': optimal_slots,
            'competition_features': features
        }


class PostingTimeOptimizationEngine(BaseModel):
    """Main posting time optimization engine."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
            
        super().__init__(config, **kwargs)
        
        # Configuration
        self.feature_dim = config.custom_params.get('feature_dim', 256)
        self.prediction_horizon_hours = config.custom_params.get('prediction_horizon_hours', 48)
        self.learning_rate = config.custom_params.get('learning_rate', 1e-4)
        
        # Build models
        self.audience_learner = AudienceActivityLearner(self.feature_dim)
        self.competition_analyzer = CompetitionAnalyzer(self.feature_dim)
        
        # Geographic timing profiles
        self.geographic_profiles: Dict[str, GeographicTimingProfile] = {}
        
        # Event calendar and opportunities
        self.event_calendar: List[EventTimingOpportunity] = []
        self.holiday_calendars = {}  # Country-specific holiday calendars
        
        # Audience activity data storage
        self.audience_activity_data: List[AudienceActivityData] = []
        
        # Learned patterns storage
        self.learned_patterns: Dict[str, Any] = defaultdict(dict)
        
        # Performance tracking
        self.recommendation_performance: Dict[str, List[float]] = defaultdict(list)
        
        # Initialize
        self._initialize_geographic_profiles()
        self._initialize_holiday_calendars()
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="PostingTimeOptimizationEngine",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Comprehensive posting time optimization system",
            input_shape=(256,),
            output_dim=256,
            feature_dim=256,
            hidden_dims=[512, 256, 128],
            dropout_rate=0.2,
            custom_params={
                'feature_dim': 256,
                'prediction_horizon_hours': 48,
                'learning_rate': 1e-4,
                'confidence_threshold': 0.75,
                'min_audience_activity': 0.3,
                'max_competition_level': 0.8,
                'geographic_weight': 0.3,
                'temporal_weight': 0.4,
                'competition_weight': 0.2,
                'event_weight': 0.1
            }
        )
    
    def _initialize_geographic_profiles(self) -> None:
        """Initialize geographic timing profiles for major regions."""
        
        # Major geographic regions with different timing patterns
        regions = [
            {
                'region': 'North America - East Coast',
                'country': 'United States',
                'timezone': 'US/Eastern',
                'population': 120000000,
                'primary_languages': ['English'],
                'optimal_hours_local': [7, 8, 12, 17, 18, 19, 20],
                'peak_days_local': ['Tuesday', 'Wednesday', 'Thursday']
            },
            {
                'region': 'North America - West Coast', 
                'country': 'United States',
                'timezone': 'US/Pacific',
                'population': 50000000,
                'primary_languages': ['English', 'Spanish'],
                'optimal_hours_local': [8, 9, 12, 18, 19, 20, 21],
                'peak_days_local': ['Wednesday', 'Thursday', 'Friday']
            },
            {
                'region': 'Europe - Western',
                'country': 'United Kingdom',
                'timezone': 'Europe/London',
                'population': 200000000,
                'primary_languages': ['English', 'French', 'German'],
                'optimal_hours_local': [8, 9, 12, 13, 17, 18, 19],
                'peak_days_local': ['Tuesday', 'Wednesday', 'Thursday']
            },
            {
                'region': 'Asia - East',
                'country': 'Japan',
                'timezone': 'Asia/Tokyo',
                'population': 400000000,
                'primary_languages': ['Japanese', 'Korean', 'Chinese'],
                'optimal_hours_local': [7, 8, 12, 18, 19, 20, 21, 22],
                'peak_days_local': ['Monday', 'Tuesday', 'Wednesday', 'Sunday']
            },
            {
                'region': 'Australia - Eastern',
                'country': 'Australia',
                'timezone': 'Australia/Sydney',
                'population': 15000000,
                'primary_languages': ['English'],
                'optimal_hours_local': [7, 8, 9, 17, 18, 19, 20],
                'peak_days_local': ['Tuesday', 'Wednesday', 'Thursday', 'Sunday']
            }
        ]
        
        for region_data in regions:
            profile = GeographicTimingProfile(
                region=region_data['region'],
                country=region_data['country'],
                timezone=region_data['timezone'],
                population=region_data['population'],
                primary_languages=region_data['primary_languages'],
                cultural_events=[],
                optimal_hours_local=region_data['optimal_hours_local'],
                peak_days_local=region_data['peak_days_local'],
                seasonal_adjustments={
                    'spring': 1.1, 'summer': 1.2, 'fall': 1.0, 'winter': 0.9
                },
                competition_by_hour={
                    hour: 0.5 + 0.3 * np.sin((hour - 6) * np.pi / 12) 
                    for hour in range(24)
                },
                audience_activity_curve=[
                    0.2 + 0.8 * max(0, np.sin((hour - 6) * np.pi / 12))
                    for hour in range(24)
                ],
                confidence_score=0.7,
                last_updated=datetime.now()
            )
            
            self.geographic_profiles[region_data['region']] = profile
    
    def _initialize_holiday_calendars(self) -> None:
        """Initialize holiday calendars for major countries."""
        countries = ['US', 'GB', 'CA', 'AU', 'DE', 'FR', 'JP', 'BR', 'IN']
        
        for country in countries:
            try:
                self.holiday_calendars[country] = holidays.country_holidays(country)
            except Exception as e:
                logger.warning(f"Could not initialize holidays for {country}: {e}")
                self.holiday_calendars[country] = {}
    
    def learn_audience_activity_patterns(self, activity_data: List[AudienceActivityData]) -> Dict[str, Any]:
        """Learn audience activity patterns from historical data."""
        
        if not activity_data:
            return {'status': 'no_data'}
        
        # Store data
        self.audience_activity_data.extend(activity_data)
        
        # Convert to training format
        training_data = self._prepare_training_data(activity_data)
        
        # Train audience learner
        self.train()
        training_losses = []
        
        for epoch in range(10):  # Quick training for demo
            batch_data = self._create_batch(training_data)
            
            # Forward pass
            outputs = self.audience_learner(batch_data)
            
            # Calculate losses
            activity_loss = F.mse_loss(
                outputs['activity_level'].squeeze(),
                batch_data['target_activity']
            )
            
            pattern_loss = F.cross_entropy(
                outputs['engagement_pattern'],
                batch_data['target_pattern']
            )
            
            total_loss = activity_loss + pattern_loss
            training_losses.append(total_loss.item())
            
            # Backward pass (simulated)
            # In real implementation, would include optimizer.step()
        
        # Extract learned patterns
        learned_insights = self._extract_learned_patterns(training_data, activity_data)
        
        # Update learned patterns
        for platform in Platform:
            if platform.value not in self.learned_patterns:
                self.learned_patterns[platform.value] = {}
            
            platform_data = [d for d in activity_data if d.platform == platform]
            if platform_data:
                self.learned_patterns[platform.value].update(
                    self._analyze_platform_patterns(platform_data)
                )
        
        return {
            'status': 'learned',
            'data_points': len(activity_data),
            'training_epochs': 10,
            'final_loss': training_losses[-1] if training_losses else 0,
            'learned_insights': learned_insights,
            'updated_patterns': list(self.learned_patterns.keys())
        }
    
    def _prepare_training_data(self, activity_data: List[AudienceActivityData]) -> Dict[str, List]:
        """Prepare training data for the audience learner."""
        
        training_data = {
            'features': [],
            'hour': [],
            'day_of_week': [],
            'month': [],
            'timezone_id': [],
            'country_id': [],
            'region_id': [],
            'content_type_id': [],
            'platform_id': [],
            'age_group': [],
            'device_type': [],
            'target_activity': [],
            'target_pattern': []
        }
        
        # Create mapping dictionaries
        timezone_map = {tz: i for i, tz in enumerate(set(d.timezone for d in activity_data))}
        country_map = {c: i for i, c in enumerate(set(d.geographic_location.split(',')[0] if ',' in d.geographic_location else d.geographic_location for d in activity_data))}
        
        for data_point in activity_data:
            # Basic temporal features
            training_data['hour'].append(data_point.timestamp.hour)
            training_data['day_of_week'].append(data_point.timestamp.weekday())
            training_data['month'].append(data_point.timestamp.month - 1)
            
            # Geographic features
            training_data['timezone_id'].append(timezone_map.get(data_point.timezone, 0))
            country = data_point.geographic_location.split(',')[0] if ',' in data_point.geographic_location else data_point.geographic_location
            training_data['country_id'].append(country_map.get(country, 0))
            training_data['region_id'].append(hash(data_point.geographic_location) % 500)
            
            # Content and platform features
            training_data['content_type_id'].append(hash(data_point.content_type) % 50)
            training_data['platform_id'].append(list(Platform).index(data_point.platform))
            
            # Demographic features (simulated)
            training_data['age_group'].append(5)  # Default middle age group
            training_data['device_type'].append(hash(data_point.device_type) % 10)
            
            # Create feature vector
            features = [
                data_point.engagement_level,
                data_point.session_duration / 3600.0,  # Normalize to hours
                len(data_point.local_events),
                1.0 if data_point.weather_condition else 0.0
            ]
            
            # Pad to feature_dim
            while len(features) < self.feature_dim:
                features.append(0.0)
            training_data['features'].append(features[:self.feature_dim])
            
            # Targets
            training_data['target_activity'].append(data_point.engagement_level)
            training_data['target_pattern'].append(0)  # Default pattern
        
        return training_data
    
    def _create_batch(self, training_data: Dict[str, List]) -> Dict[str, torch.Tensor]:
        """Create a batch tensor from training data."""
        
        batch = {}
        for key, values in training_data.items():
            if key == 'features':
                batch[key] = torch.tensor(values, dtype=torch.float32, device=self.device)
            else:
                batch[key] = torch.tensor(values, dtype=torch.long, device=self.device)
        
        # Add sequence dimension (simulate sequence of length 1 for demo)
        for key in batch:
            batch[key] = batch[key].unsqueeze(1)
        
        return batch
    
    def _extract_learned_patterns(self, training_data: Dict[str, List], 
                                activity_data: List[AudienceActivityData]) -> Dict[str, Any]:
        """Extract learned patterns from training data."""
        
        # Analyze temporal patterns
        hourly_activity = defaultdict(list)
        daily_activity = defaultdict(list)
        
        for data_point in activity_data:
            hourly_activity[data_point.timestamp.hour].append(data_point.engagement_level)
            daily_activity[data_point.timestamp.strftime('%A')].append(data_point.engagement_level)
        
        # Calculate averages
        hourly_avg = {hour: np.mean(activities) for hour, activities in hourly_activity.items()}
        daily_avg = {day: np.mean(activities) for day, activities in daily_activity.items()}
        
        # Find peak times
        peak_hours = sorted(hourly_avg.items(), key=lambda x: x[1], reverse=True)[:5]
        peak_days = sorted(daily_avg.items(), key=lambda x: x[1], reverse=True)[:3]
        
        return {
            'peak_hours': [{'hour': h, 'activity': a} for h, a in peak_hours],
            'peak_days': [{'day': d, 'activity': a} for d, a in peak_days],
            'hourly_patterns': hourly_avg,
            'daily_patterns': daily_avg,
            'total_data_points': len(activity_data),
            'unique_users': len(set(d.user_id for d in activity_data)),
            'platforms_analyzed': list(set(d.platform.value for d in activity_data))
        }
    
    def _analyze_platform_patterns(self, platform_data: List[AudienceActivityData]) -> Dict[str, Any]:
        """Analyze patterns for a specific platform."""
        
        if not platform_data:
            return {}
        
        # Geographic distribution
        locations = [d.geographic_location for d in platform_data]
        location_counts = {loc: locations.count(loc) for loc in set(locations)}
        
        # Content type preferences
        content_types = [d.content_type for d in platform_data]
        content_counts = {ct: content_types.count(ct) for ct in set(content_types)}
        
        # Engagement levels by time
        time_engagement = defaultdict(list)
        for data_point in platform_data:
            time_engagement[data_point.timestamp.hour].append(data_point.engagement_level)
        
        avg_engagement_by_hour = {
            hour: np.mean(engagements) 
            for hour, engagements in time_engagement.items()
        }
        
        return {
            'geographic_distribution': location_counts,
            'content_preferences': content_counts,
            'engagement_by_hour': avg_engagement_by_hour,
            'sample_size': len(platform_data),
            'avg_engagement': np.mean([d.engagement_level for d in platform_data]),
            'last_updated': datetime.now().isoformat()
        }
    
    def optimize_posting_time(self, content_data: Dict[str, Any],
                            target_platforms: List[Platform],
                            target_geographic_regions: List[str] = None,
                            content_urgency: float = 0.5) -> Dict[str, PostingTimeRecommendation]:
        """Optimize posting times across platforms and regions."""
        
        recommendations = {}
        
        for platform in target_platforms:
            recommendation = self._optimize_single_platform_timing(
                content_data, platform, target_geographic_regions, content_urgency
            )
            recommendations[platform.value] = recommendation
        
        return recommendations
    
    def _optimize_single_platform_timing(self, content_data: Dict[str, Any],
                                       platform: Platform,
                                       target_regions: List[str] = None,
                                       content_urgency: float = 0.5) -> PostingTimeRecommendation:
        """Optimize posting time for a single platform."""
        
        current_time = datetime.now(timezone.utc)
        
        # Get relevant geographic profiles
        if target_regions:
            relevant_profiles = {
                region: profile for region, profile in self.geographic_profiles.items()
                if region in target_regions
            }
        else:
            relevant_profiles = self.geographic_profiles
        
        # Analyze time slots over next 48 hours
        candidate_times = []
        for hour_offset in range(self.prediction_horizon_hours):
            candidate_time = current_time + timedelta(hours=hour_offset)
            
            # Analyze this time slot
            slot_analysis = self._analyze_time_slot(
                candidate_time, platform, relevant_profiles, content_data, content_urgency
            )
            
            candidate_times.append((candidate_time, slot_analysis))
        
        # Find optimal time
        best_time, best_analysis = max(candidate_times, key=lambda x: x[1]['composite_score'])
        
        # Generate alternatives (top 3 excluding best)
        sorted_candidates = sorted(candidate_times, key=lambda x: x[1]['composite_score'], reverse=True)
        alternatives = [
            (time, analysis['composite_score'], analysis['primary_reason'])
            for time, analysis in sorted_candidates[1:4]
        ]
        
        # Detect event opportunities
        event_opportunities = self._detect_event_opportunities(
            best_time, platform, content_data
        )
        
        # Generate comprehensive recommendation
        return PostingTimeRecommendation(
            platform=platform,
            recommended_time=best_time,
            confidence=best_analysis['confidence'],
            expected_engagement_boost=best_analysis['expected_boost'],
            reasoning=best_analysis['reasoning'],
            geographic_breakdown=best_analysis['geographic_breakdown'],
            competition_analysis=best_analysis['competition_analysis'],
            event_opportunities=event_opportunities,
            alternative_times=alternatives,
            optimal_content_types=best_analysis['optimal_content_types'],
            audience_segments_active=best_analysis['active_segments'],
            risk_factors=best_analysis['risk_factors'],
            success_probability=best_analysis['success_probability']
        )
    
    def _analyze_time_slot(self, target_time: datetime, platform: Platform,
                          geographic_profiles: Dict[str, GeographicTimingProfile],
                          content_data: Dict[str, Any],
                          content_urgency: float) -> Dict[str, Any]:
        """Analyze a specific time slot for posting optimization."""
        
        geographic_scores = {}
        total_audience = 0
        weighted_score = 0.0
        
        # Analyze each geographic region
        for region, profile in geographic_profiles.items():
            # Convert to local time
            local_tz = pytz.timezone(profile.timezone)
            local_time = target_time.astimezone(local_tz)
            
            # Base engagement score from profile
            base_engagement = profile.audience_activity_curve[local_time.hour]
            
            # Day-of-week adjustment
            day_name = local_time.strftime('%A')
            day_boost = 1.2 if day_name in profile.peak_days_local else 1.0
            
            # Hour optimization
            hour_boost = 1.3 if local_time.hour in profile.optimal_hours_local else 1.0
            
            # Seasonal adjustment
            month = local_time.month
            if month in [3, 4, 5]:
                seasonal_mult = profile.seasonal_adjustments.get('spring', 1.0)
            elif month in [6, 7, 8]:
                seasonal_mult = profile.seasonal_adjustments.get('summer', 1.0)
            elif month in [9, 10, 11]:
                seasonal_mult = profile.seasonal_adjustments.get('fall', 1.0)
            else:
                seasonal_mult = profile.seasonal_adjustments.get('winter', 1.0)
            
            # Competition adjustment
            competition_level = profile.competition_by_hour.get(local_time.hour, 0.5)
            competition_penalty = 1.0 - (competition_level * 0.3)
            
            # Holiday boost
            country_holidays = self.holiday_calendars.get(profile.country[:2], {})
            holiday_boost = 1.5 if local_time.date() in country_holidays else 1.0
            
            # Calculate regional score
            regional_score = (
                base_engagement * day_boost * hour_boost * 
                seasonal_mult * competition_penalty * holiday_boost
            )
            
            # Weight by population
            weighted_score += regional_score * profile.population
            total_audience += profile.population
            
            geographic_scores[region] = {
                'local_time': local_time.isoformat(),
                'base_engagement': base_engagement,
                'day_boost': day_boost,
                'hour_boost': hour_boost,
                'seasonal_multiplier': seasonal_mult,
                'competition_penalty': competition_penalty,
                'holiday_boost': holiday_boost,
                'final_score': regional_score,
                'audience_size': profile.population
            }
        
        # Calculate composite score
        if total_audience > 0:
            composite_score = weighted_score / total_audience
        else:
            composite_score = 0.5
        
        # Content-specific adjustments
        content_type = content_data.get('content_type', 'general')
        content_boost = self._get_content_timing_boost(content_type, target_time, platform)
        composite_score *= content_boost
        
        # Urgency adjustment
        urgency_boost = 1.0 + (content_urgency * 0.2)
        composite_score *= urgency_boost
        
        # Generate reasoning
        reasoning = self._generate_timing_reasoning(target_time, geographic_scores, platform)
        
        # Determine confidence (based on data quality and consensus)
        confidence = min(1.0, np.mean([profile.confidence_score for profile in geographic_profiles.values()]))
        
        # Calculate expected engagement boost percentage
        expected_boost = max(0, (composite_score - 0.5) * 40)  # Up to 40% boost
        
        # Generate risk factors
        risk_factors = self._identify_risk_factors(target_time, platform, geographic_scores)
        
        return {
            'composite_score': composite_score,
            'confidence': confidence,
            'expected_boost': expected_boost,
            'reasoning': reasoning,
            'geographic_breakdown': geographic_scores,
            'competition_analysis': {
                'avg_competition': np.mean([score['competition_penalty'] for score in geographic_scores.values()]),
                'peak_competition_regions': [
                    region for region, score in geographic_scores.items()
                    if score['competition_penalty'] < 0.8
                ]
            },
            'optimal_content_types': [content_type],
            'active_segments': ['general'],
            'risk_factors': risk_factors,
            'success_probability': min(1.0, composite_score * confidence),
            'primary_reason': reasoning[0] if reasoning else "Standard timing optimization"
        }
    
    def _get_content_timing_boost(self, content_type: str, target_time: datetime, 
                                platform: Platform) -> float:
        """Get content-specific timing boost."""
        
        # Platform-specific content timing preferences
        timing_preferences = {
            'tiktok': {
                'dance': {'peak_hours': [15, 16, 17, 18, 19, 20], 'boost': 1.3},
                'comedy': {'peak_hours': [18, 19, 20, 21, 22], 'boost': 1.2},
                'educational': {'peak_hours': [9, 10, 11, 19, 20], 'boost': 1.1}
            },
            'youtube': {
                'tutorial': {'peak_hours': [10, 11, 14, 15, 19, 20], 'boost': 1.2},
                'entertainment': {'peak_hours': [18, 19, 20, 21, 22], 'boost': 1.2},
                'gaming': {'peak_hours': [16, 17, 18, 19, 20, 21], 'boost': 1.3}
            },
            'instagram': {
                'lifestyle': {'peak_hours': [8, 11, 12, 18, 19], 'boost': 1.2},
                'fashion': {'peak_hours': [11, 12, 13, 17, 18], 'boost': 1.3},
                'food': {'peak_hours': [12, 13, 18, 19, 20], 'boost': 1.1}
            }
        }
        
        platform_key = platform.value.lower()
        if platform_key in timing_preferences:
            content_prefs = timing_preferences[platform_key].get(content_type.lower(), {})
            if target_time.hour in content_prefs.get('peak_hours', []):
                return content_prefs.get('boost', 1.0)
        
        return 1.0
    
    def _generate_timing_reasoning(self, target_time: datetime,
                                 geographic_scores: Dict[str, Dict[str, Any]],
                                 platform: Platform) -> List[str]:
        """Generate human-readable reasoning for timing recommendation."""
        
        reasoning = []
        
        # Geographic reasoning
        best_regions = sorted(
            geographic_scores.items(),
            key=lambda x: x[1]['final_score'],
            reverse=True
        )[:2]
        
        if best_regions:
            for region, score in best_regions:
                if score['hour_boost'] > 1.0:
                    reasoning.append(f"Peak engagement hour in {region}")
                if score['day_boost'] > 1.0:
                    reasoning.append(f"High-activity day in {region}")
                if score['holiday_boost'] > 1.0:
                    reasoning.append(f"Holiday boost in {region}")
        
        # Competition reasoning
        low_competition_regions = [
            region for region, score in geographic_scores.items()
            if score['competition_penalty'] > 0.8
        ]
        if low_competition_regions:
            reasoning.append(f"Lower competition in {', '.join(low_competition_regions[:2])}")
        
        # Platform-specific reasoning
        reasoning.append(f"Optimized for {platform.value} algorithm patterns")
        
        return reasoning
    
    def _identify_risk_factors(self, target_time: datetime, platform: Platform,
                             geographic_scores: Dict[str, Dict[str, Any]]) -> List[str]:
        """Identify potential risk factors for the timing recommendation."""
        
        risk_factors = []
        
        # High competition risk
        high_competition_regions = [
            region for region, score in geographic_scores.items()
            if score['competition_penalty'] < 0.7
        ]
        if high_competition_regions:
            risk_factors.append(f"High competition in {', '.join(high_competition_regions)}")
        
        # Weekend posting risk (for B2B content)
        if target_time.weekday() in [5, 6]:  # Saturday, Sunday
            risk_factors.append("Weekend posting may reduce B2B engagement")
        
        # Off-hours risk
        if target_time.hour < 6 or target_time.hour > 23:
            risk_factors.append("Off-peak hours may limit audience reach")
        
        # Low overall engagement risk
        avg_engagement = np.mean([score['base_engagement'] for score in geographic_scores.values()])
        if avg_engagement < 0.4:
            risk_factors.append("Below-average audience activity period")
        
        return risk_factors
    
    def _detect_event_opportunities(self, target_time: datetime, platform: Platform,
                                  content_data: Dict[str, Any]) -> List[EventTimingOpportunity]:
        """Detect event-based timing opportunities."""
        
        opportunities = []
        
        # Check holidays in next 7 days
        for country, holiday_calendar in self.holiday_calendars.items():
            for days_ahead in range(7):
                check_date = (target_time + timedelta(days=days_ahead)).date()
                if check_date in holiday_calendar:
                    holiday_name = holiday_calendar[check_date]
                    
                    # Create event opportunity
                    opportunity = EventTimingOpportunity(
                        event_name=holiday_name,
                        event_type='holiday',
                        start_time=datetime.combine(check_date, datetime.min.time()),
                        end_time=datetime.combine(check_date, datetime.max.time()),
                        geographic_scope='national',
                        relevance_score=0.8,
                        competition_multiplier=1.5,  # Higher competition during holidays
                        engagement_boost_potential=1.3,
                        target_platforms=[platform],
                        recommended_posting_offset=timedelta(hours=-2),  # Post 2 hours before
                        content_themes=[holiday_name.lower(), 'celebration', 'festive'],
                        audience_segments=['general']
                    )
                    opportunities.append(opportunity)
        
        # Simulate trending events (in real implementation, would fetch from APIs)
        if target_time.hour in [18, 19, 20]:  # Prime time
            trending_opportunity = EventTimingOpportunity(
                event_name="Prime Time Engagement",
                event_type='trending',
                start_time=target_time,
                end_time=target_time + timedelta(hours=3),
                geographic_scope='global',
                relevance_score=0.9,
                competition_multiplier=1.8,
                engagement_boost_potential=1.2,
                target_platforms=[platform],
                recommended_posting_offset=timedelta(minutes=15),
                content_themes=['trending', 'viral', 'entertainment'],
                audience_segments=['gen_z', 'millennial']
            )
            opportunities.append(trending_opportunity)
        
        return opportunities
    
    def get_global_audience_activity_heatmap(self, platform: Platform,
                                           days_ahead: int = 7) -> Dict[str, Any]:
        """Generate global audience activity heatmap."""
        
        heatmap_data = {}
        
        for region, profile in self.geographic_profiles.items():
            region_data = {
                'timezone': profile.timezone,
                'population': profile.population,
                'activity_by_hour': {},
                'peak_hours': profile.optimal_hours_local,
                'peak_days': profile.peak_days_local
            }
            
            # Generate hourly activity for next week
            for hour in range(24):
                base_activity = profile.audience_activity_curve[hour]
                competition = profile.competition_by_hour.get(hour, 0.5)
                adjusted_activity = base_activity * (1.0 - competition * 0.2)
                region_data['activity_by_hour'][hour] = adjusted_activity
            
            heatmap_data[region] = region_data
        
        # Global summary
        global_summary = {
            'total_coverage_population': sum(p.population for p in self.geographic_profiles.values()),
            'regions_covered': len(self.geographic_profiles),
            'global_peak_hours': self._calculate_global_peak_hours(),
            'platform': platform.value,
            'generated_at': datetime.now().isoformat()
        }
        
        return {
            'global_summary': global_summary,
            'regional_breakdown': heatmap_data,
            'visualization_data': self._generate_visualization_data(heatmap_data)
        }
    
    def _calculate_global_peak_hours(self) -> List[int]:
        """Calculate global peak hours across all regions."""
        
        global_activity = defaultdict(float)
        
        for profile in self.geographic_profiles.values():
            weight = profile.population / 1000000  # Weight by millions
            for hour in range(24):
                global_activity[hour] += profile.audience_activity_curve[hour] * weight
        
        # Normalize and find peaks
        max_activity = max(global_activity.values())
        normalized_activity = {h: a / max_activity for h, a in global_activity.items()}
        
        # Find hours with activity > 80% of maximum
        peak_hours = [hour for hour, activity in normalized_activity.items() if activity > 0.8]
        
        return sorted(peak_hours)
    
    def _generate_visualization_data(self, heatmap_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate data formatted for visualization."""
        
        # Create 24x7 grid (hours x days)
        visualization_grid = []
        
        for hour in range(24):
            hour_data = []
            for day in range(7):  # Week days
                # Aggregate activity across regions for this hour
                total_activity = 0
                total_population = 0
                
                for region, data in heatmap_data.items():
                    activity = data['activity_by_hour'].get(hour, 0)
                    population = data['population']
                    total_activity += activity * population
                    total_population += population
                
                normalized_activity = total_activity / total_population if total_population > 0 else 0
                hour_data.append(normalized_activity)
            
            visualization_grid.append(hour_data)
        
        return {
            'heatmap_grid': visualization_grid,
            'hour_labels': [f"{h:02d}:00" for h in range(24)],
            'day_labels': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            'color_scale': {
                'min': 0.0,
                'max': 1.0,
                'colors': ['#0D1B2A', '#415A77', '#778DA9', '#E0E1DD']
            }
        }
    
    def track_recommendation_performance(self, platform: Platform,
                                      recommended_time: datetime,
                                      actual_engagement: float,
                                      expected_engagement: float) -> None:
        """Track performance of timing recommendations."""
        
        performance_ratio = actual_engagement / max(expected_engagement, 0.1)
        self.recommendation_performance[platform.value].append(performance_ratio)
        
        # Update geographic profiles if significant deviation
        if performance_ratio < 0.7:  # Underperformed
            logger.info(f"Timing recommendation underperformed for {platform.value} at {recommended_time}")
            # In real implementation, would adjust geographic profiles
    
    def get_optimization_insights(self, platform: Platform) -> Dict[str, Any]:
        """Get insights about timing optimization performance."""
        
        performance_data = self.recommendation_performance.get(platform.value, [])
        
        if not performance_data:
            return {'status': 'no_performance_data'}
        
        insights = {
            'platform': platform.value,
            'total_recommendations': len(performance_data),
            'average_performance': np.mean(performance_data),
            'performance_std': np.std(performance_data),
            'success_rate': len([p for p in performance_data if p >= 0.9]) / len(performance_data),
            'best_performance': max(performance_data),
            'worst_performance': min(performance_data),
            'learned_patterns': self.learned_patterns.get(platform.value, {}),
            'geographic_coverage': len(self.geographic_profiles),
            'last_updated': datetime.now().isoformat()
        }
        
        return insights