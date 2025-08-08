"""
Sentiment Analysis System
========================

Advanced sentiment analysis system for video content emotional understanding.
Analyzes emotional tone, engagement potential, and audience reaction prediction.

Key Features:
- Multi-modal sentiment analysis (text, audio, visual)
- Real-time emotion detection
- Engagement prediction modeling
- Platform-specific sentiment optimization
- Temporal sentiment tracking
- Audience reaction forecasting
- Cultural sentiment adaptation

Usage:
    from backend.agents.ai_ml.sentiment_analysis import SentimentAnalysisEngine
    
    engine = await SentimentAnalysisEngine.create()
    result = await engine.analyze_sentiment_comprehensive(request)
"""

from .sentiment_analysis_engine import (
    SentimentAnalysisEngine,
    SentimentAnalysisRequest,
    SentimentAnalysisResult,
    SentimentScore,
    TemporalSentiment,
    EngagementPrediction,
    AudienceReaction,
    SentimentPolarity,
    EmotionCategory,
    create_sentiment_analysis_engine
)

__all__ = [
    'SentimentAnalysisEngine',
    'SentimentAnalysisRequest',
    'SentimentAnalysisResult',
    'SentimentScore',
    'TemporalSentiment',
    'EngagementPrediction',
    'AudienceReaction',
    'SentimentPolarity',
    'EmotionCategory',
    'create_sentiment_analysis_engine'
]

__version__ = "1.0.0"