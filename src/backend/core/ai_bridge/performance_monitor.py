"""
Monitoring and Alerting for AI Model Performance - Checkpoint 12.3.5
=====================================================================

Implements comprehensive performance metrics collection, alerting for service
degradation and failures, performance trend analysis, capacity planning,
and real-time dashboards for AI service health monitoring.
"""

import asyncio
import logging
import time
import statistics
from typing import Dict, Any, Optional, List, Callable, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import threading
import json
import math
from collections import deque, defaultdict
import psutil
import gc

logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class MetricType(Enum):
    """Types of performance metrics."""
    LATENCY = "latency"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    RESOURCE_USAGE = "resource_usage"
    QUEUE_DEPTH = "queue_depth"
    CACHE_HIT_RATE = "cache_hit_rate"
    MODEL_ACCURACY = "model_accuracy"
    SYSTEM_LOAD = "system_load"


class TrendDirection(Enum):
    """Trend analysis directions."""
    IMPROVING = "improving"
    STABLE = "stable"
    DEGRADING = "degrading"
    CRITICAL = "critical"


@dataclass
class PerformanceThreshold:
    """Performance threshold configuration."""
    metric_name: str
    metric_type: MetricType
    warning_threshold: float
    error_threshold: float
    critical_threshold: float
    comparison_operator: str = "gt"  # gt, lt, gte, lte
    window_size: int = 10  # Number of data points to consider
    consecutive_violations: int = 3  # Consecutive violations before alerting


@dataclass
class MetricDataPoint:
    """Single metric data point."""
    timestamp: datetime
    value: float
    operation_name: str
    service_name: str
    request_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceAlert:
    """Performance alert information."""
    alert_id: str
    severity: AlertSeverity
    metric_name: str
    metric_type: MetricType
    current_value: float
    threshold_value: float
    service_name: str
    operation_name: str
    message: str
    timestamp: datetime
    trend_data: List[float] = field(default_factory=list)
    resolution_steps: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SystemHealthMetrics:
    """System-wide health metrics."""
    cpu_usage_percent: float
    memory_usage_percent: float
    disk_usage_percent: float
    gpu_usage_percent: Optional[float] = None
    gpu_memory_usage_percent: Optional[float] = None
    network_io_bytes_per_sec: float = 0.0
    disk_io_bytes_per_sec: float = 0.0
    open_file_descriptors: int = 0
    thread_count: int = 0
    gc_collections: int = 0


@dataclass
class TrendAnalysis:
    """Trend analysis results."""
    metric_name: str
    direction: TrendDirection
    slope: float
    r_squared: float
    prediction_1h: float
    prediction_24h: float
    volatility: float
    data_points: int


class MetricAggregator:
    """Aggregates metrics over different time windows."""
    
    def __init__(self, max_data_points: int = 10000):
        self.max_data_points = max_data_points
        self.data_points: Dict[str, deque[MetricDataPoint]] = defaultdict(
            lambda: deque(maxlen=max_data_points)
        )
        self._lock = threading.Lock()
    
    def add_data_point(self, data_point: MetricDataPoint):
        """Add a metric data point."""
        metric_key = f"{data_point.service_name}:{data_point.operation_name}:{data_point.metric_name}"
        with self._lock:
            self.data_points[metric_key].append(data_point)
    
    def get_aggregated_metrics(self, 
                              service_name: str, 
                              operation_name: str, 
                              metric_name: str,
                              time_window_minutes: int = 60) -> Dict[str, float]:
        """Get aggregated metrics for a time window."""
        metric_key = f"{service_name}:{operation_name}:{metric_name}"
        
        with self._lock:
            if metric_key not in self.data_points:
                return {}
            
            # Filter by time window
            cutoff_time = datetime.now() - timedelta(minutes=time_window_minutes)
            recent_points = [
                dp for dp in self.data_points[metric_key]
                if dp.timestamp >= cutoff_time
            ]
            
            if not recent_points:
                return {}
            
            values = [dp.value for dp in recent_points]
            
            return {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "mean": statistics.mean(values),
                "median": statistics.median(values),
                "std_dev": statistics.stdev(values) if len(values) > 1 else 0.0,
                "p50": statistics.median(values),
                "p95": self._percentile(values, 0.95),
                "p99": self._percentile(values, 0.99),
                "latest": values[-1] if values else 0.0,
                "window_minutes": time_window_minutes
            }
    
    def _percentile(self, values: List[float], percentile: float) -> float:
        """Calculate percentile value."""
        if not values:
            return 0.0
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile)
        return sorted_values[min(index, len(sorted_values) - 1)]


class TrendAnalyzer:
    """Analyzes performance trends for capacity planning."""
    
    def analyze_trend(self, 
                     service_name: str, 
                     operation_name: str, 
                     metric_name: str,
                     aggregator: MetricAggregator,
                     analysis_window_hours: int = 24) -> TrendAnalysis:
        """Analyze trend for a specific metric."""
        metric_key = f"{service_name}:{operation_name}:{metric_name}"
        
        # Get data points for analysis
        cutoff_time = datetime.now() - timedelta(hours=analysis_window_hours)
        
        with aggregator._lock:
            if metric_key not in aggregator.data_points:
                return TrendAnalysis(
                    metric_name=metric_name,
                    direction=TrendDirection.STABLE,
                    slope=0.0,
                    r_squared=0.0,
                    prediction_1h=0.0,
                    prediction_24h=0.0,
                    volatility=0.0,
                    data_points=0
                )
            
            recent_points = [
                dp for dp in aggregator.data_points[metric_key]
                if dp.timestamp >= cutoff_time
            ]
        
        if len(recent_points) < 5:  # Need minimum data points for trend analysis
            return TrendAnalysis(
                metric_name=metric_name,
                direction=TrendDirection.STABLE,
                slope=0.0,
                r_squared=0.0,
                prediction_1h=0.0,
                prediction_24h=0.0,
                volatility=0.0,
                data_points=len(recent_points)
            )
        
        # Prepare data for linear regression
        timestamps = [(dp.timestamp - recent_points[0].timestamp).total_seconds() 
                     for dp in recent_points]
        values = [dp.value for dp in recent_points]
        
        # Perform linear regression
        slope, r_squared = self._linear_regression(timestamps, values)
        
        # Calculate volatility
        volatility = statistics.stdev(values) / statistics.mean(values) if statistics.mean(values) != 0 else 0.0
        
        # Predict future values
        last_timestamp = timestamps[-1]
        prediction_1h = values[-1] + slope * 3600  # 1 hour
        prediction_24h = values[-1] + slope * 86400  # 24 hours
        
        # Determine trend direction
        direction = self._determine_trend_direction(slope, r_squared, volatility)
        
        return TrendAnalysis(
            metric_name=metric_name,
            direction=direction,
            slope=slope,
            r_squared=r_squared,
            prediction_1h=prediction_1h,
            prediction_24h=prediction_24h,
            volatility=volatility,
            data_points=len(recent_points)
        )
    
    def _linear_regression(self, x: List[float], y: List[float]) -> Tuple[float, float]:
        """Perform linear regression and return slope and R²."""
        if len(x) != len(y) or len(x) < 2:
            return 0.0, 0.0
        
        n = len(x)
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(xi * yi for xi, yi in zip(x, y))
        sum_x2 = sum(xi * xi for xi in x)
        sum_y2 = sum(yi * yi for yi in y)
        
        # Calculate slope
        denominator = n * sum_x2 - sum_x * sum_x
        if denominator == 0:
            return 0.0, 0.0
        
        slope = (n * sum_xy - sum_x * sum_y) / denominator
        
        # Calculate R²
        y_mean = sum_y / n
        ss_tot = sum((yi - y_mean) ** 2 for yi in y)
        ss_res = sum((yi - (slope * xi + (sum_y - slope * sum_x) / n)) ** 2 
                    for xi, yi in zip(x, y))
        
        r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0.0
        
        return slope, r_squared
    
    def _determine_trend_direction(self, slope: float, r_squared: float, volatility: float) -> TrendDirection:
        """Determine trend direction based on slope, correlation, and volatility."""
        if r_squared < 0.3:  # Low correlation, trend is not reliable
            return TrendDirection.STABLE
        
        if volatility > 0.5:  # High volatility
            if abs(slope) > 0.1:
                return TrendDirection.CRITICAL
            else:
                return TrendDirection.STABLE
        
        # Clear trend with good correlation
        if slope > 0.05:
            return TrendDirection.DEGRADING
        elif slope < -0.05:
            return TrendDirection.IMPROVING
        else:
            return TrendDirection.STABLE


class AlertManager:
    """Manages performance alerts and notifications."""
    
    def __init__(self):
        self.thresholds: Dict[str, PerformanceThreshold] = {}
        self.active_alerts: Dict[str, PerformanceAlert] = {}
        self.alert_history: deque[PerformanceAlert] = deque(maxlen=1000)
        self.alert_callbacks: List[Callable[[PerformanceAlert], None]] = []
        self.suppression_rules: Dict[str, datetime] = {}
        
        # Initialize default thresholds
        self._initialize_default_thresholds()
    
    def register_threshold(self, threshold: PerformanceThreshold):
        """Register a performance threshold."""
        threshold_key = f"{threshold.metric_name}:{threshold.metric_type.value}"
        self.thresholds[threshold_key] = threshold
        logger.info(f"Registered performance threshold for {threshold_key}")
    
    def register_alert_callback(self, callback: Callable[[PerformanceAlert], None]):
        """Register callback for alert notifications."""
        self.alert_callbacks.append(callback)
    
    def check_thresholds(self, 
                        metric_name: str, 
                        metric_type: MetricType,
                        current_value: float,
                        service_name: str,
                        operation_name: str,
                        recent_values: List[float]) -> Optional[PerformanceAlert]:
        """Check if current metric violates thresholds."""
        threshold_key = f"{metric_name}:{metric_type.value}"
        
        if threshold_key not in self.thresholds:
            return None
        
        threshold = self.thresholds[threshold_key]
        
        # Check if value violates threshold
        violation_severity = self._check_violation(current_value, threshold)
        if not violation_severity:
            return None
        
        # Check consecutive violations
        if len(recent_values) < threshold.consecutive_violations:
            return None
        
        recent_violations = 0
        for value in recent_values[-threshold.consecutive_violations:]:
            if self._check_violation(value, threshold):
                recent_violations += 1
        
        if recent_violations < threshold.consecutive_violations:
            return None
        
        # Create alert
        alert_id = f"{service_name}:{operation_name}:{metric_name}:{int(time.time())}"
        
        # Check suppression
        if self._is_suppressed(alert_id, service_name, metric_name):
            return None
        
        alert = PerformanceAlert(
            alert_id=alert_id,
            severity=violation_severity,
            metric_name=metric_name,
            metric_type=metric_type,
            current_value=current_value,
            threshold_value=self._get_threshold_value(violation_severity, threshold),
            service_name=service_name,
            operation_name=operation_name,
            message=self._generate_alert_message(
                violation_severity, metric_name, current_value, threshold
            ),
            timestamp=datetime.now(),
            trend_data=recent_values.copy(),
            resolution_steps=self._get_resolution_steps(metric_name, metric_type, violation_severity)
        )
        
        # Store and notify
        self.active_alerts[alert_id] = alert
        self.alert_history.append(alert)
        self._notify_alert(alert)
        
        return alert
    
    def _check_violation(self, value: float, threshold: PerformanceThreshold) -> Optional[AlertSeverity]:
        """Check if value violates threshold and return severity."""
        if threshold.comparison_operator == "gt":
            if value > threshold.critical_threshold:
                return AlertSeverity.CRITICAL
            elif value > threshold.error_threshold:
                return AlertSeverity.ERROR
            elif value > threshold.warning_threshold:
                return AlertSeverity.WARNING
        elif threshold.comparison_operator == "lt":
            if value < threshold.critical_threshold:
                return AlertSeverity.CRITICAL
            elif value < threshold.error_threshold:
                return AlertSeverity.ERROR
            elif value < threshold.warning_threshold:
                return AlertSeverity.WARNING
        
        return None
    
    def _get_threshold_value(self, severity: AlertSeverity, threshold: PerformanceThreshold) -> float:
        """Get threshold value for severity level."""
        if severity == AlertSeverity.CRITICAL:
            return threshold.critical_threshold
        elif severity == AlertSeverity.ERROR:
            return threshold.error_threshold
        elif severity == AlertSeverity.WARNING:
            return threshold.warning_threshold
        return 0.0
    
    def _generate_alert_message(self, 
                               severity: AlertSeverity, 
                               metric_name: str, 
                               current_value: float,
                               threshold: PerformanceThreshold) -> str:
        """Generate alert message."""
        threshold_value = self._get_threshold_value(severity, threshold)
        
        return (f"{severity.value.upper()}: {metric_name} is {current_value:.2f}, "
                f"exceeding {severity.value} threshold of {threshold_value:.2f}")
    
    def _get_resolution_steps(self, 
                             metric_name: str, 
                             metric_type: MetricType, 
                             severity: AlertSeverity) -> List[str]:
        """Get resolution steps for the alert."""
        resolution_map = {
            MetricType.LATENCY: [
                "Check system load and resource usage",
                "Review recent model deployments",
                "Scale up processing resources",
                "Enable caching if not already active",
                "Check for network latency issues"
            ],
            MetricType.ERROR_RATE: [
                "Check error logs for patterns",
                "Verify model integrity",
                "Check input data quality",
                "Review recent configuration changes",
                "Consider enabling circuit breakers"
            ],
            MetricType.RESOURCE_USAGE: [
                "Scale up resources",
                "Optimize resource allocation",
                "Check for memory leaks",
                "Review batch sizes",
                "Consider resource limits"
            ],
            MetricType.THROUGHPUT: [
                "Scale processing capacity",
                "Optimize batch processing",
                "Review queue configurations",
                "Check for bottlenecks",
                "Consider load balancing"
            ]
        }
        
        return resolution_map.get(metric_type, ["Check system health", "Review recent changes"])
    
    def _is_suppressed(self, alert_id: str, service_name: str, metric_name: str) -> bool:
        """Check if alert should be suppressed."""
        suppression_key = f"{service_name}:{metric_name}"
        
        if suppression_key in self.suppression_rules:
            suppression_time = self.suppression_rules[suppression_key]
            if datetime.now() < suppression_time:
                return True
            else:
                del self.suppression_rules[suppression_key]
        
        return False
    
    def _notify_alert(self, alert: PerformanceAlert):
        """Notify registered callbacks about alert."""
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
    
    def suppress_alerts(self, service_name: str, metric_name: str, duration_minutes: int):
        """Suppress alerts for a service/metric combination."""
        suppression_key = f"{service_name}:{metric_name}"
        suppression_time = datetime.now() + timedelta(minutes=duration_minutes)
        self.suppression_rules[suppression_key] = suppression_time
        logger.info(f"Suppressed alerts for {suppression_key} for {duration_minutes} minutes")
    
    def resolve_alert(self, alert_id: str, resolution_note: str = ""):
        """Mark alert as resolved."""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.metadata["resolved"] = True
            alert.metadata["resolution_time"] = datetime.now().isoformat()
            alert.metadata["resolution_note"] = resolution_note
            del self.active_alerts[alert_id]
            logger.info(f"Resolved alert {alert_id}: {resolution_note}")
    
    def _initialize_default_thresholds(self):
        """Initialize default performance thresholds."""
        
        # Latency thresholds
        self.register_threshold(PerformanceThreshold(
            metric_name="response_time_ms",
            metric_type=MetricType.LATENCY,
            warning_threshold=5000,   # 5 seconds
            error_threshold=10000,    # 10 seconds
            critical_threshold=30000, # 30 seconds
            comparison_operator="gt"
        ))
        
        # Error rate thresholds
        self.register_threshold(PerformanceThreshold(
            metric_name="error_rate",
            metric_type=MetricType.ERROR_RATE,
            warning_threshold=0.05,   # 5%
            error_threshold=0.10,     # 10%
            critical_threshold=0.25,  # 25%
            comparison_operator="gt"
        ))
        
        # CPU usage thresholds
        self.register_threshold(PerformanceThreshold(
            metric_name="cpu_usage_percent",
            metric_type=MetricType.RESOURCE_USAGE,
            warning_threshold=70.0,
            error_threshold=85.0,
            critical_threshold=95.0,
            comparison_operator="gt"
        ))
        
        # Memory usage thresholds
        self.register_threshold(PerformanceThreshold(
            metric_name="memory_usage_percent",
            metric_type=MetricType.RESOURCE_USAGE,
            warning_threshold=80.0,
            error_threshold=90.0,
            critical_threshold=95.0,
            comparison_operator="gt"
        ))
        
        # Throughput thresholds (requests per second)
        self.register_threshold(PerformanceThreshold(
            metric_name="requests_per_second",
            metric_type=MetricType.THROUGHPUT,
            warning_threshold=1.0,    # Warning if below 1 RPS
            error_threshold=0.5,      # Error if below 0.5 RPS
            critical_threshold=0.1,   # Critical if below 0.1 RPS
            comparison_operator="lt"
        ))


class SystemResourceMonitor:
    """Monitors system resource usage."""
    
    def __init__(self):
        self.monitoring_active = False
        self.monitor_task = None
        self.latest_metrics: Optional[SystemHealthMetrics] = None
        self.history: deque[SystemHealthMetrics] = deque(maxlen=1440)  # 24 hours at 1-minute intervals
    
    async def start_monitoring(self, interval_seconds: int = 60):
        """Start continuous system monitoring."""
        self.monitoring_active = True
        
        async def monitor_loop():
            while self.monitoring_active:
                try:
                    metrics = self._collect_system_metrics()
                    self.latest_metrics = metrics
                    self.history.append(metrics)
                    
                    await asyncio.sleep(interval_seconds)
                except Exception as e:
                    logger.error(f"Error in system monitoring: {e}")
                    await asyncio.sleep(interval_seconds)
        
        self.monitor_task = asyncio.create_task(monitor_loop())
        logger.info("Started system resource monitoring")
    
    def stop_monitoring(self):
        """Stop system monitoring."""
        self.monitoring_active = False
        if self.monitor_task:
            self.monitor_task.cancel()
        logger.info("Stopped system resource monitoring")
    
    def _collect_system_metrics(self) -> SystemHealthMetrics:
        """Collect current system metrics."""
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        
        # Memory usage
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        
        # Disk usage
        disk = psutil.disk_usage('/')
        disk_percent = (disk.used / disk.total) * 100
        
        # Network I/O
        network_io = psutil.net_io_counters()
        
        # Process info
        process = psutil.Process()
        open_fds = process.num_fds() if hasattr(process, 'num_fds') else 0
        thread_count = process.num_threads()
        
        # Garbage collection stats
        gc_stats = gc.get_stats()
        total_collections = sum(stat['collections'] for stat in gc_stats)
        
        return SystemHealthMetrics(
            cpu_usage_percent=cpu_percent,
            memory_usage_percent=memory_percent,
            disk_usage_percent=disk_percent,
            network_io_bytes_per_sec=network_io.bytes_sent + network_io.bytes_recv,
            open_file_descriptors=open_fds,
            thread_count=thread_count,
            gc_collections=total_collections
        )
    
    def get_resource_trend(self, hours: int = 6) -> Dict[str, TrendAnalysis]:
        """Get resource usage trends."""
        if len(self.history) < 10:
            return {}
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_metrics = [m for m in self.history if hasattr(m, 'timestamp') and m.timestamp >= cutoff_time]
        
        if len(recent_metrics) < 5:
            recent_metrics = list(self.history)[-min(len(self.history), 50):]
        
        trends = {}
        
        # Analyze CPU trend
        cpu_values = [m.cpu_usage_percent for m in recent_metrics]
        timestamps = list(range(len(cpu_values)))
        
        analyzer = TrendAnalyzer()
        # Create mock data points for trend analysis
        mock_aggregator = MetricAggregator()
        for i, (ts, cpu) in enumerate(zip(timestamps, cpu_values)):
            mock_aggregator.add_data_point(MetricDataPoint(
                timestamp=datetime.now() - timedelta(minutes=(len(cpu_values) - i)),
                value=cpu,
                operation_name="system",
                service_name="system"
            ))
        
        trends['cpu'] = analyzer.analyze_trend("system", "system", "cpu_usage_percent", mock_aggregator)
        
        return trends


class PerformanceMonitor:
    """Main performance monitoring and alerting system."""
    
    def __init__(self):
        self.aggregator = MetricAggregator()
        self.trend_analyzer = TrendAnalyzer()
        self.alert_manager = AlertManager()
        self.resource_monitor = SystemResourceMonitor()
        
        self.monitoring_active = False
        self.monitor_task = None
        
        # Register default alert callback
        self.alert_manager.register_alert_callback(self._default_alert_handler)
        
        logger.info("PerformanceMonitor initialized")
    
    async def start_monitoring(self, check_interval_seconds: int = 30):
        """Start performance monitoring."""
        self.monitoring_active = True
        
        # Start system resource monitoring
        await self.resource_monitor.start_monitoring()
        
        # Start performance checking
        async def monitor_loop():
            while self.monitoring_active:
                try:
                    await self._check_all_metrics()
                    await asyncio.sleep(check_interval_seconds)
                except Exception as e:
                    logger.error(f"Error in performance monitoring: {e}")
                    await asyncio.sleep(check_interval_seconds)
        
        self.monitor_task = asyncio.create_task(monitor_loop())
        logger.info("Started performance monitoring")
    
    def stop_monitoring(self):
        """Stop performance monitoring."""
        self.monitoring_active = False
        if self.monitor_task:
            self.monitor_task.cancel()
        self.resource_monitor.stop_monitoring()
        logger.info("Stopped performance monitoring")
    
    def record_metric(self, 
                     service_name: str,
                     operation_name: str,
                     metric_name: str,
                     value: float,
                     request_id: Optional[str] = None,
                     **metadata):
        """Record a performance metric."""
        data_point = MetricDataPoint(
            timestamp=datetime.now(),
            value=value,
            operation_name=operation_name,
            service_name=service_name,
            request_id=request_id,
            metadata=metadata
        )
        
        self.aggregator.add_data_point(data_point)
    
    async def _check_all_metrics(self):
        """Check all metrics for threshold violations."""
        # Get unique metric combinations
        metric_combinations = set()
        
        for metric_key in self.aggregator.data_points.keys():
            service_name, operation_name, metric_name = metric_key.split(':', 2)
            metric_combinations.add((service_name, operation_name, metric_name))
        
        # Check each metric combination
        for service_name, operation_name, metric_name in metric_combinations:
            try:
                await self._check_metric_thresholds(service_name, operation_name, metric_name)
            except Exception as e:
                logger.error(f"Error checking thresholds for {service_name}:{operation_name}:{metric_name}: {e}")
    
    async def _check_metric_thresholds(self, service_name: str, operation_name: str, metric_name: str):
        """Check thresholds for a specific metric."""
        # Get recent metrics
        aggregated = self.aggregator.get_aggregated_metrics(
            service_name, operation_name, metric_name, time_window_minutes=10
        )
        
        if not aggregated or aggregated['count'] == 0:
            return
        
        current_value = aggregated['latest']
        
        # Get recent values for consecutive violation checking
        metric_key = f"{service_name}:{operation_name}:{metric_name}"
        with self.aggregator._lock:
            if metric_key in self.aggregator.data_points:
                recent_points = list(self.aggregator.data_points[metric_key])[-10:]
                recent_values = [dp.value for dp in recent_points]
            else:
                recent_values = [current_value]
        
        # Determine metric type based on metric name
        metric_type = self._determine_metric_type(metric_name)
        
        # Check thresholds
        alert = self.alert_manager.check_thresholds(
            metric_name, metric_type, current_value,
            service_name, operation_name, recent_values
        )
        
        if alert:
            logger.warning(f"Performance alert triggered: {alert.message}")
    
    def _determine_metric_type(self, metric_name: str) -> MetricType:
        """Determine metric type from metric name."""
        metric_name_lower = metric_name.lower()
        
        if any(keyword in metric_name_lower for keyword in ['latency', 'response_time', 'duration']):
            return MetricType.LATENCY
        elif any(keyword in metric_name_lower for keyword in ['error', 'failure', 'exception']):
            return MetricType.ERROR_RATE
        elif any(keyword in metric_name_lower for keyword in ['cpu', 'memory', 'disk', 'resource']):
            return MetricType.RESOURCE_USAGE
        elif any(keyword in metric_name_lower for keyword in ['throughput', 'requests', 'ops']):
            return MetricType.THROUGHPUT
        elif any(keyword in metric_name_lower for keyword in ['queue', 'pending']):
            return MetricType.QUEUE_DEPTH
        elif any(keyword in metric_name_lower for keyword in ['cache', 'hit']):
            return MetricType.CACHE_HIT_RATE
        else:
            return MetricType.SYSTEM_LOAD
    
    def _default_alert_handler(self, alert: PerformanceAlert):
        """Default alert handler that logs alerts."""
        logger.warning(f"PERFORMANCE ALERT [{alert.severity.value.upper()}]: {alert.message}")
        logger.info(f"Resolution steps: {', '.join(alert.resolution_steps)}")
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get real-time dashboard data."""
        # Get all unique service/operation combinations
        services_data = {}
        
        for metric_key in self.aggregator.data_points.keys():
            service_name, operation_name, metric_name = metric_key.split(':', 2)
            
            if service_name not in services_data:
                services_data[service_name] = {}
            
            if operation_name not in services_data[service_name]:
                services_data[service_name][operation_name] = {}
            
            # Get aggregated metrics
            aggregated = self.aggregator.get_aggregated_metrics(
                service_name, operation_name, metric_name, time_window_minutes=60
            )
            
            if aggregated:
                services_data[service_name][operation_name][metric_name] = aggregated
        
        # Get system health
        system_health = self.resource_monitor.latest_metrics
        
        # Get active alerts
        active_alerts = [
            {
                "id": alert.alert_id,
                "severity": alert.severity.value,
                "service": alert.service_name,
                "operation": alert.operation_name,
                "metric": alert.metric_name,
                "message": alert.message,
                "timestamp": alert.timestamp.isoformat()
            }
            for alert in self.alert_manager.active_alerts.values()
        ]
        
        return {
            "services": services_data,
            "system_health": {
                "cpu_usage_percent": system_health.cpu_usage_percent if system_health else 0,
                "memory_usage_percent": system_health.memory_usage_percent if system_health else 0,
                "disk_usage_percent": system_health.disk_usage_percent if system_health else 0,
                "thread_count": system_health.thread_count if system_health else 0
            },
            "active_alerts": active_alerts,
            "alert_summary": {
                "total": len(active_alerts),
                "critical": len([a for a in active_alerts if a["severity"] == "critical"]),
                "error": len([a for a in active_alerts if a["severity"] == "error"]),
                "warning": len([a for a in active_alerts if a["severity"] == "warning"])
            },
            "timestamp": datetime.now().isoformat()
        }
    
    def get_capacity_planning_data(self) -> Dict[str, Any]:
        """Get capacity planning insights."""
        planning_data = {}
        
        # Get trends for key metrics
        for metric_key in self.aggregator.data_points.keys():
            service_name, operation_name, metric_name = metric_key.split(':', 2)
            
            trend = self.trend_analyzer.analyze_trend(
                service_name, operation_name, metric_name, self.aggregator
            )
            
            if trend.data_points >= 10:  # Only include trends with sufficient data
                key = f"{service_name}:{operation_name}:{metric_name}"
                planning_data[key] = {
                    "trend_direction": trend.direction.value,
                    "slope": trend.slope,
                    "prediction_1h": trend.prediction_1h,
                    "prediction_24h": trend.prediction_24h,
                    "volatility": trend.volatility,
                    "confidence": trend.r_squared
                }
        
        # Get resource trends
        resource_trends = self.resource_monitor.get_resource_trend()
        
        return {
            "metric_trends": planning_data,
            "resource_trends": resource_trends,
            "recommendations": self._generate_capacity_recommendations(planning_data, resource_trends)
        }
    
    def _generate_capacity_recommendations(self, 
                                          metric_trends: Dict[str, Any], 
                                          resource_trends: Dict[str, Any]) -> List[str]:
        """Generate capacity planning recommendations."""
        recommendations = []
        
        # Check for degrading trends
        degrading_metrics = [
            key for key, trend in metric_trends.items()
            if trend["trend_direction"] in ["degrading", "critical"]
        ]
        
        if degrading_metrics:
            recommendations.append(f"Monitor {len(degrading_metrics)} metrics showing degrading trends")
        
        # Check resource usage
        if 'cpu' in resource_trends:
            cpu_trend = resource_trends['cpu']
            if cpu_trend.direction == TrendDirection.DEGRADING:
                recommendations.append("Consider scaling CPU resources - usage trending upward")
        
        # Check for high volatility
        volatile_metrics = [
            key for key, trend in metric_trends.items()
            if trend["volatility"] > 0.5
        ]
        
        if volatile_metrics:
            recommendations.append(f"Investigate {len(volatile_metrics)} metrics with high volatility")
        
        if not recommendations:
            recommendations.append("System performance trends look stable")
        
        return recommendations


# Global performance monitor instance
global_performance_monitor = PerformanceMonitor()