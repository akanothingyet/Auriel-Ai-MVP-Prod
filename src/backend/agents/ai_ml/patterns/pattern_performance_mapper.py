"""
Pattern Performance Mapper
=========================

Maps patterns to performance metrics and analyzes correlations between
pattern usage and content success across platforms.
"""

from typing import Dict, List, Any, Optional, Tuple, Set
import numpy as np
from scipy import stats
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import pandas as pd
from collections import defaultdict
from datetime import datetime, timedelta
import json

from .pattern_types import PatternCategory, PatternMetadata
from ..core.base_analyzer import BaseAnalyzer
import logging

logger = logging.getLogger(__name__)


class PatternPerformanceMapper(BaseAnalyzer):
    """Maps patterns to performance metrics and analyzes success correlations."""
    
    def __init__(self):
        """Initialize pattern performance mapper."""
        super().__init__()
        
        # Performance models for different metrics
        self.engagement_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.virality_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.retention_model = LinearRegression()
        
        # Feature scaler
        self.scaler = StandardScaler()
        
        # Performance history
        self.performance_history = defaultdict(list)
        self.pattern_correlations = {}
        
        # Platform-specific models
        self.platform_models = {
            'tiktok': {},
            'youtube': {},
            'instagram': {}
        }
        
        # Model training state
        self.is_trained = False
        self.min_samples_for_training = 100
    
    def map_pattern_to_performance(self,
                                 pattern_id: str,
                                 performance_metrics: Dict[str, float],
                                 platform: str,
                                 content_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Map a pattern instance to its performance metrics.
        
        Args:
            pattern_id: Pattern identifier
            performance_metrics: Actual performance metrics
            platform: Platform where content was published
            content_metadata: Additional content metadata
            
        Returns:
            Mapping results with correlations
        """
        # Store performance data
        performance_entry = {
            'pattern_id': pattern_id,
            'timestamp': datetime.now().isoformat(),
            'platform': platform,
            'metrics': performance_metrics,
            'metadata': content_metadata or {}
        }
        
        self.performance_history[pattern_id].append(performance_entry)
        
        # Calculate correlations if enough data
        correlations = {}
        if len(self.performance_history[pattern_id]) >= 5:
            correlations = self._calculate_pattern_correlations(pattern_id)
        
        # Predict expected performance
        predictions = self._predict_performance(pattern_id, platform, content_metadata)
        
        # Calculate performance delta
        deltas = {}
        for metric, predicted in predictions.items():
            actual = performance_metrics.get(metric, 0)
            deltas[metric] = {
                'actual': actual,
                'predicted': predicted,
                'delta': actual - predicted,
                'performance_ratio': actual / predicted if predicted > 0 else 1.0
            }
        
        return {
            'pattern_id': pattern_id,
            'platform': platform,
            'correlations': correlations,
            'predictions': predictions,
            'performance_deltas': deltas,
            'success_score': self._calculate_success_score(deltas),
            'insights': self._generate_insights(pattern_id, deltas, correlations)
        }
    
    def analyze_cross_platform_performance(self,
                                         pattern_id: str) -> Dict[str, Any]:
        """
        Analyze pattern performance across different platforms.
        
        Args:
            pattern_id: Pattern identifier
            
        Returns:
            Cross-platform analysis results
        """
        if pattern_id not in self.performance_history:
            return {'error': 'No performance data for pattern'}
        
        # Group by platform
        platform_data = defaultdict(list)
        for entry in self.performance_history[pattern_id]:
            platform_data[entry['platform']].append(entry['metrics'])
        
        # Analyze each platform
        platform_analysis = {}
        for platform, metrics_list in platform_data.items():
            if not metrics_list:
                continue
            
            # Calculate statistics
            df = pd.DataFrame(metrics_list)
            
            platform_analysis[platform] = {
                'sample_size': len(metrics_list),
                'avg_metrics': df.mean().to_dict(),
                'std_metrics': df.std().to_dict(),
                'min_metrics': df.min().to_dict(),
                'max_metrics': df.max().to_dict(),
                'success_rate': self._calculate_platform_success_rate(metrics_list),
                'consistency_score': self._calculate_consistency_score(df)
            }
        
        # Find best platform
        best_platform = self._determine_best_platform(platform_analysis)
        
        # Calculate platform transferability
        transferability = self._calculate_transferability(platform_analysis)
        
        return {
            'pattern_id': pattern_id,
            'platform_analysis': platform_analysis,
            'best_platform': best_platform,
            'transferability_score': transferability,
            'recommendations': self._generate_platform_recommendations(platform_analysis)
        }
    
    def find_correlated_patterns(self,
                               base_pattern_id: str,
                               min_correlation: float = 0.6) -> List[Dict[str, Any]]:
        """
        Find patterns that correlate with the base pattern.
        
        Args:
            base_pattern_id: Base pattern to find correlations for
            min_correlation: Minimum correlation threshold
            
        Returns:
            List of correlated patterns
        """
        correlated_patterns = []
        
        # Get all patterns that co-occurred with base pattern
        co_occurrences = self._find_co_occurrences(base_pattern_id)
        
        for pattern_id, co_occurrence_data in co_occurrences.items():
            if len(co_occurrence_data) < 10:  # Minimum sample size
                continue
            
            # Calculate correlation metrics
            correlation = self._calculate_pattern_pair_correlation(
                base_pattern_id, pattern_id, co_occurrence_data
            )
            
            if correlation['overall_correlation'] >= min_correlation:
                correlated_patterns.append({
                    'pattern_id': pattern_id,
                    'correlation': correlation['overall_correlation'],
                    'synergy_type': correlation['synergy_type'],
                    'performance_boost': correlation['performance_boost'],
                    'best_combination_order': correlation['combination_order'],
                    'sample_size': len(co_occurrence_data)
                })
        
        # Sort by correlation strength
        correlated_patterns.sort(key=lambda x: x['correlation'], reverse=True)
        
        return correlated_patterns
    
    def analyze_failure_patterns(self) -> Dict[str, Any]:
        """
        Analyze patterns that consistently underperform.
        
        Returns:
            Analysis of failure patterns
        """
        failure_analysis = {
            'consistent_failures': [],
            'platform_specific_failures': defaultdict(list),
            'context_dependent_failures': [],
            'improvement_opportunities': []
        }
        
        # Analyze each pattern's performance
        for pattern_id, history in self.performance_history.items():
            if len(history) < 5:  # Need sufficient data
                continue
            
            # Calculate failure metrics
            failure_rate = self._calculate_failure_rate(history)
            
            if failure_rate > 0.6:  # Consistent failure
                failure_details = self._analyze_failure_details(pattern_id, history)
                
                if failure_details['is_universal_failure']:
                    failure_analysis['consistent_failures'].append({
                        'pattern_id': pattern_id,
                        'failure_rate': failure_rate,
                        'common_issues': failure_details['issues'],
                        'suggested_alternatives': failure_details['alternatives']
                    })
                elif failure_details['platform_specific']:
                    for platform in failure_details['failing_platforms']:
                        failure_analysis['platform_specific_failures'][platform].append({
                            'pattern_id': pattern_id,
                            'failure_rate': failure_details['platform_failure_rates'][platform],
                            'platform_issues': failure_details['platform_issues'][platform]
                        })
                else:
                    failure_analysis['context_dependent_failures'].append({
                        'pattern_id': pattern_id,
                        'failure_contexts': failure_details['failure_contexts'],
                        'success_contexts': failure_details['success_contexts']
                    })
        
        # Identify improvement opportunities
        failure_analysis['improvement_opportunities'] = self._identify_improvement_opportunities(
            failure_analysis
        )
        
        return failure_analysis
    
    def train_performance_models(self,
                               training_data: List[Dict[str, Any]]) -> Dict[str, float]:
        """
        Train performance prediction models.
        
        Args:
            training_data: List of pattern-performance pairs
            
        Returns:
            Model performance metrics
        """
        if len(training_data) < self.min_samples_for_training:
            return {'error': f'Need at least {self.min_samples_for_training} samples for training'}
        
        # Prepare features and targets
        X, y_engagement, y_virality, y_retention = self._prepare_training_data(training_data)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train models
        self.engagement_model.fit(X_scaled, y_engagement)
        self.virality_model.fit(X_scaled, y_virality)
        self.retention_model.fit(X_scaled, y_retention)
        
        # Evaluate models
        scores = {
            'engagement_r2': self.engagement_model.score(X_scaled, y_engagement),
            'virality_r2': self.virality_model.score(X_scaled, y_virality),
            'retention_r2': self.retention_model.score(X_scaled, y_retention)
        }
        
        # Feature importance
        feature_importance = {
            'engagement': self._get_feature_importance(self.engagement_model),
            'virality': self._get_feature_importance(self.virality_model)
        }
        
        self.is_trained = True
        
        return {
            'model_scores': scores,
            'feature_importance': feature_importance,
            'training_samples': len(training_data)
        }
    
    def _calculate_pattern_correlations(self, pattern_id: str) -> Dict[str, float]:
        """Calculate correlations between pattern and performance metrics."""
        history = self.performance_history[pattern_id]
        
        if len(history) < 2:
            return {}
        
        # Extract metrics
        metrics_df = pd.DataFrame([h['metrics'] for h in history])
        
        correlations = {}
        
        # Calculate correlations between different metrics
        for metric1 in metrics_df.columns:
            for metric2 in metrics_df.columns:
                if metric1 != metric2:
                    corr, p_value = stats.pearsonr(metrics_df[metric1], metrics_df[metric2])
                    if p_value < 0.05:  # Significant correlation
                        correlations[f'{metric1}_to_{metric2}'] = float(corr)
        
        # Pattern strength correlation (how often pattern appears vs performance)
        if 'pattern_strength' in [h['metadata'].get('pattern_strength') for h in history]:
            strengths = [h['metadata'].get('pattern_strength', 0.5) for h in history]
            
            for metric in metrics_df.columns:
                corr, p_value = stats.pearsonr(strengths, metrics_df[metric])
                if p_value < 0.05:
                    correlations[f'strength_to_{metric}'] = float(corr)
        
        return correlations
    
    def _predict_performance(self,
                           pattern_id: str,
                           platform: str,
                           metadata: Optional[Dict[str, Any]]) -> Dict[str, float]:
        """Predict expected performance for a pattern."""
        if not self.is_trained:
            # Use historical average if models not trained
            return self._get_historical_average(pattern_id, platform)
        
        # Prepare features
        features = self._extract_prediction_features(pattern_id, platform, metadata)
        features_scaled = self.scaler.transform([features])
        
        # Make predictions
        predictions = {
            'engagement': float(self.engagement_model.predict(features_scaled)[0]),
            'virality': float(self.virality_model.predict(features_scaled)[0]),
            'retention': float(self.retention_model.predict(features_scaled)[0])
        }
        
        # Adjust for platform
        platform_adjustment = self._get_platform_adjustment(platform)
        for metric in predictions:
            predictions[metric] *= platform_adjustment.get(metric, 1.0)
        
        return predictions
    
    def _calculate_success_score(self, deltas: Dict[str, Dict[str, float]]) -> float:
        """Calculate overall success score from performance deltas."""
        if not deltas:
            return 0.5
        
        # Weight different metrics
        weights = {
            'engagement': 0.4,
            'virality': 0.4,
            'retention': 0.2
        }
        
        total_score = 0
        total_weight = 0
        
        for metric, weight in weights.items():
            if metric in deltas:
                # Score based on performance ratio
                ratio = deltas[metric]['performance_ratio']
                # Sigmoid function to map ratio to 0-1
                score = 1 / (1 + np.exp(-2 * (ratio - 1)))
                total_score += score * weight
                total_weight += weight
        
        return total_score / total_weight if total_weight > 0 else 0.5
    
    def _generate_insights(self,
                         pattern_id: str,
                         deltas: Dict[str, Dict[str, float]],
                         correlations: Dict[str, float]) -> List[str]:
        """Generate insights from performance analysis."""
        insights = []
        
        # Performance insights
        for metric, delta_data in deltas.items():
            ratio = delta_data['performance_ratio']
            if ratio > 1.2:
                insights.append(f"Pattern significantly overperformed on {metric} (+{(ratio-1)*100:.1f}%)")
            elif ratio < 0.8:
                insights.append(f"Pattern underperformed on {metric} (-{(1-ratio)*100:.1f}%)")
        
        # Correlation insights
        strong_correlations = {k: v for k, v in correlations.items() if abs(v) > 0.7}
        for correlation_name, value in strong_correlations.items():
            if value > 0:
                insights.append(f"Strong positive correlation found: {correlation_name} (r={value:.2f})")
            else:
                insights.append(f"Strong negative correlation found: {correlation_name} (r={value:.2f})")
        
        # Historical trend
        history = self.performance_history.get(pattern_id, [])
        if len(history) > 10:
            recent_trend = self._calculate_trend(history[-10:])
            if recent_trend > 0.1:
                insights.append("Pattern performance is trending upward")
            elif recent_trend < -0.1:
                insights.append("Pattern performance is trending downward")
        
        return insights
    
    def _calculate_platform_success_rate(self, metrics_list: List[Dict[str, float]]) -> float:
        """Calculate success rate for a platform."""
        if not metrics_list:
            return 0.0
        
        success_count = 0
        for metrics in metrics_list:
            # Define success criteria
            if (metrics.get('engagement', 0) > 0.1 and
                metrics.get('virality', 0) > 0.05 and
                metrics.get('retention', 0) > 0.5):
                success_count += 1
        
        return success_count / len(metrics_list)
    
    def _calculate_consistency_score(self, df: pd.DataFrame) -> float:
        """Calculate consistency score based on metric variance."""
        if df.empty:
            return 0.0
        
        # Calculate coefficient of variation for each metric
        cv_scores = []
        for column in df.columns:
            mean_val = df[column].mean()
            std_val = df[column].std()
            if mean_val > 0:
                cv = std_val / mean_val
                cv_scores.append(1 / (1 + cv))  # Convert to 0-1 score
        
        return np.mean(cv_scores) if cv_scores else 0.0
    
    def _determine_best_platform(self, platform_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Determine the best platform for a pattern."""
        if not platform_analysis:
            return {}
        
        platform_scores = {}
        
        for platform, analysis in platform_analysis.items():
            # Calculate composite score
            score = (
                analysis['success_rate'] * 0.4 +
                analysis['consistency_score'] * 0.3 +
                analysis['avg_metrics'].get('engagement', 0) * 0.2 +
                analysis['avg_metrics'].get('virality', 0) * 0.1
            )
            platform_scores[platform] = score
        
        best_platform = max(platform_scores, key=platform_scores.get)
        
        return {
            'platform': best_platform,
            'score': platform_scores[best_platform],
            'advantage': platform_scores[best_platform] - np.mean(list(platform_scores.values()))
        }
    
    def _calculate_transferability(self, platform_analysis: Dict[str, Any]) -> float:
        """Calculate how well a pattern transfers across platforms."""
        if len(platform_analysis) < 2:
            return 0.0
        
        # Get success rates
        success_rates = [analysis['success_rate'] for analysis in platform_analysis.values()]
        
        # Low variance in success rates indicates high transferability
        variance = np.var(success_rates)
        mean_success = np.mean(success_rates)
        
        # Transferability score
        if mean_success > 0:
            transferability = mean_success * (1 - variance / mean_success)
            return max(0, min(1, transferability))
        
        return 0.0
    
    def _find_co_occurrences(self, pattern_id: str) -> Dict[str, List[Dict[str, Any]]]:
        """Find patterns that co-occurred with the given pattern."""
        co_occurrences = defaultdict(list)
        
        # Search through all content that used this pattern
        for entry in self.performance_history[pattern_id]:
            content_patterns = entry['metadata'].get('all_patterns', [])
            
            for other_pattern in content_patterns:
                if other_pattern != pattern_id:
                    co_occurrences[other_pattern].append({
                        'metrics': entry['metrics'],
                        'platform': entry['platform'],
                        'timestamp': entry['timestamp']
                    })
        
        return co_occurrences
    
    def _calculate_pattern_pair_correlation(self,
                                          pattern1: str,
                                          pattern2: str,
                                          co_occurrence_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate correlation between two patterns."""
        # Get individual pattern performances
        pattern1_solo = [h for h in self.performance_history[pattern1]
                        if pattern2 not in h['metadata'].get('all_patterns', [])]
        pattern2_solo = [h for h in self.performance_history[pattern2]
                        if pattern1 not in h['metadata'].get('all_patterns', [])]
        
        # Calculate average performances
        if pattern1_solo and pattern2_solo and co_occurrence_data:
            solo1_avg = np.mean([h['metrics'].get('engagement', 0) for h in pattern1_solo])
            solo2_avg = np.mean([h['metrics'].get('engagement', 0) for h in pattern2_solo])
            combined_avg = np.mean([d['metrics'].get('engagement', 0) for d in co_occurrence_data])
            
            # Calculate synergy
            expected_combined = (solo1_avg + solo2_avg) / 2
            performance_boost = (combined_avg - expected_combined) / expected_combined if expected_combined > 0 else 0
            
            # Determine synergy type
            if performance_boost > 0.2:
                synergy_type = 'positive_synergy'
            elif performance_boost < -0.1:
                synergy_type = 'negative_interference'
            else:
                synergy_type = 'neutral'
            
            # Calculate correlation
            all_performances = []
            all_has_pattern2 = []
            
            for h in self.performance_history[pattern1]:
                all_performances.append(h['metrics'].get('engagement', 0))
                all_has_pattern2.append(1 if pattern2 in h['metadata'].get('all_patterns', []) else 0)
            
            if len(set(all_has_pattern2)) > 1:  # Need variance
                correlation, _ = stats.pointbiserialr(all_has_pattern2, all_performances)
            else:
                correlation = 0
            
            return {
                'overall_correlation': abs(correlation),
                'synergy_type': synergy_type,
                'performance_boost': performance_boost,
                'combination_order': 'any'  # Could be enhanced to detect order importance
            }
        
        return {
            'overall_correlation': 0,
            'synergy_type': 'unknown',
            'performance_boost': 0,
            'combination_order': 'unknown'
        }
    
    def _calculate_failure_rate(self, history: List[Dict[str, Any]]) -> float:
        """Calculate failure rate from performance history."""
        if not history:
            return 0.0
        
        failure_count = 0
        for entry in history:
            metrics = entry['metrics']
            # Define failure criteria
            if (metrics.get('engagement', 0) < 0.05 or
                metrics.get('retention', 0) < 0.3 or
                metrics.get('virality', 0) < 0.01):
                failure_count += 1
        
        return failure_count / len(history)
    
    def _analyze_failure_details(self,
                               pattern_id: str,
                               history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze details of pattern failures."""
        failures = []
        successes = []
        platform_failures = defaultdict(list)
        
        for entry in history:
            metrics = entry['metrics']
            is_failure = (metrics.get('engagement', 0) < 0.05 or
                         metrics.get('retention', 0) < 0.3)
            
            if is_failure:
                failures.append(entry)
                platform_failures[entry['platform']].append(entry)
            else:
                successes.append(entry)
        
        # Analyze failure patterns
        details = {
            'is_universal_failure': len(successes) < len(failures) * 0.2,
            'platform_specific': len(platform_failures) > 1 and 
                                max(len(f) for f in platform_failures.values()) / len(failures) > 0.7,
            'failing_platforms': list(platform_failures.keys()),
            'platform_failure_rates': {},
            'platform_issues': {},
            'issues': [],
            'alternatives': []
        }
        
        # Platform-specific analysis
        for platform, platform_history in platform_failures.items():
            total_platform = sum(1 for h in history if h['platform'] == platform)
            if total_platform > 0:
                details['platform_failure_rates'][platform] = len(platform_history) / total_platform
                
                # Common issues for platform
                if len(platform_history) > 2:
                    common_metrics = pd.DataFrame([h['metrics'] for h in platform_history])
                    worst_metric = common_metrics.mean().idxmin()
                    details['platform_issues'][platform] = f"Low {worst_metric}"
        
        # Identify common issues
        if failures:
            failure_metrics = pd.DataFrame([f['metrics'] for f in failures])
            for metric in failure_metrics.columns:
                if failure_metrics[metric].mean() < 0.1:
                    details['issues'].append(f"Consistently low {metric}")
        
        # Suggest alternatives based on similar successful patterns
        # This would require pattern similarity analysis
        details['alternatives'] = ['Consider patterns with higher engagement scores',
                                  'Try platform-specific optimizations']
        
        # Context analysis
        if successes and failures:
            details['failure_contexts'] = self._extract_common_contexts(failures)
            details['success_contexts'] = self._extract_common_contexts(successes)
        
        return details
    
    def _extract_common_contexts(self, entries: List[Dict[str, Any]]) -> List[str]:
        """Extract common contexts from entries."""
        contexts = []
        
        # Analyze metadata patterns
        metadata_values = defaultdict(list)
        for entry in entries:
            for key, value in entry.get('metadata', {}).items():
                if isinstance(value, (str, int, float)):
                    metadata_values[key].append(value)
        
        # Find common values
        for key, values in metadata_values.items():
            if len(set(values)) < len(values) * 0.5:  # Many repeated values
                most_common = max(set(values), key=values.count)
                contexts.append(f"{key}={most_common}")
        
        return contexts[:5]  # Top 5 contexts
    
    def _identify_improvement_opportunities(self,
                                          failure_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify opportunities to improve failing patterns."""
        opportunities = []
        
        # Universal failures - suggest removal or major rework
        for failure in failure_analysis['consistent_failures']:
            opportunities.append({
                'pattern_id': failure['pattern_id'],
                'action': 'replace',
                'reason': 'Consistent failure across platforms',
                'suggestions': failure['suggested_alternatives']
            })
        
        # Platform-specific failures - suggest platform optimization
        for platform, failures in failure_analysis['platform_specific_failures'].items():
            for failure in failures:
                opportunities.append({
                    'pattern_id': failure['pattern_id'],
                    'action': 'optimize_for_platform',
                    'platform': platform,
                    'reason': failure['platform_issues'],
                    'suggestions': [f"Adjust pattern for {platform} audience preferences"]
                })
        
        # Context-dependent failures - suggest conditional usage
        for failure in failure_analysis['context_dependent_failures']:
            opportunities.append({
                'pattern_id': failure['pattern_id'],
                'action': 'add_conditions',
                'reason': 'Works in specific contexts only',
                'success_contexts': failure['success_contexts'],
                'avoid_contexts': failure['failure_contexts']
            })
        
        return opportunities
    
    def _prepare_training_data(self,
                             training_data: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Prepare data for model training."""
        features = []
        engagement_targets = []
        virality_targets = []
        retention_targets = []
        
        for data in training_data:
            # Extract features
            feature_vector = self._extract_training_features(data)
            features.append(feature_vector)
            
            # Extract targets
            metrics = data['metrics']
            engagement_targets.append(metrics.get('engagement', 0))
            virality_targets.append(metrics.get('virality', 0))
            retention_targets.append(metrics.get('retention', 0.5))
        
        return (np.array(features),
                np.array(engagement_targets),
                np.array(virality_targets),
                np.array(retention_targets))
    
    def _extract_training_features(self, data: Dict[str, Any]) -> List[float]:
        """Extract features for training."""
        features = []
        
        # Pattern features
        pattern_features = data.get('pattern_features', {})
        features.extend([
            pattern_features.get('complexity', 0.5),
            pattern_features.get('intensity', 0.5),
            pattern_features.get('duration', 0.5),
            pattern_features.get('frequency', 0.5)
        ])
        
        # Platform encoding (one-hot)
        platforms = ['tiktok', 'youtube', 'instagram', 'other']
        platform = data.get('platform', 'other')
        for p in platforms:
            features.append(1.0 if p == platform else 0.0)
        
        # Content type encoding
        content_types = ['music', 'dance', 'comedy', 'education', 'other']
        content_type = data.get('content_type', 'other')
        for ct in content_types:
            features.append(1.0 if ct == content_type else 0.0)
        
        # Temporal features
        timestamp = data.get('timestamp', datetime.now().isoformat())
        dt = datetime.fromisoformat(timestamp)
        features.extend([
            dt.hour / 24.0,  # Hour of day
            dt.weekday() / 7.0,  # Day of week
            dt.day / 31.0  # Day of month
        ])
        
        return features
    
    def _extract_prediction_features(self,
                                   pattern_id: str,
                                   platform: str,
                                   metadata: Optional[Dict[str, Any]]) -> List[float]:
        """Extract features for prediction."""
        features = []
        
        # Historical performance features
        if pattern_id in self.performance_history:
            history = self.performance_history[pattern_id]
            recent_history = history[-10:] if len(history) > 10 else history
            
            if recent_history:
                recent_metrics = [h['metrics'] for h in recent_history]
                df = pd.DataFrame(recent_metrics)
                
                features.extend([
                    df['engagement'].mean() if 'engagement' in df else 0.5,
                    df['virality'].mean() if 'virality' in df else 0.5,
                    df['retention'].mean() if 'retention' in df else 0.5,
                    len(history) / 100.0  # Usage frequency
                ])
            else:
                features.extend([0.5, 0.5, 0.5, 0.0])
        else:
            features.extend([0.5, 0.5, 0.5, 0.0])
        
        # Platform encoding
        platforms = ['tiktok', 'youtube', 'instagram', 'other']
        for p in platforms:
            features.append(1.0 if p == platform else 0.0)
        
        # Metadata features
        if metadata:
            features.extend([
                metadata.get('content_length', 30) / 300.0,
                metadata.get('quality_score', 0.5),
                metadata.get('trend_alignment', 0.5)
            ])
        else:
            features.extend([0.1, 0.5, 0.5])
        
        # Time features
        now = datetime.now()
        features.extend([
            now.hour / 24.0,
            now.weekday() / 7.0,
            now.day / 31.0
        ])
        
        return features
    
    def _get_historical_average(self, pattern_id: str, platform: str) -> Dict[str, float]:
        """Get historical average performance."""
        default = {'engagement': 0.1, 'virality': 0.05, 'retention': 0.5}
        
        if pattern_id not in self.performance_history:
            return default
        
        # Filter by platform
        platform_history = [h for h in self.performance_history[pattern_id]
                          if h['platform'] == platform]
        
        if not platform_history:
            platform_history = self.performance_history[pattern_id]
        
        if not platform_history:
            return default
        
        # Calculate averages
        metrics_df = pd.DataFrame([h['metrics'] for h in platform_history])
        
        return {
            'engagement': float(metrics_df['engagement'].mean()) if 'engagement' in metrics_df else 0.1,
            'virality': float(metrics_df['virality'].mean()) if 'virality' in metrics_df else 0.05,
            'retention': float(metrics_df['retention'].mean()) if 'retention' in metrics_df else 0.5
        }
    
    def _get_platform_adjustment(self, platform: str) -> Dict[str, float]:
        """Get platform-specific adjustment factors."""
        adjustments = {
            'tiktok': {'engagement': 1.2, 'virality': 1.5, 'retention': 0.8},
            'youtube': {'engagement': 1.0, 'virality': 0.8, 'retention': 1.2},
            'instagram': {'engagement': 1.1, 'virality': 1.0, 'retention': 0.9}
        }
        
        return adjustments.get(platform, {'engagement': 1.0, 'virality': 1.0, 'retention': 1.0})
    
    def _get_feature_importance(self, model) -> Dict[str, float]:
        """Get feature importance from model."""
        if hasattr(model, 'feature_importances_'):
            feature_names = ['complexity', 'intensity', 'duration', 'frequency',
                           'platform_tiktok', 'platform_youtube', 'platform_instagram', 'platform_other',
                           'content_music', 'content_dance', 'content_comedy', 'content_education', 'content_other',
                           'hour', 'weekday', 'day']
            
            importances = model.feature_importances_
            return {name: float(imp) for name, imp in zip(feature_names[:len(importances)], importances)}
        
        return {}
    
    def _calculate_trend(self, history: List[Dict[str, Any]]) -> float:
        """Calculate trend from recent history."""
        if len(history) < 2:
            return 0.0
        
        # Extract engagement over time
        times = []
        values = []
        
        for i, entry in enumerate(history):
            times.append(i)
            values.append(entry['metrics'].get('engagement', 0))
        
        # Simple linear regression
        if len(times) > 1:
            slope, _ = np.polyfit(times, values, 1)
            return float(slope)
        
        return 0.0
    
    def _generate_platform_recommendations(self,
                                         platform_analysis: Dict[str, Any]) -> List[str]:
        """Generate platform-specific recommendations."""
        recommendations = []
        
        for platform, analysis in platform_analysis.items():
            if analysis['success_rate'] < 0.3:
                recommendations.append(f"Consider avoiding {platform} - low success rate")
            elif analysis['consistency_score'] < 0.5:
                recommendations.append(f"Improve consistency on {platform} - high variance in results")
            elif analysis['success_rate'] > 0.7:
                recommendations.append(f"Prioritize {platform} - high success rate")
        
        return recommendations