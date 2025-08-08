"""
Redis Health Monitor for Auriel AI Production Cluster
Provides comprehensive health checks, performance monitoring, and alerting
for the 3-tier Redis architecture with detailed metrics collection.
"""

import time
import logging
import threading
import statistics
import os
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime, timedelta
import json
import asyncio
import redis
from redis.sentinel import Sentinel

from ..cache.redis_connection_pool import CacheTier, get_redis_pool_manager, is_redis_available, REDIS_ENABLED

logger = logging.getLogger(__name__)


class HealthStatus(Enum):
    """Health status levels"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


@dataclass
class RedisInstanceMetrics:
    """Metrics for a single Redis instance"""
    tier: str
    instance_type: str  # master, replica1, replica2
    host: str
    port: int
    
    # Connection metrics
    connected_clients: int = 0
    blocked_clients: int = 0
    total_connections_received: int = 0
    rejected_connections: int = 0
    
    # Memory metrics
    used_memory: int = 0
    used_memory_human: str = "0B"
    used_memory_peak: int = 0
    used_memory_rss: int = 0
    maxmemory: int = 0
    mem_fragmentation_ratio: float = 0.0
    
    # Performance metrics
    total_commands_processed: int = 0
    instantaneous_ops_per_sec: int = 0
    keyspace_hits: int = 0
    keyspace_misses: int = 0
    hit_rate: float = 0.0
    
    # Persistence metrics
    rdb_last_save_time: int = 0
    rdb_changes_since_last_save: int = 0
    aof_rewrite_in_progress: bool = False
    aof_last_rewrite_time_sec: int = 0
    
    # Replication metrics (for replicas)
    master_link_status: str = "unknown"
    master_last_io_seconds_ago: int = -1
    master_sync_in_progress: bool = False
    
    # Status
    health_status: HealthStatus = HealthStatus.UNKNOWN
    response_time_ms: float = 0.0
    last_check_time: datetime = None
    error_message: Optional[str] = None


@dataclass
class ClusterHealthSummary:
    """Overall cluster health summary"""
    overall_status: HealthStatus
    timestamp: datetime
    
    # Tier summaries
    video_tier_status: HealthStatus
    ai_tier_status: HealthStatus 
    session_tier_status: HealthStatus
    
    # Performance summary
    total_ops_per_sec: int
    total_memory_usage: int
    average_hit_rate: float
    
    # Issues
    critical_issues: List[str]
    warnings: List[str]
    
    # Instance counts
    healthy_instances: int
    warning_instances: int
    critical_instances: int
    total_instances: int


class RedisHealthMonitor:
    """
    Comprehensive Redis cluster health monitoring system
    """
    
    def __init__(self, check_interval: int = 30):
        """Initialize Redis health monitor"""
        
        self.check_interval = check_interval
        self.is_monitoring = False
        self.monitor_thread = None
        
        # Metrics storage
        self.current_metrics: Dict[str, RedisInstanceMetrics] = {}
        self.metric_history: Dict[str, List[RedisInstanceMetrics]] = {}
        self.max_history_length = 1440  # 24 hours at 1-minute intervals
        
        # Health thresholds
        self.thresholds = {
            "memory_usage_warning": 0.80,    # 80% memory usage
            "memory_usage_critical": 0.95,   # 95% memory usage
            "hit_rate_warning": 0.70,        # 70% hit rate
            "hit_rate_critical": 0.50,       # 50% hit rate
            "response_time_warning": 100.0,  # 100ms response time
            "response_time_critical": 500.0, # 500ms response time
            "replication_lag_warning": 10,    # 10 seconds lag
            "replication_lag_critical": 30,   # 30 seconds lag
        }
        
        # Alert callbacks
        self.alert_callbacks = []
    
    def start_monitoring(self):
        """Start continuous health monitoring"""
        
        if not REDIS_ENABLED:
            logger.info("Redis health monitoring skipped (Redis disabled)")
            return
        
        if self.is_monitoring:
            logger.warning("Health monitoring already running")
            return
        
        self.is_monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
        
        logger.info("Started Redis health monitoring")
    
    def stop_monitoring(self):
        """Stop health monitoring"""
        
        self.is_monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        
        logger.info("Stopped Redis health monitoring")
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        
        while self.is_monitoring:
            try:
                # Collect metrics from all instances
                self._collect_all_metrics()
                
                # Analyze health status
                cluster_health = self._analyze_cluster_health()
                
                # Trigger alerts if needed
                self._check_alerts(cluster_health)
                
                # Sleep until next check
                time.sleep(self.check_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(self.check_interval)
    
    def _collect_all_metrics(self):
        """Collect metrics from all Redis instances"""
        
        # Define all instances to monitor
        instances_to_monitor = [
            (CacheTier.VIDEO, "master", "redis-video-master", 6380),
            (CacheTier.VIDEO, "replica1", "redis-video-replica1", 6380),
            (CacheTier.VIDEO, "replica2", "redis-video-replica2", 6380),
            (CacheTier.AI, "master", "redis-ai-master", 6381),
            (CacheTier.AI, "replica1", "redis-ai-replica1", 6381),
            (CacheTier.AI, "replica2", "redis-ai-replica2", 6381),
            (CacheTier.SESSION, "master", "redis-session-master", 6382),
            (CacheTier.SESSION, "replica1", "redis-session-replica1", 6382),
            (CacheTier.SESSION, "replica2", "redis-session-replica2", 6382),
        ]
        
        for tier, instance_type, host, port in instances_to_monitor:
            try:
                metrics = self._collect_instance_metrics(tier, instance_type, host, port)
                instance_key = f"{tier.value}_{instance_type}"
                
                # Store current metrics
                self.current_metrics[instance_key] = metrics
                
                # Update history
                if instance_key not in self.metric_history:
                    self.metric_history[instance_key] = []
                
                self.metric_history[instance_key].append(metrics)
                
                # Trim history to max length
                if len(self.metric_history[instance_key]) > self.max_history_length:
                    self.metric_history[instance_key].pop(0)
                
            except Exception as e:
                logger.error(f"Failed to collect metrics for {tier.value} {instance_type}: {e}")
                
                # Create error metrics
                error_metrics = RedisInstanceMetrics(
                    tier=tier.value,
                    instance_type=instance_type,
                    host=host,
                    port=port,
                    health_status=HealthStatus.CRITICAL,
                    last_check_time=datetime.now(),
                    error_message=str(e)
                )
                
                instance_key = f"{tier.value}_{instance_type}"
                self.current_metrics[instance_key] = error_metrics
    
    def _collect_instance_metrics(self, tier: CacheTier, instance_type: str, 
                                 host: str, port: int) -> RedisInstanceMetrics:
        """Collect metrics from a single Redis instance"""
        
        start_time = time.time()
        
        try:
            # Get connection to specific instance
            if instance_type == "master":
                connection = get_redis_pool_manager().get_connection(tier, operation="read")
            else:
                # For replicas, create direct connection
                if not REDIS_ENABLED:
                    # Return dummy metrics when Redis is disabled
                    raise Exception("Redis is disabled")
                    
                connection = redis.Redis(
                    host=host,
                    port=port,
                    password=get_redis_pool_manager().redis_password,
                    socket_timeout=5.0,
                    socket_connect_timeout=5.0,
                    decode_responses=True
                )
            
            # Get Redis INFO
            info = connection.info()
            
            # Calculate response time
            response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
            
            # Extract metrics
            metrics = RedisInstanceMetrics(
                tier=tier.value,
                instance_type=instance_type,
                host=host,
                port=port,
                
                # Connection metrics
                connected_clients=info.get('connected_clients', 0),
                blocked_clients=info.get('blocked_clients', 0),
                total_connections_received=info.get('total_connections_received', 0),
                rejected_connections=info.get('rejected_connections', 0),
                
                # Memory metrics
                used_memory=info.get('used_memory', 0),
                used_memory_human=info.get('used_memory_human', '0B'),
                used_memory_peak=info.get('used_memory_peak', 0),
                used_memory_rss=info.get('used_memory_rss', 0),
                maxmemory=info.get('maxmemory', 0),
                mem_fragmentation_ratio=info.get('mem_fragmentation_ratio', 0.0),
                
                # Performance metrics
                total_commands_processed=info.get('total_commands_processed', 0),
                instantaneous_ops_per_sec=info.get('instantaneous_ops_per_sec', 0),
                keyspace_hits=info.get('keyspace_hits', 0),
                keyspace_misses=info.get('keyspace_misses', 0),
                
                # Persistence metrics
                rdb_last_save_time=info.get('rdb_last_save_time', 0),
                rdb_changes_since_last_save=info.get('rdb_changes_since_last_save', 0),
                aof_rewrite_in_progress=info.get('aof_rewrite_in_progress', 0) == 1,
                aof_last_rewrite_time_sec=info.get('aof_last_rewrite_time_sec', 0),
                
                # Replication metrics
                master_link_status=info.get('master_link_status', 'unknown'),
                master_last_io_seconds_ago=info.get('master_last_io_seconds_ago', -1),
                master_sync_in_progress=info.get('master_sync_in_progress', 0) == 1,
                
                response_time_ms=response_time,
                last_check_time=datetime.now()
            )
            
            # Calculate hit rate
            total_requests = metrics.keyspace_hits + metrics.keyspace_misses
            if total_requests > 0:
                metrics.hit_rate = metrics.keyspace_hits / total_requests
            
            # Determine health status
            metrics.health_status = self._determine_health_status(metrics)
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error collecting metrics from {host}:{port}: {e}")
            raise
    
    def _determine_health_status(self, metrics: RedisInstanceMetrics) -> HealthStatus:
        """Determine health status based on metrics"""
        
        critical_issues = []
        warnings = []
        
        # Check memory usage
        if metrics.maxmemory > 0:
            memory_usage_ratio = metrics.used_memory / metrics.maxmemory
            if memory_usage_ratio >= self.thresholds["memory_usage_critical"]:
                critical_issues.append(f"Memory usage critical: {memory_usage_ratio:.1%}")
            elif memory_usage_ratio >= self.thresholds["memory_usage_warning"]:
                warnings.append(f"Memory usage high: {memory_usage_ratio:.1%}")
        
        # Check hit rate
        if metrics.hit_rate <= self.thresholds["hit_rate_critical"]:
            critical_issues.append(f"Hit rate critical: {metrics.hit_rate:.1%}")
        elif metrics.hit_rate <= self.thresholds["hit_rate_warning"]:
            warnings.append(f"Hit rate low: {metrics.hit_rate:.1%}")
        
        # Check response time
        if metrics.response_time_ms >= self.thresholds["response_time_critical"]:
            critical_issues.append(f"Response time critical: {metrics.response_time_ms:.1f}ms")
        elif metrics.response_time_ms >= self.thresholds["response_time_warning"]:
            warnings.append(f"Response time high: {metrics.response_time_ms:.1f}ms")
        
        # Check replication (for replicas)
        if metrics.instance_type != "master":
            if metrics.master_link_status == "down":
                critical_issues.append("Replication link down")
            elif metrics.master_last_io_seconds_ago >= self.thresholds["replication_lag_critical"]:
                critical_issues.append(f"Replication lag critical: {metrics.master_last_io_seconds_ago}s")
            elif metrics.master_last_io_seconds_ago >= self.thresholds["replication_lag_warning"]:
                warnings.append(f"Replication lag high: {metrics.master_last_io_seconds_ago}s")
        
        # Determine overall status
        if critical_issues:
            return HealthStatus.CRITICAL
        elif warnings:
            return HealthStatus.WARNING
        else:
            return HealthStatus.HEALTHY
    
    def _analyze_cluster_health(self) -> ClusterHealthSummary:
        """Analyze overall cluster health"""
        
        # Count instances by status
        healthy_count = 0
        warning_count = 0
        critical_count = 0
        total_count = len(self.current_metrics)
        
        # Tier-specific status
        tier_statuses = {tier: [] for tier in CacheTier}
        
        # Performance aggregates
        total_ops = 0
        total_memory = 0
        hit_rates = []
        
        critical_issues = []
        warnings = []
        
        for instance_key, metrics in self.current_metrics.items():
            # Count by status
            if metrics.health_status == HealthStatus.HEALTHY:
                healthy_count += 1
            elif metrics.health_status == HealthStatus.WARNING:
                warning_count += 1
            elif metrics.health_status == HealthStatus.CRITICAL:
                critical_count += 1
            
            # Group by tier
            tier = CacheTier(metrics.tier)
            tier_statuses[tier].append(metrics.health_status)
            
            # Aggregate performance metrics
            total_ops += metrics.instantaneous_ops_per_sec
            total_memory += metrics.used_memory
            if metrics.hit_rate > 0:
                hit_rates.append(metrics.hit_rate)
            
            # Collect issues
            if metrics.health_status == HealthStatus.CRITICAL:
                critical_issues.append(f"{instance_key}: {metrics.error_message or 'Critical status'}")
            elif metrics.health_status == HealthStatus.WARNING:
                warnings.append(f"{instance_key}: Performance degraded")
        
        # Determine tier statuses
        def get_tier_status(statuses):
            if HealthStatus.CRITICAL in statuses:
                return HealthStatus.CRITICAL
            elif HealthStatus.WARNING in statuses:
                return HealthStatus.WARNING
            elif HealthStatus.HEALTHY in statuses:
                return HealthStatus.HEALTHY
            else:
                return HealthStatus.UNKNOWN
        
        video_status = get_tier_status(tier_statuses[CacheTier.VIDEO])
        ai_status = get_tier_status(tier_statuses[CacheTier.AI])
        session_status = get_tier_status(tier_statuses[CacheTier.SESSION])
        
        # Determine overall status
        if critical_count > 0:
            overall_status = HealthStatus.CRITICAL
        elif warning_count > 0:
            overall_status = HealthStatus.WARNING
        elif healthy_count == total_count:
            overall_status = HealthStatus.HEALTHY
        else:
            overall_status = HealthStatus.UNKNOWN
        
        # Calculate average hit rate
        avg_hit_rate = statistics.mean(hit_rates) if hit_rates else 0.0
        
        return ClusterHealthSummary(
            overall_status=overall_status,
            timestamp=datetime.now(),
            video_tier_status=video_status,
            ai_tier_status=ai_status,
            session_tier_status=session_status,
            total_ops_per_sec=total_ops,
            total_memory_usage=total_memory,
            average_hit_rate=avg_hit_rate,
            critical_issues=critical_issues,
            warnings=warnings,
            healthy_instances=healthy_count,
            warning_instances=warning_count,
            critical_instances=critical_count,
            total_instances=total_count
        )
    
    def _check_alerts(self, cluster_health: ClusterHealthSummary):
        """Check and trigger alerts based on cluster health"""
        
        # Trigger alerts for critical issues
        if cluster_health.overall_status == HealthStatus.CRITICAL:
            alert_message = f"CRITICAL: Redis cluster health critical - {len(cluster_health.critical_issues)} critical issues"
            self._trigger_alert("critical", alert_message, cluster_health)
        
        # Trigger alerts for warnings
        elif cluster_health.overall_status == HealthStatus.WARNING:
            alert_message = f"WARNING: Redis cluster performance degraded - {len(cluster_health.warnings)} warnings"
            self._trigger_alert("warning", alert_message, cluster_health)
    
    def _trigger_alert(self, level: str, message: str, cluster_health: ClusterHealthSummary):
        """Trigger alert callbacks"""
        
        alert_data = {
            "level": level,
            "message": message,
            "timestamp": cluster_health.timestamp.isoformat(),
            "cluster_health": asdict(cluster_health)
        }
        
        for callback in self.alert_callbacks:
            try:
                callback(alert_data)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
    
    def add_alert_callback(self, callback):
        """Add alert callback function"""
        self.alert_callbacks.append(callback)
    
    def get_current_health(self) -> ClusterHealthSummary:
        """Get current cluster health summary"""
        return self._analyze_cluster_health()
    
    def get_instance_metrics(self, instance_key: str) -> Optional[RedisInstanceMetrics]:
        """Get metrics for specific instance"""
        return self.current_metrics.get(instance_key)
    
    def get_tier_metrics(self, tier: CacheTier) -> List[RedisInstanceMetrics]:
        """Get all metrics for a specific tier"""
        return [
            metrics for key, metrics in self.current_metrics.items()
            if metrics.tier == tier.value
        ]
    
    def get_metrics_history(self, instance_key: str, 
                           hours: int = 1) -> List[RedisInstanceMetrics]:
        """Get historical metrics for an instance"""
        
        if instance_key not in self.metric_history:
            return []
        
        # Calculate how many data points to return
        points_needed = (hours * 60 * 60) // self.check_interval
        
        history = self.metric_history[instance_key]
        return history[-points_needed:] if len(history) > points_needed else history
    
    def get_health_report(self) -> Dict[str, Any]:
        """Get comprehensive health report"""
        
        cluster_health = self.get_current_health()
        
        return {
            "cluster_summary": asdict(cluster_health),
            "instance_metrics": {
                key: asdict(metrics) 
                for key, metrics in self.current_metrics.items()
            },
            "thresholds": self.thresholds,
            "monitoring_config": {
                "check_interval": self.check_interval,
                "is_monitoring": self.is_monitoring,
                "max_history_length": self.max_history_length
            }
        }


# Global health monitor instance
redis_health_monitor = RedisHealthMonitor()


# Health check endpoint functions
def start_health_monitoring():
    """Start Redis health monitoring"""
    if not REDIS_ENABLED:
        logger.info("Redis health monitoring startup skipped (Redis disabled)")
        return
    redis_health_monitor.start_monitoring()


def get_cluster_health() -> Dict[str, Any]:
    """Get current cluster health status"""
    health = redis_health_monitor.get_current_health()
    return asdict(health)


def get_detailed_health_report() -> Dict[str, Any]:
    """Get detailed health report with all metrics"""
    return redis_health_monitor.get_health_report()


def get_tier_health(tier_name: str) -> List[Dict[str, Any]]:
    """Get health metrics for specific tier"""
    tier = CacheTier(tier_name.lower())
    metrics = redis_health_monitor.get_tier_metrics(tier)
    return [asdict(m) for m in metrics]