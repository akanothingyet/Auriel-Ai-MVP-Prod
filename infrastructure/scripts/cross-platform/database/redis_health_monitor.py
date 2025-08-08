#!/usr/bin/env python3
"""
Redis Health Monitoring Script for Auriel AI
Monitors multiple Redis instances with detailed metrics and alerting
"""

import json
import logging
import time
import redis
import psutil
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import argparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class RedisMetrics:
    """Redis instance metrics"""
    instance_name: str
    host: str
    port: int
    is_healthy: bool
    memory_usage: int
    memory_usage_human: str
    memory_peak: int
    memory_fragmentation_ratio: float
    connected_clients: int
    used_memory_rss: int
    keyspace_hits: int
    keyspace_misses: int
    hit_rate: float
    total_commands_processed: int
    instantaneous_ops_per_sec: int
    role: str
    connected_slaves: int
    last_save_time: int
    aof_enabled: bool
    aof_current_size: int
    uptime_in_seconds: int
    redis_version: str
    timestamp: datetime

class RedisClusterMonitor:
    """Monitor Redis cluster health and performance"""
    
    REDIS_INSTANCES = {
        "master": {"host": "localhost", "port": 6379},
        "video": {"host": "localhost", "port": 6380},
        "ai": {"host": "localhost", "port": 6381},
        "session": {"host": "localhost", "port": 6382}
    }
    
    ALERT_THRESHOLDS = {
        "memory_usage_percent": 85,
        "hit_rate_percent": 80,
        "fragmentation_ratio": 2.0,
        "max_clients_percent": 80,
        "slow_queries_per_minute": 10
    }
    
    def __init__(self, password: str = "AurielRedis2024"):
        self.password = password
        self.connections = {}
        self.metrics_history = {}
        
        # Initialize connections
        self._initialize_connections()
    
    def _initialize_connections(self):
        """Initialize Redis connections for all instances"""
        for instance_name, config in self.REDIS_INSTANCES.items():
            try:
                connection = redis.Redis(
                    host=config["host"],
                    port=config["port"],
                    password=self.password,
                    decode_responses=True,
                    socket_connect_timeout=5,
                    socket_timeout=5,
                    retry_on_timeout=True
                )
                # Test connection
                connection.ping()
                self.connections[instance_name] = connection
                logger.info(f"Connected to Redis {instance_name} at {config['host']}:{config['port']}")
            except Exception as e:
                logger.error(f"Failed to connect to Redis {instance_name}: {e}")
                self.connections[instance_name] = None
    
    def get_instance_metrics(self, instance_name: str) -> Optional[RedisMetrics]:
        """Get detailed metrics for a Redis instance"""
        connection = self.connections.get(instance_name)
        if not connection:
            return None
        
        try:
            # Get Redis INFO
            info = connection.info()
            
            # Calculate hit rate
            hits = info.get('keyspace_hits', 0)
            misses = info.get('keyspace_misses', 0)
            total_requests = hits + misses
            hit_rate = (hits / total_requests * 100) if total_requests > 0 else 0
            
            # Get instance config
            config = self.REDIS_INSTANCES[instance_name]
            
            return RedisMetrics(
                instance_name=instance_name,
                host=config["host"],
                port=config["port"],
                is_healthy=True,
                memory_usage=info.get('used_memory', 0),
                memory_usage_human=info.get('used_memory_human', '0B'),
                memory_peak=info.get('used_memory_peak', 0),
                memory_fragmentation_ratio=info.get('mem_fragmentation_ratio', 0),
                connected_clients=info.get('connected_clients', 0),
                used_memory_rss=info.get('used_memory_rss', 0),
                keyspace_hits=hits,
                keyspace_misses=misses,
                hit_rate=hit_rate,
                total_commands_processed=info.get('total_commands_processed', 0),
                instantaneous_ops_per_sec=info.get('instantaneous_ops_per_sec', 0),
                role=info.get('role', 'unknown'),
                connected_slaves=info.get('connected_slaves', 0),
                last_save_time=info.get('rdb_last_save_time', 0),
                aof_enabled=info.get('aof_enabled', 0) == 1,
                aof_current_size=info.get('aof_current_size', 0),
                uptime_in_seconds=info.get('uptime_in_seconds', 0),
                redis_version=info.get('redis_version', 'unknown'),
                timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Failed to get metrics for {instance_name}: {e}")
            config = self.REDIS_INSTANCES[instance_name]
            return RedisMetrics(
                instance_name=instance_name,
                host=config["host"],
                port=config["port"],
                is_healthy=False,
                memory_usage=0,
                memory_usage_human='0B',
                memory_peak=0,
                memory_fragmentation_ratio=0,
                connected_clients=0,
                used_memory_rss=0,
                keyspace_hits=0,
                keyspace_misses=0,
                hit_rate=0,
                total_commands_processed=0,
                instantaneous_ops_per_sec=0,
                role='unknown',
                connected_slaves=0,
                last_save_time=0,
                aof_enabled=False,
                aof_current_size=0,
                uptime_in_seconds=0,
                redis_version='unknown',
                timestamp=datetime.now()
            )
    
    def get_all_metrics(self) -> Dict[str, RedisMetrics]:
        """Get metrics for all Redis instances"""
        metrics = {}
        for instance_name in self.REDIS_INSTANCES.keys():
            metrics[instance_name] = self.get_instance_metrics(instance_name)
        return metrics
    
    def check_health_alerts(self, metrics: Dict[str, RedisMetrics]) -> List[Dict[str, Any]]:
        """Check for health alerts based on thresholds"""
        alerts = []
        
        for instance_name, metric in metrics.items():
            if not metric or not metric.is_healthy:
                alerts.append({
                    "severity": "critical",
                    "instance": instance_name,
                    "type": "connection_failed",
                    "message": f"Redis {instance_name} is not accessible",
                    "timestamp": datetime.now().isoformat()
                })
                continue
            
            # Memory usage alert
            if metric.memory_fragmentation_ratio > self.ALERT_THRESHOLDS["fragmentation_ratio"]:
                alerts.append({
                    "severity": "warning",
                    "instance": instance_name,
                    "type": "high_fragmentation",
                    "message": f"Memory fragmentation ratio {metric.memory_fragmentation_ratio:.2f} exceeds threshold",
                    "value": metric.memory_fragmentation_ratio,
                    "threshold": self.ALERT_THRESHOLDS["fragmentation_ratio"],
                    "timestamp": datetime.now().isoformat()
                })
            
            # Hit rate alert
            if metric.hit_rate < self.ALERT_THRESHOLDS["hit_rate_percent"]:
                alerts.append({
                    "severity": "warning",
                    "instance": instance_name,
                    "type": "low_hit_rate",
                    "message": f"Cache hit rate {metric.hit_rate:.1f}% below threshold",
                    "value": metric.hit_rate,
                    "threshold": self.ALERT_THRESHOLDS["hit_rate_percent"],
                    "timestamp": datetime.now().isoformat()
                })
            
            # High client count alert
            max_clients = 1000  # Default, should be read from config
            client_usage_percent = (metric.connected_clients / max_clients) * 100
            if client_usage_percent > self.ALERT_THRESHOLDS["max_clients_percent"]:
                alerts.append({
                    "severity": "warning",
                    "instance": instance_name,
                    "type": "high_client_count",
                    "message": f"Client usage {client_usage_percent:.1f}% exceeds threshold",
                    "value": client_usage_percent,
                    "threshold": self.ALERT_THRESHOLDS["max_clients_percent"],
                    "timestamp": datetime.now().isoformat()
                })
        
        return alerts
    
    def get_cache_statistics(self) -> Dict[str, Any]:
        """Get aggregated cache statistics"""
        stats = {}
        
        for instance_name, connection in self.connections.items():
            if not connection:
                continue
                
            try:
                # Get cache-specific stats from our cache implementation
                cache_types = [
                    "video_metadata", "video_frames", "video_clips",
                    "ai_model_results", "ai_features", "ai_predictions",
                    "user_session", "realtime_updates", "analytics_dashboard"
                ]
                
                instance_stats = {}
                for cache_type in cache_types:
                    cache_stats = connection.hgetall(f"stats:{cache_type}")
                    if cache_stats:
                        instance_stats[cache_type] = {
                            "hits": int(cache_stats.get("hits", 0)),
                            "misses": int(cache_stats.get("misses", 0)),
                            "sets": int(cache_stats.get("sets", 0)),
                            "errors": int(cache_stats.get("errors", 0)),
                            "oversized": int(cache_stats.get("oversized", 0))
                        }
                        
                        # Calculate hit rate
                        total = instance_stats[cache_type]["hits"] + instance_stats[cache_type]["misses"]
                        if total > 0:
                            instance_stats[cache_type]["hit_rate"] = (instance_stats[cache_type]["hits"] / total) * 100
                        else:
                            instance_stats[cache_type]["hit_rate"] = 0
                
                if instance_stats:
                    stats[instance_name] = instance_stats
                    
            except Exception as e:
                logger.error(f"Failed to get cache statistics for {instance_name}: {e}")
        
        return stats
    
    def generate_health_report(self) -> Dict[str, Any]:
        """Generate comprehensive health report"""
        metrics = self.get_all_metrics()
        alerts = self.check_health_alerts(metrics)
        cache_stats = self.get_cache_statistics()
        
        # Calculate overall health score
        healthy_instances = sum(1 for m in metrics.values() if m and m.is_healthy)
        total_instances = len(self.REDIS_INSTANCES)
        health_score = (healthy_instances / total_instances) * 100
        
        # Get system metrics
        system_memory = psutil.virtual_memory()
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "cluster_health": {
                "overall_score": health_score,
                "healthy_instances": healthy_instances,
                "total_instances": total_instances,
                "status": "healthy" if health_score == 100 else "degraded" if health_score > 50 else "critical"
            },
            "instances": {},
            "alerts": alerts,
            "cache_statistics": cache_stats,
            "system_resources": {
                "memory_total": system_memory.total,
                "memory_available": system_memory.available,
                "memory_percent": system_memory.percent
            }
        }
        
        # Add instance details
        for instance_name, metric in metrics.items():
            if metric:
                report["instances"][instance_name] = {
                    "healthy": metric.is_healthy,
                    "host": metric.host,
                    "port": metric.port,
                    "memory_usage": metric.memory_usage,
                    "memory_usage_human": metric.memory_usage_human,
                    "fragmentation_ratio": metric.memory_fragmentation_ratio,
                    "connected_clients": metric.connected_clients,
                    "hit_rate": metric.hit_rate,
                    "ops_per_sec": metric.instantaneous_ops_per_sec,
                    "role": metric.role,
                    "uptime_seconds": metric.uptime_in_seconds,
                    "redis_version": metric.redis_version
                }
        
        return report
    
    def save_metrics_to_file(self, filepath: str = "/tmp/redis_health_report.json"):
        """Save health report to file"""
        report = self.generate_health_report()
        try:
            with open(filepath, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            logger.info(f"Health report saved to {filepath}")
        except Exception as e:
            logger.error(f"Failed to save health report: {e}")
    
    def monitor_continuously(self, interval: int = 60, duration: int = 3600):
        """Monitor Redis cluster continuously"""
        logger.info(f"Starting continuous monitoring (interval: {interval}s, duration: {duration}s)")
        
        start_time = time.time()
        while time.time() - start_time < duration:
            try:
                report = self.generate_health_report()
                
                # Log summary
                cluster_health = report["cluster_health"]
                logger.info(f"Cluster Health: {cluster_health['status'].upper()} "
                          f"({cluster_health['healthy_instances']}/{cluster_health['total_instances']} instances)")
                
                # Log alerts
                if report["alerts"]:
                    for alert in report["alerts"]:
                        logger.warning(f"ALERT [{alert['severity'].upper()}] {alert['instance']}: {alert['message']}")
                
                # Log performance metrics
                for instance_name, instance_data in report["instances"].items():
                    if instance_data["healthy"]:
                        logger.info(f"{instance_name}: {instance_data['memory_usage_human']} memory, "
                                  f"{instance_data['hit_rate']:.1f}% hit rate, "
                                  f"{instance_data['ops_per_sec']} ops/sec")
                
                # Save to file
                self.save_metrics_to_file()
                
                time.sleep(interval)
                
            except KeyboardInterrupt:
                logger.info("Monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(interval)

def main():
    parser = argparse.ArgumentParser(description="Redis Cluster Health Monitor for Auriel AI")
    parser.add_argument("--password", default="AurielRedis2024", help="Redis password")
    parser.add_argument("--interval", type=int, default=60, help="Monitoring interval in seconds")
    parser.add_argument("--duration", type=int, default=3600, help="Monitoring duration in seconds")
    parser.add_argument("--report-only", action="store_true", help="Generate single report and exit")
    parser.add_argument("--output", default="/tmp/redis_health_report.json", help="Output file path")
    
    args = parser.parse_args()
    
    monitor = RedisClusterMonitor(password=args.password)
    
    if args.report_only:
        report = monitor.generate_health_report()
        print(json.dumps(report, indent=2, default=str))
        monitor.save_metrics_to_file(args.output)
    else:
        monitor.monitor_continuously(interval=args.interval, duration=args.duration)

if __name__ == "__main__":
    main()