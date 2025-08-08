"""
Engagement Prediction System
===========================

Predicts engagement levels using synchronized multi-modal patterns.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import logging
from collections import defaultdict

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from ..security.adversarial_detector import AdversarialDetector
from backend.core.security.audit_logger import get_audit_logger

logger = logging.getLogger(__name__)


class EngagementType(Enum):
    """Types of engagement metrics."""
    ATTENTION = "attention"
    EMOTIONAL_RESPONSE = "emotional_response"
    INTERACTION = "interaction"
    RETENTION = "retention"
    SHAREABILITY = "shareability"
    MEMORABILITY = "memorability"


@dataclass
class EngagementFeatures:
    """Features for engagement prediction."""
    audio_features: torch.Tensor
    visual_features: torch.Tensor
    text_features: torch.Tensor
    emotion_features: torch.Tensor
    timing_features: torch.Tensor
    sync_features: torch.Tensor
    viral_features: torch.Tensor
    content_metadata: Dict[str, Any]


@dataclass
class EngagementPrediction:
    """Engagement prediction result."""
    overall_engagement: float
    engagement_breakdown: Dict[str, float]
    confidence_score: float
    time_series_prediction: List[float]
    peak_engagement_moments: List[Tuple[float, float]]
    recommendations: List[str]


class AttentionPredictor(nn.Module):
    """Predict attention levels from multi-modal features."""
    
    def __init__(self, feature_dim: int):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Attention scoring network
        self.attention_scorer = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Temporal attention predictor
        self.temporal_attention = nn.LSTM(
            input_size=feature_dim,
            hidden_size=128,
            num_layers=2,
            batch_first=True,
            dropout=0.1
        )
        
        # Attention peak detector
        self.peak_detector = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Predict attention from features."""
        # Overall attention score
        attention_score = self.attention_scorer(features)
        
        # Temporal attention
        if features.dim() == 2:
            features = features.unsqueeze(1)
        
        temporal_output, _ = self.temporal_attention(features)
        
        # Peak detection
        peak_scores = self.peak_detector(temporal_output)
        
        return {
            'attention_score': attention_score,
            'temporal_attention': temporal_output,
            'peak_scores': peak_scores
        }


class EmotionalResponsePredictor(nn.Module):
    """Predict emotional response levels."""
    
    def __init__(self, feature_dim: int):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Emotional intensity predictor
        self.emotion_predictor = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Emotional arc predictor
        self.arc_predictor = nn.GRU(
            input_size=feature_dim,
            hidden_size=128,
            num_layers=2,
            batch_first=True,
            dropout=0.1
        )
        
        # Emotional peak predictor
        self.emotional_peak = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Predict emotional response."""
        # Overall emotional intensity
        emotion_score = self.emotion_predictor(features)
        
        # Emotional arc
        if features.dim() == 2:
            features = features.unsqueeze(1)
        
        arc_output, _ = self.arc_predictor(features)
        
        # Emotional peaks
        emotional_peaks = self.emotional_peak(arc_output)
        
        return {
            'emotion_score': emotion_score,
            'emotional_arc': arc_output,
            'emotional_peaks': emotional_peaks
        }


class InteractionPredictor(nn.Module):
    """Predict interaction potential."""
    
    def __init__(self, feature_dim: int):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Interaction potential predictor
        self.interaction_predictor = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # CTA effectiveness predictor
        self.cta_predictor = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Shareability predictor
        self.share_predictor = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Predict interaction metrics."""
        # Interaction potential
        interaction_score = self.interaction_predictor(features)
        
        # CTA effectiveness
        cta_score = self.cta_predictor(features)
        
        # Shareability
        share_score = self.share_predictor(features)
        
        return {
            'interaction_score': interaction_score,
            'cta_score': cta_score,
            'share_score': share_score
        }


class EngagementPredictor(BaseModel):
    """Engagement prediction system using synchronized patterns."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Configuration
        self.feature_dim = self.config.get('custom_params', {}).get('feature_dim', 128)
        self.multi_modal_dim = self.config.get('custom_params', {}).get('multi_modal_dim', 896)  # 7 * 128
        
        # Build engagement models
        self._build_engagement_models()
        
        # Engagement history
        self.engagement_history = defaultdict(list)
        self.prediction_accuracy = defaultdict(list)
        
        # Security
        self.adversarial_detector = AdversarialDetector(
            sensitivity=0.8,
            enable_statistical_checks=True
        )
        self.audit_logger = get_audit_logger()
        
        # Initialize
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="EngagementPredictor",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Engagement prediction using synchronized patterns",
            input_shape=(896,),  # 7 modalities × 128 features
            output_dim=128,
            feature_dim=128,
            hidden_dims=[512, 256, 128],
            dropout_rate=0.1,
            custom_params={
                'feature_dim': 128,
                'multi_modal_dim': 896,
                'sequence_length': 100,
                'engagement_threshold': 0.7,
                'confidence_threshold': 0.8
            }
        )
    
    def _build_engagement_models(self):
        """Build engagement prediction models."""
        # Multi-modal feature fusion
        self.feature_fusion = nn.Sequential(
            nn.Linear(self.multi_modal_dim, 512),
            nn.ReLU(),
            nn.BatchNorm1d(512),
            nn.Dropout(0.1),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, self.feature_dim)
        )
        
        # Engagement type predictors
        self.attention_predictor = AttentionPredictor(self.feature_dim)
        self.emotional_predictor = EmotionalResponsePredictor(self.feature_dim)
        self.interaction_predictor = InteractionPredictor(self.feature_dim)
        
        # Retention predictor
        self.retention_predictor = nn.Sequential(
            nn.Linear(self.feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Memorability predictor
        self.memorability_predictor = nn.Sequential(
            nn.Linear(self.feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Overall engagement predictor
        self.overall_predictor = nn.Sequential(
            nn.Linear(self.feature_dim + 6, 256),  # +6 for individual scores
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Confidence predictor
        self.confidence_predictor = nn.Sequential(
            nn.Linear(self.feature_dim + 6, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Time series predictor
        self.time_series_predictor = nn.LSTM(
            input_size=self.feature_dim,
            hidden_size=128,
            num_layers=2,
            batch_first=True,
            dropout=0.1
        )
    
    def forward(self, engagement_features: EngagementFeatures) -> Dict[str, torch.Tensor]:
        """Forward pass for engagement prediction."""
        # Combine all features
        combined_features = torch.cat([
            engagement_features.audio_features,
            engagement_features.visual_features,
            engagement_features.text_features,
            engagement_features.emotion_features,
            engagement_features.timing_features,
            engagement_features.sync_features,
            engagement_features.viral_features
        ], dim=-1)
        
        # Security validation
        is_safe, security_report = self.adversarial_detector.validate_input(combined_features)
        
        if not is_safe:
            logger.warning(f"Adversarial input detected: {security_report['detected_attacks']}")
            self.audit_logger.log_adversarial_detection(
                security_report['detected_attacks'],
                'engagement_prediction',
                True
            )
        
        # Fuse features
        fused_features = self.feature_fusion(combined_features)
        
        # Predict individual engagement types
        attention_outputs = self.attention_predictor(fused_features)
        emotional_outputs = self.emotional_predictor(fused_features)
        interaction_outputs = self.interaction_predictor(fused_features)
        
        # Predict retention and memorability
        retention_score = self.retention_predictor(fused_features)
        memorability_score = self.memorability_predictor(fused_features)
        
        # Combine individual scores
        individual_scores = torch.cat([
            attention_outputs['attention_score'],
            emotional_outputs['emotion_score'],
            interaction_outputs['interaction_score'],
            retention_score,
            memorability_score,
            interaction_outputs['share_score']
        ], dim=-1)
        
        # Predict overall engagement
        overall_input = torch.cat([fused_features, individual_scores], dim=-1)
        overall_engagement = self.overall_predictor(overall_input)
        
        # Predict confidence
        confidence_score = self.confidence_predictor(overall_input)
        
        # Time series prediction
        if fused_features.dim() == 2:
            fused_features = fused_features.unsqueeze(1)
        
        time_series_output, _ = self.time_series_predictor(fused_features)
        
        return {
            'overall_engagement': overall_engagement,
            'attention_score': attention_outputs['attention_score'],
            'emotion_score': emotional_outputs['emotion_score'],
            'interaction_score': interaction_outputs['interaction_score'],
            'retention_score': retention_score,
            'memorability_score': memorability_score,
            'shareability_score': interaction_outputs['share_score'],
            'confidence_score': confidence_score,
            'time_series_prediction': time_series_output,
            'attention_peaks': attention_outputs['peak_scores'],
            'emotional_peaks': emotional_outputs['emotional_peaks'],
            'fused_features': fused_features,
            'security_validated': is_safe
        }
    
    def predict_engagement(self, engagement_features: EngagementFeatures) -> EngagementPrediction:
        """Predict engagement from features."""
        self.eval()
        with torch.no_grad():
            outputs = self.forward(engagement_features)
        
        # Extract engagement breakdown
        engagement_breakdown = {
            'attention': outputs['attention_score'].item(),
            'emotional_response': outputs['emotion_score'].item(),
            'interaction': outputs['interaction_score'].item(),
            'retention': outputs['retention_score'].item(),
            'memorability': outputs['memorability_score'].item(),
            'shareability': outputs['shareability_score'].item()
        }
        
        # Extract time series prediction
        time_series = outputs['time_series_prediction'].squeeze().cpu().numpy().tolist()
        
        # Find peak engagement moments
        peak_moments = self._find_peak_moments(
            outputs['attention_peaks'],
            outputs['emotional_peaks']
        )
        
        # Generate recommendations
        recommendations = self._generate_engagement_recommendations(engagement_breakdown)
        
        return EngagementPrediction(
            overall_engagement=outputs['overall_engagement'].item(),
            engagement_breakdown=engagement_breakdown,
            confidence_score=outputs['confidence_score'].item(),
            time_series_prediction=time_series,
            peak_engagement_moments=peak_moments,
            recommendations=recommendations
        )
    
    def _find_peak_moments(self, attention_peaks: torch.Tensor, 
                          emotional_peaks: torch.Tensor) -> List[Tuple[float, float]]:
        """Find peak engagement moments."""
        peaks = []
        
        # Combine attention and emotional peaks
        combined_peaks = (attention_peaks + emotional_peaks) / 2
        combined_peaks = combined_peaks.squeeze().cpu().numpy()
        
        # Find peaks above threshold
        threshold = np.mean(combined_peaks) + np.std(combined_peaks)
        
        for i, peak_value in enumerate(combined_peaks):
            if peak_value > threshold:
                # Convert index to time (assuming 1 second per index)
                timestamp = float(i)
                peaks.append((timestamp, float(peak_value)))
        
        return peaks
    
    def _generate_engagement_recommendations(self, 
                                           engagement_breakdown: Dict[str, float]) -> List[str]:
        """Generate recommendations for improving engagement."""
        recommendations = []
        threshold = 0.7
        
        if engagement_breakdown['attention'] < threshold:
            recommendations.append("Improve attention-grabbing elements")
        
        if engagement_breakdown['emotional_response'] < threshold:
            recommendations.append("Enhance emotional impact")
        
        if engagement_breakdown['interaction'] < threshold:
            recommendations.append("Add more interactive elements")
        
        if engagement_breakdown['retention'] < threshold:
            recommendations.append("Improve content retention strategies")
        
        if engagement_breakdown['memorability'] < threshold:
            recommendations.append("Create more memorable moments")
        
        if engagement_breakdown['shareability'] < threshold:
            recommendations.append("Increase shareability factors")
        
        # Specific recommendations based on strengths
        strengths = [k for k, v in engagement_breakdown.items() if v > 0.8]
        if 'attention' in strengths and 'emotional_response' not in strengths:
            recommendations.append("Combine attention moments with emotional content")
        
        return recommendations
    
    def predict_engagement_curve(self, engagement_features: EngagementFeatures,
                               duration: float, time_steps: int = 100) -> List[float]:
        """Predict engagement curve over time."""
        engagement_curve = []
        
        # Generate time steps
        time_interval = duration / time_steps
        
        for i in range(time_steps):
            # Modify features for this time step (simplified)
            # In practice, you'd have time-varying features
            prediction = self.predict_engagement(engagement_features)
            engagement_curve.append(prediction.overall_engagement)
        
        return engagement_curve
    
    def analyze_engagement_patterns(self, 
                                  engagement_predictions: List[EngagementPrediction]) -> Dict[str, Any]:
        """Analyze patterns in engagement predictions."""
        if not engagement_predictions:
            return {'status': 'no_predictions'}
        
        # Calculate averages
        avg_engagement = np.mean([p.overall_engagement for p in engagement_predictions])
        avg_confidence = np.mean([p.confidence_score for p in engagement_predictions])
        
        # Analyze breakdown patterns
        breakdown_analysis = {}
        for engagement_type in EngagementType:
            type_key = engagement_type.value
            values = [p.engagement_breakdown.get(type_key, 0) for p in engagement_predictions]
            breakdown_analysis[type_key] = {
                'mean': np.mean(values),
                'std': np.std(values),
                'max': np.max(values),
                'min': np.min(values)
            }
        
        # Find strongest and weakest engagement types
        strongest_type = max(breakdown_analysis.items(), key=lambda x: x[1]['mean'])
        weakest_type = min(breakdown_analysis.items(), key=lambda x: x[1]['mean'])
        
        return {
            'total_predictions': len(engagement_predictions),
            'avg_overall_engagement': avg_engagement,
            'avg_confidence': avg_confidence,
            'breakdown_analysis': breakdown_analysis,
            'strongest_engagement_type': strongest_type[0],
            'weakest_engagement_type': weakest_type[0],
            'high_engagement_count': sum(1 for p in engagement_predictions if p.overall_engagement > 0.8),
            'low_engagement_count': sum(1 for p in engagement_predictions if p.overall_engagement < 0.5)
        }
    
    def learn_from_engagement_data(self, 
                                 engagement_features: List[EngagementFeatures],
                                 actual_engagement: List[float]) -> Dict[str, Any]:
        """Learn from actual engagement data."""
        if len(engagement_features) != len(actual_engagement):
            raise ValueError("Features and engagement data must have same length")
        
        # Make predictions
        predictions = []
        for features in engagement_features:
            pred = self.predict_engagement(features)
            predictions.append(pred.overall_engagement)
        
        # Calculate accuracy
        prediction_errors = [abs(pred - actual) for pred, actual in zip(predictions, actual_engagement)]
        avg_error = np.mean(prediction_errors)
        
        # Update accuracy history
        self.prediction_accuracy['overall'].extend(prediction_errors)
        
        # Analyze patterns
        learning_results = {
            'samples_analyzed': len(engagement_features),
            'avg_prediction_error': avg_error,
            'prediction_accuracy': 1.0 - avg_error,
            'error_distribution': {
                'mean': np.mean(prediction_errors),
                'std': np.std(prediction_errors),
                'max': np.max(prediction_errors),
                'min': np.min(prediction_errors)
            }
        }
        
        return learning_results
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for engagement prediction."""
        # Create engagement features from batch
        engagement_features = EngagementFeatures(
            audio_features=batch['audio_features'],
            visual_features=batch['visual_features'],
            text_features=batch['text_features'],
            emotion_features=batch['emotion_features'],
            timing_features=batch['timing_features'],
            sync_features=batch['sync_features'],
            viral_features=batch['viral_features'],
            content_metadata={}
        )
        
        # Forward pass
        outputs = self.forward(engagement_features)
        
        losses = {}
        total_loss = 0.0
        
        # Overall engagement loss
        if 'engagement_labels' in batch:
            engagement_loss = F.binary_cross_entropy(
                outputs['overall_engagement'].squeeze(),
                batch['engagement_labels']
            )
            losses['engagement_loss'] = engagement_loss.item()
            total_loss += engagement_loss
        
        # Individual engagement type losses
        engagement_types = ['attention', 'emotion', 'interaction', 'retention', 'memorability', 'shareability']
        for i, eng_type in enumerate(engagement_types):
            if f'{eng_type}_labels' in batch:
                pred_key = f'{eng_type}_score'
                if pred_key in outputs:
                    loss = F.binary_cross_entropy(
                        outputs[pred_key].squeeze(),
                        batch[f'{eng_type}_labels']
                    )
                    losses[f'{eng_type}_loss'] = loss.item()
                    total_loss += loss
        
        # Confidence loss
        if 'confidence_labels' in batch:
            confidence_loss = F.binary_cross_entropy(
                outputs['confidence_score'].squeeze(),
                batch['confidence_labels']
            )
            losses['confidence_loss'] = confidence_loss.item()
            total_loss += confidence_loss
        
        losses['total_loss'] = total_loss.item()
        
        # Backward pass
        if total_loss > 0:
            total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for engagement prediction."""
        return self.train_step(batch)