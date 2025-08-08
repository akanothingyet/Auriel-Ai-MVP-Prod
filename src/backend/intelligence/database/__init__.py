"""
Intelligence Database Architecture for Auriel AI.
Comprehensive database layer for learning system and pattern recognition.
"""

from .connection import DatabaseManager, get_db_session
from .schema import (
    Base,
    ClipPerformance,
    PatternLibrary,
    EmotionalArc,
    PlatformPattern,
    ContentCategory,
    SuccessMetric,
    LearningHistory,
    MLModel,
    ModelVersion,
    TrainingDataset,
    PerformanceBenchmark,
    ABTestVariant,
    ABTestResult,
    UserFeedback,
    ExternalMetric,
    TrendEvolution,
    CrossContentLearning
)
from .migrations import DatabaseMigration
from .security import DatabaseSecurity
from .backup import BackupManager
from .monitoring import DatabaseMonitor

__all__ = [
    'DatabaseManager',
    'get_db_session',
    'Base',
    'ClipPerformance',
    'PatternLibrary',
    'EmotionalArc',
    'PlatformPattern',
    'ContentCategory',
    'SuccessMetric',
    'LearningHistory',
    'MLModel',
    'ModelVersion',
    'TrainingDataset',
    'PerformanceBenchmark',
    'ABTestVariant',
    'ABTestResult',
    'UserFeedback',
    'ExternalMetric',
    'TrendEvolution',
    'CrossContentLearning',
    'DatabaseMigration',
    'DatabaseSecurity',
    'BackupManager',
    'DatabaseMonitor'
]