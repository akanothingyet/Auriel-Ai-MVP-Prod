"""Emotion Peak Recognition System.

This module identifies emotional peaks and valleys in video content that drive
viewer engagement and sharing behavior.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from scipy.signal import find_peaks, savgol_filter
from collections import defaultdict

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager
from ..features.emotion_detector import EmotionDetector


@dataclass
class EmotionPeak:
    """Represents an emotional peak or valley in video content."""
    timestamp: float
    duration: float
    emotion_type: str
    intensity: float
    valence: float  # Positive or negative emotion
    arousal: float  # High or low energy
    trajectory: str  # 'rising', 'falling', 'peak', 'valley'
    engagement_score: float
    viral_potential: float


class EmotionTrajectoryNetwork(nn.Module):
    """Neural network for analyzing emotional trajectories and peaks."""
    
    def __init__(self, emotion_dim: int = 128, hidden_dim: int = 256):
        super().__init__()
        
        # Emotion encoding
        self.emotion_encoder = nn.LSTM(
            emotion_dim, 
            hidden_dim, 
            num_layers=2, 
            batch_first=True,
            bidirectional=True
        )
        
        # Trajectory analysis
        self.trajectory_analyzer = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, 128)
        )
        
        # Peak detection
        self.peak_detector = nn.Sequential(
            nn.Conv1d(128, 64, kernel_size=5, padding=2),
            nn.ReLU(),
            nn.Conv1d(64, 32, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.Conv1d(32, 1, kernel_size=1)
        )
        
        # Engagement prediction
        self.engagement_predictor = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Viral potential estimation
        self.viral_predictor = nn.Sequential(
            nn.Linear(128 + 3, 64),  # +3 for valence, arousal, intensity
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
    def forward(self, emotion_sequence: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze emotional trajectory and detect peaks.
        
        Args:
            emotion_sequence: Emotion features over time [batch, seq_len, emotion_dim]
            
        Returns:
            Dictionary containing trajectory analysis results
        """
        # Encode emotion sequence
        lstm_out, (h_n, c_n) = self.emotion_encoder(emotion_sequence)
        
        # Analyze trajectory
        trajectory_features = self.trajectory_analyzer(lstm_out)
        
        # Detect peaks
        trajectory_trans = trajectory_features.transpose(1, 2)  # [batch, features, seq_len]
        peak_scores = self.peak_detector(trajectory_trans).squeeze(1)
        
        # Predict engagement
        engagement_scores = self.engagement_predictor(trajectory_features)
        
        return {
            'trajectory_features': trajectory_features,
            'peak_scores': torch.sigmoid(peak_scores),
            'engagement_scores': engagement_scores,
            'hidden_states': lstm_out
        }


class EmotionPeakDetector(BaseModel):
    """Detects and analyzes emotional peaks in video content."""
    
    EMOTION_CATEGORIES = {
        'joy': {'valence': 1.0, 'arousal': 0.7},
        'surprise': {'valence': 0.5, 'arousal': 0.9},
        'anger': {'valence': -0.8, 'arousal': 0.8},
        'sadness': {'valence': -0.9, 'arousal': -0.5},
        'fear': {'valence': -0.7, 'arousal': 0.9},
        'disgust': {'valence': -0.8, 'arousal': 0.3},
        'contempt': {'valence': -0.6, 'arousal': 0.2},
        'excitement': {'valence': 0.9, 'arousal': 0.9},
        'anticipation': {'valence': 0.6, 'arousal': 0.7},
        'trust': {'valence': 0.7, 'arousal': 0.3}
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize emotion detector
        self.emotion_detector = EmotionDetector(config)
        
        # Initialize trajectory network
        self.trajectory_model = EmotionTrajectoryNetwork(
            emotion_dim=self.config.get('emotion_dim', 128),
            hidden_dim=self.config.get('hidden_dim', 256)
        )
        
        # Move to GPU if available
        self.device = self.gpu_manager.get_optimal_device()
        self.trajectory_model.to(self.device)
        
        # Peak detection parameters
        self.min_peak_distance = self.config.get('min_peak_distance', 60)  # 2 seconds at 30fps
        self.peak_threshold = self.config.get('peak_threshold', 0.6)
        
    def detect_emotion_peaks(self, video_features: Dict[str, np.ndarray],
                           timestamps: np.ndarray) -> List[EmotionPeak]:
        """Detect emotional peaks and valleys in video content.
        
        Args:
            video_features: Dictionary containing emotion and face features
            timestamps: Array of timestamps
            
        Returns:
            List of detected emotion peaks with analysis
        """
        # Extract emotion features
        emotion_sequence = self._extract_emotion_sequence(video_features)
        
        if emotion_sequence is None or len(emotion_sequence) == 0:
            return []
            
        # Analyze emotional trajectory
        trajectory_analysis = self._analyze_trajectory(emotion_sequence)
        
        # Detect peaks and valleys
        peaks = self._detect_peaks_and_valleys(trajectory_analysis, timestamps)
        
        # Analyze emotional arcs
        peaks = self._analyze_emotional_arcs(peaks, emotion_sequence)
        
        # Calculate engagement and viral potential
        peaks = self._calculate_engagement_scores(peaks, trajectory_analysis)
        
        return peaks
        
    def _extract_emotion_sequence(self, video_features: Dict[str, np.ndarray]) -> Optional[np.ndarray]:
        """Extract emotion sequence from video features."""
        # Get face emotion features if available
        face_emotions = video_features.get('face_emotions')
        
        if face_emotions is not None:
            return face_emotions
            
        # Otherwise, analyze faces to get emotions
        faces = video_features.get('faces', [])
        if not faces:
            return None
            
        emotion_sequence = []
        for frame_faces in faces:
            if frame_faces:
                # Use the most prominent face
                emotions = self.emotion_detector.detect_emotions(frame_faces[0])
                emotion_sequence.append(emotions)
            else:
                # No face in frame, use neutral emotions
                emotion_sequence.append(np.zeros(len(self.EMOTION_CATEGORIES)))
                
        return np.array(emotion_sequence)
        
    def _analyze_trajectory(self, emotion_sequence: np.ndarray) -> Dict[str, np.ndarray]:
        """Analyze emotional trajectory using neural network."""
        self.trajectory_model.eval()
        
        with torch.no_grad():
            # Prepare input
            emotion_tensor = torch.FloatTensor(emotion_sequence).unsqueeze(0).to(self.device)
            
            # Run trajectory analysis
            outputs = self.trajectory_model(emotion_tensor)
            
            # Convert to numpy
            trajectory_analysis = {
                'trajectory_features': outputs['trajectory_features'].squeeze(0).cpu().numpy(),
                'peak_scores': outputs['peak_scores'].squeeze(0).cpu().numpy(),
                'engagement_scores': outputs['engagement_scores'].squeeze(0).cpu().numpy(),
                'hidden_states': outputs['hidden_states'].squeeze(0).cpu().numpy()
            }
            
        return trajectory_analysis
        
    def _detect_peaks_and_valleys(self, trajectory_analysis: Dict[str, np.ndarray],
                                 timestamps: np.ndarray) -> List[EmotionPeak]:
        """Detect emotional peaks and valleys in trajectory."""
        peaks = []
        
        # Get peak scores
        peak_scores = trajectory_analysis['peak_scores']
        
        # Smooth the scores
        if len(peak_scores) > 5:
            peak_scores_smooth = savgol_filter(peak_scores, window_length=5, polyorder=2)
        else:
            peak_scores_smooth = peak_scores
            
        # Find peaks (high emotions)
        peak_indices, peak_properties = find_peaks(
            peak_scores_smooth,
            height=self.peak_threshold,
            distance=self.min_peak_distance,
            prominence=0.2
        )
        
        # Find valleys (low emotions or emotional drops)
        valley_indices, valley_properties = find_peaks(
            -peak_scores_smooth,
            height=-self.peak_threshold,
            distance=self.min_peak_distance,
            prominence=0.2
        )
        
        # Create emotion peak objects for peaks
        for idx, props in zip(peak_indices, peak_properties['peak_heights']):
            peak = EmotionPeak(
                timestamp=timestamps[idx],
                duration=0.0,  # Will be calculated
                emotion_type='unknown',  # Will be determined
                intensity=float(props),
                valence=0.0,  # Will be calculated
                arousal=0.0,  # Will be calculated
                trajectory='peak',
                engagement_score=0.0,  # Will be calculated
                viral_potential=0.0  # Will be calculated
            )
            peaks.append(peak)
            
        # Create emotion peak objects for valleys
        for idx, props in zip(valley_indices, valley_properties['peak_heights']):
            valley = EmotionPeak(
                timestamp=timestamps[idx],
                duration=0.0,
                emotion_type='unknown',
                intensity=float(abs(props)),
                valence=0.0,
                arousal=0.0,
                trajectory='valley',
                engagement_score=0.0,
                viral_potential=0.0
            )
            peaks.append(valley)
            
        # Sort by timestamp
        peaks.sort(key=lambda x: x.timestamp)
        
        return peaks
        
    def _analyze_emotional_arcs(self, peaks: List[EmotionPeak],
                              emotion_sequence: np.ndarray) -> List[EmotionPeak]:
        """Analyze emotional arcs and determine emotion types."""
        for i, peak in enumerate(peaks):
            # Get frame index
            frame_idx = int(peak.timestamp * 30)  # Assuming 30fps
            
            # Get emotion values at peak
            if frame_idx < len(emotion_sequence):
                emotions = emotion_sequence[frame_idx]
                
                # Find dominant emotion
                dominant_emotion_idx = np.argmax(emotions)
                emotion_names = list(self.EMOTION_CATEGORIES.keys())
                peak.emotion_type = emotion_names[dominant_emotion_idx]
                
                # Calculate valence and arousal
                emotion_info = self.EMOTION_CATEGORIES[peak.emotion_type]
                peak.valence = emotion_info['valence'] * emotions[dominant_emotion_idx]
                peak.arousal = emotion_info['arousal'] * emotions[dominant_emotion_idx]
                
            # Analyze trajectory around peak
            window_size = 30  # 1 second window
            start_idx = max(0, frame_idx - window_size)
            end_idx = min(len(emotion_sequence), frame_idx + window_size)
            
            if end_idx > start_idx:
                # Calculate duration of emotional state
                emotion_window = emotion_sequence[start_idx:end_idx]
                emotion_variance = np.var(emotion_window)
                
                # Estimate duration based on emotional stability
                if emotion_variance < 0.1:
                    peak.duration = (end_idx - start_idx) / 30.0
                else:
                    # Find where emotion changes significantly
                    for j in range(frame_idx, end_idx):
                        if j < len(emotion_sequence) - 1:
                            change = np.abs(emotion_sequence[j] - emotion_sequence[j+1]).sum()
                            if change > 0.3:
                                peak.duration = (j - frame_idx) / 30.0
                                break
                    else:
                        peak.duration = 1.0  # Default 1 second
                        
            # Determine if it's rising or falling
            if i > 0 and i < len(peaks) - 1:
                prev_peak = peaks[i-1]
                next_peak = peaks[i+1]
                
                if peak.intensity > prev_peak.intensity and peak.intensity > next_peak.intensity:
                    peak.trajectory = 'peak'
                elif peak.intensity < prev_peak.intensity and peak.intensity < next_peak.intensity:
                    peak.trajectory = 'valley'
                elif peak.intensity > prev_peak.intensity:
                    peak.trajectory = 'rising'
                else:
                    peak.trajectory = 'falling'
                    
        return peaks
        
    def _calculate_engagement_scores(self, peaks: List[EmotionPeak],
                                   trajectory_analysis: Dict[str, np.ndarray]) -> List[EmotionPeak]:
        """Calculate engagement and viral potential scores."""
        engagement_scores = trajectory_analysis['engagement_scores']
        
        for peak in peaks:
            # Get frame index
            frame_idx = int(peak.timestamp * 30)
            
            # Get engagement score from model
            if frame_idx < len(engagement_scores):
                peak.engagement_score = float(engagement_scores[frame_idx])
            else:
                peak.engagement_score = 0.5
                
            # Calculate viral potential based on multiple factors
            viral_score = self._calculate_viral_potential(peak)
            peak.viral_potential = viral_score
            
        return peaks
        
    def _calculate_viral_potential(self, peak: EmotionPeak) -> float:
        """Calculate viral potential of an emotional peak."""
        # Base score from intensity
        viral_score = peak.intensity * 0.3
        
        # Emotion type weights (some emotions are more viral)
        emotion_weights = {
            'joy': 1.2,
            'surprise': 1.3,
            'excitement': 1.25,
            'anger': 1.1,
            'fear': 1.15,
            'sadness': 1.0,
            'anticipation': 1.1
        }
        
        emotion_weight = emotion_weights.get(peak.emotion_type, 1.0)
        viral_score *= emotion_weight
        
        # Trajectory bonus
        trajectory_weights = {
            'peak': 1.2,
            'rising': 1.1,
            'valley': 0.9,
            'falling': 0.8
        }
        
        trajectory_weight = trajectory_weights.get(peak.trajectory, 1.0)
        viral_score *= trajectory_weight
        
        # Arousal and valence factors
        # High arousal emotions tend to be more viral
        arousal_factor = 0.7 + 0.3 * abs(peak.arousal)
        viral_score *= arousal_factor
        
        # Extreme valence (very positive or very negative) can be viral
        valence_factor = 0.8 + 0.2 * abs(peak.valence)
        viral_score *= valence_factor
        
        # Duration factor (not too short, not too long)
        optimal_duration = 2.0  # 2 seconds
        duration_factor = 1.0 - abs(peak.duration - optimal_duration) / optimal_duration * 0.2
        viral_score *= max(0.8, duration_factor)
        
        # Add engagement score
        viral_score = 0.6 * viral_score + 0.4 * peak.engagement_score
        
        return min(1.0, viral_score)
        
    def find_emotional_climax(self, peaks: List[EmotionPeak]) -> Optional[EmotionPeak]:
        """Find the emotional climax of the content."""
        if not peaks:
            return None
            
        # Find peak with highest combination of intensity and viral potential
        climax_scores = [
            (peak, peak.intensity * 0.4 + peak.viral_potential * 0.6)
            for peak in peaks
        ]
        
        climax_scores.sort(key=lambda x: x[1], reverse=True)
        return climax_scores[0][0]
        
    def get_emotional_arc(self, peaks: List[EmotionPeak]) -> Dict[str, Any]:
        """Analyze the overall emotional arc of the content."""
        if not peaks:
            return {
                'arc_type': 'flat',
                'complexity': 0.0,
                'variation': 0.0
            }
            
        # Analyze arc patterns
        intensities = [peak.intensity for peak in peaks]
        timestamps = [peak.timestamp for peak in peaks]
        
        # Determine arc type
        arc_type = self._determine_arc_type(intensities, timestamps)
        
        # Calculate complexity (number of emotional shifts)
        complexity = len(peaks) / (timestamps[-1] - timestamps[0] + 1) if len(timestamps) > 1 else 0
        
        # Calculate variation
        variation = np.std(intensities) if len(intensities) > 1 else 0
        
        return {
            'arc_type': arc_type,
            'complexity': float(complexity),
            'variation': float(variation),
            'num_peaks': len([p for p in peaks if p.trajectory == 'peak']),
            'num_valleys': len([p for p in peaks if p.trajectory == 'valley']),
            'emotional_range': float(max(intensities) - min(intensities)) if intensities else 0
        }
        
    def _determine_arc_type(self, intensities: List[float], timestamps: List[float]) -> str:
        """Determine the type of emotional arc."""
        if len(intensities) < 2:
            return 'flat'
            
        # Fit a line to determine overall trend
        coeffs = np.polyfit(timestamps, intensities, 1)
        slope = coeffs[0]
        
        # Check for specific patterns
        mid_point = len(intensities) // 2
        first_half_avg = np.mean(intensities[:mid_point])
        second_half_avg = np.mean(intensities[mid_point:])
        
        if abs(slope) < 0.01:
            return 'steady'
        elif slope > 0.02:
            return 'rising'
        elif slope < -0.02:
            return 'falling'
        elif first_half_avg < second_half_avg * 0.8:
            return 'rags_to_riches'
        elif first_half_avg > second_half_avg * 1.2:
            return 'tragedy'
        else:
            # Check for man in hole pattern (down then up)
            min_idx = np.argmin(intensities)
            if 0.3 < min_idx / len(intensities) < 0.7:
                return 'man_in_hole'
            return 'complex'