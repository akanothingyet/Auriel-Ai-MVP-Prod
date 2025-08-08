"""
Data normalization algorithms for feedback processing.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
from collections import defaultdict
import logging

from ..storage.database import get_session
from ..storage.schema import PerformanceMetric, AggregatedMetrics
from ..core.validation import validate_platform, validate_metric_type

logger = logging.getLogger(__name__)


class MetricNormalizer:
    """Normalizes performance metrics across platforms and time periods."""
    
    # Normalization strategies
    NORMALIZATION_METHODS = {
        'min_max': 'Min-Max normalization (0-1 scale)',
        'z_score': 'Z-score standardization',
        'percentile': 'Percentile rank normalization',
        'log_scale': 'Logarithmic scaling',
        'platform_relative': 'Relative to platform averages'
    }
    
    def __init__(self, method: str = 'percentile'):
        """Initialize metric normalizer.
        
        Args:
            method: Normalization method to use
        """
        if method not in self.NORMALIZATION_METHODS:
            raise ValueError(f"Unknown normalization method: {method}")
        
        self.method = method
        self.logger = logging.getLogger(self.__class__.__name__)
        self._statistics_cache = {}
    
    def normalize_metric(
        self,
        value: float,
        metric_type: str,
        platform: str,
        use_historical: bool = True,
        time_window_days: int = 30
    ) -> float:
        """Normalize a single metric value.
        
        Args:
            value: Raw metric value
            metric_type: Type of metric
            platform: Platform name
            use_historical: Whether to use historical data for normalization
            time_window_days: Days of historical data to consider
            
        Returns:
            Normalized value (0-1 scale)
        """
        if value < 0:
            raise ValueError("Cannot normalize negative values")
        
        # Get statistics for normalization
        if use_historical:
            stats = self._get_metric_statistics(
                metric_type, platform, time_window_days
            )
        else:
            # Use predefined ranges
            stats = self._get_default_statistics(metric_type, platform)
        
        # Apply normalization method
        if self.method == 'min_max':
            return self._min_max_normalize(value, stats)
        elif self.method == 'z_score':
            return self._z_score_normalize(value, stats)
        elif self.method == 'percentile':
            return self._percentile_normalize(value, stats)
        elif self.method == 'log_scale':
            return self._log_scale_normalize(value, stats)
        elif self.method == 'platform_relative':
            return self._platform_relative_normalize(value, stats)
    
    def _get_metric_statistics(
        self,
        metric_type: str,
        platform: str,
        time_window_days: int
    ) -> Dict[str, float]:
        """Get historical statistics for a metric."""
        cache_key = f"{platform}:{metric_type}:{time_window_days}"
        
        # Check cache
        if cache_key in self._statistics_cache:
            cache_time, stats = self._statistics_cache[cache_key]
            if datetime.utcnow() - cache_time < timedelta(hours=1):
                return stats
        
        # Calculate statistics from database
        with get_session() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=time_window_days)
            
            values = session.query(PerformanceMetric.value).filter(
                PerformanceMetric.platform == platform,
                PerformanceMetric.metric_type == metric_type,
                PerformanceMetric.recorded_at >= cutoff_date
            ).all()
            
            if not values:
                return self._get_default_statistics(metric_type, platform)
            
            values_array = np.array([v[0] for v in values])
            
            stats = {
                'min': float(np.min(values_array)),
                'max': float(np.max(values_array)),
                'mean': float(np.mean(values_array)),
                'std': float(np.std(values_array)),
                'median': float(np.median(values_array)),
                'p25': float(np.percentile(values_array, 25)),
                'p75': float(np.percentile(values_array, 75)),
                'p95': float(np.percentile(values_array, 95)),
                'count': len(values_array)
            }
            
            # Cache statistics
            self._statistics_cache[cache_key] = (datetime.utcnow(), stats)
            
            return stats
    
    def _get_default_statistics(
        self,
        metric_type: str,
        platform: str
    ) -> Dict[str, float]:
        """Get default statistics for metrics."""
        # Platform-specific defaults
        defaults = {
            'youtube': {
                'views': {'min': 0, 'max': 1000000, 'mean': 10000, 'std': 50000},
                'likes': {'min': 0, 'max': 100000, 'mean': 500, 'std': 2000},
                'comments': {'min': 0, 'max': 10000, 'mean': 50, 'std': 200}
            },
            'tiktok': {
                'views': {'min': 0, 'max': 10000000, 'mean': 100000, 'std': 500000},
                'likes': {'min': 0, 'max': 1000000, 'mean': 5000, 'std': 20000},
                'shares': {'min': 0, 'max': 100000, 'mean': 500, 'std': 2000}
            },
            'instagram': {
                'likes': {'min': 0, 'max': 500000, 'mean': 2000, 'std': 10000},
                'comments': {'min': 0, 'max': 50000, 'mean': 100, 'std': 500},
                'saves': {'min': 0, 'max': 100000, 'mean': 500, 'std': 2000}
            }
        }
        
        # Get platform defaults or use generic
        platform_defaults = defaults.get(platform, {})
        metric_defaults = platform_defaults.get(metric_type, {
            'min': 0, 'max': 100000, 'mean': 1000, 'std': 5000
        })
        
        # Add calculated fields
        metric_defaults['median'] = metric_defaults['mean']
        metric_defaults['p25'] = metric_defaults['mean'] * 0.5
        metric_defaults['p75'] = metric_defaults['mean'] * 1.5
        metric_defaults['p95'] = metric_defaults['mean'] * 3
        metric_defaults['count'] = 1000  # Assumed sample size
        
        return metric_defaults
    
    def _min_max_normalize(self, value: float, stats: Dict[str, float]) -> float:
        """Min-max normalization to 0-1 scale."""
        min_val = stats['min']
        max_val = stats['max']
        
        if max_val == min_val:
            return 0.5
        
        normalized = (value - min_val) / (max_val - min_val)
        return max(0.0, min(1.0, normalized))
    
    def _z_score_normalize(self, value: float, stats: Dict[str, float]) -> float:
        """Z-score normalization, converted to 0-1 scale."""
        mean = stats['mean']
        std = stats['std']
        
        if std == 0:
            return 0.5
        
        z_score = (value - mean) / std
        
        # Convert to 0-1 scale using sigmoid function
        import math
        normalized = 1 / (1 + math.exp(-z_score / 2))
        return normalized
    
    def _percentile_normalize(self, value: float, stats: Dict[str, float]) -> float:
        """Percentile rank normalization."""
        if value <= stats['min']:
            return 0.0
        if value >= stats['max']:
            return 1.0
        
        # Estimate percentile using available statistics
        if value < stats['p25']:
            return 0.25 * (value - stats['min']) / (stats['p25'] - stats['min'])
        elif value < stats['median']:
            return 0.25 + 0.25 * (value - stats['p25']) / (stats['median'] - stats['p25'])
        elif value < stats['p75']:
            return 0.5 + 0.25 * (value - stats['median']) / (stats['p75'] - stats['median'])
        elif value < stats['p95']:
            return 0.75 + 0.2 * (value - stats['p75']) / (stats['p95'] - stats['p75'])
        else:
            return 0.95 + 0.05 * (value - stats['p95']) / (stats['max'] - stats['p95'])
    
    def _log_scale_normalize(self, value: float, stats: Dict[str, float]) -> float:
        """Logarithmic scaling normalization."""
        import math
        
        # Add 1 to handle zero values
        log_value = math.log10(value + 1)
        log_max = math.log10(stats['max'] + 1)
        
        if log_max == 0:
            return 0.0
        
        normalized = log_value / log_max
        return max(0.0, min(1.0, normalized))
    
    def _platform_relative_normalize(
        self,
        value: float,
        stats: Dict[str, float]
    ) -> float:
        """Normalize relative to platform average."""
        mean = stats['mean']
        
        if mean == 0:
            return 0.5
        
        # Calculate ratio to mean
        ratio = value / mean
        
        # Convert to 0-1 scale with mean at 0.5
        if ratio <= 1:
            normalized = 0.5 * ratio
        else:
            # Use logarithmic scaling for values above mean
            import math
            normalized = 0.5 + 0.5 * (1 - 1 / (1 + math.log10(ratio)))
        
        return max(0.0, min(1.0, normalized))
    
    def normalize_batch(
        self,
        metrics: List[Tuple[float, str, str]],
        use_historical: bool = True,
        time_window_days: int = 30
    ) -> List[float]:
        """Normalize a batch of metrics efficiently.
        
        Args:
            metrics: List of (value, metric_type, platform) tuples
            use_historical: Whether to use historical data
            time_window_days: Days of historical data
            
        Returns:
            List of normalized values
        """
        # Group by metric type and platform for efficient processing
        grouped = defaultdict(list)
        for i, (value, metric_type, platform) in enumerate(metrics):
            grouped[(metric_type, platform)].append((i, value))
        
        # Normalize each group
        results = [0.0] * len(metrics)
        
        for (metric_type, platform), indices_values in grouped.items():
            # Get statistics once for the group
            if use_historical:
                stats = self._get_metric_statistics(
                    metric_type, platform, time_window_days
                )
            else:
                stats = self._get_default_statistics(metric_type, platform)
            
            # Normalize all values in the group
            for idx, value in indices_values:
                results[idx] = self.normalize_metric(
                    value, metric_type, platform, False, 0
                )
        
        return results
    
    def update_normalized_values(
        self,
        platform: Optional[str] = None,
        metric_type: Optional[str] = None,
        batch_size: int = 1000
    ) -> Dict[str, int]:
        """Update normalized values in database.
        
        Args:
            platform: Optional platform filter
            metric_type: Optional metric type filter
            batch_size: Number of records to process at once
            
        Returns:
            Dictionary with update statistics
        """
        updated = 0
        failed = 0
        
        with get_session() as session:
            query = session.query(PerformanceMetric).filter(
                PerformanceMetric.is_normalized == True
            )
            
            if platform:
                query = query.filter(PerformanceMetric.platform == platform)
            if metric_type:
                query = query.filter(PerformanceMetric.metric_type == metric_type)
            
            # Process in batches
            offset = 0
            while True:
                batch = query.offset(offset).limit(batch_size).all()
                if not batch:
                    break
                
                for metric in batch:
                    try:
                        normalized = self.normalize_metric(
                            metric.value,
                            metric.metric_type,
                            metric.platform
                        )
                        metric.normalized_value = normalized
                        updated += 1
                    except Exception as e:
                        self.logger.warning(
                            f"Failed to normalize metric {metric.id}: {e}"
                        )
                        failed += 1
                
                session.commit()
                offset += batch_size
                
                self.logger.info(f"Normalized {updated} metrics so far...")
        
        self.logger.info(f"Normalization complete: {updated} updated, {failed} failed")
        
        return {'updated': updated, 'failed': failed}