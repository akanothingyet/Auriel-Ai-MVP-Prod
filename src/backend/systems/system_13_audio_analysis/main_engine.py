"""
System 13: Audio Analysis Engine
Comprehensive audio feature extraction and analysis for video content
"""

import os
import sys
import json
import logging
import traceback
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime
import time

# Audio processing imports
import numpy as np
import librosa
import soundfile as sf


class AudioAnalysisEngine:
    """
    System 13: Audio Analysis Engine
    
    Extracts comprehensive audio features including:
    - Spectral characteristics (centroids, rolloff, bandwidth)
    - Temporal features (tempo, beat tracking, onset detection)
    - Timbral features (MFCCs, chroma, tonnetz)
    - Energy and dynamics (RMS, zero-crossing rate)
    - Harmonic and percussive components
    """
    
    def __init__(self):
        """Initialize the Audio Analysis Engine."""
        self.system_id = "13"
        self.system_name = "Audio Analysis Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        self.enabled = True
        
        # Audio processing parameters
        self.sample_rate = 22050
        self.n_fft = 2048
        self.hop_length = 512
        self.n_mfcc = 13
        self.n_chroma = 12
        
        # Analysis thresholds
        self.silence_threshold = -40  # dB
        self.peak_threshold = -3  # dB
        
        self.logger = self._setup_logging()
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for the audio analysis engine."""
        logger = logging.getLogger(f"auriel.systems.{self.system_id}")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                f'[%(asctime)s] [System {self.system_id}] %(levelname)s: %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Process video to extract and analyze audio features.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing comprehensive audio analysis results
        """
        start_time = time.time()
        self.logger.info(f"Starting audio analysis for: {video_path}")
        
        try:
            # Load audio from video
            audio_data, sr = self._load_audio(video_path)
            
            if audio_data is None:
                return self._create_error_response("Failed to load audio", video_path)
            
            # Extract comprehensive audio features
            features = self._extract_features(audio_data, sr)
            
            # Analyze audio segments
            segments = self._analyze_segments(audio_data, sr)
            
            # Detect audio events
            events = self._detect_events(audio_data, sr)
            
            # Calculate quality metrics
            quality = self._assess_audio_quality(audio_data, sr)
            
            processing_time = time.time() - start_time
            
            result = {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'version': self.version,
                'timestamp': datetime.now().isoformat(),
                'video_path': video_path,
                'status': 'success',
                'processing_time': processing_time,
                'audio_info': {
                    'duration': len(audio_data) / sr,
                    'sample_rate': sr,
                    'channels': 1 if audio_data.ndim == 1 else audio_data.shape[1]
                },
                'features': features,
                'segments': segments,
                'events': events,
                'quality': quality,
                'recommendations': self._generate_recommendations(features, quality)
            }
            
            self.logger.info(f"Audio analysis completed in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            self.logger.error(f"Error during audio analysis: {str(e)}")
            self.logger.error(traceback.format_exc())
            return self._create_error_response(str(e), video_path)
    
    def process_video(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Alias for process method to match expected interface."""
        return self.process(video_path, metadata)
    
    def _load_audio(self, video_path: str) -> Tuple[Optional[np.ndarray], Optional[int]]:
        """Load audio from video file."""
        try:
            # Load audio with librosa (handles video files)
            audio, sr = librosa.load(video_path, sr=self.sample_rate, mono=True)
            self.logger.info(f"Loaded audio: {len(audio)/sr:.2f}s at {sr}Hz")
            return audio, sr
        except Exception as e:
            self.logger.error(f"Failed to load audio: {str(e)}")
            return None, None
    
    def _extract_features(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract comprehensive audio features."""
        features = {}
        
        try:
            # Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=audio, sr=sr, hop_length=self.hop_length)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr, hop_length=self.hop_length)[0]
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=sr, hop_length=self.hop_length)[0]
            
            features['spectral'] = {
                'centroid_mean': float(np.mean(spectral_centroids)),
                'centroid_std': float(np.std(spectral_centroids)),
                'rolloff_mean': float(np.mean(spectral_rolloff)),
                'rolloff_std': float(np.std(spectral_rolloff)),
                'bandwidth_mean': float(np.mean(spectral_bandwidth)),
                'bandwidth_std': float(np.std(spectral_bandwidth))
            }
            
            # Temporal features
            zero_crossing_rate = librosa.feature.zero_crossing_rate(audio, hop_length=self.hop_length)[0]
            rms_energy = librosa.feature.rms(y=audio, hop_length=self.hop_length)[0]
            
            features['temporal'] = {
                'zcr_mean': float(np.mean(zero_crossing_rate)),
                'zcr_std': float(np.std(zero_crossing_rate)),
                'rms_mean': float(np.mean(rms_energy)),
                'rms_std': float(np.std(rms_energy)),
                'dynamic_range': float(np.max(rms_energy) - np.min(rms_energy))
            }
            
            # MFCCs (Mel-frequency cepstral coefficients)
            mfccs = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=self.n_mfcc, hop_length=self.hop_length)
            features['mfcc'] = {
                'mean': [float(x) for x in np.mean(mfccs, axis=1)],
                'std': [float(x) for x in np.std(mfccs, axis=1)]
            }
            
            # Chroma features
            chroma = librosa.feature.chroma_stft(y=audio, sr=sr, hop_length=self.hop_length)
            features['chroma'] = {
                'mean': [float(x) for x in np.mean(chroma, axis=1)],
                'std': [float(x) for x in np.std(chroma, axis=1)],
                'key_strength': float(np.max(np.mean(chroma, axis=1)))
            }
            
            # Tempo and beat tracking
            tempo, beats = librosa.beat.beat_track(y=audio, sr=sr, hop_length=self.hop_length)
            beat_times = librosa.frames_to_time(beats, sr=sr, hop_length=self.hop_length)
            
            features['rhythm'] = {
                'tempo': float(tempo),
                'beat_count': len(beats),
                'beat_regularity': float(np.std(np.diff(beat_times))) if len(beat_times) > 1 else 0,
                'average_beat_interval': float(np.mean(np.diff(beat_times))) if len(beat_times) > 1 else 0
            }
            
            # Harmonic and percussive components
            harmonic, percussive = librosa.effects.hpss(audio)
            
            features['harmonic_percussive'] = {
                'harmonic_ratio': float(np.sum(np.abs(harmonic)) / (np.sum(np.abs(audio)) + 1e-10)),
                'percussive_ratio': float(np.sum(np.abs(percussive)) / (np.sum(np.abs(audio)) + 1e-10)),
                'harmonic_mean': float(np.mean(np.abs(harmonic))),
                'percussive_mean': float(np.mean(np.abs(percussive)))
            }
            
        except Exception as e:
            self.logger.error(f"Error extracting features: {str(e)}")
            features['error'] = str(e)
        
        return features
    
    def _analyze_segments(self, audio: np.ndarray, sr: int) -> List[Dict[str, Any]]:
        """Analyze audio segments for scene detection."""
        segments = []
        
        try:
            # Compute onset envelope for segmentation
            onset_env = librosa.onset.onset_strength(y=audio, sr=sr, hop_length=self.hop_length)
            
            # Detect onset peaks
            peaks = librosa.util.peak_pick(
                onset_env,
                pre_max=3, post_max=3, pre_avg=3, post_avg=5,
                delta=0.5, wait=10
            )
            
            # Convert peaks to time
            peak_times = librosa.frames_to_time(peaks, sr=sr, hop_length=self.hop_length)
            
            # Create segments between peaks
            segment_starts = np.concatenate([[0], peak_times])
            segment_ends = np.concatenate([peak_times, [len(audio) / sr]])
            
            for i in range(min(10, len(segment_starts))):  # Limit to 10 segments for efficiency
                start_time = segment_starts[i]
                end_time = segment_ends[i]
                
                # Extract segment audio
                start_sample = int(start_time * sr)
                end_sample = int(end_time * sr)
                segment_audio = audio[start_sample:end_sample]
                
                if len(segment_audio) > 0:
                    # Calculate segment features
                    segment_rms = float(np.mean(librosa.feature.rms(y=segment_audio)))
                    segment_zcr = float(np.mean(librosa.feature.zero_crossing_rate(segment_audio)))
                    
                    segments.append({
                        'start_time': float(start_time),
                        'end_time': float(end_time),
                        'duration': float(end_time - start_time),
                        'rms_energy': segment_rms,
                        'zero_crossing_rate': segment_zcr,
                        'type': 'music' if segment_zcr < 0.1 else 'speech'
                    })
            
        except Exception as e:
            self.logger.error(f"Error analyzing segments: {str(e)}")
        
        return segments
    
    def _detect_events(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Detect audio events like silence, peaks, and transitions."""
        events = {
            'silence_periods': [],
            'peaks': [],
            'onsets': []
        }
        
        try:
            # Convert to dB
            audio_db = librosa.amplitude_to_db(np.abs(audio), ref=np.max)
            
            # Detect silence periods
            silence_mask = audio_db < self.silence_threshold
            silence_changes = np.diff(np.concatenate([[False], silence_mask, [False]]).astype(int))
            silence_starts = np.where(silence_changes == 1)[0]
            silence_ends = np.where(silence_changes == -1)[0]
            
            for start, end in zip(silence_starts[:5], silence_ends[:5]):  # Limit to 5 periods
                start_time = start / sr
                end_time = end / sr
                if end_time - start_time > 0.5:  # Only report silence > 0.5s
                    events['silence_periods'].append({
                        'start_time': float(start_time),
                        'end_time': float(end_time),
                        'duration': float(end_time - start_time)
                    })
            
            # Detect peaks
            peak_threshold_linear = librosa.db_to_amplitude(self.peak_threshold)
            peaks = librosa.util.peak_pick(
                np.abs(audio),
                pre_max=int(0.03 * sr), post_max=int(0.03 * sr),
                pre_avg=int(0.1 * sr), post_avg=int(0.1 * sr),
                delta=peak_threshold_linear, wait=int(0.1 * sr)
            )
            
            events['peaks'] = [{'time': float(p / sr), 'amplitude': float(np.abs(audio[p]))} 
                              for p in peaks[:10]]  # Limit to 10 peaks
            
            # Detect onsets
            onset_frames = librosa.onset.onset_detect(
                y=audio, sr=sr, hop_length=self.hop_length,
                backtrack=True, units='frames'
            )
            onset_times = librosa.frames_to_time(onset_frames, sr=sr, hop_length=self.hop_length)
            
            events['onsets'] = [{'time': float(t)} for t in onset_times[:20]]  # Limit to 20 onsets
            
        except Exception as e:
            self.logger.error(f"Error detecting events: {str(e)}")
        
        return events
    
    def _assess_audio_quality(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Assess audio quality metrics."""
        quality = {}
        
        try:
            # Calculate SNR (Signal-to-Noise Ratio) estimate
            rms = librosa.feature.rms(y=audio, hop_length=self.hop_length)[0]
            signal_power = np.mean(rms[rms > np.percentile(rms, 75)])
            noise_power = np.mean(rms[rms < np.percentile(rms, 25)])
            snr = 20 * np.log10(signal_power / (noise_power + 1e-10))
            
            quality['snr_estimate'] = float(snr)
            
            # Dynamic range
            audio_db = librosa.amplitude_to_db(np.abs(audio), ref=np.max)
            quality['dynamic_range'] = float(np.percentile(audio_db, 95) - np.percentile(audio_db, 5))
            
            # Clipping detection
            clipping_threshold = 0.99
            clipped_samples = np.sum(np.abs(audio) > clipping_threshold)
            quality['clipping_ratio'] = float(clipped_samples / len(audio))
            quality['has_clipping'] = quality['clipping_ratio'] > 0.001
            
            # Overall quality score (0-100)
            quality_score = 100
            if quality['has_clipping']:
                quality_score -= 30
            if snr < 20:
                quality_score -= (20 - snr) * 2
            if quality['dynamic_range'] < 20:
                quality_score -= (20 - quality['dynamic_range'])
            
            quality['overall_score'] = max(0, min(100, quality_score))
            quality['quality_level'] = (
                'excellent' if quality['overall_score'] > 80 else
                'good' if quality['overall_score'] > 60 else
                'fair' if quality['overall_score'] > 40 else
                'poor'
            )
            
        except Exception as e:
            self.logger.error(f"Error assessing quality: {str(e)}")
            quality['error'] = str(e)
        
        return quality
    
    def _generate_recommendations(self, features: Dict[str, Any], quality: Dict[str, Any]) -> List[str]:
        """Generate audio processing recommendations."""
        recommendations = []
        
        try:
            # Quality-based recommendations
            if quality.get('has_clipping', False):
                recommendations.append("Apply limiter to prevent audio clipping")
            
            if quality.get('snr_estimate', 100) < 20:
                recommendations.append("Apply noise reduction to improve clarity")
            
            if quality.get('dynamic_range', 0) < 15:
                recommendations.append("Consider dynamic range compression")
            
            # Feature-based recommendations
            if features.get('temporal', {}).get('rms_std', 0) > 0.3:
                recommendations.append("Audio levels vary significantly - consider normalization")
            
            if features.get('rhythm', {}).get('tempo', 0) > 0:
                if features['rhythm'].get('beat_regularity', 0) > 0.5:
                    recommendations.append("Irregular beat pattern detected - check audio sync")
            
            if not recommendations:
                recommendations.append("Audio quality is good - no major issues detected")
            
        except Exception as e:
            self.logger.error(f"Error generating recommendations: {str(e)}")
        
        return recommendations
    
    def _create_error_response(self, error_message: str, video_path: str) -> Dict[str, Any]:
        """Create standardized error response."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'timestamp': datetime.now().isoformat(),
            'video_path': video_path,
            'status': 'error',
            'error': error_message,
            'features': {},
            'segments': [],
            'events': {},
            'quality': {},
            'recommendations': ["Failed to analyze audio - check input file"]
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check on the audio analysis system."""
        health_status = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'enabled': self.enabled,
            'requires_gpu': self.requires_gpu,
            'capabilities': [
                'spectral_analysis',
                'temporal_analysis',
                'rhythm_detection',
                'quality_assessment',
                'event_detection',
                'segment_analysis'
            ],
            'dependencies': {}
        }
        
        # Check dependencies
        try:
            import librosa
            health_status['dependencies']['librosa'] = librosa.__version__
        except:
            health_status['dependencies']['librosa'] = 'not available'
            health_status['status'] = 'degraded'
        
        try:
            import soundfile
            health_status['dependencies']['soundfile'] = soundfile.__version__
        except:
            health_status['dependencies']['soundfile'] = 'not available'
        
        try:
            import numpy
            health_status['dependencies']['numpy'] = numpy.__version__
        except:
            health_status['dependencies']['numpy'] = 'not available'
            health_status['status'] = 'unhealthy'
        
        return health_status


# For testing
if __name__ == "__main__":
    engine = AudioAnalysisEngine()
    print(json.dumps(engine.health_check(), indent=2))