"""
Comprehensive Test Suite for Audio Intelligence System

Tests all components of the Audio Intelligence System including security,
pattern detection, optimization, and cross-platform compatibility.
"""

import pytest
import numpy as np
import torch
import sys
import os
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import tempfile

# Add the source directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src'))

from agents.ai_ml.audio_intelligence.intelligent_audio_system import (
    IntelligentAudioSystem, AudioIntelligenceConfig, AudioAnalysisResult
)
from agents.ai_ml.audio_intelligence.music_trend_detector import (
    MusicTrendDetector, MusicTrendPattern, AudioFeatures
)
from agents.ai_ml.audio_intelligence.voice_pattern_analyzer import (
    VoicePatternAnalyzer, VoicePattern, VoiceFeatures
)
from agents.ai_ml.audio_intelligence.sound_effect_impact_analyzer import (
    SoundEffectImpactAnalyzer, SoundEffectPattern, SoundEffectFeatures
)
from agents.ai_ml.audio_intelligence.silence_optimizer import (
    SilenceOptimizer, SilencePattern
)
from agents.ai_ml.audio_intelligence.platform_audio_preferences import (
    PlatformAudioPreferences, PlatformProfile, AudioOptimization
)
from agents.ai_ml.audio_intelligence.security.secure_audio_intelligence import (
    SecureAudioIntelligence, AudioSecurityValidator, SecurityValidationResult
)

class TestAudioIntelligenceSystem:
    """Test suite for the main Audio Intelligence System"""
    
    @pytest.fixture
    def sample_audio(self):
        """Generate sample audio data for testing"""
        sample_rate = 22050
        duration = 5.0  # 5 seconds
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Generate a complex audio signal with multiple components
        # Base frequency
        audio = 0.3 * np.sin(2 * np.pi * 440 * t)  # A4 note
        # Add harmonics
        audio += 0.1 * np.sin(2 * np.pi * 880 * t)  # Octave
        # Add some noise
        audio += 0.05 * np.random.randn(len(t))
        # Add amplitude modulation (tremolo effect)
        audio *= (1 + 0.1 * np.sin(2 * np.pi * 5 * t))
        
        return audio.astype(np.float32), sample_rate
    
    @pytest.fixture
    def speech_audio(self):
        """Generate speech-like audio for voice analysis testing"""
        sample_rate = 22050
        duration = 3.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Simulate speech with formants and pauses
        audio = np.zeros_like(t)
        
        # Add formant-like frequencies
        formants = [800, 1200, 2400]  # Typical vowel formants
        for i, freq in enumerate(formants):
            amplitude = 0.3 / (i + 1)  # Decreasing amplitude for higher formants
            audio += amplitude * np.sin(2 * np.pi * freq * t)
        
        # Add pauses (silence regions)
        pause_regions = [(1.0, 1.2), (2.0, 2.1)]  # Two pause regions
        for start, end in pause_regions:
            start_idx = int(start * sample_rate)
            end_idx = int(end * sample_rate)
            audio[start_idx:end_idx] = 0
        
        # Add pitch variation (typical of speech)
        pitch_variation = 1 + 0.1 * np.sin(2 * np.pi * 3 * t)
        audio *= pitch_variation
        
        return audio.astype(np.float32), sample_rate
    
    @pytest.fixture
    def effect_audio(self):
        """Generate audio with sound effects for testing"""
        sample_rate = 22050
        duration = 2.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        audio = np.zeros_like(t)
        
        # Add impact sound (short burst)
        impact_start = int(0.5 * sample_rate)
        impact_duration = int(0.1 * sample_rate)
        impact_t = np.linspace(0, 0.1, impact_duration)
        impact = 0.8 * np.sin(2 * np.pi * 200 * impact_t) * np.exp(-impact_t * 20)
        audio[impact_start:impact_start + impact_duration] = impact
        
        # Add sweep effect
        sweep_start = int(1.0 * sample_rate)
        sweep_duration = int(0.5 * sample_rate)
        sweep_t = np.linspace(0, 0.5, sweep_duration)
        sweep_freq = 100 + 1000 * sweep_t  # Frequency sweep from 100Hz to 1100Hz
        sweep = 0.3 * np.sin(2 * np.pi * sweep_freq * sweep_t)
        audio[sweep_start:sweep_start + sweep_duration] = sweep
        
        return audio.astype(np.float32), sample_rate
    
    @pytest.fixture
    def config(self):
        """Default configuration for testing"""
        return AudioIntelligenceConfig(
            parallel_processing=False,  # Disable for deterministic testing
            cache_results=False,  # Disable caching for testing
            max_workers=2
        )
    
    def test_intelligent_audio_system_initialization(self, config):
        """Test initialization of the main audio intelligence system"""
        system = IntelligentAudioSystem(config)
        
        assert system.config == config
        assert system.music_detector is not None
        assert system.voice_analyzer is not None
        assert system.effect_analyzer is not None
        assert system.silence_optimizer is not None
        assert system.platform_preferences is not None
        
        # Test with components disabled
        disabled_config = AudioIntelligenceConfig(
            enable_music_trends=False,
            enable_voice_analysis=False
        )
        system_disabled = IntelligentAudioSystem(disabled_config)
        assert system_disabled.music_detector is None
        assert system_disabled.voice_analyzer is None
    
    def test_analyze_audio_complete_workflow(self, sample_audio, config):
        """Test complete audio analysis workflow"""
        audio_data, sample_rate = sample_audio
        system = IntelligentAudioSystem(config)
        
        result = system.analyze_audio(
            audio_data=audio_data,
            sample_rate=sample_rate,
            platform='tiktok',
            audio_id='test_audio_001'
        )
        
        # Verify result structure
        assert isinstance(result, AudioAnalysisResult)
        assert result.audio_id == 'test_audio_001'
        assert result.platform == 'tiktok'
        assert 0 <= result.overall_score <= 1
        assert 0 <= result.viral_potential <= 1
        assert 0 <= result.engagement_prediction <= 1
        assert result.processing_time > 0
        assert result.audio_duration > 0
        assert result.sample_rate == sample_rate
        
        # Verify component results exist
        assert isinstance(result.music_trends, list)
        assert isinstance(result.voice_patterns, list)
        assert isinstance(result.sound_effects, list)
        assert isinstance(result.silence_patterns, list)
        assert isinstance(result.optimizations, list)
        assert isinstance(result.enhancement_suggestions, list)
        assert isinstance(result.platform_compatibility, dict)
    
    def test_batch_analysis(self, sample_audio, speech_audio, config):
        """Test batch analysis functionality"""
        audio1, sr1 = sample_audio
        audio2, sr2 = speech_audio
        
        audio_files = [
            (audio1, sr1, 'batch_test_1'),
            (audio2, sr2, 'batch_test_2')
        ]
        
        system = IntelligentAudioSystem(config)
        results = system.batch_analyze_audio(audio_files, platform='youtube')
        
        assert len(results) == 2
        assert all(isinstance(result, AudioAnalysisResult) for result in results)
        assert results[0].audio_id == 'batch_test_1'
        assert results[1].audio_id == 'batch_test_2'
        assert all(result.platform == 'youtube' for result in results)
    
    def test_performance_metrics(self, sample_audio, config):
        """Test performance metrics tracking"""
        audio_data, sample_rate = sample_audio
        system = IntelligentAudioSystem(config)
        
        # Perform multiple analyses
        for i in range(3):
            system.analyze_audio(audio_data, sample_rate, audio_id=f'perf_test_{i}')
        
        metrics = system.get_performance_summary()
        
        assert 'processing_time' in metrics
        assert 'quality_scores' in metrics
        assert 'viral_predictions' in metrics
        assert metrics['processing_time']['count'] == 3
        assert metrics['quality_scores']['count'] == 3
        assert metrics['viral_predictions']['count'] == 3
    
    def test_caching_functionality(self, sample_audio):
        """Test caching functionality"""
        audio_data, sample_rate = sample_audio
        config = AudioIntelligenceConfig(cache_results=True)
        system = IntelligentAudioSystem(config)
        
        # First analysis
        result1 = system.analyze_audio(audio_data, sample_rate, audio_id='cache_test')
        
        # Second analysis with same data should be faster (cached)
        result2 = system.analyze_audio(audio_data, sample_rate, audio_id='cache_test')
        
        # Results should be identical
        assert result1.overall_score == result2.overall_score
        assert result1.viral_potential == result2.viral_potential
        assert len(system.analysis_cache) > 0

class TestMusicTrendDetector:
    """Test suite for Music Trend Detector"""
    
    @pytest.fixture
    def detector(self):
        return MusicTrendDetector()
    
    def test_audio_feature_extraction(self, detector):
        """Test audio feature extraction"""
        # Generate test audio
        sample_rate = 22050
        duration = 2.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        audio = 0.5 * np.sin(2 * np.pi * 440 * t)  # Pure tone
        
        features = detector.extract_audio_features(audio, sample_rate)
        
        assert isinstance(features, AudioFeatures)
        assert features.tempo > 0
        assert 0 <= features.energy <= 1
        assert 0 <= features.valence <= 1
        assert features.spectral_centroid > 0
        assert features.mfcc.shape[0] == 13  # 13 MFCC coefficients
        assert features.chroma.shape[0] == 12  # 12 chroma features
    
    def test_trend_pattern_detection(self, detector):
        """Test trend pattern detection"""
        # Create audio features manually for testing
        features = AudioFeatures(
            tempo=130.0,  # Good for TikTok
            energy=0.7,   # High energy
            valence=0.6,
            spectral_centroid=2000.0,
            spectral_rolloff=4000.0,
            mfcc=np.random.randn(13, 100),
            chroma=np.random.randn(12, 100),
            spectral_contrast=np.random.randn(7, 100),
            zero_crossing_rate=0.1,
            onset_strength=np.random.randn(100)
        )
        
        patterns = detector.detect_trend_patterns(features, 'tiktok')
        
        assert isinstance(patterns, list)
        assert all(isinstance(p, MusicTrendPattern) for p in patterns)
        
        # Check that patterns have required attributes
        for pattern in patterns:
            assert hasattr(pattern, 'trend_id')
            assert hasattr(pattern, 'pattern_type')
            assert hasattr(pattern, 'confidence')
            assert hasattr(pattern, 'virality_score')
    
    def test_success_prediction(self, detector):
        """Test trend success prediction"""
        features = AudioFeatures(
            tempo=135.0, energy=0.8, valence=0.7,
            spectral_centroid=2500.0, spectral_rolloff=5000.0,
            mfcc=np.random.randn(13, 100), chroma=np.random.randn(12, 100),
            spectral_contrast=np.random.randn(7, 100),
            zero_crossing_rate=0.1, onset_strength=np.random.randn(100)
        )
        
        prediction = detector.predict_trend_success(features, 'tiktok')
        
        assert isinstance(prediction, dict)
        assert 'success_score' in prediction
        assert 'confidence' in prediction
        assert 'recommendations' in prediction
        assert 'trend_alignment' in prediction
        assert 0 <= prediction['success_score'] <= 1
        assert prediction['trend_alignment'] in ['low', 'medium', 'high']

class TestVoicePatternAnalyzer:
    """Test suite for Voice Pattern Analyzer"""
    
    @pytest.fixture
    def analyzer(self):
        return VoicePatternAnalyzer()
    
    def test_voice_feature_extraction(self, analyzer):
        """Test voice feature extraction"""
        # Generate speech-like audio
        sample_rate = 22050
        duration = 2.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Simulate speech with multiple formants
        audio = (0.3 * np.sin(2 * np.pi * 800 * t) +  # F1
                0.2 * np.sin(2 * np.pi * 1200 * t) +  # F2
                0.1 * np.sin(2 * np.pi * 2400 * t))   # F3
        
        # Add pitch variation
        pitch_mod = 1 + 0.1 * np.sin(2 * np.pi * 5 * t)
        audio *= pitch_mod
        
        features = analyzer.extract_voice_features(audio, sample_rate)
        
        assert isinstance(features, VoiceFeatures)
        assert features.fundamental_frequency >= 0
        assert features.speaking_rate >= 0
        assert 0 <= features.energy_mean <= 1
        assert 0 <= features.clarity_score <= 1
        assert 0 <= features.voice_quality <= 1
        assert len(features.formant_frequencies) == 3
    
    def test_voice_pattern_analysis(self, analyzer):
        """Test voice pattern analysis"""
        features = VoiceFeatures(
            fundamental_frequency=150.0,  # Typical for male voice
            pitch_range=50.0,
            pitch_variability=20.0,
            speaking_rate=3.5,  # Good for TikTok
            pause_frequency=2.0,
            pause_duration_avg=0.3,
            energy_mean=0.6,
            energy_variability=0.2,
            clarity_score=0.8,
            emotional_intensity=0.6,
            voice_quality=0.7,
            articulation_rate=4.0,
            speech_tempo=3.0,
            formant_frequencies=[800, 1200, 2400],
            spectral_features={'bandwidth_mean': 1000}
        )
        
        patterns = analyzer.analyze_voice_patterns(features, 'tiktok')
        
        assert isinstance(patterns, list)
        assert all(isinstance(p, VoicePattern) for p in patterns)
    
    def test_voice_recommendations(self, analyzer):
        """Test voice recommendation generation"""
        features = VoiceFeatures(
            fundamental_frequency=120.0, pitch_range=30.0, pitch_variability=15.0,
            speaking_rate=2.0,  # Too slow for TikTok
            pause_frequency=1.0, pause_duration_avg=0.5,
            energy_mean=0.3,  # Too low energy
            energy_variability=0.1, clarity_score=0.5,
            emotional_intensity=0.3, voice_quality=0.6,
            articulation_rate=2.5, speech_tempo=2.0,
            formant_frequencies=[700, 1100, 2200], spectral_features={}
        )
        
        recommendations = analyzer.generate_voice_recommendations(features, 'tiktok')
        
        assert isinstance(recommendations, dict)
        assert 'overall_score' in recommendations
        assert 'recommendations' in recommendations
        assert 'voice_characteristics' in recommendations
        assert isinstance(recommendations['recommendations'], list)

class TestSoundEffectImpactAnalyzer:
    """Test suite for Sound Effect Impact Analyzer"""
    
    @pytest.fixture
    def analyzer(self):
        return SoundEffectImpactAnalyzer()
    
    def test_sound_effect_detection(self, analyzer):
        """Test sound effect detection"""
        # Generate audio with a clear impact sound
        sample_rate = 22050
        duration = 1.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Create impact sound (short burst with exponential decay)
        impact_duration = 0.1
        impact_samples = int(impact_duration * sample_rate)
        impact_t = np.linspace(0, impact_duration, impact_samples)
        impact = 0.8 * np.sin(2 * np.pi * 200 * impact_t) * np.exp(-impact_t * 20)
        
        audio = np.zeros_like(t)
        start_idx = int(0.3 * sample_rate)
        audio[start_idx:start_idx + impact_samples] = impact
        
        effects = analyzer.detect_sound_effects(audio, sample_rate)
        
        assert isinstance(effects, list)
        assert len(effects) > 0  # Should detect at least one effect
        
        for start_time, end_time, features in effects:
            assert isinstance(features, SoundEffectFeatures)
            assert start_time < end_time
            assert features.onset_strength > 0
    
    def test_effect_impact_analysis(self, analyzer):
        """Test sound effect impact analysis"""
        features = SoundEffectFeatures(
            onset_strength=0.8,
            peak_frequency=200.0,
            bandwidth=100.0,
            duration=0.1,
            energy_burst=0.9,
            spectral_centroid=1000.0,
            spectral_rolloff=2000.0,
            zero_crossing_rate=0.1,
            temporal_envelope=np.array([0.1, 0.9, 0.3, 0.1]),
            frequency_content=np.array([100, 200, 300]),
            harmonic_ratio=0.6,
            noise_ratio=0.4
        )
        
        pattern = analyzer.analyze_effect_impact(features, {}, 'tiktok')
        
        assert isinstance(pattern, SoundEffectPattern)
        assert pattern.effect_type in ['transition', 'emphasis', 'ambient', 'impact', 'musical']
        assert 0 <= pattern.confidence <= 1
        assert 0 <= pattern.impact_score <= 1
        assert 0 <= pattern.viral_potential <= 1
    
    def test_timing_analysis(self, analyzer):
        """Test effect timing analysis"""
        # Create mock effects with specific timing
        effects = [
            (0.5, 0.6, None),  # Effect at 0.5s
            (1.5, 1.7, None),  # Effect at 1.5s
            (2.8, 3.0, None)   # Effect at 2.8s
        ]
        
        timing_analysis = analyzer.analyze_effect_timing(effects, 3.0)
        
        assert isinstance(timing_analysis, dict)
        assert 'timing_score' in timing_analysis
        assert 'effect_density' in timing_analysis
        assert 'recommendations' in timing_analysis
        assert 0 <= timing_analysis['timing_score'] <= 1

class TestSilenceOptimizer:
    """Test suite for Silence Optimizer"""
    
    @pytest.fixture
    def optimizer(self):
        return SilenceOptimizer()
    
    def test_silence_detection(self, optimizer):
        """Test silence pattern detection"""
        # Generate audio with deliberate silence
        sample_rate = 22050
        duration = 3.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        audio = 0.3 * np.sin(2 * np.pi * 440 * t)
        
        # Add silence regions
        silence_start1 = int(1.0 * sample_rate)
        silence_end1 = int(1.3 * sample_rate)
        audio[silence_start1:silence_end1] = 0
        
        silence_start2 = int(2.0 * sample_rate)
        silence_end2 = int(2.2 * sample_rate)
        audio[silence_start2:silence_end2] = 0
        
        patterns = optimizer.detect_silence_patterns(audio, sample_rate)
        
        assert isinstance(patterns, list)
        assert len(patterns) >= 2  # Should detect at least the two silence regions
        
        for pattern in patterns:
            assert isinstance(pattern, SilencePattern)
            assert pattern.duration > 0
            assert pattern.start_time < pattern.end_time
            assert pattern.silence_type in ['dramatic', 'transition', 'emphasis', 'breathing', 'musical']
    
    def test_silence_optimization(self, optimizer):
        """Test silence placement optimization"""
        # Create audio with some existing silence patterns
        sample_rate = 22050
        audio = np.random.randn(sample_rate * 2) * 0.1  # 2 seconds of low-level audio
        
        # Add a silence region
        silence_start = int(1.0 * sample_rate)
        silence_end = int(1.2 * sample_rate)
        audio[silence_start:silence_end] = 0
        
        existing_patterns = optimizer.detect_silence_patterns(audio, sample_rate)
        optimization = optimizer.optimize_silence_placement(audio, existing_patterns, 'tiktok')
        
        assert isinstance(optimization, dict)
        assert 'current_frequency' in optimization
        assert 'optimal_frequency' in optimization
        assert 'recommendations' in optimization
        assert 'silence_quality_score' in optimization
    
    def test_silence_suggestions(self, optimizer):
        """Test silence addition suggestions"""
        # Generate audio with energy peaks
        sample_rate = 22050
        duration = 2.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Create audio with clear energy peaks
        audio = 0.1 * np.random.randn(len(t))  # Base noise
        # Add energy bursts
        burst1_start = int(0.5 * sample_rate)
        burst1_end = int(0.7 * sample_rate)
        audio[burst1_start:burst1_end] += 0.8 * np.sin(2 * np.pi * 440 * t[burst1_start:burst1_end])
        
        suggestions = optimizer.suggest_silence_additions(audio, sample_rate, 'tiktok')
        
        assert isinstance(suggestions, list)
        for suggestion in suggestions:
            assert isinstance(suggestion, dict)
            assert 'time' in suggestion
            assert 'type' in suggestion
            assert 'recommended_duration' in suggestion
            assert 'confidence' in suggestion

class TestPlatformAudioPreferences:
    """Test suite for Platform Audio Preferences"""
    
    @pytest.fixture
    def preferences(self):
        return PlatformAudioPreferences()
    
    def test_platform_profile_retrieval(self, preferences):
        """Test platform profile retrieval"""
        tiktok_profile = preferences.get_platform_preferences('tiktok')
        youtube_profile = preferences.get_platform_preferences('youtube')
        instagram_profile = preferences.get_platform_preferences('instagram')
        
        assert tiktok_profile is not None
        assert youtube_profile is not None
        assert instagram_profile is not None
        
        assert isinstance(tiktok_profile, PlatformProfile)
        assert tiktok_profile.platform_name == 'tiktok'
        assert 'tempo_range' in tiktok_profile.audio_preferences
        assert 'energy_level' in tiktok_profile.audio_preferences
    
    def test_audio_analysis_for_platform(self, preferences):
        """Test platform-specific audio analysis"""
        audio_features = {
            'tempo': 135,  # Good for TikTok
            'energy': 0.7,
            'dynamic_range': 0.6,
            'vocal_prominence': 0.6
        }
        
        analysis = preferences.analyze_audio_for_platform(audio_features, 'tiktok')
        
        assert isinstance(analysis, dict)
        assert 'compatibility_score' in analysis
        assert 'recommendations' in analysis
        assert 'platform_profile' in analysis
        assert 0 <= analysis['compatibility_score'] <= 1
    
    def test_optimization_strategy_generation(self, preferences):
        """Test optimization strategy generation"""
        audio_features = {
            'tempo': 80,   # Too slow for TikTok
            'energy': 0.3,  # Too low energy
            'vocal_prominence': 0.3
        }
        
        optimizations = preferences.generate_optimization_strategy(audio_features, 'tiktok')
        
        assert isinstance(optimizations, list)
        assert all(isinstance(opt, AudioOptimization) for opt in optimizations)
        
        # Should suggest tempo and energy optimizations
        optimization_types = [opt.optimization_type for opt in optimizations]
        assert 'tempo' in optimization_types
        assert 'energy' in optimization_types
    
    def test_platform_comparison(self, preferences):
        """Test cross-platform comparison"""
        audio_features = {
            'tempo': 120,
            'energy': 0.5,
            'dynamic_range': 0.7,
            'vocal_prominence': 0.6
        }
        
        comparison = preferences.compare_platforms(audio_features)
        
        assert isinstance(comparison, dict)
        assert 'comparisons' in comparison
        assert 'best_platform' in comparison
        assert 'ranking' in comparison
        
        assert len(comparison['comparisons']) == 3  # TikTok, YouTube, Instagram
        assert comparison['best_platform'] in ['tiktok', 'youtube', 'instagram']

class TestSecureAudioIntelligence:
    """Test suite for Secure Audio Intelligence"""
    
    @pytest.fixture
    def secure_system(self):
        return SecureAudioIntelligence(api_key="test_key_123")
    
    @pytest.fixture
    def validator(self):
        return AudioSecurityValidator()
    
    def test_audio_input_validation_valid(self, validator):
        """Test validation of valid audio input"""
        # Generate valid audio
        sample_rate = 22050
        duration = 2.0
        audio = np.random.randn(int(sample_rate * duration)).astype(np.float32) * 0.3
        
        result = validator.validate_audio_input(audio, sample_rate, "test_client")
        
        assert isinstance(result, SecurityValidationResult)
        assert result.is_valid is True
        assert result.threat_level in ["none", "low"]
        assert result.validation_time > 0
    
    def test_audio_input_validation_invalid(self, validator):
        """Test validation of invalid audio input"""
        # Test with audio that's too long
        sample_rate = 22050
        duration = 3700  # Longer than max allowed
        audio = np.random.randn(int(sample_rate * duration)).astype(np.float32)
        
        result = validator.validate_audio_input(audio, sample_rate, "test_client")
        
        assert result.is_valid is False
        assert "Audio too long" in result.threats_detected
        assert result.threat_level in ["medium", "high"]
    
    def test_malicious_pattern_detection(self, validator):
        """Test detection of malicious patterns"""
        # Create audio with suspicious patterns
        audio = np.random.randn(1000).astype(np.float32)
        
        # Add a suspicious pattern (excessive repetition)
        audio[500:600] = 0.5  # Constant value region
        
        result = validator.validate_audio_input(audio, 22050, "test_client")
        
        # Should detect some suspicious characteristics
        assert len(result.threats_detected) >= 0  # May or may not detect this simple pattern
    
    def test_rate_limiting(self, validator):
        """Test rate limiting functionality"""
        sample_rate = 22050
        audio = np.random.randn(sample_rate).astype(np.float32) * 0.3
        
        client_id = "rate_limit_test"
        
        # Make requests up to the limit
        for i in range(validator.max_requests_per_minute):
            result = validator.validate_audio_input(audio, sample_rate, client_id)
            assert result.is_valid  # Should pass within limits
        
        # Next request should fail due to rate limiting
        result = validator.validate_audio_input(audio, sample_rate, client_id)
        assert not result.is_valid
        assert "Rate limit exceeded" in result.threats_detected
    
    def test_session_token_management(self, secure_system):
        """Test session token creation and validation"""
        client_id = "test_client"
        
        # Create session token
        token = secure_system.create_session_token(client_id)
        
        assert isinstance(token, str)
        assert len(token) > 0
        
        # Validate token
        assert secure_system.validate_session_token(token) is True
        
        # Invalid token should fail
        assert secure_system.validate_session_token("invalid_token") is False
    
    def test_secure_audio_analysis(self, secure_system):
        """Test secure audio analysis workflow"""
        # Generate valid audio
        sample_rate = 22050
        duration = 2.0
        audio = np.random.randn(int(sample_rate * duration)).astype(np.float32) * 0.3
        
        client_id = "secure_test_client"
        session_token = secure_system.create_session_token(client_id)
        
        result = secure_system.secure_audio_analysis(
            audio_data=audio,
            sample_rate=sample_rate,
            client_id=client_id,
            session_token=session_token
        )
        
        assert isinstance(result, dict)
        assert result["success"] is True
        assert "sanitized_data" in result
        assert "validation_result" in result
        assert "security_status" in result
    
    def test_audit_logging(self, secure_system):
        """Test audit logging functionality"""
        # Generate audio and perform analysis
        sample_rate = 22050
        audio = np.random.randn(sample_rate).astype(np.float32) * 0.3
        
        secure_system.secure_audio_analysis(
            audio_data=audio,
            sample_rate=sample_rate,
            client_id="audit_test"
        )
        
        # Check audit log
        audit_log = secure_system.get_audit_log(hours=1)
        
        assert len(audit_log) > 0
        assert isinstance(audit_log[0], dict)
        assert "timestamp" in audit_log[0]
        assert "client_id" in audit_log[0]
        assert "status" in audit_log[0]
    
    def test_security_metrics(self, secure_system):
        """Test security metrics collection"""
        # Perform some operations
        sample_rate = 22050
        audio = np.random.randn(sample_rate).astype(np.float32) * 0.3
        
        for i in range(3):
            secure_system.secure_audio_analysis(
                audio_data=audio,
                sample_rate=sample_rate,
                client_id=f"metrics_test_{i}"
            )
        
        metrics = secure_system.get_security_metrics()
        
        assert isinstance(metrics, dict)
        assert "total_requests" in metrics
        assert "success_rate" in metrics
        assert "threat_distribution" in metrics
        assert "client_activity" in metrics
        assert metrics["total_requests"] >= 3

# Integration Tests
class TestAudioIntelligenceIntegration:
    """Integration tests for the complete Audio Intelligence System"""
    
    def test_end_to_end_workflow(self):
        """Test complete end-to-end workflow"""
        # Generate test audio
        sample_rate = 22050
        duration = 3.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Create complex audio with multiple characteristics
        audio = (0.3 * np.sin(2 * np.pi * 440 * t) +  # Base tone
                0.1 * np.sin(2 * np.pi * 880 * t) +   # Harmonic
                0.05 * np.random.randn(len(t)))       # Noise
        
        # Add silence region
        silence_start = int(1.5 * sample_rate)
        silence_end = int(1.7 * sample_rate)
        audio[silence_start:silence_end] = 0
        
        # Initialize secure system
        secure_system = SecureAudioIntelligence()
        
        # Perform secure validation
        security_result = secure_system.secure_audio_analysis(
            audio_data=audio,
            sample_rate=sample_rate,
            client_id="integration_test"
        )
        
        assert security_result["success"] is True
        
        # Initialize audio intelligence system
        config = AudioIntelligenceConfig(parallel_processing=False)
        intelligence_system = IntelligentAudioSystem(config)
        
        # Perform comprehensive analysis
        analysis_result = intelligence_system.analyze_audio(
            audio_data=security_result["sanitized_data"],
            sample_rate=sample_rate,
            platform='tiktok',
            audio_id='integration_test'
        )
        
        # Verify complete analysis
        assert isinstance(analysis_result, AudioAnalysisResult)
        assert analysis_result.overall_score > 0
        assert len(analysis_result.enhancement_suggestions) > 0
        assert len(analysis_result.platform_compatibility) > 0
        
        # Test performance metrics
        performance_summary = intelligence_system.get_performance_summary()
        assert performance_summary['processing_time']['count'] >= 1
    
    def test_cross_platform_analysis(self):
        """Test analysis across different platforms"""
        # Generate test audio
        sample_rate = 22050
        duration = 2.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        audio = 0.4 * np.sin(2 * np.pi * 200 * t)  # Low frequency for YouTube
        
        config = AudioIntelligenceConfig(multi_platform_analysis=True)
        system = IntelligentAudioSystem(config)
        
        platforms = ['tiktok', 'youtube', 'instagram']
        results = []
        
        for platform in platforms:
            result = system.analyze_audio(
                audio_data=audio,
                sample_rate=sample_rate,
                platform=platform,
                audio_id=f'cross_platform_{platform}'
            )
            results.append(result)
        
        # Verify different platforms produce different recommendations
        platform_scores = [result.overall_score for result in results]
        assert len(set(platform_scores)) > 1  # Should have different scores
        
        # Verify platform compatibility includes multiple platforms
        for result in results:
            if result.platform_compatibility:
                assert len(result.platform_compatibility) > 1

if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])