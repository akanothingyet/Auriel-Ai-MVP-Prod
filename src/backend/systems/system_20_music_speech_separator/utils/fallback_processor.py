"""
Fallback Separation Processor for Music/Speech Separator Engine

Provides simplified separation methods when advanced models are unavailable.
Uses basic signal processing techniques for music/speech isolation.
"""

import librosa
import numpy as np
import logging
from typing import Dict, Any, Tuple

logger = logging.getLogger(__name__)

class FallbackSeparationProcessor:
    """Simplified separation for fallback scenarios."""
    
    def __init__(self):
        self.sample_rate = 22050
        logger.info("Fallback Separation Processor initialized")
    
    def process_audio(self, audio_path: str) -> Dict[str, Any]:
        """Basic separation when main system fails."""
        try:
            # Load audio
            audio, sr = librosa.load(audio_path, sr=self.sample_rate, mono=False)
            
            # Ensure stereo
            if audio.ndim == 1:
                audio = np.stack([audio, audio])
            
            duration = audio.shape[1] / sr
            logger.info(f"Processing {duration:.2f}s audio with fallback method")
            
            # Convert to mono for processing
            mono_audio = np.mean(audio, axis=0)
            
            # Basic harmonic-percussive separation
            harmonic, percussive = librosa.effects.hpss(mono_audio, margin=1.0)
            
            # Simple speech detection
            speech = self._detect_speech_basic(mono_audio, sr)
            
            # Create music component (harmonic + percussive - speech)
            music = harmonic + percussive
            
            # Reduce music where speech is detected
            speech_regions = self._get_speech_regions(mono_audio, sr)
            for start_idx, end_idx in speech_regions:
                # Reduce music volume in speech regions
                music[start_idx:end_idx] *= 0.3
            
            # Convert to stereo
            music_stereo = np.stack([music, music])
            speech_stereo = np.stack([speech, speech])
            
            # Calculate basic quality metrics
            music_energy = np.mean(music**2)
            speech_energy = np.mean(speech**2)
            total_energy = np.mean(mono_audio**2)
            
            quality_score = min(1.0, (music_energy + speech_energy) / total_energy)
            
            return {
                'success': True,
                'separated_sources': {
                    'music': music_stereo.tolist(),
                    'speech': speech_stereo.tolist(),
                    'original': audio.tolist()
                },
                'separation_method': 'basic_hpss',
                'quality_metrics': {
                    'estimated_quality': quality_score,
                    'music_energy': float(music_energy),
                    'speech_energy': float(speech_energy),
                    'separation_ratio': float(music_energy / (speech_energy + 1e-8))
                },
                'analysis_type': 'fallback',
                'duration': duration
            }
            
        except Exception as e:
            logger.error(f"Fallback processing failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'analysis_type': 'fallback_failed'
            }
    
    def _detect_speech_basic(self, audio: np.ndarray, sr: int) -> np.ndarray:
        """Basic speech detection using spectral features."""
        try:
            # Use spectral centroid to identify speech regions
            spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
            
            # Use RMS energy for voice activity detection
            rms = librosa.feature.rms(y=audio)[0]
            
            # Speech typically has centroid in mid-frequency range
            speech_centroid_mask = (spectral_centroid > 1000) & (spectral_centroid < 4000)
            
            # Voice activity based on energy
            energy_threshold = np.percentile(rms, 30)
            voice_activity_mask = rms > energy_threshold
            
            # Combine criteria
            speech_frames = speech_centroid_mask & voice_activity_mask
            
            # Create speech signal by masking
            stft = librosa.stft(audio)
            speech_stft = stft.copy()
            
            # Apply mask to frequency domain
            hop_length = 512
            for i, is_speech in enumerate(speech_frames):
                if not is_speech and i < speech_stft.shape[1]:
                    speech_stft[:, i] *= 0.1  # Attenuate non-speech
                elif is_speech and i < speech_stft.shape[1]:
                    speech_stft[:, i] *= 1.2  # Enhance speech
            
            speech = librosa.istft(speech_stft)
            return speech
            
        except Exception as e:
            logger.warning(f"Speech detection failed: {e}")
            return np.zeros_like(audio)
    
    def _get_speech_regions(self, audio: np.ndarray, sr: int) -> list:
        """Identify time regions where speech is likely present."""
        try:
            # Use spectral centroid and energy features
            frame_length = 2048
            hop_length = 512
            
            spectral_centroid = librosa.feature.spectral_centroid(
                y=audio, sr=sr, frame_length=frame_length, hop_length=hop_length
            )[0]
            
            rms = librosa.feature.rms(
                y=audio, frame_length=frame_length, hop_length=hop_length
            )[0]
            
            # Define speech criteria
            speech_mask = (
                (spectral_centroid > 1000) & 
                (spectral_centroid < 4000) & 
                (rms > np.percentile(rms, 25))
            )
            
            # Convert frame indices to sample indices
            regions = []
            in_speech = False
            start_idx = 0
            
            for i, is_speech in enumerate(speech_mask):
                sample_idx = i * hop_length
                
                if is_speech and not in_speech:
                    # Start of speech region
                    start_idx = sample_idx
                    in_speech = True
                elif not is_speech and in_speech:
                    # End of speech region
                    end_idx = sample_idx
                    if end_idx - start_idx > sr * 0.1:  # At least 100ms
                        regions.append((start_idx, end_idx))
                    in_speech = False
            
            # Handle case where speech continues to end
            if in_speech:
                regions.append((start_idx, len(audio)))
            
            return regions
            
        except Exception as e:
            logger.warning(f"Speech region detection failed: {e}")
            return []
    
    def enhance_separation(self, music: np.ndarray, speech: np.ndarray, 
                          sr: int) -> Tuple[np.ndarray, np.ndarray]:
        """Apply post-processing to enhance separation quality."""
        try:
            # Enhance music component
            music_enhanced = self._enhance_music_component(music, sr)
            
            # Enhance speech component
            speech_enhanced = self._enhance_speech_component(speech, sr)
            
            return music_enhanced, speech_enhanced
            
        except Exception as e:
            logger.warning(f"Enhancement failed: {e}")
            return music, speech
    
    def _enhance_music_component(self, music: np.ndarray, sr: int) -> np.ndarray:
        """Enhance music component using spectral processing."""
        try:
            # Convert to mono if stereo
            if music.ndim == 2:
                music_mono = np.mean(music, axis=0)
                is_stereo = True
            else:
                music_mono = music
                is_stereo = False
            
            # Enhance harmonic content
            harmonic, percussive = librosa.effects.hpss(music_mono, margin=2.0)
            
            # Combine harmonic and percussive with emphasis on harmonic
            enhanced = 0.7 * harmonic + 0.3 * percussive
            
            # Apply gentle frequency shaping
            stft = librosa.stft(enhanced)
            freqs = librosa.fft_frequencies(sr=sr)
            
            # Boost mid frequencies where most music content resides
            music_freq_boost = np.ones_like(freqs)
            music_freq_boost[(freqs > 200) & (freqs < 8000)] = 1.1
            
            stft *= music_freq_boost[:, np.newaxis]
            enhanced = librosa.istft(stft)
            
            # Convert back to original format
            if is_stereo:
                enhanced = np.stack([enhanced, enhanced])
            
            return enhanced
            
        except Exception as e:
            logger.warning(f"Music enhancement failed: {e}")
            return music
    
    def _enhance_speech_component(self, speech: np.ndarray, sr: int) -> np.ndarray:
        """Enhance speech component for better intelligibility."""
        try:
            # Convert to mono if stereo
            if speech.ndim == 2:
                speech_mono = np.mean(speech, axis=0)
                is_stereo = True
            else:
                speech_mono = speech
                is_stereo = False
            
            # Apply spectral enhancement for speech intelligibility
            stft = librosa.stft(speech_mono)
            freqs = librosa.fft_frequencies(sr=sr)
            
            # Enhance speech frequency range (300-3400 Hz)
            speech_freq_boost = np.ones_like(freqs)
            speech_freq_boost[(freqs >= 300) & (freqs <= 3400)] = 1.3
            
            stft *= speech_freq_boost[:, np.newaxis]
            enhanced = librosa.istft(stft)
            
            # Simple noise gating
            rms = librosa.feature.rms(y=enhanced)[0]
            noise_floor = np.percentile(rms, 20)
            
            # Create time-domain mask
            frame_length = len(enhanced) // len(rms)
            mask = np.repeat(rms > noise_floor * 1.5, frame_length)[:len(enhanced)]
            
            enhanced = enhanced * mask
            
            # Convert back to original format
            if is_stereo:
                enhanced = np.stack([enhanced, enhanced])
            
            return enhanced
            
        except Exception as e:
            logger.warning(f"Speech enhancement failed: {e}")
            return speech
    
    def analyze_audio_content(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze audio content to determine music vs speech dominance."""
        try:
            # Extract features for analysis
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr))
            spectral_bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=audio, sr=sr))
            spectral_rolloff = np.mean(librosa.feature.spectral_rolloff(y=audio, sr=sr))
            zcr = np.mean(librosa.feature.zero_crossing_rate(audio))
            
            # Harmonic-percussive ratio
            harmonic, percussive = librosa.effects.hpss(audio)
            harmonic_ratio = np.mean(harmonic**2) / (np.mean(audio**2) + 1e-8)
            
            # Tempo analysis
            tempo, _ = librosa.beat.beat_track(y=audio, sr=sr)
            
            # Speech indicators
            speech_score = 0.0
            if 1000 < spectral_centroid < 4000:  # Speech frequency range
                speech_score += 0.3
            if zcr > 0.05:  # High zero crossing rate
                speech_score += 0.2
            if harmonic_ratio < 0.6:  # Less harmonic content
                speech_score += 0.2
            
            # Music indicators
            music_score = 0.0
            if harmonic_ratio > 0.6:  # High harmonic content
                music_score += 0.4
            if 60 < tempo < 200:  # Musical tempo range
                music_score += 0.3
            if spectral_bandwidth > 1000:  # Rich frequency content
                music_score += 0.2
            
            # Determine dominant content type
            if music_score > speech_score:
                dominant_type = 'music'
                confidence = music_score
            else:
                dominant_type = 'speech'
                confidence = speech_score
            
            return {
                'dominant_type': dominant_type,
                'confidence': float(confidence),
                'music_score': float(music_score),
                'speech_score': float(speech_score),
                'features': {
                    'spectral_centroid': float(spectral_centroid),
                    'spectral_bandwidth': float(spectral_bandwidth),
                    'spectral_rolloff': float(spectral_rolloff),
                    'zero_crossing_rate': float(zcr),
                    'harmonic_ratio': float(harmonic_ratio),
                    'tempo': float(tempo)
                }
            }
            
        except Exception as e:
            logger.warning(f"Content analysis failed: {e}")
            return {
                'dominant_type': 'unknown',
                'confidence': 0.5,
                'music_score': 0.5,
                'speech_score': 0.5
            }