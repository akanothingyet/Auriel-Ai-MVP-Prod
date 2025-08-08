"""
Transition Intelligence Engine
=============================

Analyzes and optimizes video transitions using advanced motion detection, computer vision,
and machine learning to create smoother, more engaging video flow that maintains viewer attention.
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
    logging.warning("Librosa not available. Audio transition analysis will be limited.")

try:
    from scipy import signal
    from scipy.spatial.distance import cosine
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    logging.warning("SciPy not available. Advanced signal processing will be limited.")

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


class TransitionType(Enum):
    """Types of transitions that can be detected and optimized."""
    CUT = "cut"
    FADE = "fade"
    DISSOLVE = "dissolve"
    WIPE = "wipe"
    ZOOM = "zoom"
    PAN = "pan"
    SLIDE = "slide"
    MORPH = "morph"
    MOTION_MATCH = "motion_match"
    AUDIO_SYNC = "audio_sync"
    BEAT_SYNC = "beat_sync"
    NONE = "none"


class TransitionQuality(Enum):
    """Quality ratings for transitions."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    JARRING = "jarring"


class OptimizationStrategy(Enum):
    """Strategies for optimizing transitions."""
    SMOOTH_FLOW = "smooth_flow"
    DYNAMIC_ENERGY = "dynamic_energy"
    BEAT_MATCHING = "beat_matching"
    VISUAL_CONTINUITY = "visual_continuity"
    EMOTIONAL_PACING = "emotional_pacing"
    VIRAL_ENGAGEMENT = "viral_engagement"


@dataclass
class TransitionAnalysis:
    """Analysis of a video transition."""
    start_time: float
    end_time: float
    transition_type: TransitionType
    quality_score: float
    quality_rating: TransitionQuality
    motion_smoothness: float
    visual_continuity: float
    audio_continuity: float
    recommended_optimization: OptimizationStrategy
    confidence: float
    before_frame_features: Optional[np.ndarray] = None
    after_frame_features: Optional[np.ndarray] = None
    motion_vectors: Optional[np.ndarray] = None
    audio_features: Optional[Dict[str, float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class MotionAnalysisNetwork(nn.Module):
    """Neural network for analyzing motion patterns in transitions."""
    
    def __init__(self, feature_dim: int = 256, hidden_dim: int = 512):
        super().__init__()
        
        # Feature extraction for before/after frames
        self.frame_encoder = nn.Sequential(
            nn.Linear(feature_dim, hidden_dim),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.Dropout(0.1)
        )
        
        # Motion vector processing
        self.motion_encoder = nn.Sequential(
            nn.Linear(128, 256),  # Motion vector features
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU()
        )
        
        # Temporal attention for motion analysis
        combined_dim = hidden_dim // 2 * 2 + 128  # Before + After + Motion
        self.attention = nn.MultiheadAttention(
            embed_dim=combined_dim,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
        
        # Transition type classifier
        self.transition_classifier = nn.Sequential(
            nn.Linear(combined_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, len(TransitionType))
        )
        
        # Quality predictor
        self.quality_predictor = nn.Sequential(
            nn.Linear(combined_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Smoothness predictor
        self.smoothness_predictor = nn.Sequential(
            nn.Linear(combined_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Optimization strategy recommender
        self.strategy_recommender = nn.Sequential(
            nn.Linear(combined_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, len(OptimizationStrategy))
        )
    
    def forward(self, before_features: torch.Tensor, 
                after_features: torch.Tensor,
                motion_features: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass for transition analysis.
        
        Args:
            before_features: Features from frame before transition
            after_features: Features from frame after transition
            motion_features: Motion vector features
            
        Returns:
            transition_scores: Transition type classification scores
            quality_scores: Quality prediction scores
            smoothness_scores: Motion smoothness scores
            strategy_scores: Optimization strategy scores
        """
        # Encode frame features
        before_encoded = self.frame_encoder(before_features)
        after_encoded = self.frame_encoder(after_features)
        
        # Encode motion features
        motion_encoded = self.motion_encoder(motion_features)
        
        # Combine features
        combined = torch.cat([before_encoded, after_encoded, motion_encoded], dim=1)
        
        # Add sequence dimension for attention
        combined_seq = combined.unsqueeze(1)
        
        # Apply attention
        attended, _ = self.attention(combined_seq, combined_seq, combined_seq)
        attended = attended.squeeze(1)
        
        # Make predictions
        transition_scores = self.transition_classifier(attended)
        quality_scores = self.quality_predictor(attended)
        smoothness_scores = self.smoothness_predictor(attended)
        strategy_scores = self.strategy_recommender(attended)
        
        return transition_scores, quality_scores, smoothness_scores, strategy_scores


class OpticalFlowAnalyzer:
    """Analyzes optical flow for motion detection and transition analysis."""
    
    def __init__(self):
        self.flow_params = dict(
            pyr_scale=0.5,
            levels=3,
            winsize=15,
            iterations=3,
            poly_n=5,
            poly_sigma=1.2,
            flags=0
        )
    
    def calculate_optical_flow(self, frame1: np.ndarray, frame2: np.ndarray) -> np.ndarray:
        """Calculate optical flow between two frames."""
        try:
            # Convert to grayscale
            gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY) if len(frame1.shape) == 3 else frame1
            gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY) if len(frame2.shape) == 3 else frame2
            
            # Calculate optical flow
            flow = cv2.calcOpticalFlowPyrLK(gray1, gray2, **self.flow_params)
            
            return flow
            
        except Exception as e:
            logger.error(f"Error calculating optical flow: {e}")
            return np.zeros((frame1.shape[0], frame1.shape[1], 2))
    
    def analyze_motion_patterns(self, flow: np.ndarray) -> Dict[str, float]:
        """Analyze motion patterns from optical flow."""
        try:
            if flow.size == 0:
                return {'magnitude': 0.0, 'direction_consistency': 0.0, 'smoothness': 0.0}
            
            # Calculate motion magnitude
            magnitude = np.sqrt(flow[..., 0]**2 + flow[..., 1]**2)
            avg_magnitude = np.mean(magnitude)
            
            # Calculate direction consistency
            angles = np.arctan2(flow[..., 1], flow[..., 0])
            # Circular variance for direction consistency
            mean_angle = np.arctan2(np.mean(np.sin(angles)), np.mean(np.cos(angles)))
            direction_variance = 1 - np.abs(np.mean(np.exp(1j * (angles - mean_angle))))
            direction_consistency = 1 - direction_variance
            
            # Calculate smoothness (inverse of motion discontinuity)
            grad_x = np.gradient(magnitude, axis=1)
            grad_y = np.gradient(magnitude, axis=0)
            gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
            smoothness = 1 / (1 + np.mean(gradient_magnitude))
            
            return {
                'magnitude': float(avg_magnitude),
                'direction_consistency': float(max(0, direction_consistency)),
                'smoothness': float(smoothness)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing motion patterns: {e}")
            return {'magnitude': 0.0, 'direction_consistency': 0.0, 'smoothness': 0.0}


class AudioTransitionAnalyzer:
    """Analyzes audio continuity and synchronization in transitions."""
    
    def __init__(self, sample_rate: int = 22050):
        self.sample_rate = sample_rate
        self.window_size = 2048
        self.hop_length = 512
    
    def analyze_audio_transition(self, audio_before: np.ndarray, 
                                audio_after: np.ndarray,
                                transition_point: float) -> Dict[str, float]:
        """Analyze audio continuity across a transition."""
        if not LIBROSA_AVAILABLE:
            return {'continuity': 0.0, 'energy_match': 0.0, 'spectral_match': 0.0}
        
        try:
            # Extract features before and after transition
            features_before = self._extract_audio_features(audio_before)
            features_after = self._extract_audio_features(audio_after)
            
            # Calculate continuity metrics
            continuity_score = self._calculate_audio_continuity(features_before, features_after)
            energy_match = self._calculate_energy_match(features_before, features_after)
            spectral_match = self._calculate_spectral_match(features_before, features_after)
            
            return {
                'continuity': continuity_score,
                'energy_match': energy_match,
                'spectral_match': spectral_match
            }
            
        except Exception as e:
            logger.error(f"Error analyzing audio transition: {e}")
            return {'continuity': 0.0, 'energy_match': 0.0, 'spectral_match': 0.0}
    
    def _extract_audio_features(self, audio: np.ndarray) -> Dict[str, np.ndarray]:
        """Extract audio features for transition analysis."""
        features = {}
        
        if len(audio) == 0:
            return features
        
        try:
            # RMS energy
            features['rms'] = librosa.feature.rms(y=audio, hop_length=self.hop_length)[0]
            
            # Spectral centroid
            features['spectral_centroid'] = librosa.feature.spectral_centroid(
                y=audio, sr=self.sample_rate, hop_length=self.hop_length
            )[0]
            
            # MFCCs
            features['mfccs'] = librosa.feature.mfcc(
                y=audio, sr=self.sample_rate, n_mfcc=13, hop_length=self.hop_length
            )
            
            # Zero crossing rate
            features['zcr'] = librosa.feature.zero_crossing_rate(
                audio, hop_length=self.hop_length
            )[0]
            
        except Exception as e:
            logger.error(f"Error extracting audio features: {e}")
        
        return features
    
    def _calculate_audio_continuity(self, features_before: Dict, features_after: Dict) -> float:
        """Calculate overall audio continuity score."""
        if not features_before or not features_after:
            return 0.0
        
        continuity_scores = []
        
        # Compare RMS energy continuity
        if 'rms' in features_before and 'rms' in features_after:
            rms_before_end = np.mean(features_before['rms'][-5:])  # Last 5 frames
            rms_after_start = np.mean(features_after['rms'][:5])   # First 5 frames
            
            if rms_before_end > 0 and rms_after_start > 0:
                rms_ratio = min(rms_before_end, rms_after_start) / max(rms_before_end, rms_after_start)
                continuity_scores.append(rms_ratio)
        
        # Compare spectral centroid continuity
        if 'spectral_centroid' in features_before and 'spectral_centroid' in features_after:
            sc_before_end = np.mean(features_before['spectral_centroid'][-5:])
            sc_after_start = np.mean(features_after['spectral_centroid'][:5])
            
            if sc_before_end > 0 and sc_after_start > 0:
                sc_ratio = min(sc_before_end, sc_after_start) / max(sc_before_end, sc_after_start)
                continuity_scores.append(sc_ratio)
        
        return np.mean(continuity_scores) if continuity_scores else 0.0
    
    def _calculate_energy_match(self, features_before: Dict, features_after: Dict) -> float:
        """Calculate energy level matching across transition."""
        if 'rms' not in features_before or 'rms' not in features_after:
            return 0.0
        
        energy_before = np.mean(features_before['rms'])
        energy_after = np.mean(features_after['rms'])
        
        if energy_before == 0 and energy_after == 0:
            return 1.0
        
        if energy_before == 0 or energy_after == 0:
            return 0.0
        
        ratio = min(energy_before, energy_after) / max(energy_before, energy_after)
        return ratio
    
    def _calculate_spectral_match(self, features_before: Dict, features_after: Dict) -> float:
        """Calculate spectral similarity across transition."""
        if 'mfccs' not in features_before or 'mfccs' not in features_after:
            return 0.0
        
        # Use mean MFCCs for comparison
        mfcc_before = np.mean(features_before['mfccs'], axis=1)
        mfcc_after = np.mean(features_after['mfccs'], axis=1)
        
        if SCIPY_AVAILABLE:
            # Calculate cosine similarity
            try:
                similarity = 1 - cosine(mfcc_before, mfcc_after)
                return max(0.0, similarity)
            except:
                pass
        
        # Fallback: simple correlation
        correlation = np.corrcoef(mfcc_before, mfcc_after)[0, 1]
        if np.isnan(correlation):
            return 0.0
        
        return max(0.0, correlation)


class TransitionIntelligenceEngine(BaseModel):
    """Main engine for analyzing and optimizing video transitions."""
    
    def __init__(self, config: Optional[Dict] = None, gpu_manager: Optional[GPUManager] = None):
        super().__init__(config)
        
        self.gpu_manager = gpu_manager or GPUManager()
        self.device = self.gpu_manager.get_device()
        
        # Configuration
        self.config = config or {}
        self.transition_detection_threshold = self.config.get('transition_detection_threshold', 0.3)
        self.min_transition_duration = self.config.get('min_transition_duration', 0.1)
        self.max_transition_duration = self.config.get('max_transition_duration', 2.0)
        self.frame_sampling_rate = self.config.get('frame_sampling_rate', 5.0)  # FPS for analysis
        
        # Initialize models and analyzers
        self.motion_network = MotionAnalysisNetwork().to(self.device)
        self.optical_flow_analyzer = OpticalFlowAnalyzer()
        self.audio_analyzer = AudioTransitionAnalyzer()
        
        logger.info(f"TransitionIntelligenceEngine initialized on device: {self.device}")
    
    async def analyze_transitions(self, video_path: str, 
                                audio_path: Optional[str] = None) -> List[TransitionAnalysis]:
        """
        Analyze all transitions in a video.
        
        Args:
            video_path: Path to video file
            audio_path: Optional separate audio file
            
        Returns:
            List of transition analyses
        """
        try:
            logger.info(f"Analyzing transitions in: {video_path}")
            
            # Detect transition points
            transition_points = await self._detect_transition_points(video_path)
            
            if not transition_points:
                logger.info("No transitions detected")
                return []
            
            # Analyze each transition
            analyses = []
            for i, transition_time in enumerate(transition_points):
                logger.info(f"Analyzing transition {i+1}/{len(transition_points)} at {transition_time:.2f}s")
                
                analysis = await self._analyze_single_transition(
                    video_path, audio_path, transition_time
                )
                
                if analysis:
                    analyses.append(analysis)
            
            logger.info(f"Completed analysis of {len(analyses)} transitions")
            return analyses
            
        except Exception as e:
            logger.error(f"Error analyzing transitions: {e}")
            return []
    
    async def _detect_transition_points(self, video_path: str) -> List[float]:
        """Detect potential transition points in video."""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {video_path}")
            
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            frame_interval = max(1, int(fps / self.frame_sampling_rate))
            
            transition_points = []
            prev_frame = None
            prev_features = None
            frame_count = 0
            
            while frame_count < total_frames:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % frame_interval == 0:
                    # Extract frame features
                    current_features = self._extract_frame_features_for_transition(frame)
                    
                    # Compare with previous frame
                    if prev_features is not None:
                        similarity = self._calculate_frame_similarity(prev_features, current_features)
                        
                        # If similarity is below threshold, it's likely a transition
                        if similarity < self.transition_detection_threshold:
                            transition_time = frame_count / fps
                            transition_points.append(transition_time)
                    
                    prev_features = current_features
                    prev_frame = frame.copy()
                
                frame_count += 1
            
            cap.release()
            
            # Filter out transitions that are too close together
            filtered_points = self._filter_close_transitions(transition_points)
            
            return filtered_points
            
        except Exception as e:
            logger.error(f"Error detecting transition points: {e}")
            return []
    
    def _extract_frame_features_for_transition(self, frame: np.ndarray) -> np.ndarray:
        """Extract features from frame for transition detection."""
        try:
            # Resize for efficiency
            frame_small = cv2.resize(frame, (64, 64))
            
            # Convert to different color spaces
            gray = cv2.cvtColor(frame_small, cv2.COLOR_BGR2GRAY)
            hsv = cv2.cvtColor(frame_small, cv2.COLOR_BGR2HSV)
            
            features = []
            
            # Histogram features
            hist_gray = cv2.calcHist([gray], [0], None, [32], [0, 256])
            hist_h = cv2.calcHist([hsv], [0], None, [32], [0, 180])
            hist_s = cv2.calcHist([hsv], [1], None, [32], [0, 256])
            hist_v = cv2.calcHist([hsv], [2], None, [32], [0, 256])
            
            features.extend(hist_gray.flatten())
            features.extend(hist_h.flatten())
            features.extend(hist_s.flatten())
            features.extend(hist_v.flatten())
            
            # Edge features
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / edges.size
            features.append(edge_density)
            
            # Texture features (using Laplacian variance)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            features.append(laplacian_var)
            
            # Mean and std of each channel
            for channel in range(3):
                channel_data = frame_small[:, :, channel]
                features.extend([np.mean(channel_data), np.std(channel_data)])
            
            return np.array(features)
            
        except Exception as e:
            logger.error(f"Error extracting frame features: {e}")
            return np.zeros(200)  # Default feature size
    
    def _calculate_frame_similarity(self, features1: np.ndarray, features2: np.ndarray) -> float:
        """Calculate similarity between two frame feature vectors."""
        try:
            if len(features1) != len(features2):
                return 0.0
            
            # Normalize features
            features1_norm = features1 / (np.linalg.norm(features1) + 1e-8)
            features2_norm = features2 / (np.linalg.norm(features2) + 1e-8)
            
            # Calculate cosine similarity
            similarity = np.dot(features1_norm, features2_norm)
            
            return max(0.0, similarity)
            
        except Exception as e:
            logger.error(f"Error calculating frame similarity: {e}")
            return 0.0
    
    def _filter_close_transitions(self, transition_points: List[float]) -> List[float]:
        """Filter out transitions that are too close together."""
        if not transition_points:
            return []
        
        filtered = [transition_points[0]]
        
        for point in transition_points[1:]:
            if point - filtered[-1] >= self.min_transition_duration:
                filtered.append(point)
        
        return filtered
    
    async def _analyze_single_transition(self, video_path: str, 
                                       audio_path: Optional[str],
                                       transition_time: float) -> Optional[TransitionAnalysis]:
        """Analyze a single transition at the specified time."""
        try:
            # Extract frames before and after transition
            before_frame, after_frame = self._extract_transition_frames(video_path, transition_time)
            
            if before_frame is None or after_frame is None:
                return None
            
            # Extract visual features
            before_features = self._extract_detailed_frame_features(before_frame)
            after_features = self._extract_detailed_frame_features(after_frame)
            
            # Calculate optical flow
            motion_vectors = self.optical_flow_analyzer.calculate_optical_flow(before_frame, after_frame)
            motion_features = self._extract_motion_features(motion_vectors)
            
            # Analyze with neural network
            neural_analysis = await self._analyze_with_neural_network(
                before_features, after_features, motion_features
            )
            
            # Analyze audio transition if available
            audio_analysis = {}
            if audio_path:
                audio_analysis = await self._analyze_audio_transition(audio_path, transition_time)
            
            # Calculate visual continuity
            visual_continuity = self._calculate_visual_continuity(before_features, after_features)
            
            # Create transition analysis
            analysis = TransitionAnalysis(
                start_time=transition_time - 0.5,
                end_time=transition_time + 0.5,
                transition_type=neural_analysis['transition_type'],
                quality_score=neural_analysis['quality_score'],
                quality_rating=self._score_to_rating(neural_analysis['quality_score']),
                motion_smoothness=neural_analysis['smoothness_score'],
                visual_continuity=visual_continuity,
                audio_continuity=audio_analysis.get('continuity', 0.0),
                recommended_optimization=neural_analysis['recommended_strategy'],
                confidence=neural_analysis['confidence'],
                before_frame_features=before_features,
                after_frame_features=after_features,
                motion_vectors=motion_vectors,
                audio_features=audio_analysis,
                metadata={
                    'transition_time': transition_time,
                    'neural_analysis': neural_analysis,
                    'audio_analysis': audio_analysis
                }
            )
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing single transition: {e}")
            return None
    
    def _extract_transition_frames(self, video_path: str, 
                                 transition_time: float) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """Extract frames before and after transition point."""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return None, None
            
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            # Calculate frame numbers
            before_frame_num = int((transition_time - 0.1) * fps)  # 0.1s before
            after_frame_num = int((transition_time + 0.1) * fps)   # 0.1s after
            
            before_frame = None
            after_frame = None
            
            # Extract before frame
            cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, before_frame_num))
            ret, frame = cap.read()
            if ret:
                before_frame = frame.copy()
            
            # Extract after frame
            cap.set(cv2.CAP_PROP_POS_FRAMES, after_frame_num)
            ret, frame = cap.read()
            if ret:
                after_frame = frame.copy()
            
            cap.release()
            
            return before_frame, after_frame
            
        except Exception as e:
            logger.error(f"Error extracting transition frames: {e}")
            return None, None
    
    def _extract_detailed_frame_features(self, frame: np.ndarray) -> np.ndarray:
        """Extract detailed features from a frame for neural network analysis."""
        try:
            # Resize for consistent processing
            frame_resized = cv2.resize(frame, (224, 224))
            
            features = []
            
            # Color space conversions
            gray = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2GRAY)
            hsv = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2HSV)
            lab = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2LAB)
            
            # Histogram features (reduced size)
            hist_gray = cv2.calcHist([gray], [0], None, [16], [0, 256])
            hist_h = cv2.calcHist([hsv], [0], None, [16], [0, 180])
            hist_s = cv2.calcHist([hsv], [1], None, [16], [0, 256])
            hist_v = cv2.calcHist([hsv], [2], None, [16], [0, 256])
            
            features.extend(hist_gray.flatten())
            features.extend(hist_h.flatten())
            features.extend(hist_s.flatten())
            features.extend(hist_v.flatten())
            
            # Statistical features
            for channel in range(3):
                channel_data = frame_resized[:, :, channel]
                features.extend([
                    np.mean(channel_data),
                    np.std(channel_data),
                    np.median(channel_data),
                    np.percentile(channel_data, 25),
                    np.percentile(channel_data, 75)
                ])
            
            # Edge and texture features
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / edges.size
            
            laplacian = cv2.Laplacian(gray, cv2.CV_64F)
            laplacian_var = laplacian.var()
            laplacian_mean = np.mean(np.abs(laplacian))
            
            features.extend([edge_density, laplacian_var, laplacian_mean])
            
            # Brightness and contrast
            brightness = np.mean(gray)
            contrast = np.std(gray)
            features.extend([brightness, contrast])
            
            # Ensure fixed size
            features = np.array(features)
            target_size = 256
            
            if len(features) < target_size:
                features = np.pad(features, (0, target_size - len(features)), mode='constant')
            else:
                features = features[:target_size]
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting detailed frame features: {e}")
            return np.zeros(256)
    
    def _extract_motion_features(self, motion_vectors: np.ndarray) -> np.ndarray:
        """Extract features from motion vectors."""
        try:
            motion_analysis = self.optical_flow_analyzer.analyze_motion_patterns(motion_vectors)
            
            features = [
                motion_analysis['magnitude'],
                motion_analysis['direction_consistency'],
                motion_analysis['smoothness']
            ]
            
            # Additional motion statistics
            if motion_vectors.size > 0:
                # Motion vector statistics
                flow_magnitude = np.sqrt(motion_vectors[..., 0]**2 + motion_vectors[..., 1]**2)
                
                features.extend([
                    np.mean(flow_magnitude),
                    np.std(flow_magnitude),
                    np.max(flow_magnitude),
                    np.percentile(flow_magnitude, 95),
                    np.sum(flow_magnitude > np.mean(flow_magnitude)) / flow_magnitude.size
                ])
                
                # Motion direction features
                flow_angles = np.arctan2(motion_vectors[..., 1], motion_vectors[..., 0])
                features.extend([
                    np.mean(np.cos(flow_angles)),
                    np.mean(np.sin(flow_angles)),
                    np.std(flow_angles)
                ])
            else:
                features.extend([0.0] * 8)
            
            # Pad to fixed size
            features = np.array(features)
            target_size = 128
            
            if len(features) < target_size:
                features = np.pad(features, (0, target_size - len(features)), mode='constant')
            else:
                features = features[:target_size]
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting motion features: {e}")
            return np.zeros(128)
    
    async def _analyze_with_neural_network(self, before_features: np.ndarray,
                                         after_features: np.ndarray,
                                         motion_features: np.ndarray) -> Dict[str, Any]:
        """Analyze transition with neural network."""
        try:
            # Convert to tensors
            before_tensor = torch.FloatTensor(before_features).unsqueeze(0).to(self.device)
            after_tensor = torch.FloatTensor(after_features).unsqueeze(0).to(self.device)
            motion_tensor = torch.FloatTensor(motion_features).unsqueeze(0).to(self.device)
            
            # Get predictions
            with torch.no_grad():
                transition_scores, quality_scores, smoothness_scores, strategy_scores = self.motion_network(
                    before_tensor, after_tensor, motion_tensor
                )
            
            # Convert to numpy
            transition_scores = torch.softmax(transition_scores, dim=1).cpu().numpy()[0]
            quality_score = float(quality_scores.cpu().numpy()[0, 0])
            smoothness_score = float(smoothness_scores.cpu().numpy()[0, 0])
            strategy_scores = torch.softmax(strategy_scores, dim=1).cpu().numpy()[0]
            
            # Determine best predictions
            best_transition_idx = np.argmax(transition_scores)
            transition_type = list(TransitionType)[best_transition_idx]
            transition_confidence = float(transition_scores[best_transition_idx])
            
            best_strategy_idx = np.argmax(strategy_scores)
            recommended_strategy = list(OptimizationStrategy)[best_strategy_idx]
            
            return {
                'transition_type': transition_type,
                'quality_score': quality_score,
                'smoothness_score': smoothness_score,
                'recommended_strategy': recommended_strategy,
                'confidence': transition_confidence,
                'all_transition_scores': {tt.value: float(score) 
                                        for tt, score in zip(TransitionType, transition_scores)},
                'all_strategy_scores': {strategy.value: float(score)
                                      for strategy, score in zip(OptimizationStrategy, strategy_scores)}
            }
            
        except Exception as e:
            logger.error(f"Error analyzing with neural network: {e}")
            return {
                'transition_type': TransitionType.CUT,
                'quality_score': 0.0,
                'smoothness_score': 0.0,
                'recommended_strategy': OptimizationStrategy.SMOOTH_FLOW,
                'confidence': 0.0
            }
    
    async def _analyze_audio_transition(self, audio_path: str, transition_time: float) -> Dict[str, float]:
        """Analyze audio aspects of the transition."""
        if not LIBROSA_AVAILABLE:
            return {}
        
        try:
            # Load audio segments before and after transition
            before_start = max(0, transition_time - 1.0)
            before_duration = transition_time - before_start
            after_duration = 1.0
            
            audio_before, sr = librosa.load(
                audio_path, offset=before_start, duration=before_duration
            )
            audio_after, _ = librosa.load(
                audio_path, offset=transition_time, duration=after_duration
            )
            
            # Analyze transition
            analysis = self.audio_analyzer.analyze_audio_transition(
                audio_before, audio_after, transition_time
            )
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing audio transition: {e}")
            return {}
    
    def _calculate_visual_continuity(self, before_features: np.ndarray, after_features: np.ndarray) -> float:
        """Calculate visual continuity score between frames."""
        try:
            # Normalize features
            before_norm = before_features / (np.linalg.norm(before_features) + 1e-8)
            after_norm = after_features / (np.linalg.norm(after_features) + 1e-8)
            
            # Calculate cosine similarity
            similarity = np.dot(before_norm, after_norm)
            
            return max(0.0, similarity)
            
        except Exception as e:
            logger.error(f"Error calculating visual continuity: {e}")
            return 0.0
    
    def _score_to_rating(self, score: float) -> TransitionQuality:
        """Convert numeric score to quality rating."""
        if score >= 0.8:
            return TransitionQuality.EXCELLENT
        elif score >= 0.6:
            return TransitionQuality.GOOD
        elif score >= 0.4:
            return TransitionQuality.FAIR
        elif score >= 0.2:
            return TransitionQuality.POOR
        else:
            return TransitionQuality.JARRING
    
    def generate_optimization_recommendations(self, analyses: List[TransitionAnalysis]) -> Dict[str, Any]:
        """Generate recommendations for optimizing transitions."""
        if not analyses:
            return {'recommendations': [], 'overall_score': 0.0}
        
        recommendations = []
        
        # Calculate overall transition quality
        overall_score = np.mean([a.quality_score for a in analyses])
        
        # Analyze common issues
        low_quality_count = len([a for a in analyses if a.quality_score < 0.5])
        jarring_count = len([a for a in analyses if a.quality_rating == TransitionQuality.JARRING])
        
        # General recommendations
        if overall_score < 0.4:
            recommendations.append({
                'type': 'critical',
                'message': 'Multiple transitions need significant improvement',
                'suggestions': [
                    'Consider smoother transition techniques (fades, dissolves)',
                    'Improve timing synchronization with audio',
                    'Add motion blur or easing effects',
                    'Review cut points for better visual flow'
                ]
            })
        elif overall_score < 0.7:
            recommendations.append({
                'type': 'improvement',
                'message': 'Transitions show moderate quality with room for enhancement',
                'suggestions': [
                    'Fine-tune transition timing',
                    'Add subtle motion graphics or effects',
                    'Improve audio-visual synchronization'
                ]
            })
        
        # Specific recommendations based on analysis
        if jarring_count > len(analyses) * 0.3:
            recommendations.append({
                'type': 'jarring',
                'message': f'{jarring_count} transitions are jarring and disruptive',
                'suggestions': [
                    'Replace hard cuts with smoother transitions',
                    'Add transition effects or motion blur',
                    'Adjust timing to match natural viewing rhythm'
                ]
            })
        
        # Strategy-specific recommendations
        strategy_counts = defaultdict(int)
        for analysis in analyses:
            strategy_counts[analysis.recommended_optimization] += 1
        
        most_common_strategy = max(strategy_counts.items(), key=lambda x: x[1])[0]
        strategy_recommendations = self._get_strategy_recommendations(most_common_strategy)
        recommendations.extend(strategy_recommendations)
        
        return {
            'recommendations': recommendations,
            'overall_score': overall_score,
            'total_transitions': len(analyses),
            'low_quality_count': low_quality_count,
            'jarring_count': jarring_count,
            'most_common_strategy': most_common_strategy.value,
            'quality_distribution': {
                'excellent': len([a for a in analyses if a.quality_rating == TransitionQuality.EXCELLENT]),
                'good': len([a for a in analyses if a.quality_rating == TransitionQuality.GOOD]),
                'fair': len([a for a in analyses if a.quality_rating == TransitionQuality.FAIR]),
                'poor': len([a for a in analyses if a.quality_rating == TransitionQuality.POOR]),
                'jarring': jarring_count
            }
        }
    
    def _get_strategy_recommendations(self, strategy: OptimizationStrategy) -> List[Dict[str, Any]]:
        """Get specific recommendations for optimization strategy."""
        recommendations = {
            OptimizationStrategy.SMOOTH_FLOW: [{
                'type': 'strategy',
                'message': 'Focus on smooth flow optimization',
                'suggestions': [
                    'Use longer, more gradual transitions',
                    'Implement motion-matched cuts',
                    'Add subtle easing effects',
                    'Maintain consistent visual rhythm'
                ]
            }],
            OptimizationStrategy.DYNAMIC_ENERGY: [{
                'type': 'strategy',
                'message': 'Optimize for dynamic energy maintenance',
                'suggestions': [
                    'Use quick cuts during high-energy moments',
                    'Match transition speed to content pace',
                    'Add motion graphics for energy bursts',
                    'Synchronize with music tempo'
                ]
            }],
            OptimizationStrategy.VIRAL_ENGAGEMENT: [{
                'type': 'strategy',
                'message': 'Optimize transitions for viral engagement',
                'suggestions': [
                    'Use attention-grabbing transition effects',
                    'Create pattern interrupts with unexpected cuts',
                    'Add visual hooks during transitions',
                    'Maintain high engagement throughout'
                ]
            }]
        }
        
        return recommendations.get(strategy, [])


# Factory function for easy instantiation
def create_transition_intelligence_engine(config: Optional[Dict] = None) -> TransitionIntelligenceEngine:
    """Create and return a configured TransitionIntelligenceEngine instance."""
    return TransitionIntelligenceEngine(config=config)


# Export main classes
__all__ = [
    'TransitionIntelligenceEngine',
    'TransitionAnalysis',
    'TransitionType',
    'TransitionQuality',
    'OptimizationStrategy',
    'create_transition_intelligence_engine'
]