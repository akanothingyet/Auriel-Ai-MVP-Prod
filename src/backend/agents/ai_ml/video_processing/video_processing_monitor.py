"""
Video Processing Monitoring System for Auriel AI
================================================

Comprehensive monitoring and metrics tracking system for video processing pipeline:
- Real-time performance monitoring
- Resource utilization tracking
- Quality metrics and analytics
- Error detection and alerting
- Performance optimization insights
- Dashboard data aggregation

Designed for production-scale monitoring with enterprise-level observability.
"""

import asyncio
import logging
import time
import json
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import statistics
from collections import defaultdict, deque
import psutil
import socket

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Types of metrics tracked."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"


class AlertLevel(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class MetricPoint:
    """Individual metric data point."""
    timestamp: datetime
    value: float
    labels: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Metric:
    """Metric definition and data."""
    name: str
    metric_type: MetricType
    description: str
    unit: str
    data_points: deque = field(default_factory=lambda: deque(maxlen=1000))
    labels: Dict[str, str] = field(default_factory=dict)
    
    def add_point(self, value: float, labels: Optional[Dict[str, str]] = None, metadata: Optional[Dict[str, Any]] = None):
        """Add a data point to the metric."""
        point = MetricPoint(
            timestamp=datetime.now(),
            value=value,
            labels=labels or {},
            metadata=metadata or {}
        )
        self.data_points.append(point)
    
    def get_latest_value(self) -> Optional[float]:
        """Get the most recent metric value."""
        if self.data_points:
            return self.data_points[-1].value
        return None
    
    def get_average(self, time_window: Optional[timedelta] = None) -> Optional[float]:
        """Get average value within time window."""
        if not self.data_points:
            return None
        
        cutoff_time = datetime.now() - time_window if time_window else None
        relevant_points = [
            point.value for point in self.data_points
            if not cutoff_time or point.timestamp >= cutoff_time
        ]
        
        return statistics.mean(relevant_points) if relevant_points else None


@dataclass
class Alert:
    """Alert definition and tracking."""
    alert_id: str
    name: str
    description: str
    level: AlertLevel
    metric_name: str
    condition: str  # e.g., "value > 0.9", "rate < 0.5"
    threshold: float
    duration: timedelta
    
    # State tracking
    is_active: bool = False
    first_triggered: Optional[datetime] = None
    last_triggered: Optional[datetime] = None
    trigger_count: int = 0
    
    def check_condition(self, metric_value: float) -> bool:
        """Check if alert condition is met."""
        if ">" in self.condition:
            return metric_value > self.threshold
        elif "<" in self.condition:
            return metric_value < self.threshold
        elif "==" in self.condition:
            return abs(metric_value - self.threshold) < 0.001
        elif "!=" in self.condition:
            return abs(metric_value - self.threshold) >= 0.001
        return False


@dataclass
class ProcessingStats:
    """Processing statistics for a time period."""
    time_period: str
    total_jobs: int = 0
    successful_jobs: int = 0
    failed_jobs: int = 0
    average_processing_time: float = 0.0
    total_processing_time: float = 0.0
    throughput_jobs_per_hour: float = 0.0
    
    # Quality metrics
    average_quality_score: float = 0.0
    quality_distribution: Dict[str, int] = field(default_factory=dict)
    
    # Platform metrics
    platform_distribution: Dict[str, int] = field(default_factory=dict)
    platform_success_rates: Dict[str, float] = field(default_factory=dict)
    
    # Resource metrics
    average_cpu_usage: float = 0.0
    average_memory_usage: float = 0.0
    average_gpu_usage: float = 0.0
    peak_resource_usage: Dict[str, float] = field(default_factory=dict)


class VideoProcessingMonitor:
    """
    Comprehensive monitoring system for video processing pipeline.
    
    Features:
    - Real-time metrics collection and aggregation
    - Performance analytics and insights
    - Resource utilization monitoring
    - Quality tracking and analytics
    - Alert system with configurable thresholds
    - Dashboard data preparation
    - Export capabilities for external monitoring systems
    """
    
    def __init__(self, 
                 video_pipeline=None,
                 export_engine=None,
                 batch_coordinator=None,
                 gpu_accelerator=None):
        """Initialize the monitoring system."""
        
        # Processing system references
        self.video_pipeline = video_pipeline
        self.export_engine = export_engine
        self.batch_coordinator = batch_coordinator
        self.gpu_accelerator = gpu_accelerator
        
        # Metrics storage
        self.metrics: Dict[str, Metric] = {}
        self.alerts: Dict[str, Alert] = {}
        self.alert_callbacks: List[Callable] = []
        
        # Statistics storage
        self.hourly_stats: deque = deque(maxlen=24 * 7)  # Keep 7 days of hourly stats
        self.daily_stats: deque = deque(maxlen=30)  # Keep 30 days of daily stats
        self.current_hour_stats = ProcessingStats("current_hour")
        self.current_day_stats = ProcessingStats("current_day")
        
        # System information
        self.system_info = self._collect_system_info()
        
        # Monitoring control
        self.monitoring_active = False
        self.monitoring_thread = None
        self.collection_interval = 10.0  # seconds
        
        # Initialize metrics
        self._initialize_metrics()
        self._initialize_alerts()
        
        # Start monitoring
        self.start_monitoring()
        
        logger.info("Video Processing Monitor initialized")
        logger.info(f"System: {self.system_info['platform']} with {self.system_info['cpu_count']} CPUs")
    
    def _collect_system_info(self) -> Dict[str, Any]:
        """Collect system information."""
        return {
            'hostname': socket.gethostname(),
            'platform': psutil.OPERATING_SYSTEM if hasattr(psutil, 'OPERATING_SYSTEM') else 'unknown',
            'cpu_count': psutil.cpu_count(),
            'memory_total_gb': psutil.virtual_memory().total / (1024**3),
            'disk_total_gb': psutil.disk_usage('/').total / (1024**3),
            'python_version': f"{psutil.sys.version_info.major}.{psutil.sys.version_info.minor}",
            'monitoring_start_time': datetime.now().isoformat()
        }
    
    def _initialize_metrics(self):
        """Initialize standard metrics."""
        
        # Processing pipeline metrics
        self.register_metric(
            "video_processing_jobs_total",
            MetricType.COUNTER,
            "Total number of video processing jobs",
            "jobs"
        )
        
        self.register_metric(
            "video_processing_jobs_successful",
            MetricType.COUNTER,
            "Number of successful video processing jobs",
            "jobs"
        )
        
        self.register_metric(
            "video_processing_jobs_failed",
            MetricType.COUNTER,
            "Number of failed video processing jobs",
            "jobs"
        )
        
        self.register_metric(
            "video_processing_duration_seconds",
            MetricType.HISTOGRAM,
            "Video processing duration",
            "seconds"
        )
        
        self.register_metric(
            "video_processing_queue_size",
            MetricType.GAUGE,
            "Number of jobs in processing queue",
            "jobs"
        )
        
        # Export metrics
        self.register_metric(
            "video_exports_total",
            MetricType.COUNTER,
            "Total number of video exports",
            "exports"
        )
        
        self.register_metric(
            "video_exports_by_platform",
            MetricType.COUNTER,
            "Video exports by platform",
            "exports"
        )
        
        self.register_metric(
            "export_duration_seconds",
            MetricType.HISTOGRAM,
            "Export processing duration",
            "seconds"
        )
        
        # Batch processing metrics
        self.register_metric(
            "batch_jobs_total",
            MetricType.COUNTER,
            "Total number of batch jobs",
            "batches"
        )
        
        self.register_metric(
            "batch_processing_duration_seconds",
            MetricType.HISTOGRAM,
            "Batch processing duration",
            "seconds"
        )
        
        self.register_metric(
            "active_batches",
            MetricType.GAUGE,
            "Number of active batch jobs",
            "batches"
        )
        
        # Resource utilization metrics
        self.register_metric(
            "cpu_usage_percent",
            MetricType.GAUGE,
            "CPU utilization percentage",
            "percent"
        )
        
        self.register_metric(
            "memory_usage_percent",
            MetricType.GAUGE,
            "Memory utilization percentage",
            "percent"
        )
        
        self.register_metric(
            "gpu_usage_percent",
            MetricType.GAUGE,
            "GPU utilization percentage",
            "percent"
        )
        
        self.register_metric(
            "disk_usage_percent",
            MetricType.GAUGE,
            "Disk utilization percentage",
            "percent"
        )
        
        # Quality metrics
        self.register_metric(
            "video_quality_score",
            MetricType.HISTOGRAM,
            "Video quality assessment scores",
            "score"
        )
        
        self.register_metric(
            "viral_potential_score",
            MetricType.HISTOGRAM,
            "Viral potential prediction scores",
            "score"
        )
        
        # AI system metrics
        self.register_metric(
            "ai_systems_active",
            MetricType.GAUGE,
            "Number of active AI systems",
            "systems"
        )
        
        self.register_metric(
            "ai_processing_duration_seconds",
            MetricType.HISTOGRAM,
            "AI processing duration",
            "seconds"
        )
        
        # Error metrics
        self.register_metric(
            "processing_errors_total",
            MetricType.COUNTER,
            "Total processing errors",
            "errors"
        )
        
        self.register_metric(
            "system_errors_total",
            MetricType.COUNTER,
            "Total system errors",
            "errors"
        )
    
    def _initialize_alerts(self):
        """Initialize standard alerts."""
        
        # High failure rate alert
        self.register_alert(
            "high_failure_rate",
            "High Processing Failure Rate",
            "Processing failure rate is above acceptable threshold",
            AlertLevel.WARNING,
            "video_processing_jobs_failed",
            "rate > 0.2",  # 20% failure rate
            0.2,
            timedelta(minutes=5)
        )
        
        # Queue backup alert
        self.register_alert(
            "queue_backup",
            "Processing Queue Backup",
            "Processing queue has too many pending jobs",
            AlertLevel.WARNING,
            "video_processing_queue_size",
            "value > 10",
            10,
            timedelta(minutes=2)
        )
        
        # Resource exhaustion alerts
        self.register_alert(
            "high_cpu_usage",
            "High CPU Usage",
            "CPU usage is critically high",
            AlertLevel.ERROR,
            "cpu_usage_percent",
            "value > 90",
            90,
            timedelta(minutes=5)
        )
        
        self.register_alert(
            "high_memory_usage",
            "High Memory Usage",
            "Memory usage is critically high",
            AlertLevel.ERROR,
            "memory_usage_percent",
            "value > 85",
            85,
            timedelta(minutes=3)
        )
        
        self.register_alert(
            "disk_space_low",
            "Low Disk Space",
            "Available disk space is running low",
            AlertLevel.WARNING,
            "disk_usage_percent",
            "value > 80",
            80,
            timedelta(minutes=10)
        )
        
        # Processing performance alerts
        self.register_alert(
            "slow_processing",
            "Slow Processing Performance",
            "Video processing is taking longer than expected",
            AlertLevel.WARNING,
            "video_processing_duration_seconds",
            "avg > 300",  # 5 minutes average
            300,
            timedelta(minutes=10)
        )
        
        # AI system alerts
        self.register_alert(
            "ai_systems_degraded",
            "AI Systems Degraded",
            "Some AI systems are not responding",
            AlertLevel.ERROR,
            "ai_systems_active",
            "value < 12",  # Less than 12 out of 16 systems
            12,
            timedelta(minutes=2)
        )
    
    def register_metric(self, name: str, metric_type: MetricType, description: str, unit: str, labels: Optional[Dict[str, str]] = None):
        """Register a new metric."""
        metric = Metric(
            name=name,
            metric_type=metric_type,
            description=description,
            unit=unit,
            labels=labels or {}
        )
        self.metrics[name] = metric
        logger.debug(f"Registered metric: {name}")
    
    def register_alert(self, alert_id: str, name: str, description: str, level: AlertLevel, 
                      metric_name: str, condition: str, threshold: float, duration: timedelta):
        """Register a new alert."""
        alert = Alert(
            alert_id=alert_id,
            name=name,
            description=description,
            level=level,
            metric_name=metric_name,
            condition=condition,
            threshold=threshold,
            duration=duration
        )
        self.alerts[alert_id] = alert
        logger.debug(f"Registered alert: {alert_id}")
    
    def record_metric(self, name: str, value: float, labels: Optional[Dict[str, str]] = None, metadata: Optional[Dict[str, Any]] = None):
        """Record a metric value."""
        if name in self.metrics:
            self.metrics[name].add_point(value, labels, metadata)
        else:
            logger.warning(f"Attempted to record unknown metric: {name}")
    
    def start_monitoring(self):
        """Start the monitoring system."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True,
            name="VideoProcessingMonitor"
        )
        self.monitoring_thread.start()
        logger.info("Video processing monitoring started")
    
    def stop_monitoring(self):
        """Stop the monitoring system."""
        self.monitoring_active = False
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5.0)
        logger.info("Video processing monitoring stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop."""
        last_hour = datetime.now().hour
        last_day = datetime.now().date()
        
        while self.monitoring_active:
            try:
                # Collect system metrics
                self._collect_system_metrics()
                
                # Collect processing metrics
                self._collect_processing_metrics()
                
                # Check alerts
                self._check_alerts()
                
                # Update statistics
                current_hour = datetime.now().hour
                current_day = datetime.now().date()
                
                if current_hour != last_hour:
                    self._finalize_hourly_stats()
                    last_hour = current_hour
                
                if current_day != last_day:
                    self._finalize_daily_stats()
                    last_day = current_day
                
                # Sleep until next collection
                time.sleep(self.collection_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(self.collection_interval * 2)  # Longer sleep on error
    
    def _collect_system_metrics(self):
        """Collect system resource metrics."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=None)
            self.record_metric("cpu_usage_percent", cpu_percent)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            self.record_metric("memory_usage_percent", memory_percent)
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            self.record_metric("disk_usage_percent", disk_percent)
            
            # GPU usage (if available)
            if self.gpu_accelerator:
                gpu_stats = self.gpu_accelerator.monitor_gpu_usage()
                gpu_percent = gpu_stats.get('gpu_utilization', 0.0)
                self.record_metric("gpu_usage_percent", gpu_percent)
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
    
    def _collect_processing_metrics(self):
        """Collect video processing metrics."""
        try:
            # Video processing pipeline metrics
            if self.video_pipeline:
                pipeline_status = self.video_pipeline.get_pipeline_status()
                
                self.record_metric("video_processing_queue_size", pipeline_status.get('queued_jobs', 0))
                self.record_metric("active_video_jobs", pipeline_status.get('active_jobs', 0))
                
                # Performance metrics from pipeline
                perf_metrics = pipeline_status.get('performance_metrics', {})
                if 'success_rate' in perf_metrics:
                    success_rate = perf_metrics['success_rate']
                    failure_rate = 1.0 - success_rate
                    self.record_metric("processing_failure_rate", failure_rate)
                
                if 'average_processing_time' in perf_metrics:
                    avg_time = perf_metrics['average_processing_time']
                    self.record_metric("video_processing_duration_seconds", avg_time)
            
            # Export engine metrics
            if self.export_engine:
                export_metrics = self.export_engine.get_export_performance_metrics()
                
                if 'overall_metrics' in export_metrics:
                    overall = export_metrics['overall_metrics']
                    self.record_metric("video_exports_total", overall.get('total_exports', 0))
                    self.record_metric("export_success_rate", overall.get('success_rate', 0.0))
                    self.record_metric("export_duration_seconds", overall.get('average_export_time', 0.0))
                
                # Platform-specific metrics
                if 'platform_breakdown' in export_metrics:
                    for platform, stats in export_metrics['platform_breakdown'].items():
                        self.record_metric(
                            "video_exports_by_platform",
                            stats.get('total_exports', 0),
                            labels={'platform': platform}
                        )
            
            # Batch processing metrics
            if self.batch_coordinator:
                batch_metrics = self.batch_coordinator.get_performance_metrics()
                
                if 'batch_statistics' in batch_metrics:
                    batch_stats = batch_metrics['batch_statistics']
                    self.record_metric("batch_jobs_total", batch_stats.get('total_batches_processed', 0))
                    self.record_metric("batch_processing_duration_seconds", batch_stats.get('average_batch_processing_time', 0.0))
                
                self.record_metric("active_batches", batch_metrics.get('active_batches', 0))
                
                # Resource utilization from batch coordinator
                resource_util = batch_metrics.get('resource_utilization', {})
                if resource_util:
                    self.record_metric("batch_cpu_threads_used", resource_util.get('cpu_threads_used', 0))
                    self.record_metric("batch_gpu_slots_used", resource_util.get('gpu_slots_used', 0))
            
        except Exception as e:
            logger.error(f"Error collecting processing metrics: {e}")
    
    def _check_alerts(self):
        """Check all registered alerts."""
        for alert_id, alert in self.alerts.items():
            try:
                if alert.metric_name not in self.metrics:
                    continue
                
                metric = self.metrics[alert.metric_name]
                
                # Get appropriate metric value based on condition
                if "avg" in alert.condition:
                    metric_value = metric.get_average(alert.duration)
                else:
                    metric_value = metric.get_latest_value()
                
                if metric_value is None:
                    continue
                
                # Check condition
                condition_met = alert.check_condition(metric_value)
                
                if condition_met:
                    if not alert.is_active:
                        # New alert
                        alert.is_active = True
                        alert.first_triggered = datetime.now()
                        alert.last_triggered = datetime.now()
                        alert.trigger_count = 1
                        
                        self._trigger_alert(alert, metric_value)
                    else:
                        # Existing alert - update timestamp
                        alert.last_triggered = datetime.now()
                        alert.trigger_count += 1
                else:
                    if alert.is_active:
                        # Alert resolved
                        alert.is_active = False
                        self._resolve_alert(alert, metric_value)
                
            except Exception as e:
                logger.error(f"Error checking alert {alert_id}: {e}")
    
    def _trigger_alert(self, alert: Alert, metric_value: float):
        """Trigger an alert."""
        alert_data = {
            'alert_id': alert.alert_id,
            'name': alert.name,
            'description': alert.description,
            'level': alert.level.value,
            'metric_name': alert.metric_name,
            'metric_value': metric_value,
            'threshold': alert.threshold,
            'triggered_at': alert.first_triggered.isoformat(),
            'action': 'triggered'
        }
        
        logger.warning(f"🚨 ALERT TRIGGERED: {alert.name} - {alert.description}")
        logger.warning(f"   Metric: {alert.metric_name} = {metric_value} (threshold: {alert.threshold})")
        
        # Call alert callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert_data)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
        
        # Record alert metric
        self.record_metric("alerts_triggered_total", 1, labels={'alert_id': alert.alert_id, 'level': alert.level.value})
    
    def _resolve_alert(self, alert: Alert, metric_value: float):
        """Resolve an alert."""
        alert_data = {
            'alert_id': alert.alert_id,
            'name': alert.name,
            'description': alert.description,
            'level': alert.level.value,
            'metric_name': alert.metric_name,
            'metric_value': metric_value,
            'threshold': alert.threshold,
            'resolved_at': datetime.now().isoformat(),
            'duration_seconds': (datetime.now() - alert.first_triggered).total_seconds(),
            'trigger_count': alert.trigger_count,
            'action': 'resolved'
        }
        
        logger.info(f"✅ ALERT RESOLVED: {alert.name}")
        logger.info(f"   Duration: {alert_data['duration_seconds']:.1f}s, Triggers: {alert.trigger_count}")
        
        # Call alert callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert_data)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
        
        # Record resolution metric
        self.record_metric("alerts_resolved_total", 1, labels={'alert_id': alert.alert_id, 'level': alert.level.value})
    
    def _finalize_hourly_stats(self):
        """Finalize statistics for the completed hour."""
        # Move current hour stats to historical
        self.current_hour_stats.time_period = f"{datetime.now().strftime('%Y-%m-%d %H')}:00"
        self.hourly_stats.append(self.current_hour_stats)
        
        # Start new hour stats
        self.current_hour_stats = ProcessingStats("current_hour")
        
        logger.debug(f"Finalized hourly stats: {self.hourly_stats[-1].time_period}")
    
    def _finalize_daily_stats(self):
        """Finalize statistics for the completed day."""
        # Aggregate hourly stats for the day
        day_stats = ProcessingStats(f"{datetime.now().strftime('%Y-%m-%d')}")
        
        # Aggregate from last 24 hourly stats
        recent_hours = list(self.hourly_stats)[-24:]
        if recent_hours:
            day_stats.total_jobs = sum(h.total_jobs for h in recent_hours)
            day_stats.successful_jobs = sum(h.successful_jobs for h in recent_hours)
            day_stats.failed_jobs = sum(h.failed_jobs for h in recent_hours)
            day_stats.total_processing_time = sum(h.total_processing_time for h in recent_hours)
            
            if day_stats.total_jobs > 0:
                day_stats.average_processing_time = day_stats.total_processing_time / day_stats.total_jobs
            
            # Calculate throughput
            day_stats.throughput_jobs_per_hour = day_stats.total_jobs / 24.0
        
        self.daily_stats.append(day_stats)
        logger.debug(f"Finalized daily stats: {day_stats.time_period}")
    
    def add_alert_callback(self, callback: Callable):
        """Add a callback for alert notifications."""
        self.alert_callbacks.append(callback)
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current metric values."""
        current_metrics = {}
        
        for name, metric in self.metrics.items():
            latest_value = metric.get_latest_value()
            if latest_value is not None:
                current_metrics[name] = {
                    'value': latest_value,
                    'type': metric.metric_type.value,
                    'unit': metric.unit,
                    'description': metric.description,
                    'timestamp': metric.data_points[-1].timestamp.isoformat() if metric.data_points else None
                }
        
        return current_metrics
    
    def get_metric_history(self, metric_name: str, time_window: Optional[timedelta] = None) -> List[Dict[str, Any]]:
        """Get metric history within time window."""
        if metric_name not in self.metrics:
            return []
        
        metric = self.metrics[metric_name]
        cutoff_time = datetime.now() - time_window if time_window else None
        
        history = []
        for point in metric.data_points:
            if not cutoff_time or point.timestamp >= cutoff_time:
                history.append({
                    'timestamp': point.timestamp.isoformat(),
                    'value': point.value,
                    'labels': point.labels,
                    'metadata': point.metadata
                })
        
        return history
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get all currently active alerts."""
        active_alerts = []
        
        for alert in self.alerts.values():
            if alert.is_active:
                active_alerts.append({
                    'alert_id': alert.alert_id,
                    'name': alert.name,
                    'description': alert.description,
                    'level': alert.level.value,
                    'metric_name': alert.metric_name,
                    'threshold': alert.threshold,
                    'first_triggered': alert.first_triggered.isoformat() if alert.first_triggered else None,
                    'last_triggered': alert.last_triggered.isoformat() if alert.last_triggered else None,
                    'trigger_count': alert.trigger_count,
                    'duration_seconds': (datetime.now() - alert.first_triggered).total_seconds() if alert.first_triggered else 0
                })
        
        return active_alerts
    
    def get_processing_statistics(self, time_period: str = "current") -> Dict[str, Any]:
        """Get processing statistics for specified time period."""
        if time_period == "current_hour":
            stats = self.current_hour_stats
        elif time_period == "current_day":
            stats = self.current_day_stats
        elif time_period == "last_24_hours":
            # Aggregate last 24 hourly stats
            recent_hours = list(self.hourly_stats)[-24:]
            stats = self._aggregate_stats(recent_hours, "last_24_hours")
        elif time_period == "last_7_days":
            # Aggregate last 7 daily stats
            recent_days = list(self.daily_stats)[-7:]
            stats = self._aggregate_stats(recent_days, "last_7_days")
        else:
            stats = self.current_hour_stats
        
        return asdict(stats)
    
    def _aggregate_stats(self, stat_periods: List[ProcessingStats], period_name: str) -> ProcessingStats:
        """Aggregate statistics from multiple periods."""
        aggregated = ProcessingStats(period_name)
        
        if not stat_periods:
            return aggregated
        
        aggregated.total_jobs = sum(s.total_jobs for s in stat_periods)
        aggregated.successful_jobs = sum(s.successful_jobs for s in stat_periods)
        aggregated.failed_jobs = sum(s.failed_jobs for s in stat_periods)
        aggregated.total_processing_time = sum(s.total_processing_time for s in stat_periods)
        
        if aggregated.total_jobs > 0:
            aggregated.average_processing_time = aggregated.total_processing_time / aggregated.total_jobs
        
        # Calculate throughput based on period
        hours = len(stat_periods)
        if period_name == "last_7_days":
            hours *= 24  # Convert days to hours
        
        if hours > 0:
            aggregated.throughput_jobs_per_hour = aggregated.total_jobs / hours
        
        return aggregated
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive data for monitoring dashboard."""
        return {
            'system_info': self.system_info,
            'current_metrics': self.get_current_metrics(),
            'active_alerts': self.get_active_alerts(),
            'processing_stats': {
                'current_hour': self.get_processing_statistics("current_hour"),
                'last_24_hours': self.get_processing_statistics("last_24_hours"),
                'last_7_days': self.get_processing_statistics("last_7_days")
            },
            'resource_utilization': {
                'cpu': self.metrics.get('cpu_usage_percent', Metric('', MetricType.GAUGE, '', '')).get_latest_value(),
                'memory': self.metrics.get('memory_usage_percent', Metric('', MetricType.GAUGE, '', '')).get_latest_value(),
                'gpu': self.metrics.get('gpu_usage_percent', Metric('', MetricType.GAUGE, '', '')).get_latest_value(),
                'disk': self.metrics.get('disk_usage_percent', Metric('', MetricType.GAUGE, '', '')).get_latest_value()
            },
            'performance_trends': {
                'hourly_throughput': [
                    {
                        'time': stats.time_period,
                        'jobs_per_hour': stats.throughput_jobs_per_hour,
                        'success_rate': stats.successful_jobs / stats.total_jobs if stats.total_jobs > 0 else 0
                    }
                    for stats in list(self.hourly_stats)[-24:]  # Last 24 hours
                ]
            },
            'health_status': self._get_health_status(),
            'last_updated': datetime.now().isoformat()
        }
    
    def _get_health_status(self) -> Dict[str, str]:
        """Get overall health status of the system."""
        health = {
            'overall': 'healthy',
            'processing_pipeline': 'healthy',
            'export_engine': 'healthy',
            'batch_coordinator': 'healthy',
            'resources': 'healthy',
            'alerts': 'healthy'
        }
        
        # Check for critical alerts
        critical_alerts = [a for a in self.alerts.values() if a.is_active and a.level == AlertLevel.CRITICAL]
        if critical_alerts:
            health['overall'] = 'critical'
            health['alerts'] = 'critical'
        
        # Check for error alerts
        error_alerts = [a for a in self.alerts.values() if a.is_active and a.level == AlertLevel.ERROR]
        if error_alerts:
            if health['overall'] == 'healthy':
                health['overall'] = 'degraded'
            health['alerts'] = 'degraded'
        
        # Check resource utilization
        cpu_usage = self.metrics.get('cpu_usage_percent', Metric('', MetricType.GAUGE, '', '')).get_latest_value()
        memory_usage = self.metrics.get('memory_usage_percent', Metric('', MetricType.GAUGE, '', '')).get_latest_value()
        
        if cpu_usage and cpu_usage > 90:
            health['resources'] = 'critical'
            if health['overall'] == 'healthy':
                health['overall'] = 'critical'
        elif cpu_usage and cpu_usage > 75:
            health['resources'] = 'degraded'
            if health['overall'] == 'healthy':
                health['overall'] = 'degraded'
        
        if memory_usage and memory_usage > 85:
            health['resources'] = 'critical'
            if health['overall'] == 'healthy':
                health['overall'] = 'critical'
        elif memory_usage and memory_usage > 70:
            health['resources'] = 'degraded'
            if health['overall'] == 'healthy':
                health['overall'] = 'degraded'
        
        return health
    
    def export_metrics(self, format_type: str = "json", time_window: Optional[timedelta] = None) -> str:
        """Export metrics in specified format."""
        if format_type.lower() == "json":
            return self._export_json(time_window)
        elif format_type.lower() == "prometheus":
            return self._export_prometheus(time_window)
        else:
            raise ValueError(f"Unsupported export format: {format_type}")
    
    def _export_json(self, time_window: Optional[timedelta] = None) -> str:
        """Export metrics in JSON format."""
        export_data = {
            'timestamp': datetime.now().isoformat(),
            'system_info': self.system_info,
            'metrics': {}
        }
        
        for name, metric in self.metrics.items():
            history = self.get_metric_history(name, time_window)
            export_data['metrics'][name] = {
                'description': metric.description,
                'type': metric.metric_type.value,
                'unit': metric.unit,
                'labels': metric.labels,
                'data_points': history
            }
        
        return json.dumps(export_data, indent=2)
    
    def _export_prometheus(self, time_window: Optional[timedelta] = None) -> str:
        """Export metrics in Prometheus format."""
        lines = []
        lines.append(f"# Exported at {datetime.now().isoformat()}")
        lines.append("")
        
        for name, metric in self.metrics.items():
            # Add help and type comments
            lines.append(f"# HELP {name} {metric.description}")
            lines.append(f"# TYPE {name} {metric.metric_type.value}")
            
            # Add latest value
            latest_value = metric.get_latest_value()
            if latest_value is not None:
                label_str = ""
                if metric.labels:
                    label_pairs = [f'{k}="{v}"' for k, v in metric.labels.items()]
                    label_str = "{" + ",".join(label_pairs) + "}"
                
                lines.append(f"{name}{label_str} {latest_value}")
            
            lines.append("")
        
        return "\n".join(lines)
    
    def cleanup(self):
        """Cleanup monitoring resources."""
        logger.info("Cleaning up Video Processing Monitor...")
        self.stop_monitoring()
        logger.info("Video Processing Monitor cleanup completed")


# Global monitor instance
_monitor_instance = None

def get_video_processing_monitor() -> VideoProcessingMonitor:
    """Get the global video processing monitor instance."""
    global _monitor_instance
    if _monitor_instance is None:
        _monitor_instance = VideoProcessingMonitor()
    return _monitor_instance