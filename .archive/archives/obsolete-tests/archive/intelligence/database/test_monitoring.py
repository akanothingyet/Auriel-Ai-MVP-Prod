"""
Tests for database monitoring and performance tracking.
"""

import time
import json
import tempfile
from datetime import datetime
from collections import deque
from unittest.mock import patch, MagicMock, PropertyMock
import pytest

from backend.intelligence.database.monitoring import (
    QueryProfiler, ConnectionMonitor, TableMetrics,
    DatabaseMonitor, get_monitor, profile_query
)


class TestQueryProfiler:
    """Test query profiler functionality."""
    
    @pytest.fixture
    def profiler(self):
        """Create query profiler."""
        return QueryProfiler(max_history=10)
    
    def test_record_query(self, profiler):
        """Test recording query execution."""
        query = "SELECT * FROM users WHERE id = 123"
        duration = 0.5
        
        profiler.record_query(query, duration)
        
        # Check history
        assert len(profiler.query_history) == 1
        record = profiler.query_history[0]
        assert record['query'] == query
        assert record['duration'] == duration
        assert 'timestamp' in record
    
    def test_query_normalization(self, profiler):
        """Test query normalization for grouping."""
        # Similar queries with different values
        queries = [
            "SELECT * FROM users WHERE id = 123",
            "SELECT * FROM users WHERE id = 456",
            "SELECT * FROM users WHERE id = 789"
        ]
        
        for i, query in enumerate(queries):
            profiler.record_query(query, 0.1 * (i + 1))
        
        # Should be grouped as one normalized query
        stats = profiler.get_query_stats()
        assert len(stats) == 1
        
        normalized = list(stats.keys())[0]
        assert "?" in normalized  # Numbers replaced with ?
        
        # Check aggregated stats
        query_stats = stats[normalized]
        assert query_stats['count'] == 3
        assert query_stats['total_time'] == 0.6  # 0.1 + 0.2 + 0.3
        assert query_stats['min_time'] == 0.1
        assert query_stats['max_time'] == 0.3
        assert query_stats['avg_time'] == 0.2
    
    def test_slow_query_detection(self, profiler):
        """Test slow query detection."""
        profiler.slow_query_threshold = 1.0
        
        # Fast query
        profiler.record_query("SELECT 1", 0.1)
        
        # Slow query
        profiler.record_query("SELECT * FROM large_table", 2.5)
        
        slow_queries = profiler.get_slow_queries()
        assert len(slow_queries) == 1
        assert slow_queries[0]['duration'] == 2.5
    
    def test_top_queries(self, profiler):
        """Test getting top queries by different metrics."""
        # Record various queries
        profiler.record_query("SELECT * FROM users", 0.1)
        profiler.record_query("SELECT * FROM users", 0.2)
        profiler.record_query("SELECT * FROM users", 0.3)  # 3 times, total 0.6s
        
        profiler.record_query("SELECT * FROM posts", 1.0)
        profiler.record_query("SELECT * FROM posts", 1.0)  # 2 times, total 2.0s
        
        profiler.record_query("SELECT * FROM comments", 5.0)  # 1 time, 5.0s
        
        # Top by count
        top_by_count = profiler.get_top_queries(by='count', limit=2)
        assert len(top_by_count) == 2
        assert 'users' in top_by_count[0][0]  # Most frequent
        
        # Top by total time
        top_by_time = profiler.get_top_queries(by='total_time', limit=2)
        assert 'comments' in top_by_time[0][0]  # Highest total time
        
        # Top by average time
        top_by_avg = profiler.get_top_queries(by='avg_time', limit=2)
        assert 'comments' in top_by_avg[0][0]  # Highest average
    
    def test_max_history_limit(self, profiler):
        """Test that history respects max limit."""
        # Record more queries than max_history
        for i in range(15):
            profiler.record_query(f"SELECT {i}", 0.1)
        
        # Should only keep last 10
        assert len(profiler.query_history) == 10
        
        # Oldest queries should be removed
        queries = [r['query'] for r in profiler.query_history]
        assert "SELECT 4" not in queries
        assert "SELECT 14" in queries


class TestConnectionMonitor:
    """Test connection monitoring."""
    
    @pytest.fixture
    def monitor(self):
        """Create connection monitor."""
        return ConnectionMonitor()
    
    def test_record_connection(self, monitor):
        """Test recording connection events."""
        pool_status = {
            'size': 20,
            'checked_in': 15,
            'overflow': 2,
            'total': 7
        }
        
        monitor.record_connection('connect', pool_status)
        
        assert len(monitor.connection_history) == 1
        assert monitor.total_connections == 1
        assert monitor.peak_connections == 7
    
    def test_peak_connections_tracking(self, monitor):
        """Test tracking peak connection usage."""
        # Simulate connection pool growth
        for i in range(5):
            pool_status = {'total': i * 5}
            monitor.record_connection('connect', pool_status)
        
        assert monitor.peak_connections == 20  # Maximum was 4 * 5
    
    def test_failed_connections(self, monitor):
        """Test tracking failed connections."""
        monitor.record_connection('connect', {'total': 5})
        monitor.record_connection('connect_failed', {'total': 5})
        monitor.record_connection('connect', {'total': 6})
        
        assert monitor.total_connections == 2
        assert monitor.failed_connections == 1
    
    def test_wait_time_tracking(self, monitor):
        """Test connection wait time tracking."""
        wait_times = [0.1, 0.2, 0.5, 0.3, 0.1]
        
        for wait_time in wait_times:
            monitor.record_wait_time(wait_time)
        
        stats = monitor.get_connection_stats()
        assert stats['avg_wait_time'] == sum(wait_times) / len(wait_times)
        assert stats['max_wait_time'] == 0.5


class TestTableMetrics:
    """Test table-level metrics tracking."""
    
    @pytest.fixture
    def metrics(self):
        """Create table metrics tracker."""
        return TableMetrics()
    
    def test_table_access_recording(self, metrics):
        """Test recording table access."""
        metrics.record_table_access('users', 'SELECT')
        metrics.record_table_access('users', 'UPDATE')
        
        stats = metrics.get_table_stats()
        assert 'users' in stats
        assert stats['users']['last_accessed'] is not None
        assert stats['users']['last_modified'] is not None
    
    @patch('sqlalchemy.engine.Engine')
    def test_update_table_stats_postgresql(self, mock_engine, metrics):
        """Test updating table statistics for PostgreSQL."""
        # Mock PostgreSQL connection
        mock_engine.dialect.name = 'postgresql'
        mock_conn = MagicMock()
        mock_engine.connect.return_value.__enter__.return_value = mock_conn
        
        # Mock query results
        mock_result = MagicMock()
        mock_result.__iter__ = lambda self: iter([
            MagicMock(
                tablename='users',
                table_size=1024000,
                index_size=512000,
                read_count=1000,
                write_count=100
            )
        ])
        mock_conn.execute.return_value = mock_result
        
        # Update stats
        metrics.update_table_stats(mock_engine)
        
        stats = metrics.get_table_stats()
        assert stats['users']['size_bytes'] == 1024000
        assert stats['users']['index_size_bytes'] == 512000


class TestDatabaseMonitor:
    """Test main database monitoring system."""
    
    @pytest.fixture
    def monitor(self):
        """Create database monitor."""
        with patch('src.intelligence.database.monitoring.get_db_manager'):
            monitor = DatabaseMonitor()
            monitor.monitoring_enabled = False  # Disable background thread
            yield monitor
    
    def test_extract_table_name(self, monitor):
        """Test extracting table name from queries."""
        queries = [
            ("SELECT * FROM users WHERE id = 1", "users"),
            ("INSERT INTO posts (title) VALUES ('test')", "posts"),
            ("UPDATE comments SET text = 'new' WHERE id = 1", "comments"),
            ("DELETE FROM sessions WHERE expired = true", "sessions"),
            ("Complex query", None)
        ]
        
        for query, expected_table in queries:
            table = monitor._extract_table_name(query)
            assert table == expected_table
    
    def test_extract_operation(self, monitor):
        """Test extracting operation type from queries."""
        queries = [
            ("SELECT * FROM users", "SELECT"),
            ("INSERT INTO posts VALUES (1)", "INSERT"),
            ("UPDATE users SET name = 'test'", "UPDATE"),
            ("DELETE FROM sessions", "DELETE"),
            ("CREATE TABLE test (id INT)", "OTHER")
        ]
        
        for query, expected_op in queries:
            operation = monitor._extract_operation(query)
            assert operation == expected_op
    
    def test_health_status(self, monitor):
        """Test health status calculation."""
        # Mock healthy state
        monitor.db_manager.health_check = MagicMock(return_value=True)
        monitor.connection_monitor.get_connection_stats = MagicMock(return_value={
            'failed_connections': 0,
            'total_connections': 100
        })
        monitor.query_profiler.get_slow_queries = MagicMock(return_value=[])
        
        health = monitor.get_health_status()
        assert health['health_score'] == 100
        assert health['status'] == 'healthy'
        
        # Mock degraded state
        monitor.connection_monitor.get_connection_stats = MagicMock(return_value={
            'failed_connections': 10,
            'total_connections': 100
        })
        monitor.query_profiler.get_slow_queries = MagicMock(return_value=[1] * 15)
        
        health = monitor.get_health_status()
        assert health['health_score'] < 100
        assert health['status'] == 'degraded'
    
    def test_performance_summary(self, monitor):
        """Test performance summary generation."""
        # Mock data
        monitor.query_profiler.get_query_stats = MagicMock(return_value={
            'query1': {'count': 10, 'total_time': 5.0},
            'query2': {'count': 5, 'total_time': 2.5}
        })
        monitor.query_profiler.get_slow_queries = MagicMock(return_value=[1, 2])
        
        monitor.connection_monitor.get_connection_stats = MagicMock(return_value={
            'peak_connections': 50,
            'total_connections': 1000,
            'failed_connections': 5,
            'avg_wait_time': 0.05
        })
        
        monitor.table_metrics.get_table_stats = MagicMock(return_value={
            'users': {'row_count': 10000, 'size_bytes': 1048576},
            'posts': {'row_count': 50000, 'size_bytes': 5242880}
        })
        
        summary = monitor.get_performance_summary()
        
        assert summary['query_performance']['total_queries'] == 15
        assert summary['query_performance']['total_time'] == 7.5
        assert summary['query_performance']['slow_queries'] == 2
        assert summary['connection_performance']['peak_connections'] == 50
        assert summary['database_size']['total_rows'] == 60000
    
    def test_recommendations(self, monitor):
        """Test performance recommendations."""
        # Mock poor performance
        monitor.query_profiler.get_slow_queries = MagicMock(
            return_value=[1] * 20  # Many slow queries
        )
        monitor.query_profiler.get_top_queries = MagicMock(return_value=[
            ('slow_query', {'avg_time': 2.0})
        ])
        
        monitor.db_manager.get_pool_status = MagicMock(return_value={
            'size': 20,
            'total': 18  # Near capacity
        })
        
        monitor.table_metrics.get_table_stats = MagicMock(return_value={
            'large_table': {'row_count': 2000000}
        })
        
        recommendations = monitor.get_recommendations()
        
        # Should have recommendations for each issue
        assert any(r['category'] == 'query_performance' for r in recommendations)
        assert any(r['category'] == 'connection_pool' for r in recommendations)
        assert any(r['category'] == 'table_size' for r in recommendations)
    
    def test_export_metrics(self, monitor):
        """Test exporting metrics to file."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            filepath = f.name
        
        try:
            monitor.export_metrics(filepath)
            
            # Verify file contents
            with open(filepath, 'r') as f:
                metrics = json.load(f)
            
            assert 'timestamp' in metrics
            assert 'health_status' in metrics
            assert 'performance_summary' in metrics
            assert 'recommendations' in metrics
        finally:
            os.unlink(filepath)
    
    def test_reset_metrics(self, monitor):
        """Test resetting monitoring metrics."""
        # Add some data
        monitor.query_profiler.record_query("SELECT 1", 0.1)
        monitor.connection_monitor.record_connection('connect', {'total': 5})
        
        # Reset
        monitor.reset_metrics()
        
        # Verify reset
        assert len(monitor.query_profiler.query_history) == 0
        assert len(monitor.connection_monitor.connection_history) == 0


class TestGlobalFunctions:
    """Test global monitoring functions."""
    
    def test_get_monitor_singleton(self):
        """Test monitor singleton pattern."""
        monitor1 = get_monitor()
        monitor2 = get_monitor()
        
        assert monitor1 is monitor2
    
    def test_profile_query_context_manager(self):
        """Test query profiling context manager."""
        monitor = get_monitor()
        monitor.query_profiler.query_history.clear()
        
        with profile_query("test_operation"):
            time.sleep(0.1)  # Simulate work
        
        # Should have recorded the profiled query
        assert len(monitor.query_profiler.query_history) > 0
        last_query = monitor.query_profiler.query_history[-1]
        assert "[PROFILED] test_operation" in last_query['query']
        assert last_query['duration'] >= 0.1


class TestMonitoringIntegration:
    """Test monitoring integration with database operations."""
    
    @pytest.fixture
    def monitor(self):
        """Create monitor with mocked database."""
        with patch('src.intelligence.database.monitoring.get_db_manager') as mock_get_db:
            mock_db = MagicMock()
            mock_db.engine = MagicMock()
            mock_db.get_pool_status.return_value = {'size': 20, 'total': 5}
            mock_get_db.return_value = mock_db
            
            monitor = DatabaseMonitor()
            monitor.monitoring_enabled = False
            yield monitor
    
    def test_monitoring_enable_disable(self, monitor):
        """Test enabling and disabling monitoring."""
        monitor.disable_monitoring()
        assert monitor.monitoring_enabled is False
        
        monitor.enable_monitoring()
        assert monitor.monitoring_enabled is True