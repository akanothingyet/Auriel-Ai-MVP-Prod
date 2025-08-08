"""
Audio Intelligence System - Checkpoints 1.11 & 3.3

Learn audio patterns that increase engagement through machine learning.
Includes trend detection, voice analysis, sound effect impact, and platform optimization.

NEW in Checkpoint 3.3: Advanced Copyright Protection System
- Audio fingerprinting and copyright detection
- Legal compliance and fair use analysis  
- Safe music alternatives and risk assessment
- Real-time copyright violation prevention
"""

# Original Audio Intelligence (Checkpoint 1.11)
from .intelligent_audio_system import IntelligentAudioSystem
from .music_trend_detector import MusicTrendDetector
from .voice_pattern_analyzer import VoicePatternAnalyzer
from .sound_effect_impact_analyzer import SoundEffectImpactAnalyzer
from .silence_optimizer import SilenceOptimizer
from .platform_audio_preferences import PlatformAudioPreferences
from .audio_enhancer import AudioEnhancer
from .trend_based_mixer import TrendBasedMixer
from .audio_engagement_predictor import AudioEngagementPredictor
from .audio_quality_adapter import AudioQualityAdapter
from .trending_audio_detector import TrendingAudioDetector
from .sound_pattern_library import SoundPatternLibrary
from .remix_opportunity_finder import RemixOpportunityFinder
from .original_audio_scorer import OriginalAudioScorer
from .cross_content_audio_learner import CrossContentAudioLearner
from .security.secure_audio_intelligence import SecureAudioIntelligence

# Copyright Protection System (Checkpoint 3.3)
from .copyright_protection_system import (
    CopyrightProtectionSystem, 
    create_copyright_protection_system,
    create_and_initialize_copyright_system
)
from .copyright_fingerprinting_engine import (
    AudioFingerprintEngine, 
    AudioFingerprint, 
    CopyrightMatch
)
from .copyright_database_manager import (
    CopyrightDatabaseManager,
    MusicTrack,
    CopyrightRiskProfile
)
from .music_alternative_engine import (
    MusicAlternativeEngine,
    AlternativeRecommendation,
    MusicSimilarityScore
)
from .fair_use_analyzer import (
    FairUseAnalyzer,
    FairUseAnalysis,
    LegalComplianceReport
)
from .copyright_integration_api import (
    CopyrightIntegrationAPI,
    CopyrightAnalysisRequest,
    CopyrightAnalysisResponse
)

__all__ = [
    # Original Audio Intelligence
    'IntelligentAudioSystem',
    'MusicTrendDetector',
    'VoicePatternAnalyzer',
    'SoundEffectImpactAnalyzer',
    'SilenceOptimizer',
    'PlatformAudioPreferences',
    'AudioEnhancer',
    'TrendBasedMixer',
    'AudioEngagementPredictor',
    'AudioQualityAdapter',
    'TrendingAudioDetector',
    'SoundPatternLibrary',
    'RemixOpportunityFinder',
    'OriginalAudioScorer',
    'CrossContentAudioLearner',
    'SecureAudioIntelligence',
    
    # Copyright Protection System (Checkpoint 3.3)
    'CopyrightProtectionSystem',
    'create_copyright_protection_system',
    'create_and_initialize_copyright_system',
    'AudioFingerprintEngine',
    'AudioFingerprint',
    'CopyrightMatch',
    'CopyrightDatabaseManager',
    'MusicTrack',
    'CopyrightRiskProfile',
    'MusicAlternativeEngine',
    'AlternativeRecommendation',
    'MusicSimilarityScore',
    'FairUseAnalyzer',
    'FairUseAnalysis',
    'LegalComplianceReport',
    'CopyrightIntegrationAPI',
    'CopyrightAnalysisRequest',
    'CopyrightAnalysisResponse'
]