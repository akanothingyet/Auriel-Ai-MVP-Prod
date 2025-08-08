"""
Language Detection System
========================

Advanced language detection system for multilingual video content analysis.
Detects spoken and written languages with high accuracy and confidence scoring.

Key Features:
- Multi-modal language detection (audio + text)
- Real-time language identification
- Confidence scoring and uncertainty handling
- Dialect and accent recognition
- Code-switching detection
- Language timeline analysis
- Regional variant identification

Usage:
    from backend.agents.ai_ml.language_detection import LanguageDetectionEngine
    
    engine = await LanguageDetectionEngine.create()
    result = await engine.detect_languages_comprehensive(request)
"""

from .language_detection_engine import (
    LanguageDetectionEngine,
    LanguageDetectionRequest,
    LanguageDetectionResult,
    DetectedLanguage,
    LanguageSegment,
    CodeSwitchingEvent,
    LanguageStatistics,
    create_language_detection_engine
)

__all__ = [
    'LanguageDetectionEngine',
    'LanguageDetectionRequest',
    'LanguageDetectionResult',
    'DetectedLanguage',
    'LanguageSegment',
    'CodeSwitchingEvent',
    'LanguageStatistics',
    'create_language_detection_engine'
]

__version__ = "1.0.0"