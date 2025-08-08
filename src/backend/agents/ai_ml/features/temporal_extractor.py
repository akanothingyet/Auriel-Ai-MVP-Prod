"""
Temporal Feature Extractor
=========================

Extracts temporal patterns from video sequences for viral moment detection.
"""

from typing import List, Optional, Union, Dict, Any, Tuple
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from pathlib import Path

from ..core.base_model import BaseModel
from ..core.interfaces import FeatureExtractorInterface
from ..config.model_config import ModelConfig, ModelType
from .feature_vector import FeatureVector, FeatureMetadata
import logging

logger = logging.getLogger(__name__)


class TemporalFeatureExtractor(BaseModel, FeatureExtractorInterface):
    """Extracts temporal patterns from video sequences."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        """
        Initialize temporal feature extractor.
        
        Args:
            config: Model configuration
            **kwargs: Additional arguments
        """
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Extract parameters
        self.sequence_length = self.config.get('custom_params', {}).get('sequence_length', 16)
        self.hidden_size = self.config.get('custom_params', {}).get('hidden_size', 512)
        self.num_layers = self.config.get('custom_params', {}).get('num_layers', 2)
        self.use_attention = self.config.get('custom_params', {}).get('use_attention', True)
        
        # Input dimension (from visual/audio features)
        self.input_dim = self.config.get('custom_params', {}).get('input_dim', 512)
        
        # Build temporal model
        self._build_model()
        
        # Move to device
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration for temporal extractor."""
        return ModelConfig(
            name="TemporalFeatureExtractor",
            model_type=ModelType.CUSTOM,
            description="Extracts temporal patterns from video sequences",
            input_shape=(16, 512),  # (sequence_length, feature_dim)
            output_dim=256,
            feature_dim=256,
            hidden_dims=[512, 256],
            dropout_rate=0.1,
            custom_params={
                'sequence_length': 16,
                'hidden_size': 512,
                'num_layers': 2,
                'use_attention': True,
                'input_dim': 512,
                'bidirectional': True
            }
        )
    
    def _build_model(self):
        """Build the temporal feature extraction model."""
        # LSTM for temporal modeling
        self.lstm = nn.LSTM(
            input_size=self.input_dim,
            hidden_size=self.hidden_size,
            num_layers=self.num_layers,
            batch_first=True,
            dropout=self.config.get('dropout_rate', 0.1) if self.num_layers > 1 else 0,
            bidirectional=self.config.get('custom_params', {}).get('bidirectional', True)
        )
        
        # Attention mechanism
        if self.use_attention:
            self.attention = TemporalAttention(
                hidden_size=self.hidden_size * (2 if self.config.get('custom_params', {}).get('bidirectional', True) else 1)
            )
        
        # Output projection
        lstm_output_size = self.hidden_size * (2 if self.config.get('custom_params', {}).get('bidirectional', True) else 1)
        
        self.output_projection = nn.Sequential(
            nn.Linear(lstm_output_size, self.config.hidden_dims[0]),
            nn.ReLU(),
            nn.Dropout(self.config.dropout_rate),
            nn.Linear(self.config.hidden_dims[0], self.config.feature_dim),
            nn.ReLU()
        )
        
        # Additional heads for specific temporal patterns
        self.pattern_heads = nn.ModuleDict({
            'rhythm': nn.Linear(self.config.feature_dim, 64),
            'pace': nn.Linear(self.config.feature_dim, 64),
            'transitions': nn.Linear(self.config.feature_dim, 64),
            'peaks': nn.Linear(self.config.feature_dim, 32)
        })
    
    def forward(self, inputs: torch.Tensor) -> Dict[str, torch.Tensor]:
        """
        Forward pass to extract temporal features.
        
        Args:
            inputs: Input tensor of shape (B, T, D) where T is sequence length
            
        Returns:
            Dictionary containing features and pattern scores
        """
        batch_size = inputs.shape[0]
        
        # LSTM encoding
        lstm_out, (hidden, cell) = self.lstm(inputs)
        
        # Apply attention if enabled
        if self.use_attention:
            attended_features, attention_weights = self.attention(lstm_out)
            temporal_features = attended_features
        else:
            # Use last hidden state
            if self.config.get('custom_params', {}).get('bidirectional', True):
                hidden = torch.cat([hidden[-2], hidden[-1]], dim=1)
            else:
                hidden = hidden[-1]
            temporal_features = hidden
        
        # Project to feature space
        features = self.output_projection(temporal_features)
        
        # Extract specific temporal patterns
        pattern_outputs = {
            name: head(features) for name, head in self.pattern_heads.items()
        }
        
        # Normalize features if specified
        if self.config.normalize_features:
            features = F.normalize(features, p=2, dim=1)
        
        return {
            'features': features,
            'patterns': pattern_outputs,
            'attention_weights': attention_weights if self.use_attention else None
        }
    
    def extract_features(self, inputs: torch.Tensor) -> torch.Tensor:
        """
        Extract features from inputs.
        
        Args:
            inputs: Input tensor
            
        Returns:
            Feature tensor
        """
        self.eval()
        with torch.no_grad():
            outputs = self.forward(inputs)
            return outputs['features']
    
    def extract_from_sequence(self, feature_sequence: List[FeatureVector]) -> FeatureVector:
        """
        Extract temporal features from a sequence of feature vectors.
        
        Args:
            feature_sequence: List of feature vectors in temporal order
            
        Returns:
            FeatureVector with temporal features
        """
        # Stack features into sequence
        features = np.stack([fv.features for fv in feature_sequence])
        
        # Convert to tensor and add batch dimension
        feature_tensor = torch.from_numpy(features).float().unsqueeze(0).to(self.device)
        
        # Extract temporal features
        outputs = self.forward(feature_tensor)
        temporal_features = outputs['features'].squeeze(0).cpu().numpy()
        
        # Create metadata
        metadata = FeatureMetadata(
            extractor_name=self.name,
            extractor_version=self.version,
            feature_type='temporal',
            extraction_params={
                'sequence_length': len(feature_sequence),
                'hidden_size': self.hidden_size,
                'use_attention': self.use_attention,
                'normalized': self.config.normalize_features
            }
        )
        
        return FeatureVector(temporal_features, metadata)
    
    def detect_temporal_patterns(self, feature_sequence: torch.Tensor) -> Dict[str, np.ndarray]:
        """
        Detect specific temporal patterns in the sequence.
        
        Args:
            feature_sequence: Tensor of shape (B, T, D)
            
        Returns:
            Dictionary of detected patterns
        """
        self.eval()
        with torch.no_grad():
            outputs = self.forward(feature_sequence)
            
            patterns = {}
            for name, values in outputs['patterns'].items():
                patterns[name] = torch.sigmoid(values).cpu().numpy()
            
            return patterns
    
    def analyze_video_rhythm(self, feature_sequence: np.ndarray) -> Dict[str, float]:
        """
        Analyze rhythm and pacing of video sequence.
        
        Args:
            feature_sequence: Feature sequence array
            
        Returns:
            Dictionary of rhythm metrics
        """
        # Compute frame-to-frame differences
        if len(feature_sequence) < 2:
            return {'rhythm_score': 0.0, 'pace_variance': 0.0}
        
        diffs = np.diff(feature_sequence, axis=0)
        diff_norms = np.linalg.norm(diffs, axis=1)
        
        # Rhythm metrics
        rhythm_score = np.mean(diff_norms)
        pace_variance = np.var(diff_norms)
        
        # Detect peaks (high change moments)
        peaks = self._find_peaks(diff_norms)
        peak_density = len(peaks) / len(diff_norms)
        
        # Analyze transitions
        smooth_transitions = np.sum(diff_norms < np.percentile(diff_norms, 25))
        sharp_transitions = np.sum(diff_norms > np.percentile(diff_norms, 75))
        
        return {
            'rhythm_score': float(rhythm_score),
            'pace_variance': float(pace_variance),
            'peak_density': float(peak_density),
            'smooth_transitions': int(smooth_transitions),
            'sharp_transitions': int(sharp_transitions),
            'average_transition': float(np.mean(diff_norms))
        }
    
    def _find_peaks(self, signal: np.ndarray, prominence: float = 0.5) -> List[int]:
        """Find peaks in a 1D signal."""
        from scipy.signal import find_peaks as scipy_find_peaks
        
        # Normalize signal
        signal_norm = (signal - signal.min()) / (signal.max() - signal.min() + 1e-8)
        
        # Find peaks
        peaks, _ = scipy_find_peaks(signal_norm, prominence=prominence)
        
        return peaks.tolist()
    
    def identify_key_moments(self, feature_sequence: torch.Tensor, 
                           top_k: int = 5) -> List[Tuple[int, float]]:
        """
        Identify key moments in the video sequence.
        
        Args:
            feature_sequence: Feature sequence tensor
            top_k: Number of key moments to return
            
        Returns:
            List of (frame_index, importance_score) tuples
        """
        outputs = self.forward(feature_sequence)
        
        if self.use_attention and outputs['attention_weights'] is not None:
            # Use attention weights to identify important frames
            attention_scores = outputs['attention_weights'].squeeze().cpu().numpy()
            
            # Get top-k frames
            top_indices = np.argsort(attention_scores)[-top_k:][::-1]
            
            key_moments = [
                (int(idx), float(attention_scores[idx])) 
                for idx in top_indices
            ]
        else:
            # Fallback: use pattern detection scores
            pattern_scores = outputs['patterns']['peaks'].squeeze().cpu().numpy()
            top_indices = np.argsort(pattern_scores)[-top_k:][::-1]
            
            key_moments = [
                (int(idx), float(pattern_scores[idx])) 
                for idx in top_indices
            ]
        
        return key_moments
    
    @property
    def feature_dim(self) -> int:
        """Dimension of extracted features."""
        return self.config.feature_dim
    
    @property
    def input_shape(self) -> Tuple[int, ...]:
        """Expected input shape."""
        return (self.sequence_length, self.input_dim)
    
    def preprocess(self, raw_input: Any) -> torch.Tensor:
        """Preprocess raw input for the model."""
        raise NotImplementedError("Use extract_from_sequence instead")
    
    def postprocess(self, output: torch.Tensor) -> Any:
        """Postprocess model output."""
        return output.cpu().numpy()
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step - implement if training is needed."""
        raise NotImplementedError("TemporalFeatureExtractor training not implemented")
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step - implement if training is needed."""
        raise NotImplementedError("TemporalFeatureExtractor validation not implemented")


class TemporalAttention(nn.Module):
    """Attention mechanism for temporal sequences."""
    
    def __init__(self, hidden_size: int):
        """
        Initialize temporal attention.
        
        Args:
            hidden_size: Size of hidden representations
        """
        super().__init__()
        
        self.attention = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.Tanh(),
            nn.Linear(hidden_size // 2, 1)
        )
    
    def forward(self, lstm_output: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Apply attention to LSTM outputs.
        
        Args:
            lstm_output: LSTM output of shape (B, T, H)
            
        Returns:
            Tuple of (attended_features, attention_weights)
        """
        # Calculate attention scores
        attention_scores = self.attention(lstm_output).squeeze(-1)
        attention_weights = F.softmax(attention_scores, dim=1)
        
        # Apply attention
        attended_features = torch.bmm(
            attention_weights.unsqueeze(1), 
            lstm_output
        ).squeeze(1)
        
        return attended_features, attention_weights