"""
Viral Moment Detection System
============================

Detects viral moments using synchronized multi-modal patterns.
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


class ViralMomentType(Enum):
    """Types of viral moments."""
    PEAK_SYNCHRONIZATION = "peak_synchronization"
    EMOTIONAL_CLIMAX = "emotional_climax"
    RHYTHM_EXPLOSION = "rhythm_explosion"
    SURPRISE_ELEMENT = "surprise_element"
    HOOK_MOMENT = "hook_moment"
    CRESCENDO_PEAK = "crescendo_peak"
    PERFECT_TIMING = "perfect_timing"
    MULTI_MODAL_SYNC = "multi_modal_sync"


@dataclass
class ViralMoment:
    """Detected viral moment."""
    start_time: float
    end_time: float
    duration: float
    viral_score: float
    moment_type: ViralMomentType
    synchronization_strength: float
    emotional_intensity: float
    rhythm_strength: float
    surprise_factor: float
    features: Dict[str, torch.Tensor]
    content_id: str


@dataclass
class SynchronizedPattern:
    """Synchronized pattern across modalities."""
    audio_features: torch.Tensor
    visual_features: torch.Tensor
    text_features: torch.Tensor
    emotion_features: torch.Tensor
    timing_features: torch.Tensor
    sync_scores: Dict[str, float]
    viral_potential: float
    timestamp: float


class ViralMomentClassifier(nn.Module):
    """Classify different types of viral moments."""
    
    def __init__(self, feature_dim: int):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Multi-modal feature fusion
        self.feature_fusion = nn.Sequential(
            nn.Linear(feature_dim * 5, 512),  # 5 modalities
            nn.ReLU(),
            nn.BatchNorm1d(512),
            nn.Dropout(0.1),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, 128)
        )
        
        # Viral moment type classifier
        self.moment_classifier = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, len(ViralMomentType)),
            nn.Softmax(dim=-1)
        )
        
        # Viral intensity predictor
        self.intensity_predictor = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Synchronization strength predictor
        self.sync_predictor = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, multi_modal_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Classify viral moments."""
        # Fuse features
        fused = self.feature_fusion(multi_modal_features)
        
        # Classify moment type
        moment_probs = self.moment_classifier(fused)
        
        # Predict intensity
        intensity = self.intensity_predictor(fused)
        
        # Predict synchronization
        sync_strength = self.sync_predictor(fused)
        
        return {
            'moment_probs': moment_probs,
            'viral_intensity': intensity,
            'sync_strength': sync_strength,
            'fused_features': fused
        }


class ViralPatternDatabase(nn.Module):
    """Database of viral patterns for matching."""
    
    def __init__(self, pattern_dim: int, max_patterns: int = 1000):
        super().__init__()
        self.pattern_dim = pattern_dim
        self.max_patterns = max_patterns
        
        # Pattern storage
        self.register_buffer('patterns', torch.zeros(max_patterns, pattern_dim))
        self.register_buffer('pattern_scores', torch.zeros(max_patterns))
        self.register_buffer('pattern_types', torch.zeros(max_patterns, dtype=torch.long))
        self.register_buffer('pattern_count', torch.tensor(0, dtype=torch.long))
        
        # Pattern matching network
        self.pattern_matcher = nn.Sequential(
            nn.Linear(pattern_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
    
    def add_pattern(self, pattern: torch.Tensor, score: float, pattern_type: int):
        """Add a new viral pattern to the database."""
        if self.pattern_count < self.max_patterns:
            idx = self.pattern_count
            self.patterns[idx] = pattern.detach()
            self.pattern_scores[idx] = score
            self.pattern_types[idx] = pattern_type
            self.pattern_count += 1
        else:
            # Replace lowest scoring pattern
            min_idx = torch.argmin(self.pattern_scores)
            if score > self.pattern_scores[min_idx]:
                self.patterns[min_idx] = pattern.detach()
                self.pattern_scores[min_idx] = score
                self.pattern_types[min_idx] = pattern_type
    
    def match_pattern(self, query_pattern: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Match query pattern against database."""
        if self.pattern_count == 0:
            return {'similarities': torch.tensor([]), 'indices': torch.tensor([])}
        
        # Calculate similarities
        similarities = []
        for i in range(self.pattern_count):
            combined = torch.cat([query_pattern, self.patterns[i]], dim=-1)
            similarity = self.pattern_matcher(combined)
            similarities.append(similarity)
        
        similarities = torch.stack(similarities)
        
        # Get top matches
        top_k = min(5, self.pattern_count)
        top_similarities, top_indices = torch.topk(similarities.squeeze(), top_k)
        
        return {
            'similarities': top_similarities,
            'indices': top_indices,
            'matched_scores': self.pattern_scores[top_indices],
            'matched_types': self.pattern_types[top_indices]
        }


class ViralMomentDetector(BaseModel):
    """Viral moment detection system using synchronized patterns."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Configuration
        self.feature_dim = self.config.get('custom_params', {}).get('feature_dim', 128)
        self.viral_threshold = self.config.get('custom_params', {}).get('viral_threshold', 0.8)
        self.sync_threshold = self.config.get('custom_params', {}).get('sync_threshold', 0.75)
        
        # Build viral detection models
        self._build_viral_models()
        
        # Viral moments storage
        self.detected_moments = []
        self.viral_statistics = defaultdict(list)
        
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
            name="ViralMomentDetector",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Viral moment detection using synchronized patterns",
            input_shape=(640,),  # 5 modalities × 128 features
            output_dim=128,
            feature_dim=128,
            hidden_dims=[256, 128],
            dropout_rate=0.1,
            custom_params={
                'feature_dim': 128,
                'viral_threshold': 0.8,
                'sync_threshold': 0.75,
                'moment_window': 3.0,
                'overlap_threshold': 0.5,
                'min_duration': 0.5,
                'max_duration': 10.0
            }
        )
    
    def _build_viral_models(self):
        """Build viral moment detection models."""
        # Viral moment classifier
        self.moment_classifier = ViralMomentClassifier(self.feature_dim)
        
        # Viral pattern database
        self.pattern_database = ViralPatternDatabase(
            self.feature_dim,
            self.config.get('custom_params', {}).get('max_patterns', 1000)
        )
        
        # Temporal viral detector
        self.temporal_detector = nn.LSTM(
            input_size=self.feature_dim,
            hidden_size=self.feature_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.1,
            bidirectional=True
        )
        
        # Viral peak detector
        self.peak_detector = nn.Sequential(
            nn.Linear(self.feature_dim * 2, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Multi-modal synchronization scorer
        self.sync_scorer = nn.Sequential(
            nn.Linear(self.feature_dim * 5, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Viral moment quality predictor
        self.quality_predictor = nn.Sequential(
            nn.Linear(self.feature_dim + 3, 128),  # +3 for metrics
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, synchronized_pattern: SynchronizedPattern) -> Dict[str, torch.Tensor]:
        """Forward pass for viral moment detection."""
        # Combine all features
        multi_modal_features = torch.cat([
            synchronized_pattern.audio_features,
            synchronized_pattern.visual_features,
            synchronized_pattern.text_features,
            synchronized_pattern.emotion_features,
            synchronized_pattern.timing_features
        ], dim=-1)
        
        # Security validation
        is_safe, security_report = self.adversarial_detector.validate_input(multi_modal_features)
        
        if not is_safe:
            logger.warning(f"Adversarial input detected: {security_report['detected_attacks']}")
            self.audit_logger.log_adversarial_detection(
                security_report['detected_attacks'],
                'viral_moment_detection',
                True
            )
        
        # Classify viral moment
        moment_outputs = self.moment_classifier(multi_modal_features)
        
        # Temporal analysis
        temporal_input = moment_outputs['fused_features'].unsqueeze(1)
        temporal_features, _ = self.temporal_detector(temporal_input)
        temporal_features = temporal_features.squeeze(1)
        
        # Peak detection
        peak_score = self.peak_detector(temporal_features)
        
        # Synchronization scoring
        sync_score = self.sync_scorer(multi_modal_features)
        
        # Quality prediction
        quality_input = torch.cat([
            moment_outputs['fused_features'],
            moment_outputs['viral_intensity'],
            moment_outputs['sync_strength'],
            peak_score
        ], dim=-1)
        quality_score = self.quality_predictor(quality_input)
        
        # Pattern matching
        pattern_match = self.pattern_database.match_pattern(moment_outputs['fused_features'])
        
        return {
            'moment_probs': moment_outputs['moment_probs'],
            'viral_intensity': moment_outputs['viral_intensity'],
            'sync_strength': moment_outputs['sync_strength'],
            'peak_score': peak_score,
            'sync_score': sync_score,
            'quality_score': quality_score,
            'pattern_match': pattern_match,
            'fused_features': moment_outputs['fused_features'],
            'security_validated': is_safe
        }
    
    def detect_viral_moments(self, synchronized_patterns: List[SynchronizedPattern]) -> List[ViralMoment]:
        """Detect viral moments in synchronized patterns."""
        viral_moments = []
        
        self.eval()
        for pattern in synchronized_patterns:
            with torch.no_grad():
                outputs = self.forward(pattern)
            
            # Check viral criteria
            viral_intensity = outputs['viral_intensity'].item()
            sync_strength = outputs['sync_strength'].item()
            peak_score = outputs['peak_score'].item()
            quality_score = outputs['quality_score'].item()
            
            # Combined viral score
            viral_score = (
                viral_intensity * 0.3 +
                sync_strength * 0.25 +
                peak_score * 0.25 +
                quality_score * 0.2
            )
            
            # Check if meets viral threshold
            if viral_score > self.viral_threshold:
                # Get dominant moment type
                moment_probs = outputs['moment_probs'].squeeze()
                dominant_type_idx = torch.argmax(moment_probs).item()
                dominant_type = list(ViralMomentType)[dominant_type_idx]
                
                # Create viral moment
                viral_moment = ViralMoment(
                    start_time=pattern.timestamp,
                    end_time=pattern.timestamp + self.config.get('custom_params', {}).get('moment_window', 3.0),
                    duration=self.config.get('custom_params', {}).get('moment_window', 3.0),
                    viral_score=viral_score,
                    moment_type=dominant_type,
                    synchronization_strength=sync_strength,
                    emotional_intensity=viral_intensity,
                    rhythm_strength=peak_score,
                    surprise_factor=quality_score,
                    features={
                        'audio': pattern.audio_features,
                        'visual': pattern.visual_features,
                        'text': pattern.text_features,
                        'emotion': pattern.emotion_features,
                        'timing': pattern.timing_features
                    },
                    content_id=f"viral_{len(viral_moments)}"
                )
                
                viral_moments.append(viral_moment)
                
                # Add to pattern database if high quality
                if viral_score > 0.9:
                    self.pattern_database.add_pattern(
                        outputs['fused_features'],
                        viral_score,
                        dominant_type_idx
                    )
        
        # Post-process: remove overlapping moments
        viral_moments = self._remove_overlapping_moments(viral_moments)
        
        # Store for statistics
        self.detected_moments.extend(viral_moments)
        
        return viral_moments
    
    def _remove_overlapping_moments(self, moments: List[ViralMoment]) -> List[ViralMoment]:
        """Remove overlapping viral moments, keeping the highest scoring ones."""
        if not moments:
            return moments
        
        # Sort by viral score (descending)
        sorted_moments = sorted(moments, key=lambda m: m.viral_score, reverse=True)
        
        non_overlapping = []
        overlap_threshold = self.config.get('custom_params', {}).get('overlap_threshold', 0.5)
        
        for moment in sorted_moments:
            overlaps = False
            
            for existing in non_overlapping:
                # Check for overlap
                overlap_start = max(moment.start_time, existing.start_time)
                overlap_end = min(moment.end_time, existing.end_time)
                
                if overlap_start < overlap_end:
                    overlap_duration = overlap_end - overlap_start
                    relative_overlap = overlap_duration / min(moment.duration, existing.duration)
                    
                    if relative_overlap > overlap_threshold:
                        overlaps = True
                        break
            
            if not overlaps:
                non_overlapping.append(moment)
        
        return non_overlapping
    
    def analyze_viral_patterns(self, viral_moments: List[ViralMoment]) -> Dict[str, Any]:
        """Analyze patterns in detected viral moments."""
        if not viral_moments:
            return {'status': 'no_moments'}
        
        # Analyze by moment type
        type_analysis = defaultdict(list)
        for moment in viral_moments:
            type_analysis[moment.moment_type.value].append(moment)
        
        # Calculate statistics
        analysis = {
            'total_moments': len(viral_moments),
            'avg_viral_score': np.mean([m.viral_score for m in viral_moments]),
            'avg_sync_strength': np.mean([m.synchronization_strength for m in viral_moments]),
            'avg_emotional_intensity': np.mean([m.emotional_intensity for m in viral_moments]),
            'avg_duration': np.mean([m.duration for m in viral_moments]),
            'moment_types': {}
        }
        
        # Analyze each moment type
        for moment_type, moments in type_analysis.items():
            analysis['moment_types'][moment_type] = {
                'count': len(moments),
                'avg_viral_score': np.mean([m.viral_score for m in moments]),
                'avg_sync_strength': np.mean([m.synchronization_strength for m in moments]),
                'avg_duration': np.mean([m.duration for m in moments]),
                'percentage': len(moments) / len(viral_moments) * 100
            }
        
        # Find dominant patterns
        analysis['dominant_moment_type'] = max(
            analysis['moment_types'].items(),
            key=lambda x: x[1]['count']
        )[0]
        
        analysis['highest_scoring_type'] = max(
            analysis['moment_types'].items(),
            key=lambda x: x[1]['avg_viral_score']
        )[0]
        
        return analysis
    
    def predict_viral_success(self, synchronized_patterns: List[SynchronizedPattern]) -> Dict[str, Any]:
        """Predict viral success based on synchronized patterns."""
        if not synchronized_patterns:
            return {'success_probability': 0.0, 'reason': 'no_patterns'}
        
        # Detect viral moments
        viral_moments = self.detect_viral_moments(synchronized_patterns)
        
        if not viral_moments:
            return {'success_probability': 0.3, 'reason': 'no_viral_moments'}
        
        # Calculate success factors
        moment_count_factor = min(len(viral_moments) / 5, 1.0)  # Normalize to 5 moments
        avg_viral_score = np.mean([m.viral_score for m in viral_moments])
        max_viral_score = max([m.viral_score for m in viral_moments])
        
        # Pattern diversity factor
        unique_types = len(set([m.moment_type for m in viral_moments]))
        diversity_factor = min(unique_types / 3, 1.0)  # Normalize to 3 types
        
        # Temporal distribution factor
        if len(viral_moments) > 1:
            time_spans = [m.end_time - m.start_time for m in viral_moments]
            distribution_factor = min(np.std(time_spans) / np.mean(time_spans), 1.0)
        else:
            distribution_factor = 0.5
        
        # Combined success probability
        success_probability = (
            moment_count_factor * 0.25 +
            avg_viral_score * 0.3 +
            max_viral_score * 0.2 +
            diversity_factor * 0.15 +
            distribution_factor * 0.1
        )
        
        return {
            'success_probability': success_probability,
            'viral_moments_count': len(viral_moments),
            'avg_viral_score': avg_viral_score,
            'max_viral_score': max_viral_score,
            'pattern_diversity': unique_types,
            'recommendations': self._generate_viral_recommendations(viral_moments)
        }
    
    def _generate_viral_recommendations(self, viral_moments: List[ViralMoment]) -> List[str]:
        """Generate recommendations for improving viral potential."""
        recommendations = []
        
        if not viral_moments:
            recommendations.append("Create more synchronized moments across modalities")
            return recommendations
        
        # Analyze moment types
        type_counts = defaultdict(int)
        for moment in viral_moments:
            type_counts[moment.moment_type.value] += 1
        
        # Type-specific recommendations
        if type_counts['peak_synchronization'] == 0:
            recommendations.append("Add peak synchronization moments")
        
        if type_counts['emotional_climax'] == 0:
            recommendations.append("Create emotional climax moments")
        
        if type_counts['hook_moment'] < 2:
            recommendations.append("Add more hook moments for engagement")
        
        # Quality recommendations
        avg_sync = np.mean([m.synchronization_strength for m in viral_moments])
        if avg_sync < 0.8:
            recommendations.append("Improve synchronization strength across modalities")
        
        avg_emotion = np.mean([m.emotional_intensity for m in viral_moments])
        if avg_emotion < 0.7:
            recommendations.append("Increase emotional intensity of viral moments")
        
        # Duration recommendations
        avg_duration = np.mean([m.duration for m in viral_moments])
        if avg_duration < 2.0:
            recommendations.append("Extend duration of viral moments")
        elif avg_duration > 5.0:
            recommendations.append("Shorten viral moments for better impact")
        
        return recommendations
    
    def learn_from_viral_moments(self, viral_moments: List[ViralMoment],
                                success_scores: List[float]) -> Dict[str, Any]:
        """Learn from viral moments and their success rates."""
        if len(viral_moments) != len(success_scores):
            raise ValueError("Number of moments must match number of success scores")
        
        # Analyze correlation with success
        moment_features = []
        for moment in viral_moments:
            features = {
                'viral_score': moment.viral_score,
                'sync_strength': moment.synchronization_strength,
                'emotional_intensity': moment.emotional_intensity,
                'rhythm_strength': moment.rhythm_strength,
                'surprise_factor': moment.surprise_factor,
                'duration': moment.duration,
                'type': moment.moment_type.value
            }
            moment_features.append(features)
        
        # Update viral statistics
        for moment, success in zip(viral_moments, success_scores):
            self.viral_statistics[moment.moment_type.value].append({
                'viral_score': moment.viral_score,
                'success_score': success,
                'features': moment_features
            })
        
        # Analyze patterns
        learning_results = {
            'moments_analyzed': len(viral_moments),
            'success_correlations': {},
            'learned_patterns': {}
        }
        
        # Calculate correlations
        for moment_type, data in self.viral_statistics.items():
            if len(data) > 5:  # Minimum samples for correlation
                viral_scores = [d['viral_score'] for d in data]
                success_scores = [d['success_score'] for d in data]
                
                correlation = np.corrcoef(viral_scores, success_scores)[0, 1]
                learning_results['success_correlations'][moment_type] = correlation
        
        return learning_results
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for viral moment detection."""
        # Create synchronized pattern from batch
        synchronized_pattern = SynchronizedPattern(
            audio_features=batch['audio_features'],
            visual_features=batch['visual_features'],
            text_features=batch['text_features'],
            emotion_features=batch['emotion_features'],
            timing_features=batch['timing_features'],
            sync_scores={},
            viral_potential=0.0,
            timestamp=0.0
        )
        
        # Forward pass
        outputs = self.forward(synchronized_pattern)
        
        losses = {}
        total_loss = 0.0
        
        # Viral moment classification loss
        if 'moment_labels' in batch:
            moment_loss = F.cross_entropy(
                outputs['moment_probs'],
                batch['moment_labels']
            )
            losses['moment_loss'] = moment_loss.item()
            total_loss += moment_loss
        
        # Viral intensity loss
        if 'viral_labels' in batch:
            intensity_loss = F.binary_cross_entropy(
                outputs['viral_intensity'].squeeze(),
                batch['viral_labels']
            )
            losses['intensity_loss'] = intensity_loss.item()
            total_loss += intensity_loss
        
        # Synchronization loss
        if 'sync_labels' in batch:
            sync_loss = F.binary_cross_entropy(
                outputs['sync_strength'].squeeze(),
                batch['sync_labels']
            )
            losses['sync_loss'] = sync_loss.item()
            total_loss += sync_loss
        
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
        """Validation step for viral moment detection."""
        return self.train_step(batch)