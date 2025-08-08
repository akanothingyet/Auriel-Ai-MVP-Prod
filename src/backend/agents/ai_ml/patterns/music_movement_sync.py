"""
Music-Movement Synchronization Detection
=======================================

Detects synchronization between music and movement patterns for viral moment identification.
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
from scipy.fft import fft, fftfreq

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from ..security.adversarial_detector import AdversarialDetector
from backend.core.security.audit_logger import get_audit_logger

logger = logging.getLogger(__name__)


class SyncType(Enum):
    """Types of music-movement synchronization."""
    BEAT_SYNC = "beat_sync"
    RHYTHM_SYNC = "rhythm_sync"
    MELODY_SYNC = "melody_sync"
    ENERGY_SYNC = "energy_sync"
    DYNAMIC_SYNC = "dynamic_sync"
    ACCENT_SYNC = "accent_sync"


@dataclass
class MusicMovementPair:
    """Paired music and movement data."""
    music_features: torch.Tensor
    movement_features: torch.Tensor
    beat_times: torch.Tensor
    movement_keypoints: torch.Tensor
    sync_type: SyncType
    sync_strength: float
    timestamp: float
    duration: float
    content_id: str


class MusicFeatureAnalyzer(nn.Module):
    """Analyze music features for synchronization detection."""
    
    def __init__(self, input_dim: int, feature_dim: int = 128):
        super().__init__()
        self.input_dim = input_dim
        self.feature_dim = feature_dim
        
        # Rhythm analysis
        self.rhythm_analyzer = nn.Sequential(
            nn.Conv1d(1, 32, kernel_size=5, padding=2),
            nn.ReLU(),
            nn.BatchNorm1d(32),
            nn.Conv1d(32, 64, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.BatchNorm1d(64),
            nn.AdaptiveAvgPool1d(feature_dim)
        )
        
        # Beat detection network
        self.beat_detector = nn.Sequential(
            nn.Linear(input_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Tempo estimation
        self.tempo_estimator = nn.Sequential(
            nn.Linear(input_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Musical energy analyzer
        self.energy_analyzer = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Spectral features
        self.spectral_analyzer = nn.Sequential(
            nn.Linear(input_dim, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, feature_dim)
        )
    
    def forward(self, music_input: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze music features."""
        # Rhythm analysis
        rhythm_input = music_input.unsqueeze(1)
        rhythm_features = self.rhythm_analyzer(rhythm_input).squeeze(-1)
        
        # Beat detection
        beat_probability = self.beat_detector(music_input)
        
        # Tempo estimation
        tempo_normalized = self.tempo_estimator(music_input)
        
        # Energy analysis
        energy_level = self.energy_analyzer(music_input)
        
        # Spectral features
        spectral_features = self.spectral_analyzer(music_input)
        
        return {
            'rhythm_features': rhythm_features,
            'beat_probability': beat_probability,
            'tempo_normalized': tempo_normalized,
            'energy_level': energy_level,
            'spectral_features': spectral_features
        }


class MovementFeatureAnalyzer(nn.Module):
    """Analyze movement features for synchronization detection."""
    
    def __init__(self, input_dim: int, feature_dim: int = 128):
        super().__init__()
        self.input_dim = input_dim
        self.feature_dim = feature_dim
        
        # Motion analysis
        self.motion_analyzer = nn.Sequential(
            nn.Linear(input_dim, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU()
        )
        
        # Velocity estimation
        self.velocity_estimator = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 3)  # x, y, z velocity
        )
        
        # Acceleration analysis
        self.acceleration_analyzer = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 3)  # x, y, z acceleration
        )
        
        # Movement rhythm detector
        self.movement_rhythm = nn.LSTM(
            input_size=128,
            hidden_size=feature_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.1
        )
        
        # Movement energy predictor
        self.movement_energy = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, movement_input: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze movement features."""
        # Motion analysis
        motion_features = self.motion_analyzer(movement_input)
        
        # Velocity estimation
        velocity = self.velocity_estimator(movement_input)
        
        # Acceleration analysis
        acceleration = self.acceleration_analyzer(movement_input)
        
        # Movement rhythm
        rhythm_input = motion_features.unsqueeze(1)
        rhythm_features, _ = self.movement_rhythm(rhythm_input)
        rhythm_features = rhythm_features.squeeze(1)
        
        # Movement energy
        energy_level = self.movement_energy(motion_features)
        
        return {
            'motion_features': motion_features,
            'velocity': velocity,
            'acceleration': acceleration,
            'rhythm_features': rhythm_features,
            'energy_level': energy_level
        }


class MusicMovementSyncDetector(BaseModel):
    """Music-movement synchronization detection system."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Feature dimensions
        self.music_input_dim = self.config.get('custom_params', {}).get('music_input_dim', 512)
        self.movement_input_dim = self.config.get('custom_params', {}).get('movement_input_dim', 256)
        self.feature_dim = self.config.get('custom_params', {}).get('feature_dim', 128)
        
        # Build synchronization models
        self._build_sync_models()
        
        # Synchronization patterns storage
        self.sync_patterns = {}
        self.viral_sync_patterns = []
        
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
            name="MusicMovementSyncDetector",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Music-movement synchronization detection",
            input_shape=(768,),
            output_dim=128,
            feature_dim=128,
            hidden_dims=[256, 128],
            dropout_rate=0.1,
            custom_params={
                'music_input_dim': 512,
                'movement_input_dim': 256,
                'feature_dim': 128,
                'sync_threshold': 0.75,
                'viral_threshold': 0.8,
                'temporal_window': 2.0,
                'beat_tolerance': 0.1
            }
        )
    
    def _build_sync_models(self):
        """Build synchronization detection models."""
        # Feature analyzers
        self.music_analyzer = MusicFeatureAnalyzer(
            self.music_input_dim, self.feature_dim
        )
        
        self.movement_analyzer = MovementFeatureAnalyzer(
            self.movement_input_dim, self.feature_dim
        )
        
        # Synchronization detectors
        self.beat_sync_detector = nn.Sequential(
            nn.Linear(self.feature_dim * 2, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        self.rhythm_sync_detector = nn.Sequential(
            nn.Linear(self.feature_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        self.energy_sync_detector = nn.Sequential(
            nn.Linear(4, 128),  # 2 energy levels + 2 normalized values
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Viral synchronization predictor
        self.viral_sync_predictor = nn.Sequential(
            nn.Linear(self.feature_dim * 2 + 3, 256),  # +3 for sync scores
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Synchronization type classifier
        self.sync_type_classifier = nn.Sequential(
            nn.Linear(self.feature_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, len(SyncType)),
            nn.Softmax(dim=-1)
        )
        
        # Temporal alignment network
        self.temporal_aligner = nn.Sequential(
            nn.Linear(self.feature_dim * 2, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Tanh()
        )
    
    def forward(self, music_input: torch.Tensor, 
                movement_input: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass for music-movement synchronization detection."""
        # Security validation
        all_features = torch.cat([
            music_input.flatten(),
            movement_input.flatten()
        ])
        
        is_safe, security_report = self.adversarial_detector.validate_input(all_features)
        
        if not is_safe:
            logger.warning(f"Adversarial input detected: {security_report['detected_attacks']}")
            self.audit_logger.log_adversarial_detection(
                security_report['detected_attacks'],
                'music_movement_sync',
                True
            )
        
        # Analyze features
        music_features = self.music_analyzer(music_input)
        movement_features = self.movement_analyzer(movement_input)
        
        # Combine features for synchronization detection
        combined_features = torch.cat([
            music_features['rhythm_features'],
            movement_features['rhythm_features']
        ], dim=-1)
        
        # Beat synchronization
        beat_sync_score = self.beat_sync_detector(combined_features)
        
        # Rhythm synchronization
        rhythm_sync_score = self.rhythm_sync_detector(combined_features)
        
        # Energy synchronization
        energy_input = torch.cat([
            music_features['energy_level'],
            movement_features['energy_level'],
            music_features['tempo_normalized'],
            movement_features['energy_level']  # Normalized movement energy
        ], dim=-1)
        energy_sync_score = self.energy_sync_detector(energy_input)
        
        # Viral synchronization prediction
        viral_input = torch.cat([
            combined_features,
            beat_sync_score,
            rhythm_sync_score,
            energy_sync_score
        ], dim=-1)
        viral_sync_score = self.viral_sync_predictor(viral_input)
        
        # Synchronization type classification
        sync_type_probs = self.sync_type_classifier(combined_features)
        
        # Temporal alignment
        alignment_offset = self.temporal_aligner(combined_features)
        
        return {
            'music_features': music_features,
            'movement_features': movement_features,
            'beat_sync_score': beat_sync_score,
            'rhythm_sync_score': rhythm_sync_score,
            'energy_sync_score': energy_sync_score,
            'viral_sync_score': viral_sync_score,
            'sync_type_probs': sync_type_probs,
            'alignment_offset': alignment_offset,
            'security_validated': is_safe
        }
    
    def detect_music_movement_sync(self, music_input: torch.Tensor,
                                  movement_input: torch.Tensor) -> Dict[str, Any]:
        """Detect music-movement synchronization."""
        self.eval()
        with torch.no_grad():
            outputs = self.forward(music_input, movement_input)
        
        # Analyze synchronization
        sync_threshold = self.config.get('custom_params', {}).get('sync_threshold', 0.75)
        
        # Get dominant sync type
        sync_type_probs = outputs['sync_type_probs'].squeeze()
        dominant_sync_idx = torch.argmax(sync_type_probs).item()
        dominant_sync_type = list(SyncType)[dominant_sync_idx]
        
        # Analyze sync scores
        beat_sync = outputs['beat_sync_score'].item()
        rhythm_sync = outputs['rhythm_sync_score'].item()
        energy_sync = outputs['energy_sync_score'].item()
        viral_sync = outputs['viral_sync_score'].item()
        
        # Overall synchronization score
        overall_sync = (beat_sync + rhythm_sync + energy_sync) / 3
        
        sync_result = {
            'is_synchronized': overall_sync > sync_threshold,
            'overall_sync_score': overall_sync,
            'beat_sync_score': beat_sync,
            'rhythm_sync_score': rhythm_sync,
            'energy_sync_score': energy_sync,
            'viral_sync_score': viral_sync,
            'dominant_sync_type': dominant_sync_type.value,
            'sync_type_confidence': sync_type_probs[dominant_sync_idx].item(),
            'alignment_offset': outputs['alignment_offset'].item(),
            'music_characteristics': {
                'tempo': outputs['music_features']['tempo_normalized'].item(),
                'energy': outputs['music_features']['energy_level'].item(),
                'beat_strength': outputs['music_features']['beat_probability'].item()
            },
            'movement_characteristics': {
                'energy': outputs['movement_features']['energy_level'].item(),
                'velocity_magnitude': torch.norm(outputs['movement_features']['velocity']).item(),
                'acceleration_magnitude': torch.norm(outputs['movement_features']['acceleration']).item()
            }
        }
        
        return sync_result
    
    def detect_viral_sync_moments(self, music_sequence: torch.Tensor,
                                 movement_sequence: torch.Tensor,
                                 timestamps: torch.Tensor) -> List[Dict[str, Any]]:
        """Detect viral synchronization moments in sequences."""
        if music_sequence.size(0) != movement_sequence.size(0):
            raise ValueError("Music and movement sequences must have same length")
        
        viral_moments = []
        viral_threshold = self.config.get('custom_params', {}).get('viral_threshold', 0.8)
        temporal_window = self.config.get('custom_params', {}).get('temporal_window', 2.0)
        
        # Analyze sequence
        for i in range(len(music_sequence)):
            sync_result = self.detect_music_movement_sync(
                music_sequence[i:i+1],
                movement_sequence[i:i+1]
            )
            
            # Check for viral potential
            if (sync_result['is_synchronized'] and 
                sync_result['viral_sync_score'] > viral_threshold and
                sync_result['overall_sync_score'] > 0.8):
                
                viral_moments.append({
                    'timestamp': timestamps[i].item(),
                    'duration': temporal_window,
                    'overall_sync_score': sync_result['overall_sync_score'],
                    'viral_sync_score': sync_result['viral_sync_score'],
                    'sync_type': sync_result['dominant_sync_type'],
                    'beat_sync': sync_result['beat_sync_score'],
                    'rhythm_sync': sync_result['rhythm_sync_score'],
                    'energy_sync': sync_result['energy_sync_score'],
                    'music_characteristics': sync_result['music_characteristics'],
                    'movement_characteristics': sync_result['movement_characteristics']
                })
        
        return viral_moments
    
    def learn_sync_patterns(self, training_pairs: List[MusicMovementPair]) -> Dict[str, Any]:
        """Learn synchronization patterns from training data."""
        if not training_pairs:
            return {'status': 'no_data'}
        
        # Analyze patterns by sync type
        sync_type_stats = {}
        viral_patterns = []
        
        self.eval()
        with torch.no_grad():
            for pair in training_pairs:
                sync_result = self.detect_music_movement_sync(
                    pair.music_features,
                    pair.movement_features
                )
                
                sync_type_key = pair.sync_type.value
                if sync_type_key not in sync_type_stats:
                    sync_type_stats[sync_type_key] = {
                        'sync_scores': [],
                        'viral_scores': [],
                        'alignment_offsets': [],
                        'count': 0
                    }
                
                sync_type_stats[sync_type_key]['sync_scores'].append(sync_result['overall_sync_score'])
                sync_type_stats[sync_type_key]['viral_scores'].append(sync_result['viral_sync_score'])
                sync_type_stats[sync_type_key]['alignment_offsets'].append(sync_result['alignment_offset'])
                sync_type_stats[sync_type_key]['count'] += 1
                
                # Store high-quality viral patterns
                if sync_result['viral_sync_score'] > 0.8:
                    viral_patterns.append({
                        'sync_type': sync_type_key,
                        'sync_score': sync_result['overall_sync_score'],
                        'viral_score': sync_result['viral_sync_score'],
                        'music_features': pair.music_features.cpu().numpy(),
                        'movement_features': pair.movement_features.cpu().numpy()
                    })
        
        # Analyze statistics
        for sync_type, stats in sync_type_stats.items():
            stats['avg_sync_score'] = np.mean(stats['sync_scores'])
            stats['avg_viral_score'] = np.mean(stats['viral_scores'])
            stats['avg_alignment_offset'] = np.mean(stats['alignment_offsets'])
            stats['sync_consistency'] = np.std(stats['sync_scores'])
        
        # Update internal storage
        self.sync_patterns.update(sync_type_stats)
        self.viral_sync_patterns.extend(viral_patterns)
        
        return {
            'status': 'learned',
            'num_patterns': len(training_pairs),
            'viral_patterns_found': len(viral_patterns),
            'sync_type_statistics': sync_type_stats,
            'best_sync_types': sorted(
                sync_type_stats.items(),
                key=lambda x: x[1]['avg_viral_score'],
                reverse=True
            )[:3]
        }
    
    def predict_sync_success(self, music_input: torch.Tensor,
                            movement_input: torch.Tensor) -> Dict[str, Any]:
        """Predict success probability based on music-movement synchronization."""
        sync_result = self.detect_music_movement_sync(music_input, movement_input)
        
        # Base success factors
        sync_factor = sync_result['overall_sync_score']
        viral_factor = sync_result['viral_sync_score']
        
        # Sync type specific adjustments
        sync_type = sync_result['dominant_sync_type']
        if sync_type in self.sync_patterns:
            type_stats = self.sync_patterns[sync_type]
            type_factor = type_stats['avg_viral_score']
        else:
            type_factor = 0.5
        
        # Energy matching factor
        music_energy = sync_result['music_characteristics']['energy']
        movement_energy = sync_result['movement_characteristics']['energy']
        energy_match = 1.0 - abs(music_energy - movement_energy)
        
        # Combined success prediction
        success_score = (
            sync_factor * 0.4 +
            viral_factor * 0.3 +
            type_factor * 0.2 +
            energy_match * 0.1
        )
        
        return {
            'success_probability': success_score,
            'sync_contribution': sync_factor * 0.4,
            'viral_contribution': viral_factor * 0.3,
            'type_contribution': type_factor * 0.2,
            'energy_contribution': energy_match * 0.1,
            'dominant_sync_type': sync_type,
            'recommendations': self._generate_sync_recommendations(sync_result)
        }
    
    def _generate_sync_recommendations(self, sync_result: Dict[str, Any]) -> List[str]:
        """Generate synchronization improvement recommendations."""
        recommendations = []
        
        if sync_result['overall_sync_score'] < 0.7:
            recommendations.append("Improve overall music-movement synchronization")
        
        if sync_result['beat_sync_score'] < 0.6:
            recommendations.append("Align movement more closely with musical beats")
        
        if sync_result['rhythm_sync_score'] < 0.6:
            recommendations.append("Match movement rhythm to musical rhythm")
        
        if sync_result['energy_sync_score'] < 0.6:
            recommendations.append("Synchronize movement energy with musical energy")
        
        # Specific recommendations based on characteristics
        music_chars = sync_result['music_characteristics']
        movement_chars = sync_result['movement_characteristics']
        
        if music_chars['tempo'] > 0.8 and movement_chars['velocity_magnitude'] < 0.5:
            recommendations.append("Increase movement speed to match high tempo music")
        
        if music_chars['energy'] > 0.8 and movement_chars['energy'] < 0.6:
            recommendations.append("Increase movement intensity to match high energy music")
        
        return recommendations
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for music-movement synchronization."""
        # Forward pass
        outputs = self.forward(batch['music_features'], batch['movement_features'])
        
        losses = {}
        total_loss = 0.0
        
        # Synchronization losses
        if 'beat_sync_labels' in batch:
            beat_loss = F.binary_cross_entropy(
                outputs['beat_sync_score'].squeeze(),
                batch['beat_sync_labels']
            )
            losses['beat_sync_loss'] = beat_loss.item()
            total_loss += beat_loss
        
        if 'rhythm_sync_labels' in batch:
            rhythm_loss = F.binary_cross_entropy(
                outputs['rhythm_sync_score'].squeeze(),
                batch['rhythm_sync_labels']
            )
            losses['rhythm_sync_loss'] = rhythm_loss.item()
            total_loss += rhythm_loss
        
        if 'viral_sync_labels' in batch:
            viral_loss = F.binary_cross_entropy(
                outputs['viral_sync_score'].squeeze(),
                batch['viral_sync_labels']
            )
            losses['viral_sync_loss'] = viral_loss.item()
            total_loss += viral_loss
        
        # Sync type classification loss
        if 'sync_type_labels' in batch:
            type_loss = F.cross_entropy(
                outputs['sync_type_probs'],
                batch['sync_type_labels']
            )
            losses['sync_type_loss'] = type_loss.item()
            total_loss += type_loss
        
        losses['total_loss'] = total_loss.item()
        
        # Backward pass
        if total_loss > 0:
            total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for music-movement synchronization."""
        return self.train_step(batch)