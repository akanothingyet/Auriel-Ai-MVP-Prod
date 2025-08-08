"""
Database Performance Monitor - Real-time database performance monitoring
=======================================================================

Monitors database performance metrics, query patterns, and resource usage
with intelligent alerting and optimization recommendations.
"""

import logging
import time
import json
import threading
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import psutil
import asyncio

# Import existing database infrastructure
from .postgres_config import PostgreSQLConfig
from .query_optimizer import DatabaseQueryOptimizer
from ..cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class MetricType(Enum):
    """Database metric types"""
    QUERY_PERFORMANCE = "query_performance"
    CONNECTION = "connection"
    RESOURCE_USAGE = "resource_usage"
    LOCK = "lock"
    REPLICATION = "replication"
    INDEX_USAGE = "index_usage"
    TABLE_STATISTICS = "table_statistics"


@dataclass
class PerformanceMetric:
    """Database performance metric"""
    metric_type: MetricType
    name: str
    value: float
    unit: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceAlert:
    """Performance alert"""
    alert_id: str
    severity: AlertSeverity
    metric_type: MetricType
    message: str
    current_value: float
    threshold_value: float
    timestamp: datetime
    resolved: bool = False
    resolution_time: Optional[datetime] = None


@dataclass
class QueryPerformanceSnapshot:
    """Query performance snapshot"""
    query_hash: str
    query_text: str
    calls: int
    total_time_ms: float
    mean_time_ms: float
    rows: int
    hit_percent: float
    timestamp: datetime


class DatabasePerformanceMonitor:
    """
    Real-time database performance monitor with intelligent alerting,
    trend analysis, and optimization recommendations.
    """
    
    # Performance thresholds
    DEFAULT_THRESHOLDS = {
        'slow_query_ms': 1000,
        'connection_usage_percent': 80,
        'cpu_usage_percent': 85,
        'memory_usage_percent': 90,
        'disk_usage_percent': 85,
        'lock_wait_time_ms': 5000,
        'index_hit_ratio_percent': 95,
        'table_bloat_percent': 25,
        'replication_lag_ms': 1000
    }
    
    def __init__(self, 
                 db_config: PostgreSQLConfig,
                 redis_cache: Optional[RedisCache] = None,
                 query_optimizer: Optional[DatabaseQueryOptimizer] = None):
        self.db_config = db_config
        self.redis_cache = redis_cache
        self.query_optimizer = query_optimizer
        
        # Performance monitoring
        self.monitoring_active = False
        self.monitoring_thread = None
        self.monitoring_interval = 30  # seconds
        
        # Metrics storage
        self.current_metrics: Dict[str, PerformanceMetric] = {}
        self.metric_history: List[PerformanceMetric] = []
        self.max_history_size = 10000
        
        # Alert management
        self.active_alerts: Dict[str, PerformanceAlert] = {}
        self.alert_history: List[PerformanceAlert] = []
        self.alert_callbacks: List[callable] = []
        
        # Performance thresholds
        self.thresholds = dict(self.DEFAULT_THRESHOLDS)
        
        # Query performance tracking
        self.query_snapshots: List[QueryPerformanceSnapshot] = []
        self.slow_queries: Dict[str, QueryPerformanceSnapshot] = {}
        
        # Resource usage tracking
        self.resource_stats = {
            'cpu_usage_history': [],
            'memory_usage_history': [],
            'disk_io_history': [],
            'network_io_history': []
        }
        
        # Initialize monitor
        self._initialize_monitor()
        
        logger.info("DatabasePerformanceMonitor initialized")
    
    def _initialize_monitor(self):
        """Initialize the performance monitor"""
        try:
            # Create monitoring schema
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS performance_monitoring
                """)
                
                # Create metrics table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS performance_monitoring.metrics (
                        id SERIAL PRIMARY KEY,
                        metric_type VARCHAR(50) NOT NULL,
                        metric_name VARCHAR(100) NOT NULL,
                        metric_value DOUBLE PRECISION NOT NULL,
                        metric_unit VARCHAR(20),
                        metadata JSONB,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create alerts table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS performance_monitoring.alerts (
                        id SERIAL PRIMARY KEY,
                        alert_id VARCHAR(64) UNIQUE NOT NULL,
                        severity VARCHAR(20) NOT NULL,
                        metric_type VARCHAR(50) NOT NULL,
                        message TEXT NOT NULL,
                        current_value DOUBLE PRECISION NOT NULL,
                        threshold_value DOUBLE PRECISION NOT NULL,
                        resolved BOOLEAN DEFAULT FALSE,
                        resolution_time TIMESTAMP,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create query performance table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS performance_monitoring.query_performance (
                        id SERIAL PRIMARY KEY,
                        query_hash VARCHAR(64) NOT NULL,
                        query_text TEXT NOT NULL,
                        calls BIGINT NOT NULL,
                        total_time_ms DOUBLE PRECISION NOT NULL,
                        mean_time_ms DOUBLE PRECISION NOT NULL,
                        rows_returned BIGINT NOT NULL,
                        hit_percent DOUBLE PRECISION NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create indexes
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_metrics_type_time 
                    ON performance_monitoring.metrics(metric_type, timestamp DESC)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_alerts_severity_resolved 
                    ON performance_monitoring.alerts(severity, resolved, created_at DESC)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_query_perf_hash_time 
                    ON performance_monitoring.query_performance(query_hash, timestamp DESC)
                """)
                
        except Exception as e:
            logger.error(f"Error initializing performance monitor: {e}")
            raise
    
    def start_monitoring(self):
        """Start continuous performance monitoring"""
        if self.monitoring_active:
            logger.warning("Performance monitoring is already active")
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True
        )
        self.monitoring_thread.start()
        
        logger.info("Database performance monitoring started")
    
    def stop_monitoring(self):
        """Stop performance monitoring"""
        self.monitoring_active = False
        
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        
        logger.info("Database performance monitoring stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        logger.info("Performance monitoring loop started")
        
        while self.monitoring_active:
            try:
                # Collect all metrics
                self._collect_database_metrics()
                self._collect_query_performance_metrics()
                self._collect_resource_metrics()
                self._collect_connection_metrics()
                self._collect_lock_metrics()
                self._collect_index_usage_metrics()
                
                # Check for alerts
                self._check_performance_alerts()
                
                # Cleanup old data
                self._cleanup_old_metrics()
                
                # Sleep until next collection
                time.sleep(self.monitoring_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(self.monitoring_interval)
    
    def _collect_database_metrics(self):
        """Collect general database metrics"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Database size
                cursor.execute("""
                    SELECT pg_size_pretty(pg_database_size(current_database())),
                           pg_database_size(current_database())
                """)
                size_pretty, size_bytes = cursor.fetchone()
                
                self._record_metric(
                    MetricType.RESOURCE_USAGE,
                    'database_size_bytes',
                    float(size_bytes),
                    'bytes',
                    {'size_pretty': size_pretty}
                )
                
                # Transaction statistics
                cursor.execute("""
                    SELECT xact_commit, xact_rollback, tup_returned, tup_fetched,
                           tup_inserted, tup_updated, tup_deleted
                    FROM pg_stat_database
                    WHERE datname = current_database()
                """)
                
                stats = cursor.fetchone()
                if stats:
                    commit, rollback, returned, fetched, inserted, updated, deleted = stats
                    
                    self._record_metric(MetricType.QUERY_PERFORMANCE, 'transactions_committed', float(commit), 'count')
                    self._record_metric(MetricType.QUERY_PERFORMANCE, 'transactions_rolled_back', float(rollback), 'count')
                    self._record_metric(MetricType.QUERY_PERFORMANCE, 'tuples_returned', float(returned), 'count')
                    self._record_metric(MetricType.QUERY_PERFORMANCE, 'tuples_fetched', float(fetched), 'count')
                    self._record_metric(MetricType.QUERY_PERFORMANCE, 'tuples_inserted', float(inserted), 'count')
                    self._record_metric(MetricType.QUERY_PERFORMANCE, 'tuples_updated', float(updated), 'count')
                    self._record_metric(MetricType.QUERY_PERFORMANCE, 'tuples_deleted', float(deleted), 'count')
                
                # Cache hit ratio
                cursor.execute("""
                    SELECT 
                        CASE 
                            WHEN blks_hit + blks_read = 0 THEN 100
                            ELSE ROUND(100.0 * blks_hit / (blks_hit + blks_read), 2)
                        END as cache_hit_ratio
                    FROM pg_stat_database
                    WHERE datname = current_database()
                """)
                
                cache_hit_ratio = cursor.fetchone()[0]
                self._record_metric(MetricType.QUERY_PERFORMANCE, 'cache_hit_ratio', float(cache_hit_ratio), 'percent')
                
        except Exception as e:
            logger.error(f"Error collecting database metrics: {e}")
    
    def _collect_query_performance_metrics(self):
        """Collect query performance metrics"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Check if pg_stat_statements is available
                cursor.execute("""
                    SELECT COUNT(*) FROM pg_extension WHERE extname = 'pg_stat_statements'
                """)
                
                if cursor.fetchone()[0] > 0:
                    # Get query statistics
                    cursor.execute("""
                        SELECT 
                            query,
                            calls,
                            total_time,
                            mean_time,
                            rows,
                            CASE WHEN shared_blks_hit + shared_blks_read = 0 THEN 100
                                 ELSE 100.0 * shared_blks_hit / (shared_blks_hit + shared_blks_read)
                            END as hit_percent
                        FROM pg_stat_statements
                        WHERE query NOT LIKE '%pg_stat_statements%'
                        ORDER BY mean_time DESC
                        LIMIT 50
                    """)
                    
                    for row in cursor.fetchall():
                        query_text, calls, total_time, mean_time, rows, hit_percent = row
                        
                        query_hash = self.query_optimizer._hash_query(query_text) if self.query_optimizer else str(hash(query_text))
                        
                        snapshot = QueryPerformanceSnapshot(
                            query_hash=query_hash,
                            query_text=query_text,
                            calls=calls,
                            total_time_ms=total_time,
                            mean_time_ms=mean_time,
                            rows=rows,
                            hit_percent=hit_percent,
                            timestamp=datetime.now()
                        )
                        
                        self.query_snapshots.append(snapshot)
                        
                        # Track slow queries
                        if mean_time > self.thresholds['slow_query_ms']:
                            self.slow_queries[query_hash] = snapshot
                        
                        # Store in database
                        cursor.execute("""
                            INSERT INTO performance_monitoring.query_performance
                            (query_hash, query_text, calls, total_time_ms, mean_time_ms, rows_returned, hit_percent)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """, (query_hash, query_text, calls, total_time, mean_time, rows, hit_percent))
                    
                    # Cleanup old snapshots
                    if len(self.query_snapshots) > 1000:
                        self.query_snapshots = self.query_snapshots[-500:]
                
        except Exception as e:
            logger.error(f"Error collecting query performance metrics: {e}")
    
    def _collect_resource_metrics(self):
        """Collect system resource metrics"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            self._record_metric(MetricType.RESOURCE_USAGE, 'cpu_usage', cpu_percent, 'percent')
            self.resource_stats['cpu_usage_history'].append((datetime.now(), cpu_percent))
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            self._record_metric(MetricType.RESOURCE_USAGE, 'memory_usage', memory_percent, 'percent')
            self._record_metric(MetricType.RESOURCE_USAGE, 'memory_available_gb', memory.available / (1024**3), 'GB')
            self.resource_stats['memory_usage_history'].append((datetime.now(), memory_percent))
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            self._record_metric(MetricType.RESOURCE_USAGE, 'disk_usage', disk_percent, 'percent')
            self._record_metric(MetricType.RESOURCE_USAGE, 'disk_free_gb', disk.free / (1024**3), 'GB')
            
            # Disk I/O
            disk_io = psutil.disk_io_counters()
            if disk_io:
                self._record_metric(MetricType.RESOURCE_USAGE, 'disk_read_mb_per_sec', disk_io.read_bytes / (1024**2), 'MB/s')
                self._record_metric(MetricType.RESOURCE_USAGE, 'disk_write_mb_per_sec', disk_io.write_bytes / (1024**2), 'MB/s')
                self.resource_stats['disk_io_history'].append((datetime.now(), disk_io.read_bytes, disk_io.write_bytes))
            
            # Network I/O
            network_io = psutil.net_io_counters()
            if network_io:
                self._record_metric(MetricType.RESOURCE_USAGE, 'network_bytes_sent_per_sec', network_io.bytes_sent, 'bytes/s')
                self._record_metric(MetricType.RESOURCE_USAGE, 'network_bytes_recv_per_sec', network_io.bytes_recv, 'bytes/s')
                self.resource_stats['network_io_history'].append((datetime.now(), network_io.bytes_sent, network_io.bytes_recv))
            
            # Cleanup old resource history
            cutoff_time = datetime.now() - timedelta(hours=24)
            for stat_type in self.resource_stats:
                self.resource_stats[stat_type] = [
                    item for item in self.resource_stats[stat_type]
                    if len(item) > 0 and item[0] > cutoff_time
                ]
                
        except Exception as e:
            logger.error(f"Error collecting resource metrics: {e}")
    
    def _collect_connection_metrics(self):
        """Collect database connection metrics"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Connection statistics
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_connections,
                        COUNT(CASE WHEN state = 'active' THEN 1 END) as active_connections,
                        COUNT(CASE WHEN state = 'idle' THEN 1 END) as idle_connections,
                        COUNT(CASE WHEN state = 'idle in transaction' THEN 1 END) as idle_in_transaction
                    FROM pg_stat_activity
                    WHERE datname = current_database()
                """)
                
                stats = cursor.fetchone()
                if stats:
                    total, active, idle, idle_in_tx = stats
                    
                    self._record_metric(MetricType.CONNECTION, 'total_connections', float(total), 'count')
                    self._record_metric(MetricType.CONNECTION, 'active_connections', float(active), 'count')
                    self._record_metric(MetricType.CONNECTION, 'idle_connections', float(idle), 'count')
                    self._record_metric(MetricType.CONNECTION, 'idle_in_transaction', float(idle_in_tx), 'count')
                    
                    # Calculate connection usage percentage
                    cursor.execute("SHOW max_connections")
                    max_connections = int(cursor.fetchone()[0])
                    
                    connection_usage_percent = (total / max_connections) * 100
                    self._record_metric(MetricType.CONNECTION, 'connection_usage_percent', connection_usage_percent, 'percent')
                
                # Long-running queries
                cursor.execute("""
                    SELECT COUNT(*) 
                    FROM pg_stat_activity
                    WHERE state = 'active'
                    AND query_start < NOW() - INTERVAL '5 minutes'
                    AND datname = current_database()
                """)
                
                long_running_queries = cursor.fetchone()[0]
                self._record_metric(MetricType.QUERY_PERFORMANCE, 'long_running_queries', float(long_running_queries), 'count')
                
        except Exception as e:
            logger.error(f"Error collecting connection metrics: {e}")
    
    def _collect_lock_metrics(self):
        """Collect database lock metrics"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Lock statistics
                cursor.execute("""
                    SELECT 
                        mode,
                        COUNT(*) as count
                    FROM pg_locks
                    WHERE pid != pg_backend_pid()
                    GROUP BY mode
                """)
                
                lock_stats = dict(cursor.fetchall())
                
                for lock_mode, count in lock_stats.items():
                    self._record_metric(
                        MetricType.LOCK, 
                        f'locks_{lock_mode.lower()}', 
                        float(count), 
                        'count'
                    )
                
                # Blocked queries
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM pg_stat_activity
                    WHERE wait_event_type = 'Lock'
                    AND datname = current_database()
                """)
                
                blocked_queries = cursor.fetchone()[0]
                self._record_metric(MetricType.LOCK, 'blocked_queries', float(blocked_queries), 'count')
                
        except Exception as e:
            logger.error(f"Error collecting lock metrics: {e}")
    
    def _collect_index_usage_metrics(self):
        """Collect index usage metrics"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Index hit ratio
                cursor.execute("""
                    SELECT 
                        CASE 
                            WHEN idx_blks_hit + idx_blks_read = 0 THEN 100
                            ELSE ROUND(100.0 * idx_blks_hit / (idx_blks_hit + idx_blks_read), 2)
                        END as idx_hit_ratio
                    FROM pg_stat_database
                    WHERE datname = current_database()
                """)
                
                idx_hit_ratio = cursor.fetchone()[0]
                self._record_metric(MetricType.INDEX_USAGE, 'index_hit_ratio', float(idx_hit_ratio), 'percent')
                
                # Unused indexes
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM pg_stat_user_indexes
                    WHERE idx_scan = 0
                    AND schemaname = 'public'
                """)
                
                unused_indexes = cursor.fetchone()[0]
                self._record_metric(MetricType.INDEX_USAGE, 'unused_indexes', float(unused_indexes), 'count')
                
        except Exception as e:
            logger.error(f"Error collecting index usage metrics: {e}")
    
    def _record_metric(self, metric_type: MetricType, name: str, value: float, unit: str, metadata: Dict[str, Any] = None):
        """Record a performance metric"""
        metric = PerformanceMetric(
            metric_type=metric_type,
            name=name,
            value=value,
            unit=unit,
            timestamp=datetime.now(),
            metadata=metadata or {}
        )
        
        # Store in current metrics
        metric_key = f"{metric_type.value}:{name}"
        self.current_metrics[metric_key] = metric
        
        # Add to history
        self.metric_history.append(metric)
        
        # Store in database (async)
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO performance_monitoring.metrics
                    (metric_type, metric_name, metric_value, metric_unit, metadata)
                    VALUES (%s, %s, %s, %s, %s)
                """, (metric_type.value, name, value, unit, json.dumps(metadata or {})))
        except Exception as e:
            logger.error(f"Error storing metric {name}: {e}")
    
    def _check_performance_alerts(self):
        """Check for performance alerts based on thresholds"""
        current_time = datetime.now()
        
        # Check various alert conditions
        alert_checks = [
            self._check_slow_query_alerts,
            self._check_resource_alerts,
            self._check_connection_alerts,
            self._check_lock_alerts,
            self._check_index_alerts
        ]
        
        for check_func in alert_checks:
            try:
                check_func(current_time)
            except Exception as e:
                logger.error(f"Error in alert check {check_func.__name__}: {e}")
    
    def _check_slow_query_alerts(self, current_time: datetime):
        """Check for slow query alerts"""
        for query_hash, snapshot in self.slow_queries.items():
            if snapshot.mean_time_ms > self.thresholds['slow_query_ms']:
                alert_id = f"slow_query_{query_hash}"
                
                if alert_id not in self.active_alerts:
                    alert = PerformanceAlert(
                        alert_id=alert_id,
                        severity=AlertSeverity.WARNING if snapshot.mean_time_ms < 5000 else AlertSeverity.ERROR,
                        metric_type=MetricType.QUERY_PERFORMANCE,
                        message=f"Slow query detected: {snapshot.mean_time_ms:.1f}ms average execution time",
                        current_value=snapshot.mean_time_ms,
                        threshold_value=self.thresholds['slow_query_ms'],
                        timestamp=current_time
                    )
                    
                    self._create_alert(alert)
    
    def _check_resource_alerts(self, current_time: datetime):
        """Check for resource usage alerts"""
        resource_checks = [
            ('cpu_usage', 'cpu_usage_percent'),
            ('memory_usage', 'memory_usage_percent'),
            ('disk_usage', 'disk_usage_percent')
        ]
        
        for metric_name, threshold_key in resource_checks:
            metric_key = f"resource_usage:{metric_name}"
            if metric_key in self.current_metrics:
                current_value = self.current_metrics[metric_key].value
                threshold = self.thresholds[threshold_key]
                
                if current_value > threshold:
                    alert_id = f"resource_{metric_name}"
                    
                    if alert_id not in self.active_alerts:
                        severity = AlertSeverity.WARNING if current_value < threshold * 1.1 else AlertSeverity.ERROR
                        
                        alert = PerformanceAlert(
                            alert_id=alert_id,
                            severity=severity,
                            metric_type=MetricType.RESOURCE_USAGE,
                            message=f"High {metric_name.replace('_', ' ')}: {current_value:.1f}%",
                            current_value=current_value,
                            threshold_value=threshold,
                            timestamp=current_time
                        )
                        
                        self._create_alert(alert)
    
    def _check_connection_alerts(self, current_time: datetime):
        """Check for connection-related alerts"""
        conn_usage_key = "connection:connection_usage_percent"
        if conn_usage_key in self.current_metrics:
            current_value = self.current_metrics[conn_usage_key].value
            threshold = self.thresholds['connection_usage_percent']
            
            if current_value > threshold:
                alert_id = "high_connection_usage"
                
                if alert_id not in self.active_alerts:
                    alert = PerformanceAlert(
                        alert_id=alert_id,
                        severity=AlertSeverity.WARNING,
                        metric_type=MetricType.CONNECTION,
                        message=f"High connection usage: {current_value:.1f}%",
                        current_value=current_value,
                        threshold_value=threshold,
                        timestamp=current_time
                    )
                    
                    self._create_alert(alert)
    
    def _check_lock_alerts(self, current_time: datetime):
        """Check for lock-related alerts"""
        blocked_queries_key = "lock:blocked_queries"
        if blocked_queries_key in self.current_metrics:
            current_value = self.current_metrics[blocked_queries_key].value
            
            if current_value > 0:
                alert_id = "blocked_queries"
                
                if alert_id not in self.active_alerts:
                    alert = PerformanceAlert(
                        alert_id=alert_id,
                        severity=AlertSeverity.WARNING,
                        metric_type=MetricType.LOCK,
                        message=f"Blocked queries detected: {int(current_value)} queries waiting for locks",
                        current_value=current_value,
                        threshold_value=0,
                        timestamp=current_time
                    )
                    
                    self._create_alert(alert)
    
    def _check_index_alerts(self, current_time: datetime):
        """Check for index-related alerts"""
        index_hit_key = "index_usage:index_hit_ratio"
        if index_hit_key in self.current_metrics:
            current_value = self.current_metrics[index_hit_key].value
            threshold = self.thresholds['index_hit_ratio_percent']
            
            if current_value < threshold:
                alert_id = "low_index_hit_ratio"
                
                if alert_id not in self.active_alerts:
                    alert = PerformanceAlert(
                        alert_id=alert_id,
                        severity=AlertSeverity.WARNING,
                        metric_type=MetricType.INDEX_USAGE,
                        message=f"Low index hit ratio: {current_value:.1f}%",
                        current_value=current_value,
                        threshold_value=threshold,
                        timestamp=current_time
                    )
                    
                    self._create_alert(alert)
    
    def _create_alert(self, alert: PerformanceAlert):
        """Create and process a new alert"""
        # Add to active alerts
        self.active_alerts[alert.alert_id] = alert
        self.alert_history.append(alert)
        
        # Store in database
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO performance_monitoring.alerts
                    (alert_id, severity, metric_type, message, current_value, threshold_value)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    alert.alert_id,
                    alert.severity.value,
                    alert.metric_type.value,
                    alert.message,
                    alert.current_value,
                    alert.threshold_value
                ))
        except Exception as e:
            logger.error(f"Error storing alert {alert.alert_id}: {e}")
        
        # Trigger alert callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
        
        logger.warning(f"Performance alert: {alert.message} (severity: {alert.severity.value})")
    
    def resolve_alert(self, alert_id: str):
        """Resolve an active alert"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.resolved = True
            alert.resolution_time = datetime.now()
            
            # Update in database
            try:
                with self.db_config.get_cursor() as cursor:
                    cursor.execute("""
                        UPDATE performance_monitoring.alerts
                        SET resolved = TRUE, resolution_time = CURRENT_TIMESTAMP
                        WHERE alert_id = %s
                    """, (alert_id,))
            except Exception as e:
                logger.error(f"Error resolving alert {alert_id}: {e}")
            
            # Remove from active alerts
            del self.active_alerts[alert_id]
            
            logger.info(f"Resolved alert: {alert_id}")
    
    def add_alert_callback(self, callback: callable):
        """Add callback function for alert notifications"""
        self.alert_callbacks.append(callback)
    
    def get_current_performance_summary(self) -> Dict[str, Any]:
        """Get current performance summary"""
        summary = {
            'timestamp': datetime.now().isoformat(),
            'active_alerts_count': len(self.active_alerts),
            'slow_queries_count': len(self.slow_queries),
            'metrics': {}
        }
        
        # Add key metrics
        key_metrics = [
            'resource_usage:cpu_usage',
            'resource_usage:memory_usage',
            'resource_usage:disk_usage',
            'connection:connection_usage_percent',
            'query_performance:cache_hit_ratio',
            'index_usage:index_hit_ratio'
        ]
        
        for metric_key in key_metrics:
            if metric_key in self.current_metrics:
                metric = self.current_metrics[metric_key]
                summary['metrics'][metric.name] = {
                    'value': metric.value,
                    'unit': metric.unit,
                    'timestamp': metric.timestamp.isoformat()
                }
        
        return summary
    
    def get_performance_trends(self, hours: int = 24) -> Dict[str, List[Tuple[datetime, float]]]:
        """Get performance trends over specified time period"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        trends = {}
        
        for metric in self.metric_history:
            if metric.timestamp >= cutoff_time:
                metric_key = f"{metric.metric_type.value}:{metric.name}"
                
                if metric_key not in trends:
                    trends[metric_key] = []
                
                trends[metric_key].append((metric.timestamp, metric.value))
        
        # Sort trends by timestamp
        for metric_key in trends:
            trends[metric_key].sort(key=lambda x: x[0])
        
        return trends
    
    def _cleanup_old_metrics(self):
        """Clean up old metrics from memory"""
        if len(self.metric_history) > self.max_history_size:
            self.metric_history = self.metric_history[-int(self.max_history_size * 0.8):]
        
        # Clean up old alert history
        if len(self.alert_history) > 1000:
            self.alert_history = self.alert_history[-500:]
    
    def cleanup_old_database_data(self, days_to_keep: int = 30):
        """Clean up old performance data from database"""
        try:
            with self.db_config.get_cursor() as cursor:
                # Clean up old metrics
                cursor.execute("""
                    DELETE FROM performance_monitoring.metrics
                    WHERE timestamp < CURRENT_TIMESTAMP - INTERVAL '%s days'
                """, (days_to_keep,))
                
                metrics_deleted = cursor.rowcount
                
                # Clean up old query performance data
                cursor.execute("""
                    DELETE FROM performance_monitoring.query_performance
                    WHERE timestamp < CURRENT_TIMESTAMP - INTERVAL '%s days'
                """, (days_to_keep,))
                
                queries_deleted = cursor.rowcount
                
                # Clean up resolved alerts older than 7 days
                cursor.execute("""
                    DELETE FROM performance_monitoring.alerts
                    WHERE resolved = TRUE 
                    AND resolution_time < CURRENT_TIMESTAMP - INTERVAL '7 days'
                """)
                
                alerts_deleted = cursor.rowcount
                
                logger.info(f"Cleaned up {metrics_deleted} metrics, {queries_deleted} query records, {alerts_deleted} alerts")
                
        except Exception as e:
            logger.error(f"Error cleaning up old performance data: {e}")
    
    def update_thresholds(self, new_thresholds: Dict[str, float]):
        """Update performance alert thresholds"""
        self.thresholds.update(new_thresholds)
        logger.info(f"Updated performance thresholds: {new_thresholds}")
    
    def get_monitor_stats(self) -> Dict[str, Any]:
        """Get performance monitor statistics"""
        return {
            'monitoring_active': self.monitoring_active,
            'monitoring_interval_seconds': self.monitoring_interval,
            'total_metrics_collected': len(self.metric_history),
            'current_metrics_count': len(self.current_metrics),
            'active_alerts_count': len(self.active_alerts),
            'total_alerts_generated': len(self.alert_history),
            'slow_queries_tracked': len(self.slow_queries),
            'query_snapshots_count': len(self.query_snapshots),
            'thresholds': dict(self.thresholds)
        }