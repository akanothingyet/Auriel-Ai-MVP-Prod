"""
Trend-Based Mixer - Audio Intelligence System

Intelligent audio mixing that incorporates current trends and viral patterns.
Automatically adjusts mixing parameters based on trending audio characteristics.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
import json
from collections import defaultdict

logger = logging.getLogger(__name__)

@dataclass
class TrendingMixCharacteristics:
    """Characteristics of trending audio mixes"""
    trend_id: str
    platform: str
    mix_parameters: Dict[str, float]
    viral_score: float
    engagement_metrics: Dict[str, float]
    temporal_characteristics: Dict[str, Any]
    frequency_profile: Dict[str, float]
    discovered_at: datetime
    popularity_decay: float
    usage_count: int

@dataclass
class MixingResult:
    """Result of trend-based mixing"""
    mixed_audio: np.ndarray
    applied_trends: List[str]
    mix_parameters: Dict[str, float]
    trend_alignment_score: float
    viral_potential: float
    processing_time: float
    mixing_confidence: float
    trend_explanations: List[str]

class TrendAnalysisModel(nn.Module):
    """Neural network for trend analysis in audio mixing"""
    
    def __init__(self, input_size: int = 64, hidden_size: int = 128):
        super().__init__()
        
        self.trend_encoder = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.viral_predictor = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        self.mix_parameter_predictor = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 12),  # 12 mixing parameters
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        encoded = self.trend_encoder(x)
        viral_score = self.viral_predictor(encoded)
        mix_params = self.mix_parameter_predictor(encoded)
        return viral_score, mix_params

class TrendBasedMixer:
    """Intelligent audio mixer using trending patterns"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = TrendAnalysisModel()
        self.trending_characteristics: Dict[str, TrendingMixCharacteristics] = {}
        self.trend_history: List[Dict[str, Any]] = []
        self.platform_trends = {
            'tiktok': defaultdict(list),
            'youtube': defaultdict(list),
            'instagram': defaultdict(list)
        }
        
        # Initialize with some default trending characteristics
        self._initialize_default_trends()
        
        if model_path:
            self.load_model(model_path)
    
    def _initialize_default_trends(self):
        """Initialize with current known trending characteristics"""
        default_trends = {
            'tiktok_hype_build': TrendingMixCharacteristics(
                trend_id='tiktok_hype_build',
                platform='tiktok',
                mix_parameters={
                    'bass_boost': 0.8,
                    'mid_cut': 0.3,
                    'high_boost': 0.7,
                    'compression_ratio': 4.0,
                    'stereo_width': 0.9,
                    'reverb_amount': 0.1,
                    'saturation': 0.4,
                    'dynamic_range': 0.6,
                    'tempo_emphasis': 0.8,
                    'vocal_clarity': 0.9,
                    'punch': 0.8,
                    'brightness': 0.7
                },
                viral_score=0.85,
                engagement_metrics={'likes': 0.9, 'shares': 0.8, 'completion': 0.7},
                temporal_characteristics={'build_sections': 3, 'drop_intensity': 0.9},
                frequency_profile={'sub_bass': 0.4, 'bass': 0.8, 'mids': 0.5, 'highs': 0.7},
                discovered_at=datetime.now() - timedelta(days=7),
                popularity_decay=0.95,
                usage_count=1247
            ),
            'youtube_storytelling': TrendingMixCharacteristics(
                trend_id='youtube_storytelling',
                platform='youtube',
                mix_parameters={
                    'bass_boost': 0.4,
                    'mid_cut': 0.1,
                    'high_boost': 0.5,
                    'compression_ratio': 2.5,
                    'stereo_width': 1.0,
                    'reverb_amount': 0.3,
                    'saturation': 0.2,
                    'dynamic_range': 0.8,
                    'tempo_emphasis': 0.4,
                    'vocal_clarity': 0.95,
                    'punch': 0.5,
                    'brightness': 0.6
                },
                viral_score=0.72,
                engagement_metrics={'likes': 0.8, 'shares': 0.6, 'completion': 0.9},
                temporal_characteristics={'narrative_flow': 0.9, 'dynamic_variation': 0.7},
                frequency_profile={'sub_bass': 0.2, 'bass': 0.4, 'mids': 0.8, 'highs': 0.6},
                discovered_at=datetime.now() - timedelta(days=14),
                popularity_decay=0.98,
                usage_count=892
            ),
            'instagram_aesthetic': TrendingMixCharacteristics(
                trend_id='instagram_aesthetic',
                platform='instagram',
                mix_parameters={
                    'bass_boost': 0.6,
                    'mid_cut': 0.2,
                    'high_boost': 0.6,
                    'compression_ratio': 3.0,
                    'stereo_width': 0.8,
                    'reverb_amount': 0.4,
                    'saturation': 0.3,
                    'dynamic_range': 0.7,
                    'tempo_emphasis': 0.6,
                    'vocal_clarity': 0.8,
                    'punch': 0.6,
                    'brightness': 0.8
                },
                viral_score=0.78,
                engagement_metrics={'likes': 0.85, 'shares': 0.7, 'completion': 0.75},
                temporal_characteristics={'aesthetic_consistency': 0.9, 'mood_alignment': 0.8},
                frequency_profile={'sub_bass': 0.3, 'bass': 0.6, 'mids': 0.7, 'highs': 0.8},
                discovered_at=datetime.now() - timedelta(days=10),
                popularity_decay=0.97,
                usage_count=1056
            )
        }
        
        self.trending_characteristics = default_trends
    
    def mix_with_trends(self, audio_data: np.ndarray, 
                       sample_rate: int = 22050,
                       target_platform: str = 'tiktok',
                       trend_intensity: float = 0.8) -> MixingResult:
        """
        Mix audio using current trending characteristics
        
        Args:
            audio_data: Input audio data
            sample_rate: Sample rate
            target_platform: Target platform for optimization
            trend_intensity: How much to apply trending characteristics (0-1)
            
        Returns:
            MixingResult with mixed audio and metadata
        """
        start_time = datetime.now()
        
        try:
            # Analyze input audio
            audio_features = self._analyze_audio_characteristics(audio_data, sample_rate)
            
            # Get relevant trending characteristics
            relevant_trends = self._get_relevant_trends(target_platform, audio_features)
            
            # Calculate optimal mix parameters
            optimal_mix_params = self._calculate_optimal_mix_parameters(
                audio_features, relevant_trends, trend_intensity
            )
            
            # Apply mixing
            mixed_audio = self._apply_trend_mixing(
                audio_data, sample_rate, optimal_mix_params
            )
            
            # Calculate trend alignment and viral potential
            trend_alignment_score = self._calculate_trend_alignment(
                audio_features, relevant_trends
            )
            viral_potential = self._predict_viral_potential(
                audio_features, optimal_mix_params, target_platform
            )
            
            # Generate explanations
            trend_explanations = self._generate_trend_explanations(
                relevant_trends, optimal_mix_params
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return MixingResult(
                mixed_audio=mixed_audio,
                applied_trends=[trend.trend_id for trend in relevant_trends],
                mix_parameters=optimal_mix_params,
                trend_alignment_score=trend_alignment_score,
                viral_potential=viral_potential,
                processing_time=processing_time,
                mixing_confidence=self._calculate_mixing_confidence(relevant_trends, audio_features),
                trend_explanations=trend_explanations
            )
            
        except Exception as e:
            logger.error(f"Error in trend-based mixing: {e}")
            raise
    
    def _analyze_audio_characteristics(self, audio_data: np.ndarray, 
                                     sample_rate: int) -> Dict[str, Any]:
        """Analyze audio characteristics for trend matching"""
        try:
            # Basic audio metrics
            rms_energy = np.sqrt(np.mean(audio_data**2))
            peak_amplitude = np.max(np.abs(audio_data))
            dynamic_range = peak_amplitude - rms_energy
            
            # Spectral characteristics
            stft = librosa.stft(audio_data)
            magnitude = np.abs(stft)
            
            # Frequency analysis
            freqs = librosa.fft_frequencies(sr=sample_rate)
            freq_energy = np.mean(magnitude, axis=1)
            
            # Frequency bands
            sub_bass_energy = np.mean(freq_energy[freqs < 80])
            bass_energy = np.mean(freq_energy[(freqs >= 80) & (freqs < 250)])
            mid_energy = np.mean(freq_energy[(freqs >= 250) & (freqs < 2000)])
            high_energy = np.mean(freq_energy[freqs >= 2000])
            
            # Temporal characteristics
            tempo, _ = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            onset_strength = librosa.onset.onset_strength(y=audio_data, sr=sample_rate)
            rhythm_consistency = 1.0 - np.std(onset_strength) / np.mean(onset_strength)
            
            # Harmonic content
            harmonic, percussive = librosa.effects.hpss(audio_data)
            harmonic_ratio = np.sum(harmonic**2) / np.sum(audio_data**2)
            
            # Spectral features
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate))
            spectral_rolloff = np.mean(librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate))
            spectral_bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate))
            
            return {
                'rms_energy': float(rms_energy),
                'peak_amplitude': float(peak_amplitude),
                'dynamic_range': float(dynamic_range),
                'frequency_profile': {
                    'sub_bass': float(sub_bass_energy),
                    'bass': float(bass_energy),
                    'mids': float(mid_energy),
                    'highs': float(high_energy)
                },
                'tempo': float(tempo),
                'rhythm_consistency': float(rhythm_consistency),
                'harmonic_ratio': float(harmonic_ratio),
                'spectral_centroid': float(spectral_centroid),
                'spectral_rolloff': float(spectral_rolloff),
                'spectral_bandwidth': float(spectral_bandwidth),
                'audio_duration': len(audio_data) / sample_rate
            }
            
        except Exception as e:
            logger.error(f"Error analyzing audio characteristics: {e}")
            return {}
    
    def _get_relevant_trends(self, platform: str, 
                           audio_features: Dict[str, Any]) -> List[TrendingMixCharacteristics]:
        """Get trends relevant to the platform and audio characteristics"""
        relevant_trends = []
        
        # Get platform-specific trends
        platform_trends = [
            trend for trend in self.trending_characteristics.values()
            if trend.platform == platform
        ]
        
        # Sort by relevance
        for trend in platform_trends:
            relevance_score = self._calculate_trend_relevance(trend, audio_features)
            if relevance_score > 0.5:  # Threshold for relevance
                relevant_trends.append(trend)
        
        # Sort by viral score and recency
        relevant_trends.sort(
            key=lambda t: (t.viral_score * self._get_trend_freshness(t), t.usage_count),
            reverse=True
        )
        
        return relevant_trends[:3]  # Top 3 most relevant trends
    
    def _calculate_trend_relevance(self, trend: TrendingMixCharacteristics, 
                                 audio_features: Dict[str, Any]) -> float:
        """Calculate how relevant a trend is to the given audio"""
        relevance_score = 0.0
        
        # Frequency profile matching
        audio_freq_profile = audio_features.get('frequency_profile', {})
        trend_freq_profile = trend.frequency_profile
        
        for band in ['sub_bass', 'bass', 'mids', 'highs']:
            audio_energy = audio_freq_profile.get(band, 0)
            trend_energy = trend_freq_profile.get(band, 0)
            
            # Higher relevance for similar frequency profiles
            similarity = 1.0 - abs(audio_energy - trend_energy)
            relevance_score += similarity * 0.25  # Each band contributes 25%
        
        # Tempo matching
        audio_tempo = audio_features.get('tempo', 120)
        if 'tempo_emphasis' in trend.mix_parameters:
            tempo_emphasis = trend.mix_parameters['tempo_emphasis']
            # Higher emphasis trends should match faster tempos
            if tempo_emphasis > 0.7 and audio_tempo > 120:
                relevance_score += 0.2
            elif tempo_emphasis < 0.4 and audio_tempo < 100:
                relevance_score += 0.2
        
        # Energy matching
        audio_energy = audio_features.get('rms_energy', 0)
        if audio_energy > 0.5 and trend.mix_parameters.get('punch', 0) > 0.6:
            relevance_score += 0.15
        
        # Dynamic range matching
        audio_dr = audio_features.get('dynamic_range', 0)
        trend_dr = trend.mix_parameters.get('dynamic_range', 0.5)
        dr_similarity = 1.0 - abs(audio_dr - trend_dr)
        relevance_score += dr_similarity * 0.1
        
        return min(1.0, relevance_score)
    
    def _get_trend_freshness(self, trend: TrendingMixCharacteristics) -> float:
        """Calculate how fresh/current a trend is"""
        days_old = (datetime.now() - trend.discovered_at).days
        freshness = trend.popularity_decay ** days_old
        return max(0.1, freshness)  # Minimum 10% freshness
    
    def _calculate_optimal_mix_parameters(self, audio_features: Dict[str, Any],
                                        relevant_trends: List[TrendingMixCharacteristics],
                                        trend_intensity: float) -> Dict[str, float]:
        """Calculate optimal mixing parameters based on trends"""
        if not relevant_trends:
            # Return neutral parameters if no trends
            return {
                'bass_boost': 0.5,
                'mid_cut': 0.0,
                'high_boost': 0.5,
                'compression_ratio': 2.0,
                'stereo_width': 0.8,
                'reverb_amount': 0.2,
                'saturation': 0.1,
                'dynamic_range': 0.7,
                'tempo_emphasis': 0.5,
                'vocal_clarity': 0.8,
                'punch': 0.5,
                'brightness': 0.6
            }
        
        # Weighted average of trend parameters
        optimal_params = {}
        param_names = list(relevant_trends[0].mix_parameters.keys())
        
        for param_name in param_names:
            weighted_value = 0.0
            total_weight = 0.0
            
            for i, trend in enumerate(relevant_trends):
                # Weight by viral score and position in list
                weight = trend.viral_score * (1.0 / (i + 1))
                weighted_value += trend.mix_parameters[param_name] * weight
                total_weight += weight
            
            if total_weight > 0:
                base_value = weighted_value / total_weight
                # Apply trend intensity
                neutral_value = 0.5  # Neutral mixing value
                optimal_params[param_name] = (
                    neutral_value * (1 - trend_intensity) + 
                    base_value * trend_intensity
                )
            else:
                optimal_params[param_name] = 0.5
        
        # Adjust based on audio characteristics
        optimal_params = self._adjust_for_audio_characteristics(
            optimal_params, audio_features
        )
        
        return optimal_params
    
    def _adjust_for_audio_characteristics(self, mix_params: Dict[str, float],
                                        audio_features: Dict[str, Any]) -> Dict[str, float]:
        """Adjust mix parameters based on specific audio characteristics"""
        adjusted_params = mix_params.copy()
        
        # Adjust based on existing frequency content
        freq_profile = audio_features.get('frequency_profile', {})
        
        # If audio already has strong bass, reduce bass boost
        if freq_profile.get('bass', 0) > 0.7:
            adjusted_params['bass_boost'] *= 0.7
        
        # If audio lacks high frequencies, increase high boost
        if freq_profile.get('highs', 0) < 0.3:
            adjusted_params['high_boost'] = min(1.0, adjusted_params['high_boost'] * 1.3)
        
        # Adjust compression based on dynamic range
        dynamic_range = audio_features.get('dynamic_range', 0.5)
        if dynamic_range < 0.2:  # Already compressed
            adjusted_params['compression_ratio'] *= 0.8
        elif dynamic_range > 0.8:  # Very dynamic, may need more compression
            adjusted_params['compression_ratio'] *= 1.2
        
        # Adjust vocal clarity based on harmonic content
        harmonic_ratio = audio_features.get('harmonic_ratio', 0.5)
        if harmonic_ratio > 0.7:  # Strong harmonic content (likely vocals)
            adjusted_params['vocal_clarity'] = min(1.0, adjusted_params['vocal_clarity'] * 1.1)
        
        return adjusted_params
    
    def _apply_trend_mixing(self, audio_data: np.ndarray, sample_rate: int,
                          mix_parameters: Dict[str, float]) -> np.ndarray:
        """Apply the calculated mixing parameters to the audio"""
        try:
            mixed_audio = audio_data.copy()
            
            # Apply EQ (bass boost, mid cut, high boost)
            mixed_audio = self._apply_eq_processing(
                mixed_audio, sample_rate, mix_parameters
            )
            
            # Apply compression
            mixed_audio = self._apply_compression_processing(
                mixed_audio, mix_parameters['compression_ratio']
            )
            
            # Apply saturation
            mixed_audio = self._apply_saturation(
                mixed_audio, mix_parameters['saturation']
            )
            
            # Apply stereo enhancement
            if len(mixed_audio.shape) > 1 or mix_parameters['stereo_width'] != 1.0:
                mixed_audio = self._apply_stereo_processing(
                    mixed_audio, mix_parameters['stereo_width']
                )
            
            # Apply reverb
            if mix_parameters['reverb_amount'] > 0.05:
                mixed_audio = self._apply_reverb(
                    mixed_audio, sample_rate, mix_parameters['reverb_amount']
                )
            
            # Apply punch enhancement
            if mix_parameters['punch'] > 0.6:
                mixed_audio = self._apply_punch_enhancement(
                    mixed_audio, mix_parameters['punch']
                )
            
            # Normalize to prevent clipping
            if np.max(np.abs(mixed_audio)) > 0.95:
                mixed_audio = mixed_audio / np.max(np.abs(mixed_audio)) * 0.95
            
            return mixed_audio
            
        except Exception as e:
            logger.error(f"Error applying trend mixing: {e}")
            return audio_data
    
    def _apply_eq_processing(self, audio_data: np.ndarray, sample_rate: int,
                           mix_parameters: Dict[str, float]) -> np.ndarray:
        """Apply EQ processing based on mix parameters"""
        try:
            # FFT-based EQ processing
            fft = np.fft.fft(audio_data)
            freqs = np.fft.fftfreq(len(audio_data), 1/sample_rate)
            
            # Bass boost (80-250 Hz)
            bass_mask = (np.abs(freqs) >= 80) & (np.abs(freqs) <= 250)
            bass_boost = 1.0 + (mix_parameters['bass_boost'] - 0.5) * 0.5
            fft[bass_mask] *= bass_boost
            
            # Mid cut (250-2000 Hz)
            mid_mask = (np.abs(freqs) >= 250) & (np.abs(freqs) <= 2000)
            mid_cut = 1.0 - mix_parameters['mid_cut'] * 0.3
            fft[mid_mask] *= mid_cut
            
            # High boost (2000+ Hz)
            high_mask = np.abs(freqs) >= 2000
            high_boost = 1.0 + (mix_parameters['high_boost'] - 0.5) * 0.4
            fft[high_mask] *= high_boost
            
            # Convert back to time domain
            processed_audio = np.real(np.fft.ifft(fft))
            return processed_audio
            
        except Exception as e:
            logger.error(f"Error in EQ processing: {e}")
            return audio_data
    
    def _apply_compression_processing(self, audio_data: np.ndarray, 
                                    compression_ratio: float) -> np.ndarray:
        """Apply dynamic range compression"""
        try:
            threshold = 0.6
            ratio = max(1.0, compression_ratio)
            
            # Apply compression
            compressed_audio = audio_data.copy()
            over_threshold = np.abs(compressed_audio) > threshold
            
            compressed_audio[over_threshold] = np.sign(compressed_audio[over_threshold]) * (
                threshold + (np.abs(compressed_audio[over_threshold]) - threshold) / ratio
            )
            
            # Makeup gain
            makeup_gain = 1.0 + (ratio - 1.0) * 0.1
            compressed_audio *= makeup_gain
            
            return compressed_audio
            
        except Exception as e:
            logger.error(f"Error in compression processing: {e}")
            return audio_data
    
    def _apply_saturation(self, audio_data: np.ndarray, saturation_amount: float) -> np.ndarray:
        """Apply harmonic saturation"""
        try:
            if saturation_amount < 0.05:
                return audio_data
            
            # Soft clipping saturation
            drive = 1.0 + saturation_amount * 2.0
            saturated_audio = np.tanh(audio_data * drive) / drive
            
            # Blend with original
            blend_factor = saturation_amount
            result = (1 - blend_factor) * audio_data + blend_factor * saturated_audio
            
            return result
            
        except Exception as e:
            logger.error(f"Error in saturation processing: {e}")
            return audio_data
    
    def _apply_stereo_processing(self, audio_data: np.ndarray, stereo_width: float) -> np.ndarray:
        """Apply stereo width enhancement"""
        try:
            if len(audio_data.shape) == 1:
                # Convert mono to stereo
                stereo_audio = np.column_stack([audio_data, audio_data])
            else:
                stereo_audio = audio_data.copy()
            
            # Extract mid and side
            mid = (stereo_audio[:, 0] + stereo_audio[:, 1]) / 2
            side = (stereo_audio[:, 0] - stereo_audio[:, 1]) / 2
            
            # Adjust stereo width
            enhanced_side = side * stereo_width
            
            # Reconstruct
            left = mid + enhanced_side
            right = mid - enhanced_side
            
            return np.column_stack([left, right])
            
        except Exception as e:
            logger.error(f"Error in stereo processing: {e}")
            return audio_data
    
    def _apply_reverb(self, audio_data: np.ndarray, sample_rate: int, 
                     reverb_amount: float) -> np.ndarray:
        """Apply simple reverb effect"""
        try:
            # Simple delay-based reverb
            delay_samples = int(0.05 * sample_rate)  # 50ms delay
            reverb_signal = np.zeros_like(audio_data)
            
            if len(audio_data) > delay_samples:
                reverb_signal[delay_samples:] = audio_data[:-delay_samples] * 0.3
            
            # Add multiple delays for richer reverb
            delay2_samples = int(0.12 * sample_rate)
            if len(audio_data) > delay2_samples:
                reverb_signal[delay2_samples:] += audio_data[:-delay2_samples] * 0.15
            
            # Blend with original
            reverb_audio = (1 - reverb_amount) * audio_data + reverb_amount * reverb_signal
            
            return reverb_audio
            
        except Exception as e:
            logger.error(f"Error in reverb processing: {e}")
            return audio_data
    
    def _apply_punch_enhancement(self, audio_data: np.ndarray, punch_amount: float) -> np.ndarray:
        """Apply punch enhancement (transient emphasis)"""
        try:
            # Emphasize transients
            diff_signal = np.diff(audio_data, prepend=audio_data[0])
            transient_emphasis = diff_signal * punch_amount * 0.5
            
            # Add back to original
            enhanced_audio = audio_data + transient_emphasis
            
            return enhanced_audio
            
        except Exception as e:
            logger.error(f"Error in punch enhancement: {e}")
            return audio_data
    
    def _calculate_trend_alignment(self, audio_features: Dict[str, Any],
                                 relevant_trends: List[TrendingMixCharacteristics]) -> float:
        """Calculate how well the audio aligns with current trends"""
        if not relevant_trends:
            return 0.3
        
        alignment_scores = []
        
        for trend in relevant_trends:
            relevance = self._calculate_trend_relevance(trend, audio_features)
            freshness = self._get_trend_freshness(trend)
            viral_potential = trend.viral_score
            
            trend_alignment = (relevance * 0.4 + freshness * 0.3 + viral_potential * 0.3)
            alignment_scores.append(trend_alignment)
        
        return np.mean(alignment_scores)
    
    def _predict_viral_potential(self, audio_features: Dict[str, Any],
                               mix_parameters: Dict[str, float],
                               platform: str) -> float:
        """Predict viral potential based on trends and mixing"""
        base_potential = 0.4
        
        # Platform-specific bonuses
        platform_bonuses = {
            'tiktok': {
                'high_energy': 0.2 if mix_parameters.get('punch', 0) > 0.7 else 0,
                'bass_heavy': 0.15 if mix_parameters.get('bass_boost', 0) > 0.6 else 0,
                'bright_mix': 0.1 if mix_parameters.get('brightness', 0) > 0.6 else 0
            },
            'youtube': {
                'clarity': 0.2 if mix_parameters.get('vocal_clarity', 0) > 0.8 else 0,
                'balance': 0.15 if 0.4 < mix_parameters.get('dynamic_range', 0) < 0.8 else 0,
                'professional': 0.1 if mix_parameters.get('compression_ratio', 0) < 3.0 else 0
            },
            'instagram': {
                'aesthetic': 0.2 if mix_parameters.get('reverb_amount', 0) > 0.2 else 0,
                'modern_sound': 0.15 if mix_parameters.get('brightness', 0) > 0.7 else 0,
                'engaging': 0.1 if mix_parameters.get('stereo_width', 0) > 0.7 else 0
            }
        }
        
        # Add platform-specific bonuses
        bonuses = platform_bonuses.get(platform, {})
        for bonus in bonuses.values():
            base_potential += bonus
        
        # Audio quality bonus
        if audio_features.get('rms_energy', 0) > 0.3:
            base_potential += 0.1
        
        return min(1.0, base_potential)
    
    def _calculate_mixing_confidence(self, relevant_trends: List[TrendingMixCharacteristics],
                                   audio_features: Dict[str, Any]) -> float:
        """Calculate confidence in the mixing results"""
        if not relevant_trends:
            return 0.3
        
        # Base confidence on trend quality and relevance
        trend_quality = np.mean([trend.viral_score for trend in relevant_trends])
        trend_freshness = np.mean([self._get_trend_freshness(trend) for trend in relevant_trends])
        
        confidence = (trend_quality * 0.5 + trend_freshness * 0.3 + 0.2)
        
        # Boost confidence for good audio quality
        if audio_features.get('rms_energy', 0) > 0.4:
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _generate_trend_explanations(self, relevant_trends: List[TrendingMixCharacteristics],
                                   mix_parameters: Dict[str, float]) -> List[str]:
        """Generate explanations for applied trends"""
        explanations = []
        
        for trend in relevant_trends[:2]:  # Top 2 trends
            platform = trend.platform.title()
            viral_score = int(trend.viral_score * 100)
            
            explanations.append(
                f"Applied {trend.trend_id} trend from {platform} ({viral_score}% viral success rate)"
            )
            
            # Specific parameter explanations
            if mix_parameters.get('bass_boost', 0.5) > 0.7:
                explanations.append(f"Enhanced bass response following {platform} trend preferences")
            
            if mix_parameters.get('compression_ratio', 2.0) > 3.0:
                explanations.append(f"Applied aggressive compression for {platform} impact")
            
            if mix_parameters.get('punch', 0.5) > 0.7:
                explanations.append(f"Enhanced transients for viral engagement on {platform}")
        
        return explanations
    
    def add_trending_characteristic(self, characteristic: TrendingMixCharacteristics):
        """Add a new trending characteristic to the database"""
        self.trending_characteristics[characteristic.trend_id] = characteristic
        self.platform_trends[characteristic.platform].append(characteristic)
        
        # Update trend history
        self.trend_history.append({
            'trend_id': characteristic.trend_id,
            'added_at': datetime.now(),
            'platform': characteristic.platform,
            'viral_score': characteristic.viral_score
        })
    
    def get_trending_summary(self, platform: str = None) -> Dict[str, Any]:
        """Get summary of current trending characteristics"""
        if platform:
            trends = [t for t in self.trending_characteristics.values() if t.platform == platform]
        else:
            trends = list(self.trending_characteristics.values())
        
        # Sort by viral score and freshness
        trends.sort(key=lambda t: t.viral_score * self._get_trend_freshness(t), reverse=True)
        
        return {
            'total_trends': len(trends),
            'top_trends': [
                {
                    'trend_id': trend.trend_id,
                    'platform': trend.platform,
                    'viral_score': trend.viral_score,
                    'usage_count': trend.usage_count,
                    'freshness': self._get_trend_freshness(trend)
                } for trend in trends[:5]
            ],
            'platform_distribution': {
                platform: len([t for t in trends if t.platform == platform])
                for platform in ['tiktok', 'youtube', 'instagram']
            }
        }
    
    def save_model(self, model_path: str) -> None:
        """Save the trend analysis model"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Trend-based mixer model saved to {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """Load the trend analysis model"""
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        logger.info(f"Trend-based mixer model loaded from {model_path}")