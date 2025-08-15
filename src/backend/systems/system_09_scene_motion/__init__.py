"""
System 09: Scene Motion Intelligence Engine
==========================================

Advanced scene motion analysis using optical flow for camera movement detection
and motion pattern recognition with engagement scoring.

Key Features:
- Lucas-Kanade optical flow tracking
- Camera movement detection (pan, tilt, zoom, rotation)
- Motion density mapping and heat maps
- Pattern recognition and motion spikes
- Engagement scoring based on motion characteristics

This system complements System 03 (Motion Tracking) by focusing on scene-level
motion analysis rather than object-specific tracking.
"""

from .main_engine import SceneMotionEngine, analyze_scene_motion

__version__ = "1.0.0"
__system_id__ = "09"
__system_name__ = "Scene Motion Intelligence Engine"

# Export main classes and functions
__all__ = [
    'SceneMotionEngine',
    'analyze_scene_motion',
]

# System registration information for auto-discovery
SYSTEM_INFO = {
    'id': '09',
    'name': 'Scene Motion Intelligence Engine',
    'version': '1.0.0',
    'engine_class': 'SceneMotionEngine',
    'main_function': 'analyze_scene_motion',
    'category': 'video_analysis',
    'description': 'Advanced scene motion analysis using optical flow for camera movement detection',
    'capabilities': [
        'optical_flow_analysis',
        'camera_movement_detection',
        'motion_density_mapping',
        'pattern_recognition',
        'engagement_scoring'
    ],
    'input_types': ['video'],
    'output_types': ['motion_analysis', 'engagement_metrics'],
    'performance': {
        'target_fps': 3.0,
        'memory_efficient': True,
        'gpu_acceleration': False,
        'realtime_capable': True
    }
}