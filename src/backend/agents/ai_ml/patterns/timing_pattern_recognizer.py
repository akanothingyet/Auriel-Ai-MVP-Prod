"""
Timing Pattern Recognition System
=================================

Recognizes temporal patterns and synchronization across multiple modalities for viral content detection.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import logging
from scipy import signal
from collections import defaultdict

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from ..security.adversarial_detector import AdversarialDetector
from backend.core.security.audit_logger import get_audit_logger

logger = logging.getLogger(__name__)


class TimingPatternType(Enum):
    """Types of timing patterns."""
    RHYTHM_PATTERN = "rhythm_pattern"
    BEAT_PATTERN = "beat_pattern"
    ACCENT_PATTERN = "accent_pattern"
    CRESCENDO_PATTERN = "crescendo_pattern"
    STACCATO_PATTERN = "staccato_pattern"
    SYNC_PATTERN = "sync_pattern"
    VIRAL_TIMING = "viral_timing"
    HOOK_TIMING = "hook_timing"


@dataclass
class TimingEvent:
    """Single timing event in a sequence."""
    timestamp: float
    duration: float
    intensity: float
    modality: str
    event_type: str
    features: torch.Tensor


@dataclass
class TimingSequence:
    """Sequence of timing events."""
    events: List[TimingEvent]
    sequence_duration: float
    pattern_type: TimingPatternType
    sync_strength: float
    viral_score: float
    content_id: str


class TemporalFeatureExtractor(nn.Module):
    """Extract temporal features from multi-modal input."""
    
    def __init__(self, input_dim: int, sequence_length: int = 100):
        super().__init__()
        self.input_dim = input_dim
        self.sequence_length = sequence_length
        
        # Temporal convolution layers
        self.temporal_conv = nn.Sequential(
            nn.Conv1d(input_dim, 64, kernel_size=5, padding=2),
            nn.ReLU(),
            nn.BatchNorm1d(64),
            nn.Conv1d(64, 128, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.BatchNorm1d(128),
            nn.Conv1d(128, 256, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.BatchNorm1d(256)
        )
        
        # Rhythm detection
        self.rhythm_detector = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Pattern periodicity detector
        self.periodicity_detector = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Temporal attention
        self.temporal_attention = nn.MultiheadAttention(
            embed_dim=256,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
    
    def forward(self, temporal_input: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Extract temporal features."""
        # Temporal convolution
        conv_features = self.temporal_conv(temporal_input.transpose(1, 2)).transpose(1, 2)
        
        # Rhythm detection
        rhythm_scores = self.rhythm_detector(conv_features)
        
        # Periodicity detection
        periodicity_scores = self.periodicity_detector(conv_features)
        
        # Temporal attention
        attended_features, attention_weights = self.temporal_attention(
            conv_features, conv_features, conv_features
        )
        
        return {
            'conv_features': conv_features,
            'rhythm_scores': rhythm_scores,
            'periodicity_scores': periodicity_scores,
            'attended_features': attended_features,
            'attention_weights': attention_weights
        }


class SynchronizationAnalyzer(nn.Module):
    """Analyze synchronization between different modalities."""
    
    def __init__(self, feature_dim: int):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Cross-correlation network
        self.cross_correlation = nn.Sequential(
            nn.Linear(feature_dim * 2, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Phase alignment detector
        self.phase_detector = nn.Sequential(
            nn.Linear(feature_dim * 2, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Tanh()  # Phase offset
        )
        
        # Synchronization strength predictor
        self.sync_strength = nn.Sequential(
            nn.Linear(feature_dim * 2, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, features_a: torch.Tensor, 
                features_b: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze synchronization between two feature sets."""
        # Combine features
        combined = torch.cat([features_a, features_b], dim=-1)
        
        # Cross-correlation
        correlation = self.cross_correlation(combined)
        
        # Phase alignment
        phase_offset = self.phase_detector(combined)
        
        # Synchronization strength
        strength = self.sync_strength(combined)
        
        return {
            'correlation': correlation,
            'phase_offset': phase_offset,
            'sync_strength': strength
        }


class TimingPatternRecognizer(BaseModel):
    """Timing pattern recognition system for multi-modal synchronization."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Configuration
        self.sequence_length = self.config.get('custom_params', {}).get('sequence_length', 100)
        self.feature_dim = self.config.get('custom_params', {}).get('feature_dim', 256)
        self.num_modalities = self.config.get('custom_params', {}).get('num_modalities', 4)
        
        # Build timing models
        self._build_timing_models()
        
        # Pattern storage
        self.timing_patterns = defaultdict(list)
        self.viral_timing_patterns = []
        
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
            name="TimingPatternRecognizer",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Timing pattern recognition for synchronized patterns",
            input_shape=(100, 256),
            output_dim=256,
            feature_dim=256,
            hidden_dims=[512, 256],
            dropout_rate=0.1,
            custom_params={
                'sequence_length': 100,
                'feature_dim': 256,
                'num_modalities': 4,
                'sync_threshold': 0.75,
                'viral_threshold': 0.8,
                'pattern_memory_size': 1000,
                'temporal_window': 5.0
            }
        )
    
    def _build_timing_models(self):
        """Build timing pattern recognition models."""
        # Temporal feature extractor
        self.temporal_extractor = TemporalFeatureExtractor(
            self.feature_dim, self.sequence_length
        )
        
        # Synchronization analyzer
        self.sync_analyzer = SynchronizationAnalyzer(self.feature_dim)
        
        # Timing pattern classifier
        self.pattern_classifier = nn.Sequential(
            nn.Linear(self.feature_dim, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, len(TimingPatternType)),
            nn.Softmax(dim=-1)
        )
        
        # Viral timing detector
        self.viral_timing_detector = nn.Sequential(
            nn.Linear(self.feature_dim + 2, 256),  # +2 for sync metrics
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Multi-modal synchronization network
        self.multi_modal_sync = nn.Sequential(
            nn.Linear(self.feature_dim * self.num_modalities, 512),
            nn.ReLU(),
            nn.BatchNorm1d(512),
            nn.Dropout(0.1),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, 1),
            nn.Sigmoid()
        )
        
        # Timing quality predictor
        self.timing_quality = nn.Sequential(
            nn.Linear(self.feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Pattern memory network
        self.pattern_memory = nn.LSTM(
            input_size=self.feature_dim,
            hidden_size=self.feature_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.1
        )
    
    def forward(self, temporal_sequence: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass for timing pattern recognition."""
        # Security validation
        is_safe, security_report = self.adversarial_detector.validate_input(temporal_sequence.flatten())
        
        if not is_safe:
            logger.warning(f"Adversarial input detected: {security_report['detected_attacks']}")
            self.audit_logger.log_adversarial_detection(
                security_report['detected_attacks'],
                'timing_pattern_recognition',
                True
            )
        
        # Extract temporal features
        temporal_features = self.temporal_extractor(temporal_sequence)
        
        # Pattern classification
        pattern_probs = self.pattern_classifier(
            temporal_features['attended_features'].mean(dim=1)
        )
        
        # Viral timing detection
        viral_input = torch.cat([
            temporal_features['attended_features'].mean(dim=1),
            temporal_features['rhythm_scores'].mean(dim=1),
            temporal_features['periodicity_scores'].mean(dim=1)
        ], dim=-1)
        viral_score = self.viral_timing_detector(viral_input)
        
        # Timing quality
        quality_score = self.timing_quality(
            temporal_features['attended_features'].mean(dim=1)
        )
        
        # Pattern memory
        memory_output, _ = self.pattern_memory(temporal_features['attended_features'])
        
        return {
            'temporal_features': temporal_features,
            'pattern_probs': pattern_probs,
            'viral_score': viral_score,
            'quality_score': quality_score,
            'memory_output': memory_output,
            'security_validated': is_safe
        }
    
    def recognize_timing_patterns(self, temporal_sequence: torch.Tensor) -> Dict[str, Any]:
        """Recognize timing patterns in temporal sequence."""
        self.eval()
        with torch.no_grad():
            outputs = self.forward(temporal_sequence)
        
        # Get dominant pattern
        pattern_probs = outputs['pattern_probs'].squeeze()
        dominant_pattern_idx = torch.argmax(pattern_probs).item()
        dominant_pattern = list(TimingPatternType)[dominant_pattern_idx]
        
        # Analyze temporal characteristics
        temporal_features = outputs['temporal_features']
        
        recognition_result = {
            'dominant_pattern': dominant_pattern.value,
            'pattern_confidence': pattern_probs[dominant_pattern_idx].item(),
            'viral_score': outputs['viral_score'].item(),
            'quality_score': outputs['quality_score'].item(),
            'timing_characteristics': {
                'rhythm_strength': temporal_features['rhythm_scores'].mean().item(),
                'periodicity': temporal_features['periodicity_scores'].mean().item(),
                'temporal_complexity': temporal_features['attended_features'].std().item(),
                'attention_peaks': self._find_attention_peaks(temporal_features['attention_weights'])
            },
            'pattern_distribution': {
                pattern_type.value: prob.item() 
                for pattern_type, prob in zip(TimingPatternType, pattern_probs)
            }
        }
        
        return recognition_result
    
    def detect_multi_modal_synchronization(self, modality_sequences: List[torch.Tensor]) -> Dict[str, Any]:
        """Detect synchronization across multiple modalities."""
        if len(modality_sequences) != self.num_modalities:
            raise ValueError(f"Expected {self.num_modalities} modalities, got {len(modality_sequences)}")
        
        # Process each modality
        modality_outputs = []
        for sequence in modality_sequences:
            outputs = self.forward(sequence)
            modality_outputs.append(outputs)
        
        # Analyze pairwise synchronization
        sync_matrix = torch.zeros(self.num_modalities, self.num_modalities)
        
        for i in range(self.num_modalities):
            for j in range(i + 1, self.num_modalities):
                features_i = modality_outputs[i]['temporal_features']['attended_features'].mean(dim=1)
                features_j = modality_outputs[j]['temporal_features']['attended_features'].mean(dim=1)
                
                sync_analysis = self.sync_analyzer(features_i, features_j)
                sync_matrix[i, j] = sync_analysis['sync_strength'].item()
                sync_matrix[j, i] = sync_matrix[i, j]
        
        # Overall synchronization
        combined_features = torch.cat([
            output['temporal_features']['attended_features'].mean(dim=1)
            for output in modality_outputs
        ], dim=-1)
        
        overall_sync = self.multi_modal_sync(combined_features)
        
        return {
            'overall_sync_score': overall_sync.item(),
            'sync_matrix': sync_matrix.tolist(),
            'modality_patterns': [
                self.recognize_timing_patterns(seq) for seq in modality_sequences
            ],
            'sync_threshold_met': overall_sync.item() > self.config.get('custom_params', {}).get('sync_threshold', 0.75),
            'strongest_pair': self._find_strongest_sync_pair(sync_matrix),
            'weakest_pair': self._find_weakest_sync_pair(sync_matrix)
        }
    
    def detect_viral_timing_moments(self, temporal_sequence: torch.Tensor,
                                   timestamps: torch.Tensor) -> List[Dict[str, Any]]:
        """Detect viral timing moments in sequence."""
        viral_moments = []
        viral_threshold = self.config.get('custom_params', {}).get('viral_threshold', 0.8)
        temporal_window = self.config.get('custom_params', {}).get('temporal_window', 5.0)
        
        # Sliding window analysis
        window_size = min(50, temporal_sequence.size(0))
        
        for i in range(0, temporal_sequence.size(0) - window_size + 1, window_size // 2):
            window = temporal_sequence[i:i + window_size]
            
            recognition_result = self.recognize_timing_patterns(window)
            
            # Check for viral potential
            if (recognition_result['viral_score'] > viral_threshold and
                recognition_result['quality_score'] > 0.7):
                
                viral_moments.append({
                    'start_timestamp': timestamps[i].item(),
                    'end_timestamp': timestamps[min(i + window_size - 1, len(timestamps) - 1)].item(),
                    'duration': temporal_window,
                    'viral_score': recognition_result['viral_score'],
                    'quality_score': recognition_result['quality_score'],
                    'pattern_type': recognition_result['dominant_pattern'],
                    'timing_characteristics': recognition_result['timing_characteristics']
                })
        
        return viral_moments
    
    def learn_timing_patterns(self, training_sequences: List[TimingSequence]) -> Dict[str, Any]:
        """Learn timing patterns from training data."""
        if not training_sequences:
            return {'status': 'no_data'}
        
        # Analyze patterns by type
        pattern_stats = {}
        viral_patterns = []
        
        for sequence in training_sequences:
            # Convert events to tensor
            event_features = torch.stack([event.features for event in sequence.events])
            
            # Recognize patterns
            recognition_result = self.recognize_timing_patterns(event_features)
            
            pattern_type = sequence.pattern_type.value
            if pattern_type not in pattern_stats:
                pattern_stats[pattern_type] = {
                    'viral_scores': [],
                    'quality_scores': [],
                    'sync_strengths': [],
                    'count': 0
                }
            
            pattern_stats[pattern_type]['viral_scores'].append(recognition_result['viral_score'])
            pattern_stats[pattern_type]['quality_scores'].append(recognition_result['quality_score'])
            pattern_stats[pattern_type]['sync_strengths'].append(sequence.sync_strength)
            pattern_stats[pattern_type]['count'] += 1
            
            # Store high-quality viral patterns
            if recognition_result['viral_score'] > 0.8:
                viral_patterns.append({
                    'pattern_type': pattern_type,
                    'viral_score': recognition_result['viral_score'],
                    'quality_score': recognition_result['quality_score'],
                    'sequence_features': event_features.cpu().numpy()
                })
        
        # Calculate statistics
        for pattern_type, stats in pattern_stats.items():
            stats['avg_viral_score'] = np.mean(stats['viral_scores'])
            stats['avg_quality_score'] = np.mean(stats['quality_scores'])
            stats['avg_sync_strength'] = np.mean(stats['sync_strengths'])
            stats['viral_consistency'] = np.std(stats['viral_scores'])
        
        # Update internal storage
        self.timing_patterns.update(pattern_stats)
        self.viral_timing_patterns.extend(viral_patterns)
        
        return {
            'status': 'learned',
            'num_sequences': len(training_sequences),
            'viral_patterns_found': len(viral_patterns),
            'pattern_statistics': pattern_stats,
            'best_viral_patterns': sorted(
                pattern_stats.items(),
                key=lambda x: x[1]['avg_viral_score'],
                reverse=True
            )[:3]
        }
    
    def _find_attention_peaks(self, attention_weights: torch.Tensor) -> List[int]:
        """Find attention peaks in temporal sequence."""
        # Average attention across heads
        avg_attention = attention_weights.mean(dim=1).squeeze()
        
        # Find peaks
        peaks = []
        for i in range(1, len(avg_attention) - 1):
            if (avg_attention[i] > avg_attention[i-1] and 
                avg_attention[i] > avg_attention[i+1] and
                avg_attention[i] > avg_attention.mean() + avg_attention.std()):
                peaks.append(i)
        
        return peaks
    
    def _find_strongest_sync_pair(self, sync_matrix: torch.Tensor) -> Tuple[int, int]:
        """Find the strongest synchronization pair."""
        # Set diagonal to 0 to avoid self-sync
        sync_matrix = sync_matrix.clone()
        sync_matrix.fill_diagonal_(0)
        
        max_idx = torch.argmax(sync_matrix)
        i, j = max_idx // sync_matrix.size(0), max_idx % sync_matrix.size(0)
        return int(i), int(j)
    
    def _find_weakest_sync_pair(self, sync_matrix: torch.Tensor) -> Tuple[int, int]:
        """Find the weakest synchronization pair."""
        # Set diagonal to 1 to avoid self-sync
        sync_matrix = sync_matrix.clone()
        sync_matrix.fill_diagonal_(1)
        
        min_idx = torch.argmin(sync_matrix)
        i, j = min_idx // sync_matrix.size(0), min_idx % sync_matrix.size(0)
        return int(i), int(j)
    
    def predict_timing_success(self, temporal_sequence: torch.Tensor) -> Dict[str, Any]:
        """Predict success based on timing patterns."""
        recognition_result = self.recognize_timing_patterns(temporal_sequence)
        
        # Base success factors
        viral_factor = recognition_result['viral_score']
        quality_factor = recognition_result['quality_score']
        
        # Pattern type factor
        pattern_type = recognition_result['dominant_pattern']
        if pattern_type in self.timing_patterns:
            type_stats = self.timing_patterns[pattern_type]
            type_factor = type_stats['avg_viral_score']
        else:
            type_factor = 0.5
        
        # Timing characteristics factor
        timing_chars = recognition_result['timing_characteristics']
        rhythm_factor = timing_chars['rhythm_strength']
        
        # Combined success prediction
        success_score = (
            viral_factor * 0.3 +
            quality_factor * 0.25 +
            type_factor * 0.25 +
            rhythm_factor * 0.2
        )
        
        return {
            'success_probability': success_score,
            'viral_contribution': viral_factor * 0.3,
            'quality_contribution': quality_factor * 0.25,
            'pattern_contribution': type_factor * 0.25,
            'rhythm_contribution': rhythm_factor * 0.2,
            'dominant_pattern': pattern_type,
            'recommendations': self._generate_timing_recommendations(recognition_result)
        }
    
    def _generate_timing_recommendations(self, recognition_result: Dict[str, Any]) -> List[str]:
        """Generate timing improvement recommendations."""
        recommendations = []
        
        if recognition_result['viral_score'] < 0.7:
            recommendations.append("Improve timing for viral potential")
        
        if recognition_result['quality_score'] < 0.7:
            recommendations.append("Enhance timing quality and consistency")
        
        timing_chars = recognition_result['timing_characteristics']
        
        if timing_chars['rhythm_strength'] < 0.5:
            recommendations.append("Strengthen rhythmic patterns")
        
        if timing_chars['periodicity'] < 0.5:
            recommendations.append("Improve timing periodicity and repetition")
        
        if len(timing_chars['attention_peaks']) < 3:
            recommendations.append("Create more attention-grabbing timing moments")
        
        return recommendations
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for timing pattern recognition."""
        # Forward pass
        outputs = self.forward(batch['temporal_sequence'])
        
        losses = {}
        total_loss = 0.0
        
        # Pattern classification loss
        if 'pattern_labels' in batch:
            pattern_loss = F.cross_entropy(
                outputs['pattern_probs'],
                batch['pattern_labels']
            )
            losses['pattern_loss'] = pattern_loss.item()
            total_loss += pattern_loss
        
        # Viral timing loss
        if 'viral_labels' in batch:
            viral_loss = F.binary_cross_entropy(
                outputs['viral_score'].squeeze(),
                batch['viral_labels']
            )
            losses['viral_loss'] = viral_loss.item()
            total_loss += viral_loss
        
        # Quality loss
        if 'quality_labels' in batch:
            quality_loss = F.binary_cross_entropy(
                outputs['quality_score'].squeeze(),
                batch['quality_labels']
            )
            losses['quality_loss'] = quality_loss.item()
            total_loss += quality_loss
        
        losses['total_loss'] = total_loss.item()
        
        # Backward pass
        if total_loss > 0:
            total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for timing pattern recognition."""
        return self.train_step(batch)