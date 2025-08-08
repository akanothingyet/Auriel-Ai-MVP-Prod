"""
Pattern Recognition Engine
=========================

Identifies patterns in content for viral potential and success prediction.
"""

from .pattern_recognizer import PatternRecognizer
from .success_analyzer import SuccessAnalyzer
from .failure_analyzer import FailureAnalyzer
from .trend_detector import TrendDetector
from .anomaly_detector import AnomalyDetector
from .pattern_database import PatternDatabase

__all__ = [
    'PatternRecognizer',
    'SuccessAnalyzer',
    'FailureAnalyzer',
    'TrendDetector',
    'AnomalyDetector',
    'PatternDatabase'
]