"""
Caption Generation System
========================

Advanced caption generation system for video content accessibility and engagement.
Generates accurate, engaging captions with proper timing and styling.

Key Features:
- Whisper integration for accurate speech-to-text
- Auto-punctuation and capitalization
- Speaker detection and labeling
- Emoji and engagement enhancement
- Platform-specific caption optimization
- Real-time caption generation
- Multiple language support

Usage:
    from backend.agents.ai_ml.caption_generation import CaptionGenerationEngine
    
    engine = await CaptionGenerationEngine.create()
    result = await engine.generate_captions_comprehensive(request)
"""

from .caption_generation_engine import (
    CaptionGenerationEngine,
    CaptionGenerationRequest,
    CaptionGenerationResult,
    CaptionSegment,
    SpeakerInfo,
    create_caption_generation_engine
)

__all__ = [
    'CaptionGenerationEngine',
    'CaptionGenerationRequest',
    'CaptionGenerationResult',
    'CaptionSegment',
    'SpeakerInfo',
    'create_caption_generation_engine'
]

__version__ = "1.0.0"