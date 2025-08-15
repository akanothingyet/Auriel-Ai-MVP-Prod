"""
System 19: Advanced Audio Analysis Suite
Comprehensive advanced audio analysis with machine learning insights and visualizations
"""

import os
import sys
import json
import logging
import traceback
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime
import time
import numpy as np
import librosa
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import io
import base64
from scipy import stats
import yaml


class AdvancedAudioAnalysisEngine:
    """
    System 19: Advanced Audio Analysis Suite
    
    Provides comprehensive advanced audio analysis including:
    - Detailed spectral analysis with STFT, phase analysis, and spectral features
    - Time-frequency analysis with CQT, mel-spectrogram, chromagram
    - Harmonic analysis with harmonic-percussive separation and pitch tracking
    - Rhythm analysis with beat tracking, tempo stability, and meter detection
    - Psychoacoustic analysis with loudness, roughness, and sharpness
    - Audio fingerprinting and similarity analysis
    - Statistical analysis and machine learning insights
    - Comprehensive visualizations and reporting
    """
    
    def __init__(self):
        """Initialize the Advanced Audio Analysis Engine."""
        self.system_id = "19"
        self.system_name = "Advanced Audio Analysis Suite"
        self.version = "1.0.0"
        self.requires_gpu = False
        self.enabled = True
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'system_config.yaml')
        try:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        except:
            # Fallback config
            self.config = {
                'processing': {
                    'sample_rate': 22050,
                    'hop_length': 512,
                    'n_fft': 2048
                },
                'visualization': {
                    'figure_size': [12, 8],
                    'dpi': 100
                }
            }
        
        # Analysis parameters
        self.sample_rate = self.config['processing']['sample_rate']
        self.hop_length = self.config['processing']['hop_length']
        self.n_fft = self.config['processing']['n_fft']
        
        # Visualization settings
        self.figure_size = tuple(self.config['visualization']['figure_size'])
        self.dpi = self.config['visualization']['dpi']
        
        # Set matplotlib style
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
        
        self.logger = self._setup_logging()
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for the advanced audio analysis engine."""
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
        Process video with comprehensive advanced audio analysis and visualization.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing advanced audio analysis results
        """
        start_time = time.time()
        self.logger.info(f"Starting advanced audio analysis for: {video_path}")
        
        try:
            return self._primary_process(video_path, metadata, start_time)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, metadata, start_time)
    
    def process_video(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Alias for process method to match expected interface."""
        return self.process(video_path, metadata)
    
    def _primary_process(self, video_path: str, metadata: Dict, start_time: float) -> Dict[str, Any]:
        """Primary advanced audio analysis with full suite of tools."""
        # Extract audio from video
        audio, sr = librosa.load(video_path, sr=self.sample_rate)
        duration = len(audio) / sr
        
        # Comprehensive spectral analysis
        spectral_analysis = self._perform_spectral_analysis(audio, sr)
        
        # Time-frequency analysis
        timefreq_analysis = self._perform_timefreq_analysis(audio, sr)
        
        # Harmonic analysis
        harmonic_analysis = self._perform_harmonic_analysis(audio, sr)
        
        # Rhythm and meter analysis
        rhythm_analysis = self._perform_rhythm_analysis(audio, sr)
        
        # Psychoacoustic analysis
        psychoacoustic_analysis = self._perform_psychoacoustic_analysis(audio, sr)
        
        # Audio fingerprinting and similarity
        fingerprint_analysis = self._perform_fingerprint_analysis(audio, sr)
        
        # Generate comprehensive visualizations
        visualizations = self._generate_visualizations(
            audio, sr, spectral_analysis, timefreq_analysis, 
            harmonic_analysis, rhythm_analysis
        )
        
        # Statistical analysis
        statistical_analysis = self._perform_statistical_analysis(
            audio, spectral_analysis, harmonic_analysis
        )
        
        # Machine learning insights
        ml_insights = self._extract_ml_insights(
            audio, sr, spectral_analysis, harmonic_analysis
        )
        
        # Generate comprehensive report
        analysis_report = self._generate_analysis_report(
            spectral_analysis, harmonic_analysis, rhythm_analysis, 
            psychoacoustic_analysis, statistical_analysis
        )
        
        processing_time = time.time() - start_time
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'timestamp': datetime.now().isoformat(),
            'video_path': video_path,
            'status': 'success',
            'processing_time': processing_time,
            'duration': duration,
            'spectral_analysis': spectral_analysis,
            'timefreq_analysis': timefreq_analysis,
            'harmonic_analysis': harmonic_analysis,
            'rhythm_analysis': rhythm_analysis,
            'psychoacoustic_analysis': psychoacoustic_analysis,
            'fingerprint_analysis': fingerprint_analysis,
            'visualizations': visualizations,
            'statistical_analysis': statistical_analysis,
            'ml_insights': ml_insights,
            'analysis_report': analysis_report
        }
        
        self.logger.info(f"Advanced audio analysis completed in {processing_time:.2f}s")
        return result
    
    def _fallback_process(self, video_path: str, metadata: Dict, start_time: float) -> Dict[str, Any]:
        """Fallback analysis with essential features only."""
        try:
            audio, sr = librosa.load(video_path, sr=self.sample_rate)
            duration = len(audio) / sr
            
            # Basic spectral analysis
            stft = librosa.stft(audio, hop_length=self.hop_length, n_fft=self.n_fft)
            magnitude = np.abs(stft)
            
            # Basic features
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr))
            tempo = librosa.beat.beat_track(y=audio, sr=sr)[0]
            rms_energy = np.mean(librosa.feature.rms(y=audio))
            
            processing_time = time.time() - start_time
            
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'version': self.version,
                'timestamp': datetime.now().isoformat(),
                'video_path': video_path,
                'status': 'success',
                'processing_time': processing_time,
                'duration': duration,
                'basic_analysis': {
                    'spectral_centroid': float(spectral_centroid),
                    'tempo': float(tempo),
                    'rms_energy': float(rms_energy),
                    'frequency_range': [0, sr/2]
                },
                'analysis_type': 'fallback'
            }
        except Exception as e:
            self.logger.error(f"Fallback processing failed: {e}")
            processing_time = time.time() - start_time
            return self._create_error_response(str(e), video_path, processing_time)
    
    def _perform_spectral_analysis(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Comprehensive spectral domain analysis."""
        # Short-time Fourier transform
        stft = librosa.stft(audio, hop_length=self.hop_length, n_fft=self.n_fft)
        magnitude = np.abs(stft)
        phase = np.angle(stft)
        
        # Power spectral density
        psd = magnitude ** 2
        
        # Spectral features
        spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
        spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=sr)[0]
        spectral_rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
        spectral_flatness = librosa.feature.spectral_flatness(y=audio)[0]
        spectral_contrast = librosa.feature.spectral_contrast(y=audio, sr=sr)
        
        # Zero crossing rate
        zcr = librosa.feature.zero_crossing_rate(audio)[0]
        
        # Spectral flux (measure of spectral change)
        spectral_flux = np.sqrt(np.mean(np.diff(magnitude, axis=1)**2, axis=0))
        
        # Frequency domain statistics
        freqs = librosa.fft_frequencies(sr=sr, n_fft=self.n_fft)
        
        return {
            'stft_magnitude': magnitude[:100, :100].tolist(),  # Truncate for JSON size
            'stft_phase': phase[:100, :100].tolist(),
            'power_spectral_density': psd[:100, :100].tolist(),
            'frequencies': freqs[:100].tolist(),
            'features': {
                'spectral_centroid': {
                    'values': spectral_centroid.tolist(),
                    'mean': float(np.mean(spectral_centroid)),
                    'std': float(np.std(spectral_centroid))
                },
                'spectral_bandwidth': {
                    'values': spectral_bandwidth.tolist(),
                    'mean': float(np.mean(spectral_bandwidth)),
                    'std': float(np.std(spectral_bandwidth))
                },
                'spectral_rolloff': {
                    'values': spectral_rolloff.tolist(),
                    'mean': float(np.mean(spectral_rolloff)),
                    'std': float(np.std(spectral_rolloff))
                },
                'spectral_flatness': {
                    'values': spectral_flatness.tolist(),
                    'mean': float(np.mean(spectral_flatness))
                },
                'spectral_contrast': {
                    'values': spectral_contrast.tolist(),
                    'mean': np.mean(spectral_contrast, axis=1).tolist()
                },
                'zero_crossing_rate': {
                    'values': zcr.tolist(),
                    'mean': float(np.mean(zcr))
                },
                'spectral_flux': {
                    'values': spectral_flux.tolist(),
                    'mean': float(np.mean(spectral_flux))
                }
            }
        }
    
    def _perform_timefreq_analysis(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Time-frequency domain analysis."""
        # Constant-Q transform for better frequency resolution
        cqt = np.abs(librosa.cqt(audio, sr=sr, hop_length=self.hop_length))
        
        # Mel-spectrogram
        mel_spec = librosa.feature.melspectrogram(y=audio, sr=sr, hop_length=self.hop_length)
        
        # Chromagram
        chroma = librosa.feature.chroma_cqt(y=audio, sr=sr, hop_length=self.hop_length)
        
        # Tonnetz (tonal centroid features)
        tonnetz = librosa.feature.tonnetz(y=audio, sr=sr)
        
        # Time-frequency analysis
        times = librosa.frames_to_time(np.arange(cqt.shape[1]), sr=sr, hop_length=self.hop_length)
        
        return {
            'constant_q_transform': cqt[:50, :100].tolist(),  # Truncate for JSON size
            'mel_spectrogram': mel_spec[:, :100].tolist(),
            'chromagram': chroma[:, :100].tolist(),
            'tonnetz': tonnetz[:, :100].tolist(),
            'time_frames': times[:100].tolist(),
            'analysis_params': {
                'hop_length': self.hop_length,
                'n_fft': self.n_fft,
                'sample_rate': sr
            }
        }
    
    def _perform_harmonic_analysis(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Detailed harmonic content analysis."""
        # Harmonic-percussive source separation
        harmonic, percussive = librosa.effects.hpss(audio)
        
        # Pitch tracking
        pitches, magnitudes = librosa.piptrack(y=audio, sr=sr, threshold=0.1)
        
        # Extract fundamental frequency
        f0_times = []
        f0_values = []
        for t in range(min(100, pitches.shape[1])):  # Limit for efficiency
            index = magnitudes[:, t].argmax()
            pitch = pitches[index, t]
            if pitch > 0:
                f0_times.append(librosa.frames_to_time(t, sr=sr, hop_length=self.hop_length))
                f0_values.append(pitch)
        
        # Harmonic analysis
        harmonic_energy = np.mean(harmonic ** 2)
        percussive_energy = np.mean(percussive ** 2)
        harmonic_ratio = harmonic_energy / (harmonic_energy + percussive_energy + 1e-8)
        
        # Chord detection (simplified)
        chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sr)
        
        # Key detection
        key = self._detect_key(chroma)
        
        return {
            'harmonic_component': harmonic[:10000].tolist(),  # Truncate for JSON size
            'percussive_component': percussive[:10000].tolist(),
            'harmonic_energy': float(harmonic_energy),
            'percussive_energy': float(percussive_energy),
            'harmonic_ratio': float(harmonic_ratio),
            'fundamental_frequency': {
                'times': f0_times,
                'values': f0_values,
                'mean_f0': float(np.mean(f0_values)) if f0_values else 0.0
            },
            'chroma_analysis': {
                'chroma_vectors': chroma[:, :50].tolist(),  # Truncate
                'mean_chroma': np.mean(chroma, axis=1).tolist()
            },
            'key_detection': key
        }
    
    def _perform_rhythm_analysis(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Comprehensive rhythm and temporal analysis."""
        # Tempo and beat tracking
        tempo, beats = librosa.beat.beat_track(y=audio, sr=sr, hop_length=self.hop_length)
        beat_times = librosa.frames_to_time(beats, sr=sr, hop_length=self.hop_length)
        
        # Onset detection
        onset_frames = librosa.onset.onset_detect(y=audio, sr=sr, hop_length=self.hop_length)
        onset_times = librosa.frames_to_time(onset_frames, sr=sr, hop_length=self.hop_length)
        
        # Onset strength
        onset_strength = librosa.onset.onset_strength(y=audio, sr=sr, hop_length=self.hop_length)
        
        # Tempo stability
        tempo_stability = self._calculate_tempo_stability(beat_times)
        
        # Rhythmic patterns
        rhythmic_patterns = self._analyze_rhythmic_patterns(onset_times, beat_times)
        
        # Meter analysis
        meter_analysis = self._analyze_meter(beat_times, tempo)
        
        return {
            'tempo': float(tempo),
            'beats': {
                'times': beat_times.tolist(),
                'count': len(beat_times),
                'intervals': np.diff(beat_times).tolist() if len(beat_times) > 1 else []
            },
            'onsets': {
                'times': onset_times.tolist(),
                'count': len(onset_times),
                'strength': onset_strength[:100].tolist()  # Truncate
            },
            'tempo_stability': tempo_stability,
            'rhythmic_patterns': rhythmic_patterns,
            'meter_analysis': meter_analysis,
            'temporal_features': {
                'beat_density': len(beat_times) / (len(audio) / sr) if len(audio) > 0 else 0,
                'onset_density': len(onset_times) / (len(audio) / sr) if len(audio) > 0 else 0
            }
        }
    
    def _perform_psychoacoustic_analysis(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Psychoacoustic properties analysis."""
        # Loudness estimation (simplified)
        rms = librosa.feature.rms(y=audio)[0]
        loudness_lufs = self._estimate_loudness_lufs(rms)
        
        # Roughness estimation
        roughness = self._estimate_roughness(audio, sr)
        
        # Sharpness estimation
        sharpness = self._estimate_sharpness(audio, sr)
        
        # Fluctuation strength
        fluctuation = self._estimate_fluctuation_strength(audio, sr)
        
        # Critical band analysis
        critical_bands = self._analyze_critical_bands(audio, sr)
        
        return {
            'loudness': {
                'rms_values': rms[:100].tolist(),  # Truncate
                'estimated_lufs': float(loudness_lufs),
                'dynamic_range': float(np.max(rms) - np.min(rms[rms > 0])) if len(rms[rms > 0]) > 0 else 0.0
            },
            'roughness': float(roughness),
            'sharpness': float(sharpness),
            'fluctuation_strength': float(fluctuation),
            'critical_bands': critical_bands
        }
    
    def _perform_fingerprint_analysis(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Audio fingerprinting and similarity analysis."""
        # Chroma-based fingerprint
        chroma = librosa.feature.chroma_cqt(y=audio, sr=sr)
        chroma_fingerprint = np.mean(chroma, axis=1)
        
        # MFCC-based fingerprint
        mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)
        mfcc_fingerprint = np.mean(mfcc, axis=1)
        
        # Spectral hash
        spectral_hash = self._generate_spectral_hash(audio, sr)
        
        # Perceptual hash
        perceptual_hash = self._generate_perceptual_hash(audio, sr)
        
        return {
            'chroma_fingerprint': chroma_fingerprint.tolist(),
            'mfcc_fingerprint': mfcc_fingerprint.tolist(),
            'spectral_hash': spectral_hash,
            'perceptual_hash': perceptual_hash,
            'fingerprint_quality': self._assess_fingerprint_quality(chroma, mfcc)
        }
    
    def _generate_visualizations(self, audio: np.ndarray, sr: int, 
                                spectral_analysis: Dict, timefreq_analysis: Dict,
                                harmonic_analysis: Dict, rhythm_analysis: Dict) -> Dict[str, Any]:
        """Generate comprehensive visualizations."""
        visualizations = {}
        
        try:
            # Waveform plot
            visualizations['waveform'] = self._plot_waveform(audio, sr)
            
            # Spectrogram
            visualizations['spectrogram'] = self._plot_spectrogram(spectral_analysis, sr)
            
            # Spectral features over time
            visualizations['spectral_features'] = self._plot_spectral_features(spectral_analysis, sr)
            
        except Exception as e:
            self.logger.error(f"Error generating visualizations: {e}")
            visualizations['error'] = str(e)
        
        return visualizations
    
    def _perform_statistical_analysis(self, audio: np.ndarray, 
                                     spectral_analysis: Dict, harmonic_analysis: Dict) -> Dict[str, Any]:
        """Statistical analysis of audio features."""
        # Audio signal statistics
        signal_stats = {
            'mean': float(np.mean(audio)),
            'std': float(np.std(audio)),
            'skewness': float(stats.skew(audio)),
            'kurtosis': float(stats.kurtosis(audio)),
            'min': float(np.min(audio)),
            'max': float(np.max(audio)),
            'rms': float(np.sqrt(np.mean(audio**2)))
        }
        
        # Spectral statistics
        centroid = spectral_analysis['features']['spectral_centroid']['values']
        spectral_stats = {
            'centroid_distribution': {
                'mean': float(np.mean(centroid)),
                'std': float(np.std(centroid)),
                'skewness': float(stats.skew(centroid)),
                'kurtosis': float(stats.kurtosis(centroid))
            }
        }
        
        return {
            'signal_statistics': signal_stats,
            'spectral_statistics': spectral_stats,
            'distribution_tests': self._perform_distribution_tests(audio)
        }
    
    def _extract_ml_insights(self, audio: np.ndarray, sr: int,
                            spectral_analysis: Dict, harmonic_analysis: Dict) -> Dict[str, Any]:
        """Extract machine learning-based insights."""
        try:
            from sklearn.decomposition import PCA
            from sklearn.cluster import KMeans
            
            # Create feature matrix
            features = []
            features.extend(spectral_analysis['features']['spectral_centroid']['values'][:100])
            features.extend(spectral_analysis['features']['spectral_bandwidth']['values'][:100])
            
            # Reshape for sklearn
            feature_matrix = np.array(features).reshape(-1, 1)
            
            # PCA analysis
            if len(feature_matrix) > 2:
                pca = PCA(n_components=min(2, len(feature_matrix)))
                pca_result = pca.fit_transform(feature_matrix)
                
                pca_analysis = {
                    'explained_variance_ratio': pca.explained_variance_ratio_.tolist(),
                    'components': pca.components_.tolist()
                }
            else:
                pca_analysis = {'note': 'Insufficient data for PCA analysis'}
            
            return {
                'pca_analysis': pca_analysis,
                'feature_importance': self._calculate_feature_importance(spectral_analysis)
            }
        except Exception as e:
            self.logger.error(f"ML insights error: {e}")
            return {'error': str(e)}
    
    def _generate_analysis_report(self, spectral_analysis: Dict, harmonic_analysis: Dict,
                                 rhythm_analysis: Dict, psychoacoustic_analysis: Dict,
                                 statistical_analysis: Dict) -> Dict[str, Any]:
        """Generate comprehensive analysis report."""
        # Summary statistics
        summary = {
            'audio_characteristics': {
                'spectral_centroid_mean': spectral_analysis['features']['spectral_centroid']['mean'],
                'harmonic_ratio': harmonic_analysis['harmonic_ratio'],
                'tempo': rhythm_analysis['tempo'],
                'estimated_loudness': psychoacoustic_analysis['loudness']['estimated_lufs']
            },
            'quality_metrics': {
                'dynamic_range': psychoacoustic_analysis['loudness']['dynamic_range'],
                'spectral_flatness': spectral_analysis['features']['spectral_flatness']['mean'],
                'tempo_stability': rhythm_analysis['tempo_stability']
            }
        }
        
        # Audio classification
        audio_type = self._classify_audio_type(spectral_analysis, harmonic_analysis, rhythm_analysis)
        
        # Recommendations
        recommendations = self._generate_audio_recommendations(
            spectral_analysis, harmonic_analysis, psychoacoustic_analysis
        )
        
        return {
            'summary': summary,
            'audio_type': audio_type,
            'recommendations': recommendations,
            'technical_details': {
                'analysis_timestamp': datetime.now().isoformat(),
                'analysis_version': self.version,
                'processing_parameters': {
                    'sample_rate': self.sample_rate,
                    'hop_length': self.hop_length,
                    'n_fft': self.n_fft
                }
            }
        }
    
    # Helper methods
    def _detect_key(self, chroma: np.ndarray) -> Dict[str, Any]:
        """Simple key detection based on chroma features."""
        key_profiles = {
            'C major': [1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1],
            'A minor': [1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0]
        }
        
        chroma_mean = np.mean(chroma, axis=1)
        best_key = 'Unknown'
        best_correlation = 0
        
        for key, profile in key_profiles.items():
            correlation = np.corrcoef(chroma_mean, profile)[0, 1]
            if correlation > best_correlation:
                best_correlation = correlation
                best_key = key
        
        return {
            'detected_key': best_key,
            'confidence': float(best_correlation),
            'chroma_profile': chroma_mean.tolist()
        }
    
    def _calculate_tempo_stability(self, beat_times: np.ndarray) -> float:
        """Calculate tempo stability from beat times."""
        if len(beat_times) < 3:
            return 0.0
        
        intervals = np.diff(beat_times)
        return float(1.0 - (np.std(intervals) / (np.mean(intervals) + 1e-8)))
    
    def _analyze_rhythmic_patterns(self, onset_times: np.ndarray, beat_times: np.ndarray) -> Dict[str, Any]:
        """Analyze rhythmic patterns."""
        if len(onset_times) == 0 or len(beat_times) == 0:
            return {'complexity': 0.0, 'regularity': 0.0}
        
        # Calculate rhythmic complexity
        onset_intervals = np.diff(onset_times) if len(onset_times) > 1 else [0]
        complexity = float(np.std(onset_intervals) / (np.mean(onset_intervals) + 1e-8))
        
        # Calculate regularity
        beat_intervals = np.diff(beat_times) if len(beat_times) > 1 else [0]
        regularity = float(1.0 - (np.std(beat_intervals) / (np.mean(beat_intervals) + 1e-8)))
        
        return {
            'complexity': min(complexity, 1.0),
            'regularity': max(0.0, min(regularity, 1.0))
        }
    
    def _analyze_meter(self, beat_times: np.ndarray, tempo: float) -> Dict[str, Any]:
        """Analyze musical meter."""
        if len(beat_times) < 4:
            return {'meter': 'unknown', 'confidence': 0.0}
        
        intervals = np.diff(beat_times)
        avg_interval = np.mean(intervals)
        
        if 100 < tempo < 140:
            meter = '4/4'
            confidence = 0.7
        elif 150 < tempo < 200:
            meter = '2/4'
            confidence = 0.6
        else:
            meter = 'complex'
            confidence = 0.4
        
        return {
            'meter': meter,
            'confidence': confidence,
            'average_beat_interval': float(avg_interval)
        }
    
    def _estimate_loudness_lufs(self, rms: np.ndarray) -> float:
        """Estimate loudness in LUFS (simplified)."""
        rms_db = 20 * np.log10(np.mean(rms) + 1e-10)
        lufs_estimate = rms_db - 23.0
        return float(lufs_estimate)
    
    def _estimate_roughness(self, audio: np.ndarray, sr: int) -> float:
        """Estimate psychoacoustic roughness."""
        stft = librosa.stft(audio, hop_length=self.hop_length)
        magnitude = np.abs(stft)
        
        irregularity = np.mean(np.sum(np.diff(magnitude, axis=0)**2, axis=0))
        return float(irregularity / (np.max(magnitude) + 1e-10))
    
    def _estimate_sharpness(self, audio: np.ndarray, sr: int) -> float:
        """Estimate psychoacoustic sharpness."""
        stft = librosa.stft(audio, hop_length=self.hop_length)
        magnitude = np.abs(stft)
        
        freqs = librosa.fft_frequencies(sr=sr, n_fft=self.n_fft)
        high_freq_indices = freqs > sr/4
        
        high_freq_energy = np.mean(magnitude[high_freq_indices])
        total_energy = np.mean(magnitude)
        
        return float(high_freq_energy / (total_energy + 1e-10))
    
    def _estimate_fluctuation_strength(self, audio: np.ndarray, sr: int) -> float:
        """Estimate fluctuation strength."""
        rms = librosa.feature.rms(y=audio, frame_length=2048, hop_length=512)[0]
        
        if len(rms) > 10:
            fluctuation = np.std(rms) / (np.mean(rms) + 1e-10)
        else:
            fluctuation = 0.0
        
        return float(fluctuation)
    
    def _analyze_critical_bands(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze energy distribution across critical bands."""
        mel_spec = librosa.feature.melspectrogram(y=audio, sr=sr, n_mels=24)
        
        band_energies = np.mean(mel_spec, axis=1)
        
        return {
            'band_energies': band_energies.tolist(),
            'dominant_band': int(np.argmax(band_energies)),
            'energy_spread': float(np.std(band_energies))
        }
    
    def _generate_spectral_hash(self, audio: np.ndarray, sr: int) -> str:
        """Generate spectral hash for audio fingerprinting."""
        import hashlib
        
        stft = librosa.stft(audio, hop_length=self.hop_length)
        magnitude = np.abs(stft)
        
        peak_indices = np.argmax(magnitude, axis=0)
        
        hash_input = ''.join(map(str, peak_indices[:100]))
        return hashlib.md5(hash_input.encode()).hexdigest()[:16]
    
    def _generate_perceptual_hash(self, audio: np.ndarray, sr: int) -> str:
        """Generate perceptual hash for similarity detection."""
        import hashlib
        
        chroma = librosa.feature.chroma_cqt(y=audio, sr=sr)
        chroma_mean = np.mean(chroma, axis=1)
        
        quantized = (chroma_mean * 100).astype(int)
        hash_input = ''.join(map(str, quantized))
        return hashlib.md5(hash_input.encode()).hexdigest()[:16]
    
    def _assess_fingerprint_quality(self, chroma: np.ndarray, mfcc: np.ndarray) -> str:
        """Assess the quality of generated fingerprints."""
        chroma_var = np.var(chroma)
        mfcc_var = np.var(mfcc)
        
        if chroma_var > 0.01 and mfcc_var > 0.1:
            return 'high'
        elif chroma_var > 0.005 and mfcc_var > 0.05:
            return 'medium'
        else:
            return 'low'
    
    def _perform_distribution_tests(self, audio: np.ndarray) -> Dict[str, Any]:
        """Perform statistical distribution tests."""
        try:
            _, p_normal = stats.normaltest(audio)
            is_normal = p_normal > 0.05
        except:
            p_normal = 0.0
            is_normal = False
        
        return {
            'normality_test': {
                'p_value': float(p_normal),
                'is_normal': bool(is_normal)
            }
        }
    
    def _calculate_feature_importance(self, spectral_analysis: Dict) -> Dict[str, float]:
        """Calculate feature importance scores."""
        features = spectral_analysis['features']
        
        importance = {}
        for feature_name, feature_data in features.items():
            if 'values' in feature_data:
                importance[feature_name] = float(np.var(feature_data['values']))
        
        # Normalize
        total = sum(importance.values())
        if total > 0:
            importance = {k: v/total for k, v in importance.items()}
        
        return importance
    
    def _classify_audio_type(self, spectral_analysis: Dict, harmonic_analysis: Dict, 
                            rhythm_analysis: Dict) -> Dict[str, Any]:
        """Classify the type of audio content."""
        harmonic_ratio = harmonic_analysis['harmonic_ratio']
        tempo = rhythm_analysis['tempo']
        spectral_centroid = spectral_analysis['features']['spectral_centroid']['mean']
        
        if harmonic_ratio > 0.7 and tempo > 60:
            audio_type = 'music'
            confidence = 0.8
        elif spectral_centroid > 1000 and spectral_centroid < 4000:
            audio_type = 'speech'
            confidence = 0.7
        elif harmonic_ratio < 0.3:
            audio_type = 'noise'
            confidence = 0.6
        else:
            audio_type = 'mixed'
            confidence = 0.5
        
        return {
            'type': audio_type,
            'confidence': confidence
        }
    
    def _generate_audio_recommendations(self, spectral_analysis: Dict, 
                                      harmonic_analysis: Dict, psychoacoustic_analysis: Dict) -> List[Dict[str, str]]:
        """Generate recommendations based on analysis."""
        recommendations = []
        
        # Dynamic range recommendation
        dynamic_range = psychoacoustic_analysis['loudness']['dynamic_range']
        if dynamic_range < 6:
            recommendations.append({
                'type': 'technical',
                'message': 'Consider increasing dynamic range to improve audio quality',
                'priority': 'medium'
            })
        
        # Spectral balance recommendation
        spectral_centroid = spectral_analysis['features']['spectral_centroid']['mean']
        if spectral_centroid > 6000:
            recommendations.append({
                'type': 'eq',
                'message': 'Audio may sound harsh - consider reducing high frequencies',
                'priority': 'low'
            })
        elif spectral_centroid < 1000:
            recommendations.append({
                'type': 'eq',
                'message': 'Audio may sound muffled - consider boosting high frequencies',
                'priority': 'low'
            })
        
        if not recommendations:
            recommendations.append({
                'type': 'general',
                'message': 'Audio analysis complete - no major issues detected',
                'priority': 'info'
            })
        
        return recommendations
    
    # Visualization methods
    def _plot_waveform(self, audio: np.ndarray, sr: int) -> str:
        """Generate waveform plot."""
        fig, ax = plt.subplots(figsize=self.figure_size, dpi=self.dpi)
        
        time = np.arange(len(audio)) / sr
        ax.plot(time, audio, alpha=0.7)
        ax.set_xlabel('Time (s)')
        ax.set_ylabel('Amplitude')
        ax.set_title('Audio Waveform')
        ax.grid(True, alpha=0.3)
        
        # Convert to base64 string
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', bbox_inches='tight', dpi=self.dpi)
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.getvalue()).decode()
        plt.close(fig)
        
        return f"data:image/png;base64,{image_base64}"
    
    def _plot_spectrogram(self, spectral_analysis: Dict, sr: int) -> str:
        """Generate spectrogram plot."""
        try:
            magnitude = np.array(spectral_analysis['stft_magnitude'])
            
            fig, ax = plt.subplots(figsize=self.figure_size, dpi=self.dpi)
            
            # Convert to dB
            magnitude_db = librosa.amplitude_to_db(magnitude, ref=np.max)
            
            img = librosa.display.specshow(magnitude_db, sr=sr, hop_length=self.hop_length,
                                          x_axis='time', y_axis='hz', ax=ax)
            ax.set_title('Spectrogram')
            fig.colorbar(img, ax=ax, format='%+2.0f dB')
            
            # Convert to base64 string
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', bbox_inches='tight', dpi=self.dpi)
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            plt.close(fig)
            
            return f"data:image/png;base64,{image_base64}"
        except Exception as e:
            self.logger.error(f"Error plotting spectrogram: {e}")
            return ""
    
    def _plot_spectral_features(self, spectral_analysis: Dict, sr: int) -> str:
        """Generate spectral features plot."""
        try:
            features = spectral_analysis['features']
            
            fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, 
                                                        figsize=(self.figure_size[0]*1.5, self.figure_size[1]*1.5), 
                                                        dpi=self.dpi)
            
            # Time frames
            n_frames = len(features['spectral_centroid']['values'])
            time_frames = np.arange(n_frames) * self.hop_length / sr
            
            # Spectral centroid
            ax1.plot(time_frames, features['spectral_centroid']['values'], color='blue')
            ax1.set_title('Spectral Centroid')
            ax1.set_ylabel('Frequency (Hz)')
            ax1.grid(True, alpha=0.3)
            
            # Spectral bandwidth
            ax2.plot(time_frames, features['spectral_bandwidth']['values'], color='green')
            ax2.set_title('Spectral Bandwidth')
            ax2.set_ylabel('Frequency (Hz)')
            ax2.grid(True, alpha=0.3)
            
            # Spectral rolloff
            ax3.plot(time_frames, features['spectral_rolloff']['values'], color='red')
            ax3.set_title('Spectral Rolloff')
            ax3.set_xlabel('Time (s)')
            ax3.set_ylabel('Frequency (Hz)')
            ax3.grid(True, alpha=0.3)
            
            # Zero crossing rate
            ax4.plot(time_frames, features['zero_crossing_rate']['values'], color='orange')
            ax4.set_title('Zero Crossing Rate')
            ax4.set_xlabel('Time (s)')
            ax4.set_ylabel('Rate')
            ax4.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            # Convert to base64 string
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', bbox_inches='tight', dpi=self.dpi)
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            plt.close(fig)
            
            return f"data:image/png;base64,{image_base64}"
        except Exception as e:
            self.logger.error(f"Error plotting spectral features: {e}")
            return ""
    
    def _create_error_response(self, error_message: str, video_path: str, processing_time: float) -> Dict[str, Any]:
        """Create standardized error response."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'timestamp': datetime.now().isoformat(),
            'video_path': video_path,
            'status': 'error',
            'error': error_message,
            'processing_time': processing_time,
            'analysis_type': 'failed'
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for advanced audio analysis system."""
        health_status = {
            'status': 'healthy',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'timestamp': datetime.now().isoformat(),
            'enabled': self.enabled,
            'requires_gpu': self.requires_gpu,
            'capabilities': [
                'advanced_spectral_analysis',
                'time_frequency_analysis',
                'harmonic_analysis',
                'rhythm_analysis',
                'psychoacoustic_analysis',
                'audio_fingerprinting',
                'statistical_analysis',
                'ml_insights',
                'comprehensive_visualization'
            ],
            'dependencies': self._check_dependencies(),
            'visualization_backend': matplotlib.get_backend(),
            'config_loaded': hasattr(self, 'config')
        }
        
        return health_status
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        try:
            import matplotlib
            dependencies['matplotlib'] = True
        except ImportError:
            dependencies['matplotlib'] = False
        
        try:
            import seaborn
            dependencies['seaborn'] = True
        except ImportError:
            dependencies['seaborn'] = False
        
        try:
            import plotly
            dependencies['plotly'] = True
        except ImportError:
            dependencies['plotly'] = False
        
        try:
            from sklearn.decomposition import PCA
            dependencies['scikit_learn'] = True
        except ImportError:
            dependencies['scikit_learn'] = False
        
        return dependencies


# For testing
if __name__ == "__main__":
    engine = AdvancedAudioAnalysisEngine()
    print(json.dumps(engine.health_check(), indent=2))