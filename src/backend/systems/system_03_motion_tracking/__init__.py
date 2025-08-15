"""
System 03: Motion Tracking Intelligence
=======================================

Advanced motion tracking system using OpenCV background subtraction,
multi-object tracking, and trajectory analysis for video content.

Key Features:
- Background subtraction using MOG2
- Multi-object tracking with trajectory generation  
- Motion intensity analysis
- Speed and direction calculations
- Fallback frame differencing

This system is part of Auriel AI's 52 AI intelligence systems and follows
the new modular architecture with BaseAIEngine inheritance.
"""

from .main_engine import MotionTrackingEngine

__version__ = '1.0.0'
__system_id__ = '03'
__system_name__ = 'Motion Tracking Intelligence'

__all__ = ['MotionTrackingEngine']