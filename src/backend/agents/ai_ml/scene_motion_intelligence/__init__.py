"""
Scene Motion Intelligence Module
===============================

Provides object detection, tracking, action recognition, and scene classification
capabilities for video analysis.
"""

try:
    from .yolo_object_detector import YOLOObjectDetector
    YoloObjectDetector = YOLOObjectDetector  # Alias for backward compatibility
except ImportError as e:
    print(f"Warning: Could not import YOLOObjectDetector: {e}")
    YoloObjectDetector = None

try:
    from .object_tracker import ObjectTracker
except ImportError as e:
    print(f"Warning: Could not import ObjectTracker: {e}")
    ObjectTracker = None

try:
    from .action_recognizer import ActionRecognizer
except ImportError as e:
    print(f"Warning: Could not import ActionRecognizer: {e}")
    ActionRecognizer = None

try:
    from .scene_classifier import SceneClassifier
except ImportError as e:
    print(f"Warning: Could not import SceneClassifier: {e}")
    SceneClassifier = None

__all__ = [
    'YoloObjectDetector',
    'ObjectTracker', 
    'ActionRecognizer',
    'SceneClassifier'
]