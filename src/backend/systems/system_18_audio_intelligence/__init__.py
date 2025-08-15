"""
System 18: Audio Intelligence System
====================================

Intelligent audio analysis system providing:
- Scene classification (indoor, outdoor, music, speech, nature, urban)
- Emotion detection (happy, sad, energetic, calm, tense, neutral)
- Audio texture analysis (roughness, brightness, fullness, clarity)
- Dynamic range analysis
- Spectral evolution tracking
- Content-based segmentation
- Audio fingerprinting for similarity
- Engagement prediction with ML-driven insights
- Intelligent recommendations for content optimization

This system uses advanced audio signal processing and machine learning
to provide comprehensive insights into video audio content.
"""

from .main_engine import AudioIntelligenceEngine, AudioIntelligenceResult

__version__ = "1.0.0"
__system_id__ = "18"
__system_name__ = "Audio Intelligence System"

# Export main components
__all__ = [
    "AudioIntelligenceEngine",
    "AudioIntelligenceResult"
]