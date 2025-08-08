"""
Contextual Transcription Intelligence Module

This module provides advanced AI/ML capabilities for analyzing transcripts
to identify viral language patterns, optimize subtitles, and enhance content
shareability through intelligent text analysis.

Security Components:
- Secure transcription wrapper with authentication and rate limiting
- Input validation and sanitization
- Adversarial audio detection
- Content filtering and PII protection
"""

# Original components
from .viral_phrase_detector import ViralPhraseDetector
from .hook_language_identifier import HookLanguageIdentifier
from .platform_vocabulary_analyzer import PlatformVocabularyAnalyzer
from .trending_term_tracker import TrendingTermTracker
from .engagement_word_mapper import EngagementWordMapper
from .subtitle_timing_optimizer import SubtitleTimingOptimizer
from .subtitle_style_analyzer import SubtitleStyleAnalyzer
from .emoji_pattern_analyzer import EmojiPatternAnalyzer
from .reading_speed_optimizer import ReadingSpeedOptimizer
from .key_moment_highlighter import KeyMomentHighlighter
from .cta_detector import CTADetector
from .question_identifier import QuestionIdentifier
from .controversy_detector import ControversyDetector
from .shareability_scorer import ShareabilityScorer
from .contextual_transcription_intelligence import ContextualTranscriptionIntelligence

# Security components
from .secure_contextual_transcription import (
    SecureContextualTranscription,
    TranscriptionSecurityConfig,
    TranscriptionSession
)
from .transcription_validator import (
    TranscriptionValidator,
    TranscriptionValidationConfig
)
from .audio_adversarial_detector import (
    AudioAdversarialDetector,
    AudioAdversarialConfig
)
from .content_filter import (
    ContentFilter,
    ContentFilterConfig,
    FilterLevel,
    ContentCategory,
    FilterResult
)

__all__ = [
    # Original components
    'ViralPhraseDetector',
    'HookLanguageIdentifier',
    'PlatformVocabularyAnalyzer',
    'TrendingTermTracker',
    'EngagementWordMapper',
    'SubtitleTimingOptimizer',
    'SubtitleStyleAnalyzer',
    'EmojiPatternAnalyzer',
    'ReadingSpeedOptimizer',
    'KeyMomentHighlighter',
    'CTADetector',
    'QuestionIdentifier',
    'ControversyDetector',
    'ShareabilityScorer',
    'ContextualTranscriptionIntelligence',
    # Security components
    'SecureContextualTranscription',
    'TranscriptionSecurityConfig',
    'TranscriptionSession',
    'TranscriptionValidator',
    'TranscriptionValidationConfig',
    'AudioAdversarialDetector',
    'AudioAdversarialConfig',
    'ContentFilter',
    'ContentFilterConfig',
    'FilterLevel',
    'ContentCategory',
    'FilterResult'
]