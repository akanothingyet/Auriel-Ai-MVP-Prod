"""
Query Performance Monitoring Dashboard
=====================================

Comprehensive dashboard for monitoring database query performance,
tracking slow queries, analyzing execution patterns, and providing
real-time insights into database optimization opportunities.
"""

import logging
import time
import json
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import asyncio
from collections import defaultdict, deque

from .postgres_config import PostgreSQLConfig
from .query_rewriting_engine import QueryRewritingEngine

logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Alert severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class QueryPerformanceMetric:
    """Individual query performance metric"""
    query_hash: str
    query_text: str
    execution_time_ms: float
    rows_examined: int
    rows_returned: int
    timestamp: datetime
    database_name: str
    user_name: str
    plan_cost: float
    plan_rows: int
    buffer_hits: int
    buffer_misses: int


@dataclass
class PerformanceAlert:
    """Performance alert definition"""
    alert_id: str
    severity: AlertSeverity
    title: str
    description: str
    metric_value: float
    threshold: float
    query_hash: Optional[str]
    timestamp: datetime
    acknowledged: bool = False


@dataclass
class DashboardMetrics:
    """Dashboard summary metrics"""
    total_queries_24h: int
    avg_execution_time_24h: float
    slow_queries_count: int
    cache_hit_ratio: float
    active_connections: int
    database_size_gb: float
    index_usage_efficiency: float
    alerts_count: int
    top_slow_queries: List[Dict[str, Any]]
    performance_trends: Dict[str, List[float]]


class QueryPerformanceDashboard:
    """
    Real-time query performance monitoring dashboard with alerting,
    trend analysis, and optimization recommendations.
    """
    
    def __init__(self, db_config: PostgreSQLConfig, query_engine: Optional[QueryRewritingEngine] = None):
        self.db_config = db_config
        self.query_engine = query_engine
        
        # Performance monitoring configuration
        self.monitoring_config = {
            'slow_query_threshold_ms': 1000,  # 1 second
            'very_slow_query_threshold_ms': 5000,  # 5 seconds
            'cache_hit_ratio_threshold': 0.95,
            'max_connections_threshold': 80,
            'monitoring_interval_seconds': 30,
            'metrics_retention_hours': 24,
            'alert_retention_hours': 72
        }
        
        # In-memory metrics storage
        self.recent_queries: deque = deque(maxlen=1000)
        self.performance_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=288))  # 24h at 5min intervals
        self.active_alerts: Dict[str, PerformanceAlert] = {}
        
        # Monitoring state
        self.monitoring_active = False
        self.monitoring_thread: Optional[threading.Thread] = None
        
        # Performance aggregation
        self.hourly_stats: Dict[str, Dict[str, float]] = defaultdict(dict)
        
        # Initialize dashboard
        self._initialize_dashboard()
        
        logger.info("QueryPerformanceDashboard initialized")
    
    def _initialize_dashboard(self):
        """Initialize the performance monitoring dashboard"""
        try:
            # Create monitoring schema and tables
            self._create_monitoring_tables()
            
            # Load historical data
            self._load_historical_data()
            
            # Setup alert rules
            self._setup_default_alert_rules()
            
            logger.info("Performance monitoring dashboard initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing performance dashboard: {e}")
            raise
    
    def _create_monitoring_tables(self):
        """Create tables for performance monitoring"""
        try:
            with self.db_config.get_cursor() as cursor:
                # Create monitoring schema
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS performance_monitoring
                """)
                
                # Query performance history table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS performance_monitoring.query_performance_log (
                        id SERIAL PRIMARY KEY,
                        query_hash VARCHAR(64) NOT NULL,
                        query_text TEXT NOT NULL,
                        execution_time_ms FLOAT NOT NULL,
                        rows_examined BIGINT,
                        rows_returned BIGINT,
                        plan_cost FLOAT,
                        plan_rows BIGINT,
                        buffer_hits BIGINT,
                        buffer_misses BIGINT,
                        database_name VARCHAR(100),
                        user_name VARCHAR(100),
                        timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Performance alerts table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS performance_monitoring.performance_alerts (
                        id SERIAL PRIMARY KEY,
                        alert_id VARCHAR(100) UNIQUE NOT NULL,
                        severity VARCHAR(20) NOT NULL,
                        title VARCHAR(200) NOT NULL,
                        description TEXT,
                        metric_value FLOAT,
                        threshold_value FLOAT,
                        query_hash VARCHAR(64),
                        acknowledged BOOLEAN DEFAULT FALSE,
                        acknowledged_at TIMESTAMPTZ,
                        acknowledged_by VARCHAR(100),
                        resolved BOOLEAN DEFAULT FALSE,
                        resolved_at TIMESTAMPTZ,
                        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Performance metrics summary table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS performance_monitoring.daily_performance_summary (
                        id SERIAL PRIMARY KEY,
                        metric_date DATE NOT NULL,
                        total_queries BIGINT,
                        avg_execution_time_ms FLOAT,
                        slow_queries_count BIGINT,
                        very_slow_queries_count BIGINT,
                        total_execution_time_ms FLOAT,
                        cache_hit_ratio FLOAT,
                        buffer_hit_ratio FLOAT,
                        active_connections_avg FLOAT,
                        database_size_gb FLOAT,
                        index_scans BIGINT,
                        seq_scans BIGINT,
                        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(metric_date)
                    )
                """)
                
                # Create indexes for performance
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_query_performance_timestamp 
                    ON performance_monitoring.query_performance_log(timestamp DESC)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_query_performance_hash_time 
                    ON performance_monitoring.query_performance_log(query_hash, timestamp DESC)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_query_performance_execution_time 
                    ON performance_monitoring.query_performance_log(execution_time_ms DESC)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_performance_alerts_created 
                    ON performance_monitoring.performance_alerts(created_at DESC)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_performance_alerts_severity 
                    ON performance_monitoring.performance_alerts(severity, acknowledged)
                """)
                
        except Exception as e:
            logger.error(f"Error creating monitoring tables: {e}")
            raise
    
    def _load_historical_data(self):
        """Load recent historical performance data"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Load recent query performance data
                cursor.execute("""
                    SELECT query_hash, query_text, execution_time_ms, rows_examined, 
                           rows_returned, plan_cost, plan_rows, buffer_hits, buffer_misses,
                           database_name, user_name, timestamp
                    FROM performance_monitoring.query_performance_log
                    WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL '1 hour'
                    ORDER BY timestamp DESC
                    LIMIT 500
                """)
                
                for row in cursor.fetchall():
                    metric = QueryPerformanceMetric(
                        query_hash=row[0],
                        query_text=row[1],
                        execution_time_ms=row[2],
                        rows_examined=row[3] or 0,
                        rows_returned=row[4] or 0,
                        plan_cost=row[5] or 0,
                        plan_rows=row[6] or 0,
                        buffer_hits=row[7] or 0,
                        buffer_misses=row[8] or 0,
                        database_name=row[9] or '',
                        user_name=row[10] or '',
                        timestamp=row[11]
                    )
                    self.recent_queries.append(metric)
                
                # Load active alerts
                cursor.execute("""
                    SELECT alert_id, severity, title, description, metric_value,
                           threshold_value, query_hash, acknowledged, created_at
                    FROM performance_monitoring.performance_alerts
                    WHERE resolved = FALSE
                    AND created_at >= CURRENT_TIMESTAMP - INTERVAL '72 hours'
                """)
                
                for row in cursor.fetchall():
                    alert = PerformanceAlert(
                        alert_id=row[0],
                        severity=AlertSeverity(row[1]),
                        title=row[2],
                        description=row[3],
                        metric_value=row[4] or 0,
                        threshold=row[5] or 0,
                        query_hash=row[6],
                        timestamp=row[8],
                        acknowledged=row[7]
                    )
                    self.active_alerts[alert.alert_id] = alert
                
                logger.info(f"Loaded {len(self.recent_queries)} recent queries and {len(self.active_alerts)} active alerts")
                
        except Exception as e:
            logger.error(f"Error loading historical data: {e}")
    
    def _setup_default_alert_rules(self):
        """Setup default alert rules"""
        self.alert_rules = [
            {
                'name': 'slow_query',
                'condition': lambda metric: metric.execution_time_ms > self.monitoring_config['slow_query_threshold_ms'],
                'severity': AlertSeverity.MEDIUM,
                'title': 'Slow Query Detected',
                'description_template': 'Query execution time: {execution_time_ms:.2f}ms exceeds threshold'
            },
            {
                'name': 'very_slow_query',
                'condition': lambda metric: metric.execution_time_ms > self.monitoring_config['very_slow_query_threshold_ms'],
                'severity': AlertSeverity.HIGH,
                'title': 'Very Slow Query Detected',
                'description_template': 'Query execution time: {execution_time_ms:.2f}ms critically exceeds threshold'
            },
            {
                'name': 'high_cost_query',
                'condition': lambda metric: metric.plan_cost > 100000,
                'severity': AlertSeverity.MEDIUM,
                'title': 'High Cost Query Plan',
                'description_template': 'Query plan cost: {plan_cost:.0f} indicates expensive operation'
            },
            {
                'name': 'full_table_scan',
                'condition': lambda metric: metric.rows_examined > metric.rows_returned * 100 if metric.rows_returned > 0 else False,
                'severity': AlertSeverity.MEDIUM,
                'title': 'Potential Full Table Scan',
                'description_template': 'Query examined {rows_examined} rows to return {rows_returned} rows'
            }
        ]
    
    def start_monitoring(self):
        """Start real-time performance monitoring"""
        if self.monitoring_active:
            logger.warning("Performance monitoring is already active")
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True,
            name="QueryPerformanceMonitor"
        )
        self.monitoring_thread.start()
        
        logger.info("Real-time query performance monitoring started")
    
    def stop_monitoring(self):
        """Stop real-time performance monitoring"""
        self.monitoring_active = False
        
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5)
        
        logger.info("Query performance monitoring stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                # Collect current performance metrics
                self._collect_performance_metrics()
                
                # Check for alert conditions
                self._check_alert_conditions()
                
                # Update performance trends
                self._update_performance_trends()
                
                # Sleep until next monitoring cycle
                time.sleep(self.monitoring_config['monitoring_interval_seconds'])
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(30)  # Wait before retrying
    
    def _collect_performance_metrics(self):
        """Collect current performance metrics from database"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Enable pg_stat_statements if available
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements'
                    )
                """)
                
                has_pg_stat_statements = cursor.fetchone()[0]
                
                if has_pg_stat_statements:
                    # Collect query statistics
                    cursor.execute("""
                        SELECT 
                            md5(query) as query_hash,
                            query,
                            calls,
                            total_time / calls as avg_time_ms,
                            rows,
                            100.0 * shared_blks_hit / nullif(shared_blks_hit + shared_blks_read, 0) as hit_percent
                        FROM pg_stat_statements
                        WHERE calls > 0
                        AND total_time / calls > %s
                        ORDER BY total_time DESC
                        LIMIT 50
                    """, (self.monitoring_config['slow_query_threshold_ms'] / 2,))
                    
                    for row in cursor.fetchall():
                        query_hash, query_text, calls, avg_time, rows, hit_percent = row
                        
                        # Create performance metric
                        metric = QueryPerformanceMetric(
                            query_hash=query_hash,
                            query_text=query_text[:1000],  # Truncate long queries
                            execution_time_ms=avg_time or 0,
                            rows_examined=0,  # Not available in pg_stat_statements
                            rows_returned=rows or 0,
                            timestamp=datetime.now(),
                            database_name=self.db_config.database,
                            user_name='system',
                            plan_cost=0,
                            plan_rows=0,
                            buffer_hits=int(hit_percent or 0),
                            buffer_misses=100 - int(hit_percent or 0)
                        )
                        
                        # Add to recent queries
                        self.recent_queries.append(metric)
                        
                        # Store in database
                        self._store_performance_metric(metric)
                
                # Collect database statistics
                cursor.execute("""
                    SELECT 
                        numbackends as active_connections,
                        pg_size_pretty(pg_database_size(current_database())) as db_size_pretty,
                        pg_database_size(current_database()) as db_size_bytes
                    FROM pg_stat_database 
                    WHERE datname = current_database()
                """)
                
                db_stats = cursor.fetchone()
                if db_stats:
                    self.performance_history['active_connections'].append(db_stats[0] or 0)
                    self.performance_history['database_size_gb'].append((db_stats[2] or 0) / (1024**3))
                
                # Collect cache hit ratio
                cursor.execute("""
                    SELECT 
                        sum(heap_blks_hit) / nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0) * 100 as cache_hit_ratio
                    FROM pg_statio_user_tables
                """)
                
                cache_stats = cursor.fetchone()
                if cache_stats and cache_stats[0]:
                    self.performance_history['cache_hit_ratio'].append(cache_stats[0])
                
        except Exception as e:
            logger.error(f"Error collecting performance metrics: {e}")
    
    def _store_performance_metric(self, metric: QueryPerformanceMetric):
        """Store performance metric in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO performance_monitoring.query_performance_log 
                    (query_hash, query_text, execution_time_ms, rows_examined, rows_returned,
                     plan_cost, plan_rows, buffer_hits, buffer_misses, database_name, user_name, timestamp)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    metric.query_hash,
                    metric.query_text,
                    metric.execution_time_ms,
                    metric.rows_examined,
                    metric.rows_returned,
                    metric.plan_cost,
                    metric.plan_rows,
                    metric.buffer_hits,
                    metric.buffer_misses,
                    metric.database_name,
                    metric.user_name,
                    metric.timestamp
                ))
                
        except Exception as e:
            logger.error(f"Error storing performance metric: {e}")
    
    def _check_alert_conditions(self):
        """Check for alert conditions based on recent metrics"""
        if not self.recent_queries:
            return
        
        # Check recent queries against alert rules
        recent_metrics = list(self.recent_queries)[-10:]  # Check last 10 queries
        
        for metric in recent_metrics:
            for rule in self.alert_rules:
                try:
                    if rule['condition'](metric):
                        alert_id = f"{rule['name']}_{metric.query_hash}_{int(time.time())}"
                        
                        # Avoid duplicate alerts for same query
                        existing_alerts = [
                            a for a in self.active_alerts.values()
                            if a.query_hash == metric.query_hash 
                            and not a.acknowledged
                            and (datetime.now() - a.timestamp).seconds < 300  # 5 minutes
                        ]
                        
                        if not existing_alerts:
                            alert = PerformanceAlert(
                                alert_id=alert_id,
                                severity=rule['severity'],
                                title=rule['title'],
                                description=rule['description_template'].format(**metric.__dict__),
                                metric_value=metric.execution_time_ms,
                                threshold=self.monitoring_config.get('slow_query_threshold_ms', 1000),
                                query_hash=metric.query_hash,
                                timestamp=datetime.now()
                            )
                            
                            self.active_alerts[alert_id] = alert
                            self._store_alert(alert)
                            
                            logger.warning(f"Performance alert triggered: {alert.title} - {alert.description}")
                
                except Exception as e:
                    logger.error(f"Error checking alert condition for rule {rule['name']}: {e}")
    
    def _store_alert(self, alert: PerformanceAlert):
        """Store alert in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO performance_monitoring.performance_alerts 
                    (alert_id, severity, title, description, metric_value, threshold_value, query_hash)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (alert_id) DO NOTHING
                """, (
                    alert.alert_id,
                    alert.severity.value,
                    alert.title,
                    alert.description,
                    alert.metric_value,
                    alert.threshold,
                    alert.query_hash
                ))
                
        except Exception as e:
            logger.error(f"Error storing alert: {e}")
    
    def _update_performance_trends(self):
        """Update performance trend data"""
        if self.recent_queries:
            # Calculate current metrics
            recent_metrics = list(self.recent_queries)[-20:]  # Last 20 queries
            
            if recent_metrics:
                avg_execution_time = sum(m.execution_time_ms for m in recent_metrics) / len(recent_metrics)
                slow_queries = sum(1 for m in recent_metrics if m.execution_time_ms > self.monitoring_config['slow_query_threshold_ms'])
                
                # Store in trends
                self.performance_history['avg_execution_time'].append(avg_execution_time)
                self.performance_history['slow_queries_per_interval'].append(slow_queries)
    
    def get_dashboard_metrics(self) -> DashboardMetrics:
        """Get current dashboard metrics"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get 24h query statistics
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_queries,
                        AVG(execution_time_ms) as avg_execution_time,
                        COUNT(CASE WHEN execution_time_ms > %s THEN 1 END) as slow_queries
                    FROM performance_monitoring.query_performance_log
                    WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL '24 hours'
                """, (self.monitoring_config['slow_query_threshold_ms'],))
                
                query_stats = cursor.fetchone()
                total_queries_24h = query_stats[0] if query_stats else 0
                avg_execution_time_24h = query_stats[1] if query_stats else 0.0
                slow_queries_count = query_stats[2] if query_stats else 0
                
                # Get current database stats
                cursor.execute("""
                    SELECT 
                        numbackends as active_connections,
                        pg_database_size(current_database()) / (1024^3)::float as db_size_gb
                    FROM pg_stat_database 
                    WHERE datname = current_database()
                """)
                
                db_stats = cursor.fetchone()
                active_connections = db_stats[0] if db_stats else 0
                database_size_gb = db_stats[1] if db_stats else 0.0
                
                # Get cache hit ratio
                cursor.execute("""
                    SELECT 
                        COALESCE(
                            sum(heap_blks_hit) / nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0) * 100,
                            0
                        ) as cache_hit_ratio
                    FROM pg_statio_user_tables
                """)
                
                cache_stats = cursor.fetchone()
                cache_hit_ratio = cache_stats[0] if cache_stats else 0.0
                
                # Get top slow queries
                cursor.execute("""
                    SELECT 
                        query_hash,
                        LEFT(query_text, 100) as query_preview,
                        AVG(execution_time_ms) as avg_execution_time,
                        COUNT(*) as execution_count,
                        MAX(timestamp) as last_execution
                    FROM performance_monitoring.query_performance_log
                    WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL '24 hours'
                    GROUP BY query_hash, LEFT(query_text, 100)
                    ORDER BY AVG(execution_time_ms) DESC
                    LIMIT 10
                """)
                
                top_slow_queries = []
                for row in cursor.fetchall():
                    top_slow_queries.append({
                        'query_hash': row[0],
                        'query_preview': row[1],
                        'avg_execution_time_ms': row[2],
                        'execution_count': row[3],
                        'last_execution': row[4].isoformat() if row[4] else None
                    })
                
                # Get performance trends
                performance_trends = {}
                for metric_name, values in self.performance_history.items():
                    if values:
                        performance_trends[metric_name] = list(values)[-24:]  # Last 24 data points
                
                # Calculate index usage efficiency (simplified)
                cursor.execute("""
                    SELECT 
                        COALESCE(
                            sum(idx_scan) / nullif(sum(idx_scan) + sum(seq_scan), 0) * 100,
                            0
                        ) as index_usage_efficiency
                    FROM pg_stat_user_tables
                """)
                
                index_stats = cursor.fetchone()
                index_usage_efficiency = index_stats[0] if index_stats else 0.0
                
                return DashboardMetrics(
                    total_queries_24h=total_queries_24h,
                    avg_execution_time_24h=avg_execution_time_24h,
                    slow_queries_count=slow_queries_count,
                    cache_hit_ratio=cache_hit_ratio,
                    active_connections=active_connections,
                    database_size_gb=database_size_gb,
                    index_usage_efficiency=index_usage_efficiency,
                    alerts_count=len([a for a in self.active_alerts.values() if not a.acknowledged]),
                    top_slow_queries=top_slow_queries,
                    performance_trends=performance_trends
                )
                
        except Exception as e:
            logger.error(f"Error getting dashboard metrics: {e}")
            return DashboardMetrics(
                total_queries_24h=0,
                avg_execution_time_24h=0.0,
                slow_queries_count=0,
                cache_hit_ratio=0.0,
                active_connections=0,
                database_size_gb=0.0,
                index_usage_efficiency=0.0,
                alerts_count=len(self.active_alerts),
                top_slow_queries=[],
                performance_trends={}
            )
    
    def get_query_analysis(self, query_hash: str) -> Dict[str, Any]:
        """Get detailed analysis for a specific query"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get query details
                cursor.execute("""
                    SELECT 
                        query_text,
                        COUNT(*) as execution_count,
                        AVG(execution_time_ms) as avg_execution_time,
                        MIN(execution_time_ms) as min_execution_time,
                        MAX(execution_time_ms) as max_execution_time,
                        STDDEV(execution_time_ms) as stddev_execution_time,
                        AVG(rows_examined) as avg_rows_examined,
                        AVG(rows_returned) as avg_rows_returned,
                        MAX(timestamp) as last_execution
                    FROM performance_monitoring.query_performance_log
                    WHERE query_hash = %s
                    AND timestamp >= CURRENT_TIMESTAMP - INTERVAL '7 days'
                    GROUP BY query_text
                """, (query_hash,))
                
                query_stats = cursor.fetchone()
                if not query_stats:
                    return {'error': 'Query not found'}
                
                analysis = {
                    'query_hash': query_hash,
                    'query_text': query_stats[0],
                    'execution_count': query_stats[1],
                    'avg_execution_time_ms': float(query_stats[2] or 0),
                    'min_execution_time_ms': float(query_stats[3] or 0),
                    'max_execution_time_ms': float(query_stats[4] or 0),
                    'stddev_execution_time_ms': float(query_stats[5] or 0),
                    'avg_rows_examined': int(query_stats[6] or 0),
                    'avg_rows_returned': int(query_stats[7] or 0),
                    'last_execution': query_stats[8].isoformat() if query_stats[8] else None
                }
                
                # Add optimization suggestions if query engine is available
                if self.query_engine:
                    try:
                        rewrite_result = self.query_engine.rewrite_query(query_stats[0], apply_optimizations=False)
                        analysis['optimization_suggestions'] = [
                            {
                                'rule_type': opt.rule_type.value,
                                'description': opt.description,
                                'estimated_improvement': opt.estimated_improvement,
                                'confidence': opt.confidence,
                                'impact': opt.impact
                            }
                            for opt in rewrite_result.optimizations_applied
                        ]
                    except Exception as e:
                        analysis['optimization_error'] = str(e)
                
                return analysis
                
        except Exception as e:
            logger.error(f"Error getting query analysis: {e}")
            return {'error': str(e)}
    
    def acknowledge_alert(self, alert_id: str, acknowledged_by: str = 'system') -> bool:
        """Acknowledge a performance alert"""
        try:
            if alert_id in self.active_alerts:
                self.active_alerts[alert_id].acknowledged = True
                
                with self.db_config.get_cursor() as cursor:
                    cursor.execute("""
                        UPDATE performance_monitoring.performance_alerts
                        SET acknowledged = TRUE,
                            acknowledged_at = CURRENT_TIMESTAMP,
                            acknowledged_by = %s
                        WHERE alert_id = %s
                    """, (acknowledged_by, alert_id))
                
                logger.info(f"Alert {alert_id} acknowledged by {acknowledged_by}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error acknowledging alert: {e}")
            return False
    
    def get_performance_report(self, days: int = 7) -> Dict[str, Any]:
        """Generate comprehensive performance report"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Overall statistics
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_queries,
                        AVG(execution_time_ms) as avg_execution_time,
                        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY execution_time_ms) as median_execution_time,
                        PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY execution_time_ms) as p95_execution_time,
                        COUNT(CASE WHEN execution_time_ms > %s THEN 1 END) as slow_queries,
                        COUNT(CASE WHEN execution_time_ms > %s THEN 1 END) as very_slow_queries,
                        COUNT(DISTINCT query_hash) as unique_queries
                    FROM performance_monitoring.query_performance_log
                    WHERE timestamp >= CURRENT_DATE - INTERVAL '%s days'
                """, (
                    self.monitoring_config['slow_query_threshold_ms'],
                    self.monitoring_config['very_slow_query_threshold_ms'],
                    days
                ))
                
                overall_stats = cursor.fetchone()
                
                # Daily trends
                cursor.execute("""
                    SELECT 
                        DATE(timestamp) as query_date,
                        COUNT(*) as daily_queries,
                        AVG(execution_time_ms) as daily_avg_time,
                        COUNT(CASE WHEN execution_time_ms > %s THEN 1 END) as daily_slow_queries
                    FROM performance_monitoring.query_performance_log
                    WHERE timestamp >= CURRENT_DATE - INTERVAL '%s days'
                    GROUP BY DATE(timestamp)
                    ORDER BY query_date
                """, (
                    self.monitoring_config['slow_query_threshold_ms'],
                    days
                ))
                
                daily_trends = [
                    {
                        'date': row[0].isoformat(),
                        'total_queries': row[1],
                        'avg_execution_time_ms': float(row[2] or 0),
                        'slow_queries': row[3]
                    }
                    for row in cursor.fetchall()
                ]
                
                # Alert summary
                cursor.execute("""
                    SELECT 
                        severity,
                        COUNT(*) as alert_count,
                        COUNT(CASE WHEN acknowledged THEN 1 END) as acknowledged_count
                    FROM performance_monitoring.performance_alerts
                    WHERE created_at >= CURRENT_DATE - INTERVAL '%s days'
                    GROUP BY severity
                """, (days,))
                
                alert_summary = {
                    row[0]: {
                        'total': row[1],
                        'acknowledged': row[2],
                        'unacknowledged': row[1] - row[2]
                    }
                    for row in cursor.fetchall()
                }
                
                return {
                    'report_period_days': days,
                    'generated_at': datetime.now().isoformat(),
                    'overall_statistics': {
                        'total_queries': overall_stats[0] if overall_stats else 0,
                        'avg_execution_time_ms': float(overall_stats[1] or 0) if overall_stats else 0,
                        'median_execution_time_ms': float(overall_stats[2] or 0) if overall_stats else 0,
                        'p95_execution_time_ms': float(overall_stats[3] or 0) if overall_stats else 0,
                        'slow_queries': overall_stats[4] if overall_stats else 0,
                        'very_slow_queries': overall_stats[5] if overall_stats else 0,
                        'unique_queries': overall_stats[6] if overall_stats else 0
                    },
                    'daily_trends': daily_trends,
                    'alert_summary': alert_summary,
                    'active_alerts': len([a for a in self.active_alerts.values() if not a.acknowledged]),
                    'monitoring_config': self.monitoring_config
                }
                
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            return {'error': str(e)}
    
    def cleanup_old_data(self, retention_days: int = 30):
        """Clean up old performance monitoring data"""
        try:
            with self.db_config.get_cursor() as cursor:
                # Clean up old query logs
                cursor.execute("""
                    DELETE FROM performance_monitoring.query_performance_log
                    WHERE timestamp < CURRENT_DATE - INTERVAL '%s days'
                """, (retention_days,))
                
                query_rows_deleted = cursor.rowcount
                
                # Clean up old resolved alerts
                cursor.execute("""
                    DELETE FROM performance_monitoring.performance_alerts
                    WHERE resolved = TRUE
                    AND resolved_at < CURRENT_DATE - INTERVAL '%s days'
                """, (retention_days // 2,))  # Keep resolved alerts for half the retention period
                
                alert_rows_deleted = cursor.rowcount
                
                logger.info(f"Cleaned up {query_rows_deleted} old query logs and {alert_rows_deleted} old alerts")
                
        except Exception as e:
            logger.error(f"Error cleaning up old data: {e}")


def initialize_query_performance_dashboard(db_config: PostgreSQLConfig, 
                                         query_engine: Optional[QueryRewritingEngine] = None) -> QueryPerformanceDashboard:
    """
    Initialize the query performance monitoring dashboard
    
    Args:
        db_config: PostgreSQL database configuration
        query_engine: Optional query rewriting engine for optimization suggestions
        
    Returns:
        QueryPerformanceDashboard instance
    """
    dashboard = QueryPerformanceDashboard(db_config, query_engine)
    
    # Start monitoring
    dashboard.start_monitoring()
    
    logger.info("✅ Query performance monitoring dashboard initialized and started")
    
    return dashboard