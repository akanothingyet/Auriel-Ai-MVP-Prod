"""
Production Cache Manager - Multi-level intelligent caching system
================================================================

High-performance caching system with Redis cluster, memory tiers,
predictive caching, and auto-scaling capabilities for production workloads.
"""

import asyncio
import logging
import time
import json
import threading
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import hashlib
import redis
from redis.cluster import RedisCluster
import pickle
import zlib
import statistics

logger = logging.getLogger(__name__)


class CacheLevel(Enum):
    """Cache level tiers"""
    L1_MEMORY = "l1_memory"      # Application memory cache
    L2_REDIS = "l2_redis"        # Redis distributed cache
    L3_PERSISTENT = "l3_persistent"  # Persistent storage cache


class CacheStrategy(Enum):
    """Cache replacement strategies"""
    LRU = "lru"                  # Least Recently Used
    LFU = "lfu"                  # Least Frequently Used
    ADAPTIVE = "adaptive"        # ML-based adaptive
    TTL_AWARE = "ttl_aware"     # TTL-aware eviction


@dataclass
class CacheMetrics:
    """Cache performance metrics"""
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    size_bytes: int = 0
    avg_latency_ms: float = 0.0
    hit_ratio: float = 0.0
    memory_pressure: float = 0.0
    predictive_hits: int = 0


@dataclass
class CacheKey:
    """Structured cache key with metadata"""
    namespace: str
    key: str
    cache_level: CacheLevel
    ttl_seconds: int
    priority: int = 1  # 1-10, higher = more important
    compressed: bool = False
    encrypted: bool = False


class ProductionCacheManager:
    """
    Production-grade multi-level cache manager with intelligent
    caching strategies, predictive loading, and auto-scaling.
    """
    
    def __init__(self, 
                 redis_cluster_nodes: List[Dict[str, Any]],
                 l1_max_size_gb: float = 2.0,
                 l2_max_size_gb: float = 8.0,
                 enable_compression: bool = True,
                 enable_predictive_loading: bool = True):
        
        self.l1_max_size_bytes = int(l1_max_size_gb * 1024 * 1024 * 1024)
        self.l2_max_size_bytes = int(l2_max_size_gb * 1024 * 1024 * 1024)
        self.enable_compression = enable_compression
        self.enable_predictive_loading = enable_predictive_loading
        
        # Initialize cache levels
        self._init_l1_cache()
        self._init_l2_redis_cluster(redis_cluster_nodes)
        
        # Cache metrics
        self.metrics = {
            CacheLevel.L1_MEMORY: CacheMetrics(),
            CacheLevel.L2_REDIS: CacheMetrics(),
            CacheLevel.L3_PERSISTENT: CacheMetrics()
        }
        
        # Access patterns for predictive caching
        self.access_patterns = {}
        self.pattern_window = 3600  # 1 hour
        
        # Performance monitoring
        self.latency_samples = []
        self.max_latency_samples = 1000
        
        # Auto-scaling configuration
        self.auto_scale_config = {
            'memory_threshold': 0.85,
            'hit_ratio_threshold': 0.80,
            'latency_threshold_ms': 100,
            'scale_factor': 1.5
        }
        
        # Background tasks
        self.monitoring_active = False
        self.monitoring_thread = None
        
        logger.info("ProductionCacheManager initialized")
    
    def _init_l1_cache(self):
        """Initialize L1 memory cache"""
        self.l1_cache = {}
        self.l1_access_times = {}
        self.l1_access_counts = {}  # For LFU
        self.l1_creation_times = {}
        self.l1_ttl_times = {}
        self.l1_size_bytes = {}
        self.l1_priorities = {}
        
        # Lock for thread safety
        self.l1_lock = threading.RLock()
        
        logger.info(f"L1 cache initialized with {self.l1_max_size_bytes / (1024**3):.1f}GB capacity")
    
    def _init_l2_redis_cluster(self, cluster_nodes: List[Dict[str, Any]]):
        """Initialize L2 Redis cluster"""
        try:
            self.redis_cluster = RedisCluster(
                startup_nodes=cluster_nodes,
                decode_responses=False,
                skip_full_coverage_check=True,
                health_check_interval=30,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
                max_connections=200,
                max_connections_per_node=50
            )
            
            # Test connection
            self.redis_cluster.ping()
            logger.info("Redis cluster connection established")
            
        except Exception as e:
            logger.error(f"Failed to initialize Redis cluster: {e}")
            # Fallback to single Redis instance
            self.redis_cluster = redis.Redis(
                host='localhost',
                port=7001,
                password='AurielRedis2024',
                decode_responses=False,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
                max_connections=50
            )
    
    async def get(self, key: str, namespace: str = "default") -> Optional[Any]:
        """
        Get value from cache with multi-level fallback
        
        Args:
            key: Cache key
            namespace: Cache namespace
            
        Returns:
            Cached value or None if not found
        """
        start_time = time.time()
        
        try:
            # Try L1 cache first
            l1_value = await self._get_from_l1(key, namespace)
            if l1_value is not None:
                self._record_access_pattern(key, namespace, CacheLevel.L1_MEMORY)
                self._update_metrics(CacheLevel.L1_MEMORY, hit=True, latency_ms=(time.time() - start_time) * 1000)
                return l1_value
            
            # Try L2 Redis cache
            l2_value = await self._get_from_l2(key, namespace)
            if l2_value is not None:
                # Promote to L1 if frequently accessed
                if self._should_promote_to_l1(key, namespace):
                    await self._set_to_l1(key, namespace, l2_value, ttl_seconds=3600)
                
                self._record_access_pattern(key, namespace, CacheLevel.L2_REDIS)
                self._update_metrics(CacheLevel.L2_REDIS, hit=True, latency_ms=(time.time() - start_time) * 1000)
                return l2_value
            
            # Cache miss
            self._update_metrics(CacheLevel.L1_MEMORY, hit=False)
            self._update_metrics(CacheLevel.L2_REDIS, hit=False)
            
            # Trigger predictive loading if enabled
            if self.enable_predictive_loading:
                asyncio.create_task(self._predictive_load(key, namespace))
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting cache key {namespace}:{key}: {e}")
            return None
    
    async def set(self, 
                  key: str, 
                  value: Any, 
                  namespace: str = "default",
                  ttl_seconds: int = 3600,
                  cache_level: CacheLevel = CacheLevel.L2_REDIS,
                  priority: int = 1) -> bool:
        """
        Set value in cache with intelligent placement
        
        Args:
            key: Cache key
            value: Value to cache
            namespace: Cache namespace
            ttl_seconds: Time to live in seconds
            cache_level: Preferred cache level
            priority: Cache priority (1-10)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            cache_key = CacheKey(
                namespace=namespace,
                key=key,
                cache_level=cache_level,
                ttl_seconds=ttl_seconds,
                priority=priority
            )
            
            # Compress if enabled and value is large
            processed_value = await self._process_value_for_storage(value)
            
            # Store in requested level
            success = False
            if cache_level == CacheLevel.L1_MEMORY:
                success = await self._set_to_l1(key, namespace, processed_value, ttl_seconds, priority)
            elif cache_level == CacheLevel.L2_REDIS:
                success = await self._set_to_l2(key, namespace, processed_value, ttl_seconds, priority)
                # Also store in L1 for hot data
                if priority >= 5:
                    await self._set_to_l1(key, namespace, processed_value, min(ttl_seconds, 1800), priority)
            
            if success:
                self._record_access_pattern(key, namespace, cache_level)
            
            return success
            
        except Exception as e:
            logger.error(f"Error setting cache key {namespace}:{key}: {e}")
            return False
    
    async def delete(self, key: str, namespace: str = "default") -> bool:
        """Delete key from all cache levels"""
        try:
            l1_deleted = await self._delete_from_l1(key, namespace)
            l2_deleted = await self._delete_from_l2(key, namespace)
            
            return l1_deleted or l2_deleted
            
        except Exception as e:
            logger.error(f"Error deleting cache key {namespace}:{key}: {e}")
            return False
    
    async def _get_from_l1(self, key: str, namespace: str) -> Optional[Any]:
        """Get value from L1 memory cache"""
        try:
            with self.l1_lock:
                cache_key = f"{namespace}:{key}"
                
                if cache_key not in self.l1_cache:
                    return None
                
                # Check TTL
                current_time = time.time()
                if cache_key in self.l1_ttl_times and current_time > self.l1_ttl_times[cache_key]:
                    await self._remove_from_l1(cache_key)
                    return None
                
                # Update access statistics
                self.l1_access_times[cache_key] = current_time
                self.l1_access_counts[cache_key] = self.l1_access_counts.get(cache_key, 0) + 1
                
                return await self._process_value_from_storage(self.l1_cache[cache_key])
                
        except Exception as e:
            logger.error(f"Error getting from L1 cache: {e}")
            return None
    
    async def _set_to_l1(self, key: str, namespace: str, value: Any, ttl_seconds: int, priority: int = 1) -> bool:
        """Set value in L1 memory cache"""
        try:
            with self.l1_lock:
                cache_key = f"{namespace}:{key}"
                
                # Calculate size
                try:
                    import sys
                    size_bytes = sys.getsizeof(value)
                    if isinstance(value, (dict, list)):
                        size_bytes = len(json.dumps(value, default=str).encode('utf-8'))
                except:
                    size_bytes = 1024
                
                # Ensure space
                await self._ensure_l1_space(size_bytes)
                
                # Store value
                current_time = time.time()
                self.l1_cache[cache_key] = value
                self.l1_access_times[cache_key] = current_time
                self.l1_access_counts[cache_key] = 1
                self.l1_creation_times[cache_key] = current_time
                self.l1_ttl_times[cache_key] = current_time + ttl_seconds
                self.l1_size_bytes[cache_key] = size_bytes
                self.l1_priorities[cache_key] = priority
                
                return True
                
        except Exception as e:
            logger.error(f"Error setting to L1 cache: {e}")
            return False
    
    async def _get_from_l2(self, key: str, namespace: str) -> Optional[Any]:
        """Get value from L2 Redis cache"""
        try:
            cache_key = f"{namespace}:{key}"
            
            # Get from Redis with pipeline for efficiency
            pipe = self.redis_cluster.pipeline()
            pipe.get(cache_key)
            pipe.ttl(cache_key)
            results = pipe.execute()
            
            raw_value = results[0]
            ttl = results[1]
            
            if raw_value is None or ttl <= 0:
                return None
            
            # Deserialize value
            value = pickle.loads(raw_value)
            return await self._process_value_from_storage(value)
            
        except Exception as e:
            logger.error(f"Error getting from L2 cache: {e}")
            return None
    
    async def _set_to_l2(self, key: str, namespace: str, value: Any, ttl_seconds: int, priority: int = 1) -> bool:
        """Set value in L2 Redis cache"""
        try:
            cache_key = f"{namespace}:{key}"
            
            # Serialize value
            serialized_value = pickle.dumps(value)
            
            # Set with TTL
            result = self.redis_cluster.setex(cache_key, ttl_seconds, serialized_value)
            
            # Set priority metadata
            priority_key = f"{cache_key}:priority"
            self.redis_cluster.setex(priority_key, ttl_seconds, str(priority))
            
            return bool(result)
            
        except Exception as e:
            logger.error(f"Error setting to L2 cache: {e}")
            return False
    
    async def _delete_from_l1(self, key: str, namespace: str) -> bool:
        """Delete from L1 cache"""
        try:
            with self.l1_lock:
                cache_key = f"{namespace}:{key}"
                return await self._remove_from_l1(cache_key)
                
        except Exception as e:
            logger.error(f"Error deleting from L1 cache: {e}")
            return False
    
    async def _delete_from_l2(self, key: str, namespace: str) -> bool:
        """Delete from L2 cache"""
        try:
            cache_key = f"{namespace}:{key}"
            priority_key = f"{cache_key}:priority"
            
            pipe = self.redis_cluster.pipeline()
            pipe.delete(cache_key)
            pipe.delete(priority_key)
            results = pipe.execute()
            
            return any(results)
            
        except Exception as e:
            logger.error(f"Error deleting from L2 cache: {e}")
            return False
    
    async def _ensure_l1_space(self, required_bytes: int):
        """Ensure sufficient space in L1 cache using adaptive eviction"""
        try:
            current_size = sum(self.l1_size_bytes.values())
            
            if current_size + required_bytes <= self.l1_max_size_bytes:
                return
            
            # Need to evict - use adaptive strategy
            bytes_to_free = (current_size + required_bytes) - self.l1_max_size_bytes
            bytes_to_free = int(bytes_to_free * 1.2)  # Free 20% extra for efficiency
            
            await self._evict_l1_adaptive(bytes_to_free)
            
        except Exception as e:
            logger.error(f"Error ensuring L1 space: {e}")
    
    async def _evict_l1_adaptive(self, bytes_to_free: int):
        """Adaptive eviction based on access patterns and priorities"""
        try:
            if not self.l1_cache:
                return
            
            current_time = time.time()
            
            # Calculate eviction scores for each item
            eviction_candidates = []
            
            for cache_key in list(self.l1_cache.keys()):
                # Skip if recently accessed (within 5 minutes)
                last_access = self.l1_access_times.get(cache_key, 0)
                if current_time - last_access < 300:
                    continue
                
                # Calculate eviction score (lower = more likely to evict)
                priority = self.l1_priorities.get(cache_key, 1)
                access_count = self.l1_access_counts.get(cache_key, 1)
                age = current_time - self.l1_creation_times.get(cache_key, current_time)
                size = self.l1_size_bytes.get(cache_key, 0)
                
                # Score formula: (age / access_frequency) / priority
                # Higher age, lower frequency, lower priority = higher score (more likely to evict)
                access_frequency = access_count / max(age / 3600, 1)  # accesses per hour
                eviction_score = (age / max(access_frequency, 1)) / priority
                
                eviction_candidates.append((cache_key, eviction_score, size))
            
            # Sort by eviction score (highest first)
            eviction_candidates.sort(key=lambda x: x[1], reverse=True)
            
            # Evict items until we've freed enough space
            freed_bytes = 0
            for cache_key, score, size in eviction_candidates:
                if freed_bytes >= bytes_to_free:
                    break
                
                await self._remove_from_l1(cache_key)
                freed_bytes += size
                self.metrics[CacheLevel.L1_MEMORY].evictions += 1
            
            logger.debug(f"Evicted {len(eviction_candidates)} items, freed {freed_bytes} bytes")
            
        except Exception as e:
            logger.error(f"Error in adaptive eviction: {e}")
    
    async def _remove_from_l1(self, cache_key: str) -> bool:
        """Remove key from L1 cache structures"""
        try:
            removed = cache_key in self.l1_cache
            
            self.l1_cache.pop(cache_key, None)
            self.l1_access_times.pop(cache_key, None)
            self.l1_access_counts.pop(cache_key, None)
            self.l1_creation_times.pop(cache_key, None)
            self.l1_ttl_times.pop(cache_key, None)
            self.l1_size_bytes.pop(cache_key, None)
            self.l1_priorities.pop(cache_key, None)
            
            return removed
            
        except Exception as e:
            logger.error(f"Error removing from L1 cache: {e}")
            return False
    
    async def _process_value_for_storage(self, value: Any) -> Any:
        """Process value for storage (compression, encryption, etc.)"""
        try:
            if self.enable_compression and isinstance(value, (dict, list, str)):
                # Compress large values
                serialized = json.dumps(value, default=str).encode('utf-8')
                if len(serialized) > 1024:  # Compress if > 1KB
                    compressed = zlib.compress(serialized)
                    return {'_compressed': True, '_data': compressed}
            
            return value
            
        except Exception as e:
            logger.error(f"Error processing value for storage: {e}")
            return value
    
    async def _process_value_from_storage(self, value: Any) -> Any:
        """Process value from storage (decompression, decryption, etc.)"""
        try:
            if isinstance(value, dict) and value.get('_compressed'):
                # Decompress value
                decompressed = zlib.decompress(value['_data'])
                return json.loads(decompressed.decode('utf-8'))
            
            return value
            
        except Exception as e:
            logger.error(f"Error processing value from storage: {e}")
            return value
    
    def _should_promote_to_l1(self, key: str, namespace: str) -> bool:
        """Determine if item should be promoted to L1 cache"""
        try:
            cache_key = f"{namespace}:{key}"
            pattern_key = f"pattern:{cache_key}"
            
            if pattern_key not in self.access_patterns:
                return False
                
            pattern = self.access_patterns[pattern_key]
            
            # Promote if accessed more than 3 times in the last hour
            recent_accesses = [
                access for access in pattern['accesses']
                if time.time() - access < 3600
            ]
            
            return len(recent_accesses) >= 3
            
        except Exception as e:
            logger.error(f"Error checking promotion criteria: {e}")
            return False
    
    def _record_access_pattern(self, key: str, namespace: str, cache_level: CacheLevel):
        """Record access pattern for predictive caching"""
        try:
            cache_key = f"{namespace}:{key}"
            pattern_key = f"pattern:{cache_key}"
            current_time = time.time()
            
            if pattern_key not in self.access_patterns:
                self.access_patterns[pattern_key] = {
                    'accesses': [],
                    'levels': [],
                    'created': current_time
                }
            
            pattern = self.access_patterns[pattern_key]
            pattern['accesses'].append(current_time)
            pattern['levels'].append(cache_level.value)
            
            # Keep only recent accesses
            cutoff_time = current_time - self.pattern_window
            pattern['accesses'] = [
                access for access in pattern['accesses']
                if access > cutoff_time
            ]
            pattern['levels'] = pattern['levels'][-len(pattern['accesses']):]
            
            # Cleanup old patterns
            if len(self.access_patterns) > 10000:
                old_patterns = [
                    key for key, data in self.access_patterns.items()
                    if current_time - data['created'] > self.pattern_window * 2
                ]
                for old_key in old_patterns[:1000]:  # Remove oldest 1000
                    self.access_patterns.pop(old_key, None)
                    
        except Exception as e:
            logger.error(f"Error recording access pattern: {e}")
    
    async def _predictive_load(self, key: str, namespace: str):
        """Predictive loading based on access patterns"""
        try:
            # This is a placeholder for ML-based predictive loading
            # In production, this would use ML models to predict
            # what data should be pre-loaded based on patterns
            
            cache_key = f"{namespace}:{key}"
            pattern_key = f"pattern:{cache_key}"
            
            if pattern_key in self.access_patterns:
                pattern = self.access_patterns[pattern_key]
                
                # Simple heuristic: if accessed regularly, keep in cache longer
                recent_accesses = len([
                    access for access in pattern['accesses']
                    if time.time() - access < 1800  # 30 minutes
                ])
                
                if recent_accesses >= 2:
                    # Predict this will be accessed again soon
                    self.metrics[CacheLevel.L1_MEMORY].predictive_hits += 1
                    logger.debug(f"Predicted future access for {cache_key}")
                    
        except Exception as e:
            logger.error(f"Error in predictive loading: {e}")
    
    def _update_metrics(self, cache_level: CacheLevel, hit: bool, latency_ms: float = 0):
        """Update cache performance metrics"""
        try:
            metrics = self.metrics[cache_level]
            
            if hit:
                metrics.hits += 1
            else:
                metrics.misses += 1
            
            # Update hit ratio
            total_requests = metrics.hits + metrics.misses
            if total_requests > 0:
                metrics.hit_ratio = metrics.hits / total_requests
            
            # Update latency
            if latency_ms > 0:
                self.latency_samples.append(latency_ms)
                if len(self.latency_samples) > self.max_latency_samples:
                    self.latency_samples = self.latency_samples[-self.max_latency_samples//2:]
                
                metrics.avg_latency_ms = statistics.mean(self.latency_samples)
            
            # Update size metrics for L1
            if cache_level == CacheLevel.L1_MEMORY:
                metrics.size_bytes = sum(self.l1_size_bytes.values())
                metrics.memory_pressure = metrics.size_bytes / self.l1_max_size_bytes
                
        except Exception as e:
            logger.error(f"Error updating metrics: {e}")
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get comprehensive performance statistics"""
        try:
            stats = {
                'timestamp': datetime.now().isoformat(),
                'cache_levels': {},
                'access_patterns': len(self.access_patterns),
                'auto_scaling': self._check_auto_scaling_triggers()
            }
            
            for level, metrics in self.metrics.items():
                stats['cache_levels'][level.value] = {
                    'hits': metrics.hits,
                    'misses': metrics.misses,
                    'hit_ratio': metrics.hit_ratio,
                    'evictions': metrics.evictions,
                    'avg_latency_ms': metrics.avg_latency_ms,
                    'size_mb': metrics.size_bytes / (1024 * 1024),
                    'memory_pressure': getattr(metrics, 'memory_pressure', 0),
                    'predictive_hits': metrics.predictive_hits
                }
            
            # L1 specific stats
            with self.l1_lock:
                stats['l1_details'] = {
                    'entries': len(self.l1_cache),
                    'max_size_mb': self.l1_max_size_bytes / (1024 * 1024),
                    'avg_entry_size_kb': statistics.mean(self.l1_size_bytes.values()) / 1024 if self.l1_size_bytes else 0,
                    'top_priorities': self._get_priority_distribution()
                }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting performance stats: {e}")
            return {}
    
    def _get_priority_distribution(self) -> Dict[int, int]:
        """Get distribution of cache entry priorities"""
        try:
            distribution = {}
            for priority in self.l1_priorities.values():
                distribution[priority] = distribution.get(priority, 0) + 1
            return distribution
            
        except Exception as e:
            return {}
    
    def _check_auto_scaling_triggers(self) -> Dict[str, Any]:
        """Check if auto-scaling should be triggered"""
        try:
            triggers = {
                'memory_pressure_trigger': False,
                'hit_ratio_trigger': False,
                'latency_trigger': False,
                'recommended_action': 'none'
            }
            
            l1_metrics = self.metrics[CacheLevel.L1_MEMORY]
            
            # Check memory pressure
            if l1_metrics.memory_pressure > self.auto_scale_config['memory_threshold']:
                triggers['memory_pressure_trigger'] = True
                triggers['recommended_action'] = 'increase_l1_size'
            
            # Check hit ratio
            if l1_metrics.hit_ratio < self.auto_scale_config['hit_ratio_threshold']:
                triggers['hit_ratio_trigger'] = True
                if triggers['recommended_action'] == 'none':
                    triggers['recommended_action'] = 'optimize_eviction'
            
            # Check latency
            if l1_metrics.avg_latency_ms > self.auto_scale_config['latency_threshold_ms']:
                triggers['latency_trigger'] = True
                if triggers['recommended_action'] == 'none':
                    triggers['recommended_action'] = 'add_cache_nodes'
            
            return triggers
            
        except Exception as e:
            logger.error(f"Error checking auto-scaling triggers: {e}")
            return {}
    
    async def optimize_cache_performance(self):
        """Optimize cache performance based on current metrics"""
        try:
            logger.info("Starting cache performance optimization")
            
            # Analyze access patterns
            hot_keys = await self._identify_hot_keys()
            cold_keys = await self._identify_cold_keys()
            
            # Promote hot keys to L1
            for key_info in hot_keys[:100]:  # Top 100 hot keys
                namespace, key = key_info['namespace'], key_info['key']
                if f"{namespace}:{key}" not in self.l1_cache:
                    value = await self._get_from_l2(key, namespace)
                    if value is not None:
                        await self._set_to_l1(key, namespace, value, 3600, priority=8)
            
            # Remove cold keys from L1
            with self.l1_lock:
                for key_info in cold_keys:
                    cache_key = f"{key_info['namespace']}:{key_info['key']}"
                    if cache_key in self.l1_cache:
                        await self._remove_from_l1(cache_key)
            
            # Optimize TTL values based on access patterns
            await self._optimize_ttl_values()
            
            logger.info("Cache performance optimization completed")
            
        except Exception as e:
            logger.error(f"Error optimizing cache performance: {e}")
    
    async def _identify_hot_keys(self) -> List[Dict[str, Any]]:
        """Identify frequently accessed keys"""
        try:
            hot_keys = []
            current_time = time.time()
            
            for pattern_key, data in self.access_patterns.items():
                if not pattern_key.startswith('pattern:'):
                    continue
                
                cache_key = pattern_key[8:]  # Remove 'pattern:' prefix
                
                # Count recent accesses
                recent_accesses = [
                    access for access in data['accesses']
                    if current_time - access < 1800  # 30 minutes
                ]
                
                if len(recent_accesses) >= 5:  # 5+ accesses in 30 minutes
                    namespace, key = cache_key.split(':', 1)
                    hot_keys.append({
                        'namespace': namespace,
                        'key': key,
                        'access_count': len(recent_accesses),
                        'cache_key': cache_key
                    })
            
            # Sort by access count
            hot_keys.sort(key=lambda x: x['access_count'], reverse=True)
            return hot_keys
            
        except Exception as e:
            logger.error(f"Error identifying hot keys: {e}")
            return []
    
    async def _identify_cold_keys(self) -> List[Dict[str, Any]]:
        """Identify rarely accessed keys"""
        try:
            cold_keys = []
            current_time = time.time()
            
            with self.l1_lock:
                for cache_key in self.l1_cache.keys():
                    last_access = self.l1_access_times.get(cache_key, 0)
                    
                    # Consider cold if not accessed in 2 hours
                    if current_time - last_access > 7200:
                        namespace, key = cache_key.split(':', 1)
                        cold_keys.append({
                            'namespace': namespace,
                            'key': key,
                            'last_access': last_access,
                            'cache_key': cache_key
                        })
            
            return cold_keys
            
        except Exception as e:
            logger.error(f"Error identifying cold keys: {e}")
            return []
    
    async def _optimize_ttl_values(self):
        """Optimize TTL values based on access patterns"""
        try:
            # This would implement ML-based TTL optimization
            # For now, use simple heuristics
            
            current_time = time.time()
            
            for pattern_key, data in self.access_patterns.items():
                if not pattern_key.startswith('pattern:'):
                    continue
                
                cache_key = pattern_key[8:]
                
                # Calculate access frequency
                recent_accesses = [
                    access for access in data['accesses']
                    if current_time - access < 3600  # 1 hour
                ]
                
                if len(recent_accesses) > 0:
                    # Adjust TTL based on frequency
                    access_frequency = len(recent_accesses)  # accesses per hour
                    
                    if access_frequency >= 10:
                        # Very frequent - extend TTL
                        optimal_ttl = 7200  # 2 hours
                    elif access_frequency >= 5:
                        # Frequent - normal TTL
                        optimal_ttl = 3600  # 1 hour
                    else:
                        # Infrequent - reduce TTL
                        optimal_ttl = 1800  # 30 minutes
                    
                    # Update TTL if key is in L1
                    if cache_key in self.l1_ttl_times:
                        self.l1_ttl_times[cache_key] = current_time + optimal_ttl
                        
        except Exception as e:
            logger.error(f"Error optimizing TTL values: {e}")
    
    def start_monitoring(self):
        """Start background performance monitoring"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True
        )
        self.monitoring_thread.start()
        
        logger.info("Cache performance monitoring started")
    
    def stop_monitoring(self):
        """Stop background monitoring"""
        self.monitoring_active = False
        
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        
        logger.info("Cache performance monitoring stopped")
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        while self.monitoring_active:
            try:
                # Update metrics
                self._update_size_metrics()
                
                # Check for optimization opportunities
                if self._should_trigger_optimization():
                    asyncio.run(self.optimize_cache_performance())
                
                # Sleep for 30 seconds
                time.sleep(30)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(30)
    
    def _update_size_metrics(self):
        """Update size-related metrics"""
        try:
            with self.l1_lock:
                l1_metrics = self.metrics[CacheLevel.L1_MEMORY]
                l1_metrics.size_bytes = sum(self.l1_size_bytes.values())
                l1_metrics.memory_pressure = l1_metrics.size_bytes / self.l1_max_size_bytes
                
        except Exception as e:
            logger.error(f"Error updating size metrics: {e}")
    
    def _should_trigger_optimization(self) -> bool:
        """Check if optimization should be triggered"""
        try:
            l1_metrics = self.metrics[CacheLevel.L1_MEMORY]
            
            # Trigger if memory pressure is high or hit ratio is low
            return (l1_metrics.memory_pressure > 0.8 or 
                   l1_metrics.hit_ratio < 0.75)
                   
        except Exception as e:
            logger.error(f"Error checking optimization trigger: {e}")
            return False
    
    async def cleanup(self):
        """Cleanup cache resources"""
        try:
            self.stop_monitoring()
            
            with self.l1_lock:
                self.l1_cache.clear()
                self.l1_access_times.clear()
                self.l1_access_counts.clear()
                self.l1_creation_times.clear()
                self.l1_ttl_times.clear()
                self.l1_size_bytes.clear()
                self.l1_priorities.clear()
            
            self.access_patterns.clear()
            
            logger.info("ProductionCacheManager cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cache cleanup: {e}")


# Global cache manager instance
_cache_manager = None


def get_cache_manager() -> ProductionCacheManager:
    """Get global cache manager instance"""
    global _cache_manager
    
    if _cache_manager is None:
        # Default Redis cluster configuration
        redis_nodes = [
            {'host': 'localhost', 'port': 7001},
            {'host': 'localhost', 'port': 7002},
            {'host': 'localhost', 'port': 7003}
        ]
        
        _cache_manager = ProductionCacheManager(
            redis_cluster_nodes=redis_nodes,
            l1_max_size_gb=2.0,
            l2_max_size_gb=8.0,
            enable_compression=True,
            enable_predictive_loading=True
        )
        
        _cache_manager.start_monitoring()
    
    return _cache_manager