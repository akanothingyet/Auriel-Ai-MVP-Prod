"""
Audio Enhancer - Audio Intelligence System

Automatic audio enhancement using AI and signal processing techniques.
Intelligently improves audio quality, dynamics, and engagement potential.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import logging
from scipy import signal
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)

@dataclass
class EnhancementResult:
    """Result of audio enhancement process"""
    enhanced_audio: np.ndarray
    enhancements_applied: List[str]
    quality_improvement: float
    processing_time: float
    enhancement_details: Dict[str, Any]
    confidence_score: float

@dataclass
class EnhancementSettings:
    """Settings for audio enhancement"""
    enable_noise_reduction: bool = True
    enable_dynamic_range_compression: bool = True
    enable_eq_enhancement: bool = True
    enable_stereo_enhancement: bool = True
    enable_harmonic_enhancement: bool = True
    target_platform: str = 'tiktok'
    quality_target: float = 0.8
    preserve_original: bool = True

class AudioEnhancementModel(nn.Module):
    """Neural network for intelligent audio enhancement"""
    
    def __init__(self, input_size: int = 128, hidden_size: int = 256):
        super().__init__()
        
        self.feature_encoder = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.enhancement_predictor = nn.Sequential(
            nn.Linear(hidden_size // 2, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 10),  # 10 enhancement parameters
            nn.Sigmoid()
        )
        
        self.quality_predictor = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        encoded = self.feature_encoder(x)
        enhancement_params = self.enhancement_predictor(encoded)
        quality_score = self.quality_predictor(encoded)
        return enhancement_params, quality_score

class AudioEnhancer:
    """Intelligent audio enhancement system"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = AudioEnhancementModel()
        self.scaler = StandardScaler()
        
        # Platform-specific enhancement profiles
        self.platform_profiles = {
            'tiktok': {
                'compression_ratio': 3.0,
                'eq_boost_frequencies': [800, 1200, 2400],
                'eq_boost_gains': [2, 3, 1],
                'stereo_width': 0.8,
                'noise_reduction_strength': 0.7,
                'dynamic_range_target': 0.6
            },
            'youtube': {
                'compression_ratio': 2.0,
                'eq_boost_frequencies': [400, 1000, 3000],
                'eq_boost_gains': [1, 2, 1],
                'stereo_width': 1.0,
                'noise_reduction_strength': 0.5,
                'dynamic_range_target': 0.8
            },
            'instagram': {
                'compression_ratio': 2.5,
                'eq_boost_frequencies': [600, 1500, 2800],
                'eq_boost_gains': [1.5, 2.5, 1.2],
                'stereo_width': 0.9,
                'noise_reduction_strength': 0.6,
                'dynamic_range_target': 0.7
            }
        }
        
        if model_path:
            self.load_model(model_path)
    
    def enhance_audio(self, audio_data: np.ndarray, 
                     sample_rate: int = 22050,
                     settings: Optional[EnhancementSettings] = None) -> EnhancementResult:
        """
        Enhance audio using intelligent processing
        
        Args:
            audio_data: Input audio data
            sample_rate: Sample rate of audio
            settings: Enhancement settings
            
        Returns:
            EnhancementResult with enhanced audio and metadata
        """
        start_time = datetime.now()
        settings = settings or EnhancementSettings()
        
        try:
            # Analyze audio characteristics
            audio_features = self._extract_audio_features(audio_data, sample_rate)
            
            # Get AI enhancement recommendations
            enhancement_params = self._get_ai_enhancement_params(audio_features, settings.target_platform)
            
            # Apply enhancements
            enhanced_audio = audio_data.copy()
            enhancements_applied = []
            enhancement_details = {}
            
            # Noise reduction
            if settings.enable_noise_reduction:
                enhanced_audio, noise_reduction_gain = self._apply_noise_reduction(
                    enhanced_audio, sample_rate, enhancement_params.get('noise_reduction', 0.5)
                )
                enhancements_applied.append('noise_reduction')
                enhancement_details['noise_reduction_gain'] = noise_reduction_gain
            
            # Dynamic range compression
            if settings.enable_dynamic_range_compression:
                enhanced_audio, compression_ratio = self._apply_compression(
                    enhanced_audio, enhancement_params.get('compression', 0.6)
                )
                enhancements_applied.append('dynamic_compression')
                enhancement_details['compression_ratio'] = compression_ratio
            
            # EQ enhancement
            if settings.enable_eq_enhancement:
                enhanced_audio, eq_settings = self._apply_eq_enhancement(
                    enhanced_audio, sample_rate, settings.target_platform, enhancement_params
                )
                enhancements_applied.append('eq_enhancement')
                enhancement_details['eq_settings'] = eq_settings
            
            # Stereo enhancement
            if settings.enable_stereo_enhancement and len(enhanced_audio.shape) > 1:
                enhanced_audio, stereo_width = self._apply_stereo_enhancement(
                    enhanced_audio, enhancement_params.get('stereo_width', 0.8)
                )
                enhancements_applied.append('stereo_enhancement')
                enhancement_details['stereo_width'] = stereo_width
            
            # Harmonic enhancement
            if settings.enable_harmonic_enhancement:
                enhanced_audio, harmonic_gain = self._apply_harmonic_enhancement(
                    enhanced_audio, sample_rate, enhancement_params.get('harmonic_boost', 0.3)
                )
                enhancements_applied.append('harmonic_enhancement')
                enhancement_details['harmonic_gain'] = harmonic_gain
            
            # Calculate quality improvement
            original_quality = self._calculate_audio_quality(audio_data, sample_rate)
            enhanced_quality = self._calculate_audio_quality(enhanced_audio, sample_rate)
            quality_improvement = enhanced_quality - original_quality
            
            # Calculate confidence score
            confidence_score = self._calculate_enhancement_confidence(
                audio_features, enhancement_params, quality_improvement
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return EnhancementResult(
                enhanced_audio=enhanced_audio,
                enhancements_applied=enhancements_applied,
                quality_improvement=quality_improvement,
                processing_time=processing_time,
                enhancement_details=enhancement_details,
                confidence_score=confidence_score
            )
            
        except Exception as e:
            logger.error(f"Error enhancing audio: {e}")
            raise
    
    def _extract_audio_features(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        """Extract features for enhancement analysis"""
        try:
            # Basic audio metrics
            rms_energy = np.sqrt(np.mean(audio_data**2))
            peak_amplitude = np.max(np.abs(audio_data))
            dynamic_range = peak_amplitude - np.mean(np.abs(audio_data))
            
            # Spectral features
            stft = librosa.stft(audio_data)
            magnitude = np.abs(stft)
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate))
            spectral_rolloff = np.mean(librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate))
            spectral_bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate))
            
            # Zero crossing rate (indicates noisiness)
            zcr = np.mean(librosa.feature.zero_crossing_rate(audio_data))
            
            # Harmonic-percussive separation
            harmonic, percussive = librosa.effects.hpss(audio_data)
            harmonic_ratio = np.sum(harmonic**2) / np.sum(audio_data**2)
            
            # Tempo and rhythm
            tempo, _ = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            
            # MFCCs for timbral characteristics
            mfccs = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=13)
            mfcc_mean = np.mean(mfccs, axis=1)
            
            return {
                'rms_energy': float(rms_energy),
                'peak_amplitude': float(peak_amplitude),
                'dynamic_range': float(dynamic_range),
                'spectral_centroid': float(spectral_centroid),
                'spectral_rolloff': float(spectral_rolloff),
                'spectral_bandwidth': float(spectral_bandwidth),
                'zero_crossing_rate': float(zcr),
                'harmonic_ratio': float(harmonic_ratio),
                'tempo': float(tempo),
                'mfcc_mean': mfcc_mean.tolist(),
                'audio_length': len(audio_data) / sample_rate
            }
            
        except Exception as e:
            logger.error(f"Error extracting audio features: {e}")
            return {}
    
    def _get_ai_enhancement_params(self, audio_features: Dict[str, Any], platform: str) -> Dict[str, float]:
        """Get AI-recommended enhancement parameters"""
        try:
            # Prepare feature vector for AI model
            feature_vector = self._prepare_feature_vector(audio_features)
            
            with torch.no_grad():
                enhancement_params, quality_prediction = self.model(feature_vector)
                
                # Convert to parameter dictionary
                param_names = [
                    'noise_reduction', 'compression', 'eq_low', 'eq_mid', 'eq_high',
                    'stereo_width', 'harmonic_boost', 'reverb', 'saturation', 'brightness'
                ]
                
                ai_params = {
                    name: float(param) for name, param in zip(param_names, enhancement_params[0])
                }
                
                # Blend with platform-specific settings
                platform_profile = self.platform_profiles.get(platform, self.platform_profiles['tiktok'])
                
                # Adjust parameters based on platform
                ai_params['compression'] *= platform_profile['compression_ratio'] / 3.0
                ai_params['stereo_width'] *= platform_profile['stereo_width']
                ai_params['noise_reduction'] *= platform_profile['noise_reduction_strength']
                
                return ai_params
                
        except Exception as e:
            logger.error(f"Error getting AI enhancement params: {e}")
            # Return default parameters
            return {
                'noise_reduction': 0.5,
                'compression': 0.6,
                'eq_low': 0.3,
                'eq_mid': 0.4,
                'eq_high': 0.3,
                'stereo_width': 0.8,
                'harmonic_boost': 0.3,
                'reverb': 0.1,
                'saturation': 0.2,
                'brightness': 0.3
            }
    
    def _prepare_feature_vector(self, audio_features: Dict[str, Any]) -> torch.Tensor:
        """Prepare feature vector for AI model"""
        features = [
            audio_features.get('rms_energy', 0),
            audio_features.get('peak_amplitude', 0),
            audio_features.get('dynamic_range', 0),
            audio_features.get('spectral_centroid', 0) / 4000.0,  # Normalize
            audio_features.get('spectral_rolloff', 0) / 8000.0,
            audio_features.get('spectral_bandwidth', 0) / 2000.0,
            audio_features.get('zero_crossing_rate', 0),
            audio_features.get('harmonic_ratio', 0),
            audio_features.get('tempo', 120) / 200.0,  # Normalize
            audio_features.get('audio_length', 30) / 60.0  # Normalize to minutes
        ]
        
        # Add MFCC features if available
        mfcc_mean = audio_features.get('mfcc_mean', [0] * 13)
        features.extend(mfcc_mean[:13])  # Ensure exactly 13 MFCCs
        
        # Pad to expected input size
        target_size = 128
        if len(features) > target_size:
            features = features[:target_size]
        elif len(features) < target_size:
            features.extend([0.0] * (target_size - len(features)))
        
        return torch.tensor(features, dtype=torch.float32).unsqueeze(0)
    
    def _apply_noise_reduction(self, audio_data: np.ndarray, sample_rate: int, 
                              strength: float) -> Tuple[np.ndarray, float]:
        """Apply intelligent noise reduction"""
        try:
            # Spectral gating noise reduction
            stft = librosa.stft(audio_data)
            magnitude = np.abs(stft)
            phase = np.angle(stft)
            
            # Estimate noise floor
            noise_floor = np.percentile(magnitude, 10, axis=1, keepdims=True)
            
            # Apply spectral gating
            gate_threshold = noise_floor * (1 + strength * 3)
            magnitude_gated = np.where(magnitude > gate_threshold, magnitude, magnitude * 0.1)
            
            # Reconstruct audio
            stft_enhanced = magnitude_gated * np.exp(1j * phase)
            enhanced_audio = librosa.istft(stft_enhanced)
            
            # Calculate noise reduction gain
            noise_reduction_gain = 1.0 - np.mean(magnitude_gated) / np.mean(magnitude)
            
            return enhanced_audio, float(noise_reduction_gain)
            
        except Exception as e:
            logger.error(f"Error in noise reduction: {e}")
            return audio_data, 0.0
    
    def _apply_compression(self, audio_data: np.ndarray, compression_amount: float) -> Tuple[np.ndarray, float]:
        """Apply dynamic range compression"""
        try:
            # Simple dynamic range compression
            threshold = 0.5
            ratio = 1 + compression_amount * 3  # 1:1 to 4:1 ratio
            
            # Find peaks above threshold
            peaks = np.abs(audio_data) > threshold
            
            # Apply compression to peaks
            compressed_audio = audio_data.copy()
            compressed_audio[peaks] = np.sign(audio_data[peaks]) * (
                threshold + (np.abs(audio_data[peaks]) - threshold) / ratio
            )
            
            # Makeup gain
            makeup_gain = 1.0 / (1.0 - compression_amount * 0.3)
            compressed_audio *= makeup_gain
            
            # Prevent clipping
            compressed_audio = np.clip(compressed_audio, -1.0, 1.0)
            
            return compressed_audio, float(ratio)
            
        except Exception as e:
            logger.error(f"Error in compression: {e}")
            return audio_data, 1.0
    
    def _apply_eq_enhancement(self, audio_data: np.ndarray, sample_rate: int, 
                             platform: str, enhancement_params: Dict[str, float]) -> Tuple[np.ndarray, Dict[str, Any]]:
        """Apply EQ enhancement based on platform"""
        try:
            platform_profile = self.platform_profiles.get(platform, self.platform_profiles['tiktok'])
            
            # Get frequency response
            freqs = np.fft.fftfreq(len(audio_data), 1/sample_rate)
            fft = np.fft.fft(audio_data)
            
            # Apply EQ boosts
            eq_settings = {}
            for freq, gain in zip(platform_profile['eq_boost_frequencies'], platform_profile['eq_boost_gains']):
                # Create bell filter around frequency
                bandwidth = freq * 0.5  # Q factor of 2
                boost_factor = 1.0 + (gain * enhancement_params.get('eq_mid', 0.4))
                
                # Apply boost
                freq_mask = np.abs(freqs - freq) < bandwidth
                fft[freq_mask] *= boost_factor
                
                eq_settings[f'freq_{freq}hz'] = boost_factor
            
            # Reconstruct audio
            enhanced_audio = np.real(np.fft.ifft(fft))
            
            return enhanced_audio, eq_settings
            
        except Exception as e:
            logger.error(f"Error in EQ enhancement: {e}")
            return audio_data, {}
    
    def _apply_stereo_enhancement(self, audio_data: np.ndarray, 
                                 stereo_width: float) -> Tuple[np.ndarray, float]:
        """Apply stereo width enhancement"""
        try:
            if len(audio_data.shape) < 2:
                # Convert mono to stereo first
                stereo_audio = np.column_stack([audio_data, audio_data])
            else:
                stereo_audio = audio_data.copy()
            
            # Extract mid and side components
            mid = (stereo_audio[:, 0] + stereo_audio[:, 1]) / 2
            side = (stereo_audio[:, 0] - stereo_audio[:, 1]) / 2
            
            # Enhance stereo width
            enhanced_side = side * stereo_width
            
            # Reconstruct stereo
            left = mid + enhanced_side
            right = mid - enhanced_side
            
            enhanced_stereo = np.column_stack([left, right])
            
            return enhanced_stereo, float(stereo_width)
            
        except Exception as e:
            logger.error(f"Error in stereo enhancement: {e}")
            return audio_data, 1.0
    
    def _apply_harmonic_enhancement(self, audio_data: np.ndarray, sample_rate: int, 
                                   harmonic_boost: float) -> Tuple[np.ndarray, float]:
        """Apply harmonic enhancement"""
        try:
            # Separate harmonic and percussive components
            harmonic, percussive = librosa.effects.hpss(audio_data)
            
            # Enhance harmonics
            enhanced_harmonic = harmonic * (1.0 + harmonic_boost)
            
            # Recombine
            enhanced_audio = enhanced_harmonic + percussive
            
            return enhanced_audio, float(harmonic_boost)
            
        except Exception as e:
            logger.error(f"Error in harmonic enhancement: {e}")
            return audio_data, 0.0
    
    def _calculate_audio_quality(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate audio quality score"""
        try:
            # Signal-to-noise ratio estimation
            energy = np.mean(audio_data**2)
            noise_estimate = np.var(np.diff(audio_data))  # High-frequency content as noise proxy
            snr = energy / (noise_estimate + 1e-8)
            snr_score = min(1.0, snr / 100.0)
            
            # Dynamic range
            dynamic_range = np.max(np.abs(audio_data)) - np.mean(np.abs(audio_data))
            dr_score = min(1.0, dynamic_range / 0.5)
            
            # Spectral quality
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate))
            spectral_score = min(1.0, spectral_centroid / 4000.0)
            
            # Overall quality score
            quality_score = (snr_score * 0.4 + dr_score * 0.3 + spectral_score * 0.3)
            
            return quality_score
            
        except Exception as e:
            logger.error(f"Error calculating audio quality: {e}")
            return 0.5
    
    def _calculate_enhancement_confidence(self, audio_features: Dict[str, Any], 
                                        enhancement_params: Dict[str, float], 
                                        quality_improvement: float) -> float:
        """Calculate confidence in enhancement results"""
        try:
            # Base confidence on audio characteristics
            base_confidence = 0.5
            
            # Higher confidence for audio with clear issues
            if audio_features.get('zero_crossing_rate', 0) > 0.1:  # Noisy audio
                base_confidence += 0.2
            
            if audio_features.get('dynamic_range', 0) < 0.2:  # Low dynamic range
                base_confidence += 0.2
            
            # Confidence based on quality improvement
            improvement_confidence = min(0.3, quality_improvement * 3)
            
            # Confidence based on parameter stability
            param_variance = np.var(list(enhancement_params.values()))
            stability_confidence = max(0.0, 0.2 - param_variance)
            
            total_confidence = base_confidence + improvement_confidence + stability_confidence
            
            return min(1.0, total_confidence)
            
        except Exception as e:
            logger.error(f"Error calculating enhancement confidence: {e}")
            return 0.5
    
    def get_enhancement_preview(self, audio_data: np.ndarray, sample_rate: int, 
                               platform: str) -> Dict[str, Any]:
        """Get preview of what enhancements would be applied"""
        try:
            audio_features = self._extract_audio_features(audio_data, sample_rate)
            enhancement_params = self._get_ai_enhancement_params(audio_features, platform)
            
            platform_profile = self.platform_profiles.get(platform, self.platform_profiles['tiktok'])
            
            return {
                'recommended_enhancements': {
                    'noise_reduction': enhancement_params.get('noise_reduction', 0) > 0.3,
                    'compression': enhancement_params.get('compression', 0) > 0.4,
                    'eq_boost': any(g > 1.5 for g in platform_profile['eq_boost_gains']),
                    'stereo_enhancement': enhancement_params.get('stereo_width', 0) > 0.6,
                    'harmonic_boost': enhancement_params.get('harmonic_boost', 0) > 0.2
                },
                'enhancement_strength': {
                    'noise_reduction': enhancement_params.get('noise_reduction', 0),
                    'compression': enhancement_params.get('compression', 0),
                    'eq_boost': np.mean(platform_profile['eq_boost_gains']) - 1.0,
                    'stereo_width': enhancement_params.get('stereo_width', 0),
                    'harmonic_boost': enhancement_params.get('harmonic_boost', 0)
                },
                'predicted_quality_gain': self._estimate_quality_improvement(audio_features, enhancement_params),
                'processing_time_estimate': self._estimate_processing_time(len(audio_data), sample_rate),
                'platform_optimization': platform
            }
            
        except Exception as e:
            logger.error(f"Error generating enhancement preview: {e}")
            return {'error': str(e)}
    
    def _estimate_quality_improvement(self, audio_features: Dict[str, Any], 
                                    enhancement_params: Dict[str, float]) -> float:
        """Estimate quality improvement from enhancement parameters"""
        base_improvement = 0.1
        
        # Higher improvement for problematic audio
        if audio_features.get('zero_crossing_rate', 0) > 0.1:
            base_improvement += enhancement_params.get('noise_reduction', 0) * 0.3
        
        if audio_features.get('dynamic_range', 0) < 0.2:
            base_improvement += enhancement_params.get('compression', 0) * 0.2
        
        return min(0.5, base_improvement)  # Cap at 50% improvement
    
    def _estimate_processing_time(self, audio_length: int, sample_rate: int) -> float:
        """Estimate processing time for enhancement"""
        duration_seconds = audio_length / sample_rate
        # Base processing time: ~0.1x real-time
        return duration_seconds * 0.1
    
    def save_model(self, model_path: str) -> None:
        """Save the enhancement model"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Audio enhancement model saved to {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """Load the enhancement model"""
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        logger.info(f"Audio enhancement model loaded from {model_path}")