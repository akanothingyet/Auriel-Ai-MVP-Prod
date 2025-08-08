"""
Object Recognition System
========================

Advanced object detection and recognition system for video content analysis.
Identifies products, objects, and brand elements for enhanced content understanding.

Key Features:
- YOLOv8/YOLOv11 integration for real-time detection
- Product and brand recognition
- Scene context understanding
- GPU acceleration for high-performance processing
- Batch processing capabilities
- Integration with viral intelligence systems

Usage:
    from backend.agents.ai_ml.object_recognition import ObjectRecognitionEngine
    
    engine = await ObjectRecognitionEngine.create()
    result = await engine.detect_objects_comprehensive(request)
"""

from .object_recognition_engine import (
    ObjectRecognitionEngine,
    ObjectRecognitionRequest,
    ObjectRecognitionResult,
    DetectedObject,
    create_object_recognition_engine
)

__all__ = [
    'ObjectRecognitionEngine',
    'ObjectRecognitionRequest',
    'ObjectRecognitionResult',
    'DetectedObject',
    'create_object_recognition_engine'
]

__version__ = "1.0.0"