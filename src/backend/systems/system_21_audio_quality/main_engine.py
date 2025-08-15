"""
System 21: Audio Quality Assessment Engine
Analyzes audio quality metrics including SNR, dynamic range, spectral quality, and distortion.
Provides comprehensive quality scores and improvement recommendations.
"""

import librosa
import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
import yaml
import os
from scipy import signal
from sklearn.preprocessing import StandardScaler
from pathlib import Path
import json
import time
import asyncio
import sys

# Import base engine
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

class AudioQualityEngine(BaseAIEngine):
    """
    Audio Quality Assessment Engine for analyzing and scoring audio quality.
    Provides detailed metrics and recommendations for quality improvement.
    """
    
    def __init__(self):
        """Initialize the Audio Quality Assessment Engine."""
        # Load configuration first
        config = self._load_config()
        
        super().__init__(
            engine_name="Audio Quality Assessment Engine",
            config=config,
            enable_metrics=True
        )
        
        self.system_id = "21"
        self.system_name = "Audio Quality Assessment Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Quality assessment parameters
        self.sample_rate = self.config.get('processing', {}).get('sample_rate', 44100)
        self.window_size = self.config.get('processing', {}).get('window_size', 2048)
        self.quality_thresholds = self.config.get('thresholds', {})
        self.scaler = StandardScaler()
        
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def _load_config(self) -> Dict:
        """Load configuration from config.yaml."""
        config_path = Path(__file__).parent / 'config.yaml'
        
        # Default configuration
        default_config = {
            'processing': {
                'sample_rate': 44100,
                'window_size': 2048,
                'hop_length': 512,
                'batch_size': 1,
                'timeout': 300,
                'max_retries': 3
            },
            'thresholds': {
                'excellent_score': 90,
                'good_score': 80,
                'fair_score': 70,
                'poor_score': 60
            },
            'scoring': {
                'weights': {
                    'snr': 0.25,
                    'dynamic_range': 0.20,
                    'spectral': 0.20,
                    'clipping': 0.20,
                    'distortion': 0.15
                }
            },
            'quality_bands': {
                'low_freq': [20, 250],
                'mid_freq': [250, 4000],
                'high_freq': [4000, 22050]
            }
        }
        
        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    loaded_config = yaml.safe_load(f)
                    if loaded_config:
                        # Merge with defaults
                        for key, value in loaded_config.items():
                            if isinstance(value, dict) and key in default_config:
                                default_config[key].update(value)
                            else:
                                default_config[key] = value
            except Exception as e:
                self.logger.warning(f"Failed to load config.yaml, using defaults: {e}")
        
        return default_config
    
    async def _load_model(self) -> bool:
        """
        Load the AI model(s) for this engine.
        For audio quality assessment, we primarily use librosa which doesn't require model loading.
        """
        try:
            # Verify dependencies are available
            import librosa
            import scipy
            import sklearn
            
            self.logger.info("All required dependencies loaded successfully")
            return True
        except ImportError as e:
            self.logger.error(f"Failed to load dependencies: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input data through the AI system.
        
        Args:
            input_data: Video path or data to process
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult: Standardized processing result
        """
        start_time = time.time()
        
        try:
            # Extract video path and metadata
            if isinstance(input_data, str):
                video_path = input_data
                metadata = kwargs.get('metadata', {})
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path', input_data.get('path'))
                metadata = input_data.get('metadata', {})
            else:
                raise ValueError(f"Unsupported input type: {type(input_data)}")
            
            # Process using existing sync method
            result = self.process_video(video_path, metadata)
            
            processing_time = time.time() - start_time
            result['processing_time'] = processing_time
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time,
                metadata={
                    'system_id': self.system_id,
                    'system_name': self.system_name,
                    'version': self.version
                }
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.logger.error(f"Processing failed: {e}")
            
            return ProcessingResult(
                success=False,
                error=str(e),
                processing_time=processing_time
            )
    
    def process_video(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Main processing method for audio quality assessment.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing quality assessment results
        """
        start_time = time.time()
        
        try:
            # Primary processing with comprehensive metrics
            result = self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            # Fallback to basic processing
            result = self._fallback_process(video_path, metadata)
        
        # Add processing time
        result['processing_time'] = time.time() - start_time
        
        return result
    
    def _primary_process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Primary audio quality assessment using comprehensive metrics."""
        self.logger.info(f"Processing video: {video_path}")
        
        # Extract and load audio
        audio, sr = self._load_audio(video_path)
        duration = len(audio) / sr
        
        # Assess audio quality with all metrics
        quality_metrics = self._assess_audio_quality(audio, sr)
        
        # Calculate overall score
        quality_score = self._calculate_overall_score(quality_metrics)
        
        # Generate recommendations based on metrics
        recommendations = self._generate_recommendations(quality_metrics)
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'duration': duration,
            'sample_rate': sr,
            'quality_score': quality_score,
            'quality_grade': self._get_quality_grade(quality_score),
            'metrics': quality_metrics,
            'recommendations': recommendations,
            'confidence': 0.95,  # High confidence for primary processing
            'metadata': metadata or {}
        }
        
        self.logger.info(f"Quality assessment complete. Score: {quality_score:.1f}, Grade: {result['quality_grade']}")
        
        return result
    
    def _load_audio(self, video_path: str) -> Tuple[np.ndarray, int]:
        """Load audio from video file."""
        try:
            # Try to load with target sample rate
            audio, sr = librosa.load(video_path, sr=self.sample_rate, mono=True)
        except Exception as e:
            self.logger.warning(f"Failed to load at {self.sample_rate}Hz, trying default: {e}")
            # Fallback to default sample rate
            audio, sr = librosa.load(video_path, sr=None, mono=True)
        
        return audio, sr
    
    def _assess_audio_quality(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Comprehensive audio quality assessment."""
        metrics = {}
        
        # Signal-to-Noise Ratio
        metrics['snr'] = self._calculate_snr(audio)
        
        # Dynamic Range
        metrics['dynamic_range'] = self._calculate_dynamic_range(audio)
        
        # Spectral Quality
        metrics['spectral_quality'] = self._assess_spectral_quality(audio, sr)
        
        # Clipping Detection
        metrics['clipping_score'] = self._detect_clipping(audio)
        
        # Frequency Balance
        metrics['frequency_balance'] = self._assess_frequency_balance(audio, sr)
        
        # Loudness Analysis
        metrics['loudness'] = self._analyze_loudness(audio, sr)
        
        # Distortion Assessment
        metrics['distortion'] = self._assess_distortion(audio, sr)
        
        # Noise Floor Analysis
        metrics['noise_floor'] = self._analyze_noise_floor(audio, sr)
        
        return metrics
    
    def _calculate_snr(self, audio: np.ndarray) -> float:
        """Calculate Signal-to-Noise Ratio in dB."""
        # Use energy-based method
        energy = np.square(audio)
        
        # Estimate noise from quieter segments (bottom 10%)
        noise_threshold = np.percentile(energy, 10)
        
        # Separate signal and noise
        signal_mask = energy > noise_threshold
        noise_mask = ~signal_mask
        
        if np.any(noise_mask):
            signal_energy = np.mean(energy[signal_mask]) if np.any(signal_mask) else 0
            noise_energy = np.mean(energy[noise_mask])
            
            if noise_energy > 0 and signal_energy > noise_energy:
                snr_db = 10 * np.log10(signal_energy / noise_energy)
            else:
                snr_db = 100.0 if signal_energy > 0 else 0.0
        else:
            snr_db = 100.0  # No noise detected
        
        return float(np.clip(snr_db, 0, 100))
    
    def _calculate_dynamic_range(self, audio: np.ndarray) -> float:
        """Calculate dynamic range in dB."""
        # Remove silence
        non_silent = audio[np.abs(audio) > 0.001]
        
        if len(non_silent) == 0:
            return 0.0
        
        # Calculate RMS and peak
        rms = np.sqrt(np.mean(np.square(non_silent)))
        peak = np.max(np.abs(non_silent))
        
        if rms > 0 and peak > 0:
            dynamic_range = 20 * np.log10(peak / rms)
        else:
            dynamic_range = 0.0
        
        return float(np.clip(dynamic_range, 0, 60))
    
    def _assess_spectral_quality(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Assess spectral characteristics of audio."""
        # Compute short-time Fourier transform
        D = librosa.stft(audio, n_fft=self.window_size)
        S = np.abs(D)
        
        # Spectral centroid (brightness indicator)
        centroids = librosa.feature.spectral_centroid(S=S, sr=sr)[0]
        centroid_mean = np.mean(centroids)
        centroid_std = np.std(centroids)
        
        # Stability score (lower variation is better)
        if centroid_mean > 0:
            centroid_stability = max(0, 1.0 - (centroid_std / centroid_mean))
        else:
            centroid_stability = 0.0
        
        # Spectral rolloff (frequency below which 95% of energy is contained)
        rolloff = librosa.feature.spectral_rolloff(S=S, sr=sr, roll_percent=0.95)[0]
        rolloff_mean = np.mean(rolloff)
        
        # High-frequency content ratio
        freq_bins = librosa.fft_frequencies(sr=sr, n_fft=self.window_size)
        high_freq_mask = freq_bins > (sr / 4)
        if len(freq_bins) > 0:
            high_freq_energy = np.sum(S[high_freq_mask, :]) / (np.sum(S) + 1e-10)
        else:
            high_freq_energy = 0.0
        
        return {
            'centroid_mean': float(centroid_mean),
            'centroid_stability': float(centroid_stability),
            'spectral_rolloff': float(rolloff_mean),
            'high_freq_content': float(high_freq_energy),
            'spectral_bandwidth': float(np.mean(librosa.feature.spectral_bandwidth(S=S, sr=sr)))
        }
    
    def _detect_clipping(self, audio: np.ndarray) -> float:
        """Detect audio clipping artifacts."""
        # Check for samples near maximum amplitude
        max_amplitude = np.max(np.abs(audio))
        
        if max_amplitude > 0:
            # Normalize to check clipping
            normalized = audio / max_amplitude
            
            # Count samples above clipping threshold
            clipping_threshold = 0.95
            clipped_samples = np.sum(np.abs(normalized) > clipping_threshold)
            total_samples = len(audio)
            
            # Calculate clipping ratio
            clipping_ratio = clipped_samples / total_samples
            
            # Convert to quality score (0-1, higher is better)
            clipping_score = max(0.0, 1.0 - (clipping_ratio * 100))
        else:
            clipping_score = 1.0
        
        return float(clipping_score)
    
    def _assess_frequency_balance(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Assess frequency balance across different bands."""
        # Compute power spectral density
        freqs, psd = signal.welch(audio, sr, nperseg=min(len(audio), 4096))
        
        # Define frequency bands from config
        bands_config = self.config.get('quality_bands', {})
        bands = {
            'low': tuple(bands_config.get('low_freq', [20, 250])),
            'mid': tuple(bands_config.get('mid_freq', [250, 4000])),
            'high': tuple(bands_config.get('high_freq', [4000, sr//2]))
        }
        
        band_powers = {}
        for band_name, (low, high) in bands.items():
            # Find frequency bins in range
            band_mask = (freqs >= low) & (freqs <= min(high, sr/2))
            if np.any(band_mask):
                band_power = np.sum(psd[band_mask])
            else:
                band_power = 0.0
            band_powers[band_name] = float(band_power)
        
        # Calculate balance ratios
        total_power = sum(band_powers.values())
        if total_power > 0:
            balance = {
                f'{band}_ratio': power/total_power 
                for band, power in band_powers.items()
            }
        else:
            balance = {'low_ratio': 0.33, 'mid_ratio': 0.33, 'high_ratio': 0.34}
        
        # Add absolute power levels in dB
        for band, power in band_powers.items():
            if power > 0:
                balance[f'{band}_power_db'] = float(10 * np.log10(power))
            else:
                balance[f'{band}_power_db'] = -100.0
        
        return balance
    
    def _analyze_loudness(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Analyze loudness characteristics."""
        # Overall RMS
        rms = np.sqrt(np.mean(np.square(audio)))
        
        # Peak amplitude
        peak = np.max(np.abs(audio))
        
        # Calculate LUFS-like integrated loudness
        # Use 400ms blocks with 75% overlap
        block_size = int(0.4 * sr)  # 400ms
        hop_size = int(0.1 * sr)    # 100ms
        
        if len(audio) > block_size:
            blocks = []
            for i in range(0, len(audio) - block_size, hop_size):
                block = audio[i:i+block_size]
                block_power = np.mean(np.square(block))
                if block_power > 0:
                    blocks.append(block_power)
            
            if blocks:
                # Sort blocks by power
                blocks_sorted = sorted(blocks)
                
                # Gated loudness (ignore quiet blocks below -70 LUFS)
                gate_threshold = 10**(-70/10)  # -70 dB threshold
                gated_blocks = [b for b in blocks_sorted if b > gate_threshold]
                
                if gated_blocks:
                    # Calculate loudness range
                    loudness_range = 10 * np.log10(gated_blocks[-1] / gated_blocks[0])
                    integrated_loudness = 10 * np.log10(np.mean(gated_blocks))
                else:
                    loudness_range = 0.0
                    integrated_loudness = -100.0
            else:
                loudness_range = 0.0
                integrated_loudness = -100.0
        else:
            loudness_range = 0.0
            integrated_loudness = -100.0 if rms == 0 else 20 * np.log10(rms)
        
        return {
            'rms_level': float(20 * np.log10(rms + 1e-10)),
            'peak_level': float(20 * np.log10(peak + 1e-10)),
            'loudness_range': float(loudness_range),
            'integrated_loudness': float(integrated_loudness),
            'crest_factor': float(20 * np.log10(peak / (rms + 1e-10)))
        }
    
    def _assess_distortion(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Assess harmonic distortion in audio."""
        # Perform FFT
        fft_size = min(len(audio), 8192)
        if len(audio) >= fft_size:
            # Take a representative segment
            mid_point = len(audio) // 2
            segment = audio[mid_point:mid_point+fft_size]
            
            # Apply window (use get_window for compatibility)
            window = signal.get_window('hann', len(segment))
            windowed = segment * window
            
            # Compute FFT
            fft = np.fft.rfft(windowed)
            magnitude = np.abs(fft)
            freqs = np.fft.rfftfreq(len(windowed), 1/sr)
            
            # Find peaks (potential fundamentals and harmonics)
            peaks, properties = signal.find_peaks(
                magnitude, 
                height=np.max(magnitude) * 0.1,
                distance=20
            )
            
            if len(peaks) > 0:
                # Assume first peak is fundamental
                fundamental_idx = peaks[0]
                fundamental_freq = freqs[fundamental_idx]
                fundamental_power = magnitude[fundamental_idx] ** 2
                
                # Find harmonics
                harmonic_power = 0
                for harmonic_num in range(2, 6):  # Check up to 5th harmonic
                    harmonic_freq = fundamental_freq * harmonic_num
                    # Find closest frequency bin
                    if harmonic_freq < sr/2:
                        harmonic_idx = np.argmin(np.abs(freqs - harmonic_freq))
                        if harmonic_idx in peaks:
                            harmonic_power += magnitude[harmonic_idx] ** 2
                
                # Calculate THD
                if fundamental_power > 0:
                    thd = np.sqrt(harmonic_power / fundamental_power)
                else:
                    thd = 0.0
            else:
                thd = 0.0
        else:
            thd = 0.0
        
        # Convert to percentage and quality score
        thd_percent = float(thd * 100)
        distortion_score = float(max(0.0, 1.0 - thd))
        
        return {
            'thd_percent': thd_percent,
            'distortion_score': distortion_score,
            'quality_assessment': 'Good' if thd_percent < 1 else 'Fair' if thd_percent < 5 else 'Poor'
        }
    
    def _analyze_noise_floor(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Analyze the noise floor of the audio."""
        # Find quiet sections (bottom 5% of energy)
        frame_size = int(0.05 * sr)  # 50ms frames
        
        if len(audio) > frame_size:
            frame_energies = []
            for i in range(0, len(audio) - frame_size, frame_size):
                frame = audio[i:i+frame_size]
                energy = np.mean(np.square(frame))
                frame_energies.append(energy)
            
            if frame_energies:
                # Sort and take bottom 5%
                sorted_energies = sorted(frame_energies)
                noise_samples = int(len(sorted_energies) * 0.05)
                noise_floor_energy = np.mean(sorted_energies[:max(1, noise_samples)])
                
                # Convert to dB
                if noise_floor_energy > 0:
                    noise_floor_db = 10 * np.log10(noise_floor_energy)
                else:
                    noise_floor_db = -100.0
            else:
                noise_floor_db = -100.0
        else:
            # Too short to analyze
            noise_floor_db = -100.0
        
        return {
            'noise_floor_db': float(noise_floor_db),
            'quality': 'Excellent' if noise_floor_db < -60 else 'Good' if noise_floor_db < -40 else 'Fair'
        }
    
    def _calculate_overall_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate overall quality score (0-100)."""
        weights = self.config.get('scoring', {}).get('weights', {
            'snr': 0.25,
            'dynamic_range': 0.20,
            'spectral': 0.20,
            'clipping': 0.20,
            'distortion': 0.15
        })
        
        # Normalize individual metrics to 0-1 scale
        normalized_scores = {}
        
        # SNR score (0-60 dB mapped to 0-1)
        normalized_scores['snr'] = min(1.0, max(0.0, metrics.get('snr', 0) / 60.0))
        
        # Dynamic range score (0-40 dB mapped to 0-1)
        normalized_scores['dynamic_range'] = min(1.0, max(0.0, metrics.get('dynamic_range', 0) / 40.0))
        
        # Spectral quality (already 0-1)
        spectral = metrics.get('spectral_quality', {})
        normalized_scores['spectral'] = spectral.get('centroid_stability', 0.5)
        
        # Clipping score (already 0-1)
        normalized_scores['clipping'] = metrics.get('clipping_score', 0.5)
        
        # Distortion score (already 0-1)
        distortion = metrics.get('distortion', {})
        normalized_scores['distortion'] = distortion.get('distortion_score', 0.5)
        
        # Calculate weighted average
        total_weight = sum(weights.values())
        if total_weight > 0:
            overall_score = sum(
                normalized_scores.get(metric, 0.5) * weights.get(metric, 0.2)
                for metric in weights.keys()
            ) / total_weight
        else:
            overall_score = 0.5
        
        # Convert to 0-100 scale
        return float(overall_score * 100)
    
    def _get_quality_grade(self, score: float) -> str:
        """Convert quality score to letter grade."""
        thresholds = self.config.get('thresholds', {})
        
        if score >= thresholds.get('excellent_score', 90):
            return "A"
        elif score >= thresholds.get('good_score', 80):
            return "B"
        elif score >= thresholds.get('fair_score', 70):
            return "C"
        elif score >= thresholds.get('poor_score', 60):
            return "D"
        else:
            return "F"
    
    def _generate_recommendations(self, metrics: Dict[str, Any]) -> List[str]:
        """Generate quality improvement recommendations."""
        recommendations = []
        
        # SNR recommendations
        snr = metrics.get('snr', 100)
        if snr < 20:
            recommendations.append("⚠️ Low signal-to-noise ratio detected - apply noise reduction")
        elif snr < 40:
            recommendations.append("Consider noise reduction for cleaner audio")
        
        # Clipping recommendations
        clipping = metrics.get('clipping_score', 1.0)
        if clipping < 0.9:
            recommendations.append("⚠️ Audio clipping detected - reduce input levels")
        elif clipping < 0.95:
            recommendations.append("Minor clipping detected - check peak levels")
        
        # Dynamic range recommendations
        dr = metrics.get('dynamic_range', 30)
        if dr < 10:
            recommendations.append("⚠️ Very low dynamic range - avoid over-compression")
        elif dr < 20:
            recommendations.append("Consider reducing compression for better dynamics")
        elif dr > 50:
            recommendations.append("Very high dynamic range - consider gentle compression")
        
        # Frequency balance recommendations
        balance = metrics.get('frequency_balance', {})
        low_ratio = balance.get('low_ratio', 0.33)
        high_ratio = balance.get('high_ratio', 0.33)
        
        if low_ratio > 0.6:
            recommendations.append("Excessive low-frequency content - apply high-pass filter")
        elif low_ratio < 0.1:
            recommendations.append("Lacking low-frequency content - check for filtering issues")
        
        if high_ratio < 0.1:
            recommendations.append("Limited high-frequency content - check sample rate or filtering")
        elif high_ratio > 0.5:
            recommendations.append("Excessive high-frequency content - consider gentle high-shelf EQ")
        
        # Distortion recommendations
        distortion = metrics.get('distortion', {})
        thd = distortion.get('thd_percent', 0)
        if thd > 5:
            recommendations.append("⚠️ High harmonic distortion - check signal chain")
        elif thd > 1:
            recommendations.append("Moderate distortion detected - review processing chain")
        
        # Loudness recommendations
        loudness = metrics.get('loudness', {})
        integrated = loudness.get('integrated_loudness', -23)
        if integrated < -30:
            recommendations.append("Audio level is quite low - consider normalization")
        elif integrated > -10:
            recommendations.append("Audio level is very high - check for over-limiting")
        
        # Noise floor recommendations
        noise_floor = metrics.get('noise_floor', {})
        noise_db = noise_floor.get('noise_floor_db', -60)
        if noise_db > -40:
            recommendations.append("⚠️ High noise floor detected - check recording environment")
        elif noise_db > -50:
            recommendations.append("Moderate noise floor - consider gating or expansion")
        
        if not recommendations:
            recommendations.append("✅ Audio quality is excellent - no improvements needed")
        
        return recommendations
    
    def _fallback_process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Fallback processing with basic quality assessment."""
        self.logger.warning("Using fallback processing for audio quality assessment")
        
        try:
            # Try basic audio loading
            audio, sr = librosa.load(video_path, sr=22050, mono=True)
            duration = len(audio) / sr
            
            # Basic metrics
            rms = np.sqrt(np.mean(np.square(audio)))
            peak = np.max(np.abs(audio))
            
            # Simple quality scoring
            basic_score = 50.0  # Start with neutral score
            
            # Adjust based on basic metrics
            if peak > 0.95:
                basic_score -= 20  # Penalty for clipping
            elif peak < 0.1:
                basic_score -= 10  # Penalty for very low level
            
            if rms > 0.3:
                basic_score += 10  # Bonus for good average level
            elif rms < 0.01:
                basic_score -= 10  # Penalty for very quiet
            
            # Simple dynamic range estimate
            if peak > 0 and rms > 0:
                simple_dr = peak / rms
                if simple_dr > 10:
                    basic_score += 10  # Good dynamic range
            
            # Clamp score
            basic_score = max(0, min(100, basic_score))
            
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'duration': duration,
                'quality_score': basic_score,
                'quality_grade': self._get_quality_grade(basic_score),
                'fallback_mode': True,
                'basic_metrics': {
                    'rms_level': float(rms),
                    'peak_level': float(peak),
                    'sample_rate': sr
                },
                'recommendations': [
                    "ℹ️ Basic quality assessment only - full analysis unavailable",
                    "Check audio levels and avoid clipping" if peak > 0.9 else "Audio levels appear acceptable"
                ],
                'confidence': 0.5
            }
            
        except Exception as e:
            self.logger.error(f"Fallback processing failed: {e}")
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'error': str(e),
                'quality_score': 0,
                'quality_grade': 'F',
                'recommendations': ["❌ Unable to assess audio quality"],
                'confidence': 0.0
            }
    
    async def health_check(self) -> bool:
        """Health check for the audio quality assessment system."""
        try:
            # Check dependencies
            dependencies = self._check_dependencies()
            if not all(dependencies.values()):
                self.logger.warning("Some dependencies are missing")
                return False
            
            # Check if config is loaded
            if not self.config:
                self.logger.error("Configuration not loaded")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return False
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        
        required_modules = {
            'librosa': 'librosa',
            'scipy': 'scipy',
            'sklearn': 'scikit-learn',
            'yaml': 'PyYAML',
            'soundfile': 'soundfile'
        }
        
        for module_name, package_name in required_modules.items():
            try:
                __import__(module_name)
                dependencies[package_name] = True
            except ImportError:
                dependencies[package_name] = False
                self.logger.warning(f"Missing dependency: {package_name}")
        
        return dependencies


# Compatibility alias for the old class name
AudioQualityAssessmentEngine = AudioQualityEngine

# Auto-registration when module is imported
if __name__ != "__main__":
    # Register with the system when imported
    engine_instance = AudioQualityEngine()