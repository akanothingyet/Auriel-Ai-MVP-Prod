"""
Audio Source Separation Module - Phase 9 Checkpoint 9.7
High-quality 4-stem audio separation using Demucs integration.

This module provides:
- 4-stem separation (drums, bass, vocals, other)
- High quality output with 9.2 dB SDR improvement
- Real-time processing with GPU acceleration
- Integration APIs for other phases
"""

from .separation_engine import AudioSeparationEngine
from .demucs_integration import DemucsIntegrator  
from .audio_separation_models import (
    AudioSeparationRequest,
    AudioSeparationResult,
    StemQuality,
    SeparationConfig
)
from .separation_utils import (
    create_audio_separation_engine,
    load_audio_file,
    save_stems_to_files,
    measure_separation_quality
)

__all__ = [
    'AudioSeparationEngine',
    'DemucsIntegrator',
    'AudioSeparationRequest',
    'AudioSeparationResult', 
    'StemQuality',
    'SeparationConfig',
    'create_audio_separation_engine',
    'load_audio_file',
    'save_stems_to_files',
    'measure_separation_quality'
]

__version__ = "1.0.0"