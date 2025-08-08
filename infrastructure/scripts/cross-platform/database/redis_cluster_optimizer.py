#!/usr/bin/env python3
"""
Auriel AI Redis Cluster Performance Optimizer
Optimizes Redis clusters for 52 AI systems and real-time video processing
"""

import redis
import json
import time
import logging
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta

@dataclass
class RedisClusterConfig:
    """Redis cluster configuration for different workloads"""
    name: str
    host: str
    port: int
    password: str
    max_memory: str
    eviction_policy: str
    databases: int = 16
    timeout: int = 5

class RedisClusterOptimizer:
    """Optimizes Redis clusters for AI workload performance"""
    
    def __init__(self):
        self.logger = self._setup_logging()
        self.clusters = {
            'video': RedisClusterConfig(
                name='redis-video-master',
                host='localhost',
                port=6380,
                password='AurielRedis2024',
                max_memory='8gb',
                eviction_policy='allkeys-lru'
            ),
            'ai': RedisClusterConfig(
                name='redis-ai-master',
                host='localhost', 
                port=6381,
                password='AurielRedis2024',
                max_memory='6gb',
                eviction_policy='allkeys-lru'
            ),
            'session': RedisClusterConfig(
                name='redis-session-master',
                host='localhost',
                port=6382,
                password='AurielRedis2024',
                max_memory='2gb',
                eviction_policy='allkeys-lru'
            )
        }
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)
    
    def connect_to_cluster(self, cluster_name: str) -> redis.Redis:
        """Connect to a specific Redis cluster"""
        config = self.clusters[cluster_name]
        try:
            client = redis.Redis(
                host=config.host,
                port=config.port,
                password=config.password,
                decode_responses=True,
                socket_timeout=config.timeout,
                retry_on_timeout=True
            )
            # Test connection
            client.ping()
            self.logger.info(f"Connected to {config.name} successfully")
            return client
        except Exception as e:
            self.logger.error(f"Failed to connect to {config.name}: {e}")
            raise
    
    def analyze_cluster_performance(self, cluster_name: str) -> Dict[str, Any]:
        """Analyze Redis cluster performance metrics"""
        client = self.connect_to_cluster(cluster_name)
        
        try:
            info = client.info()
            memory_info = client.info('memory')
            stats_info = client.info('stats')
            
            performance_metrics = {
                'cluster_name': cluster_name,
                'timestamp': datetime.now().isoformat(),
                'memory': {
                    'used_memory': memory_info.get('used_memory', 0),
                    'used_memory_human': memory_info.get('used_memory_human', '0B'),
                    'used_memory_peak': memory_info.get('used_memory_peak', 0),
                    'used_memory_peak_human': memory_info.get('used_memory_peak_human', '0B'),
                    'maxmemory': memory_info.get('maxmemory', 0),
                    'maxmemory_human': memory_info.get('maxmemory_human', '0B'),
                    'memory_fragmentation_ratio': memory_info.get('mem_fragmentation_ratio', 0),
                    'evicted_keys': memory_info.get('evicted_keys', 0)
                },
                'performance': {
                    'connected_clients': info.get('connected_clients', 0),
                    'total_commands_processed': stats_info.get('total_commands_processed', 0),
                    'instantaneous_ops_per_sec': stats_info.get('instantaneous_ops_per_sec', 0),
                    'hit_rate': self._calculate_hit_rate(stats_info),
                    'keyspace_hits': stats_info.get('keyspace_hits', 0),
                    'keyspace_misses': stats_info.get('keyspace_misses', 0)
                },
                'database_info': self._get_database_info(client)
            }
            
            return performance_metrics
            
        except Exception as e:
            self.logger.error(f"Error analyzing {cluster_name}: {e}")
            return {}
    
    def _calculate_hit_rate(self, stats_info: Dict) -> float:
        """Calculate cache hit rate percentage"""
        hits = stats_info.get('keyspace_hits', 0)
        misses = stats_info.get('keyspace_misses', 0)
        total = hits + misses
        return (hits / total * 100) if total > 0 else 0.0
    
    def _get_database_info(self, client: redis.Redis) -> Dict[str, Any]:
        """Get database-specific information"""
        try:
            info = client.info('keyspace')
            databases = {}
            for key, value in info.items():
                if key.startswith('db'):
                    db_num = key[2:]  # Remove 'db' prefix
                    # Parse the value string like "keys=1000,expires=100,avg_ttl=3600"
                    db_stats = {}
                    for stat in value.split(','):
                        stat_key, stat_value = stat.split('=')
                        db_stats[stat_key] = int(stat_value)
                    databases[db_num] = db_stats
            return databases
        except Exception as e:
            self.logger.warning(f"Could not get database info: {e}")
            return {}
    
    def optimize_cluster_configuration(self, cluster_name: str) -> bool:
        """Apply optimization configurations to Redis cluster"""
        client = self.connect_to_cluster(cluster_name)
        config = self.clusters[cluster_name]
        
        optimizations = {
            'video': {
                # Video processing optimizations
                'timeout': '300',  # 5 minutes for large video operations
                'tcp-keepalive': '60',
                'maxmemory-samples': '10',
                'hash-max-ziplist-entries': '1000',
                'hash-max-ziplist-value': '64000',
                'list-max-ziplist-size': '1000',
                'set-max-intset-entries': '1000',
                'zset-max-ziplist-entries': '1000',
                'stream-node-max-bytes': '8192'
            },
            'ai': {
                # AI model cache optimizations
                'timeout': '180',  # 3 minutes for AI operations
                'tcp-keepalive': '30',
                'maxmemory-samples': '8',
                'hash-max-ziplist-entries': '2000',
                'hash-max-ziplist-value': '128000',
                'list-max-ziplist-size': '2000',
                'set-max-intset-entries': '2000'
            },
            'session': {
                # Session management optimizations
                'timeout': '30',
                'tcp-keepalive': '10',
                'maxmemory-samples': '5',
                'hash-max-ziplist-entries': '500',
                'hash-max-ziplist-value': '32000'
            }
        }
        
        try:
            cluster_optimizations = optimizations.get(cluster_name, {})
            
            for setting, value in cluster_optimizations.items():
                try:
                    client.config_set(setting, value)
                    self.logger.info(f"Set {setting}={value} on {config.name}")
                except Exception as e:
                    self.logger.warning(f"Could not set {setting} on {config.name}: {e}")
            
            # Save configuration to make it persistent
            try:
                client.config_rewrite()
                self.logger.info(f"Configuration saved for {config.name}")
            except Exception as e:
                self.logger.warning(f"Could not save config for {config.name}: {e}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to optimize {config.name}: {e}")
            return False
    
    def setup_ai_cache_warming(self, ai_systems: List[str]) -> bool:
        """Pre-warm AI cache with common AI system configurations"""
        try:
            client = self.connect_to_cluster('ai')
            
            # Cache AI system configurations
            ai_system_configs = {
                'viral_prediction': {'model_version': 'v2.1', 'confidence_threshold': 0.75},
                'face_emotion': {'model_version': 'v1.8', 'detection_threshold': 0.8},
                'object_detection': {'model_version': 'v3.2', 'min_confidence': 0.6},
                'speech_recognition': {'model_version': 'v2.0', 'language': 'en-US'},
                'scene_analysis': {'model_version': 'v1.5', 'complexity_threshold': 0.7}
            }
            
            for system_name in ai_systems[:10]:  # Cache first 10 systems
                config_key = f"ai:config:{system_name}"
                default_config = ai_system_configs.get(system_name, {
                    'model_version': 'v1.0',
                    'confidence_threshold': 0.7
                })
                
                # Set with 1 hour expiration
                client.setex(config_key, 3600, json.dumps(default_config))
                
                # Cache model weights placeholder
                weights_key = f"ai:weights:{system_name}"
                client.setex(weights_key, 7200, f"model_weights_placeholder_{system_name}")
            
            self.logger.info(f"AI cache warmed for {len(ai_systems[:10])} systems")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to warm AI cache: {e}")
            return False
    
    def optimize_video_processing_cache(self) -> bool:
        """Optimize Redis for video processing workloads"""
        try:
            client = self.connect_to_cluster('video')
            
            # Pre-create hash structures for video metadata
            video_pipeline_configs = {
                'processing_queue': {'max_concurrent': 4, 'timeout': 1800},
                'chunk_upload': {'chunk_size': 104857600, 'max_chunks': 100},
                'transcoding': {'output_formats': ['mp4', 'webm'], 'quality_levels': [720, 1080]},
                'thumbnail_generation': {'count': 10, 'width': 320, 'height': 180}
            }
            
            for config_name, config_data in video_pipeline_configs.items():
                config_key = f"video:pipeline:{config_name}"
                client.hset(config_key, mapping=config_data)
                client.expire(config_key, 86400)  # 24 hour expiration
            
            # Setup processing queues
            queue_names = ['pending', 'processing', 'completed', 'failed']
            for queue_name in queue_names:
                queue_key = f"video:queue:{queue_name}"
                client.delete(queue_key)  # Clear existing
                # Initialize empty list
                client.lpush(queue_key, "initialized")
                client.lpop(queue_key)  # Remove the placeholder
            
            self.logger.info("Video processing cache optimized")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to optimize video cache: {e}")
            return False
    
    def monitor_cluster_health(self) -> Dict[str, Any]:
        """Monitor all clusters and return health status"""
        health_report = {
            'timestamp': datetime.now().isoformat(),
            'clusters': {},
            'overall_status': 'healthy'
        }
        
        for cluster_name in self.clusters.keys():
            try:
                metrics = self.analyze_cluster_performance(cluster_name)
                
                # Determine health status
                memory_usage = metrics['memory']['used_memory'] / metrics['memory']['maxmemory'] * 100
                hit_rate = metrics['performance']['hit_rate']
                
                status = 'healthy'
                if memory_usage > 90:
                    status = 'critical'
                elif memory_usage > 80:
                    status = 'warning'
                elif hit_rate < 80:
                    status = 'warning'
                
                health_report['clusters'][cluster_name] = {
                    'status': status,
                    'memory_usage_percent': round(memory_usage, 2),
                    'hit_rate_percent': round(hit_rate, 2),
                    'ops_per_sec': metrics['performance']['instantaneous_ops_per_sec'],
                    'connected_clients': metrics['performance']['connected_clients']
                }
                
                if status in ['critical', 'warning']:
                    health_report['overall_status'] = status
                    
            except Exception as e:
                health_report['clusters'][cluster_name] = {
                    'status': 'error',
                    'error': str(e)
                }
                health_report['overall_status'] = 'error'
        
        return health_report
    
    def generate_optimization_report(self) -> str:
        """Generate comprehensive optimization report"""
        report_lines = [
            "🚀 AURIEL AI REDIS OPTIMIZATION REPORT",
            "=" * 50,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            ""
        ]
        
        # Analyze each cluster
        for cluster_name in self.clusters.keys():
            try:
                metrics = self.analyze_cluster_performance(cluster_name)
                config = self.clusters[cluster_name]
                
                report_lines.extend([
                    f"📊 {config.name.upper()} CLUSTER",
                    "-" * 30,
                    f"Host: {config.host}:{config.port}",
                    f"Memory Used: {metrics['memory']['used_memory_human']} / {metrics['memory']['maxmemory_human']}",
                    f"Memory Peak: {metrics['memory']['used_memory_peak_human']}",
                    f"Fragmentation Ratio: {metrics['memory']['memory_fragmentation_ratio']:.2f}",
                    f"Hit Rate: {metrics['performance']['hit_rate']:.2f}%",
                    f"Operations/sec: {metrics['performance']['instantaneous_ops_per_sec']}",
                    f"Connected Clients: {metrics['performance']['connected_clients']}",
                    ""
                ])
                
                # Add database info if available
                if metrics['database_info']:
                    report_lines.append("Database Statistics:")
                    for db_num, db_stats in metrics['database_info'].items():
                        report_lines.append(f"  DB{db_num}: {db_stats.get('keys', 0)} keys, {db_stats.get('expires', 0)} with TTL")
                    report_lines.append("")
                
            except Exception as e:
                report_lines.extend([
                    f"❌ {cluster_name.upper()} CLUSTER - ERROR",
                    f"Error: {e}",
                    ""
                ])
        
        # Health monitoring summary
        health = self.monitor_cluster_health()
        report_lines.extend([
            "🏥 CLUSTER HEALTH SUMMARY",
            "-" * 30,
            f"Overall Status: {health['overall_status'].upper()}",
            ""
        ])
        
        for cluster_name, cluster_health in health['clusters'].items():
            status_emoji = {
                'healthy': '✅',
                'warning': '⚠️',
                'critical': '🔴',
                'error': '❌'
            }.get(cluster_health['status'], '❓')
            
            report_lines.append(f"{status_emoji} {cluster_name}: {cluster_health['status']}")
            if cluster_health['status'] != 'error':
                report_lines.append(f"   Memory: {cluster_health['memory_usage_percent']}% | Hit Rate: {cluster_health['hit_rate_percent']}%")
        
        report_lines.extend([
            "",
            "🎯 OPTIMIZATION RECOMMENDATIONS:",
            "-" * 35
        ])
        
        # Add recommendations based on health status
        for cluster_name, cluster_health in health['clusters'].items():
            if cluster_health['status'] == 'critical':
                report_lines.append(f"🔴 {cluster_name}: Scale up memory immediately")
            elif cluster_health['status'] == 'warning':
                if cluster_health.get('memory_usage_percent', 0) > 80:
                    report_lines.append(f"⚠️ {cluster_name}: Consider increasing memory allocation")
                if cluster_health.get('hit_rate_percent', 100) < 80:
                    report_lines.append(f"⚠️ {cluster_name}: Review cache eviction policy")
        
        if health['overall_status'] == 'healthy':
            report_lines.append("✅ All clusters are performing optimally")
        
        report_lines.extend([
            "",
            "📈 PERFORMANCE TARGETS FOR 52 AI SYSTEMS:",
            "- Cache hit rate: >95%",
            "- Memory usage: <80%",
            "- Response time: <10ms",
            "- Concurrent connections: <500",
            "",
            "🚀 Redis clusters optimized for production AI workloads!"
        ])
        
        return "\n".join(report_lines)

def main():
    """Main optimization execution"""
    optimizer = RedisClusterOptimizer()
    
    print("🚀 Starting Auriel AI Redis Optimization...")
    
    # Step 1: Analyze current performance
    print("\n📊 Analyzing current performance...")
    for cluster_name in optimizer.clusters.keys():
        try:
            metrics = optimizer.analyze_cluster_performance(cluster_name)
            print(f"✅ {cluster_name} cluster analyzed")
        except Exception as e:
            print(f"❌ Failed to analyze {cluster_name}: {e}")
    
    # Step 2: Apply optimizations
    print("\n⚙️ Applying optimizations...")
    for cluster_name in optimizer.clusters.keys():
        try:
            success = optimizer.optimize_cluster_configuration(cluster_name)
            if success:
                print(f"✅ {cluster_name} cluster optimized")
            else:
                print(f"⚠️ {cluster_name} optimization had issues")
        except Exception as e:
            print(f"❌ Failed to optimize {cluster_name}: {e}")
    
    # Step 3: Setup AI cache warming
    print("\n🤖 Warming AI caches...")
    ai_systems = [f"ai_system_{i}" for i in range(1, 53)]  # 52 AI systems
    try:
        success = optimizer.setup_ai_cache_warming(ai_systems)
        if success:
            print("✅ AI cache warmed successfully")
        else:
            print("⚠️ AI cache warming had issues")
    except Exception as e:
        print(f"❌ Failed to warm AI cache: {e}")
    
    # Step 4: Optimize video processing
    print("\n🎥 Optimizing video processing cache...")
    try:
        success = optimizer.optimize_video_processing_cache()
        if success:
            print("✅ Video processing cache optimized")
        else:
            print("⚠️ Video cache optimization had issues")
    except Exception as e:
        print(f"❌ Failed to optimize video cache: {e}")
    
    # Step 5: Generate final report
    print("\n📋 Generating optimization report...")
    try:
        report = optimizer.generate_optimization_report()
        
        # Save report to file
        report_file = f"redis_optimization_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(report_file, 'w') as f:
            f.write(report)
        
        print(f"✅ Report saved to {report_file}")
        print("\n" + "="*50)
        print(report)
        
    except Exception as e:
        print(f"❌ Failed to generate report: {e}")

if __name__ == "__main__":
    main()