"""
System 06: Emotion Detection Engine
==================================

Advanced emotion detection system using DeepFace with fallback modes.
Analyzes facial expressions in videos to detect and classify emotions.

Features:
- Real-time emotion detection using DeepFace
- Support for 7 basic emotions: angry, disgust, fear, happy, sad, surprise, neutral
- Frame-by-frame processing with configurable skipping
- Emotion summaries and viral content scoring
- GPU acceleration with CPU fallback
- Comprehensive error handling and logging

Author: Auriel AI Team
Version: 1.0.0
System ID: 06
"""

from .main_engine import EmotionDetectionEngine
from .models import (
    EmotionResult,
    DetectedEmotion,
    EmotionSummary,
    VideoEmotionResult,
    EmotionConfig
)

__all__ = [
    'EmotionDetectionEngine',
    'EmotionResult',
    'DetectedEmotion',
    'EmotionSummary',
    'VideoEmotionResult',
    'EmotionConfig'
]

__version__ = "1.0.0"
__system_id__ = "06"
__system_name__ = "Emotion Detection Engine"