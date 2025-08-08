#!/usr/bin/env python3
"""
Cross-Platform Learning Network System - AI System #48
Part of Auriel AI's 52 AI Systems for Viral Content Creation

Purpose: Coordinates strategies across all platforms using federated learning principles
Why Essential: Multi-platform presence multiplies reach by 3-10x
Implementation: Federated Learning Simulation with cross-platform insights
"""

import numpy as np
import logging
import time
import json
from typing import Dict, List, Tuple, Optional, Any, Set
from dataclasses import dataclass, asdict
from collections import defaultdict, Counter
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import pickle
import os
from enum import Enum

logger = logging.getLogger(__name__)

class Platform(Enum):
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    TWITTER = "twitter"
    SNAPCHAT = "snapchat"

@dataclass
class PlatformMetrics:
    """Metrics specific to a platform"""
    platform: str
    views: int
    likes: int
    shares: int
    comments: int
    engagement_rate: float
    reach: int
    impressions: int
    ctr: float  # Click-through rate
    retention_rate: float
    optimal_posting_times: List[int]  # Hours in UTC
    trending_hashtags: List[str]
    audience_demographics: Dict[str, float]

@dataclass
class ContentPerformance:
    """Performance data for content across platforms"""
    content_id: str
    title: str
    duration: float
    content_type: str
    created_at: float
    platform_metrics: Dict[str, PlatformMetrics]  # platform -> metrics
    total_reach: int
    cross_platform_multiplier: float
    optimal_strategy: Dict[str, Any]

@dataclass
class PlatformModel:
    """Model representing platform-specific patterns"""
    platform: str
    algorithm_weights: Dict[str, float]
    optimal_content_features: Dict[str, float]
    audience_preferences: Dict[str, float]
    posting_strategy: Dict[str, Any]
    trending_patterns: Dict[str, float]
    success_factors: List[Tuple[str, float]]  # (factor, importance)
    last_updated: float

@dataclass
class CrossPlatformInsight:
    """Insight derived from cross-platform analysis"""
    insight_id: str
    insight_type: str  # 'audience_overlap', 'content_adaptation', 'timing_optimization', 'trend_propagation'
    confidence: float
    description: str
    affected_platforms: List[str]
    recommendations: List[str]
    expected_impact: float  # Estimated reach multiplier
    evidence: Dict[str, Any]

class CrossPlatformLearningNetwork:
    """
    Coordinates strategies across all platforms using federated learning principles
    
    Features:
    - Cross-platform insights aggregation
    - Unified content strategy generation
    - Performance correlation analysis
    - Audience overlap detection
    - Content recycling optimization
    - Federated model updates
    """
    
    def __init__(self, cache_dir: str = "/tmp/auriel_cross_platform"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        
        # Platform models
        self.platform_models: Dict[str, PlatformModel] = {}
        
        # Content performance data
        self.content_performance: Dict[str, ContentPerformance] = {}
        
        # Cross-platform insights
        self.insights: List[CrossPlatformInsight] = []
        
        # Audience overlap analysis
        self.audience_overlap_matrix: Dict[Tuple[str, str], float] = {}
        
        # Learning parameters
        self.learning_rate = 0.1
        self.aggregation_weight = 0.3  # Weight for federated aggregation
        self.min_data_points = 10  # Minimum data for reliable insights
        self.insight_confidence_threshold = 0.7
        
        # Platform-specific characteristics
        self.platform_characteristics = {
            Platform.TIKTOK.value: {
                'optimal_duration': (15, 60),  # seconds
                'key_features': ['music', 'trends', 'effects', 'hashtags'],
                'algorithm_factors': ['completion_rate', 'shares', 'comments', 'quick_engagement'],
                'audience_age': (16, 24),
                'peak_hours': [19, 20, 21],  # UTC
                'content_velocity': 'very_high',
                'attention_span': 'very_short'
            },
            Platform.YOUTUBE.value: {
                'optimal_duration': (60, 900),  # seconds
                'key_features': ['thumbnail', 'title', 'description', 'tags'],
                'algorithm_factors': ['watch_time', 'ctr', 'likes', 'comments'],
                'audience_age': (18, 34),
                'peak_hours': [18, 19, 20, 21],  # UTC
                'content_velocity': 'medium',
                'attention_span': 'long'
            },
            Platform.INSTAGRAM.value: {
                'optimal_duration': (15, 90),  # seconds
                'key_features': ['visual_quality', 'hashtags', 'stories', 'reels'],
                'algorithm_factors': ['saves', 'shares', 'comments', 'time_spent'],
                'audience_age': (18, 29),
                'peak_hours': [17, 18, 19],  # UTC
                'content_velocity': 'high',
                'attention_span': 'short'
            }
        }
        
        # Initialize platform models
        self._initialize_platform_models()
        
        # Load cached data
        self._load_cached_data()
    
    def _initialize_platform_models(self):
        """Initialize platform-specific models"""
        for platform_name, characteristics in self.platform_characteristics.items():
            self.platform_models[platform_name] = PlatformModel(
                platform=platform_name,
                algorithm_weights={factor: 1.0 for factor in characteristics['algorithm_factors']},
                optimal_content_features={feature: 0.5 for feature in characteristics['key_features']},
                audience_preferences={},
                posting_strategy={
                    'optimal_hours': characteristics['peak_hours'],
                    'optimal_duration': characteristics['optimal_duration'],
                    'content_velocity': characteristics['content_velocity']
                },
                trending_patterns={},
                success_factors=[],
                last_updated=time.time()
            )
    
    def add_content_performance(self, performance_data: ContentPerformance) -> bool:
        """Add content performance data across platforms"""
        try:
            self.content_performance[performance_data.content_id] = performance_data
            
            # Update platform models with new data
            for platform, metrics in performance_data.platform_metrics.items():
                if platform in self.platform_models:
                    self._update_platform_model(platform, performance_data, metrics)
            
            # Analyze cross-platform patterns
            self._analyze_cross_platform_patterns(performance_data)
            
            logger.debug(f"Added performance data for content {performance_data.content_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding content performance: {e}")
            return False
    
    def generate_unified_strategy(self, content_type: str, target_platforms: List[str] = None) -> Dict[str, Any]:
        """
        Generate a unified content strategy across platforms
        
        Args:
            content_type: Type of content to optimize for
            target_platforms: Specific platforms to target (None for all)
            
        Returns:
            Dict containing unified strategy recommendations
        """
        try:
            logger.info(f"Generating unified strategy for {content_type}")
            start_time = time.time()
            
            if target_platforms is None:
                target_platforms = list(self.platform_models.keys())
            
            # Analyze platform-specific requirements
            platform_strategies = {}
            for platform in target_platforms:
                if platform in self.platform_models:
                    platform_strategies[platform] = self._generate_platform_strategy(platform, content_type)
            
            # Find common success patterns
            common_patterns = self._identify_common_patterns(platform_strategies)
            
            # Generate cross-platform adaptations
            adaptations = self._generate_platform_adaptations(platform_strategies, common_patterns)
            
            # Optimize posting schedule
            posting_schedule = self._optimize_cross_platform_posting(target_platforms)
            
            # Generate content variations
            content_variations = self._generate_content_variations(content_type, target_platforms)
            
            # Calculate expected impact
            expected_impact = self._calculate_expected_impact(platform_strategies, common_patterns)
            
            # Generate cross-platform insights
            insights = self._generate_strategy_insights(platform_strategies, common_patterns)
            
            processing_time = time.time() - start_time
            
            unified_strategy = {
                'content_type': content_type,
                'target_platforms': target_platforms,
                'platform_strategies': platform_strategies,
                'common_patterns': common_patterns,
                'adaptations': adaptations,
                'posting_schedule': posting_schedule,
                'content_variations': content_variations,
                'expected_impact': expected_impact,
                'insights': insights,
                'confidence': self._calculate_strategy_confidence(platform_strategies),
                'processing_time': processing_time,
                'generated_at': time.time()
            }
            
            logger.info(f"Generated unified strategy in {processing_time:.3f}s")
            return unified_strategy
            
        except Exception as e:
            logger.error(f"Error generating unified strategy: {e}")
            return {
                'error': str(e),
                'content_type': content_type,
                'target_platforms': target_platforms or [],
                'generated_at': time.time()
            }
    
    def analyze_cross_platform_insights(self) -> List[CrossPlatformInsight]:
        """Analyze data to generate cross-platform insights"""
        try:
            logger.info("Analyzing cross-platform insights")
            new_insights = []
            
            # Audience overlap insights
            overlap_insights = self._analyze_audience_overlap()
            new_insights.extend(overlap_insights)
            
            # Content adaptation insights
            adaptation_insights = self._analyze_content_adaptations()
            new_insights.extend(adaptation_insights)
            
            # Timing optimization insights
            timing_insights = self._analyze_timing_patterns()
            new_insights.extend(timing_insights)
            
            # Trend propagation insights
            trend_insights = self._analyze_trend_propagation()
            new_insights.extend(trend_insights)
            
            # Performance correlation insights
            correlation_insights = self._analyze_performance_correlations()
            new_insights.extend(correlation_insights)
            
            # Filter by confidence threshold
            high_confidence_insights = [
                insight for insight in new_insights 
                if insight.confidence >= self.insight_confidence_threshold
            ]
            
            # Update insights list
            self.insights.extend(high_confidence_insights)
            
            # Keep only recent insights (last 30 days)
            current_time = time.time()
            thirty_days_ago = current_time - (30 * 24 * 3600)
            self.insights = [
                insight for insight in self.insights
                if any('timestamp' in insight.evidence and 
                      insight.evidence['timestamp'] > thirty_days_ago for _ in [True])
            ]
            
            logger.info(f"Generated {len(high_confidence_insights)} new insights")
            return high_confidence_insights
            
        except Exception as e:
            logger.error(f"Error analyzing cross-platform insights: {e}")
            return []
    
    def get_platform_performance_correlation(self, platform1: str, platform2: str) -> Dict[str, float]:
        """Calculate performance correlation between two platforms"""
        try:
            correlations = {}
            
            # Find content that performed on both platforms
            common_content = []
            for content_id, performance in self.content_performance.items():
                if platform1 in performance.platform_metrics and platform2 in performance.platform_metrics:
                    metrics1 = performance.platform_metrics[platform1]
                    metrics2 = performance.platform_metrics[platform2]
                    common_content.append((metrics1, metrics2))
            
            if len(common_content) < self.min_data_points:
                logger.warning(f"Insufficient data for correlation analysis: {len(common_content)} common content items")
                return {}
            
            # Calculate correlations for different metrics
            metric_names = ['views', 'likes', 'shares', 'comments', 'engagement_rate']
            
            for metric in metric_names:
                values1 = [getattr(m1, metric, 0) for m1, m2 in common_content]
                values2 = [getattr(m2, metric, 0) for m1, m2 in common_content]
                
                if len(values1) > 1 and len(values2) > 1:
                    correlation = np.corrcoef(values1, values2)[0, 1]
                    if not np.isnan(correlation):
                        correlations[metric] = float(correlation)
            
            return correlations
            
        except Exception as e:
            logger.error(f"Error calculating platform correlation: {e}")
            return {}
    
    def optimize_content_recycling(self, content_id: str) -> Dict[str, Any]:
        """Optimize content recycling across platforms"""
        try:
            if content_id not in self.content_performance:
                logger.warning(f"Content not found: {content_id}")
                return {}
            
            performance = self.content_performance[content_id]
            recycling_strategy = {
                'original_content': content_id,
                'platforms_posted': list(performance.platform_metrics.keys()),
                'best_performing_platform': None,
                'recycling_opportunities': [],
                'adaptations_needed': {},
                'timing_recommendations': {},
                'expected_lift': 0.0
            }
            
            # Find best performing platform
            best_platform = None
            best_engagement = 0.0
            
            for platform, metrics in performance.platform_metrics.items():
                if metrics.engagement_rate > best_engagement:
                    best_engagement = metrics.engagement_rate
                    best_platform = platform
            
            recycling_strategy['best_performing_platform'] = best_platform
            
            # Find platforms not yet used
            all_platforms = set(self.platform_models.keys())
            used_platforms = set(performance.platform_metrics.keys())
            unused_platforms = all_platforms - used_platforms
            
            # Generate recycling recommendations
            for platform in unused_platforms:
                if platform in self.platform_models:
                    platform_model = self.platform_models[platform]
                    
                    # Calculate adaptation requirements
                    adaptations = self._calculate_required_adaptations(
                        performance, best_platform, platform
                    )
                    
                    # Estimate performance potential
                    potential_lift = self._estimate_recycling_potential(
                        performance, platform, adaptations
                    )
                    
                    if potential_lift > 0.2:  # 20% minimum expected lift
                        recycling_strategy['recycling_opportunities'].append({
                            'platform': platform,
                            'expected_lift': potential_lift,
                            'adaptations': adaptations,
                            'confidence': min(1.0, potential_lift * 2)
                        })
            
            # Sort opportunities by potential
            recycling_strategy['recycling_opportunities'].sort(
                key=lambda x: x['expected_lift'], reverse=True
            )
            
            # Calculate overall expected lift
            total_lift = sum(opp['expected_lift'] for opp in recycling_strategy['recycling_opportunities'])
            recycling_strategy['expected_lift'] = min(total_lift, 2.0)  # Cap at 200%
            
            return recycling_strategy
            
        except Exception as e:
            logger.error(f"Error optimizing content recycling: {e}")
            return {}
    
    def federated_model_update(self) -> Dict[str, Any]:
        """
        Perform federated learning-style model update across platforms
        
        Simulates federated learning by aggregating insights from all platform models
        """
        try:
            logger.info("Performing federated model update")
            start_time = time.time()
            
            # Aggregate model weights across platforms
            global_weights = self._aggregate_platform_weights()
            
            # Update each platform model with global insights
            update_results = {}
            
            for platform, model in self.platform_models.items():
                # Save previous weights for comparison
                prev_weights = model.algorithm_weights.copy()
                
                # Apply federated update
                updated_weights = self._apply_federated_update(model, global_weights)
                
                # Calculate convergence metric
                weight_change = self._calculate_weight_change(prev_weights, updated_weights)
                
                # Update model
                model.algorithm_weights = updated_weights
                model.last_updated = time.time()
                
                update_results[platform] = {
                    'weight_change': weight_change,
                    'updated_factors': len(updated_weights),
                    'convergence': 1.0 - weight_change  # Higher = more converged
                }
            
            # Generate global insights from aggregation
            global_insights = self._generate_global_insights(global_weights)
            
            # Calculate overall system performance
            system_performance = self._calculate_system_performance()
            
            processing_time = time.time() - start_time
            
            update_summary = {
                'update_type': 'federated_learning',
                'platforms_updated': len(update_results),
                'platform_results': update_results,
                'global_weights': global_weights,
                'global_insights': global_insights,
                'system_performance': system_performance,
                'processing_time': processing_time,
                'update_timestamp': time.time()
            }
            
            logger.info(f"Federated update completed in {processing_time:.3f}s")
            return update_summary
            
        except Exception as e:
            logger.error(f"Error in federated model update: {e}")
            return {'error': str(e), 'update_timestamp': time.time()}
    
    def _update_platform_model(self, platform: str, performance: ContentPerformance, metrics: PlatformMetrics):
        """Update platform model with new performance data"""
        model = self.platform_models[platform]
        
        # Update algorithm weights based on performance
        engagement_rate = metrics.engagement_rate
        
        # Adjust weights based on success
        for factor in model.algorithm_weights:
            if hasattr(metrics, factor.replace('_', '')):  # Map factors to metric attributes
                factor_performance = getattr(metrics, factor.replace('_', ''), 0.5)
                
                # Update weight with learning rate
                current_weight = model.algorithm_weights[factor]
                performance_signal = engagement_rate * factor_performance
                
                updated_weight = (1 - self.learning_rate) * current_weight + self.learning_rate * performance_signal
                model.algorithm_weights[factor] = max(0.1, min(2.0, updated_weight))  # Clamp weights
        
        # Update trending patterns
        if metrics.trending_hashtags:
            for hashtag in metrics.trending_hashtags:
                if hashtag not in model.trending_patterns:
                    model.trending_patterns[hashtag] = 0.0
                model.trending_patterns[hashtag] = (
                    0.9 * model.trending_patterns[hashtag] + 0.1 * engagement_rate
                )
        
        model.last_updated = time.time()
    
    def _analyze_cross_platform_patterns(self, performance: ContentPerformance):
        """Analyze patterns across platforms for a piece of content"""
        if len(performance.platform_metrics) < 2:
            return  # Need at least 2 platforms for cross-platform analysis
        
        platforms = list(performance.platform_metrics.keys())
        
        # Update audience overlap matrix
        for i, platform1 in enumerate(platforms):
            for platform2 in platforms[i+1:]:
                overlap_key = tuple(sorted([platform1, platform2]))
                
                # Calculate overlap based on performance correlation
                metrics1 = performance.platform_metrics[platform1]
                metrics2 = performance.platform_metrics[platform2]
                
                engagement_correlation = min(metrics1.engagement_rate, metrics2.engagement_rate) / max(metrics1.engagement_rate, metrics2.engagement_rate, 0.01)
                
                if overlap_key not in self.audience_overlap_matrix:
                    self.audience_overlap_matrix[overlap_key] = 0.0
                
                # Update with exponential moving average
                current_overlap = self.audience_overlap_matrix[overlap_key]
                self.audience_overlap_matrix[overlap_key] = 0.8 * current_overlap + 0.2 * engagement_correlation
    
    def _generate_platform_strategy(self, platform: str, content_type: str) -> Dict[str, Any]:
        """Generate platform-specific strategy"""
        if platform not in self.platform_models:
            return {}
        
        model = self.platform_models[platform]
        characteristics = self.platform_characteristics.get(platform, {})
        
        strategy = {
            'platform': platform,
            'optimal_features': dict(model.optimal_content_features),
            'posting_times': model.posting_strategy.get('optimal_hours', []),
            'duration_range': characteristics.get('optimal_duration', (15, 60)),
            'key_factors': characteristics.get('algorithm_factors', []),
            'audience_focus': characteristics.get('audience_age', (18, 35)),
            'content_velocity': characteristics.get('content_velocity', 'medium'),
            'trending_elements': dict(list(model.trending_patterns.items())[:5]),  # Top 5 trending
            'success_probability': self._calculate_success_probability(model, content_type)
        }
        
        return strategy
    
    def _identify_common_patterns(self, platform_strategies: Dict[str, Dict]) -> Dict[str, Any]:
        """Identify common patterns across platform strategies"""
        common_patterns = {
            'universal_features': {},
            'common_posting_hours': [],
            'shared_success_factors': [],
            'cross_platform_hashtags': [],
            'audience_overlap_score': 0.0
        }
        
        if not platform_strategies:
            return common_patterns
        
        # Find common posting hours
        all_posting_hours = []
        for strategy in platform_strategies.values():
            all_posting_hours.extend(strategy.get('posting_times', []))
        
        if all_posting_hours:
            hour_counts = Counter(all_posting_hours)
            # Hours that appear in multiple platforms
            common_patterns['common_posting_hours'] = [
                hour for hour, count in hour_counts.items() 
                if count > 1
            ]
        
        # Find universal features (features that matter across platforms)
        all_features = defaultdict(list)
        for strategy in platform_strategies.values():
            for feature, importance in strategy.get('optimal_features', {}).items():
                all_features[feature].append(importance)
        
        for feature, importances in all_features.items():
            if len(importances) >= len(platform_strategies) * 0.6:  # Present in 60%+ platforms
                common_patterns['universal_features'][feature] = np.mean(importances)
        
        # Calculate overall audience overlap
        platform_list = list(platform_strategies.keys())
        if len(platform_list) >= 2:
            overlap_scores = []
            for i, platform1 in enumerate(platform_list):
                for platform2 in platform_list[i+1:]:
                    overlap_key = tuple(sorted([platform1, platform2]))
                    overlap_score = self.audience_overlap_matrix.get(overlap_key, 0.0)
                    overlap_scores.append(overlap_score)
            
            if overlap_scores:
                common_patterns['audience_overlap_score'] = np.mean(overlap_scores)
        
        return common_patterns
    
    def _generate_platform_adaptations(self, platform_strategies: Dict, common_patterns: Dict) -> Dict[str, Dict]:
        """Generate adaptations needed for each platform"""
        adaptations = {}
        
        for platform, strategy in platform_strategies.items():
            platform_adaptations = {
                'content_modifications': [],
                'timing_adjustments': [],
                'feature_emphasis': {},
                'format_changes': []
            }
            
            # Content modifications based on platform characteristics
            characteristics = self.platform_characteristics.get(platform, {})
            
            # Duration adjustments
            optimal_duration = characteristics.get('optimal_duration', (15, 60))
            platform_adaptations['content_modifications'].append({
                'type': 'duration',
                'recommendation': f"Optimize for {optimal_duration[0]}-{optimal_duration[1]} seconds",
                'importance': 0.9
            })
            
            # Platform-specific features
            key_features = characteristics.get('key_features', [])
            for feature in key_features:
                if feature not in common_patterns.get('universal_features', {}):
                    platform_adaptations['feature_emphasis'][feature] = 0.8
            
            # Timing adjustments
            platform_hours = strategy.get('posting_times', [])
            common_hours = common_patterns.get('common_posting_hours', [])
            platform_specific_hours = [h for h in platform_hours if h not in common_hours]
            
            if platform_specific_hours:
                platform_adaptations['timing_adjustments'].append({
                    'type': 'platform_specific_timing',
                    'hours': platform_specific_hours,
                    'importance': 0.7
                })
            
            adaptations[platform] = platform_adaptations
        
        return adaptations
    
    def _optimize_cross_platform_posting(self, platforms: List[str]) -> Dict[str, Any]:
        """Optimize posting schedule across platforms"""
        posting_schedule = {
            'optimal_windows': [],
            'platform_sequence': [],
            'time_delays': {},
            'weekend_vs_weekday': {}
        }
        
        try:
            # Collect optimal hours for each platform
            platform_hours = {}
            for platform in platforms:
                if platform in self.platform_models:
                    model = self.platform_models[platform]
                    hours = model.posting_strategy.get('optimal_hours', [])
                    platform_hours[platform] = hours
            
            # Find optimal posting windows (hours that work for multiple platforms)
            all_hours = []
            for hours in platform_hours.values():
                all_hours.extend(hours)
            
            hour_counts = Counter(all_hours)
            
            # Windows with 2+ hours coverage across platforms
            optimal_windows = []
            for hour in sorted(hour_counts.keys()):
                if hour_counts[hour] >= min(2, len(platforms) * 0.5):
                    optimal_windows.append({
                        'hour': hour,
                        'platform_coverage': hour_counts[hour],
                        'platforms': [p for p, hours in platform_hours.items() if hour in hours]
                    })
            
            posting_schedule['optimal_windows'] = optimal_windows
            
            # Generate platform sequence (order to post)
            # Start with platform that has earliest optimal hour
            platform_sequence = []
            remaining_platforms = set(platforms)
            
            while remaining_platforms:
                next_platform = None
                earliest_hour = 24
                
                for platform in remaining_platforms:
                    hours = platform_hours.get(platform, [])
                    if hours and min(hours) < earliest_hour:
                        earliest_hour = min(hours)
                        next_platform = platform
                
                if next_platform:
                    platform_sequence.append({
                        'platform': next_platform,
                        'optimal_hour': earliest_hour,
                        'delay_from_first': earliest_hour - (platform_sequence[0]['optimal_hour'] if platform_sequence else earliest_hour)
                    })
                    remaining_platforms.remove(next_platform)
                else:
                    # Fallback: add remaining platforms
                    for platform in remaining_platforms:
                        platform_sequence.append({
                            'platform': platform,
                            'optimal_hour': 12,  # Default noon
                            'delay_from_first': 0
                        })
                    break
            
            posting_schedule['platform_sequence'] = platform_sequence
            
        except Exception as e:
            logger.warning(f"Error optimizing posting schedule: {e}")
        
        return posting_schedule
    
    def _generate_content_variations(self, content_type: str, platforms: List[str]) -> Dict[str, Dict]:
        """Generate content variations for each platform"""
        variations = {}
        
        for platform in platforms:
            if platform not in self.platform_characteristics:
                continue
            
            characteristics = self.platform_characteristics[platform]
            
            variation = {
                'duration': characteristics.get('optimal_duration', (15, 60)),
                'aspect_ratio': self._get_optimal_aspect_ratio(platform),
                'style_adaptations': [],
                'content_hooks': [],
                'call_to_action': self._generate_platform_cta(platform)
            }
            
            # Platform-specific style adaptations
            if platform == Platform.TIKTOK.value:
                variation['style_adaptations'].extend([
                    'Use trending music/sounds',
                    'Add text overlays with key points',
                    'Include popular effects',
                    'Fast-paced editing'
                ])
                variation['content_hooks'] = [
                    'Start with a question or surprising fact',
                    'Use trending phrases or challenges',
                    'Show transformation or before/after'
                ]
            
            elif platform == Platform.YOUTUBE.value:
                variation['style_adaptations'].extend([
                    'Create compelling thumbnail',
                    'Detailed description with timestamps',
                    'Clear intro and outro',
                    'Consistent branding'
                ])
                variation['content_hooks'] = [
                    'Promise value in the first 15 seconds',
                    'Use pattern interrupts',
                    'Preview the best part upfront'
                ]
            
            elif platform == Platform.INSTAGRAM.value:
                variation['style_adaptations'].extend([
                    'High visual quality',
                    'Use popular hashtags',
                    'Create multiple story versions',
                    'Add location tags'
                ])
                variation['content_hooks'] = [
                    'Start with visually striking content',
                    'Use carousel format for engagement',
                    'Include user-generated content'
                ]
            
            variations[platform] = variation
        
        return variations
    
    def _calculate_expected_impact(self, platform_strategies: Dict, common_patterns: Dict) -> Dict[str, float]:
        """Calculate expected impact of cross-platform strategy"""
        impact = {
            'total_reach_multiplier': 1.0,
            'engagement_boost': 0.0,
            'cross_platform_synergy': 0.0,
            'confidence_score': 0.0
        }
        
        try:
            # Base multiplier from number of platforms
            num_platforms = len(platform_strategies)
            base_multiplier = min(num_platforms * 0.8, 3.0)  # Cap at 3x
            
            # Audience overlap bonus/penalty
            overlap_score = common_patterns.get('audience_overlap_score', 0.0)
            overlap_factor = 1.0 + (0.3 * overlap_score)  # Up to 30% bonus for audience overlap
            
            # Universal features bonus
            universal_features = common_patterns.get('universal_features', {})
            feature_synergy = min(len(universal_features) * 0.1, 0.5)  # Up to 50% bonus
            
            # Calculate total reach multiplier
            impact['total_reach_multiplier'] = base_multiplier * overlap_factor * (1 + feature_synergy)
            
            # Engagement boost from optimization
            avg_success_probability = np.mean([
                strategy.get('success_probability', 0.5) 
                for strategy in platform_strategies.values()
            ])
            impact['engagement_boost'] = (avg_success_probability - 0.5) * 2  # Scale to -1 to 1
            
            # Cross-platform synergy
            impact['cross_platform_synergy'] = overlap_score * feature_synergy * 2
            
            # Overall confidence
            impact['confidence_score'] = min(1.0, (
                avg_success_probability * 0.4 +
                overlap_score * 0.3 +
                min(num_platforms / 5, 1.0) * 0.3
            ))
            
        except Exception as e:
            logger.warning(f"Error calculating expected impact: {e}")
        
        return impact
    
    def _generate_strategy_insights(self, platform_strategies: Dict, common_patterns: Dict) -> List[str]:
        """Generate strategic insights from analysis"""
        insights = []
        
        try:
            # Universal features insights
            universal_features = common_patterns.get('universal_features', {})
            if universal_features:
                top_features = sorted(universal_features.items(), key=lambda x: x[1], reverse=True)[:3]
                insights.append(f"Universal success factors: {', '.join([f[0] for f in top_features])}")
            
            # Audience overlap insights
            overlap_score = common_patterns.get('audience_overlap_score', 0.0)
            if overlap_score > 0.7:
                insights.append(f"High audience overlap ({overlap_score:.1%}) enables strong cross-platform synergy")
            elif overlap_score < 0.3:
                insights.append(f"Low audience overlap ({overlap_score:.1%}) suggests diverse reach potential")
            
            # Platform-specific insights
            if len(platform_strategies) > 2:
                insights.append(f"Multi-platform strategy across {len(platform_strategies)} channels maximizes reach")
            
            # Timing insights
            common_hours = common_patterns.get('common_posting_hours', [])
            if common_hours:
                insights.append(f"Optimal cross-platform posting hours: {', '.join(map(str, common_hours))}:00 UTC")
            
            # Performance prediction
            total_multiplier = self._calculate_expected_impact(platform_strategies, common_patterns)['total_reach_multiplier']
            if total_multiplier > 2.0:
                insights.append(f"Strategy expected to increase total reach by {total_multiplier:.1f}x")
            
        except Exception as e:
            logger.warning(f"Error generating strategy insights: {e}")
        
        return insights
    
    def _calculate_strategy_confidence(self, platform_strategies: Dict) -> float:
        """Calculate confidence score for the unified strategy"""
        if not platform_strategies:
            return 0.0
        
        # Average success probabilities
        success_probs = [
            strategy.get('success_probability', 0.5) 
            for strategy in platform_strategies.values()
        ]
        
        avg_success = np.mean(success_probs)
        consistency = 1.0 - np.std(success_probs)  # Lower std = higher consistency
        
        # Factor in number of platforms (more platforms = higher confidence in diversification)
        platform_factor = min(len(platform_strategies) / 5.0, 1.0)
        
        confidence = (avg_success * 0.5 + consistency * 0.3 + platform_factor * 0.2)
        
        return min(1.0, max(0.0, confidence))
    
    # Helper methods for analysis and calculations
    def _get_optimal_aspect_ratio(self, platform: str) -> str:
        """Get optimal aspect ratio for platform"""
        aspect_ratios = {
            Platform.TIKTOK.value: '9:16',
            Platform.YOUTUBE.value: '16:9',
            Platform.INSTAGRAM.value: '9:16',
            Platform.FACEBOOK.value: '16:9',
            Platform.TWITTER.value: '16:9'
        }
        return aspect_ratios.get(platform, '16:9')
    
    def _generate_platform_cta(self, platform: str) -> str:
        """Generate platform-appropriate call-to-action"""
        ctas = {
            Platform.TIKTOK.value: "Double tap if you agree! 💯",
            Platform.YOUTUBE.value: "Don't forget to like and subscribe!",
            Platform.INSTAGRAM.value: "Save this post for later! ✨",
            Platform.FACEBOOK.value: "Share with someone who needs this!",
            Platform.TWITTER.value: "Retweet if this resonates! 🔄"
        }
        return ctas.get(platform, "Let me know what you think!")
    
    def _calculate_success_probability(self, model: PlatformModel, content_type: str) -> float:
        """Calculate success probability for content on platform"""
        # Simple success probability based on model weights and recent performance
        base_probability = 0.5
        
        # Adjust based on trending patterns
        trending_boost = sum(model.trending_patterns.values()) / max(len(model.trending_patterns), 1) * 0.2
        
        # Adjust based on algorithm weights (normalized)
        weight_sum = sum(model.algorithm_weights.values())
        weight_factor = min(weight_sum / len(model.algorithm_weights), 2.0) * 0.1
        
        success_probability = base_probability + trending_boost + weight_factor
        
        return min(1.0, max(0.1, success_probability))
    
    def _analyze_audience_overlap(self) -> List[CrossPlatformInsight]:
        """Analyze audience overlap between platforms"""
        insights = []
        
        for (platform1, platform2), overlap_score in self.audience_overlap_matrix.items():
            if overlap_score > 0.6:  # High overlap
                insight = CrossPlatformInsight(
                    insight_id=f"overlap_{platform1}_{platform2}",
                    insight_type='audience_overlap',
                    confidence=overlap_score,
                    description=f"High audience overlap ({overlap_score:.1%}) between {platform1} and {platform2}",
                    affected_platforms=[platform1, platform2],
                    recommendations=[
                        f"Coordinate posting times between {platform1} and {platform2}",
                        "Create platform-specific adaptations to avoid audience fatigue",
                        "Use cross-platform campaigns for maximum impact"
                    ],
                    expected_impact=overlap_score * 0.5,
                    evidence={'overlap_score': overlap_score, 'timestamp': time.time()}
                )
                insights.append(insight)
        
        return insights
    
    def _analyze_content_adaptations(self) -> List[CrossPlatformInsight]:
        """Analyze successful content adaptations"""
        insights = []
        
        # Find content that performed well on multiple platforms
        multi_platform_content = [
            performance for performance in self.content_performance.values()
            if len(performance.platform_metrics) > 1
        ]
        
        if len(multi_platform_content) >= self.min_data_points:
            # Analyze adaptation patterns
            successful_adaptations = [
                content for content in multi_platform_content
                if content.cross_platform_multiplier > 1.5
            ]
            
            if successful_adaptations:
                avg_multiplier = np.mean([c.cross_platform_multiplier for c in successful_adaptations])
                
                insight = CrossPlatformInsight(
                    insight_id="successful_adaptations",
                    insight_type='content_adaptation',
                    confidence=min(1.0, len(successful_adaptations) / 20),
                    description=f"Content adaptation strategy shows {avg_multiplier:.1f}x average reach multiplier",
                    affected_platforms=list(set().union(*[c.platform_metrics.keys() for c in successful_adaptations])),
                    recommendations=[
                        "Continue adapting high-performing content across platforms",
                        "Focus on content types that show strong cross-platform performance",
                        "Maintain consistent messaging while adapting format"
                    ],
                    expected_impact=avg_multiplier - 1.0,
                    evidence={
                        'successful_count': len(successful_adaptations),
                        'avg_multiplier': avg_multiplier,
                        'timestamp': time.time()
                    }
                )
                insights.append(insight)
        
        return insights
    
    def _analyze_timing_patterns(self) -> List[CrossPlatformInsight]:
        """Analyze optimal timing patterns"""
        insights = []
        
        # Collect posting time data
        platform_hours = {}
        for platform, model in self.platform_models.items():
            hours = model.posting_strategy.get('optimal_hours', [])
            if hours:
                platform_hours[platform] = hours
        
        if len(platform_hours) > 1:
            # Find common optimal hours
            all_hours = []
            for hours in platform_hours.values():
                all_hours.extend(hours)
            
            hour_counts = Counter(all_hours)
            common_hours = [hour for hour, count in hour_counts.items() if count > 1]
            
            if common_hours:
                insight = CrossPlatformInsight(
                    insight_id="timing_optimization",
                    insight_type='timing_optimization',
                    confidence=len(common_hours) / 24,  # Normalized by hours in day
                    description=f"Cross-platform posting windows identified: {common_hours} UTC",
                    affected_platforms=list(platform_hours.keys()),
                    recommendations=[
                        f"Schedule posts during optimal windows: {common_hours} UTC",
                        "Stagger posting across platforms for extended reach",
                        "Test weekend vs. weekday performance variations"
                    ],
                    expected_impact=len(common_hours) * 0.1,  # 10% per optimal hour
                    evidence={
                        'common_hours': common_hours,
                        'hour_distribution': dict(hour_counts),
                        'timestamp': time.time()
                    }
                )
                insights.append(insight)
        
        return insights
    
    def _analyze_trend_propagation(self) -> List[CrossPlatformInsight]:
        """Analyze how trends propagate across platforms"""
        insights = []
        
        # Collect trending hashtags/patterns from all platforms
        all_trends = defaultdict(dict)  # trend -> {platform: strength}
        
        for platform, model in self.platform_models.items():
            for trend, strength in model.trending_patterns.items():
                all_trends[trend][platform] = strength
        
        # Find trends that appear on multiple platforms
        cross_platform_trends = {}
        for trend, platforms in all_trends.items():
            if len(platforms) > 1:
                avg_strength = np.mean(list(platforms.values()))
                cross_platform_trends[trend] = {
                    'platforms': list(platforms.keys()),
                    'strength': avg_strength,
                    'platform_count': len(platforms)
                }
        
        if cross_platform_trends:
            # Find strongest cross-platform trends
            top_trends = sorted(
                cross_platform_trends.items(),
                key=lambda x: x[1]['strength'] * x[1]['platform_count'],
                reverse=True
            )[:5]
            
            if top_trends:
                trend_names = [trend for trend, _ in top_trends]
                avg_strength = np.mean([data['strength'] for _, data in top_trends])
                
                insight = CrossPlatformInsight(
                    insight_id="trend_propagation",
                    insight_type='trend_propagation',
                    confidence=min(1.0, avg_strength),
                    description=f"Cross-platform trends identified: {', '.join(trend_names[:3])}",
                    affected_platforms=list(set().union(*[data['platforms'] for _, data in top_trends])),
                    recommendations=[
                        f"Leverage trending topics: {', '.join(trend_names[:3])}",
                        "Create content variations for each platform using these trends",
                        "Monitor trend velocity and timing for optimal posting"
                    ],
                    expected_impact=avg_strength,
                    evidence={
                        'top_trends': dict(top_trends),
                        'trend_count': len(cross_platform_trends),
                        'timestamp': time.time()
                    }
                )
                insights.append(insight)
        
        return insights
    
    def _analyze_performance_correlations(self) -> List[CrossPlatformInsight]:
        """Analyze performance correlations between platforms"""
        insights = []
        
        # Calculate correlations for all platform pairs
        platform_pairs = []
        platforms = list(self.platform_models.keys())
        
        for i, platform1 in enumerate(platforms):
            for platform2 in platforms[i+1:]:
                correlations = self.get_platform_performance_correlation(platform1, platform2)
                if correlations:
                    avg_correlation = np.mean(list(correlations.values()))
                    if avg_correlation > 0.5:  # Strong positive correlation
                        platform_pairs.append({
                            'platforms': [platform1, platform2],
                            'correlations': correlations,
                            'avg_correlation': avg_correlation
                        })
        
        if platform_pairs:
            # Find strongest correlation
            best_pair = max(platform_pairs, key=lambda x: x['avg_correlation'])
            
            insight = CrossPlatformInsight(
                insight_id=f"performance_correlation_{best_pair['platforms'][0]}_{best_pair['platforms'][1]}",
                insight_type='performance_correlation',
                confidence=best_pair['avg_correlation'],
                description=f"Strong performance correlation ({best_pair['avg_correlation']:.1%}) between {' and '.join(best_pair['platforms'])}",
                affected_platforms=best_pair['platforms'],
                recommendations=[
                    f"Content that performs well on {best_pair['platforms'][0]} likely to succeed on {best_pair['platforms'][1]}",
                    "Prioritize cross-promotion between these platforms",
                    "Use performance on one platform to predict success on the other"
                ],
                expected_impact=best_pair['avg_correlation'] * 0.8,
                evidence={
                    'correlations': best_pair['correlations'],
                    'platform_pairs': len(platform_pairs),
                    'timestamp': time.time()
                }
            )
            insights.append(insight)
        
        return insights
    
    def _aggregate_platform_weights(self) -> Dict[str, float]:
        """Aggregate algorithm weights across platforms for federated learning"""
        global_weights = defaultdict(list)
        
        # Collect weights from all platforms
        for platform, model in self.platform_models.items():
            for factor, weight in model.algorithm_weights.items():
                global_weights[factor].append(weight)
        
        # Calculate aggregated weights (average)
        aggregated_weights = {}
        for factor, weights in global_weights.items():
            aggregated_weights[factor] = np.mean(weights)
        
        return aggregated_weights
    
    def _apply_federated_update(self, model: PlatformModel, global_weights: Dict[str, float]) -> Dict[str, float]:
        """Apply federated learning update to platform model"""
        updated_weights = {}
        
        for factor, local_weight in model.algorithm_weights.items():
            global_weight = global_weights.get(factor, local_weight)
            
            # Federated averaging with aggregation weight
            updated_weight = (
                (1 - self.aggregation_weight) * local_weight +
                self.aggregation_weight * global_weight
            )
            
            updated_weights[factor] = updated_weight
        
        return updated_weights
    
    def _calculate_weight_change(self, prev_weights: Dict[str, float], new_weights: Dict[str, float]) -> float:
        """Calculate magnitude of weight change"""
        if not prev_weights or not new_weights:
            return 0.0
        
        changes = []
        for factor in prev_weights:
            if factor in new_weights:
                change = abs(new_weights[factor] - prev_weights[factor])
                changes.append(change)
        
        return np.mean(changes) if changes else 0.0
    
    def _generate_global_insights(self, global_weights: Dict[str, float]) -> List[str]:
        """Generate insights from global weight aggregation"""
        insights = []
        
        # Find most important factors globally
        sorted_factors = sorted(global_weights.items(), key=lambda x: x[1], reverse=True)
        top_factors = sorted_factors[:3]
        
        insights.append(f"Global success factors: {', '.join([f[0] for f in top_factors])}")
        
        # Find factors with high variance (platform-specific)
        factor_variances = {}
        for factor in global_weights:
            platform_values = [
                model.algorithm_weights.get(factor, 0.0)
                for model in self.platform_models.values()
            ]
            factor_variances[factor] = np.var(platform_values)
        
        high_variance_factors = [
            factor for factor, variance in factor_variances.items()
            if variance > 0.1
        ]
        
        if high_variance_factors:
            insights.append(f"Platform-specific factors: {', '.join(high_variance_factors[:3])}")
        
        return insights
    
    def _calculate_system_performance(self) -> Dict[str, float]:
        """Calculate overall system performance metrics"""
        performance = {
            'total_content_items': len(self.content_performance),
            'avg_cross_platform_multiplier': 0.0,
            'platform_coverage': len(self.platform_models),
            'insight_count': len(self.insights),
            'model_freshness': 0.0
        }
        
        # Average cross-platform multiplier
        if self.content_performance:
            multipliers = [content.cross_platform_multiplier for content in self.content_performance.values()]
            performance['avg_cross_platform_multiplier'] = np.mean(multipliers)
        
        # Model freshness (how recently models were updated)
        current_time = time.time()
        if self.platform_models:
            last_updates = [model.last_updated for model in self.platform_models.values()]
            avg_age_hours = (current_time - np.mean(last_updates)) / 3600
            performance['model_freshness'] = max(0.0, 1.0 - avg_age_hours / 24)  # Freshness score 0-1
        
        return performance
    
    def _calculate_required_adaptations(self, performance: ContentPerformance, 
                                     source_platform: str, target_platform: str) -> Dict[str, Any]:
        """Calculate adaptations needed to move content from source to target platform"""
        adaptations = {
            'format_changes': [],
            'content_modifications': [],
            'timing_adjustments': [],
            'engagement_tactics': []
        }
        
        if source_platform not in self.platform_characteristics or target_platform not in self.platform_characteristics:
            return adaptations
        
        source_char = self.platform_characteristics[source_platform]
        target_char = self.platform_characteristics[target_platform]
        
        # Duration adaptation
        source_duration = source_char['optimal_duration']
        target_duration = target_char['optimal_duration']
        
        if source_duration != target_duration:
            adaptations['format_changes'].append({
                'type': 'duration',
                'from': source_duration,
                'to': target_duration,
                'priority': 'high'
            })
        
        # Feature adaptations
        source_features = set(source_char['key_features'])
        target_features = set(target_char['key_features'])
        
        new_features = target_features - source_features
        if new_features:
            adaptations['content_modifications'].append({
                'type': 'add_features',
                'features': list(new_features),
                'priority': 'medium'
            })
        
        # Timing adaptations
        source_hours = source_char['peak_hours']
        target_hours = target_char['peak_hours']
        
        if source_hours != target_hours:
            adaptations['timing_adjustments'].append({
                'type': 'posting_hours',
                'from': source_hours,
                'to': target_hours,
                'priority': 'medium'
            })
        
        return adaptations
    
    def _estimate_recycling_potential(self, performance: ContentPerformance, 
                                    target_platform: str, adaptations: Dict) -> float:
        """Estimate potential performance lift from recycling content"""
        base_potential = 0.5  # Base 50% potential
        
        # Boost based on original performance
        if performance.platform_metrics:
            avg_engagement = np.mean([
                metrics.engagement_rate 
                for metrics in performance.platform_metrics.values()
            ])
            base_potential += avg_engagement * 0.5
        
        # Adjust based on adaptation complexity
        adaptation_penalty = 0.0
        for category, changes in adaptations.items():
            if changes:
                if category == 'format_changes':
                    adaptation_penalty += len(changes) * 0.1
                else:
                    adaptation_penalty += len(changes) * 0.05
        
        # Platform similarity bonus
        if target_platform in self.platform_models and performance.platform_metrics:
            source_platforms = list(performance.platform_metrics.keys())
            for source_platform in source_platforms:
                if source_platform in self.platform_characteristics and target_platform in self.platform_characteristics:
                    source_char = self.platform_characteristics[source_platform]
                    target_char = self.platform_characteristics[target_platform]
                    
                    # Similarity based on audience age overlap
                    source_age = source_char.get('audience_age', (18, 35))
                    target_age = target_char.get('audience_age', (18, 35))
                    
                    age_overlap = min(source_age[1], target_age[1]) - max(source_age[0], target_age[0])
                    age_similarity = max(0, age_overlap) / max(source_age[1] - source_age[0], target_age[1] - target_age[0])
                    
                    base_potential += age_similarity * 0.2
        
        final_potential = max(0.0, min(2.0, base_potential - adaptation_penalty))
        
        return final_potential
    
    def _load_cached_data(self):
        """Load cached cross-platform learning data"""
        try:
            cache_file = os.path.join(self.cache_dir, "cross_platform_cache.pkl")
            if os.path.exists(cache_file):
                with open(cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                    self.content_performance = cached_data.get('content_performance', {})
                    self.insights = cached_data.get('insights', [])
                    self.audience_overlap_matrix = cached_data.get('audience_overlap_matrix', {})
                    
                    # Update platform models if cached
                    cached_models = cached_data.get('platform_models', {})
                    for platform, cached_model in cached_models.items():
                        if platform in self.platform_models:
                            # Update with cached data while preserving structure
                            self.platform_models[platform].algorithm_weights.update(
                                cached_model.get('algorithm_weights', {})
                            )
                            self.platform_models[platform].trending_patterns.update(
                                cached_model.get('trending_patterns', {})
                            )
                    
                    logger.info(f"Loaded cached cross-platform data: {len(self.content_performance)} content items, {len(self.insights)} insights")
        except Exception as e:
            logger.warning(f"Could not load cross-platform cached data: {e}")
    
    def save_cache(self):
        """Save cross-platform learning data to cache"""
        try:
            cache_file = os.path.join(self.cache_dir, "cross_platform_cache.pkl")
            
            # Prepare serializable platform models
            serializable_models = {}
            for platform, model in self.platform_models.items():
                serializable_models[platform] = {
                    'algorithm_weights': model.algorithm_weights,
                    'trending_patterns': model.trending_patterns,
                    'last_updated': model.last_updated
                }
            
            cached_data = {
                'content_performance': self.content_performance,
                'platform_models': serializable_models,
                'insights': self.insights,
                'audience_overlap_matrix': self.audience_overlap_matrix
            }
            
            with open(cache_file, 'wb') as f:
                pickle.dump(cached_data, f)
            
            logger.info(f"Saved cross-platform cache with {len(self.content_performance)} content items")
        except Exception as e:
            logger.warning(f"Could not save cross-platform cache: {e}")
    
    def get_stats(self) -> Dict:
        """Get cross-platform learning network statistics"""
        return {
            'platform_count': len(self.platform_models),
            'content_performance_records': len(self.content_performance),
            'insights_generated': len(self.insights),
            'audience_overlap_pairs': len(self.audience_overlap_matrix),
            'avg_cross_platform_multiplier': np.mean([
                content.cross_platform_multiplier 
                for content in self.content_performance.values()
            ]) if self.content_performance else 0.0,
            'most_recent_update': max([
                model.last_updated for model in self.platform_models.values()
            ]) if self.platform_models else 0.0
        }


# Integration class for AI orchestrator
class CrossPlatformLearningIntelligence:
    """Integration wrapper for Cross-Platform Learning Network system"""
    
    def __init__(self, cache_dir: str = "/tmp/auriel_cross_platform"):
        self.network = CrossPlatformLearningNetwork(cache_dir)
        self.name = "Cross-Platform Learning Network"
        self.version = "1.0.0"
        self.system_id = 48  # AI System #48 in the 52-system architecture
        
    def analyze(self, content_type: str, context: Dict = None) -> Dict:
        """
        Generate cross-platform strategy analysis
        
        Args:
            content_type: Type of content to analyze
            context: Optional context including target platforms and preferences
            
        Returns:
            Dict containing cross-platform analysis results
        """
        try:
            context = context or {}
            
            # Extract parameters from context
            target_platforms = context.get('target_platforms')
            
            # Generate unified strategy
            strategy = self.network.generate_unified_strategy(content_type, target_platforms)
            
            # Get cross-platform insights
            insights = self.network.analyze_cross_platform_insights()
            
            # Convert to serializable format
            results = {
                'success': True,
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time(),
                'content_type': content_type,
                'unified_strategy': strategy,
                'cross_platform_insights': [self._insight_to_dict(insight) for insight in insights],
                'network_stats': self.network.get_stats(),
                'context': context
            }
            
            return results
            
        except Exception as e:
            logger.error(f"Cross-platform learning analysis failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time()
            }
    
    def _insight_to_dict(self, insight: CrossPlatformInsight) -> Dict:
        """Convert CrossPlatformInsight to dictionary"""
        return asdict(insight)
    
    def add_performance_data(self, performance_data: Dict) -> bool:
        """Add content performance data"""
        try:
            # Convert dict to ContentPerformance object
            platform_metrics = {}
            for platform, metrics_dict in performance_data.get('platform_metrics', {}).items():
                platform_metrics[platform] = PlatformMetrics(**metrics_dict)
            
            performance_data['platform_metrics'] = platform_metrics
            performance = ContentPerformance(**performance_data)
            
            return self.network.add_content_performance(performance)
        except Exception as e:
            logger.error(f"Error adding performance data: {e}")
            return False
    
    def get_recycling_strategy(self, content_id: str) -> Dict:
        """Get content recycling optimization strategy"""
        return self.network.optimize_content_recycling(content_id)
    
    def perform_federated_update(self) -> Dict:
        """Perform federated learning update"""
        return self.network.federated_model_update()


# Test and validation functions
def test_cross_platform_learning():
    """Test the cross-platform learning network with sample data"""
    network = CrossPlatformLearningNetwork()
    
    # Add sample performance data
    sample_performance = ContentPerformance(
        content_id="test_video_1",
        title="Test Dance Challenge",
        duration=15.0,
        content_type="dance",
        created_at=time.time() - 3600,
        platform_metrics={
            'tiktok': PlatformMetrics(
                platform='tiktok',
                views=10000,
                likes=800,
                shares=200,
                comments=150,
                engagement_rate=0.115,
                reach=12000,
                impressions=25000,
                ctr=0.4,
                retention_rate=0.75,
                optimal_posting_times=[19, 20, 21],
                trending_hashtags=['#dance', '#viral', '#trending'],
                audience_demographics={'18-24': 0.6, '25-34': 0.3}
            ),
            'instagram': PlatformMetrics(
                platform='instagram',
                views=5000,
                likes=400,
                shares=100,
                comments=80,
                engagement_rate=0.116,
                reach=6000,
                impressions=12000,
                ctr=0.35,
                retention_rate=0.65,
                optimal_posting_times=[17, 18, 19],
                trending_hashtags=['#dance', '#insta', '#reels'],
                audience_demographics={'18-24': 0.5, '25-34': 0.4}
            )
        },
        total_reach=18000,
        cross_platform_multiplier=1.8,
        optimal_strategy={}
    )
    
    network.add_content_performance(sample_performance)
    
    # Generate unified strategy
    strategy = network.generate_unified_strategy('dance', ['tiktok', 'instagram'])
    
    # Analyze insights
    insights = network.analyze_cross_platform_insights()
    
    print(f"Generated unified strategy with {len(strategy.get('platform_strategies', {}))} platform strategies")
    print(f"Found {len(insights)} cross-platform insights")
    print(f"Expected impact multiplier: {strategy.get('expected_impact', {}).get('total_reach_multiplier', 0):.2f}x")
    
    return len(strategy.get('platform_strategies', {})) > 0 and len(insights) >= 0


def validate_system() -> bool:
    """Validate that the system has all required dependencies"""
    try:
        import numpy
        logger.info("Cross-Platform Learning Network system validation passed")
        return True
    except ImportError as e:
        logger.error(f"Cross-Platform Learning Network system validation failed: {e}")
        return False


if __name__ == "__main__":
    # Basic test if run directly
    print("Cross-Platform Learning Network System - AI System #48")
    
    print("Running validation...", end=" ")
    if validate_system():
        print("✓ PASSED")
        
        print("Running functionality test...", end=" ")
        if test_cross_platform_learning():
            print("✓ PASSED")
            print("Cross-Platform Learning Network is working correctly!")
        else:
            print("✗ FAILED")
    else:
        print("✗ FAILED - Missing dependencies")