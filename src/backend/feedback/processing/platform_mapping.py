"""
Platform metric mapping system for standardizing metrics across platforms.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import logging

from ..storage.database import get_session
from ..storage.schema import PlatformMapping, PerformanceMetric
from ..core.validation import validate_platform, validate_metric_type

logger = logging.getLogger(__name__)


class PlatformMetricMapper:
    """Maps platform-specific metrics to standardized metrics."""
    
    # Default platform mappings
    DEFAULT_MAPPINGS = {
        'youtube': {
            'views': ('views', 1.0, 1.0),
            'likes': ('likes', 1.0, 0.8),
            'dislikes': ('dislikes', 1.0, 0.2),
            'comments': ('comments', 1.0, 0.6),
            'shares': ('shares', 1.0, 0.9),
            'watch_time': ('watch_time', 1.0, 0.7),
            'average_view_duration': ('watch_time', 1.0, 0.7),
            'subscribers_gained': ('follower_growth', 1.0, 0.5)
        },
        'tiktok': {
            'views': ('views', 1.0, 1.0),
            'likes': ('likes', 1.0, 0.8),
            'comments': ('comments', 1.0, 0.6),
            'shares': ('shares', 1.0, 0.9),
            'play_count': ('views', 1.0, 1.0),
            'completion_rate': ('completion_rate', 1.0, 0.8),
            'followers_gained': ('follower_growth', 1.0, 0.5)
        },
        'instagram': {
            'impressions': ('impressions', 1.0, 0.7),
            'reach': ('reach', 1.0, 0.8),
            'likes': ('likes', 1.0, 0.8),
            'comments': ('comments', 1.0, 0.6),
            'shares': ('shares', 1.0, 0.9),
            'saves': ('saves', 1.0, 0.7),
            'profile_visits': ('profile_visits', 1.0, 0.4),
            'followers_gained': ('follower_growth', 1.0, 0.5)
        },
        'twitter': {
            'impressions': ('impressions', 1.0, 0.7),
            'engagements': ('engagement_rate', 1.0, 0.9),
            'retweets': ('shares', 1.0, 0.9),
            'likes': ('likes', 1.0, 0.8),
            'replies': ('comments', 1.0, 0.6),
            'profile_clicks': ('profile_visits', 1.0, 0.4),
            'followers_gained': ('follower_growth', 1.0, 0.5)
        },
        'facebook': {
            'reach': ('reach', 1.0, 0.8),
            'impressions': ('impressions', 1.0, 0.7),
            'likes': ('likes', 1.0, 0.8),
            'comments': ('comments', 1.0, 0.6),
            'shares': ('shares', 1.0, 0.9),
            'video_views': ('views', 1.0, 1.0),
            'engagement': ('engagement_rate', 1.0, 0.9),
            'page_likes': ('follower_growth', 1.0, 0.5)
        }
    }
    
    # Standard metric categories
    STANDARD_METRICS = {
        'engagement': ['likes', 'comments', 'shares', 'saves', 'engagement_rate'],
        'reach': ['views', 'impressions', 'reach'],
        'retention': ['watch_time', 'completion_rate'],
        'growth': ['follower_growth', 'profile_visits'],
        'conversion': ['click_through_rate', 'conversion_rate']
    }
    
    def __init__(self):
        """Initialize the platform metric mapper."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self._ensure_default_mappings()
    
    def _ensure_default_mappings(self):
        """Ensure default mappings exist in database."""
        with get_session() as session:
            for platform, mappings in self.DEFAULT_MAPPINGS.items():
                for platform_metric, (standard_metric, factor, weight) in mappings.items():
                    existing = session.query(PlatformMapping).filter_by(
                        platform=platform,
                        platform_metric=platform_metric
                    ).first()
                    
                    if not existing:
                        mapping = PlatformMapping(
                            platform=platform,
                            platform_metric=platform_metric,
                            standard_metric=standard_metric,
                            conversion_factor=factor,
                            weight=weight
                        )
                        session.add(mapping)
            
            session.commit()
    
    def map_metric(
        self,
        platform: str,
        platform_metric: str,
        value: float
    ) -> Tuple[str, float, float]:
        """Map a platform-specific metric to standard metric.
        
        Args:
            platform: Platform name
            platform_metric: Platform-specific metric name
            value: Metric value
            
        Returns:
            Tuple of (standard_metric, converted_value, weight)
        """
        validate_platform(platform)
        platform = platform.lower()
        platform_metric = platform_metric.lower()
        
        with get_session() as session:
            mapping = session.query(PlatformMapping).filter_by(
                platform=platform,
                platform_metric=platform_metric
            ).first()
            
            if not mapping:
                # Return as custom metric if no mapping found
                self.logger.warning(
                    f"No mapping found for {platform}:{platform_metric}, "
                    f"treating as custom metric"
                )
                return f"custom_{platform_metric}", value, 0.5
            
            converted_value = value * mapping.conversion_factor
            return mapping.standard_metric, converted_value, mapping.weight
    
    def standardize_metrics(
        self,
        platform: str,
        raw_metrics: Dict[str, float]
    ) -> Dict[str, Any]:
        """Standardize a set of platform metrics.
        
        Args:
            platform: Platform name
            raw_metrics: Dictionary of platform-specific metrics
            
        Returns:
            Dictionary with standardized metrics and metadata
        """
        validate_platform(platform)
        
        standardized = {}
        weights = {}
        unmapped = []
        
        for metric_name, value in raw_metrics.items():
            standard_metric, converted_value, weight = self.map_metric(
                platform, metric_name, value
            )
            
            if standard_metric.startswith('custom_'):
                unmapped.append(metric_name)
            
            standardized[standard_metric] = converted_value
            weights[standard_metric] = weight
        
        # Calculate weighted engagement score
        engagement_score = self._calculate_engagement_score(standardized, weights)
        
        return {
            'platform': platform,
            'standardized_metrics': standardized,
            'weights': weights,
            'engagement_score': engagement_score,
            'unmapped_metrics': unmapped,
            'timestamp': datetime.utcnow()
        }
    
    def _calculate_engagement_score(
        self,
        metrics: Dict[str, float],
        weights: Dict[str, float]
    ) -> float:
        """Calculate weighted engagement score."""
        total_weighted = 0
        total_weight = 0
        
        for metric, value in metrics.items():
            weight = weights.get(metric, 0.5)
            
            # Normalize common metrics to 0-1 scale
            normalized_value = self._normalize_metric(metric, value)
            
            total_weighted += normalized_value * weight
            total_weight += weight
        
        if total_weight == 0:
            return 0.0
        
        return round(total_weighted / total_weight, 3)
    
    def _normalize_metric(self, metric: str, value: float) -> float:
        """Normalize metric value to 0-1 scale."""
        # This is simplified - in production, use historical data for normalization
        normalization_ranges = {
            'views': (0, 1000000),
            'likes': (0, 100000),
            'comments': (0, 10000),
            'shares': (0, 50000),
            'engagement_rate': (0, 0.2),  # Already a rate
            'completion_rate': (0, 1.0),   # Already a rate
            'follower_growth': (0, 10000)
        }
        
        if metric in normalization_ranges:
            min_val, max_val = normalization_ranges[metric]
            normalized = (value - min_val) / (max_val - min_val)
            return max(0.0, min(1.0, normalized))
        
        # For unknown metrics, use log scale
        import math
        if value <= 0:
            return 0.0
        return min(1.0, math.log10(value + 1) / 6)  # Assumes 10^6 as max
    
    def add_custom_mapping(
        self,
        platform: str,
        platform_metric: str,
        standard_metric: str,
        conversion_factor: float = 1.0,
        weight: float = 0.5
    ) -> None:
        """Add a custom platform mapping.
        
        Args:
            platform: Platform name
            platform_metric: Platform-specific metric name
            standard_metric: Standard metric to map to
            conversion_factor: Factor to convert values
            weight: Importance weight (0-1)
        """
        validate_platform(platform)
        
        with get_session() as session:
            # Check if mapping already exists
            existing = session.query(PlatformMapping).filter_by(
                platform=platform.lower(),
                platform_metric=platform_metric.lower()
            ).first()
            
            if existing:
                # Update existing mapping
                existing.standard_metric = standard_metric
                existing.conversion_factor = conversion_factor
                existing.weight = weight
            else:
                # Create new mapping
                mapping = PlatformMapping(
                    platform=platform.lower(),
                    platform_metric=platform_metric.lower(),
                    standard_metric=standard_metric,
                    conversion_factor=conversion_factor,
                    weight=weight
                )
                session.add(mapping)
            
            session.commit()
            self.logger.info(
                f"Added mapping: {platform}:{platform_metric} -> {standard_metric}"
            )
    
    def get_platform_mappings(self, platform: str) -> List[Dict[str, Any]]:
        """Get all mappings for a platform.
        
        Args:
            platform: Platform name
            
        Returns:
            List of mapping dictionaries
        """
        validate_platform(platform)
        
        with get_session() as session:
            mappings = session.query(PlatformMapping).filter_by(
                platform=platform.lower()
            ).all()
            
            return [
                {
                    'platform_metric': m.platform_metric,
                    'standard_metric': m.standard_metric,
                    'conversion_factor': m.conversion_factor,
                    'weight': m.weight
                }
                for m in mappings
            ]
    
    def get_standard_metrics(self) -> Dict[str, List[str]]:
        """Get all standard metric categories."""
        return self.STANDARD_METRICS.copy()