"""
Voice Pattern Analyzer - Audio Intelligence System

Analyzes voice patterns that lead to higher engagement and success.
Detects vocal characteristics, speech patterns, and delivery styles that perform well.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
import parselmouth
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import logging
from scipy.stats import zscore
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)

@dataclass
class VoicePattern:
    """Represents a detected voice pattern"""
    pattern_id: str
    pattern_type: str  # 'pitch', 'pace', 'energy', 'clarity', 'emotion', 'rhythm'
    confidence: float
    engagement_score: float
    platform_performance: Dict[str, float]
    voice_characteristics: Dict[str, Any]
    success_metrics: Dict[str, float]
    detected_at: datetime
    audience_resonance: Dict[str, float]  # Different audience segments
    improvement_suggestions: List[str]

@dataclass
class VoiceFeatures:
    """Comprehensive voice features for analysis"""
    fundamental_frequency: float
    pitch_range: float
    pitch_variability: float
    speaking_rate: float
    pause_frequency: float
    pause_duration_avg: float
    energy_mean: float
    energy_variability: float
    clarity_score: float
    emotional_intensity: float
    voice_quality: float
    articulation_rate: float
    speech_tempo: float
    formant_frequencies: List[float]
    spectral_features: Dict[str, Any]

class VoicePatternModel(nn.Module):
    """Neural network for voice pattern analysis"""
    
    def __init__(self, input_size: int = 64, hidden_size: int = 128):
        super().__init__()
        
        self.voice_encoder = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.engagement_predictor = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()
        )
        
        self.pattern_classifier = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 6),  # 6 pattern types
            nn.Softmax(dim=1)
        )
        
        self.platform_adapter = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 3),  # 3 platforms
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        encoded = self.voice_encoder(x)
        engagement = self.engagement_predictor(encoded)
        pattern_probs = self.pattern_classifier(encoded)
        platform_scores = self.platform_adapter(encoded)
        return engagement, pattern_probs, platform_scores

class VoicePatternAnalyzer:
    """Analyzes voice patterns for engagement optimization"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = VoicePatternModel()
        self.scaler = StandardScaler()
        self.successful_patterns: Dict[str, VoicePattern] = {}
        self.platform_preferences = {
            'tiktok': {
                'optimal_pace': (3.5, 4.5),  # syllables per second
                'energy_level': (0.6, 0.9),
                'pitch_variability': (0.3, 0.7)
            },
            'youtube': {
                'optimal_pace': (2.5, 3.5),
                'energy_level': (0.4, 0.7),
                'pitch_variability': (0.2, 0.5)
            },
            'instagram': {
                'optimal_pace': (3.0, 4.0),
                'energy_level': (0.5, 0.8),
                'pitch_variability': (0.25, 0.6)
            }
        }
        
        if model_path:
            self.load_model(model_path)
    
    def extract_voice_features(self, audio_data: np.ndarray, 
                             sample_rate: int = 22050) -> VoiceFeatures:
        """Extract comprehensive voice features using multiple analysis methods"""
        try:
            # Convert to Parselmouth Sound object for advanced analysis
            sound = parselmouth.Sound(audio_data, sampling_frequency=sample_rate)
            
            # Fundamental frequency analysis
            pitch = sound.to_pitch()
            f0_values = pitch.selected_array['frequency']
            f0_values = f0_values[f0_values > 0]  # Remove unvoiced frames
            
            fundamental_frequency = np.mean(f0_values) if len(f0_values) > 0 else 0
            pitch_range = np.max(f0_values) - np.min(f0_values) if len(f0_values) > 0 else 0
            pitch_variability = np.std(f0_values) if len(f0_values) > 0 else 0
            
            # Speech rate analysis
            speaking_rate = self._calculate_speaking_rate(audio_data, sample_rate)
            
            # Pause analysis
            pause_info = self._analyze_pauses(audio_data, sample_rate)
            
            # Energy analysis
            energy = librosa.feature.rms(y=audio_data)[0]
            energy_mean = np.mean(energy)
            energy_variability = np.std(energy)
            
            # Clarity and quality analysis
            clarity_score = self._calculate_clarity(audio_data, sample_rate)
            voice_quality = self._calculate_voice_quality(sound)
            
            # Emotional intensity
            emotional_intensity = self._calculate_emotional_intensity(audio_data, sample_rate)
            
            # Articulation rate
            articulation_rate = self._calculate_articulation_rate(audio_data, sample_rate)
            
            # Speech tempo
            speech_tempo = self._calculate_speech_tempo(audio_data, sample_rate)
            
            # Formant analysis
            formant_frequencies = self._extract_formants(sound)
            
            # Spectral features
            spectral_features = self._extract_spectral_features(audio_data, sample_rate)
            
            return VoiceFeatures(
                fundamental_frequency=fundamental_frequency,
                pitch_range=pitch_range,
                pitch_variability=pitch_variability,
                speaking_rate=speaking_rate,
                pause_frequency=pause_info['frequency'],
                pause_duration_avg=pause_info['avg_duration'],
                energy_mean=energy_mean,
                energy_variability=energy_variability,
                clarity_score=clarity_score,
                emotional_intensity=emotional_intensity,
                voice_quality=voice_quality,
                articulation_rate=articulation_rate,
                speech_tempo=speech_tempo,
                formant_frequencies=formant_frequencies,
                spectral_features=spectral_features
            )
            
        except Exception as e:
            logger.error(f"Error extracting voice features: {e}")
            # Return default features if extraction fails
            return VoiceFeatures(
                fundamental_frequency=0.0,
                pitch_range=0.0,
                pitch_variability=0.0,
                speaking_rate=0.0,
                pause_frequency=0.0,
                pause_duration_avg=0.0,
                energy_mean=0.0,
                energy_variability=0.0,
                clarity_score=0.0,
                emotional_intensity=0.0,
                voice_quality=0.0,
                articulation_rate=0.0,
                speech_tempo=0.0,
                formant_frequencies=[0.0, 0.0, 0.0],
                spectral_features={}
            )
    
    def _calculate_speaking_rate(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate speaking rate in syllables per second"""
        # Simplified syllable estimation based on energy peaks
        energy = librosa.feature.rms(y=audio_data)[0]
        
        # Find energy peaks that likely correspond to syllables
        from scipy.signal import find_peaks
        peaks, _ = find_peaks(energy, height=np.mean(energy) * 0.5)
        
        duration = len(audio_data) / sample_rate
        syllable_count = len(peaks)
        
        return syllable_count / duration if duration > 0 else 0
    
    def _analyze_pauses(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, float]:
        """Analyze pause patterns in speech"""
        # Detect silence/pauses using energy threshold
        energy = librosa.feature.rms(y=audio_data)[0]
        silence_threshold = np.mean(energy) * 0.1
        
        # Find silent segments
        silent_frames = energy < silence_threshold
        
        # Convert to time segments
        frame_length = 512  # Default frame length
        hop_length = 256    # Default hop length
        
        # Find pause segments
        pause_starts = []
        pause_ends = []
        in_pause = False
        
        for i, is_silent in enumerate(silent_frames):
            if is_silent and not in_pause:
                pause_starts.append(i)
                in_pause = True
            elif not is_silent and in_pause:
                pause_ends.append(i)
                in_pause = False
        
        # Calculate pause statistics
        if len(pause_starts) > len(pause_ends):
            pause_ends.append(len(silent_frames))
        
        pause_durations = []
        for start, end in zip(pause_starts, pause_ends):
            duration = (end - start) * hop_length / sample_rate
            if duration > 0.1:  # Only count pauses longer than 0.1 seconds
                pause_durations.append(duration)
        
        total_duration = len(audio_data) / sample_rate
        
        return {
            'frequency': len(pause_durations) / total_duration if total_duration > 0 else 0,
            'avg_duration': np.mean(pause_durations) if pause_durations else 0
        }
    
    def _calculate_clarity(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate speech clarity score"""
        # Use spectral centroid and spectral rolloff as clarity indicators
        spectral_centroid = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)[0]
        spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate)[0]
        
        # Higher spectral centroid and rolloff generally indicate clearer speech
        clarity = (np.mean(spectral_centroid) / 4000.0 + np.mean(spectral_rolloff) / 8000.0) / 2
        return min(1.0, clarity)
    
    def _calculate_voice_quality(self, sound: parselmouth.Sound) -> float:
        """Calculate voice quality using harmonics-to-noise ratio"""
        try:
            harmonicity = sound.to_harmonicity()
            hnr_values = harmonicity.values
            hnr_mean = np.nanmean(hnr_values)
            
            # Convert HNR to 0-1 scale (typical range is 0-40 dB)
            quality = min(1.0, max(0.0, hnr_mean / 40.0))
            return quality
        except:
            return 0.5  # Default quality if calculation fails
    
    def _calculate_emotional_intensity(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate emotional intensity of speech"""
        # Use energy variability and pitch variability as intensity indicators
        energy = librosa.feature.rms(y=audio_data)[0]
        energy_var = np.std(energy)
        
        # Normalize to 0-1 scale
        intensity = min(1.0, energy_var * 10)
        return intensity
    
    def _calculate_articulation_rate(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate articulation rate (speech segments per second)"""
        # Detect speech segments using voice activity detection
        from scipy.signal import find_peaks
        
        energy = librosa.feature.rms(y=audio_data)[0]
        speech_threshold = np.mean(energy) * 0.3
        
        # Find speech segments
        speech_frames = energy > speech_threshold
        
        # Count transitions (speech segments)
        transitions = np.diff(speech_frames.astype(int))
        speech_starts = np.sum(transitions == 1)
        
        duration = len(audio_data) / sample_rate
        return speech_starts / duration if duration > 0 else 0
    
    def _calculate_speech_tempo(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate speech tempo using onset detection"""
        onset_frames = librosa.onset.onset_detect(y=audio_data, sr=sample_rate)
        onset_times = librosa.frames_to_time(onset_frames, sr=sample_rate)
        
        if len(onset_times) > 1:
            # Calculate average time between onsets
            inter_onset_intervals = np.diff(onset_times)
            tempo = 1.0 / np.mean(inter_onset_intervals)
            return tempo
        
        return 0.0
    
    def _extract_formants(self, sound: parselmouth.Sound) -> List[float]:
        """Extract formant frequencies"""
        try:
            formant = sound.to_formant_burg()
            
            # Extract first 3 formants
            formants = []
            for i in range(1, 4):  # F1, F2, F3
                formant_values = []
                for time in np.arange(formant.start_time, formant.end_time, 0.01):
                    try:
                        value = formant.get_value_at_time(i, time)
                        if not np.isnan(value):
                            formant_values.append(value)
                    except:
                        continue
                
                if formant_values:
                    formants.append(np.mean(formant_values))
                else:
                    formants.append(0.0)
            
            return formants
        except:
            return [0.0, 0.0, 0.0]
    
    def _extract_spectral_features(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        """Extract additional spectral features"""
        try:
            # Spectral features
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate)[0]
            spectral_contrast = librosa.feature.spectral_contrast(y=audio_data, sr=sample_rate)
            spectral_flatness = librosa.feature.spectral_flatness(y=audio_data)[0]
            
            return {
                'bandwidth_mean': np.mean(spectral_bandwidth),
                'bandwidth_std': np.std(spectral_bandwidth),
                'contrast_mean': np.mean(spectral_contrast),
                'contrast_std': np.std(spectral_contrast),
                'flatness_mean': np.mean(spectral_flatness),
                'flatness_std': np.std(spectral_flatness)
            }
        except:
            return {}
    
    def analyze_voice_patterns(self, voice_features: VoiceFeatures, 
                             platform: str = 'tiktok') -> List[VoicePattern]:
        """Analyze voice patterns for engagement optimization"""
        patterns = []
        
        try:
            # Prepare feature vector for ML model
            feature_vector = self._prepare_voice_vector(voice_features)
            
            with torch.no_grad():
                engagement, pattern_probs, platform_scores = self.model(feature_vector)
                
                # Analyze different pattern types
                patterns.extend(self._analyze_pitch_patterns(voice_features, platform))
                patterns.extend(self._analyze_pace_patterns(voice_features, platform))
                patterns.extend(self._analyze_energy_patterns(voice_features, platform))
                patterns.extend(self._analyze_clarity_patterns(voice_features, platform))
                patterns.extend(self._analyze_emotional_patterns(voice_features, platform))
                patterns.extend(self._analyze_rhythm_patterns(voice_features, platform))
            
            return patterns
            
        except Exception as e:
            logger.error(f"Error analyzing voice patterns: {e}")
            return []
    
    def _prepare_voice_vector(self, voice_features: VoiceFeatures) -> torch.Tensor:
        """Prepare voice features for ML model"""
        features = [
            voice_features.fundamental_frequency / 500.0,  # Normalize frequency
            voice_features.pitch_range / 200.0,
            voice_features.pitch_variability / 100.0,
            voice_features.speaking_rate / 10.0,
            voice_features.pause_frequency / 5.0,
            voice_features.pause_duration_avg / 2.0,
            voice_features.energy_mean,
            voice_features.energy_variability,
            voice_features.clarity_score,
            voice_features.emotional_intensity,
            voice_features.voice_quality,
            voice_features.articulation_rate / 10.0,
            voice_features.speech_tempo / 10.0
        ]
        
        # Add formant frequencies (normalized)
        for formant in voice_features.formant_frequencies:
            features.append(formant / 3000.0)
        
        # Add spectral features
        if voice_features.spectral_features:
            features.extend([
                voice_features.spectral_features.get('bandwidth_mean', 0) / 4000.0,
                voice_features.spectral_features.get('bandwidth_std', 0) / 1000.0,
                voice_features.spectral_features.get('contrast_mean', 0) / 50.0,
                voice_features.spectral_features.get('contrast_std', 0) / 10.0,
                voice_features.spectral_features.get('flatness_mean', 0),
                voice_features.spectral_features.get('flatness_std', 0)
            ])
        
        # Pad or truncate to expected input size
        target_size = 64
        if len(features) > target_size:
            features = features[:target_size]
        elif len(features) < target_size:
            features.extend([0.0] * (target_size - len(features)))
        
        return torch.tensor(features, dtype=torch.float32).unsqueeze(0)
    
    def _analyze_pitch_patterns(self, voice_features: VoiceFeatures, 
                               platform: str) -> List[VoicePattern]:
        """Analyze pitch patterns for engagement"""
        patterns = []
        
        # Platform-specific pitch preferences
        if platform in self.platform_preferences:
            prefs = self.platform_preferences[platform]
            
            # Check pitch variability
            if 'pitch_variability' in prefs:
                min_var, max_var = prefs['pitch_variability']
                actual_var = voice_features.pitch_variability / 100.0  # Normalize
                
                if min_var <= actual_var <= max_var:
                    confidence = 0.8
                    engagement_score = 0.75
                    
                    pattern = VoicePattern(
                        pattern_id=f"pitch_{platform}_{int(actual_var*1000)}",
                        pattern_type='pitch',
                        confidence=confidence,
                        engagement_score=engagement_score,
                        platform_performance={platform: 0.8},
                        voice_characteristics={
                            'pitch_variability': actual_var,
                            'fundamental_frequency': voice_features.fundamental_frequency
                        },
                        success_metrics={'platform_score': 0.8},
                        detected_at=datetime.now(),
                        audience_resonance={'general': 0.7},
                        improvement_suggestions=[]
                    )
                    patterns.append(pattern)
        
        return patterns
    
    def _analyze_pace_patterns(self, voice_features: VoiceFeatures, 
                              platform: str) -> List[VoicePattern]:
        """Analyze speaking pace patterns"""
        patterns = []
        
        if platform in self.platform_preferences:
            prefs = self.platform_preferences[platform]
            
            if 'optimal_pace' in prefs:
                min_pace, max_pace = prefs['optimal_pace']
                actual_pace = voice_features.speaking_rate
                
                if min_pace <= actual_pace <= max_pace:
                    confidence = 0.85
                    engagement_score = 0.8
                    
                    pattern = VoicePattern(
                        pattern_id=f"pace_{platform}_{int(actual_pace*100)}",
                        pattern_type='pace',
                        confidence=confidence,
                        engagement_score=engagement_score,
                        platform_performance={platform: 0.85},
                        voice_characteristics={'speaking_rate': actual_pace},
                        success_metrics={'platform_score': 0.85},
                        detected_at=datetime.now(),
                        audience_resonance={'general': 0.8},
                        improvement_suggestions=[]
                    )
                    patterns.append(pattern)
        
        return patterns
    
    def _analyze_energy_patterns(self, voice_features: VoiceFeatures, 
                                platform: str) -> List[VoicePattern]:
        """Analyze energy patterns"""
        patterns = []
        
        if platform in self.platform_preferences:
            prefs = self.platform_preferences[platform]
            
            if 'energy_level' in prefs:
                min_energy, max_energy = prefs['energy_level']
                actual_energy = voice_features.energy_mean
                
                if min_energy <= actual_energy <= max_energy:
                    confidence = 0.8
                    engagement_score = 0.75
                    
                    pattern = VoicePattern(
                        pattern_id=f"energy_{platform}_{int(actual_energy*1000)}",
                        pattern_type='energy',
                        confidence=confidence,
                        engagement_score=engagement_score,
                        platform_performance={platform: 0.8},
                        voice_characteristics={
                            'energy_mean': actual_energy,
                            'energy_variability': voice_features.energy_variability
                        },
                        success_metrics={'platform_score': 0.8},
                        detected_at=datetime.now(),
                        audience_resonance={'general': 0.75},
                        improvement_suggestions=[]
                    )
                    patterns.append(pattern)
        
        return patterns
    
    def _analyze_clarity_patterns(self, voice_features: VoiceFeatures, 
                                 platform: str) -> List[VoicePattern]:
        """Analyze clarity patterns"""
        patterns = []
        
        # High clarity is generally beneficial across all platforms
        if voice_features.clarity_score > 0.7:
            confidence = voice_features.clarity_score
            engagement_score = voice_features.clarity_score * 0.9
            
            pattern = VoicePattern(
                pattern_id=f"clarity_{platform}_{int(voice_features.clarity_score*1000)}",
                pattern_type='clarity',
                confidence=confidence,
                engagement_score=engagement_score,
                platform_performance={platform: 0.8},
                voice_characteristics={
                    'clarity_score': voice_features.clarity_score,
                    'voice_quality': voice_features.voice_quality
                },
                success_metrics={'platform_score': 0.8},
                detected_at=datetime.now(),
                audience_resonance={'general': 0.8},
                improvement_suggestions=[]
            )
            patterns.append(pattern)
        
        return patterns
    
    def _analyze_emotional_patterns(self, voice_features: VoiceFeatures, 
                                   platform: str) -> List[VoicePattern]:
        """Analyze emotional patterns"""
        patterns = []
        
        # Emotional intensity analysis
        if voice_features.emotional_intensity > 0.5:
            confidence = voice_features.emotional_intensity
            engagement_score = voice_features.emotional_intensity * 0.8
            
            pattern = VoicePattern(
                pattern_id=f"emotion_{platform}_{int(voice_features.emotional_intensity*1000)}",
                pattern_type='emotion',
                confidence=confidence,
                engagement_score=engagement_score,
                platform_performance={platform: 0.75},
                voice_characteristics={'emotional_intensity': voice_features.emotional_intensity},
                success_metrics={'platform_score': 0.75},
                detected_at=datetime.now(),
                audience_resonance={'general': 0.7},
                improvement_suggestions=[]
            )
            patterns.append(pattern)
        
        return patterns
    
    def _analyze_rhythm_patterns(self, voice_features: VoiceFeatures, 
                                platform: str) -> List[VoicePattern]:
        """Analyze rhythm patterns"""
        patterns = []
        
        # Analyze pause patterns for rhythm
        if voice_features.pause_frequency > 0.5 and voice_features.pause_duration_avg < 1.0:
            confidence = 0.7
            engagement_score = 0.65
            
            pattern = VoicePattern(
                pattern_id=f"rhythm_{platform}_{int(voice_features.pause_frequency*1000)}",
                pattern_type='rhythm',
                confidence=confidence,
                engagement_score=engagement_score,
                platform_performance={platform: 0.7},
                voice_characteristics={
                    'pause_frequency': voice_features.pause_frequency,
                    'pause_duration_avg': voice_features.pause_duration_avg
                },
                success_metrics={'platform_score': 0.7},
                detected_at=datetime.now(),
                audience_resonance={'general': 0.65},
                improvement_suggestions=[]
            )
            patterns.append(pattern)
        
        return patterns
    
    def generate_voice_recommendations(self, voice_features: VoiceFeatures, 
                                     platform: str = 'tiktok') -> Dict[str, Any]:
        """Generate recommendations for voice improvement"""
        recommendations = []
        patterns = self.analyze_voice_patterns(voice_features, platform)
        
        # Check platform preferences
        if platform in self.platform_preferences:
            prefs = self.platform_preferences[platform]
            
            # Pace recommendations
            if 'optimal_pace' in prefs:
                min_pace, max_pace = prefs['optimal_pace']
                if voice_features.speaking_rate < min_pace:
                    recommendations.append(f"Increase speaking rate to {min_pace}-{max_pace} syllables/second")
                elif voice_features.speaking_rate > max_pace:
                    recommendations.append(f"Decrease speaking rate to {min_pace}-{max_pace} syllables/second")
            
            # Energy recommendations
            if 'energy_level' in prefs:
                min_energy, max_energy = prefs['energy_level']
                if voice_features.energy_mean < min_energy:
                    recommendations.append(f"Increase vocal energy for {platform}")
                elif voice_features.energy_mean > max_energy:
                    recommendations.append(f"Moderate vocal energy for {platform}")
        
        # General recommendations
        if voice_features.clarity_score < 0.6:
            recommendations.append("Improve speech clarity and articulation")
        
        if voice_features.emotional_intensity < 0.4:
            recommendations.append("Add more emotional expression to voice")
        
        if voice_features.voice_quality < 0.5:
            recommendations.append("Improve voice quality (reduce background noise)")
        
        # Calculate overall score
        pattern_scores = [p.engagement_score for p in patterns]
        overall_score = np.mean(pattern_scores) if pattern_scores else 0.3
        
        return {
            'overall_score': overall_score,
            'detected_patterns': [p.pattern_type for p in patterns],
            'recommendations': recommendations,
            'platform_optimization': platform,
            'voice_characteristics': {
                'pace': voice_features.speaking_rate,
                'energy': voice_features.energy_mean,
                'clarity': voice_features.clarity_score,
                'emotional_intensity': voice_features.emotional_intensity
            }
        }
    
    def save_model(self, model_path: str) -> None:
        """Save the voice pattern model"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Voice pattern model saved to {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """Load the voice pattern model"""
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        logger.info(f"Voice pattern model loaded from {model_path}")