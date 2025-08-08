"""
Action Recognition System - Phase 9.4
MMAction2 integration for viral action and dance detection
"""

from .action_engine import ActionRecognitionEngine
from .action_models import ActionRecognitionRequest, ActionRecognitionResult, ActionDetection
from .viral_dance_detector import ViralDanceDetector
from .temporal_localizer import TemporalActionLocalizer
from .skeleton_recognizer import SkeletonBasedRecognizer

__all__ = [
    'ActionRecognitionEngine',
    'ActionRecognitionRequest', 
    'ActionRecognitionResult',
    'ActionDetection',
    'ViralDanceDetector',
    'TemporalActionLocalizer', 
    'SkeletonBasedRecognizer'
]

async def create_action_recognition_engine(**kwargs):
    """Factory function to create and initialize ActionRecognitionEngine"""
    engine = ActionRecognitionEngine(**kwargs)
    await engine.initialize()
    return engine