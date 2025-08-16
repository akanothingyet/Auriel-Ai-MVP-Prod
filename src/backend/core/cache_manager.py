"""
Cache Manager for AI Systems
=============================
Manages and periodically clears caches across all AI systems
"""

import logging
import threading
import time
import weakref
from typing import Dict, Any, Optional, Callable
from collections import OrderedDict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class LRUCache:
    """Simple LRU cache implementation"""
    
    def __init__(self, max_size: int = 100, ttl_seconds: int = 3600):
        self.cache = OrderedDict()
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self.timestamps = {}
        self._lock = threading.Lock()
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        with self._lock:
            if key not in self.cache:
                return None
            
            # Check TTL
            if self.ttl_seconds > 0:
                timestamp = self.timestamps.get(key)
                if timestamp and (time.time() - timestamp) > self.ttl_seconds:
                    del self.cache[key]
                    del self.timestamps[key]
                    return None
            
            # Move to end (most recently used)
            self.cache.move_to_end(key)
            return self.cache[key]
    
    def put(self, key: str, value: Any):
        """Put value in cache"""
        with self._lock:
            if key in self.cache:
                self.cache.move_to_end(key)
            else:
                self.cache[key] = value
                if len(self.cache) > self.max_size:
                    oldest = next(iter(self.cache))
                    del self.cache[oldest]
                    if oldest in self.timestamps:
                        del self.timestamps[oldest]
            
            self.timestamps[key] = time.time()
    
    def clear(self):
        """Clear entire cache"""
        with self._lock:
            self.cache.clear()
            self.timestamps.clear()
    
    def size(self) -> int:
        """Get cache size"""
        return len(self.cache)


class CacheManager:
    """Manages caches across all AI systems"""
    
    def __init__(self):
        # System caches registry
        self.system_caches: Dict[str, LRUCache] = {}
        
        # Global caches
        self.frame_cache = LRUCache(max_size=1000, ttl_seconds=300)  # 5 min TTL
        self.result_cache = LRUCache(max_size=500, ttl_seconds=600)  # 10 min TTL
        self.model_cache = LRUCache(max_size=10, ttl_seconds=3600)  # 1 hour TTL
        
        # Cache clearing configuration
        self.auto_clear_enabled = True
        self.clear_interval = 300  # 5 minutes
        self.last_clear_time = time.time()
        
        # Cleanup callbacks
        self.cleanup_callbacks: Dict[str, Callable] = {}
        
        # Threading
        self._lock = threading.Lock()
        self.cleaner_thread = None
        self.running = False
        
        logger.info("Cache Manager initialized")
    
    def register_system_cache(self, system_id: str, max_size: int = 100, ttl: int = 600):
        """Register a cache for a specific AI system"""
        with self._lock:
            if system_id not in self.system_caches:
                self.system_caches[system_id] = LRUCache(max_size=max_size, ttl_seconds=ttl)
                logger.debug(f"Registered cache for system {system_id}")
    
    def get_system_cache(self, system_id: str) -> Optional[LRUCache]:
        """Get cache for a specific system"""
        return self.system_caches.get(system_id)
    
    def register_cleanup_callback(self, name: str, callback: Callable):
        """Register a cleanup callback"""
        self.cleanup_callbacks[name] = callback
        logger.debug(f"Registered cleanup callback: {name}")
    
    def start_periodic_clearing(self):
        """Start periodic cache clearing"""
        if self.running:
            return
        
        self.running = True
        self.cleaner_thread = threading.Thread(target=self._cleaner_loop, daemon=True)
        self.cleaner_thread.start()
        logger.info("Started periodic cache clearing")
    
    def stop_periodic_clearing(self):
        """Stop periodic cache clearing"""
        self.running = False
        if self.cleaner_thread:
            self.cleaner_thread.join(timeout=2)
        logger.info("Stopped periodic cache clearing")
    
    def _cleaner_loop(self):
        """Background cache clearing loop"""
        while self.running:
            try:
                time.sleep(30)  # Check every 30 seconds
                
                if not self.auto_clear_enabled:
                    continue
                
                # Check if it's time to clear
                if (time.time() - self.last_clear_time) >= self.clear_interval:
                    self.clear_expired_caches()
                    self.last_clear_time = time.time()
                
            except Exception as e:
                logger.error(f"Error in cache cleaner loop: {e}")
                time.sleep(60)  # Wait longer on error
    
    def clear_expired_caches(self):
        """Clear expired entries from all caches"""
        logger.debug("Clearing expired cache entries...")
        
        cleared_count = 0
        
        # Clear system caches
        for system_id, cache in self.system_caches.items():
            before_size = cache.size()
            # Force access to trigger TTL checks
            expired_keys = []
            for key in list(cache.cache.keys()):
                if cache.get(key) is None:  # Will be None if expired
                    expired_keys.append(key)
            
            cleared = before_size - cache.size()
            if cleared > 0:
                logger.debug(f"Cleared {cleared} expired entries from system {system_id}")
                cleared_count += cleared
        
        # Clear global caches
        for cache_name, cache in [
            ('frame', self.frame_cache),
            ('result', self.result_cache),
            ('model', self.model_cache)
        ]:
            before_size = cache.size()
            # Similar TTL check
            for key in list(cache.cache.keys()):
                cache.get(key)  # Trigger TTL check
            
            cleared = before_size - cache.size()
            if cleared > 0:
                logger.debug(f"Cleared {cleared} expired entries from {cache_name} cache")
                cleared_count += cleared
        
        if cleared_count > 0:
            logger.info(f"Total expired entries cleared: {cleared_count}")
        
        return cleared_count
    
    def clear_all_caches(self):
        """Clear all caches completely"""
        logger.info("Clearing all caches...")
        
        with self._lock:
            # Clear system caches
            for system_id, cache in self.system_caches.items():
                cache.clear()
                logger.debug(f"Cleared cache for system {system_id}")
            
            # Clear global caches
            self.frame_cache.clear()
            self.result_cache.clear()
            self.model_cache.clear()
            
            # Run cleanup callbacks
            for name, callback in self.cleanup_callbacks.items():
                try:
                    callback()
                    logger.debug(f"Executed cleanup callback: {name}")
                except Exception as e:
                    logger.error(f"Error in cleanup callback {name}: {e}")
        
        logger.info("All caches cleared")
    
    def clear_system_cache(self, system_id: str):
        """Clear cache for a specific system"""
        cache = self.system_caches.get(system_id)
        if cache:
            cache.clear()
            logger.info(f"Cleared cache for system {system_id}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self._lock:
            stats = {
                'system_caches': {},
                'global_caches': {
                    'frame_cache': self.frame_cache.size(),
                    'result_cache': self.result_cache.size(),
                    'model_cache': self.model_cache.size()
                },
                'auto_clear_enabled': self.auto_clear_enabled,
                'clear_interval': self.clear_interval,
                'last_clear_time': datetime.fromtimestamp(self.last_clear_time).isoformat()
            }
            
            for system_id, cache in self.system_caches.items():
                stats['system_caches'][system_id] = {
                    'size': cache.size(),
                    'max_size': cache.max_size,
                    'ttl': cache.ttl_seconds
                }
            
            return stats
    
    def optimize_cache_sizes(self):
        """Dynamically optimize cache sizes based on usage"""
        logger.info("Optimizing cache sizes...")
        
        with self._lock:
            for system_id, cache in self.system_caches.items():
                # If cache is consistently full, increase size slightly
                if cache.size() >= cache.max_size * 0.9:
                    cache.max_size = min(cache.max_size + 50, 1000)
                    logger.debug(f"Increased cache size for system {system_id} to {cache.max_size}")
                # If cache is underutilized, decrease size
                elif cache.size() < cache.max_size * 0.3:
                    cache.max_size = max(cache.max_size - 25, 50)
                    logger.debug(f"Decreased cache size for system {system_id} to {cache.max_size}")


# Singleton instance
_cache_manager = None

def get_cache_manager() -> CacheManager:
    """Get singleton cache manager instance"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager