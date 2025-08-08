"""
Platform Audio Preferences - Audio Intelligence System

Manages platform-specific audio preferences and optimization strategies.
Learns and adapts to each platform's unique audio requirements for maximum engagement.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
import json

logger = logging.getLogger(__name__)

@dataclass
class PlatformProfile:
    """Audio profile for a specific platform"""
    platform_name: str
    audio_preferences: Dict[str, Any]
    engagement_patterns: Dict[str, float]
    algorithm_weights: Dict[str, float]
    trending_characteristics: Dict[str, Any]
    user_demographics: Dict[str, Any]
    optimal_parameters: Dict[str, Any]
    last_updated: datetime
    confidence_score: float

@dataclass
class AudioOptimization:
    """Audio optimization recommendation for a platform"""
    platform: str
    optimization_type: str
    current_value: float
    recommended_value: float
    impact_prediction: float
    confidence: float
    reasoning: str
    implementation_priority: str

class PlatformLearningModel(nn.Module):
    """Neural network for learning platform-specific preferences"""
    
    def __init__(self, input_size: int = 64, platforms: int = 3):
        super().__init__()
        
        self.feature_encoder = nn.Sequential(
            nn.Linear(input_size, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.platform_classifiers = nn.ModuleDict({
            'tiktok': nn.Sequential(
                nn.Linear(64, 32),
                nn.ReLU(),
                nn.Linear(32, 1),
                nn.Sigmoid()
            ),
            'youtube': nn.Sequential(
                nn.Linear(64, 32),
                nn.ReLU(),
                nn.Linear(32, 1),
                nn.Sigmoid()
            ),
            'instagram': nn.Sequential(
                nn.Linear(64, 32),
                nn.ReLU(),
                nn.Linear(32, 1),
                nn.Sigmoid()
            )
        })
    
    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        encoded = self.feature_encoder(x)
        
        predictions = {}
        for platform, classifier in self.platform_classifiers.items():
            predictions[platform] = classifier(encoded)
        
        return predictions

class PlatformAudioPreferences:
    """Manages and learns platform-specific audio preferences"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = PlatformLearningModel()
        self.platform_profiles: Dict[str, PlatformProfile] = {}
        self.performance_history: Dict[str, List[Dict[str, Any]]] = {}
        
        # Initialize default platform profiles
        self._initialize_default_profiles()
        
        if model_path:
            self.load_model(model_path)
    
    def _initialize_default_profiles(self) -> None:
        """Initialize default platform profiles with known preferences"""
        
        # TikTok Profile
        tiktok_profile = PlatformProfile(
            platform_name='tiktok',
            audio_preferences={
                'tempo_range': (120, 150),
                'energy_level': (0.6, 0.9),
                'bass_emphasis': 0.7,
                'high_frequency_clarity': 0.8,
                'dynamic_range': (0.4, 0.8),
                'vocal_prominence': 0.6,
                'music_to_voice_ratio': 0.4,
                'silence_tolerance': 0.3,
                'effect_density': 0.6,
                'volume_consistency': 0.8
            },
            engagement_patterns={
                'hook_timing': 3.0,  # seconds
                'peak_energy_position': 0.3,  # 30% into video
                'tempo_changes': 2.0,  # number per minute
                'beat_drop_effectiveness': 0.8,
                'vocal_variation': 0.7
            },
            algorithm_weights={
                'audio_quality': 0.3,
                'engagement_correlation': 0.4,
                'trend_alignment': 0.3,
                'user_interaction': 0.6,
                'completion_rate': 0.7
            },
            trending_characteristics={
                'trending_tempo': 135,
                'popular_effects': ['impact', 'musical', 'transition'],
                'preferred_genres': ['pop', 'hip-hop', 'electronic'],
                'viral_audio_duration': (15, 30),
                'remix_popularity': 0.8
            },
            user_demographics={
                'primary_age': (16, 24),
                'listening_environment': 'mobile',
                'attention_span': 15,
                'audio_device': 'earbuds',
                'volume_preference': 0.7
            },
            optimal_parameters={
                'master_volume': 0.8,
                'compression_ratio': 3.0,
                'eq_preset': 'bright',
                'stereo_width': 0.6,
                'reverb_amount': 0.2
            },
            last_updated=datetime.now(),
            confidence_score=0.8
        )
        
        # YouTube Profile
        youtube_profile = PlatformProfile(
            platform_name='youtube',
            audio_preferences={
                'tempo_range': (80, 130),
                'energy_level': (0.4, 0.7),
                'bass_emphasis': 0.5,
                'high_frequency_clarity': 0.9,
                'dynamic_range': (0.6, 1.0),
                'vocal_prominence': 0.8,
                'music_to_voice_ratio': 0.3,
                'silence_tolerance': 0.7,
                'effect_density': 0.3,
                'volume_consistency': 0.9
            },
            engagement_patterns={
                'hook_timing': 15.0,
                'peak_energy_position': 0.4,
                'tempo_changes': 1.0,
                'beat_drop_effectiveness': 0.6,
                'vocal_variation': 0.8
            },
            algorithm_weights={
                'audio_quality': 0.4,
                'engagement_correlation': 0.3,
                'trend_alignment': 0.2,
                'user_interaction': 0.5,
                'completion_rate': 0.8
            },
            trending_characteristics={
                'trending_tempo': 110,
                'popular_effects': ['ambient', 'emphasis', 'transition'],
                'preferred_genres': ['acoustic', 'cinematic', 'podcast'],
                'viral_audio_duration': (60, 300),
                'remix_popularity': 0.4
            },
            user_demographics={
                'primary_age': (18, 35),
                'listening_environment': 'desktop',
                'attention_span': 120,
                'audio_device': 'speakers',
                'volume_preference': 0.6
            },
            optimal_parameters={
                'master_volume': 0.7,
                'compression_ratio': 2.0,
                'eq_preset': 'balanced',
                'stereo_width': 0.8,
                'reverb_amount': 0.3
            },
            last_updated=datetime.now(),
            confidence_score=0.8
        )
        
        # Instagram Profile
        instagram_profile = PlatformProfile(
            platform_name='instagram',
            audio_preferences={
                'tempo_range': (100, 140),
                'energy_level': (0.5, 0.8),
                'bass_emphasis': 0.6,
                'high_frequency_clarity': 0.8,
                'dynamic_range': (0.5, 0.9),
                'vocal_prominence': 0.7,
                'music_to_voice_ratio': 0.35,
                'silence_tolerance': 0.5,
                'effect_density': 0.5,
                'volume_consistency': 0.85
            },
            engagement_patterns={
                'hook_timing': 5.0,
                'peak_energy_position': 0.35,
                'tempo_changes': 1.5,
                'beat_drop_effectiveness': 0.7,
                'vocal_variation': 0.6
            },
            algorithm_weights={
                'audio_quality': 0.35,
                'engagement_correlation': 0.35,
                'trend_alignment': 0.25,
                'user_interaction': 0.55,
                'completion_rate': 0.65
            },
            trending_characteristics={
                'trending_tempo': 125,
                'popular_effects': ['impact', 'musical', 'emphasis'],
                'preferred_genres': ['pop', 'indie', 'lifestyle'],
                'viral_audio_duration': (30, 60),
                'remix_popularity': 0.6
            },
            user_demographics={
                'primary_age': (18, 30),
                'listening_environment': 'mobile',
                'attention_span': 30,
                'audio_device': 'earbuds',
                'volume_preference': 0.65
            },
            optimal_parameters={
                'master_volume': 0.75,
                'compression_ratio': 2.5,
                'eq_preset': 'modern',
                'stereo_width': 0.7,
                'reverb_amount': 0.25
            },
            last_updated=datetime.now(),
            confidence_score=0.8
        )
        
        self.platform_profiles = {
            'tiktok': tiktok_profile,
            'youtube': youtube_profile,
            'instagram': instagram_profile
        }
    
    def get_platform_preferences(self, platform: str) -> Optional[PlatformProfile]:
        """Get audio preferences for a specific platform"""
        return self.platform_profiles.get(platform.lower())
    
    def analyze_audio_for_platform(self, audio_features: Dict[str, Any], 
                                 platform: str) -> Dict[str, Any]:
        """Analyze audio compatibility with platform preferences"""
        profile = self.get_platform_preferences(platform)
        if not profile:
            logger.warning(f"Unknown platform: {platform}")
            return {'compatibility_score': 0.5, 'recommendations': ['Unknown platform']}
        
        compatibility_scores = {}
        recommendations = []
        
        # Analyze each preference category
        prefs = profile.audio_preferences
        
        # Tempo analysis
        audio_tempo = audio_features.get('tempo', 120)
        tempo_min, tempo_max = prefs['tempo_range']
        if tempo_min <= audio_tempo <= tempo_max:
            compatibility_scores['tempo'] = 1.0
        else:
            distance = min(abs(audio_tempo - tempo_min), abs(audio_tempo - tempo_max))
            compatibility_scores['tempo'] = max(0.0, 1.0 - distance / 50.0)
            if audio_tempo < tempo_min:
                recommendations.append(f"Increase tempo to {tempo_min}-{tempo_max} BPM for {platform}")
            else:
                recommendations.append(f"Decrease tempo to {tempo_min}-{tempo_max} BPM for {platform}")
        
        # Energy analysis
        audio_energy = audio_features.get('energy', 0.5)
        energy_min, energy_max = prefs['energy_level']
        if energy_min <= audio_energy <= energy_max:
            compatibility_scores['energy'] = 1.0
        else:
            if audio_energy < energy_min:
                compatibility_scores['energy'] = audio_energy / energy_min
                recommendations.append(f"Increase energy level for {platform}")
            else:
                compatibility_scores['energy'] = energy_max / audio_energy
                recommendations.append(f"Reduce energy level for {platform}")
        
        # Dynamic range analysis
        audio_dynamic_range = audio_features.get('dynamic_range', 0.6)
        dr_min, dr_max = prefs['dynamic_range']
        if dr_min <= audio_dynamic_range <= dr_max:
            compatibility_scores['dynamic_range'] = 1.0
        else:
            compatibility_scores['dynamic_range'] = max(0.0, 1.0 - abs(audio_dynamic_range - (dr_min + dr_max) / 2) / 0.5)
            recommendations.append(f"Adjust dynamic range to {dr_min}-{dr_max} for {platform}")
        
        # Vocal prominence analysis
        audio_vocal_prominence = audio_features.get('vocal_prominence', 0.5)
        target_vocal = prefs['vocal_prominence']
        vocal_diff = abs(audio_vocal_prominence - target_vocal)
        compatibility_scores['vocal_prominence'] = max(0.0, 1.0 - vocal_diff)
        if vocal_diff > 0.2:
            if audio_vocal_prominence < target_vocal:
                recommendations.append(f"Increase vocal prominence for {platform}")
            else:
                recommendations.append(f"Reduce vocal prominence for {platform}")
        
        # Calculate overall compatibility
        overall_score = np.mean(list(compatibility_scores.values()))
        
        # Platform-specific recommendations
        if platform == 'tiktok':
            recommendations.extend([
                "Use punchy, high-energy audio for TikTok",
                "Consider trending sounds and effects",
                "Keep audio dynamic and engaging"
            ])
        elif platform == 'youtube':
            recommendations.extend([
                "Prioritize audio clarity for YouTube",
                "Balance music and voice levels",
                "Consider longer-form audio content"
            ])
        elif platform == 'instagram':
            recommendations.extend([
                "Create visually-complementary audio for Instagram",
                "Use moderate energy levels",
                "Consider aesthetic audio choices"
            ])
        
        return {
            'compatibility_score': overall_score,
            'category_scores': compatibility_scores,
            'recommendations': recommendations,
            'platform_profile': profile.platform_name,
            'confidence': profile.confidence_score
        }
    
    def generate_optimization_strategy(self, audio_features: Dict[str, Any], 
                                     target_platform: str) -> List[AudioOptimization]:
        """Generate optimization strategy for target platform"""
        profile = self.get_platform_preferences(target_platform)
        if not profile:
            return []
        
        optimizations = []
        prefs = profile.audio_preferences
        
        # Tempo optimization
        current_tempo = audio_features.get('tempo', 120)
        target_tempo_min, target_tempo_max = prefs['tempo_range']
        target_tempo = (target_tempo_min + target_tempo_max) / 2
        
        if not (target_tempo_min <= current_tempo <= target_tempo_max):
            optimization = AudioOptimization(
                platform=target_platform,
                optimization_type='tempo',
                current_value=current_tempo,
                recommended_value=target_tempo,
                impact_prediction=0.8,
                confidence=0.9,
                reasoning=f"Tempo should be {target_tempo_min}-{target_tempo_max} BPM for {target_platform}",
                implementation_priority='high'
            )
            optimizations.append(optimization)
        
        # Energy optimization
        current_energy = audio_features.get('energy', 0.5)
        target_energy_min, target_energy_max = prefs['energy_level']
        target_energy = (target_energy_min + target_energy_max) / 2
        
        if not (target_energy_min <= current_energy <= target_energy_max):
            optimization = AudioOptimization(
                platform=target_platform,
                optimization_type='energy',
                current_value=current_energy,
                recommended_value=target_energy,
                impact_prediction=0.7,
                confidence=0.85,
                reasoning=f"Energy level should be {target_energy_min}-{target_energy_max} for {target_platform}",
                implementation_priority='high'
            )
            optimizations.append(optimization)
        
        # Vocal prominence optimization
        current_vocal = audio_features.get('vocal_prominence', 0.5)
        target_vocal = prefs['vocal_prominence']
        
        if abs(current_vocal - target_vocal) > 0.15:
            optimization = AudioOptimization(
                platform=target_platform,
                optimization_type='vocal_prominence',
                current_value=current_vocal,
                recommended_value=target_vocal,
                impact_prediction=0.6,
                confidence=0.8,
                reasoning=f"Vocal prominence should be {target_vocal} for {target_platform}",
                implementation_priority='medium'
            )
            optimizations.append(optimization)
        
        # Bass emphasis optimization
        current_bass = audio_features.get('bass_emphasis', 0.5)
        target_bass = prefs['bass_emphasis']
        
        if abs(current_bass - target_bass) > 0.2:
            optimization = AudioOptimization(
                platform=target_platform,
                optimization_type='bass_emphasis',
                current_value=current_bass,
                recommended_value=target_bass,
                impact_prediction=0.5,
                confidence=0.75,
                reasoning=f"Bass emphasis should be {target_bass} for {target_platform}",
                implementation_priority='medium'
            )
            optimizations.append(optimization)
        
        return optimizations
    
    def update_platform_profile(self, platform: str, performance_data: Dict[str, Any]) -> None:
        """Update platform profile based on performance feedback"""
        if platform not in self.platform_profiles:
            logger.warning(f"Cannot update unknown platform: {platform}")
            return
        
        profile = self.platform_profiles[platform]
        
        # Store performance data
        if platform not in self.performance_history:
            self.performance_history[platform] = []
        
        performance_entry = {
            'timestamp': datetime.now(),
            'data': performance_data
        }
        self.performance_history[platform].append(performance_entry)
        
        # Update preferences based on performance
        engagement_rate = performance_data.get('engagement_rate', 0.5)
        audio_features = performance_data.get('audio_features', {})
        
        # Adaptive learning - adjust preferences toward successful audio characteristics
        if engagement_rate > 0.7:  # High engagement
            learning_rate = 0.1
            
            # Update tempo preferences
            if 'tempo' in audio_features:
                successful_tempo = audio_features['tempo']
                current_range = profile.audio_preferences['tempo_range']
                new_min = current_range[0] * (1 - learning_rate) + successful_tempo * learning_rate * 0.9
                new_max = current_range[1] * (1 - learning_rate) + successful_tempo * learning_rate * 1.1
                profile.audio_preferences['tempo_range'] = (new_min, new_max)
            
            # Update energy preferences
            if 'energy' in audio_features:
                successful_energy = audio_features['energy']
                current_range = profile.audio_preferences['energy_level']
                new_min = current_range[0] * (1 - learning_rate) + successful_energy * learning_rate * 0.9
                new_max = current_range[1] * (1 - learning_rate) + successful_energy * learning_rate * 1.1
                profile.audio_preferences['energy_level'] = (max(0.0, new_min), min(1.0, new_max))
        
        # Update confidence score
        data_points = len(self.performance_history[platform])
        profile.confidence_score = min(1.0, 0.5 + (data_points * 0.05))
        profile.last_updated = datetime.now()
    
    def compare_platforms(self, audio_features: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Compare audio compatibility across all platforms"""
        comparisons = {}
        
        for platform in self.platform_profiles.keys():
            analysis = self.analyze_audio_for_platform(audio_features, platform)
            comparisons[platform] = analysis
        
        # Rank platforms by compatibility
        ranked_platforms = sorted(
            comparisons.items(),
            key=lambda x: x[1]['compatibility_score'],
            reverse=True
        )
        
        return {
            'comparisons': comparisons,
            'best_platform': ranked_platforms[0][0] if ranked_platforms else None,
            'worst_platform': ranked_platforms[-1][0] if ranked_platforms else None,
            'ranking': [platform for platform, _ in ranked_platforms]
        }
    
    def get_trending_audio_characteristics(self, platform: str) -> Dict[str, Any]:
        """Get current trending audio characteristics for platform"""
        profile = self.get_platform_preferences(platform)
        if not profile:
            return {}
        
        return profile.trending_characteristics
    
    def save_profiles(self, file_path: str) -> None:
        """Save platform profiles to file"""
        try:
            profiles_data = {}
            for platform, profile in self.platform_profiles.items():
                profiles_data[platform] = {
                    'platform_name': profile.platform_name,
                    'audio_preferences': profile.audio_preferences,
                    'engagement_patterns': profile.engagement_patterns,
                    'algorithm_weights': profile.algorithm_weights,
                    'trending_characteristics': profile.trending_characteristics,
                    'user_demographics': profile.user_demographics,
                    'optimal_parameters': profile.optimal_parameters,
                    'last_updated': profile.last_updated.isoformat(),
                    'confidence_score': profile.confidence_score
                }
            
            with open(file_path, 'w') as f:
                json.dump(profiles_data, f, indent=2)
            
            logger.info(f"Platform profiles saved to {file_path}")
            
        except Exception as e:
            logger.error(f"Error saving platform profiles: {e}")
    
    def load_profiles(self, file_path: str) -> None:
        """Load platform profiles from file"""
        try:
            with open(file_path, 'r') as f:
                profiles_data = json.load(f)
            
            for platform, data in profiles_data.items():
                profile = PlatformProfile(
                    platform_name=data['platform_name'],
                    audio_preferences=data['audio_preferences'],
                    engagement_patterns=data['engagement_patterns'],
                    algorithm_weights=data['algorithm_weights'],
                    trending_characteristics=data['trending_characteristics'],
                    user_demographics=data['user_demographics'],
                    optimal_parameters=data['optimal_parameters'],
                    last_updated=datetime.fromisoformat(data['last_updated']),
                    confidence_score=data['confidence_score']
                )
                self.platform_profiles[platform] = profile
            
            logger.info(f"Platform profiles loaded from {file_path}")
            
        except Exception as e:
            logger.error(f"Error loading platform profiles: {e}")
    
    def save_model(self, model_path: str) -> None:
        """Save the platform learning model"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Platform learning model saved to {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """Load the platform learning model"""
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        logger.info(f"Platform learning model loaded from {model_path}")