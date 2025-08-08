"""
Query Performance Tracking System - Advanced Query Performance Analysis
=======================================================================

Enhanced query performance tracking with detailed analysis, pattern detection,
optimization recommendations, and real-time monitoring capabilities.
"""

import logging
import time
import json
import hashlib
import statistics
from typing import Dict, List, Optional, Any, Tuple, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import asyncio
import threading

# Import existing database infrastructure
from .postgres_config import PostgreSQLConfig
from .performance_monitor import DatabasePerformanceMonitor, MetricType
from ..cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)


class QueryCategory(Enum):
    """Query category classifications"""
    READ_ONLY = "read_only"
    WRITE_HEAVY = "write_heavy"
    ANALYTICS = "analytics"
    REAL_TIME = "real_time"
    BATCH_PROCESSING = "batch_processing"
    ADMINISTRATIVE = "administrative"


class PerformanceIssueType(Enum):
    """Types of performance issues"""
    SLOW_EXECUTION = "slow_execution"
    HIGH_FREQUENCY = "high_frequency"
    RESOURCE_INTENSIVE = "resource_intensive"
    INEFFICIENT_PLAN = "inefficient_plan"
    LOCK_CONTENTION = "lock_contention"
    INDEX_MISSING = "index_missing"
    SEQUENTIAL_SCAN = "sequential_scan"


@dataclass
class QueryFingerprint:
    """Query fingerprint for pattern analysis"""
    query_hash: str
    normalized_query: str
    query_pattern: str
    table_names: List[str]
    operation_type: str
    parameter_count: int
    complexity_score: float


@dataclass
class QueryPerformanceMetric:
    """Detailed query performance metric"""
    query_hash: str
    fingerprint: QueryFingerprint
    execution_time_ms: float
    rows_examined: int
    rows_returned: int
    buffer_hits: int
    buffer_reads: int
    cpu_time_ms: float
    io_time_ms: float
    lock_time_ms: float
    plan_time_ms: float
    execution_count: int
    timestamp: datetime
    connection_info: Dict[str, Any] = field(default_factory=dict)
    plan_info: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QueryPerformanceAlert:
    """Query performance alert"""
    alert_id: str
    query_hash: str
    issue_type: PerformanceIssueType
    severity: str
    message: str
    metric_values: Dict[str, float]
    recommendations: List[str]
    timestamp: datetime
    resolved: bool = False


@dataclass
class QueryTrend:
    """Query performance trend analysis"""
    query_hash: str
    time_period_hours: int
    execution_count: int
    avg_execution_time_ms: float
    min_execution_time_ms: float
    max_execution_time_ms: float
    p95_execution_time_ms: float
    p99_execution_time_ms: float
    trend_direction: str  # 'improving', 'degrading', 'stable'
    trend_strength: float  # 0-1 scale
    anomaly_count: int


class QueryPerformanceTracker:
    """
    Advanced query performance tracking system with pattern detection,
    trend analysis, and intelligent optimization recommendations.
    """
    
    # Performance thresholds for query analysis
    PERFORMANCE_THRESHOLDS = {
        'slow_query_ms': 1000,
        'very_slow_query_ms': 5000,
        'high_frequency_calls_per_minute': 100,
        'high_cpu_time_ms': 2000,
        'high_io_time_ms': 3000,
        'low_cache_hit_ratio': 0.8,
        'high_rows_examined_ratio': 10,  # examined/returned ratio
        'sequential_scan_warning_rows': 10000
    }
    
    def __init__(self, 
                 db_config: PostgreSQLConfig,
                 performance_monitor: Optional[DatabasePerformanceMonitor] = None,
                 redis_cache: Optional[RedisCache] = None):
        self.db_config = db_config
        self.performance_monitor = performance_monitor
        self.redis_cache = redis_cache
        
        # Query performance tracking
        self.query_metrics: Dict[str, List[QueryPerformanceMetric]] = defaultdict(list)
        self.query_fingerprints: Dict[str, QueryFingerprint] = {}
        self.query_trends: Dict[str, QueryTrend] = {}
        
        # Performance issue tracking
        self.performance_issues: Dict[str, List[QueryPerformanceAlert]] = defaultdict(list)
        self.resolved_issues: List[QueryPerformanceAlert] = []
        
        # Pattern analysis
        self.query_patterns: Dict[str, List[str]] = defaultdict(list)  # pattern -> query_hashes
        self.table_access_patterns: Dict[str, Set[str]] = defaultdict(set)  # table -> query_hashes
        
        # Real-time tracking
        self.tracking_active = False
        self.tracking_thread = None
        self.tracking_interval = 10  # seconds
        
        # Query execution cache for real-time analysis
        self.recent_executions: deque = deque(maxlen=1000)
        self.execution_stats: Dict[str, Dict[str, Any]] = defaultdict(dict)
        
        # Initialize tracking system
        self._initialize_tracking_system()
        
        logger.info("QueryPerformanceTracker initialized")
    
    def _initialize_tracking_system(self):
        """Initialize the query performance tracking system"""
        try:
            with self.db_config.get_cursor() as cursor:
                # Create query performance tracking schema
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS query_performance
                """)
                
                # Create detailed query metrics table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS query_performance.detailed_metrics (
                        id SERIAL PRIMARY KEY,
                        query_hash VARCHAR(64) NOT NULL,
                        normalized_query TEXT NOT NULL,
                        query_pattern VARCHAR(255),
                        execution_time_ms DOUBLE PRECISION NOT NULL,
                        rows_examined BIGINT,
                        rows_returned BIGINT,
                        buffer_hits BIGINT,
                        buffer_reads BIGINT,
                        cpu_time_ms DOUBLE PRECISION,
                        io_time_ms DOUBLE PRECISION,
                        lock_time_ms DOUBLE PRECISION,
                        plan_time_ms DOUBLE PRECISION,
                        execution_count INTEGER DEFAULT 1,
                        connection_info JSONB,
                        plan_info JSONB,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create query fingerprints table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS query_performance.fingerprints (
                        query_hash VARCHAR(64) PRIMARY KEY,
                        normalized_query TEXT NOT NULL,
                        query_pattern VARCHAR(255) NOT NULL,
                        table_names TEXT[] NOT NULL,
                        operation_type VARCHAR(50) NOT NULL,
                        parameter_count INTEGER NOT NULL,
                        complexity_score DOUBLE PRECISION NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create performance alerts table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS query_performance.alerts (
                        id SERIAL PRIMARY KEY,
                        alert_id VARCHAR(64) UNIQUE NOT NULL,
                        query_hash VARCHAR(64) NOT NULL,
                        issue_type VARCHAR(50) NOT NULL,
                        severity VARCHAR(20) NOT NULL,
                        message TEXT NOT NULL,
                        metric_values JSONB NOT NULL,
                        recommendations TEXT[] NOT NULL,
                        resolved BOOLEAN DEFAULT FALSE,
                        resolution_time TIMESTAMP,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create query trends table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS query_performance.trends (
                        id SERIAL PRIMARY KEY,
                        query_hash VARCHAR(64) NOT NULL,
                        time_period_hours INTEGER NOT NULL,
                        execution_count INTEGER NOT NULL,
                        avg_execution_time_ms DOUBLE PRECISION NOT NULL,
                        min_execution_time_ms DOUBLE PRECISION NOT NULL,
                        max_execution_time_ms DOUBLE PRECISION NOT NULL,
                        p95_execution_time_ms DOUBLE PRECISION NOT NULL,
                        p99_execution_time_ms DOUBLE PRECISION NOT NULL,
                        trend_direction VARCHAR(20) NOT NULL,
                        trend_strength DOUBLE PRECISION NOT NULL,
                        anomaly_count INTEGER DEFAULT 0,
                        analysis_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create indexes for performance
                indexes = [
                    "CREATE INDEX IF NOT EXISTS idx_detailed_metrics_hash_time ON query_performance.detailed_metrics(query_hash, timestamp DESC)",
                    "CREATE INDEX IF NOT EXISTS idx_detailed_metrics_execution_time ON query_performance.detailed_metrics(execution_time_ms DESC)",
                    "CREATE INDEX IF NOT EXISTS idx_fingerprints_pattern ON query_performance.fingerprints(query_pattern)",
                    "CREATE INDEX IF NOT EXISTS idx_alerts_severity_resolved ON query_performance.alerts(severity, resolved, created_at DESC)",
                    "CREATE INDEX IF NOT EXISTS idx_trends_hash_period ON query_performance.trends(query_hash, time_period_hours)"
                ]
                
                for index_sql in indexes:
                    cursor.execute(index_sql)
                
                # Enable pg_stat_statements if not already enabled
                cursor.execute("CREATE EXTENSION IF NOT EXISTS pg_stat_statements")
                
        except Exception as e:
            logger.error(f"Error initializing query performance tracking: {e}")
            raise
    
    def start_tracking(self):
        """Start real-time query performance tracking"""
        if self.tracking_active:
            logger.warning("Query performance tracking is already active")
            return
        
        self.tracking_active = True
        self.tracking_thread = threading.Thread(
            target=self._tracking_loop,
            daemon=True
        )
        self.tracking_thread.start()
        
        logger.info("Query performance tracking started")
    
    def stop_tracking(self):
        """Stop query performance tracking"""
        self.tracking_active = False
        
        if self.tracking_thread:
            self.tracking_thread.join(timeout=5)
        
        logger.info("Query performance tracking stopped")
    
    def _tracking_loop(self):
        """Main query performance tracking loop"""
        logger.info("Query performance tracking loop started")
        
        while self.tracking_active:
            try:
                # Collect current query performance data
                self._collect_query_metrics()
                
                # Analyze patterns and trends
                self._analyze_query_patterns()
                
                # Check for performance issues
                self._detect_performance_issues()
                
                # Update trends
                self._update_query_trends()
                
                # Cache key metrics
                self._cache_performance_insights()
                
                # Cleanup old data
                self._cleanup_old_tracking_data()
                
                time.sleep(self.tracking_interval)
                
            except Exception as e:
                logger.error(f"Error in query performance tracking loop: {e}")
                time.sleep(self.tracking_interval)
    
    def _collect_query_metrics(self):
        """Collect detailed query performance metrics"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get detailed query statistics from pg_stat_statements
                cursor.execute("""
                    SELECT 
                        query,
                        calls,
                        total_time,
                        mean_time,
                        rows,
                        100.0 * shared_blks_hit / NULLIF(shared_blks_hit + shared_blks_read, 0) as hit_percent,
                        shared_blks_hit,
                        shared_blks_read,
                        shared_blks_dirtied,
                        shared_blks_written,
                        local_blks_hit,
                        local_blks_read,
                        temp_blks_read,
                        temp_blks_written,
                        blk_read_time,
                        blk_write_time
                    FROM pg_stat_statements
                    WHERE query NOT LIKE '%pg_stat_statements%'
                    AND query NOT LIKE '%information_schema%'
                    AND query NOT LIKE '%pg_catalog%'
                    ORDER BY mean_time DESC
                    LIMIT 100
                """)
                
                current_time = datetime.now()
                
                for row in cursor.fetchall():
                    query_text = row[0]
                    calls = row[1]
                    total_time = row[2]
                    mean_time = row[3]
                    rows_returned = row[4] or 0
                    hit_percent = row[5] or 0
                    shared_hits = row[6] or 0
                    shared_reads = row[7] or 0
                    blk_read_time = row[14] or 0
                    blk_write_time = row[15] or 0
                    
                    # Create query fingerprint
                    fingerprint = self._create_query_fingerprint(query_text)
                    
                    # Create performance metric
                    metric = QueryPerformanceMetric(
                        query_hash=fingerprint.query_hash,
                        fingerprint=fingerprint,
                        execution_time_ms=mean_time,
                        rows_examined=max(rows_returned * 2, 1),  # Estimate
                        rows_returned=rows_returned,
                        buffer_hits=shared_hits,
                        buffer_reads=shared_reads,
                        cpu_time_ms=mean_time - blk_read_time - blk_write_time,
                        io_time_ms=blk_read_time + blk_write_time,
                        lock_time_ms=0,  # Would need lock monitoring
                        plan_time_ms=mean_time * 0.1,  # Estimate
                        execution_count=calls,
                        timestamp=current_time,
                        connection_info={'hit_percent': hit_percent}
                    )
                    
                    # Store metric
                    self.query_metrics[fingerprint.query_hash].append(metric)
                    self.query_fingerprints[fingerprint.query_hash] = fingerprint
                    
                    # Add to recent executions for real-time analysis
                    self.recent_executions.append(metric)
                    
                    # Store in database
                    self._store_query_metric(metric)
                    
                    # Limit metrics per query to prevent memory issues
                    if len(self.query_metrics[fingerprint.query_hash]) > 100:
                        self.query_metrics[fingerprint.query_hash] = self.query_metrics[fingerprint.query_hash][-50:]
                
        except Exception as e:
            logger.error(f"Error collecting query metrics: {e}")
    
    def _create_query_fingerprint(self, query_text: str) -> QueryFingerprint:
        """Create a fingerprint for query pattern analysis"""
        try:
            # Normalize query for pattern matching
            normalized_query = self._normalize_query(query_text)
            
            # Create hash
            query_hash = hashlib.sha256(normalized_query.encode()).hexdigest()[:16]
            
            # Extract query pattern
            query_pattern = self._extract_query_pattern(normalized_query)
            
            # Extract table names
            table_names = self._extract_table_names(normalized_query)
            
            # Determine operation type
            operation_type = self._determine_operation_type(normalized_query)
            
            # Count parameters
            parameter_count = normalized_query.count('?')
            
            # Calculate complexity score
            complexity_score = self._calculate_complexity_score(normalized_query, table_names)
            
            return QueryFingerprint(
                query_hash=query_hash,
                normalized_query=normalized_query,
                query_pattern=query_pattern,
                table_names=table_names,
                operation_type=operation_type,
                parameter_count=parameter_count,
                complexity_score=complexity_score
            )
            
        except Exception as e:
            logger.error(f"Error creating query fingerprint: {e}")
            # Return a basic fingerprint
            query_hash = hashlib.sha256(query_text.encode()).hexdigest()[:16]
            return QueryFingerprint(
                query_hash=query_hash,
                normalized_query=query_text,
                query_pattern="unknown",
                table_names=[],
                operation_type="unknown",
                parameter_count=0,
                complexity_score=1.0
            )
    
    def _normalize_query(self, query_text: str) -> str:
        """Normalize query for pattern matching"""
        import re
        
        # Remove extra whitespace
        normalized = ' '.join(query_text.split())
        
        # Replace string literals with placeholders
        normalized = re.sub(r"'[^']*'", "'?'", normalized)
        
        # Replace numeric literals with placeholders
        normalized = re.sub(r'\b\d+\b', '?', normalized)
        
        # Convert to lowercase
        normalized = normalized.lower()
        
        return normalized
    
    def _extract_query_pattern(self, normalized_query: str) -> str:
        """Extract high-level query pattern"""
        query_lower = normalized_query.lower().strip()
        
        if query_lower.startswith('select'):
            if 'join' in query_lower:
                return 'SELECT_JOIN'
            elif 'group by' in query_lower:
                return 'SELECT_AGGREGATE'
            elif 'order by' in query_lower:
                return 'SELECT_ORDERED'
            else:
                return 'SELECT_SIMPLE'
        elif query_lower.startswith('insert'):
            return 'INSERT'
        elif query_lower.startswith('update'):
            return 'UPDATE'
        elif query_lower.startswith('delete'):
            return 'DELETE'
        elif query_lower.startswith('with'):
            return 'CTE'
        else:
            return 'OTHER'
    
    def _extract_table_names(self, normalized_query: str) -> List[str]:
        """Extract table names from normalized query"""
        import re
        
        table_names = []
        
        # Simple regex patterns for table extraction
        patterns = [
            r'from\s+([a-zA-Z_][a-zA-Z0-9_]*)',
            r'join\s+([a-zA-Z_][a-zA-Z0-9_]*)',
            r'update\s+([a-zA-Z_][a-zA-Z0-9_]*)',
            r'insert\s+into\s+([a-zA-Z_][a-zA-Z0-9_]*)',
            r'delete\s+from\s+([a-zA-Z_][a-zA-Z0-9_]*)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, normalized_query, re.IGNORECASE)
            table_names.extend(matches)
        
        return list(set(table_names))
    
    def _determine_operation_type(self, normalized_query: str) -> str:
        """Determine the operation type of the query"""
        query_lower = normalized_query.lower().strip()
        
        if query_lower.startswith('select'):
            return 'READ'
        elif query_lower.startswith(('insert', 'update', 'delete')):
            return 'WRITE'
        elif query_lower.startswith(('create', 'alter', 'drop')):
            return 'DDL'
        else:
            return 'OTHER'
    
    def _calculate_complexity_score(self, normalized_query: str, table_names: List[str]) -> float:
        """Calculate query complexity score (0-10 scale)"""
        score = 1.0  # Base score
        
        # Table count factor
        score += len(table_names) * 0.5
        
        # Join complexity
        join_count = normalized_query.lower().count('join')
        score += join_count * 1.0
        
        # Subquery complexity
        subquery_count = normalized_query.count('(') - normalized_query.count(')')
        score += abs(subquery_count) * 0.5
        
        # Aggregate functions
        aggregates = ['count', 'sum', 'avg', 'min', 'max', 'group by']
        for agg in aggregates:
            if agg in normalized_query.lower():
                score += 0.5
        
        # Window functions
        if 'over(' in normalized_query.lower():
            score += 2.0
        
        # CTEs
        if normalized_query.lower().startswith('with'):
            score += 1.5
        
        return min(score, 10.0)  # Cap at 10
    
    def _analyze_query_patterns(self):
        """Analyze query patterns for optimization opportunities"""
        try:
            # Group queries by pattern
            pattern_groups = defaultdict(list)
            
            for query_hash, fingerprint in self.query_fingerprints.items():
                pattern_groups[fingerprint.query_pattern].append(query_hash)
            
            # Analyze each pattern group
            for pattern, query_hashes in pattern_groups.items():
                self.query_patterns[pattern] = query_hashes
                
                # Track table access patterns
                for query_hash in query_hashes:
                    fingerprint = self.query_fingerprints[query_hash]
                    for table_name in fingerprint.table_names:
                        self.table_access_patterns[table_name].add(query_hash)
            
        except Exception as e:
            logger.error(f"Error analyzing query patterns: {e}")
    
    def _detect_performance_issues(self):
        """Detect query performance issues and create alerts"""
        try:
            current_time = datetime.now()
            
            for query_hash, metrics in self.query_metrics.items():
                if not metrics:
                    continue
                
                latest_metric = metrics[-1]
                fingerprint = self.query_fingerprints.get(query_hash)
                
                if not fingerprint:
                    continue
                
                issues = []
                
                # Check for slow execution
                if latest_metric.execution_time_ms > self.PERFORMANCE_THRESHOLDS['slow_query_ms']:
                    severity = 'ERROR' if latest_metric.execution_time_ms > self.PERFORMANCE_THRESHOLDS['very_slow_query_ms'] else 'WARNING'
                    issues.append(self._create_performance_alert(
                        query_hash,
                        PerformanceIssueType.SLOW_EXECUTION,
                        severity,
                        f"Query execution time: {latest_metric.execution_time_ms:.1f}ms",
                        {'execution_time_ms': latest_metric.execution_time_ms},
                        self._get_slow_query_recommendations(latest_metric, fingerprint)
                    ))
                
                # Check for high frequency
                recent_executions = len([m for m in metrics if m.timestamp > current_time - timedelta(minutes=1)])
                if recent_executions > self.PERFORMANCE_THRESHOLDS['high_frequency_calls_per_minute']:
                    issues.append(self._create_performance_alert(
                        query_hash,
                        PerformanceIssueType.HIGH_FREQUENCY,
                        'WARNING',
                        f"High frequency query: {recent_executions} executions/minute",
                        {'executions_per_minute': recent_executions},
                        ["Consider caching query results", "Review query necessity", "Implement query batching"]
                    ))
                
                # Check for resource intensive queries
                if latest_metric.cpu_time_ms > self.PERFORMANCE_THRESHOLDS['high_cpu_time_ms']:
                    issues.append(self._create_performance_alert(
                        query_hash,
                        PerformanceIssueType.RESOURCE_INTENSIVE,
                        'WARNING',
                        f"High CPU usage: {latest_metric.cpu_time_ms:.1f}ms",
                        {'cpu_time_ms': latest_metric.cpu_time_ms},
                        ["Review query complexity", "Consider query optimization", "Check for missing indexes"]
                    ))
                
                # Check for poor cache hit ratio
                hit_percent = latest_metric.connection_info.get('hit_percent', 100)
                if hit_percent < self.PERFORMANCE_THRESHOLDS['low_cache_hit_ratio'] * 100:
                    issues.append(self._create_performance_alert(
                        query_hash,
                        PerformanceIssueType.INEFFICIENT_PLAN,
                        'WARNING',
                        f"Low cache hit ratio: {hit_percent:.1f}%",
                        {'cache_hit_percent': hit_percent},
                        ["Check for sequential scans", "Review index usage", "Consider query restructuring"]
                    ))
                
                # Store alerts
                for alert in issues:
                    self.performance_issues[query_hash].append(alert)
                    self._store_performance_alert(alert)
            
        except Exception as e:
            logger.error(f"Error detecting performance issues: {e}")
    
    def _create_performance_alert(self, query_hash: str, issue_type: PerformanceIssueType, 
                                severity: str, message: str, metric_values: Dict[str, float],
                                recommendations: List[str]) -> QueryPerformanceAlert:
        """Create a performance alert"""
        alert_id = f"{query_hash}_{issue_type.value}_{int(time.time())}"
        
        return QueryPerformanceAlert(
            alert_id=alert_id,
            query_hash=query_hash,
            issue_type=issue_type,
            severity=severity,
            message=message,
            metric_values=metric_values,
            recommendations=recommendations,
            timestamp=datetime.now()
        )
    
    def _get_slow_query_recommendations(self, metric: QueryPerformanceMetric, 
                                     fingerprint: QueryFingerprint) -> List[str]:
        """Get recommendations for slow queries"""
        recommendations = []
        
        if metric.execution_time_ms > 5000:
            recommendations.append("Consider breaking down complex query into smaller parts")
        
        if fingerprint.complexity_score > 7:
            recommendations.append("Query complexity is high - review for simplification opportunities")
        
        if len(fingerprint.table_names) > 5:
            recommendations.append("Many tables involved - check if all JOINs are necessary")
        
        if fingerprint.query_pattern == 'SELECT_JOIN':
            recommendations.append("Review JOIN conditions and ensure proper indexes exist")
        
        if metric.io_time_ms > 1000:
            recommendations.append("High I/O time - check for missing indexes or large sequential scans")
        
        recommendations.extend([
            "Analyze query execution plan with EXPLAIN ANALYZE",
            "Check for missing or unused indexes",
            "Consider query result caching"
        ])
        
        return recommendations
    
    def _update_query_trends(self):
        """Update query performance trends"""
        try:
            current_time = datetime.now()
            
            for query_hash, metrics in self.query_metrics.items():
                if len(metrics) < 5:  # Need sufficient data for trend analysis
                    continue
                
                # Analyze different time periods
                for period_hours in [1, 6, 24]:
                    cutoff_time = current_time - timedelta(hours=period_hours)
                    period_metrics = [m for m in metrics if m.timestamp >= cutoff_time]
                    
                    if len(period_metrics) < 2:
                        continue
                    
                    execution_times = [m.execution_time_ms for m in period_metrics]
                    
                    trend = QueryTrend(
                        query_hash=query_hash,
                        time_period_hours=period_hours,
                        execution_count=len(period_metrics),
                        avg_execution_time_ms=statistics.mean(execution_times),
                        min_execution_time_ms=min(execution_times),
                        max_execution_time_ms=max(execution_times),
                        p95_execution_time_ms=self._percentile(execution_times, 95),
                        p99_execution_time_ms=self._percentile(execution_times, 99),
                        trend_direction=self._calculate_trend_direction(execution_times),
                        trend_strength=self._calculate_trend_strength(execution_times),
                        anomaly_count=self._count_anomalies(execution_times)
                    )
                    
                    self.query_trends[f"{query_hash}_{period_hours}h"] = trend
                    self._store_query_trend(trend)
            
        except Exception as e:
            logger.error(f"Error updating query trends: {e}")
    
    def _percentile(self, values: List[float], percentile: int) -> float:
        """Calculate percentile value"""
        if not values:
            return 0.0
        
        sorted_values = sorted(values)
        index = (percentile / 100.0) * (len(sorted_values) - 1)
        
        if index.is_integer():
            return sorted_values[int(index)]
        else:
            lower = sorted_values[int(index)]
            upper = sorted_values[int(index) + 1]
            return lower + (upper - lower) * (index - int(index))
    
    def _calculate_trend_direction(self, execution_times: List[float]) -> str:
        """Calculate trend direction based on execution times"""
        if len(execution_times) < 3:
            return 'stable'
        
        # Simple linear regression approach
        n = len(execution_times)
        x_values = list(range(n))
        y_values = execution_times
        
        # Calculate slope
        x_mean = sum(x_values) / n
        y_mean = sum(y_values) / n
        
        numerator = sum((x_values[i] - x_mean) * (y_values[i] - y_mean) for i in range(n))
        denominator = sum((x_values[i] - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            return 'stable'
        
        slope = numerator / denominator
        
        if slope > 10:  # Degrading performance
            return 'degrading'
        elif slope < -10:  # Improving performance
            return 'improving'
        else:
            return 'stable'
    
    def _calculate_trend_strength(self, execution_times: List[float]) -> float:
        """Calculate trend strength (0-1 scale)"""
        if len(execution_times) < 3:
            return 0.0
        
        # Calculate coefficient of variation
        mean_time = statistics.mean(execution_times)
        if mean_time == 0:
            return 0.0
        
        std_dev = statistics.stdev(execution_times)
        cv = std_dev / mean_time
        
        # Convert to 0-1 scale (lower CV = higher stability/stronger trend)
        return min(1.0, 1.0 / (1.0 + cv))
    
    def _count_anomalies(self, execution_times: List[float]) -> int:
        """Count anomalous execution times using IQR method"""
        if len(execution_times) < 4:
            return 0
        
        sorted_times = sorted(execution_times)
        n = len(sorted_times)
        
        q1_index = n // 4
        q3_index = 3 * n // 4
        
        q1 = sorted_times[q1_index]
        q3 = sorted_times[q3_index]
        iqr = q3 - q1
        
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        anomalies = 0
        for time_val in execution_times:
            if time_val < lower_bound or time_val > upper_bound:
                anomalies += 1
        
        return anomalies
    
    def _store_query_metric(self, metric: QueryPerformanceMetric):
        """Store query performance metric in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO query_performance.detailed_metrics
                    (query_hash, normalized_query, query_pattern, execution_time_ms,
                     rows_examined, rows_returned, buffer_hits, buffer_reads,
                     cpu_time_ms, io_time_ms, lock_time_ms, plan_time_ms,
                     execution_count, connection_info, plan_info)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    metric.query_hash,
                    metric.fingerprint.normalized_query,
                    metric.fingerprint.query_pattern,
                    metric.execution_time_ms,
                    metric.rows_examined,
                    metric.rows_returned,
                    metric.buffer_hits,
                    metric.buffer_reads,
                    metric.cpu_time_ms,
                    metric.io_time_ms,
                    metric.lock_time_ms,
                    metric.plan_time_ms,
                    metric.execution_count,
                    json.dumps(metric.connection_info),
                    json.dumps(metric.plan_info)
                ))
                
                # Also store/update fingerprint
                cursor.execute("""
                    INSERT INTO query_performance.fingerprints
                    (query_hash, normalized_query, query_pattern, table_names,
                     operation_type, parameter_count, complexity_score)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (query_hash) DO UPDATE SET
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    metric.fingerprint.query_hash,
                    metric.fingerprint.normalized_query,
                    metric.fingerprint.query_pattern,
                    metric.fingerprint.table_names,
                    metric.fingerprint.operation_type,
                    metric.fingerprint.parameter_count,
                    metric.fingerprint.complexity_score
                ))
                
        except Exception as e:
            logger.error(f"Error storing query metric: {e}")
    
    def _store_performance_alert(self, alert: QueryPerformanceAlert):
        """Store performance alert in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO query_performance.alerts
                    (alert_id, query_hash, issue_type, severity, message,
                     metric_values, recommendations)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (alert_id) DO NOTHING
                """, (
                    alert.alert_id,
                    alert.query_hash,
                    alert.issue_type.value,
                    alert.severity,
                    alert.message,
                    json.dumps(alert.metric_values),
                    alert.recommendations
                ))
                
        except Exception as e:
            logger.error(f"Error storing performance alert: {e}")
    
    def _store_query_trend(self, trend: QueryTrend):
        """Store query trend in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO query_performance.trends
                    (query_hash, time_period_hours, execution_count,
                     avg_execution_time_ms, min_execution_time_ms, max_execution_time_ms,
                     p95_execution_time_ms, p99_execution_time_ms,
                     trend_direction, trend_strength, anomaly_count)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    trend.query_hash,
                    trend.time_period_hours,
                    trend.execution_count,
                    trend.avg_execution_time_ms,
                    trend.min_execution_time_ms,
                    trend.max_execution_time_ms,
                    trend.p95_execution_time_ms,
                    trend.p99_execution_time_ms,
                    trend.trend_direction,
                    trend.trend_strength,
                    trend.anomaly_count
                ))
                
        except Exception as e:
            logger.error(f"Error storing query trend: {e}")
    
    def _cache_performance_insights(self):
        """Cache key performance insights in Redis"""
        if not self.redis_cache:
            return
        
        try:
            # Cache top slow queries
            slow_queries = []
            for query_hash, metrics in self.query_metrics.items():
                if metrics:
                    latest_metric = metrics[-1]
                    if latest_metric.execution_time_ms > self.PERFORMANCE_THRESHOLDS['slow_query_ms']:
                        slow_queries.append({
                            'query_hash': query_hash,
                            'execution_time_ms': latest_metric.execution_time_ms,
                            'pattern': self.query_fingerprints[query_hash].query_pattern if query_hash in self.query_fingerprints else 'unknown'
                        })
            
            slow_queries.sort(key=lambda x: x['execution_time_ms'], reverse=True)
            self.redis_cache.set('query_performance:slow_queries', json.dumps(slow_queries[:20]), expire=300)
            
            # Cache performance summary
            summary = {
                'total_queries_tracked': len(self.query_fingerprints),
                'active_alerts': len([alert for alerts in self.performance_issues.values() for alert in alerts if not alert.resolved]),
                'slow_queries_count': len(slow_queries),
                'timestamp': datetime.now().isoformat()
            }
            
            self.redis_cache.set('query_performance:summary', json.dumps(summary), expire=60)
            
        except Exception as e:
            logger.error(f"Error caching performance insights: {e}")
    
    def _cleanup_old_tracking_data(self):
        """Clean up old tracking data from memory"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        
        # Clean up query metrics
        for query_hash in list(self.query_metrics.keys()):
            self.query_metrics[query_hash] = [
                m for m in self.query_metrics[query_hash]
                if m.timestamp > cutoff_time
            ]
            
            if not self.query_metrics[query_hash]:
                del self.query_metrics[query_hash]
        
        # Clean up performance issues
        for query_hash in list(self.performance_issues.keys()):
            self.performance_issues[query_hash] = [
                alert for alert in self.performance_issues[query_hash]
                if alert.timestamp > cutoff_time
            ]
            
            if not self.performance_issues[query_hash]:
                del self.performance_issues[query_hash]
    
    def get_query_performance_summary(self) -> Dict[str, Any]:
        """Get comprehensive query performance summary"""
        return {
            'timestamp': datetime.now().isoformat(),
            'tracking_active': self.tracking_active,
            'total_queries_tracked': len(self.query_fingerprints),
            'total_metrics_collected': sum(len(metrics) for metrics in self.query_metrics.values()),
            'active_performance_issues': len([alert for alerts in self.performance_issues.values() for alert in alerts if not alert.resolved]),
            'query_patterns': dict(self.query_patterns),
            'slow_queries_count': len([
                query_hash for query_hash, metrics in self.query_metrics.items()
                if metrics and metrics[-1].execution_time_ms > self.PERFORMANCE_THRESHOLDS['slow_query_ms']
            ]),
            'performance_thresholds': dict(self.PERFORMANCE_THRESHOLDS)
        }
    
    def get_query_trends_analysis(self, hours: int = 24) -> Dict[str, Any]:
        """Get query trends analysis for specified time period"""
        trend_key = f"_{hours}h"
        relevant_trends = {k: v for k, v in self.query_trends.items() if k.endswith(trend_key)}
        
        return {
            'time_period_hours': hours,
            'total_queries_analyzed': len(relevant_trends),
            'degrading_queries': len([t for t in relevant_trends.values() if t.trend_direction == 'degrading']),
            'improving_queries': len([t for t in relevant_trends.values() if t.trend_direction == 'improving']),
            'stable_queries': len([t for t in relevant_trends.values() if t.trend_direction == 'stable']),
            'high_anomaly_queries': len([t for t in relevant_trends.values() if t.anomaly_count > 5]),
            'trends': {k.replace(trend_key, ''): {
                'trend_direction': v.trend_direction,
                'trend_strength': v.trend_strength,
                'avg_execution_time_ms': v.avg_execution_time_ms,
                'p99_execution_time_ms': v.p99_execution_time_ms,
                'anomaly_count': v.anomaly_count
            } for k, v in relevant_trends.items()}
        }
    
    def get_top_slow_queries(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top slow queries with details"""
        slow_queries = []
        
        for query_hash, metrics in self.query_metrics.items():
            if not metrics:
                continue
            
            latest_metric = metrics[-1]
            fingerprint = self.query_fingerprints.get(query_hash)
            
            if not fingerprint or latest_metric.execution_time_ms <= self.PERFORMANCE_THRESHOLDS['slow_query_ms']:
                continue
            
            slow_queries.append({
                'query_hash': query_hash,
                'execution_time_ms': latest_metric.execution_time_ms,
                'query_pattern': fingerprint.query_pattern,
                'table_names': fingerprint.table_names,
                'complexity_score': fingerprint.complexity_score,
                'execution_count': latest_metric.execution_count,
                'cache_hit_percent': latest_metric.connection_info.get('hit_percent', 0),
                'recommendations': self._get_slow_query_recommendations(latest_metric, fingerprint)
            })
        
        return sorted(slow_queries, key=lambda x: x['execution_time_ms'], reverse=True)[:limit]
    
    def update_performance_thresholds(self, new_thresholds: Dict[str, float]):
        """Update performance alert thresholds"""
        self.PERFORMANCE_THRESHOLDS.update(new_thresholds)
        logger.info(f"Updated query performance thresholds: {new_thresholds}")