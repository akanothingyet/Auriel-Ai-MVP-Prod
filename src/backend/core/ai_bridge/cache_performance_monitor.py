"""
AI Cache Performance Monitoring and Optimization - Checkpoint 15.4.1
======================================================================

Advanced cache performance monitoring system with real-time metrics collection,
performance analysis, optimization recommendations, and comprehensive reporting.
"""

import asyncio
import logging
import time
import threading
import statistics
from typing import Dict, Any, Optional, List, Callable, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import json
import sqlite3
from pathlib import Path
import psutil
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from io import BytesIO
import base64

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Performance metric types."""
    LATENCY = "latency"
    THROUGHPUT = "throughput"
    HIT_RATE = "hit_rate"
    MEMORY_USAGE = "memory_usage"
    CPU_USAGE = "cpu_usage"
    ERROR_RATE = "error_rate"
    CACHE_EFFICIENCY = "cache_efficiency"


class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class PerformanceMetric:
    """Performance metric data point."""
    metric_type: MetricType
    value: float
    timestamp: datetime
    context: Dict[str, Any] = field(default_factory=dict)
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class PerformanceAlert:
    """Performance alert."""
    alert_id: str
    severity: AlertSeverity
    metric_type: MetricType
    message: str
    threshold_value: float
    actual_value: float
    triggered_at: datetime
    resolved_at: Optional[datetime] = None
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OptimizationRecommendation:
    """Cache optimization recommendation."""
    recommendation_id: str
    title: str
    description: str
    impact_score: float  # 0-10 scale
    effort_score: float  # 0-10 scale (effort required)
    category: str
    priority: str  # LOW, MEDIUM, HIGH, CRITICAL
    created_at: datetime
    metrics_supporting: List[str]
    actions: List[str]
    estimated_benefit: Dict[str, float]


class CachePerformanceMonitor:
    """
    Comprehensive cache performance monitoring system with real-time metrics,
    alerting, optimization recommendations, and detailed reporting.
    """
    
    def __init__(self, 
                 monitoring_db_path: str = "./cache/performance_monitoring.db",
                 collection_interval: int = 30,
                 alert_thresholds: Optional[Dict[str, Dict[str, float]]] = None):
        
        self.monitoring_db_path = Path(monitoring_db_path)
        self.monitoring_db_path.parent.mkdir(parents=True, exist_ok=True)
        self.collection_interval = collection_interval
        
        # Metric storage
        self.metrics_buffer: deque = deque(maxlen=10000)
        self.metrics_lock = threading.RLock()
        
        # Alert management
        self.active_alerts: Dict[str, PerformanceAlert] = {}
        self.alert_history: deque = deque(maxlen=1000)
        self.alert_callbacks: List[Callable] = []
        
        # Performance thresholds
        self.alert_thresholds = alert_thresholds or self._get_default_thresholds()
        
        # Metric aggregations
        self.metric_aggregations: Dict[MetricType, Dict[str, Any]] = defaultdict(lambda: {
            'count': 0,
            'sum': 0.0,
            'min': float('inf'),
            'max': float('-inf'),
            'recent_values': deque(maxlen=100)
        })
        
        # Performance baselines
        self.performance_baselines: Dict[MetricType, Dict[str, float]] = {}
        self.baseline_lock = threading.RLock()
        
        # Optimization recommendations
        self.recommendations: List[OptimizationRecommendation] = []
        self.recommendation_lock = threading.RLock()
        
        # Monitoring state
        self.monitoring_active = False
        self.monitoring_task = None
        
        # Performance analysis
        self.analysis_results: Dict[str, Any] = {}
        self.analysis_lock = threading.RLock()
        
        # Visualization
        self.visualization_enabled = True
        self.plot_cache: Dict[str, str] = {}  # Base64 encoded plots
        
        # Thread pool for analysis
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        # Initialize database
        self._init_monitoring_database()
        
        # Load historical baselines
        self._load_performance_baselines()
    
    def _init_monitoring_database(self):
        """Initialize SQLite database for performance monitoring."""
        try:
            conn = sqlite3.connect(str(self.monitoring_db_path))
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    metric_type TEXT,
                    value REAL,
                    timestamp TEXT,
                    context TEXT,
                    tags TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS performance_alerts (
                    alert_id TEXT PRIMARY KEY,
                    severity TEXT,
                    metric_type TEXT,
                    message TEXT,
                    threshold_value REAL,
                    actual_value REAL,
                    triggered_at TEXT,
                    resolved_at TEXT,
                    context TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS optimization_recommendations (
                    recommendation_id TEXT PRIMARY KEY,
                    title TEXT,
                    description TEXT,
                    impact_score REAL,
                    effort_score REAL,
                    category TEXT,
                    priority TEXT,
                    created_at TEXT,
                    metrics_supporting TEXT,
                    actions TEXT,
                    estimated_benefit TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS performance_baselines (
                    metric_type TEXT PRIMARY KEY,
                    baseline_data TEXT,
                    updated_at TEXT
                )
            ''')
            
            # Create indexes for better query performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON performance_metrics(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_metrics_type ON performance_metrics(metric_type)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_alerts_triggered ON performance_alerts(triggered_at)')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to initialize monitoring database: {e}")
    
    def _get_default_thresholds(self) -> Dict[str, Dict[str, float]]:
        """Get default alert thresholds."""
        return {
            MetricType.LATENCY.value: {
                'warning': 500.0,    # 500ms
                'error': 1000.0,     # 1 second
                'critical': 2000.0   # 2 seconds
            },
            MetricType.HIT_RATE.value: {
                'warning': 80.0,     # 80%
                'error': 70.0,       # 70%
                'critical': 60.0     # 60%
            },
            MetricType.MEMORY_USAGE.value: {
                'warning': 80.0,     # 80%
                'error': 90.0,       # 90%
                'critical': 95.0     # 95%
            },
            MetricType.CPU_USAGE.value: {
                'warning': 70.0,     # 70%
                'error': 85.0,       # 85%
                'critical': 95.0     # 95%
            },
            MetricType.ERROR_RATE.value: {
                'warning': 1.0,      # 1%
                'error': 5.0,        # 5%
                'critical': 10.0     # 10%
            },
            MetricType.CACHE_EFFICIENCY.value: {
                'warning': 70.0,     # 70%
                'error': 60.0,       # 60%
                'critical': 50.0     # 50%
            }
        }
    
    def record_metric(self, 
                     metric_type: MetricType, 
                     value: float,
                     context: Optional[Dict[str, Any]] = None,
                     tags: Optional[Dict[str, str]] = None):
        """Record a performance metric."""
        try:
            metric = PerformanceMetric(
                metric_type=metric_type,
                value=value,
                timestamp=datetime.now(),
                context=context or {},
                tags=tags or {}
            )
            
            with self.metrics_lock:
                self.metrics_buffer.append(metric)
                
                # Update aggregations
                agg = self.metric_aggregations[metric_type]
                agg['count'] += 1
                agg['sum'] += value
                agg['min'] = min(agg['min'], value)
                agg['max'] = max(agg['max'], value)
                agg['recent_values'].append(value)
            
            # Check for alerts
            self._check_alerts(metric)
            
            # Save to database periodically
            if len(self.metrics_buffer) % 100 == 0:
                self._save_metrics_batch()
            
        except Exception as e:
            logger.error(f"Failed to record metric {metric_type.value}: {e}")
    
    def _save_metrics_batch(self):
        """Save batch of metrics to database."""
        try:
            if not self.metrics_buffer:
                return
            
            conn = sqlite3.connect(str(self.monitoring_db_path))
            cursor = conn.cursor()
            
            # Prepare batch insert
            metrics_to_save = []
            with self.metrics_lock:
                # Take last 100 metrics to save
                save_count = min(100, len(self.metrics_buffer))
                for _ in range(save_count):
                    if self.metrics_buffer:
                        metric = self.metrics_buffer.popleft()
                        metrics_to_save.append((
                            metric.metric_type.value,
                            metric.value,
                            metric.timestamp.isoformat(),
                            json.dumps(metric.context),
                            json.dumps(metric.tags)
                        ))
            
            if metrics_to_save:
                cursor.executemany('''
                    INSERT INTO performance_metrics 
                    (metric_type, value, timestamp, context, tags)
                    VALUES (?, ?, ?, ?, ?)
                ''', metrics_to_save)
                
                conn.commit()
            
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to save metrics batch: {e}")
    
    def _check_alerts(self, metric: PerformanceMetric):
        """Check if metric triggers any alerts."""
        try:
            metric_type_str = metric.metric_type.value
            if metric_type_str not in self.alert_thresholds:
                return
            
            thresholds = self.alert_thresholds[metric_type_str]
            value = metric.value
            
            # Determine alert severity
            alert_severity = None
            threshold_value = None
            
            # For hit rate and cache efficiency, lower values are worse
            if metric.metric_type in [MetricType.HIT_RATE, MetricType.CACHE_EFFICIENCY]:
                if value <= thresholds.get('critical', 0):
                    alert_severity = AlertSeverity.CRITICAL
                    threshold_value = thresholds['critical']
                elif value <= thresholds.get('error', 0):
                    alert_severity = AlertSeverity.ERROR
                    threshold_value = thresholds['error']
                elif value <= thresholds.get('warning', 0):
                    alert_severity = AlertSeverity.WARNING
                    threshold_value = thresholds['warning']
            else:
                # For other metrics, higher values are worse
                if value >= thresholds.get('critical', float('inf')):
                    alert_severity = AlertSeverity.CRITICAL
                    threshold_value = thresholds['critical']
                elif value >= thresholds.get('error', float('inf')):
                    alert_severity = AlertSeverity.ERROR
                    threshold_value = thresholds['error']
                elif value >= thresholds.get('warning', float('inf')):
                    alert_severity = AlertSeverity.WARNING
                    threshold_value = thresholds['warning']
            
            if alert_severity:
                alert_id = f"{metric_type_str}_{alert_severity.value}_{int(time.time())}"
                
                # Check if similar alert is already active
                similar_active = any(
                    alert.metric_type == metric.metric_type and 
                    alert.severity == alert_severity and
                    alert.resolved_at is None
                    for alert in self.active_alerts.values()
                )
                
                if not similar_active:
                    alert = PerformanceAlert(
                        alert_id=alert_id,
                        severity=alert_severity,
                        metric_type=metric.metric_type,
                        message=self._generate_alert_message(metric, alert_severity, threshold_value),
                        threshold_value=threshold_value,
                        actual_value=value,
                        triggered_at=datetime.now(),
                        context=metric.context
                    )
                    
                    self.active_alerts[alert_id] = alert
                    self.alert_history.append(alert)
                    
                    # Save alert to database
                    self._save_alert(alert)
                    
                    # Notify callbacks
                    self._notify_alert_callbacks(alert)
                    
                    logger.warning(f"Performance alert triggered: {alert.message}")
        
        except Exception as e:
            logger.error(f"Failed to check alerts for metric: {e}")
    
    def _generate_alert_message(self, 
                               metric: PerformanceMetric, 
                               severity: AlertSeverity, 
                               threshold: float) -> str:
        """Generate alert message."""
        
        metric_name = metric.metric_type.value.replace('_', ' ').title()
        
        if metric.metric_type in [MetricType.HIT_RATE, MetricType.CACHE_EFFICIENCY]:
            return f"{metric_name} has dropped to {metric.value:.2f}% (threshold: {threshold:.2f}%)"
        else:
            if metric.metric_type == MetricType.LATENCY:
                return f"{metric_name} has increased to {metric.value:.2f}ms (threshold: {threshold:.2f}ms)"
            elif metric.metric_type in [MetricType.MEMORY_USAGE, MetricType.CPU_USAGE]:
                return f"{metric_name} has reached {metric.value:.2f}% (threshold: {threshold:.2f}%)"
            else:
                return f"{metric_name} has reached {metric.value:.2f} (threshold: {threshold:.2f})"
    
    def _save_alert(self, alert: PerformanceAlert):
        """Save alert to database."""
        try:
            conn = sqlite3.connect(str(self.monitoring_db_path))
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO performance_alerts 
                (alert_id, severity, metric_type, message, threshold_value, 
                 actual_value, triggered_at, resolved_at, context)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                alert.alert_id,
                alert.severity.value,
                alert.metric_type.value,
                alert.message,
                alert.threshold_value,
                alert.actual_value,
                alert.triggered_at.isoformat(),
                alert.resolved_at.isoformat() if alert.resolved_at else None,
                json.dumps(alert.context)
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to save alert {alert.alert_id}: {e}")
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an active alert."""
        try:
            if alert_id in self.active_alerts:
                alert = self.active_alerts[alert_id]
                alert.resolved_at = datetime.now()
                
                # Update in database
                self._save_alert(alert)
                
                # Remove from active alerts
                del self.active_alerts[alert_id]
                
                logger.info(f"Resolved alert: {alert_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to resolve alert {alert_id}: {e}")
            return False
    
    def add_alert_callback(self, callback: Callable[[PerformanceAlert], None]):
        """Add callback for alert notifications."""
        self.alert_callbacks.append(callback)
    
    def _notify_alert_callbacks(self, alert: PerformanceAlert):
        """Notify all alert callbacks."""
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
    
    def get_metric_statistics(self, 
                             metric_type: MetricType,
                             time_window: Optional[timedelta] = None) -> Dict[str, Any]:
        """Get statistics for a specific metric type."""
        try:
            if time_window is None:
                time_window = timedelta(hours=1)
            
            cutoff_time = datetime.now() - time_window
            
            # Get metrics from buffer
            relevant_metrics = []
            with self.metrics_lock:
                for metric in self.metrics_buffer:
                    if (metric.metric_type == metric_type and 
                        metric.timestamp >= cutoff_time):
                        relevant_metrics.append(metric.value)
            
            # Get metrics from database if needed
            if len(relevant_metrics) < 10:
                conn = sqlite3.connect(str(self.monitoring_db_path))
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT value FROM performance_metrics 
                    WHERE metric_type = ? AND timestamp >= ?
                    ORDER BY timestamp DESC LIMIT 100
                ''', (metric_type.value, cutoff_time.isoformat()))
                
                db_metrics = [row[0] for row in cursor.fetchall()]
                relevant_metrics.extend(db_metrics)
                
                conn.close()
            
            if not relevant_metrics:
                return {'error': 'No data available for the specified time window'}
            
            # Calculate statistics
            stats = {
                'count': len(relevant_metrics),
                'mean': statistics.mean(relevant_metrics),
                'median': statistics.median(relevant_metrics),
                'min': min(relevant_metrics),
                'max': max(relevant_metrics),
                'std_dev': statistics.stdev(relevant_metrics) if len(relevant_metrics) > 1 else 0.0
            }
            
            # Calculate percentiles
            sorted_values = sorted(relevant_metrics)
            stats['percentiles'] = {
                'p50': np.percentile(sorted_values, 50),
                'p75': np.percentile(sorted_values, 75),
                'p90': np.percentile(sorted_values, 90),
                'p95': np.percentile(sorted_values, 95),
                'p99': np.percentile(sorted_values, 99)
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get metric statistics for {metric_type.value}: {e}")
            return {'error': str(e)}
    
    def analyze_performance(self) -> Dict[str, Any]:
        """Perform comprehensive performance analysis."""
        try:
            analysis = {
                'timestamp': datetime.now().isoformat(),
                'overall_health_score': 0.0,
                'metric_analysis': {},
                'trends': {},
                'bottlenecks': [],
                'recommendations': []
            }
            
            # Analyze each metric type
            health_scores = []
            
            for metric_type in MetricType:
                stats = self.get_metric_statistics(metric_type)
                if 'error' not in stats:
                    metric_analysis = self._analyze_metric_type(metric_type, stats)
                    analysis['metric_analysis'][metric_type.value] = metric_analysis
                    health_scores.append(metric_analysis.get('health_score', 5.0))
            
            # Calculate overall health score
            if health_scores:
                analysis['overall_health_score'] = statistics.mean(health_scores)
            
            # Identify trends
            analysis['trends'] = self._identify_performance_trends()
            
            # Identify bottlenecks
            analysis['bottlenecks'] = self._identify_bottlenecks()
            
            # Generate recommendations
            analysis['recommendations'] = self._generate_performance_recommendations()
            
            # Store analysis results
            with self.analysis_lock:
                self.analysis_results = analysis
            
            return analysis
            
        except Exception as e:
            logger.error(f"Failed to analyze performance: {e}")
            return {'error': str(e)}
    
    def _analyze_metric_type(self, metric_type: MetricType, stats: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a specific metric type."""
        try:
            analysis = {
                'metric_type': metric_type.value,
                'statistics': stats,
                'health_score': 5.0,  # 0-10 scale
                'status': 'normal',
                'issues': [],
                'recommendations': []
            }
            
            mean_value = stats['mean']
            
            # Get thresholds for this metric
            thresholds = self.alert_thresholds.get(metric_type.value, {})
            
            # Calculate health score based on thresholds
            if metric_type in [MetricType.HIT_RATE, MetricType.CACHE_EFFICIENCY]:
                # Higher is better
                if mean_value >= 90:
                    analysis['health_score'] = 10.0
                    analysis['status'] = 'excellent'
                elif mean_value >= 80:
                    analysis['health_score'] = 8.0
                    analysis['status'] = 'good'
                elif mean_value >= 70:
                    analysis['health_score'] = 6.0
                    analysis['status'] = 'fair'
                elif mean_value >= 60:
                    analysis['health_score'] = 4.0
                    analysis['status'] = 'poor'
                else:
                    analysis['health_score'] = 2.0
                    analysis['status'] = 'critical'
            else:
                # Lower is better for latency, memory usage, etc.
                critical_threshold = thresholds.get('critical', float('inf'))
                warning_threshold = thresholds.get('warning', float('inf'))
                
                if mean_value >= critical_threshold:
                    analysis['health_score'] = 2.0
                    analysis['status'] = 'critical'
                elif mean_value >= warning_threshold:
                    analysis['health_score'] = 4.0
                    analysis['status'] = 'poor'
                elif mean_value >= warning_threshold * 0.8:
                    analysis['health_score'] = 6.0
                    analysis['status'] = 'fair'
                elif mean_value >= warning_threshold * 0.6:
                    analysis['health_score'] = 8.0
                    analysis['status'] = 'good'
                else:
                    analysis['health_score'] = 10.0
                    analysis['status'] = 'excellent'
            
            # Check for high variability
            if stats['std_dev'] > stats['mean'] * 0.5:
                analysis['issues'].append('High variability in measurements')
                analysis['recommendations'].append('Investigate sources of performance variance')
            
            # Check for outliers
            if stats['max'] > stats['mean'] + 3 * stats['std_dev']:
                analysis['issues'].append('Performance outliers detected')
                analysis['recommendations'].append('Investigate performance spikes')
            
            return analysis
            
        except Exception as e:
            logger.error(f"Failed to analyze metric type {metric_type.value}: {e}")
            return {'error': str(e)}
    
    def _identify_performance_trends(self) -> Dict[str, Any]:
        """Identify performance trends over time."""
        try:
            trends = {}
            
            # Analyze trends for each metric type
            for metric_type in MetricType:
                trend_data = self._calculate_metric_trend(metric_type)
                if trend_data:
                    trends[metric_type.value] = trend_data
            
            return trends
            
        except Exception as e:
            logger.error(f"Failed to identify performance trends: {e}")
            return {}
    
    def _calculate_metric_trend(self, metric_type: MetricType) -> Optional[Dict[str, Any]]:
        """Calculate trend for a specific metric."""
        try:
            # Get recent metrics from database
            conn = sqlite3.connect(str(self.monitoring_db_path))
            cursor = conn.cursor()
            
            # Get last 100 data points
            cursor.execute('''
                SELECT value, timestamp FROM performance_metrics 
                WHERE metric_type = ? 
                ORDER BY timestamp DESC LIMIT 100
            ''', (metric_type.value,))
            
            rows = cursor.fetchall()
            conn.close()
            
            if len(rows) < 10:
                return None
            
            # Prepare data for trend analysis
            values = [row[0] for row in reversed(rows)]  # Reverse to get chronological order
            timestamps = [datetime.fromisoformat(row[1]) for row in reversed(rows)]
            
            # Calculate trend using linear regression
            x = np.arange(len(values))
            slope, intercept = np.polyfit(x, values, 1)
            
            # Calculate trend strength (R-squared)
            y_pred = slope * x + intercept
            ss_res = np.sum((values - y_pred) ** 2)
            ss_tot = np.sum((values - np.mean(values)) ** 2)
            r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
            
            # Determine trend direction and strength
            trend_direction = 'increasing' if slope > 0 else 'decreasing' if slope < 0 else 'stable'
            trend_strength = abs(slope) / np.mean(values) if np.mean(values) != 0 else 0
            
            return {
                'direction': trend_direction,
                'slope': slope,
                'strength': trend_strength,
                'r_squared': r_squared,
                'data_points': len(values),
                'time_span_hours': (timestamps[-1] - timestamps[0]).total_seconds() / 3600,
                'interpretation': self._interpret_trend(metric_type, slope, trend_strength)
            }
            
        except Exception as e:
            logger.error(f"Failed to calculate trend for {metric_type.value}: {e}")
            return None
    
    def _interpret_trend(self, metric_type: MetricType, slope: float, strength: float) -> str:
        """Interpret trend for human consumption."""
        if strength < 0.01:
            return "Performance is stable"
        
        direction = 'improving' if slope < 0 else 'degrading'
        if metric_type in [MetricType.HIT_RATE, MetricType.CACHE_EFFICIENCY]:
            direction = 'improving' if slope > 0 else 'degrading'
        
        if strength < 0.05:
            intensity = 'slightly'
        elif strength < 0.15:
            intensity = 'moderately'
        else:
            intensity = 'significantly'
        
        return f"Performance is {intensity} {direction}"
    
    def _identify_bottlenecks(self) -> List[Dict[str, Any]]:
        """Identify performance bottlenecks."""
        bottlenecks = []
        
        try:
            # Check each metric for bottleneck indicators
            for metric_type in MetricType:
                stats = self.get_metric_statistics(metric_type)
                if 'error' not in stats:
                    bottleneck = self._check_metric_for_bottleneck(metric_type, stats)
                    if bottleneck:
                        bottlenecks.append(bottleneck)
            
            # Sort by severity
            bottlenecks.sort(key=lambda x: x.get('severity_score', 0), reverse=True)
            
            return bottlenecks
            
        except Exception as e:
            logger.error(f"Failed to identify bottlenecks: {e}")
            return []
    
    def _check_metric_for_bottleneck(self, 
                                    metric_type: MetricType, 
                                    stats: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check if a metric indicates a bottleneck."""
        try:
            thresholds = self.alert_thresholds.get(metric_type.value, {})
            mean_value = stats['mean']
            p95_value = stats['percentiles']['p95']
            
            bottleneck = None
            
            if metric_type == MetricType.LATENCY:
                if p95_value > thresholds.get('warning', 500):
                    bottleneck = {
                        'type': 'latency_bottleneck',
                        'metric_type': metric_type.value,
                        'description': f'High cache latency detected (P95: {p95_value:.2f}ms)',
                        'severity_score': min(10, p95_value / 100),
                        'recommendations': [
                            'Optimize cache lookup algorithms',
                            'Consider faster storage backend',
                            'Implement cache preloading'
                        ]
                    }
            
            elif metric_type == MetricType.HIT_RATE:
                if mean_value < thresholds.get('warning', 80):
                    bottleneck = {
                        'type': 'cache_miss_bottleneck',
                        'metric_type': metric_type.value,
                        'description': f'Low cache hit rate detected ({mean_value:.2f}%)',
                        'severity_score': 10 - (mean_value / 10),
                        'recommendations': [
                            'Review cache invalidation policies',
                            'Increase cache size',
                            'Optimize cache key strategies'
                        ]
                    }
            
            elif metric_type == MetricType.MEMORY_USAGE:
                if mean_value > thresholds.get('warning', 80):
                    bottleneck = {
                        'type': 'memory_bottleneck',
                        'metric_type': metric_type.value,
                        'description': f'High memory usage detected ({mean_value:.2f}%)',
                        'severity_score': mean_value / 10,
                        'recommendations': [
                            'Implement more aggressive eviction policies',
                            'Consider memory-efficient data structures',
                            'Enable compression for large objects'
                        ]
                    }
            
            return bottleneck
            
        except Exception as e:
            logger.error(f"Failed to check bottleneck for {metric_type.value}: {e}")
            return None
    
    def _generate_performance_recommendations(self) -> List[Dict[str, Any]]:
        """Generate performance optimization recommendations."""
        recommendations = []
        
        try:
            # Analyze current performance state
            with self.analysis_lock:
                current_analysis = self.analysis_results
            
            if not current_analysis:
                return recommendations
            
            overall_health = current_analysis.get('overall_health_score', 5.0)
            
            # General recommendations based on overall health
            if overall_health < 4.0:
                recommendations.append({
                    'category': 'critical',
                    'title': 'Critical Performance Issues Detected',
                    'description': 'Multiple performance metrics are below acceptable thresholds',
                    'priority': 'CRITICAL',
                    'actions': [
                        'Immediately review cache configuration',
                        'Check for resource constraints',
                        'Consider emergency scaling'
                    ]
                })
            
            # Specific recommendations based on metric analysis
            metric_analyses = current_analysis.get('metric_analysis', {})
            
            for metric_name, analysis in metric_analyses.items():
                if analysis.get('health_score', 5.0) < 6.0:
                    recs = analysis.get('recommendations', [])
                    if recs:
                        recommendations.append({
                            'category': 'metric_specific',
                            'title': f'Improve {metric_name.replace("_", " ").title()}',
                            'description': f'Performance issues detected in {metric_name}',
                            'priority': 'HIGH' if analysis.get('health_score', 5.0) < 4.0 else 'MEDIUM',
                            'actions': recs
                        })
            
            # Trend-based recommendations
            trends = current_analysis.get('trends', {})
            for metric_name, trend in trends.items():
                if 'degrading' in trend.get('interpretation', ''):
                    recommendations.append({
                        'category': 'trend_based',
                        'title': f'Address Degrading {metric_name.replace("_", " ").title()}',
                        'description': trend['interpretation'],
                        'priority': 'MEDIUM',
                        'actions': [
                            'Monitor trend closely',
                            'Investigate root cause',
                            'Implement preventive measures'
                        ]
                    })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Failed to generate performance recommendations: {e}")
            return []
    
    def _load_performance_baselines(self):
        """Load performance baselines from database."""
        try:
            conn = sqlite3.connect(str(self.monitoring_db_path))
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM performance_baselines')
            rows = cursor.fetchall()
            
            with self.baseline_lock:
                for row in rows:
                    metric_type = MetricType(row[0])
                    baseline_data = json.loads(row[1])
                    self.performance_baselines[metric_type] = baseline_data
            
            conn.close()
            logger.info(f"Loaded {len(self.performance_baselines)} performance baselines")
            
        except Exception as e:
            logger.error(f"Failed to load performance baselines: {e}")
    
    def update_baseline(self, metric_type: MetricType, baseline_data: Dict[str, float]):
        """Update performance baseline for a metric type."""
        try:
            with self.baseline_lock:
                self.performance_baselines[metric_type] = baseline_data
            
            # Save to database
            conn = sqlite3.connect(str(self.monitoring_db_path))
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO performance_baselines 
                (metric_type, baseline_data, updated_at)
                VALUES (?, ?, ?)
            ''', (
                metric_type.value,
                json.dumps(baseline_data),
                datetime.now().isoformat()
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Updated baseline for {metric_type.value}")
            
        except Exception as e:
            logger.error(f"Failed to update baseline for {metric_type.value}: {e}")
    
    def generate_performance_report(self, 
                                   time_window: Optional[timedelta] = None) -> Dict[str, Any]:
        """Generate comprehensive performance report."""
        try:
            if time_window is None:
                time_window = timedelta(hours=24)
            
            report = {
                'report_generated_at': datetime.now().isoformat(),
                'time_window_hours': time_window.total_seconds() / 3600,
                'summary': {},
                'metrics': {},
                'alerts': {},
                'analysis': {},
                'recommendations': []
            }
            
            # Summary section
            overall_health = 0.0
            metric_count = 0
            
            # Metrics section
            for metric_type in MetricType:
                stats = self.get_metric_statistics(metric_type, time_window)
                if 'error' not in stats:
                    report['metrics'][metric_type.value] = stats
                    
                    # Calculate health score for summary
                    analysis = self._analyze_metric_type(metric_type, stats)
                    health_score = analysis.get('health_score', 5.0)
                    overall_health += health_score
                    metric_count += 1
            
            # Calculate overall health
            if metric_count > 0:
                overall_health /= metric_count
            
            report['summary'] = {
                'overall_health_score': round(overall_health, 2),
                'overall_status': self._get_health_status(overall_health),
                'metrics_analyzed': metric_count,
                'active_alerts': len(self.active_alerts),
                'resolved_alerts_24h': len([
                    alert for alert in self.alert_history 
                    if alert.resolved_at and 
                    alert.resolved_at >= datetime.now() - timedelta(hours=24)
                ])
            }
            
            # Alerts section
            report['alerts'] = {
                'active_alerts': [
                    {
                        'alert_id': alert.alert_id,
                        'severity': alert.severity.value,
                        'metric_type': alert.metric_type.value,
                        'message': alert.message,
                        'triggered_at': alert.triggered_at.isoformat(),
                        'duration_minutes': (datetime.now() - alert.triggered_at).total_seconds() / 60
                    }
                    for alert in self.active_alerts.values()
                ],
                'recent_resolved_alerts': [
                    {
                        'alert_id': alert.alert_id,
                        'severity': alert.severity.value,
                        'metric_type': alert.metric_type.value,
                        'message': alert.message,
                        'triggered_at': alert.triggered_at.isoformat(),
                        'resolved_at': alert.resolved_at.isoformat(),
                        'duration_minutes': (alert.resolved_at - alert.triggered_at).total_seconds() / 60
                    }
                    for alert in list(self.alert_history)[-10:]  # Last 10 resolved alerts
                    if alert.resolved_at
                ]
            }
            
            # Analysis section
            analysis = self.analyze_performance()
            report['analysis'] = analysis
            
            # Recommendations
            report['recommendations'] = self._generate_performance_recommendations()
            
            return report
            
        except Exception as e:
            logger.error(f"Failed to generate performance report: {e}")
            return {'error': str(e)}
    
    def _get_health_status(self, health_score: float) -> str:
        """Convert health score to status string."""
        if health_score >= 8.0:
            return 'excellent'
        elif health_score >= 6.0:
            return 'good'
        elif health_score >= 4.0:
            return 'fair'
        elif health_score >= 2.0:
            return 'poor'
        else:
            return 'critical'
    
    def start_monitoring(self):
        """Start background performance monitoring."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Started cache performance monitoring")
    
    def stop_monitoring(self):
        """Stop background performance monitoring."""
        self.monitoring_active = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
        logger.info("Stopped cache performance monitoring")
    
    async def _monitoring_loop(self):
        """Background monitoring loop."""
        while self.monitoring_active:
            try:
                # Collect system metrics
                await self._collect_system_metrics()
                
                # Save buffered metrics
                self._save_metrics_batch()
                
                # Perform periodic analysis
                if datetime.now().minute % 5 == 0:  # Every 5 minutes
                    self.analyze_performance()
                
                # Sleep for collection interval
                await asyncio.sleep(self.collection_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(10)  # Wait before retrying
    
    async def _collect_system_metrics(self):
        """Collect system-level performance metrics."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            self.record_metric(MetricType.CPU_USAGE, cpu_percent)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            self.record_metric(MetricType.MEMORY_USAGE, memory_percent)
            
            # Simulate cache-specific metrics (in real implementation, 
            # these would come from the actual cache system)
            # This is a placeholder for integration with actual cache metrics
            
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")
    
    def get_monitoring_dashboard_data(self) -> Dict[str, Any]:
        """Get data for monitoring dashboard."""
        try:
            dashboard_data = {
                'current_status': {
                    'monitoring_active': self.monitoring_active,
                    'active_alerts_count': len(self.active_alerts),
                    'recent_metrics_count': len(self.metrics_buffer),
                    'last_analysis': None
                },
                'real_time_metrics': {},
                'active_alerts': [],
                'recent_trends': {},
                'recommendations_summary': []
            }
            
            # Get latest analysis
            with self.analysis_lock:
                if self.analysis_results:
                    dashboard_data['current_status']['last_analysis'] = self.analysis_results.get('timestamp')
                    dashboard_data['recent_trends'] = self.analysis_results.get('trends', {})
            
            # Real-time metrics (last recorded values)
            for metric_type in MetricType:
                stats = self.get_metric_statistics(metric_type, timedelta(minutes=5))
                if 'error' not in stats and stats['count'] > 0:
                    dashboard_data['real_time_metrics'][metric_type.value] = {
                        'current_value': round(stats['mean'], 2),
                        'trend': 'stable',  # Would calculate based on recent change
                        'status': 'normal'   # Would determine based on thresholds
                    }
            
            # Active alerts summary
            dashboard_data['active_alerts'] = [
                {
                    'severity': alert.severity.value,
                    'metric': alert.metric_type.value,
                    'message': alert.message,
                    'duration': str(datetime.now() - alert.triggered_at).split('.')[0]
                }
                for alert in self.active_alerts.values()
            ]
            
            # Top recommendations
            recommendations = self._generate_performance_recommendations()
            dashboard_data['recommendations_summary'] = [
                {
                    'title': rec['title'],
                    'priority': rec['priority'],
                    'category': rec['category']
                }
                for rec in recommendations[:5]  # Top 5 recommendations
            ]
            
            return dashboard_data
            
        except Exception as e:
            logger.error(f"Failed to get dashboard data: {e}")
            return {'error': str(e)}


# Example usage and testing
if __name__ == "__main__":
    async def main():
        # Initialize performance monitor
        monitor = CachePerformanceMonitor(
            monitoring_db_path="./cache/test_performance.db",
            collection_interval=10
        )
        
        # Add alert callback
        def alert_handler(alert: PerformanceAlert):
            print(f"ALERT: {alert.severity.value.upper()} - {alert.message}")
        
        monitor.add_alert_callback(alert_handler)
        
        # Start monitoring
        monitor.start_monitoring()
        
        # Simulate some metrics
        print("Recording test metrics...")
        
        # Simulate various performance scenarios
        for i in range(20):
            # Simulate normal performance
            monitor.record_metric(MetricType.LATENCY, 150 + np.random.normal(0, 30))
            monitor.record_metric(MetricType.HIT_RATE, 85 + np.random.normal(0, 5))
            monitor.record_metric(MetricType.MEMORY_USAGE, 60 + np.random.normal(0, 10))
            
            await asyncio.sleep(0.5)
        
        # Simulate performance degradation
        print("Simulating performance issues...")
        for i in range(10):
            monitor.record_metric(MetricType.LATENCY, 800 + np.random.normal(0, 100))  # High latency
            monitor.record_metric(MetricType.HIT_RATE, 45 + np.random.normal(0, 5))    # Low hit rate
            monitor.record_metric(MetricType.MEMORY_USAGE, 92 + np.random.normal(0, 3)) # High memory
            
            await asyncio.sleep(0.5)
        
        # Wait for analysis
        await asyncio.sleep(2)
        
        # Get performance analysis
        print("Analyzing performance...")
        analysis = monitor.analyze_performance()
        print(f"Overall health score: {analysis['overall_health_score']:.2f}")
        
        # Generate report
        print("Generating performance report...")
        report = monitor.generate_performance_report()
        print(f"Report summary: {json.dumps(report['summary'], indent=2)}")
        
        # Get dashboard data
        dashboard = monitor.get_monitoring_dashboard_data()
        print(f"Active alerts: {len(dashboard['active_alerts'])}")
        print(f"Recommendations: {len(dashboard['recommendations_summary'])}")
        
        # Stop monitoring
        monitor.stop_monitoring()
        
        print("Performance monitoring test completed")
    
    # Run the test
    asyncio.run(main())