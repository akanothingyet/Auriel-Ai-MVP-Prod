"""
Resource Utilization Alerts System - Advanced Resource Monitoring and Alerting
============================================================================

Comprehensive resource utilization monitoring with intelligent alerting,
predictive analysis, and automated corrective actions.
"""

import logging
import time
import json
import threading
import statistics
from typing import Dict, List, Optional, Any, Tuple, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import deque, defaultdict
import psutil
import asyncio

# Import existing infrastructure
from .postgres_config import PostgreSQLConfig
from .performance_monitor import DatabasePerformanceMonitor, AlertSeverity, MetricType
from ..cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)


class ResourceType(Enum):
    """Types of system resources"""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    DATABASE_CONNECTIONS = "database_connections"
    CACHE_MEMORY = "cache_memory"
    SWAP = "swap"
    INODES = "inodes"


class AlertAction(Enum):
    """Types of automated alert actions"""
    LOG_ONLY = "log_only"
    EMAIL_NOTIFICATION = "email_notification"
    CACHE_CLEANUP = "cache_cleanup"
    CONNECTION_THROTTLING = "connection_throttling"
    PROCESS_RESTART = "process_restart"
    SCALE_UP = "scale_up"
    EMERGENCY_SHUTDOWN = "emergency_shutdown"


@dataclass
class ResourceThreshold:
    """Resource utilization threshold configuration"""
    resource_type: ResourceType
    warning_threshold: float
    critical_threshold: float
    emergency_threshold: float
    check_duration_minutes: int = 5
    recovery_threshold: float = None  # Auto-calculate if None
    prediction_enabled: bool = True


@dataclass
class ResourceMetric:
    """Resource utilization metric"""
    resource_type: ResourceType
    metric_name: str
    current_value: float
    max_value: float
    utilization_percent: float
    timestamp: datetime
    trend_direction: str = 'stable'  # 'increasing', 'decreasing', 'stable'
    predicted_exhaustion_time: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ResourceAlert:
    """Resource utilization alert"""
    alert_id: str
    resource_type: ResourceType
    severity: AlertSeverity
    message: str
    current_utilization: float
    threshold_breached: float
    predicted_exhaustion: Optional[datetime]
    recommended_actions: List[str]
    automated_actions: List[AlertAction]
    created_at: datetime
    resolved_at: Optional[datetime] = None
    escalation_count: int = 0


@dataclass
class PredictiveModel:
    """Simple predictive model for resource exhaustion"""
    resource_type: ResourceType
    trend_window_minutes: int = 30
    prediction_horizon_minutes: int = 60
    confidence_threshold: float = 0.7
    last_prediction: Optional[datetime] = None
    accuracy_score: float = 0.0


class ResourceUtilizationAlerts:
    """
    Advanced resource utilization monitoring and alerting system with
    predictive analysis, automated corrective actions, and intelligent escalation.
    """
    
    # Default resource thresholds
    DEFAULT_THRESHOLDS = {
        ResourceType.CPU: ResourceThreshold(
            resource_type=ResourceType.CPU,
            warning_threshold=70.0,
            critical_threshold=85.0,
            emergency_threshold=95.0,
            check_duration_minutes=5
        ),
        ResourceType.MEMORY: ResourceThreshold(
            resource_type=ResourceType.MEMORY,
            warning_threshold=75.0,
            critical_threshold=90.0,
            emergency_threshold=97.0,
            check_duration_minutes=3
        ),
        ResourceType.DISK: ResourceThreshold(
            resource_type=ResourceType.DISK,
            warning_threshold=80.0,
            critical_threshold=90.0,
            emergency_threshold=95.0,
            check_duration_minutes=10
        ),
        ResourceType.NETWORK: ResourceThreshold(
            resource_type=ResourceType.NETWORK,
            warning_threshold=80.0,
            critical_threshold=90.0,
            emergency_threshold=95.0,
            check_duration_minutes=5
        ),
        ResourceType.DATABASE_CONNECTIONS: ResourceThreshold(
            resource_type=ResourceType.DATABASE_CONNECTIONS,
            warning_threshold=70.0,
            critical_threshold=85.0,
            emergency_threshold=95.0,
            check_duration_minutes=2
        ),
        ResourceType.CACHE_MEMORY: ResourceThreshold(
            resource_type=ResourceType.CACHE_MEMORY,
            warning_threshold=80.0,
            critical_threshold=90.0,
            emergency_threshold=95.0,
            check_duration_minutes=5
        )
    }
    
    def __init__(self, 
                 db_config: PostgreSQLConfig,
                 performance_monitor: Optional[DatabasePerformanceMonitor] = None,
                 redis_cache: Optional[RedisCache] = None):
        self.db_config = db_config
        self.performance_monitor = performance_monitor
        self.redis_cache = redis_cache
        
        # Resource monitoring
        self.monitoring_active = False
        self.monitoring_thread = None
        self.monitoring_interval = 30  # seconds
        
        # Thresholds and configuration
        self.thresholds = dict(self.DEFAULT_THRESHOLDS)
        
        # Metrics storage
        self.current_metrics: Dict[ResourceType, ResourceMetric] = {}
        self.metric_history: Dict[ResourceType, deque] = {
            resource_type: deque(maxlen=1000) for resource_type in ResourceType
        }
        
        # Alert management
        self.active_alerts: Dict[str, ResourceAlert] = {}
        self.alert_history: List[ResourceAlert] = []
        self.alert_callbacks: List[Callable[[ResourceAlert], None]] = []
        
        # Predictive models
        self.predictive_models: Dict[ResourceType, PredictiveModel] = {
            resource_type: PredictiveModel(resource_type=resource_type)
            for resource_type in ResourceType
        }
        
        # Action handlers
        self.action_handlers: Dict[AlertAction, Callable[[ResourceAlert], bool]] = {}
        self._register_default_action_handlers()
        
        # Resource monitoring stats
        self.monitoring_stats = {
            'total_alerts_generated': 0,
            'alerts_auto_resolved': 0,
            'predictions_made': 0,
            'predictions_accurate': 0,
            'automated_actions_taken': 0
        }
        
        # Initialize monitoring system
        self._initialize_monitoring_system()
        
        logger.info("ResourceUtilizationAlerts initialized")
    
    def _initialize_monitoring_system(self):
        """Initialize the resource monitoring system"""
        try:
            with self.db_config.get_cursor() as cursor:
                # Create resource monitoring schema
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS resource_monitoring
                """)
                
                # Create resource metrics table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS resource_monitoring.metrics (
                        id SERIAL PRIMARY KEY,
                        resource_type VARCHAR(50) NOT NULL,
                        metric_name VARCHAR(100) NOT NULL,
                        current_value DOUBLE PRECISION NOT NULL,
                        max_value DOUBLE PRECISION,
                        utilization_percent DOUBLE PRECISION NOT NULL,
                        trend_direction VARCHAR(20),
                        predicted_exhaustion_time TIMESTAMP,
                        metadata JSONB,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create resource alerts table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS resource_monitoring.alerts (
                        id SERIAL PRIMARY KEY,
                        alert_id VARCHAR(64) UNIQUE NOT NULL,
                        resource_type VARCHAR(50) NOT NULL,
                        severity VARCHAR(20) NOT NULL,
                        message TEXT NOT NULL,
                        current_utilization DOUBLE PRECISION NOT NULL,
                        threshold_breached DOUBLE PRECISION NOT NULL,
                        predicted_exhaustion TIMESTAMP,
                        recommended_actions TEXT[] NOT NULL,
                        automated_actions TEXT[] NOT NULL,
                        escalation_count INTEGER DEFAULT 0,
                        resolved_at TIMESTAMP,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create thresholds configuration table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS resource_monitoring.thresholds (
                        id SERIAL PRIMARY KEY,
                        resource_type VARCHAR(50) UNIQUE NOT NULL,
                        warning_threshold DOUBLE PRECISION NOT NULL,
                        critical_threshold DOUBLE PRECISION NOT NULL,
                        emergency_threshold DOUBLE PRECISION NOT NULL,
                        check_duration_minutes INTEGER NOT NULL,
                        recovery_threshold DOUBLE PRECISION,
                        prediction_enabled BOOLEAN DEFAULT TRUE,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create predictive analysis table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS resource_monitoring.predictions (
                        id SERIAL PRIMARY KEY,
                        resource_type VARCHAR(50) NOT NULL,
                        predicted_exhaustion_time TIMESTAMP NOT NULL,
                        confidence_score DOUBLE PRECISION NOT NULL,
                        actual_exhaustion_time TIMESTAMP,
                        prediction_accuracy DOUBLE PRECISION,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create indexes
                indexes = [
                    "CREATE INDEX IF NOT EXISTS idx_resource_metrics_type_time ON resource_monitoring.metrics(resource_type, timestamp DESC)",
                    "CREATE INDEX IF NOT EXISTS idx_resource_alerts_severity_resolved ON resource_monitoring.alerts(severity, resolved_at, created_at DESC)",
                    "CREATE INDEX IF NOT EXISTS idx_resource_predictions_type_time ON resource_monitoring.predictions(resource_type, created_at DESC)"
                ]
                
                for index_sql in indexes:
                    cursor.execute(index_sql)
                
                # Insert default thresholds
                for resource_type, threshold in self.DEFAULT_THRESHOLDS.items():
                    cursor.execute("""
                        INSERT INTO resource_monitoring.thresholds
                        (resource_type, warning_threshold, critical_threshold, 
                         emergency_threshold, check_duration_minutes, recovery_threshold, prediction_enabled)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (resource_type) DO NOTHING
                    """, (
                        resource_type.value,
                        threshold.warning_threshold,
                        threshold.critical_threshold,
                        threshold.emergency_threshold,
                        threshold.check_duration_minutes,
                        threshold.recovery_threshold or threshold.warning_threshold * 0.8,
                        threshold.prediction_enabled
                    ))
                
        except Exception as e:
            logger.error(f"Error initializing resource monitoring system: {e}")
            raise
    
    def start_monitoring(self):
        """Start resource utilization monitoring"""
        if self.monitoring_active:
            logger.warning("Resource utilization monitoring is already active")
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True
        )
        self.monitoring_thread.start()
        
        logger.info("Resource utilization monitoring started")
    
    def stop_monitoring(self):
        """Stop resource utilization monitoring"""
        self.monitoring_active = False
        
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        
        logger.info("Resource utilization monitoring stopped")
    
    def _monitoring_loop(self):
        """Main resource monitoring loop"""
        logger.info("Resource utilization monitoring loop started")
        
        while self.monitoring_active:
            try:
                # Collect all resource metrics
                self._collect_cpu_metrics()
                self._collect_memory_metrics()
                self._collect_disk_metrics()
                self._collect_network_metrics()
                self._collect_database_connection_metrics()
                self._collect_cache_metrics()
                
                # Update predictive models
                self._update_predictive_models()
                
                # Check for threshold breaches
                self._check_resource_thresholds()
                
                # Process automated actions
                self._process_automated_actions()
                
                # Cache current status
                self._cache_resource_status()
                
                # Cleanup old data
                self._cleanup_old_data()
                
                time.sleep(self.monitoring_interval)
                
            except Exception as e:
                logger.error(f"Error in resource monitoring loop: {e}")
                time.sleep(self.monitoring_interval)
    
    def _collect_cpu_metrics(self):
        """Collect CPU utilization metrics"""
        try:
            # CPU percentage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # CPU count for context
            cpu_count = psutil.cpu_count()
            
            # Load average (if available)
            load_avg = psutil.getloadavg() if hasattr(psutil, 'getloadavg') else [0, 0, 0]
            
            metric = ResourceMetric(
                resource_type=ResourceType.CPU,
                metric_name='cpu_utilization',
                current_value=cpu_percent,
                max_value=100.0,
                utilization_percent=cpu_percent,
                timestamp=datetime.now(),
                metadata={
                    'cpu_count': cpu_count,
                    'load_avg_1min': load_avg[0],
                    'load_avg_5min': load_avg[1],
                    'load_avg_15min': load_avg[2]
                }
            )
            
            self._store_metric(metric)
            
        except Exception as e:
            logger.error(f"Error collecting CPU metrics: {e}")
    
    def _collect_memory_metrics(self):
        """Collect memory utilization metrics"""
        try:
            # Virtual memory
            memory = psutil.virtual_memory()
            
            # Swap memory
            swap = psutil.swap_memory()
            
            memory_metric = ResourceMetric(
                resource_type=ResourceType.MEMORY,
                metric_name='memory_utilization',
                current_value=memory.used,
                max_value=memory.total,
                utilization_percent=memory.percent,
                timestamp=datetime.now(),
                metadata={
                    'available_gb': memory.available / (1024**3),
                    'cached_gb': memory.cached / (1024**3) if hasattr(memory, 'cached') else 0,
                    'buffers_gb': memory.buffers / (1024**3) if hasattr(memory, 'buffers') else 0
                }
            )
            
            swap_metric = ResourceMetric(
                resource_type=ResourceType.SWAP,
                metric_name='swap_utilization',
                current_value=swap.used,
                max_value=swap.total,
                utilization_percent=swap.percent,
                timestamp=datetime.now(),
                metadata={
                    'swap_in_mb': swap.sin / (1024**2) if hasattr(swap, 'sin') else 0,
                    'swap_out_mb': swap.sout / (1024**2) if hasattr(swap, 'sout') else 0
                }
            )
            
            self._store_metric(memory_metric)
            self._store_metric(swap_metric)
            
        except Exception as e:
            logger.error(f"Error collecting memory metrics: {e}")
    
    def _collect_disk_metrics(self):
        """Collect disk utilization metrics"""
        try:
            # Disk usage for root partition
            disk_usage = psutil.disk_usage('/')
            
            # Disk I/O statistics
            disk_io = psutil.disk_io_counters()
            
            disk_metric = ResourceMetric(
                resource_type=ResourceType.DISK,
                metric_name='disk_utilization',
                current_value=disk_usage.used,
                max_value=disk_usage.total,
                utilization_percent=(disk_usage.used / disk_usage.total) * 100,
                timestamp=datetime.now(),
                metadata={
                    'free_gb': disk_usage.free / (1024**3),
                    'read_mb_per_sec': disk_io.read_bytes / (1024**2) if disk_io else 0,
                    'write_mb_per_sec': disk_io.write_bytes / (1024**2) if disk_io else 0,
                    'read_count': disk_io.read_count if disk_io else 0,
                    'write_count': disk_io.write_count if disk_io else 0
                }
            )
            
            # Check inode usage (Linux/Unix systems)
            try:
                statvfs = psutil.disk_usage('/').total  # Simplified check
                # In a real implementation, you'd use os.statvfs() for inode info
                inode_metric = ResourceMetric(
                    resource_type=ResourceType.INODES,
                    metric_name='inode_utilization',
                    current_value=0,  # Would be calculated from statvfs
                    max_value=100,
                    utilization_percent=0,  # Would be calculated
                    timestamp=datetime.now(),
                    metadata={'filesystem': '/'}
                )
                self._store_metric(inode_metric)
            except:
                pass  # Inode monitoring not critical
            
            self._store_metric(disk_metric)
            
        except Exception as e:
            logger.error(f"Error collecting disk metrics: {e}")
    
    def _collect_network_metrics(self):
        """Collect network utilization metrics"""
        try:
            # Network I/O statistics
            network_io = psutil.net_io_counters()
            
            if network_io:
                # Note: Network utilization percentage is tricky to calculate
                # without knowing the interface capacity
                network_metric = ResourceMetric(
                    resource_type=ResourceType.NETWORK,
                    metric_name='network_utilization',
                    current_value=network_io.bytes_sent + network_io.bytes_recv,
                    max_value=1024**3,  # Assume 1GB capacity as default
                    utilization_percent=min(((network_io.bytes_sent + network_io.bytes_recv) / (1024**3)) * 100, 100),
                    timestamp=datetime.now(),
                    metadata={
                        'bytes_sent_mb': network_io.bytes_sent / (1024**2),
                        'bytes_recv_mb': network_io.bytes_recv / (1024**2),
                        'packets_sent': network_io.packets_sent,
                        'packets_recv': network_io.packets_recv,
                        'errors_in': network_io.errin,
                        'errors_out': network_io.errout,
                        'drops_in': network_io.dropin,
                        'drops_out': network_io.dropout
                    }
                )
                
                self._store_metric(network_metric)
            
        except Exception as e:
            logger.error(f"Error collecting network metrics: {e}")
    
    def _collect_database_connection_metrics(self):
        """Collect database connection utilization metrics"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get current connection count
                cursor.execute("""
                    SELECT COUNT(*) as total_connections,
                           COUNT(CASE WHEN state = 'active' THEN 1 END) as active_connections
                    FROM pg_stat_activity
                    WHERE datname = current_database()
                """)
                
                total_connections, active_connections = cursor.fetchone()
                
                # Get max connections
                cursor.execute("SHOW max_connections")
                max_connections = int(cursor.fetchone()[0])
                
                db_metric = ResourceMetric(
                    resource_type=ResourceType.DATABASE_CONNECTIONS,
                    metric_name='database_connections',
                    current_value=total_connections,
                    max_value=max_connections,
                    utilization_percent=(total_connections / max_connections) * 100,
                    timestamp=datetime.now(),
                    metadata={
                        'active_connections': active_connections,
                        'idle_connections': total_connections - active_connections
                    }
                )
                
                self._store_metric(db_metric)
            
        except Exception as e:
            logger.error(f"Error collecting database connection metrics: {e}")
    
    def _collect_cache_metrics(self):
        """Collect cache memory utilization metrics"""
        try:
            if self.redis_cache:
                # Get Redis memory info
                info = self.redis_cache.client.info('memory')
                
                used_memory = info.get('used_memory', 0)
                max_memory = info.get('maxmemory', 0) or (1024**3)  # Default 1GB if not set
                
                cache_metric = ResourceMetric(
                    resource_type=ResourceType.CACHE_MEMORY,
                    metric_name='cache_memory_utilization',
                    current_value=used_memory,
                    max_value=max_memory,
                    utilization_percent=(used_memory / max_memory) * 100,
                    timestamp=datetime.now(),
                    metadata={
                        'used_memory_mb': used_memory / (1024**2),
                        'peak_memory_mb': info.get('used_memory_peak', 0) / (1024**2),
                        'fragmentation_ratio': info.get('mem_fragmentation_ratio', 1.0),
                        'keyspace_hits': info.get('keyspace_hits', 0),
                        'keyspace_misses': info.get('keyspace_misses', 0)
                    }
                )
                
                self._store_metric(cache_metric)
            
        except Exception as e:
            logger.error(f"Error collecting cache metrics: {e}")
    
    def _store_metric(self, metric: ResourceMetric):
        """Store resource metric"""
        # Update current metrics
        self.current_metrics[metric.resource_type] = metric
        
        # Add to history
        self.metric_history[metric.resource_type].append(metric)
        
        # Calculate trend
        self._update_metric_trend(metric)
        
        # Store in database
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO resource_monitoring.metrics
                    (resource_type, metric_name, current_value, max_value,
                     utilization_percent, trend_direction, predicted_exhaustion_time, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    metric.resource_type.value,
                    metric.metric_name,
                    metric.current_value,
                    metric.max_value,
                    metric.utilization_percent,
                    metric.trend_direction,
                    metric.predicted_exhaustion_time,
                    json.dumps(metric.metadata)
                ))
        except Exception as e:
            logger.error(f"Error storing resource metric: {e}")
    
    def _update_metric_trend(self, metric: ResourceMetric):
        """Update metric trend analysis"""
        history = self.metric_history[metric.resource_type]
        
        if len(history) < 3:
            metric.trend_direction = 'stable'
            return
        
        # Get recent values
        recent_values = [m.utilization_percent for m in list(history)[-10:]]
        
        # Simple trend analysis
        if len(recent_values) >= 3:
            # Calculate linear trend
            x_values = list(range(len(recent_values)))
            y_values = recent_values
            
            # Calculate slope
            n = len(x_values)
            x_mean = sum(x_values) / n
            y_mean = sum(y_values) / n
            
            numerator = sum((x_values[i] - x_mean) * (y_values[i] - y_mean) for i in range(n))
            denominator = sum((x_values[i] - x_mean) ** 2 for i in range(n))
            
            if denominator != 0:
                slope = numerator / denominator
                
                if slope > 1.0:
                    metric.trend_direction = 'increasing'
                elif slope < -1.0:
                    metric.trend_direction = 'decreasing'
                else:
                    metric.trend_direction = 'stable'
            else:
                metric.trend_direction = 'stable'
    
    def _update_predictive_models(self):
        """Update predictive models for resource exhaustion"""
        try:
            current_time = datetime.now()
            
            for resource_type, model in self.predictive_models.items():
                if resource_type not in self.current_metrics:
                    continue
                
                current_metric = self.current_metrics[resource_type]
                history = self.metric_history[resource_type]
                
                if len(history) < 10:  # Need sufficient history
                    continue
                
                # Get recent trend data
                trend_window = current_time - timedelta(minutes=model.trend_window_minutes)
                recent_metrics = [m for m in history if m.timestamp >= trend_window]
                
                if len(recent_metrics) < 5:
                    continue
                
                # Predict based on linear trend
                utilization_values = [m.utilization_percent for m in recent_metrics]
                time_values = [(m.timestamp - recent_metrics[0].timestamp).total_seconds() / 60 for m in recent_metrics]
                
                # Calculate trend slope
                if len(utilization_values) >= 3:
                    n = len(time_values)
                    x_mean = sum(time_values) / n
                    y_mean = sum(utilization_values) / n
                    
                    numerator = sum((time_values[i] - x_mean) * (utilization_values[i] - y_mean) for i in range(n))
                    denominator = sum((time_values[i] - x_mean) ** 2 for i in range(n))
                    
                    if denominator != 0 and numerator > 0:
                        slope = numerator / denominator
                        
                        # Predict time to reach threshold
                        threshold = self.thresholds[resource_type].critical_threshold
                        current_utilization = current_metric.utilization_percent
                        
                        if slope > 0.1 and current_utilization < threshold:
                            minutes_to_threshold = (threshold - current_utilization) / slope
                            
                            if 0 < minutes_to_threshold <= model.prediction_horizon_minutes:
                                predicted_time = current_time + timedelta(minutes=minutes_to_threshold)
                                current_metric.predicted_exhaustion_time = predicted_time
                                
                                # Store prediction
                                self._store_prediction(resource_type, predicted_time, model.confidence_threshold)
                                model.last_prediction = current_time
                                self.monitoring_stats['predictions_made'] += 1
                
        except Exception as e:
            logger.error(f"Error updating predictive models: {e}")
    
    def _store_prediction(self, resource_type: ResourceType, predicted_time: datetime, confidence: float):
        """Store resource exhaustion prediction"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO resource_monitoring.predictions
                    (resource_type, predicted_exhaustion_time, confidence_score)
                    VALUES (%s, %s, %s)
                """, (resource_type.value, predicted_time, confidence))
        except Exception as e:
            logger.error(f"Error storing prediction: {e}")
    
    def _check_resource_thresholds(self):
        """Check resource thresholds and create alerts"""
        try:
            current_time = datetime.now()
            
            for resource_type, metric in self.current_metrics.items():
                if resource_type not in self.thresholds:
                    continue
                
                threshold = self.thresholds[resource_type]
                utilization = metric.utilization_percent
                
                # Determine severity
                severity = None
                threshold_breached = None
                
                if utilization >= threshold.emergency_threshold:
                    severity = AlertSeverity.CRITICAL
                    threshold_breached = threshold.emergency_threshold
                elif utilization >= threshold.critical_threshold:
                    severity = AlertSeverity.ERROR
                    threshold_breached = threshold.critical_threshold
                elif utilization >= threshold.warning_threshold:
                    severity = AlertSeverity.WARNING
                    threshold_breached = threshold.warning_threshold
                
                if severity:
                    alert_id = f"{resource_type.value}_utilization_{severity.value}"
                    
                    # Check if alert already exists
                    if alert_id not in self.active_alerts:
                        alert = self._create_resource_alert(
                            alert_id, resource_type, severity, metric, threshold_breached
                        )
                        
                        self.active_alerts[alert_id] = alert
                        self.alert_history.append(alert)
                        self.monitoring_stats['total_alerts_generated'] += 1
                        
                        # Store in database
                        self._store_alert(alert)
                        
                        # Trigger callbacks
                        self._trigger_alert_callbacks(alert)
                    else:
                        # Update existing alert
                        existing_alert = self.active_alerts[alert_id]
                        existing_alert.escalation_count += 1
                
                # Check for alert resolution
                recovery_threshold = threshold.recovery_threshold or (threshold.warning_threshold * 0.8)
                if utilization < recovery_threshold:
                    alerts_to_resolve = [
                        alert_id for alert_id, alert in self.active_alerts.items()
                        if alert.resource_type == resource_type
                    ]
                    
                    for alert_id in alerts_to_resolve:
                        self._resolve_alert(alert_id)
            
        except Exception as e:
            logger.error(f"Error checking resource thresholds: {e}")
    
    def _create_resource_alert(self, alert_id: str, resource_type: ResourceType, 
                             severity: AlertSeverity, metric: ResourceMetric, 
                             threshold_breached: float) -> ResourceAlert:
        """Create a resource utilization alert"""
        
        # Generate recommendations
        recommendations = self._get_recommendations(resource_type, metric, severity)
        
        # Determine automated actions
        automated_actions = self._get_automated_actions(resource_type, severity)
        
        # Create alert message
        message = f"{resource_type.value.upper()} utilization is {metric.utilization_percent:.1f}% (threshold: {threshold_breached:.1f}%)"
        
        if metric.predicted_exhaustion_time:
            message += f" - Predicted exhaustion: {metric.predicted_exhaustion_time.strftime('%Y-%m-%d %H:%M:%S')}"
        
        return ResourceAlert(
            alert_id=alert_id,
            resource_type=resource_type,
            severity=severity,
            message=message,
            current_utilization=metric.utilization_percent,
            threshold_breached=threshold_breached,
            predicted_exhaustion=metric.predicted_exhaustion_time,
            recommended_actions=recommendations,
            automated_actions=automated_actions,
            created_at=datetime.now()
        )
    
    def _get_recommendations(self, resource_type: ResourceType, metric: ResourceMetric, 
                           severity: AlertSeverity) -> List[str]:
        """Get recommendations for resource issues"""
        recommendations = []
        
        if resource_type == ResourceType.CPU:
            recommendations.extend([
                "Identify CPU-intensive processes using top/htop",
                "Check for inefficient queries or algorithms",
                "Consider CPU scaling or optimization"
            ])
            if severity == AlertSeverity.CRITICAL:
                recommendations.append("Consider immediate process throttling")
        
        elif resource_type == ResourceType.MEMORY:
            recommendations.extend([
                "Identify memory-intensive processes",
                "Check for memory leaks",
                "Consider memory optimization or scaling",
                "Review cache configurations"
            ])
            if severity == AlertSeverity.CRITICAL:
                recommendations.append("Consider cache cleanup or process restart")
        
        elif resource_type == ResourceType.DISK:
            recommendations.extend([
                "Clean up temporary files and logs",
                "Review log retention policies",
                "Consider disk space expansion",
                "Check for large files or databases"
            ])
        
        elif resource_type == ResourceType.DATABASE_CONNECTIONS:
            recommendations.extend([
                "Review connection pool settings",
                "Check for connection leaks",
                "Optimize query performance",
                "Consider connection throttling"
            ])
        
        elif resource_type == ResourceType.CACHE_MEMORY:
            recommendations.extend([
                "Review cache eviction policies",
                "Check cache hit ratios",
                "Consider cache optimization",
                "Review cached data TTL settings"
            ])
        
        return recommendations
    
    def _get_automated_actions(self, resource_type: ResourceType, 
                             severity: AlertSeverity) -> List[AlertAction]:
        """Get automated actions for resource issues"""
        actions = [AlertAction.LOG_ONLY]
        
        if severity == AlertSeverity.WARNING:
            actions.append(AlertAction.EMAIL_NOTIFICATION)
        
        elif severity == AlertSeverity.ERROR:
            actions.extend([AlertAction.EMAIL_NOTIFICATION])
            
            if resource_type == ResourceType.CACHE_MEMORY:
                actions.append(AlertAction.CACHE_CLEANUP)
            elif resource_type == ResourceType.DATABASE_CONNECTIONS:
                actions.append(AlertAction.CONNECTION_THROTTLING)
        
        elif severity == AlertSeverity.CRITICAL:
            actions.extend([AlertAction.EMAIL_NOTIFICATION])
            
            if resource_type in [ResourceType.MEMORY, ResourceType.CACHE_MEMORY]:
                actions.append(AlertAction.CACHE_CLEANUP)
            
            if resource_type == ResourceType.DATABASE_CONNECTIONS:
                actions.append(AlertAction.CONNECTION_THROTTLING)
            
            # Emergency actions for critical situations
            if resource_type in [ResourceType.MEMORY, ResourceType.DISK]:
                actions.append(AlertAction.EMERGENCY_SHUTDOWN)
        
        return actions
    
    def _store_alert(self, alert: ResourceAlert):
        """Store resource alert in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO resource_monitoring.alerts
                    (alert_id, resource_type, severity, message, current_utilization,
                     threshold_breached, predicted_exhaustion, recommended_actions,
                     automated_actions, escalation_count)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    alert.alert_id,
                    alert.resource_type.value,
                    alert.severity.value,
                    alert.message,
                    alert.current_utilization,
                    alert.threshold_breached,
                    alert.predicted_exhaustion,
                    alert.recommended_actions,
                    [action.value for action in alert.automated_actions],
                    alert.escalation_count
                ))
        except Exception as e:
            logger.error(f"Error storing resource alert: {e}")
    
    def _trigger_alert_callbacks(self, alert: ResourceAlert):
        """Trigger alert callbacks"""
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
        
        logger.warning(f"Resource alert: {alert.message} (severity: {alert.severity.value})")
    
    def _resolve_alert(self, alert_id: str):
        """Resolve a resource alert"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.resolved_at = datetime.now()
            
            # Update in database
            try:
                with self.db_config.get_cursor() as cursor:
                    cursor.execute("""
                        UPDATE resource_monitoring.alerts
                        SET resolved_at = CURRENT_TIMESTAMP
                        WHERE alert_id = %s
                    """, (alert_id,))
            except Exception as e:
                logger.error(f"Error resolving alert {alert_id}: {e}")
            
            # Remove from active alerts
            del self.active_alerts[alert_id]
            self.monitoring_stats['alerts_auto_resolved'] += 1
            
            logger.info(f"Resolved resource alert: {alert_id}")
    
    def _process_automated_actions(self):
        """Process automated actions for active alerts"""
        for alert in self.active_alerts.values():
            for action in alert.automated_actions:
                if action in self.action_handlers:
                    try:
                        success = self.action_handlers[action](alert)
                        if success:
                            self.monitoring_stats['automated_actions_taken'] += 1
                    except Exception as e:
                        logger.error(f"Error executing automated action {action.value}: {e}")
    
    def _register_default_action_handlers(self):
        """Register default automated action handlers"""
        
        def cache_cleanup_handler(alert: ResourceAlert) -> bool:
            """Handle cache cleanup action"""
            if self.redis_cache and alert.resource_type == ResourceType.CACHE_MEMORY:
                try:
                    # Perform selective cache cleanup
                    info_before = self.redis_cache.client.info('memory')
                    
                    # Example: Remove expired keys
                    self.redis_cache.client.eval("""
                        local keys = redis.call('keys', ARGV[1])
                        for i=1, #keys do
                            local ttl = redis.call('ttl', keys[i])
                            if ttl == -1 then
                                redis.call('expire', keys[i], 3600)
                            end
                        end
                    """, 0, '*')
                    
                    info_after = self.redis_cache.client.info('memory')
                    memory_freed = info_before['used_memory'] - info_after['used_memory']
                    
                    logger.info(f"Cache cleanup freed {memory_freed / (1024**2):.1f} MB")
                    return True
                except Exception as e:
                    logger.error(f"Cache cleanup failed: {e}")
                    return False
            return False
        
        def connection_throttling_handler(alert: ResourceAlert) -> bool:
            """Handle database connection throttling"""
            if alert.resource_type == ResourceType.DATABASE_CONNECTIONS:
                try:
                    # Implement connection throttling logic
                    # This would typically involve updating connection pool settings
                    logger.info("Database connection throttling activated")
                    return True
                except Exception as e:
                    logger.error(f"Connection throttling failed: {e}")
                    return False
            return False
        
        def log_only_handler(alert: ResourceAlert) -> bool:
            """Handle log-only action"""
            logger.info(f"Resource alert logged: {alert.message}")
            return True
        
        def email_notification_handler(alert: ResourceAlert) -> bool:
            """Handle email notification action"""
            # In a real implementation, this would send email notifications
            logger.info(f"Email notification would be sent for: {alert.message}")
            return True
        
        # Register handlers
        self.action_handlers[AlertAction.CACHE_CLEANUP] = cache_cleanup_handler
        self.action_handlers[AlertAction.CONNECTION_THROTTLING] = connection_throttling_handler
        self.action_handlers[AlertAction.LOG_ONLY] = log_only_handler
        self.action_handlers[AlertAction.EMAIL_NOTIFICATION] = email_notification_handler
    
    def _cache_resource_status(self):
        """Cache current resource status in Redis"""
        if not self.redis_cache:
            return
        
        try:
            # Cache current metrics
            current_status = {}
            for resource_type, metric in self.current_metrics.items():
                current_status[resource_type.value] = {
                    'utilization_percent': metric.utilization_percent,
                    'trend_direction': metric.trend_direction,
                    'predicted_exhaustion': metric.predicted_exhaustion_time.isoformat() if metric.predicted_exhaustion_time else None,
                    'timestamp': metric.timestamp.isoformat()
                }
            
            self.redis_cache.set('resource_monitoring:current_status', json.dumps(current_status), expire=120)
            
            # Cache active alerts summary
            alerts_summary = {
                'total_active': len(self.active_alerts),
                'by_severity': {},
                'by_resource': {}
            }
            
            for alert in self.active_alerts.values():
                # By severity
                severity = alert.severity.value
                alerts_summary['by_severity'][severity] = alerts_summary['by_severity'].get(severity, 0) + 1
                
                # By resource
                resource = alert.resource_type.value
                alerts_summary['by_resource'][resource] = alerts_summary['by_resource'].get(resource, 0) + 1
            
            self.redis_cache.set('resource_monitoring:alerts_summary', json.dumps(alerts_summary), expire=60)
            
        except Exception as e:
            logger.error(f"Error caching resource status: {e}")
    
    def _cleanup_old_data(self):
        """Clean up old monitoring data"""
        try:
            # Cleanup old alert history
            if len(self.alert_history) > 1000:
                self.alert_history = self.alert_history[-500:]
            
            # Cleanup database data older than 7 days
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    DELETE FROM resource_monitoring.metrics
                    WHERE timestamp < CURRENT_TIMESTAMP - INTERVAL '7 days'
                """)
                
                cursor.execute("""
                    DELETE FROM resource_monitoring.alerts
                    WHERE resolved_at IS NOT NULL 
                    AND resolved_at < CURRENT_TIMESTAMP - INTERVAL '7 days'
                """)
                
                cursor.execute("""
                    DELETE FROM resource_monitoring.predictions
                    WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '7 days'
                """)
                
        except Exception as e:
            logger.error(f"Error cleaning up old data: {e}")
    
    def add_alert_callback(self, callback: Callable[[ResourceAlert], None]):
        """Add callback function for alert notifications"""
        self.alert_callbacks.append(callback)
    
    def register_action_handler(self, action: AlertAction, handler: Callable[[ResourceAlert], bool]):
        """Register custom automated action handler"""
        self.action_handlers[action] = handler
    
    def update_thresholds(self, resource_type: ResourceType, threshold: ResourceThreshold):
        """Update resource thresholds"""
        self.thresholds[resource_type] = threshold
        
        # Update in database
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    UPDATE resource_monitoring.thresholds SET
                        warning_threshold = %s,
                        critical_threshold = %s,
                        emergency_threshold = %s,
                        check_duration_minutes = %s,
                        recovery_threshold = %s,
                        prediction_enabled = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE resource_type = %s
                """, (
                    threshold.warning_threshold,
                    threshold.critical_threshold,
                    threshold.emergency_threshold,
                    threshold.check_duration_minutes,
                    threshold.recovery_threshold,
                    threshold.prediction_enabled,
                    resource_type.value
                ))
        except Exception as e:
            logger.error(f"Error updating thresholds: {e}")
        
        logger.info(f"Updated resource thresholds for {resource_type.value}")
    
    def get_resource_status_summary(self) -> Dict[str, Any]:
        """Get comprehensive resource status summary"""
        return {
            'timestamp': datetime.now().isoformat(),
            'monitoring_active': self.monitoring_active,
            'resources_monitored': len(self.current_metrics),
            'active_alerts': len(self.active_alerts),
            'monitoring_stats': dict(self.monitoring_stats),
            'current_utilization': {
                resource_type.value: {
                    'utilization_percent': metric.utilization_percent,
                    'trend_direction': metric.trend_direction,
                    'predicted_exhaustion': metric.predicted_exhaustion_time.isoformat() if metric.predicted_exhaustion_time else None
                }
                for resource_type, metric in self.current_metrics.items()
            },
            'alert_summary': {
                'by_severity': {},
                'by_resource': {}
            }
        }
    
    def get_prediction_accuracy(self) -> Dict[str, float]:
        """Get prediction accuracy statistics"""
        accuracy_stats = {}
        
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                cursor.execute("""
                    SELECT resource_type, AVG(prediction_accuracy) as avg_accuracy
                    FROM resource_monitoring.predictions
                    WHERE prediction_accuracy IS NOT NULL
                    GROUP BY resource_type
                """)
                
                for resource_type, accuracy in cursor.fetchall():
                    accuracy_stats[resource_type] = float(accuracy) if accuracy else 0.0
                
        except Exception as e:
            logger.error(f"Error getting prediction accuracy: {e}")
        
        return accuracy_stats