"""
Redis Cache Management with Advanced Invalidation Strategy for Auriel AI
Implements multi-level caching with automatic invalidation and TTL management
"""

import redis
from redis.sentinel import Sentinel
import json
import hashlib
import time
from typing import Any, Optional, List, Dict, Union, Callable
from datetime import datetime, timedelta
from functools import wraps
import asyncio
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class CacheLevel(Enum):
    """Cache levels with different TTL and invalidation strategies"""
    HOT = "hot"  # Frequently accessed, short TTL (5 min)
    WARM = "warm"  # Moderate access, medium TTL (30 min)
    COLD = "cold"  # Rarely accessed, long TTL (2 hours)
    PERSISTENT = "persistent"  # Long-term cache (24 hours)


@dataclass
class CacheConfig:
    """Cache configuration for different data types"""
    ttl: int  # Time to live in seconds
    level: CacheLevel
    invalidation_keys: List[str]  # Keys that trigger invalidation
    compress: bool = False
    max_size: Optional[int] = None  # Max size in bytes


class RedisCache:
    """Advanced Redis cache manager with multi-instance support for AI systems"""
    
    # Redis instance configurations for different workloads
    REDIS_INSTANCES = {
        "master": {"host": "localhost", "port": 6379, "db": 0},
        "video": {"host": "localhost", "port": 6380, "db": 0},
        "ai": {"host": "localhost", "port": 6381, "db": 0},
        "session": {"host": "localhost", "port": 6382, "db": 0}
    }
    
    # Cache configurations for different data types
    CACHE_CONFIGS = {
        "video_metadata": CacheConfig(
            ttl=300,  # 5 minutes
            level=CacheLevel.HOT,
            invalidation_keys=["video:*", "user:{user_id}:videos"],
            compress=True
        ),
        "video_frames": CacheConfig(
            ttl=1800,  # 30 minutes
            level=CacheLevel.WARM,
            invalidation_keys=["frames:*", "video:{video_id}:frames"],
            compress=True
        ),
        "video_clips": CacheConfig(
            ttl=3600,  # 1 hour
            level=CacheLevel.COLD,
            invalidation_keys=["clips:*", "video:{video_id}:clips"],
            compress=True
        ),
        "ai_model_results": CacheConfig(
            ttl=7200,  # 2 hours
            level=CacheLevel.COLD,
            invalidation_keys=["ai:*", "model:{model_id}:*"],
            compress=True
        ),
        "ai_features": CacheConfig(
            ttl=3600,  # 1 hour
            level=CacheLevel.WARM,
            invalidation_keys=["features:*", "video:{video_id}:features"],
            compress=True
        ),
        "ai_predictions": CacheConfig(
            ttl=1800,  # 30 minutes
            level=CacheLevel.WARM,
            invalidation_keys=["predictions:*", "video:{video_id}:predictions"],
            compress=True
        ),
        "user_session": CacheConfig(
            ttl=3600,  # 1 hour
            level=CacheLevel.WARM,
            invalidation_keys=["user:{user_id}:*"],
            compress=False
        ),
        "realtime_updates": CacheConfig(
            ttl=300,  # 5 minutes
            level=CacheLevel.HOT,
            invalidation_keys=["realtime:*", "user:{user_id}:updates"],
            compress=False
        ),
        "analytics_dashboard": CacheConfig(
            ttl=600,  # 10 minutes
            level=CacheLevel.HOT,
            invalidation_keys=["analytics:*", "performance:*"],
            compress=True
        ),
        "search_results": CacheConfig(
            ttl=900,  # 15 minutes
            level=CacheLevel.WARM,
            invalidation_keys=["search:*", "content:updated"],
            compress=True
        )
    }
    
    def __init__(self, 
                 sentinels: Optional[List[tuple]] = None,
                 master_name: str = "auriel-master",
                 password: Optional[str] = None,
                 decode_responses: bool = True):
        """Initialize Redis cache with multi-instance support"""
        
        self.password = password or "AurielRedis2024"
        self.decode_responses = decode_responses
        
        # Initialize multiple Redis connections for different workloads
        self.redis_connections = {}
        self.redis_ro_connections = {}
        
        if sentinels:
            # Use Sentinel for high availability
            self.sentinel = Sentinel(sentinels, password=self.password)
            for instance_name, config in self.REDIS_INSTANCES.items():
                self.redis_connections[instance_name] = self.sentinel.master_for(
                    f"auriel-{instance_name}",
                    socket_timeout=0.1,
                    decode_responses=decode_responses
                )
                self.redis_ro_connections[instance_name] = self.sentinel.slave_for(
                    f"auriel-{instance_name}",
                    socket_timeout=0.1,
                    decode_responses=decode_responses
                )
        else:
            # Direct Redis connections to different instances
            for instance_name, config in self.REDIS_INSTANCES.items():
                self.redis_connections[instance_name] = redis.Redis(
                    host=config["host"],
                    port=config["port"],
                    db=config["db"],
                    password=self.password,
                    decode_responses=decode_responses,
                    socket_connect_timeout=5,
                    socket_timeout=5,
                    retry_on_timeout=True
                )
                self.redis_ro_connections[instance_name] = self.redis_connections[instance_name]
        
        # Primary connections for backward compatibility
        self.redis = self.redis_connections["master"]
        self.redis_ro = self.redis_ro_connections["master"]
        
        # Initialize pub/sub for invalidation
        self.pubsub = self.redis.pubsub()
        self.invalidation_listeners = {}
        
        # Start invalidation listener
        self._start_invalidation_listener()
    
    def _get_redis_instance(self, cache_type: str, read_only: bool = False) -> redis.Redis:
        """Route cache operations to appropriate Redis instance"""
        # Route different cache types to specialized instances
        if cache_type.startswith(('video_', 'frames:', 'clips:')):
            instance = "video"
        elif cache_type.startswith(('ai_', 'model:', 'features:', 'predictions:')):
            instance = "ai"
        elif cache_type.startswith(('user_', 'session:', 'realtime:')):
            instance = "session"
        else:
            instance = "master"
        
        if read_only:
            return self.redis_ro_connections[instance]
        else:
            return self.redis_connections[instance]
    
    def _start_invalidation_listener(self):
        """Start background task to listen for invalidation events"""
        def listen():
            self.pubsub.subscribe("cache:invalidate:*")
            for message in self.pubsub.listen():
                if message['type'] == 'message':
                    self._handle_invalidation(message)
        
        # Start listener in background thread
        import threading
        listener_thread = threading.Thread(target=listen, daemon=True)
        listener_thread.start()
    
    def _handle_invalidation(self, message):
        """Handle cache invalidation messages"""
        channel = message['channel']
        data = json.loads(message['data'])
        
        pattern = data.get('pattern', '*')
        reason = data.get('reason', 'manual')
        
        logger.info(f"Cache invalidation: pattern={pattern}, reason={reason}")
        
        # Delete matching keys
        for key in self.redis.scan_iter(match=pattern):
            self.redis.delete(key)
    
    def _generate_key(self, cache_type: str, identifier: str, params: Optional[Dict] = None) -> str:
        """Generate cache key with namespace and parameters"""
        key_parts = [f"auriel:{cache_type}:{identifier}"]
        
        if params:
            # Sort params for consistent key generation
            param_str = json.dumps(params, sort_keys=True)
            param_hash = hashlib.md5(param_str.encode()).hexdigest()[:8]
            key_parts.append(param_hash)
        
        return ":".join(key_parts)
    
    def get(self, cache_type: str, identifier: str, params: Optional[Dict] = None) -> Optional[Any]:
        """Get value from cache with automatic deserialization"""
        key = self._generate_key(cache_type, identifier, params)
        
        try:
            # Route to appropriate Redis instance
            redis_instance = self._get_redis_instance(cache_type, read_only=True)
            value = redis_instance.get(key)
            
            if value is None:
                # Update miss statistics
                stats_redis = self._get_redis_instance(cache_type, read_only=False)
                stats_redis.hincrby(f"stats:{cache_type}", "misses", 1)
                return None
            
            # Update hit statistics
            stats_redis = self._get_redis_instance(cache_type, read_only=False)
            stats_redis.hincrby(f"stats:{cache_type}", "hits", 1)
            
            # Deserialize based on type
            if isinstance(value, str) and value.startswith('{'):
                return json.loads(value)
            return value
            
        except Exception as e:
            logger.error(f"Cache get error for {cache_type}: {e}")
            stats_redis = self._get_redis_instance(cache_type, read_only=False)
            stats_redis.hincrby(f"stats:{cache_type}", "errors", 1)
            return None
    
    def set(self, cache_type: str, identifier: str, value: Any, 
            params: Optional[Dict] = None, ttl: Optional[int] = None) -> bool:
        """Set value in cache with automatic serialization"""
        config = self.CACHE_CONFIGS.get(cache_type)
        if not config:
            logger.warning(f"Unknown cache type: {cache_type}")
            return False
        
        key = self._generate_key(cache_type, identifier, params)
        
        try:
            # Route to appropriate Redis instance
            redis_instance = self._get_redis_instance(cache_type, read_only=False)
            
            # Serialize value
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            
            # Check size limit
            if config.max_size and len(str(value)) > config.max_size:
                logger.warning(f"Value too large for cache: {len(str(value))} bytes")
                redis_instance.hincrby(f"stats:{cache_type}", "oversized", 1)
                return False
            
            # Set with TTL
            ttl = ttl or config.ttl
            redis_instance.setex(key, ttl, value)
            
            # Update statistics
            redis_instance.hincrby(f"stats:{cache_type}", "sets", 1)
            
            # Set invalidation tracking
            self._track_invalidation_keys(key, config.invalidation_keys, identifier, redis_instance)
            
            return True
            
        except Exception as e:
            logger.error(f"Cache set error for {cache_type}: {e}")
            redis_instance = self._get_redis_instance(cache_type, read_only=False)
            redis_instance.hincrby(f"stats:{cache_type}", "errors", 1)
            return False
    
    def _track_invalidation_keys(self, cache_key: str, patterns: List[str], identifier: str, redis_instance: redis.Redis):
        """Track keys for invalidation patterns"""
        for pattern in patterns:
            # Replace placeholders with actual values
            tracking_key = pattern.format(
                user_id=identifier.split(':')[0] if ':' in identifier else identifier,
                video_id=identifier,
                pattern_id=identifier,
                model_id=identifier
            )
            
            # Add to invalidation set
            redis_instance.sadd(f"invalidate:{tracking_key}", cache_key)
            # Set TTL on invalidation set
            redis_instance.expire(f"invalidate:{tracking_key}", 86400)  # 24 hours
    
    def invalidate(self, pattern: str, reason: str = "manual"):
        """Invalidate cache entries matching pattern"""
        # Find all keys matching pattern
        invalidation_keys = set()
        
        # Check invalidation tracking sets
        for key in self.redis.scan_iter(match=f"invalidate:{pattern}"):
            members = self.redis.smembers(key)
            invalidation_keys.update(members)
        
        # Also scan for direct pattern matches
        for key in self.redis.scan_iter(match=f"auriel:*{pattern}*"):
            invalidation_keys.add(key)
        
        # Delete all matching keys
        if invalidation_keys:
            pipeline = self.redis.pipeline()
            for key in invalidation_keys:
                pipeline.delete(key)
            pipeline.execute()
            
            logger.info(f"Invalidated {len(invalidation_keys)} keys for pattern: {pattern}")
        
        # Publish invalidation event
        self.redis.publish(
            "cache:invalidate:all",
            json.dumps({"pattern": pattern, "reason": reason, "count": len(invalidation_keys)})
        )
    
    def invalidate_user_cache(self, user_id: str):
        """Invalidate all cache entries for a user"""
        self.invalidate(f"user:{user_id}:*", reason="user_update")
    
    def invalidate_video_cache(self, video_id: str):
        """Invalidate all cache entries for a video"""
        self.invalidate(f"video:{video_id}:*", reason="video_update")
        self.invalidate(f"*:video_id:{video_id}:*", reason="video_update")
    
    def invalidate_pattern_cache(self, pattern_id: str):
        """Invalidate all cache entries for a pattern"""
        self.invalidate(f"pattern:{pattern_id}:*", reason="pattern_update")
    
    def cache_decorator(self, cache_type: str, key_func: Optional[Callable] = None):
        """Decorator for automatic caching of function results"""
        def decorator(func):
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    # Default key generation
                    cache_key = f"{func.__name__}:{str(args)}:{str(kwargs)}"
                
                # Try to get from cache
                cached = self.get(cache_type, cache_key)
                if cached is not None:
                    return cached
                
                # Execute function
                result = await func(*args, **kwargs)
                
                # Cache result
                self.set(cache_type, cache_key, result)
                
                return result
            
            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = f"{func.__name__}:{str(args)}:{str(kwargs)}"
                
                # Try to get from cache
                cached = self.get(cache_type, cache_key)
                if cached is not None:
                    return cached
                
                # Execute function
                result = func(*args, **kwargs)
                
                # Cache result
                self.set(cache_type, cache_key, result)
                
                return result
            
            # Return appropriate wrapper
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return sync_wrapper
        
        return decorator
    
    def get_stats(self, cache_type: Optional[str] = None) -> Dict[str, Any]:
        """Get cache statistics"""
        if cache_type:
            stats = self.redis.hgetall(f"stats:{cache_type}")
            return {k: int(v) for k, v in stats.items()}
        else:
            # Get all stats
            all_stats = {}
            for ct in self.CACHE_CONFIGS.keys():
                stats = self.redis.hgetall(f"stats:{ct}")
                if stats:
                    all_stats[ct] = {k: int(v) for k, v in stats.items()}
            return all_stats
    
    def clear_all(self):
        """Clear all cache entries (use with caution)"""
        for key in self.redis.scan_iter(match="auriel:*"):
            self.redis.delete(key)
        logger.warning("All cache entries cleared")
    
    def warmup_cache(self, cache_type: str, data: List[Dict[str, Any]]):
        """Pre-populate cache with data"""
        pipeline = self.redis.pipeline()
        config = self.CACHE_CONFIGS.get(cache_type)
        
        if not config:
            logger.warning(f"Unknown cache type: {cache_type}")
            return
        
        for item in data:
            key = self._generate_key(cache_type, item['id'], item.get('params'))
            value = json.dumps(item['data']) if isinstance(item['data'], dict) else item['data']
            pipeline.setex(key, config.ttl, value)
        
        pipeline.execute()
        logger.info(f"Warmed up {len(data)} entries for {cache_type}")


# Usage example decorator
cache = RedisCache()

@cache.cache_decorator("video_metadata")
def get_video_metadata(video_id: str) -> Dict[str, Any]:
    """Example function that will be automatically cached"""
    # This would normally fetch from database
    return {"video_id": video_id, "title": "Example Video"}