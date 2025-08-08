"""
Object Detection Module for Auriel AI - Phase 9.3
Advanced object detection system with YOLOX integration for 1000+ categories
"""

from .detection_engine import ObjectDetectionEngine
from .yolox_detector import YOLOXDetector
from .detection_utils import DetectionUtils
from .detection_models import DetectionResult, ObjectDetection, BoundingBox

__all__ = [
    'ObjectDetectionEngine',
    'YOLOXDetector', 
    'DetectionUtils',
    'DetectionResult',
    'ObjectDetection',
    'BoundingBox'
]