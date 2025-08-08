"""
Color Grading Intelligence System
================================

Professional color grading system with mood optimization and platform-specific enhancement.
Part of Phase 5 Strategic Systems.

Components:
- AutomatedColorCorrector: Professional color correction with standards
- MoodBasedColorGrader: Emotional color adjustment system  
- LUTIntelligenceSystem: Smart LUT selection and application
- ColorConsistencyMatcher: Consistency across video segments
- PlatformColorOptimizer: Platform-specific color optimization
- ColorGradingEngine: Main orchestrator for all color grading operations

Author: Claude #3 - Phase 5 Strategic Systems
"""

from .color_grading_engine import ColorGradingEngine
from .automated_color_corrector import AutomatedColorCorrector
from .mood_based_color_grader import MoodBasedColorGrader
from .lut_intelligence_system import LUTIntelligenceSystem
from .color_consistency_matcher import ColorConsistencyMatcher
from .platform_color_optimizer import PlatformColorOptimizer

__all__ = [
    'ColorGradingEngine',
    'AutomatedColorCorrector', 
    'MoodBasedColorGrader',
    'LUTIntelligenceSystem',
    'ColorConsistencyMatcher',
    'PlatformColorOptimizer'
]

__version__ = "1.0.0"