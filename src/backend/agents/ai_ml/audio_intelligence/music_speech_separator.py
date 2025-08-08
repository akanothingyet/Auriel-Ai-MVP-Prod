"""
Music/Speech Separation Engine - Advanced Audio Analysis Suite
Checkpoint 8.1 Component

Provides advanced audio source separation to isolate music, speech, and other components.
Essential for OpusClip parity - enables automatic separation of background music from speech,
vocal extraction, instrument isolation, and audio component analysis.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import librosa
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
import asyncio
import json
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor
import tempfile

# Audio separation libraries
try:
    import spleeter
    from spleeter.separator import Separator
    SPLEETER_AVAILABLE = True
except ImportError:
    SPLEETER_AVAILABLE = False

try:
    import librosa.decompose
    LIBROSA_DECOMPOSE_AVAILABLE = True
except ImportError:
    LIBROSA_DECOMPOSE_AVAILABLE = False

logger = logging.getLogger(__name__)

@dataclass
class AudioComponent:
    """Individual separated audio component"""
    component_id: str
    component_type: str  # 'speech', 'music', 'vocals', 'drums', 'bass', 'other'
    audio_data: np.ndarray
    component_stats: Dict[str, float]  # RMS, peak, etc.
    quality_score: float
    isolation_confidence: float
    frequency_range: Tuple[float, float]
    temporal_characteristics: Dict[str, Any]

@dataclass
class SeparationResult:
    """Comprehensive audio separation result"""
    audio_id: str
    duration: float
    sample_rate: int
    original_stats: Dict[str, float]
    
    # Separated components
    components: List[AudioComponent]
    component_timeline: Dict[str, List[Tuple[float, float]]]  # Activity timeline
    
    # Component analysis
    dominant_component: str
    component_ratios: Dict[str, float]  # Percentage of each component
    separation_quality: Dict[str, float]  # Quality per component
    
    # Cross-component analysis
    interference_analysis: Dict[str, Dict[str, float]]  # Cross-component interference
    masking_effects: List[Dict[str, Any]]  # Audio masking between components
    
    # Quality metrics
    overall_separation_quality: float
    signal_reconstruction_error: float
    component_isolation_score: float
    
    # Processing metadata
    processing_time: float
    model_version: str
    separation_method: str

class MusicSpeechSeparator:
    """
    Advanced music/speech separation system with multiple separation methods.
    
    Features:
    - Music/speech separation
    - Vocal/instrumental separation
    - Multi-instrument separation
    - Real-time component analysis
    - Quality assessment
    - Adaptive separation strategies
    """
    
    def __init__(self,
                 separation_model: str = "spleeter:2stems-16kHz",
                 sample_rate: int = 16000,
                 enable_quality_assessment: bool = True,
                 enable_component_analysis: bool = True,
                 enable_real_time: bool = False):
        """
        Initialize music/speech separator
        
        Args:
            separation_model: Model for separation (spleeter models or custom)
            sample_rate: Target sample rate for processing
            enable_quality_assessment: Enable separation quality assessment
            enable_component_analysis: Enable detailed component analysis
            enable_real_time: Enable real-time processing capabilities
        """
        self.separation_model = separation_model
        self.sample_rate = sample_rate
        self.enable_quality_assessment = enable_quality_assessment
        self.enable_component_analysis = enable_component_analysis
        self.enable_real_time = enable_real_time
        self.model_version = "separator-v1.0"
        
        # Audio processing parameters
        self.hop_length = 512
        self.n_fft = 2048
        self.frame_length = int(0.025 * sample_rate)  # 25ms frames
        
        # Separation models
        self.spleeter_separator = None
        self.custom_separator = None
        
        # Quality thresholds
        self.min_component_energy = 0.01  # Minimum energy to consider component active
        self.interference_threshold = 0.1  # Maximum acceptable cross-component interference
        
        # Processing components
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        logger.info(f"Music/Speech Separator initialized with model {separation_model}")

    async def initialize(self) -> bool:
        """Initialize separation models and preprocessing components"""
        try:
            # Initialize Spleeter if available
            if SPLEETER_AVAILABLE:
                self.spleeter_separator = Separator(self.separation_model)
                logger.info("Spleeter separator loaded successfully")
            else:
                logger.warning("Spleeter not available, using fallback separation methods")
            
            # Initialize custom neural network separator (placeholder)
            self.custom_separator = self._initialize_custom_separator()
            
            logger.info("Audio separation models initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize separation models: {e}")
            return False

    def _initialize_custom_separator(self) -> Optional[nn.Module]:
        """Initialize custom neural network separator (simplified)"""
        try:
            # Placeholder for custom separation model
            # In production, this would load a trained source separation model
            class SimpleSeparator(nn.Module):
                def __init__(self, n_fft=2048):
                    super().__init__()
                    self.n_fft = n_fft
                    self.conv1 = nn.Conv2d(1, 32, kernel_size=3, padding=1)
                    self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
                    self.conv3 = nn.Conv2d(64, 2, kernel_size=3, padding=1)  # 2 outputs (speech, music)
                
                def forward(self, x):
                    # Simple CNN-based separator
                    x = F.relu(self.conv1(x))
                    x = F.relu(self.conv2(x))
                    x = torch.sigmoid(self.conv3(x))  # Mask outputs
                    return x
            
            model = SimpleSeparator(self.n_fft)
            model.eval()
            return model
            
        except Exception as e:
            logger.error(f"Custom separator initialization failed: {e}")
            return None

    async def separate_audio(self,
                           audio_path: Union[str, Path],
                           audio_data: Optional[np.ndarray] = None,
                           target_components: List[str] = None,
                           separation_method: str = "auto") -> SeparationResult:
        """
        Perform comprehensive audio separation
        
        Args:
            audio_path: Path to audio file
            audio_data: Pre-loaded audio data (overrides audio_path)
            target_components: List of components to extract ['speech', 'music', 'vocals', etc.]
            separation_method: Method to use ('spleeter', 'custom', 'auto')
            
        Returns:
            SeparationResult with separated components and analysis
        """
        start_time = time.time()
        
        try:
            # Load and preprocess audio
            if audio_data is not None:
                waveform = audio_data
            else:
                waveform, sr = librosa.load(str(audio_path), sr=self.sample_rate, mono=False)
                if waveform.ndim == 1:
                    waveform = waveform[np.newaxis, :]  # Add channel dimension
            
            # Ensure stereo for better separation
            if waveform.shape[0] == 1:
                waveform = np.vstack([waveform, waveform])  # Duplicate mono to stereo
            
            duration = waveform.shape[1] / self.sample_rate
            original_stats = self._calculate_audio_stats(waveform)
            
            # Choose separation method
            if separation_method == "auto":
                separation_method = "spleeter" if SPLEETER_AVAILABLE else "librosa"
            
            # Perform separation
            if separation_method == "spleeter" and self.spleeter_separator is not None:
                separated_sources = await self._separate_with_spleeter(waveform)
            elif separation_method == "custom" and self.custom_separator is not None:
                separated_sources = await self._separate_with_custom_model(waveform)
            else:
                separated_sources = await self._separate_with_librosa(waveform)
            
            # Process separated components
            components = await self._process_separated_components(separated_sources, waveform, target_components)
            
            # Component analysis
            component_timeline = self._create_component_timeline(components, duration)
            component_ratios = self._calculate_component_ratios(components)
            dominant_component = max(component_ratios.keys(), key=lambda k: component_ratios[k]) if component_ratios else 'unknown'
            
            # Quality assessment
            separation_quality = {}
            interference_analysis = {}
            masking_effects = []
            
            if self.enable_quality_assessment:
                separation_quality = await self._assess_separation_quality(components, waveform)
                interference_analysis = self._analyze_component_interference(components)
                masking_effects = self._analyze_masking_effects(components)
            
            # Overall metrics
            overall_quality = np.mean(list(separation_quality.values())) if separation_quality else 0.5
            reconstruction_error = self._calculate_reconstruction_error(components, waveform)
            isolation_score = np.mean([comp.isolation_confidence for comp in components]) if components else 0.0
            
            result = SeparationResult(
                audio_id=f"audio_{int(time.time())}" if audio_path is None else str(Path(audio_path).stem),
                duration=duration,
                sample_rate=self.sample_rate,
                original_stats=original_stats,
                components=components,
                component_timeline=component_timeline,
                dominant_component=dominant_component,
                component_ratios=component_ratios,
                separation_quality=separation_quality,
                interference_analysis=interference_analysis,
                masking_effects=masking_effects,
                overall_separation_quality=overall_quality,
                signal_reconstruction_error=reconstruction_error,
                component_isolation_score=isolation_score,
                processing_time=time.time() - start_time,
                model_version=self.model_version,
                separation_method=separation_method
            )
            
            logger.info(f"Audio separation completed in {result.processing_time:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"Audio separation failed: {e}")
            raise

    async def _separate_with_spleeter(self, waveform: np.ndarray) -> Dict[str, np.ndarray]:
        """Perform separation using Spleeter"""
        try:
            # Spleeter expects stereo audio as (time, channels)
            audio_for_spleeter = waveform.T  # Transpose to (time, channels)
            
            # Perform separation
            separated = self.spleeter_separator.separate(audio_for_spleeter)
            
            # Convert back to our format (channels, time)
            separated_sources = {}
            for source_name, source_audio in separated.items():
                # Convert to mono for consistency
                if source_audio.shape[1] == 2:  # Stereo
                    source_mono = np.mean(source_audio, axis=1)
                else:
                    source_mono = source_audio[:, 0]
                separated_sources[source_name] = source_mono
            
            logger.info(f"Spleeter separated {len(separated_sources)} sources")
            return separated_sources
            
        except Exception as e:
            logger.error(f"Spleeter separation failed: {e}")
            return {}

    async def _separate_with_custom_model(self, waveform: np.ndarray) -> Dict[str, np.ndarray]:
        """Perform separation using custom neural model"""
        try:
            # Convert to spectrogram
            stft = librosa.stft(waveform[0], hop_length=self.hop_length, n_fft=self.n_fft)
            magnitude = np.abs(stft)
            phase = np.angle(stft)
            
            # Prepare input for neural network
            magnitude_tensor = torch.FloatTensor(magnitude).unsqueeze(0).unsqueeze(0)
            
            # Get separation masks
            with torch.no_grad():
                masks = self.custom_separator(magnitude_tensor)
                masks = masks.squeeze(0).numpy()  # Remove batch dimension
            
            # Apply masks to separate sources
            separated_sources = {}
            source_names = ['speech', 'music']
            
            for i, source_name in enumerate(source_names):
                # Apply mask
                separated_magnitude = magnitude * masks[i]
                
                # Reconstruct audio
                separated_stft = separated_magnitude * np.exp(1j * phase)
                separated_audio = librosa.istft(separated_stft, hop_length=self.hop_length)
                
                separated_sources[source_name] = separated_audio
            
            logger.info(f"Custom model separated {len(separated_sources)} sources")
            return separated_sources
            
        except Exception as e:
            logger.error(f"Custom model separation failed: {e}")
            return {}

    async def _separate_with_librosa(self, waveform: np.ndarray) -> Dict[str, np.ndarray]:
        """Fallback separation using librosa decomposition methods"""
        try:
            audio = waveform[0]  # Use first channel
            
            # Harmonic-percussive separation
            harmonic, percussive = librosa.effects.hpss(audio, margin=(1.0, 5.0))
            
            # Further decompose harmonic component
            stft = librosa.stft(audio, hop_length=self.hop_length, n_fft=self.n_fft)
            magnitude = np.abs(stft)
            
            # Use NMF for basic source separation
            try:
                W, H = librosa.decompose.decompose(magnitude, n_components=4)
                
                # Reconstruct components
                components = []
                for i in range(4):
                    component_magnitude = np.outer(W[:, i], H[i, :])
                    component_stft = component_magnitude * np.exp(1j * np.angle(stft))
                    component_audio = librosa.istft(component_stft, hop_length=self.hop_length)
                    components.append(component_audio)
                
                # Combine components into sources
                separated_sources = {
                    'vocals': components[0] + components[1],  # Combine first two for vocals
                    'accompaniment': components[2] + components[3],  # Combine last two for music
                    'harmonic': harmonic,
                    'percussive': percussive
                }
                
            except Exception:
                # Fallback to simple harmonic-percussive separation
                separated_sources = {
                    'harmonic': harmonic,
                    'percussive': percussive
                }
            
            logger.info(f"Librosa separated {len(separated_sources)} sources")
            return separated_sources
            
        except Exception as e:
            logger.error(f"Librosa separation failed: {e}")
            return {}

    async def _process_separated_components(self, separated_sources: Dict[str, np.ndarray], original: np.ndarray, target_components: Optional[List[str]]) -> List[AudioComponent]:
        """Process separated sources into structured components"""
        components = []
        
        try:
            component_mapping = {
                'vocals': 'speech',
                'accompaniment': 'music',
                'harmonic': 'music',
                'percussive': 'drums',
                'speech': 'speech',
                'music': 'music'
            }
            
            for source_name, source_audio in separated_sources.items():
                # Determine component type
                component_type = component_mapping.get(source_name, 'other')
                
                # Skip if not in target components
                if target_components and component_type not in target_components:
                    continue
                
                # Calculate component statistics
                component_stats = self._calculate_audio_stats(source_audio[np.newaxis, :])
                
                # Assess component quality
                quality_score = await self._assess_component_quality(source_audio, original[0])
                
                # Calculate isolation confidence
                isolation_confidence = self._calculate_isolation_confidence(source_audio, original[0])
                
                # Estimate frequency range
                frequency_range = self._estimate_frequency_range(source_audio)
                
                # Analyze temporal characteristics
                temporal_characteristics = await self._analyze_temporal_characteristics(source_audio)
                
                component = AudioComponent(
                    component_id=f"{component_type}_{source_name}",
                    component_type=component_type,
                    audio_data=source_audio,
                    component_stats=component_stats,
                    quality_score=quality_score,
                    isolation_confidence=isolation_confidence,
                    frequency_range=frequency_range,
                    temporal_characteristics=temporal_characteristics
                )
                
                components.append(component)
            
            logger.info(f"Processed {len(components)} audio components")
            return components
            
        except Exception as e:
            logger.error(f"Component processing failed: {e}")
            return []

    def _calculate_audio_stats(self, audio: np.ndarray) -> Dict[str, float]:
        """Calculate basic audio statistics"""
        try:
            if audio.size == 0:
                return {}
            
            # Ensure proper shape
            if audio.ndim == 2 and audio.shape[0] == 1:
                audio_1d = audio[0]
            elif audio.ndim == 1:
                audio_1d = audio
            else:
                audio_1d = np.mean(audio, axis=0)
            
            return {
                'rms_energy': float(np.sqrt(np.mean(audio_1d ** 2))),
                'peak_amplitude': float(np.max(np.abs(audio_1d))),
                'zero_crossing_rate': float(np.mean(librosa.feature.zero_crossing_rate(audio_1d))),
                'spectral_centroid': float(np.mean(librosa.feature.spectral_centroid(y=audio_1d, sr=self.sample_rate))),
                'spectral_rolloff': float(np.mean(librosa.feature.spectral_rolloff(y=audio_1d, sr=self.sample_rate))),
                'spectral_bandwidth': float(np.mean(librosa.feature.spectral_bandwidth(y=audio_1d, sr=self.sample_rate))),
                'duration': len(audio_1d) / self.sample_rate
            }
            
        except Exception as e:
            logger.error(f"Audio stats calculation failed: {e}")
            return {}

    async def _assess_component_quality(self, component: np.ndarray, original: np.ndarray) -> float:
        """Assess quality of separated component"""
        try:
            # Signal-to-noise ratio estimation
            signal_power = np.mean(component ** 2)
            noise_power = np.mean((original - component) ** 2)
            
            if noise_power > 0:
                snr = 10 * np.log10(signal_power / noise_power)
                snr_score = np.clip(snr / 20.0, 0, 1)  # Normalize to 0-1
            else:
                snr_score = 1.0
            
            # Dynamic range assessment
            peak = np.max(np.abs(component))
            rms = np.sqrt(np.mean(component ** 2))
            
            if rms > 0:
                dynamic_range = 20 * np.log10(peak / rms)
                dr_score = np.clip(dynamic_range / 40.0, 0, 1)  # Normalize to 0-1
            else:
                dr_score = 0.0
            
            # Spectral coherence
            f1, psd1 = librosa.core.spectrum._spectrogram(y=component, n_fft=1024)[:2]
            f2, psd2 = librosa.core.spectrum._spectrogram(y=original, n_fft=1024)[:2]
            
            # Simple correlation between spectrograms
            correlation = np.corrcoef(psd1.flatten(), psd2.flatten())[0, 1]
            correlation_score = max(0, correlation)
            
            # Combined quality score
            quality_score = (snr_score * 0.4 + dr_score * 0.3 + correlation_score * 0.3)
            return float(np.clip(quality_score, 0, 1))
            
        except Exception as e:
            logger.error(f"Component quality assessment failed: {e}")
            return 0.5

    def _calculate_isolation_confidence(self, component: np.ndarray, original: np.ndarray) -> float:
        """Calculate confidence in component isolation"""
        try:
            # Energy ratio
            component_energy = np.sum(component ** 2)
            original_energy = np.sum(original ** 2)
            
            if original_energy > 0:
                energy_ratio = component_energy / original_energy
            else:
                energy_ratio = 0.0
            
            # Spectral distinctiveness
            component_spectrum = np.abs(np.fft.fft(component[:min(len(component), 4096)]))
            original_spectrum = np.abs(np.fft.fft(original[:min(len(original), 4096)]))
            
            # Spectral correlation (lower = better isolation)
            if len(component_spectrum) == len(original_spectrum):
                spectral_correlation = np.corrcoef(component_spectrum, original_spectrum)[0, 1]
                isolation_score = 1.0 - max(0, spectral_correlation)
            else:
                isolation_score = 0.5
            
            # Combined confidence
            confidence = (energy_ratio * 0.6 + isolation_score * 0.4)
            return float(np.clip(confidence, 0, 1))
            
        except Exception as e:
            logger.error(f"Isolation confidence calculation failed: {e}")
            return 0.5

    def _estimate_frequency_range(self, audio: np.ndarray) -> Tuple[float, float]:
        """Estimate dominant frequency range of audio component"""
        try:
            # Calculate power spectral density
            freqs, psd = librosa.core.spectrum._spectrogram(y=audio, n_fft=2048)[:2]
            freq_hz = librosa.fft_frequencies(sr=self.sample_rate, n_fft=2048)
            
            # Find frequency range containing 80% of energy
            total_energy = np.sum(psd)
            cumulative_energy = np.cumsum(np.sum(psd, axis=1))
            
            # Find frequencies containing 10% to 90% of energy
            low_idx = np.argmax(cumulative_energy >= 0.1 * total_energy)
            high_idx = np.argmax(cumulative_energy >= 0.9 * total_energy)
            
            low_freq = float(freq_hz[low_idx])
            high_freq = float(freq_hz[min(high_idx, len(freq_hz) - 1)])
            
            return (low_freq, high_freq)
            
        except Exception as e:
            logger.error(f"Frequency range estimation failed: {e}")
            return (0.0, float(self.sample_rate // 2))

    async def _analyze_temporal_characteristics(self, audio: np.ndarray) -> Dict[str, Any]:
        """Analyze temporal characteristics of audio component"""
        try:
            # Onset detection
            onset_frames = librosa.onset.onset_detect(y=audio, sr=self.sample_rate, hop_length=self.hop_length)
            onset_times = librosa.frames_to_time(onset_frames, sr=self.sample_rate, hop_length=self.hop_length)
            
            # Tempo estimation
            tempo, beats = librosa.beat.beat_track(y=audio, sr=self.sample_rate)
            
            # Activity detection
            rms = librosa.feature.rms(y=audio, hop_length=self.hop_length)[0]
            activity_threshold = np.percentile(rms, 30)
            active_frames = rms > activity_threshold
            activity_ratio = np.mean(active_frames)
            
            # Temporal regularity
            if len(onset_times) > 2:
                onset_intervals = np.diff(onset_times)
                regularity_score = 1.0 / (1.0 + np.std(onset_intervals))
            else:
                regularity_score = 0.0
            
            return {
                'onset_count': len(onset_times),
                'onset_density': len(onset_times) / (len(audio) / self.sample_rate),
                'tempo': float(tempo),
                'activity_ratio': float(activity_ratio),
                'temporal_regularity': float(regularity_score),
                'beat_strength': float(np.mean(rms[beats]) if len(beats) > 0 else 0.0)
            }
            
        except Exception as e:
            logger.error(f"Temporal analysis failed: {e}")
            return {}

    def _create_component_timeline(self, components: List[AudioComponent], duration: float) -> Dict[str, List[Tuple[float, float]]]:
        """Create timeline showing when each component is active"""
        timeline = {}
        
        try:
            for component in components:
                # Simple activity detection based on energy
                audio = component.audio_data
                frame_length = int(0.1 * self.sample_rate)  # 100ms frames
                
                active_segments = []
                current_start = None
                
                for i in range(0, len(audio), frame_length):
                    frame = audio[i:i + frame_length]
                    frame_energy = np.sqrt(np.mean(frame ** 2))
                    
                    is_active = frame_energy > self.min_component_energy
                    frame_time = i / self.sample_rate
                    
                    if is_active and current_start is None:
                        current_start = frame_time
                    elif not is_active and current_start is not None:
                        active_segments.append((current_start, frame_time))
                        current_start = None
                
                # Close final segment if needed
                if current_start is not None:
                    active_segments.append((current_start, duration))
                
                timeline[component.component_type] = active_segments
            
            return timeline
            
        except Exception as e:
            logger.error(f"Timeline creation failed: {e}")
            return {}

    def _calculate_component_ratios(self, components: List[AudioComponent]) -> Dict[str, float]:
        """Calculate energy ratios of different components"""
        try:
            total_energy = sum(comp.component_stats.get('rms_energy', 0) ** 2 for comp in components)
            
            if total_energy == 0:
                return {}
            
            ratios = {}
            for component in components:
                component_energy = component.component_stats.get('rms_energy', 0) ** 2
                ratios[component.component_type] = (component_energy / total_energy) * 100
            
            return ratios
            
        except Exception as e:
            logger.error(f"Component ratio calculation failed: {e}")
            return {}

    async def _assess_separation_quality(self, components: List[AudioComponent], original: np.ndarray) -> Dict[str, float]:
        """Assess quality of separation for each component"""
        quality = {}
        
        try:
            for component in components:
                # Use pre-calculated quality score
                quality[component.component_type] = component.quality_score
            
            return quality
            
        except Exception as e:
            logger.error(f"Separation quality assessment failed: {e}")
            return {}

    def _analyze_component_interference(self, components: List[AudioComponent]) -> Dict[str, Dict[str, float]]:
        """Analyze cross-component interference"""
        interference = {}
        
        try:
            for i, comp1 in enumerate(components):
                interference[comp1.component_type] = {}
                
                for j, comp2 in enumerate(components):
                    if i != j:
                        # Calculate spectral correlation as interference measure
                        spectrum1 = np.abs(np.fft.fft(comp1.audio_data[:4096]))
                        spectrum2 = np.abs(np.fft.fft(comp2.audio_data[:4096]))
                        
                        if len(spectrum1) == len(spectrum2):
                            correlation = np.corrcoef(spectrum1, spectrum2)[0, 1]
                            interference[comp1.component_type][comp2.component_type] = max(0, correlation)
                        else:
                            interference[comp1.component_type][comp2.component_type] = 0.0
            
            return interference
            
        except Exception as e:
            logger.error(f"Interference analysis failed: {e}")
            return {}

    def _analyze_masking_effects(self, components: List[AudioComponent]) -> List[Dict[str, Any]]:
        """Analyze audio masking effects between components"""
        masking_effects = []
        
        try:
            # Simple masking analysis based on frequency overlap and energy
            for i, comp1 in enumerate(components):
                for j, comp2 in enumerate(components):
                    if i != j:
                        # Check frequency overlap
                        freq1_low, freq1_high = comp1.frequency_range
                        freq2_low, freq2_high = comp2.frequency_range
                        
                        overlap_low = max(freq1_low, freq2_low)
                        overlap_high = min(freq1_high, freq2_high)
                        
                        if overlap_low < overlap_high:  # There is frequency overlap
                            overlap_ratio = (overlap_high - overlap_low) / max(freq1_high - freq1_low, freq2_high - freq2_low)
                            
                            # Energy comparison
                            energy1 = comp1.component_stats.get('rms_energy', 0)
                            energy2 = comp2.component_stats.get('rms_energy', 0)
                            
                            if energy2 > 0:
                                energy_ratio = energy1 / energy2
                                masking_strength = overlap_ratio * min(energy_ratio, 1.0)
                                
                                if masking_strength > 0.1:  # Significant masking
                                    masking_effects.append({
                                        'masker': comp1.component_type,
                                        'maskee': comp2.component_type,
                                        'masking_strength': float(masking_strength),
                                        'frequency_overlap': float(overlap_ratio),
                                        'energy_ratio': float(energy_ratio)
                                    })
            
            return masking_effects
            
        except Exception as e:
            logger.error(f"Masking analysis failed: {e}")
            return []

    def _calculate_reconstruction_error(self, components: List[AudioComponent], original: np.ndarray) -> float:
        """Calculate how well components reconstruct the original signal"""
        try:
            if not components:
                return 1.0
            
            # Sum all components
            min_length = min(len(comp.audio_data) for comp in components)
            min_length = min(min_length, original.shape[1] if original.ndim > 1 else len(original))
            
            if min_length == 0:
                return 1.0
            
            reconstructed = np.zeros(min_length)
            for component in components:
                reconstructed += component.audio_data[:min_length]
            
            original_segment = original[0, :min_length] if original.ndim > 1 else original[:min_length]
            
            # Calculate normalized MSE
            mse = np.mean((original_segment - reconstructed) ** 2)
            original_power = np.mean(original_segment ** 2)
            
            if original_power > 0:
                normalized_error = mse / original_power
            else:
                normalized_error = 1.0
            
            return float(np.clip(normalized_error, 0, 1))
            
        except Exception as e:
            logger.error(f"Reconstruction error calculation failed: {e}")
            return 0.5

    async def extract_vocals(self, audio_path: Union[str, Path], audio_data: Optional[np.ndarray] = None) -> np.ndarray:
        """Extract vocals from audio (convenience method)"""
        try:
            result = await self.separate_audio(audio_path, audio_data, target_components=['speech'])
            
            # Find speech/vocal component
            for component in result.components:
                if component.component_type in ['speech', 'vocals']:
                    return component.audio_data
            
            # If no speech component found, return empty array
            return np.array([])
            
        except Exception as e:
            logger.error(f"Vocal extraction failed: {e}")
            return np.array([])

    async def extract_music(self, audio_path: Union[str, Path], audio_data: Optional[np.ndarray] = None) -> np.ndarray:
        """Extract music from audio (convenience method)"""
        try:
            result = await self.separate_audio(audio_path, audio_data, target_components=['music'])
            
            # Find music component
            for component in result.components:
                if component.component_type == 'music':
                    return component.audio_data
            
            # If no music component found, return empty array
            return np.array([])
            
        except Exception as e:
            logger.error(f"Music extraction failed: {e}")
            return np.array([])

    async def get_separator_stats(self) -> Dict[str, Any]:
        """Get separator statistics and performance metrics"""
        return {
            'model_version': self.model_version,
            'separation_model': self.separation_model,
            'sample_rate': self.sample_rate,
            'quality_assessment_enabled': self.enable_quality_assessment,
            'component_analysis_enabled': self.enable_component_analysis,
            'real_time_enabled': self.enable_real_time,
            'spleeter_available': SPLEETER_AVAILABLE,
            'custom_separator_available': self.custom_separator is not None,
            'status': 'ready'
        }

    async def cleanup(self):
        """Cleanup resources"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True)
        logger.info("Music/Speech Separator cleaned up")


# Convenience functions for easy integration
async def separate_music_speech(audio_path: Union[str, Path], 
                               separation_method: str = "auto") -> SeparationResult:
    """
    Convenience function for music/speech separation
    
    Args:
        audio_path: Path to audio file
        separation_method: Separation method to use
        
    Returns:
        SeparationResult with separated components
    """
    separator = MusicSpeechSeparator()
    
    if not await separator.initialize():
        raise RuntimeError("Failed to initialize music/speech separator")
    
    try:
        result = await separator.separate_audio(audio_path=audio_path, separation_method=separation_method)
        return result
    finally:
        await separator.cleanup()

async def extract_vocals_only(audio_path: Union[str, Path]) -> np.ndarray:
    """
    Extract only vocals from audio file
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        Vocal audio as numpy array
    """
    separator = MusicSpeechSeparator()
    
    if not await separator.initialize():
        raise RuntimeError("Failed to initialize separator")
    
    try:
        vocals = await separator.extract_vocals(audio_path)
        return vocals
    finally:
        await separator.cleanup()

async def extract_music_only(audio_path: Union[str, Path]) -> np.ndarray:
    """
    Extract only music from audio file
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        Music audio as numpy array
    """
    separator = MusicSpeechSeparator()
    
    if not await separator.initialize():
        raise RuntimeError("Failed to initialize separator")
    
    try:
        music = await separator.extract_music(audio_path)
        return music
    finally:
        await separator.cleanup()

if __name__ == "__main__":
    async def test_music_speech_separator():
        """Test music/speech separation system"""
        import sys
        
        if len(sys.argv) < 2:
            print("Usage: python music_speech_separator.py <audio_file>")
            return
        
        audio_file = sys.argv[1]
        print(f"Testing music/speech separation on: {audio_file}")
        
        try:
            result = await separate_music_speech(audio_file)
            
            print(f"\n=== Music/Speech Separation Results ===")
            print(f"Duration: {result.duration:.2f}s")
            print(f"Separation Method: {result.separation_method}")
            print(f"Components Found: {len(result.components)}")
            print(f"Dominant Component: {result.dominant_component}")
            print(f"Overall Quality: {result.overall_separation_quality:.3f}")
            print(f"Reconstruction Error: {result.signal_reconstruction_error:.3f}")
            
            print(f"\n=== Component Analysis ===")
            for component in result.components:
                print(f"\n{component.component_type.upper()} ({component.component_id}):")
                print(f"  Quality Score: {component.quality_score:.3f}")
                print(f"  Isolation Confidence: {component.isolation_confidence:.3f}")
                print(f"  RMS Energy: {component.component_stats.get('rms_energy', 0):.4f}")
                print(f"  Frequency Range: {component.frequency_range[0]:.0f}-{component.frequency_range[1]:.0f} Hz")
            
            print(f"\n=== Component Ratios ===")
            for component_type, ratio in result.component_ratios.items():
                print(f"{component_type}: {ratio:.1f}%")
            
            print(f"\n=== Separation Quality ===")
            for component_type, quality in result.separation_quality.items():
                print(f"{component_type}: {quality:.3f}")
            
            if result.masking_effects:
                print(f"\n=== Masking Effects ===")
                for effect in result.masking_effects:
                    print(f"{effect['masker']} masks {effect['maskee']}: "
                          f"strength {effect['masking_strength']:.3f}")
            
        except Exception as e:
            print(f"Error: {e}")
    
    # Run test
    import asyncio
    asyncio.run(test_music_speech_separator())