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
                         platform: str, base_features: Dict[str, Any]) -> Dict[str, Any]:\n        \"\"\"Run analysis components in parallel\"\"\"\n        futures = {}\n        \n        # Submit tasks to thread pool\n        if self.music_detector:\n            futures['music'] = self.executor.submit(\n                self._analyze_music_trends, audio_data, sample_rate, platform\n            )\n        \n        if self.voice_analyzer:\n            futures['voice'] = self.executor.submit(\n                self._analyze_voice_patterns, audio_data, sample_rate, platform\n            )\n        \n        if self.effect_analyzer:\n            futures['effects'] = self.executor.submit(\n                self._analyze_sound_effects, audio_data, sample_rate, platform\n            )\n        \n        if self.silence_optimizer:\n            futures['silence'] = self.executor.submit(\n                self._analyze_silence_patterns, audio_data, sample_rate, platform\n            )\n        \n        if self.platform_preferences:\n            futures['platform'] = self.executor.submit(\n                self._analyze_platform_compatibility, base_features, platform\n            )\n        \n        # Collect results\n        results = {}\n        for component, future in futures.items():\n            try:\n                results[component] = future.result(timeout=30)  # 30 second timeout\n            except Exception as e:\n                logger.error(f\"Error in {component} analysis: {e}\")\n                results[component] = self._get_default_result(component)\n        \n        return results\n    \n    def _analyze_sequential(self, audio_data: np.ndarray, sample_rate: int, \n                           platform: str, base_features: Dict[str, Any]) -> Dict[str, Any]:\n        \"\"\"Run analysis components sequentially\"\"\"\n        results = {}\n        \n        # Music trends analysis\n        if self.music_detector:\n            try:\n                results['music'] = self._analyze_music_trends(audio_data, sample_rate, platform)\n            except Exception as e:\n                logger.error(f\"Music trends analysis error: {e}\")\n                results['music'] = self._get_default_result('music')\n        \n        # Voice pattern analysis\n        if self.voice_analyzer:\n            try:\n                results['voice'] = self._analyze_voice_patterns(audio_data, sample_rate, platform)\n            except Exception as e:\n                logger.error(f\"Voice pattern analysis error: {e}\")\n                results['voice'] = self._get_default_result('voice')\n        \n        # Sound effects analysis\n        if self.effect_analyzer:\n            try:\n                results['effects'] = self._analyze_sound_effects(audio_data, sample_rate, platform)\n            except Exception as e:\n                logger.error(f\"Sound effects analysis error: {e}\")\n                results['effects'] = self._get_default_result('effects')\n        \n        # Silence pattern analysis\n        if self.silence_optimizer:\n            try:\n                results['silence'] = self._analyze_silence_patterns(audio_data, sample_rate, platform)\n            except Exception as e:\n                logger.error(f\"Silence pattern analysis error: {e}\")\n                results['silence'] = self._get_default_result('silence')\n        \n        # Platform compatibility analysis\n        if self.platform_preferences:\n            try:\n                results['platform'] = self._analyze_platform_compatibility(base_features, platform)\n            except Exception as e:\n                logger.error(f\"Platform compatibility analysis error: {e}\")\n                results['platform'] = self._get_default_result('platform')\n        \n        return results\n    \n    def _analyze_music_trends(self, audio_data: np.ndarray, sample_rate: int, platform: str) -> Dict[str, Any]:\n        \"\"\"Analyze music trends\"\"\"\n        audio_features = self.music_detector.extract_audio_features(audio_data, sample_rate)\n        patterns = self.music_detector.detect_trend_patterns(audio_features, platform)\n        prediction = self.music_detector.predict_trend_success(audio_features, platform)\n        \n        return {\n            'features': audio_features,\n            'patterns': patterns,\n            'prediction': prediction\n        }\n    \n    def _analyze_voice_patterns(self, audio_data: np.ndarray, sample_rate: int, platform: str) -> Dict[str, Any]:\n        \"\"\"Analyze voice patterns\"\"\"\n        voice_features = self.voice_analyzer.extract_voice_features(audio_data, sample_rate)\n        patterns = self.voice_analyzer.analyze_voice_patterns(voice_features, platform)\n        recommendations = self.voice_analyzer.generate_voice_recommendations(voice_features, platform)\n        \n        return {\n            'features': voice_features,\n            'patterns': patterns,\n            'recommendations': recommendations\n        }\n    \n    def _analyze_sound_effects(self, audio_data: np.ndarray, sample_rate: int, platform: str) -> Dict[str, Any]:\n        \"\"\"Analyze sound effects\"\"\"\n        detected_effects = self.effect_analyzer.detect_sound_effects(audio_data, sample_rate)\n        \n        effect_patterns = []\n        for start_time, end_time, features in detected_effects:\n            pattern = self.effect_analyzer.analyze_effect_impact(features, {}, platform)\n            effect_patterns.append(pattern)\n        \n        timing_analysis = self.effect_analyzer.analyze_effect_timing(\n            detected_effects, len(audio_data) / sample_rate\n        )\n        \n        return {\n            'detected_effects': detected_effects,\n            'patterns': effect_patterns,\n            'timing_analysis': timing_analysis\n        }\n    \n    def _analyze_silence_patterns(self, audio_data: np.ndarray, sample_rate: int, platform: str) -> Dict[str, Any]:\n        \"\"\"Analyze silence patterns\"\"\"\n        patterns = self.silence_optimizer.detect_silence_patterns(audio_data, sample_rate)\n        optimization = self.silence_optimizer.optimize_silence_placement(audio_data, patterns, platform)\n        suggestions = self.silence_optimizer.suggest_silence_additions(audio_data, sample_rate, platform)\n        \n        return {\n            'patterns': patterns,\n            'optimization': optimization,\n            'suggestions': suggestions\n        }\n    \n    def _analyze_platform_compatibility(self, base_features: Dict[str, Any], platform: str) -> Dict[str, Any]:\n        \"\"\"Analyze platform compatibility\"\"\"\n        compatibility = self.platform_preferences.analyze_audio_for_platform(base_features, platform)\n        optimizations = self.platform_preferences.generate_optimization_strategy(base_features, platform)\n        \n        # Multi-platform comparison if enabled\n        if self.config.multi_platform_analysis:\n            comparison = self.platform_preferences.compare_platforms(base_features)\n        else:\n            comparison = {}\n        \n        return {\n            'compatibility': compatibility,\n            'optimizations': optimizations,\n            'comparison': comparison\n        }\n    \n    def _get_default_result(self, component: str) -> Dict[str, Any]:\n        \"\"\"Get default result for failed component analysis\"\"\"\n        defaults = {\n            'music': {'features': None, 'patterns': [], 'prediction': {'success_score': 0.3}},\n            'voice': {'features': None, 'patterns': [], 'recommendations': {'overall_score': 0.3}},\n            'effects': {'detected_effects': [], 'patterns': [], 'timing_analysis': {'timing_score': 0.3}},\n            'silence': {'patterns': [], 'optimization': {'silence_quality_score': 0.3}, 'suggestions': []},\n            'platform': {'compatibility': {'compatibility_score': 0.3}, 'optimizations': [], 'comparison': {}}\n        }\n        return defaults.get(component, {})\n    \n    def _combine_analysis_results(self, audio_id: str, platform: str, audio_data: np.ndarray, \n                                 sample_rate: int, results: Dict[str, Any], start_time: float) -> AudioAnalysisResult:\n        \"\"\"Combine all analysis results into a comprehensive result\"\"\"\n        processing_time = time.time() - start_time\n        \n        # Extract patterns from results\n        music_trends = results.get('music', {}).get('patterns', [])\n        voice_patterns = results.get('voice', {}).get('patterns', [])\n        sound_effects = results.get('effects', {}).get('patterns', [])\n        silence_patterns = results.get('silence', {}).get('patterns', [])\n        \n        # Extract optimizations\n        optimizations = results.get('platform', {}).get('optimizations', [])\n        \n        # Calculate overall scores\n        scores = []\n        \n        # Music trend score\n        music_score = results.get('music', {}).get('prediction', {}).get('success_score', 0.3)\n        scores.append(music_score)\n        \n        # Voice pattern score\n        voice_score = results.get('voice', {}).get('recommendations', {}).get('overall_score', 0.3)\n        scores.append(voice_score)\n        \n        # Sound effects score\n        effect_score = results.get('effects', {}).get('timing_analysis', {}).get('timing_score', 0.3)\n        scores.append(effect_score)\n        \n        # Silence optimization score\n        silence_score = results.get('silence', {}).get('optimization', {}).get('silence_quality_score', 0.3)\n        scores.append(silence_score)\n        \n        # Platform compatibility score\n        platform_score = results.get('platform', {}).get('compatibility', {}).get('compatibility_score', 0.3)\n        scores.append(platform_score)\n        \n        # Calculate weighted overall score\n        overall_score = np.mean(scores)\n        \n        # Calculate viral potential (weighted toward trending and engagement factors)\n        viral_weights = [0.3, 0.2, 0.2, 0.1, 0.2]  # music, voice, effects, silence, platform\n        viral_potential = sum(score * weight for score, weight in zip(scores, viral_weights))\n        \n        # Engagement prediction (based on voice and music primarily)\n        engagement_prediction = (voice_score * 0.4 + music_score * 0.4 + effect_score * 0.2)\n        \n        # Platform compatibility for multiple platforms\n        platform_compatibility = {}\n        comparison = results.get('platform', {}).get('comparison', {})\n        if comparison and 'comparisons' in comparison:\n            platform_compatibility = {\n                platform: data.get('compatibility_score', 0.3)\n                for platform, data in comparison['comparisons'].items()\n            }\n        else:\n            platform_compatibility[platform] = platform_score\n        \n        # Generate enhancement suggestions\n        enhancement_suggestions = []\n        \n        # Add music recommendations\n        music_pred = results.get('music', {}).get('prediction', {})\n        if 'recommendations' in music_pred:\n            enhancement_suggestions.extend(music_pred['recommendations'])\n        \n        # Add voice recommendations\n        voice_rec = results.get('voice', {}).get('recommendations', {})\n        if 'recommendations' in voice_rec:\n            enhancement_suggestions.extend(voice_rec['recommendations'])\n        \n        # Add platform recommendations\n        platform_comp = results.get('platform', {}).get('compatibility', {})\n        if 'recommendations' in platform_comp:\n            enhancement_suggestions.extend(platform_comp['recommendations'][:3])  # Limit to top 3\n        \n        # Audio quality score (based on technical metrics)\n        audio_quality_score = self._calculate_audio_quality_score(audio_data, sample_rate)\n        \n        # Confidence level (based on analysis completeness and quality)\n        confidence_level = self._calculate_confidence_level(results, audio_quality_score)\n        \n        return AudioAnalysisResult(\n            audio_id=audio_id,\n            platform=platform,\n            overall_score=overall_score,\n            viral_potential=viral_potential,\n            engagement_prediction=engagement_prediction,\n            music_trends=music_trends,\n            voice_patterns=voice_patterns,\n            sound_effects=sound_effects,\n            silence_patterns=silence_patterns,\n            optimizations=optimizations,\n            enhancement_suggestions=enhancement_suggestions,\n            platform_compatibility=platform_compatibility,\n            audio_quality_score=audio_quality_score,\n            processing_time=processing_time,\n            confidence_level=confidence_level,\n            analyzed_at=datetime.now(),\n            audio_duration=len(audio_data) / sample_rate,\n            sample_rate=sample_rate\n        )\n    \n    def _calculate_audio_quality_score(self, audio_data: np.ndarray, sample_rate: int) -> float:\n        \"\"\"Calculate technical audio quality score\"\"\"\n        try:\n            # Signal-to-noise ratio estimation\n            energy = librosa.feature.rms(y=audio_data)[0]\n            snr_estimate = np.mean(energy) / (np.std(energy) + 1e-8)\n            snr_score = min(1.0, snr_estimate / 10.0)\n            \n            # Dynamic range\n            dynamic_range = np.max(audio_data) - np.min(audio_data)\n            dr_score = min(1.0, dynamic_range / 0.5)  # Normalize to reasonable range\n            \n            # Clipping detection\n            clipping_ratio = np.sum(np.abs(audio_data) > 0.95) / len(audio_data)\n            clipping_score = max(0.0, 1.0 - clipping_ratio * 10)\n            \n            # Spectral quality\n            spectral_centroid = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)[0]\n            spectral_score = min(1.0, np.mean(spectral_centroid) / 4000.0)\n            \n            # Overall quality score\n            quality_score = (snr_score * 0.3 + dr_score * 0.3 + clipping_score * 0.2 + spectral_score * 0.2)\n            \n            return quality_score\n            \n        except Exception as e:\n            logger.error(f\"Error calculating audio quality score: {e}\")\n            return 0.5\n    \n    def _calculate_confidence_level(self, results: Dict[str, Any], quality_score: float) -> float:\n        \"\"\"Calculate confidence level of the analysis\"\"\"\n        confidence_factors = []\n        \n        # Audio quality contributes to confidence\n        confidence_factors.append(quality_score)\n        \n        # Number of successful analyses\n        successful_analyses = sum(1 for result in results.values() if result)\n        total_analyses = len(results)\n        analysis_completeness = successful_analyses / total_analyses if total_analyses > 0 else 0\n        confidence_factors.append(analysis_completeness)\n        \n        # Pattern detection confidence\n        pattern_counts = [\n            len(results.get('music', {}).get('patterns', [])),\n            len(results.get('voice', {}).get('patterns', [])),\n            len(results.get('effects', {}).get('patterns', [])),\n            len(results.get('silence', {}).get('patterns', []))\n        ]\n        \n        pattern_confidence = min(1.0, sum(pattern_counts) / 10.0)  # Normalize\n        confidence_factors.append(pattern_confidence)\n        \n        return np.mean(confidence_factors)\n    \n    def _update_performance_metrics(self, result: AudioAnalysisResult) -> None:\n        \"\"\"Update performance tracking metrics\"\"\"\n        self.performance_metrics['processing_time'].append(result.processing_time)\n        self.performance_metrics['quality_scores'].append(result.audio_quality_score)\n        self.performance_metrics['viral_predictions'].append(result.viral_potential)\n        \n        # Keep only recent metrics (last 100 analyses)\n        for metric_list in self.performance_metrics.values():\n            if len(metric_list) > 100:\n                metric_list.pop(0)\n    \n    def get_performance_summary(self) -> Dict[str, Any]:\n        \"\"\"Get performance summary statistics\"\"\"\n        summary = {}\n        \n        for metric_name, values in self.performance_metrics.items():\n            if values:\n                summary[metric_name] = {\n                    'mean': np.mean(values),\n                    'std': np.std(values),\n                    'min': np.min(values),\n                    'max': np.max(values),\n                    'count': len(values)\n                }\n            else:\n                summary[metric_name] = {'count': 0}\n        \n        return summary\n    \n    def batch_analyze_audio(self, audio_files: List[Tuple[np.ndarray, int, str]], \n                           platform: str = None) -> List[AudioAnalysisResult]:\n        \"\"\"Analyze multiple audio files in batch\"\"\"\n        results = []\n        \n        for i, (audio_data, sample_rate, audio_id) in enumerate(audio_files):\n            try:\n                result = self.analyze_audio(audio_data, sample_rate, platform, audio_id)\n                results.append(result)\n                logger.info(f\"Completed batch analysis {i+1}/{len(audio_files)}\")\n            except Exception as e:\n                logger.error(f\"Error analyzing audio {audio_id}: {e}\")\n                # Continue with next file\n        \n        return results\n    \n    def shutdown(self) -> None:\n        \"\"\"Shutdown the audio intelligence system\"\"\"\n        if self.executor:\n            self.executor.shutdown(wait=True)\n        logger.info(\"Audio Intelligence System shutdown complete\")\n    \n    def __enter__(self):\n        return self\n    \n    def __exit__(self, exc_type, exc_val, exc_tb):\n        self.shutdown()