"""Clip Engagement Prediction Model.

This module predicts engagement metrics for video clips based on multi-modal features
and learned patterns from successful content.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
import logging

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager
from ..features.engagement_predictor import EngagementPredictor as BaseEngagementPredictor


@dataclass
class ClipEngagementMetrics:
    """Predicted engagement metrics for a video clip."""
    view_probability: float
    completion_rate: float
    like_rate: float
    share_rate: float
    comment_rate: float
    save_rate: float
    replay_probability: float
    viral_score: float
    platform_scores: Dict[str, float]
    audience_fit: Dict[str, float]
    optimal_duration: float
    confidence_scores: Dict[str, float]


class MultiModalEngagementNetwork(nn.Module):
    """Deep learning model for multi-modal engagement prediction."""
    
    def __init__(self, visual_dim: int = 512, audio_dim: int = 128, 
                 text_dim: int = 384, hidden_dim: int = 512):
        super().__init__()
        
        # Modal-specific encoders
        self.visual_encoder = nn.Sequential(
            nn.Linear(visual_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2)
        )
        
        self.audio_encoder = nn.Sequential(
            nn.Linear(audio_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim // 2, hidden_dim // 2)
        )
        
        self.text_encoder = nn.Sequential(
            nn.Linear(text_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim // 2, hidden_dim // 2)
        )
        
        # Cross-modal attention
        self.cross_attention = nn.MultiheadAttention(
            embed_dim=hidden_dim // 2,
            num_heads=8,
            batch_first=True
        )
        
        # Temporal modeling
        self.temporal_lstm = nn.LSTM(
            hidden_dim // 2 * 3,  # Concatenated modalities
            hidden_dim,
            num_layers=2,
            batch_first=True,
            bidirectional=True
        )
        
        # Engagement metric predictors
        self.metric_predictors = nn.ModuleDict({
            'view_probability': self._create_predictor(hidden_dim * 2, 1),
            'completion_rate': self._create_predictor(hidden_dim * 2, 1),
            'like_rate': self._create_predictor(hidden_dim * 2, 1),
            'share_rate': self._create_predictor(hidden_dim * 2, 1),
            'comment_rate': self._create_predictor(hidden_dim * 2, 1),
            'save_rate': self._create_predictor(hidden_dim * 2, 1),
            'replay_probability': self._create_predictor(hidden_dim * 2, 1),
            'viral_score': self._create_predictor(hidden_dim * 2, 1)
        })
        
        # Platform-specific heads
        self.platform_heads = nn.ModuleDict({
            'tiktok': self._create_predictor(hidden_dim * 2, 1),
            'youtube_shorts': self._create_predictor(hidden_dim * 2, 1),
            'instagram_reels': self._create_predictor(hidden_dim * 2, 1),
            'youtube': self._create_predictor(hidden_dim * 2, 1)
        })
        
        # Audience demographic predictors
        self.audience_heads = nn.ModuleDict({
            'gen_z': self._create_predictor(hidden_dim * 2, 1),
            'millennials': self._create_predictor(hidden_dim * 2, 1),
            'gen_x': self._create_predictor(hidden_dim * 2, 1),
            'general': self._create_predictor(hidden_dim * 2, 1)
        })
        
        # Duration optimizer
        self.duration_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 1)
        )
        
    def _create_predictor(self, input_dim: int, output_dim: int) -> nn.Module:
        """Create a predictor head."""
        return nn.Sequential(
            nn.Linear(input_dim, input_dim // 2),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(input_dim // 2, input_dim // 4),
            nn.ReLU(),
            nn.Linear(input_dim // 4, output_dim),
            nn.Sigmoid()
        )
        
    def forward(self, visual_features: torch.Tensor, audio_features: torch.Tensor,
                text_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass for engagement prediction.
        
        Args:
            visual_features: Visual features [batch, seq_len, visual_dim]
            audio_features: Audio features [batch, seq_len, audio_dim]
            text_features: Text features [batch, seq_len, text_dim]
            
        Returns:
            Dictionary of predicted engagement metrics
        """
        # Encode each modality
        visual_encoded = self.visual_encoder(visual_features)
        audio_encoded = self.audio_encoder(audio_features)
        text_encoded = self.text_encoder(text_features)
        
        # Apply cross-modal attention
        visual_attended, _ = self.cross_attention(
            visual_encoded, audio_encoded, audio_encoded
        )
        
        # Concatenate modalities
        combined_features = torch.cat([
            visual_attended, audio_encoded, text_encoded
        ], dim=-1)
        
        # Temporal modeling
        lstm_out, (h_n, c_n) = self.temporal_lstm(combined_features)
        
        # Global representation (concatenate final hidden states)
        global_repr = torch.cat([h_n[-2], h_n[-1]], dim=-1)
        
        # Predict engagement metrics
        predictions = {}
        
        # Core metrics
        for metric, predictor in self.metric_predictors.items():
            predictions[metric] = predictor(global_repr)
            
        # Platform scores
        platform_scores = {}
        for platform, head in self.platform_heads.items():
            platform_scores[platform] = head(global_repr)
        predictions['platform_scores'] = platform_scores
        
        # Audience fit
        audience_scores = {}
        for audience, head in self.audience_heads.items():
            audience_scores[audience] = head(global_repr)
        predictions['audience_scores'] = audience_scores
        
        # Optimal duration
        predictions['optimal_duration'] = self.duration_predictor(global_repr)
        
        return predictions


class ClipEngagementPredictor(BaseModel):
    """Predicts engagement metrics for video clips."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize base engagement predictor for feature extraction
        self.base_predictor = BaseEngagementPredictor(config)
        
        # Initialize multi-modal network
        self.model = MultiModalEngagementNetwork(
            visual_dim=self.config.get('visual_dim', 512),
            audio_dim=self.config.get('audio_dim', 128),
            text_dim=self.config.get('text_dim', 384),
            hidden_dim=self.config.get('engagement_hidden_dim', 512)
        )
        
        # Move to GPU if available
        self.device = self.gpu_manager.get_optimal_device()
        self.model.to(self.device)
        
        # Engagement thresholds
        self.thresholds = self._initialize_thresholds()
        
    def _initialize_thresholds(self) -> Dict[str, Dict[str, float]]:
        """Initialize engagement thresholds for different platforms."""
        return {
            'tiktok': {
                'view_probability': 0.7,
                'completion_rate': 0.6,
                'like_rate': 0.08,
                'share_rate': 0.02,
                'comment_rate': 0.01,
                'viral_threshold': 0.8
            },
            'youtube_shorts': {
                'view_probability': 0.6,
                'completion_rate': 0.5,
                'like_rate': 0.05,
                'share_rate': 0.01,
                'comment_rate': 0.005,
                'viral_threshold': 0.75
            },
            'instagram_reels': {
                'view_probability': 0.65,
                'completion_rate': 0.55,
                'like_rate': 0.1,
                'share_rate': 0.03,
                'comment_rate': 0.02,
                'viral_threshold': 0.77
            }
        }
        
    def predict_engagement(self, clip_features: Dict[str, np.ndarray],
                         duration: float) -> ClipEngagementMetrics:
        """Predict engagement metrics for a video clip.
        
        Args:
            clip_features: Dictionary containing visual, audio, and text features
            duration: Clip duration in seconds
            
        Returns:
            ClipEngagementMetrics with all predictions
        """
        # Prepare features
        visual_features = self._prepare_visual_features(clip_features)
        audio_features = self._prepare_audio_features(clip_features)
        text_features = self._prepare_text_features(clip_features)
        
        # Run model prediction
        predictions = self._run_prediction(visual_features, audio_features, text_features)
        
        # Calculate confidence scores
        confidence_scores = self._calculate_confidence(predictions, clip_features)
        
        # Adjust for duration
        predictions = self._adjust_for_duration(predictions, duration)
        
        # Create metrics object
        metrics = ClipEngagementMetrics(
            view_probability=float(predictions['view_probability']),
            completion_rate=float(predictions['completion_rate']),
            like_rate=float(predictions['like_rate']),
            share_rate=float(predictions['share_rate']),
            comment_rate=float(predictions['comment_rate']),
            save_rate=float(predictions['save_rate']),
            replay_probability=float(predictions['replay_probability']),
            viral_score=float(predictions['viral_score']),
            platform_scores=predictions['platform_scores'],
            audience_fit=predictions['audience_scores'],
            optimal_duration=float(predictions['optimal_duration']) * 60,  # Convert to seconds
            confidence_scores=confidence_scores
        )
        
        return metrics
        
    def _prepare_visual_features(self, clip_features: Dict[str, np.ndarray]) -> torch.Tensor:
        """Prepare visual features for the model."""
        visual_features = clip_features.get('visual_features', np.array([]))
        
        if len(visual_features) == 0:
            # Create dummy features if not available
            visual_features = np.zeros((1, self.config.get('visual_dim', 512)))
            
        # Ensure correct shape [1, seq_len, feature_dim]
        if len(visual_features.shape) == 2:
            visual_features = visual_features[np.newaxis, :]
        elif len(visual_features.shape) == 1:
            visual_features = visual_features[np.newaxis, np.newaxis, :]
            
        return torch.FloatTensor(visual_features).to(self.device)
        
    def _prepare_audio_features(self, clip_features: Dict[str, np.ndarray]) -> torch.Tensor:
        """Prepare audio features for the model."""
        audio_features = clip_features.get('audio_features', np.array([]))
        
        if len(audio_features) == 0:
            # Create dummy features if not available
            audio_features = np.zeros((1, self.config.get('audio_dim', 128)))
            
        # Ensure correct shape
        if len(audio_features.shape) == 2:
            audio_features = audio_features[np.newaxis, :]
        elif len(audio_features.shape) == 1:
            audio_features = audio_features[np.newaxis, np.newaxis, :]
            
        return torch.FloatTensor(audio_features).to(self.device)
        
    def _prepare_text_features(self, clip_features: Dict[str, np.ndarray]) -> torch.Tensor:
        """Prepare text features for the model."""
        text_features = clip_features.get('text_features', np.array([]))
        
        if len(text_features) == 0:
            # Create dummy features if not available
            text_features = np.zeros((1, self.config.get('text_dim', 384)))
            
        # Ensure correct shape
        if len(text_features.shape) == 2:
            text_features = text_features[np.newaxis, :]
        elif len(text_features.shape) == 1:
            text_features = text_features[np.newaxis, np.newaxis, :]
            
        return torch.FloatTensor(text_features).to(self.device)
        
    def _run_prediction(self, visual_features: torch.Tensor, 
                       audio_features: torch.Tensor,
                       text_features: torch.Tensor) -> Dict[str, Any]:
        """Run the model to get predictions."""
        self.model.eval()
        
        with torch.no_grad():
            outputs = self.model(visual_features, audio_features, text_features)
            
            # Convert to Python values
            predictions = {}
            for key, value in outputs.items():
                if key in ['platform_scores', 'audience_scores']:
                    predictions[key] = {
                        k: float(v.squeeze().cpu().numpy())
                        for k, v in value.items()
                    }
                else:
                    predictions[key] = float(value.squeeze().cpu().numpy())
                    
        return predictions
        
    def _calculate_confidence(self, predictions: Dict[str, Any],
                            clip_features: Dict[str, np.ndarray]) -> Dict[str, float]:
        """Calculate confidence scores for predictions."""
        confidence_scores = {}
        
        # Base confidence on feature quality
        feature_quality = self._assess_feature_quality(clip_features)
        
        # Confidence for each metric
        for metric in ['view_probability', 'completion_rate', 'like_rate', 
                      'share_rate', 'comment_rate', 'viral_score']:
            if metric in predictions:
                # Higher confidence for predictions closer to 0.5 (more certain)
                certainty = 1.0 - 2 * abs(predictions[metric] - 0.5)
                confidence_scores[metric] = feature_quality * (0.5 + 0.5 * certainty)
                
        return confidence_scores
        
    def _assess_feature_quality(self, clip_features: Dict[str, np.ndarray]) -> float:
        """Assess the quality of input features."""
        quality_factors = []
        
        # Check visual features
        visual_features = clip_features.get('visual_features', np.array([]))
        if len(visual_features) > 0:
            visual_quality = min(1.0, len(visual_features) / 100)  # At least 100 frames
            quality_factors.append(visual_quality)
        else:
            quality_factors.append(0.3)
            
        # Check audio features
        audio_features = clip_features.get('audio_features', np.array([]))
        if len(audio_features) > 0:
            audio_quality = min(1.0, len(audio_features) / 50)
            quality_factors.append(audio_quality)
        else:
            quality_factors.append(0.3)
            
        # Check text features
        text_features = clip_features.get('text_features', np.array([]))
        if len(text_features) > 0:
            quality_factors.append(1.0)
        else:
            quality_factors.append(0.5)
            
        return np.mean(quality_factors)
        
    def _adjust_for_duration(self, predictions: Dict[str, Any], duration: float) -> Dict[str, Any]:
        """Adjust predictions based on clip duration."""
        # Platform-specific duration preferences
        platform_duration_factors = {
            'tiktok': self._calculate_duration_factor(duration, optimal=15, range=30),
            'youtube_shorts': self._calculate_duration_factor(duration, optimal=30, range=30),
            'instagram_reels': self._calculate_duration_factor(duration, optimal=20, range=40),
            'youtube': self._calculate_duration_factor(duration, optimal=120, range=180)
        }
        
        # Adjust platform scores
        if 'platform_scores' in predictions:
            for platform, factor in platform_duration_factors.items():
                if platform in predictions['platform_scores']:
                    predictions['platform_scores'][platform] *= factor
                    
        # Adjust completion rate based on duration
        if duration > 60:
            predictions['completion_rate'] *= 0.8  # Longer videos have lower completion
        elif duration < 10:
            predictions['completion_rate'] *= 0.9  # Very short videos may seem incomplete
            
        return predictions
        
    def _calculate_duration_factor(self, duration: float, optimal: float, range: float) -> float:
        """Calculate duration adjustment factor."""
        deviation = abs(duration - optimal)
        factor = 1.0 - (deviation / range)
        return max(0.5, min(1.0, factor))
        
    def compare_clips(self, clips: List[Dict[str, Any]]) -> List[Tuple[int, ClipEngagementMetrics]]:
        """Compare multiple clips and rank by engagement potential.
        
        Args:
            clips: List of clip dictionaries with features and duration
            
        Returns:
            List of (index, metrics) tuples sorted by viral score
        """
        results = []
        
        for i, clip in enumerate(clips):
            metrics = self.predict_engagement(
                clip['features'],
                clip['duration']
            )
            results.append((i, metrics))
            
        # Sort by viral score
        results.sort(key=lambda x: x[1].viral_score, reverse=True)
        
        return results
        
    def get_optimization_suggestions(self, metrics: ClipEngagementMetrics,
                                   target_platform: str = 'general') -> List[str]:
        """Get suggestions to improve engagement metrics.
        
        Args:
            metrics: Current engagement metrics
            target_platform: Target platform for optimization
            
        Returns:
            List of optimization suggestions
        """
        suggestions = []
        
        # Check against platform thresholds
        if target_platform in self.thresholds:
            thresholds = self.thresholds[target_platform]
            
            if metrics.view_probability < thresholds['view_probability']:
                suggestions.append("Improve thumbnail/first frame appeal")
                suggestions.append("Add more compelling visual hook in first 3 seconds")
                
            if metrics.completion_rate < thresholds['completion_rate']:
                suggestions.append(f"Consider shorter duration (current optimal: {metrics.optimal_duration:.1f}s)")
                suggestions.append("Add more pacing variations to maintain interest")
                
            if metrics.like_rate < thresholds['like_rate']:
                suggestions.append("Increase emotional peaks or surprise elements")
                suggestions.append("Add more relatable or inspiring content")
                
            if metrics.share_rate < thresholds['share_rate']:
                suggestions.append("Add shareable moments (humor, shock, inspiration)")
                suggestions.append("Include call-to-action for sharing")
                
        # Platform-specific suggestions
        if target_platform == 'tiktok' and metrics.platform_scores.get('tiktok', 0) < 0.7:
            suggestions.append("Add trending audio or music")
            suggestions.append("Use vertical format with dynamic text overlays")
            
        elif target_platform == 'youtube_shorts' and metrics.platform_scores.get('youtube_shorts', 0) < 0.7:
            suggestions.append("Add clear value proposition in first 5 seconds")
            suggestions.append("Include educational or tutorial elements")
            
        # Audience-specific suggestions
        max_audience = max(metrics.audience_fit.items(), key=lambda x: x[1])
        if max_audience[0] == 'gen_z' and max_audience[1] > 0.7:
            suggestions.append("Add more fast-paced editing and transitions")
            suggestions.append("Include trending memes or cultural references")
            
        return suggestions