"""
Emotion Performance Correlation System

This module analyzes the correlation between face/emotion metrics and 
video performance to identify success factors.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging
from datetime import datetime
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import pandas as pd
from collections import defaultdict

from ..core.base_model import BaseModel
from ..patterns.pattern_database import PatternDatabase


logger = logging.getLogger(__name__)


@dataclass
class PerformanceDataPoint:
    """Single data point linking emotions to performance"""
    video_id: str
    timestamp: datetime
    emotion_metrics: Dict[str, float]
    face_quality_metrics: Dict[str, float]
    performance_metrics: Dict[str, float]
    platform: str
    content_type: str
    duration: float
    metadata: Optional[Dict[str, Any]] = None
    

@dataclass
class CorrelationInsight:
    """Insight about emotion-performance correlation"""
    factor: str
    correlation_strength: float
    impact_direction: str  # 'positive', 'negative', 'neutral'
    confidence: float
    sample_size: int
    description: str
    recommendations: List[str]


class CorrelationNetwork(nn.Module):
    """Neural network for complex correlation analysis"""
    
    def __init__(self, input_dim: int = 256, hidden_dim: int = 512):
        super().__init__()
        
        # Feature encoder
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 2)
        )
        
        # Correlation analyzer with attention
        self.attention = nn.MultiheadAttention(
            hidden_dim // 2, num_heads=8, batch_first=True
        )
        
        # Performance predictor
        self.performance_predictor = nn.Sequential(
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.ReLU(),
            nn.Linear(hidden_dim // 4, 1),
            nn.Sigmoid()
        )
        
        # Factor importance predictor
        self.importance_predictor = nn.Sequential(
            nn.Linear(hidden_dim // 2, input_dim),
            nn.Softmax(dim=-1)
        )
        
    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        # Encode features
        encoded = self.encoder(x)
        
        # Self-attention for feature interactions
        attended, attention_weights = self.attention(
            encoded.unsqueeze(1), 
            encoded.unsqueeze(1), 
            encoded.unsqueeze(1)
        )
        attended = attended.squeeze(1)
        
        # Predict performance
        performance = self.performance_predictor(attended)
        
        # Predict feature importance
        importance = self.importance_predictor(attended)
        
        return {
            'performance': performance,
            'feature_importance': importance,
            'attention_weights': attention_weights
        }


class EmotionPerformanceCorrelator(BaseModel):
    """Analyzes correlations between emotions and performance"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        # Neural network
        self.model = CorrelationNetwork()
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=0.0001)
        
        # Pattern database
        self.pattern_db = PatternDatabase()
        
        # Performance history
        self.performance_history: List[PerformanceDataPoint] = []
        
        # Correlation cache
        self.correlation_cache: Dict[str, Dict[str, float]] = {}
        
        # Key metrics to track
        self.emotion_metrics = [
            'joy_intensity', 'surprise_intensity', 'excitement_intensity',
            'sadness_intensity', 'anger_intensity', 'fear_intensity',
            'emotion_diversity', 'emotion_transitions', 'peak_count',
            'emotional_arc_quality', 'valence_mean', 'arousal_mean'
        ]
        
        self.face_metrics = [
            'face_quality_avg', 'face_size_avg', 'face_position_consistency',
            'expression_clarity', 'face_angle_frontal', 'lighting_quality',
            'sharpness_avg', 'occlusion_avg'
        ]
        
        self.performance_metrics = [
            'engagement_rate', 'completion_rate', 'share_rate',
            'like_rate', 'comment_rate', 'viral_score'
        ]
        
        # Platform-specific correlation patterns
        self.platform_patterns = {
            'tiktok': {
                'key_factors': ['surprise_intensity', 'emotion_transitions', 'face_size_avg'],
                'threshold_performance': 0.7
            },
            'youtube': {
                'key_factors': ['emotional_arc_quality', 'expression_clarity', 'valence_mean'],
                'threshold_performance': 0.6
            },
            'instagram': {
                'key_factors': ['joy_intensity', 'face_quality_avg', 'lighting_quality'],
                'threshold_performance': 0.65
            }
        }
        
        # Success thresholds
        self.success_thresholds = {
            'high': 0.8,
            'medium': 0.6,
            'low': 0.4
        }
        
        # Feature scaler for normalization
        self.scaler = StandardScaler()
        
        # PCA for dimensionality reduction
        self.pca = PCA(n_components=0.95)  # Keep 95% variance
        
    def analyze_correlations(
        self,
        emotion_data: Dict[str, Any],
        face_data: Dict[str, Any],
        performance_data: Dict[str, float],
        platform: str = 'default',
        content_type: str = 'general'
    ) -> Dict[str, Any]:
        """Analyze correlations between metrics and performance"""
        
        try:
            # Extract and normalize metrics
            emotion_metrics = self._extract_emotion_metrics(emotion_data)
            face_metrics = self._extract_face_metrics(face_data)
            
            # Calculate direct correlations
            direct_correlations = self._calculate_direct_correlations(
                emotion_metrics, face_metrics, performance_data
            )
            
            # Find interaction effects
            interaction_effects = self._find_interaction_effects(
                emotion_metrics, face_metrics, performance_data
            )
            
            # Generate insights
            insights = self._generate_correlation_insights(
                direct_correlations, interaction_effects, platform
            )
            
            # Identify success factors
            success_factors = self._identify_success_factors(
                emotion_metrics, face_metrics, performance_data, platform
            )
            
            # Get platform-specific analysis
            platform_analysis = self._analyze_platform_patterns(
                emotion_metrics, face_metrics, performance_data, platform
            )
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                insights, success_factors, platform, content_type
            )
            
            return {
                'direct_correlations': direct_correlations,
                'interaction_effects': interaction_effects,
                'insights': insights,
                'success_factors': success_factors,
                'platform_analysis': platform_analysis,
                'recommendations': recommendations,
                'performance_prediction': self._predict_performance(
                    emotion_metrics, face_metrics, platform
                ),
                'optimization_opportunities': self._identify_optimization_opportunities(
                    emotion_metrics, face_metrics, insights
                )
            }
            
        except Exception as e:
            logger.error(f"Error analyzing correlations: {str(e)}")
            return {
                'error': str(e),
                'insights': [],
                'recommendations': []
            }
    
    def _extract_emotion_metrics(self, emotion_data: Dict[str, Any]) -> Dict[str, float]:
        """Extract normalized emotion metrics"""
        
        metrics = {}
        
        # Emotion intensities
        emotions = emotion_data.get('emotions', {})
        for emotion in ['joy', 'surprise', 'excitement', 'sadness', 'anger', 'fear']:
            metrics[f'{emotion}_intensity'] = emotions.get(emotion, 0.0)
        
        # Emotion diversity (entropy)
        if emotions:
            values = list(emotions.values())
            total = sum(values)
            if total > 0:
                probs = [v/total for v in values]
                entropy = -sum(p * np.log(p + 1e-10) for p in probs if p > 0)
                metrics['emotion_diversity'] = entropy / np.log(len(emotions))
            else:
                metrics['emotion_diversity'] = 0.0
        else:
            metrics['emotion_diversity'] = 0.0
        
        # Peak emotions
        peaks = emotion_data.get('peaks', [])
        metrics['peak_count'] = len(peaks)
        metrics['peak_intensity_avg'] = np.mean([p.get('intensity', 0) for p in peaks]) if peaks else 0.0
        
        # Emotional arc
        arc_data = emotion_data.get('arc', {})
        metrics['emotional_arc_quality'] = arc_data.get('quality', 0.5)
        metrics['emotion_transitions'] = arc_data.get('transitions', 0)
        
        # Valence and arousal
        metrics['valence_mean'] = emotion_data.get('valence_mean', 0.0)
        metrics['arousal_mean'] = emotion_data.get('arousal_mean', 0.0)
        metrics['valence_variance'] = emotion_data.get('valence_var', 0.0)
        metrics['arousal_variance'] = emotion_data.get('arousal_var', 0.0)
        
        return metrics
    
    def _extract_face_metrics(self, face_data: Dict[str, Any]) -> Dict[str, float]:
        """Extract normalized face quality metrics"""
        
        metrics = {}
        
        # Face quality
        quality_scores = face_data.get('quality_scores', {})
        metrics['face_quality_avg'] = quality_scores.get('overall', 0.5)
        metrics['expression_clarity'] = quality_scores.get('expression_clarity', 0.5)
        metrics['lighting_quality'] = quality_scores.get('lighting', 0.5)
        metrics['sharpness_avg'] = quality_scores.get('sharpness', 0.5)
        
        # Face positioning
        position_data = face_data.get('position', {})
        metrics['face_size_avg'] = position_data.get('size_ratio', 0.25)
        metrics['face_position_consistency'] = position_data.get('consistency', 0.5)
        
        # Face angles
        angle_data = face_data.get('angles', {})
        metrics['face_angle_frontal'] = 1.0 - (abs(angle_data.get('yaw', 0)) / 90)
        
        # Occlusion
        metrics['occlusion_avg'] = face_data.get('occlusion', 0.0)
        
        # Face count and dynamics
        metrics['face_count_avg'] = face_data.get('face_count_avg', 1.0)
        metrics['multi_face_interaction'] = face_data.get('multi_face_score', 0.0)
        
        return metrics
    
    def _calculate_direct_correlations(
        self,
        emotion_metrics: Dict[str, float],
        face_metrics: Dict[str, float],
        performance_data: Dict[str, float]
    ) -> Dict[str, Dict[str, float]]:
        """Calculate direct correlations between metrics and performance"""
        
        correlations = {}
        
        # Get primary performance metric
        primary_performance = performance_data.get('engagement_rate', 
                                                  performance_data.get('viral_score', 0.5))
        
        # Correlate each metric with performance
        all_metrics = {**emotion_metrics, **face_metrics}
        
        for metric_name, metric_value in all_metrics.items():
            # Add to history for correlation calculation
            self._add_to_correlation_history(metric_name, metric_value, primary_performance)
            
            # Calculate correlation if enough data
            if metric_name in self.correlation_cache and len(self.correlation_cache[metric_name]['values']) > 10:
                values = self.correlation_cache[metric_name]['values']
                performances = self.correlation_cache[metric_name]['performances']
                
                if len(values) > 2:
                    correlation, p_value = stats.pearsonr(values, performances)
                    
                    correlations[metric_name] = {
                        'correlation': correlation,
                        'p_value': p_value,
                        'significant': p_value < 0.05,
                        'strength': self._classify_correlation_strength(correlation),
                        'sample_size': len(values)
                    }
        
        return correlations
    
    def _add_to_correlation_history(self, metric_name: str, value: float, performance: float):
        """Add data point to correlation history"""
        
        if metric_name not in self.correlation_cache:
            self.correlation_cache[metric_name] = {
                'values': [],
                'performances': []
            }
        
        self.correlation_cache[metric_name]['values'].append(value)
        self.correlation_cache[metric_name]['performances'].append(performance)
        
        # Keep only recent data (last 1000 points)
        if len(self.correlation_cache[metric_name]['values']) > 1000:
            self.correlation_cache[metric_name]['values'] = self.correlation_cache[metric_name]['values'][-1000:]
            self.correlation_cache[metric_name]['performances'] = self.correlation_cache[metric_name]['performances'][-1000:]
    
    def _classify_correlation_strength(self, correlation: float) -> str:
        """Classify correlation strength"""
        
        abs_corr = abs(correlation)
        if abs_corr > 0.7:
            return 'strong'
        elif abs_corr > 0.4:
            return 'moderate'
        elif abs_corr > 0.2:
            return 'weak'
        else:
            return 'negligible'
    
    def _find_interaction_effects(
        self,
        emotion_metrics: Dict[str, float],
        face_metrics: Dict[str, float],
        performance_data: Dict[str, float]
    ) -> List[Dict[str, Any]]:
        """Find interaction effects between metrics"""
        
        interactions = []
        
        # Key interaction pairs to check
        interaction_pairs = [
            ('joy_intensity', 'face_quality_avg'),
            ('surprise_intensity', 'face_size_avg'),
            ('emotion_transitions', 'sharpness_avg'),
            ('emotional_arc_quality', 'expression_clarity'),
            ('peak_count', 'face_angle_frontal'),
            ('arousal_mean', 'lighting_quality')
        ]
        
        primary_performance = performance_data.get('engagement_rate', 0.5)
        
        for metric1, metric2 in interaction_pairs:
            if metric1 in emotion_metrics and metric2 in face_metrics:
                value1 = emotion_metrics.get(metric1, 0)
                value2 = face_metrics.get(metric2, 0)
                
                # Calculate interaction effect (simplified)
                interaction_value = value1 * value2
                
                # Determine effect type
                if value1 > 0.6 and value2 > 0.6 and primary_performance > 0.7:
                    effect_type = 'synergistic'
                    description = f"High {metric1} combined with high {metric2} drives strong performance"
                elif value1 < 0.3 or value2 < 0.3 and primary_performance < 0.4:
                    effect_type = 'limiting'
                    description = f"Low {metric1} or {metric2} limits performance"
                else:
                    effect_type = 'moderate'
                    description = f"{metric1} and {metric2} have moderate interaction"
                
                interactions.append({
                    'metrics': [metric1, metric2],
                    'interaction_strength': interaction_value,
                    'effect_type': effect_type,
                    'description': description,
                    'performance_impact': primary_performance
                })
        
        return sorted(interactions, key=lambda x: x['interaction_strength'], reverse=True)
    
    def _generate_correlation_insights(
        self,
        correlations: Dict[str, Dict[str, float]],
        interactions: List[Dict[str, Any]],
        platform: str
    ) -> List[CorrelationInsight]:
        """Generate actionable insights from correlations"""
        
        insights = []
        
        # Process direct correlations
        for metric, corr_data in correlations.items():
            if corr_data['significant'] and corr_data['strength'] in ['strong', 'moderate']:
                correlation = corr_data['correlation']
                
                # Determine impact direction
                if correlation > 0:
                    impact = 'positive'
                    action = 'increase'
                else:
                    impact = 'negative'
                    action = 'decrease'
                
                # Create insight
                insight = CorrelationInsight(
                    factor=metric,
                    correlation_strength=abs(correlation),
                    impact_direction=impact,
                    confidence=1.0 - corr_data['p_value'],
                    sample_size=corr_data['sample_size'],
                    description=f"{metric.replace('_', ' ').title()} has {corr_data['strength']} "
                               f"{impact} correlation with performance",
                    recommendations=[
                        f"{action.capitalize()} {metric.replace('_', ' ')} for better performance",
                        f"Focus on optimizing {metric.replace('_', ' ')} in your content"
                    ]
                )
                
                insights.append(insight)
        
        # Add platform-specific insights
        if platform in self.platform_patterns:
            key_factors = self.platform_patterns[platform]['key_factors']
            for factor in key_factors:
                if factor in correlations and correlations[factor]['significant']:
                    insights.append(
                        CorrelationInsight(
                            factor=factor,
                            correlation_strength=abs(correlations[factor]['correlation']),
                            impact_direction='positive' if correlations[factor]['correlation'] > 0 else 'negative',
                            confidence=0.9,
                            sample_size=correlations[factor]['sample_size'],
                            description=f"{factor} is particularly important for {platform}",
                            recommendations=[
                                f"Prioritize {factor} optimization for {platform} content"
                            ]
                        )
                    )
        
        # Sort by correlation strength
        insights.sort(key=lambda x: x.correlation_strength, reverse=True)
        
        return insights[:10]  # Top 10 insights
    
    def _identify_success_factors(
        self,
        emotion_metrics: Dict[str, float],
        face_metrics: Dict[str, float],
        performance_data: Dict[str, float],
        platform: str
    ) -> Dict[str, Any]:
        """Identify key factors for success"""
        
        all_metrics = {**emotion_metrics, **face_metrics}
        primary_performance = performance_data.get('engagement_rate', 0.5)
        
        # Categorize performance level
        if primary_performance > self.success_thresholds['high']:
            performance_level = 'high'
        elif primary_performance > self.success_thresholds['medium']:
            performance_level = 'medium'
        else:
            performance_level = 'low'
        
        # Find metrics that are notably high/low
        success_factors = {
            'performance_level': performance_level,
            'primary_drivers': [],
            'limiting_factors': [],
            'optimization_potential': []
        }
        
        # Analyze each metric
        for metric, value in all_metrics.items():
            # High value metrics in high-performing content
            if performance_level == 'high' and value > 0.7:
                success_factors['primary_drivers'].append({
                    'factor': metric,
                    'value': value,
                    'importance': 'high'
                })
            # Low value metrics in low-performing content
            elif performance_level == 'low' and value < 0.3:
                success_factors['limiting_factors'].append({
                    'factor': metric,
                    'value': value,
                    'improvement_needed': 0.5 - value
                })
            # Medium values with optimization potential
            elif 0.4 < value < 0.6:
                success_factors['optimization_potential'].append({
                    'factor': metric,
                    'current_value': value,
                    'target_value': 0.8,
                    'potential_gain': 0.8 - value
                })
        
        # Sort by importance/impact
        success_factors['primary_drivers'].sort(key=lambda x: x['value'], reverse=True)
        success_factors['limiting_factors'].sort(key=lambda x: x['improvement_needed'], reverse=True)
        success_factors['optimization_potential'].sort(key=lambda x: x['potential_gain'], reverse=True)
        
        return success_factors
    
    def _analyze_platform_patterns(
        self,
        emotion_metrics: Dict[str, float],
        face_metrics: Dict[str, float],
        performance_data: Dict[str, float],
        platform: str
    ) -> Dict[str, Any]:
        """Analyze platform-specific patterns"""
        
        if platform not in self.platform_patterns:
            return {'message': 'No platform-specific patterns available'}
        
        patterns = self.platform_patterns[platform]
        all_metrics = {**emotion_metrics, **face_metrics}
        
        analysis = {
            'platform': platform,
            'key_factor_analysis': [],
            'platform_alignment': 0.0,
            'recommendations': []
        }
        
        # Analyze key factors
        alignment_scores = []
        for factor in patterns['key_factors']:
            if factor in all_metrics:
                value = all_metrics[factor]
                
                # Determine if factor is optimized
                if value > 0.7:
                    status = 'optimized'
                    score = 1.0
                elif value > 0.5:
                    status = 'adequate'
                    score = 0.7
                else:
                    status = 'needs_improvement'
                    score = 0.3
                
                alignment_scores.append(score)
                
                analysis['key_factor_analysis'].append({
                    'factor': factor,
                    'value': value,
                    'status': status,
                    'importance': 'critical' if factor in patterns['key_factors'][:2] else 'high'
                })
        
        # Calculate overall platform alignment
        analysis['platform_alignment'] = np.mean(alignment_scores) if alignment_scores else 0.5
        
        # Generate platform-specific recommendations
        if analysis['platform_alignment'] < 0.7:
            for factor_analysis in analysis['key_factor_analysis']:
                if factor_analysis['status'] == 'needs_improvement':
                    analysis['recommendations'].append(
                        f"Improve {factor_analysis['factor']} - critical for {platform} success"
                    )
        
        return analysis
    
    def _predict_performance(
        self,
        emotion_metrics: Dict[str, float],
        face_metrics: Dict[str, float],
        platform: str
    ) -> Dict[str, float]:
        """Predict performance based on current metrics"""
        
        # Create feature vector
        all_metrics = {**emotion_metrics, **face_metrics}
        feature_names = list(all_metrics.keys())
        features = [all_metrics[name] for name in feature_names]
        
        # Add platform encoding
        platforms = ['tiktok', 'youtube', 'instagram', 'twitter', 'default']
        platform_features = [1.0 if p == platform else 0.0 for p in platforms]
        features.extend(platform_features)
        
        # Pad to fixed size
        feature_vector = np.zeros(256)
        feature_vector[:len(features)] = features
        
        # Get neural network prediction
        features_tensor = torch.FloatTensor(feature_vector).unsqueeze(0)
        
        self.model.eval()
        with torch.no_grad():
            outputs = self.model(features_tensor)
            performance_pred = outputs['performance'].item()
            feature_importance = outputs['feature_importance'].squeeze().numpy()
        
        # Map importance back to feature names
        important_features = []
        for i, name in enumerate(feature_names):
            if i < len(feature_importance):
                important_features.append({
                    'feature': name,
                    'importance': feature_importance[i]
                })
        
        # Sort by importance
        important_features.sort(key=lambda x: x['importance'], reverse=True)
        
        return {
            'predicted_performance': performance_pred,
            'confidence': min(0.9, performance_pred + 0.1),  # Slight confidence boost
            'key_features': important_features[:5],
            'performance_category': self._categorize_performance(performance_pred)
        }
    
    def _categorize_performance(self, score: float) -> str:
        """Categorize performance score"""
        
        if score > 0.8:
            return 'excellent'
        elif score > 0.6:
            return 'good'
        elif score > 0.4:
            return 'average'
        else:
            return 'poor'
    
    def _identify_optimization_opportunities(
        self,
        emotion_metrics: Dict[str, float],
        face_metrics: Dict[str, float],
        insights: List[CorrelationInsight]
    ) -> List[Dict[str, Any]]:
        """Identify specific optimization opportunities"""
        
        opportunities = []
        all_metrics = {**emotion_metrics, **face_metrics}
        
        # Find metrics with high impact but low current values
        for insight in insights:
            if insight.impact_direction == 'positive' and insight.factor in all_metrics:
                current_value = all_metrics[insight.factor]
                if current_value < 0.6:  # Room for improvement
                    potential_gain = (0.8 - current_value) * insight.correlation_strength
                    
                    opportunities.append({
                        'metric': insight.factor,
                        'current_value': current_value,
                        'target_value': 0.8,
                        'potential_performance_gain': potential_gain,
                        'effort_estimate': self._estimate_optimization_effort(insight.factor),
                        'priority': self._calculate_priority(potential_gain, insight.factor)
                    })
        
        # Sort by priority
        opportunities.sort(key=lambda x: x['priority'], reverse=True)
        
        return opportunities[:5]  # Top 5 opportunities
    
    def _estimate_optimization_effort(self, metric: str) -> str:
        """Estimate effort required to optimize a metric"""
        
        low_effort = ['joy_intensity', 'face_size_avg', 'emotion_transitions']
        medium_effort = ['face_quality_avg', 'expression_clarity', 'peak_count']
        high_effort = ['emotional_arc_quality', 'lighting_quality', 'multi_face_interaction']
        
        if metric in low_effort:
            return 'low'
        elif metric in medium_effort:
            return 'medium'
        elif metric in high_effort:
            return 'high'
        else:
            return 'medium'
    
    def _calculate_priority(self, potential_gain: float, metric: str) -> float:
        """Calculate optimization priority"""
        
        effort = self._estimate_optimization_effort(metric)
        effort_multiplier = {'low': 1.5, 'medium': 1.0, 'high': 0.7}
        
        return potential_gain * effort_multiplier.get(effort, 1.0)
    
    def _generate_recommendations(
        self,
        insights: List[CorrelationInsight],
        success_factors: Dict[str, Any],
        platform: str,
        content_type: str
    ) -> List[str]:
        """Generate actionable recommendations"""
        
        recommendations = []
        
        # Based on insights
        for insight in insights[:3]:  # Top 3 insights
            if insight.impact_direction == 'positive':
                recommendations.extend(insight.recommendations)
        
        # Based on limiting factors
        for factor in success_factors['limiting_factors'][:2]:  # Top 2 limiting factors
            metric_name = factor['factor'].replace('_', ' ')
            recommendations.append(
                f"Improve {metric_name} - currently limiting performance"
            )
        
        # Platform-specific recommendations
        if platform in self.platform_patterns:
            key_factors = self.platform_patterns[platform]['key_factors']
            recommendations.append(
                f"For {platform}, focus on: {', '.join(f.replace('_', ' ') for f in key_factors[:3])}"
            )
        
        # Content type specific
        content_recommendations = {
            'tutorial': "Maintain high expression clarity and consistent emotional arc",
            'entertainment': "Maximize emotion transitions and surprise peaks",
            'vlog': "Balance face quality with authentic emotions",
            'reaction': "Emphasize surprise and joy with clear facial expressions"
        }
        
        if content_type in content_recommendations:
            recommendations.append(content_recommendations[content_type])
        
        # Remove duplicates and limit
        seen = set()
        unique_recommendations = []
        for rec in recommendations:
            if rec not in seen:
                seen.add(rec)
                unique_recommendations.append(rec)
        
        return unique_recommendations[:7]  # Top 7 recommendations
    
    def learn_from_performance(
        self,
        video_id: str,
        emotion_metrics: Dict[str, float],
        face_metrics: Dict[str, float],
        performance_metrics: Dict[str, float],
        platform: str,
        content_type: str,
        duration: float
    ):
        """Learn from actual performance data"""
        
        # Create data point
        data_point = PerformanceDataPoint(
            video_id=video_id,
            timestamp=datetime.now(),
            emotion_metrics=emotion_metrics,
            face_quality_metrics=face_metrics,
            performance_metrics=performance_metrics,
            platform=platform,
            content_type=content_type,
            duration=duration
        )
        
        # Add to history
        self.performance_history.append(data_point)
        
        # Update neural network
        all_metrics = {**emotion_metrics, **face_metrics}
        features = [all_metrics.get(name, 0.0) for name in self.emotion_metrics + self.face_metrics]
        
        # Add platform encoding
        platforms = ['tiktok', 'youtube', 'instagram', 'twitter', 'default']
        platform_features = [1.0 if p == platform else 0.0 for p in platforms]
        features.extend(platform_features)
        
        # Pad to fixed size
        feature_vector = np.zeros(256)
        feature_vector[:len(features)] = features
        
        # Create target (primary performance metric)
        target = performance_metrics.get('engagement_rate', 
                                       performance_metrics.get('viral_score', 0.5))
        
        # Train model
        features_tensor = torch.FloatTensor(feature_vector).unsqueeze(0)
        target_tensor = torch.FloatTensor([target]).unsqueeze(0)
        
        self.model.train()
        self.optimizer.zero_grad()
        
        outputs = self.model(features_tensor)
        loss = F.mse_loss(outputs['performance'], target_tensor)
        
        loss.backward()
        self.optimizer.step()
        
        # Update correlation cache
        for metric_name, value in all_metrics.items():
            self._add_to_correlation_history(metric_name, value, target)
        
        # Store successful patterns
        if target > 0.8:  # High performance
            self._store_success_pattern(emotion_metrics, face_metrics, platform, content_type)
            
        logger.info(f"Learned from video {video_id} with performance {target:.2f}")
    
    def _store_success_pattern(
        self,
        emotion_metrics: Dict[str, float],
        face_metrics: Dict[str, float],
        platform: str,
        content_type: str
    ):
        """Store successful metric patterns"""
        
        pattern = {
            'emotion_metrics': emotion_metrics,
            'face_metrics': face_metrics,
            'platform': platform,
            'content_type': content_type,
            'timestamp': datetime.now()
        }
        
        self.pattern_db.add_pattern('success_correlation', pattern)
    
    def get_historical_analysis(
        self,
        platform: Optional[str] = None,
        content_type: Optional[str] = None,
        time_period_days: int = 30
    ) -> Dict[str, Any]:
        """Get historical correlation analysis"""
        
        # Filter data points
        filtered_data = self.performance_history
        if platform:
            filtered_data = [d for d in filtered_data if d.platform == platform]
        if content_type:
            filtered_data = [d for d in filtered_data if d.content_type == content_type]
        
        if not filtered_data:
            return {'message': 'No historical data available'}
        
        # Aggregate metrics
        emotion_aggregates = defaultdict(list)
        face_aggregates = defaultdict(list)
        performance_aggregates = defaultdict(list)
        
        for data_point in filtered_data:
            for metric, value in data_point.emotion_metrics.items():
                emotion_aggregates[metric].append(value)
            for metric, value in data_point.face_quality_metrics.items():
                face_aggregates[metric].append(value)
            for metric, value in data_point.performance_metrics.items():
                performance_aggregates[metric].append(value)
        
        # Calculate trends
        trends = {
            'emotion_trends': {},
            'face_trends': {},
            'performance_trends': {}
        }
        
        for metric, values in emotion_aggregates.items():
            if len(values) > 2:
                trend = np.polyfit(range(len(values)), values, 1)[0]
                trends['emotion_trends'][metric] = {
                    'direction': 'increasing' if trend > 0 else 'decreasing',
                    'strength': abs(trend),
                    'current_avg': np.mean(values[-10:]) if len(values) > 10 else np.mean(values)
                }
        
        return {
            'data_points': len(filtered_data),
            'trends': trends,
            'top_correlations': self._get_top_historical_correlations(filtered_data),
            'success_patterns': self._identify_historical_patterns(filtered_data)
        }
    
    def _get_top_historical_correlations(
        self,
        data_points: List[PerformanceDataPoint]
    ) -> List[Dict[str, Any]]:
        """Get top correlations from historical data"""
        
        if len(data_points) < 10:
            return []
        
        # Prepare data for correlation analysis
        all_metrics = {}
        performances = []
        
        for dp in data_points:
            performances.append(
                dp.performance_metrics.get('engagement_rate', 0.5)
            )
        
        # Collect all metric values
        metric_names = set()
        for dp in data_points:
            metric_names.update(dp.emotion_metrics.keys())
            metric_names.update(dp.face_quality_metrics.keys())
        
        correlations = []
        for metric in metric_names:
            values = []
            for dp in data_points:
                value = dp.emotion_metrics.get(metric, 
                        dp.face_quality_metrics.get(metric, 0.0))
                values.append(value)
            
            if len(set(values)) > 1:  # Avoid constant values
                corr, p_value = stats.pearsonr(values, performances)
                if p_value < 0.05:  # Significant
                    correlations.append({
                        'metric': metric,
                        'correlation': corr,
                        'p_value': p_value,
                        'sample_size': len(values)
                    })
        
        # Sort by absolute correlation
        correlations.sort(key=lambda x: abs(x['correlation']), reverse=True)
        
        return correlations[:10]
    
    def _identify_historical_patterns(
        self,
        data_points: List[PerformanceDataPoint]
    ) -> List[Dict[str, Any]]:
        """Identify patterns in historical high-performing content"""
        
        # Filter high performers
        high_performers = [
            dp for dp in data_points
            if dp.performance_metrics.get('engagement_rate', 0) > 0.7
        ]
        
        if not high_performers:
            return []
        
        patterns = []
        
        # Common emotion patterns
        emotion_patterns = defaultdict(list)
        for dp in high_performers:
            for metric, value in dp.emotion_metrics.items():
                if value > 0.7:  # High value
                    emotion_patterns[metric].append(value)
        
        for metric, values in emotion_patterns.items():
            if len(values) > len(high_performers) * 0.5:  # Common in >50% of high performers
                patterns.append({
                    'type': 'emotion',
                    'metric': metric,
                    'average_value': np.mean(values),
                    'frequency': len(values) / len(high_performers),
                    'description': f"High {metric} common in successful content"
                })
        
        return patterns