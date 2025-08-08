"""
Performance Tracking Engine
Advanced hashtag performance tracking and reach metrics analysis
Phase 4.2 - Hashtag Intelligence System
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict, field
import numpy as np
from collections import defaultdict, deque
import json
import math

from .hashtag_intelligence_engine import HashtagRecommendation, HashtagSet

logger = logging.getLogger(__name__)

@dataclass
class HashtagPerformanceData:
    """Individual hashtag performance data point"""
    hashtag: str
    timestamp: datetime
    platform: str
    content_id: str
    impressions: int
    reach: int
    engagement_rate: float
    click_through_rate: float
    saves: int
    shares: int
    comments: int
    likes: int
    profile_visits: int
    website_clicks: int
    hashtag_clicks: int
    content_type: str = "general"
    audience_demographics: Dict[str, Any] = field(default_factory=dict)

@dataclass
class PerformanceMetrics:
    """Aggregated performance metrics for hashtags"""
    hashtag: str
    total_impressions: int
    total_reach: int
    average_engagement_rate: float
    average_ctr: float
    reach_increase_percentage: float
    performance_trend: str  # 'improving', 'declining', 'stable'
    best_performing_content_types: List[str]
    optimal_posting_times: List[int]
    platform_performance: Dict[str, Dict[str, float]]
    roi_score: float
    confidence_level: float

@dataclass
class PerformanceComparison:
    """Comparison between different hashtag sets"""
    set_a_hashtags: List[str]
    set_b_hashtags: List[str]
    comparison_period: Tuple[datetime, datetime]
    set_a_performance: PerformanceMetrics
    set_b_performance: PerformanceMetrics
    statistical_significance: float
    winner: str  # 'set_a', 'set_b', 'tie'
    improvement_percentage: float
    recommendation: str

@dataclass
class ReachPrediction:
    """Predicted reach for hashtag combinations"""
    hashtag_combination: List[str]
    predicted_impressions: int
    predicted_reach: int
    confidence_interval: Tuple[int, int]
    prediction_confidence: float
    factors_considered: List[str]
    baseline_comparison: float  # vs. no hashtags
    platform_multipliers: Dict[str, float]

@dataclass
class PerformanceAlert:
    """Alert for significant performance changes"""
    hashtag: str
    alert_type: str  # 'decline', 'spike', 'saturation', 'opportunity'
    severity: str  # 'low', 'medium', 'high', 'critical'
    current_value: float
    previous_value: float
    percentage_change: float
    description: str
    recommended_actions: List[str]
    timestamp: datetime = field(default_factory=datetime.now)

class PerformanceTrackingEngine:
    """
    Advanced performance tracking engine for hashtag effectiveness monitoring
    Tracks reach metrics, analyzes trends, and provides optimization insights
    """
    
    def __init__(self, tracking_window_days: int = 90):
        self.tracking_window_days = tracking_window_days
        
        # Performance data storage
        self.performance_history: Dict[str, List[HashtagPerformanceData]] = defaultdict(list)
        self.aggregated_metrics: Dict[str, PerformanceMetrics] = {}
        self.performance_predictions: Dict[str, ReachPrediction] = {}
        
        # Alert and monitoring
        self.active_alerts: List[PerformanceAlert] = []
        self.alert_thresholds = {
            'reach_decline_percentage': 25,
            'engagement_decline_percentage': 30,
            'impression_spike_multiplier': 3.0,
            'ctr_decline_percentage': 40
        }
        
        # A/B testing tracking
        self.ab_test_results: Dict[str, List[PerformanceComparison]] = defaultdict(list)
        
        # Initialize with mock performance data
        self._initialize_performance_database()
        
        logger.info("Performance Tracking Engine initialized")
        
    def _initialize_performance_database(self):
        """Initialize with historical performance data (mock data for MVP)"""
        
        # Mock hashtags with different performance profiles
        hashtag_profiles = {
            'ai': {
                'base_impressions': 25000,
                'base_reach': 18000,
                'base_engagement': 0.045,
                'trend': 'improving',
                'volatility': 0.3
            },
            'viral': {
                'base_impressions': 45000,
                'base_reach': 35000,
                'base_engagement': 0.068,
                'trend': 'volatile',
                'volatility': 0.8
            },
            'tutorial': {
                'base_impressions': 15000,
                'base_reach': 12000,
                'base_engagement': 0.035,
                'trend': 'stable',
                'volatility': 0.2
            },
            'trending': {
                'base_impressions': 35000,
                'base_reach': 28000,
                'base_engagement': 0.055,
                'trend': 'declining',
                'volatility': 0.6
            },
            'fyp': {
                'base_impressions': 85000,
                'base_reach': 65000,
                'base_engagement': 0.089,
                'trend': 'improving',
                'volatility': 0.9
            }
        }
        
        platforms = ['instagram', 'tiktok', 'youtube', 'twitter']
        content_types = ['educational', 'entertainment', 'promotional', 'inspirational']
        
        # Generate 90 days of mock performance data
        current_time = datetime.now()
        
        for hashtag, profile in hashtag_profiles.items():
            for day_offset in range(self.tracking_window_days):
                timestamp = current_time - timedelta(days=day_offset)
                
                # Simulate different performance patterns
                for platform in platforms:
                    for content_type in content_types[:2]:  # Limit content types per day
                        # Generate realistic performance metrics
                        performance_data = self._generate_mock_performance_data(
                            hashtag, timestamp, platform, content_type, profile, day_offset
                        )
                        
                        self.performance_history[hashtag].append(performance_data)
                        
        # Generate aggregated metrics
        for hashtag in hashtag_profiles.keys():
            self.aggregated_metrics[hashtag] = self._calculate_aggregated_metrics(
                self.performance_history[hashtag]
            )
            
        logger.info(f"Performance database initialized with {sum(len(v) for v in self.performance_history.values())} data points")
        
    def _generate_mock_performance_data(
        self,
        hashtag: str,
        timestamp: datetime,
        platform: str,
        content_type: str,
        profile: Dict[str, Any],
        day_offset: int
    ) -> HashtagPerformanceData:
        """Generate realistic mock performance data"""
        
        # Base metrics with trend adjustment
        trend_multiplier = 1.0
        if profile['trend'] == 'improving':
            trend_multiplier = 1.0 + (self.tracking_window_days - day_offset) * 0.01 / self.tracking_window_days
        elif profile['trend'] == 'declining':
            trend_multiplier = 1.0 - (self.tracking_window_days - day_offset) * 0.02 / self.tracking_window_days
            
        # Add volatility
        volatility_factor = 1.0 + np.random.normal(0, profile['volatility'] * 0.2)
        
        # Platform multipliers
        platform_multipliers = {
            'tiktok': 1.8, 'instagram': 1.0, 'youtube': 0.6, 'twitter': 0.4
        }
        platform_mult = platform_multipliers.get(platform, 1.0)
        
        # Calculate base metrics
        impressions = int(profile['base_impressions'] * trend_multiplier * volatility_factor * platform_mult)
        reach = int(profile['base_reach'] * trend_multiplier * volatility_factor * platform_mult)
        engagement_rate = profile['base_engagement'] * np.random.uniform(0.7, 1.3)
        
        # Derived metrics
        total_engagements = int(impressions * engagement_rate)
        likes = int(total_engagements * 0.7)
        comments = int(total_engagements * 0.15)
        shares = int(total_engagements * 0.1)
        saves = int(total_engagements * 0.05)
        
        return HashtagPerformanceData(
            hashtag=hashtag,
            timestamp=timestamp,
            platform=platform,
            content_id=f"{hashtag}_{timestamp.strftime('%Y%m%d')}_{platform}",
            impressions=max(impressions, 100),
            reach=max(reach, 80),
            engagement_rate=min(engagement_rate, 0.2),
            click_through_rate=np.random.uniform(0.005, 0.03),
            saves=saves,
            shares=shares,
            comments=comments,
            likes=likes,
            profile_visits=int(impressions * 0.02),
            website_clicks=int(impressions * 0.01),
            hashtag_clicks=int(impressions * 0.05),
            content_type=content_type,
            audience_demographics={
                'age_primary': '25-34',
                'gender_split': {'male': 0.45, 'female': 0.55},
                'top_locations': ['US', 'UK', 'CA']
            }
        )
        
    def _calculate_aggregated_metrics(
        self,
        performance_data: List[HashtagPerformanceData]
    ) -> PerformanceMetrics:
        """Calculate aggregated performance metrics"""
        
        if not performance_data:
            return PerformanceMetrics(
                hashtag="unknown",
                total_impressions=0,
                total_reach=0,
                average_engagement_rate=0.0,
                average_ctr=0.0,
                reach_increase_percentage=0.0,
                performance_trend='stable',
                best_performing_content_types=[],
                optimal_posting_times=[],
                platform_performance={},
                roi_score=0.0,
                confidence_level=0.0
            )
            
        hashtag = performance_data[0].hashtag
        
        # Aggregate totals
        total_impressions = sum(d.impressions for d in performance_data)
        total_reach = sum(d.reach for d in performance_data)
        
        # Calculate averages
        avg_engagement = np.mean([d.engagement_rate for d in performance_data])
        avg_ctr = np.mean([d.click_through_rate for d in performance_data])
        
        # Calculate trend
        recent_data = [d for d in performance_data if (datetime.now() - d.timestamp).days <= 7]
        older_data = [d for d in performance_data if 7 < (datetime.now() - d.timestamp).days <= 14]
        
        performance_trend = 'stable'
        if recent_data and older_data:
            recent_avg = np.mean([d.reach for d in recent_data])
            older_avg = np.mean([d.reach for d in older_data])
            
            if recent_avg > older_avg * 1.1:
                performance_trend = 'improving'
            elif recent_avg < older_avg * 0.9:
                performance_trend = 'declining'
                
        # Best performing content types
        content_performance = defaultdict(list)
        for d in performance_data:
            content_performance[d.content_type].append(d.engagement_rate)
            
        best_content_types = sorted(
            content_performance.keys(),
            key=lambda ct: np.mean(content_performance[ct]),
            reverse=True
        )[:3]
        
        # Optimal posting times
        hourly_performance = defaultdict(list)
        for d in performance_data:
            hourly_performance[d.timestamp.hour].append(d.reach)
            
        optimal_times = sorted(
            hourly_performance.keys(),
            key=lambda h: np.mean(hourly_performance[h]),
            reverse=True
        )[:4]
        
        # Platform performance
        platform_performance = defaultdict(lambda: {'impressions': 0, 'reach': 0, 'engagement': 0})
        platform_counts = defaultdict(int)
        
        for d in performance_data:
            platform_performance[d.platform]['impressions'] += d.impressions
            platform_performance[d.platform]['reach'] += d.reach
            platform_performance[d.platform]['engagement'] += d.engagement_rate
            platform_counts[d.platform] += 1
            
        # Average platform metrics
        for platform in platform_performance:
            count = platform_counts[platform]
            platform_performance[platform]['engagement'] /= count
            
        # Calculate reach increase percentage (vs. baseline)
        baseline_reach = 5000  # Estimated reach without hashtags
        reach_increase = ((total_reach / len(performance_data)) - baseline_reach) / baseline_reach * 100
        
        # ROI score (simplified)
        roi_score = avg_engagement * 100 + (reach_increase / 100)
        
        # Confidence level based on data quality
        confidence_level = min(len(performance_data) / 100, 1.0)
        
        return PerformanceMetrics(
            hashtag=hashtag,
            total_impressions=total_impressions,
            total_reach=total_reach,
            average_engagement_rate=avg_engagement,
            average_ctr=avg_ctr,
            reach_increase_percentage=max(reach_increase, 0),
            performance_trend=performance_trend,
            best_performing_content_types=best_content_types,
            optimal_posting_times=optimal_times,
            platform_performance=dict(platform_performance),
            roi_score=roi_score,
            confidence_level=confidence_level
        )
        
    async def track_hashtag_performance(
        self,
        hashtag_set: HashtagSet,
        platform: str,
        content_id: str,
        actual_metrics: Dict[str, Any]
    ) -> Optional[HashtagPerformanceData]:
        """
        Track actual performance of a hashtag set
        
        Args:
            hashtag_set: The hashtag set that was used
            platform: Platform where content was posted
            content_id: Unique identifier for the content
            actual_metrics: Actual performance metrics
            
        Returns:
            Performance data record
        """
        try:
            logger.info(f"Tracking performance for hashtag set on {platform}")
            
            # Extract primary hashtag for tracking
            primary_hashtag = hashtag_set.primary_hashtags[0].hashtag if hashtag_set.primary_hashtags else "unknown"
            
            # Create performance data record
            performance_data = HashtagPerformanceData(
                hashtag=primary_hashtag,
                timestamp=datetime.now(),
                platform=platform,
                content_id=content_id,
                impressions=actual_metrics.get('impressions', 0),
                reach=actual_metrics.get('reach', 0),
                engagement_rate=actual_metrics.get('engagement_rate', 0.0),
                click_through_rate=actual_metrics.get('ctr', 0.0),
                saves=actual_metrics.get('saves', 0),
                shares=actual_metrics.get('shares', 0),
                comments=actual_metrics.get('comments', 0),
                likes=actual_metrics.get('likes', 0),
                profile_visits=actual_metrics.get('profile_visits', 0),
                website_clicks=actual_metrics.get('website_clicks', 0),
                hashtag_clicks=actual_metrics.get('hashtag_clicks', 0),
                content_type=actual_metrics.get('content_type', 'general')
            )
            
            # Store performance data
            self.performance_history[primary_hashtag].append(performance_data)
            
            # Update aggregated metrics
            self.aggregated_metrics[primary_hashtag] = self._calculate_aggregated_metrics(
                self.performance_history[primary_hashtag]
            )
            
            # Check for performance alerts
            await self._check_performance_alerts(primary_hashtag, performance_data)
            
            # Track individual hashtag performance
            for hashtag_rec in hashtag_set.primary_hashtags + hashtag_set.secondary_hashtags:
                if hashtag_rec.hashtag != primary_hashtag:
                    # Create individual tracking records
                    individual_data = HashtagPerformanceData(
                        hashtag=hashtag_rec.hashtag,
                        timestamp=datetime.now(),
                        platform=platform,
                        content_id=content_id,
                        impressions=int(actual_metrics.get('impressions', 0) * hashtag_rec.reach_prediction / 100000),
                        reach=int(actual_metrics.get('reach', 0) * hashtag_rec.reach_prediction / 100000),
                        engagement_rate=actual_metrics.get('engagement_rate', 0.0) * hashtag_rec.confidence,
                        click_through_rate=actual_metrics.get('ctr', 0.0),
                        saves=int(actual_metrics.get('saves', 0) * 0.3),
                        shares=int(actual_metrics.get('shares', 0) * 0.3),
                        comments=int(actual_metrics.get('comments', 0) * 0.3),
                        likes=int(actual_metrics.get('likes', 0) * 0.3),
                        profile_visits=int(actual_metrics.get('profile_visits', 0) * 0.2),
                        website_clicks=int(actual_metrics.get('website_clicks', 0) * 0.2),
                        hashtag_clicks=int(actual_metrics.get('hashtag_clicks', 0) * 0.4),
                        content_type=actual_metrics.get('content_type', 'general')
                    )
                    
                    self.performance_history[hashtag_rec.hashtag].append(individual_data)
                    
            logger.info(f"Performance tracking completed for {len(hashtag_set.primary_hashtags + hashtag_set.secondary_hashtags)} hashtags")
            return performance_data
            
        except Exception as e:
            logger.error(f"Error tracking hashtag performance: {e}")
            return None
            
    async def _check_performance_alerts(
        self,
        hashtag: str,
        current_data: HashtagPerformanceData
    ):
        """Check for performance alerts based on current data"""
        
        if hashtag not in self.aggregated_metrics:
            return
            
        current_metrics = self.aggregated_metrics[hashtag]
        
        # Recent performance comparison
        recent_data = [
            d for d in self.performance_history[hashtag]
            if (datetime.now() - d.timestamp).days <= 7
        ]
        
        if len(recent_data) < 5:
            return
            
        # Calculate recent averages
        recent_reach = np.mean([d.reach for d in recent_data[-5:]])
        previous_reach = np.mean([d.reach for d in recent_data[-10:-5]]) if len(recent_data) >= 10 else recent_reach
        
        recent_engagement = np.mean([d.engagement_rate for d in recent_data[-5:]])
        previous_engagement = np.mean([d.engagement_rate for d in recent_data[-10:-5]]) if len(recent_data) >= 10 else recent_engagement
        
        # Check for significant declines
        if previous_reach > 0:
            reach_change = (recent_reach - previous_reach) / previous_reach * 100
            
            if abs(reach_change) > self.alert_thresholds['reach_decline_percentage']:
                alert_type = 'decline' if reach_change < 0 else 'spike'
                severity = 'high' if abs(reach_change) > 50 else 'medium'
                
                alert = PerformanceAlert(
                    hashtag=hashtag,
                    alert_type=alert_type,
                    severity=severity,
                    current_value=recent_reach,
                    previous_value=previous_reach,
                    percentage_change=reach_change,
                    description=f"Hashtag {hashtag} showing {abs(reach_change):.1f}% reach {alert_type}",
                    recommended_actions=self._get_alert_recommendations(alert_type, reach_change)
                )
                
                self.active_alerts.append(alert)
                
        # Check engagement rate changes
        if previous_engagement > 0:
            engagement_change = (recent_engagement - previous_engagement) / previous_engagement * 100
            
            if engagement_change < -self.alert_thresholds['engagement_decline_percentage']:
                alert = PerformanceAlert(
                    hashtag=hashtag,
                    alert_type='decline',
                    severity='high',
                    current_value=recent_engagement,
                    previous_value=previous_engagement,
                    percentage_change=engagement_change,
                    description=f"Hashtag {hashtag} engagement declined by {abs(engagement_change):.1f}%",
                    recommended_actions=['Review content quality', 'Test different hashtag combinations', 'Analyze competitor activity']
                )
                
                self.active_alerts.append(alert)
                
    def _get_alert_recommendations(self, alert_type: str, percentage_change: float) -> List[str]:
        """Get recommendations based on alert type"""
        
        if alert_type == 'decline':
            return [
                'Analyze recent content performance',
                'Check for increased competition',
                'Consider switching to related hashtags',
                'Review posting timing',
                'Audit content quality'
            ]
        elif alert_type == 'spike':
            return [
                'Capitalize on momentum with more content',
                'Analyze what triggered the spike',
                'Prepare related content quickly',
                'Monitor for sustained growth',
                'Document successful factors'
            ]
        else:
            return ['Monitor performance closely', 'Consider A/B testing']
            
    async def predict_hashtag_reach(
        self,
        hashtag_combination: List[str],
        platform: str,
        content_type: str = "general"
    ) -> Optional[ReachPrediction]:
        """
        Predict reach for a combination of hashtags
        
        Args:
            hashtag_combination: List of hashtags to predict for
            platform: Target platform
            content_type: Type of content
            
        Returns:
            Reach prediction with confidence intervals
        """
        try:
            logger.info(f"Predicting reach for {len(hashtag_combination)} hashtags on {platform}")
            
            total_predicted_impressions = 0
            total_predicted_reach = 0
            confidence_scores = []
            factors_considered = []
            
            # Analyze each hashtag
            for hashtag in hashtag_combination:
                if hashtag in self.aggregated_metrics:
                    metrics = self.aggregated_metrics[hashtag]
                    
                    # Base prediction from historical data
                    platform_data = metrics.platform_performance.get(platform, {})
                    base_impressions = platform_data.get('impressions', 10000)
                    base_reach = platform_data.get('reach', 7500)
                    
                    # Adjust for current trend
                    trend_multiplier = 1.0
                    if metrics.performance_trend == 'improving':
                        trend_multiplier = 1.15
                    elif metrics.performance_trend == 'declining':
                        trend_multiplier = 0.85
                        
                    predicted_impressions = int(base_impressions * trend_multiplier)
                    predicted_reach = int(base_reach * trend_multiplier)
                    
                    confidence_scores.append(metrics.confidence_level)
                    factors_considered.extend(['historical_data', 'trend_analysis'])
                    
                else:
                    # Estimate for unknown hashtags
                    estimated_impressions = 5000  # Conservative estimate
                    estimated_reach = 3500
                    
                    predicted_impressions = estimated_impressions
                    predicted_reach = estimated_reach
                    
                    confidence_scores.append(0.3)  # Low confidence for unknown hashtags
                    factors_considered.append('estimation')
                    
                total_predicted_impressions += predicted_impressions
                total_predicted_reach += predicted_reach
                
            # Apply combination effects
            combination_bonus = min(len(hashtag_combination) * 0.05, 0.25)  # Max 25% bonus
            total_predicted_impressions = int(total_predicted_impressions * (1 + combination_bonus))
            total_predicted_reach = int(total_predicted_reach * (1 + combination_bonus))
            
            # Calculate confidence interval
            avg_confidence = np.mean(confidence_scores) if confidence_scores else 0.3
            margin_error = 1.0 - avg_confidence
            
            lower_bound = int(total_predicted_reach * (1 - margin_error * 0.5))
            upper_bound = int(total_predicted_reach * (1 + margin_error * 0.5))
            
            # Platform multipliers
            platform_multipliers = {
                'tiktok': 1.8,
                'instagram': 1.0,
                'youtube': 0.6,
                'twitter': 0.4,
                'linkedin': 0.3,
                'facebook': 0.5
            }
            
            platform_mult = platform_multipliers.get(platform, 1.0)
            total_predicted_impressions = int(total_predicted_impressions * platform_mult)
            total_predicted_reach = int(total_predicted_reach * platform_mult)
            lower_bound = int(lower_bound * platform_mult)
            upper_bound = int(upper_bound * platform_mult)
            
            # Baseline comparison
            baseline_reach = 5000  # Estimated reach without hashtags
            baseline_comparison = total_predicted_reach / baseline_reach
            
            prediction = ReachPrediction(
                hashtag_combination=hashtag_combination,
                predicted_impressions=total_predicted_impressions,
                predicted_reach=total_predicted_reach,
                confidence_interval=(lower_bound, upper_bound),
                prediction_confidence=avg_confidence,
                factors_considered=list(set(factors_considered)),
                baseline_comparison=baseline_comparison,
                platform_multipliers={platform: platform_mult}
            )
            
            # Cache prediction
            cache_key = f"{platform}_{hash(tuple(hashtag_combination))}"
            self.performance_predictions[cache_key] = prediction
            
            logger.info(f"Predicted reach: {total_predicted_reach:,} ({lower_bound:,} - {upper_bound:,})")
            return prediction
            
        except Exception as e:
            logger.error(f"Error predicting hashtag reach: {e}")
            return None
            
    async def compare_hashtag_performance(
        self,
        set_a_hashtags: List[str],
        set_b_hashtags: List[str],
        comparison_days: int = 30,
        platform: str = "instagram"
    ) -> Optional[PerformanceComparison]:
        """
        Compare performance between two hashtag sets
        
        Args:
            set_a_hashtags: First hashtag set
            set_b_hashtags: Second hashtag set
            comparison_days: Days to analyze
            platform: Target platform
            
        Returns:
            Performance comparison with statistical analysis
        """
        try:
            logger.info(f"Comparing performance of two hashtag sets over {comparison_days} days")
            
            cutoff_date = datetime.now() - timedelta(days=comparison_days)
            
            # Get performance data for both sets
            set_a_data = []
            set_b_data = []
            
            for hashtag in set_a_hashtags:
                if hashtag in self.performance_history:
                    hashtag_data = [
                        d for d in self.performance_history[hashtag]
                        if d.timestamp >= cutoff_date and d.platform == platform
                    ]
                    set_a_data.extend(hashtag_data)
                    
            for hashtag in set_b_hashtags:
                if hashtag in self.performance_history:
                    hashtag_data = [
                        d for d in self.performance_history[hashtag]
                        if d.timestamp >= cutoff_date and d.platform == platform
                    ]
                    set_b_data.extend(hashtag_data)
                    
            if not set_a_data or not set_b_data:
                logger.warning("Insufficient data for comparison")
                return None
                
            # Calculate aggregate metrics for both sets
            set_a_metrics = self._calculate_comparison_metrics(set_a_data, set_a_hashtags[0])
            set_b_metrics = self._calculate_comparison_metrics(set_b_data, set_b_hashtags[0])
            
            # Statistical significance test (simplified)
            statistical_significance = self._calculate_statistical_significance(
                set_a_data, set_b_data
            )
            
            # Determine winner
            winner = 'tie'
            improvement_percentage = 0
            
            if statistical_significance > 0.8:  # High confidence
                if set_a_metrics.average_engagement_rate > set_b_metrics.average_engagement_rate:
                    winner = 'set_a'
                    improvement_percentage = (
                        (set_a_metrics.average_engagement_rate - set_b_metrics.average_engagement_rate) /
                        set_b_metrics.average_engagement_rate * 100
                    )
                elif set_b_metrics.average_engagement_rate > set_a_metrics.average_engagement_rate:
                    winner = 'set_b'
                    improvement_percentage = (
                        (set_b_metrics.average_engagement_rate - set_a_metrics.average_engagement_rate) /
                        set_a_metrics.average_engagement_rate * 100
                    )
                    
            # Generate recommendation
            recommendation = self._generate_comparison_recommendation(
                winner, improvement_percentage, statistical_significance
            )
            
            comparison = PerformanceComparison(
                set_a_hashtags=set_a_hashtags,
                set_b_hashtags=set_b_hashtags,
                comparison_period=(cutoff_date, datetime.now()),
                set_a_performance=set_a_metrics,
                set_b_performance=set_b_metrics,
                statistical_significance=statistical_significance,
                winner=winner,
                improvement_percentage=abs(improvement_percentage),
                recommendation=recommendation
            )
            
            # Store comparison result
            comparison_key = f"{hash(tuple(set_a_hashtags))}_{hash(tuple(set_b_hashtags))}"
            self.ab_test_results[comparison_key].append(comparison)
            
            logger.info(f"Comparison complete: {winner} wins with {improvement_percentage:.1f}% improvement")
            return comparison
            
        except Exception as e:
            logger.error(f"Error comparing hashtag performance: {e}")
            return None
            
    def _calculate_comparison_metrics(
        self,
        data: List[HashtagPerformanceData],
        primary_hashtag: str
    ) -> PerformanceMetrics:
        """Calculate metrics for performance comparison"""
        
        if not data:
            return PerformanceMetrics(
                hashtag=primary_hashtag,
                total_impressions=0,
                total_reach=0,
                average_engagement_rate=0.0,
                average_ctr=0.0,
                reach_increase_percentage=0.0,
                performance_trend='stable',
                best_performing_content_types=[],
                optimal_posting_times=[],
                platform_performance={},
                roi_score=0.0,
                confidence_level=0.0
            )
            
        return self._calculate_aggregated_metrics(data)
        
    def _calculate_statistical_significance(
        self,
        set_a_data: List[HashtagPerformanceData],
        set_b_data: List[HashtagPerformanceData]
    ) -> float:
        """Calculate statistical significance of performance difference"""
        
        # Simplified statistical test based on data quality and variance
        
        # Sample size factor
        min_samples = min(len(set_a_data), len(set_b_data))
        sample_factor = min(min_samples / 30, 1.0)  # 30 samples for high confidence
        
        # Variance factor
        set_a_engagement = [d.engagement_rate for d in set_a_data]
        set_b_engagement = [d.engagement_rate for d in set_b_data]
        
        set_a_var = np.var(set_a_engagement) if set_a_engagement else 1.0
        set_b_var = np.var(set_b_engagement) if set_b_engagement else 1.0
        
        # Lower variance = higher confidence
        variance_factor = 1.0 / (1.0 + (set_a_var + set_b_var))
        
        # Effect size factor
        if set_a_engagement and set_b_engagement:
            effect_size = abs(np.mean(set_a_engagement) - np.mean(set_b_engagement))
            effect_factor = min(effect_size * 10, 1.0)  # 10% effect = max factor
        else:
            effect_factor = 0.0
            
        significance = sample_factor * 0.4 + variance_factor * 0.3 + effect_factor * 0.3
        
        return min(significance, 1.0)
        
    def _generate_comparison_recommendation(
        self,
        winner: str,
        improvement_percentage: float,
        significance: float
    ) -> str:
        """Generate recommendation based on comparison results"""
        
        if significance < 0.5:
            return "Insufficient data for reliable recommendation. Continue testing with more data."
        elif significance < 0.8:
            return f"Moderate evidence suggests {winner} performs better. Consider longer testing period."
        else:
            if winner == 'tie':
                return "No significant difference between hashtag sets. Consider other optimization factors."
            else:
                return f"Strong evidence that {winner} performs {improvement_percentage:.1f}% better. Recommend adopting winning set."
                
    def get_performance_summary(
        self,
        hashtags: List[str],
        platform: str = "all",
        days: int = 30
    ) -> Dict[str, Any]:
        """Get comprehensive performance summary"""
        
        summary = {
            'total_hashtags_tracked': len(hashtags),
            'tracking_period_days': days,
            'platform': platform,
            'summary_metrics': {},
            'top_performers': [],
            'underperformers': [],
            'trends': {},
            'alerts': [alert for alert in self.active_alerts if alert.hashtag in hashtags]
        }
        
        # Aggregate metrics across all hashtags
        total_impressions = 0
        total_reach = 0
        engagement_rates = []
        
        for hashtag in hashtags:
            if hashtag in self.aggregated_metrics:
                metrics = self.aggregated_metrics[hashtag]
                total_impressions += metrics.total_impressions
                total_reach += metrics.total_reach
                engagement_rates.append(metrics.average_engagement_rate)
                
                # Track top performers
                if metrics.average_engagement_rate > 0.05:  # 5% threshold
                    summary['top_performers'].append({
                        'hashtag': hashtag,
                        'engagement_rate': metrics.average_engagement_rate,
                        'reach': metrics.total_reach,
                        'trend': metrics.performance_trend
                    })
                elif metrics.average_engagement_rate < 0.02:  # 2% threshold
                    summary['underperformers'].append({
                        'hashtag': hashtag,
                        'engagement_rate': metrics.average_engagement_rate,
                        'reach': metrics.total_reach,
                        'trend': metrics.performance_trend
                    })
                    
        # Summary metrics
        summary['summary_metrics'] = {
            'total_impressions': total_impressions,
            'total_reach': total_reach,
            'average_engagement_rate': np.mean(engagement_rates) if engagement_rates else 0,
            'median_engagement_rate': np.median(engagement_rates) if engagement_rates else 0,
            'engagement_rate_std': np.std(engagement_rates) if engagement_rates else 0
        }
        
        # Sort performers
        summary['top_performers'].sort(key=lambda x: x['engagement_rate'], reverse=True)
        summary['underperformers'].sort(key=lambda x: x['engagement_rate'])
        
        return summary

# Singleton instance for global access
performance_tracking_engine = PerformanceTrackingEngine()

# Convenience functions for external integration
async def track_performance(
    hashtag_set: HashtagSet,
    platform: str,
    content_id: str,
    metrics: Dict[str, Any]
) -> Optional[HashtagPerformanceData]:
    """
    Track hashtag performance
    """
    return await performance_tracking_engine.track_hashtag_performance(
        hashtag_set, platform, content_id, metrics
    )

async def predict_reach(
    hashtags: List[str],
    platform: str,
    content_type: str = "general"
) -> Optional[ReachPrediction]:
    """
    Predict reach for hashtag combination
    """
    return await performance_tracking_engine.predict_hashtag_reach(
        hashtags, platform, content_type
    )

def get_performance_tracking_status() -> Dict[str, Any]:
    """Get performance tracking service status"""
    return {
        'service_available': performance_tracking_engine is not None,
        'tracked_hashtags': list(performance_tracking_engine.performance_history.keys()),
        'total_data_points': sum(len(v) for v in performance_tracking_engine.performance_history.values()),
        'active_alerts': len(performance_tracking_engine.active_alerts),
        'tracking_window_days': performance_tracking_engine.tracking_window_days
    }