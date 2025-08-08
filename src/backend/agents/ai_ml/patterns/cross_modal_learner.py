"""
Cross-Modal Learning System
===========================

Learns correlations between different modalities for synchronized pattern recognition.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging
from collections import defaultdict

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from ..security.adversarial_detector import AdversarialDetector
from backend.core.security.audit_logger import get_audit_logger

logger = logging.getLogger(__name__)


@dataclass
class CrossModalTrainingPair:
    """Training pair for cross-modal learning."""
    audio_features: torch.Tensor
    visual_features: torch.Tensor
    text_features: torch.Tensor
    correlation_label: float
    timestamp: float
    content_id: str


class AudioVisualCorrelationNetwork(nn.Module):
    """Network for learning audio-visual correlations."""
    
    def __init__(self, audio_dim: int, visual_dim: int, hidden_dim: int = 256):
        super().__init__()
        self.audio_dim = audio_dim
        self.visual_dim = visual_dim
        self.hidden_dim = hidden_dim
        
        # Audio encoder
        self.audio_encoder = nn.Sequential(
            nn.Linear(audio_dim, hidden_dim),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU()
        )
        
        # Visual encoder
        self.visual_encoder = nn.Sequential(
            nn.Linear(visual_dim, hidden_dim),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU()
        )
        
        # Correlation predictor
        self.correlation_predictor = nn.Sequential(
            nn.Linear(hidden_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Contrastive learning head
        self.contrastive_head = nn.Sequential(
            nn.Linear(hidden_dim // 2, 128),
            nn.ReLU(),
            nn.Linear(128, 64)
        )
    
    def forward(self, audio_features: torch.Tensor, 
                visual_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass for audio-visual correlation."""
        # Encode features
        audio_encoded = self.audio_encoder(audio_features)
        visual_encoded = self.visual_encoder(visual_features)
        
        # Combine for correlation
        combined = torch.cat([audio_encoded, visual_encoded], dim=-1)
        correlation = self.correlation_predictor(combined)
        
        # Contrastive representations
        audio_contrast = self.contrastive_head(audio_encoded)
        visual_contrast = self.contrastive_head(visual_encoded)
        
        return {
            'audio_encoded': audio_encoded,
            'visual_encoded': visual_encoded,
            'correlation': correlation,
            'audio_contrast': audio_contrast,
            'visual_contrast': visual_contrast
        }


class TextModalityBridge(nn.Module):
    """Bridge for connecting text with audio/visual modalities."""
    
    def __init__(self, text_dim: int, target_dim: int):
        super().__init__()
        self.text_dim = text_dim
        self.target_dim = target_dim
        
        # Text encoder
        self.text_encoder = nn.Sequential(
            nn.Linear(text_dim, target_dim),
            nn.ReLU(),
            nn.LayerNorm(target_dim),
            nn.Dropout(0.1),
            nn.Linear(target_dim, target_dim)
        )
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(
            embed_dim=target_dim,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
        
        # Semantic similarity predictor
        self.semantic_predictor = nn.Sequential(
            nn.Linear(target_dim * 2, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
    
    def forward(self, text_features: torch.Tensor, 
                target_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass for text-modality bridging."""
        # Encode text
        text_encoded = self.text_encoder(text_features)
        
        # Attention between text and target
        attended_text, attention_weights = self.attention(
            text_encoded.unsqueeze(1),
            target_features.unsqueeze(1),
            target_features.unsqueeze(1)
        )
        
        # Semantic similarity
        combined = torch.cat([text_encoded, target_features], dim=-1)
        semantic_sim = self.semantic_predictor(combined)
        
        return {
            'text_encoded': text_encoded,
            'attended_text': attended_text.squeeze(1),
            'attention_weights': attention_weights,
            'semantic_similarity': semantic_sim
        }


class CrossModalLearner(BaseModel):
    """Cross-modal learning system for synchronized pattern recognition."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Modality dimensions
        custom_params = self.config.get('custom_params', {})
        self.audio_dim = custom_params.get('audio_dim', 128)
        self.visual_dim = custom_params.get('visual_dim', 512)
        self.text_dim = custom_params.get('text_dim', 256)
        self.hidden_dim = custom_params.get('hidden_dim', 256)
        
        # Build cross-modal models
        self._build_cross_modal_models()
        
        # Learned correlations storage
        self.correlation_patterns = defaultdict(list)
        self.correlation_strengths = {}
        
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
            name="CrossModalLearner",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Cross-modal learning for synchronized patterns",
            input_shape=(896,),  # Combined audio+visual+text
            output_dim=256,
            feature_dim=256,
            hidden_dims=[256, 128],
            dropout_rate=0.1,
            custom_params={
                'audio_dim': 128,
                'visual_dim': 512,
                'text_dim': 256,
                'hidden_dim': 256,
                'correlation_threshold': 0.7,
                'contrastive_margin': 0.5,
                'temperature': 0.1
            }
        )
    
    def _build_cross_modal_models(self):
        """Build cross-modal learning models."""
        # Audio-visual correlation network
        self.audio_visual_net = AudioVisualCorrelationNetwork(
            self.audio_dim, self.visual_dim, self.hidden_dim
        )
        
        # Text-audio bridge
        self.text_audio_bridge = TextModalityBridge(
            self.text_dim, self.hidden_dim // 2
        )
        
        # Text-visual bridge
        self.text_visual_bridge = TextModalityBridge(
            self.text_dim, self.hidden_dim // 2
        )
        
        # Temporal correlation detector
        self.temporal_correlator = nn.Sequential(
            nn.Linear(self.hidden_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Pattern strength predictor
        self.pattern_strength = nn.Sequential(
            nn.Linear(self.hidden_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
    
    def forward(self, audio_features: torch.Tensor,
                visual_features: torch.Tensor,
                text_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass for cross-modal learning."""
        # Security validation
        all_features = torch.cat([
            audio_features.flatten(),
            visual_features.flatten(),
            text_features.flatten()
        ])
        
        is_safe, security_report = self.adversarial_detector.validate_input(all_features)
        
        if not is_safe:
            logger.warning(f"Adversarial input detected: {security_report['detected_attacks']}")
            self.audit_logger.log_adversarial_detection(
                security_report['detected_attacks'],
                'cross_modal_learning',
                True
            )
        
        # Audio-visual correlation
        av_outputs = self.audio_visual_net(audio_features, visual_features)
        
        # Text bridges
        ta_outputs = self.text_audio_bridge(text_features, av_outputs['audio_encoded'])
        tv_outputs = self.text_visual_bridge(text_features, av_outputs['visual_encoded'])
        
        # Temporal correlation
        temporal_input = torch.cat([
            av_outputs['audio_encoded'],
            av_outputs['visual_encoded']
        ], dim=-1)
        temporal_corr = self.temporal_correlator(temporal_input)
        
        # Pattern strength
        combined_features = (av_outputs['audio_encoded'] + av_outputs['visual_encoded']) / 2
        pattern_strength = self.pattern_strength(combined_features)
        
        return {
            'audio_visual_correlation': av_outputs['correlation'],
            'text_audio_similarity': ta_outputs['semantic_similarity'],
            'text_visual_similarity': tv_outputs['semantic_similarity'],
            'temporal_correlation': temporal_corr,
            'pattern_strength': pattern_strength,
            'audio_encoded': av_outputs['audio_encoded'],
            'visual_encoded': av_outputs['visual_encoded'],
            'text_encoded': ta_outputs['text_encoded'],
            'audio_contrast': av_outputs['audio_contrast'],
            'visual_contrast': av_outputs['visual_contrast'],
            'security_validated': is_safe
        }
    
    def learn_cross_modal_patterns(self, training_pairs: List[CrossModalTrainingPair]) -> Dict[str, Any]:
        """Learn cross-modal patterns from training data."""
        if not training_pairs:
            return {'status': 'no_data'}
        
        # Process training pairs
        correlations = {
            'audio_visual': [],
            'text_audio': [],
            'text_visual': [],
            'temporal': []
        }
        
        self.eval()
        with torch.no_grad():
            for pair in training_pairs:
                outputs = self.forward(
                    pair.audio_features,
                    pair.visual_features,
                    pair.text_features
                )
                
                correlations['audio_visual'].append(outputs['audio_visual_correlation'].item())
                correlations['text_audio'].append(outputs['text_audio_similarity'].item())
                correlations['text_visual'].append(outputs['text_visual_similarity'].item())
                correlations['temporal'].append(outputs['temporal_correlation'].item())
        
        # Analyze correlations
        analysis = {}
        for modality, values in correlations.items():
            analysis[modality] = {
                'mean': float(np.mean(values)),
                'std': float(np.std(values)),
                'max': float(np.max(values)),
                'min': float(np.min(values))
            }
        
        # Store learned patterns
        self.correlation_patterns['patterns'].extend(training_pairs)
        self.correlation_strengths.update(analysis)
        
        return {
            'status': 'learned',
            'num_patterns': len(training_pairs),
            'correlations': analysis,
            'strong_correlations': {
                modality: stats for modality, stats in analysis.items()
                if stats['mean'] > self.config.get('custom_params', {}).get('correlation_threshold', 0.7)
            }
        }
    
    def detect_cross_modal_synchronization(self, audio_features: torch.Tensor,
                                         visual_features: torch.Tensor,
                                         text_features: torch.Tensor) -> Dict[str, Any]:
        """Detect cross-modal synchronization patterns."""
        self.eval()
        with torch.no_grad():
            outputs = self.forward(audio_features, visual_features, text_features)
        
        # Analyze synchronization
        sync_threshold = self.config.get('custom_params', {}).get('correlation_threshold', 0.7)
        
        synchronization = {
            'audio_visual_sync': outputs['audio_visual_correlation'].item() > sync_threshold,
            'text_audio_sync': outputs['text_audio_similarity'].item() > sync_threshold,
            'text_visual_sync': outputs['text_visual_similarity'].item() > sync_threshold,
            'temporal_sync': outputs['temporal_correlation'].item() > sync_threshold,
            'pattern_strength': outputs['pattern_strength'].item(),
            'scores': {
                'audio_visual': outputs['audio_visual_correlation'].item(),
                'text_audio': outputs['text_audio_similarity'].item(),
                'text_visual': outputs['text_visual_similarity'].item(),
                'temporal': outputs['temporal_correlation'].item()
            }
        }
        
        # Overall synchronization score
        sync_scores = [
            synchronization['scores']['audio_visual'],
            synchronization['scores']['text_audio'],
            synchronization['scores']['text_visual'],
            synchronization['scores']['temporal']
        ]
        
        synchronization['overall_sync_score'] = np.mean(sync_scores)
        synchronization['num_synchronized_modalities'] = sum([
            synchronization['audio_visual_sync'],
            synchronization['text_audio_sync'],
            synchronization['text_visual_sync'],
            synchronization['temporal_sync']
        ])
        
        return synchronization
    
    def find_similar_cross_modal_patterns(self, query_audio: torch.Tensor,
                                        query_visual: torch.Tensor,
                                        query_text: torch.Tensor,
                                        top_k: int = 5) -> List[Dict[str, Any]]:
        """Find similar cross-modal patterns."""
        if not self.correlation_patterns['patterns']:
            return []
        
        # Get query representation
        self.eval()
        with torch.no_grad():
            query_outputs = self.forward(query_audio, query_visual, query_text)
        
        similarities = []
        
        # Compare with stored patterns
        for pattern in self.correlation_patterns['patterns']:
            with torch.no_grad():
                pattern_outputs = self.forward(
                    pattern.audio_features,
                    pattern.visual_features,
                    pattern.text_features
                )
            
            # Calculate similarity across modalities
            audio_sim = F.cosine_similarity(
                query_outputs['audio_encoded'],
                pattern_outputs['audio_encoded'],
                dim=-1
            ).item()
            
            visual_sim = F.cosine_similarity(
                query_outputs['visual_encoded'],
                pattern_outputs['visual_encoded'],
                dim=-1
            ).item()
            
            text_sim = F.cosine_similarity(
                query_outputs['text_encoded'],
                pattern_outputs['text_encoded'],
                dim=-1
            ).item()
            
            # Combined similarity
            combined_sim = (audio_sim + visual_sim + text_sim) / 3
            
            similarities.append({
                'pattern': pattern,
                'similarity': combined_sim,
                'audio_similarity': audio_sim,
                'visual_similarity': visual_sim,
                'text_similarity': text_sim
            })
        
        # Sort by similarity
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        
        return similarities[:top_k]
    
    def analyze_cross_modal_evolution(self, time_window_days: int = 30) -> Dict[str, Any]:
        """Analyze how cross-modal patterns evolve over time."""
        if not self.correlation_patterns['patterns']:
            return {'status': 'no_data'}
        
        # Group patterns by time
        current_time = np.datetime64('now')
        window_start = current_time - np.timedelta64(time_window_days, 'D')
        
        recent_patterns = [
            p for p in self.correlation_patterns['patterns']
            if np.datetime64(p.timestamp, 'D') >= window_start
        ]
        
        if len(recent_patterns) < 10:
            return {'status': 'insufficient_recent_data'}
        
        # Analyze evolution
        evolution = {
            'time_window_days': time_window_days,
            'num_recent_patterns': len(recent_patterns),
            'correlation_trends': {},
            'emerging_patterns': []
        }
        
        # Track correlation trends
        for modality in ['audio_visual', 'text_audio', 'text_visual', 'temporal']:
            if modality in self.correlation_strengths:
                evolution['correlation_trends'][modality] = {
                    'current_strength': self.correlation_strengths[modality]['mean'],
                    'variance': self.correlation_strengths[modality]['std'],
                    'trend': 'stable'  # Could be enhanced with actual trend analysis
                }
        
        return evolution
    
    def contrastive_loss(self, anchor: torch.Tensor, positive: torch.Tensor, 
                        negative: torch.Tensor, margin: float = 0.5) -> torch.Tensor:
        """Contrastive loss for cross-modal learning."""
        pos_dist = F.pairwise_distance(anchor, positive)
        neg_dist = F.pairwise_distance(anchor, negative)
        
        loss = torch.clamp(pos_dist - neg_dist + margin, min=0.0)
        return loss.mean()
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for cross-modal learning."""
        # Forward pass
        outputs = self.forward(
            batch['audio_features'],
            batch['visual_features'],
            batch['text_features']
        )
        
        losses = {}
        total_loss = 0.0
        
        # Correlation losses
        if 'audio_visual_labels' in batch:
            av_loss = F.binary_cross_entropy(
                outputs['audio_visual_correlation'].squeeze(),
                batch['audio_visual_labels']
            )
            losses['audio_visual_loss'] = av_loss.item()
            total_loss += av_loss
        
        if 'text_audio_labels' in batch:
            ta_loss = F.binary_cross_entropy(
                outputs['text_audio_similarity'].squeeze(),
                batch['text_audio_labels']
            )
            losses['text_audio_loss'] = ta_loss.item()
            total_loss += ta_loss
        
        # Contrastive loss
        if 'positive_audio' in batch and 'negative_audio' in batch:
            contrastive_loss = self.contrastive_loss(
                outputs['audio_contrast'],
                batch['positive_audio'],
                batch['negative_audio']
            )
            losses['contrastive_loss'] = contrastive_loss.item()
            total_loss += contrastive_loss
        
        losses['total_loss'] = total_loss.item()
        
        # Backward pass
        if total_loss > 0:
            total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for cross-modal learning."""
        return self.train_step(batch)