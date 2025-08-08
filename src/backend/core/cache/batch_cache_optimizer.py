"""
Batch Cache Optimizer for Redis
===============================

Enhanced Redis caching system optimized for concurrent batch video processing
with intelligent cache management, performance optimization, and monitoring.
"""

import asyncio
import json
import logging
import time
import hashlib
import gzip
import pickle
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import redis
import redis.asyncio as aioredis
from redis.connection import ConnectionPool
import yaml
import msgpack
from collections import defaultdict, deque
import threading

from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AISystemType


logger = logging.getLogger(__name__)


class CacheStrategy(Enum):
    """Cache strategies for different data types."""
    WRITE_THROUGH = "write_through"
    WRITE_BEHIND = "write_behind"
    CACHE_ASIDE = "cache_aside"
    READ_THROUGH = "read_through"


class CachePriority(Enum):
    """Cache priority levels for batch processing."""
    CRITICAL = "critical"     # Batch status, job control
    HIGH = "high"            # Video metadata, progress
    MEDIUM = "medium"        # AI analysis results
    LOW = "low"              # Temporary data, metrics


@dataclass
class CacheMetrics:
    """Cache performance metrics."""
    hit_count: int = 0
    miss_count: int = 0
    eviction_count: int = 0
    operation_count: int = 0
    total_latency: float = 0.0
    memory_usage: int = 0
    connection_count: int = 0
    
    @property
    def hit_rate(self) -> float:
        total = self.hit_count + self.miss_count
        return self.hit_count / total if total > 0 else 0.0
    
    @property
    def average_latency(self) -> float:
        return self.total_latency / self.operation_count if self.operation_count > 0 else 0.0


class BatchCacheOptimizer:
    """
    Advanced Redis caching system for batch video processing.
    
    Features:
    - Multiple caching strategies (write-through, write-behind, cache-aside, read-through)
    - Intelligent cache warming and eviction
    - Performance optimization with pipelining and compression
    - Real-time monitoring and metrics
    - Batch-aware cache partitioning
    - Automatic cache invalidation
    """
    
    def __init__(self, config_path: Optional[str] = None):
        # Load configuration
        if config_path:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        # Initialize Redis connections
        self.redis_client = None
        self.async_redis_client = None
        self.connection_pool = None
        self._initialize_redis()
        
        # Cache management
        self.cache_strategies = self._initialize_strategies()
        self.cache_keys = self.config['cache']
        self.compression_enabled = self.config['optimization']['compression']['enabled']
        self.compression_threshold = self.config['optimization']['compression']['threshold']
        
        # Performance monitoring
        self.metrics = CacheMetrics()
        self.performance_history = deque(maxlen=1000)
        self.operation_times = defaultdict(deque)
        
        # Background tasks
        self.background_tasks = []
        self.monitoring_active = False
        self.cache_warming_active = False
        
        # Batch processing optimization
        self.batch_buffers = defaultdict(list)  # For write-behind operations
        self.invalidation_queue = asyncio.Queue()
        self.write_behind_lock = asyncio.Lock()
        
        # Start background services
        self._start_background_services()
        
        logger.info("Batch Cache Optimizer initialized with Redis caching")
    
    def _get_default_config(self) -> Dict:
        """Get default configuration if no config file provided."""
        return {
            'redis': {
                'host': 'localhost',
                'port': 6379,
                'db': 0,
                'connection_pool': {'max_connections': 50}
            },
            'cache': {
                'video_processing': {'ttl': 3600, 'prefix': 'batch:video:'},
                'batch_jobs': {'ttl': 7200, 'prefix': 'batch:job:'},
                'ai_systems': {'ttl': 1800, 'prefix': 'ai:system:'},
                'resources': {'ttl': 300, 'prefix': 'resource:'}
            },
            'optimization': {
                'compression': {'enabled': True, 'threshold': 1024},
                'pipelining': {'enabled': True, 'pipeline_size': 100}
            },
            'strategies': {
                'write_through': {'enabled': True},
                'write_behind': {'enabled': True, 'batch_size': 100, 'flush_interval': 30},
                'cache_aside': {'enabled': True},
                'read_through': {'enabled': True}
            }
        }
    
    def _initialize_redis(self):
        """Initialize Redis connections with optimization settings."""
        redis_config = self.config['redis']
        
        # Create connection pool
        pool_config = redis_config.get('connection_pool', {})
        self.connection_pool = ConnectionPool(
            host=redis_config['host'],
            port=redis_config['port'],
            db=redis_config['db'],
            max_connections=pool_config.get('max_connections', 50),
            retry_on_timeout=pool_config.get('retry_on_timeout', True),
            socket_keepalive=pool_config.get('socket_keepalive', True),
            socket_connect_timeout=pool_config.get('socket_connect_timeout', 5),
            socket_timeout=pool_config.get('socket_timeout', 5)
        )
        
        # Synchronous client
        self.redis_client = redis.Redis(connection_pool=self.connection_pool)
        
        # Asynchronous client
        self.async_redis_client = aioredis.Redis(
            host=redis_config['host'],
            port=redis_config['port'],
            db=redis_config['db']
        )
        
        # Test connection
        try:
            self.redis_client.ping()
            logger.info("Redis connection established successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    def _initialize_strategies(self) -> Dict[CacheStrategy, bool]:
        """Initialize caching strategies based on configuration."""
        strategies = {}
        strategy_config = self.config.get('strategies', {})
        
        for strategy in CacheStrategy:
            config_key = strategy.value
            strategies[strategy] = strategy_config.get(config_key, {}).get('enabled', True)
        
        return strategies
    
    def _start_background_services(self):
        """Start background monitoring and maintenance services."""
        if not self.monitoring_active:
            self.monitoring_active = True
            
            # Start monitoring thread
            monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
            monitor_thread.start()
            
            # Start write-behind flushing
            flush_thread = threading.Thread(target=self._write_behind_flush_loop, daemon=True)
            flush_thread.start()
            
            # Start cache warming if enabled
            if self.config.get('warming', {}).get('enabled', False):
                warm_thread = threading.Thread(target=self._cache_warming_loop, daemon=True)
                warm_thread.start()
            
            logger.info("Background cache services started")
    
    def _monitoring_loop(self):
        """Background monitoring loop for cache performance."""
        while self.monitoring_active:
            try:
                self._collect_metrics()
                self._check_health()
                time.sleep(30)  # Monitor every 30 seconds
            except Exception as e:
                logger.error(f"Cache monitoring error: {e}")
                time.sleep(30)
    
    def _write_behind_flush_loop(self):
        """Background loop for flushing write-behind cache buffers."""
        while self.monitoring_active:
            try:
                flush_interval = self.config.get('strategies', {}).get('write_behind', {}).get('flush_interval', 30)
                time.sleep(flush_interval)
                asyncio.run(self._flush_write_behind_buffers())
            except Exception as e:
                logger.error(f"Write-behind flush error: {e}")
                time.sleep(30)
    
    def _cache_warming_loop(self):
        """Background loop for cache warming operations."""
        while self.cache_warming_active:
            try:
                await self._warm_critical_caches()
                time.sleep(3600)  # Warm cache every hour
            except Exception as e:
                logger.error(f"Cache warming error: {e}")
                time.sleep(3600)
    
    def _generate_cache_key(self, category: str, key_template: str, **kwargs) -> str:
        """Generate cache key with proper prefixing."""
        cache_config = self.cache_keys.get(category, {})
        prefix = cache_config.get('prefix', f'{category}:')
        
        # Format the key template with provided arguments
        formatted_key = key_template.format(**kwargs)
        
        return f"{prefix}{formatted_key}"
    
    def _serialize_value(self, value: Any) -> bytes:
        """Serialize value with optional compression."""
        try:
            # Use msgpack for better performance
            serialized = msgpack.packb(value)
        except Exception:
            # Fallback to pickle for complex objects
            serialized = pickle.dumps(value)
        
        # Apply compression if enabled and value is large enough
        if (self.compression_enabled and 
            len(serialized) > self.compression_threshold):
            serialized = gzip.compress(serialized)
            # Add compression flag
            serialized = b'compressed:' + serialized
        
        return serialized
    
    def _deserialize_value(self, serialized: bytes) -> Any:
        """Deserialize value with decompression if needed."""
        # Check for compression flag
        if serialized.startswith(b'compressed:'):
            serialized = gzip.decompress(serialized[11:])  # Remove 'compressed:' prefix
        
        try:
            # Try msgpack first
            return msgpack.unpackb(serialized)
        except Exception:
            # Fallback to pickle
            return pickle.loads(serialized)
    
    async def set_batch_status(self, job_id: str, status: Dict[str, Any], 
                              strategy: CacheStrategy = CacheStrategy.WRITE_THROUGH) -> bool:
        """Set batch job status with specified caching strategy."""
        start_time = time.time()
        
        try:
            cache_key = self._generate_cache_key('batch_jobs', 'status:{job_id}', job_id=job_id)
            ttl = self.cache_keys['batch_jobs']['ttl']
            
            if strategy == CacheStrategy.WRITE_THROUGH:
                # Write to cache and database simultaneously
                serialized = self._serialize_value(status)
                await self.async_redis_client.setex(cache_key, ttl, serialized)
                # Also write to database (placeholder - implement based on your database)
                # await self._write_to_database('batch_status', job_id, status)
                
            elif strategy == CacheStrategy.WRITE_BEHIND:
                # Add to buffer for later flushing
                async with self.write_behind_lock:
                    self.batch_buffers['batch_status'].append({
                        'key': cache_key,
                        'value': status,
                        'ttl': ttl,
                        'timestamp': time.time()
                    })
            
            self.metrics.operation_count += 1
            latency = time.time() - start_time
            self.metrics.total_latency += latency
            
            return True
            
        except Exception as e:
            logger.error(f"Error setting batch status: {e}")
            return False
    
    async def get_batch_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get batch job status from cache."""
        start_time = time.time()
        
        try:
            cache_key = self._generate_cache_key('batch_jobs', 'status:{job_id}', job_id=job_id)
            
            # Try to get from cache
            cached_value = await self.async_redis_client.get(cache_key)
            
            if cached_value:
                self.metrics.hit_count += 1
                result = self._deserialize_value(cached_value)
            else:
                self.metrics.miss_count += 1
                # Implement read-through if enabled
                if self.cache_strategies[CacheStrategy.READ_THROUGH]:
                    result = await self._read_through_batch_status(job_id)
                    if result:
                        await self.set_batch_status(job_id, result, CacheStrategy.CACHE_ASIDE)
                else:
                    result = None
            
            latency = time.time() - start_time
            self.metrics.total_latency += latency
            self.metrics.operation_count += 1
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting batch status: {e}")
            return None
    
    async def cache_video_analysis(self, video_id: str, ai_system: AISystemType, 
                                  analysis_results: Dict[str, Any]) -> bool:
        """Cache AI analysis results for a video."""
        try:
            cache_key = self._generate_cache_key(
                'video_processing', 
                'analysis:{video_id}:{ai_system}',
                video_id=video_id,
                ai_system=ai_system.value
            )
            
            ttl = self.cache_keys['video_processing']['ttl']
            serialized = self._serialize_value(analysis_results)
            
            await self.async_redis_client.setex(cache_key, ttl, serialized)
            
            logger.debug(f"Cached analysis results for video {video_id}, system {ai_system.value}")
            return True
            
        except Exception as e:
            logger.error(f"Error caching video analysis: {e}")
            return False
    
    async def get_video_analysis(self, video_id: str, ai_system: AISystemType) -> Optional[Dict[str, Any]]:
        """Get cached AI analysis results for a video."""
        try:
            cache_key = self._generate_cache_key(
                'video_processing',
                'analysis:{video_id}:{ai_system}',
                video_id=video_id,
                ai_system=ai_system.value
            )
            
            cached_value = await self.async_redis_client.get(cache_key)
            
            if cached_value:
                self.metrics.hit_count += 1
                return self._deserialize_value(cached_value)
            else:
                self.metrics.miss_count += 1
                return None
                
        except Exception as e:
            logger.error(f"Error getting video analysis: {e}")
            return None
    
    async def cache_batch_progress(self, job_id: str, progress_data: Dict[str, Any]) -> bool:
        """Cache batch processing progress with write-behind strategy."""
        try:
            # Use write-behind for high-frequency progress updates
            async with self.write_behind_lock:
                self.batch_buffers['progress_updates'].append({
                    'job_id': job_id,
                    'progress': progress_data,
                    'timestamp': time.time()
                })
            
            # Also update in-memory cache for immediate access
            cache_key = self._generate_cache_key('batch_jobs', 'progress:{job_id}', job_id=job_id)
            ttl = self.cache_keys['batch_jobs']['ttl']
            serialized = self._serialize_value(progress_data)
            
            await self.async_redis_client.setex(cache_key, ttl, serialized)
            
            return True
            
        except Exception as e:
            logger.error(f"Error caching batch progress: {e}")
            return False
    
    async def get_video_features(self, video_id: str, feature_type: str) -> Optional[Any]:
        """Get cached video features (frames, audio, etc.)."""
        try:
            cache_key = self._generate_cache_key(
                'video_processing',
                f'{feature_type}:{{video_id}}',
                video_id=video_id
            )
            
            cached_value = await self.async_redis_client.get(cache_key)
            
            if cached_value:
                self.metrics.hit_count += 1
                return self._deserialize_value(cached_value)
            else:
                self.metrics.miss_count += 1
                return None
                
        except Exception as e:
            logger.error(f"Error getting video features: {e}")
            return None
    
    async def cache_resource_allocation(self, allocation_data: Dict[str, Any]) -> bool:
        """Cache resource allocation information."""
        try:
            cache_key = self._generate_cache_key('resources', 'allocation')
            ttl = self.cache_keys['resources']['ttl']
            serialized = self._serialize_value(allocation_data)
            
            await self.async_redis_client.setex(cache_key, ttl, serialized)
            return True
            
        except Exception as e:
            logger.error(f"Error caching resource allocation: {e}")
            return False
    
    async def bulk_cache_operation(self, operations: List[Dict[str, Any]]) -> List[bool]:
        """Perform bulk cache operations using Redis pipeline."""
        if not self.config['optimization']['pipelining']['enabled']:
            # Fallback to individual operations
            results = []
            for op in operations:
                if op['action'] == 'set':
                    result = await self.async_redis_client.setex(op['key'], op['ttl'], op['value'])
                elif op['action'] == 'get':
                    result = await self.async_redis_client.get(op['key'])
                results.append(bool(result))
            return results
        
        try:
            pipeline = self.async_redis_client.pipeline()
            
            for operation in operations:
                if operation['action'] == 'set':
                    pipeline.setex(operation['key'], operation['ttl'], operation['value'])
                elif operation['action'] == 'get':
                    pipeline.get(operation['key'])
                elif operation['action'] == 'delete':
                    pipeline.delete(operation['key'])
            
            results = await pipeline.execute()
            return [bool(result) for result in results]
            
        except Exception as e:
            logger.error(f"Error in bulk cache operation: {e}")
            return [False] * len(operations)
    
    async def invalidate_batch_cache(self, job_id: str):
        """Invalidate all cache entries related to a batch job."""
        try:
            patterns = [
                self._generate_cache_key('batch_jobs', 'status:{job_id}', job_id=job_id),
                self._generate_cache_key('batch_jobs', 'progress:{job_id}', job_id=job_id),
                self._generate_cache_key('batch_jobs', 'results:{job_id}', job_id=job_id),
                self._generate_cache_key('batch_jobs', 'errors:{job_id}', job_id=job_id)
            ]
            
            pipeline = self.async_redis_client.pipeline()
            for pattern in patterns:
                pipeline.delete(pattern)
            
            await pipeline.execute()
            logger.debug(f"Invalidated cache for batch job {job_id}")
            
        except Exception as e:
            logger.error(f"Error invalidating batch cache: {e}")
    
    async def _flush_write_behind_buffers(self):
        """Flush write-behind cache buffers to persistent storage."""
        async with self.write_behind_lock:
            if not self.batch_buffers:
                return
            
            try:
                # Process progress updates
                if 'progress_updates' in self.batch_buffers:
                    progress_buffer = self.batch_buffers['progress_updates']
                    if progress_buffer:
                        # Group by job_id and keep only latest progress
                        latest_progress = {}
                        for update in progress_buffer:
                            job_id = update['job_id']
                            if (job_id not in latest_progress or 
                                update['timestamp'] > latest_progress[job_id]['timestamp']):
                                latest_progress[job_id] = update
                        
                        # Write to database
                        for job_id, update in latest_progress.items():
                            # Implement database write
                            # await self._write_progress_to_database(job_id, update['progress'])
                            pass
                        
                        self.batch_buffers['progress_updates'].clear()
                
                # Process batch status updates
                if 'batch_status' in self.batch_buffers:
                    status_buffer = self.batch_buffers['batch_status']
                    for update in status_buffer:
                        # Write to cache
                        await self.async_redis_client.setex(
                            update['key'], 
                            update['ttl'], 
                            self._serialize_value(update['value'])
                        )
                    
                    self.batch_buffers['batch_status'].clear()
                
                logger.debug("Write-behind buffers flushed successfully")
                
            except Exception as e:
                logger.error(f"Error flushing write-behind buffers: {e}")
    
    async def _warm_critical_caches(self):
        """Warm critical caches with frequently accessed data."""
        try:
            # Warm AI system model information
            for ai_system in AISystemType:
                cache_key = self._generate_cache_key('ai_systems', 'models:{system_type}', 
                                                   system_type=ai_system.value)
                # Check if already cached
                if not await self.async_redis_client.exists(cache_key):
                    # Load model info and cache it
                    # model_info = await self._load_ai_system_models(ai_system)
                    # await self.async_redis_client.setex(cache_key, 3600, self._serialize_value(model_info))
                    pass
            
            logger.debug("Cache warming completed")
            
        except Exception as e:
            logger.error(f"Error warming caches: {e}")
    
    def _collect_metrics(self):
        """Collect cache performance metrics."""
        try:
            info = self.redis_client.info()
            
            # Update metrics
            self.metrics.memory_usage = info.get('used_memory', 0)
            self.metrics.connection_count = info.get('connected_clients', 0)
            
            # Store historical data
            self.performance_history.append({
                'timestamp': time.time(),
                'hit_rate': self.metrics.hit_rate,
                'memory_usage': self.metrics.memory_usage,
                'connection_count': self.metrics.connection_count,
                'average_latency': self.metrics.average_latency
            })
            
        except Exception as e:
            logger.debug(f"Error collecting cache metrics: {e}")
    
    def _check_health(self):
        """Check cache health and trigger alerts if needed."""
        try:
            alerts_config = self.config.get('monitoring', {}).get('alerts', {})
            
            # Check hit rate
            hit_rate_threshold = alerts_config.get('hit_rate_threshold', 0.8)
            if self.metrics.hit_rate < hit_rate_threshold:
                logger.warning(f"Cache hit rate ({self.metrics.hit_rate:.2f}) below threshold ({hit_rate_threshold})")
            
            # Check memory usage
            if self.metrics.memory_usage > 0:
                memory_info = self.redis_client.info('memory')
                max_memory = memory_info.get('maxmemory', 0)
                if max_memory > 0:
                    usage_ratio = self.metrics.memory_usage / max_memory
                    memory_threshold = alerts_config.get('memory_usage_threshold', 0.9)
                    if usage_ratio > memory_threshold:
                        logger.warning(f"Cache memory usage ({usage_ratio:.2f}) above threshold ({memory_threshold})")
            
        except Exception as e:
            logger.debug(f"Error checking cache health: {e}")
    
    async def _read_through_batch_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Read-through implementation for batch status."""
        try:
            # Implement database read
            # status = await self._read_batch_status_from_database(job_id)
            # return status
            return None  # Placeholder
        except Exception as e:
            logger.error(f"Error in read-through for batch status: {e}")
            return None
    
    def get_cache_statistics(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics."""
        return {
            'metrics': asdict(self.metrics),
            'performance_history': list(self.performance_history)[-20:],  # Last 20 entries
            'buffer_sizes': {
                key: len(buffer) for key, buffer in self.batch_buffers.items()
            },
            'connection_info': {
                'pool_size': self.connection_pool.connection_kwargs.get('max_connections', 0),
                'active_connections': self.metrics.connection_count
            },
            'strategies': {
                strategy.value: enabled for strategy, enabled in self.cache_strategies.items()
            }
        }
    
    async def cleanup(self):
        """Cleanup cache resources."""
        logger.info("Cleaning up Batch Cache Optimizer...")
        
        # Stop background services
        self.monitoring_active = False
        self.cache_warming_active = False
        
        # Flush any remaining write-behind buffers
        await self._flush_write_behind_buffers()
        
        # Close Redis connections
        if self.async_redis_client:
            await self.async_redis_client.close()
        
        if self.connection_pool:
            self.connection_pool.disconnect()
        
        logger.info("Batch Cache Optimizer cleanup completed")


# Singleton instance for global access
_batch_cache_optimizer_instance = None

def get_batch_cache_optimizer(config_path: Optional[str] = None) -> BatchCacheOptimizer:
    """Get or create the global batch cache optimizer instance."""
    global _batch_cache_optimizer_instance
    if _batch_cache_optimizer_instance is None:
        _batch_cache_optimizer_instance = BatchCacheOptimizer(config_path)
    return _batch_cache_optimizer_instance