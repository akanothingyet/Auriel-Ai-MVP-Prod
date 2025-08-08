"""
Core Module for Auriel AI
Contains fundamental components and utilities
"""

# Import basic components
try:
    from .video_processor import VideoProcessor
except ImportError:
    VideoProcessor = None

__all__ = ['VideoProcessor']