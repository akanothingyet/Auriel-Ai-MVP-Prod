#!/usr/bin/env python3
"""
Auriel AI PostgreSQL Performance Monitor
Real-time monitoring and optimization for AI video processing workloads
"""

import os
import sys
import json
import time
import datetime
import logging
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Dict, List, Any, Optional
import threading
from dataclasses import dataclass, asdict
from contextlib import contextmanager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('postgres_performance.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetrics:
    """Performance metrics snapshot"""
    timestamp: datetime.datetime
    connections_active: int
    connections_idle: int
    connections_total: int
    connection_usage_percent: float
    cache_hit_ratio: float
    index_hit_ratio: float
    queries_per_second: float
    avg_query_time_ms: float
    slow_queries_count: int
    blocked_queries: int
    database_size_mb: float
    cpu_usage_percent: float
    memory_usage_percent: float
    disk_usage_percent: float
    ai_systems_active: int
    processing_jobs_pending: int
    processing_jobs_running: int


class PostgreSQLPerformanceMonitor:
    """Real-time PostgreSQL performance monitor for Auriel AI"""
    
    def __init__(self):
        self.db_config = {
            'host': os.getenv('POSTGRES_HOST', 'localhost'),
            'port': int(os.getenv('POSTGRES_PORT', 5432)),
            'database': os.getenv('POSTGRES_DB', 'auriel_ai_db'),
            'user': os.getenv('POSTGRES_USER', 'postgres'),
            'password': os.getenv('POSTGRES_PASSWORD', '')
        }
        
        self.monitoring_active = False
        self.monitoring_thread = None
        self.metrics_history: List[PerformanceMetrics] = []
        self.alert_thresholds = {
            'connection_usage_percent': 80,
            'cache_hit_ratio': 95,
            'index_hit_ratio': 95,
            'avg_query_time_ms': 1000,
            'slow_queries_count': 10,
            'cpu_usage_percent': 85,
            'memory_usage_percent': 90,
            'disk_usage_percent': 85
        }
    
    @contextmanager
    def get_connection(self):
        """Get database connection with proper error handling"""
        conn = None
        try:
            conn = psycopg2.connect(**self.db_config)
            yield conn
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def collect_performance_metrics(self) -> PerformanceMetrics:
        """Collect comprehensive performance metrics"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    metrics_data = {}
                    
                    # Connection statistics
                    cursor.execute("""
                        SELECT 
                            COUNT(*) as total_connections,
                            COUNT(CASE WHEN state = 'active' THEN 1 END) as active_connections,
                            COUNT(CASE WHEN state = 'idle' THEN 1 END) as idle_connections
                        FROM pg_stat_activity
                        WHERE datname = current_database()
                    """)
                    conn_stats = cursor.fetchone()
                    
                    cursor.execute("SHOW max_connections")
                    max_connections = int(cursor.fetchone()['max_connections'])
                    
                    metrics_data.update({
                        'connections_active': conn_stats['active_connections'],
                        'connections_idle': conn_stats['idle_connections'],
                        'connections_total': conn_stats['total_connections'],
                        'connection_usage_percent': (conn_stats['total_connections'] / max_connections) * 100
                    })
                    
                    # Cache hit ratios
                    cursor.execute("""
                        SELECT 
                            CASE 
                                WHEN blks_hit + blks_read = 0 THEN 100
                                ELSE ROUND(100.0 * blks_hit / (blks_hit + blks_read), 2)
                            END as cache_hit_ratio,
                            CASE 
                                WHEN idx_blks_hit + idx_blks_read = 0 THEN 100
                                ELSE ROUND(100.0 * idx_blks_hit / (idx_blks_hit + idx_blks_read), 2)
                            END as index_hit_ratio
                        FROM pg_stat_database
                        WHERE datname = current_database()
                    """)
                    hit_ratios = cursor.fetchone()
                    metrics_data.update({
                        'cache_hit_ratio': float(hit_ratios['cache_hit_ratio']),
                        'index_hit_ratio': float(hit_ratios['index_hit_ratio'])
                    })
                    
                    # Query performance
                    cursor.execute("""
                        SELECT 
                            COALESCE(SUM(calls), 0) as total_queries,
                            COALESCE(AVG(mean_time), 0) as avg_query_time,
                            COUNT(CASE WHEN mean_time > 1000 THEN 1 END) as slow_queries
                        FROM pg_stat_statements
                        WHERE query NOT LIKE '%pg_stat_statements%'
                    """)
                    query_stats = cursor.fetchone()
                    
                    # Calculate queries per second (rough estimate)
                    cursor.execute("""
                        SELECT 
                            EXTRACT(EPOCH FROM (now() - stats_reset)) as uptime_seconds,
                            COALESCE(SUM(calls), 0) as total_calls
                        FROM pg_stat_statements, pg_stat_database
                        WHERE datname = current_database()
                        LIMIT 1
                    """)
                    uptime_stats = cursor.fetchone()
                    
                    qps = 0
                    if uptime_stats and uptime_stats['uptime_seconds'] > 0:
                        qps = uptime_stats['total_calls'] / uptime_stats['uptime_seconds']
                    
                    metrics_data.update({
                        'queries_per_second': float(qps),
                        'avg_query_time_ms': float(query_stats['avg_query_time'] or 0),
                        'slow_queries_count': int(query_stats['slow_queries'] or 0)
                    })
                    
                    # Blocked queries
                    cursor.execute("""
                        SELECT COUNT(*) as blocked_queries
                        FROM pg_stat_activity
                        WHERE wait_event_type = 'Lock'
                        AND datname = current_database()
                    """)
                    blocked = cursor.fetchone()
                    metrics_data['blocked_queries'] = int(blocked['blocked_queries'])
                    
                    # Database size
                    cursor.execute("""
                        SELECT pg_database_size(current_database()) / (1024*1024) as db_size_mb
                    """)
                    db_size = cursor.fetchone()
                    metrics_data['database_size_mb'] = float(db_size['db_size_mb'])
                    
                    # AI-specific metrics
                    cursor.execute("""
                        SELECT COUNT(*) as active_ai_systems
                        FROM ai_systems_status
                        WHERE status = 'active'
                        AND last_heartbeat > now() - interval '5 minutes'
                    """)
                    ai_systems = cursor.fetchone()
                    metrics_data['ai_systems_active'] = int(ai_systems['active_ai_systems'] or 0)
                    
                    cursor.execute("""
                        SELECT 
                            COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending_jobs,
                            COUNT(CASE WHEN status = 'processing' THEN 1 END) as running_jobs
                        FROM processing_jobs
                        WHERE expires_at > now()
                    """)
                    job_stats = cursor.fetchone()
                    metrics_data.update({
                        'processing_jobs_pending': int(job_stats['pending_jobs'] or 0),
                        'processing_jobs_running': int(job_stats['running_jobs'] or 0)
                    })
                    
                    # System resource metrics (simplified - would be expanded in production)
                    metrics_data.update({
                        'cpu_usage_percent': 0.0,  # Would be collected from system metrics
                        'memory_usage_percent': 0.0,  # Would be collected from system metrics
                        'disk_usage_percent': 0.0  # Would be collected from system metrics
                    })
                    
                    return PerformanceMetrics(
                        timestamp=datetime.datetime.now(),
                        **metrics_data
                    )
        
        except Exception as e:
            logger.error(f"Error collecting performance metrics: {e}")
            raise
    
    def check_alerts(self, metrics: PerformanceMetrics):
        """Check for performance alerts"""
        alerts = []
        
        for threshold_name, threshold_value in self.alert_thresholds.items():
            metric_value = getattr(metrics, threshold_name)
            
            if threshold_name in ['cache_hit_ratio', 'index_hit_ratio']:
                # These should be above threshold
                if metric_value < threshold_value:
                    alerts.append({
                        'severity': 'WARNING',
                        'metric': threshold_name,
                        'current': metric_value,
                        'threshold': threshold_value,
                        'message': f'{threshold_name} is below optimal level: {metric_value:.1f}% < {threshold_value}%'
                    })
            else:
                # These should be below threshold
                if metric_value > threshold_value:
                    severity = 'CRITICAL' if metric_value > threshold_value * 1.2 else 'WARNING'
                    alerts.append({
                        'severity': severity,
                        'metric': threshold_name,
                        'current': metric_value,
                        'threshold': threshold_value,
                        'message': f'{threshold_name} exceeds threshold: {metric_value:.1f} > {threshold_value}'
                    })
        
        # Log alerts
        for alert in alerts:
            if alert['severity'] == 'CRITICAL':
                logger.critical(f"CRITICAL ALERT: {alert['message']}")
            else:
                logger.warning(f"WARNING: {alert['message']}")
        
        return alerts
    
    def generate_optimization_recommendations(self, metrics: PerformanceMetrics) -> List[str]:
        """Generate optimization recommendations based on metrics"""
        recommendations = []
        
        if metrics.connection_usage_percent > 80:
            recommendations.append(
                "High connection usage detected. Consider increasing pgBouncer pool sizes or max_connections."
            )
        
        if metrics.cache_hit_ratio < 95:
            recommendations.append(
                f"Cache hit ratio is low ({metrics.cache_hit_ratio:.1f}%). Consider increasing shared_buffers."
            )
        
        if metrics.index_hit_ratio < 95:
            recommendations.append(
                f"Index hit ratio is low ({metrics.index_hit_ratio:.1f}%). Review query patterns and index usage."
            )
        
        if metrics.slow_queries_count > 10:
            recommendations.append(
                f"Found {metrics.slow_queries_count} slow queries. Review and optimize query performance."
            )
        
        if metrics.blocked_queries > 0:
            recommendations.append(
                f"Found {metrics.blocked_queries} blocked queries. Check for lock contention issues."
            )
        
        if metrics.processing_jobs_pending > 100:
            recommendations.append(
                f"High number of pending jobs ({metrics.processing_jobs_pending}). Consider scaling processing workers."
            )
        
        if metrics.ai_systems_active < 50:  # Assuming 52 total AI systems
            recommendations.append(
                f"Only {metrics.ai_systems_active} AI systems active. Check system health and connectivity."
            )
        
        return recommendations
    
    def save_metrics_to_database(self, metrics: PerformanceMetrics):
        """Save metrics to performance monitoring table"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO performance_monitoring.metrics
                        (metric_type, metric_name, metric_value, metric_unit, metadata, timestamp)
                        VALUES 
                        ('performance', 'connection_usage_percent', %s, 'percent', %s, %s),
                        ('performance', 'cache_hit_ratio', %s, 'percent', %s, %s),
                        ('performance', 'queries_per_second', %s, 'qps', %s, %s),
                        ('performance', 'avg_query_time_ms', %s, 'milliseconds', %s, %s),
                        ('performance', 'ai_systems_active', %s, 'count', %s, %s)
                    """, (
                        metrics.connection_usage_percent, json.dumps(asdict(metrics)), metrics.timestamp,
                        metrics.cache_hit_ratio, json.dumps(asdict(metrics)), metrics.timestamp,
                        metrics.queries_per_second, json.dumps(asdict(metrics)), metrics.timestamp,
                        metrics.avg_query_time_ms, json.dumps(asdict(metrics)), metrics.timestamp,
                        metrics.ai_systems_active, json.dumps(asdict(metrics)), metrics.timestamp
                    ))
                    conn.commit()
        except Exception as e:
            logger.error(f"Error saving metrics to database: {e}")
    
    def monitoring_loop(self):
        """Main monitoring loop"""
        logger.info("PostgreSQL performance monitoring started")
        
        while self.monitoring_active:
            try:
                # Collect metrics
                metrics = self.collect_performance_metrics()
                self.metrics_history.append(metrics)
                
                # Check for alerts
                alerts = self.check_alerts(metrics)
                
                # Generate recommendations
                recommendations = self.generate_optimization_recommendations(metrics)
                
                # Save to database
                self.save_metrics_to_database(metrics)
                
                # Log summary
                logger.info(f"Performance Summary - Connections: {metrics.connections_total}/{metrics.connection_usage_percent:.1f}%, "
                           f"Cache Hit: {metrics.cache_hit_ratio:.1f}%, QPS: {metrics.queries_per_second:.1f}, "
                           f"AI Systems: {metrics.ai_systems_active}, Jobs: {metrics.processing_jobs_pending}P/{metrics.processing_jobs_running}R")
                
                if recommendations:
                    logger.info(f"Recommendations: {'; '.join(recommendations[:3])}")  # Show top 3
                
                # Keep only last 1000 metrics in memory
                if len(self.metrics_history) > 1000:
                    self.metrics_history = self.metrics_history[-500:]
                
                # Sleep for 30 seconds
                time.sleep(30)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(60)  # Wait longer on error
    
    def start_monitoring(self):
        """Start performance monitoring"""
        if self.monitoring_active:
            logger.warning("Monitoring is already active")
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(target=self.monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        logger.info("Performance monitoring thread started")
    
    def stop_monitoring(self):
        """Stop performance monitoring"""
        self.monitoring_active = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=10)
        logger.info("Performance monitoring stopped")
    
    def get_current_status(self) -> Dict[str, Any]:
        """Get current performance status"""
        if not self.metrics_history:
            return {"status": "No metrics collected yet"}
        
        latest_metrics = self.metrics_history[-1]
        alerts = self.check_alerts(latest_metrics)
        recommendations = self.generate_optimization_recommendations(latest_metrics)
        
        return {
            "timestamp": latest_metrics.timestamp.isoformat(),
            "metrics": asdict(latest_metrics),
            "alerts": alerts,
            "recommendations": recommendations,
            "monitoring_active": self.monitoring_active,
            "metrics_collected": len(self.metrics_history)
        }
    
    def run_health_check(self) -> Dict[str, Any]:
        """Run comprehensive health check"""
        logger.info("Running PostgreSQL health check...")
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    health_status = {"overall": "HEALTHY", "checks": []}
                    
                    # Basic connectivity
                    cursor.execute("SELECT 1 as test")
                    if cursor.fetchone()['test'] == 1:
                        health_status["checks"].append({"name": "Database Connectivity", "status": "PASS"})
                    
                    # Check critical extensions
                    cursor.execute("""
                        SELECT extname FROM pg_extension 
                        WHERE extname IN ('uuid-ossp', 'pg_stat_statements', 'pg_trgm', 'btree_gin')
                    """)
                    extensions = [row['extname'] for row in cursor.fetchall()]
                    expected_extensions = ['uuid-ossp', 'pg_stat_statements', 'pg_trgm', 'btree_gin']
                    missing_extensions = set(expected_extensions) - set(extensions)
                    
                    if not missing_extensions:
                        health_status["checks"].append({"name": "Required Extensions", "status": "PASS"})
                    else:
                        health_status["checks"].append({
                            "name": "Required Extensions", 
                            "status": "WARN", 
                            "details": f"Missing: {list(missing_extensions)}"
                        })
                        health_status["overall"] = "DEGRADED"
                    
                    # Check critical tables
                    cursor.execute("""
                        SELECT table_name FROM information_schema.tables 
                        WHERE table_schema = 'public' 
                        AND table_name IN ('videos', 'video_clips', 'ai_analysis_results', 'processing_jobs')
                    """)
                    tables = [row['table_name'] for row in cursor.fetchall()]
                    expected_tables = ['videos', 'video_clips', 'ai_analysis_results', 'processing_jobs']
                    missing_tables = set(expected_tables) - set(tables)
                    
                    if not missing_tables:
                        health_status["checks"].append({"name": "Critical Tables", "status": "PASS"})
                    else:
                        health_status["checks"].append({
                            "name": "Critical Tables", 
                            "status": "FAIL", 
                            "details": f"Missing: {list(missing_tables)}"
                        })
                        health_status["overall"] = "UNHEALTHY"
                    
                    # Check performance metrics
                    metrics = self.collect_performance_metrics()
                    alerts = self.check_alerts(metrics)
                    
                    if not alerts:
                        health_status["checks"].append({"name": "Performance Metrics", "status": "PASS"})
                    elif any(alert['severity'] == 'CRITICAL' for alert in alerts):
                        health_status["checks"].append({
                            "name": "Performance Metrics", 
                            "status": "FAIL",
                            "details": f"Critical alerts: {len([a for a in alerts if a['severity'] == 'CRITICAL'])}"
                        })
                        health_status["overall"] = "UNHEALTHY"
                    else:
                        health_status["checks"].append({
                            "name": "Performance Metrics", 
                            "status": "WARN",
                            "details": f"Warnings: {len(alerts)}"
                        })
                        if health_status["overall"] == "HEALTHY":
                            health_status["overall"] = "DEGRADED"
                    
                    return health_status
        
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "overall": "UNHEALTHY",
                "error": str(e),
                "checks": [{"name": "Database Connection", "status": "FAIL", "details": str(e)}]
            }


def main():
    """Main execution"""
    monitor = PostgreSQLPerformanceMonitor()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "health-check":
            status = monitor.run_health_check()
            print(json.dumps(status, indent=2))
            sys.exit(0 if status["overall"] in ["HEALTHY", "DEGRADED"] else 1)
        
        elif command == "status":
            status = monitor.get_current_status()
            print(json.dumps(status, indent=2))
        
        elif command == "monitor":
            try:
                monitor.start_monitoring()
                # Keep the main thread alive
                while True:
                    time.sleep(60)
                    # Print periodic status
                    status = monitor.get_current_status()
                    if status.get("metrics"):
                        logger.info(f"Monitoring active - Last metrics: {status['timestamp']}")
            except KeyboardInterrupt:
                logger.info("Stopping monitor...")
                monitor.stop_monitoring()
    
    else:
        print("Usage: python postgres_performance_monitor.py [health-check|status|monitor]")
        print("  health-check: Run one-time health check")
        print("  status: Show current performance status")
        print("  monitor: Start continuous monitoring")


if __name__ == "__main__":
    main()