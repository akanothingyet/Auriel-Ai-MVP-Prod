"""
Multi-Object Tracking System for Auriel AI
Checkpoint 9.2: Advanced object tracking with ByteTrack implementation

Key Features:
- ByteTrack integration for multi-object tracking
- Occlusion handling and ID persistence
- Camera motion compensation
- Automatic reframing for multiple aspect ratios
- 30 FPS performance on 1080p with 10+ objects
"""

from .tracking_engine import ObjectTrackingEngine, create_object_tracking_engine
from .bytetrack_integration import ByteTrackProcessor
from .motion_compensation import MotionCompensator
from .aspect_ratio_reframing import AspectRatioReframer
from .tracking_utils import TrackingResult, TrackingConfiguration

__all__ = [
    'ObjectTrackingEngine',
    'create_object_tracking_engine',
    'ByteTrackProcessor',
    'MotionCompensator', 
    'AspectRatioReframer',
    'TrackingResult',
    'TrackingConfiguration'
]

__version__ = "1.0.0"