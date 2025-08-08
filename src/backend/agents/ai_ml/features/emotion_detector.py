"""
Emotion Detection Integration
============================

Integrates face and audio emotion detection for engagement analysis.
"""

from typing import List, Optional, Union, Dict, Any, Tuple
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from pathlib import Path
import cv2

from ..core.base_model import BaseModel
from ..core.interfaces import FeatureExtractorInterface
from ..config.model_config import ModelConfig, ModelType
from .feature_vector import FeatureVector, FeatureMetadata
from .visual_extractor import VisualFeatureExtractor
from .audio_extractor import AudioFeatureExtractor
import logging

logger = logging.getLogger(__name__)


class EmotionDetector(BaseModel, FeatureExtractorInterface):
    """Detects emotions from face and audio for engagement analysis."""
    
    # Emotion categories
    EMOTIONS = ['neutral', 'happy', 'sad', 'angry', 'surprise', 'fear', 'disgust']
    ENGAGEMENT_EMOTIONS = ['happy', 'surprise', 'angry']  # Emotions that typically drive engagement
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        """
        Initialize emotion detector.
        
        Args:
            config: Model configuration
            **kwargs: Additional arguments
        """
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Initialize sub-extractors
        self.visual_extractor = kwargs.get('visual_extractor')
        self.audio_extractor = kwargs.get('audio_extractor')
        
        # Build emotion models
        self._build_models()
        
        # Move to device
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration for emotion detector."""
        return ModelConfig(
            name="EmotionDetector",
            model_type=ModelType.CUSTOM,
            description="Detects emotions from face and audio",
            input_shape=(512,),  # Combined visual+audio features
            output_dim=len(self.EMOTIONS),
            feature_dim=128,
            hidden_dims=[256, 128],
            dropout_rate=0.2,
            custom_params={
                'use_face': True,
                'use_audio': True,
                'fusion_method': 'attention',  # 'concat', 'attention', 'weighted'
                'emotion_threshold': 0.5
            }
        )
    
    def _build_models(self):
        """Build emotion detection models."""
        # Face emotion classifier
        if self.config.get('custom_params', {}).get('use_face', True):
            self.face_emotion_net = nn.Sequential(
                nn.Linear(512, 256),  # Assuming ResNet features
                nn.ReLU(),
                nn.Dropout(self.config.get('dropout_rate', 0.2)),
                nn.Linear(256, 128),
                nn.ReLU(),
                nn.Dropout(self.config.get('dropout_rate', 0.2)),
                nn.Linear(128, len(self.EMOTIONS))
            )
        
        # Audio emotion classifier
        if self.config.get('custom_params', {}).get('use_audio', True):
            self.audio_emotion_net = nn.Sequential(
                nn.Linear(256, 128),  # Audio feature dim
                nn.ReLU(),
                nn.Dropout(self.config.get('dropout_rate', 0.2)),
                nn.Linear(128, 64),
                nn.ReLU(),
                nn.Dropout(self.config.get('dropout_rate', 0.2)),
                nn.Linear(64, len(self.EMOTIONS))
            )
        
        # Fusion network
        fusion_method = self.config.get('custom_params', {}).get('fusion_method', 'attention')
        
        if fusion_method == 'attention':
            self.fusion_attention = MultiModalAttention(
                face_dim=len(self.EMOTIONS),
                audio_dim=len(self.EMOTIONS),
                hidden_dim=64
            )
        elif fusion_method == 'weighted':
            self.fusion_weights = nn.Parameter(torch.ones(2) / 2)
        
        # Engagement predictor
        self.engagement_predictor = nn.Sequential(
            nn.Linear(len(self.EMOTIONS), 64),
            nn.ReLU(),
            nn.Dropout(self.config.get('dropout_rate', 0.2)),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Emotion intensity predictor
        self.intensity_predictor = nn.Sequential(
            nn.Linear(len(self.EMOTIONS), 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def forward(self, inputs: Dict[str, torch.Tensor]) -> Dict[str, torch.Tensor]:
        """
        Forward pass to detect emotions.
        
        Args:
            inputs: Dictionary with 'face_features' and/or 'audio_features'
            
        Returns:
            Dictionary with emotion predictions and engagement scores
        """
        emotion_logits = []
        
        # Face emotion detection
        if self.config.get('custom_params', {}).get('use_face', True) and 'face_features' in inputs:
            face_emotions = self.face_emotion_net(inputs['face_features'])
            emotion_logits.append(face_emotions)
        
        # Audio emotion detection
        if self.config.get('custom_params', {}).get('use_audio', True) and 'audio_features' in inputs:
            audio_emotions = self.audio_emotion_net(inputs['audio_features'])
            emotion_logits.append(audio_emotions)
        
        # Fusion
        if len(emotion_logits) == 0:
            raise ValueError("No input features provided")
        elif len(emotion_logits) == 1:
            fused_emotions = emotion_logits[0]
        else:
            fusion_method = self.config.get('custom_params', {}).get('fusion_method', 'attention')
            
            if fusion_method == 'attention':
                fused_emotions = self.fusion_attention(emotion_logits[0], emotion_logits[1])
            elif fusion_method == 'weighted':
                weights = F.softmax(self.fusion_weights, dim=0)
                fused_emotions = weights[0] * emotion_logits[0] + weights[1] * emotion_logits[1]
            else:  # concat
                fused_emotions = (emotion_logits[0] + emotion_logits[1]) / 2
        
        # Get emotion probabilities
        emotion_probs = F.softmax(fused_emotions, dim=-1)
        
        # Predict engagement
        engagement_score = self.engagement_predictor(emotion_probs)
        
        # Predict emotion intensity
        intensity = self.intensity_predictor(emotion_probs)
        
        return {
            'emotion_logits': fused_emotions,
            'emotion_probs': emotion_probs,
            'engagement_score': engagement_score,
            'emotion_intensity': intensity,
            'dominant_emotion': torch.argmax(emotion_probs, dim=-1)
        }
    
    def extract_features(self, inputs: torch.Tensor) -> torch.Tensor:
        """Extract emotion features."""
        outputs = self.forward({'face_features': inputs})
        
        # Combine emotion probs with engagement score for features
        features = torch.cat([
            outputs['emotion_probs'],
            outputs['engagement_score'],
            outputs['emotion_intensity']
        ], dim=-1)
        
        if self.config.normalize_features:
            features = F.normalize(features, p=2, dim=-1)
        
        return features
    
    def detect_face_emotions(self, face_image: np.ndarray) -> Dict[str, Any]:
        """
        Detect emotions from a face image.
        
        Args:
            face_image: Face image as numpy array
            
        Returns:
            Dictionary with emotion predictions
        """
        if self.visual_extractor is None:
            raise ValueError("Visual extractor not initialized")
        
        # Extract face features
        face_tensor = self.visual_extractor.preprocess(face_image)
        face_tensor = face_tensor.unsqueeze(0).to(self.device)
        face_features = self.visual_extractor.extract_features(face_tensor)
        
        # Detect emotions
        outputs = self.forward({'face_features': face_features})
        
        # Convert to numpy
        emotion_probs = outputs['emotion_probs'].squeeze().cpu().numpy()
        dominant_emotion_idx = outputs['dominant_emotion'].item()
        engagement_score = outputs['engagement_score'].item()
        intensity = outputs['emotion_intensity'].item()
        
        return {
            'emotions': {
                self.EMOTIONS[i]: float(prob) 
                for i, prob in enumerate(emotion_probs)
            },
            'dominant_emotion': self.EMOTIONS[dominant_emotion_idx],
            'engagement_score': engagement_score,
            'intensity': intensity
        }
    
    def detect_audio_emotions(self, audio_features: np.ndarray) -> Dict[str, Any]:
        """
        Detect emotions from audio features.
        
        Args:
            audio_features: Audio feature array
            
        Returns:
            Dictionary with emotion predictions
        """
        # Convert to tensor
        audio_tensor = torch.from_numpy(audio_features).float()
        audio_tensor = audio_tensor.unsqueeze(0).to(self.device)
        
        # Detect emotions
        outputs = self.forward({'audio_features': audio_tensor})
        
        # Convert to numpy
        emotion_probs = outputs['emotion_probs'].squeeze().cpu().numpy()
        dominant_emotion_idx = outputs['dominant_emotion'].item()
        
        return {
            'emotions': {
                self.EMOTIONS[i]: float(prob) 
                for i, prob in enumerate(emotion_probs)
            },
            'dominant_emotion': self.EMOTIONS[dominant_emotion_idx]
        }
    
    def analyze_engagement_potential(self, emotion_sequence: List[Dict[str, Any]]) -> Dict[str, float]:
        """
        Analyze engagement potential from emotion sequence.
        
        Args:
            emotion_sequence: List of emotion detection results
            
        Returns:
            Dictionary with engagement metrics
        """
        if not emotion_sequence:
            return {'engagement_potential': 0.0}
        
        # Extract metrics
        engagement_scores = [e.get('engagement_score', 0.0) for e in emotion_sequence]
        intensities = [e.get('intensity', 0.0) for e in emotion_sequence]
        
        # Count engagement emotions
        engagement_emotion_counts = 0
        for result in emotion_sequence:
            if result.get('dominant_emotion') in self.ENGAGEMENT_EMOTIONS:
                engagement_emotion_counts += 1
        
        # Calculate metrics
        avg_engagement = np.mean(engagement_scores)
        max_engagement = np.max(engagement_scores)
        engagement_variance = np.var(engagement_scores)
        avg_intensity = np.mean(intensities)
        engagement_ratio = engagement_emotion_counts / len(emotion_sequence)
        
        # Identify emotional peaks
        peaks = self._find_emotional_peaks(engagement_scores)
        peak_density = len(peaks) / len(engagement_scores)
        
        return {
            'engagement_potential': float(avg_engagement),
            'max_engagement': float(max_engagement),
            'engagement_variance': float(engagement_variance),
            'emotional_intensity': float(avg_intensity),
            'engagement_emotion_ratio': float(engagement_ratio),
            'emotional_peak_density': float(peak_density),
            'viral_potential_score': float(self._calculate_viral_potential(
                avg_engagement, max_engagement, engagement_variance, peak_density
            ))
        }
    
    def _find_emotional_peaks(self, scores: List[float], threshold: float = 0.7) -> List[int]:
        """Find emotional peaks in engagement scores."""
        peaks = []
        for i in range(1, len(scores) - 1):
            if scores[i] > threshold and scores[i] > scores[i-1] and scores[i] > scores[i+1]:
                peaks.append(i)
        return peaks
    
    def _calculate_viral_potential(self, avg_engagement: float, max_engagement: float,
                                 variance: float, peak_density: float) -> float:
        """Calculate viral potential score from engagement metrics."""
        # Weighted combination of factors
        score = (
            0.3 * avg_engagement +
            0.3 * max_engagement +
            0.2 * (1 - np.exp(-variance)) +  # Reward variance
            0.2 * peak_density
        )
        return min(1.0, score)
    
    def create_emotion_timeline(self, video_emotions: List[Dict[str, Any]], 
                              fps: float = 30.0) -> Dict[str, Any]:
        """
        Create emotion timeline for video.
        
        Args:
            video_emotions: List of emotion results per frame/segment
            fps: Frames per second
            
        Returns:
            Timeline with key emotional moments
        """
        timeline = {
            'duration': len(video_emotions) / fps,
            'key_moments': [],
            'emotion_arcs': {},
            'engagement_curve': []
        }
        
        # Track emotion arcs
        for emotion in self.EMOTIONS:
            timeline['emotion_arcs'][emotion] = []
        
        # Process each frame
        for i, emotions in enumerate(video_emotions):
            timestamp = i / fps
            
            # Add to emotion arcs
            for emotion in self.EMOTIONS:
                timeline['emotion_arcs'][emotion].append(
                    emotions['emotions'].get(emotion, 0.0)
                )
            
            # Add to engagement curve
            timeline['engagement_curve'].append(
                emotions.get('engagement_score', 0.0)
            )
            
            # Identify key moments
            if emotions.get('engagement_score', 0.0) > 0.8:
                timeline['key_moments'].append({
                    'timestamp': timestamp,
                    'type': 'high_engagement',
                    'emotion': emotions['dominant_emotion'],
                    'score': emotions['engagement_score']
                })
        
        return timeline
    
    @property
    def feature_dim(self) -> int:
        """Dimension of extracted features."""
        return len(self.EMOTIONS) + 2  # emotions + engagement + intensity
    
    @property
    def input_shape(self) -> Tuple[int, ...]:
        """Expected input shape."""
        return (512,)  # Face features
    
    def preprocess(self, raw_input: Any) -> torch.Tensor:
        """Preprocess raw input."""
        raise NotImplementedError("Use detect_face_emotions or detect_audio_emotions")
    
    def postprocess(self, output: torch.Tensor) -> Any:
        """Postprocess model output."""
        return output.cpu().numpy()
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step - implement if training is needed."""
        raise NotImplementedError("EmotionDetector training not implemented")
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step - implement if training is needed."""
        raise NotImplementedError("EmotionDetector validation not implemented")


class MultiModalAttention(nn.Module):
    """Attention-based fusion for multi-modal emotion detection."""
    
    def __init__(self, face_dim: int, audio_dim: int, hidden_dim: int = 64):
        """
        Initialize multi-modal attention.
        
        Args:
            face_dim: Dimension of face emotion features
            audio_dim: Dimension of audio emotion features
            hidden_dim: Hidden dimension for attention
        """
        super().__init__()
        
        self.face_projection = nn.Linear(face_dim, hidden_dim)
        self.audio_projection = nn.Linear(audio_dim, hidden_dim)
        
        self.attention = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.Tanh(),
            nn.Linear(hidden_dim, 2)  # Attention weights for face and audio
        )
        
        self.output_projection = nn.Linear(hidden_dim, face_dim)
    
    def forward(self, face_emotions: torch.Tensor, 
                audio_emotions: torch.Tensor) -> torch.Tensor:
        """
        Apply attention-based fusion.
        
        Args:
            face_emotions: Face emotion predictions
            audio_emotions: Audio emotion predictions
            
        Returns:
            Fused emotion predictions
        """
        # Project to common space
        face_hidden = self.face_projection(face_emotions)
        audio_hidden = self.audio_projection(audio_emotions)
        
        # Concatenate for attention
        combined = torch.cat([face_hidden, audio_hidden], dim=-1)
        
        # Calculate attention weights
        attention_logits = self.attention(combined)
        attention_weights = F.softmax(attention_logits, dim=-1)
        
        # Apply attention
        attended = (attention_weights[..., 0:1] * face_hidden + 
                   attention_weights[..., 1:2] * audio_hidden)
        
        # Project back to emotion space
        fused = self.output_projection(attended)
        
        return fused