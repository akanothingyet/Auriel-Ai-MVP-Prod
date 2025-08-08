"""
Cross-Platform Trend Correlation Analysis
==========================================

Advanced system for analyzing trend correlations and spillover effects across multiple platforms.
Identifies how trends move and adapt between TikTok, Instagram, YouTube, Twitter, and other platforms.

Part of Checkpoint 4.3: Trend Prediction & Forecasting System
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass
from enum import Enum
import json
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

from scipy.stats import pearsonr, spearmanr
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA

logger = logging.getLogger(__name__)


class PlatformType(Enum):
    """Supported social media platforms"""
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram" 
    YOUTUBE = "youtube"
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    LINKEDIN = "linkedin"
    SNAPCHAT = "snapchat"
    PINTEREST = "pinterest"


class CorrelationType(Enum):
    """Types of cross-platform correlations"""
    DIRECT_SPILLOVER = "direct_spillover"  # Content moves directly between platforms
    TEMPORAL_LAG = "temporal_lag"  # Trend appears with delay
    CONTENT_ADAPTATION = "content_adaptation"  # Content format changes between platforms
    AUDIENCE_MIGRATION = "audience_migration"  # Audience moves between platforms
    INFLUENCER_DRIVEN = "influencer_driven"  # Driven by cross-platform influencers
    ALGORITHM_BOOST = "algorithm_boost"  # Algorithmic promotion correlation


@dataclass
class PlatformTrendData:
    """Trend data for a specific platform"""
    platform: PlatformType
    trend_id: str
    timestamps: List[datetime]
    volumes: List[float]
    engagement_rates: List[float]
    creator_counts: List[int]
    geographic_data: Dict[str, float]
    hashtags: List[str]
    content_types: List[str]
    metadata: Dict[str, Any]


@dataclass
class CrossPlatformCorrelation:
    """Cross-platform correlation analysis result"""
    correlation_id: str
    primary_platform: PlatformType
    secondary_platform: PlatformType
    trend_id: str
    correlation_type: CorrelationType
    
    # Statistical measures
    pearson_correlation: float
    spearman_correlation: float
    cross_correlation_peak: float
    time_lag_days: float
    
    # Platform-specific metrics
    spillover_efficiency: float  # How much trend transfers
    content_adaptation_rate: float  # How much content changes
    audience_overlap: float  # Shared audience percentage
    
    # Temporal analysis
    emergence_order: List[PlatformType]  # Order of platform adoption
    peak_offset_days: Dict[PlatformType, float]  # Days between peaks
    lifecycle_correlation: float  # How similar the lifecycle curves are
    
    # Predictive insights
    prediction_accuracy: float  # How well one platform predicts another
    lead_time_advantage: float  # Predictive lead time in days
    confidence_score: float
    
    # Supporting data
    sample_size: int
    analysis_period_days: int
    data_quality_score: float
    
    # Metadata
    analysis_timestamp: datetime
    related_correlations: List[str]


@dataclass
class TrendSpilloverPattern:
    """Pattern of how trends spread across platforms"""
    pattern_id: str
    trend_category: str
    spillover_path: List[PlatformType]  # Order of platform adoption
    typical_lag_times: Dict[Tuple[PlatformType, PlatformType], float]
    content_transformation_rules: Dict[str, Any]
    success_probability: Dict[PlatformType, float]
    optimal_timing_windows: Dict[PlatformType, Tuple[int, int]]  # Hours
    
    # Pattern strength metrics
    pattern_strength: float
    historical_accuracy: float
    sample_size: int


class CrossPlatformAnalyzer:
    """
    Advanced cross-platform trend correlation and spillover analysis system
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or self._get_default_config()
        
        # Data storage
        self.platform_data: Dict[str, Dict[PlatformType, PlatformTrendData]] = defaultdict(dict)
        self.correlation_cache: Dict[str, CrossPlatformCorrelation] = {}
        self.spillover_patterns: Dict[str, TrendSpilloverPattern] = {}
        
        # Analysis components
        self.scaler = StandardScaler()
        self.correlation_thresholds = self._initialize_correlation_thresholds()
        
        # Initialize with mock cross-platform data
        self._initialize_cross_platform_data()
        
        logger.info("Cross-Platform Analyzer initialized")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'supported_platforms': [p.value for p in PlatformType],
            'analysis_window_days': 60,
            'correlation_threshold': 0.3,
            'lag_analysis_max_days': 14,
            'pattern_detection_min_samples': 10,
            'spillover_efficiency_threshold': 0.2,
            'prediction_confidence_threshold': 0.6,
            'content_similarity_threshold': 0.4
        }
    
    def _initialize_correlation_thresholds(self) -> Dict[CorrelationType, Dict[str, float]]:
        """Initialize thresholds for different correlation types"""
        return {
            CorrelationType.DIRECT_SPILLOVER: {
                'weak': 0.3, 'moderate': 0.5, 'strong': 0.7
            },
            CorrelationType.TEMPORAL_LAG: {
                'weak': 0.25, 'moderate': 0.45, 'strong': 0.65
            },
            CorrelationType.CONTENT_ADAPTATION: {
                'weak': 0.2, 'moderate': 0.4, 'strong': 0.6
            },
            CorrelationType.AUDIENCE_MIGRATION: {
                'weak': 0.35, 'moderate': 0.55, 'strong': 0.75
            },
            CorrelationType.INFLUENCER_DRIVEN: {
                'weak': 0.4, 'moderate': 0.6, 'strong': 0.8
            },
            CorrelationType.ALGORITHM_BOOST: {
                'weak': 0.3, 'moderate': 0.5, 'strong': 0.7
            }
        }
    
    def _initialize_cross_platform_data(self):
        """Initialize with mock cross-platform trend data"""
        logger.info("Initializing cross-platform trend data...")
        
        # Mock trend categories
        trend_categories = [
            'ai_art', 'dance_challenge', 'cooking_trend', 'tech_review',
            'fashion_style', 'fitness_routine', 'comedy_format', 'music_trend'
        ]
        
        platforms = [PlatformType.TIKTOK, PlatformType.INSTAGRAM, PlatformType.YOUTUBE, PlatformType.TWITTER]
        
        # Generate 60 days of mock data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=60)
        dates = pd.date_range(start_date, end_date, freq='D')
        
        for trend_category in trend_categories:
            # Simulate realistic cross-platform spillover patterns
            spillover_patterns = self._generate_spillover_pattern(trend_category, platforms)
            
            for platform in platforms:
                platform_data = self._generate_platform_trend_data(
                    trend_category, platform, dates, spillover_patterns
                )
                self.platform_data[trend_category][platform] = platform_data
        
        logger.info(f"Initialized cross-platform data for {len(trend_categories)} trends across {len(platforms)} platforms")
    
    def _generate_spillover_pattern(self, trend_category: str, platforms: List[PlatformType]) -> Dict[str, Any]:
        """Generate realistic spillover patterns for a trend category"""
        
        # Define typical spillover paths by category
        spillover_paths = {
            'ai_art': [PlatformType.TWITTER, PlatformType.INSTAGRAM, PlatformType.TIKTOK, PlatformType.YOUTUBE],
            'dance_challenge': [PlatformType.TIKTOK, PlatformType.INSTAGRAM, PlatformType.YOUTUBE, PlatformType.TWITTER],
            'cooking_trend': [PlatformType.INSTAGRAM, PlatformType.TIKTOK, PlatformType.YOUTUBE, PlatformType.TWITTER],
            'tech_review': [PlatformType.YOUTUBE, PlatformType.TWITTER, PlatformType.INSTAGRAM, PlatformType.TIKTOK],
            'fashion_style': [PlatformType.INSTAGRAM, PlatformType.TIKTOK, PlatformType.YOUTUBE, PlatformType.TWITTER],
            'fitness_routine': [PlatformType.INSTAGRAM, PlatformType.TIKTOK, PlatformType.YOUTUBE, PlatformType.TWITTER],
            'comedy_format': [PlatformType.TIKTOK, PlatformType.INSTAGRAM, PlatformType.TWITTER, PlatformType.YOUTUBE],
            'music_trend': [PlatformType.TIKTOK, PlatformType.INSTAGRAM, PlatformType.YOUTUBE, PlatformType.TWITTER]
        }
        
        path = spillover_paths.get(trend_category, platforms)
        
        # Generate lag times between platforms (in days)
        lag_times = {}
        for i in range(len(path) - 1):
            from_platform = path[i]
            to_platform = path[i + 1]
            # Different categories have different lag patterns
            if trend_category in ['dance_challenge', 'comedy_format']:
                lag = np.random.uniform(1, 5)  # Fast spillover
            elif trend_category in ['tech_review', 'ai_art']:
                lag = np.random.uniform(3, 10)  # Slower spillover
            else:
                lag = np.random.uniform(2, 7)  # Medium spillover
                
            lag_times[(from_platform, to_platform)] = lag
        
        return {
            'spillover_path': path,
            'lag_times': lag_times,
            'efficiency_rates': {p: np.random.uniform(0.3, 0.8) for p in path[1:]},
            'content_adaptation': {p: np.random.uniform(0.2, 0.7) for p in path}
        }
    
    def _generate_platform_trend_data(
        self, 
        trend_id: str, 
        platform: PlatformType, 
        dates: pd.DatetimeIndex,
        spillover_patterns: Dict[str, Any]
    ) -> PlatformTrendData:
        """Generate realistic platform-specific trend data"""
        
        spillover_path = spillover_patterns['spillover_path']
        lag_times = spillover_patterns['lag_times']
        
        # Determine platform's position in spillover chain
        try:
            platform_index = spillover_path.index(platform)
        except ValueError:
            platform_index = 0
        
        # Base parameters for the trend
        base_volume = self._get_platform_base_volume(platform, trend_id)
        growth_rate = np.random.uniform(0.02, 0.08)
        volatility = np.random.uniform(0.1, 0.4)
        
        # Calculate trend start date based on spillover position
        trend_start_delay = sum(
            lag_times.get((spillover_path[i], spillover_path[i+1]), 0) 
            for i in range(platform_index)
        )
        
        trend_start_date = dates[0] + timedelta(days=trend_start_delay)
        
        volumes = []
        engagement_rates = []
        creator_counts = []
        
        for date in dates:
            if date < trend_start_date:
                # Pre-trend period
                volume = base_volume * np.random.uniform(0.1, 0.3)
                engagement = np.random.uniform(0.01, 0.03)
                creators = max(1, int(np.random.poisson(5)))
            else:
                # Trend period
                days_since_start = (date - trend_start_date).days
                
                # Trend lifecycle curve
                lifecycle_factor = self._calculate_lifecycle_factor(days_since_start, trend_id)
                
                # Spillover efficiency
                spillover_efficiency = spillover_patterns['efficiency_rates'].get(platform, 1.0)
                
                # Volume calculation
                trend_volume = base_volume * lifecycle_factor * spillover_efficiency
                noise = np.random.normal(1, volatility * 0.1)
                volume = max(base_volume * 0.1, trend_volume * noise)
                
                # Engagement follows similar pattern with platform-specific adjustments
                base_engagement = self._get_platform_base_engagement(platform)
                engagement = base_engagement * lifecycle_factor * np.random.uniform(0.7, 1.3)
                engagement = np.clip(engagement, 0.005, 0.2)
                
                # Creator count grows with trend
                creator_growth = max(1, int(volume / base_volume * 10))
                creators = max(1, np.random.poisson(creator_growth))
            
            volumes.append(volume)
            engagement_rates.append(engagement)
            creator_counts.append(creators)
        
        # Generate additional metadata
        hashtags = self._generate_platform_hashtags(platform, trend_id)
        content_types = self._generate_content_types(platform, trend_id)
        geographic_data = self._generate_geographic_distribution(platform)
        
        return PlatformTrendData(
            platform=platform,
            trend_id=trend_id,
            timestamps=dates.to_pydatetime().tolist(),
            volumes=volumes,
            engagement_rates=engagement_rates,
            creator_counts=creator_counts,
            geographic_data=geographic_data,
            hashtags=hashtags,
            content_types=content_types,
            metadata={
                'spillover_position': platform_index,
                'trend_start_delay': trend_start_delay,
                'base_volume': base_volume,
                'spillover_efficiency': spillover_patterns['efficiency_rates'].get(platform, 1.0)
            }
        )
    
    def _get_platform_base_volume(self, platform: PlatformType, trend_id: str) -> float:
        """Get base volume for platform and trend type"""
        
        base_volumes = {
            PlatformType.TIKTOK: 15000,
            PlatformType.INSTAGRAM: 12000,
            PlatformType.YOUTUBE: 8000,
            PlatformType.TWITTER: 10000
        }
        
        # Trend-specific adjustments
        trend_multipliers = {
            'dance_challenge': {'tiktok': 2.0, 'instagram': 1.5, 'youtube': 0.8, 'twitter': 0.6},
            'tech_review': {'youtube': 2.0, 'twitter': 1.3, 'instagram': 0.7, 'tiktok': 0.5},
            'ai_art': {'instagram': 1.8, 'twitter': 1.5, 'tiktok': 1.2, 'youtube': 1.0},
            'cooking_trend': {'instagram': 1.7, 'tiktok': 1.4, 'youtube': 1.3, 'twitter': 0.8}
        }
        
        base = base_volumes.get(platform, 10000)
        multiplier = trend_multipliers.get(trend_id, {}).get(platform.value, 1.0)
        
        return base * multiplier
    
    def _get_platform_base_engagement(self, platform: PlatformType) -> float:
        """Get base engagement rate for platform"""
        
        base_engagements = {
            PlatformType.TIKTOK: 0.08,
            PlatformType.INSTAGRAM: 0.04,
            PlatformType.YOUTUBE: 0.03,
            PlatformType.TWITTER: 0.02
        }
        
        return base_engagements.get(platform, 0.03)
    
    def _calculate_lifecycle_factor(self, days_since_start: int, trend_id: str) -> float:
        """Calculate lifecycle factor for trend volume"""
        
        # Different trends have different lifecycle curves
        if trend_id in ['dance_challenge', 'comedy_format']:
            # Fast rise and fall
            peak_day = 7
            decline_rate = 0.15
        elif trend_id in ['tech_review', 'ai_art']:
            # Slower, more sustained
            peak_day = 14
            decline_rate = 0.05
        else:
            # Medium lifecycle
            peak_day = 10
            decline_rate = 0.1
        
        if days_since_start <= peak_day:
            # Growth phase - sigmoid curve
            return 1 / (1 + np.exp(-0.5 * (days_since_start - peak_day/2)))
        else:
            # Decline phase
            decline_days = days_since_start - peak_day
            return max(0.1, 1.0 * np.exp(-decline_rate * decline_days))
    
    def _generate_platform_hashtags(self, platform: PlatformType, trend_id: str) -> List[str]:
        """Generate platform-specific hashtags"""
        
        base_hashtags = {
            'ai_art': ['aiart', 'artificialintelligence', 'digitalart', 'aiartist'],
            'dance_challenge': ['dancechallenge', 'viral', 'trending', 'fyp'],
            'cooking_trend': ['cooking', 'recipe', 'foodie', 'chef'],
            'tech_review': ['tech', 'review', 'gadget', 'technology'],
            'fashion_style': ['fashion', 'style', 'ootd', 'trendy'],
            'fitness_routine': ['fitness', 'workout', 'gym', 'health'],
            'comedy_format': ['comedy', 'funny', 'humor', 'lol'],
            'music_trend': ['music', 'song', 'artist', 'playlist']
        }
        
        platform_specific = {
            PlatformType.TIKTOK: ['fyp', 'viral', 'trending', 'tiktok'],
            PlatformType.INSTAGRAM: ['insta', 'ig', 'reels', 'story'],
            PlatformType.YOUTUBE: ['youtube', 'yt', 'video', 'subscribe'],
            PlatformType.TWITTER: ['twitter', 'tweet', 'thread', 'viral']
        }
        
        hashtags = base_hashtags.get(trend_id, ['trending'])
        hashtags.extend(platform_specific.get(platform, []))
        
        return hashtags[:6]  # Limit to 6 hashtags
    
    def _generate_content_types(self, platform: PlatformType, trend_id: str) -> List[str]:
        """Generate platform-specific content types"""
        
        platform_formats = {
            PlatformType.TIKTOK: ['short_video', 'dance', 'transition', 'duet'],
            PlatformType.INSTAGRAM: ['reel', 'story', 'post', 'carousel'],
            PlatformType.YOUTUBE: ['video', 'short', 'tutorial', 'review'],
            PlatformType.TWITTER: ['tweet', 'thread', 'image', 'video']
        }
        
        return platform_formats.get(platform, ['content'])
    
    def _generate_geographic_distribution(self, platform: PlatformType) -> Dict[str, float]:
        """Generate geographic distribution of engagement"""
        
        regions = ['North America', 'Europe', 'Asia', 'South America', 'Africa', 'Oceania']
        
        # Platform-specific geographic tendencies
        if platform == PlatformType.TIKTOK:
            weights = [0.25, 0.2, 0.35, 0.1, 0.05, 0.05]
        elif platform == PlatformType.INSTAGRAM:
            weights = [0.3, 0.25, 0.25, 0.1, 0.05, 0.05]
        elif platform == PlatformType.YOUTUBE:
            weights = [0.35, 0.25, 0.2, 0.1, 0.05, 0.05]
        else:  # Twitter
            weights = [0.4, 0.3, 0.15, 0.08, 0.04, 0.03]
        
        # Add some randomness
        weights = np.array(weights) * np.random.uniform(0.8, 1.2, len(weights))
        weights = weights / weights.sum()  # Normalize
        
        return dict(zip(regions, weights))
    
    async def analyze_cross_platform_correlations(
        self, 
        trend_id: str,
        platforms: List[PlatformType] = None
    ) -> List[CrossPlatformCorrelation]:
        """
        Analyze correlations between platforms for a specific trend
        """
        if platforms is None:
            platforms = [PlatformType.TIKTOK, PlatformType.INSTAGRAM, PlatformType.YOUTUBE, PlatformType.TWITTER]
        
        logger.info(f"Analyzing cross-platform correlations for {trend_id}")
        
        if trend_id not in self.platform_data:
            logger.warning(f"No data available for trend: {trend_id}")
            return []
        
        correlations = []
        trend_data = self.platform_data[trend_id]
        
        # Analyze all platform pairs
        for i, platform1 in enumerate(platforms):
            for platform2 in platforms[i+1:]:
                if platform1 in trend_data and platform2 in trend_data:
                    correlation = await self._analyze_platform_pair(
                        trend_id, platform1, platform2, trend_data
                    )
                    if correlation:
                        correlations.append(correlation)
        
        # Sort by correlation strength
        correlations.sort(key=lambda c: c.pearson_correlation, reverse=True)
        
        logger.info(f"Found {len(correlations)} significant correlations for {trend_id}")
        return correlations
    
    async def _analyze_platform_pair(
        self,
        trend_id: str,
        platform1: PlatformType,
        platform2: PlatformType,
        trend_data: Dict[PlatformType, PlatformTrendData]
    ) -> Optional[CrossPlatformCorrelation]:
        """Analyze correlation between a pair of platforms"""
        
        data1 = trend_data[platform1]
        data2 = trend_data[platform2]
        
        # Ensure we have sufficient overlapping data
        common_dates = self._find_common_timeframe(data1, data2)
        if len(common_dates) < 10:  # Need at least 10 data points
            return None
        
        # Align data to common timeframe
        aligned_data1 = self._align_data_to_dates(data1, common_dates)
        aligned_data2 = self._align_data_to_dates(data2, common_dates)
        
        # Calculate correlation metrics
        pearson_corr = self._calculate_pearson_correlation(
            aligned_data1['volumes'], aligned_data2['volumes']
        )
        spearman_corr = self._calculate_spearman_correlation(
            aligned_data1['volumes'], aligned_data2['volumes']
        )
        
        # Calculate cross-correlation with lags
        cross_corr_results = self._calculate_cross_correlation(
            aligned_data1['volumes'], aligned_data2['volumes']
        )
        
        # Determine correlation type
        correlation_type = self._determine_correlation_type(
            pearson_corr, cross_corr_results, data1, data2
        )
        
        # Skip weak correlations
        if abs(pearson_corr) < self.config['correlation_threshold']:
            return None
        
        # Calculate additional metrics
        spillover_efficiency = self._calculate_spillover_efficiency(aligned_data1, aligned_data2)
        content_adaptation_rate = self._calculate_content_adaptation(data1, data2)
        audience_overlap = self._calculate_audience_overlap(data1, data2)
        
        # Temporal analysis
        emergence_order = self._determine_emergence_order([data1, data2])
        peak_offsets = self._calculate_peak_offsets(aligned_data1, aligned_data2)
        lifecycle_correlation = self._calculate_lifecycle_correlation(aligned_data1, aligned_data2)
        
        # Predictive analysis
        prediction_accuracy = self._calculate_prediction_accuracy(aligned_data1, aligned_data2)
        lead_time_advantage = abs(cross_corr_results['best_lag'])
        
        # Data quality assessment
        data_quality = self._assess_correlation_data_quality(aligned_data1, aligned_data2)
        
        # Confidence calculation
        confidence = self._calculate_correlation_confidence(
            pearson_corr, spearman_corr, len(common_dates), data_quality
        )
        
        # Generate correlation ID
        correlation_id = f"{trend_id}_{platform1.value}_{platform2.value}_{int(datetime.now().timestamp())}"
        
        return CrossPlatformCorrelation(
            correlation_id=correlation_id,
            primary_platform=platform1,
            secondary_platform=platform2,
            trend_id=trend_id,
            correlation_type=correlation_type,
            
            pearson_correlation=pearson_corr,
            spearman_correlation=spearman_corr,
            cross_correlation_peak=cross_corr_results['max_correlation'],
            time_lag_days=cross_corr_results['best_lag'],
            
            spillover_efficiency=spillover_efficiency,
            content_adaptation_rate=content_adaptation_rate,
            audience_overlap=audience_overlap,
            
            emergence_order=emergence_order,
            peak_offset_days={platform1: 0, platform2: peak_offsets},
            lifecycle_correlation=lifecycle_correlation,
            
            prediction_accuracy=prediction_accuracy,
            lead_time_advantage=lead_time_advantage,
            confidence_score=confidence,
            
            sample_size=len(common_dates),
            analysis_period_days=(common_dates[-1] - common_dates[0]).days,
            data_quality_score=data_quality,
            
            analysis_timestamp=datetime.now(),
            related_correlations=[]
        )
    
    def _find_common_timeframe(
        self, 
        data1: PlatformTrendData, 
        data2: PlatformTrendData
    ) -> List[datetime]:
        """Find common timeframe between two platform datasets"""
        
        dates1 = set(data1.timestamps)
        dates2 = set(data2.timestamps)
        common_dates = sorted(dates1 & dates2)
        
        return common_dates
    
    def _align_data_to_dates(
        self, 
        data: PlatformTrendData, 
        target_dates: List[datetime]
    ) -> Dict[str, List[float]]:
        """Align platform data to specific dates"""
        
        date_to_index = {date: i for i, date in enumerate(data.timestamps)}
        
        aligned = {
            'volumes': [],
            'engagement_rates': [],
            'creator_counts': []
        }
        
        for date in target_dates:
            if date in date_to_index:
                idx = date_to_index[date]
                aligned['volumes'].append(data.volumes[idx])
                aligned['engagement_rates'].append(data.engagement_rates[idx])
                aligned['creator_counts'].append(float(data.creator_counts[idx]))
            else:
                # Handle missing dates with interpolation or default values
                aligned['volumes'].append(0.0)
                aligned['engagement_rates'].append(0.0)
                aligned['creator_counts'].append(0.0)
        
        return aligned
    
    def _calculate_pearson_correlation(self, series1: List[float], series2: List[float]) -> float:
        """Calculate Pearson correlation coefficient"""
        try:
            corr, _ = pearsonr(series1, series2)
            return corr if not np.isnan(corr) else 0.0
        except:
            return 0.0
    
    def _calculate_spearman_correlation(self, series1: List[float], series2: List[float]) -> float:
        """Calculate Spearman rank correlation"""
        try:
            corr, _ = spearmanr(series1, series2)
            return corr if not np.isnan(corr) else 0.0
        except:
            return 0.0
    
    def _calculate_cross_correlation(
        self, 
        series1: List[float], 
        series2: List[float]
    ) -> Dict[str, float]:
        """Calculate cross-correlation with different time lags"""
        
        max_lag = min(self.config['lag_analysis_max_days'], len(series1) // 3)
        
        correlations = {}
        for lag in range(-max_lag, max_lag + 1):
            if lag == 0:
                corr = self._calculate_pearson_correlation(series1, series2)
            elif lag > 0:
                # series2 leads series1
                if lag < len(series1):
                    corr = self._calculate_pearson_correlation(series1[lag:], series2[:-lag])
                else:
                    corr = 0.0
            else:
                # series1 leads series2
                lag = abs(lag)
                if lag < len(series1):
                    corr = self._calculate_pearson_correlation(series1[:-lag], series2[lag:])
                else:
                    corr = 0.0
            
            correlations[lag] = corr
        
        # Find best correlation and corresponding lag
        best_lag = max(correlations.keys(), key=lambda k: abs(correlations[k]))
        max_correlation = correlations[best_lag]
        
        return {
            'max_correlation': max_correlation,
            'best_lag': float(best_lag),
            'all_correlations': correlations
        }
    
    def _determine_correlation_type(
        self,
        pearson_corr: float,
        cross_corr_results: Dict[str, Any],
        data1: PlatformTrendData,
        data2: PlatformTrendData
    ) -> CorrelationType:
        """Determine the type of correlation between platforms"""
        
        best_lag = abs(cross_corr_results['best_lag'])
        
        if best_lag <= 1 and abs(pearson_corr) > 0.6:
            return CorrelationType.DIRECT_SPILLOVER
        elif best_lag > 1 and abs(pearson_corr) > 0.4:
            return CorrelationType.TEMPORAL_LAG
        elif self._has_content_adaptation_pattern(data1, data2):
            return CorrelationType.CONTENT_ADAPTATION
        elif self._has_audience_migration_pattern(data1, data2):
            return CorrelationType.AUDIENCE_MIGRATION
        elif self._has_influencer_pattern(data1, data2):
            return CorrelationType.INFLUENCER_DRIVEN
        else:
            return CorrelationType.ALGORITHM_BOOST
    
    def _has_content_adaptation_pattern(self, data1: PlatformTrendData, data2: PlatformTrendData) -> bool:
        """Check if correlation shows content adaptation pattern"""
        # Different content types but similar engagement patterns
        content_overlap = len(set(data1.content_types) & set(data2.content_types))
        total_types = len(set(data1.content_types) | set(data2.content_types))
        
        if total_types > 0:
            adaptation_rate = 1 - (content_overlap / total_types)
            return adaptation_rate > self.config['content_similarity_threshold']
        
        return False
    
    def _has_audience_migration_pattern(self, data1: PlatformTrendData, data2: PlatformTrendData) -> bool:
        """Check if correlation shows audience migration pattern"""
        # Similar geographic distributions suggest audience overlap
        geo_correlation = self._calculate_geographic_correlation(
            data1.geographic_data, data2.geographic_data
        )
        return geo_correlation > 0.6
    
    def _has_influencer_pattern(self, data1: PlatformTrendData, data2: PlatformTrendData) -> bool:
        """Check if correlation is driven by influencers"""
        # High creator counts and engagement suggest influencer involvement
        avg_creators1 = np.mean(data1.creator_counts[-7:])  # Recent average
        avg_creators2 = np.mean(data2.creator_counts[-7:])
        
        return avg_creators1 > 100 or avg_creators2 > 100
    
    def _calculate_spillover_efficiency(
        self, 
        aligned_data1: Dict[str, List[float]], 
        aligned_data2: Dict[str, List[float]]
    ) -> float:
        """Calculate how efficiently trends spillover between platforms"""
        
        volumes1 = np.array(aligned_data1['volumes'])
        volumes2 = np.array(aligned_data2['volumes'])
        
        # Compare peak volumes
        peak1 = np.max(volumes1) if len(volumes1) > 0 else 1
        peak2 = np.max(volumes2) if len(volumes2) > 0 else 1
        
        # Efficiency is the ratio of secondary to primary peak
        efficiency = min(peak2 / max(peak1, 1), peak1 / max(peak2, 1))
        
        return float(efficiency)
    
    def _calculate_content_adaptation(self, data1: PlatformTrendData, data2: PlatformTrendData) -> float:
        """Calculate content adaptation rate between platforms"""
        
        # Compare hashtags and content types
        hashtag_overlap = len(set(data1.hashtags) & set(data2.hashtags))
        total_hashtags = len(set(data1.hashtags) | set(data2.hashtags))
        
        content_overlap = len(set(data1.content_types) & set(data2.content_types))
        total_content_types = len(set(data1.content_types) | set(data2.content_types))
        
        # Adaptation rate is 1 - similarity
        if total_hashtags > 0 and total_content_types > 0:
            hashtag_similarity = hashtag_overlap / total_hashtags
            content_similarity = content_overlap / total_content_types
            
            adaptation_rate = 1 - ((hashtag_similarity + content_similarity) / 2)
        else:
            adaptation_rate = 0.5  # Default if no data
        
        return adaptation_rate
    
    def _calculate_audience_overlap(self, data1: PlatformTrendData, data2: PlatformTrendData) -> float:
        """Calculate audience overlap between platforms"""
        
        # Use geographic distribution as proxy for audience overlap
        return self._calculate_geographic_correlation(data1.geographic_data, data2.geographic_data)
    
    def _calculate_geographic_correlation(self, geo1: Dict[str, float], geo2: Dict[str, float]) -> float:
        """Calculate correlation between geographic distributions"""
        
        common_regions = set(geo1.keys()) & set(geo2.keys())
        
        if len(common_regions) < 2:
            return 0.0
        
        values1 = [geo1[region] for region in common_regions]
        values2 = [geo2[region] for region in common_regions]
        
        return self._calculate_pearson_correlation(values1, values2)
    
    def _determine_emergence_order(self, platform_data_list: List[PlatformTrendData]) -> List[PlatformType]:
        """Determine the order in which trends emerged on platforms"""
        
        emergence_times = []
        
        for data in platform_data_list:
            # Find first significant increase in volume
            threshold = np.mean(data.volumes[:7]) * 2  # 2x baseline
            
            emergence_idx = None
            for i, volume in enumerate(data.volumes):
                if volume > threshold:
                    emergence_idx = i
                    break
            
            if emergence_idx is not None:
                emergence_times.append((data.platform, data.timestamps[emergence_idx]))
            else:
                emergence_times.append((data.platform, data.timestamps[-1]))  # Default to end
        
        # Sort by emergence time
        emergence_times.sort(key=lambda x: x[1])
        
        return [platform for platform, _ in emergence_times]
    
    def _calculate_peak_offsets(
        self, 
        aligned_data1: Dict[str, List[float]], 
        aligned_data2: Dict[str, List[float]]
    ) -> float:
        """Calculate offset between peak performance days"""
        
        volumes1 = aligned_data1['volumes']
        volumes2 = aligned_data2['volumes']
        
        peak_idx1 = np.argmax(volumes1) if volumes1 else 0
        peak_idx2 = np.argmax(volumes2) if volumes2 else 0
        
        return float(abs(peak_idx1 - peak_idx2))
    
    def _calculate_lifecycle_correlation(
        self, 
        aligned_data1: Dict[str, List[float]], 
        aligned_data2: Dict[str, List[float]]
    ) -> float:
        """Calculate correlation between trend lifecycle curves"""
        
        # Normalize both series to compare shapes
        volumes1 = np.array(aligned_data1['volumes'])
        volumes2 = np.array(aligned_data2['volumes'])
        
        if len(volumes1) == 0 or len(volumes2) == 0:
            return 0.0
        
        # Normalize to 0-1 range
        if np.max(volumes1) > 0:
            volumes1 = volumes1 / np.max(volumes1)
        if np.max(volumes2) > 0:
            volumes2 = volumes2 / np.max(volumes2)
        
        return self._calculate_pearson_correlation(volumes1.tolist(), volumes2.tolist())
    
    def _calculate_prediction_accuracy(
        self, 
        aligned_data1: Dict[str, List[float]], 
        aligned_data2: Dict[str, List[float]]
    ) -> float:
        """Calculate how well one platform predicts another"""
        
        volumes1 = np.array(aligned_data1['volumes'])
        volumes2 = np.array(aligned_data2['volumes'])
        
        if len(volumes1) < 5 or len(volumes2) < 5:
            return 0.0
        
        # Use first platform to predict second (simple linear relationship)
        # This is a simplified prediction accuracy measure
        correlation = self._calculate_pearson_correlation(volumes1.tolist(), volumes2.tolist())
        
        # Convert correlation to prediction accuracy (R²)
        return correlation ** 2
    
    def _assess_correlation_data_quality(
        self, 
        aligned_data1: Dict[str, List[float]], 
        aligned_data2: Dict[str, List[float]]
    ) -> float:
        """Assess quality of data used for correlation analysis"""
        
        quality_scores = []
        
        # Data completeness
        total_points = len(aligned_data1['volumes'])
        non_zero_points = sum(1 for v in aligned_data1['volumes'] + aligned_data2['volumes'] if v > 0)
        completeness = non_zero_points / (total_points * 2) if total_points > 0 else 0
        quality_scores.append(completeness * 0.4)
        
        # Data consistency (low variance indicates consistent measurement)
        volumes1 = aligned_data1['volumes']
        volumes2 = aligned_data2['volumes']
        
        if len(volumes1) > 1 and len(volumes2) > 1:
            cv1 = np.std(volumes1) / (np.mean(volumes1) + 1e-6)
            cv2 = np.std(volumes2) / (np.mean(volumes2) + 1e-6)
            consistency = 1 - min(1.0, (cv1 + cv2) / 2)  # Lower CV = higher consistency
            quality_scores.append(consistency * 0.3)
        else:
            quality_scores.append(0.0)
        
        # Sample size adequacy
        size_score = min(1.0, total_points / 20)  # 20+ points = full score
        quality_scores.append(size_score * 0.3)
        
        return sum(quality_scores)
    
    def _calculate_correlation_confidence(
        self,
        pearson_corr: float,
        spearman_corr: float,
        sample_size: int,
        data_quality: float
    ) -> float:
        """Calculate overall confidence in correlation analysis"""
        
        confidence_components = []
        
        # Correlation strength component (40%)
        correlation_strength = (abs(pearson_corr) + abs(spearman_corr)) / 2
        confidence_components.append(correlation_strength * 0.4)
        
        # Sample size component (30%)
        size_confidence = min(1.0, sample_size / 30)
        confidence_components.append(size_confidence * 0.3)
        
        # Data quality component (30%)
        confidence_components.append(data_quality * 0.3)
        
        return sum(confidence_components)
    
    async def identify_spillover_patterns(
        self, 
        trend_categories: List[str] = None
    ) -> List[TrendSpilloverPattern]:
        """Identify common spillover patterns across trend categories"""
        
        if trend_categories is None:
            trend_categories = list(self.platform_data.keys())
        
        logger.info(f"Identifying spillover patterns for {len(trend_categories)} trend categories")
        
        patterns = []
        
        for category in trend_categories:
            if category in self.platform_data:
                pattern = await self._analyze_category_spillover_pattern(category)
                if pattern:
                    patterns.append(pattern)
        
        # Sort patterns by strength and accuracy
        patterns.sort(key=lambda p: p.pattern_strength * p.historical_accuracy, reverse=True)
        
        logger.info(f"Identified {len(patterns)} spillover patterns")
        return patterns
    
    async def _analyze_category_spillover_pattern(self, trend_category: str) -> Optional[TrendSpilloverPattern]:
        """Analyze spillover pattern for a specific trend category"""
        
        trend_data = self.platform_data[trend_category]
        platforms = list(trend_data.keys())
        
        if len(platforms) < 2:
            return None
        
        # Determine typical spillover path by analyzing emergence order
        emergence_order = self._determine_emergence_order(list(trend_data.values()))
        
        # Calculate typical lag times between consecutive platforms
        lag_times = {}
        for i in range(len(emergence_order) - 1):
            from_platform = emergence_order[i]
            to_platform = emergence_order[i + 1]
            
            # Calculate typical lag between these platforms
            avg_lag = self._calculate_typical_lag(
                trend_data[from_platform], trend_data[to_platform]
            )
            lag_times[(from_platform, to_platform)] = avg_lag
        
        # Analyze content transformation rules
        transformation_rules = self._analyze_content_transformations(trend_data)
        
        # Calculate success probabilities for each platform
        success_probabilities = self._calculate_platform_success_probabilities(trend_data)
        
        # Determine optimal timing windows
        optimal_timing = self._determine_optimal_timing_windows(trend_data)
        
        # Calculate pattern strength and historical accuracy
        pattern_strength = self._calculate_pattern_strength(emergence_order, lag_times)
        historical_accuracy = self._calculate_historical_accuracy(emergence_order, trend_data)
        
        pattern_id = f"pattern_{trend_category}_{int(datetime.now().timestamp())}"
        
        return TrendSpilloverPattern(
            pattern_id=pattern_id,
            trend_category=trend_category,
            spillover_path=emergence_order,
            typical_lag_times=lag_times,
            content_transformation_rules=transformation_rules,
            success_probability=success_probabilities,
            optimal_timing_windows=optimal_timing,
            pattern_strength=pattern_strength,
            historical_accuracy=historical_accuracy,
            sample_size=len(trend_data)
        )
    
    def _calculate_typical_lag(self, data1: PlatformTrendData, data2: PlatformTrendData) -> float:
        """Calculate typical lag time between platform trend emergence"""
        
        # Find emergence points for both platforms
        def find_emergence_point(data):
            baseline = np.mean(data.volumes[:7]) if len(data.volumes) >= 7 else np.mean(data.volumes)
            threshold = baseline * 2
            
            for i, volume in enumerate(data.volumes):
                if volume > threshold:
                    return i
            return len(data.volumes) // 2  # Default to middle if no clear emergence
        
        emergence1 = find_emergence_point(data1)
        emergence2 = find_emergence_point(data2)
        
        # Convert index difference to days
        if len(data1.timestamps) > emergence1 and len(data2.timestamps) > emergence2:
            time1 = data1.timestamps[emergence1]
            time2 = data2.timestamps[emergence2]
            lag_days = abs((time2 - time1).days)
            return float(lag_days)
        
        return 0.0
    
    def _analyze_content_transformations(self, trend_data: Dict[PlatformType, PlatformTrendData]) -> Dict[str, Any]:
        """Analyze how content transforms across platforms"""
        
        transformations = {
            'hashtag_evolution': {},
            'content_format_changes': {},
            'adaptation_patterns': []
        }
        
        platforms = list(trend_data.keys())
        
        # Analyze hashtag evolution
        for i in range(len(platforms) - 1):
            platform1 = platforms[i]
            platform2 = platforms[i + 1]
            
            data1 = trend_data[platform1]
            data2 = trend_data[platform2]
            
            # Hashtag overlap analysis
            common_hashtags = set(data1.hashtags) & set(data2.hashtags)
            unique_to_platform2 = set(data2.hashtags) - set(data1.hashtags)
            
            transformations['hashtag_evolution'][f"{platform1.value}_to_{platform2.value}"] = {
                'preserved_hashtags': list(common_hashtags),
                'new_hashtags': list(unique_to_platform2),
                'adaptation_rate': len(unique_to_platform2) / max(len(data2.hashtags), 1)
            }
            
            # Content format analysis
            content_overlap = set(data1.content_types) & set(data2.content_types)
            transformations['content_format_changes'][f"{platform1.value}_to_{platform2.value}"] = {
                'preserved_formats': list(content_overlap),
                'platform_specific_formats': list(set(data2.content_types) - content_overlap),
                'format_adaptation_rate': 1 - len(content_overlap) / max(len(set(data1.content_types) | set(data2.content_types)), 1)
            }
        
        return transformations
    
    def _calculate_platform_success_probabilities(
        self, 
        trend_data: Dict[PlatformType, PlatformTrendData]
    ) -> Dict[PlatformType, float]:
        """Calculate success probability for each platform"""
        
        success_probabilities = {}
        
        for platform, data in trend_data.items():
            # Success based on peak volume and sustained engagement
            peak_volume = max(data.volumes) if data.volumes else 0
            avg_engagement = np.mean(data.engagement_rates) if data.engagement_rates else 0
            
            # Normalize success metrics
            volume_score = min(1.0, peak_volume / 20000)  # Normalize to reasonable range
            engagement_score = min(1.0, avg_engagement / 0.1)  # Normalize engagement
            
            # Combined success probability
            success_prob = (volume_score * 0.6 + engagement_score * 0.4)
            success_probabilities[platform] = success_prob
        
        return success_probabilities
    
    def _determine_optimal_timing_windows(
        self, 
        trend_data: Dict[PlatformType, PlatformTrendData]
    ) -> Dict[PlatformType, Tuple[int, int]]:
        """Determine optimal posting time windows for each platform"""
        
        optimal_windows = {}
        
        # Default windows based on typical platform usage patterns
        default_windows = {
            PlatformType.TIKTOK: (16, 20),      # 4-8 PM
            PlatformType.INSTAGRAM: (17, 21),    # 5-9 PM  
            PlatformType.YOUTUBE: (19, 22),      # 7-10 PM
            PlatformType.TWITTER: (12, 15)       # 12-3 PM
        }
        
        for platform, data in trend_data.items():
            # Use default window for now (could be enhanced with actual engagement time analysis)
            optimal_windows[platform] = default_windows.get(platform, (16, 20))
        
        return optimal_windows
    
    def _calculate_pattern_strength(
        self, 
        emergence_order: List[PlatformType], 
        lag_times: Dict[Tuple[PlatformType, PlatformType], float]
    ) -> float:
        """Calculate strength of spillover pattern"""
        
        strength_components = []
        
        # Consistency of emergence order (40%)
        order_consistency = 1.0  # Simplified - assume consistent for mock data
        strength_components.append(order_consistency * 0.4)
        
        # Lag time consistency (30%)
        if lag_times:
            lag_values = list(lag_times.values())
            lag_cv = np.std(lag_values) / (np.mean(lag_values) + 1e-6)
            lag_consistency = max(0.0, 1.0 - lag_cv)
            strength_components.append(lag_consistency * 0.3)
        else:
            strength_components.append(0.0)
        
        # Platform coverage (30%)
        coverage = len(emergence_order) / 4  # Assuming 4 main platforms
        strength_components.append(min(1.0, coverage) * 0.3)
        
        return sum(strength_components)
    
    def _calculate_historical_accuracy(
        self, 
        emergence_order: List[PlatformType], 
        trend_data: Dict[PlatformType, PlatformTrendData]
    ) -> float:
        """Calculate historical accuracy of pattern prediction"""
        
        # Simplified accuracy calculation
        # In practice, would compare predicted vs actual emergence patterns
        
        # For mock data, calculate based on data consistency
        accuracy_scores = []
        
        for platform in emergence_order:
            if platform in trend_data:
                data = trend_data[platform]
                
                # Data consistency as proxy for predictability
                if len(data.volumes) > 5:
                    volume_cv = np.std(data.volumes[-10:]) / (np.mean(data.volumes[-10:]) + 1e-6)
                    consistency = max(0.0, 1.0 - volume_cv)
                    accuracy_scores.append(consistency)
        
        return np.mean(accuracy_scores) if accuracy_scores else 0.7  # Default accuracy
    
    async def get_correlation_summary(
        self, 
        trend_id: str = None
    ) -> Dict[str, Any]:
        """Get summary of cross-platform correlations"""
        
        summary = {
            'total_trends_analyzed': len(self.platform_data),
            'platforms_monitored': len(self.config['supported_platforms']),
            'correlations_found': len(self.correlation_cache),
            'average_correlation_strength': 0.0,
            'strongest_correlations': [],
            'spillover_patterns_identified': len(self.spillover_patterns),
            'analysis_timestamp': datetime.now().isoformat()
        }
        
        if trend_id and trend_id in self.platform_data:
            # Specific trend analysis
            correlations = await self.analyze_cross_platform_correlations(trend_id)
            
            summary.update({
                'trend_specific_analysis': trend_id,
                'platforms_with_data': len(self.platform_data[trend_id]),
                'correlations_for_trend': len(correlations),
                'trend_correlations': [
                    {
                        'platforms': f"{c.primary_platform.value} ↔ {c.secondary_platform.value}",
                        'pearson_correlation': c.pearson_correlation,
                        'correlation_type': c.correlation_type.value,
                        'confidence': c.confidence_score,
                        'time_lag_days': c.time_lag_days
                    }
                    for c in correlations[:5]  # Top 5
                ]
            })
        else:
            # Overall statistics
            if self.correlation_cache:
                correlations = list(self.correlation_cache.values())
                avg_correlation = np.mean([abs(c.pearson_correlation) for c in correlations])
                summary['average_correlation_strength'] = avg_correlation
                
                # Top correlations
                top_correlations = sorted(
                    correlations, 
                    key=lambda c: abs(c.pearson_correlation), 
                    reverse=True
                )[:5]
                
                summary['strongest_correlations'] = [
                    {
                        'trend_id': c.trend_id,
                        'platforms': f"{c.primary_platform.value} ↔ {c.secondary_platform.value}",
                        'correlation': c.pearson_correlation,
                        'type': c.correlation_type.value
                    }
                    for c in top_correlations
                ]
        
        return summary
    
    def get_analyzer_status(self) -> Dict[str, Any]:
        """Get analyzer system status"""
        return {
            'analyzer_version': '1.0',
            'platforms_supported': len(self.config['supported_platforms']),
            'trends_tracked': len(self.platform_data),
            'correlations_cached': len(self.correlation_cache),
            'spillover_patterns': len(self.spillover_patterns),
            'correlation_threshold': self.config['correlation_threshold'],
            'analysis_window_days': self.config['analysis_window_days'],
            'mock_data_available': True,
            'last_analysis': datetime.now().isoformat()
        }


# Global analyzer instance
cross_platform_analyzer = CrossPlatformAnalyzer()


# Convenience functions for external integration
async def analyze_cross_platform_correlations(trend_id: str) -> List[CrossPlatformCorrelation]:
    """Analyze cross-platform correlations for a trend"""
    return await cross_platform_analyzer.analyze_cross_platform_correlations(trend_id)


async def identify_spillover_patterns() -> List[TrendSpilloverPattern]:
    """Identify trend spillover patterns"""
    return await cross_platform_analyzer.identify_spillover_patterns()


async def get_cross_platform_summary(trend_id: str = None) -> Dict[str, Any]:
    """Get cross-platform analysis summary"""
    return await cross_platform_analyzer.get_correlation_summary(trend_id)


def get_cross_platform_status() -> Dict[str, Any]:
    """Get cross-platform analyzer status"""
    return cross_platform_analyzer.get_analyzer_status()


# Orchestration Integration Wrapper
class CrossPlatformAnalyzerIntelligence:
    """Integration wrapper for Cross-Platform Analyzer system"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.analyzer = CrossPlatformAnalyzer(config)
        self.name = "Cross-Platform Analyzer"
        self.version = "1.0.0"
        self.system_id = 39  # AI System #39 in the 52-system architecture
        
    async def analyze(self, trend_id: str, context: Dict = None) -> Dict:
        """
        Analyze cross-platform correlations for orchestration
        
        Args:
            trend_id: Trend ID to analyze
            context: Optional context information
            
        Returns:
            Dict containing cross-platform analysis results
        """
        try:
            context = context or {}
            
            # Analyze cross-platform correlations
            correlations = await self.analyzer.analyze_cross_platform_correlations(trend_id)
            
            # Identify spillover patterns
            patterns = await self.analyzer.identify_spillover_patterns([trend_id])
            
            # Get summary
            summary = await self.analyzer.get_correlation_summary(trend_id)
            
            # Convert to serializable format for orchestration
            results = {
                'success': True,
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time(),
                'trend_id': trend_id,
                'correlations': [asdict(corr) for corr in correlations],
                'spillover_patterns': [asdict(pattern) for pattern in patterns],
                'summary': summary,
                'context': context
            }
            
            return results
            
        except Exception as e:
            logger.error(f"Cross-platform analysis failed for {trend_id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time()
            }
    
    def get_analyzer_status(self) -> Dict[str, Any]:
        """Get analyzer status"""
        return self.analyzer.get_analyzer_status()