"""
Effect Engagement Mapper
=======================

Maps video effects to engagement metrics using machine learning.
Learns which effects increase viewer engagement across different content types.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from collections import defaultdict
import json
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class EffectType(Enum):
    """Types of video effects"""
    COLOR_FILTER = "color_filter"
    BRIGHTNESS = "brightness"
    CONTRAST = "contrast"
    SATURATION = "saturation"
    BLUR = "blur"
    SHARPEN = "sharpen"
    VIGNETTE = "vignette"
    TRANSITION = "transition"
    ZOOM = "zoom"
    SHAKE = "shake"
    SLOW_MOTION = "slow_motion"
    SPEED_UP = "speed_up"
    REVERSE = "reverse"
    MIRROR = "mirror"
    ROTATE = "rotate"
    CROP = "crop"
    OVERLAY = "overlay"
    TEXT = "text"
    AUDIO_FILTER = "audio_filter"
    VOLUME = "volume"


@dataclass
class EffectApplication:
    """Represents an applied effect with parameters"""
    effect_type: EffectType
    intensity: float  # 0.0 to 1.0
    start_time: float  # seconds
    duration: float    # seconds
    parameters: Dict[str, Any]
    platform: str
    content_type: str


@dataclass
class EngagementMetrics:
    """Engagement metrics for effect analysis"""
    retention_rate: float
    completion_rate: float
    replay_rate: float
    share_rate: float
    viral_score: float
    platform_engagement: float


class EffectEngagementModel(nn.Module):
    """Neural network for predicting effect engagement"""
    
    def __init__(self, input_dim: int = 64, hidden_dim: int = 128):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.ReLU(),
            nn.Linear(hidden_dim // 4, 6)  # 6 engagement metrics
        )
        
    def forward(self, x):
        return torch.sigmoid(self.network(x))


class EffectEngagementMapper:
    """Maps effects to engagement using ML analysis"""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize effect engagement mapper.
        
        Args:
            model_path: Path to pre-trained model
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = EffectEngagementModel().to(self.device)
        self.optimizer = optim.Adam(self.model.parameters(), lr=0.001)
        self.criterion = nn.MSELoss()
        
        # Effect data storage
        self.effect_database = defaultdict(list)
        self.engagement_history = []
        
        # Platform-specific patterns
        self.platform_patterns = {
            'tiktok': {
                'preferred_effects': [EffectType.COLOR_FILTER, EffectType.SPEED_UP, EffectType.TRANSITION],
                'intensity_preference': 0.8,
                'duration_preference': 'short'
            },
            'youtube': {
                'preferred_effects': [EffectType.BRIGHTNESS, EffectType.CONTRAST, EffectType.AUDIO_FILTER],
                'intensity_preference': 0.6,
                'duration_preference': 'medium'
            },
            'instagram': {
                'preferred_effects': [EffectType.COLOR_FILTER, EffectType.VIGNETTE, EffectType.SATURATION],
                'intensity_preference': 0.7,
                'duration_preference': 'short'
            }
        }
        
        if model_path:
            self.load_model(model_path)
            
        logger.info("Effect engagement mapper initialized")
    
    def extract_effect_features(self, effect: EffectApplication) -> np.ndarray:
        """Extract features from effect application"""
        features = np.zeros(64)
        
        # Effect type encoding (one-hot)
        effect_types = list(EffectType)
        if effect.effect_type in effect_types:
            features[effect_types.index(effect.effect_type)] = 1.0
        
        # Intensity
        features[20] = effect.intensity
        
        # Timing features
        features[21] = effect.start_time / 60.0  # Normalized to minutes
        features[22] = effect.duration / 60.0
        
        # Platform encoding
        platforms = ['tiktok', 'youtube', 'instagram', 'other']
        platform = effect.platform.lower()
        if platform in platforms:
            features[23 + platforms.index(platform)] = 1.0
        else:
            features[26] = 1.0  # other
        
        # Content type encoding
        content_types = ['gaming', 'vlog', 'tutorial', 'music', 'comedy', 'other']
        content = effect.content_type.lower()
        if content in content_types:
            features[27 + content_types.index(content)] = 1.0
        else:
            features[32] = 1.0  # other
        
        # Parameter features
        param_features = self._extract_parameter_features(effect.parameters)
        features[33:63] = param_features[:30]  # Up to 30 parameter features
        
        return features
    
    def _extract_parameter_features(self, parameters: Dict[str, Any]) -> np.ndarray:
        """Extract features from effect parameters"""
        features = np.zeros(30)
        
        # Common parameter mappings
        param_map = {
            'strength': 0, 'opacity': 1, 'size': 2, 'angle': 3,
            'radius': 4, 'threshold': 5, 'gamma': 6, 'hue': 7,
            'lightness': 8, 'warmth': 9, 'fade_in': 10, 'fade_out': 11
        }
        
        for param, value in parameters.items():
            if param in param_map and isinstance(value, (int, float)):
                features[param_map[param]] = min(max(float(value), 0.0), 1.0)
        
        return features
    
    def predict_engagement(self, effect: EffectApplication) -> EngagementMetrics:
        """Predict engagement metrics for an effect"""
        features = self.extract_effect_features(effect)
        features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
        
        self.model.eval()
        with torch.no_grad():
            predictions = self.model(features_tensor).cpu().numpy()[0]
        
        return EngagementMetrics(
            retention_rate=predictions[0],
            completion_rate=predictions[1],
            replay_rate=predictions[2],
            share_rate=predictions[3],
            viral_score=predictions[4],
            platform_engagement=predictions[5]
        )
    
    def learn_from_performance(self, effect: EffectApplication, 
                             actual_metrics: EngagementMetrics):
        """Learn from actual effect performance"""
        features = self.extract_effect_features(effect)
        target = np.array([
            actual_metrics.retention_rate,
            actual_metrics.completion_rate,
            actual_metrics.replay_rate,
            actual_metrics.share_rate,
            actual_metrics.viral_score,
            actual_metrics.platform_engagement
        ])
        
        # Store for training
        self.effect_database[effect.effect_type].append({
            'features': features,
            'target': target,
            'effect': effect,
            'metrics': actual_metrics
        })
        
        # Update model
        self._update_model(features, target)
        
        logger.info(f"Learned from {effect.effect_type} effect performance")
    
    def _update_model(self, features: np.ndarray, target: np.ndarray):
        """Update model with new data"""
        features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
        target_tensor = torch.FloatTensor(target).unsqueeze(0).to(self.device)
        
        self.model.train()
        self.optimizer.zero_grad()
        
        predictions = self.model(features_tensor)
        loss = self.criterion(predictions, target_tensor)
        
        loss.backward()
        self.optimizer.step()
        
        return loss.item()
    
    def get_best_effects_for_content(self, content_type: str, 
                                   platform: str,
                                   count: int = 5) -> List[Dict[str, Any]]:
        """Get best effects for specific content and platform"""
        recommendations = []
        
        # Get platform preferences
        platform_prefs = self.platform_patterns.get(platform.lower(), {})
        preferred_effects = platform_prefs.get('preferred_effects', list(EffectType))
        
        for effect_type in preferred_effects[:count]:
            # Create sample effect
            sample_effect = EffectApplication(
                effect_type=effect_type,
                intensity=platform_prefs.get('intensity_preference', 0.7),
                start_time=0.0,
                duration=5.0,
                parameters={},
                platform=platform,
                content_type=content_type
            )
            
            # Predict engagement
            predicted_engagement = self.predict_engagement(sample_effect)
            
            recommendations.append({
                'effect_type': effect_type,
                'predicted_engagement': predicted_engagement,
                'confidence': self._calculate_confidence(effect_type, platform),
                'optimal_parameters': self._get_optimal_parameters(effect_type, platform)
            })
        
        # Sort by predicted engagement
        recommendations.sort(
            key=lambda x: x['predicted_engagement'].viral_score, 
            reverse=True
        )
        
        return recommendations
    
    def _calculate_confidence(self, effect_type: EffectType, platform: str) -> float:
        """Calculate confidence score for effect recommendation"""
        data_points = len(self.effect_database.get(effect_type, []))
        platform_data = sum(1 for entry in self.effect_database.get(effect_type, [])
                          if entry['effect'].platform.lower() == platform.lower())
        
        # Confidence based on data availability
        if data_points == 0:
            return 0.3  # Low confidence for new effects
        elif platform_data < 5:
            return 0.5  # Medium confidence
        else:
            return min(0.9, 0.5 + (platform_data / 20))  # High confidence
    
    def _get_optimal_parameters(self, effect_type: EffectType, 
                              platform: str) -> Dict[str, Any]:
        """Get optimal parameters for effect"""
        platform_prefs = self.platform_patterns.get(platform.lower(), {})
        
        base_params = {
            'intensity': platform_prefs.get('intensity_preference', 0.7),
            'duration': 5.0 if platform_prefs.get('duration_preference') == 'short' else 10.0
        }
        
        # Effect-specific parameters
        if effect_type == EffectType.COLOR_FILTER:
            base_params.update({
                'warmth': 0.6,
                'saturation': 0.8,
                'brightness': 0.1
            })
        elif effect_type == EffectType.BLUR:
            base_params.update({
                'radius': 3.0,
                'opacity': 0.7
            })
        elif effect_type == EffectType.TRANSITION:
            base_params.update({
                'fade_in': 0.5,
                'fade_out': 0.5
            })
        
        return base_params
    
    def analyze_effect_trends(self, timeframe_days: int = 30) -> Dict[str, Any]:
        """Analyze effect trends over time"""
        trends = {
            'trending_effects': [],
            'declining_effects': [],
            'platform_preferences': {},
            'content_type_patterns': {}
        }
        
        # Analyze effect performance over time
        for effect_type, data in self.effect_database.items():
            recent_performance = [
                entry['metrics'].viral_score 
                for entry in data[-timeframe_days:]
            ]
            
            if recent_performance:
                avg_performance = np.mean(recent_performance)
                if avg_performance > 0.7:
                    trends['trending_effects'].append({
                        'effect': effect_type,
                        'performance': avg_performance,
                        'data_points': len(recent_performance)
                    })
                elif avg_performance < 0.4:
                    trends['declining_effects'].append({
                        'effect': effect_type,
                        'performance': avg_performance,
                        'data_points': len(recent_performance)
                    })
        
        return trends
    
    def save_model(self, path: str):
        """Save model and training data"""
        checkpoint = {
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'effect_database': dict(self.effect_database),
            'platform_patterns': self.platform_patterns
        }
        torch.save(checkpoint, path)
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str):
        """Load model and training data"""
        try:
            checkpoint = torch.load(path, map_location=self.device)
            self.model.load_state_dict(checkpoint['model_state_dict'])
            self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
            self.effect_database = defaultdict(list, checkpoint.get('effect_database', {}))
            self.platform_patterns = checkpoint.get('platform_patterns', self.platform_patterns)
            logger.info(f"Model loaded from {path}")
        except Exception as e:
            logger.warning(f"Could not load model from {path}: {e}")