"""
Auriel AI Machine Learning Agent
================================

This module contains the core AI/ML functionality for the Auriel AI system,
including pattern recognition, feature extraction, and continuous learning.

Key Components:
- Core: Base classes and interfaces for ML models
- Features: Feature extraction for visual, audio, and temporal patterns
- Patterns: Pattern recognition and success identification
- Learning: Continuous learning loop and model management
- Models: Specific model implementations
- Config: Configuration management for ML systems
"""

from .core import (
    BaseModel,
    ModelInterface,
    TrainingPipeline,
    InferencePipeline
)

from .features import (
    VisualFeatureExtractor,
    AudioFeatureExtractor,
    TemporalFeatureExtractor,
    EmotionDetector,
    EngagementPredictor,
    EngagementMetrics,
    FeatureVector,
    FeatureStore
)

from .patterns import (
    PatternRecognizer,
    SuccessAnalyzer,
    FailureAnalyzer,
    TrendDetector,
    AnomalyDetector,
    PatternDatabase
)

from .learning import (
    ContinuousLearner,
    ModelVersionManager,
    PerformanceMonitor,
    RetrainingScheduler,
    ABTestingFramework,
    ImprovementTracker
)

__all__ = [
    # Core
    'BaseModel',
    'ModelInterface',
    'TrainingPipeline',
    'InferencePipeline',
    
    # Features
    'VisualFeatureExtractor',
    'AudioFeatureExtractor',
    'TemporalFeatureExtractor',
    'FeatureVector',
    'FeatureStore',
    
    # Patterns
    'PatternRecognizer',
    'SuccessAnalyzer',
    'FailureAnalyzer',
    'TrendDetector',
    'AnomalyDetector',
    'PatternDatabase',
    
    # Learning
    'ContinuousLearner',
    'ModelVersionManager',
    'PerformanceMonitor',
    'RetrainingScheduler',
    'ABTestingFramework',
    'ImprovementTracker',
]

__version__ = '0.1.0'