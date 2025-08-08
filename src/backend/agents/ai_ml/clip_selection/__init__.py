"""AI-Powered Clip Selection System.

This module provides intelligent clip selection capabilities that learn from success patterns
to continuously improve viral clip quality.
"""

from .hook_detector import HookDetector
from .emotion_peak_detector import EmotionPeakDetector
from .story_arc_analyzer import StoryArcAnalyzer
from .engagement_predictor import ClipEngagementPredictor
from .pattern_matcher import SuccessPatternMatcher
from .platform_optimizer import PlatformOptimizer
from .audience_modeler import AudiencePreferenceModeler
from .trend_scorer import TrendAlignmentScorer
from .viral_detector import ViralElementDetector
from .adaptive_selector import AdaptiveClipSelector
from .variant_generator import ABVariantGenerator
from .confidence_scorer import ConfidenceScorer
from .ensemble_predictor import EnsemblePredictor
from .clip_selector import IntelligentClipSelector
from .secure_clip_selector import SecureIntelligentClipSelector

__all__ = [
    'HookDetector',
    'EmotionPeakDetector',
    'StoryArcAnalyzer',
    'ClipEngagementPredictor',
    'SuccessPatternMatcher',
    'PlatformOptimizer',
    'AudiencePreferenceModeler',
    'TrendAlignmentScorer',
    'ViralElementDetector',
    'AdaptiveClipSelector',
    'ABVariantGenerator',
    'ConfidenceScorer',
    'EnsemblePredictor',
    'IntelligentClipSelector',
    'SecureIntelligentClipSelector'
]