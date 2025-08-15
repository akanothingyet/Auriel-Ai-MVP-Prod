"""
Music/Speech Separator Engine (System 20) - New Modular Architecture
===================================================================

Separates music and speech components from audio using advanced source separation
techniques including Demucs deep learning models with fallback processing.
"""

import torch
import torchaudio
import librosa
import numpy as np
import logging
import asyncio
import time
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import yaml
import os
import soundfile as sf

# Import base engine
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

# Try to import demucs
try:
    from demucs import pretrained
    from demucs.apply import apply_model
    from demucs.audio import AudioFile
    DEMUCS_AVAILABLE = True
except ImportError:
    DEMUCS_AVAILABLE = False

logger = logging.getLogger(__name__)

class MusicSpeechSeparatorEngine(BaseAIEngine):
    """
    System 20: Music/Speech Separator Engine
    
    Advanced source separation engine that isolates music and speech components
    from video audio using state-of-the-art deep learning models.
    
    Features:
    - Demucs model integration for professional separation
    - GPU acceleration with CPU fallback
    - Quality assessment and metrics
    - Configurable separation parameters
    - Post-processing enhancement
    - Real-time monitoring
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Music/Speech Separator Engine
        
        Args:
            config: Optional configuration dictionary
        """
        # Load system configuration
        config_path = Path(__file__).parent / 'config.yaml'
        if config_path.exists():
            with open(config_path, 'r') as f:
                system_config = yaml.safe_load(f)
        else:
            system_config = self._default_config()
        
        # Merge with provided config
        if config:
            system_config.update(config)
        
        # Initialize base engine
        super().__init__(
            engine_name="Music/Speech Separator Engine",
            config=system_config,
            enable_metrics=True
        )
        
        # System identification
        self.system_id = "20"
        self.system_name = "Music/Speech Separator Engine"
        self.version = "1.0.0"
        self.system_type = "audio_processing"
        
        # Processing parameters
        self.sample_rate = self.get_config('processing.sample_rate', 44100)
        self.confidence_threshold = self.get_config('quality.separation_threshold', 0.6)
        self.snr_threshold = self.get_config('quality.snr_threshold', 10.0)
        
        # Device configuration
        self.device = self._get_device()
        self.separation_model = None
        
        # Class labels for source classification
        self.source_labels = ['vocals', 'drums', 'bass', 'other']
        
        logger.info(f"Initialized {self.system_name} v{self.version} - System ID: {self.system_id}")
        logger.info(f"Device: {self.device}, Demucs Available: {DEMUCS_AVAILABLE}")
    
    def _default_config(self) -> Dict[str, Any]:
        """Default configuration if config file not found"""
        return {
            'system': {
                'id': '20',
                'name': 'Music/Speech Separator Engine',
                'version': '1.0.0',
                'requires_gpu': True
            },
            'processing': {
                'sample_rate': 44100,
                'batch_size': 1,
                'timeout': 1200,
                'max_retries': 3
            },
            'models': {
                'primary_model': 'mdx_extra',
                'fallback_model': 'hpss'
            },
            'quality': {
                'separation_threshold': 0.6,
                'snr_threshold': 10.0
            },
            'postprocessing': {
                'enhance_music': True,
                'enhance_speech': True,
                'noise_reduction': True
            },
            'export': {
                'save_tracks': False,
                'output_format': 'wav',
                'bit_depth': 16
            }
        }
    
    async def _load_model(self) -> bool:
        """Load the separation model and initialize fallback systems"""
        try:
            if not DEMUCS_AVAILABLE:
                logger.warning("Demucs not available, using fallback methods only")
                self.model = self._create_fallback_model()
                return True
            
            # Load pre-trained Demucs model
            model_name = self.get_config('models.primary_model', 'mdx_extra')
            logger.info(f"Loading Demucs model: {model_name}")
            
            self.separation_model = pretrained.get_model(model_name)
            self.separation_model = self.separation_model.to(self.device)
            self.separation_model.eval()
            
            # Set as primary model
            self.model = self.separation_model
            
            logger.info("Demucs model loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load Demucs model: {e}")
            # Create fallback model
            self.model = self._create_fallback_model()
            return True
    
    def _create_fallback_model(self):
        """Create a simple fallback model"""
        class FallbackSeparationModel:
            def __init__(self):
                self.model_name = "hpss_fallback"
                self.is_loaded = True
            
            def is_ready(self) -> bool:
                return self.is_loaded
        
        return FallbackSeparationModel()
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input through music/speech separation
        
        Args:
            input_data: Video path or configuration dictionary
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult with separation results
        """
        start_time = time.time()
        
        try:
            # Parse input data
            if isinstance(input_data, str):
                video_path = input_data
                metadata = kwargs.get('metadata', {})
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path')
                metadata = input_data.get('metadata', {})
                if not video_path:
                    return ProcessingResult(
                        success=False,
                        error="No video_path provided in input_data"
                    )
            else:
                return ProcessingResult(
                    success=False,
                    error=f"Unsupported input type: {type(input_data)}"
                )
            
            # Validate video file
            if not Path(video_path).exists():
                return ProcessingResult(
                    success=False,
                    error=f"Video file not found: {video_path}"
                )
            
            # Process separation
            if self.separation_model is not None:
                result = await self._process_with_demucs(video_path, metadata)
            else:
                result = await self._process_with_fallback(video_path, metadata)
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time,
                metadata={
                    'system_id': self.system_id,
                    'model_used': 'demucs' if self.separation_model else 'fallback',
                    'device': str(self.device)
                }
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Music/speech separation processing failed: {e}")
            
            return ProcessingResult(
                success=False,
                error=str(e),
                processing_time=processing_time
            )
    
    async def _process_with_demucs(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Process separation using Demucs model"""
        try:
            # Extract audio from video
            audio, sr = librosa.load(video_path, sr=self.sample_rate, mono=False)
            
            # Ensure stereo format
            if audio.ndim == 1:
                audio = np.stack([audio, audio])
            
            duration = audio.shape[1] / sr
            logger.info(f"Processing audio: {duration:.2f}s, {audio.shape}")
            
            # Convert to tensor for Demucs
            audio_tensor = torch.from_numpy(audio).float().to(self.device)
            if audio_tensor.ndim == 1:
                audio_tensor = audio_tensor.unsqueeze(0)
            
            # Apply Demucs separation
            logger.info("Running Demucs source separation...")
            with torch.no_grad():
                sources = apply_model(
                    self.separation_model, 
                    audio_tensor.unsqueeze(0), 
                    device=self.device, 
                    progress=True
                )[0]
            
            # Convert sources back to numpy
            sources_dict = {}
            for i, source_name in enumerate(self.source_labels):
                if i < sources.shape[0]:
                    source_audio = sources[i].cpu().numpy()
                    sources_dict[source_name] = source_audio
            
            # Classify sources as music or speech
            source_classification = self._classify_sources(sources_dict, sr)
            
            # Extract music and speech components
            music_component, speech_component = self._extract_music_speech(
                sources_dict, source_classification
            )
            
            # Analyze separation quality
            quality_metrics = self._analyze_separation_quality(
                audio, music_component, speech_component
            )
            
            # Post-process separated components
            if self.get_config('postprocessing.enhance_music', True):
                music_component = self._post_process_music(music_component, sr)
            
            if self.get_config('postprocessing.enhance_speech', True):
                speech_component = self._post_process_speech(speech_component, sr)
            
            # Generate separation report
            separation_report = self._generate_separation_report(
                quality_metrics, source_classification, duration
            )
            
            # Save separated tracks if configured
            output_paths = {}
            if self.get_config('export.save_tracks', False):
                output_paths = self._save_separated_tracks(
                    music_component, speech_component, sr, video_path
                )
            
            return {
                'system_id': self.system_id,
                'video_path': video_path,
                'duration': duration,
                'separated_sources': {
                    'music': music_component.tolist(),
                    'speech': speech_component.tolist(),
                    'original': audio.tolist()
                },
                'source_classification': source_classification,
                'quality_metrics': quality_metrics,
                'separation_report': separation_report,
                'output_paths': output_paths,
                'processing_method': 'demucs'
            }
            
        except Exception as e:
            logger.error(f"Demucs processing failed: {e}")
            return await self._process_with_fallback(video_path, metadata)
    
    async def _process_with_fallback(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback separation using basic methods"""
        try:
            audio, sr = librosa.load(video_path, sr=self.sample_rate, mono=False)
            
            # Ensure stereo
            if audio.ndim == 1:
                audio = np.stack([audio, audio])
            
            duration = audio.shape[1] / sr
            logger.info(f"Using fallback processing for {duration:.2f}s audio")
            
            # Basic separation using harmonic-percussive separation
            mono_audio = np.mean(audio, axis=0)
            harmonic, percussive = librosa.effects.hpss(mono_audio)
            
            # Simple speech detection
            speech_component = self._detect_speech_regions_basic(mono_audio, sr)
            speech_component = np.stack([speech_component, speech_component])
            
            # Music component is everything minus speech
            music_mono = harmonic + percussive - np.mean(speech_component, axis=0)
            music_component = np.stack([music_mono, music_mono])
            
            # Basic quality assessment
            quality_metrics = {
                'overall_quality': 0.5,
                'music_snr': 8.0,
                'speech_snr': 6.0,
                'quality_grade': 'fair'
            }
            
            return {
                'system_id': self.system_id,
                'video_path': video_path,
                'duration': duration,
                'separated_sources': {
                    'music': music_component.tolist(),
                    'speech': speech_component.tolist(),
                    'original': audio.tolist()
                },
                'separation_method': 'basic_hpss',
                'quality_metrics': quality_metrics,
                'analysis_type': 'fallback'
            }
            
        except Exception as e:
            logger.error(f"Fallback processing failed: {e}")
            return {
                'system_id': self.system_id,
                'error': str(e),
                'analysis_type': 'failed'
            }
    
    def _classify_sources(self, sources: Dict[str, np.ndarray], sr: int) -> Dict[str, Any]:
        """Classify separated sources as music or speech"""
        classifications = {}
        
        for source_name, source_audio in sources.items():
            # Convert to mono for analysis
            mono_source = np.mean(source_audio, axis=0) if source_audio.ndim == 2 else source_audio
            
            # Extract features for classification
            features = self._extract_classification_features(mono_source, sr)
            
            # Rule-based classification
            classification = self._classify_source_type(features, source_name)
            classifications[source_name] = classification
        
        return classifications
    
    def _extract_classification_features(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Extract features for source classification"""
        features = {}
        
        try:
            # Spectral features
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr))
            spectral_bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=audio, sr=sr))
            spectral_rolloff = np.mean(librosa.feature.spectral_rolloff(y=audio, sr=sr))
            
            features['spectral_centroid'] = float(spectral_centroid)
            features['spectral_bandwidth'] = float(spectral_bandwidth) 
            features['spectral_rolloff'] = float(spectral_rolloff)
            
            # Temporal features
            zcr = np.mean(librosa.feature.zero_crossing_rate(audio))
            features['zero_crossing_rate'] = float(zcr)
            
            # Energy features
            rms_energy = np.mean(librosa.feature.rms(y=audio))
            features['rms_energy'] = float(rms_energy)
            
            # Harmonic features
            harmonic, percussive = librosa.effects.hpss(audio)
            harmonic_ratio = np.mean(harmonic**2) / (np.mean(audio**2) + 1e-8)
            features['harmonic_ratio'] = float(harmonic_ratio)
            
            # Rhythm features
            tempo = librosa.beat.beat_track(y=audio, sr=sr)[0]
            features['tempo'] = float(tempo)
            
        except Exception as e:
            logger.warning(f"Feature extraction failed: {e}")
            # Return default features
            features = {
                'spectral_centroid': 2000.0,
                'spectral_bandwidth': 1000.0,
                'spectral_rolloff': 4000.0,
                'zero_crossing_rate': 0.1,
                'rms_energy': 0.1,
                'harmonic_ratio': 0.5,
                'tempo': 120.0
            }
        
        return features
    
    def _classify_source_type(self, features: Dict[str, float], source_name: str) -> Dict[str, Any]:
        """Classify source as music or speech"""
        music_score = 0.0
        speech_score = 0.0
        
        # Rule-based classification
        if source_name == 'vocals':
            # Check if vocals are speech or singing
            if 1000 < features['spectral_centroid'] < 3000:
                speech_score += 0.4
            if features['harmonic_ratio'] > 0.6:
                music_score += 0.3
            else:
                speech_score += 0.3
        
        elif source_name in ['drums', 'bass', 'other']:
            music_score += 0.7  # Instrumental parts
        
        # Feature-based scoring
        if features['harmonic_ratio'] > 0.7:
            music_score += 0.2
        
        if 100 < features['tempo'] < 200:
            music_score += 0.1
        
        if 1000 < features['spectral_centroid'] < 4000:
            speech_score += 0.2
        
        # Determine primary classification
        if music_score > speech_score:
            primary_type = 'music'
            confidence = music_score
        else:
            primary_type = 'speech'
            confidence = speech_score
        
        return {
            'primary_type': primary_type,
            'confidence': float(confidence),
            'music_score': float(music_score),
            'speech_score': float(speech_score),
            'features': features
        }
    
    def _extract_music_speech(self, sources: Dict[str, np.ndarray], 
                             classifications: Dict[str, Any]) -> Tuple[np.ndarray, np.ndarray]:
        """Extract music and speech components from separated sources"""
        music_components = []
        speech_components = []
        
        for source_name, source_audio in sources.items():
            classification = classifications.get(source_name, {})
            primary_type = classification.get('primary_type', 'unknown')
            confidence = classification.get('confidence', 0.0)
            
            if primary_type == 'music' and confidence > 0.5:
                music_components.append(source_audio)
            elif primary_type == 'speech' and confidence > 0.5:
                speech_components.append(source_audio)
        
        # Combine components
        if music_components:
            music_component = np.sum(music_components, axis=0)
        else:
            music_component = np.zeros_like(list(sources.values())[0])
        
        if speech_components:
            speech_component = np.sum(speech_components, axis=0)
        else:
            speech_component = np.zeros_like(list(sources.values())[0])
        
        return music_component, speech_component
    
    def _analyze_separation_quality(self, original: np.ndarray, 
                                   music: np.ndarray, speech: np.ndarray) -> Dict[str, Any]:
        """Analyze the quality of source separation"""
        try:
            # Convert to mono for analysis
            original_mono = np.mean(original, axis=0) if original.ndim == 2 else original
            music_mono = np.mean(music, axis=0) if music.ndim == 2 else music
            speech_mono = np.mean(speech, axis=0) if speech.ndim == 2 else speech
            
            # Signal-to-noise ratios
            music_snr = self._calculate_snr(original_mono, music_mono)
            speech_snr = self._calculate_snr(original_mono, speech_mono)
            
            # Reconstruction quality
            reconstructed = music_mono + speech_mono
            reconstruction_error = np.mean((original_mono - reconstructed)**2)
            
            # Spectral similarity
            music_spectral_sim = self._calculate_spectral_similarity(original_mono, music_mono)
            speech_spectral_sim = self._calculate_spectral_similarity(original_mono, speech_mono)
            
            # Overall quality score
            overall_quality = (music_snr + speech_snr + music_spectral_sim + speech_spectral_sim) / 40.0
            overall_quality = max(0.0, min(1.0, overall_quality))  # Clamp to [0, 1]
            
            return {
                'music_snr': float(music_snr),
                'speech_snr': float(speech_snr),
                'reconstruction_error': float(reconstruction_error),
                'music_spectral_similarity': float(music_spectral_sim),
                'speech_spectral_similarity': float(speech_spectral_sim),
                'overall_quality': float(overall_quality),
                'quality_grade': self._grade_quality(overall_quality)
            }
        
        except Exception as e:
            logger.warning(f"Quality analysis failed: {e}")
            return {
                'overall_quality': 0.5,
                'quality_grade': 'unknown'
            }
    
    def _post_process_music(self, music: np.ndarray, sr: int) -> np.ndarray:
        """Post-process music component"""
        try:
            # Convert to mono for processing
            music_mono = np.mean(music, axis=0) if music.ndim == 2 else music
            
            # Enhance harmonic content
            harmonic, _ = librosa.effects.hpss(music_mono, margin=2.0)
            
            # Apply gentle EQ to enhance musicality
            enhanced_music = self._apply_music_eq(harmonic, sr)
            
            # Convert back to stereo
            if music.ndim == 2:
                processed_music = np.stack([enhanced_music, enhanced_music])
            else:
                processed_music = enhanced_music
            
            return processed_music
        except Exception as e:
            logger.warning(f"Music post-processing failed: {e}")
            return music
    
    def _post_process_speech(self, speech: np.ndarray, sr: int) -> np.ndarray:
        """Post-process speech component"""
        try:
            # Convert to mono for processing
            speech_mono = np.mean(speech, axis=0) if speech.ndim == 2 else speech
            
            # Enhance speech intelligibility
            enhanced_speech = self._enhance_speech_intelligibility(speech_mono, sr)
            
            # Noise reduction
            denoised_speech = self._reduce_noise(enhanced_speech, sr)
            
            # Convert back to stereo
            if speech.ndim == 2:
                processed_speech = np.stack([denoised_speech, denoised_speech])
            else:
                processed_speech = denoised_speech
            
            return processed_speech
        except Exception as e:
            logger.warning(f"Speech post-processing failed: {e}")
            return speech
    
    def _generate_separation_report(self, quality_metrics: Dict[str, Any],
                                   source_classification: Dict[str, Any], 
                                   duration: float) -> Dict[str, Any]:
        """Generate comprehensive separation report"""
        # Summary statistics
        total_sources = len(source_classification)
        music_sources = sum(1 for c in source_classification.values() 
                          if c.get('primary_type') == 'music')
        speech_sources = sum(1 for c in source_classification.values() 
                           if c.get('primary_type') == 'speech')
        
        # Quality assessment
        overall_quality = quality_metrics.get('overall_quality', 0.5)
        quality_grade = quality_metrics.get('quality_grade', 'unknown')
        
        return {
            'summary': {
                'duration': duration,
                'total_sources_separated': total_sources,
                'music_sources': music_sources,
                'speech_sources': speech_sources,
                'overall_quality': overall_quality,
                'quality_grade': quality_grade
            },
            'detailed_metrics': quality_metrics,
            'source_breakdown': source_classification,
            'processing_info': {
                'model_used': 'demucs' if self.separation_model else 'basic_hpss',
                'device': str(self.device)
            }
        }
    
    def _save_separated_tracks(self, music: np.ndarray, speech: np.ndarray, 
                              sr: int, original_path: str) -> Dict[str, str]:
        """Save separated tracks to files"""
        try:
            # Create output directory
            base_name = os.path.splitext(os.path.basename(original_path))[0]
            output_dir = os.path.join(os.path.dirname(original_path), f"{base_name}_separated")
            os.makedirs(output_dir, exist_ok=True)
            
            output_paths = {}
            
            # Save music track
            music_path = os.path.join(output_dir, f"{base_name}_music.wav")
            sf.write(music_path, music.T, sr)  # Transpose for soundfile
            output_paths['music'] = music_path
            
            # Save speech track
            speech_path = os.path.join(output_dir, f"{base_name}_speech.wav")
            sf.write(speech_path, speech.T, sr)  # Transpose for soundfile
            output_paths['speech'] = speech_path
            
            return output_paths
            
        except Exception as e:
            logger.error(f"Failed to save separated tracks: {e}")
            return {}
    
    def _detect_speech_regions_basic(self, audio: np.ndarray, sr: int) -> np.ndarray:
        """Basic speech region detection"""
        try:
            # Use spectral centroid and energy to detect speech
            spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
            rms = librosa.feature.rms(y=audio)[0]
            
            # Speech detection criteria
            speech_mask = ((spectral_centroid > 1000) & (spectral_centroid < 4000) & 
                          (rms > np.percentile(rms, 25)))
            
            # Create speech signal
            stft = librosa.stft(audio)
            speech_stft = stft.copy()
            
            # Apply mask
            for i, is_speech in enumerate(speech_mask):
                if not is_speech and i < speech_stft.shape[1]:
                    speech_stft[:, i] *= 0.1
            
            speech_audio = librosa.istft(speech_stft)
            return speech_audio
        except Exception as e:
            logger.warning(f"Speech detection failed: {e}")
            return np.zeros_like(audio)
    
    def _get_device(self) -> torch.device:
        """Get the best available device"""
        if torch.cuda.is_available():
            return torch.device("cuda")
        elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
            return torch.device("mps")  # Apple Silicon
        else:
            return torch.device("cpu")
    
    def _calculate_snr(self, signal: np.ndarray, noise: np.ndarray) -> float:
        """Calculate signal-to-noise ratio"""
        try:
            signal_power = np.mean(signal**2)
            noise_power = np.mean(noise**2)
            
            if noise_power == 0:
                return 20.0  # High SNR
            
            snr = 10 * np.log10(signal_power / noise_power)
            return float(snr)
        except:
            return 10.0  # Default SNR
    
    def _calculate_spectral_similarity(self, signal1: np.ndarray, signal2: np.ndarray) -> float:
        """Calculate spectral similarity between two signals"""
        try:
            # Compute spectrograms
            stft1 = np.abs(librosa.stft(signal1))
            stft2 = np.abs(librosa.stft(signal2))
            
            # Ensure same shape
            min_frames = min(stft1.shape[1], stft2.shape[1])
            stft1 = stft1[:, :min_frames]
            stft2 = stft2[:, :min_frames]
            
            # Calculate correlation
            correlation = np.corrcoef(stft1.flatten(), stft2.flatten())[0, 1]
            
            return max(0, correlation)  # Clip negative correlations to 0
        except:
            return 0.5  # Default similarity
    
    def _grade_quality(self, quality_score: float) -> str:
        """Grade separation quality"""
        if quality_score > 0.8:
            return 'excellent'
        elif quality_score > 0.6:
            return 'good'
        elif quality_score > 0.4:
            return 'fair'
        else:
            return 'poor'
    
    def _apply_music_eq(self, audio: np.ndarray, sr: int) -> np.ndarray:
        """Apply EQ to enhance music"""
        try:
            # Simple frequency domain filtering
            stft = librosa.stft(audio)
            
            # Enhance mid frequencies (where most music content resides)
            freqs = librosa.fft_frequencies(sr=sr)
            music_freq_mask = (freqs > 200) & (freqs < 8000)
            
            # Apply gentle boost
            stft[music_freq_mask] *= 1.1
            
            enhanced = librosa.istft(stft)
            return enhanced
        except:
            return audio
    
    def _enhance_speech_intelligibility(self, audio: np.ndarray, sr: int) -> np.ndarray:
        """Enhance speech intelligibility"""
        try:
            # Focus on speech frequency range (300-3400 Hz)
            stft = librosa.stft(audio)
            freqs = librosa.fft_frequencies(sr=sr)
            
            speech_mask = (freqs >= 300) & (freqs <= 3400)
            
            # Enhance speech frequencies
            stft[speech_mask] *= 1.2
            
            enhanced = librosa.istft(stft)
            return enhanced
        except:
            return audio
    
    def _reduce_noise(self, audio: np.ndarray, sr: int) -> np.ndarray:
        """Basic noise reduction"""
        try:
            # Simple spectral gating
            stft = librosa.stft(audio)
            magnitude = np.abs(stft)
            
            # Estimate noise floor
            noise_floor = np.percentile(magnitude, 10)
            
            # Apply soft threshold
            mask = magnitude > (noise_floor * 2)
            stft = stft * mask
            
            denoised = librosa.istft(stft)
            return denoised
        except:
            return audio
    
    async def _engine_health_check(self) -> bool:
        """Engine-specific health check"""
        try:
            # Check if model is loaded
            if not self.model:
                return False
            
            # Check model readiness
            if hasattr(self.model, 'is_ready') and callable(self.model.is_ready):
                return self.model.is_ready()
            
            return True
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'system_type': self.system_type,
            'device': str(self.device),
            'demucs_available': DEMUCS_AVAILABLE,
            'separation_model_loaded': self.separation_model is not None,
            'processing_config': {
                'sample_rate': self.sample_rate,
                'confidence_threshold': self.confidence_threshold,
                'snr_threshold': self.snr_threshold
            },
            'dependencies': self._check_dependencies(),
            'status': self.get_status()
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check dependency availability"""
        dependencies = {}
        
        try:
            import torch
            dependencies['torch'] = True
            dependencies['cuda_available'] = torch.cuda.is_available()
        except ImportError:
            dependencies['torch'] = False
            dependencies['cuda_available'] = False
        
        try:
            import torchaudio
            dependencies['torchaudio'] = True
        except ImportError:
            dependencies['torchaudio'] = False
        
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        dependencies['demucs'] = DEMUCS_AVAILABLE
        
        try:
            import soundfile
            dependencies['soundfile'] = True
        except ImportError:
            dependencies['soundfile'] = False
        
        return dependencies
    
    async def _cleanup_resources(self):
        """Clean up system resources"""
        try:
            if self.separation_model is not None:
                # Clear GPU memory if using CUDA
                if 'cuda' in str(self.device):
                    torch.cuda.empty_cache()
                
                self.separation_model = None
            
            self.model = None
            
            logger.info("Music/Speech Separator Engine resources cleaned up")
            
        except Exception as e:
            logger.error(f"Error cleaning up resources: {e}")


# Legacy compatibility function for the old orchestrator
def process_video(video_path: str, metadata: Dict = None) -> Dict[str, Any]:
    """
    Legacy compatibility function for existing orchestrator integration
    """
    try:
        # Create engine instance
        engine = MusicSpeechSeparatorEngine()
        
        # Run synchronously for compatibility
        async def _async_process():
            await engine.initialize()
            result = await engine.process_with_monitoring(video_path)
            return result
        
        # Get or create event loop
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        processing_result = loop.run_until_complete(_async_process())
        
        if processing_result.success:
            data = processing_result.data
            return {
                'system_id': '20',
                'system_name': 'Music/Speech Separator',
                'video_path': video_path,
                'duration': data.get('duration', 0.0),
                'separated_sources': data.get('separated_sources', {}),
                'quality_metrics': data.get('quality_metrics', {}),
                'separation_report': data.get('separation_report', {}),
                'processing_time': processing_result.processing_time,
                'processing_method': data.get('processing_method', 'unknown')
            }
        else:
            return {
                'system_id': '20',
                'error': processing_result.error,
                'separation_failed': True
            }
    
    except Exception as e:
        logger.error(f"Legacy compatibility function failed: {e}")
        return {
            'system_id': '20',
            'error': str(e),
            'separation_failed': True
        }