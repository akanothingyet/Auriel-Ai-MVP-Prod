"""
System 15: Speech Analysis Engine
Analyzes speech patterns, prosody, speaker characteristics, and emotional content
"""

import librosa
import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
import os
import soundfile as sf
from scipy.signal import find_peaks
import webrtcvad
from python_speech_features import mfcc, delta, logfbank

# Base class import - will be provided by the framework
try:
    from src.backend.core.base_engine import BaseEngine
except ImportError:
    # Fallback for standalone testing
    class BaseEngine:
        def __init__(self):
            self.logger = logging.getLogger(__name__)
        def _get_processing_time(self):
            return 0.0

class SpeechAnalysisEngine(BaseEngine):
    """
    Speech Analysis Engine for comprehensive speech pattern analysis.
    Performs VAD, prosody analysis, speaker diarization, and emotion detection.
    """
    
    def __init__(self):
        super().__init__()
        self.system_id = "15"
        self.system_name = "Speech Analysis Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Speech analysis parameters
        self.sample_rate = 16000
        self.frame_duration = 0.03  # 30ms frames
        self.hop_length = 512
        
        # Initialize VAD (Voice Activity Detection)
        try:
            self.vad = webrtcvad.Vad()
            self.vad.set_mode(2)  # Aggressiveness level 0-3
        except Exception as e:
            self.logger.warning(f"VAD initialization failed: {e}")
            self.vad = None
        
        # Speaker diarization parameters
        self.speaker_models = {}
        self.min_speaker_duration = 1.0
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """
        Process video to analyze speech patterns, prosody, and speaker characteristics.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing speech analysis results
        """
        try:
            return self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, metadata)
    
    def _primary_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Primary speech analysis using comprehensive speech processing."""
        # Extract audio from video
        try:
            audio, sr = librosa.load(video_path, sr=self.sample_rate)
            duration = len(audio) / sr
        except Exception as e:
            self.logger.error(f"Failed to load audio: {e}")
            raise
        
        # Voice Activity Detection
        speech_segments = self._detect_speech_segments(audio, sr)
        
        # Speech feature extraction
        speech_features = self._extract_speech_features(audio, sr)
        
        # Prosodic analysis
        prosody_analysis = self._analyze_prosody(audio, sr)
        
        # Speaker diarization
        speaker_segments = self._perform_speaker_diarization(audio, sr, speech_segments)
        
        # Speech quality assessment
        quality_metrics = self._assess_speech_quality(audio, sr)
        
        # Emotion detection from speech
        emotion_analysis = self._detect_speech_emotion(speech_features, prosody_analysis)
        
        # Engagement factors analysis
        engagement_metrics = self._analyze_engagement_factors(
            prosody_analysis, quality_metrics, speech_segments
        )
        
        result = {
            'system_id': self.system_id,
            'video_path': video_path,
            'duration': duration,
            'speech_segments': speech_segments,
            'speech_features': speech_features,
            'prosody': prosody_analysis,
            'speakers': speaker_segments,
            'quality': quality_metrics,
            'emotion': emotion_analysis,
            'engagement': engagement_metrics,
            'processing_time': self._get_processing_time()
        }
        
        return result
    
    def _detect_speech_segments(self, audio: np.ndarray, sr: int) -> List[Dict[str, Any]]:
        """Detect speech segments using Voice Activity Detection."""
        if self.vad is None:
            # Fallback to energy-based detection
            return self._detect_speech_segments_energy(audio, sr)
        
        # Convert to 16-bit PCM for WebRTC VAD
        audio_16bit = (audio * 32767).astype(np.int16)
        
        frame_length = int(self.frame_duration * sr)
        segments = []
        current_segment = None
        
        for i in range(0, len(audio_16bit), frame_length):
            frame = audio_16bit[i:i + frame_length]
            
            # Pad frame if necessary
            if len(frame) < frame_length:
                frame = np.pad(frame, (0, frame_length - len(frame)), mode='constant')
            
            # Convert to bytes for VAD
            frame_bytes = frame.tobytes()
            
            try:
                is_speech = self.vad.is_speech(frame_bytes, sr)
                
                start_time = i / sr
                end_time = (i + frame_length) / sr
                
                if is_speech:
                    if current_segment is None:
                        current_segment = {
                            'start': start_time,
                            'end': end_time,
                            'confidence': 1.0
                        }
                    else:
                        current_segment['end'] = end_time
                else:
                    if current_segment is not None:
                        # End current segment if it's long enough
                        if current_segment['end'] - current_segment['start'] > 0.5:
                            segments.append(current_segment)
                        current_segment = None
                        
            except Exception as e:
                self.logger.warning(f"VAD failed for frame at {start_time}: {e}")
        
        # Add final segment if exists
        if current_segment is not None:
            if current_segment['end'] - current_segment['start'] > 0.5:
                segments.append(current_segment)
        
        return segments
    
    def _detect_speech_segments_energy(self, audio: np.ndarray, sr: int) -> List[Dict[str, Any]]:
        """Fallback speech detection using energy thresholding."""
        # Calculate RMS energy
        hop_length = 512
        frame_length = 2048
        rms = librosa.feature.rms(y=audio, frame_length=frame_length, hop_length=hop_length)[0]
        
        # Dynamic threshold
        threshold = np.mean(rms) * 0.5
        
        # Find speech segments
        speech_frames = rms > threshold
        segments = []
        
        # Convert frame indices to time segments
        in_segment = False
        start_frame = 0
        
        for i, is_speech in enumerate(speech_frames):
            if is_speech and not in_segment:
                start_frame = i
                in_segment = True
            elif not is_speech and in_segment:
                start_time = librosa.frames_to_time(start_frame, sr=sr, hop_length=hop_length)
                end_time = librosa.frames_to_time(i, sr=sr, hop_length=hop_length)
                if end_time - start_time > 0.5:  # Minimum segment duration
                    segments.append({
                        'start': float(start_time),
                        'end': float(end_time),
                        'confidence': 0.7
                    })
                in_segment = False
        
        # Handle last segment
        if in_segment:
            start_time = librosa.frames_to_time(start_frame, sr=sr, hop_length=hop_length)
            end_time = len(audio) / sr
            if end_time - start_time > 0.5:
                segments.append({
                    'start': float(start_time),
                    'end': float(end_time),
                    'confidence': 0.7
                })
        
        return segments
    
    def _extract_speech_features(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract comprehensive speech features."""
        features = {}
        
        try:
            # MFCC features (Mel-frequency cepstral coefficients)
            mfcc_features = mfcc(audio, sr, numcep=13, nfilt=26, nfft=1024)
            delta_features = delta(mfcc_features, 2)
            delta2_features = delta(delta_features, 2)
            
            features['mfcc'] = {
                'mean': np.mean(mfcc_features, axis=0).tolist(),
                'std': np.std(mfcc_features, axis=0).tolist()
            }
        except Exception as e:
            self.logger.warning(f"MFCC extraction failed: {e}")
            features['mfcc'] = {'mean': [], 'std': []}
        
        # Spectral features specific to speech
        try:
            spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
            zero_crossing_rate = librosa.feature.zero_crossing_rate(audio)[0]
            
            features['spectral'] = {
                'centroid_mean': float(np.mean(spectral_centroid)),
                'centroid_std': float(np.std(spectral_centroid)),
                'rolloff_mean': float(np.mean(spectral_rolloff)),
                'rolloff_std': float(np.std(spectral_rolloff)),
                'zcr_mean': float(np.mean(zero_crossing_rate)),
                'zcr_std': float(np.std(zero_crossing_rate))
            }
        except Exception as e:
            self.logger.warning(f"Spectral feature extraction failed: {e}")
            features['spectral'] = {
                'centroid_mean': 0.0,
                'centroid_std': 0.0,
                'rolloff_mean': 0.0,
                'rolloff_std': 0.0,
                'zcr_mean': 0.0,
                'zcr_std': 0.0
            }
        
        # Formant analysis
        formants = self._extract_formants(audio, sr)
        features['formants'] = formants
        
        return features
    
    def _analyze_prosody(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze prosodic features of speech."""
        prosody = {}
        
        # Fundamental frequency (F0) analysis
        f0 = self._extract_f0(audio, sr)
        prosody['f0'] = {
            'mean': f0['mean'],
            'std': f0['std'],
            'range': f0['range'],
            'contour': f0['contour_type']
        }
        
        # Energy/intensity analysis
        rms = librosa.feature.rms(y=audio, frame_length=2048, hop_length=512)[0]
        prosody['intensity'] = {
            'rms_mean': float(np.mean(rms)),
            'rms_std': float(np.std(rms)),
            'dynamic_range': float(np.max(rms) - np.min(rms))
        }
        
        # Speech rate analysis
        speech_rate = self._calculate_speech_rate(audio, sr)
        prosody['rate'] = speech_rate
        
        # Rhythm and timing analysis
        rhythm_features = self._analyze_rhythm(audio, sr)
        prosody['rhythm'] = rhythm_features
        
        return prosody
    
    def _perform_speaker_diarization(self, audio: np.ndarray, sr: int, 
                                    speech_segments: List[Dict]) -> List[Dict[str, Any]]:
        """Perform speaker diarization to identify different speakers."""
        if not speech_segments:
            return []
        
        speaker_segments = []
        current_speaker_id = 0
        
        for segment in speech_segments:
            start_sample = int(segment['start'] * sr)
            end_sample = int(segment['end'] * sr)
            segment_audio = audio[start_sample:end_sample]
            
            if len(segment_audio) < sr * self.min_speaker_duration:
                continue
            
            # Extract speaker embedding (simplified approach)
            speaker_features = self._extract_speaker_features(segment_audio, sr)
            
            # Compare with existing speakers
            speaker_id = self._identify_speaker(speaker_features, current_speaker_id)
            
            if speaker_id > current_speaker_id:
                current_speaker_id = speaker_id
            
            speaker_segments.append({
                'start': segment['start'],
                'end': segment['end'],
                'speaker_id': f"speaker_{speaker_id}",
                'confidence': 0.8
            })
        
        return speaker_segments
    
    def _assess_speech_quality(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Assess technical quality of speech audio."""
        quality = {}
        
        # Signal-to-noise ratio estimation
        snr = self._estimate_snr(audio)
        quality['snr'] = float(snr)
        
        # Clarity metrics
        clarity = self._assess_speech_clarity(audio, sr)
        quality['clarity'] = clarity
        
        # Dynamic range
        rms = librosa.feature.rms(y=audio)[0]
        dynamic_range = 20 * np.log10(np.max(rms) / (np.min(rms) + 1e-10))
        quality['dynamic_range_db'] = float(dynamic_range)
        
        # Distortion detection
        distortion = self._detect_distortion(audio)
        quality['distortion'] = distortion
        
        # Overall quality score
        quality_score = self._calculate_overall_quality(quality)
        quality['overall_score'] = quality_score
        
        return quality
    
    def _detect_speech_emotion(self, speech_features: Dict[str, Any], 
                              prosody: Dict[str, Any]) -> Dict[str, Any]:
        """Detect emotional content from speech patterns."""
        emotion_scores = {
            'neutral': 0.0,
            'happy': 0.0,
            'sad': 0.0,
            'angry': 0.0,
            'excited': 0.0,
            'calm': 0.0
        }
        
        # Prosody-based emotion detection
        f0_mean = prosody['f0']['mean']
        f0_std = prosody['f0']['std']
        intensity_mean = prosody['intensity']['rms_mean']
        speech_rate = prosody['rate']['syllables_per_second']
        
        # High F0 variance and intensity suggests excitement/anger
        if f0_std > 50 and intensity_mean > 0.1:
            if speech_rate > 4:  # Fast speech
                emotion_scores['excited'] += 0.4
                emotion_scores['angry'] += 0.3
            else:
                emotion_scores['happy'] += 0.4
        
        # Low F0 and intensity suggests sadness/calmness
        elif f0_mean < 150 and intensity_mean < 0.05:
            if f0_std < 20:
                emotion_scores['sad'] += 0.4
            else:
                emotion_scores['calm'] += 0.4
        
        # Moderate values suggest neutral
        else:
            emotion_scores['neutral'] += 0.5
        
        # Normalize scores
        total_score = sum(emotion_scores.values())
        if total_score > 0:
            emotion_scores = {k: v/total_score for k, v in emotion_scores.items()}
        
        primary_emotion = max(emotion_scores, key=emotion_scores.get)
        confidence = emotion_scores[primary_emotion]
        
        return {
            'primary_emotion': primary_emotion,
            'confidence': confidence,
            'all_scores': emotion_scores
        }
    
    def _analyze_engagement_factors(self, prosody: Dict[str, Any], 
                                   quality: Dict[str, Any],
                                   speech_segments: List[Dict]) -> Dict[str, Any]:
        """Analyze factors that contribute to speech engagement."""
        engagement = {}
        
        # Calculate speech-to-silence ratio
        if speech_segments:
            total_speech_time = sum(seg['end'] - seg['start'] for seg in speech_segments)
            total_duration = speech_segments[-1]['end'] if speech_segments else 0
            speech_ratio = total_speech_time / total_duration if total_duration > 0 else 0
        else:
            speech_ratio = 0
        
        engagement['speech_ratio'] = float(speech_ratio)
        
        # Prosodic variation (more variation = more engaging)
        f0_variation = prosody['f0']['std'] / (prosody['f0']['mean'] + 1e-10)
        intensity_variation = prosody['intensity']['rms_std'] / (prosody['intensity']['rms_mean'] + 1e-10)
        
        engagement['prosodic_variation'] = {
            'pitch_variation': float(f0_variation),
            'intensity_variation': float(intensity_variation)
        }
        
        # Speech clarity and quality impact
        engagement['clarity_score'] = quality['clarity']['overall']
        engagement['quality_score'] = quality['overall_score']
        
        # Calculate overall engagement score
        engagement_score = (
            speech_ratio * 0.3 +
            min(f0_variation, 1.0) * 0.25 +
            min(intensity_variation, 1.0) * 0.25 +
            quality['clarity']['overall'] * 0.2
        )
        
        engagement['overall_score'] = float(min(engagement_score, 1.0))
        
        return engagement
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for speech analysis system."""
        return {
            'status': 'ready',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'dependencies': self._check_dependencies(),
            'vad_initialized': self.vad is not None,
            'config_loaded': True
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        try:
            import webrtcvad
            dependencies['webrtcvad'] = True
        except ImportError:
            dependencies['webrtcvad'] = False
        
        try:
            from python_speech_features import mfcc
            dependencies['speech_features'] = True
        except ImportError:
            dependencies['speech_features'] = False
        
        return dependencies
    
    # Helper methods for speech analysis
    def _extract_formants(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract formant frequencies (simplified approach)."""
        try:
            # Pre-emphasis filter
            pre_emphasis = 0.97
            emphasized = np.append(audio[0], audio[1:] - pre_emphasis * audio[:-1])
            
            # Windowing and FFT
            windowed = emphasized * np.hamming(len(emphasized))
            fft = np.fft.rfft(windowed)
            magnitude = np.abs(fft)
            
            # Find peaks (simplified formant estimation)
            peaks, _ = find_peaks(magnitude, height=np.max(magnitude) * 0.1)
            
            # Convert to frequency
            freqs = np.fft.rfftfreq(len(emphasized), 1/sr)
            formant_freqs = freqs[peaks][:4]  # First 4 formants
            
            return {
                'f1': float(formant_freqs[0]) if len(formant_freqs) > 0 else 0.0,
                'f2': float(formant_freqs[1]) if len(formant_freqs) > 1 else 0.0,
                'f3': float(formant_freqs[2]) if len(formant_freqs) > 2 else 0.0,
                'f4': float(formant_freqs[3]) if len(formant_freqs) > 3 else 0.0
            }
        except Exception as e:
            self.logger.warning(f"Formant extraction failed: {e}")
            return {'f1': 0.0, 'f2': 0.0, 'f3': 0.0, 'f4': 0.0}
    
    def _extract_f0(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract fundamental frequency (pitch) information."""
        try:
            # Use librosa's piptrack for F0 estimation
            pitches, magnitudes = librosa.piptrack(y=audio, sr=sr, threshold=0.1)
            
            # Get the most prominent pitch at each frame
            f0_values = []
            for t in range(pitches.shape[1]):
                index = magnitudes[:, t].argmax()
                pitch = pitches[index, t] if magnitudes[index, t] > 0 else 0
                f0_values.append(pitch)
            
            f0_values = np.array(f0_values)
            valid_f0 = f0_values[f0_values > 0]
            
            if len(valid_f0) == 0:
                return {
                    'mean': 0.0,
                    'std': 0.0,
                    'range': 0.0,
                    'contour_type': 'flat'
                }
            
            f0_mean = np.mean(valid_f0)
            f0_std = np.std(valid_f0)
            f0_range = np.max(valid_f0) - np.min(valid_f0)
            
            # Classify F0 contour
            if f0_std < 10:
                contour_type = 'flat'
            elif f0_std < 30:
                contour_type = 'moderate'
            else:
                contour_type = 'dynamic'
            
            return {
                'mean': float(f0_mean),
                'std': float(f0_std),
                'range': float(f0_range),
                'contour_type': contour_type
            }
        except Exception as e:
            self.logger.warning(f"F0 extraction failed: {e}")
            return {
                'mean': 0.0,
                'std': 0.0,
                'range': 0.0,
                'contour_type': 'unknown'
            }
    
    def _calculate_speech_rate(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Calculate speech rate metrics."""
        try:
            # Simplified speech rate calculation based on energy peaks
            rms = librosa.feature.rms(y=audio, frame_length=2048, hop_length=512)[0]
            
            # Find energy peaks (approximating syllables)
            peaks, _ = find_peaks(rms, height=np.mean(rms), distance=int(sr/512 * 0.1))
            
            duration = len(audio) / sr
            syllables_per_second = len(peaks) / duration if duration > 0 else 0
            words_per_minute = syllables_per_second * 60 / 2  # Rough estimate: 2 syllables per word
            
            return {
                'syllables_per_second': float(syllables_per_second),
                'words_per_minute': float(words_per_minute),
                'total_syllables': len(peaks)
            }
        except Exception as e:
            self.logger.warning(f"Speech rate calculation failed: {e}")
            return {
                'syllables_per_second': 0.0,
                'words_per_minute': 0.0,
                'total_syllables': 0
            }
    
    def _analyze_rhythm(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze rhythmic patterns in speech."""
        try:
            # Onset detection for rhythm analysis
            onset_frames = librosa.onset.onset_detect(y=audio, sr=sr, units='frames')
            onset_times = librosa.frames_to_time(onset_frames, sr=sr)
            
            if len(onset_times) < 2:
                return {
                    'regularity': 0.0,
                    'avg_interval': 0.0,
                    'rhythm_type': 'irregular'
                }
            
            # Calculate intervals between onsets
            intervals = np.diff(onset_times)
            avg_interval = np.mean(intervals)
            interval_std = np.std(intervals)
            
            # Regularity score (lower std = more regular)
            regularity = 1.0 - min(interval_std / (avg_interval + 1e-10), 1.0)
            
            # Classify rhythm type
            if regularity > 0.7:
                rhythm_type = 'regular'
            elif regularity > 0.4:
                rhythm_type = 'semi_regular'
            else:
                rhythm_type = 'irregular'
            
            return {
                'regularity': float(regularity),
                'avg_interval': float(avg_interval),
                'rhythm_type': rhythm_type
            }
        except Exception as e:
            self.logger.warning(f"Rhythm analysis failed: {e}")
            return {
                'regularity': 0.0,
                'avg_interval': 0.0,
                'rhythm_type': 'unknown'
            }
    
    def _extract_speaker_features(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract features for speaker identification."""
        try:
            # MFCC features for speaker identification
            mfcc_features = mfcc(audio, sr, numcep=13)
            
            return {
                'mfcc_mean': np.mean(mfcc_features, axis=0).tolist(),
                'mfcc_std': np.std(mfcc_features, axis=0).tolist()
            }
        except Exception as e:
            self.logger.warning(f"Speaker feature extraction failed: {e}")
            return {
                'mfcc_mean': [],
                'mfcc_std': []
            }
    
    def _identify_speaker(self, features: Dict[str, Any], current_max_id: int) -> int:
        """Identify speaker based on features (simplified approach)."""
        # This is a simplified speaker identification
        # In production, you'd use more sophisticated clustering or classification
        return current_max_id + 1 if len(self.speaker_models) == 0 else current_max_id
    
    def _estimate_snr(self, audio: np.ndarray) -> float:
        """Estimate signal-to-noise ratio."""
        try:
            # Simple SNR estimation
            signal_power = np.mean(audio ** 2)
            
            # Estimate noise from quieter sections
            sorted_audio = np.sort(np.abs(audio))
            noise_estimate = np.mean(sorted_audio[:len(sorted_audio)//4] ** 2)
            
            if noise_estimate == 0:
                return 40.0  # High SNR
            
            snr = 10 * np.log10(signal_power / noise_estimate)
            return float(snr)
        except Exception as e:
            self.logger.warning(f"SNR estimation failed: {e}")
            return 15.0  # Default SNR
    
    def _assess_speech_clarity(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Assess speech clarity."""
        try:
            # Spectral clarity metrics
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr))
            spectral_bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=audio, sr=sr))
            
            # High-frequency energy (clarity indicator)
            fft = np.fft.rfft(audio)
            freqs = np.fft.rfftfreq(len(audio), 1/sr)
            
            high_freq_energy = np.sum(np.abs(fft[freqs > 2000])) / (np.sum(np.abs(fft)) + 1e-10)
            
            # Clarity score (0-1)
            clarity_score = min(high_freq_energy * 2, 1.0)
            
            return {
                'spectral_centroid': float(spectral_centroid),
                'spectral_bandwidth': float(spectral_bandwidth),
                'high_freq_ratio': float(high_freq_energy),
                'overall': float(clarity_score)
            }
        except Exception as e:
            self.logger.warning(f"Clarity assessment failed: {e}")
            return {
                'spectral_centroid': 0.0,
                'spectral_bandwidth': 0.0,
                'high_freq_ratio': 0.0,
                'overall': 0.5
            }
    
    def _detect_distortion(self, audio: np.ndarray) -> Dict[str, Any]:
        """Detect audio distortion."""
        try:
            # Clipping detection
            clipping_ratio = np.sum(np.abs(audio) > 0.95) / len(audio)
            
            # Harmonic distortion (simplified)
            fft = np.fft.rfft(audio)
            magnitude = np.abs(fft)
            
            # Look for harmonic peaks
            peak_indices = np.argsort(magnitude)[-10:]
            harmonics = 0
            
            for i, peak_idx in enumerate(peak_indices[:-1]):
                for j, other_peak_idx in enumerate(peak_indices[i+1:]):
                    if abs(other_peak_idx - 2 * peak_idx) < 5:
                        harmonics += 1
            
            distortion_score = clipping_ratio + harmonics / 100.0
            
            return {
                'clipping_ratio': float(clipping_ratio),
                'harmonic_distortion': harmonics,
                'overall_distortion': float(min(distortion_score, 1.0))
            }
        except Exception as e:
            self.logger.warning(f"Distortion detection failed: {e}")
            return {
                'clipping_ratio': 0.0,
                'harmonic_distortion': 0,
                'overall_distortion': 0.0
            }
    
    def _calculate_overall_quality(self, quality_metrics: Dict[str, Any]) -> float:
        """Calculate overall speech quality score."""
        try:
            # Normalize SNR to 0-1 scale
            snr_normalized = min(max(quality_metrics['snr'] - 10, 0) / 30, 1.0)
            
            clarity_score = quality_metrics['clarity']['overall']
            distortion_penalty = quality_metrics['distortion']['overall_distortion']
            
            overall = (snr_normalized * 0.4 + clarity_score * 0.4 + (1 - distortion_penalty) * 0.2)
            
            return float(overall)
        except Exception as e:
            self.logger.warning(f"Overall quality calculation failed: {e}")
            return 0.5
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback processing when primary analysis fails."""
        try:
            # Try basic audio loading
            audio, sr = librosa.load(video_path, sr=self.sample_rate)
            duration = len(audio) / sr
            
            # Basic energy analysis
            rms = librosa.feature.rms(y=audio)
            energy_mean = float(np.mean(rms))
            
            # Basic pitch estimation
            pitches, magnitudes = librosa.piptrack(y=audio, sr=sr)
            pitch_mean = float(np.mean(pitches[pitches > 0])) if np.any(pitches > 0) else 0.0
            
            return {
                'system_id': self.system_id,
                'video_path': video_path,
                'duration': duration,
                'energy': energy_mean,
                'pitch': pitch_mean,
                'analysis_type': 'fallback',
                'speech_segments': [],
                'speakers': [],
                'quality': {'overall_score': 0.5},
                'emotion': {'primary_emotion': 'neutral', 'confidence': 0.5},
                'engagement': {'overall_score': 0.5}
            }
        except Exception as e:
            return {
                'system_id': self.system_id,
                'video_path': video_path,
                'error': str(e),
                'analysis_type': 'fallback_failed'
            }


# Entry point for testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    engine = SpeechAnalysisEngine()
    print(f"System {engine.system_id}: {engine.system_name} initialized")
    print(f"Health check: {engine.health_check()}")