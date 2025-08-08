"""
Cache Monitoring and Metrics System
===================================

Comprehensive monitoring and metrics collection for all cache systems,
including performance tracking, alerting, and real-time dashboards.
"""

import logging
import asyncio
import threading
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import json
import time
from collections import defaultdict, deque
import statistics

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Types of cache metrics"""
    COUNTER = "counter"          # Incrementing values (hits, misses)
    GAUGE = "gauge"             # Current values (memory usage, connections)
    HISTOGRAM = "histogram"      # Distribution of values (response times)
    RATE = "rate"               # Rate of change (requests per second)


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class CacheMetric:
    """Represents a cache metric"""
    name: str
    metric_type: MetricType
    value: float
    timestamp: datetime
    labels: Dict[str, str] = field(default_factory=dict)
    description: str = ""


@dataclass
class AlertRule:
    """Defines an alert rule for cache monitoring"""
    name: str
    metric_name: str
    condition: str  # 'gt', 'lt', 'eq', 'change_rate'
    threshold: float
    severity: AlertSeverity
    duration_seconds: int = 60  # How long condition must persist
    cooldown_seconds: int = 300  # Minimum time between alerts
    enabled: bool = True
    last_triggered: Optional[datetime] = None


@dataclass
class Alert:
    """Represents a triggered alert"""
    rule_name: str
    severity: AlertSeverity
    message: str
    metric_value: float
    threshold: float
    timestamp: datetime
    resolved: bool = False
    resolved_at: Optional[datetime] = None


class CacheMonitoringSystem:
    """
    Comprehensive cache monitoring system with real-time metrics,
    alerting, and performance analysis.
    """
    
    def __init__(self, cache_orchestrator, alert_callback: Optional[Callable] = None):
        self.cache_orchestrator = cache_orchestrator
        self.alert_callback = alert_callback
        
        # Metrics storage
        self.metrics_history = defaultdict(lambda: deque(maxlen=1000))  # Last 1000 values per metric
        self.current_metrics = {}
        
        # Alert system
        self.alert_rules = {}
        self.active_alerts = {}
        self.alert_history = deque(maxlen=1000)
        
        # Monitoring configuration
        self.monitoring_interval = 30  # seconds
        self.metrics_retention_hours = 24
        
        # Background monitoring
        self.monitoring_thread = None
        self.monitoring_active = False
        
        # Performance tracking
        self.performance_baselines = {}
        self.performance_trends = defaultdict(list)
        
        # Initialize default alert rules
        self._setup_default_alert_rules()
        
        logger.info("Cache monitoring system initialized")
    
    def _setup_default_alert_rules(self):
        """Set up default alert rules for cache monitoring"""
        
        # Cache hit rate alerts
        self.alert_rules['low_hit_rate'] = AlertRule(
            name="Low Cache Hit Rate",
            metric_name="cache_hit_rate",
            condition="lt",
            threshold=0.80,  # 80%
            severity=AlertSeverity.WARNING,
            duration_seconds=120
        )
        
        self.alert_rules['critical_hit_rate'] = AlertRule(
            name="Critical Cache Hit Rate",
            metric_name="cache_hit_rate",
            condition="lt",
            threshold=0.50,  # 50%
            severity=AlertSeverity.CRITICAL,
            duration_seconds=60
        )
        
        # Memory usage alerts
        self.alert_rules['high_memory_usage'] = AlertRule(
            name="High Cache Memory Usage",
            metric_name="memory_usage_percent",
            condition="gt",
            threshold=85.0,  # 85%
            severity=AlertSeverity.WARNING,
            duration_seconds=180
        )
        
        self.alert_rules['critical_memory_usage'] = AlertRule(
            name="Critical Cache Memory Usage",
            metric_name="memory_usage_percent",
            condition="gt",
            threshold=95.0,  # 95%
            severity=AlertSeverity.CRITICAL,
            duration_seconds=60
        )
        
        # Response time alerts
        self.alert_rules['slow_response_time'] = AlertRule(
            name="Slow Cache Response Time",
            metric_name="average_response_time",
            condition="gt",
            threshold=100.0,  # 100ms
            severity=AlertSeverity.WARNING,
            duration_seconds=120
        )
        
        # Error rate alerts
        self.alert_rules['high_error_rate'] = AlertRule(
            name="High Cache Error Rate",
            metric_name="error_rate",
            condition="gt",
            threshold=0.05,  # 5%
            severity=AlertSeverity.ERROR,
            duration_seconds=90
        )
        
        # Connection alerts
        self.alert_rules['connection_pool_exhaustion'] = AlertRule(
            name="Connection Pool Near Exhaustion",
            metric_name="connection_pool_usage",
            condition="gt",
            threshold=90.0,  # 90%
            severity=AlertSeverity.WARNING,
            duration_seconds=60
        )
        
        logger.info(f"Set up {len(self.alert_rules)} default alert rules")
    
    def start_monitoring(self):
        """Start background monitoring"""
        if self.monitoring_active:
            logger.warning("Monitoring already active")
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True,
            name="cache-monitoring"
        )
        self.monitoring_thread.start()
        
        logger.info(f"Cache monitoring started (interval: {self.monitoring_interval}s)")
    
    def stop_monitoring(self):
        """Stop background monitoring"""
        self.monitoring_active = False
        
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5)
        
        logger.info("Cache monitoring stopped")
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        logger.info("Cache monitoring loop started")
        
        while self.monitoring_active:
            try:
                # Collect all metrics
                self._collect_all_metrics()
                
                # Check alert rules
                self._check_alert_rules()
                
                # Clean up old data
                self._cleanup_old_data()
                
                # Sleep until next collection
                time.sleep(self.monitoring_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(self.monitoring_interval)  # Continue monitoring despite errors
        
        logger.info("Cache monitoring loop stopped")
    
    def _collect_all_metrics(self):
        """Collect metrics from all cache systems"""
        timestamp = datetime.now()
        
        try:
            # Get unified cache stats
            cache_stats = self.cache_orchestrator.get_unified_cache_stats()
            
            # Overall metrics
            self._record_metric("cache_hit_rate", MetricType.GAUGE, 
                              cache_stats.get('overall_hit_rate', 0), timestamp)
            
            # Performance metrics from orchestrator
            perf_metrics = cache_stats.get('performance_metrics', {})
            for metric_name, value in perf_metrics.items():
                if isinstance(value, (int, float)):
                    self._record_metric(f"orchestrator_{metric_name}", MetricType.GAUGE, 
                                      value, timestamp)
            
            # Redis cache metrics
            redis_stats = cache_stats.get('redis_cache', {})
            self._collect_redis_metrics(redis_stats, timestamp)
            
            # API response cache metrics
            api_stats = cache_stats.get('api_response_cache', {})
            self._collect_api_cache_metrics(api_stats, timestamp)
            
            # Static asset cache metrics
            static_stats = cache_stats.get('static_asset_cache', {})
            self._collect_static_cache_metrics(static_stats, timestamp)
            
            # Computed field cache metrics
            computed_stats = cache_stats.get('computed_field_cache', {})
            self._collect_computed_cache_metrics(computed_stats, timestamp)
            
            # System-level metrics
            self._collect_system_metrics(timestamp)
            
        except Exception as e:
            logger.error(f"Error collecting cache metrics: {e}")
    
    def _collect_redis_metrics(self, redis_stats: Dict[str, Any], timestamp: datetime):
        """Collect Redis-specific metrics"""
        if not redis_stats:
            return
        
        # Connection metrics
        self._record_metric("redis_connections_active", MetricType.GAUGE,
                          redis_stats.get('connected_clients', 0), timestamp)
        
        # Memory metrics
        self._record_metric("redis_memory_used_mb", MetricType.GAUGE,
                          redis_stats.get('used_memory', 0) / (1024 * 1024), timestamp)
        
        # Hit/miss metrics
        if 'keyspace_hits' in redis_stats and 'keyspace_misses' in redis_stats:
            hits = redis_stats['keyspace_hits']
            misses = redis_stats['keyspace_misses']
            total = hits + misses
            hit_rate = hits / total if total > 0 else 0
            
            self._record_metric("redis_hit_rate", MetricType.GAUGE, hit_rate, timestamp)
            self._record_metric("redis_hits_total", MetricType.COUNTER, hits, timestamp)
            self._record_metric("redis_misses_total", MetricType.COUNTER, misses, timestamp)
        
        # Operations metrics
        self._record_metric("redis_ops_per_sec", MetricType.RATE,
                          redis_stats.get('instantaneous_ops_per_sec', 0), timestamp)
    
    def _collect_api_cache_metrics(self, api_stats: Dict[str, Any], timestamp: datetime):
        """Collect API response cache metrics"""
        if not api_stats:
            return
        
        self._record_metric("api_cache_size", MetricType.GAUGE,
                          api_stats.get('cache_size', 0), timestamp)
        
        self._record_metric("api_cache_hits", MetricType.COUNTER,
                          api_stats.get('cache_hits', 0), timestamp)
        
        self._record_metric("api_cache_misses", MetricType.COUNTER,
                          api_stats.get('cache_misses', 0), timestamp)
        
        if 'average_response_time' in api_stats:
            self._record_metric("api_cache_response_time", MetricType.HISTOGRAM,
                              api_stats['average_response_time'], timestamp)
    
    def _collect_static_cache_metrics(self, static_stats: Dict[str, Any], timestamp: datetime):
        """Collect static asset cache metrics"""
        if not static_stats:
            return
        
        self._record_metric("static_cache_assets_total", MetricType.GAUGE,
                          static_stats.get('total_assets', 0), timestamp)
        
        self._record_metric("static_cache_size_mb", MetricType.GAUGE,
                          static_stats.get('total_size_mb', 0), timestamp)
        
        self._record_metric("static_cache_hits", MetricType.COUNTER,
                          static_stats.get('cache_hits', 0), timestamp)
    
    def _collect_computed_cache_metrics(self, computed_stats: Dict[str, Any], timestamp: datetime):
        """Collect computed field cache metrics"""
        if not computed_stats:
            return
        
        self._record_metric("computed_cache_fields_total", MetricType.GAUGE,
                          computed_stats.get('total_fields', 0), timestamp)
        
        self._record_metric("computed_cache_computation_time", MetricType.HISTOGRAM,
                          computed_stats.get('average_computation_time', 0), timestamp)
    
    def _collect_system_metrics(self, timestamp: datetime):
        """Collect system-level metrics"""
        try:
            import psutil
            
            # Memory usage
            memory = psutil.virtual_memory()
            self._record_metric("system_memory_percent", MetricType.GAUGE,
                              memory.percent, timestamp)
            
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=None)  # Don't block
            self._record_metric("system_cpu_percent", MetricType.GAUGE,
                              cpu_percent, timestamp)
            
            # Cache process specific metrics if possible
            current_process = psutil.Process()
            process_memory = current_process.memory_info()
            
            self._record_metric("cache_process_memory_mb", MetricType.GAUGE,
                              process_memory.rss / (1024 * 1024), timestamp)
            
        except ImportError:
            logger.debug("psutil not available, skipping system metrics")
        except Exception as e:
            logger.debug(f"Error collecting system metrics: {e}")
    
    def _record_metric(self, name: str, metric_type: MetricType, value: float, 
                      timestamp: datetime, labels: Dict[str, str] = None):
        """Record a metric value"""
        if labels is None:
            labels = {}
        
        metric = CacheMetric(
            name=name,
            metric_type=metric_type,
            value=value,
            timestamp=timestamp,
            labels=labels
        )
        
        # Store current value
        self.current_metrics[name] = metric
        
        # Store in history
        self.metrics_history[name].append(metric)
        
        # Update performance trends for certain metrics
        if name in ['cache_hit_rate', 'average_response_time', 'memory_usage_percent']:
            self.performance_trends[name].append((timestamp, value))
            
            # Keep only last 100 trend points
            if len(self.performance_trends[name]) > 100:
                self.performance_trends[name] = self.performance_trends[name][-100:]
    
    def _check_alert_rules(self):
        """Check all alert rules against current metrics"""
        current_time = datetime.now()
        
        for rule_name, rule in self.alert_rules.items():
            if not rule.enabled:
                continue
            
            # Check cooldown period
            if (rule.last_triggered and 
                (current_time - rule.last_triggered).total_seconds() < rule.cooldown_seconds):
                continue
            
            # Get current metric value
            if rule.metric_name not in self.current_metrics:
                continue
            
            current_metric = self.current_metrics[rule.metric_name]
            current_value = current_metric.value
            
            # Check condition
            condition_met = self._evaluate_condition(rule.condition, current_value, rule.threshold)
            
            if condition_met:
                # Check if condition has persisted for required duration
                if self._condition_persisted(rule.metric_name, rule.condition, 
                                           rule.threshold, rule.duration_seconds):
                    self._trigger_alert(rule, current_value, current_time)
            else:
                # Check if we should resolve an existing alert
                if rule_name in self.active_alerts:
                    self._resolve_alert(rule_name, current_time)
    
    def _evaluate_condition(self, condition: str, value: float, threshold: float) -> bool:
        """Evaluate an alert condition"""
        if condition == 'gt':
            return value > threshold
        elif condition == 'lt':
            return value < threshold
        elif condition == 'eq':
            return abs(value - threshold) < 0.001  # Floating point comparison
        elif condition == 'change_rate':
            # Implement change rate logic if needed
            return False
        else:
            logger.warning(f"Unknown alert condition: {condition}")
            return False
    
    def _condition_persisted(self, metric_name: str, condition: str, 
                           threshold: float, duration_seconds: int) -> bool:
        """Check if condition has persisted for required duration"""
        if metric_name not in self.metrics_history:
            return False
        
        history = list(self.metrics_history[metric_name])
        if not history:
            return False
        
        # Check values within the duration window
        cutoff_time = datetime.now() - timedelta(seconds=duration_seconds)
        recent_values = [m for m in history if m.timestamp >= cutoff_time]
        
        if len(recent_values) < 2:  # Need at least 2 data points
            return False
        
        # Check if condition was met for all recent values
        return all(self._evaluate_condition(condition, m.value, threshold) 
                  for m in recent_values)
    
    def _trigger_alert(self, rule: AlertRule, current_value: float, timestamp: datetime):
        """Trigger an alert"""
        alert = Alert(
            rule_name=rule.name,
            severity=rule.severity,
            message=f"{rule.name}: {rule.metric_name} is {current_value:.3f} (threshold: {rule.threshold})",
            metric_value=current_value,
            threshold=rule.threshold,
            timestamp=timestamp
        )
        
        # Add to active alerts
        self.active_alerts[rule.name] = alert
        
        # Add to history
        self.alert_history.append(alert)
        
        # Update rule
        rule.last_triggered = timestamp
        
        # Call alert callback if provided
        if self.alert_callback:
            try:
                self.alert_callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
        
        logger.warning(f"ALERT TRIGGERED: {alert.message}")
    
    def _resolve_alert(self, rule_name: str, timestamp: datetime):
        """Resolve an active alert"""
        if rule_name in self.active_alerts:
            alert = self.active_alerts[rule_name]
            alert.resolved = True
            alert.resolved_at = timestamp
            
            del self.active_alerts[rule_name]
            
            logger.info(f"ALERT RESOLVED: {rule_name}")
    
    def _cleanup_old_data(self):
        """Clean up old metrics data"""
        cutoff_time = datetime.now() - timedelta(hours=self.metrics_retention_hours)
        
        # Clean up metrics history
        for metric_name in list(self.metrics_history.keys()):
            history = self.metrics_history[metric_name]
            # Remove old entries
            while history and history[0].timestamp < cutoff_time:
                history.popleft()
        
        # Clean up performance trends
        for trend_name in list(self.performance_trends.keys()):
            trend_data = self.performance_trends[trend_name]
            self.performance_trends[trend_name] = [
                (ts, value) for ts, value in trend_data if ts >= cutoff_time
            ]
    
    def get_current_metrics(self) -> Dict[str, CacheMetric]:
        """Get current metric values"""
        return dict(self.current_metrics)
    
    def get_metric_history(self, metric_name: str, hours: int = 1) -> List[CacheMetric]:
        """Get historical values for a specific metric"""
        if metric_name not in self.metrics_history:
            return []
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        history = list(self.metrics_history[metric_name])
        
        return [m for m in history if m.timestamp >= cutoff_time]
    
    def get_active_alerts(self) -> List[Alert]:
        """Get currently active alerts"""
        return list(self.active_alerts.values())
    
    def get_alert_history(self, hours: int = 24) -> List[Alert]:
        """Get alert history"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        return [alert for alert in self.alert_history if alert.timestamp >= cutoff_time]
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary with trends"""
        summary = {
            'timestamp': datetime.now().isoformat(),
            'current_metrics': {},
            'trends': {},
            'performance_score': 0.0
        }
        
        # Current key metrics
        key_metrics = ['cache_hit_rate', 'average_response_time', 'memory_usage_percent']
        for metric_name in key_metrics:
            if metric_name in self.current_metrics:
                metric = self.current_metrics[metric_name]
                summary['current_metrics'][metric_name] = {
                    'value': metric.value,
                    'timestamp': metric.timestamp.isoformat()
                }
        
        # Calculate trends
        for metric_name in key_metrics:
            if metric_name in self.performance_trends and len(self.performance_trends[metric_name]) > 1:
                trend_data = self.performance_trends[metric_name]
                values = [value for _, value in trend_data[-10:]]  # Last 10 points
                
                if len(values) > 1:
                    # Calculate trend direction
                    first_half = statistics.mean(values[:len(values)//2])
                    second_half = statistics.mean(values[len(values)//2:])
                    trend_direction = "improving" if second_half > first_half else "declining"
                    
                    summary['trends'][metric_name] = {
                        'direction': trend_direction,
                        'current_avg': statistics.mean(values[-5:]) if len(values) >= 5 else values[-1],
                        'change_rate': (second_half - first_half) / first_half * 100 if first_half > 0 else 0
                    }
        
        # Calculate overall performance score (0-100)
        score_components = []
        
        # Hit rate score (higher is better)
        if 'cache_hit_rate' in summary['current_metrics']:
            hit_rate = summary['current_metrics']['cache_hit_rate']['value']
            score_components.append(hit_rate * 100)
        
        # Response time score (lower is better, assuming 100ms is optimal)
        if 'average_response_time' in summary['current_metrics']:
            response_time = summary['current_metrics']['average_response_time']['value']
            response_score = max(0, 100 - response_time)  # 100ms = 0 points, 0ms = 100 points
            score_components.append(response_score)
        
        # Memory usage score (lower is better)
        if 'memory_usage_percent' in summary['current_metrics']:
            memory_usage = summary['current_metrics']['memory_usage_percent']['value']
            memory_score = max(0, 100 - memory_usage)  # 100% = 0 points, 0% = 100 points
            score_components.append(memory_score)
        
        if score_components:
            summary['performance_score'] = statistics.mean(score_components)
        
        return summary
    
    def add_alert_rule(self, rule: AlertRule):
        """Add a custom alert rule"""
        self.alert_rules[rule.name.lower().replace(' ', '_')] = rule
        logger.info(f"Added alert rule: {rule.name}")
    
    def remove_alert_rule(self, rule_name: str):
        """Remove an alert rule"""
        rule_key = rule_name.lower().replace(' ', '_')
        if rule_key in self.alert_rules:
            del self.alert_rules[rule_key]
            logger.info(f"Removed alert rule: {rule_name}")
    
    def enable_alert_rule(self, rule_name: str, enabled: bool = True):
        """Enable or disable an alert rule"""
        rule_key = rule_name.lower().replace(' ', '_')
        if rule_key in self.alert_rules:
            self.alert_rules[rule_key].enabled = enabled
            status = "enabled" if enabled else "disabled"
            logger.info(f"Alert rule '{rule_name}' {status}")
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get comprehensive monitoring status"""
        return {
            'monitoring_active': self.monitoring_active,
            'monitoring_interval': self.monitoring_interval,
            'metrics_count': len(self.current_metrics),
            'alert_rules_count': len(self.alert_rules),
            'active_alerts_count': len(self.active_alerts),
            'alert_history_count': len(self.alert_history),
            'metrics_retention_hours': self.metrics_retention_hours,
            'last_collection': max((m.timestamp for m in self.current_metrics.values()), 
                                  default=None)
        }