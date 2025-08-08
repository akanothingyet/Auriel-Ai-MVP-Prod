"""
Multi-Modal Feature Fusion System
==================================

Synchronized pattern recognition through multi-modal feature fusion.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from ..security.adversarial_detector import AdversarialDetector
from backend.core.security.audit_logger import get_audit_logger

logger = logging.getLogger(__name__)


@dataclass
class MultiModalInput:
    """Container for multi-modal input data."""
    audio_features: torch.Tensor
    visual_features: torch.Tensor
    text_features: torch.Tensor
    temporal_features: torch.Tensor
    timestamps: torch.Tensor
    content_id: str


class AttentionFusion(nn.Module):
    """Attention-based fusion for multi-modal features."""
    
    def __init__(self, feature_dims: List[int], output_dim: int):
        super().__init__()
        self.feature_dims = feature_dims
        self.output_dim = output_dim
        
        # Individual feature projections
        self.projections = nn.ModuleList([
            nn.Linear(dim, output_dim) for dim in feature_dims
        ])
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(
            embed_dim=output_dim,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
        
        # Fusion layers
        self.fusion = nn.Sequential(
            nn.Linear(output_dim * len(feature_dims), output_dim),
            nn.ReLU(),
            nn.LayerNorm(output_dim),
            nn.Dropout(0.1),
            nn.Linear(output_dim, output_dim)
        )
    
    def forward(self, features: List[torch.Tensor]) -> torch.Tensor:
        """Fuse multi-modal features with attention."""
        # Project features to common dimension
        projected = []
        for feat, proj in zip(features, self.projections):
            projected.append(proj(feat))
        
        # Stack for attention
        stacked = torch.stack(projected, dim=1)  # [batch, modalities, features]
        
        # Apply attention
        attended, _ = self.attention(stacked, stacked, stacked)
        
        # Flatten and fuse
        flattened = attended.view(attended.size(0), -1)
        fused = self.fusion(flattened)
        
        return fused


class TemporalAlignment(nn.Module):
    """Temporal alignment for multi-modal synchronization."""
    
    def __init__(self, feature_dim: int, max_length: int = 1000):
        super().__init__()
        self.feature_dim = feature_dim
        self.max_length = max_length
        
        # Temporal encoder
        self.temporal_encoder = nn.LSTM(
            input_size=feature_dim,
            hidden_size=feature_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.1,
            bidirectional=True
        )
        
        # Alignment network
        self.alignment = nn.Sequential(
            nn.Linear(feature_dim * 2, feature_dim),
            nn.ReLU(),
            nn.Linear(feature_dim, feature_dim)
        )
        
        # Synchronization detector
        self.sync_detector = nn.Sequential(
            nn.Linear(feature_dim * 2, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
    
    def forward(self, features: torch.Tensor, 
                timestamps: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """Align features temporally and detect synchronization."""
        # Temporal encoding
        encoded, _ = self.temporal_encoder(features)
        aligned = self.alignment(encoded)
        
        # Synchronization detection
        sync_pairs = []
        sync_scores = []
        
        for i in range(aligned.size(1) - 1):
            pair = torch.cat([aligned[:, i], aligned[:, i+1]], dim=-1)
            score = self.sync_detector(pair)
            sync_pairs.append(pair)
            sync_scores.append(score)
        
        sync_scores = torch.stack(sync_scores, dim=1)
        
        return aligned, sync_scores


class MultiModalFeatureFusion(BaseModel):
    """Multi-modal feature fusion system for synchronized pattern recognition."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Feature dimensions
        custom_params = self.config.get('custom_params', {})
        self.audio_dim = custom_params.get('audio_dim', 128)
        self.visual_dim = custom_params.get('visual_dim', 512)
        self.text_dim = custom_params.get('text_dim', 256)
        self.temporal_dim = custom_params.get('temporal_dim', 64)
        self.fusion_dim = custom_params.get('fusion_dim', 256)
        
        # Build fusion components
        self._build_fusion_models()
        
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
            name="MultiModalFeatureFusion",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Multi-modal feature fusion for synchronized patterns",
            input_shape=(768,),
            output_dim=256,
            feature_dim=256,
            hidden_dims=[512, 256],
            dropout_rate=0.1,
            custom_params={
                'audio_dim': 128,
                'visual_dim': 512,
                'text_dim': 256,
                'temporal_dim': 64,
                'fusion_dim': 256,
                'max_sequence_length': 1000,
                'sync_threshold': 0.7
            }
        )
    
    def _build_fusion_models(self):
        """Build fusion models."""
        # Feature dimensions
        feature_dims = [self.audio_dim, self.visual_dim, self.text_dim, self.temporal_dim]
        
        # Attention fusion
        self.attention_fusion = AttentionFusion(feature_dims, self.fusion_dim)
        
        # Temporal alignment
        custom_params = self.config.get('custom_params', {})
        self.temporal_alignment = TemporalAlignment(
            self.fusion_dim,
            custom_params.get('max_sequence_length', 1000)
        )
        
        # Synchronization classifier
        self.sync_classifier = nn.Sequential(
            nn.Linear(self.fusion_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Pattern quality predictor
        self.pattern_quality = nn.Sequential(
            nn.Linear(self.fusion_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Cross-modal correlation detector
        self.correlation_detector = nn.Sequential(
            nn.Linear(self.fusion_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
    
    def forward(self, multi_modal_input: MultiModalInput) -> Dict[str, torch.Tensor]:
        """Forward pass for multi-modal fusion."""
        # Security validation
        all_features = torch.cat([
            multi_modal_input.audio_features.flatten(),
            multi_modal_input.visual_features.flatten(),
            multi_modal_input.text_features.flatten(),
            multi_modal_input.temporal_features.flatten()
        ])
        
        is_safe, security_report = self.adversarial_detector.validate_input(all_features)
        
        if not is_safe:
            logger.warning(f"Adversarial input detected: {security_report['detected_attacks']}")
            self.audit_logger.log_adversarial_detection(
                security_report['detected_attacks'],
                'multi_modal_fusion',
                True
            )
        
        # Prepare features
        features = [
            multi_modal_input.audio_features,
            multi_modal_input.visual_features,
            multi_modal_input.text_features,
            multi_modal_input.temporal_features
        ]
        
        # Attention fusion
        fused_features = self.attention_fusion(features)
        
        # Temporal alignment
        aligned_features, sync_scores = self.temporal_alignment(
            fused_features.unsqueeze(1), 
            multi_modal_input.timestamps
        )
        
        # Global synchronization score
        global_sync = self.sync_classifier(aligned_features.mean(dim=1))
        
        # Pattern quality
        quality_score = self.pattern_quality(aligned_features.mean(dim=1))
        
        # Cross-modal correlation
        audio_visual_corr = self.correlation_detector(
            torch.cat([multi_modal_input.audio_features, multi_modal_input.visual_features], dim=-1)
        )
        
        return {
            'fused_features': fused_features,
            'aligned_features': aligned_features,
            'sync_scores': sync_scores,
            'global_sync': global_sync,
            'quality_score': quality_score,
            'audio_visual_correlation': audio_visual_corr,
            'security_validated': is_safe
        }
    
    def detect_synchronized_patterns(self, multi_modal_input: MultiModalInput) -> Dict[str, Any]:
        """Detect synchronized patterns across modalities."""
        self.eval()
        with torch.no_grad():
            outputs = self.forward(multi_modal_input)
        
        # Extract synchronization information
        sync_threshold = self.config.get('custom_params', {}).get('sync_threshold', 0.7)
        
        synchronized_moments = []
        sync_scores = outputs['sync_scores'].squeeze()
        
        # Find synchronized moments
        for i, score in enumerate(sync_scores):
            if score > sync_threshold:
                synchronized_moments.append({
                    'timestamp_idx': i,
                    'sync_score': score.item(),
                    'features': outputs['aligned_features'][:, i].cpu().numpy()
                })
        
        return {
            'content_id': multi_modal_input.content_id,
            'global_sync_score': outputs['global_sync'].item(),
            'quality_score': outputs['quality_score'].item(),
            'audio_visual_correlation': outputs['audio_visual_correlation'].item(),
            'synchronized_moments': synchronized_moments,
            'num_sync_moments': len(synchronized_moments),
            'sync_density': len(synchronized_moments) / len(sync_scores) if len(sync_scores) > 0 else 0.0
        }
    
    def calculate_cross_modal_similarity(self, input1: MultiModalInput, 
                                       input2: MultiModalInput) -> float:
        """Calculate similarity between two multi-modal inputs."""
        self.eval()
        with torch.no_grad():
            output1 = self.forward(input1)
            output2 = self.forward(input2)
        
        # Calculate cosine similarity
        features1 = output1['fused_features']
        features2 = output2['fused_features']
        
        similarity = F.cosine_similarity(features1, features2, dim=-1)
        return similarity.mean().item()
    
    def identify_viral_synchronization_patterns(self, 
                                              multi_modal_inputs: List[MultiModalInput],
                                              success_scores: List[float]) -> Dict[str, Any]:
        """Identify patterns that correlate with viral success."""
        if len(multi_modal_inputs) != len(success_scores):
            raise ValueError("Number of inputs must match number of success scores")
        
        # Process all inputs
        all_patterns = []
        for input_data in multi_modal_inputs:
            patterns = self.detect_synchronized_patterns(input_data)
            all_patterns.append(patterns)
        
        # Correlate with success
        high_success_patterns = []
        low_success_patterns = []
        
        success_threshold = np.percentile(success_scores, 75)
        
        for patterns, score in zip(all_patterns, success_scores):
            if score > success_threshold:
                high_success_patterns.append(patterns)
            else:
                low_success_patterns.append(patterns)
        
        # Analyze differences
        if high_success_patterns and low_success_patterns:
            high_avg_sync = np.mean([p['global_sync_score'] for p in high_success_patterns])
            low_avg_sync = np.mean([p['global_sync_score'] for p in low_success_patterns])
            
            high_avg_quality = np.mean([p['quality_score'] for p in high_success_patterns])
            low_avg_quality = np.mean([p['quality_score'] for p in low_success_patterns])
            
            high_avg_correlation = np.mean([p['audio_visual_correlation'] for p in high_success_patterns])
            low_avg_correlation = np.mean([p['audio_visual_correlation'] for p in low_success_patterns])
            
            return {
                'analysis_complete': True,
                'high_success_sync_score': high_avg_sync,
                'low_success_sync_score': low_avg_sync,
                'sync_score_difference': high_avg_sync - low_avg_sync,
                'high_success_quality': high_avg_quality,
                'low_success_quality': low_avg_quality,
                'quality_difference': high_avg_quality - low_avg_quality,
                'high_success_correlation': high_avg_correlation,
                'low_success_correlation': low_avg_correlation,
                'correlation_difference': high_avg_correlation - low_avg_correlation,
                'num_high_success_samples': len(high_success_patterns),
                'num_low_success_samples': len(low_success_patterns)
            }
        
        return {'analysis_complete': False, 'reason': 'insufficient_data'}
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for multi-modal fusion."""
        # Create MultiModalInput from batch
        multi_modal_input = MultiModalInput(
            audio_features=batch['audio_features'],
            visual_features=batch['visual_features'],
            text_features=batch['text_features'],
            temporal_features=batch['temporal_features'],
            timestamps=batch['timestamps'],
            content_id=batch.get('content_id', 'training')
        )
        
        # Forward pass
        outputs = self.forward(multi_modal_input)
        
        losses = {}
        total_loss = 0.0
        
        # Synchronization loss
        if 'sync_labels' in batch:
            sync_loss = F.binary_cross_entropy(
                outputs['global_sync'].squeeze(),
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
        
        # Correlation loss
        if 'correlation_labels' in batch:
            corr_loss = F.binary_cross_entropy(
                outputs['audio_visual_correlation'].squeeze(),
                batch['correlation_labels']
            )
            losses['correlation_loss'] = corr_loss.item()
            total_loss += corr_loss
        
        losses['total_loss'] = total_loss.item()
        
        # Backward pass
        if total_loss > 0:
            total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for multi-modal fusion."""
        return self.train_step(batch)