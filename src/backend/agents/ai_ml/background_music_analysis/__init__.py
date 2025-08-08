"""
Background Music Analysis System
==============================

Advanced audio analysis system for background music detection and analysis.
Analyzes tempo, mood, genre, and musical elements for optimal content matching.

Key Features:
- Librosa integration for audio feature extraction
- Tempo and beat detection
- Mood and genre classification
- Music/speech separation
- GPU acceleration for spectral analysis
- Integration with viral intelligence systems
- Real-time audio processing capabilities

Usage:
    from backend.agents.ai_ml.background_music_analysis import MusicAnalysisEngine
    
    engine = await MusicAnalysisEngine.create()
    result = await engine.analyze_background_music(request)
"""

from .music_analysis_engine import (
    MusicAnalysisEngine,
    MusicAnalysisRequest,
    MusicAnalysisResult,
    MusicSegment,
    MoodAnalysis,
    GenreAnalysis,
    TempoAnalysis,
    create_music_analysis_engine
)

__all__ = [
    'MusicAnalysisEngine',
    'MusicAnalysisRequest',
    'MusicAnalysisResult',
    'MusicSegment',
    'MoodAnalysis',
    'GenreAnalysis',
    'TempoAnalysis',
    'create_music_analysis_engine'
]

__version__ = "1.0.0"