"""
Success Predictor
================

Multi-factor success prediction system with ML models.
"""

import torch
import torch.nn as nn
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from pathlib import Path
from datetime import datetime

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager
from ..features.feature_vector import FeatureVector

logger = logging.getLogger(__name__)


class SuccessPredictorNetwork(nn.Module):
    """Neural network for success prediction."""
    
    def __init__(self, input_dim: int, hidden_dims: List[int] = [512, 256, 128]):
        super().__init__()
        
        layers = []
        prev_dim = input_dim
        
        for hidden_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.BatchNorm1d(hidden_dim)
            ])
            prev_dim = hidden_dim
            
        # Output layer for success probability
        layers.append(nn.Linear(prev_dim, 1))
        layers.append(nn.Sigmoid())
        
        self.network = nn.Sequential(*layers)
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class SuccessPredictor(BaseModel):
    """Multi-factor success prediction system."""
    
    def __init__(self, config: Dict[str, Any] = None, gpu_manager: Optional[GPUManager] = None):
        """
        Initialize success predictor.
        
        Args:
            config: Configuration dictionary
            gpu_manager: GPU manager instance
        """
        default_config = {
            'name': 'SuccessPredictor',
            'version': '1.0.0',
            'input_dim': 512,
            'hidden_dims': [512, 256, 128],
            'learning_rate': 1e-4,
            'weight_decay': 1e-5,
            'success_factors': {
                'content_quality': 0.25,
                'viral_patterns': 0.20,
                'platform_alignment': 0.15,
                'emotional_engagement': 0.15,
                'technical_quality': 0.10,
                'timing_optimization': 0.10,
                'trend_alignment': 0.05
            }
        }
        
        if config:
            default_config.update(config)
            
        super().__init__(default_config, gpu_manager)
        
        # Initialize network after super().__init__()
        self.network = SuccessPredictorNetwork(
            input_dim=self.config['input_dim'],
            hidden_dims=self.config['hidden_dims']
        )
        
        # Success factors
        self.success_factors = self.config['success_factors']
        
        # Feature extractors
        self.feature_weights = {}
        self.historical_data = []
        
        # Performance tracking
        self.prediction_history = []
        self.accuracy_metrics = {
            'total_predictions': 0,
            'correct_predictions': 0,
            'accuracy': 0.0,
            'precision': 0.0,
            'recall': 0.0,
            'f1_score': 0.0
        }
        
        # Move network to device
        self.network.to(self.device)
        
    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        """Forward pass through success predictor."""
        return self.network(inputs)
        
    def predict_success(self, 
                       video_features: Dict[str, Any],
                       platform: str = 'general',
                       context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Predict success probability for a video.
        
        Args:
            video_features: Video feature dictionary
            platform: Target platform
            context: Additional context information
            
        Returns:
            Success prediction results
        """
        try:
            # Extract and normalize features
            feature_vector = self._extract_features(video_features, platform, context)
            
            # Convert to tensor
            if isinstance(feature_vector, np.ndarray):
                feature_tensor = torch.from_numpy(feature_vector).float()
            else:
                feature_tensor = feature_vector
                
            feature_tensor = feature_tensor.to(self.device)
            if feature_tensor.dim() == 1:
                feature_tensor = feature_tensor.unsqueeze(0)
                
            # Make prediction
            self.eval()
            with torch.no_grad():
                success_prob = self.forward(feature_tensor)
                success_prob = success_prob.cpu().numpy().flatten()[0]
                
            # Calculate factor contributions
            factor_scores = self._calculate_factor_scores(video_features, platform)
            
            # Generate prediction result
            prediction = {
                'success_probability': float(success_prob),
                'success_category': self._categorize_success(success_prob),
                'confidence': self._calculate_confidence(success_prob, factor_scores),
                'factor_scores': factor_scores,
                'platform': platform,
                'timestamp': datetime.now().isoformat(),
                'model_version': self.version
            }
            
            # Store prediction for tracking
            self.prediction_history.append(prediction)
            
            return prediction
            
        except Exception as e:
            logger.error(f"Error in success prediction: {e}")
            return {
                'success_probability': 0.5,
                'success_category': 'uncertain',
                'confidence': 0.0,
                'factor_scores': {},
                'platform': platform,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            
    def _extract_features(self, 
                         video_features: Dict[str, Any],
                         platform: str,
                         context: Optional[Dict[str, Any]] = None) -> np.ndarray:
        """Extract and normalize features for prediction."""
        features = []
        
        # Content quality features
        content_features = self._extract_content_features(video_features)
        features.extend(content_features)
        
        # Viral pattern features
        viral_features = self._extract_viral_features(video_features)
        features.extend(viral_features)
        
        # Platform alignment features
        platform_features = self._extract_platform_features(video_features, platform)
        features.extend(platform_features)
        
        # Emotional engagement features
        emotion_features = self._extract_emotion_features(video_features)
        features.extend(emotion_features)
        
        # Technical quality features
        technical_features = self._extract_technical_features(video_features)
        features.extend(technical_features)
        
        # Timing optimization features
        timing_features = self._extract_timing_features(video_features)
        features.extend(timing_features)
        
        # Trend alignment features
        trend_features = self._extract_trend_features(video_features, context)
        features.extend(trend_features)
        
        # Pad or truncate to expected dimension
        target_dim = self.config['input_dim']
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        elif len(features) > target_dim:
            features = features[:target_dim]
            
        return np.array(features, dtype=np.float32)
        
    def _extract_content_features(self, video_features: Dict[str, Any]) -> List[float]:
        """Extract content quality features."""
        features = []
        
        # Visual quality metrics
        visual_quality = video_features.get('visual_quality', {})
        features.append(visual_quality.get('clarity_score', 0.5))
        features.append(visual_quality.get('composition_score', 0.5))
        features.append(visual_quality.get('color_harmony', 0.5))
        features.append(visual_quality.get('lighting_quality', 0.5))
        
        # Audio quality metrics
        audio_quality = video_features.get('audio_quality', {})
        features.append(audio_quality.get('clarity_score', 0.5))
        features.append(audio_quality.get('volume_consistency', 0.5))
        features.append(audio_quality.get('noise_level', 0.5))
        
        # Content structure
        structure = video_features.get('content_structure', {})
        features.append(structure.get('hook_strength', 0.5))
        features.append(structure.get('story_coherence', 0.5))
        features.append(structure.get('pacing_score', 0.5))
        
        return features
        
    def _extract_viral_features(self, video_features: Dict[str, Any]) -> List[float]:
        """Extract viral pattern features."""
        features = []
        
        # Viral patterns
        viral_patterns = video_features.get('viral_patterns', {})
        features.append(viral_patterns.get('hook_effectiveness', 0.5))
        features.append(viral_patterns.get('emotional_peaks', 0.5))
        features.append(viral_patterns.get('surprise_elements', 0.5))
        features.append(viral_patterns.get('shareability_score', 0.5))
        
        # Engagement triggers
        engagement = video_features.get('engagement_triggers', {})
        features.append(engagement.get('curiosity_gap', 0.5))
        features.append(engagement.get('social_proof', 0.5))
        features.append(engagement.get('controversy_level', 0.5))
        
        return features
        
    def _extract_platform_features(self, video_features: Dict[str, Any], platform: str) -> List[float]:
        """Extract platform-specific features."""
        features = []
        
        # Platform optimization
        platform_opt = video_features.get('platform_optimization', {}).get(platform, {})
        features.append(platform_opt.get('format_compliance', 0.5))
        features.append(platform_opt.get('duration_optimization', 0.5))
        features.append(platform_opt.get('aspect_ratio_score', 0.5))
        features.append(platform_opt.get('algorithm_alignment', 0.5))
        
        # Platform-specific patterns
        platform_patterns = video_features.get('platform_patterns', {}).get(platform, {})
        features.append(platform_patterns.get('trending_elements', 0.5))
        features.append(platform_patterns.get('audience_match', 0.5))
        features.append(platform_patterns.get('style_alignment', 0.5))
        
        return features
        
    def _extract_emotion_features(self, video_features: Dict[str, Any]) -> List[float]:
        """Extract emotional engagement features."""
        features = []
        
        # Emotional analysis
        emotions = video_features.get('emotional_analysis', {})
        features.append(emotions.get('peak_emotion_intensity', 0.5))
        features.append(emotions.get('emotional_arc_strength', 0.5))
        features.append(emotions.get('surprise_factor', 0.5))
        features.append(emotions.get('relatability_score', 0.5))
        
        # Face and expression analysis
        faces = video_features.get('face_analysis', {})
        features.append(faces.get('expression_variety', 0.5))
        features.append(faces.get('attention_capture', 0.5))
        features.append(faces.get('authenticity_score', 0.5))
        
        return features
        
    def _extract_technical_features(self, video_features: Dict[str, Any]) -> List[float]:
        """Extract technical quality features."""
        features = []
        
        # Video technical metrics
        technical = video_features.get('technical_metrics', {})
        features.append(technical.get('resolution_score', 0.5))
        features.append(technical.get('frame_rate_consistency', 0.5))
        features.append(technical.get('compression_quality', 0.5))
        features.append(technical.get('stability_score', 0.5))
        
        # Audio technical metrics
        audio_tech = video_features.get('audio_technical', {})
        features.append(audio_tech.get('bitrate_quality', 0.5))
        features.append(audio_tech.get('frequency_balance', 0.5))
        features.append(audio_tech.get('dynamic_range', 0.5))
        
        return features
        
    def _extract_timing_features(self, video_features: Dict[str, Any]) -> List[float]:
        """Extract timing optimization features."""
        features = []
        
        # Timing analysis
        timing = video_features.get('timing_analysis', {})
        features.append(timing.get('hook_timing', 0.5))
        features.append(timing.get('pacing_consistency', 0.5))
        features.append(timing.get('optimal_length', 0.5))
        features.append(timing.get('retention_curve', 0.5))
        
        # Transition timing
        transitions = video_features.get('transition_timing', {})
        features.append(transitions.get('cut_frequency', 0.5))
        features.append(transitions.get('scene_duration', 0.5))
        features.append(transitions.get('rhythm_consistency', 0.5))
        
        return features
        
    def _extract_trend_features(self, video_features: Dict[str, Any], context: Optional[Dict[str, Any]]) -> List[float]:
        """Extract trend alignment features."""
        features = []
        
        # Trend analysis
        trends = video_features.get('trend_analysis', {})
        features.append(trends.get('trending_topics', 0.5))
        features.append(trends.get('seasonal_relevance', 0.5))
        features.append(trends.get('cultural_alignment', 0.5))
        
        # Context-based trends
        if context:
            features.append(context.get('trend_momentum', 0.5))
            features.append(context.get('competition_level', 0.5))
            features.append(context.get('timing_advantage', 0.5))
        else:
            features.extend([0.5, 0.5, 0.5])
            
        return features
        
    def _calculate_factor_scores(self, video_features: Dict[str, Any], platform: str) -> Dict[str, float]:
        """Calculate individual factor scores."""
        factor_scores = {}
        
        # Content quality
        content_features = self._extract_content_features(video_features)
        factor_scores['content_quality'] = np.mean(content_features)
        
        # Viral patterns
        viral_features = self._extract_viral_features(video_features)
        factor_scores['viral_patterns'] = np.mean(viral_features)
        
        # Platform alignment
        platform_features = self._extract_platform_features(video_features, platform)
        factor_scores['platform_alignment'] = np.mean(platform_features)
        
        # Emotional engagement
        emotion_features = self._extract_emotion_features(video_features)
        factor_scores['emotional_engagement'] = np.mean(emotion_features)
        
        # Technical quality
        technical_features = self._extract_technical_features(video_features)
        factor_scores['technical_quality'] = np.mean(technical_features)
        
        # Timing optimization
        timing_features = self._extract_timing_features(video_features)
        factor_scores['timing_optimization'] = np.mean(timing_features)
        
        # Trend alignment
        trend_features = self._extract_trend_features(video_features, None)
        factor_scores['trend_alignment'] = np.mean(trend_features)
        
        return factor_scores
        
    def _categorize_success(self, success_prob: float) -> str:
        """Categorize success probability."""
        if success_prob >= 0.8:
            return 'high'
        elif success_prob >= 0.6:
            return 'medium-high'
        elif success_prob >= 0.4:
            return 'medium'
        elif success_prob >= 0.2:
            return 'low-medium'
        else:
            return 'low'
            
    def _calculate_confidence(self, success_prob: float, factor_scores: Dict[str, float]) -> float:
        """Calculate prediction confidence."""
        # Base confidence from probability distance from 0.5
        base_confidence = 1.0 - 2.0 * abs(success_prob - 0.5)
        
        # Factor consistency boost
        factor_values = list(factor_scores.values())
        if factor_values:
            factor_std = np.std(factor_values)
            consistency_boost = max(0.0, 1.0 - factor_std * 2.0)
            confidence = (base_confidence + consistency_boost) / 2.0
        else:
            confidence = base_confidence
            
        return max(0.0, min(1.0, confidence))
        
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Perform training step."""
        self.train()
        
        inputs = batch['features'].to(self.device)
        targets = batch['success_labels'].to(self.device)
        
        # Forward pass
        predictions = self.forward(inputs)
        
        # Calculate loss
        loss = nn.BCELoss()(predictions.squeeze(), targets)
        
        return {'loss': loss.item()}
        
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Perform validation step."""
        self.eval()
        
        inputs = batch['features'].to(self.device)
        targets = batch['success_labels'].to(self.device)
        
        with torch.no_grad():
            predictions = self.forward(inputs)
            loss = nn.BCELoss()(predictions.squeeze(), targets)
            
            # Calculate accuracy
            pred_labels = (predictions.squeeze() > 0.5).float()
            accuracy = (pred_labels == targets).float().mean()
            
        return {'val_loss': loss.item(), 'val_accuracy': accuracy.item()}
        
    def update_accuracy_metrics(self, predictions: List[float], actuals: List[float]):
        """Update accuracy metrics with new predictions."""
        try:
            pred_labels = [1 if p > 0.5 else 0 for p in predictions]
            actual_labels = [1 if a > 0.5 else 0 for a in actuals]
            
            # Calculate metrics
            correct = sum(p == a for p, a in zip(pred_labels, actual_labels))
            total = len(predictions)
            
            # True positives, false positives, false negatives
            tp = sum(p == 1 and a == 1 for p, a in zip(pred_labels, actual_labels))
            fp = sum(p == 1 and a == 0 for p, a in zip(pred_labels, actual_labels))
            fn = sum(p == 0 and a == 1 for p, a in zip(pred_labels, actual_labels))
            
            # Update metrics
            self.accuracy_metrics['total_predictions'] += total
            self.accuracy_metrics['correct_predictions'] += correct
            self.accuracy_metrics['accuracy'] = self.accuracy_metrics['correct_predictions'] / self.accuracy_metrics['total_predictions']
            
            if tp + fp > 0:
                self.accuracy_metrics['precision'] = tp / (tp + fp)
            if tp + fn > 0:
                self.accuracy_metrics['recall'] = tp / (tp + fn)
                
            precision = self.accuracy_metrics['precision']
            recall = self.accuracy_metrics['recall']
            if precision + recall > 0:
                self.accuracy_metrics['f1_score'] = 2 * (precision * recall) / (precision + recall)
                
        except Exception as e:
            logger.error(f"Error updating accuracy metrics: {e}")
            
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        return {
            'accuracy_metrics': self.accuracy_metrics.copy(),
            'total_predictions': len(self.prediction_history),
            'recent_predictions': self.prediction_history[-10:] if self.prediction_history else [],
            'model_info': {
                'name': self.name,
                'version': self.version,
                'parameters': self.count_parameters(),
                'trainable_parameters': self.count_trainable_parameters()
            }
        }
        
    def preprocess(self, raw_input: Dict[str, Any]) -> torch.Tensor:
        """Preprocess raw input for prediction."""
        feature_vector = self._extract_features(raw_input, 'general')
        return torch.from_numpy(feature_vector).float()
        
    def postprocess(self, output: torch.Tensor) -> Dict[str, Any]:
        """Postprocess model output."""
        success_prob = output.item()
        return {
            'success_probability': success_prob,
            'success_category': self._categorize_success(success_prob)
        }