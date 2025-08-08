"""
Batch Learner - Learns patterns and optimizations from batch processing results
"""

import logging
import numpy as np
from typing import List, Dict, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA

logger = logging.getLogger(__name__)

@dataclass
class BatchInsight:
    """Insight learned from batch processing"""
    insight_type: str
    description: str
    confidence: float
    affected_videos: List[str]
    improvement_potential: float
    recommendations: List[str] = field(default_factory=list)
    

class BatchLearningModel(nn.Module):
    """Neural network for learning batch patterns"""
    
    def __init__(self, input_dim: int = 128, hidden_dim: int = 64):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU()
        )
        
        self.pattern_predictor = nn.Linear(hidden_dim // 2, 10)  # 10 pattern types
        self.success_predictor = nn.Linear(hidden_dim // 2, 1)
        
    def forward(self, x):
        encoded = self.encoder(x)
        patterns = torch.softmax(self.pattern_predictor(encoded), dim=-1)
        success = torch.sigmoid(self.success_predictor(encoded))
        return patterns, success
        

class BatchLearner:
    """
    Learns from batch processing results to improve future batches
    """
    
    def __init__(
        self,
        learning_rate: float = 0.001,
        min_batch_size: int = 5,
        pattern_threshold: float = 0.7
    ):
        self.learning_rate = learning_rate
        self.min_batch_size = min_batch_size
        self.pattern_threshold = pattern_threshold
        
        # Learning models
        self.batch_model = BatchLearningModel()
        self.optimizer = torch.optim.Adam(
            self.batch_model.parameters(),
            lr=learning_rate
        )
        
        # Pattern storage
        self.learned_patterns: Dict[str, Dict[str, Any]] = defaultdict(dict)
        self.platform_insights: Dict[str, List[BatchInsight]] = defaultdict(list)
        self.optimization_history: List[Dict[str, Any]] = []
        
        # Performance tracking
        self.batch_performance: Dict[str, List[float]] = defaultdict(list)
        
        logger.info("Initialized Batch Learner")
        
    async def update_from_batch(
        self,
        video_results: List[Any],  # ProcessingResult objects
        platform_target: str
    ) -> List[BatchInsight]:
        """
        Update learning from batch results
        
        Args:
            video_results: Results from batch processing
            platform_target: Target platform for the batch
            
        Returns:
            List of insights learned from the batch
        """
        if len(video_results) < self.min_batch_size:
            return []
            
        # Extract features from results
        batch_features = self._extract_batch_features(video_results)
        
        # Analyze patterns
        pattern_analysis = self._analyze_patterns(video_results, batch_features)
        
        # Identify successful strategies
        successful_strategies = self._identify_successful_strategies(
            video_results,
            pattern_analysis
        )
        
        # Generate insights
        insights = self._generate_insights(
            video_results,
            pattern_analysis,
            successful_strategies,
            platform_target
        )
        
        # Update learning model
        await self._update_model(batch_features, video_results)
        
        # Store insights
        self.platform_insights[platform_target].extend(insights)
        
        # Update optimization history
        self._update_optimization_history(
            video_results,
            insights,
            platform_target
        )
        
        return insights
        
    def _extract_batch_features(
        self,
        video_results: List[Any]
    ) -> np.ndarray:
        """Extract features from batch results"""
        features = []
        
        for result in video_results:
            video_features = []
            
            # Success score
            video_features.append(result.success_score)
            
            # Pattern counts
            pattern_counts = defaultdict(int)
            for pattern in result.patterns_detected:
                pattern_counts[pattern] += 1
                
            # Normalize pattern counts to fixed-size vector
            pattern_vector = np.zeros(10)  # 10 pattern types
            for i, (pattern, count) in enumerate(pattern_counts.items()):
                if i < 10:
                    pattern_vector[i] = count
                    
            video_features.extend(pattern_vector)
            
            # Processing time (normalized)
            video_features.append(result.processing_time / 300.0)  # Normalize by 5 minutes
            
            # Number of optimizations applied
            opt_count = len(result.optimization_applied.get('optimizations', []))
            video_features.append(opt_count / 10.0)  # Normalize by 10
            
            # Shared insights count
            video_features.append(len(result.shared_insights) / 5.0)  # Normalize by 5
            
            features.append(video_features)
            
        return np.array(features, dtype=np.float32)
        
    def _analyze_patterns(
        self,
        video_results: List[Any],
        batch_features: np.ndarray
    ) -> Dict[str, Any]:
        """Analyze patterns in batch results"""
        analysis = {
            'common_patterns': self._find_common_patterns(video_results),
            'success_correlations': self._analyze_success_correlations(
                video_results,
                batch_features
            ),
            'optimization_effectiveness': self._analyze_optimization_effectiveness(
                video_results
            ),
            'cluster_analysis': self._perform_cluster_analysis(batch_features)
        }
        
        return analysis
        
    def _find_common_patterns(
        self,
        video_results: List[Any]
    ) -> Dict[str, float]:
        """Find patterns common across the batch"""
        pattern_counts = defaultdict(int)
        pattern_success = defaultdict(list)
        
        for result in video_results:
            for pattern in result.patterns_detected:
                pattern_counts[pattern] += 1
                pattern_success[pattern].append(result.success_score)
                
        # Calculate pattern prevalence and average success
        common_patterns = {}
        total_videos = len(video_results)
        
        for pattern, count in pattern_counts.items():
            prevalence = count / total_videos
            avg_success = np.mean(pattern_success[pattern])
            
            if prevalence >= 0.3:  # Present in at least 30% of videos
                common_patterns[pattern] = {
                    'prevalence': prevalence,
                    'average_success': avg_success,
                    'impact': prevalence * avg_success
                }
                
        return common_patterns
        
    def _analyze_success_correlations(
        self,
        video_results: List[Any],
        batch_features: np.ndarray
    ) -> Dict[str, float]:
        """Analyze what correlates with success"""
        success_scores = np.array([r.success_score for r in video_results])
        
        correlations = {}
        
        # Correlate features with success
        feature_names = [
            'processing_time', 'optimization_count', 'shared_insights_count'
        ]
        
        for i, name in enumerate(feature_names):
            if i + 11 < batch_features.shape[1]:  # Skip pattern features
                feature_values = batch_features[:, i + 11]
                correlation = np.corrcoef(feature_values, success_scores)[0, 1]
                correlations[name] = correlation
                
        # Analyze pattern correlations
        for result in video_results:
            for pattern in result.patterns_detected:
                if pattern not in correlations:
                    correlations[pattern] = []
                correlations[pattern].append(result.success_score)
                
        # Average pattern correlations
        pattern_correlations = {}
        for pattern, scores in correlations.items():
            if isinstance(scores, list) and len(scores) >= 3:
                # Calculate correlation with presence/absence
                presence = np.array([
                    1 if pattern in r.patterns_detected else 0
                    for r in video_results
                ])
                correlation = np.corrcoef(presence, success_scores)[0, 1]
                pattern_correlations[pattern] = correlation
                
        return pattern_correlations
        
    def _analyze_optimization_effectiveness(
        self,
        video_results: List[Any]
    ) -> Dict[str, float]:
        """Analyze effectiveness of different optimizations"""
        optimization_impacts = defaultdict(list)
        
        for result in video_results:
            if 'optimizations' in result.optimization_applied:
                for opt in result.optimization_applied['optimizations']:
                    opt_type = opt.get('type', 'unknown')
                    # Estimate impact based on success score
                    impact = result.success_score * opt.get('confidence', 1.0)
                    optimization_impacts[opt_type].append(impact)
                    
        # Calculate average effectiveness
        effectiveness = {}
        for opt_type, impacts in optimization_impacts.items():
            if impacts:
                effectiveness[opt_type] = {
                    'average_impact': np.mean(impacts),
                    'consistency': 1.0 - np.std(impacts),
                    'frequency': len(impacts) / len(video_results)
                }
                
        return effectiveness
        
    def _perform_cluster_analysis(
        self,
        batch_features: np.ndarray
    ) -> Dict[str, Any]:
        """Perform clustering to find video groups"""
        if len(batch_features) < 3:
            return {}
            
        # Reduce dimensions if needed
        if batch_features.shape[1] > 10:
            pca = PCA(n_components=10)
            reduced_features = pca.fit_transform(batch_features)
        else:
            reduced_features = batch_features
            
        # Determine optimal number of clusters
        n_clusters = min(5, len(batch_features) // 3)
        
        # Perform clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        labels = kmeans.fit_predict(reduced_features)
        
        # Analyze clusters
        cluster_info = {}
        for i in range(n_clusters):
            cluster_indices = np.where(labels == i)[0]
            cluster_features = batch_features[cluster_indices]
            
            cluster_info[f'cluster_{i}'] = {
                'size': len(cluster_indices),
                'average_success': np.mean(cluster_features[:, 0]),
                'feature_centroid': cluster_features.mean(axis=0).tolist()
            }
            
        return cluster_info
        
    def _identify_successful_strategies(
        self,
        video_results: List[Any],
        pattern_analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Identify strategies that led to success"""
        strategies = []
        
        # Find high-performing videos
        success_threshold = np.percentile(
            [r.success_score for r in video_results],
            75  # Top 25%
        )
        
        successful_videos = [
            r for r in video_results
            if r.success_score >= success_threshold
        ]
        
        if not successful_videos:
            return strategies
            
        # Analyze what made them successful
        # Strategy 1: Common patterns in successful videos
        successful_patterns = defaultdict(int)
        for video in successful_videos:
            for pattern in video.patterns_detected:
                successful_patterns[pattern] += 1
                
        for pattern, count in successful_patterns.items():
            if count >= len(successful_videos) * 0.6:  # 60% prevalence
                strategies.append({
                    'type': 'pattern_usage',
                    'pattern': pattern,
                    'prevalence': count / len(successful_videos),
                    'success_rate': pattern_analysis['common_patterns'].get(
                        pattern, {}
                    ).get('average_success', 0.0)
                })
                
        # Strategy 2: Optimization combinations
        optimization_combos = defaultdict(int)
        for video in successful_videos:
            if 'optimizations' in video.optimization_applied:
                opt_types = tuple(sorted([
                    opt['type'] for opt in video.optimization_applied['optimizations']
                ]))
                optimization_combos[opt_types] += 1
                
        for combo, count in optimization_combos.items():
            if count >= 2:  # At least 2 videos used this combo
                strategies.append({
                    'type': 'optimization_combo',
                    'optimizations': list(combo),
                    'success_count': count
                })
                
        return strategies
        
    def _generate_insights(
        self,
        video_results: List[Any],
        pattern_analysis: Dict[str, Any],
        successful_strategies: List[Dict[str, Any]],
        platform_target: str
    ) -> List[BatchInsight]:
        """Generate actionable insights from analysis"""
        insights = []
        
        # Insight 1: Most impactful patterns
        if pattern_analysis['common_patterns']:
            top_patterns = sorted(
                pattern_analysis['common_patterns'].items(),
                key=lambda x: x[1]['impact'],
                reverse=True
            )[:3]
            
            for pattern, info in top_patterns:
                insight = BatchInsight(
                    insight_type='high_impact_pattern',
                    description=f"Pattern '{pattern}' shows high impact "
                               f"(present in {info['prevalence']:.0%} of videos, "
                               f"avg success: {info['average_success']:.2f})",
                    confidence=info['prevalence'],
                    affected_videos=[
                        r.video_path for r in video_results
                        if pattern in r.patterns_detected
                    ],
                    improvement_potential=info['impact'],
                    recommendations=[
                        f"Apply '{pattern}' pattern to videos scoring below "
                        f"{info['average_success']:.2f}"
                    ]
                )
                insights.append(insight)
                
        # Insight 2: Optimization effectiveness
        if pattern_analysis['optimization_effectiveness']:
            effective_opts = sorted(
                pattern_analysis['optimization_effectiveness'].items(),
                key=lambda x: x[1]['average_impact'],
                reverse=True
            )[:2]
            
            for opt_type, info in effective_opts:
                insight = BatchInsight(
                    insight_type='effective_optimization',
                    description=f"Optimization '{opt_type}' shows "
                               f"{info['average_impact']:.2f} average impact",
                    confidence=info['consistency'],
                    affected_videos=[
                        r.video_path for r in video_results
                        if any(opt.get('type') == opt_type
                              for opt in r.optimization_applied.get('optimizations', []))
                    ],
                    improvement_potential=info['average_impact'],
                    recommendations=[
                        f"Prioritize '{opt_type}' optimization for {platform_target} content"
                    ]
                )
                insights.append(insight)
                
        # Insight 3: Successful strategy combinations
        for strategy in successful_strategies[:2]:
            if strategy['type'] == 'optimization_combo':
                insight = BatchInsight(
                    insight_type='successful_combination',
                    description=f"Combination of {', '.join(strategy['optimizations'])} "
                               f"optimizations led to success in {strategy['success_count']} videos",
                    confidence=0.8,
                    affected_videos=[],  # Would need to track
                    improvement_potential=0.25,
                    recommendations=[
                        f"Apply this optimization combination to similar content"
                    ]
                )
                insights.append(insight)
                
        # Insight 4: Cluster-based insights
        if 'cluster_analysis' in pattern_analysis and pattern_analysis['cluster_analysis']:
            clusters = pattern_analysis['cluster_analysis']
            best_cluster = max(
                clusters.items(),
                key=lambda x: x[1]['average_success']
            )
            
            insight = BatchInsight(
                insight_type='cluster_performance',
                description=f"Videos in {best_cluster[0]} show "
                           f"{best_cluster[1]['average_success']:.2f} average success",
                confidence=0.7,
                affected_videos=[],  # Would need cluster membership
                improvement_potential=0.2,
                recommendations=[
                    "Analyze characteristics of high-performing cluster",
                    "Apply similar processing to other videos"
                ]
            )
            insights.append(insight)
            
        return insights
        
    async def _update_model(
        self,
        batch_features: np.ndarray,
        video_results: List[Any]
    ):
        """Update the learning model with batch results"""
        # Convert to tensors
        features_tensor = torch.FloatTensor(batch_features)
        success_scores = torch.FloatTensor([
            r.success_score for r in video_results
        ]).unsqueeze(1)
        
        # Forward pass
        pattern_predictions, success_predictions = self.batch_model(features_tensor)
        
        # Calculate loss
        success_loss = F.mse_loss(success_predictions, success_scores)
        
        # Pattern loss (would need actual pattern labels)
        # For now, use a placeholder
        pattern_loss = torch.tensor(0.0)
        
        total_loss = success_loss + 0.1 * pattern_loss
        
        # Backward pass
        self.optimizer.zero_grad()
        total_loss.backward()
        self.optimizer.step()
        
        logger.debug(f"Model updated with loss: {total_loss.item():.4f}")
        
    def _update_optimization_history(
        self,
        video_results: List[Any],
        insights: List[BatchInsight],
        platform_target: str
    ):
        """Update optimization history for future reference"""
        history_entry = {
            'timestamp': datetime.now(),
            'platform': platform_target,
            'batch_size': len(video_results),
            'average_success': np.mean([r.success_score for r in video_results]),
            'insights_generated': len(insights),
            'top_patterns': self._get_top_patterns(video_results),
            'optimization_stats': self._get_optimization_stats(video_results)
        }
        
        self.optimization_history.append(history_entry)
        
        # Track batch performance
        self.batch_performance[platform_target].append(
            history_entry['average_success']
        )
        
        # Limit history size
        if len(self.optimization_history) > 1000:
            self.optimization_history = self.optimization_history[-500:]
            
    def _get_top_patterns(
        self,
        video_results: List[Any]
    ) -> List[str]:
        """Get most common patterns from results"""
        pattern_counts = defaultdict(int)
        
        for result in video_results:
            for pattern in result.patterns_detected:
                pattern_counts[pattern] += 1
                
        # Sort by frequency
        sorted_patterns = sorted(
            pattern_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return [p[0] for p in sorted_patterns[:5]]
        
    def _get_optimization_stats(
        self,
        video_results: List[Any]
    ) -> Dict[str, Any]:
        """Get statistics about optimizations applied"""
        total_optimizations = 0
        optimization_types = defaultdict(int)
        
        for result in video_results:
            if 'optimizations' in result.optimization_applied:
                opts = result.optimization_applied['optimizations']
                total_optimizations += len(opts)
                
                for opt in opts:
                    optimization_types[opt.get('type', 'unknown')] += 1
                    
        return {
            'total_applied': total_optimizations,
            'average_per_video': total_optimizations / len(video_results),
            'type_distribution': dict(optimization_types)
        }
        
    def get_platform_recommendations(
        self,
        platform: str,
        content_type: Optional[str] = None
    ) -> List[str]:
        """Get recommendations for a specific platform"""
        recommendations = []
        
        # Get platform-specific insights
        if platform in self.platform_insights:
            recent_insights = self.platform_insights[platform][-10:]
            
            # Aggregate recommendations
            recommendation_counts = defaultdict(int)
            for insight in recent_insights:
                for rec in insight.recommendations:
                    recommendation_counts[rec] += 1
                    
            # Sort by frequency
            sorted_recs = sorted(
                recommendation_counts.items(),
                key=lambda x: x[1],
                reverse=True
            )
            
            recommendations = [rec[0] for rec in sorted_recs[:5]]
            
        # Add general recommendations based on performance
        if platform in self.batch_performance:
            recent_performance = self.batch_performance[platform][-10:]
            if recent_performance:
                avg_performance = np.mean(recent_performance)
                
                if avg_performance < 0.5:
                    recommendations.append(
                        f"Consider applying more aggressive optimizations for {platform}"
                    )
                elif avg_performance > 0.8:
                    recommendations.append(
                        f"Current strategy working well for {platform}, maintain approach"
                    )
                    
        return recommendations
        
    def get_learning_summary(self) -> Dict[str, Any]:
        """Get summary of learned insights"""
        summary = {
            'total_batches_processed': len(self.optimization_history),
            'platforms_analyzed': list(self.platform_insights.keys()),
            'total_insights': sum(
                len(insights) for insights in self.platform_insights.values()
            ),
            'average_performance_by_platform': {
                platform: np.mean(scores) if scores else 0.0
                for platform, scores in self.batch_performance.items()
            },
            'most_effective_patterns': self._get_most_effective_patterns(),
            'optimization_trends': self._analyze_optimization_trends()
        }
        
        return summary
        
    def _get_most_effective_patterns(self) -> List[Dict[str, float]]:
        """Get patterns that consistently lead to success"""
        pattern_effectiveness = defaultdict(list)
        
        for entry in self.optimization_history[-100:]:
            # This would need actual pattern effectiveness tracking
            # For now, return placeholder
            pass
            
        return []
        
    def _analyze_optimization_trends(self) -> Dict[str, Any]:
        """Analyze trends in optimization usage"""
        if not self.optimization_history:
            return {}
            
        recent_history = self.optimization_history[-50:]
        
        # Track optimization usage over time
        optimization_timeline = []
        for entry in recent_history:
            opt_stats = entry.get('optimization_stats', {})
            optimization_timeline.append({
                'timestamp': entry['timestamp'],
                'total': opt_stats.get('total_applied', 0),
                'types': opt_stats.get('type_distribution', {})
            })
            
        return {
            'timeline': optimization_timeline,
            'trend': 'increasing' if optimization_timeline and 
                     optimization_timeline[-1]['total'] > optimization_timeline[0]['total']
                     else 'stable'
        }