"""
System 20: Music/Speech Separator Engine

Advanced source separation system for isolating music and speech components
from audio using Demucs deep learning models with fallback processing.
"""

from .main_engine import MusicSpeechSeparatorEngine, process_video

__all__ = ['MusicSpeechSeparatorEngine', 'process_video']
__version__ = '1.0.0'