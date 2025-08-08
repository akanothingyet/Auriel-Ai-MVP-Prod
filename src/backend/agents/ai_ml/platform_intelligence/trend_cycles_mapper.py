"""
Trend Cycles Mapper
===================

Maps and analyzes trend lifecycles across platforms to predict trend emergence,
peak performance, and decline patterns for optimal timing strategies.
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
from collections import defaultdict, deque
import math

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from .algorithm_understanding import Platform

logger = logging.getLogger(__name__)


class TrendPhase(Enum):
    """Phases of a trend lifecycle."""
    EMERGING = "emerging"
    GROWING = "growing"
    PEAK = "peak"
    PLATEAU = "plateau"
    DECLINING = "declining"
    DEAD = "dead"


@dataclass
class TrendCycle:
    """Represents a complete trend lifecycle."""
    trend_id: str
    platform: Platform
    content_type: str
    keywords: List[str]
    phase: TrendPhase
    start_date: datetime
    peak_date: Optional[datetime]
    end_date: Optional[datetime]
    engagement_curve: List[float]
    max_engagement: float
    duration_days: int
    growth_rate: float
    decline_rate: float
    competition_level: float
    adoption_rate: float
    saturation_point: float
    confidence_score: float
    related_trends: List[str]


@dataclass
class TrendPrediction:
    """Prediction for trend behavior."""
    trend_id: str
    platform: Platform
    predicted_phase: TrendPhase
    phase_confidence: float
    expected_duration: int
    peak_prediction: datetime
    engagement_forecast: List[float]
    opportunity_score: float
    competition_forecast: float
    recommendation: str
    timestamp: datetime


class TrendLifecycleModel(nn.Module):
    """Neural network for modeling trend lifecycles."""
    
    def __init__(self, feature_dim: int = 256, sequence_length: int = 30):
        super().__init__()
        self.feature_dim = feature_dim
        self.sequence_length = sequence_length
        
        # LSTM for temporal patterns
        self.lstm = nn.LSTM(
            input_size=feature_dim,
            hidden_size=128,
            num_layers=2,
            batch_first=True,
            dropout=0.2
        )
        
        # Phase classifier
        self.phase_classifier = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, len(TrendPhase)),
            nn.Softmax(dim=-1)
        )
        
        # Engagement predictor
        self.engagement_predictor = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Duration predictor
        self.duration_predictor = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.ReLU()
        )
        
        # Competition predictor
        self.competition_predictor = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
    def forward(self, trend_sequence: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass through trend lifecycle model."""
        # LSTM processing
        lstm_out, (hidden, cell) = self.lstm(trend_sequence)
        
        # Use the last hidden state for predictions
        last_hidden = hidden[-1]  # Take last layer
        
        # Predictions
        phase_probs = self.phase_classifier(last_hidden)
        engagement_pred = self.engagement_predictor(last_hidden)
        duration_pred = self.duration_predictor(last_hidden)
        competition_pred = self.competition_predictor(last_hidden)
        
        return {
            'phase_probabilities': phase_probs,
            'engagement_prediction': engagement_pred,
            'duration_prediction': duration_pred,
            'competition_prediction': competition_pred,
            'hidden_state': last_hidden
        }


class TrendEmergenceDetector(nn.Module):
    """Detector for emerging trends."""
    
    def __init__(self, feature_dim: int = 256):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Anomaly detection network
        self.anomaly_detector = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.BatchNorm1d(128),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.BatchNorm1d(64),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Growth rate predictor
        self.growth_predictor = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.ReLU()
        )
        
        # Viral potential classifier
        self.viral_classifier = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
    def forward(self, trend_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Detect emerging trends."""
        emergence_score = self.anomaly_detector(trend_features)
        growth_rate = self.growth_predictor(trend_features)
        viral_potential = self.viral_classifier(trend_features)
        
        return {
            'emergence_score': emergence_score,
            'growth_rate': growth_rate,
            'viral_potential': viral_potential
        }


class TrendCyclesMapper(BaseModel):
    """Main trend cycles mapping and analysis system."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Configuration
        self.feature_dim = config.custom_params.get('feature_dim', 256)
        self.sequence_length = config.custom_params.get('sequence_length', 30)
        self.max_trends = config.custom_params.get('max_trends', 1000)
        
        # Build models
        self.lifecycle_model = TrendLifecycleModel(self.feature_dim, self.sequence_length)
        self.emergence_detector = TrendEmergenceDetector(self.feature_dim)
        
        # Trend storage
        self.active_trends: Dict[str, TrendCycle] = {}
        self.trend_history: Dict[str, List[TrendCycle]] = defaultdict(list)
        
        # Platform-specific trend patterns
        self.platform_patterns: Dict[Platform, Dict[str, Any]] = {}
        
        # Trend data queues for each platform
        self.trend_queues: Dict[Platform, deque] = {
            platform: deque(maxlen=self.sequence_length) for platform in Platform
        }
        
        # Performance tracking
        self.prediction_accuracy: Dict[Platform, float] = {
            platform: 0.0 for platform in Platform
        }
        
        # Initialize platform patterns
        self._initialize_platform_patterns()
        
        # Initialize
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="TrendCyclesMapper",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Trend lifecycle mapping and prediction",
            input_shape=(256,),
            output_dim=128,
            feature_dim=256,
            hidden_dims=[128, 64],
            dropout_rate=0.2,
            custom_params={
                'feature_dim': 256,
                'sequence_length': 30,
                'max_trends': 1000,
                'emergence_threshold': 0.7,
                'prediction_horizon': 7  # days
            }
        )
    
    def _initialize_platform_patterns(self) -> None:
        """Initialize platform-specific trend patterns."""
        
        # TikTok trend patterns
        self.platform_patterns[Platform.TIKTOK] = {
            'average_lifecycle': 14,  # days
            'peak_timing': 3,  # days to peak
            'decline_rate': 0.15,  # daily decline after peak
            'typical_curves': {
                'dance': {'growth': 0.3, 'peak': 5, 'decline': 0.2},
                'sound': {'growth': 0.4, 'peak': 7, 'decline': 0.15},
                'challenge': {'growth': 0.25, 'peak': 10, 'decline': 0.25},
                'effect': {'growth': 0.2, 'peak': 4, 'decline': 0.3}
            },
            'seasonal_patterns': {
                'summer': {'boost': 0.2, 'duration_multiplier': 1.3},
                'winter': {'boost': 0.1, 'duration_multiplier': 0.8},
                'spring': {'boost': 0.15, 'duration_multiplier': 1.1},
                'fall': {'boost': 0.1, 'duration_multiplier': 0.9}
            }
        }
        
        # YouTube trend patterns
        self.platform_patterns[Platform.YOUTUBE] = {
            'average_lifecycle': 45,  # days
            'peak_timing': 14,  # days to peak
            'decline_rate': 0.08,  # daily decline after peak
            'typical_curves': {
                'tutorial': {'growth': 0.15, 'peak': 30, 'decline': 0.05},
                'entertainment': {'growth': 0.2, 'peak': 10, 'decline': 0.1},
                'news': {'growth': 0.4, 'peak': 2, 'decline': 0.3},
                'gaming': {'growth': 0.25, 'peak': 7, 'decline': 0.12}
            },
            'seasonal_patterns': {
                'summer': {'boost': 0.1, 'duration_multiplier': 1.2},
                'winter': {'boost': 0.15, 'duration_multiplier': 1.1},
                'spring': {'boost': 0.1, 'duration_multiplier': 1.0},
                'fall': {'boost': 0.12, 'duration_multiplier': 1.05}
            }
        }
        
        # Instagram trend patterns
        self.platform_patterns[Platform.INSTAGRAM] = {
            'average_lifecycle': 21,  # days
            'peak_timing': 7,  # days to peak
            'decline_rate': 0.12,  # daily decline after peak
            'typical_curves': {
                'fashion': {'growth': 0.2, 'peak': 10, 'decline': 0.1},
                'food': {'growth': 0.25, 'peak': 5, 'decline': 0.15},
                'lifestyle': {'growth': 0.15, 'peak': 14, 'decline': 0.08},
                'art': {'growth': 0.18, 'peak': 12, 'decline': 0.12}
            },
            'seasonal_patterns': {
                'summer': {'boost': 0.25, 'duration_multiplier': 1.4},
                'winter': {'boost': 0.1, 'duration_multiplier': 0.9},
                'spring': {'boost': 0.2, 'duration_multiplier': 1.2},
                'fall': {'boost': 0.15, 'duration_multiplier': 1.1}
            }
        }
        
        # Twitter trend patterns
        self.platform_patterns[Platform.TWITTER] = {
            'average_lifecycle': 3,  # days
            'peak_timing': 0.5,  # days to peak (12 hours)
            'decline_rate': 0.5,  # daily decline after peak
            'typical_curves': {
                'news': {'growth': 0.8, 'peak': 0.25, 'decline': 0.6},
                'meme': {'growth': 0.6, 'peak': 1, 'decline': 0.4},
                'politics': {'growth': 0.4, 'peak': 2, 'decline': 0.3},
                'sports': {'growth': 0.7, 'peak': 0.5, 'decline': 0.5}
            },
            'seasonal_patterns': {
                'summer': {'boost': 0.1, 'duration_multiplier': 1.1},
                'winter': {'boost': 0.05, 'duration_multiplier': 0.9},
                'spring': {'boost': 0.08, 'duration_multiplier': 1.0},
                'fall': {'boost': 0.12, 'duration_multiplier': 1.05}
            }
        }
        
        # Default patterns for other platforms
        for platform in Platform:
            if platform not in self.platform_patterns:
                self.platform_patterns[platform] = {
                    'average_lifecycle': 21,
                    'peak_timing': 7,
                    'decline_rate': 0.12,
                    'typical_curves': {
                        'general': {'growth': 0.2, 'peak': 7, 'decline': 0.12}
                    },
                    'seasonal_patterns': {
                        'summer': {'boost': 0.1, 'duration_multiplier': 1.1},
                        'winter': {'boost': 0.05, 'duration_multiplier': 0.9},
                        'spring': {'boost': 0.08, 'duration_multiplier': 1.0},
                        'fall': {'boost': 0.1, 'duration_multiplier': 1.0}
                    }
                }
    
    def analyze_trend_cycle(self, trend_data: Dict[str, Any], platform: Platform) -> TrendCycle:
        """Analyze a complete trend cycle."""
        
        # Extract trend features
        trend_features = self._extract_trend_features(trend_data, platform)
        
        # Convert to tensor
        feature_tensor = torch.tensor(trend_features, dtype=torch.float32, device=self.device).unsqueeze(0)
        
        # Analyze lifecycle
        self.eval()
        with torch.no_grad():
            # Create sequence for lifecycle analysis
            sequence = feature_tensor.unsqueeze(0).expand(1, self.sequence_length, -1)
            lifecycle_results = self.lifecycle_model(sequence)
            
            # Detect emergence
            emergence_results = self.emergence_detector(feature_tensor)
        
        # Determine trend phase
        phase_probs = lifecycle_results['phase_probabilities'].squeeze()
        predicted_phase = TrendPhase(list(TrendPhase)[torch.argmax(phase_probs).item()])
        
        # Calculate trend metrics
        trend_metrics = self._calculate_trend_metrics(
            trend_data, platform, lifecycle_results, emergence_results
        )
        
        # Create trend cycle
        trend_cycle = TrendCycle(
            trend_id=trend_data.get('trend_id', f"trend_{datetime.now().timestamp()}"),
            platform=platform,
            content_type=trend_data.get('content_type', 'unknown'),
            keywords=trend_data.get('keywords', []),
            phase=predicted_phase,
            start_date=datetime.fromisoformat(trend_data.get('start_date', datetime.now().isoformat())),
            peak_date=None,
            end_date=None,
            engagement_curve=trend_data.get('engagement_history', []),
            max_engagement=trend_metrics['max_engagement'],
            duration_days=trend_metrics['duration_days'],
            growth_rate=trend_metrics['growth_rate'],
            decline_rate=trend_metrics['decline_rate'],
            competition_level=trend_metrics['competition_level'],
            adoption_rate=trend_metrics['adoption_rate'],
            saturation_point=trend_metrics['saturation_point'],
            confidence_score=trend_metrics['confidence_score'],
            related_trends=trend_data.get('related_trends', [])
        )
        
        return trend_cycle
    
    def _extract_trend_features(self, trend_data: Dict[str, Any], platform: Platform) -> List[float]:
        """Extract features for trend analysis."""
        features = []
        
        # Basic trend features
        features.extend([
            trend_data.get('engagement_rate', 0.0),
            trend_data.get('growth_rate', 0.0),
            trend_data.get('viral_coefficient', 0.0),
            trend_data.get('adoption_rate', 0.0),
            trend_data.get('reach', 0.0) / 1000000.0,  # Normalized reach
            trend_data.get('impression_count', 0.0) / 1000000.0,  # Normalized impressions
            trend_data.get('unique_creators', 0.0) / 1000.0,  # Normalized creator count
            trend_data.get('competition_level', 0.0)
        ])
        
        # Temporal features
        age_hours = (datetime.now() - datetime.fromisoformat(
            trend_data.get('start_date', datetime.now().isoformat())
        )).total_seconds() / 3600
        features.extend([
            age_hours / 168.0,  # Normalized age in weeks
            trend_data.get('peak_hour', 12) / 24.0,  # Normalized peak hour
            trend_data.get('day_of_week', 3) / 7.0,  # Normalized day of week
        ])
        
        # Engagement features
        engagement_history = trend_data.get('engagement_history', [0.0])
        if len(engagement_history) > 0:
            features.extend([
                max(engagement_history),
                min(engagement_history),
                np.mean(engagement_history),
                np.std(engagement_history) if len(engagement_history) > 1 else 0.0,
                len(engagement_history)
            ])
        else:
            features.extend([0.0, 0.0, 0.0, 0.0, 0.0])
        
        # Platform-specific features
        platform_patterns = self.platform_patterns[platform]
        features.extend([
            platform_patterns['average_lifecycle'] / 100.0,  # Normalized lifecycle
            platform_patterns['peak_timing'] / 30.0,  # Normalized peak timing
            platform_patterns['decline_rate'],
        ])
        
        # Content type features
        content_type = trend_data.get('content_type', 'unknown')
        content_curves = platform_patterns['typical_curves']
        if content_type in content_curves:
            curve = content_curves[content_type]
            features.extend([curve['growth'], curve['peak'] / 30.0, curve['decline']])
        else:
            features.extend([0.2, 0.23, 0.12])  # Default values
        
        # Seasonal features
        current_month = datetime.now().month
        season_map = {1: 'winter', 2: 'winter', 3: 'spring', 4: 'spring', 5: 'spring',
                     6: 'summer', 7: 'summer', 8: 'summer', 9: 'fall', 10: 'fall', 11: 'fall', 12: 'winter'}
        current_season = season_map[current_month]
        season_patterns = platform_patterns['seasonal_patterns'][current_season]
        features.extend([
            season_patterns['boost'],
            season_patterns['duration_multiplier']
        ])
        
        # Hashtag and keyword features
        keywords = trend_data.get('keywords', [])
        features.extend([
            len(keywords) / 10.0,  # Normalized keyword count
            trend_data.get('hashtag_count', 0) / 20.0,  # Normalized hashtag count
            trend_data.get('mention_count', 0) / 1000.0,  # Normalized mention count
        ])
        
        # Social signals
        features.extend([
            trend_data.get('share_rate', 0.0),
            trend_data.get('comment_rate', 0.0),
            trend_data.get('save_rate', 0.0),
            trend_data.get('click_rate', 0.0),
            trend_data.get('conversion_rate', 0.0)
        ])
        
        # Influencer features
        features.extend([
            trend_data.get('influencer_adoption', 0.0),
            trend_data.get('celebrity_mentions', 0.0),
            trend_data.get('brand_participation', 0.0),
            trend_data.get('media_coverage', 0.0)
        ])
        
        # Pad to target dimension
        while len(features) < self.feature_dim:
            features.append(0.0)
        
        return features[:self.feature_dim]
    
    def _calculate_trend_metrics(self, trend_data: Dict[str, Any], platform: Platform,
                               lifecycle_results: Dict[str, torch.Tensor],
                               emergence_results: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Calculate comprehensive trend metrics."""
        
        engagement_history = trend_data.get('engagement_history', [])
        
        # Basic metrics
        max_engagement = max(engagement_history) if engagement_history else 0.0
        
        # Calculate growth rate
        if len(engagement_history) > 1:
            growth_rate = (engagement_history[-1] - engagement_history[0]) / max(engagement_history[0], 0.001)
        else:
            growth_rate = emergence_results['growth_rate'].item()
        
        # Calculate decline rate
        if len(engagement_history) > 2:
            peak_idx = engagement_history.index(max_engagement)
            if peak_idx < len(engagement_history) - 1:
                decline_values = engagement_history[peak_idx:]
                decline_rate = (decline_values[0] - decline_values[-1]) / max(decline_values[0], 0.001)
            else:
                decline_rate = 0.0
        else:
            decline_rate = self.platform_patterns[platform]['decline_rate']
        
        # Estimate duration
        platform_avg = self.platform_patterns[platform]['average_lifecycle']
        duration_multiplier = lifecycle_results['duration_prediction'].item()
        duration_days = int(platform_avg * duration_multiplier)
        
        # Competition level
        competition_level = lifecycle_results['competition_prediction'].item()
        
        # Adoption rate
        adoption_rate = trend_data.get('adoption_rate', emergence_results['growth_rate'].item())
        
        # Saturation point
        saturation_point = max_engagement * 0.8  # Assume 80% of peak is saturation
        
        # Confidence score
        confidence_score = min(1.0, max(0.0, 
            emergence_results['emergence_score'].item() * 0.5 +
            (1.0 - abs(growth_rate - 0.2)) * 0.3 +
            (len(engagement_history) / 30.0) * 0.2
        ))
        
        return {
            'max_engagement': max_engagement,
            'duration_days': duration_days,
            'growth_rate': growth_rate,
            'decline_rate': decline_rate,
            'competition_level': competition_level,
            'adoption_rate': adoption_rate,
            'saturation_point': saturation_point,
            'confidence_score': confidence_score
        }
    
    def predict_trend_evolution(self, trend_cycle: TrendCycle, 
                               prediction_horizon: int = 7) -> TrendPrediction:
        """Predict how a trend will evolve over the next period."""
        
        # Get platform patterns
        platform_patterns = self.platform_patterns[trend_cycle.platform]
        
        # Calculate trend age
        age_days = (datetime.now() - trend_cycle.start_date).days
        
        # Predict phase evolution
        predicted_phase = self._predict_next_phase(trend_cycle, age_days)
        
        # Calculate phase confidence
        phase_confidence = self._calculate_phase_confidence(trend_cycle, predicted_phase)
        
        # Predict peak timing
        if trend_cycle.phase in [TrendPhase.EMERGING, TrendPhase.GROWING]:
            peak_prediction = trend_cycle.start_date + timedelta(
                days=platform_patterns['peak_timing']
            )
        else:
            peak_prediction = trend_cycle.peak_date or datetime.now()
        
        # Forecast engagement
        engagement_forecast = self._forecast_engagement(
            trend_cycle, prediction_horizon, predicted_phase
        )
        
        # Calculate opportunity score
        opportunity_score = self._calculate_opportunity_score(
            trend_cycle, predicted_phase, age_days
        )
        
        # Forecast competition
        competition_forecast = self._forecast_competition(trend_cycle, prediction_horizon)
        
        # Generate recommendation
        recommendation = self._generate_trend_recommendation(
            trend_cycle, predicted_phase, opportunity_score
        )
        
        return TrendPrediction(
            trend_id=trend_cycle.trend_id,
            platform=trend_cycle.platform,
            predicted_phase=predicted_phase,
            phase_confidence=phase_confidence,
            expected_duration=trend_cycle.duration_days,
            peak_prediction=peak_prediction,
            engagement_forecast=engagement_forecast,
            opportunity_score=opportunity_score,
            competition_forecast=competition_forecast,
            recommendation=recommendation,
            timestamp=datetime.now()
        )
    
    def _predict_next_phase(self, trend_cycle: TrendCycle, age_days: int) -> TrendPhase:
        """Predict the next phase of the trend."""
        platform_patterns = self.platform_patterns[trend_cycle.platform]
        
        # Phase progression based on age and platform patterns
        peak_timing = platform_patterns['peak_timing']
        avg_lifecycle = platform_patterns['average_lifecycle']
        
        if age_days < peak_timing * 0.5:
            return TrendPhase.EMERGING
        elif age_days < peak_timing:
            return TrendPhase.GROWING
        elif age_days < peak_timing * 1.5:
            return TrendPhase.PEAK
        elif age_days < avg_lifecycle * 0.8:
            return TrendPhase.PLATEAU
        elif age_days < avg_lifecycle:
            return TrendPhase.DECLINING
        else:
            return TrendPhase.DEAD
    
    def _calculate_phase_confidence(self, trend_cycle: TrendCycle, 
                                   predicted_phase: TrendPhase) -> float:
        """Calculate confidence in phase prediction."""
        
        # Base confidence on trend data quality
        base_confidence = trend_cycle.confidence_score
        
        # Adjust based on trend age and engagement pattern
        engagement_consistency = 0.8  # Placeholder - calculate from engagement_curve
        
        # Adjust based on platform knowledge
        platform_knowledge = 0.9  # High confidence in platform patterns
        
        # Combined confidence
        confidence = (base_confidence * 0.4 + 
                     engagement_consistency * 0.3 + 
                     platform_knowledge * 0.3)
        
        return min(1.0, max(0.0, confidence))
    
    def _forecast_engagement(self, trend_cycle: TrendCycle, 
                           horizon: int, predicted_phase: TrendPhase) -> List[float]:
        """Forecast engagement over the prediction horizon."""
        
        current_engagement = trend_cycle.engagement_curve[-1] if trend_cycle.engagement_curve else 0.0
        forecast = []
        
        # Get platform patterns
        platform_patterns = self.platform_patterns[trend_cycle.platform]
        
        for day in range(horizon):
            if predicted_phase == TrendPhase.EMERGING:
                # Exponential growth
                growth_factor = 1.0 + trend_cycle.growth_rate * 0.1
                next_engagement = current_engagement * (growth_factor ** day)
            elif predicted_phase == TrendPhase.GROWING:
                # Linear growth tapering
                growth_factor = 1.0 + trend_cycle.growth_rate * (1.0 - day / horizon)
                next_engagement = current_engagement * growth_factor
            elif predicted_phase == TrendPhase.PEAK:
                # Slight fluctuation around peak
                fluctuation = 0.05 * math.sin(day * math.pi / 3)
                next_engagement = current_engagement * (1.0 + fluctuation)
            elif predicted_phase == TrendPhase.PLATEAU:
                # Gradual decline
                decline_factor = 1.0 - (platform_patterns['decline_rate'] * 0.5)
                next_engagement = current_engagement * (decline_factor ** day)
            elif predicted_phase == TrendPhase.DECLINING:
                # Exponential decline
                decline_factor = 1.0 - platform_patterns['decline_rate']
                next_engagement = current_engagement * (decline_factor ** day)
            else:  # DEAD
                next_engagement = current_engagement * 0.1
            
            forecast.append(max(0.0, next_engagement))
            current_engagement = next_engagement
        
        return forecast
    
    def _calculate_opportunity_score(self, trend_cycle: TrendCycle, 
                                   predicted_phase: TrendPhase, age_days: int) -> float:
        """Calculate opportunity score for joining the trend."""
        
        # Base score on trend phase
        phase_scores = {
            TrendPhase.EMERGING: 0.9,
            TrendPhase.GROWING: 0.8,
            TrendPhase.PEAK: 0.6,
            TrendPhase.PLATEAU: 0.4,
            TrendPhase.DECLINING: 0.2,
            TrendPhase.DEAD: 0.0
        }
        
        base_score = phase_scores[predicted_phase]
        
        # Adjust for competition
        competition_penalty = trend_cycle.competition_level * 0.3
        
        # Adjust for trend strength
        strength_bonus = min(0.2, trend_cycle.max_engagement * 0.1)
        
        # Adjust for trend age
        age_penalty = min(0.3, age_days / 30.0)
        
        # Calculate final score
        opportunity_score = base_score - competition_penalty + strength_bonus - age_penalty
        
        return min(1.0, max(0.0, opportunity_score))
    
    def _forecast_competition(self, trend_cycle: TrendCycle, horizon: int) -> float:
        """Forecast competition level over the prediction horizon."""
        
        current_competition = trend_cycle.competition_level
        
        # Competition tends to increase as trends become more popular
        if trend_cycle.phase in [TrendPhase.GROWING, TrendPhase.PEAK]:
            competition_increase = 0.1 * horizon
        else:
            competition_increase = -0.05 * horizon
        
        forecasted_competition = current_competition + competition_increase
        
        return min(1.0, max(0.0, forecasted_competition))
    
    def _generate_trend_recommendation(self, trend_cycle: TrendCycle, 
                                     predicted_phase: TrendPhase, 
                                     opportunity_score: float) -> str:
        """Generate recommendation for trend participation."""
        
        if opportunity_score > 0.8:
            return f"High opportunity! Join this {trend_cycle.platform.value} trend immediately."
        elif opportunity_score > 0.6:
            return f"Good opportunity. Consider joining this {trend_cycle.platform.value} trend soon."
        elif opportunity_score > 0.4:
            return f"Moderate opportunity. Monitor this {trend_cycle.platform.value} trend for changes."
        elif opportunity_score > 0.2:
            return f"Low opportunity. Consider avoiding this {trend_cycle.platform.value} trend."
        else:
            return f"Very low opportunity. Avoid this {trend_cycle.platform.value} trend."
    
    def detect_emerging_trends(self, platform_data: Dict[str, Any], 
                              platform: Platform) -> List[TrendCycle]:
        """Detect emerging trends from platform data."""
        
        emerging_trends = []
        
        # Extract potential trends from platform data
        potential_trends = platform_data.get('potential_trends', [])
        
        for trend_data in potential_trends:
            # Extract features
            trend_features = self._extract_trend_features(trend_data, platform)
            feature_tensor = torch.tensor(trend_features, dtype=torch.float32, device=self.device).unsqueeze(0)
            
            # Detect emergence
            self.eval()
            with torch.no_grad():
                emergence_results = self.emergence_detector(feature_tensor)
            
            # Check if trend is emerging
            emergence_score = emergence_results['emergence_score'].item()
            
            if emergence_score > self.config.custom_params.get('emergence_threshold', 0.7):
                # Create trend cycle
                trend_cycle = self.analyze_trend_cycle(trend_data, platform)
                
                # Add to emerging trends
                emerging_trends.append(trend_cycle)
                
                # Store in active trends
                self.active_trends[trend_cycle.trend_id] = trend_cycle
        
        return emerging_trends
    
    def update_trend_cycles(self, platform_data: Dict[str, Any], platform: Platform) -> None:
        """Update existing trend cycles with new data."""
        
        for trend_id, trend_cycle in self.active_trends.items():
            if trend_cycle.platform == platform:
                
                # Find matching trend data
                trend_data = None
                for data in platform_data.get('trend_updates', []):
                    if data.get('trend_id') == trend_id:
                        trend_data = data
                        break
                
                if trend_data:
                    # Update engagement curve
                    new_engagement = trend_data.get('current_engagement', 0.0)
                    trend_cycle.engagement_curve.append(new_engagement)
                    
                    # Update max engagement
                    trend_cycle.max_engagement = max(trend_cycle.max_engagement, new_engagement)
                    
                    # Update competition level
                    trend_cycle.competition_level = trend_data.get('competition_level', trend_cycle.competition_level)
                    
                    # Re-analyze trend phase
                    updated_cycle = self.analyze_trend_cycle(trend_data, platform)
                    trend_cycle.phase = updated_cycle.phase
                    
                    # Check if trend is dead
                    if trend_cycle.phase == TrendPhase.DEAD:
                        trend_cycle.end_date = datetime.now()
                        self.trend_history[platform].append(trend_cycle)
                        del self.active_trends[trend_id]
    
    def get_platform_trend_insights(self, platform: Platform) -> Dict[str, Any]:
        """Get comprehensive trend insights for a platform."""
        
        active_trends = [t for t in self.active_trends.values() if t.platform == platform]
        historical_trends = self.trend_history[platform]
        
        # Calculate statistics
        total_trends = len(active_trends) + len(historical_trends)
        
        if total_trends == 0:
            return {'platform': platform.value, 'status': 'no_data'}
        
        # Phase distribution
        phase_distribution = {}
        for trend in active_trends:
            phase = trend.phase.value
            phase_distribution[phase] = phase_distribution.get(phase, 0) + 1
        
        # Average metrics
        avg_duration = np.mean([t.duration_days for t in historical_trends]) if historical_trends else 0
        avg_peak_engagement = np.mean([t.max_engagement for t in historical_trends]) if historical_trends else 0
        
        # Trend velocity (trends per day)
        if historical_trends:
            date_range = (max(t.start_date for t in historical_trends) - 
                         min(t.start_date for t in historical_trends)).days
            trend_velocity = len(historical_trends) / max(date_range, 1)
        else:
            trend_velocity = 0
        
        return {
            'platform': platform.value,
            'total_trends_tracked': total_trends,
            'active_trends': len(active_trends),
            'completed_trends': len(historical_trends),
            'phase_distribution': phase_distribution,
            'average_duration_days': avg_duration,
            'average_peak_engagement': avg_peak_engagement,
            'trend_velocity': trend_velocity,
            'platform_patterns': self.platform_patterns[platform],
            'prediction_accuracy': self.prediction_accuracy[platform]
        }
    
    def compare_trend_across_platforms(self, trend_concept: str) -> Dict[str, Any]:
        """Compare how a trend concept performs across different platforms."""
        
        comparisons = {}
        
        for platform in Platform:
            # Find trends matching the concept
            matching_trends = []
            
            for trend in self.active_trends.values():
                if (trend.platform == platform and 
                    (trend_concept.lower() in ' '.join(trend.keywords).lower() or
                     trend_concept.lower() in trend.content_type.lower())):
                    matching_trends.append(trend)
            
            for trend in self.trend_history[platform]:
                if (trend_concept.lower() in ' '.join(trend.keywords).lower() or
                    trend_concept.lower() in trend.content_type.lower()):
                    matching_trends.append(trend)
            
            if matching_trends:
                # Calculate platform-specific metrics
                avg_engagement = np.mean([t.max_engagement for t in matching_trends])
                avg_duration = np.mean([t.duration_days for t in matching_trends])
                success_rate = len([t for t in matching_trends if t.max_engagement > 0.5]) / len(matching_trends)
                
                comparisons[platform.value] = {
                    'trend_count': len(matching_trends),
                    'average_engagement': avg_engagement,
                    'average_duration': avg_duration,
                    'success_rate': success_rate,
                    'best_performing_trend': max(matching_trends, key=lambda t: t.max_engagement).trend_id
                }
            else:
                comparisons[platform.value] = {
                    'trend_count': 0,
                    'status': 'no_data'
                }
        
        # Rank platforms by performance
        ranked_platforms = sorted(
            [(k, v) for k, v in comparisons.items() if v.get('trend_count', 0) > 0],
            key=lambda x: x[1]['average_engagement'],
            reverse=True
        )
        
        return {
            'trend_concept': trend_concept,
            'platform_comparisons': comparisons,
            'best_platform': ranked_platforms[0][0] if ranked_platforms else None,
            'platform_rankings': [p[0] for p in ranked_platforms]
        }
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for trend cycles mapper."""
        
        # Extract batch data
        trend_sequences = batch['trend_sequences'].to(self.device)
        phase_labels = batch['phase_labels'].to(self.device)
        engagement_labels = batch['engagement_labels'].to(self.device)
        
        # Forward pass
        lifecycle_outputs = self.lifecycle_model(trend_sequences)
        
        # Calculate losses
        phase_loss = F.cross_entropy(lifecycle_outputs['phase_probabilities'], phase_labels)
        engagement_loss = F.mse_loss(lifecycle_outputs['engagement_prediction'], engagement_labels)
        
        total_loss = phase_loss + engagement_loss
        
        # Backward pass
        total_loss.backward()
        
        return {
            'total_loss': total_loss.item(),
            'phase_loss': phase_loss.item(),
            'engagement_loss': engagement_loss.item()
        }
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for trend cycles mapper."""
        return self.train_step(batch)