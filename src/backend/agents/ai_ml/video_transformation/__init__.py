"""
Video Transformation Systems Package
===================================

Complete AI-powered video transformation suite that actually modifies MP4 videos
to enhance viral potential through visual improvements and style application.

This package contains 7 AI systems that perform real video transformations:
1. Visual Style Matcher - AI style transfer
2. Quality Optimizer - AI upscaling and enhancement
3. Filter Effectiveness - Smart filter application
4. Aesthetic Scorer - Composition optimization
5. Script Generation - Text overlay generation
6. Trend Forecasting - Trending effects application
7. Brand Consistency - Brand element integration
"""

from .visual_style_matcher import VisualStyleMatcher, VisualStyleMatcherIntegration
from .quality_optimizer import QualityOptimizer, QualityOptimizerIntegration
from .filter_effectiveness import FilterEffectiveness, FilterEffectivenessIntegration
from .aesthetic_scorer import AestheticScorer, AestheticScorerIntegration
from .script_generation import ScriptGenerator, ScriptGenerationIntegration
from .trend_forecasting_video import TrendForecastingVideo, TrendForecastingVideoIntegration
from .brand_consistency import BrandConsistency, BrandConsistencyIntegration

__all__ = [
    'VisualStyleMatcher',
    'VisualStyleMatcherIntegration',
    'QualityOptimizer', 
    'QualityOptimizerIntegration',
    'FilterEffectiveness',
    'FilterEffectivenessIntegration', 
    'AestheticScorer',
    'AestheticScorerIntegration',
    'ScriptGenerator',
    'ScriptGenerationIntegration',
    'TrendForecastingVideo',
    'TrendForecastingVideoIntegration',
    'BrandConsistency',
    'BrandConsistencyIntegration',
    'VideoTransformationOrchestrator'
]