"""
Emotion to Engagement Mapping System

This module learns the relationship between emotional expressions and 
engagement metrics to predict and optimize content performance.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging
from datetime import datetime
import json

from ..core.base_model import BaseModel
from ..core.interfaces import ModelOutput
from ..features.feature_vector import FeatureVector
from ..features.feature_vector import create_feature_vector
from ..patterns.pattern_database import PatternDatabase


logger = logging.getLogger(__name__)


@dataclass
class EmotionEngagementData:
    """Stores emotion and engagement correlation data"""
    emotion_type: str
    emotion_intensity: float
    engagement_score: float
    platform: str
    content_type: str
    timestamp: datetime
    audience_demographics: Optional[Dict[str, Any]] = None
    additional_metrics: Optional[Dict[str, float]] = None


class EmotionEngagementNetwork(nn.Module):
    """Neural network for emotion-engagement mapping"""
    
    def __init__(self, input_dim: int = 128, hidden_dim: int = 256, output_dim: int = 1):
        super().__init__()
        
        # Multi-layer network with dropout for generalization
        self.fc1 = nn.Linear(input_dim, hidden_dim)
        self.bn1 = nn.BatchNorm1d(hidden_dim)
        self.dropout1 = nn.Dropout(0.3)
        
        self.fc2 = nn.Linear(hidden_dim, hidden_dim // 2)
        self.bn2 = nn.BatchNorm1d(hidden_dim // 2)
        self.dropout2 = nn.Dropout(0.2)
        
        self.fc3 = nn.Linear(hidden_dim // 2, hidden_dim // 4)
        self.bn3 = nn.BatchNorm1d(hidden_dim // 4)
        
        self.fc_out = nn.Linear(hidden_dim // 4, output_dim)
        
        # Attention mechanism for important features
        self.attention = nn.MultiheadAttention(input_dim, num_heads=4, batch_first=True)
        
    def forward(self, x: torch.Tensor, emotion_features: Optional[torch.Tensor] = None) -> torch.Tensor:
        # Apply attention if emotion features provided
        if emotion_features is not None:
            x, _ = self.attention(x.unsqueeze(1), emotion_features.unsqueeze(1), emotion_features.unsqueeze(1))
            x = x.squeeze(1)
        
        # Forward through network
        x = F.relu(self.bn1(self.fc1(x)))
        x = self.dropout1(x)
        
        x = F.relu(self.bn2(self.fc2(x)))
        x = self.dropout2(x)
        
        x = F.relu(self.bn3(self.fc3(x)))
        
        # Sigmoid for engagement score (0-1)
        return torch.sigmoid(self.fc_out(x))


class EmotionEngagementMapper(BaseModel):
    """Maps emotions to engagement predictions with continuous learning"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        self.emotion_categories = [
            'joy', 'surprise', 'anger', 'sadness', 'fear', 
            'disgust', 'contempt', 'excitement', 'anticipation', 'trust'
        ]
        
        self.platform_weights = {
            'tiktok': {'joy': 1.2, 'surprise': 1.3, 'excitement': 1.4},
            'youtube': {'trust': 1.2, 'anticipation': 1.1, 'joy': 1.1},
            'instagram': {'joy': 1.3, 'excitement': 1.2, 'surprise': 1.1},
            'twitter': {'anger': 1.2, 'surprise': 1.3, 'contempt': 1.1},
            'default': {'joy': 1.0, 'surprise': 1.0, 'excitement': 1.0}
        }
        
        # Initialize neural network
        self.model = EmotionEngagementNetwork()
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
        
        # Pattern database for historical patterns
        self.pattern_db = PatternDatabase()
        
        # Engagement history for learning
        self.engagement_history: List[EmotionEngagementData] = []
        
        # Platform-specific models
        self.platform_models: Dict[str, EmotionEngagementNetwork] = {}
        
        # Content type specific adjustments
        self.content_type_adjustments = {
            'tutorial': {'trust': 1.3, 'anticipation': 1.2},
            'entertainment': {'joy': 1.3, 'surprise': 1.4, 'excitement': 1.5},
            'news': {'surprise': 1.2, 'anger': 1.1, 'fear': 1.1},
            'motivational': {'excitement': 1.4, 'joy': 1.3, 'anticipation': 1.3},
            'comedy': {'joy': 1.5, 'surprise': 1.3},
            'drama': {'sadness': 1.2, 'anger': 1.1, 'fear': 1.1}
        }
        
    def map_emotion_to_engagement(
        self,
        emotion_data: Dict[str, float],
        platform: str = 'default',
        content_type: str = 'general',
        context_features: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """Map emotion data to predicted engagement score"""
        
        try:
            # Create feature vector from emotion data
            emotion_vector = self._create_emotion_vector(emotion_data, platform, content_type)
            
            # Get platform-specific model or default
            model = self.platform_models.get(platform, self.model)
            
            # Convert to tensor
            emotion_tensor = torch.FloatTensor(emotion_vector).unsqueeze(0)
            
            # Add context features if provided
            if context_features is not None:
                context_tensor = torch.FloatTensor(context_features).unsqueeze(0)
            else:
                context_tensor = None
            
            # Get engagement prediction
            model.eval()
            with torch.no_grad():
                engagement_score = model(emotion_tensor, context_tensor).item()
            
            # Apply platform and content type adjustments
            adjusted_score = self._apply_adjustments(
                engagement_score, emotion_data, platform, content_type
            )
            
            # Get historical performance for similar emotions
            historical_performance = self._get_historical_performance(
                emotion_data, platform, content_type
            )
            
            # Calculate confidence based on historical data
            confidence = self._calculate_confidence(
                emotion_data, platform, content_type
            )
            
            return {
                'engagement_score': adjusted_score,
                'raw_score': engagement_score,
                'confidence': confidence,
                'platform_boost': self._calculate_platform_boost(emotion_data, platform),
                'dominant_emotion': max(emotion_data, key=emotion_data.get),
                'emotion_intensity': max(emotion_data.values()),
                'historical_average': historical_performance,
                'recommendations': self._generate_recommendations(
                    emotion_data, adjusted_score, platform, content_type
                )
            }
            
        except Exception as e:
            logger.error(f"Error mapping emotion to engagement: {str(e)}")
            return {
                'engagement_score': 0.5,
                'error': str(e),
                'confidence': 0.0
            }
    
    def learn_from_feedback(
        self,
        emotion_data: Dict[str, float],
        actual_engagement: float,
        platform: str,
        content_type: str,
        additional_metrics: Optional[Dict[str, float]] = None
    ):
        """Learn from actual engagement data to improve predictions"""
        
        # Store in history
        engagement_data = EmotionEngagementData(
            emotion_type=max(emotion_data, key=emotion_data.get),
            emotion_intensity=max(emotion_data.values()),
            engagement_score=actual_engagement,
            platform=platform,
            content_type=content_type,
            timestamp=datetime.now(),
            additional_metrics=additional_metrics
        )
        self.engagement_history.append(engagement_data)
        
        # Update model with new data
        self._update_model(emotion_data, actual_engagement, platform, content_type)
        
        # Update platform-specific patterns
        self._update_platform_patterns(emotion_data, actual_engagement, platform)
        
        # Store successful patterns
        if actual_engagement > 0.7:  # High engagement threshold
            self.pattern_db.add_pattern(
                'emotion_engagement',
                {
                    'emotions': emotion_data,
                    'platform': platform,
                    'content_type': content_type,
                    'engagement': actual_engagement
                }
            )
    
    def _create_emotion_vector(
        self,
        emotion_data: Dict[str, float],
        platform: str,
        content_type: str
    ) -> np.ndarray:
        """Create feature vector from emotion data"""
        
        # Base emotion features
        emotion_features = []
        for emotion in self.emotion_categories:
            emotion_features.append(emotion_data.get(emotion, 0.0))
        
        # Add emotion statistics
        emotion_values = list(emotion_data.values())
        if emotion_values:
            emotion_features.extend([
                np.mean(emotion_values),      # Average emotion intensity
                np.std(emotion_values),       # Emotion variance
                max(emotion_values),          # Peak emotion
                min(emotion_values),          # Minimum emotion
                len([v for v in emotion_values if v > 0.5])  # Count of strong emotions
            ])
        else:
            emotion_features.extend([0.0] * 5)
        
        # Platform encoding (one-hot)
        platforms = ['tiktok', 'youtube', 'instagram', 'twitter', 'default']
        platform_features = [1.0 if p == platform else 0.0 for p in platforms]
        
        # Content type encoding
        content_types = ['tutorial', 'entertainment', 'news', 'motivational', 'comedy', 'drama', 'general']
        content_features = [1.0 if c == content_type else 0.0 for c in content_types]
        
        # Combine all features
        all_features = emotion_features + platform_features + content_features
        
        # Pad to fixed size
        feature_vector = np.zeros(128)
        feature_vector[:len(all_features)] = all_features
        
        return feature_vector
    
    def _apply_adjustments(
        self,
        base_score: float,
        emotion_data: Dict[str, float],
        platform: str,
        content_type: str
    ) -> float:
        """Apply platform and content type adjustments to engagement score"""
        
        adjusted_score = base_score
        
        # Apply platform weights
        platform_weights = self.platform_weights.get(platform, self.platform_weights['default'])
        for emotion, value in emotion_data.items():
            if emotion in platform_weights:
                adjusted_score += value * (platform_weights[emotion] - 1.0) * 0.1
        
        # Apply content type adjustments
        if content_type in self.content_type_adjustments:
            content_weights = self.content_type_adjustments[content_type]
            for emotion, value in emotion_data.items():
                if emotion in content_weights:
                    adjusted_score += value * (content_weights[emotion] - 1.0) * 0.1
        
        # Ensure score stays in valid range
        return np.clip(adjusted_score, 0.0, 1.0)
    
    def _calculate_platform_boost(
        self,
        emotion_data: Dict[str, float],
        platform: str
    ) -> float:
        """Calculate platform-specific boost for emotions"""
        
        boost = 0.0
        platform_weights = self.platform_weights.get(platform, self.platform_weights['default'])
        
        for emotion, value in emotion_data.items():
            if emotion in platform_weights:
                boost += value * (platform_weights[emotion] - 1.0)
        
        return boost
    
    def _get_historical_performance(
        self,
        emotion_data: Dict[str, float],
        platform: str,
        content_type: str
    ) -> float:
        """Get average historical performance for similar emotions"""
        
        if not self.engagement_history:
            return 0.5  # Default neutral score
        
        # Find similar historical entries
        dominant_emotion = max(emotion_data, key=emotion_data.get) if emotion_data else 'neutral'
        
        similar_entries = [
            entry for entry in self.engagement_history
            if entry.emotion_type == dominant_emotion
            and entry.platform == platform
            and entry.content_type == content_type
        ]
        
        if not similar_entries:
            # Fallback to platform only
            similar_entries = [
                entry for entry in self.engagement_history
                if entry.emotion_type == dominant_emotion
                and entry.platform == platform
            ]
        
        if similar_entries:
            return np.mean([entry.engagement_score for entry in similar_entries])
        
        return 0.5
    
    def _calculate_confidence(
        self,
        emotion_data: Dict[str, float],
        platform: str,
        content_type: str
    ) -> float:
        """Calculate confidence in the prediction"""
        
        # Base confidence on amount of historical data
        dominant_emotion = max(emotion_data, key=emotion_data.get) if emotion_data else 'neutral'
        
        similar_count = len([
            entry for entry in self.engagement_history
            if entry.emotion_type == dominant_emotion
            and entry.platform == platform
        ])
        
        # Logarithmic confidence growth
        data_confidence = min(1.0, np.log1p(similar_count) / np.log(100))
        
        # Confidence based on emotion intensity
        max_intensity = max(emotion_data.values()) if emotion_data else 0.0
        intensity_confidence = max_intensity
        
        # Combined confidence
        return (data_confidence + intensity_confidence) / 2
    
    def _generate_recommendations(
        self,
        emotion_data: Dict[str, float],
        engagement_score: float,
        platform: str,
        content_type: str
    ) -> List[str]:
        """Generate recommendations for improving engagement"""
        
        recommendations = []
        
        # Low engagement recommendations
        if engagement_score < 0.5:
            platform_weights = self.platform_weights.get(platform, self.platform_weights['default'])
            
            # Recommend emotions that perform well on platform
            top_platform_emotions = sorted(
                platform_weights.items(),
                key=lambda x: x[1],
                reverse=True
            )[:3]
            
            for emotion, weight in top_platform_emotions:
                if emotion_data.get(emotion, 0) < 0.3:
                    recommendations.append(
                        f"Increase {emotion} content - performs {weight:.0%} better on {platform}"
                    )
        
        # Content type specific recommendations
        if content_type in self.content_type_adjustments:
            content_weights = self.content_type_adjustments[content_type]
            for emotion, weight in content_weights.items():
                if weight > 1.2 and emotion_data.get(emotion, 0) < 0.3:
                    recommendations.append(
                        f"Add more {emotion} for {content_type} content"
                    )
        
        # Intensity recommendations
        max_intensity = max(emotion_data.values()) if emotion_data else 0.0
        if max_intensity < 0.5:
            recommendations.append("Increase emotional intensity for better engagement")
        
        return recommendations[:5]  # Limit to top 5 recommendations
    
    def _update_model(
        self,
        emotion_data: Dict[str, float],
        actual_engagement: float,
        platform: str,
        content_type: str
    ):
        """Update the neural network with new training data"""
        
        # Create feature vector
        emotion_vector = self._create_emotion_vector(emotion_data, platform, content_type)
        
        # Get or create platform-specific model
        if platform not in self.platform_models:
            self.platform_models[platform] = EmotionEngagementNetwork()
            
        model = self.platform_models.get(platform, self.model)
        
        # Convert to tensors
        input_tensor = torch.FloatTensor(emotion_vector).unsqueeze(0)
        target_tensor = torch.FloatTensor([actual_engagement]).unsqueeze(0)
        
        # Training step
        model.train()
        self.optimizer.zero_grad()
        
        output = model(input_tensor)
        loss = F.mse_loss(output, target_tensor)
        
        loss.backward()
        self.optimizer.step()
        
        logger.info(f"Updated model with new data - Loss: {loss.item():.4f}")
    
    def _update_platform_patterns(
        self,
        emotion_data: Dict[str, float],
        actual_engagement: float,
        platform: str
    ):
        """Update platform-specific emotion patterns"""
        
        # Only update if engagement is significantly different from expected
        if actual_engagement > 0.7:  # High engagement
            dominant_emotion = max(emotion_data, key=emotion_data.get)
            
            # Increase weight for successful emotion on platform
            if platform in self.platform_weights:
                current_weight = self.platform_weights[platform].get(dominant_emotion, 1.0)
                # Gradual update
                new_weight = current_weight * 0.95 + actual_engagement * 1.5 * 0.05
                self.platform_weights[platform][dominant_emotion] = new_weight
    
    def get_platform_insights(self, platform: str) -> Dict[str, Any]:
        """Get platform-specific emotion insights"""
        
        platform_data = [
            entry for entry in self.engagement_history
            if entry.platform == platform
        ]
        
        if not platform_data:
            return {'message': 'No data available for platform'}
        
        # Emotion performance by platform
        emotion_performance = {}
        for emotion in self.emotion_categories:
            emotion_entries = [
                entry for entry in platform_data
                if entry.emotion_type == emotion
            ]
            if emotion_entries:
                emotion_performance[emotion] = {
                    'average_engagement': np.mean([e.engagement_score for e in emotion_entries]),
                    'sample_size': len(emotion_entries),
                    'trend': self._calculate_trend([e.engagement_score for e in emotion_entries])
                }
        
        return {
            'platform': platform,
            'total_samples': len(platform_data),
            'emotion_performance': emotion_performance,
            'top_emotions': sorted(
                emotion_performance.items(),
                key=lambda x: x[1]['average_engagement'],
                reverse=True
            )[:5],
            'platform_weights': self.platform_weights.get(platform, {})
        }
    
    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend direction from values"""
        
        if len(values) < 3:
            return 'insufficient_data'
        
        # Simple linear regression
        x = np.arange(len(values))
        slope = np.polyfit(x, values, 1)[0]
        
        if slope > 0.01:
            return 'improving'
        elif slope < -0.01:
            return 'declining'
        else:
            return 'stable'
    
    def forward(self, features: FeatureVector) -> ModelOutput:
        """Process features through the model"""
        
        # Extract emotion data from features
        emotion_data = features.metadata.get('emotions', {})
        platform = features.metadata.get('platform', 'default')
        content_type = features.metadata.get('content_type', 'general')
        
        # Get engagement mapping
        result = self.map_emotion_to_engagement(
            emotion_data, platform, content_type, features.visual_features
        )
        
        return ModelOutput(
            predictions={'engagement_score': result['engagement_score']},
            confidence=result['confidence'],
            metadata=result
        )