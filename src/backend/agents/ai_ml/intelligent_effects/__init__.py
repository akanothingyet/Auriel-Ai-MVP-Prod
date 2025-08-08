"""
Intelligent Effects Engine
=========================

AI-powered video effects system that learns what enhances engagement.
Automatically selects, optimizes, and applies effects based on content type,
platform preferences, and audience behavior.
"""

from .effect_engagement_mapper import EffectEngagementMapper
from .platform_effect_analyzer import PlatformEffectAnalyzer
from .content_effect_matcher import ContentEffectMatcher
from .intelligent_effect_selector import IntelligentEffectSelector
from .effect_intensity_optimizer import EffectIntensityOptimizer
from .effect_timing_analyzer import EffectTimingAnalyzer
from .effect_variant_generator import EffectVariantGenerator
from .effect_performance_tracker import EffectPerformanceTracker
from .effect_combination_analyzer import EffectCombinationAnalyzer
from .secure_effects_manager import SecureEffectsManager

__all__ = [
    'EffectEngagementMapper',
    'PlatformEffectAnalyzer', 
    'ContentEffectMatcher',
    'IntelligentEffectSelector',
    'EffectIntensityOptimizer',
    'EffectTimingAnalyzer',
    'EffectVariantGenerator',
    'EffectPerformanceTracker',
    'EffectCombinationAnalyzer',
    'SecureEffectsManager'
]