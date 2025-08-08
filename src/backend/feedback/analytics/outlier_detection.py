"""
Outlier detection algorithms for anomalous feedback identification.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
from scipy import stats
from collections import defaultdict
import logging

from ..storage.database import get_session
from ..storage.schema import PerformanceMetric, VideoClip
from ..processing.normalization import MetricNormalizer

logger = logging.getLogger(__name__)


class OutlierDetector:
    """Detects outliers in performance metrics and feedback."""
    
    # Outlier detection methods
    DETECTION_METHODS = {
        'iqr': 'Interquartile Range method',
        'zscore': 'Z-score method',
        'isolation_forest': 'Isolation Forest algorithm',
        'local_outlier_factor': 'Local Outlier Factor',
        'dbscan': 'DBSCAN clustering'
    }
    
    def __init__(self, method: str = 'iqr', threshold: float = 1.5):
        """Initialize outlier detector.
        
        Args:
            method: Detection method to use
            threshold: Threshold for outlier detection
        """
        if method not in self.DETECTION_METHODS:
            raise ValueError(f"Unknown detection method: {method}")
        
        self.method = method
        self.threshold = threshold
        self.logger = logging.getLogger(self.__class__.__name__)
        self.normalizer = MetricNormalizer()
    
    def detect_outliers(
        self,
        values: List[float],
        context: Optional[Dict[str, Any]] = None
    ) -> List[bool]:
        """Detect outliers in a list of values.
        
        Args:
            values: List of values to analyze
            context: Optional context (platform, metric_type, etc.)
            
        Returns:
            List of boolean values indicating outliers
        """
        if len(values) < 3:
            return [False] * len(values)
        
        values_array = np.array(values)
        
        if self.method == 'iqr':
            return self._detect_iqr(values_array)
        elif self.method == 'zscore':
            return self._detect_zscore(values_array)
        elif self.method == 'isolation_forest':
            return self._detect_isolation_forest(values_array, context)
        elif self.method == 'local_outlier_factor':
            return self._detect_lof(values_array, context)
        elif self.method == 'dbscan':
            return self._detect_dbscan(values_array, context)
    
    def _detect_iqr(self, values: np.ndarray) -> List[bool]:
        """Detect outliers using Interquartile Range method."""
        q1 = np.percentile(values, 25)
        q3 = np.percentile(values, 75)
        iqr = q3 - q1
        
        lower_bound = q1 - (self.threshold * iqr)
        upper_bound = q3 + (self.threshold * iqr)
        
        outliers = (values < lower_bound) | (values > upper_bound)
        return outliers.tolist()
    
    def _detect_zscore(self, values: np.ndarray) -> List[bool]:
        """Detect outliers using Z-score method."""
        z_scores = np.abs(stats.zscore(values))
        outliers = z_scores > self.threshold
        return outliers.tolist()
    
    def _detect_isolation_forest(
        self,
        values: np.ndarray,
        context: Optional[Dict[str, Any]]
    ) -> List[bool]:
        """Detect outliers using Isolation Forest."""
        try:
            from sklearn.ensemble import IsolationForest
            
            # Reshape for sklearn
            X = values.reshape(-1, 1)
            
            # Add context features if available
            if context and 'features' in context:
                features = np.array(context['features'])
                X = np.hstack([X, features])
            
            # Train isolation forest
            clf = IsolationForest(
                contamination=0.1,  # Expected proportion of outliers
                random_state=42
            )
            predictions = clf.fit_predict(X)
            
            # -1 indicates outlier
            outliers = predictions == -1
            return outliers.tolist()
            
        except ImportError:
            self.logger.warning("sklearn not available, falling back to IQR method")
            return self._detect_iqr(values)
    
    def _detect_lof(
        self,
        values: np.ndarray,
        context: Optional[Dict[str, Any]]
    ) -> List[bool]:
        """Detect outliers using Local Outlier Factor."""
        try:
            from sklearn.neighbors import LocalOutlierFactor
            
            # Reshape for sklearn
            X = values.reshape(-1, 1)
            
            # Add context features if available
            if context and 'features' in context:
                features = np.array(context['features'])
                X = np.hstack([X, features])
            
            # Train LOF
            clf = LocalOutlierFactor(n_neighbors=20, contamination=0.1)
            predictions = clf.fit_predict(X)
            
            # -1 indicates outlier
            outliers = predictions == -1
            return outliers.tolist()
            
        except ImportError:
            self.logger.warning("sklearn not available, falling back to Z-score method")
            return self._detect_zscore(values)
    
    def _detect_dbscan(
        self,
        values: np.ndarray,
        context: Optional[Dict[str, Any]]
    ) -> List[bool]:
        """Detect outliers using DBSCAN clustering."""
        try:
            from sklearn.cluster import DBSCAN
            from sklearn.preprocessing import StandardScaler
            
            # Reshape and scale
            X = values.reshape(-1, 1)
            X = StandardScaler().fit_transform(X)
            
            # Add context features if available
            if context and 'features' in context:
                features = np.array(context['features'])
                features = StandardScaler().fit_transform(features)
                X = np.hstack([X, features])
            
            # Train DBSCAN
            clustering = DBSCAN(eps=0.5, min_samples=5)
            labels = clustering.fit_predict(X)
            
            # -1 label indicates outlier (noise point)
            outliers = labels == -1
            return outliers.tolist()
            
        except ImportError:
            self.logger.warning("sklearn not available, falling back to IQR method")
            return self._detect_iqr(values)
    
    def analyze_metric_outliers(
        self,
        platform: str,
        metric_type: str,
        time_window_days: int = 30,
        min_samples: int = 100
    ) -> Dict[str, Any]:
        """Analyze outliers for a specific metric.
        
        Args:
            platform: Platform name
            metric_type: Metric type
            time_window_days: Days of data to analyze
            min_samples: Minimum samples required
            
        Returns:
            Analysis results
        """
        with get_session() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=time_window_days)
            
            # Get metric values
            metrics = session.query(
                PerformanceMetric.id,
                PerformanceMetric.value,
                PerformanceMetric.video_clip_id,
                PerformanceMetric.recorded_at
            ).filter(
                PerformanceMetric.platform == platform,
                PerformanceMetric.metric_type == metric_type,
                PerformanceMetric.recorded_at >= cutoff_date
            ).all()
            
            if len(metrics) < min_samples:
                return {
                    'status': 'insufficient_data',
                    'samples': len(metrics),
                    'required': min_samples
                }
            
            # Extract values
            ids = [m[0] for m in metrics]
            values = [m[1] for m in metrics]
            
            # Detect outliers
            outliers = self.detect_outliers(values)
            
            # Analyze outlier patterns
            outlier_indices = [i for i, is_outlier in enumerate(outliers) if is_outlier]
            outlier_metrics = [metrics[i] for i in outlier_indices]
            
            # Group outliers by video clip
            outliers_by_clip = defaultdict(list)
            for metric in outlier_metrics:
                outliers_by_clip[metric[2]].append({
                    'metric_id': metric[0],
                    'value': metric[1],
                    'recorded_at': metric[3]
                })
            
            # Calculate statistics
            values_array = np.array(values)
            outlier_values = values_array[outliers]
            
            return {
                'status': 'success',
                'platform': platform,
                'metric_type': metric_type,
                'total_samples': len(metrics),
                'outlier_count': len(outlier_indices),
                'outlier_percentage': len(outlier_indices) / len(metrics) * 100,
                'statistics': {
                    'mean': float(np.mean(values_array)),
                    'std': float(np.std(values_array)),
                    'median': float(np.median(values_array)),
                    'outlier_mean': float(np.mean(outlier_values)) if len(outlier_values) > 0 else None,
                    'outlier_std': float(np.std(outlier_values)) if len(outlier_values) > 0 else None
                },
                'outliers_by_clip': dict(outliers_by_clip),
                'detection_method': self.method,
                'threshold': self.threshold
            }
    
    def find_anomalous_clips(
        self,
        platform: Optional[str] = None,
        threshold_percentile: float = 95,
        min_metrics: int = 5
    ) -> List[Dict[str, Any]]:
        """Find video clips with anomalous performance patterns.
        
        Args:
            platform: Optional platform filter
            threshold_percentile: Percentile threshold for anomaly
            min_metrics: Minimum metrics required per clip
            
        Returns:
            List of anomalous clips
        """
        with get_session() as session:
            # Build query
            query = session.query(
                PerformanceMetric.video_clip_id,
                PerformanceMetric.platform,
                PerformanceMetric.metric_type,
                PerformanceMetric.value
            )
            
            if platform:
                query = query.filter(PerformanceMetric.platform == platform)
            
            # Get all metrics
            metrics = query.all()
            
            # Group by clip
            clips_data = defaultdict(lambda: defaultdict(list))
            for clip_id, plat, metric_type, value in metrics:
                clips_data[clip_id][(plat, metric_type)].append(value)
            
            # Analyze each clip
            anomalous_clips = []
            
            for clip_id, clip_metrics in clips_data.items():
                total_metrics = sum(len(values) for values in clip_metrics.values())
                
                if total_metrics < min_metrics:
                    continue
                
                # Calculate anomaly score
                anomaly_scores = []
                
                for (plat, metric_type), values in clip_metrics.items():
                    if len(values) > 1:
                        # Check for high variance
                        cv = np.std(values) / np.mean(values) if np.mean(values) > 0 else 0
                        anomaly_scores.append(cv)
                        
                        # Check for outliers within clip
                        outliers = self.detect_outliers(values)
                        outlier_ratio = sum(outliers) / len(outliers)
                        anomaly_scores.append(outlier_ratio * 10)  # Weight outlier ratio
                
                if not anomaly_scores:
                    continue
                
                # Calculate overall anomaly score
                anomaly_score = np.mean(anomaly_scores)
                
                # Determine if anomalous
                if anomaly_score > np.percentile(
                    [np.mean(scores) for scores in [anomaly_scores]], 
                    threshold_percentile
                ):
                    anomalous_clips.append({
                        'video_clip_id': clip_id,
                        'anomaly_score': float(anomaly_score),
                        'metric_count': total_metrics,
                        'platforms': list(set(plat for plat, _ in clip_metrics.keys())),
                        'anomaly_details': {
                            f"{plat}_{metric}": {
                                'values': values,
                                'cv': float(np.std(values) / np.mean(values)) if np.mean(values) > 0 else 0,
                                'outliers': sum(self.detect_outliers(values))
                            }
                            for (plat, metric), values in clip_metrics.items()
                        }
                    })
            
            # Sort by anomaly score
            anomalous_clips.sort(key=lambda x: x['anomaly_score'], reverse=True)
            
            return anomalous_clips
    
    def real_time_outlier_check(
        self,
        video_clip_id: str,
        platform: str,
        metric_type: str,
        value: float,
        lookback_days: int = 7
    ) -> Dict[str, Any]:
        """Check if a new metric value is an outlier.
        
        Args:
            video_clip_id: Video clip ID
            platform: Platform name
            metric_type: Metric type
            value: New metric value
            lookback_days: Days of historical data to consider
            
        Returns:
            Outlier analysis result
        """
        with get_session() as session:
            # Get recent values for this metric type and platform
            cutoff_date = datetime.utcnow() - timedelta(days=lookback_days)
            
            recent_values = session.query(PerformanceMetric.value).filter(
                PerformanceMetric.platform == platform,
                PerformanceMetric.metric_type == metric_type,
                PerformanceMetric.recorded_at >= cutoff_date
            ).all()
            
            if len(recent_values) < 10:
                return {
                    'is_outlier': False,
                    'reason': 'insufficient_historical_data',
                    'samples': len(recent_values)
                }
            
            # Add new value to check
            values = [v[0] for v in recent_values] + [value]
            
            # Detect outliers
            outliers = self.detect_outliers(values)
            is_outlier = outliers[-1]  # Check if new value is outlier
            
            # Calculate deviation
            values_array = np.array(values[:-1])  # Exclude new value
            mean = np.mean(values_array)
            std = np.std(values_array)
            
            if std > 0:
                z_score = (value - mean) / std
            else:
                z_score = 0
            
            return {
                'is_outlier': is_outlier,
                'value': value,
                'historical_mean': float(mean),
                'historical_std': float(std),
                'z_score': float(z_score),
                'percentile': float(stats.percentileofscore(values_array, value)),
                'detection_method': self.method,
                'samples': len(recent_values)
            }