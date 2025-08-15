"""
System 02: Object Detection Engine
==================================

Real-time object detection using YOLOv8 architecture with GPU acceleration
and intelligent fallback mechanisms for robust video analysis.

This system provides:
- Multi-class object detection
- Confidence scoring and filtering
- Bounding box tracking
- GPU acceleration with CPU fallback
- Real-time processing capabilities
"""

from .main_engine import ObjectDetectionEngine
from .models import DetectionResult, BoundingBox, DetectedObject

__all__ = ['ObjectDetectionEngine', 'DetectionResult', 'BoundingBox', 'DetectedObject']

# System metadata
SYSTEM_ID = '02'
SYSTEM_NAME = 'Object Detection Engine'
SYSTEM_VERSION = '2.0.0'
SYSTEM_TYPE = 'video_analysis'