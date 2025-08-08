"""
Audio Engagement Predictor - Audio Intelligence System

Predicts audience engagement levels based on audio characteristics using
advanced machine learning models and engagement pattern analysis.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from sklearn.preprocessing import StandardScaler
from collections import deque

logger = logging.getLogger(__name__)

@dataclass
class EngagementPrediction:
    """Comprehensive engagement prediction result"""
    overall_engagement: float
    engagement_breakdown: Dict[str, float]  # likes, shares, comments, completion
    confidence_score: float
    peak_engagement_points: List[Tuple[float, float]]  # (time, engagement_level)
    drop_off_risks: List[Tuple[float, str]]  # (time, reason)
    platform_specific_scores: Dict[str, float]
    audience_segments: Dict[str, float]  # different demographic segments
    improvement_opportunities: List[str]
    temporal_engagement: np.ndarray  # engagement over time
    prediction_factors: Dict[str, float]

@dataclass
class AudioEngagementFeatures:
    """Features used for engagement prediction"""
    temporal_features: Dict[str, Any]
    spectral_features: Dict[str, Any]
    rhythmic_features: Dict[str, Any]
    harmonic_features: Dict[str, Any]
    dynamic_features: Dict[str, Any]
    psychological_features: Dict[str, Any]
    platform_features: Dict[str, Any]

class EngagementPredictionModel(nn.Module):
    """Advanced neural network for engagement prediction"""
    
    def __init__(self, input_size: int = 128, hidden_size: int = 256):
        super().__init__()
        
        # Feature encoders for different aspect
        self.temporal_encoder = nn.Sequential(
            nn.Linear(32, 64),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.spectral_encoder = nn.Sequential(
            nn.Linear(32, 64),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.rhythmic_encoder = nn.Sequential(
            nn.Linear(32, 64),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.harmonic_encoder = nn.Sequential(
            nn.Linear(32, 64),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        # Fusion layer
        self.fusion_layer = nn.Sequential(
            nn.Linear(256, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        # Engagement predictors
        self.overall_engagement = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        self.engagement_breakdown = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 4),  # likes, shares, comments, completion
            nn.Sigmoid()
        )
        
        self.platform_scores = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 3),  # tiktok, youtube, instagram
            nn.Sigmoid()
        )
        
        # Temporal engagement predictor (LSTM for time series)
        self.temporal_lstm = nn.LSTM(
            input_size=16,
            hidden_size=32,
            num_layers=2,
            batch_first=True,
            dropout=0.2
        )
        
        self.temporal_output = nn.Sequential(
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()
        )
    
    def forward(self, temporal_x: torch.Tensor, spectral_x: torch.Tensor,
                rhythmic_x: torch.Tensor, harmonic_x: torch.Tensor,
                temporal_sequence: torch.Tensor) -> Dict[str, torch.Tensor]:
        
        # Encode different feature types
        temporal_enc = self.temporal_encoder(temporal_x)
        spectral_enc = self.spectral_encoder(spectral_x)
        rhythmic_enc = self.rhythmic_encoder(rhythmic_x)
        harmonic_enc = self.harmonic_encoder(harmonic_x)
        
        # Fuse all encodings
        fused = torch.cat([temporal_enc, spectral_enc, rhythmic_enc, harmonic_enc], dim=1)
        fusion_output = self.fusion_layer(fused)
        
        # Predict different engagement aspects
        overall = self.overall_engagement(fusion_output)
        breakdown = self.engagement_breakdown(fusion_output)
        platforms = self.platform_scores(fusion_output)
        
        # Temporal engagement prediction
        lstm_out, _ = self.temporal_lstm(temporal_sequence)
        temporal_engagement = self.temporal_output(lstm_out[:, -1, :])
        
        return {
            'overall_engagement': overall,
            'engagement_breakdown': breakdown,
            'platform_scores': platforms,
            'temporal_engagement': temporal_engagement
        }

class AudioEngagementPredictor:
    """Predicts audience engagement based on audio characteristics"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = EngagementPredictionModel()
        self.scaler = StandardScaler()
        self.engagement_history: deque = deque(maxlen=1000)
        
        # Platform-specific engagement patterns
        self.platform_patterns = {
            'tiktok': {
                'attention_span': 15.0,  # seconds
                'hook_importance': 0.9,
                'energy_preference': 0.8,
                'completion_threshold': 0.7,
                'engagement_curve': 'exponential_decay',
                'peak_engagement_time': 3.0
            },
            'youtube': {
                'attention_span': 120.0,
                'hook_importance': 0.7,
                'energy_preference': 0.6,
                'completion_threshold': 0.8,
                'engagement_curve': 'plateau_decline',
                'peak_engagement_time': 30.0
            },
            'instagram': {
                'attention_span': 30.0,
                'hook_importance': 0.8,
                'energy_preference': 0.7,
                'completion_threshold': 0.75,
                'engagement_curve': 'bell_curve',
                'peak_engagement_time': 10.0
            }
        }
        
        # Audience segment characteristics
        self.audience_segments = {
            'gen_z': {'energy_preference': 0.9, 'tempo_preference': 130, 'attention_span': 12},
            'millennial': {'energy_preference': 0.7, 'tempo_preference': 120, 'attention_span': 25},
            'gen_x': {'energy_preference': 0.5, 'tempo_preference': 110, 'attention_span': 45},
            'boomer': {'energy_preference': 0.4, 'tempo_preference': 100, 'attention_span': 60}
        }
        
        if model_path:
            self.load_model(model_path)
    
    def predict_engagement(self, audio_data: np.ndarray, 
                          sample_rate: int = 22050,
                          platform: str = 'tiktok',
                          target_audience: str = 'gen_z') -> EngagementPrediction:
        """
        Predict engagement for given audio
        
        Args:
            audio_data: Audio data to analyze
            sample_rate: Sample rate of audio
            platform: Target platform
            target_audience: Target audience segment
            
        Returns:
            EngagementPrediction with comprehensive engagement analysis
        """
        try:
            # Extract comprehensive audio features
            audio_features = self._extract_engagement_features(audio_data, sample_rate)
            
            # Get ML-based predictions
            ml_predictions = self._get_ml_predictions(audio_features, platform)
            
            # Analyze temporal engagement patterns
            temporal_engagement = self._analyze_temporal_engagement(
                audio_data, sample_rate, platform
            )
            
            # Calculate platform-specific scores
            platform_scores = self._calculate_platform_scores(audio_features)
            
            # Analyze audience segment appeal
            audience_scores = self._analyze_audience_segments(audio_features)
            
            # Identify peak engagement points
            peak_points = self._identify_peak_engagement_points(
                audio_data, sample_rate, temporal_engagement
            )
            
            # Identify drop-off risks
            drop_off_risks = self._identify_drop_off_risks(
                audio_features, temporal_engagement, platform
            )
            
            # Generate improvement opportunities
            improvements = self._generate_improvement_opportunities(
                audio_features, ml_predictions, platform
            )
            
            # Calculate prediction factors
            prediction_factors = self._calculate_prediction_factors(audio_features)
            
            return EngagementPrediction(
                overall_engagement=float(ml_predictions['overall_engagement']),
                engagement_breakdown={
                    'likes': float(ml_predictions['engagement_breakdown'][0]),
                    'shares': float(ml_predictions['engagement_breakdown'][1]),
                    'comments': float(ml_predictions['engagement_breakdown'][2]),
                    'completion': float(ml_predictions['engagement_breakdown'][3])
                },
                confidence_score=self._calculate_prediction_confidence(audio_features, ml_predictions),
                peak_engagement_points=peak_points,
                drop_off_risks=drop_off_risks,
                platform_specific_scores=platform_scores,
                audience_segments=audience_scores,
                improvement_opportunities=improvements,
                temporal_engagement=temporal_engagement,
                prediction_factors=prediction_factors
            )
            
        except Exception as e:
            logger.error(f"Error predicting engagement: {e}")
            raise
    
    def _extract_engagement_features(self, audio_data: np.ndarray, 
                                   sample_rate: int) -> AudioEngagementFeatures:
        """Extract comprehensive features for engagement prediction"""
        try:
            duration = len(audio_data) / sample_rate
            
            # Temporal features
            temporal_features = self._extract_temporal_features(audio_data, sample_rate)
            
            # Spectral features
            spectral_features = self._extract_spectral_features(audio_data, sample_rate)
            
            # Rhythmic features
            rhythmic_features = self._extract_rhythmic_features(audio_data, sample_rate)
            
            # Harmonic features
            harmonic_features = self._extract_harmonic_features(audio_data, sample_rate)
            
            # Dynamic features
            dynamic_features = self._extract_dynamic_features(audio_data, sample_rate)
            
            # Psychological features
            psychological_features = self._extract_psychological_features(audio_data, sample_rate)
            
            # Platform-specific features
            platform_features = self._extract_platform_features(audio_data, sample_rate)
            
            return AudioEngagementFeatures(
                temporal_features=temporal_features,
                spectral_features=spectral_features,
                rhythmic_features=rhythmic_features,
                harmonic_features=harmonic_features,
                dynamic_features=dynamic_features,
                psychological_features=psychological_features,
                platform_features=platform_features
            )
            
        except Exception as e:
            logger.error(f"Error extracting engagement features: {e}")
            raise
    
    def _extract_temporal_features(self, audio_data: np.ndarray, 
                                 sample_rate: int) -> Dict[str, Any]:
        """Extract temporal characteristics that affect engagement"""
        try:
            duration = len(audio_data) / sample_rate
            
            # Energy evolution over time
            frame_length = int(0.1 * sample_rate)  # 100ms frames
            hop_length = frame_length // 2
            energy_frames = []
            
            for i in range(0, len(audio_data) - frame_length, hop_length):
                frame = audio_data[i:i + frame_length]
                energy = np.mean(frame**2)
                energy_frames.append(energy)
            
            energy_trajectory = np.array(energy_frames)
            
            # Onset patterns
            onset_frames = librosa.onset.onset_detect(
                y=audio_data, sr=sample_rate, units='time'
            )
            
            # Calculate engagement-relevant temporal metrics
            return {
                'duration': duration,
                'energy_trajectory': energy_trajectory,
                'energy_variance': np.var(energy_trajectory),
                'energy_peak_count': len(librosa.util.peak_pick(energy_trajectory, 3, 3, 3, 5, 0.1, 0.1)),
                'onset_density': len(onset_frames) / duration if duration > 0 else 0,
                'onset_regularity': self._calculate_onset_regularity(onset_frames),
                'hook_strength': self._calculate_hook_strength(audio_data[:int(3 * sample_rate)], sample_rate),
                'ending_strength': self._calculate_ending_strength(audio_data[-int(3 * sample_rate):], sample_rate),
                'mid_section_engagement': self._calculate_mid_engagement(energy_trajectory),
                'tempo_changes': self._detect_tempo_changes(audio_data, sample_rate)
            }
            
        except Exception as e:
            logger.error(f"Error extracting temporal features: {e}")
            return {}
    
    def _extract_spectral_features(self, audio_data: np.ndarray, 
                                 sample_rate: int) -> Dict[str, Any]:
        """Extract spectral characteristics affecting engagement"""
        try:
            # Spectral features over time
            spectral_centroids = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate)[0]
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate)[0]
            spectral_contrast = librosa.feature.spectral_contrast(y=audio_data, sr=sample_rate)
            
            # Frequency content analysis
            stft = librosa.stft(audio_data)
            magnitude = np.abs(stft)
            freqs = librosa.fft_frequencies(sr=sample_rate)
            
            # Engagement-relevant frequency bands
            sub_bass = np.mean(magnitude[freqs < 60])
            bass = np.mean(magnitude[(freqs >= 60) & (freqs < 250)])
            low_mid = np.mean(magnitude[(freqs >= 250) & (freqs < 500)])
            mid = np.mean(magnitude[(freqs >= 500) & (freqs < 2000)])
            high_mid = np.mean(magnitude[(freqs >= 2000) & (freqs < 4000)])
            high = np.mean(magnitude[freqs >= 4000])
            
            return {
                'spectral_centroid_mean': np.mean(spectral_centroids),
                'spectral_centroid_var': np.var(spectral_centroids),
                'spectral_rolloff_mean': np.mean(spectral_rolloff),
                'spectral_bandwidth_mean': np.mean(spectral_bandwidth),
                'spectral_contrast_mean': np.mean(spectral_contrast),
                'frequency_distribution': {
                    'sub_bass': float(sub_bass),
                    'bass': float(bass),
                    'low_mid': float(low_mid),
                    'mid': float(mid),
                    'high_mid': float(high_mid),
                    'high': float(high)
                },
                'brightness': np.mean(spectral_centroids) / (sample_rate / 2),
                'spectral_slope': self._calculate_spectral_slope(magnitude, freqs),
                'harmonic_richness': self._calculate_harmonic_richness(audio_data, sample_rate)
            }
            
        except Exception as e:
            logger.error(f"Error extracting spectral features: {e}")
            return {}
    
    def _extract_rhythmic_features(self, audio_data: np.ndarray, 
                                 sample_rate: int) -> Dict[str, Any]:
        """Extract rhythmic characteristics affecting engagement"""
        try:
            # Tempo and beat analysis
            tempo, beats = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            beat_times = librosa.frames_to_time(beats, sr=sample_rate)
            
            # Rhythmic complexity
            onset_strength = librosa.onset.onset_strength(y=audio_data, sr=sample_rate)
            
            return {
                'tempo': float(tempo),
                'beat_strength': np.mean(onset_strength[beats]) if len(beats) > 0 else 0,
                'rhythm_regularity': self._calculate_rhythm_regularity(beat_times),
                'groove_strength': self._calculate_groove_strength(onset_strength),
                'syncopation': self._calculate_syncopation(onset_strength, beats),
                'rhythmic_complexity': self._calculate_rhythmic_complexity(onset_strength),
                'beat_clarity': self._calculate_beat_clarity(onset_strength, beats),
                'rhythmic_tension': self._calculate_rhythmic_tension(onset_strength)
            }
            
        except Exception as e:
            logger.error(f"Error extracting rhythmic features: {e}")
            return {}
    
    def _extract_harmonic_features(self, audio_data: np.ndarray, 
                                 sample_rate: int) -> Dict[str, Any]:
        """Extract harmonic characteristics affecting engagement"""
        try:
            # Harmonic-percussive separation
            harmonic, percussive = librosa.effects.hpss(audio_data)
            
            # Chroma features
            chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
            
            # Tonnetz (harmonic network) features
            tonnetz = librosa.feature.tonnetz(y=harmonic, sr=sample_rate)
            
            return {
                'harmonic_ratio': np.sum(harmonic**2) / np.sum(audio_data**2),
                'percussive_ratio': np.sum(percussive**2) / np.sum(audio_data**2),
                'chroma_variation': np.var(chroma),
                'chroma_energy': np.mean(chroma),
                'tonal_stability': self._calculate_tonal_stability(chroma),
                'harmonic_complexity': self._calculate_harmonic_complexity(chroma),
                'consonance': self._calculate_consonance(chroma),
                'key_clarity': self._calculate_key_clarity(chroma),
                'chord_progression_strength': self._calculate_chord_progression_strength(chroma),
                'tonnetz_features': np.mean(tonnetz, axis=1).tolist()
            }
            
        except Exception as e:
            logger.error(f"Error extracting harmonic features: {e}")
            return {}
    
    def _extract_dynamic_features(self, audio_data: np.ndarray, 
                                sample_rate: int) -> Dict[str, Any]:
        """Extract dynamic characteristics affecting engagement"""
        try:
            # RMS energy
            rms = librosa.feature.rms(y=audio_data)[0]
            
            # Dynamic range
            peak_amplitude = np.max(np.abs(audio_data))
            rms_mean = np.mean(rms)
            dynamic_range = 20 * np.log10(peak_amplitude / (rms_mean + 1e-8))
            
            return {
                'rms_mean': float(rms_mean),
                'rms_variance': float(np.var(rms)),
                'dynamic_range': float(dynamic_range),
                'loudness_variation': self._calculate_loudness_variation(rms),
                'attack_strength': self._calculate_attack_strength(audio_data, sample_rate),
                'sustain_quality': self._calculate_sustain_quality(rms),
                'fade_characteristics': self._calculate_fade_characteristics(rms),
                'punch': self._calculate_punch(audio_data, sample_rate),
                'presence': self._calculate_presence(audio_data, sample_rate)
            }
            
        except Exception as e:
            logger.error(f"Error extracting dynamic features: {e}")
            return {}
    
    def _extract_psychological_features(self, audio_data: np.ndarray, 
                                      sample_rate: int) -> Dict[str, Any]:
        """Extract psychological characteristics affecting engagement"""
        try:
            # Emotional characteristics
            valence = self._calculate_valence(audio_data, sample_rate)
            arousal = self._calculate_arousal(audio_data, sample_rate)
            
            # Attention-grabbing features
            novelty = self._calculate_novelty(audio_data, sample_rate)
            surprise = self._calculate_surprise_factor(audio_data, sample_rate)
            
            return {
                'valence': valence,  # Positive/negative emotional content
                'arousal': arousal,  # Energy/excitement level
                'novelty': novelty,  # How novel/unexpected the audio is
                'surprise_factor': surprise,  # Sudden changes that grab attention
                'memorability': self._calculate_memorability(audio_data, sample_rate),
                'emotional_intensity': self._calculate_emotional_intensity(audio_data, sample_rate),
                'tension': self._calculate_musical_tension(audio_data, sample_rate),
                'catchiness': self._calculate_catchiness(audio_data, sample_rate),
                'addictiveness': self._calculate_addictiveness(audio_data, sample_rate)
            }
            
        except Exception as e:
            logger.error(f"Error extracting psychological features: {e}")
            return {}
    
    def _extract_platform_features(self, audio_data: np.ndarray, 
                                 sample_rate: int) -> Dict[str, Any]:
        """Extract platform-specific characteristics"""
        try:
            duration = len(audio_data) / sample_rate
            
            return {
                'tiktok_compatibility': self._calculate_tiktok_compatibility(audio_data, sample_rate),
                'youtube_compatibility': self._calculate_youtube_compatibility(audio_data, sample_rate),
                'instagram_compatibility': self._calculate_instagram_compatibility(audio_data, sample_rate),
                'mobile_optimization': self._calculate_mobile_optimization(audio_data, sample_rate),
                'autoplay_friendliness': self._calculate_autoplay_friendliness(audio_data, sample_rate),
                'loop_potential': self._calculate_loop_potential(audio_data, sample_rate),
                'share_worthiness': self._calculate_share_worthiness(audio_data, sample_rate)
            }
            
        except Exception as e:
            logger.error(f"Error extracting platform features: {e}")
            return {}
    
    # Helper methods for feature calculation
    def _calculate_onset_regularity(self, onset_frames: np.ndarray) -> float:
        """Calculate how regular the onsets are"""
        if len(onset_frames) < 2:
            return 0.0
        
        intervals = np.diff(onset_frames)
        return 1.0 - (np.std(intervals) / np.mean(intervals)) if np.mean(intervals) > 0 else 0.0
    
    def _calculate_hook_strength(self, hook_audio: np.ndarray, sample_rate: int) -> float:
        """Calculate the strength of the opening hook"""
        if len(hook_audio) == 0:
            return 0.0
        
        # Energy in first 3 seconds
        energy = np.mean(hook_audio**2)
        
        # Onset density in hook
        onset_frames = librosa.onset.onset_detect(y=hook_audio, sr=sample_rate)
        onset_density = len(onset_frames) / (len(hook_audio) / sample_rate)
        
        # Spectral novelty
        stft = librosa.stft(hook_audio)
        novelty = np.mean(np.diff(np.abs(stft), axis=1)**2)
        
        return min(1.0, (energy * 2 + onset_density * 0.1 + novelty * 0.5))
    
    def _calculate_ending_strength(self, ending_audio: np.ndarray, sample_rate: int) -> float:
        """Calculate the strength of the ending"""
        if len(ending_audio) == 0:
            return 0.0
        
        # Fade characteristics
        rms = librosa.feature.rms(y=ending_audio)[0]
        fade_quality = 1.0 - (rms[-1] / (np.max(rms) + 1e-8))
        
        # Final impact
        final_energy = np.mean(ending_audio[-int(0.5 * sample_rate):]**2)
        
        return min(1.0, fade_quality * 0.7 + final_energy * 0.3)
    
    def _calculate_mid_engagement(self, energy_trajectory: np.ndarray) -> float:
        """Calculate engagement in the middle section"""
        if len(energy_trajectory) < 10:
            return np.mean(energy_trajectory)
        
        # Middle 50% of the audio
        start_idx = len(energy_trajectory) // 4
        end_idx = 3 * len(energy_trajectory) // 4
        mid_section = energy_trajectory[start_idx:end_idx]
        
        # Variance indicates dynamic interest
        return np.mean(mid_section) + np.var(mid_section) * 0.5
    
    def _detect_tempo_changes(self, audio_data: np.ndarray, sample_rate: int) -> int:
        """Detect significant tempo changes"""
        try:
            # Analyze tempo in segments
            segment_length = int(10 * sample_rate)  # 10-second segments
            tempos = []
            
            for i in range(0, len(audio_data), segment_length):
                segment = audio_data[i:i + segment_length]
                if len(segment) > sample_rate:  # At least 1 second
                    tempo, _ = librosa.beat.beat_track(y=segment, sr=sample_rate)
                    tempos.append(tempo)
            
            if len(tempos) < 2:
                return 0
            
            # Count significant changes (>10 BPM)
            changes = 0
            for i in range(1, len(tempos)):
                if abs(tempos[i] - tempos[i-1]) > 10:
                    changes += 1
            
            return changes
            
        except:
            return 0
    
    def _calculate_spectral_slope(self, magnitude: np.ndarray, freqs: np.ndarray) -> float:
        """Calculate the slope of the spectral envelope"""
        try:
            # Average magnitude spectrum
            avg_magnitude = np.mean(magnitude, axis=1)
            
            # Log frequency and magnitude for linear fit
            log_freqs = np.log(freqs[1:] + 1)  # Avoid log(0)
            log_mags = np.log(avg_magnitude[1:] + 1e-8)
            
            # Linear regression slope
            slope = np.polyfit(log_freqs, log_mags, 1)[0]
            return float(slope)
            
        except:
            return 0.0
    
    def _calculate_harmonic_richness(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate harmonic richness of the audio"""
        try:
            # Pitch detection
            f0, voiced_flag, voiced_probs = librosa.pyin(
                audio_data, fmin=librosa.note_to_hz('C2'), fmax=librosa.note_to_hz('C7')
            )
            
            # Harmonic content in voiced regions
            voiced_f0 = f0[voiced_flag]
            if len(voiced_f0) == 0:
                return 0.0
            
            # Count harmonics present
            stft = librosa.stft(audio_data)
            freqs = librosa.fft_frequencies(sr=sample_rate)
            magnitude = np.abs(stft)
            
            harmonic_strength = 0
            for fundamental in voiced_f0:
                if np.isnan(fundamental):
                    continue
                
                # Check for harmonics (2f, 3f, 4f, 5f)
                for harmonic_num in range(2, 6):
                    harmonic_freq = fundamental * harmonic_num
                    if harmonic_freq < sample_rate / 2:
                        # Find closest frequency bin
                        freq_idx = np.argmin(np.abs(freqs - harmonic_freq))
                        harmonic_strength += np.mean(magnitude[freq_idx, :])
            
            return min(1.0, harmonic_strength / len(voiced_f0))
            
        except:
            return 0.0
    
    def _calculate_rhythm_regularity(self, beat_times: np.ndarray) -> float:
        """Calculate how regular the rhythm is"""
        if len(beat_times) < 3:
            return 0.0
        
        intervals = np.diff(beat_times)
        return 1.0 - (np.std(intervals) / np.mean(intervals)) if np.mean(intervals) > 0 else 0.0
    
    def _calculate_groove_strength(self, onset_strength: np.ndarray) -> float:
        """Calculate the groove/groove strength"""
        # Autocorrelation to find periodic patterns
        autocorr = np.correlate(onset_strength, onset_strength, mode='full')
        autocorr = autocorr[autocorr.size // 2:]
        
        # Find the strongest periodic component (excluding lag 0)
        if len(autocorr) > 1:
            return np.max(autocorr[1:]) / autocorr[0] if autocorr[0] > 0 else 0.0
        return 0.0
    
    def _calculate_syncopation(self, onset_strength: np.ndarray, beats: np.ndarray) -> float:
        """Calculate syncopation level"""
        if len(beats) == 0:
            return 0.0
        
        # Onsets that don't align with beats indicate syncopation
        onset_peaks = librosa.util.peak_pick(onset_strength, 3, 3, 3, 5, 0.1, 0.1)
        
        syncopated_onsets = 0
        for onset in onset_peaks:
            # Check if onset is far from any beat
            distances = np.abs(beats - onset)
            min_distance = np.min(distances) if len(distances) > 0 else float('inf')
            
            if min_distance > 5:  # frames
                syncopated_onsets += 1
        
        return syncopated_onsets / len(onset_peaks) if len(onset_peaks) > 0 else 0.0
    
    def _calculate_rhythmic_complexity(self, onset_strength: np.ndarray) -> float:
        """Calculate rhythmic complexity"""
        # Number of onset peaks indicates complexity
        peaks = librosa.util.peak_pick(onset_strength, 3, 3, 3, 5, 0.1, 0.1)
        
        # Normalize by duration
        density = len(peaks) / len(onset_strength) * 100  # peaks per 100 frames
        
        return min(1.0, density / 10.0)  # Normalize to 0-1
    
    def _calculate_beat_clarity(self, onset_strength: np.ndarray, beats: np.ndarray) -> float:
        """Calculate how clear the beat is"""
        if len(beats) == 0:
            return 0.0
        
        # Strength of onsets at beat positions
        beat_strengths = onset_strength[beats[beats < len(onset_strength)]]
        avg_beat_strength = np.mean(beat_strengths) if len(beat_strengths) > 0 else 0.0
        
        # Overall onset strength
        avg_onset_strength = np.mean(onset_strength)
        
        return avg_beat_strength / avg_onset_strength if avg_onset_strength > 0 else 0.0
    
    def _calculate_rhythmic_tension(self, onset_strength: np.ndarray) -> float:
        """Calculate rhythmic tension"""
        # Variance in onset strength indicates tension
        return min(1.0, np.var(onset_strength) * 10)
    
    def _calculate_tonal_stability(self, chroma: np.ndarray) -> float:
        """Calculate tonal stability"""
        # Variance in chroma features indicates instability
        return 1.0 - min(1.0, np.mean(np.var(chroma, axis=1)))
    
    def _calculate_harmonic_complexity(self, chroma: np.ndarray) -> float:
        """Calculate harmonic complexity"""
        # Number of active chroma classes
        active_chromas = np.mean(chroma > 0.1, axis=1)
        return np.mean(active_chromas)
    
    def _calculate_consonance(self, chroma: np.ndarray) -> float:
        """Calculate consonance level"""
        # Consonant intervals have higher correlation
        consonant_intervals = [0, 2, 4, 5, 7, 9, 11]  # Major scale intervals
        
        consonance_scores = []
        for frame in chroma.T:
            consonant_energy = np.sum(frame[consonant_intervals])
            total_energy = np.sum(frame)
            consonance_scores.append(consonant_energy / total_energy if total_energy > 0 else 0)
        
        return np.mean(consonance_scores)
    
    def _calculate_key_clarity(self, chroma: np.ndarray) -> float:
        """Calculate key clarity"""
        # Correlation with major/minor key profiles
        major_profile = np.array([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])
        minor_profile = np.array([1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0])
        
        avg_chroma = np.mean(chroma, axis=1)
        
        major_corr = np.corrcoef(avg_chroma, major_profile)[0, 1]
        minor_corr = np.corrcoef(avg_chroma, minor_profile)[0, 1]
        
        return max(major_corr, minor_corr) if not np.isnan(max(major_corr, minor_corr)) else 0.0
    
    def _calculate_chord_progression_strength(self, chroma: np.ndarray) -> float:
        """Calculate chord progression strength"""
        # Changes in chroma indicate chord progressions
        chroma_diff = np.diff(chroma, axis=1)
        progression_strength = np.mean(np.sum(np.abs(chroma_diff), axis=0))
        
        return min(1.0, progression_strength)
    
    def _calculate_loudness_variation(self, rms: np.ndarray) -> float:
        """Calculate loudness variation"""
        return np.std(rms) / np.mean(rms) if np.mean(rms) > 0 else 0.0
    
    def _calculate_attack_strength(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate attack strength"""
        # Onset strength indicates attack strength
        onset_strength = librosa.onset.onset_strength(y=audio_data, sr=sample_rate)
        return np.mean(onset_strength)
    
    def _calculate_sustain_quality(self, rms: np.ndarray) -> float:
        """Calculate sustain quality"""
        # Consistency of RMS indicates good sustain
        return 1.0 - (np.std(rms) / np.mean(rms)) if np.mean(rms) > 0 else 0.0
    
    def _calculate_fade_characteristics(self, rms: np.ndarray) -> float:
        """Calculate fade characteristics"""
        if len(rms) < 10:
            return 0.0
        
        # Check for fade in/out
        start_fade = np.mean(rms[:len(rms)//10])
        end_fade = np.mean(rms[-len(rms)//10:])
        middle = np.mean(rms[len(rms)//3:2*len(rms)//3])
        
        fade_quality = (start_fade + end_fade) / (2 * middle) if middle > 0 else 0.0
        return min(1.0, fade_quality)
    
    def _calculate_punch(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate punch (transient emphasis)"""
        # Transient detection
        diff_signal = np.diff(audio_data)
        transient_energy = np.mean(diff_signal**2)
        total_energy = np.mean(audio_data**2)
        
        return transient_energy / total_energy if total_energy > 0 else 0.0
    
    def _calculate_presence(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate presence (mid-high frequency content)"""
        stft = librosa.stft(audio_data)
        freqs = librosa.fft_frequencies(sr=sample_rate)
        magnitude = np.abs(stft)
        
        # Presence frequencies (1-5 kHz)
        presence_mask = (freqs >= 1000) & (freqs <= 5000)
        presence_energy = np.mean(magnitude[presence_mask])
        total_energy = np.mean(magnitude)
        
        return presence_energy / total_energy if total_energy > 0 else 0.0
    
    def _calculate_valence(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate emotional valence (positive/negative)"""
        # Major keys and consonant intervals tend to be more positive
        chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
        
        # Major key profile
        major_profile = np.array([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])
        avg_chroma = np.mean(chroma, axis=1)
        
        major_corr = np.corrcoef(avg_chroma, major_profile)[0, 1]
        return max(0.0, major_corr) if not np.isnan(major_corr) else 0.5
    
    def _calculate_arousal(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate arousal (energy/excitement)"""
        # Energy and tempo contribute to arousal
        energy = np.mean(audio_data**2)
        tempo, _ = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
        
        # Normalize
        energy_score = min(1.0, energy * 10)
        tempo_score = min(1.0, tempo / 150.0)
        
        return (energy_score + tempo_score) / 2
    
    def _calculate_novelty(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate novelty/unexpectedness"""
        # Spectral novelty
        stft = librosa.stft(audio_data)
        novelty_curve = np.sum(np.diff(np.abs(stft), axis=1)**2, axis=0)
        
        return np.mean(novelty_curve) if len(novelty_curve) > 0 else 0.0
    
    def _calculate_surprise_factor(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate surprise factor"""
        # Sudden changes in energy
        rms = librosa.feature.rms(y=audio_data)[0]
        energy_changes = np.abs(np.diff(rms))
        
        # Count significant changes
        threshold = np.std(energy_changes) * 2
        surprises = np.sum(energy_changes > threshold)
        
        return surprises / len(energy_changes) if len(energy_changes) > 0 else 0.0
    
    def _calculate_memorability(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate memorability"""
        # Repetitive patterns are more memorable
        stft = librosa.stft(audio_data)
        magnitude = np.abs(stft)
        
        # Autocorrelation of spectral features
        autocorr = np.correlate(magnitude.flatten(), magnitude.flatten(), mode='full')
        autocorr = autocorr[autocorr.size // 2:]
        
        # Find repetitive patterns
        if len(autocorr) > 1:
            return np.max(autocorr[1:]) / autocorr[0] if autocorr[0] > 0 else 0.0
        return 0.0
    
    def _calculate_emotional_intensity(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate emotional intensity"""
        # Combination of energy, dynamics, and spectral characteristics
        energy = np.mean(audio_data**2)
        dynamic_range = np.max(np.abs(audio_data)) - np.mean(np.abs(audio_data))
        
        spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate))
        
        # Normalize and combine
        energy_score = min(1.0, energy * 5)
        dynamics_score = min(1.0, dynamic_range * 2)
        spectral_score = min(1.0, spectral_centroid / 4000.0)
        
        return (energy_score + dynamics_score + spectral_score) / 3
    
    def _calculate_musical_tension(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate musical tension"""
        # Dissonance and rhythmic complexity create tension
        chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
        
        # Dissonant intervals
        dissonant_intervals = [1, 3, 6, 8, 10]  # Minor 2nd, major 2nd, tritone, etc.
        
        dissonance_scores = []
        for frame in chroma.T:
            dissonant_energy = np.sum(frame[dissonant_intervals])
            total_energy = np.sum(frame)
            dissonance_scores.append(dissonant_energy / total_energy if total_energy > 0 else 0)
        
        return np.mean(dissonance_scores)
    
    def _calculate_catchiness(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate catchiness"""
        # Simple, repetitive melodies are catchy
        chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
        
        # Measure repetition in chroma
        chroma_autocorr = np.corrcoef(chroma.T)
        repetition_score = np.mean(chroma_autocorr[chroma_autocorr != 1])
        
        return max(0.0, repetition_score) if not np.isnan(repetition_score) else 0.0
    
    def _calculate_addictiveness(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate addictiveness potential"""
        # Combination of catchiness, hook strength, and loop potential
        duration = len(audio_data) / sample_rate
        
        # Short loops are more addictive
        loop_factor = 1.0 - min(1.0, duration / 30.0)
        
        # Hookiness
        hook_strength = self._calculate_hook_strength(audio_data[:int(3 * sample_rate)], sample_rate)
        
        # Repetitive elements
        catchiness = self._calculate_catchiness(audio_data, sample_rate)
        
        return (loop_factor + hook_strength + catchiness) / 3
    
    def _calculate_tiktok_compatibility(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate TikTok compatibility score"""
        duration = len(audio_data) / sample_rate
        
        # Optimal duration (15-30 seconds)
        duration_score = 1.0 if 15 <= duration <= 30 else max(0.0, 1.0 - abs(duration - 20) / 20)
        
        # High energy preference
        energy = np.mean(audio_data**2)
        energy_score = min(1.0, energy * 2)
        
        # Hook strength
        hook_strength = self._calculate_hook_strength(audio_data[:int(3 * sample_rate)], sample_rate)
        
        return (duration_score * 0.3 + energy_score * 0.4 + hook_strength * 0.3)
    
    def _calculate_youtube_compatibility(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate YouTube compatibility score"""
        duration = len(audio_data) / sample_rate
        
        # Longer content preferred
        duration_score = min(1.0, duration / 120.0)  # Up to 2 minutes
        
        # Audio quality (dynamic range)
        rms = librosa.feature.rms(y=audio_data)[0]
        dynamic_range = np.max(rms) - np.min(rms)
        quality_score = min(1.0, dynamic_range * 2)
        
        # Vocal clarity
        harmonic, _ = librosa.effects.hpss(audio_data)
        vocal_ratio = np.sum(harmonic**2) / np.sum(audio_data**2)
        
        return (duration_score * 0.4 + quality_score * 0.3 + vocal_ratio * 0.3)
    
    def _calculate_instagram_compatibility(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate Instagram compatibility score"""
        duration = len(audio_data) / sample_rate
        
        # Medium duration (30-60 seconds)
        duration_score = 1.0 if 30 <= duration <= 60 else max(0.0, 1.0 - abs(duration - 45) / 30)
        
        # Aesthetic appeal (tonal stability)
        chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
        tonal_stability = self._calculate_tonal_stability(chroma)
        
        # Moderate energy
        energy = np.mean(audio_data**2)
        energy_score = 1.0 - abs(energy - 0.3) / 0.3 if energy <= 0.6 else 0.5
        
        return (duration_score * 0.4 + tonal_stability * 0.3 + energy_score * 0.3)
    
    def _calculate_mobile_optimization(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate mobile optimization score"""
        # Frequency content suitable for mobile speakers
        stft = librosa.stft(audio_data)
        freqs = librosa.fft_frequencies(sr=sample_rate)
        magnitude = np.abs(stft)
        
        # Mobile speakers emphasize mid frequencies (200-4000 Hz)
        mobile_mask = (freqs >= 200) & (freqs <= 4000)
        mobile_energy = np.mean(magnitude[mobile_mask])
        total_energy = np.mean(magnitude)
        
        return mobile_energy / total_energy if total_energy > 0 else 0.0
    
    def _calculate_autoplay_friendliness(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate autoplay friendliness"""
        # Soft start, engaging middle, no sudden loud sounds
        rms = librosa.feature.rms(y=audio_data)[0]
        
        # Soft start
        start_energy = np.mean(rms[:len(rms)//10])
        soft_start = 1.0 - min(1.0, start_energy * 5)
        
        # No sudden spikes
        energy_changes = np.abs(np.diff(rms))
        spike_penalty = min(1.0, np.max(energy_changes) * 10)
        no_spikes = 1.0 - spike_penalty
        
        return (soft_start + no_spikes) / 2
    
    def _calculate_loop_potential(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate loop potential"""
        # Smooth transition from end to beginning
        start_samples = audio_data[:int(0.5 * sample_rate)]
        end_samples = audio_data[-int(0.5 * sample_rate):]
        
        # Cross-correlation between start and end
        correlation = np.corrcoef(start_samples, end_samples)[0, 1]
        return max(0.0, correlation) if not np.isnan(correlation) else 0.0
    
    def _calculate_share_worthiness(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate share worthiness"""
        # Combination of catchiness, emotional intensity, and novelty
        catchiness = self._calculate_catchiness(audio_data, sample_rate)
        emotional_intensity = self._calculate_emotional_intensity(audio_data, sample_rate)
        novelty = self._calculate_novelty(audio_data, sample_rate)
        
        return (catchiness * 0.4 + emotional_intensity * 0.4 + novelty * 0.2)
    
    def _get_ml_predictions(self, audio_features: AudioEngagementFeatures, 
                          platform: str) -> Dict[str, Any]:
        """Get ML-based engagement predictions"""
        try:
            # Prepare feature vectors for different aspects
            temporal_vector = self._prepare_temporal_vector(audio_features.temporal_features)
            spectral_vector = self._prepare_spectral_vector(audio_features.spectral_features)
            rhythmic_vector = self._prepare_rhythmic_vector(audio_features.rhythmic_features)
            harmonic_vector = self._prepare_harmonic_vector(audio_features.harmonic_features)
            
            # Prepare temporal sequence for LSTM
            temporal_sequence = self._prepare_temporal_sequence(audio_features.temporal_features)
            
            with torch.no_grad():
                predictions = self.model(
                    temporal_vector, spectral_vector, rhythmic_vector, 
                    harmonic_vector, temporal_sequence
                )
                
                return {
                    'overall_engagement': float(predictions['overall_engagement']),
                    'engagement_breakdown': predictions['engagement_breakdown'].numpy()[0],
                    'platform_scores': predictions['platform_scores'].numpy()[0],
                    'temporal_engagement': float(predictions['temporal_engagement'])
                }
                
        except Exception as e:
            logger.error(f"Error in ML predictions: {e}")
            # Return default predictions
            return {
                'overall_engagement': 0.5,
                'engagement_breakdown': np.array([0.5, 0.4, 0.3, 0.6]),
                'platform_scores': np.array([0.5, 0.5, 0.5]),
                'temporal_engagement': 0.5
            }
    
    def _prepare_temporal_vector(self, temporal_features: Dict[str, Any]) -> torch.Tensor:
        """Prepare temporal features vector for ML model"""
        features = [
            temporal_features.get('duration', 30) / 60.0,  # Normalize to minutes
            temporal_features.get('energy_variance', 0),
            temporal_features.get('energy_peak_count', 0) / 10.0,
            temporal_features.get('onset_density', 0),
            temporal_features.get('onset_regularity', 0),
            temporal_features.get('hook_strength', 0),
            temporal_features.get('ending_strength', 0),
            temporal_features.get('mid_section_engagement', 0),
            temporal_features.get('tempo_changes', 0) / 5.0
        ]
        
        # Pad to 32 features
        while len(features) < 32:
            features.append(0.0)
        
        return torch.tensor(features[:32], dtype=torch.float32).unsqueeze(0)
    
    def _prepare_spectral_vector(self, spectral_features: Dict[str, Any]) -> torch.Tensor:
        """Prepare spectral features vector for ML model"""
        freq_dist = spectral_features.get('frequency_distribution', {})
        
        features = [
            spectral_features.get('spectral_centroid_mean', 0) / 4000.0,
            spectral_features.get('spectral_centroid_var', 0) / 1000000.0,
            spectral_features.get('spectral_rolloff_mean', 0) / 8000.0,
            spectral_features.get('spectral_bandwidth_mean', 0) / 2000.0,
            spectral_features.get('spectral_contrast_mean', 0) / 20.0,
            freq_dist.get('sub_bass', 0),
            freq_dist.get('bass', 0),
            freq_dist.get('low_mid', 0),
            freq_dist.get('mid', 0),
            freq_dist.get('high_mid', 0),
            freq_dist.get('high', 0),
            spectral_features.get('brightness', 0),
            spectral_features.get('spectral_slope', 0),
            spectral_features.get('harmonic_richness', 0)
        ]
        
        # Pad to 32 features
        while len(features) < 32:
            features.append(0.0)
        
        return torch.tensor(features[:32], dtype=torch.float32).unsqueeze(0)
    
    def _prepare_rhythmic_vector(self, rhythmic_features: Dict[str, Any]) -> torch.Tensor:
        """Prepare rhythmic features vector for ML model"""
        features = [
            rhythmic_features.get('tempo', 120) / 200.0,
            rhythmic_features.get('beat_strength', 0),
            rhythmic_features.get('rhythm_regularity', 0),
            rhythmic_features.get('groove_strength', 0),
            rhythmic_features.get('syncopation', 0),
            rhythmic_features.get('rhythmic_complexity', 0),
            rhythmic_features.get('beat_clarity', 0),
            rhythmic_features.get('rhythmic_tension', 0)
        ]
        
        # Pad to 32 features
        while len(features) < 32:
            features.append(0.0)
        
        return torch.tensor(features[:32], dtype=torch.float32).unsqueeze(0)
    
    def _prepare_harmonic_vector(self, harmonic_features: Dict[str, Any]) -> torch.Tensor:
        """Prepare harmonic features vector for ML model"""
        tonnetz = harmonic_features.get('tonnetz_features', [0] * 6)
        
        features = [
            harmonic_features.get('harmonic_ratio', 0),
            harmonic_features.get('percussive_ratio', 0),
            harmonic_features.get('chroma_variation', 0),
            harmonic_features.get('chroma_energy', 0),
            harmonic_features.get('tonal_stability', 0),
            harmonic_features.get('harmonic_complexity', 0),
            harmonic_features.get('consonance', 0),
            harmonic_features.get('key_clarity', 0),
            harmonic_features.get('chord_progression_strength', 0)
        ]
        
        # Add tonnetz features
        features.extend(tonnetz[:6])
        
        # Pad to 32 features
        while len(features) < 32:
            features.append(0.0)
        
        return torch.tensor(features[:32], dtype=torch.float32).unsqueeze(0)
    
    def _prepare_temporal_sequence(self, temporal_features: Dict[str, Any]) -> torch.Tensor:
        """Prepare temporal sequence for LSTM"""
        energy_trajectory = temporal_features.get('energy_trajectory', np.array([0.5]))
        
        # Downsample to fixed length sequence
        target_length = 50
        if len(energy_trajectory) > target_length:
            # Downsample
            indices = np.linspace(0, len(energy_trajectory) - 1, target_length, dtype=int)
            sequence = energy_trajectory[indices]
        else:
            # Upsample or pad
            sequence = np.interp(
                np.linspace(0, len(energy_trajectory) - 1, target_length),
                np.arange(len(energy_trajectory)),
                energy_trajectory
            )
        
        # Create feature vector for each time step (16 features)
        sequence_features = []
        for i, energy in enumerate(sequence):
            time_pos = i / len(sequence)  # Position in time (0-1)
            features = [
                energy,  # Energy at this time
                time_pos,  # Position in time
                energy - np.mean(sequence),  # Energy relative to mean
                0.0 if i == 0 else energy - sequence[i-1],  # Energy change
            ]
            
            # Add more temporal context features
            window_size = min(5, len(sequence) // 10)
            start_idx = max(0, i - window_size)
            end_idx = min(len(sequence), i + window_size + 1)
            local_window = sequence[start_idx:end_idx]
            
            features.extend([
                np.mean(local_window),  # Local mean
                np.std(local_window),   # Local variance
                np.max(local_window),   # Local maximum
                np.min(local_window),   # Local minimum
                np.sum(np.diff(local_window) > 0) / len(local_window),  # Upward trend
                len(local_window),      # Window size
                float(energy > np.mean(sequence)),  # Above average
                float(i < len(sequence) / 3),       # First third
                float(i > 2 * len(sequence) / 3),   # Last third
                np.gradient(sequence)[i],           # Gradient at this point
                0.0,  # Placeholder
                0.0   # Placeholder
            ])
            
            sequence_features.append(features[:16])  # Ensure exactly 16 features
        
        return torch.tensor(sequence_features, dtype=torch.float32).unsqueeze(0)
    
    def _analyze_temporal_engagement(self, audio_data: np.ndarray, sample_rate: int, 
                                   platform: str) -> np.ndarray:
        """Analyze engagement over time"""
        try:
            # Calculate engagement factors over time
            frame_length = int(1.0 * sample_rate)  # 1-second frames
            hop_length = frame_length // 2
            
            engagement_curve = []
            
            for i in range(0, len(audio_data) - frame_length, hop_length):
                frame = audio_data[i:i + frame_length]
                
                # Calculate engagement factors for this frame
                energy = np.mean(frame**2)
                onset_strength = np.mean(librosa.onset.onset_strength(y=frame, sr=sample_rate))
                spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=frame, sr=sample_rate))
                
                # Platform-specific weighting
                platform_pattern = self.platform_patterns.get(platform, self.platform_patterns['tiktok'])
                
                # Weight factors based on platform preferences
                engagement_score = (
                    energy * platform_pattern['energy_preference'] * 0.4 +
                    onset_strength * 0.3 +
                    min(1.0, spectral_centroid / 2000.0) * 0.3
                )
                
                engagement_curve.append(engagement_score)
            
            return np.array(engagement_curve)
            
        except Exception as e:
            logger.error(f"Error analyzing temporal engagement: {e}")
            return np.array([0.5])
    
    def _calculate_platform_scores(self, audio_features: AudioEngagementFeatures) -> Dict[str, float]:
        """Calculate platform-specific engagement scores"""
        platform_scores = {}
        
        for platform in ['tiktok', 'youtube', 'instagram']:
            score = audio_features.platform_features.get(f'{platform}_compatibility', 0.5)
            platform_scores[platform] = score
        
        return platform_scores
    
    def _analyze_audience_segments(self, audio_features: AudioEngagementFeatures) -> Dict[str, float]:
        """Analyze appeal to different audience segments"""
        segment_scores = {}
        
        for segment, preferences in self.audience_segments.items():
            score = 0.5  # Base score
            
            # Tempo preference
            actual_tempo = audio_features.rhythmic_features.get('tempo', 120)
            preferred_tempo = preferences['tempo_preference']
            tempo_diff = abs(actual_tempo - preferred_tempo)
            tempo_score = max(0.0, 1.0 - tempo_diff / 50.0)  # Within 50 BPM is good
            
            # Energy preference
            actual_energy = audio_features.dynamic_features.get('rms_mean', 0.5)
            preferred_energy = preferences['energy_preference']
            energy_score = 1.0 - abs(actual_energy - preferred_energy)
            
            # Attention span compatibility
            duration = audio_features.temporal_features.get('duration', 30)
            preferred_duration = preferences['attention_span']
            duration_score = max(0.0, 1.0 - abs(duration - preferred_duration) / preferred_duration)
            
            # Combine scores
            segment_scores[segment] = (tempo_score * 0.3 + energy_score * 0.4 + duration_score * 0.3)
        
        return segment_scores
    
    def _identify_peak_engagement_points(self, audio_data: np.ndarray, sample_rate: int,
                                       temporal_engagement: np.ndarray) -> List[Tuple[float, float]]:
        """Identify peak engagement points"""
        try:
            # Find peaks in engagement curve
            from scipy.signal import find_peaks
            
            peaks, properties = find_peaks(
                temporal_engagement, 
                height=np.mean(temporal_engagement) + np.std(temporal_engagement),
                distance=5  # Minimum 5 frames apart
            )
            
            peak_points = []
            frame_duration = (len(audio_data) / sample_rate) / len(temporal_engagement)
            
            for peak_idx in peaks:
                time = peak_idx * frame_duration
                engagement_level = temporal_engagement[peak_idx]
                peak_points.append((time, engagement_level))
            
            return peak_points
            
        except Exception as e:
            logger.error(f"Error identifying peak engagement points: {e}")
            return []
    
    def _identify_drop_off_risks(self, audio_features: AudioEngagementFeatures,
                               temporal_engagement: np.ndarray, platform: str) -> List[Tuple[float, str]]:
        """Identify potential drop-off points"""
        risks = []
        
        try:
            duration = audio_features.temporal_features.get('duration', 30)
            platform_pattern = self.platform_patterns.get(platform, self.platform_patterns['tiktok'])
            
            # Check for low energy periods
            low_energy_threshold = np.mean(temporal_engagement) - np.std(temporal_engagement)
            frame_duration = duration / len(temporal_engagement)
            
            low_periods = []
            in_low_period = False
            start_time = 0
            
            for i, engagement in enumerate(temporal_engagement):
                time = i * frame_duration
                
                if engagement < low_energy_threshold and not in_low_period:
                    start_time = time
                    in_low_period = True
                elif engagement >= low_energy_threshold and in_low_period:
                    if time - start_time > 3.0:  # More than 3 seconds of low engagement
                        risks.append((start_time, "Extended low energy period"))
                    in_low_period = False
            
            # Check for late hook (platform-specific)
            hook_time_limit = platform_pattern['peak_engagement_time']
            hook_strength = audio_features.temporal_features.get('hook_strength', 0)
            
            if hook_strength < 0.6:
                risks.append((0.0, "Weak opening hook"))
            
            # Check for duration mismatch
            attention_span = platform_pattern['attention_span']
            if duration > attention_span * 1.5:
                risks.append((attention_span, f"Content too long for {platform} audience"))
            
            # Check for poor ending
            ending_strength = audio_features.temporal_features.get('ending_strength', 0)
            if ending_strength < 0.4:
                risks.append((duration - 3, "Weak ending may reduce completion rate"))
            
            return risks[:5]  # Return top 5 risks
            
        except Exception as e:
            logger.error(f"Error identifying drop-off risks: {e}")
            return []
    
    def _generate_improvement_opportunities(self, audio_features: AudioEngagementFeatures,
                                          ml_predictions: Dict[str, Any], platform: str) -> List[str]:
        """Generate specific improvement opportunities"""
        improvements = []
        
        try:
            # Hook improvement
            hook_strength = audio_features.temporal_features.get('hook_strength', 0)
            if hook_strength < 0.7:
                improvements.append("Strengthen opening hook with more energy or interesting sound")
            
            # Energy consistency
            energy_variance = audio_features.temporal_features.get('energy_variance', 0)
            if energy_variance < 0.1:
                improvements.append("Add more dynamic variation to maintain interest")
            
            # Platform-specific improvements
            platform_score = ml_predictions.get('platform_scores', [0.5, 0.5, 0.5])
            platform_idx = {'tiktok': 0, 'youtube': 1, 'instagram': 2}.get(platform, 0)
            
            if platform_score[platform_idx] < 0.6:
                if platform == 'tiktok':
                    improvements.append("Increase energy and add more rhythmic elements for TikTok")
                elif platform == 'youtube':
                    improvements.append("Improve audio clarity and storytelling elements for YouTube")
                elif platform == 'instagram':
                    improvements.append("Enhance aesthetic appeal and visual-audio sync for Instagram")
            
            # Engagement breakdown improvements
            breakdown = ml_predictions.get('engagement_breakdown', [0.5, 0.5, 0.5, 0.5])
            
            if breakdown[0] < 0.6:  # Likes
                improvements.append("Add more emotionally engaging elements to increase likes")
            
            if breakdown[1] < 0.5:  # Shares
                improvements.append("Create more memorable or surprising moments to encourage sharing")
            
            if breakdown[2] < 0.4:  # Comments
                improvements.append("Add thought-provoking or discussable elements to generate comments")
            
            if breakdown[3] < 0.7:  # Completion
                improvements.append("Improve pacing and reduce drop-off risks to increase completion rate")
            
            # Technical improvements
            spectral_features = audio_features.spectral_features
            if spectral_features.get('brightness', 0) < 0.4:
                improvements.append("Add brightness and clarity to improve audio quality")
            
            dynamic_features = audio_features.dynamic_features
            if dynamic_features.get('punch', 0) < 0.5:
                improvements.append("Enhance transients and punch for more impact")
            
            return improvements[:7]  # Return top 7 improvements
            
        except Exception as e:
            logger.error(f"Error generating improvement opportunities: {e}")
            return ["Analyze audio characteristics for specific recommendations"]
    
    def _calculate_prediction_factors(self, audio_features: AudioEngagementFeatures) -> Dict[str, float]:
        """Calculate factors that influence the prediction"""
        factors = {}
        
        try:
            # Temporal factors
            factors['hook_strength'] = audio_features.temporal_features.get('hook_strength', 0)
            factors['energy_consistency'] = 1.0 - audio_features.temporal_features.get('energy_variance', 0)
            factors['ending_quality'] = audio_features.temporal_features.get('ending_strength', 0)
            
            # Musical factors
            factors['rhythm_quality'] = audio_features.rhythmic_features.get('groove_strength', 0)
            factors['harmonic_richness'] = audio_features.harmonic_features.get('harmonic_complexity', 0)
            factors['tonal_stability'] = audio_features.harmonic_features.get('tonal_stability', 0)
            
            # Production factors
            factors['audio_quality'] = audio_features.dynamic_features.get('dynamic_range', 0) / 40.0  # Normalize
            factors['spectral_balance'] = 1.0 - abs(audio_features.spectral_features.get('spectral_slope', 0))
            factors['clarity'] = audio_features.spectral_features.get('brightness', 0)
            
            # Psychological factors
            factors['emotional_impact'] = audio_features.psychological_features.get('emotional_intensity', 0)
            factors['memorability'] = audio_features.psychological_features.get('memorability', 0)
            factors['novelty'] = audio_features.psychological_features.get('novelty', 0)
            
            return factors
            
        except Exception as e:
            logger.error(f"Error calculating prediction factors: {e}")
            return {}
    
    def _calculate_prediction_confidence(self, audio_features: AudioEngagementFeatures,
                                       ml_predictions: Dict[str, Any]) -> float:
        """Calculate confidence in the predictions"""
        try:
            confidence_factors = []
            
            # Audio quality confidence
            audio_quality = audio_features.dynamic_features.get('dynamic_range', 0)
            quality_confidence = min(1.0, audio_quality / 20.0)  # Good if > 20dB
            confidence_factors.append(quality_confidence)
            
            # Feature completeness confidence
            temporal_completeness = len([v for v in audio_features.temporal_features.values() if v > 0]) / 10
            spectral_completeness = len([v for v in audio_features.spectral_features.values() if v > 0]) / 10
            completeness_confidence = (temporal_completeness + spectral_completeness) / 2
            confidence_factors.append(completeness_confidence)
            
            # Prediction consistency confidence
            overall_engagement = ml_predictions.get('overall_engagement', 0.5)
            breakdown_avg = np.mean(ml_predictions.get('engagement_breakdown', [0.5]))
            consistency = 1.0 - abs(overall_engagement - breakdown_avg)
            confidence_factors.append(consistency)
            
            # Duration confidence (predictions more reliable for standard durations)
            duration = audio_features.temporal_features.get('duration', 30)
            if 10 <= duration <= 300:  # 10 seconds to 5 minutes
                duration_confidence = 1.0
            else:
                duration_confidence = max(0.5, 1.0 - abs(duration - 60) / 60)
            confidence_factors.append(duration_confidence)
            
            return np.mean(confidence_factors)
            
        except Exception as e:
            logger.error(f"Error calculating prediction confidence: {e}")
            return 0.7
    
    def update_model_with_feedback(self, prediction: EngagementPrediction, 
                                 actual_engagement: Dict[str, float]) -> None:
        """Update model with actual engagement feedback"""
        try:
            # Store feedback for future training
            feedback_entry = {
                'prediction': {
                    'overall_engagement': prediction.overall_engagement,
                    'engagement_breakdown': prediction.engagement_breakdown,
                    'platform_scores': prediction.platform_specific_scores
                },
                'actual': actual_engagement,
                'timestamp': datetime.now(),
                'confidence': prediction.confidence_score
            }
            
            self.engagement_history.append(feedback_entry)
            
            # Calculate prediction accuracy
            if len(self.engagement_history) >= 10:
                recent_accuracy = self._calculate_recent_accuracy()
                logger.info(f"Recent prediction accuracy: {recent_accuracy:.3f}")
            
        except Exception as e:
            logger.error(f"Error updating model with feedback: {e}")
    
    def _calculate_recent_accuracy(self) -> float:
        """Calculate accuracy of recent predictions"""
        try:
            recent_entries = list(self.engagement_history)[-50:]  # Last 50 predictions
            
            errors = []
            for entry in recent_entries:
                predicted = entry['prediction']['overall_engagement']
                actual = entry['actual'].get('overall_engagement', predicted)
                error = abs(predicted - actual)
                errors.append(error)
            
            return 1.0 - np.mean(errors) if errors else 0.5
            
        except Exception as e:
            logger.error(f"Error calculating recent accuracy: {e}")
            return 0.5
    
    def get_model_performance_summary(self) -> Dict[str, Any]:
        """Get summary of model performance"""
        try:
            if len(self.engagement_history) == 0:
                return {'message': 'No feedback data available'}
            
            accuracy = self._calculate_recent_accuracy()
            total_predictions = len(self.engagement_history)
            
            # Calculate average confidence
            confidences = [entry['confidence'] for entry in self.engagement_history]
            avg_confidence = np.mean(confidences)
            
            # Platform performance
            platform_performance = {}
            for entry in self.engagement_history:
                for platform, score in entry['prediction']['platform_scores'].items():
                    if platform not in platform_performance:
                        platform_performance[platform] = []
                    platform_performance[platform].append(score)
            
            platform_avg = {
                platform: np.mean(scores) 
                for platform, scores in platform_performance.items()
            }
            
            return {
                'total_predictions': total_predictions,
                'recent_accuracy': accuracy,
                'average_confidence': avg_confidence,
                'platform_performance': platform_avg,
                'feedback_available': True
            }
            
        except Exception as e:
            logger.error(f"Error getting performance summary: {e}")
            return {'error': str(e)}
    
    def save_model(self, model_path: str) -> None:
        """Save the engagement prediction model"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Audio engagement predictor model saved to {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """Load the engagement prediction model"""
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        logger.info(f"Audio engagement predictor model loaded from {model_path}")