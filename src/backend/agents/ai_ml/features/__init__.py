"""
Feature Extraction System
========================

Extracts features from visual, audio, and temporal data for pattern recognition.
"""

from .visual_extractor import VisualFeatureExtractor
from .audio_extractor import AudioFeatureExtractor
from .temporal_extractor import TemporalFeatureExtractor
from .emotion_detector import EmotionDetector
from .engagement_predictor import EngagementPredictor, EngagementMetrics
from .feature_vector import FeatureVector, FeatureMetadata
from .feature_store import FeatureStore

__all__ = [
    'VisualFeatureExtractor',
    'AudioFeatureExtractor',
    'TemporalFeatureExtractor',
    'EmotionDetector',
    'EngagementPredictor',
    'EngagementMetrics',
    'FeatureVector',
    'FeatureMetadata',
    'FeatureStore'
]