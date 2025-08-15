"""
System 33: Caption & Hook Generator
==================================

AI-powered caption generation and hook creation system for viral content.
Supports platform-specific captions, A/B testing suggestions, and engagement optimization.

Features:
- AI-powered caption generation using transformer models
- Engaging hook creation for viral content
- Platform-specific captions (TikTok, Instagram, YouTube, etc.)
- A/B testing suggestions for caption optimization
- Hashtag recommendations and emoji suggestions
- GPU acceleration when available
"""

from .main_engine import CaptionHookEngine

__version__ = "1.0.0"
__all__ = ["CaptionHookEngine"]