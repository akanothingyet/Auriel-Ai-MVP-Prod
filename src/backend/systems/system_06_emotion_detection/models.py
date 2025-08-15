"""
Emotion Detection Models - Data structures for System 06
======================================================

This module defines all data models and structures used by the Emotion Detection Engine.
"""

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import json
from datetime import datetime


class EmotionType(Enum):
    """Enumeration for emotion types"""
    ANGRY = "angry"
    DISGUST = "disgust"
    FEAR = "fear"
    HAPPY = "happy"
    SAD = "sad"
    SURPRISE = "surprise"
    NEUTRAL = "neutral"


@dataclass
class FaceCoordinates:
    """Face bounding box coordinates"""
    x: float
    y: float
    width: float
    height: float
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary"""
        return asdict(self)
    
    def to_pixels(self, image_width: int, image_height: int) -> Tuple[int, int, int, int]:
        """Convert normalized coordinates to pixel coordinates"""
        x_px = int(self.x * image_width)
        y_px = int(self.y * image_height)
        w_px = int(self.width * image_width)
        h_px = int(self.height * image_height)
        return x_px, y_px, w_px, h_px


@dataclass
class EmotionProbabilities:
    """Emotion probability scores"""
    angry: float = 0.0
    disgust: float = 0.0
    fear: float = 0.0
    happy: float = 0.0
    sad: float = 0.0
    surprise: float = 0.0
    neutral: float = 0.0
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary"""
        return asdict(self)
    
    def get_dominant_emotion(self) -> Tuple[str, float]:
        """Get the emotion with highest probability"""
        emotions = self.to_dict()
        dominant_emotion = max(emotions.items(), key=lambda x: x[1])
        return dominant_emotion[0], dominant_emotion[1]
    
    def get_top_emotions(self, n: int = 3) -> List[Tuple[str, float]]:
        """Get top N emotions by probability"""
        emotions = self.to_dict()
        sorted_emotions = sorted(emotions.items(), key=lambda x: x[1], reverse=True)
        return sorted_emotions[:n]


@dataclass
class DetectedEmotion:
    """Single detected emotion on a face"""
    face_id: int
    face_coordinates: FaceCoordinates
    emotion_probabilities: EmotionProbabilities
    dominant_emotion: str
    confidence: float
    face_area: float  # Normalized face area (0-1)
    face_quality_score: float  # Quality assessment of the face detection
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'face_id': self.face_id,
            'face_coordinates': self.face_coordinates.to_dict(),
            'emotion_probabilities': self.emotion_probabilities.to_dict(),
            'dominant_emotion': self.dominant_emotion,
            'confidence': self.confidence,
            'face_area': self.face_area,
            'face_quality_score': self.face_quality_score
        }
    
    def calculate_viral_score(self, viral_weights: Dict[str, float]) -> float:
        """Calculate viral content score based on emotion"""
        base_weight = viral_weights.get(self.dominant_emotion, 0.1)
        confidence_boost = self.confidence
        size_boost = min(1.0, self.face_area * 2)  # Larger faces get higher scores
        quality_boost = self.face_quality_score
        
        return base_weight * confidence_boost * size_boost * quality_boost


@dataclass
class EmotionResult:
    """Result for a single frame analysis"""
    success: bool
    frame_index: int
    timestamp: float  # Time in seconds from video start
    detected_emotions: List[DetectedEmotion]
    total_faces: int
    processing_time: float
    model_used: str
    image_dimensions: Tuple[int, int]
    frame_quality: float  # Overall frame quality score
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'success': self.success,
            'frame_index': self.frame_index,
            'timestamp': self.timestamp,
            'detected_emotions': [emotion.to_dict() for emotion in self.detected_emotions],
            'total_faces': self.total_faces,
            'processing_time': self.processing_time,
            'model_used': self.model_used,
            'image_dimensions': list(self.image_dimensions),
            'frame_quality': self.frame_quality,
            'error_message': self.error_message
        }
    
    def get_dominant_emotions(self) -> List[str]:
        """Get list of dominant emotions in this frame"""
        return [emotion.dominant_emotion for emotion in self.detected_emotions]
    
    def calculate_frame_viral_score(self, viral_weights: Dict[str, float]) -> float:
        """Calculate viral score for the entire frame"""
        if not self.detected_emotions:
            return 0.0
        
        emotion_scores = [emotion.calculate_viral_score(viral_weights) 
                         for emotion in self.detected_emotions]
        
        # Weight by face area - larger faces contribute more
        weighted_scores = []
        total_area = sum(emotion.face_area for emotion in self.detected_emotions)
        
        if total_area > 0:
            for i, emotion in enumerate(self.detected_emotions):
                weight = emotion.face_area / total_area
                weighted_scores.append(emotion_scores[i] * weight)
            return sum(weighted_scores)
        else:
            return sum(emotion_scores) / len(emotion_scores)


@dataclass
class EmotionSummary:
    """Summary of emotions across the entire video"""
    total_frames_processed: int
    total_faces_detected: int
    average_faces_per_frame: float
    processing_time_total: float
    processing_time_per_frame: float
    
    # Emotion statistics
    emotion_counts: Dict[str, int]  # Count of each emotion occurrence
    emotion_percentages: Dict[str, float]  # Percentage of each emotion
    emotion_durations: Dict[str, float]  # Total duration of each emotion
    
    # Viral content analysis
    overall_viral_score: float
    viral_moments: List[Tuple[float, float]]  # List of (timestamp, score) for viral moments
    peak_emotions: List[Tuple[float, str, float]]  # (timestamp, emotion, intensity)
    
    # Quality metrics
    average_face_quality: float
    average_frame_quality: float
    frames_with_faces: int
    frames_without_faces: int
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    def get_dominant_emotion_overall(self) -> Tuple[str, float]:
        """Get the most prevalent emotion across the video"""
        if not self.emotion_percentages:
            return "neutral", 0.0
        
        dominant = max(self.emotion_percentages.items(), key=lambda x: x[1])
        return dominant[0], dominant[1]
    
    def is_viral_content(self, threshold: float = 0.7) -> bool:
        """Determine if content is potentially viral based on score"""
        return self.overall_viral_score >= threshold


@dataclass
class VideoEmotionResult:
    """Complete emotion analysis result for a video"""
    success: bool
    video_path: str
    total_frames: int
    processed_frames: int
    frame_skip: int
    frame_results: List[EmotionResult]
    summary: EmotionSummary
    metadata: Dict[str, Any]
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'success': self.success,
            'video_path': self.video_path,
            'total_frames': self.total_frames,
            'processed_frames': self.processed_frames,
            'frame_skip': self.frame_skip,
            'frame_results': [result.to_dict() for result in self.frame_results],
            'summary': self.summary.to_dict(),
            'metadata': self.metadata,
            'error_message': self.error_message
        }
    
    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=indent)
    
    def get_emotion_timeline(self) -> List[Tuple[float, List[str]]]:
        """Get timeline of emotions throughout the video"""
        timeline = []
        for frame_result in self.frame_results:
            emotions = frame_result.get_dominant_emotions()
            timeline.append((frame_result.timestamp, emotions))
        return timeline
    
    def get_viral_moments(self, threshold: float = 0.8) -> List[Tuple[float, float]]:
        """Get moments in video with high viral potential"""
        viral_moments = []
        for moment in self.summary.viral_moments:
            if moment[1] >= threshold:
                viral_moments.append(moment)
        return viral_moments


@dataclass
class EmotionConfig:
    """Configuration for emotion detection processing"""
    confidence_threshold: float = 0.5
    frame_skip: int = 5
    max_faces_per_frame: int = 10
    min_face_size: int = 50
    enable_face_alignment: bool = True
    detector_backend: str = 'opencv'
    model_name: str = 'VGG-Face'
    enforce_detection: bool = False
    
    # Output configuration
    include_probabilities: bool = True
    include_coordinates: bool = True
    include_viral_score: bool = True
    save_annotated_frames: bool = False
    
    # Performance settings
    resize_width: int = 640
    timeout_seconds: float = 300.0
    max_frames_to_process: int = 300
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'EmotionConfig':
        """Create config from dictionary"""
        return cls(**data)


# Helper functions for emotion analysis
def calculate_emotion_transitions(frame_results: List[EmotionResult]) -> Dict[str, int]:
    """Calculate emotion transition counts between frames"""
    transitions = {}
    
    for i in range(1, len(frame_results)):
        prev_emotions = set(frame_results[i-1].get_dominant_emotions())
        curr_emotions = set(frame_results[i].get_dominant_emotions())
        
        for prev_emotion in prev_emotions:
            for curr_emotion in curr_emotions:
                if prev_emotion != curr_emotion:
                    transition_key = f"{prev_emotion}_to_{curr_emotion}"
                    transitions[transition_key] = transitions.get(transition_key, 0) + 1
    
    return transitions


def analyze_emotion_peaks(frame_results: List[EmotionResult], window_size: int = 10) -> List[Tuple[float, str, float]]:
    """Analyze emotion peaks across the video"""
    peaks = []
    
    for i in range(len(frame_results)):
        frame = frame_results[i]
        
        if not frame.detected_emotions:
            continue
        
        # Find the strongest emotion in this frame
        max_confidence = 0
        strongest_emotion = "neutral"
        
        for emotion in frame.detected_emotions:
            if emotion.confidence > max_confidence:
                max_confidence = emotion.confidence
                strongest_emotion = emotion.dominant_emotion
        
        # Check if this is a local peak
        is_peak = True
        start_idx = max(0, i - window_size // 2)
        end_idx = min(len(frame_results), i + window_size // 2 + 1)
        
        for j in range(start_idx, end_idx):
            if j == i:
                continue
            
            other_frame = frame_results[j]
            if other_frame.detected_emotions:
                other_max_conf = max(emotion.confidence for emotion in other_frame.detected_emotions)
                if other_max_conf > max_confidence:
                    is_peak = False
                    break
        
        if is_peak and max_confidence > 0.8:  # Threshold for peak detection
            peaks.append((frame.timestamp, strongest_emotion, max_confidence))
    
    return peaks