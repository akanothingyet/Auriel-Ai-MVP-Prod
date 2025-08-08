"""
Platform-Specific Synchronized Pattern Optimizer
===============================================

Optimizes synchronized patterns for different social media platforms.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import logging
from collections import defaultdict

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from ..security.adversarial_detector import AdversarialDetector
from backend.core.security.audit_logger import get_audit_logger

logger = logging.getLogger(__name__)


class Platform(Enum):
    """Supported social media platforms."""
    TIKTOK = "tiktok"
    INSTAGRAM_REELS = "instagram_reels"
    YOUTUBE_SHORTS = "youtube_shorts"
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    LINKEDIN = "linkedin"
    SNAPCHAT = "snapchat"
    PINTEREST = "pinterest"


@dataclass
class PlatformProfile:
    """Platform-specific characteristics."""
    platform: Platform
    optimal_duration: Tuple[float, float]  # min, max seconds
    preferred_aspect_ratio: str
    algorithm_weights: Dict[str, float]
    audience_demographics: Dict[str, Any]
    content_preferences: Dict[str, float]
    timing_preferences: Dict[str, float]
    engagement_patterns: Dict[str, float]


@dataclass
class OptimizationResult:
    """Platform optimization result."""
    platform: Platform
    optimized_features: torch.Tensor
    optimization_score: float
    pattern_adjustments: Dict[str, float]
    timing_adjustments: Dict[str, float]
    content_recommendations: List[str]
    expected_performance: Dict[str, float]


class PlatformEncoder(nn.Module):
    """Encode platform-specific characteristics."""
    
    def __init__(self, feature_dim: int, num_platforms: int = 8):
        super().__init__()
        self.feature_dim = feature_dim
        self.num_platforms = num_platforms
        
        # Platform embedding
        self.platform_embedding = nn.Embedding(num_platforms, feature_dim // 4)
        
        # Platform characteristic encoder
        self.char_encoder = nn.Sequential(
            nn.Linear(20, feature_dim // 2),  # 20 platform characteristics
            nn.ReLU(),
            nn.BatchNorm1d(feature_dim // 2),
            nn.Dropout(0.1)
        )
        
        # Combined platform encoder
        self.platform_encoder = nn.Sequential(
            nn.Linear(feature_dim // 4 + feature_dim // 2, feature_dim),
            nn.ReLU(),
            nn.LayerNorm(feature_dim),
            nn.Dropout(0.1)
        )
    
    def forward(self, platform_id: torch.Tensor, 
                platform_chars: torch.Tensor) -> torch.Tensor:
        """Encode platform information."""
        # Platform embedding
        platform_emb = self.platform_embedding(platform_id)
        
        # Characteristic encoding
        char_encoded = self.char_encoder(platform_chars)
        
        # Combine
        combined = torch.cat([platform_emb, char_encoded], dim=-1)
        platform_encoding = self.platform_encoder(combined)
        
        return platform_encoding


class SynchronizationOptimizer(nn.Module):
    """Optimize synchronization patterns for specific platforms."""
    
    def __init__(self, feature_dim: int):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Platform-specific sync optimizers
        self.audio_visual_optimizer = nn.Sequential(
            nn.Linear(feature_dim * 2, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, feature_dim)
        )
        
        self.text_timing_optimizer = nn.Sequential(
            nn.Linear(feature_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, feature_dim)
        )
        
        self.emotion_sync_optimizer = nn.Sequential(
            nn.Linear(feature_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, feature_dim)
        )
        
        # Optimization strength predictor
        self.strength_predictor = nn.Sequential(
            nn.Linear(feature_dim * 3, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, content_features: torch.Tensor,
                platform_encoding: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Optimize synchronization for platform."""
        # Combine content and platform features
        combined_input = torch.cat([content_features, platform_encoding], dim=-1)
        
        # Optimize different sync aspects
        av_optimized = self.audio_visual_optimizer(combined_input)
        text_optimized = self.text_timing_optimizer(combined_input)
        emotion_optimized = self.emotion_sync_optimizer(combined_input)
        
        # Predict optimization strength
        strength_input = torch.cat([av_optimized, text_optimized, emotion_optimized], dim=-1)
        optimization_strength = self.strength_predictor(strength_input)
        
        return {
            'audio_visual_optimized': av_optimized,
            'text_timing_optimized': text_optimized,
            'emotion_sync_optimized': emotion_optimized,
            'optimization_strength': optimization_strength
        }


class AlgorithmAdaptationNetwork(nn.Module):
    """Adapt content for platform algorithms."""
    
    def __init__(self, feature_dim: int):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Algorithm-specific adaptations
        self.engagement_adapter = nn.Sequential(
            nn.Linear(feature_dim * 2, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, feature_dim)
        )
        
        self.retention_adapter = nn.Sequential(
            nn.Linear(feature_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, feature_dim)
        )
        
        self.distribution_adapter = nn.Sequential(
            nn.Linear(feature_dim * 2, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, feature_dim)
        )
        
        # Algorithm score predictor
        self.algorithm_scorer = nn.Sequential(
            nn.Linear(feature_dim * 3, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
    
    def forward(self, content_features: torch.Tensor,
                platform_encoding: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Adapt content for platform algorithms."""
        combined_input = torch.cat([content_features, platform_encoding], dim=-1)
        
        # Algorithm adaptations
        engagement_adapted = self.engagement_adapter(combined_input)
        retention_adapted = self.retention_adapter(combined_input)
        distribution_adapted = self.distribution_adapter(combined_input)
        
        # Algorithm compatibility score
        algorithm_input = torch.cat([engagement_adapted, retention_adapted, distribution_adapted], dim=-1)
        algorithm_score = self.algorithm_scorer(algorithm_input)
        
        return {
            'engagement_adapted': engagement_adapted,
            'retention_adapted': retention_adapted,
            'distribution_adapted': distribution_adapted,
            'algorithm_score': algorithm_score
        }


class PlatformOptimizer(BaseModel):
    """Platform-specific synchronized pattern optimizer."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Configuration
        self.feature_dim = self.config.get('custom_params', {}).get('feature_dim', 128)
        self.num_platforms = len(Platform)
        
        # Build optimization models
        self._build_optimization_models()
        
        # Platform profiles
        self.platform_profiles = self._initialize_platform_profiles()
        
        # Optimization history
        self.optimization_history = defaultdict(list)
        
        # Security
        self.adversarial_detector = AdversarialDetector(
            sensitivity=0.8,
            enable_statistical_checks=True
        )
        self.audit_logger = get_audit_logger()
        
        # Initialize
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="PlatformOptimizer",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Platform-specific pattern optimization",
            input_shape=(896,),  # Multi-modal features
            output_dim=128,
            feature_dim=128,
            hidden_dims=[256, 128],
            dropout_rate=0.1,
            custom_params={
                'feature_dim': 128,
                'optimization_threshold': 0.8,
                'adaptation_strength': 0.7
            }
        )
    
    def _build_optimization_models(self):
        """Build platform optimization models."""
        # Platform encoder
        self.platform_encoder = PlatformEncoder(self.feature_dim, self.num_platforms)
        
        # Multi-modal feature fusion
        self.feature_fusion = nn.Sequential(
            nn.Linear(896, 512),  # 7 modalities × 128 features
            nn.ReLU(),
            nn.BatchNorm1d(512),
            nn.Dropout(0.1),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, self.feature_dim)
        )
        
        # Synchronization optimizer
        self.sync_optimizer = SynchronizationOptimizer(self.feature_dim)
        
        # Algorithm adaptation network
        self.algorithm_adapter = AlgorithmAdaptationNetwork(self.feature_dim)
        
        # Final optimization network
        self.final_optimizer = nn.Sequential(
            nn.Linear(self.feature_dim * 4, 512),  # 4 optimization aspects
            nn.ReLU(),
            nn.BatchNorm1d(512),
            nn.Dropout(0.1),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, self.feature_dim)
        )
        
        # Performance predictor
        self.performance_predictor = nn.Sequential(
            nn.Linear(self.feature_dim + 20, 256),  # +20 for platform characteristics
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 6),  # 6 performance metrics
            nn.Sigmoid()
        )
    
    def _initialize_platform_profiles(self) -> Dict[Platform, PlatformProfile]:
        """Initialize platform-specific profiles."""
        profiles = {}
        
        # TikTok
        profiles[Platform.TIKTOK] = PlatformProfile(
            platform=Platform.TIKTOK,
            optimal_duration=(15.0, 60.0),
            preferred_aspect_ratio="9:16",
            algorithm_weights={'engagement': 0.4, 'completion': 0.3, 'shares': 0.3},
            audience_demographics={'age_range': '16-24', 'primary_motivation': 'entertainment'},
            content_preferences={'music_sync': 0.9, 'quick_cuts': 0.8, 'trends': 0.9},
            timing_preferences={'hook_time': 3.0, 'peak_moment': 0.3, 'ending_strength': 0.8},
            engagement_patterns={'early_engagement': 0.9, 'sustained_attention': 0.6}
        )
        
        # Instagram Reels
        profiles[Platform.INSTAGRAM_REELS] = PlatformProfile(
            platform=Platform.INSTAGRAM_REELS,
            optimal_duration=(15.0, 90.0),
            preferred_aspect_ratio="9:16",
            algorithm_weights={'engagement': 0.35, 'saves': 0.25, 'shares': 0.4},
            audience_demographics={'age_range': '18-34', 'primary_motivation': 'inspiration'},
            content_preferences={'aesthetic': 0.8, 'music_sync': 0.7, 'storytelling': 0.8},
            timing_preferences={'hook_time': 3.0, 'peak_moment': 0.4, 'ending_strength': 0.7},
            engagement_patterns={'early_engagement': 0.8, 'sustained_attention': 0.7}
        )
        
        # YouTube Shorts
        profiles[Platform.YOUTUBE_SHORTS] = PlatformProfile(
            platform=Platform.YOUTUBE_SHORTS,
            optimal_duration=(15.0, 60.0),
            preferred_aspect_ratio="9:16",
            algorithm_weights={'watch_time': 0.4, 'engagement': 0.3, 'clicks': 0.3},
            audience_demographics={'age_range': '18-45', 'primary_motivation': 'learning'},
            content_preferences={'information': 0.8, 'entertainment': 0.6, 'tutorial': 0.9},
            timing_preferences={'hook_time': 5.0, 'peak_moment': 0.5, 'ending_strength': 0.6},
            engagement_patterns={'early_engagement': 0.7, 'sustained_attention': 0.8}
        )
        
        # Add other platforms with default values
        for platform in Platform:
            if platform not in profiles:
                profiles[platform] = PlatformProfile(
                    platform=platform,
                    optimal_duration=(30.0, 120.0),
                    preferred_aspect_ratio="16:9",
                    algorithm_weights={'engagement': 0.33, 'shares': 0.33, 'comments': 0.34},
                    audience_demographics={'age_range': '25-45', 'primary_motivation': 'general'},
                    content_preferences={'quality': 0.8, 'relevance': 0.7, 'trending': 0.6},
                    timing_preferences={'hook_time': 5.0, 'peak_moment': 0.5, 'ending_strength': 0.7},
                    engagement_patterns={'early_engagement': 0.7, 'sustained_attention': 0.7}
                )
        
        return profiles
    
    def forward(self, multi_modal_features: torch.Tensor,
                platform: Platform,
                platform_characteristics: Optional[torch.Tensor] = None) -> Dict[str, torch.Tensor]:
        """Forward pass for platform optimization."""
        # Security validation
        is_safe, security_report = self.adversarial_detector.validate_input(multi_modal_features)
        
        if not is_safe:
            logger.warning(f"Adversarial input detected: {security_report['detected_attacks']}")
            self.audit_logger.log_adversarial_detection(
                security_report['detected_attacks'],
                'platform_optimization',
                True
            )
        
        # Fuse multi-modal features
        content_features = self.feature_fusion(multi_modal_features)
        
        # Encode platform
        platform_id = torch.tensor([list(Platform).index(platform)], dtype=torch.long, device=self.device)
        
        if platform_characteristics is None:
            platform_characteristics = self._get_platform_characteristics(platform)
        
        platform_encoding = self.platform_encoder(platform_id, platform_characteristics)
        
        # Optimize synchronization
        sync_outputs = self.sync_optimizer(content_features, platform_encoding)
        
        # Adapt for algorithm
        algorithm_outputs = self.algorithm_adapter(content_features, platform_encoding)
        
        # Final optimization
        optimization_input = torch.cat([
            sync_outputs['audio_visual_optimized'],
            sync_outputs['text_timing_optimized'],
            algorithm_outputs['engagement_adapted'],
            algorithm_outputs['retention_adapted']
        ], dim=-1)
        
        optimized_features = self.final_optimizer(optimization_input)
        
        # Predict performance
        performance_input = torch.cat([optimized_features, platform_characteristics], dim=-1)
        performance_prediction = self.performance_predictor(performance_input)
        
        return {
            'optimized_features': optimized_features,
            'sync_optimization': sync_outputs['optimization_strength'],
            'algorithm_score': algorithm_outputs['algorithm_score'],
            'performance_prediction': performance_prediction,
            'platform_encoding': platform_encoding,
            'security_validated': is_safe
        }
    
    def optimize_for_platform(self, multi_modal_features: torch.Tensor,
                            platform: Platform) -> OptimizationResult:
        """Optimize synchronized patterns for specific platform."""
        self.eval()
        with torch.no_grad():
            outputs = self.forward(multi_modal_features, platform)
        
        # Extract optimization metrics
        optimization_score = (
            outputs['sync_optimization'].item() * 0.4 +
            outputs['algorithm_score'].item() * 0.6
        )
        
        # Calculate adjustments
        pattern_adjustments = self._calculate_pattern_adjustments(platform, outputs)
        timing_adjustments = self._calculate_timing_adjustments(platform, outputs)
        
        # Generate recommendations
        content_recommendations = self._generate_platform_recommendations(platform, outputs)
        
        # Extract performance predictions
        performance_pred = outputs['performance_prediction'].squeeze()
        expected_performance = {
            'engagement_rate': performance_pred[0].item(),
            'completion_rate': performance_pred[1].item(),
            'share_rate': performance_pred[2].item(),
            'comment_rate': performance_pred[3].item(),
            'save_rate': performance_pred[4].item(),
            'viral_probability': performance_pred[5].item()
        }
        
        return OptimizationResult(
            platform=platform,
            optimized_features=outputs['optimized_features'],
            optimization_score=optimization_score,
            pattern_adjustments=pattern_adjustments,
            timing_adjustments=timing_adjustments,
            content_recommendations=content_recommendations,
            expected_performance=expected_performance
        )
    
    def _get_platform_characteristics(self, platform: Platform) -> torch.Tensor:
        """Get platform characteristics as tensor."""
        profile = self.platform_profiles[platform]
        
        # Convert characteristics to tensor
        characteristics = [
            profile.optimal_duration[0] / 300.0,  # Normalized duration min
            profile.optimal_duration[1] / 300.0,  # Normalized duration max
            profile.algorithm_weights.get('engagement', 0.33),
            profile.algorithm_weights.get('completion', 0.33),
            profile.algorithm_weights.get('shares', 0.33),
            profile.content_preferences.get('music_sync', 0.5),
            profile.content_preferences.get('aesthetic', 0.5),
            profile.content_preferences.get('information', 0.5),
            profile.timing_preferences.get('hook_time', 5.0) / 10.0,
            profile.timing_preferences.get('peak_moment', 0.5),
            profile.timing_preferences.get('ending_strength', 0.7),
            profile.engagement_patterns.get('early_engagement', 0.7),
            profile.engagement_patterns.get('sustained_attention', 0.7),
            1.0 if profile.preferred_aspect_ratio == "9:16" else 0.0,
            1.0 if profile.preferred_aspect_ratio == "16:9" else 0.0,
            1.0 if profile.preferred_aspect_ratio == "1:1" else 0.0,
            # Age demographics (simplified)
            0.8 if '16-24' in profile.audience_demographics.get('age_range', '') else 0.0,
            0.8 if '25-34' in profile.audience_demographics.get('age_range', '') else 0.0,
            0.8 if '35-45' in profile.audience_demographics.get('age_range', '') else 0.0,
            0.5  # Placeholder for additional characteristics
        ]
        
        return torch.tensor(characteristics, dtype=torch.float32, device=self.device).unsqueeze(0)
    
    def _calculate_pattern_adjustments(self, platform: Platform, 
                                     outputs: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Calculate pattern adjustments for platform."""
        profile = self.platform_profiles[platform]
        
        adjustments = {
            'music_synchronization': profile.content_preferences.get('music_sync', 0.5),
            'visual_rhythm': profile.content_preferences.get('quick_cuts', 0.5),
            'emotional_intensity': profile.content_preferences.get('emotional', 0.7),
            'surprise_elements': profile.content_preferences.get('surprise', 0.6),
            'storytelling_arc': profile.content_preferences.get('storytelling', 0.6)
        }
        
        return adjustments
    
    def _calculate_timing_adjustments(self, platform: Platform,
                                    outputs: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Calculate timing adjustments for platform."""
        profile = self.platform_profiles[platform]
        
        adjustments = {
            'hook_duration': profile.timing_preferences.get('hook_time', 5.0),
            'peak_moment_timing': profile.timing_preferences.get('peak_moment', 0.5),
            'ending_strength': profile.timing_preferences.get('ending_strength', 0.7),
            'pacing_speed': profile.content_preferences.get('quick_cuts', 0.5),
            'transition_timing': 0.7  # Default
        }
        
        return adjustments
    
    def _generate_platform_recommendations(self, platform: Platform,
                                         outputs: Dict[str, torch.Tensor]) -> List[str]:
        """Generate platform-specific recommendations."""
        profile = self.platform_profiles[platform]
        recommendations = []
        
        # Platform-specific recommendations
        if platform == Platform.TIKTOK:
            recommendations.extend([
                "Sync movements to beat drops for maximum viral potential",
                "Use trending sounds and music",
                "Create strong hook in first 3 seconds",
                "Include unexpected twist or surprise element",
                "End with clear call-to-action"
            ])
        
        elif platform == Platform.INSTAGRAM_REELS:
            recommendations.extend([
                "Focus on aesthetic visual appeal",
                "Create saveable, inspirational content",
                "Use high-quality visuals and smooth transitions",
                "Include educational or behind-the-scenes elements",
                "Optimize for mobile viewing"
            ])
        
        elif platform == Platform.YOUTUBE_SHORTS:
            recommendations.extend([
                "Front-load valuable information",
                "Create educational or tutorial-style content",
                "Use clear, engaging thumbnails",
                "Include timestamps for key moments",
                "Encourage subscription and engagement"
            ])
        
        # Algorithm-specific recommendations
        algorithm_score = outputs['algorithm_score'].item()
        if algorithm_score < 0.7:
            recommendations.append(f"Optimize content structure for {platform.value} algorithm")
        
        # Optimization-specific recommendations
        sync_score = outputs['sync_optimization'].item()
        if sync_score < 0.8:
            recommendations.append("Improve synchronization between audio and visual elements")
        
        return recommendations
    
    def optimize_for_multiple_platforms(self, multi_modal_features: torch.Tensor,
                                      target_platforms: List[Platform]) -> Dict[Platform, OptimizationResult]:
        """Optimize for multiple platforms simultaneously."""
        results = {}
        
        for platform in target_platforms:
            results[platform] = self.optimize_for_platform(multi_modal_features, platform)
        
        return results
    
    def compare_platform_performance(self, multi_modal_features: torch.Tensor) -> Dict[str, Any]:
        """Compare expected performance across all platforms."""
        all_platforms = list(Platform)
        results = self.optimize_for_multiple_platforms(multi_modal_features, all_platforms)
        
        # Rank platforms by expected performance
        platform_scores = []
        for platform, result in results.items():
            avg_performance = np.mean(list(result.expected_performance.values()))
            platform_scores.append((platform, avg_performance, result))
        
        platform_scores.sort(key=lambda x: x[1], reverse=True)
        
        comparison = {
            'best_platform': platform_scores[0][0],
            'best_score': platform_scores[0][1],
            'platform_rankings': [
                {
                    'platform': platform.value,
                    'score': score,
                    'viral_probability': result.expected_performance['viral_probability']
                }
                for platform, score, result in platform_scores
            ],
            'optimization_recommendations': platform_scores[0][2].content_recommendations
        }
        
        return comparison
    
    def learn_platform_patterns(self, optimization_data: List[Tuple[torch.Tensor, Platform, float]]) -> Dict[str, Any]:
        """Learn platform-specific patterns from optimization data."""
        if not optimization_data:
            return {'status': 'no_data'}
        
        # Group by platform
        platform_data = defaultdict(list)
        for features, platform, success_score in optimization_data:
            platform_data[platform].append((features, success_score))
        
        # Analyze patterns
        learning_results = {}
        for platform, data in platform_data.items():
            if len(data) < 5:  # Minimum samples
                continue
            
            # Optimize all samples
            optimization_results = []
            success_scores = []
            
            for features, success in data:
                result = self.optimize_for_platform(features, platform)
                optimization_results.append(result)
                success_scores.append(success)
            
            # Calculate correlations
            opt_scores = [r.optimization_score for r in optimization_results]
            correlation = np.corrcoef(opt_scores, success_scores)[0, 1] if len(opt_scores) > 1 else 0.0
            
            learning_results[platform.value] = {
                'samples': len(data),
                'avg_optimization_score': np.mean(opt_scores),
                'avg_success_score': np.mean(success_scores),
                'correlation': correlation,
                'improvement_potential': max(success_scores) - np.mean(success_scores)
            }
        
        return {
            'status': 'learned',
            'platform_results': learning_results,
            'total_samples': len(optimization_data)
        }
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for platform optimization."""
        # Forward pass
        platform = Platform(batch['platform_ids'][0].item())  # Simplified for batch
        outputs = self.forward(batch['multi_modal_features'], platform, batch.get('platform_characteristics'))
        
        losses = {}
        total_loss = 0.0
        
        # Optimization loss
        if 'optimization_labels' in batch:
            opt_loss = F.mse_loss(
                outputs['sync_optimization'] + outputs['algorithm_score'],
                batch['optimization_labels']
            )
            losses['optimization_loss'] = opt_loss.item()
            total_loss += opt_loss
        
        # Performance prediction loss
        if 'performance_labels' in batch:
            perf_loss = F.mse_loss(
                outputs['performance_prediction'],
                batch['performance_labels']
            )
            losses['performance_loss'] = perf_loss.item()
            total_loss += perf_loss
        
        losses['total_loss'] = total_loss.item()
        
        # Backward pass
        if total_loss > 0:
            total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for platform optimization."""
        return self.train_step(batch)