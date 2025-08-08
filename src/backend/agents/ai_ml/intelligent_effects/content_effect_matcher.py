"""
Content Effect Matcher
=====================

Matches video effects to content types using machine learning.
Learns which effects work best for different types of content.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
from collections import defaultdict
import json
import logging
from dataclasses import dataclass
from enum import Enum

from .effect_engagement_mapper import EffectType, EffectApplication, EngagementMetrics

logger = logging.getLogger(__name__)


class ContentType(Enum):
    """Types of video content"""
    GAMING = "gaming"
    VLOG = "vlog"
    TUTORIAL = "tutorial"
    MUSIC = "music"
    COMEDY = "comedy"
    EDUCATIONAL = "educational"
    REVIEW = "review"
    UNBOXING = "unboxing"
    COOKING = "cooking"
    TRAVEL = "travel"
    FITNESS = "fitness"
    BEAUTY = "beauty"
    FASHION = "fashion"
    TECH = "tech"
    NEWS = "news"
    SPORTS = "sports"
    ANIMATION = "animation"
    DOCUMENTARY = "documentary"
    LIFESTYLE = "lifestyle"
    OTHER = "other"


@dataclass
class ContentProfile:
    """Profile for specific content type"""
    content_type: ContentType
    optimal_effects: List[EffectType]
    avoided_effects: List[EffectType]
    intensity_preferences: Dict[EffectType, Tuple[float, float]]
    timing_patterns: Dict[str, Any]
    audience_expectations: Dict[str, Any]
    success_factors: Dict[str, float]


class ContentEffectModel(nn.Module):
    """Neural network for content-effect matching"""
    
    def __init__(self, content_types: int = 20, effect_types: int = 20, 
                 embedding_dim: int = 32, hidden_dim: int = 64):
        super().__init__()
        
        self.content_embedding = nn.Embedding(content_types, embedding_dim)
        self.effect_embedding = nn.Embedding(effect_types, embedding_dim)
        
        # Content feature encoder
        self.content_encoder = nn.Sequential(
            nn.Linear(embedding_dim + 16, hidden_dim),  # +16 for content features
            nn.ReLU(),
            nn.Dropout(0.3)
        )
        
        # Effect compatibility predictor
        self.compatibility_predictor = nn.Sequential(
            nn.Linear(hidden_dim + embedding_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1),
            nn.Sigmoid()
        )
        
        # Parameter optimizer
        self.parameter_optimizer = nn.Sequential(
            nn.Linear(hidden_dim + embedding_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 3)  # intensity, start_time, duration
        )
        
    def forward(self, content_id, effect_id, content_features):
        content_emb = self.content_embedding(content_id)
        effect_emb = self.effect_embedding(effect_id)
        
        # Combine content embedding with features
        content_input = torch.cat([content_emb, content_features], dim=-1)
        content_encoded = self.content_encoder(content_input)
        
        # Predict compatibility
        compatibility_input = torch.cat([content_encoded, effect_emb], dim=-1)
        compatibility = self.compatibility_predictor(compatibility_input)
        
        # Optimize parameters
        parameters = self.parameter_optimizer(compatibility_input)
        
        return compatibility, parameters


class ContentEffectMatcher:
    """Matches effects to content types using ML"""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize content effect matcher.
        
        Args:
            model_path: Path to pre-trained model
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = ContentEffectModel().to(self.device)
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
        
        # Content profiles
        self.content_profiles = self._initialize_content_profiles()
        
        # Performance tracking
        self.content_performance = defaultdict(lambda: defaultdict(list))
        self.effect_success_rates = defaultdict(lambda: defaultdict(float))
        
        # Mappings
        self.content_to_id = {content.value: i for i, content in enumerate(ContentType)}
        self.effect_to_id = {effect.value: i for i, effect in enumerate(EffectType)}
        
        if model_path:
            self.load_model(model_path)
            
        logger.info("Content effect matcher initialized")
    
    def _initialize_content_profiles(self) -> Dict[str, ContentProfile]:
        """Initialize content type profiles"""
        profiles = {}
        
        # Gaming Content
        profiles[ContentType.GAMING.value] = ContentProfile(
            content_type=ContentType.GAMING,
            optimal_effects=[
                EffectType.COLOR_FILTER, EffectType.CONTRAST, EffectType.SATURATION,
                EffectType.SPEED_UP, EffectType.SLOW_MOTION, EffectType.ZOOM
            ],
            avoided_effects=[EffectType.BLUR, EffectType.VIGNETTE],
            intensity_preferences={
                EffectType.COLOR_FILTER: (0.6, 0.8),
                EffectType.CONTRAST: (0.7, 0.9),
                EffectType.SATURATION: (0.5, 0.7)
            },
            timing_patterns={
                'highlight_moments': True,
                'action_sync': True,
                'buildup_effects': True
            },
            audience_expectations={
                'high_energy': True,
                'visual_clarity': True,
                'fast_paced': True
            },
            success_factors={
                'retention': 0.8,
                'engagement': 0.9,
                'shareability': 0.7
            }
        )
        
        # Vlog Content
        profiles[ContentType.VLOG.value] = ContentProfile(
            content_type=ContentType.VLOG,
            optimal_effects=[
                EffectType.BRIGHTNESS, EffectType.SATURATION, EffectType.VIGNETTE,
                EffectType.TEXT, EffectType.OVERLAY
            ],
            avoided_effects=[EffectType.SHAKE, EffectType.REVERSE, EffectType.MIRROR],
            intensity_preferences={
                EffectType.BRIGHTNESS: (0.4, 0.6),
                EffectType.SATURATION: (0.5, 0.7),
                EffectType.VIGNETTE: (0.3, 0.5)
            },
            timing_patterns={
                'natural_flow': True,
                'mood_enhancement': True,
                'storytelling_support': True
            },
            audience_expectations={
                'authenticity': True,
                'personal_connection': True,
                'aesthetic_quality': True
            },
            success_factors={
                'watch_time': 0.9,
                'personal_engagement': 0.8,
                'relatability': 0.9
            }
        )
        
        # Tutorial Content
        profiles[ContentType.TUTORIAL.value] = ContentProfile(
            content_type=ContentType.TUTORIAL,
            optimal_effects=[
                EffectType.BRIGHTNESS, EffectType.CONTRAST, EffectType.CROP,
                EffectType.TEXT, EffectType.ZOOM
            ],
            avoided_effects=[EffectType.COLOR_FILTER, EffectType.SHAKE, EffectType.MIRROR],
            intensity_preferences={
                EffectType.BRIGHTNESS: (0.5, 0.7),
                EffectType.CONTRAST: (0.6, 0.8),
                EffectType.ZOOM: (0.3, 0.6)
            },
            timing_patterns={
                'step_highlighting': True,
                'clarity_focus': True,
                'progression_markers': True
            },
            audience_expectations={
                'clarity': True,
                'educational_value': True,
                'step_by_step': True
            },
            success_factors={
                'completion_rate': 0.9,
                'educational_engagement': 0.8,
                'practical_value': 0.9
            }
        )
        
        # Music Content
        profiles[ContentType.MUSIC.value] = ContentProfile(
            content_type=ContentType.MUSIC,
            optimal_effects=[
                EffectType.COLOR_FILTER, EffectType.SATURATION, EffectType.TRANSITION,
                EffectType.SPEED_UP, EffectType.REVERSE, EffectType.MIRROR
            ],
            avoided_effects=[EffectType.CROP, EffectType.TEXT],
            intensity_preferences={
                EffectType.COLOR_FILTER: (0.7, 0.9),
                EffectType.SATURATION: (0.6, 0.8),
                EffectType.TRANSITION: (0.8, 1.0)
            },
            timing_patterns={
                'beat_sync': True,
                'rhythm_matching': True,
                'mood_amplification': True
            },
            audience_expectations={
                'visual_rhythm': True,
                'aesthetic_appeal': True,
                'mood_enhancement': True
            },
            success_factors={
                'replay_rate': 0.9,
                'viral_potential': 0.8,
                'audio_visual_sync': 0.9
            }
        )
        
        # Comedy Content
        profiles[ContentType.COMEDY.value] = ContentProfile(
            content_type=ContentType.COMEDY,
            optimal_effects=[
                EffectType.SPEED_UP, EffectType.REVERSE, EffectType.ZOOM,
                EffectType.SHAKE, EffectType.MIRROR, EffectType.TRANSITION
            ],
            avoided_effects=[EffectType.VIGNETTE, EffectType.BLUR],
            intensity_preferences={
                EffectType.SPEED_UP: (0.6, 0.9),
                EffectType.ZOOM: (0.5, 0.8),
                EffectType.SHAKE: (0.4, 0.7)
            },
            timing_patterns={
                'punchline_emphasis': True,
                'comedic_timing': True,
                'surprise_elements': True
            },
            audience_expectations={
                'entertainment': True,
                'surprise_factor': True,
                'shareability': True
            },
            success_factors={
                'engagement_rate': 0.9,
                'share_rate': 0.8,
                'replay_rate': 0.7
            }
        )
        
        return profiles
    
    def analyze_content_compatibility(self, content_type: str,
                                    effects: List[EffectType]) -> Dict[str, Any]:
        """Analyze compatibility between content type and effects"""
        content_key = content_type.lower()
        profile = self.content_profiles.get(content_key)
        
        if not profile:
            logger.warning(f"Unknown content type: {content_type}")
            return self._get_default_compatibility(effects)
        
        compatibility_analysis = {
            'content_type': content_type,
            'effect_rankings': [],
            'optimal_combinations': [],
            'timing_recommendations': {},
            'intensity_optimization': {},
            'success_prediction': {}
        }
        
        # Analyze each effect
        for effect in effects:
            compatibility_score = self._calculate_compatibility_score(effect, profile)
            optimal_params = self._get_optimal_parameters(effect, profile)
            success_prediction = self._predict_success(effect, profile)
            
            compatibility_analysis['effect_rankings'].append({
                'effect': effect,
                'compatibility_score': compatibility_score,
                'optimal_parameters': optimal_params,
                'success_prediction': success_prediction,
                'reasoning': self._get_compatibility_reasoning(effect, profile)
            })
        
        # Sort by compatibility
        compatibility_analysis['effect_rankings'].sort(
            key=lambda x: x['compatibility_score'], reverse=True
        )
        
        # Generate optimal combinations
        compatibility_analysis['optimal_combinations'] = \
            self._generate_effect_combinations(profile, effects)
        
        # Timing and intensity recommendations
        compatibility_analysis['timing_recommendations'] = \
            self._get_timing_recommendations(profile)
        compatibility_analysis['intensity_optimization'] = \
            self._get_intensity_optimization(profile)
        
        return compatibility_analysis
    
    def _calculate_compatibility_score(self, effect: EffectType,
                                     profile: ContentProfile) -> float:
        """Calculate compatibility score between effect and content"""
        base_score = 0.5
        
        if effect in profile.optimal_effects:
            base_score = 0.9
        elif effect in profile.avoided_effects:
            base_score = 0.2
        
        # Adjust based on historical performance
        historical_data = self.content_performance[profile.content_type.value].get(
            effect.value, []
        )
        
        if historical_data:
            avg_performance = np.mean([
                entry['engagement_metrics'].viral_score 
                for entry in historical_data
            ])
            # Weighted average with historical data
            base_score = 0.7 * base_score + 0.3 * avg_performance
        
        return base_score
    
    def _get_optimal_parameters(self, effect: EffectType,
                              profile: ContentProfile) -> Dict[str, Any]:
        """Get optimal parameters for effect and content type"""
        params = {}
        
        # Intensity from profile
        if effect in profile.intensity_preferences:
            intensity_range = profile.intensity_preferences[effect]
            params['intensity'] = np.mean(intensity_range)
            params['intensity_range'] = intensity_range
        else:
            params['intensity'] = 0.6
            params['intensity_range'] = (0.4, 0.8)
        
        # Timing based on content patterns
        if profile.timing_patterns.get('highlight_moments'):
            params['timing_strategy'] = 'highlight_based'
            params['suggested_timing'] = 'peak_moments'
        elif profile.timing_patterns.get('natural_flow'):
            params['timing_strategy'] = 'flow_based'
            params['suggested_timing'] = 'smooth_transitions'
        else:
            params['timing_strategy'] = 'balanced'
            params['suggested_timing'] = 'strategic_placement'
        
        # Duration based on content type
        if profile.audience_expectations.get('fast_paced'):
            params['duration'] = (2.0, 5.0)
        elif profile.audience_expectations.get('educational_value'):
            params['duration'] = (5.0, 15.0)
        else:
            params['duration'] = (3.0, 10.0)
        
        return params
    
    def _predict_success(self, effect: EffectType,
                        profile: ContentProfile) -> Dict[str, float]:
        """Predict success metrics for effect and content combination"""
        # Base predictions from profile success factors
        success_factors = profile.success_factors
        
        # Adjust based on effect compatibility
        compatibility = self._calculate_compatibility_score(effect, profile)
        
        predictions = {}
        for factor, base_value in success_factors.items():
            # Apply compatibility modifier
            predicted_value = base_value * (0.5 + 0.5 * compatibility)
            predictions[factor] = min(1.0, predicted_value)
        
        # Overall success score
        predictions['overall_success'] = np.mean(list(predictions.values()))
        
        return predictions
    
    def _get_compatibility_reasoning(self, effect: EffectType,
                                   profile: ContentProfile) -> List[str]:
        """Get reasoning for compatibility score"""
        reasoning = []
        
        if effect in profile.optimal_effects:
            reasoning.append(f"Highly recommended for {profile.content_type.value} content")
        elif effect in profile.avoided_effects:
            reasoning.append(f"Not recommended for {profile.content_type.value} content")
        
        # Audience expectations
        if profile.audience_expectations.get('high_energy') and \
           effect in [EffectType.SPEED_UP, EffectType.SHAKE, EffectType.ZOOM]:
            reasoning.append("Matches high-energy audience expectations")
        
        if profile.audience_expectations.get('clarity') and \
           effect in [EffectType.BRIGHTNESS, EffectType.CONTRAST]:
            reasoning.append("Enhances content clarity")
        
        if profile.audience_expectations.get('aesthetic_appeal') and \
           effect in [EffectType.COLOR_FILTER, EffectType.SATURATION, EffectType.VIGNETTE]:
            reasoning.append("Improves aesthetic appeal")
        
        return reasoning
    
    def _generate_effect_combinations(self, profile: ContentProfile,
                                    available_effects: List[EffectType]) -> List[Dict[str, Any]]:
        """Generate optimal effect combinations"""
        combinations = []
        
        # Single best effects
        for effect in profile.optimal_effects[:3]:
            if effect in available_effects:
                combinations.append({
                    'effects': [effect],
                    'type': 'single_effect',
                    'compatibility_score': self._calculate_compatibility_score(effect, profile),
                    'description': f"Single {effect.value} effect optimized for {profile.content_type.value}"
                })
        
        # Two-effect combinations
        optimal_effects = [e for e in profile.optimal_effects if e in available_effects]
        for i, effect1 in enumerate(optimal_effects[:3]):
            for effect2 in optimal_effects[i+1:4]:
                if self._effects_are_compatible(effect1, effect2):
                    combo_score = (
                        self._calculate_compatibility_score(effect1, profile) +
                        self._calculate_compatibility_score(effect2, profile)
                    ) / 2
                    
                    combinations.append({
                        'effects': [effect1, effect2],
                        'type': 'dual_effect',
                        'compatibility_score': combo_score,
                        'description': f"Combined {effect1.value} and {effect2.value} effects"
                    })
        
        # Sort by compatibility score
        combinations.sort(key=lambda x: x['compatibility_score'], reverse=True)
        return combinations[:5]  # Top 5 combinations
    
    def _effects_are_compatible(self, effect1: EffectType, effect2: EffectType) -> bool:
        """Check if two effects are compatible"""
        incompatible_pairs = [
            (EffectType.BLUR, EffectType.SHARPEN),
            (EffectType.SPEED_UP, EffectType.SLOW_MOTION),
            (EffectType.BRIGHTNESS, EffectType.CONTRAST),  # Can conflict
        ]
        
        return (effect1, effect2) not in incompatible_pairs and \
               (effect2, effect1) not in incompatible_pairs
    
    def _get_timing_recommendations(self, profile: ContentProfile) -> Dict[str, Any]:
        """Get timing recommendations for content type"""
        recommendations = {}
        
        if profile.timing_patterns.get('highlight_moments'):
            recommendations['strategy'] = 'peak_moment_targeting'
            recommendations['effect_placement'] = 'climax_points'
            recommendations['duration_strategy'] = 'short_bursts'
        
        elif profile.timing_patterns.get('natural_flow'):
            recommendations['strategy'] = 'smooth_integration'
            recommendations['effect_placement'] = 'seamless_transitions'
            recommendations['duration_strategy'] = 'extended_application'
        
        elif profile.timing_patterns.get('beat_sync'):
            recommendations['strategy'] = 'rhythm_synchronization'
            recommendations['effect_placement'] = 'beat_alignment'
            recommendations['duration_strategy'] = 'musical_phrases'
        
        else:
            recommendations['strategy'] = 'balanced_distribution'
            recommendations['effect_placement'] = 'strategic_intervals'
            recommendations['duration_strategy'] = 'moderate_application'
        
        return recommendations
    
    def _get_intensity_optimization(self, profile: ContentProfile) -> Dict[str, Any]:
        """Get intensity optimization recommendations"""
        optimization = {}
        
        if profile.audience_expectations.get('high_energy'):
            optimization['base_intensity'] = 0.8
            optimization['variation_range'] = 0.3
            optimization['strategy'] = 'bold_application'
        
        elif profile.audience_expectations.get('clarity'):
            optimization['base_intensity'] = 0.6
            optimization['variation_range'] = 0.2
            optimization['strategy'] = 'subtle_enhancement'
        
        elif profile.audience_expectations.get('aesthetic_appeal'):
            optimization['base_intensity'] = 0.7
            optimization['variation_range'] = 0.25
            optimization['strategy'] = 'artistic_balance'
        
        else:
            optimization['base_intensity'] = 0.65
            optimization['variation_range'] = 0.25
            optimization['strategy'] = 'adaptive_intensity'
        
        return optimization
    
    def _get_default_compatibility(self, effects: List[EffectType]) -> Dict[str, Any]:
        """Get default compatibility for unknown content types"""
        return {
            'content_type': 'unknown',
            'effect_rankings': [
                {
                    'effect': effect,
                    'compatibility_score': 0.5,
                    'optimal_parameters': {'intensity': 0.6},
                    'success_prediction': {'overall_success': 0.5}
                }
                for effect in effects
            ],
            'optimal_combinations': [],
            'confidence': 0.3
        }
    
    def learn_content_performance(self, content_type: str, effect: EffectApplication,
                                metrics: EngagementMetrics):
        """Learn from content-specific performance"""
        content_key = content_type.lower()
        
        # Store performance data
        self.content_performance[content_key][effect.effect_type.value].append({
            'effect_application': effect,
            'engagement_metrics': metrics,
            'timestamp': np.datetime64('now')
        })
        
        # Update success rates
        self.effect_success_rates[content_key][effect.effect_type.value] = \
            np.mean([
                entry['engagement_metrics'].viral_score 
                for entry in self.content_performance[content_key][effect.effect_type.value]
            ])
        
        logger.info(f"Updated content performance for {content_type} - {effect.effect_type}")
    
    def get_content_insights(self, content_type: str) -> Dict[str, Any]:
        """Get insights for specific content type"""
        content_key = content_type.lower()
        profile = self.content_profiles.get(content_key)
        performance_data = self.content_performance[content_key]
        
        insights = {
            'content_type': content_type,
            'profile_summary': {},
            'performance_analysis': {},
            'recommendations': {},
            'trends': {}
        }
        
        if profile:
            insights['profile_summary'] = {
                'optimal_effects': [e.value for e in profile.optimal_effects],
                'avoided_effects': [e.value for e in profile.avoided_effects],
                'audience_expectations': profile.audience_expectations,
                'success_factors': profile.success_factors
            }
        
        # Performance analysis
        if performance_data:
            best_effects = sorted(
                self.effect_success_rates[content_key].items(),
                key=lambda x: x[1], reverse=True
            )[:5]
            
            insights['performance_analysis'] = {
                'best_performing_effects': best_effects,
                'total_data_points': sum(len(data) for data in performance_data.values()),
                'avg_success_rate': np.mean(list(self.effect_success_rates[content_key].values()))
            }
        
        return insights