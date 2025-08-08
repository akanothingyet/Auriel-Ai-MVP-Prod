"""
Viral Transformation Systems
===========================

This module contains 7 AI systems that actually modify MP4 videos for viral shorts:

1. VISUAL_STYLE_MATCHER - Apply viral visual styles using OpenCV filters
2. QUALITY_OPTIMIZER - Enhance video quality with AI upscaling  
3. FILTER_EFFECTIVENESS - Test and apply engaging filters
4. AESTHETIC_SCORER - Improve composition and colors
5. SCRIPT_GENERATION - Add text overlays and captions
6. TREND_FORECASTING - Apply predicted viral effects
7. BRAND_CONSISTENCY - Add logos and branding

All systems actually transform video files using FFmpeg/OpenCV and integrate
with the AI orchestration engine.
"""

from .visual_style_matcher import VisualStyleMatcherService, ViralStyle
from .quality_optimizer import QualityOptimizerService, QualityLevel
from .filter_effectiveness import FilterEffectivenessService, FilterType
from .aesthetic_scorer import AestheticScorerService
from .script_generation import ScriptGeneratorService, TextStyle
from .trend_forecasting import TrendForecastingService, TrendType, Platform
from .brand_consistency import BrandConsistencyService, BrandElement

__all__ = [
    'VisualStyleMatcherService',
    'QualityOptimizerService', 
    'FilterEffectivenessService',
    'AestheticScorerService',
    'ScriptGeneratorService',
    'TrendForecastingService',
    'BrandConsistencyService',
    'ViralStyle',
    'QualityLevel',
    'FilterType',
    'TextStyle',
    'TrendType',
    'Platform',
    'BrandElement'
]