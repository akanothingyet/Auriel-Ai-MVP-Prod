"""
Platform Predictor
==================

Platform-specific prediction models for TikTok, YouTube, Instagram, and other platforms.
"""

import torch
import torch.nn as nn
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
from enum import Enum

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager

logger = logging.getLogger(__name__)


class Platform(Enum):
    """Supported platforms."""
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    LINKEDIN = "linkedin"
    SNAPCHAT = "snapchat"
    GENERAL = "general"


class PlatformSpecificNetwork(nn.Module):
    """Neural network for platform-specific predictions."""
    
    def __init__(self, 
                 input_dim: int,
                 platform_embedding_dim: int = 64,
                 hidden_dims: List[int] = [512, 256, 128]):
        super().__init__()
        
        # Platform embedding
        self.platform_embedding = nn.Embedding(len(Platform), platform_embedding_dim)
        
        # Combined input dimension
        combined_dim = input_dim + platform_embedding_dim
        
        # Main network
        layers = []
        prev_dim = combined_dim
        
        for hidden_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.BatchNorm1d(hidden_dim)
            ])
            prev_dim = hidden_dim
            
        # Output layers
        layers.append(nn.Linear(prev_dim, 1))
        layers.append(nn.Sigmoid())
        
        self.network = nn.Sequential(*layers)
        
    def forward(self, features: torch.Tensor, platform_idx: torch.Tensor) -> torch.Tensor:
        # Get platform embedding
        platform_emb = self.platform_embedding(platform_idx)
        
        # Combine features with platform embedding
        combined = torch.cat([features, platform_emb], dim=-1)
        
        # Pass through network
        return self.network(combined)


class PlatformPredictor(BaseModel):
    """Platform-specific prediction system."""
    
    def __init__(self, config: Dict[str, Any] = None, gpu_manager: Optional[GPUManager] = None):
        """
        Initialize platform predictor.
        
        Args:
            config: Configuration dictionary
            gpu_manager: GPU manager instance
        """
        default_config = {
            'name': 'PlatformPredictor',
            'version': '1.0.0',
            'input_dim': 512,
            'platform_embedding_dim': 64,
            'hidden_dims': [512, 256, 128],
            'learning_rate': 1e-4,
            'weight_decay': 1e-5
        }
        
        if config:
            default_config.update(config)
            
        super().__init__(default_config, gpu_manager)
        
        # Initialize network
        self.network = PlatformSpecificNetwork(
            input_dim=self.config['input_dim'],
            platform_embedding_dim=self.config['platform_embedding_dim'],
            hidden_dims=self.config['hidden_dims']
        )
        
        # Platform-specific configurations
        self.platform_configs = self._initialize_platform_configs()
        
        # Performance tracking per platform
        self.platform_performance = {platform.value: {
            'total_predictions': 0,
            'accuracy': 0.0,
            'avg_confidence': 0.0,
            'success_rate': 0.0
        } for platform in Platform}
        
        # Move network to device
        self.network.to(self.device)
        
    def _initialize_platform_configs(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific configurations."""
        return {
            Platform.TIKTOK.value: {
                'optimal_duration': {'min': 15, 'max': 60, 'sweet_spot': 30},
                'aspect_ratio': {'primary': '9:16', 'acceptable': ['9:16', '1:1']},
                'key_factors': {
                    'hook_strength': 0.35,
                    'visual_appeal': 0.25,
                    'audio_quality': 0.20,
                    'trending_elements': 0.15,
                    'engagement_triggers': 0.05
                },
                'algorithm_preferences': {
                    'fast_paced': 0.8,
                    'music_sync': 0.9,
                    'trending_sounds': 0.7,
                    'vertical_format': 1.0,
                    'quick_hooks': 0.9
                },
                'content_types': {
                    'dance': 0.9,
                    'comedy': 0.8,
                    'educational': 0.6,
                    'lifestyle': 0.7,
                    'music': 0.9,
                    'challenges': 0.8
                }
            },
            Platform.YOUTUBE.value: {
                'optimal_duration': {'min': 60, 'max': 600, 'sweet_spot': 300},
                'aspect_ratio': {'primary': '16:9', 'acceptable': ['16:9', '4:3']},
                'key_factors': {
                    'content_quality': 0.30,
                    'retention_curve': 0.25,
                    'thumbnail_appeal': 0.20,
                    'title_optimization': 0.15,
                    'audience_match': 0.10
                },
                'algorithm_preferences': {
                    'watch_time': 0.9,
                    'click_through_rate': 0.8,
                    'audience_retention': 0.9,
                    'engagement_rate': 0.7,
                    'session_duration': 0.8
                },
                'content_types': {
                    'tutorial': 0.9,
                    'vlog': 0.8,
                    'review': 0.7,
                    'entertainment': 0.8,
                    'educational': 0.9,
                    'gaming': 0.7
                }
            },
            Platform.INSTAGRAM.value: {
                'optimal_duration': {'min': 15, 'max': 90, 'sweet_spot': 45},
                'aspect_ratio': {'primary': '9:16', 'acceptable': ['9:16', '1:1', '4:5']},
                'key_factors': {
                    'visual_aesthetics': 0.35,
                    'story_telling': 0.25,
                    'hashtag_strategy': 0.15,
                    'engagement_rate': 0.15,
                    'timing': 0.10
                },
                'algorithm_preferences': {
                    'visual_quality': 0.9,
                    'story_completion': 0.8,
                    'saves_shares': 0.8,
                    'comments_engagement': 0.7,
                    'profile_visits': 0.6
                },
                'content_types': {
                    'lifestyle': 0.9,
                    'fashion': 0.8,
                    'food': 0.8,
                    'travel': 0.9,
                    'fitness': 0.7,
                    'art': 0.8
                }
            },
            Platform.TWITTER.value: {
                'optimal_duration': {'min': 10, 'max': 45, 'sweet_spot': 20},
                'aspect_ratio': {'primary': '16:9', 'acceptable': ['16:9', '1:1']},
                'key_factors': {
                    'topical_relevance': 0.40,
                    'engagement_speed': 0.25,
                    'viral_potential': 0.20,
                    'controversy_level': 0.10,
                    'timing': 0.05
                },
                'algorithm_preferences': {
                    'retweet_rate': 0.9,
                    'reply_engagement': 0.8,
                    'like_velocity': 0.7,
                    'trending_topics': 0.8,
                    'real_time_relevance': 0.9
                },
                'content_types': {
                    'news': 0.9,
                    'comedy': 0.8,
                    'sports': 0.8,
                    'politics': 0.7,
                    'memes': 0.9,
                    'breaking_news': 0.95
                }
            },
            Platform.GENERAL.value: {
                'optimal_duration': {'min': 30, 'max': 300, 'sweet_spot': 120},
                'aspect_ratio': {'primary': '16:9', 'acceptable': ['16:9', '9:16', '1:1']},
                'key_factors': {
                    'content_quality': 0.25,
                    'engagement_potential': 0.20,
                    'shareability': 0.20,
                    'production_value': 0.15,
                    'audience_match': 0.10,
                    'timing': 0.10
                },
                'algorithm_preferences': {
                    'engagement_rate': 0.8,
                    'completion_rate': 0.7,
                    'share_rate': 0.8,
                    'comment_quality': 0.6,
                    'return_viewers': 0.7
                },
                'content_types': {
                    'educational': 0.8,
                    'entertainment': 0.8,
                    'informational': 0.7,
                    'inspirational': 0.7,
                    'how_to': 0.8,
                    'behind_scenes': 0.6
                }
            }
        }
        
    def forward(self, features: torch.Tensor, platform_idx: torch.Tensor) -> torch.Tensor:
        """Forward pass through platform predictor."""
        return self.network(features, platform_idx)
        
    def predict_platform_success(self, 
                                video_features: Dict[str, Any],
                                platform: str,
                                context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Predict success probability for a specific platform.
        
        Args:
            video_features: Video feature dictionary
            platform: Target platform
            context: Additional context information
            
        Returns:
            Platform-specific prediction results
        """
        try:
            # Validate platform
            if platform not in [p.value for p in Platform]:
                logger.warning(f"Unknown platform: {platform}. Using general.")
                platform = Platform.GENERAL.value
                
            # Extract platform-specific features
            feature_vector = self._extract_platform_features(video_features, platform, context)
            
            # Convert to tensor
            if isinstance(feature_vector, np.ndarray):
                feature_tensor = torch.from_numpy(feature_vector).float()
            else:
                feature_tensor = feature_vector
                
            feature_tensor = feature_tensor.to(self.device)
            if feature_tensor.dim() == 1:
                feature_tensor = feature_tensor.unsqueeze(0)
                
            # Platform index
            platform_enum = Platform(platform)
            platform_idx = torch.tensor([list(Platform).index(platform_enum)]).to(self.device)
            
            # Make prediction
            self.eval()
            with torch.no_grad():
                success_prob = self.forward(feature_tensor, platform_idx)
                success_prob = success_prob.cpu().numpy().flatten()[0]
                
            # Calculate platform-specific metrics
            platform_metrics = self._calculate_platform_metrics(video_features, platform)
            
            # Generate recommendations
            recommendations = self._generate_platform_recommendations(
                video_features, platform, success_prob, platform_metrics
            )
            
            # Platform compliance check
            compliance = self._check_platform_compliance(video_features, platform)
            
            prediction = {
                'platform': platform,
                'success_probability': float(success_prob),
                'success_category': self._categorize_success(success_prob),
                'confidence': self._calculate_platform_confidence(success_prob, platform_metrics),
                'platform_metrics': platform_metrics,
                'recommendations': recommendations,
                'compliance': compliance,
                'optimization_score': self._calculate_optimization_score(platform_metrics, compliance),
                'timestamp': datetime.now().isoformat(),
                'model_version': self.version
            }
            
            # Update platform performance tracking
            self._update_platform_performance(platform, prediction)
            
            return prediction
            
        except Exception as e:
            logger.error(f"Error in platform prediction: {e}")
            return {
                'platform': platform,
                'success_probability': 0.5,
                'success_category': 'uncertain',
                'confidence': 0.0,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            
    def _extract_platform_features(self, 
                                 video_features: Dict[str, Any],
                                 platform: str,
                                 context: Optional[Dict[str, Any]] = None) -> np.ndarray:
        """Extract platform-specific features."""
        features = []
        platform_config = self.platform_configs[platform]
        
        # Platform-specific weighting
        key_factors = platform_config['key_factors']
        
        # Content quality features (weighted by platform preference)
        content_quality = video_features.get('content_quality', {})
        for factor, weight in key_factors.items():
            if factor in content_quality:
                features.append(content_quality[factor] * weight)
            else:
                features.append(0.5 * weight)
                
        # Platform algorithm preferences
        algorithm_prefs = platform_config['algorithm_preferences']
        for pref, importance in algorithm_prefs.items():
            feature_value = video_features.get(pref, 0.5)
            features.append(feature_value * importance)
            
        # Content type matching
        content_types = platform_config['content_types']
        detected_type = video_features.get('content_type', 'general')
        type_score = content_types.get(detected_type, 0.5)
        features.append(type_score)
        
        # Duration optimization
        duration = video_features.get('duration', 60)
        duration_score = self._calculate_duration_score(duration, platform_config['optimal_duration'])
        features.append(duration_score)
        
        # Aspect ratio compliance
        aspect_ratio = video_features.get('aspect_ratio', '16:9')
        aspect_score = self._calculate_aspect_score(aspect_ratio, platform_config['aspect_ratio'])
        features.append(aspect_score)
        
        # Technical quality (platform-adjusted)
        technical_metrics = video_features.get('technical_metrics', {})
        tech_score = self._calculate_technical_score(technical_metrics, platform)
        features.append(tech_score)
        
        # Trending alignment
        trending_score = self._calculate_trending_score(video_features, platform, context)
        features.append(trending_score)
        
        # Engagement prediction
        engagement_score = self._calculate_engagement_score(video_features, platform)
        features.append(engagement_score)
        
        # Pad or truncate to expected dimension
        target_dim = self.config['input_dim']
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        elif len(features) > target_dim:
            features = features[:target_dim]
            
        return np.array(features, dtype=np.float32)
        
    def _calculate_duration_score(self, duration: float, optimal_duration: Dict[str, float]) -> float:
        """Calculate duration optimization score."""
        min_dur = optimal_duration['min']
        max_dur = optimal_duration['max']
        sweet_spot = optimal_duration['sweet_spot']
        
        if duration < min_dur:
            return max(0.0, 1.0 - (min_dur - duration) / min_dur)
        elif duration > max_dur:
            return max(0.0, 1.0 - (duration - max_dur) / max_dur)
        else:
            # Calculate score based on distance from sweet spot
            distance = abs(duration - sweet_spot)
            max_distance = max(sweet_spot - min_dur, max_dur - sweet_spot)
            score = 1.0 - (distance / max_distance)
            return max(0.0, min(1.0, score))
            
    def _calculate_aspect_score(self, aspect_ratio: str, aspect_config: Dict[str, Any]) -> float:
        """Calculate aspect ratio compliance score."""
        primary = aspect_config['primary']
        acceptable = aspect_config['acceptable']
        
        if aspect_ratio == primary:
            return 1.0
        elif aspect_ratio in acceptable:
            return 0.8
        else:
            return 0.3
            
    def _calculate_technical_score(self, technical_metrics: Dict[str, Any], platform: str) -> float:
        """Calculate platform-specific technical score."""
        base_score = technical_metrics.get('overall_quality', 0.5)
        
        # Platform-specific technical requirements
        platform_adjustments = {
            Platform.TIKTOK.value: {
                'mobile_optimization': 0.3,
                'fast_loading': 0.2,
                'vertical_clarity': 0.5
            },
            Platform.YOUTUBE.value: {
                'high_resolution': 0.4,
                'audio_quality': 0.3,
                'compression_efficiency': 0.3
            },
            Platform.INSTAGRAM.value: {
                'visual_clarity': 0.4,
                'color_accuracy': 0.3,
                'mobile_optimization': 0.3
            }
        }
        
        adjustments = platform_adjustments.get(platform, {})
        adjusted_score = base_score
        
        for factor, weight in adjustments.items():
            factor_score = technical_metrics.get(factor, 0.5)
            adjusted_score += (factor_score - 0.5) * weight
            
        return max(0.0, min(1.0, adjusted_score))
        
    def _calculate_trending_score(self, 
                                video_features: Dict[str, Any],
                                platform: str,
                                context: Optional[Dict[str, Any]] = None) -> float:
        """Calculate trending alignment score."""
        base_trending = video_features.get('trending_elements', 0.5)
        
        # Platform-specific trending factors
        platform_trending = {
            Platform.TIKTOK.value: ['sounds', 'challenges', 'effects', 'hashtags'],
            Platform.YOUTUBE.value: ['topics', 'keywords', 'thumbnails', 'titles'],
            Platform.INSTAGRAM.value: ['hashtags', 'aesthetics', 'stories', 'reels'],
            Platform.TWITTER.value: ['topics', 'hashtags', 'current_events', 'memes']
        }
        
        trending_factors = platform_trending.get(platform, ['general'])
        
        # Calculate score based on presence of trending factors
        score = base_trending
        if context and 'trending_data' in context:
            trending_data = context['trending_data']
            for factor in trending_factors:
                if factor in trending_data:
                    score += trending_data[factor] * 0.1
                    
        return max(0.0, min(1.0, score))
        
    def _calculate_engagement_score(self, video_features: Dict[str, Any], platform: str) -> float:
        """Calculate platform-specific engagement score."""
        base_engagement = video_features.get('engagement_prediction', 0.5)
        
        # Platform-specific engagement multipliers
        engagement_factors = {
            Platform.TIKTOK.value: {
                'hook_strength': 0.3,
                'music_sync': 0.2,
                'visual_appeal': 0.2,
                'trending_elements': 0.3
            },
            Platform.YOUTUBE.value: {
                'content_quality': 0.4,
                'retention_curve': 0.3,
                'thumbnail_ctr': 0.2,
                'title_optimization': 0.1
            },
            Platform.INSTAGRAM.value: {
                'visual_aesthetics': 0.4,
                'story_telling': 0.3,
                'hashtag_strategy': 0.2,
                'timing': 0.1
            }
        }
        
        factors = engagement_factors.get(platform, {})
        adjusted_score = base_engagement
        
        for factor, weight in factors.items():
            factor_score = video_features.get(factor, 0.5)
            adjusted_score += (factor_score - 0.5) * weight
            
        return max(0.0, min(1.0, adjusted_score))
        
    def _calculate_platform_metrics(self, video_features: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """Calculate platform-specific metrics."""
        platform_config = self.platform_configs[platform]
        
        metrics = {
            'duration_optimization': self._calculate_duration_score(
                video_features.get('duration', 60),
                platform_config['optimal_duration']
            ),
            'aspect_ratio_compliance': self._calculate_aspect_score(
                video_features.get('aspect_ratio', '16:9'),
                platform_config['aspect_ratio']
            ),
            'algorithm_alignment': self._calculate_algorithm_alignment(video_features, platform),
            'content_type_match': self._calculate_content_type_match(video_features, platform),
            'trending_alignment': self._calculate_trending_score(video_features, platform),
            'engagement_potential': self._calculate_engagement_score(video_features, platform),
            'technical_compliance': self._calculate_technical_score(
                video_features.get('technical_metrics', {}), platform
            )
        }
        
        # Overall platform score
        metrics['overall_platform_score'] = np.mean(list(metrics.values()))
        
        return metrics
        
    def _calculate_algorithm_alignment(self, video_features: Dict[str, Any], platform: str) -> float:
        """Calculate algorithm alignment score."""
        platform_config = self.platform_configs[platform]
        algorithm_prefs = platform_config['algorithm_preferences']
        
        total_score = 0.0
        total_weight = 0.0
        
        for pref, importance in algorithm_prefs.items():
            feature_value = video_features.get(pref, 0.5)
            total_score += feature_value * importance
            total_weight += importance
            
        return total_score / total_weight if total_weight > 0 else 0.5
        
    def _calculate_content_type_match(self, video_features: Dict[str, Any], platform: str) -> float:
        """Calculate content type matching score."""
        platform_config = self.platform_configs[platform]
        content_types = platform_config['content_types']
        
        detected_type = video_features.get('content_type', 'general')
        return content_types.get(detected_type, 0.5)
        
    def _generate_platform_recommendations(self, 
                                         video_features: Dict[str, Any],
                                         platform: str,
                                         success_prob: float,
                                         platform_metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate platform-specific recommendations."""
        recommendations = []
        
        # Duration recommendations
        if platform_metrics['duration_optimization'] < 0.7:
            optimal_duration = self.platform_configs[platform]['optimal_duration']
            recommendations.append({
                'category': 'duration',
                'priority': 'high',
                'message': f"Optimize video duration for {platform}",
                'suggestion': f"Target {optimal_duration['sweet_spot']} seconds for best performance",
                'current_score': platform_metrics['duration_optimization']
            })
            
        # Aspect ratio recommendations
        if platform_metrics['aspect_ratio_compliance'] < 0.8:
            primary_ratio = self.platform_configs[platform]['aspect_ratio']['primary']
            recommendations.append({
                'category': 'format',
                'priority': 'high',
                'message': f"Adjust aspect ratio for {platform}",
                'suggestion': f"Use {primary_ratio} aspect ratio for optimal performance",
                'current_score': platform_metrics['aspect_ratio_compliance']
            })
            
        # Algorithm alignment recommendations
        if platform_metrics['algorithm_alignment'] < 0.6:
            recommendations.append({
                'category': 'algorithm',
                'priority': 'medium',
                'message': f"Improve algorithm alignment for {platform}",
                'suggestion': f"Focus on {platform}-specific engagement factors",
                'current_score': platform_metrics['algorithm_alignment']
            })
            
        # Content type recommendations
        if platform_metrics['content_type_match'] < 0.7:
            recommendations.append({
                'category': 'content',
                'priority': 'medium',
                'message': f"Consider content type optimization for {platform}",
                'suggestion': f"Adapt content style to {platform} preferences",
                'current_score': platform_metrics['content_type_match']
            })
            
        # Trending recommendations
        if platform_metrics['trending_alignment'] < 0.6:
            recommendations.append({
                'category': 'trending',
                'priority': 'low',
                'message': f"Incorporate trending elements for {platform}",
                'suggestion': f"Add platform-specific trending elements",
                'current_score': platform_metrics['trending_alignment']
            })
            
        return recommendations
        
    def _check_platform_compliance(self, video_features: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """Check platform compliance requirements."""
        platform_config = self.platform_configs[platform]
        
        compliance = {
            'overall_compliant': True,
            'issues': [],
            'warnings': [],
            'requirements_met': 0,
            'total_requirements': 0
        }
        
        # Check duration requirements
        duration = video_features.get('duration', 60)
        optimal_duration = platform_config['optimal_duration']
        
        compliance['total_requirements'] += 1
        if optimal_duration['min'] <= duration <= optimal_duration['max']:
            compliance['requirements_met'] += 1
        else:
            compliance['issues'].append({
                'type': 'duration',
                'message': f"Duration {duration}s outside optimal range {optimal_duration['min']}-{optimal_duration['max']}s"
            })
            compliance['overall_compliant'] = False
            
        # Check aspect ratio requirements
        aspect_ratio = video_features.get('aspect_ratio', '16:9')
        acceptable_ratios = platform_config['aspect_ratio']['acceptable']
        
        compliance['total_requirements'] += 1
        if aspect_ratio in acceptable_ratios:
            compliance['requirements_met'] += 1
        else:
            compliance['issues'].append({
                'type': 'aspect_ratio',
                'message': f"Aspect ratio {aspect_ratio} not optimal for {platform}"
            })
            compliance['overall_compliant'] = False
            
        # Check technical requirements
        technical_metrics = video_features.get('technical_metrics', {})
        
        # Resolution check
        resolution = technical_metrics.get('resolution', 'unknown')
        if platform == Platform.TIKTOK.value and resolution != 'unknown':
            compliance['total_requirements'] += 1
            if '1080' in str(resolution) or '720' in str(resolution):
                compliance['requirements_met'] += 1
            else:
                compliance['warnings'].append({
                    'type': 'resolution',
                    'message': f"Consider higher resolution for {platform}"
                })
                
        # Frame rate check
        frame_rate = technical_metrics.get('frame_rate', 30)
        if frame_rate < 24:
            compliance['warnings'].append({
                'type': 'frame_rate',
                'message': f"Frame rate {frame_rate} might be too low for {platform}"
            })
            
        # Calculate compliance score
        if compliance['total_requirements'] > 0:
            compliance['compliance_score'] = compliance['requirements_met'] / compliance['total_requirements']
        else:
            compliance['compliance_score'] = 1.0
            
        return compliance
        
    def _calculate_optimization_score(self, 
                                    platform_metrics: Dict[str, Any],
                                    compliance: Dict[str, Any]) -> float:
        """Calculate overall optimization score."""
        # Weight different factors
        weights = {
            'platform_score': 0.4,
            'compliance_score': 0.3,
            'algorithm_alignment': 0.2,
            'trending_alignment': 0.1
        }
        
        score = 0.0
        score += platform_metrics['overall_platform_score'] * weights['platform_score']
        score += compliance['compliance_score'] * weights['compliance_score']
        score += platform_metrics['algorithm_alignment'] * weights['algorithm_alignment']
        score += platform_metrics['trending_alignment'] * weights['trending_alignment']
        
        return max(0.0, min(1.0, score))
        
    def _calculate_platform_confidence(self, success_prob: float, platform_metrics: Dict[str, Any]) -> float:
        """Calculate platform-specific confidence."""
        base_confidence = 1.0 - 2.0 * abs(success_prob - 0.5)
        
        # Boost confidence based on platform metrics consistency
        metrics_values = [v for k, v in platform_metrics.items() if k != 'overall_platform_score']
        if metrics_values:
            metrics_std = np.std(metrics_values)
            consistency_boost = max(0.0, 1.0 - metrics_std * 2.0)
            confidence = (base_confidence + consistency_boost) / 2.0
        else:
            confidence = base_confidence
            
        return max(0.0, min(1.0, confidence))
        
    def _categorize_success(self, success_prob: float) -> str:
        """Categorize success probability."""
        if success_prob >= 0.8:
            return 'high'
        elif success_prob >= 0.6:
            return 'medium-high'
        elif success_prob >= 0.4:
            return 'medium'
        elif success_prob >= 0.2:
            return 'low-medium'
        else:
            return 'low'
            
    def _update_platform_performance(self, platform: str, prediction: Dict[str, Any]):
        """Update platform performance tracking."""
        try:
            perf = self.platform_performance[platform]
            perf['total_predictions'] += 1
            
            # Update running averages
            alpha = 0.1  # Learning rate
            perf['avg_confidence'] = (1 - alpha) * perf['avg_confidence'] + alpha * prediction['confidence']
            
            # Update success rate if we have outcomes
            if 'actual_outcome' in prediction:
                actual_success = prediction['actual_outcome'] > 0.5
                predicted_success = prediction['success_probability'] > 0.5
                
                if actual_success == predicted_success:
                    perf['accuracy'] = (1 - alpha) * perf['accuracy'] + alpha * 1.0
                else:
                    perf['accuracy'] = (1 - alpha) * perf['accuracy'] + alpha * 0.0
                    
                if actual_success:
                    perf['success_rate'] = (1 - alpha) * perf['success_rate'] + alpha * 1.0
                else:
                    perf['success_rate'] = (1 - alpha) * perf['success_rate'] + alpha * 0.0
                    
        except Exception as e:
            logger.error(f"Error updating platform performance: {e}")
            
    def get_platform_performance(self, platform: Optional[str] = None) -> Dict[str, Any]:
        """Get platform performance statistics."""
        if platform:
            return self.platform_performance.get(platform, {})
        else:
            return self.platform_performance.copy()
            
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Perform training step."""
        self.train()
        
        features = batch['features'].to(self.device)
        platform_indices = batch['platform_indices'].to(self.device)
        targets = batch['success_labels'].to(self.device)
        
        # Forward pass
        predictions = self.forward(features, platform_indices)
        
        # Calculate loss
        loss = nn.BCELoss()(predictions.squeeze(), targets)
        
        return {'loss': loss.item()}
        
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Perform validation step."""
        self.eval()
        
        features = batch['features'].to(self.device)
        platform_indices = batch['platform_indices'].to(self.device)
        targets = batch['success_labels'].to(self.device)
        
        with torch.no_grad():
            predictions = self.forward(features, platform_indices)
            loss = nn.BCELoss()(predictions.squeeze(), targets)
            
            # Calculate accuracy
            pred_labels = (predictions.squeeze() > 0.5).float()
            accuracy = (pred_labels == targets).float().mean()
            
        return {'val_loss': loss.item(), 'val_accuracy': accuracy.item()}
        
    def preprocess(self, raw_input: Dict[str, Any]) -> Tuple[torch.Tensor, torch.Tensor]:
        """Preprocess raw input for prediction."""
        platform = raw_input.get('platform', 'general')
        video_features = raw_input.get('video_features', {})
        
        feature_vector = self._extract_platform_features(video_features, platform)
        feature_tensor = torch.from_numpy(feature_vector).float()
        
        platform_enum = Platform(platform)
        platform_idx = torch.tensor([list(Platform).index(platform_enum)])
        
        return feature_tensor, platform_idx
        
    def postprocess(self, output: torch.Tensor) -> Dict[str, Any]:
        """Postprocess model output."""
        success_prob = output.item()
        return {
            'success_probability': success_prob,
            'success_category': self._categorize_success(success_prob)
        }