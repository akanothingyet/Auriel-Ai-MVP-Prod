"""
Engagement Predictor Framework
==============================

Predicts content engagement potential using multi-modal features.
"""

from typing import List, Optional, Union, Dict, Any, Tuple
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from dataclasses import dataclass
from pathlib import Path

from ..core.base_model import BaseModel
from ..config.model_config import ModelConfig, ModelType
from .feature_vector import FeatureVector, FeatureMetadata
import logging

logger = logging.getLogger(__name__)


@dataclass
class EngagementMetrics:
    """Container for engagement metrics."""
    view_completion_rate: float = 0.0
    like_rate: float = 0.0
    share_rate: float = 0.0
    comment_rate: float = 0.0
    save_rate: float = 0.0
    replay_rate: float = 0.0
    engagement_score: float = 0.0
    viral_potential: float = 0.0


class EngagementPredictor(BaseModel):
    """Predicts engagement metrics from multi-modal features."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        """
        Initialize engagement predictor.
        
        Args:
            config: Model configuration
            **kwargs: Additional arguments
        """
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Feature dimensions
        self.visual_dim = self.config.get('custom_params', {}).get('visual_dim', 512)
        self.audio_dim = self.config.get('custom_params', {}).get('audio_dim', 256)
        self.temporal_dim = self.config.get('custom_params', {}).get('temporal_dim', 256)
        self.emotion_dim = self.config.get('custom_params', {}).get('emotion_dim', 9)
        
        # Build model
        self._build_model()
        
        # Move to device
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="EngagementPredictor",
            model_type=ModelType.CUSTOM,
            description="Predicts content engagement potential",
            input_shape=(1033,),  # Combined features
            output_dim=8,  # Number of engagement metrics
            feature_dim=256,
            hidden_dims=[512, 256, 128],
            dropout_rate=0.2,
            custom_params={
                'visual_dim': 512,
                'audio_dim': 256,
                'temporal_dim': 256,
                'emotion_dim': 9,
                'use_platform_embedding': True,
                'platform_embedding_dim': 32,
                'num_platforms': 5  # TikTok, Instagram, YouTube, Twitter, Facebook
            }
        )
    
    def _build_model(self):
        """Build the engagement prediction model."""
        # Calculate total input dimension
        total_input_dim = (
            self.visual_dim + 
            self.audio_dim + 
            self.temporal_dim + 
            self.emotion_dim
        )
        
        # Platform embeddings
        if self.config.get('custom_params', {}).get('use_platform_embedding', True):
            self.platform_embedding = nn.Embedding(
                self.config.get('custom_params', {}).get('num_platforms', 5),
                self.config.get('custom_params', {}).get('platform_embedding_dim', 32)
            )
            total_input_dim += self.config.get('custom_params', {}).get('platform_embedding_dim', 32)
        
        # Feature fusion network
        self.feature_fusion = nn.Sequential(
            nn.Linear(total_input_dim, self.config.get('hidden_dims', [256, 128])[0]),
            nn.ReLU(),
            nn.BatchNorm1d(self.config.get('hidden_dims', [256, 128])[0]),
            nn.Dropout(self.config.get('dropout_rate', 0.1)),
            
            nn.Linear(self.config.get('hidden_dims', [256, 128])[0], self.config.get('hidden_dims', [256, 128])[1]),
            nn.ReLU(),
            nn.BatchNorm1d(self.config.get('hidden_dims', [256, 128])[1]),
            nn.Dropout(self.config.get('dropout_rate', 0.1)),
            
            nn.Linear(self.config.get('hidden_dims', [256, 128])[1], self.config.get('hidden_dims', [256, 128])[2]),
            nn.ReLU(),
            nn.BatchNorm1d(self.config.get('hidden_dims', [256, 128])[2])
        )
        
        # Metric-specific heads
        self.metric_heads = nn.ModuleDict({
            'view_completion': self._create_metric_head(),
            'like_rate': self._create_metric_head(),
            'share_rate': self._create_metric_head(),
            'comment_rate': self._create_metric_head(),
            'save_rate': self._create_metric_head(),
            'replay_rate': self._create_metric_head(),
            'engagement_score': self._create_metric_head(),
            'viral_potential': self._create_metric_head(output_dim=3)  # Low, Medium, High
        })
        
        # Attention mechanism for feature importance
        self.feature_attention = nn.Sequential(
            nn.Linear(self.config.get('hidden_dims', [256, 128])[2], 64),
            nn.Tanh(),
            nn.Linear(64, 4)  # Attention weights for each feature type
        )
    
    def _create_metric_head(self, output_dim: int = 1) -> nn.Module:
        """Create a metric prediction head."""
        return nn.Sequential(
            nn.Linear(self.config.get('hidden_dims', [256, 128])[2], 64),
            nn.ReLU(),
            nn.Dropout(self.config.get('dropout_rate', 0.1)),
            nn.Linear(64, output_dim),
            nn.Sigmoid() if output_dim == 1 else nn.Identity()
        )
    
    def forward(self, inputs: Dict[str, torch.Tensor]) -> Dict[str, torch.Tensor]:
        """
        Forward pass to predict engagement metrics.
        
        Args:
            inputs: Dictionary with feature tensors and optional platform_id
            
        Returns:
            Dictionary with predicted metrics
        """
        # Concatenate all features
        feature_list = []
        
        if 'visual_features' in inputs:
            feature_list.append(inputs['visual_features'])
        if 'audio_features' in inputs:
            feature_list.append(inputs['audio_features'])
        if 'temporal_features' in inputs:
            feature_list.append(inputs['temporal_features'])
        if 'emotion_features' in inputs:
            feature_list.append(inputs['emotion_features'])
        
        # Add platform embedding if available
        if self.config.get('custom_params', {}).get('use_platform_embedding', True) and 'platform_id' in inputs:
            platform_emb = self.platform_embedding(inputs['platform_id'])
            feature_list.append(platform_emb)
        
        # Concatenate features
        combined_features = torch.cat(feature_list, dim=-1)
        
        # Feature fusion
        fused_features = self.feature_fusion(combined_features)
        
        # Calculate feature attention weights
        attention_weights = F.softmax(self.feature_attention(fused_features), dim=-1)
        
        # Predict metrics
        predictions = {}
        for metric_name, head in self.metric_heads.items():
            predictions[metric_name] = head(fused_features)
        
        # Add attention weights to output
        predictions['feature_attention'] = attention_weights
        
        return predictions
    
    def predict_engagement(self, features: Dict[str, np.ndarray], 
                         platform: Optional[str] = None) -> EngagementMetrics:
        """
        Predict engagement metrics from features.
        
        Args:
            features: Dictionary of feature arrays
            platform: Optional platform name
            
        Returns:
            EngagementMetrics object
        """
        self.eval()
        
        # Convert features to tensors
        input_tensors = {}
        for key, value in features.items():
            if isinstance(value, np.ndarray):
                input_tensors[key] = torch.from_numpy(value).float().unsqueeze(0).to(self.device)
        
        # Add platform ID if specified
        if platform:
            platform_map = {
                'tiktok': 0,
                'instagram': 1,
                'youtube': 2,
                'twitter': 3,
                'facebook': 4
            }
            if platform.lower() in platform_map:
                input_tensors['platform_id'] = torch.tensor(
                    [platform_map[platform.lower()]]
                ).to(self.device)
        
        # Forward pass
        with torch.no_grad():
            predictions = self.forward(input_tensors)
        
        # Convert to metrics
        metrics = EngagementMetrics(
            view_completion_rate=predictions['view_completion'].item(),
            like_rate=predictions['like_rate'].item(),
            share_rate=predictions['share_rate'].item(),
            comment_rate=predictions['comment_rate'].item(),
            save_rate=predictions['save_rate'].item(),
            replay_rate=predictions['replay_rate'].item(),
            engagement_score=predictions['engagement_score'].item()
        )
        
        # Calculate viral potential
        viral_probs = F.softmax(predictions['viral_potential'], dim=-1).squeeze()
        metrics.viral_potential = (
            0.2 * viral_probs[0] +  # Low
            0.5 * viral_probs[1] +  # Medium
            1.0 * viral_probs[2]    # High
        ).item()
        
        return metrics
    
    def analyze_feature_importance(self, features: Dict[str, np.ndarray]) -> Dict[str, float]:
        """
        Analyze which features contribute most to engagement.
        
        Args:
            features: Dictionary of feature arrays
            
        Returns:
            Dictionary of feature importance scores
        """
        # Convert to tensors
        input_tensors = {}
        for key, value in features.items():
            if isinstance(value, np.ndarray):
                input_tensors[key] = torch.from_numpy(value).float().unsqueeze(0).to(self.device)
        
        # Get predictions with attention
        with torch.no_grad():
            predictions = self.forward(input_tensors)
        
        attention_weights = predictions['feature_attention'].squeeze().cpu().numpy()
        
        feature_names = ['visual', 'audio', 'temporal', 'emotion']
        importance = {
            name: float(weight) 
            for name, weight in zip(feature_names, attention_weights)
        }
        
        return importance
    
    def calculate_optimization_suggestions(self, 
                                         current_features: Dict[str, np.ndarray],
                                         target_metric: str = 'engagement_score') -> Dict[str, Any]:
        """
        Calculate suggestions for optimizing engagement.
        
        Args:
            current_features: Current content features
            target_metric: Metric to optimize
            
        Returns:
            Dictionary with optimization suggestions
        """
        # Get current predictions
        current_metrics = self.predict_engagement(current_features)
        current_value = getattr(current_metrics, target_metric)
        
        # Analyze feature importance
        importance = self.analyze_feature_importance(current_features)
        
        # Find areas for improvement
        suggestions = {
            'current_value': current_value,
            'target_metric': target_metric,
            'feature_importance': importance,
            'recommendations': []
        }
        
        # Generate recommendations based on feature importance
        sorted_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)
        
        for feature_name, importance_score in sorted_features[:2]:  # Top 2 features
            if feature_name == 'visual':
                suggestions['recommendations'].append({
                    'type': 'visual',
                    'importance': importance_score,
                    'suggestions': [
                        'Increase visual variety and transitions',
                        'Add more dynamic camera movements',
                        'Enhance color contrast and saturation'
                    ]
                })
            elif feature_name == 'audio':
                suggestions['recommendations'].append({
                    'type': 'audio',
                    'importance': importance_score,
                    'suggestions': [
                        'Add trending music or sounds',
                        'Improve audio quality and clarity',
                        'Sync audio peaks with visual highlights'
                    ]
                })
            elif feature_name == 'temporal':
                suggestions['recommendations'].append({
                    'type': 'temporal',
                    'importance': importance_score,
                    'suggestions': [
                        'Optimize pacing and rhythm',
                        'Add more frequent hooks',
                        'Create stronger opening and closing'
                    ]
                })
            elif feature_name == 'emotion':
                suggestions['recommendations'].append({
                    'type': 'emotion',
                    'importance': importance_score,
                    'suggestions': [
                        'Increase emotional peaks and valleys',
                        'Focus on engagement-driving emotions',
                        'Add surprising or unexpected moments'
                    ]
                })
        
        return suggestions
    
    def batch_predict(self, feature_list: List[Dict[str, np.ndarray]], 
                     platform: Optional[str] = None) -> List[EngagementMetrics]:
        """
        Predict engagement for multiple contents.
        
        Args:
            feature_list: List of feature dictionaries
            platform: Optional platform name
            
        Returns:
            List of EngagementMetrics
        """
        results = []
        
        for features in feature_list:
            metrics = self.predict_engagement(features, platform)
            results.append(metrics)
        
        return results
    
    def compare_variants(self, variants: List[Dict[str, np.ndarray]], 
                        platform: Optional[str] = None) -> Dict[str, Any]:
        """
        Compare engagement potential of content variants.
        
        Args:
            variants: List of feature dictionaries for each variant
            platform: Optional platform name
            
        Returns:
            Comparison results
        """
        # Predict for all variants
        predictions = self.batch_predict(variants, platform)
        
        # Find best variant for each metric
        comparison = {
            'num_variants': len(variants),
            'best_overall': 0,
            'best_by_metric': {},
            'rankings': {},
            'detailed_scores': []
        }
        
        # Analyze each metric
        metric_names = [
            'view_completion_rate', 'like_rate', 'share_rate',
            'comment_rate', 'save_rate', 'replay_rate',
            'engagement_score', 'viral_potential'
        ]
        
        for metric in metric_names:
            values = [getattr(pred, metric) for pred in predictions]
            best_idx = np.argmax(values)
            comparison['best_by_metric'][metric] = {
                'variant_index': int(best_idx),
                'score': float(values[best_idx])
            }
            
            # Ranking
            ranking = np.argsort(values)[::-1].tolist()
            comparison['rankings'][metric] = ranking
        
        # Overall best (by engagement score)
        engagement_scores = [pred.engagement_score for pred in predictions]
        comparison['best_overall'] = int(np.argmax(engagement_scores))
        
        # Detailed scores for each variant
        for i, pred in enumerate(predictions):
            comparison['detailed_scores'].append({
                'variant_index': i,
                'metrics': {
                    metric: float(getattr(pred, metric))
                    for metric in metric_names
                }
            })
        
        return comparison
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for engagement predictor."""
        # Forward pass
        predictions = self.forward(batch)
        
        # Calculate losses for each metric
        losses = {}
        total_loss = 0.0
        
        # Regression losses for rate metrics
        rate_metrics = ['view_completion', 'like_rate', 'share_rate', 
                       'comment_rate', 'save_rate', 'replay_rate', 
                       'engagement_score']
        
        for metric in rate_metrics:
            if f'{metric}_target' in batch:
                loss = F.mse_loss(
                    predictions[metric].squeeze(),
                    batch[f'{metric}_target']
                )
                losses[f'{metric}_loss'] = loss.item()
                total_loss += loss
        
        # Classification loss for viral potential
        if 'viral_potential_target' in batch:
            viral_loss = F.cross_entropy(
                predictions['viral_potential'],
                batch['viral_potential_target']
            )
            losses['viral_potential_loss'] = viral_loss.item()
            total_loss += viral_loss
        
        losses['total_loss'] = total_loss.item()
        
        # Backward pass
        total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for engagement predictor."""
        return self.train_step(batch)