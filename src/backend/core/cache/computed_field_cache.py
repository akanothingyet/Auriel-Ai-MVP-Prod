"""
Computed Field Cache - Advanced caching for expensive computed fields
====================================================================

Provides intelligent caching for computed database fields, ML model outputs,
and other expensive operations with dependency tracking and invalidation.
"""

import logging
import hashlib
import json
import time
from typing import Any, Optional, Dict, List, Callable, Union, Set
from datetime import datetime, timedelta
from functools import wraps
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor

# Import existing cache infrastructure
from .redis_cache import RedisCache, CacheLevel
from ..database.connection import DatabaseConnection

logger = logging.getLogger(__name__)


class ComputeComplexity(Enum):
    """Complexity levels for computed fields"""
    LOW = "low"          # <100ms compute time
    MEDIUM = "medium"    # 100ms-1s compute time  
    HIGH = "high"        # 1s-10s compute time
    VERY_HIGH = "very_high"  # >10s compute time


@dataclass
class ComputedFieldConfig:
    """Configuration for computed field caching"""
    cache_key_prefix: str
    complexity: ComputeComplexity
    dependencies: List[str] = field(default_factory=list)  # Tables/keys that invalidate this cache
    ttl_seconds: Optional[int] = None  # Custom TTL override
    max_versions: int = 5  # Number of versions to keep
    compute_timeout: int = 30  # Timeout for computation
    enable_background_refresh: bool = True  # Refresh in background before expiry
    

class ComputedFieldCache:
    """
    Advanced caching system for computed fields with dependency tracking,
    background refresh, and intelligent invalidation.
    """
    
    # Default TTL based on complexity
    DEFAULT_TTLS = {
        ComputeComplexity.LOW: 300,        # 5 minutes
        ComputeComplexity.MEDIUM: 1800,    # 30 minutes
        ComputeComplexity.HIGH: 7200,      # 2 hours
        ComputeComplexity.VERY_HIGH: 21600 # 6 hours
    }
    
    def __init__(self, redis_cache: RedisCache, db_connection: DatabaseConnection):
        self.redis_cache = redis_cache
        self.db_connection = db_connection
        
        # Field configurations
        self.field_configs: Dict[str, ComputedFieldConfig] = {}
        
        # Dependency tracking
        self.dependency_graph: Dict[str, Set[str]] = {}  # dependency -> field_keys
        
        # Background refresh tracking
        self.refresh_locks: Dict[str, threading.Lock] = {}
        self.refresh_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="computed-cache")
        
        # Statistics
        self.compute_stats = {
            'cache_hits': 0,
            'cache_misses': 0,
            'background_refreshes': 0,
            'dependency_invalidations': 0,
            'compute_timeouts': 0
        }
        
        # Initialize dependency listeners
        self._setup_dependency_listeners()
        
        logger.info("ComputedFieldCache initialized")
    
    def register_computed_field(self, field_name: str, config: ComputedFieldConfig):
        """Register a computed field configuration"""
        self.field_configs[field_name] = config
        
        # Update dependency graph
        for dependency in config.dependencies:
            if dependency not in self.dependency_graph:
                self.dependency_graph[dependency] = set()
            self.dependency_graph[dependency].add(field_name)
        
        # Initialize refresh lock
        self.refresh_locks[field_name] = threading.Lock()
        
        logger.info(f"Registered computed field: {field_name} with {len(config.dependencies)} dependencies")
    
    def _setup_dependency_listeners(self):
        """Setup listeners for dependency changes"""
        # This would typically connect to database change streams, 
        # Redis pub/sub, or other notification systems
        
        # Example: Listen for Redis invalidation messages
        def dependency_listener():
            pubsub = self.redis_cache.redis.pubsub()
            pubsub.subscribe("computed_field:dependency:*")
            
            for message in pubsub.listen():
                if message['type'] == 'message':
                    self._handle_dependency_change(message)
        
        # Run listener in background thread
        listener_thread = threading.Thread(target=dependency_listener, daemon=True)
        listener_thread.start()
    
    def _handle_dependency_change(self, message):
        """Handle dependency change notifications"""
        try:
            channel = message['channel']
            data = json.loads(message['data'])
            
            dependency_key = data.get('dependency_key')
            change_type = data.get('type', 'update')
            
            if dependency_key in self.dependency_graph:
                affected_fields = self.dependency_graph[dependency_key]
                
                logger.info(f"Dependency change detected: {dependency_key} affects {len(affected_fields)} fields")
                
                # Invalidate affected computed fields
                for field_name in affected_fields:
                    self.invalidate_field(field_name, reason=f"dependency_change_{change_type}")
                
                self.compute_stats['dependency_invalidations'] += len(affected_fields)
                
        except Exception as e:
            logger.error(f"Error handling dependency change: {e}")
    
    def _generate_cache_key(self, field_name: str, **params) -> str:
        """Generate cache key for computed field"""
        config = self.field_configs.get(field_name)
        if not config:
            raise ValueError(f"Computed field not registered: {field_name}")
        
        # Create deterministic key from field name and parameters
        key_parts = [config.cache_key_prefix, field_name]
        
        if params:
            # Sort parameters for consistent key generation
            param_str = json.dumps(params, sort_keys=True, default=str)
            param_hash = hashlib.md5(param_str.encode()).hexdigest()[:12]
            key_parts.append(param_hash)
        
        return ":".join(key_parts)
    
    def _get_ttl(self, field_name: str) -> int:
        """Get TTL for computed field"""
        config = self.field_configs[field_name]
        
        if config.ttl_seconds:
            return config.ttl_seconds
        
        return self.DEFAULT_TTLS[config.complexity]
    
    def get_computed_field(self, field_name: str, compute_func: Callable, **params) -> Any:
        """
        Get computed field value with caching
        
        Args:
            field_name: Name of the computed field
            compute_func: Function to compute the value if not cached
            **params: Parameters for the computation
        """
        if field_name not in self.field_configs:
            raise ValueError(f"Computed field not registered: {field_name}")
        
        config = self.field_configs[field_name]
        cache_key = self._generate_cache_key(field_name, **params)
        
        # Try to get from cache
        cached_value = self.redis_cache.get("computed_field", cache_key)
        
        if cached_value is not None:
            self.compute_stats['cache_hits'] += 1
            
            # Check if we should refresh in background
            if config.enable_background_refresh:
                self._maybe_refresh_background(field_name, cache_key, compute_func, **params)
            
            return cached_value
        
        # Cache miss - compute the value
        self.compute_stats['cache_misses'] += 1
        logger.debug(f"Computing field {field_name} (cache miss)")
        
        return self._compute_and_cache(field_name, cache_key, compute_func, **params)
    
    def _compute_and_cache(self, field_name: str, cache_key: str, compute_func: Callable, **params) -> Any:
        """Compute value and store in cache"""
        config = self.field_configs[field_name]
        
        start_time = time.time()
        
        try:
            # Execute computation with timeout
            if asyncio.iscoroutinefunction(compute_func):
                # Async function
                loop = asyncio.get_event_loop()
                result = loop.run_until_complete(
                    asyncio.wait_for(compute_func(**params), timeout=config.compute_timeout)
                )
            else:
                # Sync function - run in executor with timeout
                future = self.refresh_executor.submit(compute_func, **params)
                result = future.result(timeout=config.compute_timeout)
            
            compute_time = time.time() - start_time
            
            # Store in cache with metadata
            cache_value = {
                'value': result,
                'computed_at': datetime.now().isoformat(),
                'compute_time_ms': int(compute_time * 1000),
                'field_name': field_name,
                'version': 1
            }
            
            ttl = self._get_ttl(field_name)
            self.redis_cache.set("computed_field", cache_key, cache_value, ttl=ttl)
            
            logger.debug(f"Computed and cached {field_name} in {compute_time:.3f}s")
            
            return result
            
        except asyncio.TimeoutError:
            self.compute_stats['compute_timeouts'] += 1
            logger.error(f"Computation timeout for {field_name} after {config.compute_timeout}s")
            raise
        except Exception as e:
            logger.error(f"Error computing field {field_name}: {e}")
            raise
    
    def _maybe_refresh_background(self, field_name: str, cache_key: str, compute_func: Callable, **params):
        """Maybe refresh cache in background if near expiry"""
        config = self.field_configs[field_name]
        
        # Get cache metadata
        cached_data = self.redis_cache.get("computed_field", cache_key)
        if not cached_data or not isinstance(cached_data, dict):
            return
        
        # Check if we should refresh (within 25% of TTL)
        computed_at = datetime.fromisoformat(cached_data['computed_at'])
        ttl = self._get_ttl(field_name)
        age_seconds = (datetime.now() - computed_at).total_seconds()
        refresh_threshold = ttl * 0.75  # Refresh when 75% of TTL has passed
        
        if age_seconds > refresh_threshold:
            # Try to acquire refresh lock (non-blocking)
            refresh_lock = self.refresh_locks[field_name]
            if refresh_lock.acquire(blocking=False):
                try:
                    # Submit background refresh
                    self.refresh_executor.submit(
                        self._background_refresh,
                        field_name, cache_key, compute_func, refresh_lock, **params
                    )
                except Exception as e:
                    refresh_lock.release()
                    logger.error(f"Error submitting background refresh: {e}")
    
    def _background_refresh(self, field_name: str, cache_key: str, compute_func: Callable, 
                          refresh_lock: threading.Lock, **params):
        """Perform background cache refresh"""
        try:
            logger.debug(f"Starting background refresh for {field_name}")
            
            # Compute new value
            result = self._compute_and_cache(field_name, cache_key, compute_func, **params)
            
            self.compute_stats['background_refreshes'] += 1
            logger.debug(f"Background refresh completed for {field_name}")
            
        except Exception as e:
            logger.error(f"Background refresh failed for {field_name}: {e}")
        finally:
            refresh_lock.release()
    
    def invalidate_field(self, field_name: str, reason: str = "manual"):
        """Invalidate all cached values for a computed field"""
        if field_name not in self.field_configs:
            logger.warning(f"Cannot invalidate unregistered field: {field_name}")
            return
        
        config = self.field_configs[field_name]
        pattern = f"{config.cache_key_prefix}:{field_name}:*"
        
        # Use Redis cache invalidation
        self.redis_cache.invalidate(pattern, reason=f"computed_field_{reason}")
        
        logger.info(f"Invalidated computed field {field_name}: {reason}")
    
    def invalidate_dependency(self, dependency_key: str, change_type: str = "update"):
        """Invalidate fields based on dependency change"""
        # Publish dependency change event
        self.redis_cache.redis.publish(
            f"computed_field:dependency:{dependency_key}",
            json.dumps({
                'dependency_key': dependency_key,
                'type': change_type,
                'timestamp': datetime.now().isoformat()
            })
        )
    
    def precompute_field(self, field_name: str, compute_func: Callable, param_sets: List[Dict]):
        """Precompute field values for multiple parameter sets"""
        if field_name not in self.field_configs:
            raise ValueError(f"Computed field not registered: {field_name}")
        
        logger.info(f"Precomputing {field_name} for {len(param_sets)} parameter sets")
        
        futures = []
        for params in param_sets:
            future = self.refresh_executor.submit(
                self.get_computed_field, field_name, compute_func, **params
            )
            futures.append(future)
        
        # Wait for all precomputations
        completed = 0
        for future in futures:
            try:
                future.result(timeout=60)  # 1 minute timeout per computation
                completed += 1
            except Exception as e:
                logger.error(f"Precomputation failed: {e}")
        
        logger.info(f"Precomputed {completed}/{len(param_sets)} values for {field_name}")
    
    def get_field_stats(self, field_name: Optional[str] = None) -> Dict[str, Any]:
        """Get statistics for computed fields"""
        stats = dict(self.compute_stats)
        
        if field_name:
            # Get field-specific stats
            if field_name in self.field_configs:
                config = self.field_configs[field_name]
                pattern = f"{config.cache_key_prefix}:{field_name}:*"
                
                # Count cached entries (this is approximate)
                cached_keys = list(self.redis_cache.redis.scan_iter(match=f"auriel:computed_field:*{field_name}*"))
                
                stats[f'{field_name}_cached_entries'] = len(cached_keys)
                stats[f'{field_name}_dependencies'] = len(config.dependencies)
                stats[f'{field_name}_complexity'] = config.complexity.value
        
        return stats
    
    def cleanup_expired(self):
        """Clean up expired computed field entries"""
        # This relies on Redis TTL expiration, but we could add manual cleanup here
        logger.info("Computed field cache cleanup completed (using Redis TTL)")
    
    def get_cache_decorator(self, field_name: str, **cache_params):
        """
        Decorator for automatic computed field caching
        
        Example:
            @computed_cache.get_cache_decorator('video_analysis_summary')
            def compute_video_summary(video_id: str) -> Dict:
                # Expensive computation here
                return analysis_result
        """
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Combine positional and keyword arguments
                all_params = dict(cache_params)
                
                # Add function arguments
                import inspect
                sig = inspect.signature(func)
                bound_args = sig.bind(*args, **kwargs)
                bound_args.apply_defaults()
                all_params.update(bound_args.arguments)
                
                return self.get_computed_field(field_name, func, **all_params)
            
            return wrapper
        return decorator


# Predefined computed field configurations for common use cases
COMMON_COMPUTED_FIELDS = {
    'video_analysis_summary': ComputedFieldConfig(
        cache_key_prefix="analysis",
        complexity=ComputeComplexity.VERY_HIGH,
        dependencies=["videos", "ai_analysis_results"],
        ttl_seconds=7200,  # 2 hours
        enable_background_refresh=True
    ),
    
    'user_engagement_metrics': ComputedFieldConfig(
        cache_key_prefix="metrics",
        complexity=ComputeComplexity.HIGH,
        dependencies=["users", "engagement_data", "analytics_events"],
        ttl_seconds=1800,  # 30 minutes
        enable_background_refresh=True
    ),
    
    'pattern_recognition_results': ComputedFieldConfig(
        cache_key_prefix="patterns",
        complexity=ComputeComplexity.VERY_HIGH,
        dependencies=["pattern_data", "ml_models", "training_data"],
        ttl_seconds=14400,  # 4 hours
        enable_background_refresh=True
    ),
    
    'viral_prediction_scores': ComputedFieldConfig(
        cache_key_prefix="viral",
        complexity=ComputeComplexity.HIGH,
        dependencies=["videos", "viral_patterns", "ml_models"],
        ttl_seconds=3600,  # 1 hour
        enable_background_refresh=True
    ),
    
    'content_recommendations': ComputedFieldConfig(
        cache_key_prefix="recommendations",
        complexity=ComputeComplexity.MEDIUM,
        dependencies=["users", "content", "user_behavior"],
        ttl_seconds=900,  # 15 minutes
        enable_background_refresh=True
    )
}


def setup_common_computed_fields(cache: ComputedFieldCache):
    """Setup common computed field configurations"""
    for field_name, config in COMMON_COMPUTED_FIELDS.items():
        cache.register_computed_field(field_name, config)
    
    logger.info(f"Registered {len(COMMON_COMPUTED_FIELDS)} common computed fields")