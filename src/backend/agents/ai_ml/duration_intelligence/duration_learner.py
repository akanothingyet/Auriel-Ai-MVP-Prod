"""Duration Learning System.

Learns optimal video durations through pattern analysis, success correlation,
and platform-specific preferences.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from datetime import datetime
import json

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager


@dataclass
class DurationAnalysis:
    """Results of duration analysis."""
    optimal_duration: float
    confidence_score: float
    success_probability: float
    engagement_curve: List[float]
    platform_recommendations: Dict[str, float]
    content_type_match: str
    audience_retention_estimate: float


@dataclass
class ContentTypePattern:
    """Duration patterns for specific content types."""
    content_type: str
    avg_duration: float
    std_deviation: float
    success_rate: float
    sample_count: int
    platform_variations: Dict[str, float]


class SuccessLengthCorrelator(BaseModel):
    """Neural network for correlating video duration with success metrics."""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self.model_name = "success_length_correlator"
        self._build_model()
        
    def _build_model(self):
        """Build the correlation model."""
        self.model = nn.Sequential(
            nn.Linear(10, 128),  # Duration + metadata features
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),  # Success probability
            nn.Sigmoid()
        )
        
    def forward(self, features: torch.Tensor) -> torch.Tensor:
        """Predict success probability for given duration features."""
        return self.model(features)
        
    def extract_features(self, duration: float, metadata: Dict[str, Any]) -> np.ndarray:
        """Extract features for the model."""
        features = [
            duration,
            duration ** 2,  # Non-linear duration effect
            np.log1p(duration),  # Log-scaled duration
            metadata.get('content_complexity', 0.5),
            metadata.get('hook_strength', 0.5),
            metadata.get('platform_preference', 0.5),
            metadata.get('audience_type', 0.5),
            metadata.get('time_of_day', 12) / 24,
            metadata.get('day_of_week', 3) / 7,
            metadata.get('trending_score', 0.5)
        ]
        return np.array(features, dtype=np.float32)


class ContentTypeAnalyzer(BaseModel):
    """Analyzes optimal durations for different content types."""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self.model_name = "content_type_analyzer"
        self.content_patterns = self._initialize_patterns()
        self._build_model()
        
    def _initialize_patterns(self) -> Dict[str, ContentTypePattern]:
        """Initialize default content type patterns."""
        return {
            'tutorial': ContentTypePattern(
                content_type='tutorial',
                avg_duration=480.0,  # 8 minutes
                std_deviation=120.0,
                success_rate=0.75,
                sample_count=0,
                platform_variations={'youtube': 600.0, 'tiktok': 60.0}
            ),
            'vlog': ContentTypePattern(
                content_type='vlog',
                avg_duration=600.0,  # 10 minutes
                std_deviation=180.0,
                success_rate=0.70,
                sample_count=0,
                platform_variations={'youtube': 720.0, 'instagram': 90.0}
            ),
            'shorts': ContentTypePattern(
                content_type='shorts',
                avg_duration=30.0,  # 30 seconds
                std_deviation=15.0,
                success_rate=0.85,
                sample_count=0,
                platform_variations={'tiktok': 30.0, 'youtube_shorts': 60.0}
            ),
            'documentary': ContentTypePattern(
                content_type='documentary',
                avg_duration=1200.0,  # 20 minutes
                std_deviation=300.0,
                success_rate=0.65,
                sample_count=0,
                platform_variations={'youtube': 1500.0, 'facebook': 900.0}
            ),
            'comedy': ContentTypePattern(
                content_type='comedy',
                avg_duration=180.0,  # 3 minutes
                std_deviation=60.0,
                success_rate=0.80,
                sample_count=0,
                platform_variations={'tiktok': 45.0, 'instagram': 90.0}
            )
        }
        
    def _build_model(self):
        """Build content type classification model."""
        self.classifier = nn.Sequential(
            nn.Linear(64, 128),  # Video features
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, len(self.content_patterns)),
            nn.Softmax(dim=-1)
        )
        
    def analyze_content_type(self, video_features: np.ndarray) -> str:
        """Determine content type from video features."""
        with torch.no_grad():
            features_tensor = torch.FloatTensor(video_features).unsqueeze(0)
            predictions = self.classifier(features_tensor)
            content_types = list(self.content_patterns.keys())
            return content_types[torch.argmax(predictions).item()]
            
    def get_optimal_duration(self, content_type: str, platform: str = 'general') -> float:
        """Get optimal duration for content type and platform."""
        pattern = self.content_patterns.get(content_type)
        if not pattern:
            return 180.0  # Default 3 minutes
            
        if platform in pattern.platform_variations:
            return pattern.platform_variations[platform]
        return pattern.avg_duration


class PlatformDurationOptimizer(BaseModel):
    """Optimizes durations for specific platforms."""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self.model_name = "platform_duration_optimizer"
        self.platform_limits = self._initialize_limits()
        self.platform_preferences = self._initialize_preferences()
        
    def _initialize_limits(self) -> Dict[str, Dict[str, float]]:
        """Initialize platform duration limits."""
        return {
            'tiktok': {'min': 3.0, 'max': 180.0, 'optimal': 30.0},
            'youtube': {'min': 0.0, 'max': 43200.0, 'optimal': 600.0},
            'youtube_shorts': {'min': 0.0, 'max': 60.0, 'optimal': 45.0},
            'instagram_reels': {'min': 3.0, 'max': 90.0, 'optimal': 30.0},
            'instagram_feed': {'min': 3.0, 'max': 60.0, 'optimal': 30.0},
            'facebook': {'min': 0.0, 'max': 14400.0, 'optimal': 180.0},
            'twitter': {'min': 0.5, 'max': 140.0, 'optimal': 45.0},
            'linkedin': {'min': 0.0, 'max': 600.0, 'optimal': 120.0}
        }
        
    def _initialize_preferences(self) -> Dict[str, Dict[str, float]]:
        """Initialize platform-specific preferences."""
        return {
            'tiktok': {
                'attention_span': 0.3,  # Short attention span
                'loop_preference': 0.9,  # High loop preference
                'story_completion': 0.7
            },
            'youtube': {
                'attention_span': 0.8,  # Longer attention span
                'loop_preference': 0.2,
                'story_completion': 0.9
            },
            'instagram_reels': {
                'attention_span': 0.4,
                'loop_preference': 0.8,
                'story_completion': 0.6
            }
        }
        
    def optimize_for_platform(self, base_duration: float, platform: str) -> float:
        """Optimize duration for specific platform."""
        limits = self.platform_limits.get(platform, self.platform_limits['youtube'])
        
        # Clamp to platform limits
        optimized = np.clip(base_duration, limits['min'], limits['max'])
        
        # Adjust towards optimal if close
        optimal = limits['optimal']
        if abs(optimized - optimal) < optimal * 0.3:  # Within 30% of optimal
            # Weighted average towards optimal
            optimized = 0.7 * optimized + 0.3 * optimal
            
        return optimized


class AudienceRetentionPredictor(BaseModel):
    """Predicts audience retention based on duration."""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self.model_name = "audience_retention_predictor"
        self._build_model()
        
    def _build_model(self):
        """Build retention prediction model."""
        self.model = nn.Sequential(
            nn.Linear(15, 64),  # Duration + audience features
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 128),
            nn.ReLU(),
            nn.BatchNorm1d(128),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),  # Retention rate
            nn.Sigmoid()
        )
        
    def predict_retention(self, duration: float, audience_features: Dict[str, float]) -> float:
        """Predict retention rate for given duration and audience."""
        features = self._extract_features(duration, audience_features)
        with torch.no_grad():
            features_tensor = torch.FloatTensor(features).unsqueeze(0)
            retention = self.model(features_tensor)
            return retention.item()
            
    def _extract_features(self, duration: float, audience: Dict[str, float]) -> np.ndarray:
        """Extract features for retention prediction."""
        features = [
            duration,
            np.log1p(duration),
            1.0 / (1.0 + duration),  # Inverse duration effect
            audience.get('age_group', 3) / 5,
            audience.get('attention_span', 0.5),
            audience.get('content_preference', 0.5),
            audience.get('platform_usage', 0.5),
            audience.get('viewing_time', 12) / 24,
            audience.get('device_type', 0.5),  # Mobile vs Desktop
            audience.get('connection_speed', 0.8),
            audience.get('previous_completion_rate', 0.7),
            audience.get('engagement_history', 0.6),
            audience.get('subscription_status', 0.0),
            audience.get('notification_enabled', 0.0),
            audience.get('repeat_viewer', 0.0)
        ]
        return np.array(features, dtype=np.float32)


class EngagementCurveModeler(BaseModel):
    """Models engagement patterns over video duration."""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self.model_name = "engagement_curve_modeler"
        self._build_model()
        
    def _build_model(self):
        """Build LSTM model for engagement curve prediction."""
        self.lstm = nn.LSTM(
            input_size=5,  # Time + features
            hidden_size=64,
            num_layers=2,
            batch_first=True,
            dropout=0.2
        )
        self.output_layer = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
    def model_engagement_curve(self, duration: float, video_features: Dict[str, float]) -> List[float]:
        """Model engagement curve over video duration."""
        # Sample points along duration
        num_points = min(int(duration), 100)
        time_points = np.linspace(0, duration, num_points)
        
        # Generate features for each time point
        features_list = []
        for t in time_points:
            features = [
                t / duration,  # Normalized time
                video_features.get('hook_strength', 0.8) * np.exp(-t / 30),  # Hook decay
                video_features.get('content_density', 0.5),
                video_features.get('pacing_score', 0.5),
                video_features.get('climax_position', 0.7)
            ]
            features_list.append(features)
            
        # Predict engagement at each point
        with torch.no_grad():
            features_tensor = torch.FloatTensor([features_list])
            lstm_out, _ = self.lstm(features_tensor)
            engagement = self.output_layer(lstm_out)
            
        return engagement.squeeze().tolist()
        
    def calculate_average_engagement(self, engagement_curve: List[float]) -> float:
        """Calculate average engagement from curve."""
        return np.mean(engagement_curve) if engagement_curve else 0.0


class DurationLearner:
    """Main duration learning system."""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize components
        self.success_correlator = SuccessLengthCorrelator(config)
        self.content_analyzer = ContentTypeAnalyzer(config)
        self.platform_optimizer = PlatformDurationOptimizer(config)
        self.retention_predictor = AudienceRetentionPredictor(config)
        self.engagement_modeler = EngagementCurveModeler(config)
        
        # Learning history
        self.duration_history: List[Dict[str, Any]] = []
        
    def analyze_duration(
        self,
        video_features: Dict[str, Any],
        target_platform: str = 'youtube',
        audience_profile: Optional[Dict[str, float]] = None
    ) -> DurationAnalysis:
        """Analyze optimal duration for video."""
        try:
            # Determine content type
            content_type = self.content_analyzer.analyze_content_type(
                video_features.get('feature_vector', np.zeros(64))
            )
            
            # Get base optimal duration
            base_duration = self.content_analyzer.get_optimal_duration(
                content_type, target_platform
            )
            
            # Optimize for platform
            platform_duration = self.platform_optimizer.optimize_for_platform(
                base_duration, target_platform
            )
            
            # Predict success probability
            duration_features = self.success_correlator.extract_features(
                platform_duration, video_features
            )
            success_prob = self.success_correlator(
                torch.FloatTensor(duration_features).unsqueeze(0)
            ).item()
            
            # Predict audience retention
            audience_profile = audience_profile or {}
            retention_rate = self.retention_predictor.predict_retention(
                platform_duration, audience_profile
            )
            
            # Model engagement curve
            engagement_curve = self.engagement_modeler.model_engagement_curve(
                platform_duration, video_features
            )
            
            # Get platform recommendations
            platform_recs = {}
            for platform in ['tiktok', 'youtube', 'instagram_reels', 'facebook']:
                platform_recs[platform] = self.platform_optimizer.optimize_for_platform(
                    base_duration, platform
                )
                
            return DurationAnalysis(
                optimal_duration=platform_duration,
                confidence_score=self._calculate_confidence(video_features),
                success_probability=success_prob,
                engagement_curve=engagement_curve,
                platform_recommendations=platform_recs,
                content_type_match=content_type,
                audience_retention_estimate=retention_rate
            )
            
        except Exception as e:
            self.logger.error(f"Duration analysis failed: {e}")
            # Return default analysis
            return DurationAnalysis(
                optimal_duration=180.0,
                confidence_score=0.5,
                success_probability=0.5,
                engagement_curve=[0.8, 0.7, 0.6, 0.5],
                platform_recommendations={'youtube': 180.0},
                content_type_match='general',
                audience_retention_estimate=0.6
            )
            
    def learn_from_performance(
        self,
        duration: float,
        performance_metrics: Dict[str, float],
        video_features: Dict[str, Any],
        platform: str
    ):
        """Learn from video performance to improve predictions."""
        # Store in history
        self.duration_history.append({
            'timestamp': datetime.now().isoformat(),
            'duration': duration,
            'platform': platform,
            'metrics': performance_metrics,
            'features': video_features
        })
        
        # Update models if enough data
        if len(self.duration_history) >= 100:
            self._retrain_models()
            
    def _calculate_confidence(self, features: Dict[str, Any]) -> float:
        """Calculate confidence score for analysis."""
        # Base confidence on feature completeness
        required_features = ['feature_vector', 'content_complexity', 'hook_strength']
        present_features = sum(1 for f in required_features if f in features)
        
        confidence = present_features / len(required_features)
        
        # Adjust based on history
        if len(self.duration_history) > 0:
            confidence = min(confidence + 0.1, 1.0)
            
        return confidence
        
    def _retrain_models(self):
        """Retrain models with accumulated data."""
        # This would be implemented with actual training logic
        self.logger.info("Retraining duration models with new data")
        
    def get_duration_insights(self) -> Dict[str, Any]:
        """Get insights from duration learning."""
        insights = {
            'total_videos_analyzed': len(self.duration_history),
            'content_type_patterns': {},
            'platform_preferences': {},
            'average_success_by_duration': {}
        }
        
        # Analyze patterns in history
        if self.duration_history:
            # Group by content type
            for record in self.duration_history:
                content_type = record['features'].get('content_type', 'unknown')
                if content_type not in insights['content_type_patterns']:
                    insights['content_type_patterns'][content_type] = {
                        'avg_duration': 0,
                        'success_rate': 0,
                        'count': 0
                    }
                    
        return insights