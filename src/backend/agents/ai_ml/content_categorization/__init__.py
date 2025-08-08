"""
Content Categorization System
============================

Advanced content categorization system for video content classification and topic modeling.
Automatically categorizes videos into relevant topics, genres, and content types.

Key Features:
- Multi-modal content analysis (text, audio, visual)
- Hierarchical category classification
- Topic modeling and trend detection
- Content safety and appropriateness scoring
- Platform-specific categorization
- Real-time classification
- Custom category training

Usage:
    from backend.agents.ai_ml.content_categorization import ContentCategorizationEngine
    
    engine = await ContentCategorizationEngine.create()
    result = await engine.categorize_content_comprehensive(request)
"""

from .content_categorization_engine import (
    ContentCategorizationEngine,
    ContentCategorizationRequest,
    ContentCategorizationResult,
    CategoryPrediction,
    ContentSafetyAnalysis,
    TopicAnalysis,
    ContentType,
    ContentGenre,
    SafetyRating,
    create_content_categorization_engine
)

__all__ = [
    'ContentCategorizationEngine',
    'ContentCategorizationRequest',
    'ContentCategorizationResult',
    'CategoryPrediction',
    'ContentSafetyAnalysis',
    'TopicAnalysis',
    'ContentType',
    'ContentGenre',
    'SafetyRating',
    'create_content_categorization_engine'
]

__version__ = "1.0.0"