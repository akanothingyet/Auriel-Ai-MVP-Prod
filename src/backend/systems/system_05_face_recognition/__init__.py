"""
System 05: Face Recognition Engine
Face detection, recognition, and tracking for person identification in videos
"""

from .main_engine import FaceRecognitionEngine

__all__ = ['FaceRecognitionEngine']

# System metadata for auto-discovery
SYSTEM_METADATA = {
    'system_id': '05',
    'system_name': 'Face Recognition',
    'version': '1.0.0',
    'description': 'Face detection, recognition, and tracking for person identification in videos',
    'capabilities': [
        'face_detection',
        'face_recognition',
        'face_tracking',
        'person_identification',
        'face_encoding',
        'appearance_statistics'
    ],
    'performance_targets': {
        'processing_fps': 10,
        'max_faces_per_frame': 10,
        'recognition_accuracy': 0.85
    }
}