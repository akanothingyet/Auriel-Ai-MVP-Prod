"""
Audio Quality Adapter - Audio Intelligence System

Adaptive audio quality optimization based on platform requirements,
bandwidth constraints, and real-time processing capabilities.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import logging
from collections import deque
import threading
import time

logger = logging.getLogger(__name__)

class QualityLevel(Enum):
    """Audio quality levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    LOSSLESS = "lossless"

class AdaptationStrategy(Enum):
    """Quality adaptation strategies"""
    BANDWIDTH_AWARE = "bandwidth_aware"
    DEVICE_OPTIMIZED = "device_optimized"
    PLATFORM_OPTIMIZED = "platform_optimized"
    BATTERY_CONSCIOUS = "battery_conscious"
    PERFORMANCE_FIRST = "performance_first"

@dataclass
class QualityProfile:
    """Audio quality profile definition"""
    name: str
    bitrate: int  # kbps
    sample_rate: int  # Hz
    channels: int
    codec: str
    compression_level: float  # 0-1
    noise_reduction: float  # 0-1
    dynamic_range: float  # 0-1
    frequency_range: Tuple[int, int]  # Hz
    latency_target: float  # ms
    processing_complexity: float  # 0-1

@dataclass
class AdaptationContext:
    """Context for quality adaptation decisions"""
    device_type: str  # mobile, desktop, tablet
    network_bandwidth: float  # Mbps
    battery_level: float  # 0-1
    cpu_usage: float  # 0-1
    memory_usage: float  # 0-1
    target_platform: str
    user_preferences: Dict[str, Any]
    content_type: str  # music, speech, podcast, etc.
    real_time_requirement: bool

@dataclass
class QualityAdaptationResult:
    """Result of quality adaptation"""
    adapted_audio: np.ndarray
    selected_profile: QualityProfile
    adaptation_strategy: AdaptationStrategy
    quality_score: float
    compression_ratio: float
    processing_time: float
    estimated_file_size: int  # bytes
    quality_trade_offs: Dict[str, float]
    adaptation_confidence: float

class QualityPredictionModel(nn.Module):
    """Neural network for quality requirement prediction"""
    
    def __init__(self, input_size: int = 64, hidden_size: int = 128):
        super().__init__()
        
        self.context_encoder = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.quality_predictor = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 4),  # 4 quality levels
            nn.Softmax(dim=1)
        )
        
        self.bitrate_predictor = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        encoded = self.context_encoder(x)
        quality_probs = self.quality_predictor(encoded)
        bitrate_factor = self.bitrate_predictor(encoded)
        return quality_probs, bitrate_factor

class AudioQualityAdapter:
    """Intelligent audio quality adaptation system"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = QualityPredictionModel()
        self.quality_profiles = self._initialize_quality_profiles()
        self.adaptation_history: deque = deque(maxlen=1000)
        self.performance_metrics = {
            'adaptations_per_second': 0,
            'average_processing_time': 0,
            'quality_satisfaction_score': 0,
            'bandwidth_efficiency': 0
        }
        
        # Real-time monitoring
        self._monitoring_active = False
        self._monitor_thread = None
        self._system_metrics = {
            'cpu_usage': 0.5,
            'memory_usage': 0.5,
            'network_bandwidth': 10.0,  # Mbps
            'battery_level': 1.0
        }
        
        if model_path:
            self.load_model(model_path)
    
    def _initialize_quality_profiles(self) -> Dict[str, QualityProfile]:
        """Initialize predefined quality profiles"""
        profiles = {
            'mobile_low': QualityProfile(
                name='mobile_low',
                bitrate=64,
                sample_rate=22050,
                channels=1,
                codec='aac',
                compression_level=0.8,
                noise_reduction=0.7,
                dynamic_range=0.6,
                frequency_range=(80, 8000),
                latency_target=100,
                processing_complexity=0.3
            ),
            'mobile_medium': QualityProfile(
                name='mobile_medium',
                bitrate=128,
                sample_rate=44100,
                channels=2,
                codec='aac',
                compression_level=0.6,
                noise_reduction=0.5,
                dynamic_range=0.7,
                frequency_range=(60, 12000),
                latency_target=80,
                processing_complexity=0.5
            ),
            'mobile_high': QualityProfile(
                name='mobile_high',
                bitrate=256,
                sample_rate=44100,
                channels=2,
                codec='aac',
                compression_level=0.4,
                noise_reduction=0.3,
                dynamic_range=0.8,
                frequency_range=(40, 16000),
                latency_target=60,
                processing_complexity=0.7
            ),
            'desktop_standard': QualityProfile(
                name='desktop_standard',
                bitrate=320,
                sample_rate=44100,
                channels=2,
                codec='mp3',
                compression_level=0.3,
                noise_reduction=0.2,
                dynamic_range=0.9,
                frequency_range=(20, 20000),
                latency_target=40,
                processing_complexity=0.8
            ),
            'desktop_high': QualityProfile(
                name='desktop_high',
                bitrate=512,
                sample_rate=48000,
                channels=2,
                codec='flac',
                compression_level=0.2,
                noise_reduction=0.1,
                dynamic_range=1.0,
                frequency_range=(20, 24000),
                latency_target=20,
                processing_complexity=1.0
            ),
            'streaming_optimized': QualityProfile(
                name='streaming_optimized',
                bitrate=160,
                sample_rate=44100,
                channels=2,
                codec='opus',
                compression_level=0.5,
                noise_reduction=0.4,
                dynamic_range=0.75,
                frequency_range=(50, 15000),
                latency_target=30,
                processing_complexity=0.6
            )
        }
        
        return profiles
    
    def adapt_quality(self, audio_data: np.ndarray,
                     sample_rate: int = 22050,
                     context: Optional[AdaptationContext] = None,
                     strategy: AdaptationStrategy = AdaptationStrategy.PLATFORM_OPTIMIZED) -> QualityAdaptationResult:
        """
        Adapt audio quality based on context and strategy
        
        Args:
            audio_data: Input audio data
            sample_rate: Sample rate of input audio
            context: Adaptation context
            strategy: Adaptation strategy
            
        Returns:
            QualityAdaptationResult with adapted audio and metadata
        """
        start_time = datetime.now()
        
        try:
            # Use default context if not provided
            context = context or self._get_default_context()
            
            # Analyze audio characteristics
            audio_features = self._analyze_audio_characteristics(audio_data, sample_rate)
            
            # Select optimal quality profile
            optimal_profile = self._select_quality_profile(
                audio_features, context, strategy
            )
            
            # Apply quality adaptation
            adapted_audio = self._apply_quality_adaptation(
                audio_data, sample_rate, optimal_profile
            )
            
            # Calculate quality metrics
            quality_score = self._calculate_quality_score(
                adapted_audio, optimal_profile.sample_rate, audio_features
            )
            
            compression_ratio = len(audio_data) / len(adapted_audio) if len(adapted_audio) > 0 else 1.0
            
            # Estimate file size
            estimated_size = self._estimate_file_size(adapted_audio, optimal_profile)
            
            # Calculate trade-offs
            quality_trade_offs = self._calculate_quality_trade_offs(
                audio_features, optimal_profile, quality_score
            )
            
            # Calculate adaptation confidence
            adaptation_confidence = self._calculate_adaptation_confidence(
                context, optimal_profile, quality_score
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Record adaptation
            self._record_adaptation(context, optimal_profile, quality_score, processing_time)
            
            return QualityAdaptationResult(
                adapted_audio=adapted_audio,
                selected_profile=optimal_profile,
                adaptation_strategy=strategy,
                quality_score=quality_score,
                compression_ratio=compression_ratio,
                processing_time=processing_time,
                estimated_file_size=estimated_size,
                quality_trade_offs=quality_trade_offs,
                adaptation_confidence=adaptation_confidence
            )
            
        except Exception as e:
            logger.error(f"Error in quality adaptation: {e}")
            raise
    
    def _get_default_context(self) -> AdaptationContext:
        """Get default adaptation context"""
        return AdaptationContext(
            device_type='desktop',
            network_bandwidth=self._system_metrics['network_bandwidth'],
            battery_level=self._system_metrics['battery_level'],
            cpu_usage=self._system_metrics['cpu_usage'],
            memory_usage=self._system_metrics['memory_usage'],
            target_platform='tiktok',
            user_preferences={'quality_preference': 'balanced'},
            content_type='music',
            real_time_requirement=False
        )
    
    def _analyze_audio_characteristics(self, audio_data: np.ndarray, 
                                     sample_rate: int) -> Dict[str, Any]:
        """Analyze audio characteristics for adaptation decisions"""
        try:
            # Basic audio properties
            duration = len(audio_data) / sample_rate
            rms_energy = np.sqrt(np.mean(audio_data**2))
            peak_amplitude = np.max(np.abs(audio_data))
            dynamic_range = peak_amplitude - np.mean(np.abs(audio_data))
            
            # Frequency analysis
            stft = librosa.stft(audio_data)
            magnitude = np.abs(stft)
            freqs = librosa.fft_frequencies(sr=sample_rate)
            
            # Frequency content distribution
            freq_energy = np.mean(magnitude, axis=1)
            low_freq_energy = np.mean(freq_energy[freqs < 250])
            mid_freq_energy = np.mean(freq_energy[(freqs >= 250) & (freqs < 2000)])
            high_freq_energy = np.mean(freq_energy[freqs >= 2000])
            
            # Complexity analysis
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate))
            spectral_bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate))
            zero_crossing_rate = np.mean(librosa.feature.zero_crossing_rate(audio_data))
            
            # Content type detection
            harmonic, percussive = librosa.effects.hpss(audio_data)
            harmonic_ratio = np.sum(harmonic**2) / np.sum(audio_data**2)
            
            # Rhythm analysis
            tempo, _ = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            
            return {
                'duration': duration,
                'rms_energy': float(rms_energy),
                'peak_amplitude': float(peak_amplitude),
                'dynamic_range': float(dynamic_range),
                'frequency_distribution': {
                    'low': float(low_freq_energy),
                    'mid': float(mid_freq_energy),
                    'high': float(high_freq_energy)
                },
                'spectral_centroid': float(spectral_centroid),
                'spectral_bandwidth': float(spectral_bandwidth),
                'zero_crossing_rate': float(zero_crossing_rate),
                'harmonic_ratio': float(harmonic_ratio),
                'tempo': float(tempo),
                'complexity_score': float(spectral_bandwidth / spectral_centroid)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing audio characteristics: {e}")
            return {}
    
    def _select_quality_profile(self, audio_features: Dict[str, Any],
                              context: AdaptationContext,
                              strategy: AdaptationStrategy) -> QualityProfile:
        """Select optimal quality profile based on context and strategy"""
        try:
            # Get AI recommendation
            ai_recommendation = self._get_ai_quality_recommendation(
                audio_features, context
            )
            
            # Apply strategy-specific selection logic
            if strategy == AdaptationStrategy.BANDWIDTH_AWARE:
                return self._select_bandwidth_optimized_profile(context, ai_recommendation)
            elif strategy == AdaptationStrategy.DEVICE_OPTIMIZED:
                return self._select_device_optimized_profile(context, ai_recommendation)
            elif strategy == AdaptationStrategy.PLATFORM_OPTIMIZED:
                return self._select_platform_optimized_profile(context, ai_recommendation)
            elif strategy == AdaptationStrategy.BATTERY_CONSCIOUS:
                return self._select_battery_optimized_profile(context, ai_recommendation)
            elif strategy == AdaptationStrategy.PERFORMANCE_FIRST:
                return self._select_performance_optimized_profile(context, ai_recommendation)
            else:
                return self._select_balanced_profile(context, ai_recommendation)
                
        except Exception as e:
            logger.error(f"Error selecting quality profile: {e}")
            # Return safe default
            return self.quality_profiles['mobile_medium']
    
    def _get_ai_quality_recommendation(self, audio_features: Dict[str, Any],
                                     context: AdaptationContext) -> Dict[str, float]:
        """Get AI-based quality recommendation"""
        try:
            # Prepare feature vector
            feature_vector = self._prepare_context_vector(audio_features, context)
            
            with torch.no_grad():
                quality_probs, bitrate_factor = self.model(feature_vector)
                
                # Convert to recommendation
                quality_levels = ['low', 'medium', 'high', 'lossless']
                recommended_quality = quality_levels[torch.argmax(quality_probs[0]).item()]
                recommended_bitrate_factor = float(bitrate_factor[0])
                
                return {
                    'quality_level': recommended_quality,
                    'bitrate_factor': recommended_bitrate_factor,
                    'confidence': float(torch.max(quality_probs[0]))
                }
                
        except Exception as e:
            logger.error(f"Error getting AI recommendation: {e}")
            return {
                'quality_level': 'medium',
                'bitrate_factor': 0.5,
                'confidence': 0.5
            }
    
    def _prepare_context_vector(self, audio_features: Dict[str, Any],
                              context: AdaptationContext) -> torch.Tensor:
        """Prepare context vector for AI model"""
        features = [
            # Audio characteristics (normalized)
            audio_features.get('duration', 30) / 300.0,  # Normalize to 5 minutes
            audio_features.get('rms_energy', 0.5),
            audio_features.get('dynamic_range', 0.5),
            audio_features.get('spectral_centroid', 2000) / 8000.0,
            audio_features.get('complexity_score', 0.5),
            
            # Context features
            1.0 if context.device_type == 'mobile' else 0.0,
            1.0 if context.device_type == 'desktop' else 0.0,
            context.network_bandwidth / 100.0,  # Normalize to 100 Mbps
            context.battery_level,
            context.cpu_usage,
            context.memory_usage,
            1.0 if context.real_time_requirement else 0.0,
            
            # Platform features
            1.0 if context.target_platform == 'tiktok' else 0.0,
            1.0 if context.target_platform == 'youtube' else 0.0,
            1.0 if context.target_platform == 'instagram' else 0.0,
            
            # Content type features
            1.0 if context.content_type == 'music' else 0.0,
            1.0 if context.content_type == 'speech' else 0.0,
            1.0 if context.content_type == 'podcast' else 0.0
        ]
        
        # Pad to expected input size
        target_size = 64
        if len(features) > target_size:
            features = features[:target_size]
        elif len(features) < target_size:
            features.extend([0.0] * (target_size - len(features)))
        
        return torch.tensor(features, dtype=torch.float32).unsqueeze(0)
    
    def _select_bandwidth_optimized_profile(self, context: AdaptationContext,
                                          ai_rec: Dict[str, float]) -> QualityProfile:
        """Select profile optimized for bandwidth constraints"""
        if context.network_bandwidth < 1.0:  # < 1 Mbps
            return self.quality_profiles['mobile_low']
        elif context.network_bandwidth < 5.0:  # < 5 Mbps
            return self.quality_profiles['mobile_medium']
        else:
            return self.quality_profiles['streaming_optimized']
    
    def _select_device_optimized_profile(self, context: AdaptationContext,
                                       ai_rec: Dict[str, float]) -> QualityProfile:
        """Select profile optimized for device capabilities"""
        if context.device_type == 'mobile':
            if context.battery_level < 0.2:
                return self.quality_profiles['mobile_low']
            elif context.cpu_usage > 0.8:
                return self.quality_profiles['mobile_medium']
            else:
                return self.quality_profiles['mobile_high']
        else:
            return self.quality_profiles['desktop_standard']
    
    def _select_platform_optimized_profile(self, context: AdaptationContext,
                                         ai_rec: Dict[str, float]) -> QualityProfile:
        """Select profile optimized for target platform"""
        platform_profiles = {
            'tiktok': 'mobile_medium',
            'youtube': 'desktop_standard',
            'instagram': 'mobile_high',
            'podcast': 'streaming_optimized'
        }
        
        profile_name = platform_profiles.get(context.target_platform, 'mobile_medium')
        return self.quality_profiles[profile_name]
    
    def _select_battery_optimized_profile(self, context: AdaptationContext,
                                        ai_rec: Dict[str, float]) -> QualityProfile:
        """Select profile optimized for battery conservation"""
        if context.battery_level < 0.3:
            return self.quality_profiles['mobile_low']
        elif context.battery_level < 0.6:
            return self.quality_profiles['mobile_medium']
        else:
            return self.quality_profiles['streaming_optimized']
    
    def _select_performance_optimized_profile(self, context: AdaptationContext,
                                            ai_rec: Dict[str, float]) -> QualityProfile:
        """Select profile optimized for maximum quality"""
        if context.device_type == 'mobile':
            return self.quality_profiles['mobile_high']
        else:
            return self.quality_profiles['desktop_high']
    
    def _select_balanced_profile(self, context: AdaptationContext,
                               ai_rec: Dict[str, float]) -> QualityProfile:
        """Select balanced profile based on AI recommendation"""
        quality_level = ai_rec.get('quality_level', 'medium')
        
        if context.device_type == 'mobile':
            profile_map = {
                'low': 'mobile_low',
                'medium': 'mobile_medium',
                'high': 'mobile_high',
                'lossless': 'mobile_high'
            }
        else:
            profile_map = {
                'low': 'mobile_medium',
                'medium': 'desktop_standard',
                'high': 'desktop_high',
                'lossless': 'desktop_high'
            }
        
        profile_name = profile_map.get(quality_level, 'mobile_medium')
        return self.quality_profiles[profile_name]
    
    def _apply_quality_adaptation(self, audio_data: np.ndarray, 
                                sample_rate: int,
                                profile: QualityProfile) -> np.ndarray:
        """Apply quality adaptation based on selected profile"""
        try:
            adapted_audio = audio_data.copy()
            
            # Resample if necessary
            if sample_rate != profile.sample_rate:
                adapted_audio = librosa.resample(
                    adapted_audio, 
                    orig_sr=sample_rate, 
                    target_sr=profile.sample_rate
                )
            
            # Channel adaptation
            if profile.channels == 1 and len(adapted_audio.shape) > 1:
                # Convert to mono
                adapted_audio = np.mean(adapted_audio, axis=1)
            elif profile.channels == 2 and len(adapted_audio.shape) == 1:
                # Convert to stereo
                adapted_audio = np.column_stack([adapted_audio, adapted_audio])
            
            # Frequency filtering
            if profile.frequency_range[1] < profile.sample_rate // 2:
                # Apply low-pass filter
                nyquist = profile.sample_rate // 2
                cutoff = profile.frequency_range[1] / nyquist
                from scipy.signal import butter, filtfilt
                b, a = butter(6, cutoff, btype='low')
                adapted_audio = filtfilt(b, a, adapted_audio, axis=0)
            
            # Dynamic range compression
            if profile.compression_level > 0.1:
                adapted_audio = self._apply_dynamic_compression(
                    adapted_audio, profile.compression_level
                )
            
            # Noise reduction
            if profile.noise_reduction > 0.1:
                adapted_audio = self._apply_noise_reduction(
                    adapted_audio, profile.sample_rate, profile.noise_reduction
                )
            
            # Normalize to prevent clipping
            if np.max(np.abs(adapted_audio)) > 0.95:
                adapted_audio = adapted_audio / np.max(np.abs(adapted_audio)) * 0.95
            
            return adapted_audio
            
        except Exception as e:
            logger.error(f"Error applying quality adaptation: {e}")
            return audio_data
    
    def _apply_dynamic_compression(self, audio_data: np.ndarray, 
                                 compression_level: float) -> np.ndarray:
        """Apply dynamic range compression"""
        try:
            threshold = 0.6
            ratio = 1 + compression_level * 5  # 1:1 to 6:1
            
            # Simple compression
            compressed_audio = audio_data.copy()
            over_threshold = np.abs(compressed_audio) > threshold
            
            compressed_audio[over_threshold] = np.sign(compressed_audio[over_threshold]) * (
                threshold + (np.abs(compressed_audio[over_threshold]) - threshold) / ratio
            )
            
            # Makeup gain
            makeup_gain = 1.0 + compression_level * 0.2
            compressed_audio *= makeup_gain
            
            return compressed_audio
            
        except Exception as e:
            logger.error(f"Error in dynamic compression: {e}")
            return audio_data
    
    def _apply_noise_reduction(self, audio_data: np.ndarray, sample_rate: int,
                             noise_reduction: float) -> np.ndarray:
        """Apply noise reduction"""
        try:
            # Spectral subtraction noise reduction
            stft = librosa.stft(audio_data)
            magnitude = np.abs(stft)
            phase = np.angle(stft)
            
            # Estimate noise floor
            noise_floor = np.percentile(magnitude, 20, axis=1, keepdims=True)
            
            # Apply spectral subtraction
            alpha = noise_reduction * 2.0
            magnitude_cleaned = magnitude - alpha * noise_floor
            magnitude_cleaned = np.maximum(magnitude_cleaned, 0.1 * magnitude)
            
            # Reconstruct
            stft_cleaned = magnitude_cleaned * np.exp(1j * phase)
            cleaned_audio = librosa.istft(stft_cleaned)
            
            return cleaned_audio
            
        except Exception as e:
            logger.error(f"Error in noise reduction: {e}")
            return audio_data
    
    def _calculate_quality_score(self, audio_data: np.ndarray, sample_rate: int,
                               original_features: Dict[str, Any]) -> float:
        """Calculate quality score for adapted audio"""
        try:
            # Signal-to-noise ratio
            energy = np.mean(audio_data**2)
            noise_estimate = np.var(np.diff(audio_data))
            snr = energy / (noise_estimate + 1e-8)
            snr_score = min(1.0, snr / 100.0)
            
            # Dynamic range preservation
            current_dr = np.max(np.abs(audio_data)) - np.mean(np.abs(audio_data))
            original_dr = original_features.get('dynamic_range', current_dr)
            dr_score = min(1.0, current_dr / (original_dr + 1e-8))
            
            # Frequency content preservation
            current_centroid = np.mean(librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate))
            original_centroid = original_features.get('spectral_centroid', current_centroid)
            freq_score = 1.0 - abs(current_centroid - original_centroid) / (original_centroid + 1e-8)
            freq_score = max(0.0, min(1.0, freq_score))
            
            # Overall quality score
            quality_score = (snr_score * 0.4 + dr_score * 0.3 + freq_score * 0.3)
            
            return quality_score
            
        except Exception as e:
            logger.error(f"Error calculating quality score: {e}")
            return 0.5
    
    def _estimate_file_size(self, audio_data: np.ndarray, profile: QualityProfile) -> int:
        """Estimate compressed file size"""
        try:
            # Basic calculation based on bitrate and duration
            duration = len(audio_data) / profile.sample_rate
            estimated_bits = profile.bitrate * 1000 * duration  # Convert kbps to bps
            estimated_bytes = int(estimated_bits / 8)
            
            # Apply compression factor based on codec
            codec_factors = {
                'aac': 0.8,
                'mp3': 1.0,
                'opus': 0.7,
                'flac': 1.5
            }
            
            compression_factor = codec_factors.get(profile.codec, 1.0)
            estimated_bytes = int(estimated_bytes * compression_factor)
            
            return estimated_bytes
            
        except Exception as e:
            logger.error(f"Error estimating file size: {e}")
            return 0
    
    def _calculate_quality_trade_offs(self, audio_features: Dict[str, Any],
                                    profile: QualityProfile, 
                                    quality_score: float) -> Dict[str, float]:
        """Calculate quality trade-offs"""
        return {
            'file_size_reduction': 1.0 - profile.bitrate / 512.0,  # Normalized to 512 kbps
            'processing_speed': 1.0 - profile.processing_complexity,
            'battery_efficiency': 1.0 - profile.processing_complexity,
            'bandwidth_efficiency': 1.0 - profile.bitrate / 512.0,
            'latency_improvement': 1.0 - profile.latency_target / 100.0,
            'quality_preservation': quality_score
        }
    
    def _calculate_adaptation_confidence(self, context: AdaptationContext,
                                       profile: QualityProfile,
                                       quality_score: float) -> float:
        """Calculate confidence in adaptation decision"""
        base_confidence = 0.7
        
        # Higher confidence for typical scenarios
        if context.device_type == 'mobile' and profile.name.startswith('mobile'):
            base_confidence += 0.2
        elif context.device_type == 'desktop' and profile.name.startswith('desktop'):
            base_confidence += 0.2
        
        # Quality score influence
        quality_confidence = quality_score * 0.2
        
        # Resource availability influence
        resource_confidence = 0.0
        if context.cpu_usage < 0.7:
            resource_confidence += 0.05
        if context.memory_usage < 0.7:
            resource_confidence += 0.05
        
        total_confidence = base_confidence + quality_confidence + resource_confidence
        
        return min(1.0, total_confidence)
    
    def _record_adaptation(self, context: AdaptationContext, profile: QualityProfile,
                         quality_score: float, processing_time: float):
        """Record adaptation for learning and monitoring"""
        adaptation_record = {
            'timestamp': datetime.now(),
            'context': context,
            'profile': profile.name,
            'quality_score': quality_score,
            'processing_time': processing_time
        }
        
        self.adaptation_history.append(adaptation_record)
        
        # Update performance metrics
        self._update_performance_metrics()
    
    def _update_performance_metrics(self):
        """Update performance metrics based on recent adaptations"""
        if not self.adaptation_history:
            return
        
        recent_adaptations = list(self.adaptation_history)[-100:]  # Last 100 adaptations
        
        # Calculate metrics
        total_time = sum(a['processing_time'] for a in recent_adaptations)
        avg_processing_time = total_time / len(recent_adaptations)
        avg_quality = sum(a['quality_score'] for a in recent_adaptations) / len(recent_adaptations)
        
        self.performance_metrics.update({
            'adaptations_per_second': len(recent_adaptations) / max(total_time, 1),
            'average_processing_time': avg_processing_time,
            'quality_satisfaction_score': avg_quality,
            'bandwidth_efficiency': self._calculate_bandwidth_efficiency(recent_adaptations)
        })
    
    def _calculate_bandwidth_efficiency(self, adaptations: List[Dict]) -> float:
        """Calculate bandwidth efficiency score"""
        if not adaptations:
            return 0.5
        
        # Simplified calculation based on profile choices
        low_bandwidth_count = sum(1 for a in adaptations if 'low' in a['profile'] or 'medium' in a['profile'])
        efficiency = low_bandwidth_count / len(adaptations)
        
        return efficiency
    
    def start_monitoring(self):
        """Start real-time system monitoring"""
        if self._monitoring_active:
            return
        
        self._monitoring_active = True
        self._monitor_thread = threading.Thread(target=self._monitor_system)
        self._monitor_thread.daemon = True
        self._monitor_thread.start()
        
        logger.info("Started system monitoring for adaptive quality")
    
    def stop_monitoring(self):
        """Stop real-time system monitoring"""
        self._monitoring_active = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=1.0)
        
        logger.info("Stopped system monitoring")
    
    def _monitor_system(self):
        """Monitor system resources in real-time"""
        while self._monitoring_active:
            try:
                # Update system metrics (simplified simulation)
                # In real implementation, these would come from system APIs
                self._system_metrics.update({
                    'cpu_usage': min(1.0, self._system_metrics['cpu_usage'] + np.random.normal(0, 0.1)),
                    'memory_usage': min(1.0, self._system_metrics['memory_usage'] + np.random.normal(0, 0.05)),
                    'network_bandwidth': max(0.1, self._system_metrics['network_bandwidth'] + np.random.normal(0, 2.0)),
                    'battery_level': max(0.0, self._system_metrics['battery_level'] - 0.001)  # Slow drain
                })
                
                time.sleep(5)  # Update every 5 seconds
                
            except Exception as e:
                logger.error(f"Error in system monitoring: {e}")
                time.sleep(10)
    
    def get_quality_profiles(self) -> Dict[str, QualityProfile]:
        """Get available quality profiles"""
        return self.quality_profiles.copy()
    
    def add_custom_profile(self, name: str, profile: QualityProfile):
        """Add custom quality profile"""
        self.quality_profiles[name] = profile
        logger.info(f"Added custom quality profile: {name}")
    
    def get_performance_metrics(self) -> Dict[str, float]:
        """Get current performance metrics"""
        return self.performance_metrics.copy()
    
    def get_adaptation_summary(self, time_window: timedelta = timedelta(hours=1)) -> Dict[str, Any]:
        """Get adaptation summary for specified time window"""
        cutoff_time = datetime.now() - time_window
        recent_adaptations = [
            a for a in self.adaptation_history 
            if a['timestamp'] > cutoff_time
        ]
        
        if not recent_adaptations:
            return {'total_adaptations': 0}
        
        # Profile usage statistics
        profile_usage = {}
        for adaptation in recent_adaptations:
            profile = adaptation['profile']
            profile_usage[profile] = profile_usage.get(profile, 0) + 1
        
        return {
            'total_adaptations': len(recent_adaptations),
            'average_quality_score': sum(a['quality_score'] for a in recent_adaptations) / len(recent_adaptations),
            'average_processing_time': sum(a['processing_time'] for a in recent_adaptations) / len(recent_adaptations),
            'profile_usage': profile_usage,
            'most_used_profile': max(profile_usage.items(), key=lambda x: x[1])[0] if profile_usage else None
        }
    
    def save_model(self, model_path: str) -> None:
        """Save the quality prediction model"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Audio quality adapter model saved to {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """Load the quality prediction model"""
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        logger.info(f"Audio quality adapter model loaded from {model_path}")