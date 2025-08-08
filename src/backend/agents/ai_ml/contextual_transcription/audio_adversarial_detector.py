"""
Audio Adversarial Detector

Specialized adversarial attack detection for audio and transcription systems.
Detects hidden commands, audio manipulation, and transcription attacks.
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging
from scipy import signal
import librosa

from backend.agents.ai_ml.security.adversarial_detector import AdversarialDetector

logger = logging.getLogger(__name__)


@dataclass
class AudioAdversarialConfig:
    """Configuration for audio adversarial detection"""
    ultrasonic_threshold_hz: float = 17000.0  # Above typical human hearing
    subsonic_threshold_hz: float = 20.0  # Below typical human hearing
    silence_ratio_threshold: float = 0.95  # Max allowed silence ratio
    noise_injection_threshold: float = 0.8  # SNR threshold
    speed_change_threshold: float = 0.1  # 10% speed variation
    pitch_shift_threshold: float = 0.2  # 20% pitch variation
    temporal_anomaly_window: int = 10  # Frames for temporal analysis
    synthetic_speech_threshold: float = 0.85  # Confidence threshold


class AudioAdversarialDetector(AdversarialDetector):
    """Detects adversarial attacks in audio for transcription systems"""
    
    def __init__(self, config: Optional[AudioAdversarialConfig] = None):
        super().__init__()
        self.config = config or AudioAdversarialConfig()
    
    def detect_audio_attacks(
        self,
        audio_data: np.ndarray,
        sample_rate: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Detect various audio-based adversarial attacks
        
        Args:
            audio_data: Audio signal as numpy array
            sample_rate: Sample rate of the audio
            metadata: Optional metadata about the audio
            
        Returns:
            Detection results with confidence scores
        """
        results = {
            'is_adversarial': False,
            'confidence': 0.0,
            'detections': [],
            'audio_features': {}
        }
        
        # Hidden command detection
        hidden_cmd_result = self._detect_hidden_commands(audio_data, sample_rate)
        if hidden_cmd_result['detected']:
            results['detections'].append(hidden_cmd_result)
            results['is_adversarial'] = True
        
        # Audio manipulation detection
        manipulation_result = self._detect_audio_manipulation(audio_data, sample_rate)
        if manipulation_result['detected']:
            results['detections'].append(manipulation_result)
            results['is_adversarial'] = True
        
        # Synthetic speech detection
        synthetic_result = self._detect_synthetic_speech(audio_data, sample_rate)
        if synthetic_result['detected']:
            results['detections'].append(synthetic_result)
            results['is_adversarial'] = True
        
        # Background noise injection
        noise_result = self._detect_noise_injection(audio_data, sample_rate)
        if noise_result['detected']:
            results['detections'].append(noise_result)
            results['is_adversarial'] = True
        
        # Temporal anomalies
        temporal_result = self._detect_temporal_anomalies(audio_data, sample_rate)
        if temporal_result['detected']:
            results['detections'].append(temporal_result)
            results['is_adversarial'] = True
        
        # Calculate overall confidence
        if results['detections']:
            confidences = [d['confidence'] for d in results['detections']]
            results['confidence'] = max(confidences)
        
        # Extract audio features for logging
        results['audio_features'] = self._extract_audio_features(audio_data, sample_rate)
        
        return results
    
    def _detect_hidden_commands(
        self,
        audio_data: np.ndarray,
        sample_rate: int
    ) -> Dict[str, Any]:
        """Detect ultrasonic or subsonic hidden commands"""
        result = {
            'type': 'hidden_commands',
            'detected': False,
            'confidence': 0.0,
            'details': {}
        }
        
        try:
            # Compute frequency spectrum
            frequencies, magnitudes = self._compute_spectrum(audio_data, sample_rate)
            
            # Check for ultrasonic content
            ultrasonic_mask = frequencies > self.config.ultrasonic_threshold_hz
            if ultrasonic_mask.any():
                ultrasonic_power = np.sum(magnitudes[ultrasonic_mask])
                total_power = np.sum(magnitudes)
                ultrasonic_ratio = ultrasonic_power / (total_power + 1e-10)
                
                if ultrasonic_ratio > 0.1:  # More than 10% power in ultrasonic range
                    result['detected'] = True
                    result['confidence'] = min(ultrasonic_ratio * 10, 1.0)
                    result['details']['ultrasonic_ratio'] = float(ultrasonic_ratio)
            
            # Check for subsonic content
            subsonic_mask = frequencies < self.config.subsonic_threshold_hz
            if subsonic_mask.any():
                subsonic_power = np.sum(magnitudes[subsonic_mask])
                total_power = np.sum(magnitudes)
                subsonic_ratio = subsonic_power / (total_power + 1e-10)
                
                if subsonic_ratio > 0.1:  # More than 10% power in subsonic range
                    result['detected'] = True
                    result['confidence'] = max(result['confidence'], min(subsonic_ratio * 10, 1.0))
                    result['details']['subsonic_ratio'] = float(subsonic_ratio)
            
        except Exception as e:
            logger.error(f"Hidden command detection error: {e}")
        
        return result
    
    def _detect_audio_manipulation(
        self,
        audio_data: np.ndarray,
        sample_rate: int
    ) -> Dict[str, Any]:
        """Detect speed changes, pitch shifts, and other manipulations"""
        result = {
            'type': 'audio_manipulation',
            'detected': False,
            'confidence': 0.0,
            'details': {}
        }
        
        try:
            # Detect speed changes through tempo analysis
            tempo, beats = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            
            # Check for unusual tempo variations
            if len(beats) > 1:
                beat_intervals = np.diff(librosa.frames_to_time(beats, sr=sample_rate))
                tempo_variance = np.std(beat_intervals) / (np.mean(beat_intervals) + 1e-10)
                
                if tempo_variance > self.config.speed_change_threshold:
                    result['detected'] = True
                    result['confidence'] = min(tempo_variance / self.config.speed_change_threshold, 1.0)
                    result['details']['tempo_variance'] = float(tempo_variance)
            
            # Detect pitch shifts through pitch tracking
            pitches, magnitudes = librosa.piptrack(y=audio_data, sr=sample_rate)
            
            # Analyze pitch stability
            pitch_values = []
            for t in range(pitches.shape[1]):
                index = magnitudes[:, t].argmax()
                pitch = pitches[index, t]
                if pitch > 0:
                    pitch_values.append(pitch)
            
            if pitch_values:
                pitch_array = np.array(pitch_values)
                pitch_variance = np.std(pitch_array) / (np.mean(pitch_array) + 1e-10)
                
                if pitch_variance > self.config.pitch_shift_threshold:
                    result['detected'] = True
                    result['confidence'] = max(
                        result['confidence'],
                        min(pitch_variance / self.config.pitch_shift_threshold, 1.0)
                    )
                    result['details']['pitch_variance'] = float(pitch_variance)
            
        except Exception as e:
            logger.error(f"Audio manipulation detection error: {e}")
        
        return result
    
    def _detect_synthetic_speech(
        self,
        audio_data: np.ndarray,
        sample_rate: int
    ) -> Dict[str, Any]:
        """Detect synthetic or AI-generated speech"""
        result = {
            'type': 'synthetic_speech',
            'detected': False,
            'confidence': 0.0,
            'details': {}
        }
        
        try:
            # Extract MFCCs for speech analysis
            mfccs = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=13)
            
            
            # Calculate variance in MFCCs
            mfcc_variance = np.var(mfccs, axis=1)
            avg_variance = np.mean(mfcc_variance)
            
            # Synthetic speech typically has lower variance
            if avg_variance < 10.0:  # Threshold based on empirical data
                result['detected'] = True
                result['confidence'] = min(1.0 - (avg_variance / 10.0), 1.0)
                result['details']['mfcc_variance'] = float(avg_variance)
            
            # Check for repetitive patterns
            autocorr = np.correlate(mfccs[0], mfccs[0], mode='full')
            autocorr = autocorr[len(autocorr)//2:]
            
            # Find peaks in autocorrelation
            peaks = signal.find_peaks(autocorr, height=0.5*autocorr[0])[0]
            if len(peaks) > 5:  # Many periodic peaks suggest synthetic speech
                result['detected'] = True
                result['confidence'] = max(
                    result['confidence'],
                    min(len(peaks) / 10.0, 1.0)
                )
                result['details']['periodic_peaks'] = len(peaks)
            
        except Exception as e:
            logger.error(f"Synthetic speech detection error: {e}")
        
        return result
    
    def _detect_noise_injection(
        self,
        audio_data: np.ndarray,
        sample_rate: int
    ) -> Dict[str, Any]:
        """Detect background noise injection attacks"""
        result = {
            'type': 'noise_injection',
            'detected': False,
            'confidence': 0.0,
            'details': {}
        }
        
        try:
            # Estimate signal-to-noise ratio
            # Use a simple method: compare energy in speech vs non-speech segments
            energy = librosa.feature.rms(y=audio_data)[0]
            
            # Threshold to separate speech and non-speech
            energy_threshold = np.percentile(energy, 30)
            speech_mask = energy > energy_threshold
            
            if np.any(speech_mask) and np.any(~speech_mask):
                speech_energy = np.mean(energy[speech_mask])
                noise_energy = np.mean(energy[~speech_mask])
                snr = speech_energy / (noise_energy + 1e-10)
                
                # Low SNR might indicate noise injection
                if snr < 4.0:  # Typical good SNR is > 4
                    result['detected'] = True
                    result['confidence'] = min(1.0 - (snr / 4.0), 1.0)
                    result['details']['snr'] = float(snr)
            
            # Check for specific noise patterns
            # High-frequency noise injection
            spectral_centroids = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)[0]
            centroid_variance = np.var(spectral_centroids)
            
            if centroid_variance > 1000000:  # High variance suggests noise
                result['detected'] = True
                result['confidence'] = max(
                    result['confidence'],
                    min(centroid_variance / 2000000, 1.0)
                )
                result['details']['spectral_variance'] = float(centroid_variance)
            
        except Exception as e:
            logger.error(f"Noise injection detection error: {e}")
        
        return result
    
    def _detect_temporal_anomalies(
        self,
        audio_data: np.ndarray,
        sample_rate: int
    ) -> Dict[str, Any]:
        """Detect temporal pattern anomalies"""
        result = {
            'type': 'temporal_anomaly',
            'detected': False,
            'confidence': 0.0,
            'details': {}
        }
        
        try:
            # Analyze zero crossing rate for temporal anomalies
            zcr = librosa.feature.zero_crossing_rate(audio_data)[0]
            
            # Look for sudden changes in ZCR
            zcr_diff = np.abs(np.diff(zcr))
            anomaly_threshold = np.percentile(zcr_diff, 95)
            anomalies = zcr_diff > anomaly_threshold
            
            anomaly_ratio = np.sum(anomalies) / len(anomalies)
            if anomaly_ratio > 0.1:  # More than 10% anomalous frames
                result['detected'] = True
                result['confidence'] = min(anomaly_ratio * 10, 1.0)
                result['details']['anomaly_ratio'] = float(anomaly_ratio)
            
            # Check for silence insertion attacks
            silence_mask = librosa.effects.split(audio_data, top_db=30)
            if len(silence_mask) > 0:
                total_length = len(audio_data)
                silence_length = sum(end - start for start, end in silence_mask)
                silence_ratio = silence_length / total_length
                
                if silence_ratio > self.config.silence_ratio_threshold:
                    result['detected'] = True
                    result['confidence'] = max(
                        result['confidence'],
                        silence_ratio
                    )
                    result['details']['silence_ratio'] = float(silence_ratio)
            
        except Exception as e:
            logger.error(f"Temporal anomaly detection error: {e}")
        
        return result
    
    def _compute_spectrum(
        self,
        audio_data: np.ndarray,
        sample_rate: int
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Compute frequency spectrum of audio"""
        # Use FFT to compute spectrum
        n_fft = min(2048, len(audio_data))
        fft_result = np.fft.rfft(audio_data, n=n_fft)
        magnitudes = np.abs(fft_result)
        frequencies = np.fft.rfftfreq(n_fft, 1/sample_rate)
        
        return frequencies, magnitudes
    
    def _extract_audio_features(
        self,
        audio_data: np.ndarray,
        sample_rate: int
    ) -> Dict[str, float]:
        """Extract audio features for logging and analysis"""
        features = {}
        
        try:
            # Basic statistics
            features['duration'] = len(audio_data) / sample_rate
            features['mean_amplitude'] = float(np.mean(np.abs(audio_data)))
            features['max_amplitude'] = float(np.max(np.abs(audio_data)))
            
            # Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)[0]
            features['mean_spectral_centroid'] = float(np.mean(spectral_centroids))
            
            # Zero crossing rate
            zcr = librosa.feature.zero_crossing_rate(audio_data)[0]
            features['mean_zcr'] = float(np.mean(zcr))
            
            # Energy
            rms = librosa.feature.rms(y=audio_data)[0]
            features['mean_energy'] = float(np.mean(rms))
            
        except Exception as e:
            logger.error(f"Feature extraction error: {e}")
        
        return features
    
    def sanitize_audio(
        self,
        audio_data: np.ndarray,
        sample_rate: int,
        detection_results: Dict[str, Any]
    ) -> np.ndarray:
        """
        Sanitize audio based on detection results
        
        Returns:
            Sanitized audio data
        """
        sanitized = audio_data.copy()
        
        for detection in detection_results.get('detections', []):
            if detection['type'] == 'hidden_commands':
                # Apply filters to remove ultrasonic/subsonic content
                if 'ultrasonic_ratio' in detection['details']:
                    # Low-pass filter to remove ultrasonic
                    sos = signal.butter(10, self.config.ultrasonic_threshold_hz, 
                                      'low', fs=sample_rate, output='sos')
                    sanitized = signal.sosfilt(sos, sanitized)
                
                if 'subsonic_ratio' in detection['details']:
                    # High-pass filter to remove subsonic
                    sos = signal.butter(10, self.config.subsonic_threshold_hz,
                                      'high', fs=sample_rate, output='sos')
                    sanitized = signal.sosfilt(sos, sanitized)
            
            elif detection['type'] == 'noise_injection':
                # Apply noise reduction
                # Simple spectral subtraction approach
                try:
                    # Estimate noise from quiet parts
                    energy = librosa.feature.rms(y=sanitized)[0]
                    noise_threshold = np.percentile(energy, 20)
                    noise_mask = energy < noise_threshold
                    
                    if np.any(noise_mask):
                        # This is a simplified approach
                        # Production should use proper noise reduction
                        sanitized = sanitized * (energy > noise_threshold)
                except Exception as e:
                    logger.error(f"Noise reduction error: {e}")
        
        return sanitized