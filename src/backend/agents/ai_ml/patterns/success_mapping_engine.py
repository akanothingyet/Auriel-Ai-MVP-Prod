"""
Success Mapping Engine
=====================

Advanced success mapping system that correlates patterns to performance outcomes,
tracks temporal evolution, and provides predictive analytics for pattern success.
"""

import numpy as np
from typing import Dict, List, Any, Optional, Tuple, Set
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.cluster import DBSCAN
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import networkx as nx
from scipy import stats
from scipy.interpolate import interp1d
import json
import threading
from dataclasses import dataclass, asdict

from .pattern_types import PatternCategory, PatternMetadata
from .enhanced_pattern_database import EnhancedPatternDatabase
from .pattern_performance_mapper import PatternPerformanceMapper
import logging

logger = logging.getLogger(__name__)


@dataclass
class SuccessMetrics:
    """Container for success metrics."""
    engagement_rate: float
    virality_score: float
    retention_rate: float
    conversion_rate: float
    share_rate: float
    completion_rate: float
    platform: str
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        data = asdict(self)
        data['timestamp'] = data['timestamp'].isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SuccessMetrics':
        """Create from dictionary."""
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


class SuccessMappingEngine:
    """Maps patterns to success outcomes with advanced analytics."""
    
    def __init__(self, 
                 pattern_db: EnhancedPatternDatabase,
                 performance_mapper: PatternPerformanceMapper):
        """
        Initialize success mapping engine.
        
        Args:
            pattern_db: Pattern database instance
            performance_mapper: Performance mapper instance
        """
        self.pattern_db = pattern_db
        self.performance_mapper = performance_mapper
        
        # Success prediction models
        self.success_predictor = GradientBoostingRegressor(
            n_estimators=200,
            learning_rate=0.1,
            max_depth=5,
            random_state=42
        )
        
        self.viral_classifier = RandomForestClassifier(
            n_estimators=150,
            max_depth=10,
            random_state=42
        )
        
        # Feature engineering
        self.scaler = StandardScaler()
        self.pca = PCA(n_components=50)
        
        # Success mapping data
        self.success_mappings = defaultdict(list)
        self.temporal_evolution = defaultdict(list)
        self.pattern_networks = {}
        self.trend_analysis = {}
        
        # Caching
        self.correlation_cache = {}
        self.prediction_cache = {}
        self.cache_ttl = 3600  # 1 hour
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Initialize models
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize machine learning models."""
        # Load pre-trained models if available
        # In production, would load from saved model files
        self.models_initialized = False
    
    def map_pattern_success(self,
                          pattern_id: str,
                          success_metrics: SuccessMetrics,
                          content_features: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Map a pattern to its success outcomes.
        
        Args:
            pattern_id: Pattern identifier
            success_metrics: Success metrics for the content
            content_features: Additional content features
            
        Returns:
            Success mapping analysis
        """
        with self.lock:
            # Store mapping
            mapping_entry = {
                'pattern_id': pattern_id,
                'success_metrics': success_metrics.to_dict(),
                'content_features': content_features or {},
                'timestamp': datetime.now().isoformat()
            }
            
            self.success_mappings[pattern_id].append(mapping_entry)
            
            # Update temporal evolution
            self._update_temporal_evolution(pattern_id, success_metrics)
            
            # Analyze pattern performance
            performance_analysis = self._analyze_pattern_performance(pattern_id)
            
            # Predict future success
            future_prediction = self._predict_future_success(pattern_id, success_metrics.platform)
            
            # Find correlated patterns
            correlated_patterns = self._find_success_correlated_patterns(pattern_id)
            
            # Generate success factors
            success_factors = self._identify_success_factors(pattern_id, success_metrics)
            
            return {
                'pattern_id': pattern_id,
                'current_performance': performance_analysis,
                'future_prediction': future_prediction,
                'correlated_patterns': correlated_patterns,
                'success_factors': success_factors,
                'optimization_suggestions': self._generate_optimization_suggestions(
                    pattern_id, performance_analysis, success_factors
                )
            }
    
    def analyze_cross_platform_success(self,
                                     pattern_id: str) -> Dict[str, Any]:
        """
        Analyze pattern success across different platforms.
        
        Args:
            pattern_id: Pattern identifier
            
        Returns:
            Cross-platform success analysis
        """
        if pattern_id not in self.success_mappings:
            return {'error': 'No success data for pattern'}
        
        # Group by platform
        platform_data = defaultdict(list)
        for mapping in self.success_mappings[pattern_id]:
            metrics = SuccessMetrics.from_dict(mapping['success_metrics'])
            platform_data[metrics.platform].append(metrics)
        
        # Analyze each platform
        platform_analysis = {}
        for platform, metrics_list in platform_data.items():
            if not metrics_list:
                continue
            
            # Calculate statistics
            platform_analysis[platform] = {
                'sample_size': len(metrics_list),
                'avg_engagement': np.mean([m.engagement_rate for m in metrics_list]),
                'avg_virality': np.mean([m.virality_score for m in metrics_list]),
                'avg_retention': np.mean([m.retention_rate for m in metrics_list]),
                'success_rate': self._calculate_success_rate(metrics_list),
                'viral_probability': self._calculate_viral_probability(metrics_list),
                'performance_trend': self._calculate_platform_trend(metrics_list),
                'best_time_slots': self._find_best_time_slots(metrics_list)
            }
        
        # Find optimal platform
        optimal_platform = self._determine_optimal_platform(platform_analysis)
        
        # Calculate platform synergies
        synergies = self._calculate_platform_synergies(platform_data)
        
        return {
            'pattern_id': pattern_id,
            'platform_analysis': platform_analysis,
            'optimal_platform': optimal_platform,
            'platform_synergies': synergies,
            'cross_platform_strategy': self._generate_cross_platform_strategy(
                platform_analysis, synergies
            )
        }
    
    def analyze_temporal_evolution(self,
                                 pattern_id: str,
                                 time_window: Optional[int] = 90) -> Dict[str, Any]:
        """
        Analyze how pattern success evolves over time.
        
        Args:
            pattern_id: Pattern identifier
            time_window: Days to analyze
            
        Returns:
            Temporal evolution analysis
        """
        if pattern_id not in self.temporal_evolution:
            return {'error': 'No temporal data for pattern'}
        
        # Get evolution data
        evolution_data = self.temporal_evolution[pattern_id]
        
        # Filter by time window
        cutoff_date = datetime.now() - timedelta(days=time_window)
        recent_data = [d for d in evolution_data if d['timestamp'] >= cutoff_date]
        
        if len(recent_data) < 2:
            return {'error': 'Insufficient temporal data'}
        
        # Analyze trends
        trend_analysis = {
            'engagement_trend': self._analyze_metric_trend(recent_data, 'engagement_rate'),
            'virality_trend': self._analyze_metric_trend(recent_data, 'virality_score'),
            'retention_trend': self._analyze_metric_trend(recent_data, 'retention_rate'),
            'lifecycle_stage': self._determine_lifecycle_stage(recent_data),
            'momentum_score': self._calculate_momentum(recent_data),
            'saturation_risk': self._assess_saturation_risk(recent_data),
            'trend_inflection_points': self._find_inflection_points(recent_data)
        }
        
        # Predict future evolution
        future_projection = self._project_future_evolution(recent_data)
        
        # Identify evolution patterns
        evolution_patterns = self._identify_evolution_patterns(recent_data)
        
        return {
            'pattern_id': pattern_id,
            'time_window_days': time_window,
            'data_points': len(recent_data),
            'trend_analysis': trend_analysis,
            'future_projection': future_projection,
            'evolution_patterns': evolution_patterns,
            'recommendations': self._generate_evolution_recommendations(
                trend_analysis, evolution_patterns
            )
        }
    
    def analyze_trend_correlation(self,
                               pattern_id: str,
                               external_trends: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """
        Analyze correlation between pattern success and external trends.
        
        Args:
            pattern_id: Pattern identifier
            external_trends: External trend data
            
        Returns:
            Trend correlation analysis
        """
        # Get pattern success timeline
        if pattern_id not in self.success_mappings:
            return {'error': 'No success data for pattern'}
        
        pattern_timeline = self._create_success_timeline(pattern_id)
        
        # Analyze internal trend alignment
        internal_correlation = self._analyze_internal_trends(pattern_timeline)
        
        # Analyze external trend correlation if provided
        external_correlation = {}
        if external_trends:
            external_correlation = self._analyze_external_trends(
                pattern_timeline, external_trends
            )
        
        # Identify trend drivers
        trend_drivers = self._identify_trend_drivers(
            pattern_timeline, internal_correlation, external_correlation
        )
        
        # Calculate trend momentum
        momentum = self._calculate_trend_momentum(pattern_timeline)
        
        # Predict trend sustainability
        sustainability = self._predict_trend_sustainability(
            pattern_timeline, trend_drivers
        )
        
        return {
            'pattern_id': pattern_id,
            'internal_trends': internal_correlation,
            'external_trends': external_correlation,
            'trend_drivers': trend_drivers,
            'momentum': momentum,
            'sustainability_score': sustainability,
            'trend_opportunities': self._identify_trend_opportunities(
                internal_correlation, external_correlation
            )
        }
    
    def perform_failure_analysis(self) -> Dict[str, Any]:
        """
        Analyze patterns that consistently fail to achieve success.
        
        Returns:
            Comprehensive failure analysis
        """
        failure_analysis = {
            'consistent_failures': [],
            'conditional_failures': [],
            'declining_patterns': [],
            'failure_correlations': {},
            'recovery_strategies': []
        }
        
        # Analyze each pattern
        for pattern_id, mappings in self.success_mappings.items():
            if len(mappings) < 5:  # Need sufficient data
                continue
            
            # Calculate failure metrics
            failure_metrics = self._calculate_failure_metrics(mappings)
            
            if failure_metrics['failure_rate'] > 0.7:
                # Consistent failure
                failure_details = self._analyze_failure_pattern(pattern_id, mappings)
                failure_analysis['consistent_failures'].append({
                    'pattern_id': pattern_id,
                    'failure_rate': failure_metrics['failure_rate'],
                    'failure_reasons': failure_details['reasons'],
                    'common_contexts': failure_details['contexts']
                })
            
            elif failure_metrics['conditional_failure_rate'] > 0.5:
                # Conditional failure
                conditions = self._identify_failure_conditions(pattern_id, mappings)
                failure_analysis['conditional_failures'].append({
                    'pattern_id': pattern_id,
                    'failure_conditions': conditions,
                    'success_conditions': self._identify_success_conditions(pattern_id, mappings)
                })
            
            # Check for declining patterns
            if self._is_declining_pattern(pattern_id):
                decline_analysis = self._analyze_pattern_decline(pattern_id)
                failure_analysis['declining_patterns'].append({
                    'pattern_id': pattern_id,
                    'decline_rate': decline_analysis['rate'],
                    'peak_period': decline_analysis['peak'],
                    'decline_reasons': decline_analysis['reasons']
                })
        
        # Find failure correlations
        failure_analysis['failure_correlations'] = self._find_failure_correlations(
            failure_analysis['consistent_failures']
        )
        
        # Generate recovery strategies
        failure_analysis['recovery_strategies'] = self._generate_recovery_strategies(
            failure_analysis
        )
        
        return failure_analysis
    
    def _update_temporal_evolution(self,
                                 pattern_id: str,
                                 metrics: SuccessMetrics):
        """Update temporal evolution data."""
        evolution_entry = {
            'timestamp': datetime.now(),
            'engagement_rate': metrics.engagement_rate,
            'virality_score': metrics.virality_score,
            'retention_rate': metrics.retention_rate,
            'platform': metrics.platform
        }
        
        self.temporal_evolution[pattern_id].append(evolution_entry)
        
        # Maintain window of recent data
        cutoff = datetime.now() - timedelta(days=180)
        self.temporal_evolution[pattern_id] = [
            e for e in self.temporal_evolution[pattern_id]
            if e['timestamp'] > cutoff
        ]
    
    def _analyze_pattern_performance(self, pattern_id: str) -> Dict[str, Any]:
        """Analyze current pattern performance."""
        mappings = self.success_mappings[pattern_id]
        
        if not mappings:
            return {}
        
        # Recent performance (last 30 days)
        recent_cutoff = datetime.now() - timedelta(days=30)
        recent_mappings = [
            m for m in mappings 
            if datetime.fromisoformat(m['timestamp']) > recent_cutoff
        ]
        
        if not recent_mappings:
            recent_mappings = mappings[-10:]  # Use last 10 if no recent data
        
        # Calculate performance metrics
        recent_metrics = [
            SuccessMetrics.from_dict(m['success_metrics']) 
            for m in recent_mappings
        ]
        
        performance = {
            'current_engagement': np.mean([m.engagement_rate for m in recent_metrics]),
            'current_virality': np.mean([m.virality_score for m in recent_metrics]),
            'current_retention': np.mean([m.retention_rate for m in recent_metrics]),
            'performance_stability': self._calculate_stability(recent_metrics),
            'growth_rate': self._calculate_growth_rate(mappings),
            'peak_performance': self._find_peak_performance(mappings),
            'consistency_score': self._calculate_consistency(recent_metrics)
        }
        
        return performance
    
    def _predict_future_success(self,
                              pattern_id: str,
                              platform: str,
                              horizon_days: int = 30) -> Dict[str, Any]:
        """Predict future success of a pattern."""
        # Check cache
        cache_key = f"{pattern_id}:{platform}:{horizon_days}"
        if cache_key in self.prediction_cache:
            cached_time, cached_result = self.prediction_cache[cache_key]
            if datetime.now() - cached_time < timedelta(seconds=self.cache_ttl):
                return cached_result
        
        # Prepare features for prediction
        features = self._extract_prediction_features(pattern_id, platform)
        
        if features is None or not self.models_initialized:
            # Fallback to statistical prediction
            prediction = self._statistical_prediction(pattern_id, platform, horizon_days)
        else:
            # ML-based prediction
            features_scaled = self.scaler.transform([features])
            
            # Predict success probability
            success_prob = self.success_predictor.predict(features_scaled)[0]
            
            # Predict viral probability
            viral_prob = self.viral_classifier.predict_proba(features_scaled)[0][1]
            
            prediction = {
                'success_probability': float(success_prob),
                'viral_probability': float(viral_prob),
                'expected_engagement': self._predict_metric(pattern_id, 'engagement_rate', horizon_days),
                'expected_virality': self._predict_metric(pattern_id, 'virality_score', horizon_days),
                'confidence_interval': self._calculate_confidence_interval(pattern_id),
                'risk_factors': self._identify_risk_factors(pattern_id, platform)
            }
        
        # Cache result
        self.prediction_cache[cache_key] = (datetime.now(), prediction)
        
        return prediction
    
    def _find_success_correlated_patterns(self,
                                        pattern_id: str,
                                        min_correlation: float = 0.6) -> List[Dict[str, Any]]:
        """Find patterns correlated with success."""
        # Use performance mapper for correlation analysis
        correlated = self.performance_mapper.find_correlated_patterns(
            pattern_id, min_correlation
        )
        
        # Enhance with success-specific analysis
        enhanced_correlations = []
        for correlation in correlated:
            # Calculate success synergy
            synergy = self._calculate_success_synergy(pattern_id, correlation['pattern_id'])
            
            enhanced_correlations.append({
                **correlation,
                'success_synergy': synergy,
                'recommended_combination': synergy['score'] > 0.7,
                'combination_insights': self._generate_combination_insights(
                    pattern_id, correlation['pattern_id'], synergy
                )
            })
        
        return enhanced_correlations
    
    def _identify_success_factors(self,
                                pattern_id: str,
                                current_metrics: SuccessMetrics) -> Dict[str, Any]:
        """Identify key factors contributing to success."""
        mappings = self.success_mappings[pattern_id]
        
        # Separate successful and unsuccessful instances
        successful = []
        unsuccessful = []
        
        for mapping in mappings:
            metrics = SuccessMetrics.from_dict(mapping['success_metrics'])
            if self._is_successful(metrics):
                successful.append(mapping)
            else:
                unsuccessful.append(mapping)
        
        # Analyze differences
        factors = {
            'content_factors': self._analyze_content_differences(successful, unsuccessful),
            'timing_factors': self._analyze_timing_patterns(successful),
            'platform_factors': self._analyze_platform_factors(successful, current_metrics.platform),
            'contextual_factors': self._analyze_contextual_factors(successful, unsuccessful),
            'quality_indicators': self._identify_quality_indicators(successful)
        }
        
        # Rank factors by importance
        factors['ranked_importance'] = self._rank_success_factors(factors)
        
        return factors
    
    def _calculate_success_rate(self, metrics_list: List[SuccessMetrics]) -> float:
        """Calculate success rate from metrics."""
        if not metrics_list:
            return 0.0
        
        success_count = sum(1 for m in metrics_list if self._is_successful(m))
        return success_count / len(metrics_list)
    
    def _is_successful(self, metrics: SuccessMetrics) -> bool:
        """Determine if metrics indicate success."""
        return (
            metrics.engagement_rate > 0.15 and
            metrics.retention_rate > 0.6 and
            (metrics.virality_score > 0.1 or metrics.share_rate > 0.05)
        )
    
    def _calculate_viral_probability(self, metrics_list: List[SuccessMetrics]) -> float:
        """Calculate probability of viral success."""
        if not metrics_list:
            return 0.0
        
        viral_count = sum(1 for m in metrics_list if m.virality_score > 0.3)
        return viral_count / len(metrics_list)
    
    def _calculate_platform_trend(self, metrics_list: List[SuccessMetrics]) -> Dict[str, float]:
        """Calculate performance trend for a platform."""
        if len(metrics_list) < 2:
            return {'trend': 0.0, 'acceleration': 0.0}
        
        # Sort by timestamp
        sorted_metrics = sorted(metrics_list, key=lambda m: m.timestamp)
        
        # Calculate trend using linear regression
        times = np.arange(len(sorted_metrics))
        engagement_values = [m.engagement_rate for m in sorted_metrics]
        
        if len(times) > 1:
            trend_slope, _ = np.polyfit(times, engagement_values, 1)
            
            # Calculate acceleration if enough points
            acceleration = 0.0
            if len(times) > 3:
                # Fit quadratic to detect acceleration
                coeffs = np.polyfit(times, engagement_values, 2)
                acceleration = coeffs[0] * 2  # Second derivative
            
            return {
                'trend': float(trend_slope),
                'acceleration': float(acceleration)
            }
        
        return {'trend': 0.0, 'acceleration': 0.0}
    
    def _find_best_time_slots(self, metrics_list: List[SuccessMetrics]) -> List[Dict[str, Any]]:
        """Find best performing time slots."""
        # Group by hour of day
        hourly_performance = defaultdict(list)
        
        for metrics in metrics_list:
            hour = metrics.timestamp.hour
            hourly_performance[hour].append(metrics.engagement_rate)
        
        # Calculate average performance by hour
        best_hours = []
        for hour, performances in hourly_performance.items():
            if len(performances) >= 3:  # Minimum sample size
                avg_performance = np.mean(performances)
                best_hours.append({
                    'hour': hour,
                    'avg_engagement': avg_performance,
                    'sample_size': len(performances)
                })
        
        # Sort by performance
        best_hours.sort(key=lambda x: x['avg_engagement'], reverse=True)
        
        return best_hours[:5]  # Top 5 hours
    
    def _generate_optimization_suggestions(self,
                                         pattern_id: str,
                                         performance: Dict[str, Any],
                                         success_factors: Dict[str, Any]) -> List[str]:
        """Generate optimization suggestions."""
        suggestions = []
        
        # Performance-based suggestions
        if performance.get('current_engagement', 0) < 0.1:
            suggestions.append("Increase engagement by enhancing pattern intensity or timing")
        
        if performance.get('performance_stability', 1.0) > 0.3:
            suggestions.append("Improve consistency by standardizing pattern application")
        
        # Success factor-based suggestions
        top_factors = success_factors.get('ranked_importance', [])
        for factor in top_factors[:3]:
            if factor['importance'] > 0.7:
                suggestions.append(f"Focus on {factor['name']}: {factor['recommendation']}")
        
        # Growth-based suggestions
        growth_rate = performance.get('growth_rate', 0)
        if growth_rate < 0:
            suggestions.append("Pattern is declining - consider refreshing or replacing")
        elif growth_rate > 0.2:
            suggestions.append("Pattern is growing rapidly - increase usage to capitalize")
        
        return suggestions
    
    def _calculate_success_synergy(self,
                                 pattern1_id: str,
                                 pattern2_id: str) -> Dict[str, Any]:
        """Calculate synergy between two patterns."""
        # Find co-occurrences
        co_occurrences = []
        
        for mapping in self.success_mappings[pattern1_id]:
            if 'all_patterns' in mapping.get('content_features', {}):
                if pattern2_id in mapping['content_features']['all_patterns']:
                    co_occurrences.append(mapping)
        
        if len(co_occurrences) < 3:
            return {'score': 0.5, 'confidence': 'low', 'type': 'unknown'}
        
        # Calculate synergy metrics
        co_metrics = [SuccessMetrics.from_dict(m['success_metrics']) for m in co_occurrences]
        solo1_metrics = [
            SuccessMetrics.from_dict(m['success_metrics']) 
            for m in self.success_mappings[pattern1_id]
            if pattern2_id not in m.get('content_features', {}).get('all_patterns', [])
        ]
        
        if not solo1_metrics:
            return {'score': 0.5, 'confidence': 'low', 'type': 'unknown'}
        
        # Compare performance
        co_engagement = np.mean([m.engagement_rate for m in co_metrics])
        solo_engagement = np.mean([m.engagement_rate for m in solo1_metrics])
        
        synergy_score = co_engagement / solo_engagement if solo_engagement > 0 else 1.0
        
        # Determine synergy type
        if synergy_score > 1.2:
            synergy_type = 'positive'
        elif synergy_score < 0.8:
            synergy_type = 'negative'
        else:
            synergy_type = 'neutral'
        
        return {
            'score': float(synergy_score),
            'confidence': 'high' if len(co_occurrences) > 10 else 'medium',
            'type': synergy_type,
            'sample_size': len(co_occurrences)
        }
    
    def _generate_combination_insights(self,
                                     pattern1_id: str,
                                     pattern2_id: str,
                                     synergy: Dict[str, Any]) -> List[str]:
        """Generate insights for pattern combinations."""
        insights = []
        
        if synergy['type'] == 'positive':
            insights.append(f"Strong positive synergy (score: {synergy['score']:.2f})")
            insights.append("Recommend using these patterns together")
            
            # Get pattern details
            pattern1 = self.pattern_db.get_pattern(pattern1_id)
            pattern2 = self.pattern_db.get_pattern(pattern2_id)
            
            if pattern1 and pattern2:
                if pattern1['category'] != pattern2['category']:
                    insights.append("Cross-category combination enhances diversity")
                else:
                    insights.append("Same-category combination reinforces effect")
        
        elif synergy['type'] == 'negative':
            insights.append(f"Negative interference detected (score: {synergy['score']:.2f})")
            insights.append("Avoid using these patterns together")
            insights.append("Patterns may be competing for attention")
        
        else:
            insights.append("Neutral combination - no significant synergy")
            insights.append("Consider testing alternative combinations")
        
        return insights
    
    def _determine_optimal_platform(self, platform_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Determine optimal platform for pattern."""
        if not platform_analysis:
            return {}
        
        # Score each platform
        platform_scores = {}
        
        for platform, analysis in platform_analysis.items():
            # Composite score considering multiple factors
            score = (
                analysis['avg_engagement'] * 0.3 +
                analysis['avg_virality'] * 0.2 +
                analysis['success_rate'] * 0.3 +
                (1.0 if analysis['performance_trend']['trend'] > 0 else 0.5) * 0.2
            )
            
            platform_scores[platform] = {
                'score': score,
                'strengths': self._identify_platform_strengths(analysis),
                'weaknesses': self._identify_platform_weaknesses(analysis)
            }
        
        # Find best platform
        best_platform = max(platform_scores.items(), key=lambda x: x[1]['score'])
        
        return {
            'platform': best_platform[0],
            'score': best_platform[1]['score'],
            'strengths': best_platform[1]['strengths'],
            'relative_advantage': best_platform[1]['score'] - np.mean([
                s['score'] for s in platform_scores.values()
            ])
        }
    
    def _identify_platform_strengths(self, analysis: Dict[str, Any]) -> List[str]:
        """Identify platform strengths."""
        strengths = []
        
        if analysis['avg_engagement'] > 0.15:
            strengths.append("High engagement rates")
        
        if analysis['viral_probability'] > 0.2:
            strengths.append("Good viral potential")
        
        if analysis['performance_trend']['trend'] > 0.05:
            strengths.append("Growing performance trend")
        
        if analysis.get('best_time_slots'):
            strengths.append(f"Clear optimal posting times identified")
        
        return strengths
    
    def _identify_platform_weaknesses(self, analysis: Dict[str, Any]) -> List[str]:
        """Identify platform weaknesses."""
        weaknesses = []
        
        if analysis['avg_retention'] < 0.5:
            weaknesses.append("Low retention rates")
        
        if analysis['performance_trend']['trend'] < -0.05:
            weaknesses.append("Declining performance")
        
        if analysis['success_rate'] < 0.3:
            weaknesses.append("Low success rate")
        
        if analysis['sample_size'] < 10:
            weaknesses.append("Limited data for reliable analysis")
        
        return weaknesses
    
    def _calculate_platform_synergies(self, platform_data: Dict[str, List[SuccessMetrics]]) -> Dict[str, Any]:
        """Calculate synergies between platforms."""
        synergies = {}
        
        platforms = list(platform_data.keys())
        
        for i, platform1 in enumerate(platforms):
            for platform2 in platforms[i+1:]:
                # Find temporal overlaps
                overlaps = self._find_temporal_overlaps(
                    platform_data[platform1],
                    platform_data[platform2]
                )
                
                if overlaps:
                    synergy_score = self._calculate_temporal_synergy(overlaps)
                    synergies[f"{platform1}-{platform2}"] = {
                        'score': synergy_score,
                        'recommendation': self._generate_synergy_recommendation(
                            platform1, platform2, synergy_score
                        )
                    }
        
        return synergies
    
    def _find_temporal_overlaps(self,
                              metrics1: List[SuccessMetrics],
                              metrics2: List[SuccessMetrics]) -> List[Tuple[SuccessMetrics, SuccessMetrics]]:
        """Find temporal overlaps between platform metrics."""
        overlaps = []
        
        for m1 in metrics1:
            for m2 in metrics2:
                # Check if within 24 hours
                time_diff = abs((m1.timestamp - m2.timestamp).total_seconds())
                if time_diff < 86400:  # 24 hours
                    overlaps.append((m1, m2))
        
        return overlaps
    
    def _calculate_temporal_synergy(self,
                                  overlaps: List[Tuple[SuccessMetrics, SuccessMetrics]]) -> float:
        """Calculate synergy from temporal overlaps."""
        if not overlaps:
            return 0.5
        
        synergy_scores = []
        
        for m1, m2 in overlaps:
            # Check if both performed well
            if self._is_successful(m1) and self._is_successful(m2):
                synergy_scores.append(1.0)
            elif self._is_successful(m1) or self._is_successful(m2):
                synergy_scores.append(0.5)
            else:
                synergy_scores.append(0.0)
        
        return np.mean(synergy_scores)
    
    def _generate_synergy_recommendation(self,
                                       platform1: str,
                                       platform2: str,
                                       synergy_score: float) -> str:
        """Generate platform synergy recommendation."""
        if synergy_score > 0.7:
            return f"Strong synergy between {platform1} and {platform2} - coordinate posts"
        elif synergy_score > 0.5:
            return f"Moderate synergy - test coordinated campaigns"
        else:
            return f"Low synergy - focus on individual platform optimization"
    
    def _generate_cross_platform_strategy(self,
                                        platform_analysis: Dict[str, Any],
                                        synergies: Dict[str, Any]) -> List[str]:
        """Generate cross-platform strategy recommendations."""
        strategy = []
        
        # Find primary platform
        primary = max(
            platform_analysis.items(),
            key=lambda x: x[1]['avg_engagement'] * x[1]['success_rate']
        )
        
        strategy.append(f"Focus primary efforts on {primary[0]}")
        
        # Find complementary platforms
        for platform, analysis in platform_analysis.items():
            if platform != primary[0] and analysis['success_rate'] > 0.5:
                strategy.append(f"Use {platform} as complementary channel")
        
        # Add synergy-based recommendations
        high_synergies = [
            k for k, v in synergies.items()
            if v['score'] > 0.7
        ]
        
        for synergy_pair in high_synergies:
            strategy.append(f"Coordinate content across {synergy_pair}")
        
        return strategy
    
    def _analyze_metric_trend(self,
                            data: List[Dict[str, Any]],
                            metric: str) -> Dict[str, Any]:
        """Analyze trend for a specific metric."""
        if len(data) < 2:
            return {'slope': 0.0, 'r_squared': 0.0, 'trend_type': 'flat'}
        
        # Extract time series
        times = np.array([(d['timestamp'] - data[0]['timestamp']).days for d in data])
        values = np.array([d.get(metric, 0) for d in data])
        
        # Fit linear trend
        coeffs = np.polyfit(times, values, 1)
        slope = coeffs[0]
        
        # Calculate R-squared
        y_pred = np.polyval(coeffs, times)
        ss_res = np.sum((values - y_pred) ** 2)
        ss_tot = np.sum((values - np.mean(values)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        # Determine trend type
        if abs(slope) < 0.001:
            trend_type = 'flat'
        elif slope > 0.01:
            trend_type = 'strong_growth'
        elif slope > 0:
            trend_type = 'growth'
        elif slope < -0.01:
            trend_type = 'strong_decline'
        else:
            trend_type = 'decline'
        
        return {
            'slope': float(slope),
            'r_squared': float(r_squared),
            'trend_type': trend_type,
            'daily_change': float(slope)
        }
    
    def _determine_lifecycle_stage(self, data: List[Dict[str, Any]]) -> str:
        """Determine pattern lifecycle stage."""
        if len(data) < 5:
            return 'emerging'
        
        # Analyze recent vs historical performance
        mid_point = len(data) // 2
        early_avg = np.mean([d['engagement_rate'] for d in data[:mid_point]])
        recent_avg = np.mean([d['engagement_rate'] for d in data[mid_point:]])
        
        # Analyze growth rate
        growth_rate = (recent_avg - early_avg) / early_avg if early_avg > 0 else 0
        
        # Determine stage
        if growth_rate > 0.5:
            return 'rapid_growth'
        elif growth_rate > 0.1:
            return 'growth'
        elif growth_rate > -0.1:
            return 'maturity'
        elif growth_rate > -0.3:
            return 'decline'
        else:
            return 'obsolescence'
    
    def _calculate_momentum(self, data: List[Dict[str, Any]]) -> float:
        """Calculate pattern momentum score."""
        if len(data) < 3:
            return 0.5
        
        # Recent performance weight
        weights = np.exp(-np.arange(len(data)) * 0.1)[::-1]  # Recent data weighted more
        weights /= weights.sum()
        
        # Weighted average of engagement
        engagement_values = [d['engagement_rate'] for d in data]
        weighted_engagement = np.average(engagement_values, weights=weights)
        
        # Trend component
        trend = self._analyze_metric_trend(data, 'engagement_rate')
        trend_component = 1 / (1 + np.exp(-10 * trend['slope']))  # Sigmoid
        
        # Combine components
        momentum = 0.7 * weighted_engagement + 0.3 * trend_component
        
        return float(momentum)
    
    def _assess_saturation_risk(self, data: List[Dict[str, Any]]) -> float:
        """Assess risk of pattern saturation."""
        if len(data) < 10:
            return 0.0  # Not enough data
        
        # Check for declining returns
        recent_data = data[-10:]
        engagement_values = [d['engagement_rate'] for d in recent_data]
        
        # Calculate variance trend
        window_size = 3
        variances = []
        for i in range(len(engagement_values) - window_size + 1):
            window = engagement_values[i:i+window_size]
            variances.append(np.var(window))
        
        # Increasing variance with declining mean indicates saturation
        mean_trend = self._analyze_metric_trend(recent_data, 'engagement_rate')
        
        saturation_indicators = 0
        
        if mean_trend['slope'] < -0.005:
            saturation_indicators += 1
        
        if len(variances) > 1 and variances[-1] > variances[0] * 1.5:
            saturation_indicators += 1
        
        if engagement_values[-1] < np.mean(engagement_values) * 0.7:
            saturation_indicators += 1
        
        return saturation_indicators / 3.0
    
    def _find_inflection_points(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Find inflection points in pattern performance."""
        if len(data) < 5:
            return []
        
        inflection_points = []
        engagement_values = [d['engagement_rate'] for d in data]
        
        # Smooth data
        window_size = min(5, len(data) // 3)
        smoothed = np.convolve(engagement_values, np.ones(window_size)/window_size, mode='valid')
        
        # Find local maxima and minima
        for i in range(1, len(smoothed) - 1):
            if smoothed[i] > smoothed[i-1] and smoothed[i] > smoothed[i+1]:
                inflection_points.append({
                    'type': 'peak',
                    'index': i + window_size // 2,
                    'timestamp': data[i + window_size // 2]['timestamp'],
                    'value': smoothed[i]
                })
            elif smoothed[i] < smoothed[i-1] and smoothed[i] < smoothed[i+1]:
                inflection_points.append({
                    'type': 'trough',
                    'index': i + window_size // 2,
                    'timestamp': data[i + window_size // 2]['timestamp'],
                    'value': smoothed[i]
                })
        
        return inflection_points
    
    def _project_future_evolution(self,
                                data: List[Dict[str, Any]],
                                horizon_days: int = 30) -> Dict[str, Any]:
        """Project future pattern evolution."""
        if len(data) < 5:
            return {'error': 'Insufficient data for projection'}
        
        # Fit trend model
        times = np.array([(d['timestamp'] - data[0]['timestamp']).days for d in data])
        engagement_values = np.array([d['engagement_rate'] for d in data])
        
        # Try polynomial fit for non-linear trends
        degree = min(3, len(data) // 5)
        coeffs = np.polyfit(times, engagement_values, degree)
        
        # Project forward
        future_times = np.arange(times[-1] + 1, times[-1] + horizon_days + 1)
        projected_values = np.polyval(coeffs, future_times)
        
        # Apply bounds
        projected_values = np.clip(projected_values, 0, 1)
        
        # Calculate confidence intervals
        residuals = engagement_values - np.polyval(coeffs, times)
        std_error = np.std(residuals)
        
        return {
            'projected_engagement': float(projected_values[-1]),
            'projection_trajectory': projected_values.tolist(),
            'confidence_interval': {
                'lower': float(max(0, projected_values[-1] - 2 * std_error)),
                'upper': float(min(1, projected_values[-1] + 2 * std_error))
            },
            'projection_quality': 'high' if std_error < 0.05 else 'medium'
        }
    
    def _identify_evolution_patterns(self, data: List[Dict[str, Any]]) -> List[str]:
        """Identify patterns in evolution data."""
        patterns = []
        
        # Check for cyclical patterns
        if self._has_cyclical_pattern(data):
            patterns.append("Cyclical performance pattern detected")
        
        # Check for weekend/weekday patterns
        weekend_pattern = self._check_weekend_pattern(data)
        if weekend_pattern:
            patterns.append(f"Strong {weekend_pattern} pattern observed")
        
        # Check for decay pattern
        decay_rate = self._calculate_decay_rate(data)
        if decay_rate > 0.1:
            patterns.append(f"Performance decay detected (rate: {decay_rate:.2f})")
        
        # Check for platform-specific patterns
        platform_patterns = self._check_platform_patterns(data)
        patterns.extend(platform_patterns)
        
        return patterns
    
    def _has_cyclical_pattern(self, data: List[Dict[str, Any]]) -> bool:
        """Check for cyclical patterns in data."""
        if len(data) < 14:  # Need at least 2 weeks
            return False
        
        engagement_values = [d['engagement_rate'] for d in data]
        
        # Simple FFT-based cycle detection
        fft = np.fft.fft(engagement_values)
        frequencies = np.fft.fftfreq(len(engagement_values))
        
        # Find dominant frequency (excluding DC component)
        magnitudes = np.abs(fft[1:len(fft)//2])
        if len(magnitudes) > 0 and np.max(magnitudes) > np.mean(magnitudes) * 2:
            return True
        
        return False
    
    def _check_weekend_pattern(self, data: List[Dict[str, Any]]) -> Optional[str]:
        """Check for weekend vs weekday patterns."""
        weekend_values = []
        weekday_values = []
        
        for d in data:
            if d['timestamp'].weekday() >= 5:  # Saturday or Sunday
                weekend_values.append(d['engagement_rate'])
            else:
                weekday_values.append(d['engagement_rate'])
        
        if len(weekend_values) >= 3 and len(weekday_values) >= 5:
            weekend_avg = np.mean(weekend_values)
            weekday_avg = np.mean(weekday_values)
            
            if weekend_avg > weekday_avg * 1.2:
                return "weekend-strong"
            elif weekday_avg > weekend_avg * 1.2:
                return "weekday-strong"
        
        return None
    
    def _calculate_decay_rate(self, data: List[Dict[str, Any]]) -> float:
        """Calculate performance decay rate."""
        if len(data) < 5:
            return 0.0
        
        # Fit exponential decay model
        times = np.array([(d['timestamp'] - data[0]['timestamp']).days for d in data])
        values = np.array([d['engagement_rate'] for d in data])
        
        # Log transform for linear fitting
        log_values = np.log(values + 0.001)  # Add small constant to avoid log(0)
        
        try:
            decay_rate, _ = np.polyfit(times, log_values, 1)
            return abs(float(decay_rate))
        except:
            return 0.0
    
    def _check_platform_patterns(self, data: List[Dict[str, Any]]) -> List[str]:
        """Check for platform-specific patterns."""
        patterns = []
        
        # Group by platform
        platform_data = defaultdict(list)
        for d in data:
            platform_data[d['platform']].append(d['engagement_rate'])
        
        # Analyze each platform
        for platform, values in platform_data.items():
            if len(values) >= 5:
                cv = np.std(values) / np.mean(values) if np.mean(values) > 0 else 0
                
                if cv > 0.5:
                    patterns.append(f"High variability on {platform} (CV: {cv:.2f})")
                elif cv < 0.2:
                    patterns.append(f"Consistent performance on {platform}")
        
        return patterns
    
    def _generate_evolution_recommendations(self,
                                          trend_analysis: Dict[str, Any],
                                          evolution_patterns: List[str]) -> List[str]:
        """Generate recommendations based on evolution analysis."""
        recommendations = []
        
        # Trend-based recommendations
        lifecycle = trend_analysis.get('lifecycle_stage', 'unknown')
        if lifecycle == 'rapid_growth':
            recommendations.append("Pattern in rapid growth - increase usage frequency")
        elif lifecycle == 'decline':
            recommendations.append("Pattern declining - consider refreshing or phasing out")
        elif lifecycle == 'maturity':
            recommendations.append("Pattern mature - optimize for consistency")
        
        # Saturation risk
        saturation = trend_analysis.get('saturation_risk', 0)
        if saturation > 0.7:
            recommendations.append("High saturation risk - diversify pattern usage")
        
        # Pattern-based recommendations
        if "Cyclical performance pattern detected" in evolution_patterns:
            recommendations.append("Exploit cyclical nature - time usage to peak periods")
        
        if any("weekend-strong" in p for p in evolution_patterns):
            recommendations.append("Focus usage on weekends for optimal performance")
        
        return recommendations
    
    def _calculate_failure_metrics(self, mappings: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate failure metrics for pattern mappings."""
        total = len(mappings)
        if total == 0:
            return {'failure_rate': 0.0, 'conditional_failure_rate': 0.0}
        
        failures = 0
        conditional_failures = 0
        
        for mapping in mappings:
            metrics = SuccessMetrics.from_dict(mapping['success_metrics'])
            
            if not self._is_successful(metrics):
                failures += 1
                
                # Check if failure is conditional
                if 'context' in mapping.get('content_features', {}):
                    conditional_failures += 1
        
        return {
            'failure_rate': failures / total,
            'conditional_failure_rate': conditional_failures / total if failures > 0 else 0
        }
    
    def _is_declining_pattern(self, pattern_id: str) -> bool:
        """Check if pattern is declining."""
        if pattern_id not in self.temporal_evolution:
            return False
        
        recent_data = self.temporal_evolution[pattern_id][-10:]
        if len(recent_data) < 5:
            return False
        
        trend = self._analyze_metric_trend(recent_data, 'engagement_rate')
        return trend['slope'] < -0.01 and trend['r_squared'] > 0.5
    
    def _analyze_failure_pattern(self,
                               pattern_id: str,
                               mappings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze failure pattern details."""
        failures = []
        
        for mapping in mappings:
            metrics = SuccessMetrics.from_dict(mapping['success_metrics'])
            if not self._is_successful(metrics):
                failures.append(mapping)
        
        # Identify common failure reasons
        reasons = []
        
        # Low engagement
        avg_engagement = np.mean([
            SuccessMetrics.from_dict(f['success_metrics']).engagement_rate 
            for f in failures
        ])
        if avg_engagement < 0.05:
            reasons.append("Extremely low engagement")
        
        # Poor retention
        avg_retention = np.mean([
            SuccessMetrics.from_dict(f['success_metrics']).retention_rate 
            for f in failures
        ])
        if avg_retention < 0.3:
            reasons.append("Poor retention rates")
        
        # Context analysis
        contexts = []
        for failure in failures:
            if 'content_features' in failure:
                contexts.extend(list(failure['content_features'].keys()))
        
        common_contexts = [c for c, count in Counter(contexts).most_common(3)]
        
        return {
            'reasons': reasons,
            'contexts': common_contexts,
            'alternatives': self._suggest_alternatives(pattern_id, reasons)
        }
    
    def _suggest_alternatives(self,
                            pattern_id: str,
                            failure_reasons: List[str]) -> List[str]:
        """Suggest alternatives for failing pattern."""
        alternatives = []
        
        pattern = self.pattern_db.get_pattern(pattern_id)
        if not pattern:
            return alternatives
        
        # Find successful patterns in same category
        category = PatternCategory(pattern['category'])
        
        # Query for high-performing patterns
        # This is simplified - would use actual query
        alternatives.append(f"Consider high-engagement {category.value} patterns")
        
        if "Extremely low engagement" in failure_reasons:
            alternatives.append("Use patterns with proven engagement hooks")
        
        if "Poor retention rates" in failure_reasons:
            alternatives.append("Focus on patterns with strong narrative structure")
        
        return alternatives
    
    def _identify_failure_conditions(self,
                                   pattern_id: str,
                                   mappings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify conditions leading to failure."""
        conditions = []
        
        # Separate failures and successes
        failures = []
        successes = []
        
        for mapping in mappings:
            metrics = SuccessMetrics.from_dict(mapping['success_metrics'])
            if self._is_successful(metrics):
                successes.append(mapping)
            else:
                failures.append(mapping)
        
        # Analyze feature differences
        if failures and successes:
            # Platform-based conditions
            failure_platforms = Counter([
                SuccessMetrics.from_dict(f['success_metrics']).platform 
                for f in failures
            ])
            
            for platform, count in failure_platforms.most_common():
                failure_rate = count / len([f for f in mappings if 
                    SuccessMetrics.from_dict(f['success_metrics']).platform == platform])
                
                if failure_rate > 0.7:
                    conditions.append({
                        'type': 'platform',
                        'value': platform,
                        'failure_rate': failure_rate
                    })
            
            # Time-based conditions
            failure_hours = [
                SuccessMetrics.from_dict(f['success_metrics']).timestamp.hour 
                for f in failures
            ]
            
            if failure_hours:
                common_hours = [h for h, c in Counter(failure_hours).most_common(3)]
                conditions.append({
                    'type': 'time_of_day',
                    'value': common_hours,
                    'failure_rate': len(failure_hours) / len(failures)
                })
        
        return conditions
    
    def _identify_success_conditions(self,
                                   pattern_id: str,
                                   mappings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify conditions for success."""
        conditions = []
        
        successes = [
            m for m in mappings 
            if self._is_successful(SuccessMetrics.from_dict(m['success_metrics']))
        ]
        
        if not successes:
            return conditions
        
        # Platform success
        success_platforms = Counter([
            SuccessMetrics.from_dict(s['success_metrics']).platform 
            for s in successes
        ])
        
        for platform, count in success_platforms.most_common(2):
            success_rate = count / len(successes)
            if success_rate > 0.4:
                conditions.append({
                    'type': 'platform',
                    'value': platform,
                    'success_rate': success_rate
                })
        
        # Feature patterns
        common_features = defaultdict(int)
        for success in successes:
            for feature, value in success.get('content_features', {}).items():
                if isinstance(value, bool) and value:
                    common_features[feature] += 1
        
        for feature, count in common_features.items():
            if count / len(successes) > 0.6:
                conditions.append({
                    'type': 'feature',
                    'value': feature,
                    'success_rate': count / len(successes)
                })
        
        return conditions
    
    def _analyze_pattern_decline(self, pattern_id: str) -> Dict[str, Any]:
        """Analyze pattern decline details."""
        evolution = self.temporal_evolution[pattern_id]
        
        # Find peak
        engagement_values = [e['engagement_rate'] for e in evolution]
        peak_idx = np.argmax(engagement_values)
        peak_time = evolution[peak_idx]['timestamp']
        
        # Calculate decline rate
        post_peak = evolution[peak_idx:]
        if len(post_peak) > 2:
            trend = self._analyze_metric_trend(post_peak, 'engagement_rate')
            decline_rate = abs(trend['slope'])
        else:
            decline_rate = 0.0
        
        # Analyze decline reasons
        reasons = []
        
        # Check for saturation
        if self._assess_saturation_risk(evolution) > 0.7:
            reasons.append("Market saturation")
        
        # Check for seasonal effects
        if self._has_seasonal_decline(evolution):
            reasons.append("Seasonal decline")
        
        # Check for competitive patterns
        reasons.append("Possible emergence of competitive patterns")
        
        return {
            'rate': decline_rate,
            'peak': peak_time.isoformat(),
            'reasons': reasons
        }
    
    def _has_seasonal_decline(self, evolution: List[Dict[str, Any]]) -> bool:
        """Check if decline is seasonal."""
        if len(evolution) < 30:
            return False
        
        # Group by month
        monthly_avg = defaultdict(list)
        for e in evolution:
            month = e['timestamp'].month
            monthly_avg[month].append(e['engagement_rate'])
        
        # Check for monthly patterns
        if len(monthly_avg) >= 3:
            month_means = {m: np.mean(v) for m, v in monthly_avg.items()}
            variance = np.var(list(month_means.values()))
            return variance > 0.01
        
        return False
    
    def _find_failure_correlations(self,
                                 consistent_failures: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Find correlations between failing patterns."""
        correlations = defaultdict(list)
        
        if len(consistent_failures) < 2:
            return dict(correlations)
        
        # Group by failure reasons
        reason_groups = defaultdict(list)
        for failure in consistent_failures:
            for reason in failure['failure_reasons']:
                reason_groups[reason].append(failure['pattern_id'])
        
        # Find patterns that fail for same reasons
        for reason, pattern_ids in reason_groups.items():
            if len(pattern_ids) > 1:
                correlations[reason] = pattern_ids
        
        return dict(correlations)
    
    def _generate_recovery_strategies(self,
                                    failure_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate strategies to recover from failures."""
        strategies = []
        
        # For consistent failures
        for failure in failure_analysis['consistent_failures']:
            strategies.append({
                'pattern_id': failure['pattern_id'],
                'strategy': 'replace',
                'actions': [
                    "Discontinue pattern usage",
                    "Replace with high-performing alternatives",
                    f"Focus on patterns without issues: {', '.join(failure['failure_reasons'])}"
                ]
            })
        
        # For conditional failures
        for failure in failure_analysis['conditional_failures']:
            strategies.append({
                'pattern_id': failure['pattern_id'],
                'strategy': 'conditional_use',
                'actions': [
                    f"Only use when conditions are favorable",
                    f"Optimal conditions: {failure['success_conditions']}",
                    f"Avoid: {failure['failure_conditions']}"
                ]
            })
        
        # For declining patterns
        for decline in failure_analysis['declining_patterns']:
            strategies.append({
                'pattern_id': decline['pattern_id'],
                'strategy': 'revitalize',
                'actions': [
                    "Refresh pattern with variations",
                    "Combine with trending patterns",
                    "Reduce usage frequency to prevent oversaturation"
                ]
            })
        
        return strategies
    
    def _create_success_timeline(self, pattern_id: str) -> pd.DataFrame:
        """Create timeline of pattern success metrics."""
        mappings = self.success_mappings[pattern_id]
        
        timeline_data = []
        for mapping in mappings:
            metrics = SuccessMetrics.from_dict(mapping['success_metrics'])
            timeline_data.append({
                'timestamp': metrics.timestamp,
                'engagement': metrics.engagement_rate,
                'virality': metrics.virality_score,
                'retention': metrics.retention_rate,
                'success': 1 if self._is_successful(metrics) else 0
            })
        
        return pd.DataFrame(timeline_data).sort_values('timestamp')
    
    def _analyze_internal_trends(self, timeline: pd.DataFrame) -> Dict[str, Any]:
        """Analyze internal trend patterns."""
        if timeline.empty:
            return {}
        
        # Rolling statistics
        timeline['engagement_ma7'] = timeline['engagement'].rolling(7, min_periods=1).mean()
        timeline['virality_ma7'] = timeline['virality'].rolling(7, min_periods=1).mean()
        
        # Trend detection
        trends = {
            'engagement_trend': self._detect_trend_changes(timeline['engagement_ma7']),
            'virality_trend': self._detect_trend_changes(timeline['virality_ma7']),
            'correlation_matrix': timeline[['engagement', 'virality', 'retention']].corr().to_dict(),
            'volatility': {
                'engagement': timeline['engagement'].std(),
                'virality': timeline['virality'].std()
            }
        }
        
        return trends
    
    def _detect_trend_changes(self, series: pd.Series) -> List[Dict[str, Any]]:
        """Detect significant trend changes in time series."""
        if len(series) < 10:
            return []
        
        changes = []
        
        # Simple change point detection
        for i in range(10, len(series) - 10):
            before_mean = series[i-10:i].mean()
            after_mean = series[i:i+10].mean()
            
            change_ratio = after_mean / before_mean if before_mean > 0 else 1
            
            if change_ratio > 1.5:
                changes.append({
                    'index': i,
                    'type': 'surge',
                    'magnitude': change_ratio
                })
            elif change_ratio < 0.67:
                changes.append({
                    'index': i,
                    'type': 'drop',
                    'magnitude': change_ratio
                })
        
        return changes
    
    def _analyze_external_trends(self,
                               pattern_timeline: pd.DataFrame,
                               external_trends: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze correlation with external trends."""
        correlations = {}
        
        for trend in external_trends:
            if 'timeline' in trend and 'name' in trend:
                # Align timelines
                trend_df = pd.DataFrame(trend['timeline'])
                
                # Merge on date
                merged = pd.merge_asof(
                    pattern_timeline.sort_values('timestamp'),
                    trend_df.sort_values('timestamp'),
                    on='timestamp',
                    direction='nearest'
                )
                
                # Calculate correlation
                if 'value' in merged.columns:
                    corr = merged['engagement'].corr(merged['value'])
                    correlations[trend['name']] = {
                        'correlation': corr,
                        'lag_analysis': self._analyze_lag_correlation(
                            merged['engagement'], merged['value']
                        )
                    }
        
        return correlations
    
    def _analyze_lag_correlation(self,
                               series1: pd.Series,
                               series2: pd.Series,
                               max_lag: int = 7) -> Dict[str, Any]:
        """Analyze correlation at different time lags."""
        best_lag = 0
        best_corr = series1.corr(series2)
        
        for lag in range(1, min(max_lag, len(series1) // 2)):
            # Positive lag (series2 leads series1)
            corr_pos = series1[lag:].corr(series2[:-lag])
            if abs(corr_pos) > abs(best_corr):
                best_corr = corr_pos
                best_lag = lag
            
            # Negative lag (series1 leads series2)
            corr_neg = series1[:-lag].corr(series2[lag:])
            if abs(corr_neg) > abs(best_corr):
                best_corr = corr_neg
                best_lag = -lag
        
        return {
            'best_lag_days': best_lag,
            'best_correlation': best_corr,
            'relationship': 'leading' if best_lag < 0 else 'lagging' if best_lag > 0 else 'concurrent'
        }
    
    def _identify_trend_drivers(self,
                              timeline: pd.DataFrame,
                              internal: Dict[str, Any],
                              external: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify key drivers of pattern trends."""
        drivers = []
        
        # Internal drivers
        if internal.get('correlation_matrix', {}).get('engagement', {}).get('virality', 0) > 0.7:
            drivers.append({
                'type': 'internal',
                'driver': 'virality',
                'strength': internal['correlation_matrix']['engagement']['virality'],
                'description': 'Strong virality drives engagement'
            })
        
        # External drivers
        for trend_name, correlation_data in external.items():
            if abs(correlation_data['correlation']) > 0.6:
                drivers.append({
                    'type': 'external',
                    'driver': trend_name,
                    'strength': correlation_data['correlation'],
                    'lag': correlation_data['lag_analysis']['best_lag_days'],
                    'description': f"{trend_name} {'leads' if correlation_data['lag_analysis']['best_lag_days'] > 0 else 'follows'} pattern performance"
                })
        
        # Sort by strength
        drivers.sort(key=lambda x: abs(x['strength']), reverse=True)
        
        return drivers
    
    def _calculate_trend_momentum(self, timeline: pd.DataFrame) -> Dict[str, float]:
        """Calculate momentum indicators for trend."""
        if len(timeline) < 5:
            return {'momentum': 0.5, 'acceleration': 0.0}
        
        # Recent vs historical performance
        recent = timeline.tail(len(timeline) // 3)
        historical = timeline.head(len(timeline) // 3)
        
        momentum = recent['engagement'].mean() / historical['engagement'].mean() if historical['engagement'].mean() > 0 else 1
        
        # Acceleration (second derivative)
        if len(timeline) >= 10:
            # Fit polynomial to detect acceleration
            x = np.arange(len(timeline))
            y = timeline['engagement'].values
            coeffs = np.polyfit(x, y, 2)
            acceleration = coeffs[0] * 2
        else:
            acceleration = 0.0
        
        return {
            'momentum': float(momentum),
            'acceleration': float(acceleration),
            'momentum_state': 'accelerating' if acceleration > 0.001 else 'decelerating' if acceleration < -0.001 else 'steady'
        }
    
    def _predict_trend_sustainability(self,
                                    timeline: pd.DataFrame,
                                    drivers: List[Dict[str, Any]]) -> float:
        """Predict how sustainable current trend is."""
        sustainability_score = 0.5
        
        # Factor 1: Trend consistency
        if len(timeline) >= 10:
            recent_volatility = timeline['engagement'].tail(10).std()
            historical_volatility = timeline['engagement'].head(10).std()
            
            if recent_volatility < historical_volatility:
                sustainability_score += 0.1
            else:
                sustainability_score -= 0.1
        
        # Factor 2: Driver stability
        external_drivers = [d for d in drivers if d['type'] == 'external']
        if external_drivers:
            # Multiple external drivers increase sustainability
            sustainability_score += min(0.2, len(external_drivers) * 0.05)
        
        # Factor 3: Growth rate sustainability
        recent_growth = timeline['engagement'].pct_change().tail(10).mean()
        if 0 < recent_growth < 0.1:  # Moderate growth is sustainable
            sustainability_score += 0.2
        elif recent_growth > 0.3:  # Very high growth is unsustainable
            sustainability_score -= 0.2
        
        return max(0, min(1, sustainability_score))
    
    def _identify_trend_opportunities(self,
                                    internal: Dict[str, Any],
                                    external: Dict[str, Any]) -> List[str]:
        """Identify opportunities based on trend analysis."""
        opportunities = []
        
        # Internal opportunities
        for trend_type in ['engagement_trend', 'virality_trend']:
            if trend_type in internal:
                for change in internal[trend_type]:
                    if change['type'] == 'surge':
                        opportunities.append(f"Capitalize on {trend_type} surge at index {change['index']}")
        
        # External opportunities
        for trend_name, correlation in external.items():
            if correlation['correlation'] > 0.7:
                lag = correlation['lag_analysis']['best_lag_days']
                if lag > 0:
                    opportunities.append(f"Prepare for impact from {trend_name} in {lag} days")
                elif lag < 0:
                    opportunities.append(f"Lead {trend_name} trend by {abs(lag)} days")
        
        # Volatility opportunities
        if internal.get('volatility', {}).get('engagement', 0) < 0.05:
            opportunities.append("Low volatility - ideal for scaling usage")
        
        return opportunities
    
    def _extract_prediction_features(self,
                                   pattern_id: str,
                                   platform: str) -> Optional[List[float]]:
        """Extract features for ML prediction."""
        if pattern_id not in self.success_mappings:
            return None
        
        mappings = self.success_mappings[pattern_id]
        if len(mappings) < 5:
            return None
        
        features = []
        
        # Historical performance features
        recent_metrics = [
            SuccessMetrics.from_dict(m['success_metrics']) 
            for m in mappings[-10:]
        ]
        
        features.extend([
            np.mean([m.engagement_rate for m in recent_metrics]),
            np.std([m.engagement_rate for m in recent_metrics]),
            np.mean([m.virality_score for m in recent_metrics]),
            np.mean([m.retention_rate for m in recent_metrics])
        ])
        
        # Platform encoding
        platforms = ['tiktok', 'youtube', 'instagram']
        for p in platforms:
            features.append(1.0 if p == platform else 0.0)
        
        # Temporal features
        now = datetime.now()
        features.extend([
            now.hour / 24.0,
            now.weekday() / 7.0,
            now.day / 31.0
        ])
        
        # Pattern age
        first_use = datetime.fromisoformat(mappings[0]['timestamp'])
        age_days = (now - first_use).days
        features.append(age_days / 365.0)
        
        # Usage frequency
        features.append(len(mappings) / age_days if age_days > 0 else 0)
        
        return features
    
    def _statistical_prediction(self,
                              pattern_id: str,
                              platform: str,
                              horizon_days: int) -> Dict[str, Any]:
        """Statistical prediction fallback."""
        mappings = self.success_mappings[pattern_id]
        
        # Filter by platform
        platform_mappings = [
            m for m in mappings 
            if SuccessMetrics.from_dict(m['success_metrics']).platform == platform
        ]
        
        if not platform_mappings:
            platform_mappings = mappings
        
        # Calculate statistics
        recent_metrics = [
            SuccessMetrics.from_dict(m['success_metrics']) 
            for m in platform_mappings[-20:]
        ]
        
        if not recent_metrics:
            return {
                'success_probability': 0.5,
                'viral_probability': 0.1,
                'expected_engagement': 0.1,
                'expected_virality': 0.05,
                'confidence_interval': {'lower': 0.05, 'upper': 0.15},
                'risk_factors': ['Insufficient data']
            }
        
        # Calculate trends
        engagement_trend = self._calculate_simple_trend([m.engagement_rate for m in recent_metrics])
        
        # Project forward
        current_avg = np.mean([m.engagement_rate for m in recent_metrics[-5:]])
        projected = current_avg + (engagement_trend * horizon_days)
        projected = max(0, min(1, projected))
        
        return {
            'success_probability': self._calculate_success_rate(recent_metrics),
            'viral_probability': self._calculate_viral_probability(recent_metrics),
            'expected_engagement': float(projected),
            'expected_virality': float(np.mean([m.virality_score for m in recent_metrics])),
            'confidence_interval': {
                'lower': float(projected * 0.7),
                'upper': float(projected * 1.3)
            },
            'risk_factors': self._identify_risk_factors(pattern_id, platform)
        }
    
    def _calculate_simple_trend(self, values: List[float]) -> float:
        """Calculate simple linear trend."""
        if len(values) < 2:
            return 0.0
        
        x = np.arange(len(values))
        slope, _ = np.polyfit(x, values, 1)
        return float(slope)
    
    def _predict_metric(self,
                       pattern_id: str,
                       metric: str,
                       horizon_days: int) -> float:
        """Predict specific metric value."""
        if pattern_id not in self.temporal_evolution:
            return 0.1
        
        data = self.temporal_evolution[pattern_id]
        if len(data) < 5:
            return 0.1
        
        # Extract metric values
        values = [d.get(metric, 0) for d in data]
        times = np.arange(len(values))
        
        # Fit trend model
        if len(values) > 20:
            # Use more complex model for longer history
            degree = min(3, len(values) // 10)
            coeffs = np.polyfit(times, values, degree)
            predicted = np.polyval(coeffs, len(values) + horizon_days)
        else:
            # Simple linear trend
            slope, intercept = np.polyfit(times, values, 1)
            predicted = slope * (len(values) + horizon_days) + intercept
        
        return float(max(0, min(1, predicted)))
    
    def _calculate_confidence_interval(self, pattern_id: str) -> Dict[str, float]:
        """Calculate confidence interval for predictions."""
        if pattern_id not in self.success_mappings:
            return {'lower': 0.0, 'upper': 1.0}
        
        mappings = self.success_mappings[pattern_id]
        if len(mappings) < 5:
            return {'lower': 0.0, 'upper': 1.0}
        
        # Calculate historical variance
        metrics = [SuccessMetrics.from_dict(m['success_metrics']) for m in mappings]
        engagement_values = [m.engagement_rate for m in metrics]
        
        std_dev = np.std(engagement_values)
        mean = np.mean(engagement_values)
        
        # 95% confidence interval
        margin = 1.96 * std_dev
        
        return {
            'lower': float(max(0, mean - margin)),
            'upper': float(min(1, mean + margin))
        }
    
    def _identify_risk_factors(self, pattern_id: str, platform: str) -> List[str]:
        """Identify risk factors for pattern success."""
        risks = []
        
        # Check pattern age
        if pattern_id in self.success_mappings:
            first_use = datetime.fromisoformat(self.success_mappings[pattern_id][0]['timestamp'])
            age_days = (datetime.now() - first_use).days
            
            if age_days > 90:
                risks.append("Pattern may be reaching saturation")
        
        # Check recent performance
        if pattern_id in self.temporal_evolution:
            recent = self.temporal_evolution[pattern_id][-10:]
            if len(recent) >= 5:
                trend = self._analyze_metric_trend(recent, 'engagement_rate')
                if trend['slope'] < -0.01:
                    risks.append("Declining performance trend")
        
        # Platform-specific risks
        platform_risks = {
            'tiktok': "High competition and fast trend cycles",
            'youtube': "Longer content format may not suit pattern",
            'instagram': "Algorithm changes affecting reach"
        }
        
        if platform in platform_risks:
            risks.append(platform_risks[platform])
        
        return risks
    
    def _calculate_stability(self, metrics: List[SuccessMetrics]) -> float:
        """Calculate performance stability score."""
        if len(metrics) < 3:
            return 0.5
        
        # Calculate coefficient of variation
        engagement_values = [m.engagement_rate for m in metrics]
        cv = np.std(engagement_values) / np.mean(engagement_values) if np.mean(engagement_values) > 0 else 1
        
        # Convert to stability score (lower CV = higher stability)
        stability = 1 / (1 + cv)
        
        return float(stability)
    
    def _calculate_growth_rate(self, mappings: List[Dict[str, Any]]) -> float:
        """Calculate pattern growth rate."""
        if len(mappings) < 5:
            return 0.0
        
        # Compare recent to historical performance
        mid_point = len(mappings) // 2
        
        historical_metrics = [
            SuccessMetrics.from_dict(m['success_metrics']) 
            for m in mappings[:mid_point]
        ]
        recent_metrics = [
            SuccessMetrics.from_dict(m['success_metrics']) 
            for m in mappings[mid_point:]
        ]
        
        historical_avg = np.mean([m.engagement_rate for m in historical_metrics])
        recent_avg = np.mean([m.engagement_rate for m in recent_metrics])
        
        if historical_avg > 0:
            growth_rate = (recent_avg - historical_avg) / historical_avg
            return float(growth_rate)
        
        return 0.0
    
    def _find_peak_performance(self, mappings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Find peak performance period."""
        if not mappings:
            return {}
        
        # Find best performing instance
        best_idx = 0
        best_score = 0
        
        for i, mapping in enumerate(mappings):
            metrics = SuccessMetrics.from_dict(mapping['success_metrics'])
            score = (
                metrics.engagement_rate * 0.4 +
                metrics.virality_score * 0.3 +
                metrics.retention_rate * 0.3
            )
            
            if score > best_score:
                best_score = score
                best_idx = i
        
        best_mapping = mappings[best_idx]
        best_metrics = SuccessMetrics.from_dict(best_mapping['success_metrics'])
        
        return {
            'timestamp': best_metrics.timestamp.isoformat(),
            'engagement': best_metrics.engagement_rate,
            'virality': best_metrics.virality_score,
            'composite_score': best_score,
            'platform': best_metrics.platform
        }
    
    def _calculate_consistency(self, metrics: List[SuccessMetrics]) -> float:
        """Calculate consistency score."""
        if len(metrics) < 2:
            return 0.5
        
        # Check consistency across multiple dimensions
        engagement_cv = np.std([m.engagement_rate for m in metrics]) / np.mean([m.engagement_rate for m in metrics])
        retention_cv = np.std([m.retention_rate for m in metrics]) / np.mean([m.retention_rate for m in metrics])
        
        # Average CV across metrics
        avg_cv = (engagement_cv + retention_cv) / 2
        
        # Convert to consistency score
        consistency = 1 / (1 + avg_cv)
        
        return float(consistency)
    
    def _analyze_content_differences(self,
                                   successful: List[Dict[str, Any]],
                                   unsuccessful: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze content differences between successful and unsuccessful instances."""
        if not successful or not unsuccessful:
            return {}
        
        # Extract content features
        success_features = defaultdict(int)
        fail_features = defaultdict(int)
        
        for s in successful:
            for feature, value in s.get('content_features', {}).items():
                if isinstance(value, bool) and value:
                    success_features[feature] += 1
        
        for u in unsuccessful:
            for feature, value in u.get('content_features', {}).items():
                if isinstance(value, bool) and value:
                    fail_features[feature] += 1
        
        # Find discriminating features
        discriminating = {}
        
        for feature in set(success_features.keys()) | set(fail_features.keys()):
            success_rate = success_features[feature] / len(successful) if successful else 0
            fail_rate = fail_features[feature] / len(unsuccessful) if unsuccessful else 0
            
            if abs(success_rate - fail_rate) > 0.3:
                discriminating[feature] = {
                    'success_rate': success_rate,
                    'fail_rate': fail_rate,
                    'impact': success_rate - fail_rate
                }
        
        return discriminating
    
    def _analyze_timing_patterns(self, successful: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze timing patterns of successful instances."""
        if not successful:
            return {}
        
        timing_patterns = {
            'hour_distribution': defaultdict(int),
            'weekday_distribution': defaultdict(int),
            'best_times': []
        }
        
        for s in successful:
            metrics = SuccessMetrics.from_dict(s['success_metrics'])
            timing_patterns['hour_distribution'][metrics.timestamp.hour] += 1
            timing_patterns['weekday_distribution'][metrics.timestamp.weekday()] += 1
        
        # Find best times
        total = len(successful)
        for hour, count in timing_patterns['hour_distribution'].items():
            if count / total > 0.15:  # More than 15% of successes
                timing_patterns['best_times'].append({
                    'hour': hour,
                    'percentage': count / total
                })
        
        return timing_patterns
    
    def _analyze_platform_factors(self,
                                successful: List[Dict[str, Any]],
                                current_platform: str) -> Dict[str, Any]:
        """Analyze platform-specific success factors."""
        platform_success = defaultdict(list)
        
        for s in successful:
            metrics = SuccessMetrics.from_dict(s['success_metrics'])
            platform_success[metrics.platform].append(metrics.engagement_rate)
        
        factors = {}
        
        for platform, engagements in platform_success.items():
            if engagements:
                factors[platform] = {
                    'avg_engagement': np.mean(engagements),
                    'success_count': len(engagements),
                    'is_optimal': platform == current_platform
                }
        
        return factors
    
    def _analyze_contextual_factors(self,
                                  successful: List[Dict[str, Any]],
                                  unsuccessful: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze contextual factors affecting success."""
        # Extract contexts
        success_contexts = []
        fail_contexts = []
        
        for s in successful:
            if 'context' in s.get('content_features', {}):
                success_contexts.append(s['content_features']['context'])
        
        for u in unsuccessful:
            if 'context' in u.get('content_features', {}):
                fail_contexts.append(u['content_features']['context'])
        
        # Find common patterns
        common_success = Counter(success_contexts).most_common(5)
        common_fail = Counter(fail_contexts).most_common(5)
        
        return {
            'success_contexts': [c[0] for c in common_success],
            'failure_contexts': [c[0] for c in common_fail],
            'context_impact': len(set(success_contexts) - set(fail_contexts))
        }
    
    def _identify_quality_indicators(self, successful: List[Dict[str, Any]]) -> List[str]:
        """Identify quality indicators from successful instances."""
        indicators = []
        
        if not successful:
            return indicators
        
        # High engagement consistency
        engagement_values = [
            SuccessMetrics.from_dict(s['success_metrics']).engagement_rate 
            for s in successful
        ]
        
        if np.std(engagement_values) < 0.05:
            indicators.append("Consistent high engagement")
        
        # High retention
        avg_retention = np.mean([
            SuccessMetrics.from_dict(s['success_metrics']).retention_rate 
            for s in successful
        ])
        
        if avg_retention > 0.7:
            indicators.append("Excellent retention rates")
        
        # Viral potential
        viral_count = sum(1 for s in successful 
                         if SuccessMetrics.from_dict(s['success_metrics']).virality_score > 0.2)
        
        if viral_count / len(successful) > 0.3:
            indicators.append("Strong viral potential")
        
        return indicators
    
    def _rank_success_factors(self, factors: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Rank success factors by importance."""
        ranked_factors = []
        
        # Content factors
        for feature, data in factors.get('content_factors', {}).items():
            ranked_factors.append({
                'name': f"content_feature_{feature}",
                'importance': abs(data['impact']),
                'recommendation': f"{'Include' if data['impact'] > 0 else 'Avoid'} {feature}"
            })
        
        # Timing factors
        if factors.get('timing_factors', {}).get('best_times'):
            best_time = max(
                factors['timing_factors']['best_times'],
                key=lambda x: x['percentage']
            )
            ranked_factors.append({
                'name': 'optimal_timing',
                'importance': best_time['percentage'],
                'recommendation': f"Post at {best_time['hour']}:00"
            })
        
        # Platform factors
        platform_data = factors.get('platform_factors', {})
        if platform_data:
            best_platform = max(
                platform_data.items(),
                key=lambda x: x[1]['avg_engagement']
            )
            ranked_factors.append({
                'name': 'platform_optimization',
                'importance': best_platform[1]['avg_engagement'],
                'recommendation': f"Optimize for {best_platform[0]}"
            })
        
        # Sort by importance
        ranked_factors.sort(key=lambda x: x['importance'], reverse=True)
        
        return ranked_factors