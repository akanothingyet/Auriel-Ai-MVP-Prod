"""
Clip Performance Analytics Module

This module provides comprehensive analytics for video clip performance
without requiring social media integration. It tracks viral scores,
pattern success correlation, platform optimization metrics, and provides
actionable insights for content optimization.
"""

from .clip_performance_analytics_engine import ClipPerformanceAnalyticsEngine
from .performance_metrics_tracker import PerformanceMetricsTracker
from .viral_score_tracker import ViralScoreTracker
from .pattern_success_correlator import PatternSuccessCorrelator
from .platform_optimization_analyzer import PlatformOptimizationAnalyzer
from .engagement_predictor import EngagementPredictor
from .quality_measurement_system import QualityMeasurementSystem
from .comparative_analyzer import ComparativeAnalyzer
from .ab_testing_framework import ABTestingFramework
from .analytics_dashboard import AnalyticsDashboard

__all__ = [
    'ClipPerformanceAnalyticsEngine',
    'PerformanceMetricsTracker',
    'ViralScoreTracker',
    'PatternSuccessCorrelator',
    'PlatformOptimizationAnalyzer',
    'EngagementPredictor',
    'QualityMeasurementSystem',
    'ComparativeAnalyzer',
    'ABTestingFramework',
    'AnalyticsDashboard'
]