"""
Error Rate Monitoring System - Comprehensive Error Tracking and Analysis
========================================================================

Advanced error rate monitoring with intelligent pattern detection, root cause analysis, 
and automated incident response capabilities.
"""

import logging
import time
import json
import hashlib
import threading
import traceback
import re
from typing import Dict, List, Optional, Any, Tuple, Callable, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import asyncio
import statistics

# Import existing infrastructure
from .postgres_config import PostgreSQLConfig
from .performance_monitor import DatabasePerformanceMonitor, AlertSeverity, MetricType
from ..cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)


class ErrorCategory(Enum):
    """Error category classifications"""
    DATABASE_ERROR = "database_error"
    APPLICATION_ERROR = "application_error"
    AUTHENTICATION_ERROR = "authentication_error"
    VALIDATION_ERROR = "validation_error"
    NETWORK_ERROR = "network_error"
    TIMEOUT_ERROR = "timeout_error"
    RESOURCE_ERROR = "resource_error"
    CONFIGURATION_ERROR = "configuration_error"
    EXTERNAL_API_ERROR = "external_api_error"
    UNKNOWN_ERROR = "unknown_error"


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(Enum):
    """Incident status levels"""
    ACTIVE = "active"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    SUPPRESSED = "suppressed"


@dataclass
class ErrorPattern:
    """Error pattern for classification"""
    pattern_id: str
    pattern_name: str
    error_category: ErrorCategory
    regex_patterns: List[str]
    keywords: List[str]
    severity_mapping: Dict[str, ErrorSeverity]
    auto_suppression_rules: List[str] = field(default_factory=list)


@dataclass
class ErrorEvent:
    """Individual error event"""
    event_id: str
    error_hash: str
    error_message: str
    error_category: ErrorCategory
    severity: ErrorSeverity
    stack_trace: Optional[str]
    context: Dict[str, Any]
    source_system: str
    user_id: Optional[str]
    session_id: Optional[str]
    request_id: Optional[str]
    timestamp: datetime
    resolved: bool = False
    suppressed: bool = False


@dataclass
class ErrorRateMetric:
    """Error rate metric"""
    time_window_minutes: int
    error_count: int
    total_requests: int
    error_rate_percent: float
    error_categories: Dict[ErrorCategory, int]
    top_errors: List[Tuple[str, int]]
    timestamp: datetime


@dataclass
class ErrorIncident:
    """Error incident aggregation"""
    incident_id: str
    error_pattern: str
    error_category: ErrorCategory
    severity: ErrorSeverity
    status: IncidentStatus
    first_occurrence: datetime
    last_occurrence: datetime
    error_count: int
    affected_users: Set[str]
    similar_errors: List[str]
    root_cause_analysis: Dict[str, Any]
    resolution_notes: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class ErrorThreshold:
    """Error rate threshold configuration"""
    error_category: ErrorCategory
    time_window_minutes: int
    warning_threshold: int
    critical_threshold: int
    error_rate_warning: float
    error_rate_critical: float
    incident_threshold: int
    auto_incident_creation: bool = True


class ErrorRateMonitor:
    """
    Comprehensive error rate monitoring system with intelligent pattern detection,
    incident management, and automated response capabilities.
    """
    
    # Default error thresholds
    DEFAULT_THRESHOLDS = {
        ErrorCategory.DATABASE_ERROR: ErrorThreshold(
            error_category=ErrorCategory.DATABASE_ERROR,
            time_window_minutes=5,
            warning_threshold=10,
            critical_threshold=50,
            error_rate_warning=2.0,
            error_rate_critical=5.0,
            incident_threshold=25
        ),
        ErrorCategory.APPLICATION_ERROR: ErrorThreshold(
            error_category=ErrorCategory.APPLICATION_ERROR,
            time_window_minutes=5,
            warning_threshold=20,
            critical_threshold=100,
            error_rate_warning=3.0,
            error_rate_critical=10.0,
            incident_threshold=50
        ),
        ErrorCategory.AUTHENTICATION_ERROR: ErrorThreshold(
            error_category=ErrorCategory.AUTHENTICATION_ERROR,
            time_window_minutes=10,
            warning_threshold=50,
            critical_threshold=200,
            error_rate_warning=5.0,
            error_rate_critical=15.0,
            incident_threshold=100
        ),
        ErrorCategory.TIMEOUT_ERROR: ErrorThreshold(
            error_category=ErrorCategory.TIMEOUT_ERROR,
            time_window_minutes=5,
            warning_threshold=5,
            critical_threshold=25,
            error_rate_warning=1.0,
            error_rate_critical=3.0,
            incident_threshold=15
        )
    }
    
    # Error classification patterns
    ERROR_PATTERNS = [
        ErrorPattern(
            pattern_id="db_connection_error",
            pattern_name="Database Connection Error",
            error_category=ErrorCategory.DATABASE_ERROR,
            regex_patterns=[
                r"connection.*refused",
                r"connection.*timeout",
                r"database.*unavailable",
                r"too many connections"
            ],
            keywords=["connection", "database", "postgres", "timeout"],
            severity_mapping={"connection refused": ErrorSeverity.CRITICAL, "timeout": ErrorSeverity.HIGH}
        ),
        ErrorPattern(
            pattern_id="sql_error",
            pattern_name="SQL Error",
            error_category=ErrorCategory.DATABASE_ERROR,
            regex_patterns=[
                r"syntax error.*SQL",
                r"relation.*does not exist",
                r"column.*does not exist",
                r"constraint.*violation"
            ],
            keywords=["sql", "syntax", "relation", "column", "constraint"],
            severity_mapping={"syntax error": ErrorSeverity.MEDIUM, "constraint violation": ErrorSeverity.HIGH}
        ),
        ErrorPattern(
            pattern_id="auth_error",
            pattern_name="Authentication Error",
            error_category=ErrorCategory.AUTHENTICATION_ERROR,
            regex_patterns=[
                r"authentication.*failed",
                r"invalid.*credentials",
                r"token.*expired",
                r"unauthorized.*access"
            ],
            keywords=["authentication", "credentials", "token", "unauthorized"],
            severity_mapping={"authentication failed": ErrorSeverity.MEDIUM, "unauthorized access": ErrorSeverity.HIGH}
        ),
        ErrorPattern(
            pattern_id="validation_error",
            pattern_name="Validation Error",
            error_category=ErrorCategory.VALIDATION_ERROR,
            regex_patterns=[
                r"validation.*failed",
                r"invalid.*input",
                r"required.*field.*missing",
                r"data.*format.*invalid"
            ],
            keywords=["validation", "invalid", "required", "format"],
            severity_mapping={"validation failed": ErrorSeverity.LOW, "required field": ErrorSeverity.MEDIUM}
        ),
        ErrorPattern(
            pattern_id="timeout_error",
            pattern_name="Timeout Error",
            error_category=ErrorCategory.TIMEOUT_ERROR,
            regex_patterns=[
                r"request.*timeout",
                r"connection.*timeout",
                r"read.*timeout",
                r"operation.*timeout"
            ],
            keywords=["timeout", "deadline", "exceeded"],
            severity_mapping={"timeout": ErrorSeverity.HIGH}
        ),
        ErrorPattern(
            pattern_id="resource_error",
            pattern_name="Resource Error",
            error_category=ErrorCategory.RESOURCE_ERROR,
            regex_patterns=[
                r"out of memory",
                r"disk.*full",
                r"resource.*exhausted",
                r"quota.*exceeded"
            ],
            keywords=["memory", "disk", "resource", "quota"],
            severity_mapping={"out of memory": ErrorSeverity.CRITICAL, "disk full": ErrorSeverity.CRITICAL}
        )
    ]
    
    def __init__(self, 
                 db_config: PostgreSQLConfig,
                 performance_monitor: Optional[DatabasePerformanceMonitor] = None,
                 redis_cache: Optional[RedisCache] = None):
        self.db_config = db_config
        self.performance_monitor = performance_monitor
        self.redis_cache = redis_cache
        
        # Error monitoring
        self.monitoring_active = False
        self.monitoring_thread = None
        self.monitoring_interval = 30  # seconds
        
        # Error storage
        self.error_events: deque = deque(maxlen=10000)
        self.error_patterns = {pattern.pattern_id: pattern for pattern in self.ERROR_PATTERNS}
        self.error_history: Dict[str, List[ErrorEvent]] = defaultdict(list)
        
        # Rate tracking
        self.error_rates: Dict[int, ErrorRateMetric] = {}  # window_minutes -> metric
        self.request_counts: deque = deque(maxlen=1000)
        
        # Incident management
        self.active_incidents: Dict[str, ErrorIncident] = {}
        self.incident_history: List[ErrorIncident] = []
        
        # Thresholds and configuration
        self.thresholds = dict(self.DEFAULT_THRESHOLDS)
        
        # Callback management
        self.error_callbacks: List[Callable[[ErrorEvent], None]] = []
        self.incident_callbacks: List[Callable[[ErrorIncident], None]] = []
        
        # Statistics
        self.monitoring_stats = {
            'total_errors_tracked': 0,
            'errors_by_category': defaultdict(int),
            'incidents_created': 0,
            'incidents_auto_resolved': 0,
            'false_positive_suppressions': 0
        }
        
        # Initialize monitoring system
        self._initialize_monitoring_system()
        
        logger.info("ErrorRateMonitor initialized")
    
    def _initialize_monitoring_system(self):
        """Initialize the error monitoring system"""
        try:
            with self.db_config.get_cursor() as cursor:
                # Create error monitoring schema
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS error_monitoring
                """)
                
                # Create error events table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS error_monitoring.error_events (
                        id SERIAL PRIMARY KEY,
                        event_id VARCHAR(64) UNIQUE NOT NULL,
                        error_hash VARCHAR(64) NOT NULL,
                        error_message TEXT NOT NULL,
                        error_category VARCHAR(50) NOT NULL,
                        severity VARCHAR(20) NOT NULL,
                        stack_trace TEXT,
                        context JSONB,
                        source_system VARCHAR(100),
                        user_id VARCHAR(100),
                        session_id VARCHAR(100),
                        request_id VARCHAR(100),
                        resolved BOOLEAN DEFAULT FALSE,
                        suppressed BOOLEAN DEFAULT FALSE,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create error rate metrics table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS error_monitoring.rate_metrics (
                        id SERIAL PRIMARY KEY,
                        time_window_minutes INTEGER NOT NULL,
                        error_count INTEGER NOT NULL,
                        total_requests INTEGER NOT NULL,
                        error_rate_percent DOUBLE PRECISION NOT NULL,
                        error_categories JSONB NOT NULL,
                        top_errors JSONB NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create incidents table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS error_monitoring.incidents (
                        id SERIAL PRIMARY KEY,
                        incident_id VARCHAR(64) UNIQUE NOT NULL,
                        error_pattern VARCHAR(255) NOT NULL,
                        error_category VARCHAR(50) NOT NULL,
                        severity VARCHAR(20) NOT NULL,
                        status VARCHAR(20) NOT NULL,
                        first_occurrence TIMESTAMP NOT NULL,
                        last_occurrence TIMESTAMP NOT NULL,
                        error_count INTEGER NOT NULL,
                        affected_users TEXT[] NOT NULL,
                        similar_errors TEXT[] NOT NULL,
                        root_cause_analysis JSONB,
                        resolution_notes TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create error patterns table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS error_monitoring.patterns (
                        id SERIAL PRIMARY KEY,
                        pattern_id VARCHAR(100) UNIQUE NOT NULL,
                        pattern_name VARCHAR(255) NOT NULL,
                        error_category VARCHAR(50) NOT NULL,
                        regex_patterns TEXT[] NOT NULL,
                        keywords TEXT[] NOT NULL,
                        severity_mapping JSONB NOT NULL,
                        auto_suppression_rules TEXT[] DEFAULT '{}',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create thresholds table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS error_monitoring.thresholds (
                        id SERIAL PRIMARY KEY,
                        error_category VARCHAR(50) UNIQUE NOT NULL,
                        time_window_minutes INTEGER NOT NULL,
                        warning_threshold INTEGER NOT NULL,
                        critical_threshold INTEGER NOT NULL,
                        error_rate_warning DOUBLE PRECISION NOT NULL,
                        error_rate_critical DOUBLE PRECISION NOT NULL,
                        incident_threshold INTEGER NOT NULL,
                        auto_incident_creation BOOLEAN DEFAULT TRUE,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create indexes
                indexes = [
                    "CREATE INDEX IF NOT EXISTS idx_error_events_category_time ON error_monitoring.error_events(error_category, timestamp DESC)",
                    "CREATE INDEX IF NOT EXISTS idx_error_events_hash ON error_monitoring.error_events(error_hash)",
                    "CREATE INDEX IF NOT EXISTS idx_error_events_severity ON error_monitoring.error_events(severity, timestamp DESC)",
                    "CREATE INDEX IF NOT EXISTS idx_rate_metrics_window_time ON error_monitoring.rate_metrics(time_window_minutes, timestamp DESC)",
                    "CREATE INDEX IF NOT EXISTS idx_incidents_status_time ON error_monitoring.incidents(status, created_at DESC)",
                    "CREATE INDEX IF NOT EXISTS idx_incidents_severity ON error_monitoring.incidents(severity, status)"
                ]
                
                for index_sql in indexes:
                    cursor.execute(index_sql)
                
                # Insert default patterns
                for pattern in self.ERROR_PATTERNS:
                    cursor.execute("""
                        INSERT INTO error_monitoring.patterns
                        (pattern_id, pattern_name, error_category, regex_patterns, 
                         keywords, severity_mapping, auto_suppression_rules)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (pattern_id) DO UPDATE SET
                            updated_at = CURRENT_TIMESTAMP
                    """, (
                        pattern.pattern_id,
                        pattern.pattern_name,
                        pattern.error_category.value,
                        pattern.regex_patterns,
                        pattern.keywords,
                        json.dumps({k: v.value for k, v in pattern.severity_mapping.items()}),
                        pattern.auto_suppression_rules
                    ))
                
                # Insert default thresholds
                for category, threshold in self.DEFAULT_THRESHOLDS.items():
                    cursor.execute("""
                        INSERT INTO error_monitoring.thresholds
                        (error_category, time_window_minutes, warning_threshold, 
                         critical_threshold, error_rate_warning, error_rate_critical,
                         incident_threshold, auto_incident_creation)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (error_category) DO NOTHING
                    """, (
                        category.value,
                        threshold.time_window_minutes,
                        threshold.warning_threshold,
                        threshold.critical_threshold,
                        threshold.error_rate_warning,
                        threshold.error_rate_critical,
                        threshold.incident_threshold,
                        threshold.auto_incident_creation
                    ))
                
        except Exception as e:
            logger.error(f"Error initializing error monitoring system: {e}")
            raise
    
    def start_monitoring(self):
        """Start error rate monitoring"""
        if self.monitoring_active:
            logger.warning("Error rate monitoring is already active")
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True
        )
        self.monitoring_thread.start()
        
        logger.info("Error rate monitoring started")
    
    def stop_monitoring(self):
        """Stop error rate monitoring"""
        self.monitoring_active = False
        
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        
        logger.info("Error rate monitoring stopped")
    
    def _monitoring_loop(self):
        """Main error monitoring loop"""
        logger.info("Error rate monitoring loop started")
        
        while self.monitoring_active:
            try:
                # Collect system error logs
                self._collect_system_errors()
                
                # Calculate error rates
                self._calculate_error_rates()
                
                # Check thresholds and create incidents
                self._check_error_thresholds()
                
                # Update incident status
                self._update_incident_status()
                
                # Perform root cause analysis
                self._perform_root_cause_analysis()
                
                # Cache error metrics
                self._cache_error_metrics()
                
                # Cleanup old data
                self._cleanup_old_data()
                
                time.sleep(self.monitoring_interval)
                
            except Exception as e:
                logger.error(f"Error in error monitoring loop: {e}")
                time.sleep(self.monitoring_interval)
    
    def log_error(self, error_message: str, context: Dict[str, Any] = None, 
                  stack_trace: str = None, source_system: str = "application",
                  user_id: str = None, session_id: str = None, request_id: str = None):
        """Log an error event for monitoring"""
        try:
            # Classify error
            error_category, severity = self._classify_error(error_message, stack_trace)
            
            # Create error hash for deduplication
            error_hash = self._create_error_hash(error_message, stack_trace)
            
            # Create error event
            event = ErrorEvent(
                event_id=f"err_{int(time.time())}_{hash(error_message) % 10000}",
                error_hash=error_hash,
                error_message=error_message,
                error_category=error_category,
                severity=severity,
                stack_trace=stack_trace,
                context=context or {},
                source_system=source_system,
                user_id=user_id,
                session_id=session_id,
                request_id=request_id,
                timestamp=datetime.now()
            )
            
            # Store error event
            self._store_error_event(event)
            
            # Update statistics
            self.monitoring_stats['total_errors_tracked'] += 1
            self.monitoring_stats['errors_by_category'][error_category] += 1
            
            # Trigger callbacks
            self._trigger_error_callbacks(event)
            
        except Exception as e:
            logger.error(f"Error logging error event: {e}")
    
    def _collect_system_errors(self):
        """Collect system errors from logs and database"""
        try:
            # Collect database errors from PostgreSQL logs
            self._collect_database_errors()
            
            # Collect application errors from log files (if configured)
            # This would typically parse log files or integrate with logging systems
            
            # Collect performance monitor errors
            if self.performance_monitor:
                self._collect_performance_errors()
                
        except Exception as e:
            logger.error(f"Error collecting system errors: {e}")
    
    def _collect_database_errors(self):
        """Collect database errors from PostgreSQL"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get recent database errors from pg_stat_database
                cursor.execute("""
                    SELECT deadlocks, temp_files, temp_bytes
                    FROM pg_stat_database
                    WHERE datname = current_database()
                """)
                
                result = cursor.fetchone()
                if result:
                    deadlocks, temp_files, temp_bytes = result
                    
                    # Log deadlock errors if any
                    if deadlocks > 0:
                        self.log_error(
                            f"Database deadlocks detected: {deadlocks}",
                            context={'deadlock_count': deadlocks},
                            source_system="postgresql"
                        )
                
                # Check for lock waits
                cursor.execute("""
                    SELECT COUNT(*) as blocked_queries
                    FROM pg_stat_activity
                    WHERE wait_event_type = 'Lock'
                    AND datname = current_database()
                """)
                
                blocked_queries = cursor.fetchone()[0]
                if blocked_queries > 5:  # Threshold for concern
                    self.log_error(
                        f"High number of blocked queries: {blocked_queries}",
                        context={'blocked_queries': blocked_queries},
                        source_system="postgresql"
                    )
                
                # Check for connection errors
                cursor.execute("""
                    SELECT COUNT(*) as failed_connections
                    FROM pg_stat_database
                    WHERE datname = current_database()
                    AND numbackends > (SELECT setting::int * 0.9 FROM pg_settings WHERE name = 'max_connections')
                """)
                
                result = cursor.fetchone()
                if result and result[0] > 0:
                    self.log_error(
                        "Approaching maximum database connections",
                        context={'connection_pressure': True},
                        source_system="postgresql"
                    )
                
        except Exception as e:
            logger.error(f"Error collecting database errors: {e}")
    
    def _collect_performance_errors(self):
        """Collect errors from performance monitor"""
        try:
            if not self.performance_monitor:
                return
            
            # Get active performance alerts that indicate errors
            active_alerts = getattr(self.performance_monitor, 'active_alerts', {})
            
            for alert_id, alert in active_alerts.items():
                if alert.severity in [AlertSeverity.ERROR, AlertSeverity.CRITICAL]:
                    self.log_error(
                        f"Performance alert: {alert.message}",
                        context={
                            'alert_type': alert.metric_type.value,
                            'current_value': alert.current_value,
                            'threshold': alert.threshold_value
                        },
                        source_system="performance_monitor"
                    )
                
        except Exception as e:
            logger.error(f"Error collecting performance errors: {e}")
    
    def _classify_error(self, error_message: str, stack_trace: str = None) -> Tuple[ErrorCategory, ErrorSeverity]:
        """Classify error based on patterns"""
        error_text = f"{error_message} {stack_trace or ''}"
        error_text_lower = error_text.lower()
        
        # Check against predefined patterns
        for pattern in self.error_patterns.values():
            # Check regex patterns
            for regex_pattern in pattern.regex_patterns:
                if re.search(regex_pattern, error_text_lower, re.IGNORECASE):
                    # Determine severity
                    severity = ErrorSeverity.MEDIUM  # Default
                    for keyword, mapped_severity in pattern.severity_mapping.items():
                        if keyword.lower() in error_text_lower:
                            severity = mapped_severity
                            break
                    
                    return pattern.error_category, severity
            
            # Check keywords
            keyword_matches = sum(1 for keyword in pattern.keywords if keyword.lower() in error_text_lower)
            if keyword_matches >= len(pattern.keywords) * 0.5:  # 50% keyword match
                severity = ErrorSeverity.LOW  # Default for keyword matches
                return pattern.error_category, severity
        
        # Default classification
        return ErrorCategory.UNKNOWN_ERROR, ErrorSeverity.MEDIUM
    
    def _create_error_hash(self, error_message: str, stack_trace: str = None) -> str:
        """Create hash for error deduplication"""
        # Normalize error message for hashing
        normalized_message = re.sub(r'\d+', 'N', error_message)  # Replace numbers
        normalized_message = re.sub(r"'[^']*'", "'X'", normalized_message)  # Replace strings
        
        # Include first few lines of stack trace if available
        stack_part = ""
        if stack_trace:
            stack_lines = stack_trace.split('\n')[:3]  # First 3 lines
            stack_part = '\n'.join(stack_lines)
        
        hash_input = f"{normalized_message}|{stack_part}"
        return hashlib.sha256(hash_input.encode()).hexdigest()[:16]
    
    def _store_error_event(self, event: ErrorEvent):
        """Store error event"""
        # Add to memory storage
        self.error_events.append(event)
        self.error_history[event.error_hash].append(event)
        
        # Store in database
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO error_monitoring.error_events
                    (event_id, error_hash, error_message, error_category, severity,
                     stack_trace, context, source_system, user_id, session_id, request_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    event.event_id,
                    event.error_hash,
                    event.error_message,
                    event.error_category.value,
                    event.severity.value,
                    event.stack_trace,
                    json.dumps(event.context),
                    event.source_system,
                    event.user_id,
                    event.session_id,
                    event.request_id
                ))
        except Exception as e:
            logger.error(f"Error storing error event: {e}")
    
    def _calculate_error_rates(self):
        """Calculate error rates for different time windows"""
        try:
            current_time = datetime.now()
            
            # Calculate for different time windows
            for window_minutes in [5, 15, 60]:
                cutoff_time = current_time - timedelta(minutes=window_minutes)
                
                # Get errors in time window
                window_errors = [
                    event for event in self.error_events 
                    if event.timestamp >= cutoff_time
                ]
                
                # Estimate total requests (would be more accurate with actual request tracking)
                estimated_requests = max(len(window_errors) * 20, 100)  # Rough estimate
                
                # Calculate metrics
                error_count = len(window_errors)
                error_rate_percent = (error_count / estimated_requests) * 100 if estimated_requests > 0 else 0
                
                # Group by category
                error_categories = defaultdict(int)
                for event in window_errors:
                    error_categories[event.error_category] += 1
                
                # Get top errors
                error_hash_counts = defaultdict(int)
                for event in window_errors:
                    error_hash_counts[event.error_hash] += 1
                
                top_errors = sorted(error_hash_counts.items(), key=lambda x: x[1], reverse=True)[:10]
                
                # Create metric
                metric = ErrorRateMetric(
                    time_window_minutes=window_minutes,
                    error_count=error_count,
                    total_requests=estimated_requests,
                    error_rate_percent=error_rate_percent,
                    error_categories=dict(error_categories),
                    top_errors=top_errors,
                    timestamp=current_time
                )
                
                self.error_rates[window_minutes] = metric
                
                # Store in database
                self._store_error_rate_metric(metric)
                
        except Exception as e:
            logger.error(f"Error calculating error rates: {e}")
    
    def _store_error_rate_metric(self, metric: ErrorRateMetric):
        """Store error rate metric in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO error_monitoring.rate_metrics
                    (time_window_minutes, error_count, total_requests, 
                     error_rate_percent, error_categories, top_errors)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    metric.time_window_minutes,
                    metric.error_count,
                    metric.total_requests,
                    metric.error_rate_percent,
                    json.dumps({k.value: v for k, v in metric.error_categories.items()}),
                    json.dumps(metric.top_errors)
                ))
        except Exception as e:
            logger.error(f"Error storing error rate metric: {e}")
    
    def _check_error_thresholds(self):
        """Check error thresholds and create incidents"""
        try:
            current_time = datetime.now()
            
            for category, threshold in self.thresholds.items():
                if threshold.time_window_minutes not in self.error_rates:
                    continue
                
                metric = self.error_rates[threshold.time_window_minutes]
                error_count = metric.error_categories.get(category, 0)
                error_rate = metric.error_rate_percent
                
                # Check thresholds
                if (error_count >= threshold.incident_threshold and 
                    threshold.auto_incident_creation):
                    
                    # Create or update incident
                    incident_id = f"{category.value}_incident_{current_time.strftime('%Y%m%d_%H%M')}"
                    
                    if incident_id not in self.active_incidents:
                        self._create_incident(incident_id, category, error_count, current_time)
                
                # Check rate thresholds for alerts
                severity = None
                if error_rate >= threshold.error_rate_critical:
                    severity = AlertSeverity.CRITICAL
                elif error_rate >= threshold.error_rate_warning:
                    severity = AlertSeverity.WARNING
                
                if severity and self.performance_monitor:
                    # Create performance alert
                    alert_message = f"High error rate for {category.value}: {error_rate:.2f}% ({error_count} errors)"
                    # Would integrate with performance monitor's alerting system
                    logger.warning(alert_message)
                    
        except Exception as e:
            logger.error(f"Error checking error thresholds: {e}")
    
    def _create_incident(self, incident_id: str, category: ErrorCategory, 
                        error_count: int, current_time: datetime):
        """Create new error incident"""
        try:
            # Find related errors
            recent_errors = [
                event for event in self.error_events
                if (event.error_category == category and 
                    event.timestamp >= current_time - timedelta(minutes=30))
            ]
            
            if not recent_errors:
                return
            
            # Determine severity based on error count and category
            if error_count >= 100:
                severity = ErrorSeverity.CRITICAL
            elif error_count >= 50:
                severity = ErrorSeverity.HIGH
            elif error_count >= 20:
                severity = ErrorSeverity.MEDIUM
            else:
                severity = ErrorSeverity.LOW
            
            # Get affected users
            affected_users = set()
            similar_errors = set()
            
            for event in recent_errors:
                if event.user_id:
                    affected_users.add(event.user_id)
                similar_errors.add(event.error_hash)
            
            # Create incident
            incident = ErrorIncident(
                incident_id=incident_id,
                error_pattern=f"{category.value}_pattern",
                error_category=category,
                severity=severity,
                status=IncidentStatus.ACTIVE,
                first_occurrence=min(event.timestamp for event in recent_errors),
                last_occurrence=max(event.timestamp for event in recent_errors),
                error_count=error_count,
                affected_users=affected_users,
                similar_errors=list(similar_errors),
                root_cause_analysis={}
            )
            
            # Store incident
            self.active_incidents[incident_id] = incident
            self.incident_history.append(incident)
            self.monitoring_stats['incidents_created'] += 1
            
            # Store in database
            self._store_incident(incident)
            
            # Trigger callbacks
            self._trigger_incident_callbacks(incident)
            
            logger.warning(f"Created error incident: {incident_id} ({category.value}, {error_count} errors)")
            
        except Exception as e:
            logger.error(f"Error creating incident: {e}")
    
    def _store_incident(self, incident: ErrorIncident):
        """Store incident in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO error_monitoring.incidents
                    (incident_id, error_pattern, error_category, severity, status,
                     first_occurrence, last_occurrence, error_count, affected_users,
                     similar_errors, root_cause_analysis, resolution_notes)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (incident_id) DO UPDATE SET
                        last_occurrence = EXCLUDED.last_occurrence,
                        error_count = EXCLUDED.error_count,
                        affected_users = EXCLUDED.affected_users,
                        similar_errors = EXCLUDED.similar_errors,
                        root_cause_analysis = EXCLUDED.root_cause_analysis,
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    incident.incident_id,
                    incident.error_pattern,
                    incident.error_category.value,
                    incident.severity.value,
                    incident.status.value,
                    incident.first_occurrence,
                    incident.last_occurrence,
                    incident.error_count,
                    list(incident.affected_users),
                    incident.similar_errors,
                    json.dumps(incident.root_cause_analysis),
                    incident.resolution_notes
                ))
        except Exception as e:
            logger.error(f"Error storing incident: {e}")
    
    def _update_incident_status(self):
        """Update incident status based on recent activity"""
        try:
            current_time = datetime.now()
            
            for incident_id, incident in list(self.active_incidents.items()):
                # Check if incident should be auto-resolved
                time_since_last = current_time - incident.last_occurrence
                
                if time_since_last > timedelta(hours=2):  # No errors for 2 hours
                    # Auto-resolve incident
                    incident.status = IncidentStatus.RESOLVED
                    incident.resolution_notes = "Auto-resolved: No recent errors detected"
                    
                    # Update in database
                    self._store_incident(incident)
                    
                    # Remove from active incidents
                    del self.active_incidents[incident_id]
                    self.monitoring_stats['incidents_auto_resolved'] += 1
                    
                    logger.info(f"Auto-resolved incident: {incident_id}")
                
        except Exception as e:
            logger.error(f"Error updating incident status: {e}")
    
    def _perform_root_cause_analysis(self):
        """Perform automated root cause analysis for active incidents"""
        try:
            for incident in self.active_incidents.values():
                if incident.root_cause_analysis:
                    continue  # Already analyzed
                
                # Analyze error patterns
                analysis = {
                    'analysis_timestamp': datetime.now().isoformat(),
                    'error_frequency_pattern': self._analyze_error_frequency(incident),
                    'common_factors': self._identify_common_factors(incident),
                    'correlation_analysis': self._analyze_correlations(incident),
                    'suggested_actions': self._suggest_corrective_actions(incident)
                }
                
                incident.root_cause_analysis = analysis
                self._store_incident(incident)
                
        except Exception as e:
            logger.error(f"Error performing root cause analysis: {e}")
    
    def _analyze_error_frequency(self, incident: ErrorIncident) -> Dict[str, Any]:
        """Analyze error frequency patterns"""
        # Get related errors
        related_errors = [
            event for event in self.error_events
            if event.error_hash in incident.similar_errors
        ]
        
        if not related_errors:
            return {}
        
        # Analyze time distribution
        hourly_distribution = defaultdict(int)
        for event in related_errors:
            hour = event.timestamp.hour
            hourly_distribution[hour] += 1
        
        return {
            'total_errors': len(related_errors),
            'hourly_distribution': dict(hourly_distribution),
            'peak_hour': max(hourly_distribution.items(), key=lambda x: x[1])[0] if hourly_distribution else None,
            'time_span_hours': (max(event.timestamp for event in related_errors) - 
                              min(event.timestamp for event in related_errors)).total_seconds() / 3600
        }
    
    def _identify_common_factors(self, incident: ErrorIncident) -> List[str]:
        """Identify common factors across errors"""
        factors = []
        
        # Analyze error context
        all_contexts = []
        for event in self.error_events:
            if event.error_hash in incident.similar_errors and event.context:
                all_contexts.append(event.context)
        
        if all_contexts:
            # Find common context keys
            common_keys = set(all_contexts[0].keys())
            for context in all_contexts[1:]:
                common_keys &= set(context.keys())
            
            factors.extend([f"Common context: {key}" for key in common_keys])
        
        # Check for user concentration
        user_errors = defaultdict(int)
        for event in self.error_events:
            if event.error_hash in incident.similar_errors and event.user_id:
                user_errors[event.user_id] += 1
        
        if user_errors:
            top_affected_user = max(user_errors.items(), key=lambda x: x[1])
            if top_affected_user[1] > len(incident.similar_errors) * 0.3:
                factors.append(f"High concentration in user: {top_affected_user[0]}")
        
        return factors
    
    def _analyze_correlations(self, incident: ErrorIncident) -> Dict[str, Any]:
        """Analyze correlations with system metrics"""
        correlations = {}
        
        # Time-based correlation with system metrics
        incident_time_start = incident.first_occurrence - timedelta(minutes=10)
        incident_time_end = incident.last_occurrence + timedelta(minutes=10)
        
        # Check correlation with resource usage (if performance monitor available)
        if self.performance_monitor:
            # Get performance metrics during incident
            correlations['resource_usage'] = "Performance metrics correlation analysis would go here"
        
        # Check correlation with other error categories
        concurrent_errors = defaultdict(int)
        for event in self.error_events:
            if (incident_time_start <= event.timestamp <= incident_time_end and
                event.error_category != incident.error_category):
                concurrent_errors[event.error_category] += 1
        
        if concurrent_errors:
            correlations['concurrent_errors'] = dict(concurrent_errors)
        
        return correlations
    
    def _suggest_corrective_actions(self, incident: ErrorIncident) -> List[str]:
        """Suggest corrective actions based on incident analysis"""
        actions = []
        
        # Category-specific actions
        if incident.error_category == ErrorCategory.DATABASE_ERROR:
            actions.extend([
                "Check database connection pool settings",
                "Review query performance and indexes",
                "Monitor database resource usage",
                "Check for long-running transactions"
            ])
        elif incident.error_category == ErrorCategory.AUTHENTICATION_ERROR:
            actions.extend([
                "Review authentication system logs",
                "Check token expiration policies",
                "Monitor failed login attempts",
                "Verify identity provider connectivity"
            ])
        elif incident.error_category == ErrorCategory.TIMEOUT_ERROR:
            actions.extend([
                "Review timeout configurations",
                "Check network connectivity",
                "Monitor response times",
                "Consider request optimization"
            ])
        
        # General actions
        actions.extend([
            "Enable detailed logging for affected components",
            "Set up monitoring alerts for similar patterns",
            "Review recent deployments and changes",
            "Consider implementing circuit breaker pattern"
        ])
        
        return actions
    
    def _trigger_error_callbacks(self, event: ErrorEvent):
        """Trigger error event callbacks"""
        for callback in self.error_callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Error in error callback: {e}")
    
    def _trigger_incident_callbacks(self, incident: ErrorIncident):
        """Trigger incident callbacks"""
        for callback in self.incident_callbacks:
            try:
                callback(incident)
            except Exception as e:
                logger.error(f"Error in incident callback: {e}")
    
    def _cache_error_metrics(self):
        """Cache error metrics in Redis"""
        if not self.redis_cache:
            return
        
        try:
            # Cache current error rates
            current_rates = {}
            for window, metric in self.error_rates.items():
                current_rates[f"{window}min"] = {
                    'error_count': metric.error_count,
                    'error_rate_percent': metric.error_rate_percent,
                    'error_categories': {k.value: v for k, v in metric.error_categories.items()},
                    'timestamp': metric.timestamp.isoformat()
                }
            
            self.redis_cache.set('error_monitoring:rates', json.dumps(current_rates), expire=120)
            
            # Cache active incidents summary
            incidents_summary = {
                'total_active': len(self.active_incidents),
                'by_severity': defaultdict(int),
                'by_category': defaultdict(int)
            }
            
            for incident in self.active_incidents.values():
                incidents_summary['by_severity'][incident.severity.value] += 1
                incidents_summary['by_category'][incident.error_category.value] += 1
            
            self.redis_cache.set('error_monitoring:incidents', json.dumps(incidents_summary), expire=60)
            
        except Exception as e:
            logger.error(f"Error caching error metrics: {e}")
    
    def _cleanup_old_data(self):
        """Clean up old error monitoring data"""
        try:
            # Cleanup old incidents
            if len(self.incident_history) > 1000:
                self.incident_history = self.incident_history[-500:]
            
            # Cleanup database data older than 30 days
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    DELETE FROM error_monitoring.error_events
                    WHERE timestamp < CURRENT_TIMESTAMP - INTERVAL '30 days'
                """)
                
                cursor.execute("""
                    DELETE FROM error_monitoring.rate_metrics
                    WHERE timestamp < CURRENT_TIMESTAMP - INTERVAL '30 days'
                """)
                
                cursor.execute("""
                    DELETE FROM error_monitoring.incidents
                    WHERE status = 'resolved' 
                    AND created_at < CURRENT_TIMESTAMP - INTERVAL '30 days'
                """)
                
        except Exception as e:
            logger.error(f"Error cleaning up old data: {e}")
    
    def add_error_callback(self, callback: Callable[[ErrorEvent], None]):
        """Add callback for error events"""
        self.error_callbacks.append(callback)
    
    def add_incident_callback(self, callback: Callable[[ErrorIncident], None]):
        """Add callback for incidents"""
        self.incident_callbacks.append(callback)
    
    def resolve_incident(self, incident_id: str, resolution_notes: str = None):
        """Manually resolve an incident"""
        if incident_id in self.active_incidents:
            incident = self.active_incidents[incident_id]
            incident.status = IncidentStatus.RESOLVED
            incident.resolution_notes = resolution_notes or "Manually resolved"
            
            # Update in database
            self._store_incident(incident)
            
            # Remove from active incidents
            del self.active_incidents[incident_id]
            
            logger.info(f"Manually resolved incident: {incident_id}")
    
    def get_error_rate_summary(self) -> Dict[str, Any]:
        """Get error rate monitoring summary"""
        return {
            'timestamp': datetime.now().isoformat(),
            'monitoring_active': self.monitoring_active,
            'monitoring_stats': dict(self.monitoring_stats),
            'current_error_rates': {
                window: {
                    'error_count': metric.error_count,
                    'error_rate_percent': metric.error_rate_percent,
                    'timestamp': metric.timestamp.isoformat()
                }
                for window, metric in self.error_rates.items()
            },
            'active_incidents': len(self.active_incidents),
            'incident_summary': {
                'by_severity': dict(defaultdict(int, {
                    incident.severity.value: sum(1 for i in self.active_incidents.values() if i.severity == incident.severity)
                    for incident in self.active_incidents.values()
                })),
                'by_category': dict(defaultdict(int, {
                    incident.error_category.value: sum(1 for i in self.active_incidents.values() if i.error_category == incident.error_category)
                    for incident in self.active_incidents.values()
                }))
            }
        }
    
    def get_top_errors(self, limit: int = 10, time_window_hours: int = 24) -> List[Dict[str, Any]]:
        """Get top errors by frequency"""
        cutoff_time = datetime.now() - timedelta(hours=time_window_hours)
        
        # Count errors by hash
        error_counts = defaultdict(int)
        error_details = {}
        
        for event in self.error_events:
            if event.timestamp >= cutoff_time:
                error_counts[event.error_hash] += 1
                if event.error_hash not in error_details:
                    error_details[event.error_hash] = {
                        'error_message': event.error_message,
                        'error_category': event.error_category.value,
                        'severity': event.severity.value,
                        'first_seen': event.timestamp.isoformat(),
                        'source_system': event.source_system
                    }
                else:
                    # Update first seen if earlier
                    if event.timestamp < datetime.fromisoformat(error_details[event.error_hash]['first_seen'].replace('Z', '+00:00')):
                        error_details[event.error_hash]['first_seen'] = event.timestamp.isoformat()
        
        # Sort by count and return top errors
        top_errors = sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:limit]
        
        return [
            {
                'error_hash': error_hash,
                'count': count,
                **error_details[error_hash]
            }
            for error_hash, count in top_errors
        ]