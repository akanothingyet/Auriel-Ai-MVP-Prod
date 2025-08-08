"""
Trend Forecasting Module
========================

Advanced trend prediction and forecasting system using Prophet, LSTM, and ensemble methods.
Includes early signal detection, cross-platform correlation analysis, and comprehensive GUI.

Checkpoint 4.3: Trend Prediction & Forecasting System
"""

# Main forecasting engine
from .trend_forecasting_engine import (
    TrendForecastingEngine,
    TrendForecast,
    TrendPhase,
    EarlySignal,
    trend_forecasting_engine,
    forecast_trend,
    get_trending_forecasts,
    get_forecasting_status
)

# Early signal detection
from .early_signal_detection import (
    EarlySignalDetector,
    SignalType,
    SignalPattern,
    early_signal_detector,
    detect_early_signals,
    get_signal_summary,
    get_early_detection_status
)

# Cross-platform analysis
from .cross_platform_analyzer import (
    CrossPlatformAnalyzer,
    PlatformType,
    CorrelationType,
    CrossPlatformCorrelation,
    TrendSpilloverPattern,
    cross_platform_analyzer,
    analyze_cross_platform_correlations,
    identify_spillover_patterns,
    get_cross_platform_summary,
    get_cross_platform_status
)

__all__ = [
    # Main engine
    'TrendForecastingEngine',
    'TrendForecast', 
    'TrendPhase',
    'EarlySignal',
    'trend_forecasting_engine',
    'forecast_trend',
    'get_trending_forecasts',
    'get_forecasting_status',
    
    # Early signal detection
    'EarlySignalDetector',
    'SignalType',
    'SignalPattern',
    'early_signal_detector',
    'detect_early_signals',
    'get_signal_summary',
    'get_early_detection_status',
    
    # Cross-platform analysis
    'CrossPlatformAnalyzer',
    'PlatformType',
    'CorrelationType',
    'CrossPlatformCorrelation',
    'TrendSpilloverPattern',
    'cross_platform_analyzer',
    'analyze_cross_platform_correlations',
    'identify_spillover_patterns',
    'get_cross_platform_summary',
    'get_cross_platform_status'
]