"""
Video Processing Module for Auriel AI Pro

This module provides comprehensive video processing capabilities including:
- Multi-format video support
- AI-powered analysis (face detection, object recognition, scene detection)
- Audio processing and transcription
- Performance optimization with GPU acceleration
"""

from .input.handler import VideoInputHandler
from .core.processor import VideoProcessor
from .ai.analyzer import VideoAnalyzer
from .audio.processor import AudioProcessor
from .transcription.engine import TranscriptionEngine
from .optimization.manager import OptimizationManager

__all__ = [
    'VideoInputHandler',
    'VideoProcessor',
    'VideoAnalyzer',
    'AudioProcessor',
    'TranscriptionEngine',
    'OptimizationManager'
]

__version__ = '0.1.0'