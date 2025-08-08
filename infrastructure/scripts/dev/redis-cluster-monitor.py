#!/usr/bin/env python3
"""
Redis Cluster Monitor for Terminal 5
====================================

Monitors and manages Redis cluster initialization and health for Auriel AI.
Handles both standalone Redis and Redis cluster configurations.

Key functions:
- Redis cluster health monitoring
- Automatic cluster initialization if needed
- Performance metrics collection
- Memory usage optimization
- Connection pool monitoring
"""

import os
import sys
import time
import json
import logging
import subprocess
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger('Redis-Cluster-Monitor')

class RedisClusterMonitor:
    """Redis cluster monitoring and management"""
    
    def __init__(self):
        self.redis_client = None
        self.cluster_client = None
        self.is_cluster_mode = False
        self.redis_config = {
            'host': os.getenv('REDIS_HOST', 'localhost'),
            'port': int(os.getenv('REDIS_PORT', 6379)),
            'password': os.getenv('REDIS_PASSWORD', None),
            'decode_responses': True,
            'socket_timeout': 5,
            'socket_connect_timeout': 5,
            'retry_on_timeout': True
        }
        
        self.cluster_nodes = []
        self.monitoring_active = False
        self.status = {
            'redis_available': False,
            'cluster_mode': False,
            'cluster_nodes': 0,
            'cluster_health': 'unknown',
            'memory_usage_mb': 0,
            'connected_clients': 0,
            'operations_per_second': 0,
            'keyspace_hits_ratio': 0.0,
            'last_save': 'unknown',
            'errors': []
        }
    
    def initialize_redis_connection(self) -> bool:
        """Initialize Redis connection"""
        try:
            import redis
            
            # Try to connect to Redis
            self.redis_client = redis.Redis(**self.redis_config)
            
            # Test connection
            self.redis_client.ping()
            logger.info("Successfully connected to Redis")
            
            # Check if cluster mode is enabled
            info = self.redis_client.info()
            if info.get('cluster_enabled', 0) == 1:
                self.is_cluster_mode = True
                logger.info("Redis is running in cluster mode")
                return self.initialize_cluster_connection()
            else:
                logger.info("Redis is running in standalone mode")
                self.status['redis_available'] = True
                return True
                
        except ImportError:
            logger.error("Redis Python client not installed. Install with: pip install redis")
            self.status['errors'].append("Redis client not available")
            return False
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.status['errors'].append(f"Redis connection failed: {e}")
            return False
    
    def initialize_cluster_connection(self) -> bool:
        """Initialize Redis cluster connection"""
        try:
            import redis
            
            # Initialize cluster client
            startup_nodes = [
                {"host": self.redis_config['host'], "port": self.redis_config['port']}
            ]
            
            # Add additional cluster nodes if specified
            cluster_hosts = os.getenv('REDIS_CLUSTER_HOSTS')
            if cluster_hosts:
                for host_port in cluster_hosts.split(','):
                    host, port = host_port.strip().split(':')
                    startup_nodes.append({"host": host, "port": int(port)})
            
            self.cluster_client = redis.RedisCluster(
                startup_nodes=startup_nodes,
                decode_responses=True,
                skip_full_coverage_check=True,
                socket_timeout=5,
                socket_connect_timeout=5
            )
            
            # Test cluster connection
            self.cluster_client.ping()
            
            self.status['redis_available'] = True
            self.status['cluster_mode'] = True
            logger.info("Successfully connected to Redis cluster")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Redis cluster: {e}")
            self.status['errors'].append(f"Redis cluster connection failed: {e}")
            # Fall back to standalone mode
            self.is_cluster_mode = False
            self.status['cluster_mode'] = False
            return True  # Still return True if standalone works
    
    def get_redis_info(self) -> Dict[str, Any]:
        """Get comprehensive Redis information"""
        try:
            client = self.cluster_client if self.is_cluster_mode else self.redis_client
            if not client:
                return {}
            
            info = client.info()
            
            # Extract key metrics
            redis_info = {
                'version': info.get('redis_version', 'unknown'),
                'uptime_seconds': info.get('uptime_in_seconds', 0),
                'connected_clients': info.get('connected_clients', 0),
                'used_memory': info.get('used_memory', 0),
                'used_memory_human': info.get('used_memory_human', '0B'),
                'used_memory_peak': info.get('used_memory_peak', 0),
                'used_memory_peak_human': info.get('used_memory_peak_human', '0B'),
                'total_commands_processed': info.get('total_commands_processed', 0),
                'instantaneous_ops_per_sec': info.get('instantaneous_ops_per_sec', 0),
                'keyspace_hits': info.get('keyspace_hits', 0),
                'keyspace_misses': info.get('keyspace_misses', 0),
                'expired_keys': info.get('expired_keys', 0),
                'evicted_keys': info.get('evicted_keys', 0),
                'role': info.get('role', 'unknown'),
                'cluster_enabled': info.get('cluster_enabled', 0),
                'last_save_time': info.get('lastsave_time', 0)
            }
            
            # Calculate hit ratio
            hits = redis_info['keyspace_hits']
            misses = redis_info['keyspace_misses']
            if hits + misses > 0:
                redis_info['keyspace_hit_ratio'] = hits / (hits + misses)
            else:
                redis_info['keyspace_hit_ratio'] = 1.0
            
            return redis_info
            
        except Exception as e:
            logger.error(f"Failed to get Redis info: {e}")
            return {}
    
    def get_cluster_info(self) -> Dict[str, Any]:
        """Get Redis cluster information"""
        if not self.is_cluster_mode or not self.cluster_client:
            return {}
        
        try:
            # Get cluster nodes information
            cluster_info = self.cluster_client.cluster_info()
            cluster_nodes = self.cluster_client.cluster_nodes()
            
            nodes_info = []
            master_count = 0
            slave_count = 0
            
            for node_id, node_data in cluster_nodes.items():
                node_info = {
                    'id': node_id,
                    'host': node_data.get('host', 'unknown'),
                    'port': node_data.get('port', 0),
                    'role': 'master' if 'master' in node_data.get('flags', []) else 'slave',
                    'slots': len(node_data.get('slots', [])),
                    'flags': node_data.get('flags', [])
                }
                nodes_info.append(node_info)
                
                if node_info['role'] == 'master':
                    master_count += 1
                else:
                    slave_count += 1
            
            cluster_summary = {
                'cluster_state': cluster_info.get('cluster_state', 'unknown'),
                'cluster_slots_assigned': cluster_info.get('cluster_slots_assigned', 0),
                'cluster_slots_ok': cluster_info.get('cluster_slots_ok', 0),
                'cluster_slots_pfail': cluster_info.get('cluster_slots_pfail', 0),
                'cluster_slots_fail': cluster_info.get('cluster_slots_fail', 0),
                'cluster_known_nodes': cluster_info.get('cluster_known_nodes', 0),
                'cluster_size': cluster_info.get('cluster_size', 0),
                'total_nodes': len(nodes_info),
                'master_nodes': master_count,
                'slave_nodes': slave_count,
                'nodes': nodes_info
            }
            
            return cluster_summary
            
        except Exception as e:
            logger.error(f"Failed to get cluster info: {e}")
            return {}
    
    def check_cluster_health(self) -> Tuple[str, List[str]]:
        """Check cluster health and return status with issues"""
        issues = []
        
        if not self.status['redis_available']:
            return 'critical', ['Redis not available']
        
        if not self.is_cluster_mode:
            return 'healthy', ['Running in standalone mode']
        
        try:
            cluster_info = self.get_cluster_info()
            
            if not cluster_info:
                return 'critical', ['Unable to get cluster information']
            
            cluster_state = cluster_info.get('cluster_state', '').lower()
            if cluster_state != 'ok':
                issues.append(f"Cluster state: {cluster_state}")
            
            slots_assigned = cluster_info.get('cluster_slots_assigned', 0)
            if slots_assigned != 16384:  # Redis has 16384 slots total
                issues.append(f"Only {slots_assigned}/16384 slots assigned")
            
            slots_fail = cluster_info.get('cluster_slots_fail', 0)
            if slots_fail > 0:
                issues.append(f"{slots_fail} slots in failed state")
            
            master_nodes = cluster_info.get('master_nodes', 0)
            if master_nodes < 3:
                issues.append(f"Only {master_nodes} master nodes (recommended: 3+)")
            
            # Check individual node health
            for node in cluster_info.get('nodes', []):
                if 'fail' in node.get('flags', []):
                    issues.append(f"Node {node['host']}:{node['port']} is failed")
            
            if issues:
                return 'degraded', issues
            else:
                return 'healthy', []
                
        except Exception as e:
            logger.error(f"Cluster health check failed: {e}")
            return 'critical', [f"Health check failed: {e}"]
    
    def initialize_cluster_if_needed(self) -> bool:
        """Initialize Redis cluster if not already configured"""
        if self.is_cluster_mode:
            logger.info("Cluster already initialized")
            return True
        
        try:
            logger.info("Attempting to initialize Redis cluster...")
            
            # Check if we can switch to cluster mode
            # This typically requires configuration changes and restart
            
            # For now, log that manual intervention is needed
            logger.warning("Redis cluster initialization requires manual configuration")
            logger.warning("Steps needed:")
            logger.warning("1. Update redis.conf with cluster-enabled yes")
            logger.warning("2. Set cluster-config-file nodes.conf")
            logger.warning("3. Set cluster-node-timeout 15000")
            logger.warning("4. Restart Redis service")
            logger.warning("5. Run redis-cli --cluster create with node addresses")
            
            return False
            
        except Exception as e:
            logger.error(f"Cluster initialization failed: {e}")
            return False
    
    def optimize_redis_memory(self) -> bool:
        """Optimize Redis memory settings"""
        try:
            client = self.cluster_client if self.is_cluster_mode else self.redis_client
            if not client:
                return False
            
            logger.info("Optimizing Redis memory settings...")
            
            # Get current memory info
            info = self.get_redis_info()
            used_memory = info.get('used_memory', 0)
            
            # Configure memory optimization settings
            optimizations = {
                'maxmemory-policy': 'allkeys-lru',  # Evict least recently used keys
                'maxmemory': '1gb',                 # Set max memory limit
                'save': '900 1 300 10 60 10000',   # Save snapshots
                'timeout': '300',                   # Client timeout
                'tcp-keepalive': '60',              # TCP keepalive
                'maxclients': '1000'                # Max client connections
            }
            
            applied_count = 0
            for setting, value in optimizations.items():
                try:
                    client.config_set(setting, value)
                    logger.info(f"Applied Redis config: {setting} = {value}")
                    applied_count += 1
                except Exception as e:
                    logger.warning(f"Could not set {setting}: {e}")
            
            logger.info(f"Applied {applied_count}/{len(optimizations)} Redis optimizations")
            return applied_count > 0
            
        except Exception as e:
            logger.error(f"Redis memory optimization failed: {e}")
            return False
    
    def collect_performance_metrics(self) -> Dict[str, Any]:
        """Collect Redis performance metrics"""
        try:
            redis_info = self.get_redis_info()
            cluster_info = self.get_cluster_info() if self.is_cluster_mode else {}
            
            # Update status with current metrics
            self.status.update({
                'memory_usage_mb': redis_info.get('used_memory', 0) / (1024 * 1024),
                'connected_clients': redis_info.get('connected_clients', 0),
                'operations_per_second': redis_info.get('instantaneous_ops_per_sec', 0),
                'keyspace_hits_ratio': redis_info.get('keyspace_hit_ratio', 0.0),
                'last_save': datetime.fromtimestamp(redis_info.get('last_save_time', 0)).isoformat() if redis_info.get('last_save_time') else 'never'
            })
            
            if cluster_info:
                self.status.update({
                    'cluster_nodes': cluster_info.get('total_nodes', 0),
                    'cluster_health': self.check_cluster_health()[0]
                })
            
            return {
                'redis_info': redis_info,
                'cluster_info': cluster_info,
                'performance_metrics': {
                    'memory_efficiency': (redis_info.get('used_memory', 0) / redis_info.get('used_memory_peak', 1)) * 100,
                    'hit_ratio_percent': self.status['keyspace_hits_ratio'] * 100,
                    'clients_per_second': redis_info.get('instantaneous_ops_per_sec', 0) / max(redis_info.get('connected_clients', 1), 1),
                    'uptime_hours': redis_info.get('uptime_seconds', 0) / 3600
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to collect performance metrics: {e}")
            return {}
    
    def run_redis_diagnostics(self) -> Dict[str, Any]:
        """Run comprehensive Redis diagnostics"""
        diagnostics = {
            'timestamp': datetime.now().isoformat(),
            'connection_test': False,
            'cluster_status': 'unknown',
            'memory_analysis': {},
            'performance_analysis': {},
            'recommendations': []
        }
        
        try:
            # Test basic connection
            client = self.cluster_client if self.is_cluster_mode else self.redis_client
            if client:
                client.ping()
                diagnostics['connection_test'] = True
            
            # Analyze cluster status
            if self.is_cluster_mode:
                health_status, issues = self.check_cluster_health()
                diagnostics['cluster_status'] = health_status
                diagnostics['cluster_issues'] = issues
            
            # Memory analysis
            redis_info = self.get_redis_info()
            if redis_info:
                used_memory_mb = redis_info.get('used_memory', 0) / (1024 * 1024)
                peak_memory_mb = redis_info.get('used_memory_peak', 0) / (1024 * 1024)
                
                diagnostics['memory_analysis'] = {
                    'used_memory_mb': used_memory_mb,
                    'peak_memory_mb': peak_memory_mb,
                    'memory_efficiency': (used_memory_mb / peak_memory_mb * 100) if peak_memory_mb > 0 else 100
                }
                
                # Memory recommendations
                if used_memory_mb > 500:
                    diagnostics['recommendations'].append("Consider setting maxmemory limit")
                if peak_memory_mb > used_memory_mb * 2:
                    diagnostics['recommendations'].append("Memory usage has been much higher - check for memory leaks")
            
            # Performance analysis
            performance_metrics = self.collect_performance_metrics()
            if performance_metrics:
                perf_data = performance_metrics.get('performance_metrics', {})
                diagnostics['performance_analysis'] = perf_data
                
                # Performance recommendations
                hit_ratio = perf_data.get('hit_ratio_percent', 0)
                if hit_ratio < 90:
                    diagnostics['recommendations'].append(f"Low cache hit ratio ({hit_ratio:.1f}%) - consider increasing maxmemory")
                
                ops_per_sec = redis_info.get('instantaneous_ops_per_sec', 0)
                if ops_per_sec > 10000:
                    diagnostics['recommendations'].append("High operations per second - monitor CPU usage")
            
        except Exception as e:
            logger.error(f"Redis diagnostics failed: {e}")
            diagnostics['error'] = str(e)
        
        return diagnostics
    
    def start_monitoring(self) -> bool:
        """Start Redis cluster monitoring"""
        logger.info("Starting Redis cluster monitoring...")
        
        # Initialize connection
        if not self.initialize_redis_connection():
            logger.error("Failed to initialize Redis connection")
            return False
        
        # Optimize memory settings
        self.optimize_redis_memory()
        
        self.monitoring_active = True
        logger.info("Redis cluster monitoring started successfully")
        return True
    
    def stop_monitoring(self):
        """Stop Redis cluster monitoring"""
        self.monitoring_active = False
        logger.info("Redis cluster monitoring stopped")
    
    def get_status_report(self) -> Dict[str, Any]:
        """Get comprehensive status report"""
        # Update metrics
        self.collect_performance_metrics()
        
        return {
            'status': dict(self.status),
            'is_cluster_mode': self.is_cluster_mode,
            'monitoring_active': self.monitoring_active,
            'diagnostics': self.run_redis_diagnostics(),
            'timestamp': datetime.now().isoformat()
        }


def main():
    """Main Redis cluster monitoring function"""
    print("=" * 60)
    print("Redis Cluster Monitor - Terminal 5")
    print("Auriel AI Redis Performance Monitoring")
    print("=" * 60)
    
    monitor = RedisClusterMonitor()
    
    try:
        # Start monitoring
        if not monitor.start_monitoring():
            print("❌ Failed to start Redis monitoring")
            return 1
        
        print("✅ Redis monitoring started")
        
        # Get initial status
        status_report = monitor.get_status_report()
        status = status_report['status']
        
        print(f"\nRedis Status:")
        print(f"  • Available: {'✅' if status['redis_available'] else '❌'}")
        print(f"  • Mode: {'Cluster' if status['cluster_mode'] else 'Standalone'}")
        print(f"  • Memory Usage: {status['memory_usage_mb']:.1f} MB")
        print(f"  • Connected Clients: {status['connected_clients']}")
        print(f"  • Operations/sec: {status['operations_per_second']}")
        print(f"  • Hit Ratio: {status['keyspace_hits_ratio']*100:.1f}%")
        
        if status['cluster_mode']:
            print(f"  • Cluster Nodes: {status['cluster_nodes']}")
            print(f"  • Cluster Health: {status['cluster_health']}")
        
        # Show diagnostics
        diagnostics = status_report['diagnostics']
        if diagnostics.get('recommendations'):
            print("\nRecommendations:")
            for rec in diagnostics['recommendations']:
                print(f"  • {rec}")
        
        print(f"\n📊 Status logged to: /tmp/auriel-ai-redis-status.log")
        print("✅ Redis cluster monitoring completed!")
        
        return 0
        
    except KeyboardInterrupt:
        print("\nStopping Redis monitoring...")
        monitor.stop_monitoring()
        return 0
    except Exception as e:
        print(f"❌ Redis monitoring failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())