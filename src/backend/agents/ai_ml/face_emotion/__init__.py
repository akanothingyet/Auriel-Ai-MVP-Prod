"""
Advanced Face & Emotion Analysis System - Checkpoint 9.5
High-precision face detection and emotion analysis with InsightFace and DeepFace
"""

from .face_emotion_models import (
    FaceDetection,
    EmotionAnalysis, 
    FaceEmotionResult,
    BatchFaceEmotionResult,
    FaceEmotionRequest,
    FaceLandmarks,
    Face3DReconstruction,
    FaceTrackingData,
    EmotionCategory,
    FaceQuality,
    INSIGHTFACE_MODELS,
    DEEPFACE_MODELS,
    LANDMARKS_MODELS
)

from .face_detection_engine import FaceDetectionEngine
from .emotion_analysis_engine import EmotionAnalysisEngine
from .landmarks_extractor import FaceLandmarksExtractor
from .face_3d_reconstructor import Face3DReconstructor
from .mask_detector import MaskDetector
from .face_emotion_engine import FaceEmotionEngine

# Factory functions for easy initialization
async def create_face_detection_engine(model_name: str = "buffalo_l", use_gpu: bool = True) -> FaceDetectionEngine:
    """Create and initialize InsightFace detection engine"""
    engine = FaceDetectionEngine(model_name=model_name, use_gpu=use_gpu)
    await engine.initialize()
    return engine

async def create_emotion_analysis_engine(model_name: str = "vgg_face", use_gpu: bool = True) -> EmotionAnalysisEngine:
    """Create and initialize DeepFace emotion analysis engine"""
    engine = EmotionAnalysisEngine(model_name=model_name, use_gpu=use_gpu)
    await engine.initialize()
    return engine

async def create_face_emotion_engine(
    face_model: str = "buffalo_l",
    emotion_model: str = "vgg_face", 
    use_gpu: bool = True
) -> FaceEmotionEngine:
    """Create and initialize complete face emotion analysis engine"""
    engine = FaceEmotionEngine(
        face_model=face_model,
        emotion_model=emotion_model,
        use_gpu=use_gpu
    )
    await engine.initialize()
    return engine

__all__ = [
    # Core data models
    'FaceDetection',
    'EmotionAnalysis',
    'FaceEmotionResult', 
    'BatchFaceEmotionResult',
    'FaceEmotionRequest',
    'FaceLandmarks',
    'Face3DReconstruction',
    'FaceTrackingData',
    'EmotionCategory',
    'FaceQuality',
    
    # Model configurations
    'INSIGHTFACE_MODELS',
    'DEEPFACE_MODELS', 
    'LANDMARKS_MODELS',
    
    # Core engines
    'FaceDetectionEngine',
    'EmotionAnalysisEngine',
    'FaceLandmarksExtractor',
    'Face3DReconstructor', 
    'MaskDetector',
    'FaceEmotionEngine',
    
    # Factory functions
    'create_face_detection_engine',
    'create_emotion_analysis_engine',
    'create_face_emotion_engine'
]