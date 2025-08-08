"""
Speech-Emotion Matching System
==============================

Synchronizes audio speech patterns with emotional states for viral moment detection.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import logging

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from ..security.adversarial_detector import AdversarialDetector
from backend.core.security.audit_logger import get_audit_logger

logger = logging.getLogger(__name__)


class EmotionState(Enum):
    """Emotion states for speech-emotion matching."""
    NEUTRAL = "neutral"
    HAPPY = "happy"
    SAD = "sad"
    ANGRY = "angry"
    SURPRISED = "surprised"
    FEARFUL = "fearful"
    DISGUSTED = "disgusted"
    EXCITED = "excited"
    CALM = "calm"
    CONFIDENT = "confident"


@dataclass
class SpeechEmotionPair:
    """Paired speech and emotion data."""
    speech_features: torch.Tensor
    emotion_features: torch.Tensor
    emotion_label: EmotionState
    speech_intensity: float
    emotion_intensity: float
    timestamp: float
    duration: float
    content_id: str


class SpeechFeatureExtractor(nn.Module):
    """Extract speech features for emotion matching."""
    
    def __init__(self, input_dim: int, feature_dim: int = 128):
        super().__init__()
        self.input_dim = input_dim
        self.feature_dim = feature_dim
        
        # Spectral feature extraction
        self.spectral_conv = nn.Sequential(
            nn.Conv1d(1, 32, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.BatchNorm1d(32),
            nn.Conv1d(32, 64, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.BatchNorm1d(64),
            nn.AdaptiveAvgPool1d(feature_dim)
        )
        
        # Prosodic features
        self.prosodic_extractor = nn.Sequential(
            nn.Linear(input_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64)
        )
        
        # Rhythm analysis
        self.rhythm_analyzer = nn.LSTM(
            input_size=64,
            hidden_size=64,
            num_layers=2,
            batch_first=True,
            dropout=0.1
        )
        
        # Feature fusion
        self.feature_fusion = nn.Sequential(
            nn.Linear(feature_dim + 64 + 64, feature_dim),
            nn.ReLU(),
            nn.LayerNorm(feature_dim),
            nn.Dropout(0.1)
        )
    
    def forward(self, speech_input: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Extract speech features."""
        batch_size = speech_input.size(0)
        
        # Spectral features
        spectral_input = speech_input.unsqueeze(1)  # Add channel dimension
        spectral_features = self.spectral_conv(spectral_input).squeeze(-1)
        
        # Prosodic features
        prosodic_features = self.prosodic_extractor(speech_input)
        
        # Rhythm features
        rhythm_input = prosodic_features.unsqueeze(1)  # Add sequence dimension
        rhythm_features, _ = self.rhythm_analyzer(rhythm_input)
        rhythm_features = rhythm_features.squeeze(1)
        
        # Fuse features
        combined = torch.cat([spectral_features, prosodic_features, rhythm_features], dim=-1)
        fused_features = self.feature_fusion(combined)
        
        return {
            'spectral_features': spectral_features,
            'prosodic_features': prosodic_features,
            'rhythm_features': rhythm_features,
            'fused_features': fused_features
        }


class EmotionFeatureExtractor(nn.Module):
    """Extract emotion features for speech matching."""
    
    def __init__(self, input_dim: int, feature_dim: int = 128):
        super().__init__()
        self.input_dim = input_dim
        self.feature_dim = feature_dim
        
        # Facial expression features
        self.face_encoder = nn.Sequential(
            nn.Linear(input_dim, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU()
        )
        
        # Emotional intensity predictor
        self.intensity_predictor = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Emotion classifier
        self.emotion_classifier = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, len(EmotionState)),
            nn.Softmax(dim=-1)
        )
        
        # Temporal emotion modeling
        self.temporal_model = nn.GRU(
            input_size=128,
            hidden_size=feature_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.1
        )
    
    def forward(self, emotion_input: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Extract emotion features."""
        # Face encoding
        face_features = self.face_encoder(emotion_input)
        
        # Intensity prediction
        intensity = self.intensity_predictor(face_features)
        
        # Emotion classification
        emotion_probs = self.emotion_classifier(face_features)
        
        # Temporal modeling
        temporal_input = face_features.unsqueeze(1)
        temporal_features, _ = self.temporal_model(temporal_input)
        temporal_features = temporal_features.squeeze(1)
        
        return {
            'face_features': face_features,
            'emotion_intensity': intensity,
            'emotion_probabilities': emotion_probs,
            'temporal_features': temporal_features
        }


class SpeechEmotionMatcher(BaseModel):
    """Speech-emotion matching system for synchronized pattern recognition."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Feature dimensions
        self.speech_input_dim = self.config.get('custom_params', {}).get('speech_input_dim', 512)
        self.emotion_input_dim = self.config.get('custom_params', {}).get('emotion_input_dim', 256)
        self.feature_dim = self.config.get('custom_params', {}).get('feature_dim', 128)
        
        # Build matching models
        self._build_matching_models()
        
        # Synchronization patterns storage
        self.sync_patterns = []
        self.emotion_speech_correlations = {}
        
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
            name="SpeechEmotionMatcher",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Speech-emotion matching for synchronized patterns",
            input_shape=(768,),
            output_dim=128,
            feature_dim=128,
            hidden_dims=[256, 128],
            dropout_rate=0.1,
            custom_params={
                'speech_input_dim': 512,
                'emotion_input_dim': 256,
                'feature_dim': 128,
                'sync_threshold': 0.8,
                'temporal_window': 5.0,
                'intensity_weight': 0.3
            }
        )
    
    def _build_matching_models(self):
        """Build speech-emotion matching models."""
        # Feature extractors
        self.speech_extractor = SpeechFeatureExtractor(
            self.speech_input_dim, self.feature_dim
        )
        
        self.emotion_extractor = EmotionFeatureExtractor(
            self.emotion_input_dim, self.feature_dim
        )
        
        # Synchronization detector
        self.sync_detector = nn.Sequential(
            nn.Linear(self.feature_dim * 2, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Emotion-speech correlation predictor
        self.correlation_predictor = nn.Sequential(
            nn.Linear(self.feature_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, len(EmotionState)),
            nn.Softmax(dim=-1)
        )
        
        # Viral moment detector
        self.viral_detector = nn.Sequential(
            nn.Linear(self.feature_dim * 2 + 2, 128),  # +2 for intensities
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Temporal alignment network
        self.temporal_aligner = nn.Sequential(
            nn.Linear(self.feature_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Tanh()  # Output alignment offset
        )
    
    def forward(self, speech_input: torch.Tensor, 
                emotion_input: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass for speech-emotion matching."""
        # Security validation
        all_features = torch.cat([
            speech_input.flatten(),
            emotion_input.flatten()
        ])
        
        is_safe, security_report = self.adversarial_detector.validate_input(all_features)
        
        if not is_safe:
            logger.warning(f"Adversarial input detected: {security_report['detected_attacks']}")
            self.audit_logger.log_adversarial_detection(
                security_report['detected_attacks'],
                'speech_emotion_matching',
                True
            )
        
        # Extract features
        speech_features = self.speech_extractor(speech_input)
        emotion_features = self.emotion_extractor(emotion_input)
        
        # Combine features
        combined_features = torch.cat([
            speech_features['fused_features'],
            emotion_features['temporal_features']
        ], dim=-1)
        
        # Synchronization detection
        sync_score = self.sync_detector(combined_features)
        
        # Emotion-speech correlation
        correlation_probs = self.correlation_predictor(combined_features)
        
        # Viral moment detection
        viral_input = torch.cat([
            combined_features,
            emotion_features['emotion_intensity'],
            sync_score
        ], dim=-1)
        viral_score = self.viral_detector(viral_input)
        
        # Temporal alignment
        alignment_offset = self.temporal_aligner(combined_features)
        
        return {
            'speech_features': speech_features,
            'emotion_features': emotion_features,
            'sync_score': sync_score,
            'correlation_probs': correlation_probs,
            'viral_score': viral_score,
            'alignment_offset': alignment_offset,
            'security_validated': is_safe
        }
    
    def match_speech_emotion(self, speech_input: torch.Tensor,
                            emotion_input: torch.Tensor) -> Dict[str, Any]:
        """Match speech patterns with emotional states."""
        self.eval()
        with torch.no_grad():
            outputs = self.forward(speech_input, emotion_input)
        
        # Analyze synchronization
        sync_threshold = self.config.get('custom_params', {}).get('sync_threshold', 0.8)
        sync_score = outputs['sync_score'].item()
        
        # Get dominant emotion correlation
        correlation_probs = outputs['correlation_probs'].squeeze()
        dominant_emotion_idx = torch.argmax(correlation_probs).item()
        dominant_emotion = list(EmotionState)[dominant_emotion_idx]
        
        # Analyze speech features
        speech_features = outputs['speech_features']
        emotion_features = outputs['emotion_features']
        
        matching_result = {
            'is_synchronized': sync_score > sync_threshold,
            'sync_score': sync_score,
            'dominant_emotion': dominant_emotion.value,
            'emotion_confidence': correlation_probs[dominant_emotion_idx].item(),
            'emotion_intensity': emotion_features['emotion_intensity'].item(),
            'viral_potential': outputs['viral_score'].item(),
            'alignment_offset': outputs['alignment_offset'].item(),
            'speech_characteristics': {
                'spectral_energy': torch.mean(speech_features['spectral_features']).item(),
                'prosodic_variation': torch.std(speech_features['prosodic_features']).item(),
                'rhythm_consistency': torch.mean(speech_features['rhythm_features']).item()
            }
        }
        
        return matching_result
    
    def detect_viral_speech_emotion_moments(self, speech_sequence: torch.Tensor,
                                          emotion_sequence: torch.Tensor,
                                          timestamps: torch.Tensor) -> List[Dict[str, Any]]:
        """Detect viral moments in speech-emotion synchronization."""
        if speech_sequence.size(0) != emotion_sequence.size(0):
            raise ValueError("Speech and emotion sequences must have same length")
        
        viral_moments = []
        temporal_window = self.config.get('custom_params', {}).get('temporal_window', 5.0)
        
        # Analyze sequence
        for i in range(len(speech_sequence)):
            match_result = self.match_speech_emotion(
                speech_sequence[i:i+1],
                emotion_sequence[i:i+1]
            )
            
            # Check for viral potential
            if (match_result['is_synchronized'] and 
                match_result['viral_potential'] > 0.7 and
                match_result['emotion_intensity'] > 0.6):
                
                viral_moments.append({
                    'timestamp': timestamps[i].item(),
                    'duration': temporal_window,
                    'sync_score': match_result['sync_score'],
                    'viral_score': match_result['viral_potential'],
                    'emotion': match_result['dominant_emotion'],
                    'emotion_intensity': match_result['emotion_intensity'],
                    'speech_characteristics': match_result['speech_characteristics']
                })
        
        return viral_moments
    
    def learn_speech_emotion_patterns(self, training_pairs: List[SpeechEmotionPair]) -> Dict[str, Any]:
        """Learn speech-emotion synchronization patterns."""
        if not training_pairs:
            return {'status': 'no_data'}
        
        # Analyze patterns
        emotion_speech_stats = {}
        sync_patterns = []
        
        self.eval()
        with torch.no_grad():
            for pair in training_pairs:
                match_result = self.match_speech_emotion(
                    pair.speech_features,
                    pair.emotion_features
                )
                
                emotion_key = pair.emotion_label.value
                if emotion_key not in emotion_speech_stats:
                    emotion_speech_stats[emotion_key] = {
                        'sync_scores': [],
                        'viral_scores': [],
                        'intensities': [],
                        'count': 0
                    }
                
                emotion_speech_stats[emotion_key]['sync_scores'].append(match_result['sync_score'])
                emotion_speech_stats[emotion_key]['viral_scores'].append(match_result['viral_potential'])
                emotion_speech_stats[emotion_key]['intensities'].append(match_result['emotion_intensity'])
                emotion_speech_stats[emotion_key]['count'] += 1
                
                # Store high-quality sync patterns
                if match_result['sync_score'] > 0.8:
                    sync_patterns.append({
                        'emotion': emotion_key,
                        'sync_score': match_result['sync_score'],
                        'speech_features': pair.speech_features.cpu().numpy(),
                        'emotion_features': pair.emotion_features.cpu().numpy()
                    })
        
        # Analyze statistics
        for emotion, stats in emotion_speech_stats.items():
            stats['avg_sync_score'] = np.mean(stats['sync_scores'])
            stats['avg_viral_score'] = np.mean(stats['viral_scores'])
            stats['avg_intensity'] = np.mean(stats['intensities'])
            stats['sync_consistency'] = np.std(stats['sync_scores'])
        
        # Update internal storage
        self.sync_patterns.extend(sync_patterns)
        self.emotion_speech_correlations.update(emotion_speech_stats)
        
        return {
            'status': 'learned',
            'num_patterns': len(training_pairs),
            'sync_patterns_found': len(sync_patterns),
            'emotion_statistics': emotion_speech_stats,
            'best_synchronized_emotions': sorted(
                emotion_speech_stats.items(),
                key=lambda x: x[1]['avg_sync_score'],
                reverse=True
            )[:3]
        }
    
    def predict_speech_emotion_success(self, speech_input: torch.Tensor,
                                     emotion_input: torch.Tensor) -> Dict[str, Any]:
        """Predict success probability based on speech-emotion synchronization."""
        match_result = self.match_speech_emotion(speech_input, emotion_input)
        
        # Base success factors
        sync_factor = match_result['sync_score']
        viral_factor = match_result['viral_potential']
        intensity_factor = match_result['emotion_intensity']
        
        # Emotion-specific adjustments
        emotion = match_result['dominant_emotion']
        if emotion in self.emotion_speech_correlations:
            emotion_stats = self.emotion_speech_correlations[emotion]
            emotion_factor = emotion_stats['avg_viral_score']
        else:
            emotion_factor = 0.5  # Default for unknown emotions
        
        # Combined success prediction
        success_score = (
            sync_factor * 0.3 +
            viral_factor * 0.4 +
            intensity_factor * 0.2 +
            emotion_factor * 0.1
        )
        
        return {
            'success_probability': success_score,
            'sync_contribution': sync_factor * 0.3,
            'viral_contribution': viral_factor * 0.4,
            'intensity_contribution': intensity_factor * 0.2,
            'emotion_contribution': emotion_factor * 0.1,
            'dominant_emotion': emotion,
            'recommendations': self._generate_recommendations(match_result)
        }
    
    def _generate_recommendations(self, match_result: Dict[str, Any]) -> List[str]:
        """Generate improvement recommendations."""
        recommendations = []
        
        if match_result['sync_score'] < 0.7:
            recommendations.append("Improve speech-emotion synchronization")
        
        if match_result['emotion_intensity'] < 0.5:
            recommendations.append("Increase emotional intensity")
        
        if match_result['viral_potential'] < 0.6:
            recommendations.append("Enhance viral elements in speech patterns")
        
        # Speech-specific recommendations
        speech_chars = match_result['speech_characteristics']
        if speech_chars['prosodic_variation'] < 0.3:
            recommendations.append("Add more prosodic variation to speech")
        
        if speech_chars['rhythm_consistency'] < 0.5:
            recommendations.append("Improve rhythm consistency")
        
        return recommendations
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for speech-emotion matching."""
        # Forward pass
        outputs = self.forward(batch['speech_features'], batch['emotion_features'])
        
        losses = {}
        total_loss = 0.0
        
        # Synchronization loss
        if 'sync_labels' in batch:
            sync_loss = F.binary_cross_entropy(
                outputs['sync_score'].squeeze(),
                batch['sync_labels']
            )
            losses['sync_loss'] = sync_loss.item()
            total_loss += sync_loss
        
        # Correlation loss
        if 'emotion_labels' in batch:
            correlation_loss = F.cross_entropy(
                outputs['correlation_probs'],
                batch['emotion_labels']
            )
            losses['correlation_loss'] = correlation_loss.item()
            total_loss += correlation_loss
        
        # Viral prediction loss
        if 'viral_labels' in batch:
            viral_loss = F.binary_cross_entropy(
                outputs['viral_score'].squeeze(),
                batch['viral_labels']
            )
            losses['viral_loss'] = viral_loss.item()
            total_loss += viral_loss
        
        losses['total_loss'] = total_loss.item()
        
        # Backward pass
        if total_loss > 0:
            total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for speech-emotion matching."""
        return self.train_step(batch)