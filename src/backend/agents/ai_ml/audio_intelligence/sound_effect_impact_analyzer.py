"""
Sound Effect Impact Analyzer - Audio Intelligence System

Analyzes the impact of sound effects on engagement and viral potential.
Detects sound effect types, timing, and their correlation with success metrics.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import logging
from scipy.signal import find_peaks
from sklearn.cluster import KMeans

logger = logging.getLogger(__name__)

@dataclass
class SoundEffectPattern:
    """Represents a detected sound effect pattern"""
    effect_id: str
    effect_type: str  # 'transition', 'emphasis', 'ambient', 'impact', 'musical'
    confidence: float
    impact_score: float
    timing_effectiveness: float
    platform_performance: Dict[str, float]
    audio_characteristics: Dict[str, Any]
    success_correlation: float
    detected_at: datetime
    usage_recommendations: List[str]
    viral_potential: float

@dataclass
class SoundEffectFeatures:
    """Features extracted from sound effects"""
    onset_strength: float
    peak_frequency: float
    bandwidth: float
    duration: float
    energy_burst: float
    spectral_centroid: float
    spectral_rolloff: float
    zero_crossing_rate: float
    temporal_envelope: np.ndarray
    frequency_content: np.ndarray
    harmonic_ratio: float
    noise_ratio: float

class SoundEffectModel(nn.Module):
    """Neural network for sound effect impact analysis"""
    
    def __init__(self, input_size: int = 32, hidden_size: int = 64):
        super().__init__()
        
        self.feature_encoder = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.impact_predictor = nn.Sequential(
            nn.Linear(hidden_size // 2, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()
        )
        
        self.effect_classifier = nn.Sequential(
            nn.Linear(hidden_size // 2, 16),
            nn.ReLU(),
            nn.Linear(16, 5),  # 5 effect types
            nn.Softmax(dim=1)
        )
        
        self.timing_analyzer = nn.Sequential(
            nn.Linear(hidden_size // 2, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        encoded = self.feature_encoder(x)
        impact = self.impact_predictor(encoded)
        effect_type = self.effect_classifier(encoded)
        timing = self.timing_analyzer(encoded)
        return impact, effect_type, timing

class SoundEffectImpactAnalyzer:
    """Analyzes sound effect impact on engagement and viral potential"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = SoundEffectModel()
        self.effect_library: Dict[str, SoundEffectPattern] = {}
        self.platform_preferences = {
            'tiktok': {
                'preferred_effects': ['impact', 'musical', 'transition'],
                'optimal_duration': (0.1, 0.8),
                'energy_threshold': 0.6
            },
            'youtube': {
                'preferred_effects': ['ambient', 'emphasis', 'transition'],
                'optimal_duration': (0.2, 1.5),
                'energy_threshold': 0.4
            },
            'instagram': {
                'preferred_effects': ['impact', 'musical', 'emphasis'],
                'optimal_duration': (0.15, 1.0),
                'energy_threshold': 0.5
            }
        }
        
        if model_path:
            self.load_model(model_path)
    
    def extract_sound_effect_features(self, audio_segment: np.ndarray, 
                                    sample_rate: int = 22050) -> SoundEffectFeatures:
        """Extract features from a sound effect segment"""
        try:
            # Onset strength
            onset_strength = np.max(librosa.onset.onset_strength(y=audio_segment, sr=sample_rate))
            
            # Spectral features
            spectral_centroid = librosa.feature.spectral_centroid(y=audio_segment, sr=sample_rate)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_segment, sr=sample_rate)[0]
            
            # Peak frequency
            fft = np.fft.fft(audio_segment)
            freqs = np.fft.fftfreq(len(fft), 1/sample_rate)
            peak_freq = freqs[np.argmax(np.abs(fft))]
            
            # Bandwidth estimation
            bandwidth = np.std(spectral_centroid)
            
            # Duration
            duration = len(audio_segment) / sample_rate
            
            # Energy burst
            energy = librosa.feature.rms(y=audio_segment)[0]
            energy_burst = np.max(energy)
            
            # Zero crossing rate
            zcr = librosa.feature.zero_crossing_rate(audio_segment)[0]
            
            # Temporal envelope
            temporal_envelope = librosa.feature.rms(y=audio_segment, frame_length=512, hop_length=256)[0]
            
            # Frequency content (using spectral centroid trajectory)
            frequency_content = spectral_centroid
            
            # Harmonic and noise ratio estimation
            harmonic_ratio, noise_ratio = self._calculate_harmonic_noise_ratio(audio_segment, sample_rate)
            
            return SoundEffectFeatures(
                onset_strength=float(onset_strength),
                peak_frequency=float(abs(peak_freq)),
                bandwidth=float(bandwidth),
                duration=float(duration),
                energy_burst=float(energy_burst),
                spectral_centroid=float(np.mean(spectral_centroid)),
                spectral_rolloff=float(np.mean(spectral_rolloff)),
                zero_crossing_rate=float(np.mean(zcr)),
                temporal_envelope=temporal_envelope,
                frequency_content=frequency_content,
                harmonic_ratio=float(harmonic_ratio),
                noise_ratio=float(noise_ratio)
            )
            
        except Exception as e:
            logger.error(f"Error extracting sound effect features: {e}")
            raise
    
    def _calculate_harmonic_noise_ratio(self, audio_segment: np.ndarray, 
                                      sample_rate: int) -> Tuple[float, float]:
        """Calculate harmonic to noise ratio"""
        try:
            # Use spectral features to estimate harmonic content
            spectral_centroid = librosa.feature.spectral_centroid(y=audio_segment, sr=sample_rate)[0]
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio_segment, sr=sample_rate)[0]
            
            # Harmonic content tends to have stable spectral centroid
            harmonic_stability = 1.0 - (np.std(spectral_centroid) / np.mean(spectral_centroid))
            harmonic_ratio = max(0.0, min(1.0, harmonic_stability))
            
            # Noise ratio is inverse of harmonic content
            noise_ratio = 1.0 - harmonic_ratio
            
            return harmonic_ratio, noise_ratio
            
        except:
            return 0.5, 0.5
    
    def detect_sound_effects(self, audio_data: np.ndarray, 
                           sample_rate: int = 22050) -> List[Tuple[float, float, SoundEffectFeatures]]:
        """Detect sound effects in audio data"""
        effects = []
        
        try:
            # Detect onset points
            onset_frames = librosa.onset.onset_detect(y=audio_data, sr=sample_rate, units='time')
            
            # Analyze segments around onsets
            for onset_time in onset_frames:
                # Define effect window (typically 0.1 to 2.0 seconds)
                start_time = max(0, onset_time - 0.05)
                end_time = min(len(audio_data) / sample_rate, onset_time + 1.0)
                
                start_sample = int(start_time * sample_rate)
                end_sample = int(end_time * sample_rate)
                
                effect_segment = audio_data[start_sample:end_sample]
                
                if len(effect_segment) > sample_rate * 0.05:  # Minimum 50ms
                    features = self.extract_sound_effect_features(effect_segment, sample_rate)
                    effects.append((start_time, end_time, features))
            
            return effects
            
        except Exception as e:
            logger.error(f"Error detecting sound effects: {e}")
            return []
    
    def analyze_effect_impact(self, effect_features: SoundEffectFeatures, 
                            context: Dict[str, Any], 
                            platform: str = 'tiktok') -> SoundEffectPattern:
        """Analyze the impact of a sound effect"""
        try:
            # Prepare feature vector for ML model
            feature_vector = self._prepare_effect_vector(effect_features)
            
            with torch.no_grad():
                impact_score, effect_type_probs, timing_score = self.model(feature_vector)
                
                # Determine effect type
                effect_types = ['transition', 'emphasis', 'ambient', 'impact', 'musical']
                effect_type = effect_types[torch.argmax(effect_type_probs).item()]
                
                # Calculate platform-specific performance
                platform_performance = self._calculate_platform_performance(
                    effect_features, effect_type, platform
                )
                
                # Generate recommendations
                recommendations = self._generate_effect_recommendations(
                    effect_features, effect_type, platform
                )
                
                # Calculate viral potential
                viral_potential = self._calculate_viral_potential(
                    effect_features, effect_type, platform
                )
                
                return SoundEffectPattern(
                    effect_id=f"{effect_type}_{platform}_{int(effect_features.peak_frequency)}",
                    effect_type=effect_type,
                    confidence=float(torch.max(effect_type_probs)),
                    impact_score=float(impact_score),
                    timing_effectiveness=float(timing_score),
                    platform_performance=platform_performance,
                    audio_characteristics={
                        'peak_frequency': effect_features.peak_frequency,
                        'duration': effect_features.duration,
                        'energy_burst': effect_features.energy_burst,
                        'harmonic_ratio': effect_features.harmonic_ratio
                    },
                    success_correlation=float(impact_score * timing_score),
                    detected_at=datetime.now(),
                    usage_recommendations=recommendations,
                    viral_potential=viral_potential
                )
                
        except Exception as e:
            logger.error(f"Error analyzing effect impact: {e}")
            raise
    
    def _prepare_effect_vector(self, effect_features: SoundEffectFeatures) -> torch.Tensor:
        """Prepare effect features for ML model"""
        features = [
            effect_features.onset_strength,
            effect_features.peak_frequency / 8000.0,  # Normalize frequency
            effect_features.bandwidth / 1000.0,
            effect_features.duration / 2.0,  # Normalize duration
            effect_features.energy_burst,
            effect_features.spectral_centroid / 4000.0,
            effect_features.spectral_rolloff / 8000.0,
            effect_features.zero_crossing_rate,
            effect_features.harmonic_ratio,
            effect_features.noise_ratio
        ]
        
        # Add temporal envelope statistics
        if len(effect_features.temporal_envelope) > 0:
            features.extend([
                np.mean(effect_features.temporal_envelope),
                np.std(effect_features.temporal_envelope),
                np.max(effect_features.temporal_envelope),
                np.min(effect_features.temporal_envelope)
            ])
        else:
            features.extend([0.0, 0.0, 0.0, 0.0])
        
        # Add frequency content statistics
        if len(effect_features.frequency_content) > 0:
            features.extend([
                np.mean(effect_features.frequency_content),
                np.std(effect_features.frequency_content)
            ])
        else:
            features.extend([0.0, 0.0])
        
        # Pad to expected input size
        target_size = 32
        if len(features) > target_size:
            features = features[:target_size]
        elif len(features) < target_size:
            features.extend([0.0] * (target_size - len(features)))
        
        return torch.tensor(features, dtype=torch.float32).unsqueeze(0)
    
    def _calculate_platform_performance(self, effect_features: SoundEffectFeatures, 
                                      effect_type: str, platform: str) -> Dict[str, float]:
        """Calculate platform-specific performance scores"""
        performance = {}
        
        for plat, prefs in self.platform_preferences.items():
            score = 0.5  # Base score
            
            # Check if effect type is preferred
            if effect_type in prefs['preferred_effects']:
                score += 0.3
            
            # Check duration preference
            min_dur, max_dur = prefs['optimal_duration']
            if min_dur <= effect_features.duration <= max_dur:
                score += 0.15
            
            # Check energy threshold
            if effect_features.energy_burst >= prefs['energy_threshold']:
                score += 0.05
            
            performance[plat] = min(1.0, score)
        
        return performance
    
    def _generate_effect_recommendations(self, effect_features: SoundEffectFeatures, 
                                       effect_type: str, platform: str) -> List[str]:
        """Generate recommendations for effect usage"""
        recommendations = []
        
        # Duration recommendations
        if platform in self.platform_preferences:
            min_dur, max_dur = self.platform_preferences[platform]['optimal_duration']
            if effect_features.duration < min_dur:
                recommendations.append(f"Extend effect duration to {min_dur}s for {platform}")
            elif effect_features.duration > max_dur:
                recommendations.append(f"Shorten effect duration to {max_dur}s for {platform}")
        
        # Energy recommendations
        if effect_features.energy_burst < 0.3:
            recommendations.append("Increase effect energy/volume for better impact")
        elif effect_features.energy_burst > 0.9:
            recommendations.append("Consider reducing effect energy to avoid overwhelming")
        
        # Type-specific recommendations
        if effect_type == 'transition':
            recommendations.append("Place at video cuts or scene changes")
        elif effect_type == 'emphasis':
            recommendations.append("Use to highlight key moments or messages")
        elif effect_type == 'impact':
            recommendations.append("Perfect for dramatic reveals or climactic moments")
        elif effect_type == 'musical':
            recommendations.append("Sync with beat drops or musical crescendos")
        elif effect_type == 'ambient':
            recommendations.append("Use to enhance mood or atmosphere")
        
        return recommendations
    
    def _calculate_viral_potential(self, effect_features: SoundEffectFeatures, 
                                 effect_type: str, platform: str) -> float:
        """Calculate viral potential of the effect"""
        base_score = 0.3
        
        # Effect type influence
        type_multipliers = {
            'impact': 0.9,
            'musical': 0.8,
            'transition': 0.7,
            'emphasis': 0.6,
            'ambient': 0.4
        }
        
        type_score = type_multipliers.get(effect_type, 0.5)
        
        # Platform optimization
        platform_score = 0.5
        if platform in self.platform_preferences:
            prefs = self.platform_preferences[platform]
            if effect_type in prefs['preferred_effects']:
                platform_score = 0.8
        
        # Feature-based scoring
        feature_score = (
            min(1.0, effect_features.onset_strength) * 0.3 +
            min(1.0, effect_features.energy_burst) * 0.4 +
            min(1.0, effect_features.harmonic_ratio) * 0.3
        )
        
        # Combine scores
        viral_potential = (
            base_score * 0.2 +
            type_score * 0.3 +
            platform_score * 0.2 +
            feature_score * 0.3
        )
        
        return min(1.0, viral_potential)
    
    def analyze_effect_timing(self, effects: List[Tuple[float, float, SoundEffectFeatures]], 
                            video_duration: float) -> Dict[str, Any]:
        """Analyze timing effectiveness of sound effects"""
        if not effects:
            return {
                'timing_score': 0.0,
                'recommendations': ['Add sound effects to enhance engagement'],
                'effect_density': 0.0,
                'timing_distribution': 'none'
            }
        
        # Calculate effect density
        effect_density = len(effects) / video_duration
        
        # Analyze timing distribution
        effect_times = [start_time for start_time, _, _ in effects]
        
        # Check for good distribution
        if len(effect_times) > 1:
            time_intervals = np.diff(sorted(effect_times))
            distribution_score = 1.0 - (np.std(time_intervals) / np.mean(time_intervals))
        else:
            distribution_score = 0.5
        
        # Calculate timing score
        optimal_density = 0.5  # effects per second
        density_score = 1.0 - abs(effect_density - optimal_density) / optimal_density
        
        timing_score = (distribution_score * 0.6 + density_score * 0.4)
        
        # Generate recommendations
        recommendations = []
        if effect_density < 0.2:
            recommendations.append("Add more sound effects to maintain engagement")
        elif effect_density > 0.8:
            recommendations.append("Reduce sound effect frequency to avoid overwhelming")
        
        if distribution_score < 0.5:
            recommendations.append("Distribute sound effects more evenly throughout video")
        
        distribution_type = 'even' if distribution_score > 0.7 else 'clustered' if distribution_score < 0.3 else 'mixed'
        
        return {
            'timing_score': timing_score,
            'recommendations': recommendations,
            'effect_density': effect_density,
            'timing_distribution': distribution_type,
            'total_effects': len(effects)
        }
    
    def get_effect_recommendations(self, platform: str = 'tiktok') -> Dict[str, Any]:
        """Get sound effect recommendations for platform"""
        if platform not in self.platform_preferences:
            platform = 'tiktok'
        
        prefs = self.platform_preferences[platform]
        
        return {
            'preferred_types': prefs['preferred_effects'],
            'optimal_duration_range': prefs['optimal_duration'],
            'energy_threshold': prefs['energy_threshold'],
            'usage_tips': [
                f"Use {', '.join(prefs['preferred_effects'])} effects for {platform}",
                f"Keep effects between {prefs['optimal_duration'][0]}-{prefs['optimal_duration'][1]} seconds",
                f"Ensure energy level is at least {prefs['energy_threshold']} for impact"
            ]
        }
    
    def save_model(self, model_path: str) -> None:
        """Save the sound effect model"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Sound effect model saved to {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """Load the sound effect model"""
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        logger.info(f"Sound effect model loaded from {model_path}")