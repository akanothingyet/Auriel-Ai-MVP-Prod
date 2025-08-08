"""
Advanced Face & Emotion Analysis - Core Data Models
Checkpoint 9.5: High-precision face detection and emotion analysis system
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Union
from datetime import datetime
import numpy as np
from enum import Enum

class EmotionCategory(Enum):
    """7-category emotion classification"""
    ANGRY = "angry"
    DISGUST = "disgust"
    FEAR = "fear"
    HAPPY = "happy"
    SAD = "sad"
    SURPRISE = "surprise"
    NEUTRAL = "neutral"

class FaceQuality(Enum):
    """Face quality assessment levels"""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"

@dataclass
class FaceLandmarks:
    """68 or 106 point face landmarks"""
    points_68: Optional[np.ndarray] = None  # 68-point landmarks
    points_106: Optional[np.ndarray] = None  # 106-point landmarks
    landmarks_type: str = "68"  # "68" or "106"
    confidence: float = 0.0
    
    def get_eye_landmarks(self) -> Dict[str, np.ndarray]:
        """Extract eye region landmarks"""
        if self.points_68 is not None:
            return {
                'left_eye': self.points_68[36:42],  # Left eye points
                'right_eye': self.points_68[42:48]  # Right eye points
            }
        return {'left_eye': np.array([]), 'right_eye': np.array([])}
    
    def get_mouth_landmarks(self) -> np.ndarray:
        """Extract mouth region landmarks"""
        if self.points_68 is not None:
            return self.points_68[48:68]  # Mouth points
        return np.array([])

@dataclass
class Face3DReconstruction:
    """3D face reconstruction data"""
    shape_coefficients: np.ndarray  # 3DMM shape parameters
    expression_coefficients: np.ndarray  # Expression parameters
    pose_parameters: np.ndarray  # Head pose (roll, pitch, yaw)
    vertices: Optional[np.ndarray] = None  # 3D face mesh vertices
    triangles: Optional[np.ndarray] = None  # Face mesh triangulation
    reconstruction_confidence: float = 0.0

@dataclass
class FaceDetection:
    """Core face detection result"""
    bbox: Tuple[int, int, int, int]  # (x1, y1, x2, y2)
    confidence: float
    face_id: Optional[str] = None  # Unique face identifier
    
    # Face attributes
    age: Optional[int] = None
    gender: Optional[str] = None
    race: Optional[str] = None
    
    # Quality metrics
    quality_score: float = 0.0
    quality_level: FaceQuality = FaceQuality.FAIR
    blur_score: float = 0.0
    brightness_score: float = 0.0
    resolution_score: float = 0.0
    
    # Detection metadata
    detection_model: str = "insightface"
    detection_time: float = 0.0

@dataclass
class EmotionAnalysis:
    """Emotion analysis result"""
    emotions: Dict[EmotionCategory, float] = field(default_factory=dict)
    dominant_emotion: EmotionCategory = EmotionCategory.NEUTRAL
    emotion_confidence: float = 0.0
    
    # Temporal emotion data
    emotion_stability: float = 0.0  # Consistency over time
    emotion_intensity: float = 0.0  # Overall emotional intensity
    
    # Analysis metadata
    analysis_model: str = "deepface"
    analysis_time: float = 0.0

@dataclass
class FaceEmotionResult:
    """Complete face and emotion analysis result"""
    # Core detection data
    face_detection: FaceDetection
    emotion_analysis: EmotionAnalysis
    
    # Advanced features
    landmarks: Optional[FaceLandmarks] = None
    reconstruction_3d: Optional[Face3DReconstruction] = None
    mask_detection: Optional[Dict[str, float]] = None  # mask confidence scores
    
    # Frame context
    frame_number: int = 0
    timestamp: float = 0.0
    frame_width: int = 0
    frame_height: int = 0
    
    # Performance metrics
    processing_time: float = 0.0
    total_faces_in_frame: int = 0

@dataclass
class BatchFaceEmotionResult:
    """Batch processing result for multiple frames/faces"""
    video_path: str
    total_frames: int
    total_faces_detected: int
    
    # Results per frame
    frame_results: List[List[FaceEmotionResult]] = field(default_factory=list)
    
    # Aggregated metrics
    average_confidence: float = 0.0
    emotion_distribution: Dict[EmotionCategory, float] = field(default_factory=dict)
    quality_distribution: Dict[FaceQuality, int] = field(default_factory=dict)
    
    # Processing metadata
    processing_time: float = 0.0
    fps_processed: float = 0.0
    model_versions: Dict[str, str] = field(default_factory=dict)

@dataclass
class FaceEmotionRequest:
    """Request configuration for face emotion analysis"""
    # Input specification
    video_path: Optional[str] = None
    image_path: Optional[str] = None
    frame_data: Optional[np.ndarray] = None
    
    # Processing options
    detect_faces: bool = True
    detect_emotions: bool = True
    extract_landmarks: bool = True
    enable_3d_reconstruction: bool = False
    detect_masks: bool = True
    
    # Quality filters
    min_face_size: int = 80  # Minimum face size in pixels
    min_confidence: float = 0.5  # Minimum detection confidence
    max_faces_per_frame: int = 10  # Maximum faces to process per frame
    
    # Model selection
    face_model: str = "insightface_buffalo_l"  # InsightFace model variant
    emotion_model: str = "deepface_vgg"  # DeepFace model variant
    landmarks_model: str = "dlib_68"  # Landmarks extraction model
    
    # Performance options
    use_gpu: bool = True
    batch_size: int = 8
    enable_tracking: bool = False  # Face ID tracking across frames
    
    # Output options
    save_debug_images: bool = False
    return_face_crops: bool = False
    export_format: str = "json"  # "json", "csv", "pickle"

@dataclass
class FaceTrackingData:
    """Face tracking across multiple frames"""
    track_id: str
    face_detections: List[FaceDetection] = field(default_factory=list)
    emotion_timeline: List[EmotionAnalysis] = field(default_factory=list)
    
    # Tracking statistics
    track_length: int = 0
    track_confidence: float = 0.0
    first_seen_frame: int = 0
    last_seen_frame: int = 0
    
    # Aggregated analysis
    dominant_emotion_overall: EmotionCategory = EmotionCategory.NEUTRAL
    average_quality: float = 0.0
    emotion_stability_score: float = 0.0

# Model configuration constants
INSIGHTFACE_MODELS = {
    "buffalo_l": {
        "accuracy": 99.83,
        "speed": "medium",
        "memory_usage": "high",
        "best_for": "production"
    },
    "buffalo_m": {
        "accuracy": 99.76,
        "speed": "fast",
        "memory_usage": "medium", 
        "best_for": "balanced"
    },
    "buffalo_s": {
        "accuracy": 99.45,
        "speed": "very_fast",
        "memory_usage": "low",
        "best_for": "mobile"
    }
}

DEEPFACE_MODELS = {
    "vgg_face": {
        "accuracy": 98.95,
        "speed": "fast",
        "categories": 7,
        "best_for": "general"
    },
    "facenet": {
        "accuracy": 99.65,
        "speed": "medium",
        "categories": 7,
        "best_for": "high_accuracy"
    },
    "openface": {
        "accuracy": 93.80,
        "speed": "very_fast", 
        "categories": 7,
        "best_for": "real_time"
    }
}

LANDMARKS_MODELS = {
    "dlib_68": {
        "points": 68,
        "accuracy": "high",
        "speed": "medium",
        "best_for": "standard"
    },
    "dlib_106": {
        "points": 106,
        "accuracy": "very_high",
        "speed": "slow",
        "best_for": "detailed_analysis"
    }
}