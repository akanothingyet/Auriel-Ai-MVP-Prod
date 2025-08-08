"""
Pattern correlation engine for feedback analysis.
"""

from typing import Dict, Any, List, Optional, Tuple, Set
from datetime import datetime, timedelta
import numpy as np
from scipy import stats
from scipy.spatial.distance import cosine
from collections import defaultdict
import logging

from ..storage.database import get_session
from ..storage.schema import PerformanceMetric, VideoClip, FeedbackEntry
from ..processing.normalization import MetricNormalizer

logger = logging.getLogger(__name__)


class PatternCorrelator:
    """Finds correlations between metrics, feedback, and performance patterns."""
    
    def __init__(self):
        """Initialize pattern correlator."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.normalizer = MetricNormalizer()
    
    def correlate_metrics(
        self,
        platform: str,
        metric_pairs: Optional[List[Tuple[str, str]]] = None,
        min_samples: int = 30,
        time_window_days: int = 30
    ) -> Dict[str, Any]:
        """Find correlations between different metrics.
        
        Args:
            platform: Platform to analyze
            metric_pairs: Specific metric pairs to analyze (if None, analyze all)
            min_samples: Minimum samples required
            time_window_days: Time window for analysis
            
        Returns:
            Correlation analysis results
        """
        cutoff_date = datetime.utcnow() - timedelta(days=time_window_days)
        
        with get_session() as session:
            # Get all metrics for platform
            metrics_data = session.query(
                PerformanceMetric.video_clip_id,
                PerformanceMetric.metric_type,
                PerformanceMetric.value,
                PerformanceMetric.recorded_at
            ).filter(
                PerformanceMetric.platform == platform,
                PerformanceMetric.recorded_at >= cutoff_date
            ).all()
            
            # Group by video clip and metric type
            clip_metrics = defaultdict(lambda: defaultdict(list))
            for clip_id, metric_type, value, _ in metrics_data:
                clip_metrics[clip_id][metric_type].append(value)
            
            # Get unique metric types
            all_metric_types = set()
            for metrics in clip_metrics.values():
                all_metric_types.update(metrics.keys())
            
            # Determine pairs to analyze
            if metric_pairs is None:
                # Generate all pairs
                metric_types_list = sorted(all_metric_types)
                metric_pairs = [
                    (m1, m2) for i, m1 in enumerate(metric_types_list)
                    for m2 in metric_types_list[i+1:]
                ]
            
            # Calculate correlations
            correlations = []
            
            for metric1, metric2 in metric_pairs:
                # Get clips that have both metrics
                valid_clips = [
                    clip_id for clip_id, metrics in clip_metrics.items()
                    if metric1 in metrics and metric2 in metrics
                ]
                
                if len(valid_clips) < min_samples:
                    continue
                
                # Extract paired values
                values1 = []
                values2 = []
                
                for clip_id in valid_clips:
                    # Use mean if multiple values
                    v1 = np.mean(clip_metrics[clip_id][metric1])
                    v2 = np.mean(clip_metrics[clip_id][metric2])
                    values1.append(v1)
                    values2.append(v2)
                
                # Calculate correlation
                correlation, p_value = stats.pearsonr(values1, values2)
                
                # Calculate Spearman correlation for non-linear relationships
                spearman_corr, spearman_p = stats.spearmanr(values1, values2)
                
                # Determine relationship type
                if abs(correlation) > 0.7:
                    relationship = 'strong'
                elif abs(correlation) > 0.4:
                    relationship = 'moderate'
                elif abs(correlation) > 0.2:
                    relationship = 'weak'
                else:
                    relationship = 'negligible'
                
                correlations.append({
                    'metric1': metric1,
                    'metric2': metric2,
                    'pearson_correlation': float(correlation),
                    'pearson_p_value': float(p_value),
                    'spearman_correlation': float(spearman_corr),
                    'spearman_p_value': float(spearman_p),
                    'relationship': relationship,
                    'direction': 'positive' if correlation > 0 else 'negative',
                    'samples': len(valid_clips),
                    'is_significant': p_value < 0.05
                })
            
            # Sort by absolute correlation
            correlations.sort(
                key=lambda x: abs(x['pearson_correlation']), 
                reverse=True
            )
            
            return {
                'platform': platform,
                'time_window_days': time_window_days,
                'total_clips_analyzed': len(clip_metrics),
                'metric_pairs_analyzed': len(correlations),
                'correlations': correlations,
                'strongest_positive': next(
                    (c for c in correlations if c['direction'] == 'positive'), 
                    None
                ),
                'strongest_negative': next(
                    (c for c in correlations if c['direction'] == 'negative'), 
                    None
                )
            }
    
    def find_success_patterns(
        self,
        success_metric: str = 'views',
        success_threshold_percentile: float = 80,
        min_correlation: float = 0.3
    ) -> Dict[str, Any]:
        """Find patterns correlated with success.
        
        Args:
            success_metric: Metric to use as success indicator
            success_threshold_percentile: Percentile threshold for success
            min_correlation: Minimum correlation to consider
            
        Returns:
            Success pattern analysis
        """
        with get_session() as session:
            # Get success metric values
            success_values = session.query(
                PerformanceMetric.video_clip_id,
                PerformanceMetric.value
            ).filter(
                PerformanceMetric.metric_type == success_metric
            ).all()
            
            if not success_values:
                return {'status': 'no_success_data'}
            
            # Calculate success threshold
            values = [v[1] for v in success_values]
            threshold = np.percentile(values, success_threshold_percentile)
            
            # Identify successful clips
            successful_clips = {
                clip_id for clip_id, value in success_values
                if value >= threshold
            }
            
            # Get all metrics for analysis
            all_metrics = session.query(
                PerformanceMetric.video_clip_id,
                PerformanceMetric.platform,
                PerformanceMetric.metric_type,
                PerformanceMetric.value
            ).all()
            
            # Analyze patterns
            pattern_analysis = defaultdict(lambda: {
                'successful': [], 'unsuccessful': []
            })
            
            for clip_id, platform, metric_type, value in all_metrics:
                if metric_type == success_metric:
                    continue
                
                key = f"{platform}:{metric_type}"
                if clip_id in successful_clips:
                    pattern_analysis[key]['successful'].append(value)
                else:
                    pattern_analysis[key]['unsuccessful'].append(value)
            
            # Calculate pattern scores
            patterns = []
            
            for pattern_key, values_dict in pattern_analysis.items():
                successful_values = values_dict['successful']
                unsuccessful_values = values_dict['unsuccessful']
                
                if len(successful_values) < 10 or len(unsuccessful_values) < 10:
                    continue
                
                # Calculate statistical difference
                t_stat, p_value = stats.ttest_ind(
                    successful_values, 
                    unsuccessful_values
                )
                
                # Calculate effect size (Cohen's d)
                mean_diff = np.mean(successful_values) - np.mean(unsuccessful_values)
                pooled_std = np.sqrt(
                    (np.std(successful_values)**2 + np.std(unsuccessful_values)**2) / 2
                )
                effect_size = mean_diff / pooled_std if pooled_std > 0 else 0
                
                # Calculate success ratio
                success_mean = np.mean(successful_values)
                overall_mean = np.mean(successful_values + unsuccessful_values)
                success_ratio = success_mean / overall_mean if overall_mean > 0 else 1
                
                if abs(effect_size) >= min_correlation:
                    platform, metric_type = pattern_key.split(':')
                    patterns.append({
                        'platform': platform,
                        'metric_type': metric_type,
                        'successful_mean': float(success_mean),
                        'unsuccessful_mean': float(np.mean(unsuccessful_values)),
                        'effect_size': float(effect_size),
                        'p_value': float(p_value),
                        'is_significant': p_value < 0.05,
                        'success_ratio': float(success_ratio),
                        'pattern_strength': abs(effect_size) * (1 if p_value < 0.05 else 0.5),
                        'recommendation': self._generate_recommendation(
                            metric_type, effect_size, success_mean
                        )
                    })
            
            # Sort by pattern strength
            patterns.sort(key=lambda x: x['pattern_strength'], reverse=True)
            
            return {
                'success_metric': success_metric,
                'success_threshold': float(threshold),
                'successful_clips': len(successful_clips),
                'total_clips': len(success_values),
                'patterns_found': len(patterns),
                'top_patterns': patterns[:10],
                'summary': self._summarize_patterns(patterns)
            }
    
    def _generate_recommendation(
        self,
        metric_type: str,
        effect_size: float,
        target_value: float
    ) -> str:
        """Generate recommendation based on pattern."""
        if effect_size > 0:
            direction = "increase"
            importance = "critical" if effect_size > 0.8 else "important"
        else:
            direction = "decrease"
            importance = "avoid" if effect_size < -0.8 else "reduce"
        
        recommendations = {
            'likes': f"{importance}: {direction} engagement to target {target_value:.0f} likes",
            'comments': f"{importance}: {direction} discussion to target {target_value:.0f} comments",
            'shares': f"{importance}: {direction} shareability to target {target_value:.0f} shares",
            'watch_time': f"{importance}: {direction} retention to target {target_value:.0f}s watch time",
            'completion_rate': f"{importance}: {direction} video completion to target {target_value:.1%}"
        }
        
        return recommendations.get(
            metric_type,
            f"{importance}: {direction} {metric_type} to target {target_value:.1f}"
        )
    
    def _summarize_patterns(self, patterns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize pattern findings."""
        if not patterns:
            return {'status': 'no_patterns_found'}
        
        # Group by platform
        platform_patterns = defaultdict(list)
        for pattern in patterns:
            if pattern['is_significant']:
                platform_patterns[pattern['platform']].append(pattern)
        
        # Find most important factors
        critical_factors = [
            p for p in patterns 
            if p['pattern_strength'] > 0.5 and p['is_significant']
        ]
        
        return {
            'platforms_analyzed': list(platform_patterns.keys()),
            'critical_factors': len(critical_factors),
            'top_success_factors': [
                {
                    'factor': f"{p['platform']}:{p['metric_type']}",
                    'impact': p['effect_size'],
                    'recommendation': p['recommendation']
                }
                for p in critical_factors[:5]
            ]
        }
    
    def analyze_feedback_correlation(
        self,
        min_feedback_count: int = 5
    ) -> Dict[str, Any]:
        """Analyze correlation between feedback and performance.
        
        Args:
            min_feedback_count: Minimum feedback entries required
            
        Returns:
            Feedback correlation analysis
        """
        with get_session() as session:
            # Get clips with sufficient feedback
            feedback_counts = session.query(
                FeedbackEntry.video_clip_id,
                func.count(FeedbackEntry.id).label('feedback_count'),
                func.avg(FeedbackEntry.rating).label('avg_rating')
            ).group_by(
                FeedbackEntry.video_clip_id
            ).having(
                func.count(FeedbackEntry.id) >= min_feedback_count
            ).all()
            
            if not feedback_counts:
                return {'status': 'insufficient_feedback_data'}
            
            correlations = []
            
            for clip_id, feedback_count, avg_rating in feedback_counts:
                if avg_rating is None:
                    continue
                
                # Get performance metrics for this clip
                metrics = session.query(
                    PerformanceMetric.platform,
                    PerformanceMetric.metric_type,
                    func.avg(PerformanceMetric.value).label('avg_value')
                ).filter(
                    PerformanceMetric.video_clip_id == clip_id
                ).group_by(
                    PerformanceMetric.platform,
                    PerformanceMetric.metric_type
                ).all()
                
                for platform, metric_type, avg_value in metrics:
                    correlations.append({
                        'clip_id': clip_id,
                        'platform': platform,
                        'metric_type': metric_type,
                        'avg_rating': float(avg_rating),
                        'avg_metric_value': float(avg_value),
                        'feedback_count': feedback_count
                    })
            
            # Group by metric type and calculate correlations
            metric_correlations = defaultdict(lambda: {
                'ratings': [], 'values': []
            })
            
            for corr in correlations:
                key = f"{corr['platform']}:{corr['metric_type']}"
                metric_correlations[key]['ratings'].append(corr['avg_rating'])
                metric_correlations[key]['values'].append(corr['avg_metric_value'])
            
            # Calculate correlation coefficients
            correlation_results = []
            
            for metric_key, data in metric_correlations.items():
                if len(data['ratings']) < 10:
                    continue
                
                correlation, p_value = stats.pearsonr(
                    data['ratings'], 
                    data['values']
                )
                
                platform, metric_type = metric_key.split(':')
                
                correlation_results.append({
                    'platform': platform,
                    'metric_type': metric_type,
                    'correlation': float(correlation),
                    'p_value': float(p_value),
                    'is_significant': p_value < 0.05,
                    'samples': len(data['ratings']),
                    'interpretation': self._interpret_correlation(
                        correlation, p_value, metric_type
                    )
                })
            
            # Sort by absolute correlation
            correlation_results.sort(
                key=lambda x: abs(x['correlation']), 
                reverse=True
            )
            
            return {
                'clips_analyzed': len(feedback_counts),
                'correlations': correlation_results,
                'summary': self._summarize_feedback_correlations(correlation_results)
            }
    
    def _interpret_correlation(
        self,
        correlation: float,
        p_value: float,
        metric_type: str
    ) -> str:
        """Interpret correlation between feedback and metric."""
        if p_value > 0.05:
            return f"No significant relationship between ratings and {metric_type}"
        
        strength = "strong" if abs(correlation) > 0.7 else "moderate" if abs(correlation) > 0.4 else "weak"
        direction = "positive" if correlation > 0 else "negative"
        
        interpretations = {
            'views': f"{strength} {direction} correlation: {'Higher' if correlation > 0 else 'Lower'} ratings associated with {'more' if correlation > 0 else 'fewer'} views",
            'likes': f"{strength} {direction} correlation: {'Better' if correlation > 0 else 'Worse'} ratings predict {'more' if correlation > 0 else 'fewer'} likes",
            'engagement_rate': f"{strength} {direction} correlation: Ratings {'align with' if correlation > 0 else 'inversely relate to'} engagement"
        }
        
        return interpretations.get(
            metric_type,
            f"{strength} {direction} correlation between ratings and {metric_type}"
        )
    
    def _summarize_feedback_correlations(
        self,
        correlations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Summarize feedback correlation findings."""
        if not correlations:
            return {'status': 'no_correlations_found'}
        
        significant = [c for c in correlations if c['is_significant']]
        positive = [c for c in significant if c['correlation'] > 0]
        negative = [c for c in significant if c['correlation'] < 0]
        
        return {
            'total_correlations': len(correlations),
            'significant_correlations': len(significant),
            'positive_correlations': len(positive),
            'negative_correlations': len(negative),
            'strongest_predictor': correlations[0] if correlations else None,
            'key_insights': [
                c['interpretation'] 
                for c in significant[:3]
            ]
        }
    
    def cross_platform_patterns(
        self,
        video_clip_ids: Optional[List[str]] = None,
        min_platforms: int = 2
    ) -> Dict[str, Any]:
        """Find patterns across multiple platforms.
        
        Args:
            video_clip_ids: Specific clips to analyze (None for all)
            min_platforms: Minimum platforms required
            
        Returns:
            Cross-platform pattern analysis
        """
        with get_session() as session:
            # Build base query
            query = session.query(
                PerformanceMetric.video_clip_id,
                PerformanceMetric.platform,
                PerformanceMetric.metric_type,
                func.avg(PerformanceMetric.normalized_value).label('avg_normalized')
            ).filter(
                PerformanceMetric.is_normalized == True
            )
            
            if video_clip_ids:
                query = query.filter(
                    PerformanceMetric.video_clip_id.in_(video_clip_ids)
                )
            
            # Group by clip, platform, and metric
            metrics_data = query.group_by(
                PerformanceMetric.video_clip_id,
                PerformanceMetric.platform,
                PerformanceMetric.metric_type
            ).all()
            
            # Organize data by clip
            clip_data = defaultdict(lambda: defaultdict(dict))
            for clip_id, platform, metric_type, avg_value in metrics_data:
                clip_data[clip_id][platform][metric_type] = avg_value
            
            # Filter clips with multiple platforms
            multi_platform_clips = {
                clip_id: platforms 
                for clip_id, platforms in clip_data.items()
                if len(platforms) >= min_platforms
            }
            
            if not multi_platform_clips:
                return {'status': 'no_multi_platform_clips'}
            
            # Analyze platform performance patterns
            platform_patterns = self._analyze_platform_patterns(clip_data, multi_platform_clips)
            
            # Find consistent performers
            consistent_performers = self._find_consistent_performers(clip_data, multi_platform_clips)
            
            # Calculate platform synergies
            synergies = self._calculate_platform_synergies(clip_data, multi_platform_clips)
            
            return {
                'clips_analyzed': len(multi_platform_clips),
                'platform_patterns': platform_patterns,
                'consistent_performers': consistent_performers,
                'platform_synergies': synergies,
                'recommendations': self._generate_cross_platform_recommendations(
                    platform_patterns, synergies
                )
            }
    
    def _analyze_platform_patterns(
        self,
        clip_data: Dict[str, Dict[str, Dict[str, float]]],
        multi_platform_clips: Dict[str, Set[str]]
    ) -> List[Dict[str, Any]]:
        """Analyze patterns across platforms."""
        platform_metrics = defaultdict(lambda: defaultdict(list))
        
        # Collect normalized metrics by platform
        for clip_id, platforms in multi_platform_clips.items():
            for platform in platforms:
                for metric_type, value in clip_data[clip_id][platform].items():
                    platform_metrics[platform][metric_type].append(value)
        
        # Calculate platform characteristics
        patterns = []
        for platform, metrics in platform_metrics.items():
            platform_profile = {
                'platform': platform,
                'metrics_profile': {}
            }
            
            for metric_type, values in metrics.items():
                if values:
                    platform_profile['metrics_profile'][metric_type] = {
                        'mean': float(np.mean(values)),
                        'std': float(np.std(values)),
                        'cv': float(np.std(values) / np.mean(values)) if np.mean(values) > 0 else 0
                    }
            
            patterns.append(platform_profile)
        
        return patterns
    
    def _find_consistent_performers(
        self,
        clip_data: Dict[str, Dict[str, Dict[str, float]]],
        multi_platform_clips: Dict[str, Set[str]]
    ) -> List[Dict[str, Any]]:
        """Find clips that perform consistently across platforms."""
        consistent_clips = []
        
        for clip_id, platforms in multi_platform_clips.items():
            # Calculate performance variance across platforms
            all_values = []
            platform_scores = {}
            
            for platform in platforms:
                # Calculate average normalized score for platform
                metrics = clip_data[clip_id][platform]
                if metrics:
                    avg_score = np.mean(list(metrics.values()))
                    platform_scores[platform] = avg_score
                    all_values.append(avg_score)
            
            if len(all_values) >= 2:
                # Calculate consistency score (inverse of coefficient of variation)
                cv = np.std(all_values) / np.mean(all_values) if np.mean(all_values) > 0 else 0
                consistency_score = 1 / (1 + cv)
                
                consistent_clips.append({
                    'video_clip_id': clip_id,
                    'platforms': list(platforms),
                    'consistency_score': float(consistency_score),
                    'average_performance': float(np.mean(all_values)),
                    'platform_scores': platform_scores,
                    'is_high_performer': np.mean(all_values) > 0.7
                })
        
        # Sort by consistency score
        consistent_clips.sort(key=lambda x: x['consistency_score'], reverse=True)
        
        return consistent_clips[:10]  # Top 10 consistent performers
    
    def _calculate_platform_synergies(
        self,
        clip_data: Dict[str, Dict[str, Dict[str, float]]],
        multi_platform_clips: Dict[str, Set[str]]
    ) -> List[Dict[str, Any]]:
        """Calculate synergies between platform pairs."""
        platform_pairs = defaultdict(lambda: {'scores': []})
        
        for clip_id, platforms in multi_platform_clips.items():
            platforms_list = sorted(platforms)
            
            # Check all platform pairs
            for i, plat1 in enumerate(platforms_list):
                for plat2 in platforms_list[i+1:]:
                    # Get average scores for each platform
                    score1 = np.mean(list(clip_data[clip_id][plat1].values())) if clip_data[clip_id][plat1] else 0
                    score2 = np.mean(list(clip_data[clip_id][plat2].values())) if clip_data[clip_id][plat2] else 0
                    
                    platform_pairs[(plat1, plat2)]['scores'].append((score1, score2))
        
        # Calculate correlations for each pair
        synergies = []
        for (plat1, plat2), data in platform_pairs.items():
            if len(data['scores']) >= 10:
                scores1, scores2 = zip(*data['scores'])
                correlation, p_value = stats.pearsonr(scores1, scores2)
                
                synergies.append({
                    'platform1': plat1,
                    'platform2': plat2,
                    'correlation': float(correlation),
                    'p_value': float(p_value),
                    'is_significant': p_value < 0.05,
                    'samples': len(data['scores']),
                    'synergy_type': 'positive' if correlation > 0.3 else 'negative' if correlation < -0.3 else 'independent'
                })
        
        # Sort by absolute correlation
        synergies.sort(key=lambda x: abs(x['correlation']), reverse=True)
        
        return synergies
    
    def _generate_cross_platform_recommendations(
        self,
        platform_patterns: List[Dict[str, Any]],
        synergies: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate recommendations based on cross-platform analysis."""
        recommendations = []
        
        # Find complementary platforms
        positive_synergies = [s for s in synergies if s['synergy_type'] == 'positive' and s['is_significant']]
        if positive_synergies:
            for syn in positive_synergies[:3]:
                recommendations.append(
                    f"Strong synergy between {syn['platform1']} and {syn['platform2']} - "
                    f"consider posting to both platforms"
                )
        
        # Find platform specializations
        for pattern in platform_patterns:
            platform = pattern['platform']
            profile = pattern['metrics_profile']
            
            # Find standout metrics
            high_perf_metrics = [
                metric for metric, stats in profile.items()
                if stats['mean'] > 0.7
            ]
            
            if high_perf_metrics:
                recommendations.append(
                    f"{platform} excels at: {', '.join(high_perf_metrics)}"
                )
        
        return recommendations


# Import sqlalchemy func for aggregate functions
from sqlalchemy import func