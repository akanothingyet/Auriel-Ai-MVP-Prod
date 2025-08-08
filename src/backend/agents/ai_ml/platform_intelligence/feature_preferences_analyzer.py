"""
Feature Preferences Analyzer
============================

Analyzes and learns platform-specific feature preferences to optimize content
for maximum engagement and platform algorithm compatibility.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import logging
from collections import defaultdict

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from .algorithm_understanding import Platform
from .audience_behavior_analyzer import AudienceSegment, ContentCategory

logger = logging.getLogger(__name__)


class FeatureType(Enum):
    """Types of content features."""
    VISUAL = "visual"
    AUDIO = "audio"
    TEXTUAL = "textual"
    INTERACTIVE = "interactive"
    TECHNICAL = "technical"
    STRUCTURAL = "structural"
    BEHAVIORAL = "behavioral"


@dataclass
class FeaturePreference:
    """Preference for a specific feature."""
    feature_name: str
    feature_type: FeatureType
    platform: Platform
    importance_score: float
    optimal_value: float
    acceptable_range: Tuple[float, float]
    impact_on_engagement: float
    algorithm_weight: float
    audience_preference: Dict[AudienceSegment, float]
    content_type_relevance: Dict[ContentCategory, float]
    trend_direction: str  # 'increasing', 'decreasing', 'stable'
    confidence_score: float
    sample_size: int
    last_updated: datetime


@dataclass
class FeatureOptimization:
    """Optimization recommendation for a feature."""
    feature_name: str
    current_value: float
    recommended_value: float
    improvement_potential: float
    confidence: float
    reasoning: str
    implementation_difficulty: str
    expected_impact: str
    priority: str


class FeatureImportanceNetwork(nn.Module):
    """Neural network for learning feature importance."""
    
    def __init__(self, feature_dim: int = 512, num_platforms: int = 8):
        super().__init__()
        self.feature_dim = feature_dim
        self.num_platforms = num_platforms
        
        # Feature encoder
        self.feature_encoder = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64)
        )
        
        # Platform-specific importance predictors
        self.platform_importance_predictors = nn.ModuleDict({
            platform.value: nn.Sequential(
                nn.Linear(64, 32),
                nn.ReLU(),
                nn.Linear(32, 16),
                nn.ReLU(),
                nn.Linear(16, 1),
                nn.Sigmoid()
            ) for platform in Platform
        })
        
        # Feature interaction network
        self.feature_interaction = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 8),
            nn.ReLU(),
            nn.Linear(8, 1),
            nn.Sigmoid()
        )
        
        # Optimal value predictor
        self.optimal_value_predictor = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()
        )
        
    def forward(self, features: torch.Tensor, platform: str) -> Dict[str, torch.Tensor]:
        """Forward pass through feature importance network."""
        
        # Encode features
        encoded = self.feature_encoder(features)
        
        # Platform-specific importance
        if platform in self.platform_importance_predictors:
            importance = self.platform_importance_predictors[platform](encoded)
        else:
            # Use default predictor
            importance = self.platform_importance_predictors['tiktok'](encoded)
        
        # Feature interactions
        interaction_score = self.feature_interaction(encoded)
        
        # Optimal value
        optimal_value = self.optimal_value_predictor(encoded)
        
        return {
            'importance_score': importance,
            'interaction_score': interaction_score,
            'optimal_value': optimal_value,
            'encoded_features': encoded
        }


class FeatureCorrelationAnalyzer(nn.Module):
    """Analyzes correlations between features and engagement."""
    
    def __init__(self, feature_dim: int = 512):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Correlation attention mechanism
        self.correlation_attention = nn.MultiheadAttention(
            embed_dim=feature_dim,
            num_heads=8,
            dropout=0.1
        )
        
        # Engagement correlation predictor
        self.engagement_correlator = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Tanh()  # Correlation can be negative
        )
        
        # Feature synergy detector
        self.synergy_detector = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
    def forward(self, features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze feature correlations."""
        
        # Apply attention for correlation analysis
        correlated_features, attention_weights = self.correlation_attention(
            features, features, features
        )
        
        # Flatten for correlation analysis
        flattened = correlated_features.mean(dim=1)
        
        # Predict engagement correlation
        engagement_correlation = self.engagement_correlator(flattened)
        
        # Detect feature synergies
        synergy_score = self.synergy_detector(flattened)
        
        return {
            'engagement_correlation': engagement_correlation,
            'synergy_score': synergy_score,
            'attention_weights': attention_weights,
            'correlated_features': correlated_features
        }


class FeaturePreferencesAnalyzer(BaseModel):
    """Main feature preferences analysis system."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Configuration
        self.feature_dim = config.custom_params.get('feature_dim', 512)
        self.num_platforms = len(Platform)
        
        # Build networks
        self.importance_network = FeatureImportanceNetwork(self.feature_dim, self.num_platforms)
        self.correlation_analyzer = FeatureCorrelationAnalyzer(self.feature_dim)
        
        # Feature preferences storage
        self.feature_preferences: Dict[Tuple[str, Platform], FeaturePreference] = {}
        
        # Feature performance data
        self.feature_performance: Dict[Platform, List[Dict[str, Any]]] = defaultdict(list)
        
        # Feature definitions
        self.feature_definitions = self._initialize_feature_definitions()
        
        # Initialize default preferences
        self._initialize_default_preferences()
        
        # Initialize
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="FeaturePreferencesAnalyzer",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Feature preferences analysis and optimization",
            input_shape=(512,),
            output_dim=128,
            feature_dim=512,
            hidden_dims=[256, 128, 64],
            dropout_rate=0.2,
            custom_params={
                'feature_dim': 512,
                'learning_rate': 1e-4,
                'min_sample_size': 50,
                'confidence_threshold': 0.7
            }
        )
    
    def _initialize_feature_definitions(self) -> Dict[str, Dict[str, Any]]:
        """Initialize feature definitions and metadata."""
        return {
            # Visual features
            'aspect_ratio': {
                'type': FeatureType.VISUAL,
                'description': 'Video aspect ratio (width/height)',
                'min_value': 0.5,
                'max_value': 2.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.5, 0.6),
                    Platform.INSTAGRAM: (0.8, 1.2),
                    Platform.YOUTUBE: (1.7, 1.8)
                }
            },
            'color_saturation': {
                'type': FeatureType.VISUAL,
                'description': 'Average color saturation',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.7, 0.9),
                    Platform.INSTAGRAM: (0.6, 0.8),
                    Platform.YOUTUBE: (0.5, 0.7)
                }
            },
            'brightness': {
                'type': FeatureType.VISUAL,
                'description': 'Average brightness level',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.6, 0.8),
                    Platform.INSTAGRAM: (0.7, 0.9),
                    Platform.YOUTUBE: (0.5, 0.7)
                }
            },
            'contrast': {
                'type': FeatureType.VISUAL,
                'description': 'Visual contrast level',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.7, 0.9),
                    Platform.INSTAGRAM: (0.6, 0.8),
                    Platform.YOUTUBE: (0.5, 0.7)
                }
            },
            'motion_intensity': {
                'type': FeatureType.VISUAL,
                'description': 'Amount of motion/movement',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.6, 0.9),
                    Platform.INSTAGRAM: (0.4, 0.7),
                    Platform.YOUTUBE: (0.3, 0.6)
                }
            },
            'face_prominence': {
                'type': FeatureType.VISUAL,
                'description': 'Prominence of faces in frame',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.7, 0.9),
                    Platform.INSTAGRAM: (0.6, 0.8),
                    Platform.YOUTUBE: (0.4, 0.7)
                }
            },
            
            # Audio features
            'audio_volume': {
                'type': FeatureType.AUDIO,
                'description': 'Average audio volume level',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.7, 0.9),
                    Platform.INSTAGRAM: (0.6, 0.8),
                    Platform.YOUTUBE: (0.5, 0.8)
                }
            },
            'music_synchronization': {
                'type': FeatureType.AUDIO,
                'description': 'Synchronization with music/audio',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.8, 1.0),
                    Platform.INSTAGRAM: (0.6, 0.9),
                    Platform.YOUTUBE: (0.3, 0.7)
                }
            },
            'audio_clarity': {
                'type': FeatureType.AUDIO,
                'description': 'Audio clarity and quality',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.6, 0.8),
                    Platform.INSTAGRAM: (0.7, 0.9),
                    Platform.YOUTUBE: (0.8, 1.0)
                }
            },
            'voice_presence': {
                'type': FeatureType.AUDIO,
                'description': 'Presence and clarity of voice',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.5, 0.8),
                    Platform.INSTAGRAM: (0.4, 0.7),
                    Platform.YOUTUBE: (0.6, 0.9)
                }
            },
            
            # Textual features
            'text_overlay_amount': {
                'type': FeatureType.TEXTUAL,
                'description': 'Amount of text overlay',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.3, 0.7),
                    Platform.INSTAGRAM: (0.2, 0.6),
                    Platform.YOUTUBE: (0.1, 0.4)
                }
            },
            'text_readability': {
                'type': FeatureType.TEXTUAL,
                'description': 'Readability of text elements',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.7, 0.9),
                    Platform.INSTAGRAM: (0.8, 1.0),
                    Platform.YOUTUBE: (0.6, 0.9)
                }
            },
            'caption_engagement': {
                'type': FeatureType.TEXTUAL,
                'description': 'Engagement potential of captions',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.6, 0.9),
                    Platform.INSTAGRAM: (0.7, 1.0),
                    Platform.YOUTUBE: (0.5, 0.8)
                }
            },
            
            # Interactive features
            'call_to_action_strength': {
                'type': FeatureType.INTERACTIVE,
                'description': 'Strength of call-to-action elements',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.5, 0.8),
                    Platform.INSTAGRAM: (0.6, 0.9),
                    Platform.YOUTUBE: (0.4, 0.7)
                }
            },
            'hook_strength': {
                'type': FeatureType.INTERACTIVE,
                'description': 'Strength of opening hook',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.8, 1.0),
                    Platform.INSTAGRAM: (0.7, 0.9),
                    Platform.YOUTUBE: (0.6, 0.8)
                }
            },
            'engagement_triggers': {
                'type': FeatureType.INTERACTIVE,
                'description': 'Number of engagement triggers',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.6, 0.9),
                    Platform.INSTAGRAM: (0.5, 0.8),
                    Platform.YOUTUBE: (0.4, 0.7)
                }
            },
            
            # Technical features
            'video_quality': {
                'type': FeatureType.TECHNICAL,
                'description': 'Overall video quality',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.6, 0.9),
                    Platform.INSTAGRAM: (0.7, 1.0),
                    Platform.YOUTUBE: (0.8, 1.0)
                }
            },
            'compression_efficiency': {
                'type': FeatureType.TECHNICAL,
                'description': 'Compression efficiency',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.7, 0.9),
                    Platform.INSTAGRAM: (0.6, 0.8),
                    Platform.YOUTUBE: (0.5, 0.8)
                }
            },
            'loading_speed': {
                'type': FeatureType.TECHNICAL,
                'description': 'Content loading speed',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.8, 1.0),
                    Platform.INSTAGRAM: (0.7, 0.9),
                    Platform.YOUTUBE: (0.6, 0.9)
                }
            },
            
            # Structural features
            'pacing': {
                'type': FeatureType.STRUCTURAL,
                'description': 'Content pacing and rhythm',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.7, 1.0),
                    Platform.INSTAGRAM: (0.6, 0.9),
                    Platform.YOUTUBE: (0.4, 0.7)
                }
            },
            'story_structure': {
                'type': FeatureType.STRUCTURAL,
                'description': 'Quality of story structure',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.4, 0.7),
                    Platform.INSTAGRAM: (0.6, 0.9),
                    Platform.YOUTUBE: (0.7, 1.0)
                }
            },
            'transition_quality': {
                'type': FeatureType.STRUCTURAL,
                'description': 'Quality of transitions',
                'min_value': 0.0,
                'max_value': 1.0,
                'optimal_ranges': {
                    Platform.TIKTOK: (0.6, 0.9),
                    Platform.INSTAGRAM: (0.7, 1.0),
                    Platform.YOUTUBE: (0.5, 0.8)
                }
            }
        }
    
    def _initialize_default_preferences(self) -> None:
        """Initialize default feature preferences for all platforms."""
        
        for feature_name, feature_def in self.feature_definitions.items():
            for platform in Platform:
                
                # Get optimal range for this platform
                optimal_ranges = feature_def.get('optimal_ranges', {})
                if platform in optimal_ranges:
                    optimal_range = optimal_ranges[platform]
                    optimal_value = (optimal_range[0] + optimal_range[1]) / 2
                    acceptable_range = optimal_range
                else:
                    # Use default range
                    optimal_value = 0.5
                    acceptable_range = (0.3, 0.7)
                
                # Calculate importance based on platform characteristics
                importance_score = self._calculate_default_importance(feature_name, platform)
                
                # Create feature preference
                preference = FeaturePreference(
                    feature_name=feature_name,
                    feature_type=feature_def['type'],
                    platform=platform,
                    importance_score=importance_score,
                    optimal_value=optimal_value,
                    acceptable_range=acceptable_range,
                    impact_on_engagement=importance_score * 0.8,
                    algorithm_weight=importance_score * 0.6,
                    audience_preference=self._calculate_audience_preferences(feature_name, platform),
                    content_type_relevance=self._calculate_content_type_relevance(feature_name),
                    trend_direction='stable',
                    confidence_score=0.6,
                    sample_size=100,
                    last_updated=datetime.now()
                )
                
                self.feature_preferences[(feature_name, platform)] = preference
    
    def _calculate_default_importance(self, feature_name: str, platform: Platform) -> float:
        """Calculate default importance score for a feature on a platform."""
        
        # Platform-specific importance modifiers
        importance_modifiers = {
            Platform.TIKTOK: {
                'visual': 0.9, 'audio': 0.8, 'interactive': 0.9,
                'technical': 0.6, 'structural': 0.7, 'textual': 0.5
            },
            Platform.INSTAGRAM: {
                'visual': 1.0, 'audio': 0.6, 'interactive': 0.8,
                'technical': 0.8, 'structural': 0.7, 'textual': 0.7
            },
            Platform.YOUTUBE: {
                'visual': 0.8, 'audio': 0.9, 'interactive': 0.7,
                'technical': 0.9, 'structural': 0.8, 'textual': 0.6
            },
            Platform.TWITTER: {
                'visual': 0.7, 'audio': 0.5, 'interactive': 0.9,
                'technical': 0.6, 'structural': 0.5, 'textual': 0.8
            }
        }
        
        # Get feature type
        feature_def = self.feature_definitions.get(feature_name, {})
        feature_type = feature_def.get('type', FeatureType.VISUAL)
        
        # Calculate base importance
        base_importance = 0.5
        
        # Apply platform modifier
        if platform in importance_modifiers:
            type_modifier = importance_modifiers[platform].get(feature_type.value, 0.5)
            base_importance *= type_modifier
        
        # Feature-specific adjustments
        feature_adjustments = {
            'hook_strength': 0.9,
            'face_prominence': 0.8,
            'music_synchronization': 0.8,
            'video_quality': 0.7,
            'loading_speed': 0.8,
            'engagement_triggers': 0.9
        }
        
        if feature_name in feature_adjustments:
            base_importance *= feature_adjustments[feature_name]
        
        return min(1.0, max(0.1, base_importance))
    
    def _calculate_audience_preferences(self, feature_name: str, platform: Platform) -> Dict[AudienceSegment, float]:
        """Calculate audience preferences for a feature."""
        
        # Default preferences
        default_preferences = {segment: 0.5 for segment in AudienceSegment}
        
        # Feature-specific audience preferences
        if feature_name == 'music_synchronization':
            default_preferences[AudienceSegment.GEN_Z] = 0.9
            default_preferences[AudienceSegment.MILLENNIALS] = 0.7
            default_preferences[AudienceSegment.TEENS] = 0.95
        elif feature_name == 'face_prominence':
            default_preferences[AudienceSegment.GEN_Z] = 0.8
            default_preferences[AudienceSegment.MILLENNIALS] = 0.6
            default_preferences[AudienceSegment.TEENS] = 0.9
        elif feature_name == 'story_structure':
            default_preferences[AudienceSegment.MILLENNIALS] = 0.8
            default_preferences[AudienceSegment.GEN_X] = 0.9
            default_preferences[AudienceSegment.ADULTS] = 0.8
        elif feature_name == 'video_quality':
            default_preferences[AudienceSegment.MILLENNIALS] = 0.9
            default_preferences[AudienceSegment.GEN_X] = 0.8
            default_preferences[AudienceSegment.ADULTS] = 0.8
        
        return default_preferences
    
    def _calculate_content_type_relevance(self, feature_name: str) -> Dict[ContentCategory, float]:
        """Calculate content type relevance for a feature."""
        
        # Default relevance
        default_relevance = {category: 0.5 for category in ContentCategory}
        
        # Feature-specific content relevance
        if feature_name == 'music_synchronization':
            default_relevance[ContentCategory.MUSIC] = 0.9
            default_relevance[ContentCategory.ENTERTAINMENT] = 0.8
            default_relevance[ContentCategory.LIFESTYLE] = 0.7
        elif feature_name == 'story_structure':
            default_relevance[ContentCategory.EDUCATIONAL] = 0.9
            default_relevance[ContentCategory.NEWS] = 0.8
            default_relevance[ContentCategory.ENTERTAINMENT] = 0.7
        elif feature_name == 'face_prominence':
            default_relevance[ContentCategory.LIFESTYLE] = 0.8
            default_relevance[ContentCategory.FASHION] = 0.9
            default_relevance[ContentCategory.ENTERTAINMENT] = 0.7
        elif feature_name == 'text_overlay_amount':
            default_relevance[ContentCategory.EDUCATIONAL] = 0.8
            default_relevance[ContentCategory.NEWS] = 0.9
            default_relevance[ContentCategory.BUSINESS] = 0.7
        
        return default_relevance
    
    def analyze_feature_preferences(self, content_data: Dict[str, Any], 
                                   platform: Platform,
                                   audience_segment: Optional[AudienceSegment] = None) -> Dict[str, Any]:
        """Analyze feature preferences for given content and platform."""
        
        # Extract feature values from content
        feature_values = self._extract_feature_values(content_data)
        
        # Convert to tensor
        feature_tensor = torch.tensor(list(feature_values.values()), dtype=torch.float32, device=self.device).unsqueeze(0)
        
        # Pad to feature dimension
        if feature_tensor.size(1) < self.feature_dim:
            padding = torch.zeros(1, self.feature_dim - feature_tensor.size(1), device=self.device)
            feature_tensor = torch.cat([feature_tensor, padding], dim=1)
        elif feature_tensor.size(1) > self.feature_dim:
            feature_tensor = feature_tensor[:, :self.feature_dim]
        
        # Analyze with networks
        self.eval()
        with torch.no_grad():
            importance_results = self.importance_network(feature_tensor, platform.value)
            correlation_results = self.correlation_analyzer(feature_tensor.unsqueeze(0))
        
        # Get feature preferences for platform
        platform_preferences = {}
        feature_optimizations = []
        
        for feature_name, current_value in feature_values.items():
            preference_key = (feature_name, platform)
            if preference_key in self.feature_preferences:
                preference = self.feature_preferences[preference_key]
                
                # Calculate optimization
                optimization = self._calculate_feature_optimization(
                    feature_name, current_value, preference, 
                    importance_results, correlation_results
                )
                
                platform_preferences[feature_name] = {
                    'current_value': current_value,
                    'optimal_value': preference.optimal_value,
                    'acceptable_range': preference.acceptable_range,
                    'importance_score': preference.importance_score,
                    'impact_on_engagement': preference.impact_on_engagement,
                    'audience_preference': preference.audience_preference.get(audience_segment, 0.5) if audience_segment else 0.5
                }
                
                feature_optimizations.append(optimization)
        
        # Calculate overall compatibility
        compatibility_score = self._calculate_feature_compatibility(
            feature_values, platform, audience_segment
        )
        
        # Generate insights
        insights = self._generate_feature_insights(
            feature_values, platform, audience_segment, feature_optimizations
        )
        
        return {
            'platform': platform.value,
            'audience_segment': audience_segment.value if audience_segment else None,
            'feature_preferences': platform_preferences,
            'feature_optimizations': [
                {
                    'feature_name': opt.feature_name,
                    'current_value': opt.current_value,
                    'recommended_value': opt.recommended_value,
                    'improvement_potential': opt.improvement_potential,
                    'confidence': opt.confidence,
                    'reasoning': opt.reasoning,
                    'priority': opt.priority
                }
                for opt in feature_optimizations
            ],
            'compatibility_score': compatibility_score,
            'insights': insights,
            'ml_predictions': {
                'importance_score': importance_results['importance_score'].item(),
                'interaction_score': importance_results['interaction_score'].item(),
                'engagement_correlation': correlation_results['engagement_correlation'].item(),
                'synergy_score': correlation_results['synergy_score'].item()
            },
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    def _extract_feature_values(self, content_data: Dict[str, Any]) -> Dict[str, float]:
        """Extract feature values from content data."""
        
        feature_values = {}
        
        for feature_name in self.feature_definitions.keys():
            # Try to get value from content data
            value = content_data.get(feature_name, None)
            
            if value is None:
                # Try alternative names or calculations
                if feature_name == 'aspect_ratio':
                    width = content_data.get('width', 1920)
                    height = content_data.get('height', 1080)
                    value = width / height
                elif feature_name == 'music_synchronization':
                    value = content_data.get('audio_sync_score', 0.5)
                elif feature_name == 'face_prominence':
                    value = content_data.get('face_detection_score', 0.5)
                elif feature_name == 'text_overlay_amount':
                    value = content_data.get('text_density', 0.0)
                elif feature_name == 'hook_strength':
                    value = content_data.get('opening_engagement', 0.5)
                else:
                    # Default value
                    value = 0.5
            
            # Ensure value is in [0, 1] range
            feature_values[feature_name] = max(0.0, min(1.0, float(value)))
        
        return feature_values
    
    def _calculate_feature_optimization(self, feature_name: str, current_value: float,
                                      preference: FeaturePreference,
                                      importance_results: Dict[str, torch.Tensor],
                                      correlation_results: Dict[str, torch.Tensor]) -> FeatureOptimization:
        """Calculate optimization recommendation for a feature."""
        
        # Calculate improvement potential
        optimal_value = preference.optimal_value
        current_distance = abs(current_value - optimal_value)
        max_distance = max(abs(preference.acceptable_range[0] - optimal_value),
                          abs(preference.acceptable_range[1] - optimal_value))
        
        improvement_potential = current_distance / max_distance if max_distance > 0 else 0.0
        
        # Calculate confidence
        confidence = preference.confidence_score * importance_results['importance_score'].item()
        
        # Generate reasoning
        reasoning = self._generate_optimization_reasoning(
            feature_name, current_value, optimal_value, preference
        )
        
        # Determine priority
        priority = self._calculate_optimization_priority(
            improvement_potential, preference.importance_score, confidence
        )
        
        # Implementation difficulty
        difficulty = self._assess_implementation_difficulty(feature_name, current_value, optimal_value)
        
        # Expected impact
        expected_impact = self._calculate_expected_impact(
            improvement_potential, preference.impact_on_engagement
        )
        
        return FeatureOptimization(
            feature_name=feature_name,
            current_value=current_value,
            recommended_value=optimal_value,
            improvement_potential=improvement_potential,
            confidence=confidence,
            reasoning=reasoning,
            implementation_difficulty=difficulty,
            expected_impact=expected_impact,
            priority=priority
        )
    
    def _generate_optimization_reasoning(self, feature_name: str, current_value: float,
                                       optimal_value: float, preference: FeaturePreference) -> str:
        """Generate human-readable reasoning for optimization."""
        
        if abs(current_value - optimal_value) < 0.1:
            return f"{feature_name} is already well-optimized for {preference.platform.value}"
        
        direction = "increase" if optimal_value > current_value else "decrease"
        change_amount = abs(optimal_value - current_value)
        
        reasoning = f"{direction.capitalize()} {feature_name} by {change_amount:.2f} for {preference.platform.value}"
        
        # Add context based on feature type
        if preference.feature_type == FeatureType.VISUAL:
            reasoning += " to improve visual appeal"
        elif preference.feature_type == FeatureType.AUDIO:
            reasoning += " to enhance audio experience"
        elif preference.feature_type == FeatureType.INTERACTIVE:
            reasoning += " to boost engagement"
        elif preference.feature_type == FeatureType.TECHNICAL:
            reasoning += " to improve technical quality"
        
        return reasoning
    
    def _calculate_optimization_priority(self, improvement_potential: float,
                                       importance_score: float, confidence: float) -> str:
        """Calculate optimization priority."""
        
        combined_score = improvement_potential * importance_score * confidence
        
        if combined_score > 0.7:
            return 'high'
        elif combined_score > 0.5:
            return 'medium'
        elif combined_score > 0.3:
            return 'low'
        else:
            return 'minimal'
    
    def _assess_implementation_difficulty(self, feature_name: str, current_value: float,
                                        optimal_value: float) -> str:
        """Assess implementation difficulty for optimization."""
        
        # Difficulty based on feature type
        difficult_features = {
            'story_structure', 'video_quality', 'audio_clarity', 'content_pacing'
        }
        
        moderate_features = {
            'color_saturation', 'brightness', 'contrast', 'text_overlay_amount'
        }
        
        easy_features = {
            'aspect_ratio', 'audio_volume', 'loading_speed', 'compression_efficiency'
        }
        
        if feature_name in difficult_features:
            return 'high'
        elif feature_name in moderate_features:
            return 'medium'
        elif feature_name in easy_features:
            return 'low'
        else:
            # Default based on change magnitude
            change_magnitude = abs(optimal_value - current_value)
            if change_magnitude > 0.5:
                return 'high'
            elif change_magnitude > 0.3:
                return 'medium'
            else:
                return 'low'
    
    def _calculate_expected_impact(self, improvement_potential: float,
                                 impact_on_engagement: float) -> str:
        """Calculate expected impact of optimization."""
        
        combined_impact = improvement_potential * impact_on_engagement
        
        if combined_impact > 0.7:
            return 'high'
        elif combined_impact > 0.5:
            return 'medium'
        elif combined_impact > 0.3:
            return 'low'
        else:
            return 'minimal'
    
    def _calculate_feature_compatibility(self, feature_values: Dict[str, float],
                                       platform: Platform,
                                       audience_segment: Optional[AudienceSegment]) -> float:
        """Calculate overall feature compatibility score."""
        
        compatibility_scores = []
        
        for feature_name, current_value in feature_values.items():
            preference_key = (feature_name, platform)
            if preference_key in self.feature_preferences:
                preference = self.feature_preferences[preference_key]
                
                # Calculate compatibility for this feature
                optimal_value = preference.optimal_value
                acceptable_range = preference.acceptable_range
                
                if acceptable_range[0] <= current_value <= acceptable_range[1]:
                    # Within acceptable range
                    distance_from_optimal = abs(current_value - optimal_value)
                    range_width = acceptable_range[1] - acceptable_range[0]
                    feature_compatibility = 1.0 - (distance_from_optimal / range_width)
                else:
                    # Outside acceptable range
                    if current_value < acceptable_range[0]:
                        distance = acceptable_range[0] - current_value
                    else:
                        distance = current_value - acceptable_range[1]
                    
                    # Penalize being outside range
                    feature_compatibility = max(0.0, 1.0 - distance * 2.0)
                
                # Weight by importance
                weighted_compatibility = feature_compatibility * preference.importance_score
                compatibility_scores.append(weighted_compatibility)
        
        return np.mean(compatibility_scores) if compatibility_scores else 0.5
    
    def _generate_feature_insights(self, feature_values: Dict[str, float],
                                 platform: Platform,
                                 audience_segment: Optional[AudienceSegment],
                                 optimizations: List[FeatureOptimization]) -> List[Dict[str, Any]]:
        """Generate insights about feature preferences."""
        
        insights = []
        
        # High-priority optimization insight
        high_priority_opts = [opt for opt in optimizations if opt.priority == 'high']
        if high_priority_opts:
            insights.append({
                'type': 'optimization_opportunity',
                'title': f'High-priority optimizations for {platform.value}',
                'description': f'Found {len(high_priority_opts)} high-priority feature optimizations',
                'recommendations': [opt.feature_name for opt in high_priority_opts[:3]],
                'impact': 'high'
            })
        
        # Feature type analysis
        feature_type_performance = defaultdict(list)
        for feature_name, value in feature_values.items():
            if feature_name in self.feature_definitions:
                feature_type = self.feature_definitions[feature_name]['type']
                
                # Get optimal value
                preference_key = (feature_name, platform)
                if preference_key in self.feature_preferences:
                    optimal = self.feature_preferences[preference_key].optimal_value
                    performance = 1.0 - abs(value - optimal)
                    feature_type_performance[feature_type].append(performance)
        
        # Find best and worst performing feature types
        type_averages = {
            ftype: np.mean(performances) 
            for ftype, performances in feature_type_performance.items()
        }
        
        if type_averages:
            best_type = max(type_averages.items(), key=lambda x: x[1])
            worst_type = min(type_averages.items(), key=lambda x: x[1])
            
            insights.append({
                'type': 'feature_type_performance',
                'title': 'Feature type performance analysis',
                'description': f'Best performing: {best_type[0].value} ({best_type[1]:.2f}), Needs improvement: {worst_type[0].value} ({worst_type[1]:.2f})',
                'best_category': best_type[0].value,
                'worst_category': worst_type[0].value,
                'impact': 'medium'
            })
        
        # Platform-specific insights
        if platform == Platform.TIKTOK:
            insights.append({
                'type': 'platform_specific',
                'title': 'TikTok optimization tips',
                'description': 'Focus on visual appeal, music sync, and engagement triggers',
                'recommendations': ['Increase music synchronization', 'Enhance visual motion', 'Strengthen hook'],
                'impact': 'medium'
            })
        elif platform == Platform.INSTAGRAM:
            insights.append({
                'type': 'platform_specific',
                'title': 'Instagram optimization tips',
                'description': 'Prioritize visual quality, story structure, and aesthetic appeal',
                'recommendations': ['Improve visual quality', 'Enhance story structure', 'Optimize colors'],
                'impact': 'medium'
            })
        
        return insights
    
    def learn_from_performance(self, content_data: Dict[str, Any],
                             platform: Platform,
                             performance_data: Dict[str, Any]) -> None:
        """Learn feature preferences from performance data."""
        
        # Extract feature values
        feature_values = self._extract_feature_values(content_data)
        engagement_rate = performance_data.get('engagement_rate', 0.0)
        
        # Update feature preferences based on performance
        for feature_name, current_value in feature_values.items():
            preference_key = (feature_name, platform)
            if preference_key in self.feature_preferences:
                preference = self.feature_preferences[preference_key]
                
                # Update optimal value using exponential moving average
                if engagement_rate > 0.7:  # High engagement
                    alpha = 0.1  # Learning rate
                    preference.optimal_value = (
                        (1 - alpha) * preference.optimal_value + alpha * current_value
                    )
                
                # Update impact on engagement
                correlation = abs(engagement_rate - 0.5) * 2.0  # Normalize to [0, 1]
                preference.impact_on_engagement = (
                    0.9 * preference.impact_on_engagement + 0.1 * correlation
                )
                
                # Update confidence
                preference.sample_size += 1
                preference.confidence_score = min(1.0, preference.confidence_score + 0.01)
                preference.last_updated = datetime.now()
        
        # Store performance data
        self.feature_performance[platform].append({
            'content_data': content_data,
            'performance_data': performance_data,
            'timestamp': datetime.now()
        })
    
    def get_feature_insights(self, platform: Platform) -> Dict[str, Any]:
        """Get comprehensive feature insights for a platform."""
        
        platform_preferences = {}
        for (feature_name, pref_platform), preference in self.feature_preferences.items():
            if pref_platform == platform:
                platform_preferences[feature_name] = {
                    'optimal_value': preference.optimal_value,
                    'importance_score': preference.importance_score,
                    'impact_on_engagement': preference.impact_on_engagement,
                    'confidence_score': preference.confidence_score,
                    'sample_size': preference.sample_size,
                    'trend_direction': preference.trend_direction
                }
        
        # Calculate feature type importance
        feature_type_importance = defaultdict(list)
        for feature_name, pref_data in platform_preferences.items():
            if feature_name in self.feature_definitions:
                feature_type = self.feature_definitions[feature_name]['type']
                feature_type_importance[feature_type].append(pref_data['importance_score'])
        
        type_averages = {
            ftype.value: np.mean(scores) 
            for ftype, scores in feature_type_importance.items()
        }
        
        return {
            'platform': platform.value,
            'feature_preferences': platform_preferences,
            'feature_type_importance': type_averages,
            'total_features': len(platform_preferences),
            'performance_data_points': len(self.feature_performance[platform]),
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    def compare_features_across_platforms(self, feature_name: str) -> Dict[str, Any]:
        """Compare a feature's preferences across platforms."""
        
        if feature_name not in self.feature_definitions:
            return {'error': f'Unknown feature: {feature_name}'}
        
        platform_comparisons = {}
        
        for platform in Platform:
            preference_key = (feature_name, platform)
            if preference_key in self.feature_preferences:
                preference = self.feature_preferences[preference_key]
                
                platform_comparisons[platform.value] = {
                    'optimal_value': preference.optimal_value,
                    'acceptable_range': preference.acceptable_range,
                    'importance_score': preference.importance_score,
                    'impact_on_engagement': preference.impact_on_engagement,
                    'confidence_score': preference.confidence_score
                }
        
        # Find best and worst platforms for this feature
        if platform_comparisons:
            best_platform = max(platform_comparisons.items(), key=lambda x: x[1]['importance_score'])
            worst_platform = min(platform_comparisons.items(), key=lambda x: x[1]['importance_score'])
            
            return {
                'feature_name': feature_name,
                'feature_type': self.feature_definitions[feature_name]['type'].value,
                'platform_comparisons': platform_comparisons,
                'most_important_platform': best_platform[0],
                'least_important_platform': worst_platform[0],
                'importance_range': (worst_platform[1]['importance_score'], best_platform[1]['importance_score'])
            }
        
        return {'feature_name': feature_name, 'status': 'no_data'}
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for feature preferences analyzer."""
        
        # Extract batch data
        features = batch['features'].to(self.device)
        platform_labels = batch['platform_labels'].to(self.device)
        importance_labels = batch['importance_labels'].to(self.device)
        engagement_labels = batch['engagement_labels'].to(self.device)
        
        # Forward pass
        total_loss = 0.0
        losses = {}
        
        for i, platform_idx in enumerate(platform_labels):
            platform = list(Platform)[platform_idx.item()]
            feature_batch = features[i:i+1]
            
            # Importance prediction
            importance_outputs = self.importance_network(feature_batch, platform.value)
            importance_loss = F.mse_loss(importance_outputs['importance_score'], importance_labels[i:i+1])
            
            # Correlation analysis
            correlation_outputs = self.correlation_analyzer(feature_batch.unsqueeze(0))
            correlation_loss = F.mse_loss(correlation_outputs['engagement_correlation'], engagement_labels[i:i+1])
            
            total_loss += importance_loss + correlation_loss
        
        losses['total_loss'] = total_loss.item() / len(platform_labels)
        
        # Backward pass
        total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for feature preferences analyzer."""
        return self.train_step(batch)