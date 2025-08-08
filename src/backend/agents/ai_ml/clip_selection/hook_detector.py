"""Deep Learning Hook Detection Module.

This module uses neural networks to identify compelling hooks in video content
that capture viewer attention and drive engagement.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from datetime import datetime

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager
from ..features.temporal_extractor import TemporalFeatureExtractor
from ..features.visual_extractor import VisualFeatureExtractor
from ..features.audio_extractor import AudioFeatureExtractor
from ..patterns.pattern_recognizer import PatternType


@dataclass
class Hook:
    """Represents a detected hook in video content."""
    start_time: float
    end_time: float
    confidence: float
    hook_type: str
    features: Dict[str, Any]
    impact_score: float
    platform_scores: Dict[str, float]


class HookDetectionNetwork(nn.Module):
    """Neural network for hook detection using multi-modal features."""
    
    def __init__(self, input_dim: int = 768, hidden_dim: int = 512, num_heads: int = 8):
        super().__init__()
        
        # Multi-head attention for temporal relationships
        self.attention = nn.MultiheadAttention(input_dim, num_heads, batch_first=True)
        
        # Temporal convolutions for pattern detection
        self.temporal_conv1 = nn.Conv1d(input_dim, hidden_dim, kernel_size=3, padding=1)
        self.temporal_conv2 = nn.Conv1d(hidden_dim, hidden_dim, kernel_size=5, padding=2)
        self.temporal_conv3 = nn.Conv1d(hidden_dim, hidden_dim, kernel_size=7, padding=3)
        
        # Hook type classification
        self.hook_classifier = nn.Sequential(
            nn.Linear(hidden_dim * 3, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 128)
        )
        
        # Hook scoring
        self.hook_scorer = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Platform-specific scoring heads
        self.platform_heads = nn.ModuleDict({
            'tiktok': nn.Linear(128, 1),
            'youtube_shorts': nn.Linear(128, 1),
            'instagram_reels': nn.Linear(128, 1),
            'general': nn.Linear(128, 1)
        })
        
    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> Dict[str, torch.Tensor]:
        """Forward pass for hook detection.
        
        Args:
            x: Input features [batch, seq_len, feature_dim]
            mask: Attention mask [batch, seq_len]
            
        Returns:
            Dictionary containing hook scores and classifications
        """
        # Apply multi-head attention
        attn_out, attn_weights = self.attention(x, x, x, key_padding_mask=mask)
        
        # Apply temporal convolutions with different receptive fields
        x_t = x.transpose(1, 2)  # [batch, feature_dim, seq_len]
        conv1_out = F.relu(self.temporal_conv1(x_t))
        conv2_out = F.relu(self.temporal_conv2(x_t))
        conv3_out = F.relu(self.temporal_conv3(x_t))
        
        # Global max pooling over time
        conv1_pool = F.adaptive_max_pool1d(conv1_out, 1).squeeze(-1)
        conv2_pool = F.adaptive_max_pool1d(conv2_out, 1).squeeze(-1)
        conv3_pool = F.adaptive_max_pool1d(conv3_out, 1).squeeze(-1)
        
        # Concatenate multi-scale features
        multi_scale_features = torch.cat([conv1_pool, conv2_pool, conv3_pool], dim=-1)
        
        # Get hook representations
        hook_features = self.hook_classifier(multi_scale_features)
        
        # Calculate hook score
        hook_score = self.hook_scorer(hook_features)
        
        # Platform-specific scores
        platform_scores = {
            platform: torch.sigmoid(head(hook_features))
            for platform, head in self.platform_heads.items()
        }
        
        return {
            'hook_score': hook_score,
            'hook_features': hook_features,
            'platform_scores': platform_scores,
            'attention_weights': attn_weights
        }


class HookDetector(BaseModel):
    """Detects compelling hooks in video content using deep learning."""
    
    HOOK_TYPES = [
        'visual_surprise',
        'emotional_trigger',
        'question_hook',
        'pattern_interrupt',
        'curiosity_gap',
        'social_proof',
        'transformation_reveal',
        'conflict_tension',
        'humor_surprise',
        'expert_authority'
    ]
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize feature extractors
        self.temporal_extractor = TemporalFeatureExtractor(config)
        self.visual_extractor = VisualFeatureExtractor(config)
        self.audio_extractor = AudioFeatureExtractor(config)
        
        # Initialize hook detection network
        self.model = HookDetectionNetwork(
            input_dim=self.config.get('input_dim', 768),
            hidden_dim=self.config.get('hidden_dim', 512),
            num_heads=self.config.get('num_attention_heads', 8)
        )
        
        # Move to GPU if available
        self.device = self.gpu_manager.get_optimal_device()
        self.model.to(self.device)
        
        # Hook type embeddings
        self.hook_type_embeddings = self._initialize_hook_embeddings()
        
    def _initialize_hook_embeddings(self) -> torch.Tensor:
        """Initialize learnable embeddings for hook types."""
        embeddings = nn.Embedding(len(self.HOOK_TYPES), 128)
        embeddings.to(self.device)
        return embeddings
        
    def detect_hooks(self, video_features: Dict[str, np.ndarray], 
                    timestamps: np.ndarray) -> List[Hook]:
        """Detect hooks in video content.
        
        Args:
            video_features: Dictionary containing visual, audio, and temporal features
            timestamps: Array of timestamps corresponding to features
            
        Returns:
            List of detected hooks with confidence scores
        """
        self.model.eval()
        
        with torch.no_grad():
            # Prepare features
            features = self._prepare_features(video_features)
            features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
            
            # Run hook detection
            outputs = self.model(features_tensor)
            
            # Find hook segments
            hooks = self._extract_hook_segments(
                outputs, 
                timestamps,
                video_features
            )
            
            # Classify hook types
            hooks = self._classify_hook_types(hooks, video_features)
            
            # Calculate impact scores
            hooks = self._calculate_impact_scores(hooks)
            
        return hooks
        
    def _prepare_features(self, video_features: Dict[str, np.ndarray]) -> np.ndarray:
        """Prepare multi-modal features for hook detection."""
        # Concatenate features from different modalities
        visual_features = video_features.get('visual_features', np.array([]))
        audio_features = video_features.get('audio_features', np.array([]))
        temporal_features = video_features.get('temporal_features', np.array([]))
        
        # Ensure consistent dimensions
        max_len = max(len(visual_features), len(audio_features), len(temporal_features))
        
        # Pad if necessary
        if len(visual_features) < max_len:
            visual_features = np.pad(visual_features, ((0, max_len - len(visual_features)), (0, 0)))
        if len(audio_features) < max_len:
            audio_features = np.pad(audio_features, ((0, max_len - len(audio_features)), (0, 0)))
        if len(temporal_features) < max_len:
            temporal_features = np.pad(temporal_features, ((0, max_len - len(temporal_features)), (0, 0)))
            
        # Concatenate along feature dimension
        combined_features = np.concatenate([
            visual_features[:max_len],
            audio_features[:max_len],
            temporal_features[:max_len]
        ], axis=-1)
        
        return combined_features
        
    def _extract_hook_segments(self, outputs: Dict[str, torch.Tensor], 
                              timestamps: np.ndarray,
                              video_features: Dict[str, np.ndarray]) -> List[Hook]:
        """Extract hook segments from model outputs."""
        hooks = []
        
        # Get hook scores and attention weights
        hook_scores = outputs['hook_score'].squeeze().cpu().numpy()
        attention_weights = outputs['attention_weights'].squeeze().cpu().numpy()
        platform_scores = {
            platform: scores.squeeze().cpu().numpy()
            for platform, scores in outputs['platform_scores'].items()
        }
        
        # Find peaks in hook scores
        hook_threshold = self.config.get('hook_threshold', 0.7)
        peak_indices = self._find_peaks(hook_scores, threshold=hook_threshold)
        
        # Create hook segments around peaks
        for idx in peak_indices:
            # Determine hook boundaries using attention weights
            start_idx, end_idx = self._find_hook_boundaries(attention_weights, idx)
            
            # Create hook object
            hook = Hook(
                start_time=timestamps[start_idx],
                end_time=timestamps[end_idx],
                confidence=float(hook_scores),
                hook_type='unknown',  # Will be classified later
                features={
                    'peak_score': float(hook_scores),
                    'attention_pattern': attention_weights[start_idx:end_idx+1].tolist()
                },
                impact_score=0.0,  # Will be calculated later
                platform_scores={
                    platform: float(platform_scores[platform])
                    for platform in platform_scores
                }
            )
            hooks.append(hook)
            
        return hooks
        
    def _find_peaks(self, scores: np.ndarray, threshold: float = 0.7) -> List[int]:
        """Find peaks in hook scores."""
        from scipy.signal import find_peaks
        
        peaks, properties = find_peaks(
            scores, 
            height=threshold,
            distance=self.config.get('min_hook_distance', 30),  # Minimum 1 second between hooks at 30fps
            prominence=0.1
        )
        
        return peaks.tolist()
        
    def _find_hook_boundaries(self, attention_weights: np.ndarray, peak_idx: int) -> Tuple[int, int]:
        """Find hook boundaries based on attention patterns."""
        # Look for attention drop-off before and after peak
        window_size = self.config.get('hook_window_size', 90)  # 3 seconds at 30fps
        
        start_idx = max(0, peak_idx - window_size // 2)
        end_idx = min(len(attention_weights) - 1, peak_idx + window_size // 2)
        
        # Refine boundaries based on attention patterns
        if peak_idx > 0:
            for i in range(peak_idx, max(0, peak_idx - window_size), -1):
                if attention_weights[i] < attention_weights[peak_idx] * 0.5:
                    start_idx = i
                    break
                    
        if peak_idx < len(attention_weights) - 1:
            for i in range(peak_idx, min(len(attention_weights), peak_idx + window_size)):
                if attention_weights[i] < attention_weights[peak_idx] * 0.5:
                    end_idx = i
                    break
                    
        return start_idx, end_idx
        
    def _classify_hook_types(self, hooks: List[Hook], 
                           video_features: Dict[str, np.ndarray]) -> List[Hook]:
        """Classify the type of each detected hook."""
        for hook in hooks:
            # Extract features for hook segment
            start_frame = int(hook.start_time * 30)  # Assuming 30fps
            end_frame = int(hook.end_time * 30)
            
            # Analyze visual patterns
            visual_pattern = self._analyze_visual_hook_pattern(
                video_features.get('visual_features', np.array([]))[start_frame:end_frame]
            )
            
            # Analyze audio patterns
            audio_pattern = self._analyze_audio_hook_pattern(
                video_features.get('audio_features', np.array([]))[start_frame:end_frame]
            )
            
            # Analyze temporal patterns
            temporal_pattern = self._analyze_temporal_hook_pattern(
                video_features.get('temporal_features', np.array([]))[start_frame:end_frame]
            )
            
            # Determine hook type based on patterns
            hook.hook_type = self._determine_hook_type(
                visual_pattern, audio_pattern, temporal_pattern
            )
            
            # Update features
            hook.features.update({
                'visual_pattern': visual_pattern,
                'audio_pattern': audio_pattern,
                'temporal_pattern': temporal_pattern
            })
            
        return hooks
        
    def _analyze_visual_hook_pattern(self, visual_features: np.ndarray) -> Dict[str, float]:
        """Analyze visual patterns in hook segment."""
        if len(visual_features) == 0:
            return {}
            
        return {
            'motion_intensity': float(np.std(visual_features)),
            'color_variance': float(np.var(visual_features)),
            'scene_change_rate': float(np.diff(visual_features).mean())
        }
        
    def _analyze_audio_hook_pattern(self, audio_features: np.ndarray) -> Dict[str, float]:
        """Analyze audio patterns in hook segment."""
        if len(audio_features) == 0:
            return {}
            
        return {
            'volume_peak': float(np.max(audio_features)),
            'tempo_change': float(np.std(audio_features)),
            'silence_ratio': float(np.sum(audio_features < 0.1) / len(audio_features))
        }
        
    def _analyze_temporal_hook_pattern(self, temporal_features: np.ndarray) -> Dict[str, float]:
        """Analyze temporal patterns in hook segment."""
        if len(temporal_features) == 0:
            return {}
            
        return {
            'pacing_score': float(np.mean(temporal_features)),
            'rhythm_consistency': float(1.0 - np.std(temporal_features)),
            'climax_timing': float(np.argmax(temporal_features) / len(temporal_features))
        }
        
    def _determine_hook_type(self, visual_pattern: Dict[str, float],
                           audio_pattern: Dict[str, float],
                           temporal_pattern: Dict[str, float]) -> str:
        """Determine hook type based on multi-modal patterns."""
        # Simple rule-based classification (can be replaced with ML model)
        
        # Visual surprise: high motion and scene changes
        if visual_pattern.get('motion_intensity', 0) > 0.7 and \
           visual_pattern.get('scene_change_rate', 0) > 0.5:
            return 'visual_surprise'
            
        # Question hook: often has silence or pause
        if audio_pattern.get('silence_ratio', 0) > 0.3:
            return 'question_hook'
            
        # Pattern interrupt: sudden changes in pacing
        if temporal_pattern.get('pacing_score', 0) > 0.8:
            return 'pattern_interrupt'
            
        # Humor surprise: combination of audio peaks and visual motion
        if audio_pattern.get('volume_peak', 0) > 0.8 and \
           visual_pattern.get('motion_intensity', 0) > 0.6:
            return 'humor_surprise'
            
        # Default to curiosity gap
        return 'curiosity_gap'
        
    def _calculate_impact_scores(self, hooks: List[Hook]) -> List[Hook]:
        """Calculate impact scores for detected hooks."""
        for hook in hooks:
            # Base score from confidence
            impact_score = hook.confidence
            
            # Boost for certain hook types
            hook_type_weights = {
                'visual_surprise': 1.2,
                'emotional_trigger': 1.3,
                'question_hook': 1.1,
                'pattern_interrupt': 1.15,
                'curiosity_gap': 1.1,
                'transformation_reveal': 1.25,
                'humor_surprise': 1.2
            }
            
            impact_score *= hook_type_weights.get(hook.hook_type, 1.0)
            
            # Platform-specific adjustments
            platform_boost = max(hook.platform_scores.values())
            impact_score *= (0.7 + 0.3 * platform_boost)
            
            # Duration factor (hooks that are too short or too long are less effective)
            duration = hook.end_time - hook.start_time
            optimal_duration = 3.0  # 3 seconds
            duration_factor = 1.0 - abs(duration - optimal_duration) / optimal_duration * 0.3
            impact_score *= max(0.7, duration_factor)
            
            hook.impact_score = min(1.0, impact_score)
            
        return hooks
        
    def train_hook_detector(self, training_data: List[Dict[str, Any]]) -> Dict[str, float]:
        """Train the hook detector on labeled data."""
        self.model.train()
        
        optimizer = torch.optim.Adam(self.model.parameters(), lr=self.config.get('learning_rate', 1e-4))
        criterion = nn.BCELoss()
        
        epoch_losses = []
        
        for epoch in range(self.config.get('num_epochs', 10)):
            batch_losses = []
            
            for batch in training_data:
                # Prepare batch
                features = torch.FloatTensor(batch['features']).to(self.device)
                labels = torch.FloatTensor(batch['labels']).to(self.device)
                
                # Forward pass
                outputs = self.model(features)
                loss = criterion(outputs['hook_score'], labels)
                
                # Add platform-specific losses
                for platform, platform_labels in batch.get('platform_labels', {}).items():
                    if platform in outputs['platform_scores']:
                        platform_loss = criterion(
                            outputs['platform_scores'][platform],
                            torch.FloatTensor(platform_labels).to(self.device)
                        )
                        loss += 0.1 * platform_loss
                
                # Backward pass
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                
                batch_losses.append(loss.item())
                
            epoch_loss = np.mean(batch_losses)
            epoch_losses.append(epoch_loss)
            self.logger.info(f"Epoch {epoch + 1}/{self.config.get('num_epochs', 10)}, Loss: {epoch_loss:.4f}")
            
        return {
            'final_loss': epoch_losses[-1],
            'loss_history': epoch_losses
        }
        
    def save_model(self, path: str):
        """Save the hook detector model."""
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'config': self.config,
            'hook_types': self.HOOK_TYPES
        }, path)
        self.logger.info(f"Hook detector model saved to {path}")
        
    def load_model(self, path: str):
        """Load a trained hook detector model."""
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.config.update(checkpoint.get('config', {}))
        self.logger.info(f"Hook detector model loaded from {path}")