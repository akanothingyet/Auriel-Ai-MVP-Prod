"""
Highlight Detection Intelligence Engine
======================================

Identifies and extracts key viral moments from video content using advanced computer vision
and machine learning techniques. Focuses on detecting peak engagement moments, emotional
highlights, and viral potential segments.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import cv2
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict
import json
from pathlib import Path
import asyncio
from datetime import datetime, timedelta

try:
    import librosa
    import librosa.display
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    logging.warning("Librosa not available. Audio analysis features will be limited.")

try:
    from ..core.gpu_manager import GPUManager
    from ..core.base_model import BaseModel
except ImportError:
    # Fallback implementations
    class GPUManager:
        def get_device(self):
            return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    class BaseModel:
        def __init__(self, config=None, **kwargs):
            self.config = config or {}

logger = logging.getLogger(__name__)


class HighlightType(Enum):
    """Types of highlights that can be detected."""
    PEAK_ENGAGEMENT = "peak_engagement"
    EMOTIONAL_PEAK = "emotional_peak"
    ACTION_SEQUENCE = "action_sequence"
    DIALOGUE_HIGHLIGHT = "dialogue_highlight"
    VISUAL_TRANSITION = "visual_transition"
    AUDIO_PEAK = "audio_peak"
    VIRAL_MOMENT = "viral_moment"


@dataclass
class HighlightDetection:
    """Represents a detected highlight in video content."""
    start_time: float
    end_time: float
    highlight_type: HighlightType
    confidence_score: float
    viral_potential: float
    engagement_metrics: Dict[str, float]
    visual_features: Optional[np.ndarray] = None
    audio_features: Optional[np.ndarray] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class VisualHighlightDetector(nn.Module):
    """Neural network for detecting visual highlights using CNN features."""
    
    def __init__(self, input_channels: int = 512, hidden_dim: int = 256):
        super().__init__()
        
        # Feature extraction layers
        self.feature_extractor = nn.Sequential(
            nn.Conv1d(input_channels, hidden_dim, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.2),
            
            nn.Conv1d(hidden_dim, hidden_dim, kernel_size=5, padding=2),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.2),
            
            nn.Conv1d(hidden_dim, hidden_dim // 2, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 2)
        )
        
        # Attention mechanism for temporal importance
        self.attention = nn.MultiheadAttention(
            embed_dim=hidden_dim // 2,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
        
        # Classification layers
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim // 2, 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, len(HighlightType))
        )
        
        # Viral potential predictor
        self.viral_predictor = nn.Sequential(
            nn.Linear(hidden_dim // 2, 64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass for highlight detection.
        
        Args:
            x: Input features (batch_size, seq_len, features)
            
        Returns:
            highlight_scores: Classification scores for each highlight type
            viral_potential: Viral potential scores
            attention_weights: Attention weights for interpretability
        """
        # Transpose for Conv1d: (batch, features, seq_len)
        x = x.transpose(1, 2)
        
        # Extract features
        features = self.feature_extractor(x)  # (batch, hidden_dim//2, seq_len)
        
        # Transpose back for attention: (batch, seq_len, hidden_dim//2)
        features = features.transpose(1, 2)
        
        # Apply attention
        attended_features, attention_weights = self.attention(features, features, features)
        
        # Global average pooling for classification
        pooled_features = torch.mean(attended_features, dim=1)
        
        # Get predictions
        highlight_scores = self.classifier(pooled_features)
        viral_potential = self.viral_predictor(pooled_features)
        
        return highlight_scores, viral_potential, attention_weights


class AudioHighlightDetector:
    """Detects audio-based highlights using librosa and signal processing."""
    
    def __init__(self, sample_rate: int = 22050):
        self.sample_rate = sample_rate
        self.window_size = 2048
        self.hop_length = 512
    
    def extract_audio_features(self, audio_path: str) -> Dict[str, np.ndarray]:
        """Extract comprehensive audio features for highlight detection."""
        if not LIBROSA_AVAILABLE:
            logger.warning("Librosa not available. Returning empty audio features.")
            return {}
        
        try:
            # Load audio
            y, sr = librosa.load(audio_path, sr=self.sample_rate)
            
            # Extract various features
            features = {}
            
            # Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr)[0]
            
            # MFCCs
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            
            # Chroma features
            chroma = librosa.feature.chroma_stft(y=y, sr=sr)
            
            # Zero crossing rate
            zcr = librosa.feature.zero_crossing_rate(y)[0]
            
            # RMS energy
            rms = librosa.feature.rms(y=y)[0]
            
            # Tempo and beat tracking
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
            
            # Onset detection
            onset_frames = librosa.onset.onset_detect(y=y, sr=sr)
            onset_times = librosa.frames_to_time(onset_frames, sr=sr)
            
            features.update({
                'spectral_centroids': spectral_centroids,
                'spectral_rolloff': spectral_rolloff,
                'spectral_bandwidth': spectral_bandwidth,
                'mfccs': mfccs,
                'chroma': chroma,
                'zcr': zcr,
                'rms': rms,
                'tempo': tempo,
                'beats': beats,
                'onset_times': onset_times
            })
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting audio features: {e}")
            return {}
    
    def detect_audio_highlights(self, features: Dict[str, np.ndarray]) -> List[Tuple[float, float, float]]:
        """
        Detect audio-based highlights from extracted features.
        
        Returns:
            List of (start_time, end_time, confidence) tuples
        """
        if not features:
            return []
        
        highlights = []
        
        try:
            # Detect RMS energy peaks (loud moments)
            if 'rms' in features:
                rms = features['rms']
                rms_threshold = np.percentile(rms, 85)  # Top 15% energy moments
                peak_indices = np.where(rms > rms_threshold)[0]
                
                # Convert indices to time
                hop_length = self.hop_length
                sr = self.sample_rate
                
                for idx in peak_indices:
                    start_time = idx * hop_length / sr
                    end_time = (idx + 1) * hop_length / sr
                    confidence = float(rms[idx] / np.max(rms))
                    highlights.append((start_time, end_time, confidence))
            
            # Detect onset-based highlights (musical/rhythmic events)
            if 'onset_times' in features:
                onset_times = features['onset_times']
                
                # Group nearby onsets into highlight segments
                if len(onset_times) > 0:
                    onset_density = self._calculate_onset_density(onset_times)
                    density_threshold = np.percentile(onset_density, 80)
                    
                    for i, density in enumerate(onset_density):
                        if density > density_threshold:
                            start_time = max(0, onset_times[i] - 1.0)  # 1 second before
                            end_time = min(onset_times[i] + 2.0, onset_times[-1])  # 2 seconds after
                            confidence = density / np.max(onset_density)
                            highlights.append((start_time, end_time, confidence))
            
        except Exception as e:
            logger.error(f"Error detecting audio highlights: {e}")
        
        return highlights
    
    def _calculate_onset_density(self, onset_times: np.ndarray, window_size: float = 5.0) -> np.ndarray:
        """Calculate onset density over time windows."""
        if len(onset_times) == 0:
            return np.array([])
        
        density = []
        for onset_time in onset_times:
            # Count onsets within window
            window_start = onset_time - window_size / 2
            window_end = onset_time + window_size / 2
            onsets_in_window = np.sum((onset_times >= window_start) & (onset_times <= window_end))
            density.append(onsets_in_window / window_size)  # Onsets per second
        
        return np.array(density)


class HighlightDetectionEngine(BaseModel):
    """Main engine for detecting highlights in video content."""
    
    def __init__(self, config: Optional[Dict] = None, gpu_manager: Optional[GPUManager] = None):
        super().__init__(config)
        
        self.gpu_manager = gpu_manager or GPUManager()
        self.device = self.gpu_manager.get_device()
        
        # Initialize models
        self.visual_detector = VisualHighlightDetector().to(self.device)
        self.audio_detector = AudioHighlightDetector()
        
        # Configuration
        self.config = config or {}
        self.min_highlight_duration = self.config.get('min_highlight_duration', 2.0)
        self.max_highlight_duration = self.config.get('max_highlight_duration', 30.0)
        self.confidence_threshold = self.config.get('confidence_threshold', 0.7)
        
        logger.info(f"HighlightDetectionEngine initialized on device: {self.device}")
    
    async def detect_highlights(self, video_path: str, audio_path: Optional[str] = None) -> List[HighlightDetection]:
        """
        Main method to detect highlights in video content.
        
        Args:
            video_path: Path to video file
            audio_path: Optional separate audio file path
            
        Returns:
            List of detected highlights
        """
        try:
            logger.info(f"Starting highlight detection for: {video_path}")
            
            # Extract visual features
            visual_features = await self._extract_visual_features(video_path)
            
            # Extract audio features
            audio_path = audio_path or video_path
            audio_features = self.audio_detector.extract_audio_features(audio_path)
            
            # Detect visual highlights
            visual_highlights = await self._detect_visual_highlights(visual_features)
            
            # Detect audio highlights
            audio_highlights = self.audio_detector.detect_audio_highlights(audio_features)
            
            # Combine and optimize highlights
            combined_highlights = self._combine_highlights(visual_highlights, audio_highlights)
            
            # Filter and rank highlights
            final_highlights = self._filter_and_rank_highlights(combined_highlights)
            
            logger.info(f"Detected {len(final_highlights)} highlights")
            return final_highlights
            
        except Exception as e:
            logger.error(f"Error detecting highlights: {e}")
            return []
    
    async def _extract_visual_features(self, video_path: str) -> np.ndarray:
        """Extract visual features from video using OpenCV and deep learning."""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {video_path}")
            
            features = []
            frame_count = 0
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Sample every second to reduce computation
                if frame_count % int(fps) == 0:
                    # Extract frame features
                    frame_features = self._extract_frame_features(frame)
                    features.append(frame_features)
                
                frame_count += 1
            
            cap.release()
            
            if not features:
                return np.array([])
            
            return np.array(features)
            
        except Exception as e:
            logger.error(f"Error extracting visual features: {e}")
            return np.array([])
    
    def _extract_frame_features(self, frame: np.ndarray) -> np.ndarray:
        """Extract features from a single frame."""
        try:
            # Resize frame for processing
            frame_resized = cv2.resize(frame, (224, 224))
            
            # Convert to HSV for color analysis
            hsv = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2HSV)
            
            # Extract basic features
            features = []
            
            # Color histogram features
            hist_h = cv2.calcHist([hsv], [0], None, [32], [0, 180])
            hist_s = cv2.calcHist([hsv], [1], None, [32], [0, 256])
            hist_v = cv2.calcHist([hsv], [2], None, [32], [0, 256])
            
            features.extend(hist_h.flatten())
            features.extend(hist_s.flatten())
            features.extend(hist_v.flatten())
            
            # Edge detection features
            gray = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / (edges.shape[0] * edges.shape[1])
            features.append(edge_density)
            
            # Motion estimation (simple frame difference approximation)
            laplacian_variance = cv2.Laplacian(gray, cv2.CV_64F).var()
            features.append(laplacian_variance)
            
            # Brightness and contrast
            brightness = np.mean(gray)
            contrast = np.std(gray)
            features.extend([brightness, contrast])
            
            # Pad or truncate to fixed size
            target_size = 512
            features = np.array(features)
            
            if len(features) < target_size:
                features = np.pad(features, (0, target_size - len(features)), mode='constant')
            else:
                features = features[:target_size]
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting frame features: {e}")
            return np.zeros(512)
    
    async def _detect_visual_highlights(self, visual_features: np.ndarray) -> List[Dict[str, Any]]:
        """Detect highlights from visual features using the neural network."""
        if visual_features.size == 0:
            return []
        
        try:
            # Prepare data for model
            features_tensor = torch.FloatTensor(visual_features).unsqueeze(0).to(self.device)
            
            with torch.no_grad():
                highlight_scores, viral_potential, attention_weights = self.visual_detector(features_tensor)
            
            # Convert to numpy
            highlight_scores = torch.softmax(highlight_scores, dim=1).cpu().numpy()[0]
            viral_potential = viral_potential.cpu().numpy()[0, 0]
            attention_weights = attention_weights.cpu().numpy()[0]
            
            # Find peak moments based on attention weights
            attention_mean = np.mean(attention_weights, axis=0)  # Average across heads
            attention_peaks = self._find_peaks(attention_mean, threshold=np.percentile(attention_mean, 75))
            
            highlights = []
            for peak_idx in attention_peaks:
                # Determine highlight type
                highlight_type_idx = np.argmax(highlight_scores)
                highlight_type = list(HighlightType)[highlight_type_idx]
                
                # Calculate timing (assuming 1 frame per second sampling)
                start_time = max(0, peak_idx - 1.0)
                end_time = min(len(visual_features), peak_idx + 2.0)
                
                highlight = {
                    'start_time': start_time,
                    'end_time': end_time,
                    'highlight_type': highlight_type,
                    'confidence_score': float(highlight_scores[highlight_type_idx]),
                    'viral_potential': float(viral_potential),
                    'attention_score': float(attention_mean[peak_idx])
                }
                
                highlights.append(highlight)
            
            return highlights
            
        except Exception as e:
            logger.error(f"Error detecting visual highlights: {e}")
            return []
    
    def _find_peaks(self, signal: np.ndarray, threshold: float) -> List[int]:
        """Find peaks in a 1D signal."""
        peaks = []
        for i in range(1, len(signal) - 1):
            if signal[i] > signal[i-1] and signal[i] > signal[i+1] and signal[i] > threshold:
                peaks.append(i)
        return peaks
    
    def _combine_highlights(self, visual_highlights: List[Dict], audio_highlights: List[Tuple]) -> List[HighlightDetection]:
        """Combine visual and audio highlights into unified detections."""
        combined = []
        
        # Convert visual highlights
        for vh in visual_highlights:
            detection = HighlightDetection(
                start_time=vh['start_time'],
                end_time=vh['end_time'],
                highlight_type=vh['highlight_type'],
                confidence_score=vh['confidence_score'],
                viral_potential=vh['viral_potential'],
                engagement_metrics={'attention_score': vh.get('attention_score', 0.0)},
                metadata={'source': 'visual'}
            )
            combined.append(detection)
        
        # Convert audio highlights
        for start_time, end_time, confidence in audio_highlights:
            detection = HighlightDetection(
                start_time=start_time,
                end_time=end_time,
                highlight_type=HighlightType.AUDIO_PEAK,
                confidence_score=confidence,
                viral_potential=confidence * 0.8,  # Audio peaks have moderate viral potential
                engagement_metrics={'audio_energy': confidence},
                metadata={'source': 'audio'}
            )
            combined.append(detection)
        
        return combined
    
    def _filter_and_rank_highlights(self, highlights: List[HighlightDetection]) -> List[HighlightDetection]:
        """Filter highlights by quality and rank by viral potential."""
        # Filter by confidence threshold
        filtered = [h for h in highlights if h.confidence_score >= self.confidence_threshold]
        
        # Filter by duration
        filtered = [h for h in filtered if 
                   self.min_highlight_duration <= (h.end_time - h.start_time) <= self.max_highlight_duration]
        
        # Merge overlapping highlights
        merged = self._merge_overlapping_highlights(filtered)
        
        # Sort by viral potential and confidence
        merged.sort(key=lambda h: (h.viral_potential, h.confidence_score), reverse=True)
        
        return merged
    
    def _merge_overlapping_highlights(self, highlights: List[HighlightDetection]) -> List[HighlightDetection]:
        """Merge overlapping highlight segments."""
        if not highlights:
            return []
        
        # Sort by start time
        sorted_highlights = sorted(highlights, key=lambda h: h.start_time)
        merged = [sorted_highlights[0]]
        
        for current in sorted_highlights[1:]:
            last = merged[-1]
            
            # Check for overlap (with small buffer)
            if current.start_time <= last.end_time + 1.0:
                # Merge highlights
                last.end_time = max(last.end_time, current.end_time)
                last.confidence_score = max(last.confidence_score, current.confidence_score)
                last.viral_potential = max(last.viral_potential, current.viral_potential)
                
                # Combine engagement metrics
                for key, value in current.engagement_metrics.items():
                    if key in last.engagement_metrics:
                        last.engagement_metrics[key] = max(last.engagement_metrics[key], value)
                    else:
                        last.engagement_metrics[key] = value
            else:
                merged.append(current)
        
        return merged
    
    def get_highlight_summary(self, highlights: List[HighlightDetection]) -> Dict[str, Any]:
        """Generate a summary of detected highlights."""
        if not highlights:
            return {'total_highlights': 0, 'avg_viral_potential': 0.0}
        
        summary = {
            'total_highlights': len(highlights),
            'avg_viral_potential': np.mean([h.viral_potential for h in highlights]),
            'avg_confidence': np.mean([h.confidence_score for h in highlights]),
            'total_duration': sum(h.end_time - h.start_time for h in highlights),
            'highlight_types': {}
        }
        
        # Count by type
        for highlight in highlights:
            type_name = highlight.highlight_type.value
            summary['highlight_types'][type_name] = summary['highlight_types'].get(type_name, 0) + 1
        
        return summary


# Factory function for easy instantiation
def create_highlight_detection_engine(config: Optional[Dict] = None) -> HighlightDetectionEngine:
    """Create and return a configured HighlightDetectionEngine instance."""
    return HighlightDetectionEngine(config=config)


# Export main classes
__all__ = [
    'HighlightDetectionEngine',
    'HighlightDetection',
    'HighlightType',
    'create_highlight_detection_engine'
]