"""
Cache Manager - Efficient caching system for batch video processing
"""

import logging
import pickle
import hashlib
from typing import Dict, Optional, Any, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
import asyncio
import aiofiles
import numpy as np
from collections import OrderedDict
import psutil

logger = logging.getLogger(__name__)

@dataclass
class CacheEntry:
    """Single cache entry with metadata"""
    key: str
    data: Any
    size_bytes: int
    created_at: datetime
    last_accessed: datetime
    access_count: int = 0
    priority: float = 1.0
    

class CacheManager:
    """
    Manages shared cache for efficient batch processing
    with intelligent eviction and preloading strategies
    """
    
    def __init__(
        self,
        max_size_gb: float = 10.0,
        cache_dir: Optional[Path] = None,
        enable_disk_cache: bool = True,
        eviction_policy: str = "lru_priority"  # lru, lfu, lru_priority
    ):
        self.max_size_bytes = int(max_size_gb * 1024 * 1024 * 1024)
        self.cache_dir = cache_dir or Path.home() / ".auriel_ai" / "batch_cache"
        self.enable_disk_cache = enable_disk_cache
        self.eviction_policy = eviction_policy
        
        # In-memory cache
        self.memory_cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self.current_size_bytes = 0
        
        # Cache statistics
        self.hit_count = 0
        self.miss_count = 0
        self.eviction_count = 0
        
        # Create cache directory if disk cache enabled
        if self.enable_disk_cache:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            
        # Lock for thread safety
        self._lock = asyncio.Lock()
        
        logger.info(f"Initialized Cache Manager with {max_size_gb}GB limit")
        
    def _generate_key(self, identifier: str, data_type: str) -> str:
        """Generate cache key from identifier and type"""
        combined = f"{data_type}:{identifier}"
        return hashlib.md5(combined.encode()).hexdigest()
        
    def _estimate_size(self, data: Any) -> int:
        """Estimate size of data in bytes"""
        if isinstance(data, np.ndarray):
            return data.nbytes
        elif isinstance(data, dict):
            # Rough estimation for dictionaries
            return len(pickle.dumps(data))
        elif isinstance(data, (list, tuple)):
            total_size = 0
            for item in data:
                total_size += self._estimate_size(item)
            return total_size
        else:
            return len(pickle.dumps(data))
            
    async def get(self, key: str) -> Optional[Any]:
        """Get item from cache"""
        async with self._lock:
            # Check memory cache first
            if key in self.memory_cache:
                entry = self.memory_cache[key]
                entry.last_accessed = datetime.now()
                entry.access_count += 1
                
                # Move to end for LRU
                self.memory_cache.move_to_end(key)
                
                self.hit_count += 1
                return entry.data
                
            # Check disk cache if enabled
            if self.enable_disk_cache:
                disk_data = await self._load_from_disk(key)
                if disk_data is not None:
                    # Add to memory cache
                    await self._add_to_memory_cache(key, disk_data)
                    self.hit_count += 1
                    return disk_data
                    
            self.miss_count += 1
            return None
            
    async def put(
        self,
        key: str,
        data: Any,
        priority: float = 1.0
    ):
        """Put item in cache"""
        async with self._lock:
            size_bytes = self._estimate_size(data)
            
            # Check if data is too large for cache
            if size_bytes > self.max_size_bytes * 0.5:
                logger.warning(f"Data too large for cache: {size_bytes / 1e9:.2f}GB")
                return
                
            # Evict if necessary
            await self._evict_if_needed(size_bytes)
            
            # Create cache entry
            entry = CacheEntry(
                key=key,
                data=data,
                size_bytes=size_bytes,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                priority=priority
            )
            
            # Add to memory cache
            self.memory_cache[key] = entry
            self.current_size_bytes += size_bytes
            
            # Save to disk if enabled
            if self.enable_disk_cache:
                await self._save_to_disk(key, data)
                
    async def _add_to_memory_cache(self, key: str, data: Any):
        """Add loaded data to memory cache"""
        size_bytes = self._estimate_size(data)
        
        # Evict if necessary
        await self._evict_if_needed(size_bytes)
        
        entry = CacheEntry(
            key=key,
            data=data,
            size_bytes=size_bytes,
            created_at=datetime.now(),
            last_accessed=datetime.now()
        )
        
        self.memory_cache[key] = entry
        self.current_size_bytes += size_bytes
        
    async def _evict_if_needed(self, required_bytes: int):
        """Evict entries if needed to make space"""
        while self.current_size_bytes + required_bytes > self.max_size_bytes:
            if not self.memory_cache:
                break
                
            # Select entry to evict based on policy
            if self.eviction_policy == "lru":
                # Least recently used (first in OrderedDict)
                key_to_evict = next(iter(self.memory_cache))
            elif self.eviction_policy == "lfu":
                # Least frequently used
                key_to_evict = min(
                    self.memory_cache.keys(),
                    key=lambda k: self.memory_cache[k].access_count
                )
            else:  # lru_priority
                # LRU with priority weighting
                candidates = list(self.memory_cache.items())[:10]  # Consider first 10
                key_to_evict = min(
                    candidates,
                    key=lambda x: x[1].priority * (x[1].access_count + 1)
                )[0]
                
            # Remove from cache
            entry = self.memory_cache.pop(key_to_evict)
            self.current_size_bytes -= entry.size_bytes
            self.eviction_count += 1
            
            logger.debug(f"Evicted cache entry: {key_to_evict}")
            
    async def _save_to_disk(self, key: str, data: Any):
        """Save data to disk cache"""
        try:
            cache_file = self.cache_dir / f"{key}.pkl"
            async with aiofiles.open(cache_file, 'wb') as f:
                await f.write(pickle.dumps(data))
        except Exception as e:
            logger.error(f"Failed to save to disk cache: {e}")
            
    async def _load_from_disk(self, key: str) -> Optional[Any]:
        """Load data from disk cache"""
        try:
            cache_file = self.cache_dir / f"{key}.pkl"
            if cache_file.exists():
                async with aiofiles.open(cache_file, 'rb') as f:
                    data = pickle.loads(await f.read())
                return data
        except Exception as e:
            logger.error(f"Failed to load from disk cache: {e}")
            
        return None
        
    def store_video_features(self, video_path: str, features: Dict[str, Any]):
        """Store video features in cache"""
        key = self._generate_key(video_path, "features")
        asyncio.create_task(self.put(key, features, priority=1.5))
        
    def get_video_features(self, video_path: str) -> Optional[Dict[str, Any]]:
        """Get video features from cache"""
        key = self._generate_key(video_path, "features")
        # Run async get in sync context
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(self.get(key))
        
    def store_group_features(self, group_id: str, features: Dict[str, Any]):
        """Store group features in cache"""
        key = self._generate_key(group_id, "group_features")
        asyncio.create_task(self.put(key, features, priority=2.0))
        
    def get_group_features(self, group_id: str) -> Optional[Dict[str, Any]]:
        """Get group features from cache"""
        key = self._generate_key(group_id, "group_features")
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(self.get(key))
        
    async def preload_batch_data(self, video_paths: List[str]):
        """Preload data for a batch of videos"""
        preload_tasks = []
        
        for video_path in video_paths:
            # Check if features exist on disk
            key = self._generate_key(video_path, "features")
            if self.enable_disk_cache:
                cache_file = self.cache_dir / f"{key}.pkl"
                if cache_file.exists():
                    # Load into memory cache
                    task = self.get(key)
                    preload_tasks.append(task)
                    
        if preload_tasks:
            await asyncio.gather(*preload_tasks)
            logger.info(f"Preloaded {len(preload_tasks)} items into cache")
            
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        hit_rate = self.hit_count / (self.hit_count + self.miss_count) \
                   if (self.hit_count + self.miss_count) > 0 else 0.0
                   
        # Calculate size of disk cache
        disk_size_bytes = 0
        if self.enable_disk_cache and self.cache_dir.exists():
            for cache_file in self.cache_dir.glob("*.pkl"):
                disk_size_bytes += cache_file.stat().st_size
                
        return {
            'memory_cache_size_gb': self.current_size_bytes / (1024**3),
            'memory_cache_entries': len(self.memory_cache),
            'disk_cache_size_gb': disk_size_bytes / (1024**3),
            'hit_count': self.hit_count,
            'miss_count': self.miss_count,
            'hit_rate': hit_rate,
            'eviction_count': self.eviction_count,
            'max_size_gb': self.max_size_bytes / (1024**3)
        }
        
    async def clear_old_entries(self, max_age_days: int = 7):
        """Clear cache entries older than specified days"""
        current_time = datetime.now()
        max_age = timedelta(days=max_age_days)
        
        async with self._lock:
            # Clear from memory cache
            keys_to_remove = []
            for key, entry in self.memory_cache.items():
                if current_time - entry.created_at > max_age:
                    keys_to_remove.append(key)
                    
            for key in keys_to_remove:
                entry = self.memory_cache.pop(key)
                self.current_size_bytes -= entry.size_bytes
                
            # Clear from disk cache
            if self.enable_disk_cache:
                for cache_file in self.cache_dir.glob("*.pkl"):
                    file_age = datetime.fromtimestamp(cache_file.stat().st_mtime)
                    if current_time - file_age > max_age:
                        cache_file.unlink()
                        
        logger.info(f"Cleared {len(keys_to_remove)} old cache entries")
        
    def optimize_cache(self):
        """Optimize cache based on usage patterns"""
        # Analyze access patterns
        access_stats = {}
        for key, entry in self.memory_cache.items():
            age = (datetime.now() - entry.created_at).total_seconds()
            if age > 0:
                access_rate = entry.access_count / age
                access_stats[key] = access_rate
                
        # Adjust priorities based on access rate
        for key, rate in access_stats.items():
            if key in self.memory_cache:
                # Increase priority for frequently accessed items
                if rate > 0.1:  # More than once per 10 seconds
                    self.memory_cache[key].priority = min(
                        self.memory_cache[key].priority * 1.2,
                        5.0
                    )
                elif rate < 0.01:  # Less than once per 100 seconds
                    self.memory_cache[key].priority = max(
                        self.memory_cache[key].priority * 0.8,
                        0.1
                    )
                    
    async def cleanup(self):
        """Clean up cache resources"""
        # Save important entries to disk before cleanup
        if self.enable_disk_cache:
            high_priority_entries = [
                entry for entry in self.memory_cache.values()
                if entry.priority > 1.5 and entry.access_count > 5
            ]
            
            for entry in high_priority_entries:
                await self._save_to_disk(entry.key, entry.data)
                
        # Clear memory cache
        self.memory_cache.clear()
        self.current_size_bytes = 0
        
        logger.info("Cache manager cleanup completed")