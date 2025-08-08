"""
Intelligent Cache - Simplified Interface for AI Systems Integration
================================================================

Provides a simplified interface for the intelligent cache system
used by the AI Systems Integration Coordinator.
"""

import asyncio
import logging
import time
import json
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class IntelligentCache:
    """
    Simplified intelligent cache interface for AI systems.
    
    Provides async interface for caching AI processing results
    with intelligent eviction and performance optimization.
    """
    
    def __init__(self, max_size_gb: float = 4.0, ttl_hours: int = 24, enable_predictive_loading: bool = True):
        """Initialize intelligent cache."""
        self.max_size_bytes = int(max_size_gb * 1024 * 1024 * 1024)
        self.default_ttl_seconds = ttl_hours * 3600
        self.enable_predictive_loading = enable_predictive_loading
        
        # Simple in-memory cache for MVP
        self._cache = {}
        self._access_times = {}
        self._creation_times = {}
        self._ttl_times = {}
        self._size_bytes = {}
        
        # Performance metrics
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        
        logger.info(f"IntelligentCache initialized with {max_size_gb}GB capacity")
    
    async def get(self, key: str) -> Optional[Any]:
        """Get item from cache asynchronously."""
        try:
            current_time = time.time()
            
            # Check if key exists and is not expired
            if key in self._cache:
                # Check TTL
                if key in self._ttl_times and current_time > self._ttl_times[key]:
                    # Expired - remove and return None
                    await self._remove_key(key)
                    self.misses += 1
                    return None
                
                # Update access time
                self._access_times[key] = current_time
                self.hits += 1
                
                logger.debug(f"Cache hit for key: {key}")
                return self._cache[key]
            
            self.misses += 1
            logger.debug(f"Cache miss for key: {key}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting cache key {key}: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl_hours: Optional[int] = None) -> bool:
        """Set item in cache asynchronously."""
        try:
            current_time = time.time()
            
            # Calculate size (simplified)
            try:
                import sys
                size_bytes = sys.getsizeof(value)
                if isinstance(value, (dict, list)):
                    size_bytes = len(json.dumps(value, default=str).encode('utf-8'))
            except:
                size_bytes = 1024  # Default estimate
            
            # Check if we need to make space
            await self._ensure_space(size_bytes)
            
            # Set TTL
            ttl_seconds = (ttl_hours or (self.default_ttl_seconds // 3600)) * 3600
            expiry_time = current_time + ttl_seconds
            
            # Store item
            self._cache[key] = value
            self._access_times[key] = current_time
            self._creation_times[key] = current_time
            self._ttl_times[key] = expiry_time
            self._size_bytes[key] = size_bytes
            
            logger.debug(f"Cached item with key: {key} (size: {size_bytes} bytes)")
            return True
            
        except Exception as e:
            logger.error(f"Error setting cache key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete item from cache."""
        try:
            if key in self._cache:
                await self._remove_key(key)
                logger.debug(f"Deleted cache key: {key}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error deleting cache key {key}: {e}")
            return False
    
    async def clear(self) -> bool:
        """Clear all cache entries."""
        try:
            self._cache.clear()
            self._access_times.clear()
            self._creation_times.clear()
            self._ttl_times.clear()
            self._size_bytes.clear()
            
            logger.info("Cache cleared")
            return True
            
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return False
    
    async def _ensure_space(self, required_bytes: int):
        """Ensure sufficient space in cache."""
        try:
            current_size = sum(self._size_bytes.values())
            
            if current_size + required_bytes <= self.max_size_bytes:
                return
            
            # Need to evict items - use LRU policy
            bytes_to_free = (current_size + required_bytes) - self.max_size_bytes
            await self._evict_lru_items(bytes_to_free)
            
        except Exception as e:
            logger.error(f"Error ensuring cache space: {e}")
    
    async def _evict_lru_items(self, bytes_to_free: int):
        """Evict least recently used items."""
        try:
            if not self._access_times:
                return
            
            # Sort keys by access time (oldest first)
            sorted_keys = sorted(self._access_times.keys(), key=lambda k: self._access_times[k])
            
            freed_bytes = 0
            for key in sorted_keys:
                if freed_bytes >= bytes_to_free:
                    break
                
                freed_bytes += self._size_bytes.get(key, 0)
                await self._remove_key(key)
                self.evictions += 1
            
            logger.debug(f"Evicted LRU items, freed {freed_bytes} bytes")
            
        except Exception as e:
            logger.error(f"Error evicting LRU items: {e}")
    
    async def _remove_key(self, key: str):
        """Remove key from all cache structures."""
        try:
            self._cache.pop(key, None)
            self._access_times.pop(key, None)
            self._creation_times.pop(key, None)
            self._ttl_times.pop(key, None)
            self._size_bytes.pop(key, None)
            
        except Exception as e:
            logger.error(f"Error removing cache key {key}: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        try:
            total_accesses = self.hits + self.misses
            hit_rate = self.hits / total_accesses if total_accesses > 0 else 0.0
            
            current_size = sum(self._size_bytes.values())
            utilization = current_size / self.max_size_bytes if self.max_size_bytes > 0 else 0.0
            
            return {
                'entries': len(self._cache),
                'size_mb': current_size / (1024 * 1024),
                'max_size_mb': self.max_size_bytes / (1024 * 1024),
                'utilization': utilization,
                'hit_rate': hit_rate,
                'hits': self.hits,
                'misses': self.misses,
                'evictions': self.evictions
            }
            
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {}
    
    async def cleanup(self):
        """Cleanup cache resources."""
        try:
            await self.clear()
            logger.info("IntelligentCache cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cache cleanup: {e}")


# For backward compatibility, create an alias
IntelligentCacheManager = IntelligentCache