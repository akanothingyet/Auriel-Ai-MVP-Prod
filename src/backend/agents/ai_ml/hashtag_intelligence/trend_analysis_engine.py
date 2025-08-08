"""
Trend Correlation Analysis Engine
Advanced hashtag trend analysis and timing optimization
Phase 4.2 - Hashtag Intelligence System
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import json
import numpy as np
from collections import defaultdict, deque
import math

logger = logging.getLogger(__name__)

@dataclass
class TrendData:
    """Individual hashtag trend data point"""
    hashtag: str
    timestamp: datetime
    volume: int
    engagement_rate: float
    platform: str
    geographic_region: str = "global"
    content_category: str = "general"
    
@dataclass 
class TrendCorrelation:
    """Correlation between hashtags and timing"""
    primary_hashtag: str
    correlated_hashtags: List[str]
    correlation_strength: float
    optimal_timing_window: Tuple[int, int]  # (start_hour, end_hour)
    platform_performance: Dict[str, float]
    seasonal_pattern: Dict[str, float]  # month -> multiplier
    confidence_score: float

@dataclass
class TimingRecommendation:
    """Optimal timing recommendation for hashtag usage"""
    hashtag: str
    optimal_days: List[str]  # ['monday', 'tuesday', etc.]
    optimal_hours: List[int]  # [14, 15, 16] for 2-4 PM
    peak_performance_window: Tuple[datetime, datetime]
    expected_engagement_boost: float
    competition_level: str  # 'low', 'medium', 'high'
    reasoning: str

@dataclass
class TrendForecast:
    """Trend prediction for hashtags"""
    hashtag: str
    current_momentum: float
    predicted_peak: datetime
    predicted_decline: datetime
    growth_rate: float
    volatility_score: float
    recommendation: str  # 'use_now', 'wait', 'avoid', 'ride_wave'
    confidence: float

class TrendAnalysisEngine:
    """
    Advanced trend correlation and timing analysis engine
    Analyzes hashtag performance patterns across time and platforms
    """
    
    def __init__(self, history_days: int = 90, min_data_points: int = 50):
        self.history_days = history_days
        self.min_data_points = min_data_points
        
        # Trend data storage
        self.trend_history: Dict[str, List[TrendData]] = defaultdict(list)
        self.correlation_cache: Dict[str, List[TrendCorrelation]] = {}
        self.timing_cache: Dict[str, TimingRecommendation] = {}
        
        # Initialize with mock trend data
        self._initialize_trend_database()
        
        logger.info("Trend Analysis Engine initialized")
        
    def _initialize_trend_database(self):
        """Initialize with historical trend data (mock data for MVP)"""
        
        # Mock hashtags with different trend patterns
        hashtag_patterns = {
            'ai': {'base_volume': 150000, 'growth_rate': 0.05, 'volatility': 0.3},
            'viral': {'base_volume': 220000, 'growth_rate': 0.02, 'volatility': 0.8},
            'tutorial': {'base_volume': 80000, 'growth_rate': 0.01, 'volatility': 0.2},
            'trending': {'base_volume': 180000, 'growth_rate': 0.03, 'volatility': 0.6},
            'fyp': {'base_volume': 500000, 'growth_rate': 0.08, 'volatility': 0.9},
            'tech': {'base_volume': 90000, 'growth_rate': 0.02, 'volatility': 0.25},
            'business': {'base_volume': 70000, 'growth_rate': 0.015, 'volatility': 0.15}
        }
        
        platforms = ['instagram', 'tiktok', 'youtube', 'twitter']
        current_time = datetime.now()
        
        # Generate 90 days of mock trend data
        for hashtag, pattern in hashtag_patterns.items():
            for day_offset in range(self.history_days):
                timestamp = current_time - timedelta(days=day_offset)
                
                # Generate realistic trend data with patterns
                for platform in platforms:
                    # Base volume with growth and volatility
                    day_factor = 1 + (pattern['growth_rate'] * (self.history_days - day_offset) / self.history_days)
                    volatility_factor = 1 + np.random.normal(0, pattern['volatility'] * 0.1)
                    volume = int(pattern['base_volume'] * day_factor * volatility_factor)
                    
                    # Platform-specific adjustments
                    platform_multipliers = {
                        'tiktok': 1.5, 'instagram': 1.0, 'youtube': 0.7, 'twitter': 0.8
                    }
                    volume = int(volume * platform_multipliers.get(platform, 1.0))
                    
                    # Engagement rate varies by platform and hashtag
                    base_engagement = {
                        'tiktok': 0.08, 'instagram': 0.04, 'youtube': 0.03, 'twitter': 0.02
                    }
                    engagement = base_engagement[platform] * np.random.uniform(0.5, 1.5)
                    
                    # Create trend data point
                    trend_point = TrendData(
                        hashtag=hashtag,
                        timestamp=timestamp,
                        volume=max(volume, 100),  # Minimum volume
                        engagement_rate=min(engagement, 0.15),  # Cap engagement
                        platform=platform,
                        content_category=self._categorize_hashtag(hashtag)
                    )
                    
                    self.trend_history[hashtag].append(trend_point)
                    
        logger.info(f"Initialized trend database with {sum(len(v) for v in self.trend_history.values())} data points")
        
    def _categorize_hashtag(self, hashtag: str) -> str:
        """Categorize hashtag by content type"""
        categories = {
            'technology': ['ai', 'tech', 'digital', 'software'],
            'entertainment': ['viral', 'funny', 'trending', 'fyp'],
            'education': ['tutorial', 'learn', 'howto', 'guide'],
            'business': ['business', 'entrepreneur', 'startup', 'marketing']
        }
        
        hashtag_lower = hashtag.lower()
        for category, keywords in categories.items():
            if any(keyword in hashtag_lower for keyword in keywords):
                return category
                
        return 'general'
        
    async def analyze_hashtag_correlations(
        self,
        target_hashtags: List[str],
        platform: str = "all",
        time_window_days: int = 30
    ) -> List[TrendCorrelation]:
        """
        Analyze correlations between hashtags and identify optimal timing patterns
        
        Args:
            target_hashtags: List of hashtags to analyze
            platform: Target platform or "all"
            time_window_days: Analysis window in days
            
        Returns:
            List of trend correlations with timing recommendations
        """
        try:
            logger.info(f"Analyzing correlations for {len(target_hashtags)} hashtags on {platform}")
            
            correlations = []
            
            for hashtag in target_hashtags:
                if hashtag not in self.trend_history:
                    logger.warning(f"No trend data available for hashtag: {hashtag}")
                    continue
                    
                # Get trend data for analysis window
                cutoff_date = datetime.now() - timedelta(days=time_window_days)
                hashtag_data = [
                    point for point in self.trend_history[hashtag]
                    if point.timestamp >= cutoff_date and 
                    (platform == "all" or point.platform == platform)
                ]
                
                if len(hashtag_data) < self.min_data_points:
                    logger.warning(f"Insufficient data points for {hashtag}: {len(hashtag_data)}")
                    continue
                    
                # Find correlated hashtags
                correlated_hashtags = await self._find_correlated_hashtags(
                    hashtag, hashtag_data, platform, time_window_days
                )
                
                # Analyze optimal timing patterns
                optimal_timing = await self._analyze_optimal_timing(hashtag_data)
                
                # Calculate platform performance
                platform_performance = await self._calculate_platform_performance(
                    hashtag, hashtag_data
                )
                
                # Analyze seasonal patterns
                seasonal_patterns = await self._analyze_seasonal_patterns(hashtag_data)
                
                # Calculate correlation confidence
                confidence_score = await self._calculate_correlation_confidence(
                    hashtag_data, correlated_hashtags
                )
                
                # Create correlation object
                correlation = TrendCorrelation(
                    primary_hashtag=hashtag,
                    correlated_hashtags=[ch[0] for ch in correlated_hashtags[:5]],  # Top 5
                    correlation_strength=np.mean([ch[1] for ch in correlated_hashtags[:5]]) if correlated_hashtags else 0,
                    optimal_timing_window=optimal_timing,
                    platform_performance=platform_performance,
                    seasonal_pattern=seasonal_patterns,
                    confidence_score=confidence_score
                )
                
                correlations.append(correlation)
                
            # Cache results
            cache_key = f"{platform}_{time_window_days}_{hash(tuple(target_hashtags))}"
            self.correlation_cache[cache_key] = correlations
            
            logger.info(f"Completed correlation analysis: {len(correlations)} correlations found")
            return correlations
            
        except Exception as e:
            logger.error(f"Error in correlation analysis: {e}")
            return []
            
    async def _find_correlated_hashtags(
        self,
        target_hashtag: str,
        target_data: List[TrendData],
        platform: str,
        time_window_days: int
    ) -> List[Tuple[str, float]]:
        """Find hashtags that correlate with the target hashtag's performance"""
        
        correlations = []
        
        # Create time series for target hashtag
        target_series = self._create_time_series(target_data)
        
        # Compare with other hashtags
        for other_hashtag, other_data_list in self.trend_history.items():
            if other_hashtag == target_hashtag:
                continue
                
            # Filter other hashtag data for same time window and platform
            cutoff_date = datetime.now() - timedelta(days=time_window_days)
            other_data = [
                point for point in other_data_list
                if point.timestamp >= cutoff_date and 
                (platform == "all" or point.platform == platform)
            ]
            
            if len(other_data) < self.min_data_points // 2:
                continue
                
            # Create time series for comparison
            other_series = self._create_time_series(other_data)
            
            # Calculate correlation
            correlation_coef = self._calculate_correlation(target_series, other_series)
            
            if abs(correlation_coef) > 0.3:  # Significant correlation threshold
                correlations.append((other_hashtag, abs(correlation_coef)))
                
        # Sort by correlation strength
        correlations.sort(key=lambda x: x[1], reverse=True)
        
        return correlations[:10]  # Top 10 correlations
        
    def _create_time_series(self, data: List[TrendData]) -> Dict[str, float]:
        """Create time series from trend data points"""
        
        # Group by date and aggregate
        daily_data = defaultdict(list)
        for point in data:
            date_key = point.timestamp.strftime('%Y-%m-%d')
            daily_data[date_key].append(point)
            
        # Calculate daily averages
        time_series = {}
        for date, points in daily_data.items():
            avg_volume = np.mean([p.volume for p in points])
            avg_engagement = np.mean([p.engagement_rate for p in points])
            # Combine volume and engagement into composite score
            composite_score = avg_volume * (1 + avg_engagement)
            time_series[date] = composite_score
            
        return time_series
        
    def _calculate_correlation(
        self, 
        series1: Dict[str, float], 
        series2: Dict[str, float]
    ) -> float:
        """Calculate correlation coefficient between two time series"""
        
        # Find common dates
        common_dates = set(series1.keys()) & set(series2.keys())
        
        if len(common_dates) < 10:  # Need minimum data points
            return 0.0
            
        # Extract values for common dates
        values1 = [series1[date] for date in sorted(common_dates)]
        values2 = [series2[date] for date in sorted(common_dates)]
        
        # Calculate Pearson correlation coefficient
        if len(values1) < 2:
            return 0.0
            
        correlation = np.corrcoef(values1, values2)[0, 1]
        
        # Handle NaN case
        if np.isnan(correlation):
            return 0.0
            
        return correlation
        
    async def _analyze_optimal_timing(self, data: List[TrendData]) -> Tuple[int, int]:
        """Analyze optimal timing window for hashtag usage"""
        
        # Group by hour and calculate average performance
        hourly_performance = defaultdict(list)
        
        for point in data:
            hour = point.timestamp.hour
            performance_score = point.volume * (1 + point.engagement_rate)
            hourly_performance[hour].append(performance_score)
            
        # Calculate average performance per hour
        hour_averages = {}
        for hour, scores in hourly_performance.items():
            hour_averages[hour] = np.mean(scores)
            
        if not hour_averages:
            return (12, 18)  # Default afternoon window
            
        # Find peak performance hours
        sorted_hours = sorted(hour_averages.items(), key=lambda x: x[1], reverse=True)
        
        # Get top 25% of hours
        top_count = max(1, len(sorted_hours) // 4)
        top_hours = [hour for hour, _ in sorted_hours[:top_count]]
        
        # Find continuous window
        if len(top_hours) >= 2:
            top_hours.sort()
            start_hour = min(top_hours)
            end_hour = max(top_hours)
            
            # Ensure reasonable window size (2-8 hours)
            if end_hour - start_hour > 8:
                end_hour = start_hour + 6
            elif end_hour - start_hour < 2:
                end_hour = start_hour + 3
                
            return (start_hour, end_hour)
        else:
            return (14, 18)  # Default peak hours
            
    async def _calculate_platform_performance(
        self,
        hashtag: str,
        data: List[TrendData]
    ) -> Dict[str, float]:
        """Calculate performance metrics by platform"""
        
        platform_performance = defaultdict(list)
        
        # Group by platform
        for point in data:
            performance_score = point.volume * (1 + point.engagement_rate)
            platform_performance[point.platform].append(performance_score)
            
        # Calculate average performance per platform
        platform_averages = {}
        for platform, scores in platform_performance.items():
            platform_averages[platform] = np.mean(scores)
            
        # Normalize scores (0-1 scale)
        if platform_averages:
            max_score = max(platform_averages.values())
            if max_score > 0:
                platform_averages = {
                    platform: score / max_score 
                    for platform, score in platform_averages.items()
                }
                
        return platform_averages
        
    async def _analyze_seasonal_patterns(self, data: List[TrendData]) -> Dict[str, float]:
        """Analyze seasonal/monthly performance patterns"""
        
        monthly_performance = defaultdict(list)
        
        # Group by month
        for point in data:
            month_key = point.timestamp.strftime('%B').lower()
            performance_score = point.volume * (1 + point.engagement_rate)
            monthly_performance[month_key].append(performance_score)
            
        # Calculate monthly averages
        monthly_averages = {}
        for month, scores in monthly_performance.items():
            monthly_averages[month] = np.mean(scores)
            
        # Normalize to multipliers (1.0 = average performance)
        if monthly_averages:
            overall_average = np.mean(list(monthly_averages.values()))
            if overall_average > 0:
                monthly_averages = {
                    month: score / overall_average
                    for month, score in monthly_averages.items()
                }
                
        return monthly_averages
        
    async def _calculate_correlation_confidence(
        self,
        data: List[TrendData],
        correlated_hashtags: List[Tuple[str, float]]
    ) -> float:
        """Calculate confidence score for correlation analysis"""
        
        confidence_factors = []
        
        # Data quantity factor
        data_quantity_score = min(len(data) / (self.min_data_points * 2), 1.0)
        confidence_factors.append(data_quantity_score * 0.3)
        
        # Data recency factor
        recent_data = [d for d in data if (datetime.now() - d.timestamp).days <= 7]
        recency_score = min(len(recent_data) / 10, 1.0)
        confidence_factors.append(recency_score * 0.2)
        
        # Correlation strength factor
        if correlated_hashtags:
            avg_correlation = np.mean([corr for _, corr in correlated_hashtags[:3]])
            correlation_score = min(avg_correlation / 0.8, 1.0)
            confidence_factors.append(correlation_score * 0.3)
        else:
            confidence_factors.append(0.0)
            
        # Platform diversity factor
        platforms = set(d.platform for d in data)
        platform_diversity = min(len(platforms) / 4, 1.0)
        confidence_factors.append(platform_diversity * 0.2)
        
        return sum(confidence_factors)
        
    async def generate_timing_recommendations(
        self,
        hashtags: List[str],
        platform: str = "instagram",
        time_horizon_days: int = 7
    ) -> List[TimingRecommendation]:
        """
        Generate optimal timing recommendations for hashtag usage
        
        Args:
            hashtags: List of hashtags to get timing for
            platform: Target platform
            time_horizon_days: Days ahead to recommend
            
        Returns:
            List of timing recommendations
        """
        try:
            logger.info(f"Generating timing recommendations for {len(hashtags)} hashtags")
            
            recommendations = []
            
            for hashtag in hashtags:
                # Get or create correlation analysis
                correlations = await self.analyze_hashtag_correlations(
                    [hashtag], platform, 30
                )
                
                if not correlations:
                    continue
                    
                correlation = correlations[0]
                
                # Analyze current trend momentum
                current_momentum = await self._calculate_current_momentum(hashtag, platform)
                
                # Determine optimal days
                optimal_days = await self._find_optimal_days(hashtag, platform)
                
                # Get optimal hours from correlation
                optimal_hours = list(range(
                    correlation.optimal_timing_window[0],
                    correlation.optimal_timing_window[1] + 1
                ))
                
                # Calculate competition level
                competition_level = await self._assess_competition_level(hashtag, platform)
                
                # Determine peak performance window
                peak_window = await self._calculate_peak_window(
                    hashtag, time_horizon_days
                )
                
                # Calculate expected engagement boost
                engagement_boost = await self._calculate_engagement_boost(
                    correlation, current_momentum
                )
                
                # Generate reasoning
                reasoning = self._generate_timing_reasoning(
                    correlation, current_momentum, competition_level
                )
                
                recommendation = TimingRecommendation(
                    hashtag=hashtag,
                    optimal_days=optimal_days,
                    optimal_hours=optimal_hours,
                    peak_performance_window=peak_window,
                    expected_engagement_boost=engagement_boost,
                    competition_level=competition_level,
                    reasoning=reasoning
                )
                
                recommendations.append(recommendation)
                
            logger.info(f"Generated {len(recommendations)} timing recommendations")
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating timing recommendations: {e}")
            return []
            
    async def _calculate_current_momentum(self, hashtag: str, platform: str) -> float:
        """Calculate current trend momentum for hashtag"""
        
        if hashtag not in self.trend_history:
            return 0.5  # Neutral momentum
            
        # Get recent data (last 7 days)
        recent_cutoff = datetime.now() - timedelta(days=7)
        older_cutoff = datetime.now() - timedelta(days=14)
        
        recent_data = [
            d for d in self.trend_history[hashtag]
            if d.timestamp >= recent_cutoff and d.platform == platform
        ]
        
        older_data = [
            d for d in self.trend_history[hashtag]
            if older_cutoff <= d.timestamp < recent_cutoff and d.platform == platform
        ]
        
        if not recent_data or not older_data:
            return 0.5
            
        # Calculate average performance for each period
        recent_performance = np.mean([d.volume * (1 + d.engagement_rate) for d in recent_data])
        older_performance = np.mean([d.volume * (1 + d.engagement_rate) for d in older_data])
        
        # Calculate momentum as performance change
        if older_performance > 0:
            momentum = (recent_performance - older_performance) / older_performance
            # Normalize to 0-1 scale
            normalized_momentum = (momentum + 1) / 2  # -1 to 1 -> 0 to 1
            return max(0, min(1, normalized_momentum))
        else:
            return 0.5
            
    async def _find_optimal_days(self, hashtag: str, platform: str) -> List[str]:
        """Find optimal days of week for hashtag usage"""
        
        if hashtag not in self.trend_history:
            return ['monday', 'wednesday', 'friday']  # Default
            
        # Group by day of week
        daily_performance = defaultdict(list)
        weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        
        platform_data = [
            d for d in self.trend_history[hashtag]
            if d.platform == platform
        ]
        
        for point in platform_data:
            day_name = weekdays[point.timestamp.weekday()]
            performance_score = point.volume * (1 + point.engagement_rate)
            daily_performance[day_name].append(performance_score)
            
        # Calculate averages and find top days
        day_averages = {}
        for day, scores in daily_performance.items():
            if scores:
                day_averages[day] = np.mean(scores)
                
        if not day_averages:
            return ['monday', 'wednesday', 'friday']
            
        # Return top 3 days
        sorted_days = sorted(day_averages.items(), key=lambda x: x[1], reverse=True)
        return [day for day, _ in sorted_days[:3]]
        
    async def _assess_competition_level(self, hashtag: str, platform: str) -> str:
        """Assess current competition level for hashtag"""
        
        if hashtag not in self.trend_history:
            return 'medium'
            
        # Get recent volume data
        recent_data = [
            d for d in self.trend_history[hashtag]
            if (datetime.now() - d.timestamp).days <= 7 and d.platform == platform
        ]
        
        if not recent_data:
            return 'medium'
            
        avg_volume = np.mean([d.volume for d in recent_data])
        
        # Competition thresholds (arbitrary but reasonable)
        if avg_volume > 100000:
            return 'high'
        elif avg_volume > 25000:
            return 'medium'
        else:
            return 'low'
            
    async def _calculate_peak_window(
        self,
        hashtag: str,
        time_horizon_days: int
    ) -> Tuple[datetime, datetime]:
        """Calculate predicted peak performance window"""
        
        # Simple prediction: assume peak within next few days based on momentum
        current_momentum = await self._calculate_current_momentum(hashtag, "instagram")
        
        if current_momentum > 0.7:
            # High momentum -> peak soon
            start_time = datetime.now() + timedelta(hours=6)
            end_time = start_time + timedelta(days=2)
        elif current_momentum > 0.3:
            # Medium momentum -> peak in a few days
            start_time = datetime.now() + timedelta(days=1)
            end_time = start_time + timedelta(days=3)
        else:
            # Low momentum -> later peak or declining
            start_time = datetime.now() + timedelta(days=3)
            end_time = start_time + timedelta(days=2)
            
        return (start_time, end_time)
        
    async def _calculate_engagement_boost(
        self,
        correlation: TrendCorrelation,
        current_momentum: float
    ) -> float:
        """Calculate expected engagement boost from optimal timing"""
        
        # Base boost from optimal timing
        timing_boost = 0.15  # 15% base boost
        
        # Momentum multiplier
        momentum_multiplier = 1 + (current_momentum - 0.5)  # -0.5 to +0.5
        
        # Correlation strength multiplier
        correlation_multiplier = 1 + (correlation.correlation_strength * 0.3)
        
        # Confidence multiplier
        confidence_multiplier = 0.5 + (correlation.confidence_score * 0.5)
        
        total_boost = timing_boost * momentum_multiplier * correlation_multiplier * confidence_multiplier
        
        return max(0.05, min(0.8, total_boost))  # Cap between 5% and 80%
        
    def _generate_timing_reasoning(
        self,
        correlation: TrendCorrelation,
        momentum: float,
        competition: str
    ) -> str:
        """Generate human-readable reasoning for timing recommendation"""
        
        reasoning_parts = []
        
        # Momentum analysis
        if momentum > 0.7:
            reasoning_parts.append("High upward momentum detected")
        elif momentum > 0.3:
            reasoning_parts.append("Moderate momentum trends")
        else:
            reasoning_parts.append("Low momentum, consider waiting")
            
        # Optimal timing window
        start_hour, end_hour = correlation.optimal_timing_window
        time_period = "morning" if end_hour < 12 else "afternoon" if end_hour < 18 else "evening"
        reasoning_parts.append(f"Peak performance during {time_period} hours")
        
        # Competition level
        if competition == 'low':
            reasoning_parts.append("Low competition window")
        elif competition == 'high':
            reasoning_parts.append("High competition, consider niche timing")
        else:
            reasoning_parts.append("Moderate competition levels")
            
        # Correlation insights
        if correlation.correlation_strength > 0.6:
            reasoning_parts.append("Strong trend correlations identified")
            
        return ". ".join(reasoning_parts) + "."

# Singleton instance for global access
trend_analysis_engine = TrendAnalysisEngine()

# Convenience functions for external integration
async def analyze_hashtag_trends(
    hashtags: List[str],
    platform: str = "instagram",
    days: int = 30
) -> List[TrendCorrelation]:
    """
    Analyze trend correlations for hashtags
    """
    return await trend_analysis_engine.analyze_hashtag_correlations(
        hashtags, platform, days
    )

async def get_optimal_timing(
    hashtags: List[str],
    platform: str = "instagram"
) -> List[TimingRecommendation]:
    """
    Get optimal timing recommendations for hashtags
    """
    return await trend_analysis_engine.generate_timing_recommendations(
        hashtags, platform
    )

def get_trend_analysis_status() -> Dict[str, Any]:
    """Get trend analysis service status"""
    return {
        'service_available': trend_analysis_engine is not None,
        'trend_data_available': len(trend_analysis_engine.trend_history) > 0,
        'total_data_points': sum(len(v) for v in trend_analysis_engine.trend_history.values()),
        'tracked_hashtags': list(trend_analysis_engine.trend_history.keys()),
        'cache_size': len(trend_analysis_engine.correlation_cache)
    }