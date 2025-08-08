"""
Intelligent Audio System - Main Orchestrator

Central orchestrator for the Audio Intelligence System that coordinates all audio analysis,
enhancement, and optimization components for maximum engagement and viral potential.
"""

import numpy as np
import torch
import librosa
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor
import time

from .music_trend_detector import MusicTrendDetector, MusicTrendPattern, AudioFeatures
from .voice_pattern_analyzer import VoicePatternAnalyzer, VoicePattern, VoiceFeatures
from .sound_effect_impact_analyzer import SoundEffectImpactAnalyzer, SoundEffectPattern
from .silence_optimizer import SilenceOptimizer, SilencePattern
from .platform_audio_preferences import PlatformAudioPreferences, AudioOptimization

logger = logging.getLogger(__name__)

@dataclass
class AudioAnalysisResult:
    """Comprehensive audio analysis result"""
    audio_id: str
    platform: str
    overall_score: float
    viral_potential: float
    engagement_prediction: float
    
    # Component results
    music_trends: List[MusicTrendPattern]
    voice_patterns: List[VoicePattern]
    sound_effects: List[SoundEffectPattern]
    silence_patterns: List[SilencePattern]
    
    # Recommendations
    optimizations: List[AudioOptimization]
    enhancement_suggestions: List[str]
    platform_compatibility: Dict[str, float]
    
    # Technical metrics
    audio_quality_score: float
    processing_time: float
    confidence_level: float
    
    # Metadata
    analyzed_at: datetime
    audio_duration: float
    sample_rate: int

@dataclass
class AudioIntelligenceConfig:
    """Configuration for audio intelligence processing"""
    enable_music_trends: bool = True
    enable_voice_analysis: bool = True
    enable_sound_effects: bool = True
    enable_silence_optimization: bool = True
    enable_platform_optimization: bool = True
    
    # Processing settings
    parallel_processing: bool = True
    max_workers: int = 4
    cache_results: bool = True
    
    # Quality settings
    min_confidence_threshold: float = 0.5
    quality_threshold: float = 0.6
    
    # Platform settings
    default_platform: str = 'tiktok'
    multi_platform_analysis: bool = True

class IntelligentAudioSystem:
    """Main orchestrator for audio intelligence processing"""
    
    def __init__(self, config: Optional[AudioIntelligenceConfig] = None):
        self.config = config or AudioIntelligenceConfig()
        
        # Initialize components
        self.music_detector = MusicTrendDetector() if self.config.enable_music_trends else None
        self.voice_analyzer = VoicePatternAnalyzer() if self.config.enable_voice_analysis else None
        self.effect_analyzer = SoundEffectImpactAnalyzer() if self.config.enable_sound_effects else None
        self.silence_optimizer = SilenceOptimizer() if self.config.enable_silence_optimization else None
        self.platform_preferences = PlatformAudioPreferences() if self.config.enable_platform_optimization else None
        
        # Caching and performance
        self.analysis_cache: Dict[str, AudioAnalysisResult] = {}
        self.performance_metrics: Dict[str, List[float]] = {
            'processing_time': [],
            'quality_scores': [],
            'viral_predictions': []
        }
        
        # Thread pool for parallel processing
        if self.config.parallel_processing:
            self.executor = ThreadPoolExecutor(max_workers=self.config.max_workers)
        else:
            self.executor = None
    
    def analyze_audio(self, audio_data: np.ndarray, 
                     sample_rate: int = 22050,
                     platform: str = None,
                     audio_id: str = None) -> AudioAnalysisResult:
        """Comprehensive audio analysis using all available components"""
        start_time = time.time()
        
        # Set defaults
        platform = platform or self.config.default_platform
        audio_id = audio_id or f"audio_{int(time.time())}"
        
        # Check cache
        cache_key = f"{audio_id}_{platform}_{hash(audio_data.tobytes())}"
        if self.config.cache_results and cache_key in self.analysis_cache:
            logger.info(f"Returning cached analysis for {audio_id}")
            return self.analysis_cache[cache_key]
        
        try:
            logger.info(f"Starting comprehensive audio analysis for {audio_id} (platform: {platform})")
            
            # Extract base audio features
            base_features = self._extract_base_features(audio_data, sample_rate)
            
            # Run parallel analysis if enabled
            if self.config.parallel_processing and self.executor:
                results = self._analyze_parallel(audio_data, sample_rate, platform, base_features)
            else:
                results = self._analyze_sequential(audio_data, sample_rate, platform, base_features)
            
            # Combine results
            analysis_result = self._combine_analysis_results(
                audio_id, platform, audio_data, sample_rate, results, start_time
            )
            
            # Cache result
            if self.config.cache_results:
                self.analysis_cache[cache_key] = analysis_result
            
            # Update performance metrics
            self._update_performance_metrics(analysis_result)
            
            logger.info(f"Completed audio analysis for {audio_id} in {analysis_result.processing_time:.2f}s")
            return analysis_result
            
        except Exception as e:
            logger.error(f"Error during audio analysis: {e}")
            raise
    
    def _extract_base_features(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        """Extract base audio features used by multiple components"""
        try:
            # Basic audio metrics
            duration = len(audio_data) / sample_rate
            energy = np.mean(librosa.feature.rms(y=audio_data)[0])
            
            # Spectral features
            spectral_centroid = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate)[0]
            
            # Tempo
            try:
                tempo, _ = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            except:
                tempo = 120.0  # Default tempo
            
            # Dynamic range
            dynamic_range = np.max(audio_data) - np.min(audio_data)
            
            return {
                'duration': duration,
                'energy': energy,
                'tempo': float(tempo),
                'spectral_centroid_mean': np.mean(spectral_centroid),
                'spectral_rolloff_mean': np.mean(spectral_rolloff),
                'dynamic_range': dynamic_range,
                'sample_rate': sample_rate
            }
            
        except Exception as e:
            logger.error(f"Error extracting base features: {e}")
            return {'duration': 0, 'energy': 0, 'tempo': 120, 'dynamic_range': 0}

    def _analyze_parallel(self, audio_data: np.ndarray, sample_rate: int, 
                         platform: str, base_features: Dict[str, Any]) -> Dict[str, Any]:
        """Run analysis components in parallel"""
        futures = {}
        
        # Submit tasks to thread pool
        if self.music_detector:
            futures['music'] = self.executor.submit(
                self._analyze_music_trends, audio_data, sample_rate, platform
            )
        
        if self.voice_analyzer:
            futures['voice'] = self.executor.submit(
                self._analyze_voice_patterns, audio_data, sample_rate, platform
            )
        
        if self.effect_analyzer:
            futures['effects'] = self.executor.submit(
                self._analyze_sound_effects, audio_data, sample_rate, platform
            )
        
        if self.silence_optimizer:
            futures['silence'] = self.executor.submit(
                self._analyze_silence_patterns, audio_data, sample_rate, platform
            )
        
        if self.platform_preferences:
            futures['platform'] = self.executor.submit(
                self._analyze_platform_compatibility, base_features, platform
            )
        
        # Collect results
        results = {}
        for component, future in futures.items():
            try:
                results[component] = future.result(timeout=30)  # 30 second timeout
            except Exception as e:
                logger.error(f"Error in {component} analysis: {e}")
                results[component] = self._get_default_result(component)
        
        return results
    
    def _analyze_sequential(self, audio_data: np.ndarray, sample_rate: int, 
                           platform: str, base_features: Dict[str, Any]) -> Dict[str, Any]:
        """Run analysis components sequentially"""
        results = {}
        
        # Music trends analysis
        if self.music_detector:
            try:
                results['music'] = self._analyze_music_trends(audio_data, sample_rate, platform)
            except Exception as e:
                logger.error(f"Music trends analysis error: {e}")
                results['music'] = self._get_default_result('music')
        
        # Voice pattern analysis
        if self.voice_analyzer:
            try:
                results['voice'] = self._analyze_voice_patterns(audio_data, sample_rate, platform)
            except Exception as e:
                logger.error(f"Voice pattern analysis error: {e}")
                results['voice'] = self._get_default_result('voice')
        
        # Sound effects analysis
        if self.effect_analyzer:
            try:
                results['effects'] = self._analyze_sound_effects(audio_data, sample_rate, platform)
            except Exception as e:
                logger.error(f"Sound effects analysis error: {e}")
                results['effects'] = self._get_default_result('effects')
        
        # Silence pattern analysis
        if self.silence_optimizer:
            try:
                results['silence'] = self._analyze_silence_patterns(audio_data, sample_rate, platform)
            except Exception as e:
                logger.error(f"Silence pattern analysis error: {e}")
                results['silence'] = self._get_default_result('silence')
        
        # Platform compatibility analysis
        if self.platform_preferences:
            try:
                results['platform'] = self._analyze_platform_compatibility(base_features, platform)
            except Exception as e:
                logger.error(f"Platform compatibility analysis error: {e}")
                results['platform'] = self._get_default_result('platform')
        
        return results
    
    def _get_default_result(self, component: str) -> Dict[str, Any]:
        """Get default result for failed component analysis"""
        defaults = {
            'music': {'features': None, 'patterns': [], 'prediction': {'success_score': 0.3}},
            'voice': {'features': None, 'patterns': [], 'recommendations': {'overall_score': 0.3}},
            'effects': {'detected_effects': [], 'patterns': [], 'timing_analysis': {'timing_score': 0.3}},
            'silence': {'patterns': [], 'optimization': {'silence_quality_score': 0.3}, 'suggestions': []},
            'platform': {'compatibility': {'compatibility_score': 0.3}, 'optimizations': [], 'comparison': {}}
        }
        return defaults.get(component, {})
    
    def _combine_analysis_results(self, audio_id: str, platform: str, audio_data: np.ndarray, 
                                 sample_rate: int, results: Dict[str, Any], start_time: float) -> AudioAnalysisResult:
        """Combine all analysis results into a comprehensive result"""
        processing_time = time.time() - start_time
        
        # Extract patterns from results
        music_trends = results.get('music', {}).get('patterns', [])
        voice_patterns = results.get('voice', {}).get('patterns', [])
        sound_effects = results.get('effects', {}).get('patterns', [])
        silence_patterns = results.get('silence', {}).get('patterns', [])
        
        # Extract optimizations
        optimizations = results.get('platform', {}).get('optimizations', [])
        
        # Calculate overall scores
        scores = []
        
        # Music trend score
        music_score = results.get('music', {}).get('prediction', {}).get('success_score', 0.3)
        scores.append(music_score)
        
        # Voice pattern score
        voice_score = results.get('voice', {}).get('recommendations', {}).get('overall_score', 0.3)
        scores.append(voice_score)
        
        # Sound effects score
        effect_score = results.get('effects', {}).get('timing_analysis', {}).get('timing_score', 0.3)
        scores.append(effect_score)
        
        # Silence optimization score
        silence_score = results.get('silence', {}).get('optimization', {}).get('silence_quality_score', 0.3)
        scores.append(silence_score)
        
        # Platform compatibility score
        platform_score = results.get('platform', {}).get('compatibility', {}).get('compatibility_score', 0.3)
        scores.append(platform_score)
        
        # Calculate weighted overall score
        overall_score = np.mean(scores)
        
        # Calculate viral potential (weighted toward trending and engagement factors)
        viral_weights = [0.3, 0.2, 0.2, 0.1, 0.2]  # music, voice, effects, silence, platform
        viral_potential = sum(score * weight for score, weight in zip(scores, viral_weights))
        
        # Engagement prediction (based on voice and music primarily)
        engagement_prediction = (voice_score * 0.4 + music_score * 0.4 + effect_score * 0.2)
        
        # Platform compatibility for multiple platforms
        platform_compatibility = {}
        comparison = results.get('platform', {}).get('comparison', {})
        if comparison and 'comparisons' in comparison:
            platform_compatibility = {
                platform: data.get('compatibility_score', 0.3)
                for platform, data in comparison['comparisons'].items()
            }
        else:
            platform_compatibility[platform] = platform_score
        
        return AudioAnalysisResult(
            audio_id=audio_id,
            platform=platform,
            overall_score=overall_score,
            viral_potential=viral_potential,
            engagement_prediction=engagement_prediction,
            music_trends=music_trends,
            voice_patterns=voice_patterns,
            sound_effects=sound_effects,
            silence_patterns=silence_patterns,
            optimizations=optimizations,
            enhancement_suggestions=[],
            platform_compatibility=platform_compatibility,
            audio_quality_score=0.5,
            processing_time=processing_time,
            confidence_level=0.5,
            analyzed_at=datetime.now(),
            audio_duration=len(audio_data) / sample_rate,
            sample_rate=sample_rate
        )
    
    def _analyze_music_trends(self, audio_data: np.ndarray, sample_rate: int, platform: str) -> Dict[str, Any]:
        """Analyze music trends using real audio analysis"""
        try:
            # Extract real audio features
            tempo, beats = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
            spectral_centroid = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)
            
            # Analyze musical characteristics
            energy = np.mean(librosa.feature.rms(y=audio_data))
            key_strength = np.mean(chroma, axis=1)
            dominant_key = np.argmax(key_strength)
            
            # Calculate music trend score based on real analysis
            tempo_score = min(1.0, tempo / 140.0) if 60 <= tempo <= 180 else 0.3
            energy_score = min(1.0, energy * 3)
            key_clarity = np.max(key_strength) / np.mean(key_strength) if np.mean(key_strength) > 0 else 0.5
            
            success_score = (tempo_score * 0.4 + energy_score * 0.4 + key_clarity * 0.2)
            
            # Identify patterns
            patterns = []
            if tempo > 120:
                patterns.append({'type': 'high_energy', 'confidence': tempo_score})
            if energy > 0.1:
                patterns.append({'type': 'dynamic_range', 'confidence': energy_score})
            if key_clarity > 1.5:
                patterns.append({'type': 'clear_melody', 'confidence': key_clarity})
            
            return {
                'features': {
                    'tempo': float(tempo),
                    'energy': float(energy),
                    'dominant_key': int(dominant_key),
                    'key_clarity': float(key_clarity),
                    'spectral_centroid_mean': float(np.mean(spectral_centroid))
                },
                'patterns': patterns,
                'prediction': {'success_score': float(success_score)}
            }
            
        except Exception as e:
            logger.error(f"Music trends analysis error: {e}")
            return {'features': None, 'patterns': [], 'prediction': {'success_score': 0.3}}
    
    def _analyze_voice_patterns(self, audio_data: np.ndarray, sample_rate: int, platform: str) -> Dict[str, Any]:
        """Analyze voice patterns using real audio analysis"""
        try:
            # Extract voice-specific features
            mfccs = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=13)
            zero_crossing_rate = librosa.feature.zero_crossing_rate(audio_data)
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate)
            
            # Voice characteristic analysis
            pitch = librosa.piptrack(y=audio_data, sr=sample_rate)
            pitch_values = pitch[0][pitch[0] > 0]
            
            # Calculate voice metrics
            voice_stability = 1.0 - np.std(mfccs[0]) / (np.mean(np.abs(mfccs[0])) + 1e-8)
            pitch_range = np.max(pitch_values) - np.min(pitch_values) if len(pitch_values) > 0 else 0
            voice_clarity = np.mean(zero_crossing_rate)
            
            # Voice pattern scoring
            stability_score = max(0.0, min(1.0, voice_stability))
            range_score = min(1.0, pitch_range / 200.0) if pitch_range > 0 else 0.3
            clarity_score = max(0.0, min(1.0, 1.0 - voice_clarity))
            
            overall_score = (stability_score * 0.4 + range_score * 0.3 + clarity_score * 0.3)
            
            # Identify voice patterns
            patterns = []
            if stability_score > 0.7:
                patterns.append({'type': 'stable_voice', 'confidence': stability_score})
            if range_score > 0.6:
                patterns.append({'type': 'dynamic_pitch', 'confidence': range_score})
            if clarity_score > 0.6:
                patterns.append({'type': 'clear_speech', 'confidence': clarity_score})
            
            return {
                'features': {
                    'voice_stability': float(voice_stability),
                    'pitch_range': float(pitch_range),
                    'voice_clarity': float(voice_clarity),
                    'mfcc_mean': float(np.mean(mfccs)),
                    'spectral_rolloff_mean': float(np.mean(spectral_rolloff))
                },
                'patterns': patterns,
                'recommendations': {'overall_score': float(overall_score)}
            }
            
        except Exception as e:
            logger.error(f"Voice patterns analysis error: {e}")
            return {'features': None, 'patterns': [], 'recommendations': {'overall_score': 0.3}}
    
    def _analyze_sound_effects(self, audio_data: np.ndarray, sample_rate: int, platform: str) -> Dict[str, Any]:
        """Analyze sound effects using real audio analysis"""
        try:
            # Detect transients and percussive elements
            onset_frames = librosa.onset.onset_detect(y=audio_data, sr=sample_rate)
            onset_times = librosa.onset.onset_to_time(onset_frames, sr=sample_rate)
            
            # Analyze frequency content
            stft = librosa.stft(audio_data)
            spectral_contrast = librosa.feature.spectral_contrast(S=np.abs(stft), sr=sample_rate)
            
            # Detect sound effect characteristics
            onset_density = len(onset_times) / (len(audio_data) / sample_rate)
            high_freq_energy = np.mean(spectral_contrast[-2:])  # High frequency bands
            dynamic_range = np.max(audio_data) - np.min(audio_data)
            
            # Score sound effects
            density_score = min(1.0, onset_density / 5.0)  # Normalize to typical range
            freq_score = min(1.0, high_freq_energy / 10.0)
            dynamics_score = min(1.0, dynamic_range * 2)
            
            timing_score = (density_score * 0.4 + freq_score * 0.3 + dynamics_score * 0.3)
            
            # Identify detected effects
            detected_effects = []
            if onset_density > 2.0:
                detected_effects.append({'type': 'percussive', 'confidence': density_score})
            if high_freq_energy > 5.0:
                detected_effects.append({'type': 'bright', 'confidence': freq_score})
            if dynamic_range > 0.5:
                detected_effects.append({'type': 'dynamic', 'confidence': dynamics_score})
            
            patterns = [{'type': 'onset_pattern', 'density': onset_density, 'timing': onset_times.tolist()[:10]}]
            
            return {
                'detected_effects': detected_effects,
                'patterns': patterns,
                'timing_analysis': {
                    'timing_score': float(timing_score),
                    'onset_density': float(onset_density),
                    'high_freq_energy': float(high_freq_energy),
                    'dynamic_range': float(dynamic_range)
                }
            }
            
        except Exception as e:
            logger.error(f"Sound effects analysis error: {e}")
            return {'detected_effects': [], 'patterns': [], 'timing_analysis': {'timing_score': 0.3}}
    
    def _analyze_silence_patterns(self, audio_data: np.ndarray, sample_rate: int, platform: str) -> Dict[str, Any]:
        """Analyze silence patterns using real audio analysis"""
        try:
            # Detect silence regions
            rms_energy = librosa.feature.rms(y=audio_data)[0]
            silence_threshold = np.percentile(rms_energy, 10)  # Bottom 10% as silence
            
            # Find silence segments
            silence_mask = rms_energy < silence_threshold
            silence_segments = []
            
            in_silence = False
            start_frame = 0
            
            for i, is_silent in enumerate(silence_mask):
                if is_silent and not in_silence:
                    start_frame = i
                    in_silence = True
                elif not is_silent and in_silence:
                    duration = (i - start_frame) * 512 / sample_rate  # Hop length = 512
                    silence_segments.append({
                        'start': start_frame * 512 / sample_rate,
                        'duration': duration,
                        'confidence': 1.0 - (rms_energy[start_frame:i].mean() / silence_threshold)
                    })
                    in_silence = False
            
            # Analyze silence quality
            total_silence = sum(seg['duration'] for seg in silence_segments)
            silence_ratio = total_silence / (len(audio_data) / sample_rate)
            avg_silence_duration = np.mean([seg['duration'] for seg in silence_segments]) if silence_segments else 0
            
            # Score silence quality (good pacing, not too much/little silence)
            optimal_silence_ratio = 0.1  # 10% silence is optimal
            ratio_score = 1.0 - abs(silence_ratio - optimal_silence_ratio) / optimal_silence_ratio
            
            silence_quality_score = max(0.0, min(1.0, ratio_score))
            
            suggestions = []
            if silence_ratio > 0.2:
                suggestions.append("Consider reducing silence for better engagement")
            elif silence_ratio < 0.05:
                suggestions.append("Add strategic pauses for better pacing")
            
            return {
                'patterns': silence_segments[:10],  # Return top 10 segments
                'optimization': {
                    'silence_quality_score': float(silence_quality_score),
                    'total_silence_ratio': float(silence_ratio),
                    'average_silence_duration': float(avg_silence_duration)
                },
                'suggestions': suggestions
            }
            
        except Exception as e:
            logger.error(f"Silence patterns analysis error: {e}")
            return {'patterns': [], 'optimization': {'silence_quality_score': 0.3}, 'suggestions': []}
    
    def _analyze_platform_compatibility(self, base_features: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """Analyze platform compatibility using real feature analysis"""
        try:
            # Platform-specific optimal ranges
            platform_specs = {
                'tiktok': {'tempo_range': (120, 140), 'duration_range': (15, 60), 'energy_min': 0.3},
                'instagram': {'tempo_range': (100, 130), 'duration_range': (15, 90), 'energy_min': 0.2},
                'youtube': {'tempo_range': (80, 150), 'duration_range': (60, 600), 'energy_min': 0.1},
                'twitter': {'tempo_range': (110, 140), 'duration_range': (10, 30), 'energy_min': 0.4}
            }
            
            specs = platform_specs.get(platform, platform_specs['tiktok'])
            
            # Calculate compatibility scores
            tempo = base_features.get('tempo', 120)
            duration = base_features.get('duration', 30)
            energy = base_features.get('energy', 0.3)
            
            # Tempo compatibility
            tempo_score = 1.0 if specs['tempo_range'][0] <= tempo <= specs['tempo_range'][1] else 0.5
            
            # Duration compatibility  
            duration_score = 1.0 if specs['duration_range'][0] <= duration <= specs['duration_range'][1] else 0.6
            
            # Energy compatibility
            energy_score = 1.0 if energy >= specs['energy_min'] else energy / specs['energy_min']
            
            compatibility_score = (tempo_score * 0.4 + duration_score * 0.3 + energy_score * 0.3)
            
            # Generate optimizations
            optimizations = []
            if tempo_score < 1.0:
                optimizations.append({
                    'type': 'tempo_adjustment',
                    'suggestion': f"Adjust tempo to {specs['tempo_range'][0]}-{specs['tempo_range'][1]} BPM for {platform}",
                    'priority': 'medium'
                })
            
            if duration_score < 1.0:
                optimizations.append({
                    'type': 'duration_adjustment', 
                    'suggestion': f"Optimize duration to {specs['duration_range'][0]}-{specs['duration_range'][1]}s for {platform}",
                    'priority': 'high'
                })
            
            # Cross-platform comparison
            comparison = {}
            for plat, plat_specs in platform_specs.items():
                plat_tempo_score = 1.0 if plat_specs['tempo_range'][0] <= tempo <= plat_specs['tempo_range'][1] else 0.5
                plat_duration_score = 1.0 if plat_specs['duration_range'][0] <= duration <= plat_specs['duration_range'][1] else 0.6
                plat_energy_score = 1.0 if energy >= plat_specs['energy_min'] else energy / plat_specs['energy_min']
                plat_score = (plat_tempo_score * 0.4 + plat_duration_score * 0.3 + plat_energy_score * 0.3)
                
                comparison[plat] = {
                    'compatibility_score': float(plat_score),
                    'tempo_score': float(plat_tempo_score),
                    'duration_score': float(plat_duration_score),
                    'energy_score': float(plat_energy_score)
                }
            
            return {
                'compatibility': {
                    'compatibility_score': float(compatibility_score),
                    'tempo_score': float(tempo_score),
                    'duration_score': float(duration_score),
                    'energy_score': float(energy_score)
                },
                'optimizations': optimizations,
                'comparison': {'comparisons': comparison}
            }
            
        except Exception as e:
            logger.error(f"Platform compatibility analysis error: {e}")
            return {'compatibility': {'compatibility_score': 0.3}, 'optimizations': [], 'comparison': {}}
    
    def _update_performance_metrics(self, result: AudioAnalysisResult) -> None:
        """Update performance tracking metrics"""
        self.performance_metrics['processing_time'].append(result.processing_time)
        self.performance_metrics['quality_scores'].append(result.audio_quality_score)
        self.performance_metrics['viral_predictions'].append(result.viral_potential)
        
        # Keep only recent metrics (last 100 analyses)
        for metric_list in self.performance_metrics.values():
            if len(metric_list) > 100:
                metric_list.pop(0)
    
    def shutdown(self) -> None:
        """Shutdown the audio intelligence system"""
        if self.executor:
            self.executor.shutdown(wait=True)
        logger.info("Audio Intelligence System shutdown complete")