"""
Database monitoring and performance tracking.
Tracks query performance, connection usage, and system health.
"""

import os
import time
import json
import logging
import threading
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from collections import defaultdict, deque
from contextlib import contextmanager

from sqlalchemy import event, text
from sqlalchemy.engine import Engine
from sqlalchemy.pool import Pool

from .connection import get_db_manager

logger = logging.getLogger(__name__)


class QueryProfiler:
    """Profiles database queries for performance analysis."""
    
    def __init__(self, max_history: int = 1000):
        self.max_history = max_history
        self.query_history = deque(maxlen=max_history)
        self.slow_queries = deque(maxlen=100)
        self.query_stats = defaultdict(lambda: {
            'count': 0,
            'total_time': 0,
            'min_time': float('inf'),
            'max_time': 0,
            'avg_time': 0
        })
        self.slow_query_threshold = float(os.getenv('SLOW_QUERY_THRESHOLD', '1.0'))
    
    def record_query(self, query: str, duration: float, params: Optional[Dict] = None):
        """Record query execution."""
        # Normalize query for statistics
        normalized_query = self._normalize_query(query)
        
        # Update statistics
        stats = self.query_stats[normalized_query]
        stats['count'] += 1
        stats['total_time'] += duration
        stats['min_time'] = min(stats['min_time'], duration)
        stats['max_time'] = max(stats['max_time'], duration)
        stats['avg_time'] = stats['total_time'] / stats['count']
        
        # Record in history
        query_record = {
            'query': query,
            'normalized': normalized_query,
            'duration': duration,
            'timestamp': datetime.utcnow(),
            'params': params
        }
        self.query_history.append(query_record)
        
        # Track slow queries
        if duration > self.slow_query_threshold:
            self.slow_queries.append(query_record)
            logger.warning(f"Slow query detected ({duration:.2f}s): {query[:100]}...")
    
    def _normalize_query(self, query: str) -> str:
        """Normalize query for grouping similar queries."""
        # Remove whitespace and convert to lowercase
        normalized = ' '.join(query.split()).lower()
        
        # Replace values with placeholders
        import re
        # Replace numbers
        normalized = re.sub(r'\b\d+\b', '?', normalized)
        # Replace quoted strings
        normalized = re.sub(r"'[^']*'", '?', normalized)
        normalized = re.sub(r'"[^"]*"', '?', normalized)
        
        return normalized
    
    def get_query_stats(self) -> Dict[str, Any]:
        """Get query statistics."""
        return dict(self.query_stats)
    
    def get_slow_queries(self) -> List[Dict[str, Any]]:
        """Get slow query list."""
        return list(self.slow_queries)
    
    def get_top_queries(self, by: str = 'count', limit: int = 10) -> List[Tuple[str, Dict]]:
        """Get top queries by metric."""
        if by == 'count':
            sorted_queries = sorted(
                self.query_stats.items(),
                key=lambda x: x[1]['count'],
                reverse=True
            )
        elif by == 'total_time':
            sorted_queries = sorted(
                self.query_stats.items(),
                key=lambda x: x[1]['total_time'],
                reverse=True
            )
        elif by == 'avg_time':
            sorted_queries = sorted(
                self.query_stats.items(),
                key=lambda x: x[1]['avg_time'],
                reverse=True
            )
        else:
            raise ValueError(f"Invalid sort key: {by}")
        
        return sorted_queries[:limit]


class ConnectionMonitor:
    """Monitors database connection pool usage."""
    
    def __init__(self):
        self.connection_history = deque(maxlen=1000)
        self.peak_connections = 0
        self.total_connections = 0
        self.failed_connections = 0
        self.connection_wait_times = deque(maxlen=1000)
    
    def record_connection(self, event: str, pool_status: Dict[str, Any]):
        """Record connection event."""
        record = {
            'event': event,
            'timestamp': datetime.utcnow(),
            'pool_size': pool_status.get('size', 0),
            'checked_in': pool_status.get('checked_in', 0),
            'overflow': pool_status.get('overflow', 0),
            'total': pool_status.get('total', 0)
        }
        self.connection_history.append(record)
        
        # Update peak connections
        current_total = record['total']
        if current_total > self.peak_connections:
            self.peak_connections = current_total
        
        # Track totals
        if event == 'connect':
            self.total_connections += 1
        elif event == 'connect_failed':
            self.failed_connections += 1
    
    def record_wait_time(self, wait_time: float):
        """Record connection wait time."""
        self.connection_wait_times.append(wait_time)
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics."""
        wait_times = list(self.connection_wait_times)
        
        return {
            'peak_connections': self.peak_connections,
            'total_connections': self.total_connections,
            'failed_connections': self.failed_connections,
            'avg_wait_time': sum(wait_times) / len(wait_times) if wait_times else 0,
            'max_wait_time': max(wait_times) if wait_times else 0,
            'current_status': self.connection_history[-1] if self.connection_history else None
        }


class TableMetrics:
    """Tracks table-level metrics and statistics."""
    
    def __init__(self):
        self.table_stats = defaultdict(lambda: {
            'row_count': 0,
            'size_bytes': 0,
            'index_size_bytes': 0,
            'read_count': 0,
            'write_count': 0,
            'last_accessed': None,
            'last_modified': None
        })
    
    def update_table_stats(self, engine: Engine):
        """Update table statistics."""
        with engine.connect() as conn:
            # Get table sizes (PostgreSQL example)
            if engine.dialect.name == 'postgresql':
                result = conn.execute(text("""
                    SELECT 
                        schemaname,
                        tablename,
                        pg_total_relation_size(schemaname||'.'||tablename) as total_size,
                        pg_relation_size(schemaname||'.'||tablename) as table_size,
                        pg_indexes_size(schemaname||'.'||tablename) as index_size,
                        n_tup_ins + n_tup_upd + n_tup_del as write_count,
                        n_tup_fetched as read_count
                    FROM pg_stat_user_tables
                """))
                
                for row in result:
                    table_name = row.tablename
                    self.table_stats[table_name].update({
                        'size_bytes': row.table_size,
                        'index_size_bytes': row.index_size,
                        'read_count': row.read_count,
                        'write_count': row.write_count
                    })
            
            # Get row counts for all tables
            from sqlalchemy import inspect
            inspector = inspect(engine)
            
            for table_name in inspector.get_table_names():
                try:
                    result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                    count = result.scalar()
                    self.table_stats[table_name]['row_count'] = count
                except Exception as e:
                    logger.error(f"Failed to get row count for {table_name}: {e}")
    
    def record_table_access(self, table_name: str, operation: str):
        """Record table access."""
        stats = self.table_stats[table_name]
        stats['last_accessed'] = datetime.utcnow()
        
        if operation in ('INSERT', 'UPDATE', 'DELETE'):
            stats['last_modified'] = datetime.utcnow()
    
    def get_table_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get table statistics."""
        return dict(self.table_stats)


class DatabaseMonitor:
    """Main database monitoring system."""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        self.query_profiler = QueryProfiler()
        self.connection_monitor = ConnectionMonitor()
        self.table_metrics = TableMetrics()
        self.monitoring_enabled = True
        self._setup_listeners()
        
        # Start periodic metrics collection
        self._start_metrics_collector()
    
    def _setup_listeners(self):
        """Set up SQLAlchemy event listeners for monitoring."""
        
        # Query execution monitoring
        @event.listens_for(Engine, "before_cursor_execute", propagate=True)
        def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
            if self.monitoring_enabled:
                conn.info['query_start_time'] = time.time()
        
        @event.listens_for(Engine, "after_cursor_execute", propagate=True)
        def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
            if self.monitoring_enabled:
                duration = time.time() - conn.info.get('query_start_time', time.time())
                self.query_profiler.record_query(statement, duration, parameters)
                
                # Extract table name for metrics
                table_name = self._extract_table_name(statement)
                if table_name:
                    operation = self._extract_operation(statement)
                    self.table_metrics.record_table_access(table_name, operation)
        
        # Connection pool monitoring
        @event.listens_for(Pool, "connect", propagate=True)
        def pool_connect(dbapi_conn, connection_record):
            if self.monitoring_enabled:
                pool_status = self.db_manager.get_pool_status()
                self.connection_monitor.record_connection('connect', pool_status)
        
        @event.listens_for(Pool, "checkout", propagate=True)
        def pool_checkout(dbapi_conn, connection_record, connection_proxy):
            if self.monitoring_enabled:
                wait_time = time.time() - connection_record.info.get('checkout_time', time.time())
                self.connection_monitor.record_wait_time(wait_time)
    
    def _extract_table_name(self, query: str) -> Optional[str]:
        """Extract table name from query."""
        import re
        
        # Simple pattern matching for common queries
        patterns = [
            r'FROM\s+(\w+)',
            r'INSERT\s+INTO\s+(\w+)',
            r'UPDATE\s+(\w+)',
            r'DELETE\s+FROM\s+(\w+)'
        ]
        
        query_upper = query.upper()
        for pattern in patterns:
            match = re.search(pattern, query_upper)
            if match:
                return match.group(1).lower()
        
        return None
    
    def _extract_operation(self, query: str) -> str:
        """Extract operation type from query."""
        query_upper = query.upper().strip()
        
        if query_upper.startswith('SELECT'):
            return 'SELECT'
        elif query_upper.startswith('INSERT'):
            return 'INSERT'
        elif query_upper.startswith('UPDATE'):
            return 'UPDATE'
        elif query_upper.startswith('DELETE'):
            return 'DELETE'
        else:
            return 'OTHER'
    
    def _start_metrics_collector(self):
        """Start background thread for periodic metrics collection."""
        def collect_metrics():
            while self.monitoring_enabled:
                try:
                    # Update table metrics every 5 minutes
                    self.table_metrics.update_table_stats(self.db_manager.engine)
                except Exception as e:
                    logger.error(f"Failed to collect metrics: {e}")
                
                # Sleep for 5 minutes
                threading.Event().wait(300)
        
        collector_thread = threading.Thread(target=collect_metrics, daemon=True)
        collector_thread.start()
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get overall database health status."""
        # Check connection health
        connection_healthy = self.db_manager.health_check()
        
        # Get connection stats
        conn_stats = self.connection_monitor.get_connection_stats()
        
        # Get slow queries
        slow_queries = len(self.query_profiler.get_slow_queries())
        
        # Calculate health score
        health_score = 100
        
        if not connection_healthy:
            health_score -= 50
        
        if conn_stats['failed_connections'] > 0:
            failure_rate = conn_stats['failed_connections'] / max(conn_stats['total_connections'], 1)
            health_score -= min(failure_rate * 30, 30)
        
        if slow_queries > 10:
            health_score -= min(slow_queries, 20)
        
        return {
            'health_score': max(health_score, 0),
            'status': 'healthy' if health_score > 70 else 'degraded' if health_score > 30 else 'unhealthy',
            'connection_healthy': connection_healthy,
            'slow_queries': slow_queries,
            'failed_connections': conn_stats['failed_connections'],
            'timestamp': datetime.utcnow()
        }
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary."""
        # Query performance
        query_stats = self.query_profiler.get_query_stats()
        total_queries = sum(stats['count'] for stats in query_stats.values())
        total_time = sum(stats['total_time'] for stats in query_stats.values())
        
        # Connection performance
        conn_stats = self.connection_monitor.get_connection_stats()
        
        # Table metrics
        table_stats = self.table_metrics.get_table_stats()
        total_rows = sum(stats['row_count'] for stats in table_stats.values())
        total_size = sum(stats['size_bytes'] for stats in table_stats.values())
        
        return {
            'query_performance': {
                'total_queries': total_queries,
                'total_time': total_time,
                'avg_query_time': total_time / total_queries if total_queries > 0 else 0,
                'slow_queries': len(self.query_profiler.get_slow_queries()),
                'unique_queries': len(query_stats)
            },
            'connection_performance': {
                'peak_connections': conn_stats['peak_connections'],
                'total_connections': conn_stats['total_connections'],
                'failed_connections': conn_stats['failed_connections'],
                'avg_wait_time': conn_stats['avg_wait_time']
            },
            'database_size': {
                'total_rows': total_rows,
                'total_size_mb': total_size / (1024 * 1024) if total_size else 0,
                'table_count': len(table_stats)
            }
        }
    
    def get_recommendations(self) -> List[Dict[str, Any]]:
        """Get performance recommendations."""
        recommendations = []
        
        # Analyze slow queries
        slow_queries = self.query_profiler.get_slow_queries()
        if len(slow_queries) > 10:
            recommendations.append({
                'severity': 'high',
                'category': 'query_performance',
                'issue': f"Found {len(slow_queries)} slow queries",
                'recommendation': "Review and optimize slow queries, consider adding indexes"
            })
        
        # Analyze connection usage
        conn_stats = self.connection_monitor.get_connection_stats()
        pool_status = self.db_manager.get_pool_status()
        
        if pool_status.get('total', 0) >= pool_status.get('size', 20) * 0.8:
            recommendations.append({
                'severity': 'medium',
                'category': 'connection_pool',
                'issue': "Connection pool near capacity",
                'recommendation': "Increase connection pool size or optimize connection usage"
            })
        
        # Analyze table sizes
        table_stats = self.table_metrics.get_table_stats()
        for table_name, stats in table_stats.items():
            if stats['row_count'] > 1000000:
                recommendations.append({
                    'severity': 'medium',
                    'category': 'table_size',
                    'issue': f"Table '{table_name}' has {stats['row_count']:,} rows",
                    'recommendation': "Consider partitioning or archiving old data"
                })
        
        # Analyze query patterns
        top_queries = self.query_profiler.get_top_queries(by='total_time', limit=5)
        for query, stats in top_queries:
            if stats['avg_time'] > 0.5:
                recommendations.append({
                    'severity': 'medium',
                    'category': 'query_optimization',
                    'issue': f"Query averages {stats['avg_time']:.2f}s",
                    'recommendation': f"Optimize query: {query[:100]}..."
                })
        
        return recommendations
    
    def export_metrics(self, filepath: str):
        """Export monitoring metrics to file."""
        metrics = {
            'timestamp': datetime.utcnow().isoformat(),
            'health_status': self.get_health_status(),
            'performance_summary': self.get_performance_summary(),
            'recommendations': self.get_recommendations(),
            'query_stats': self.query_profiler.get_query_stats(),
            'connection_stats': self.connection_monitor.get_connection_stats(),
            'table_stats': self.table_metrics.get_table_stats()
        }
        
        with open(filepath, 'w') as f:
            json.dump(metrics, f, indent=2, default=str)
        
        logger.info(f"Metrics exported to: {filepath}")
    
    def reset_metrics(self):
        """Reset all monitoring metrics."""
        self.query_profiler = QueryProfiler()
        self.connection_monitor = ConnectionMonitor()
        self.table_metrics = TableMetrics()
        logger.info("Monitoring metrics reset")
    
    def enable_monitoring(self):
        """Enable monitoring."""
        self.monitoring_enabled = True
        logger.info("Database monitoring enabled")
    
    def disable_monitoring(self):
        """Disable monitoring."""
        self.monitoring_enabled = False
        logger.info("Database monitoring disabled")


# Global monitor instance
_monitor: Optional[DatabaseMonitor] = None


def get_monitor() -> DatabaseMonitor:
    """Get the global database monitor instance."""
    global _monitor
    if _monitor is None:
        _monitor = DatabaseMonitor()
    return _monitor


@contextmanager
def profile_query(name: str):
    """Context manager for profiling specific queries."""
    start_time = time.time()
    
    try:
        yield
    finally:
        duration = time.time() - start_time
        monitor = get_monitor()
        monitor.query_profiler.record_query(f"[PROFILED] {name}", duration)