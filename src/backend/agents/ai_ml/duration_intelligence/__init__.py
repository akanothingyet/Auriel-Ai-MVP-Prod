"""Content-Aware Duration Intelligence System.

This module provides intelligent duration analysis and optimization for video clips,
learning optimal lengths through pattern analysis and platform-specific requirements.
"""

from .duration_learner import DurationLearner
from .predictive_duration import PredictiveDurationSystem
from .ab_testing_duration import DurationABTestingFramework
from .duration_intelligence import ContentAwareDurationIntelligence

__all__ = [
    'DurationLearner',
    'PredictiveDurationSystem', 
    'DurationABTestingFramework',
    'ContentAwareDurationIntelligence'
]