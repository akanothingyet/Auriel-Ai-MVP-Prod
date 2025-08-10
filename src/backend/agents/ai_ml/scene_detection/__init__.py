"""
Scene Detection System
======================

Advanced scene detection and analysis system for optimal video cutting points.
Provides frame-level precision with GPU acceleration for real-time processing.

Key Features:
- PySceneDetect integration with adaptive thresholds
- Content-aware scene detection algorithms
- GPU acceleration (2-4x CPU, 10-20x GPU performance)
- Viral hook identification (3-7 second segments)
- Batch processing for multiple videos
- FFmpeg integration for automatic splitting
- CSV/JSON export capabilities

Usage:
    from backend.agents.ai_ml.scene_detection import SceneDetectionEngine
    
    engine = await SceneDetectionEngine.create()
    result = await engine.detect_scenes_comprehensive(request)
"""

from .scene_detection_engine import (
    SceneDetectionEngine,
    SceneDetectionRequest, 
    SceneDetectionResult,
    SceneBoundary,
    OptimalCut,
    ViralHook,
    SceneDetectionSystemWrapper,
    create_scene_detection_engine
)

__all__ = [
    'SceneDetectionEngine',
    'SceneDetectionSystemWrapper',
    'SceneDetectionRequest', 
    'SceneDetectionResult',
    'SceneBoundary',
    'OptimalCut',
    'ViralHook',
    'create_scene_detection_engine'
]

__version__ = "1.0.0"