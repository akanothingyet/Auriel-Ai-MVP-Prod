"""
Intelligent Caching System - Checkpoint 12.2.3
===============================================

Redis-based intelligent caching for AI operations with cache key generation,
TTL management, cache invalidation strategies, and performance monitoring.
"""

import asyncio
import logging
import time
import json
import hashlib
import pickle
import gzip
from typing import Dict, Any, Optional, List, Union, Tuple, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import threading
from collections import defaultdict
import weakref

try:
    import redis.asyncio as redis
    import redis.exceptions
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None

logger = logging.getLogger(__name__)


class CacheStrategy(Enum):
    """Cache strategy types."""
    WRITE_THROUGH = "write_through"      # Write to cache and storage simultaneously
    WRITE_BEHIND = "write_behind"        # Write to cache first, storage later
    WRITE_AROUND = "write_around"        # Write directly to storage, bypass cache
    READ_THROUGH = "read_through"        # Read from cache, load from storage if miss
    CACHE_ASIDE = "cache_aside"          # Application manages cache


class CacheLevel(Enum):
    """Cache level priorities."""
    L1_MEMORY = "l1_memory"             # In-memory cache
    L2_REDIS = "l2_redis"               # Redis cache
    L3_DISK = "l3_disk"                 # Disk-based cache


class InvalidationStrategy(Enum):
    """Cache invalidation strategies."""
    TTL_BASED = "ttl_based"             # Time-based expiration
    EVENT_BASED = "event_based"         # Model update events
    SIZE_BASED = "size_based"           # LRU eviction
    MANUAL = "manual"                   # Manual invalidation
    HYBRID = "hybrid"                   # Combination of strategies


@dataclass
class CacheKey:
    """Intelligent cache key with metadata."""
    key: str
    category: str
    subcategory: str
    model_version: str
    input_hash: str
    created_at: str
    metadata: Dict[str, Any]
    
    def to_redis_key(self) -> str:
        """Convert to Redis key format."""
        return f"ai_cache:{self.category}:{self.subcategory}:{self.model_version}:{self.input_hash}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class CacheEntry:
    """Cache entry with metadata and statistics."""
    key: str
    value: Any
    created_at: str
    accessed_at: str
    access_count: int
    ttl_seconds: int
    size_bytes: int
    compression_ratio: float
    model_version: str
    confidence_score: Optional[float] = None
    quality_metrics: Optional[Dict[str, float]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary (excluding large value)."""
        result = asdict(self)
        result.pop('value', None)  # Don't include actual value in metadata
        return result
    
    @property
    def is_expired(self) -> bool:
        """Check if entry is expired."""
        if self.ttl_seconds <= 0:
            return False
        
        created = datetime.fromisoformat(self.created_at)
        expiry = created + timedelta(seconds=self.ttl_seconds)
        return datetime.utcnow() > expiry
    
    @property
    def age_seconds(self) -> int:
        """Get age in seconds."""
        created = datetime.fromisoformat(self.created_at)
        return int((datetime.utcnow() - created).total_seconds())


class CacheKeyGenerator:
    """Generates intelligent cache keys for AI operations."""
    
    def __init__(self):
        self.model_versions: Dict[str, str] = {}
        self.feature_extractors: Dict[str, Callable] = {}
    
    def register_model_version(self, model_name: str, version: str):
        """Register model version for cache key generation."""
        self.model_versions[model_name] = version
        logger.info(f"Registered model version: {model_name} -> {version}")
    
    def register_feature_extractor(self, operation_type: str, extractor: Callable):
        """Register feature extractor for specific operation types."""
        self.feature_extractors[operation_type] = extractor
        logger.info(f"Registered feature extractor for: {operation_type}")
    
    def generate_key(self, 
                    operation_type: str,
                    input_data: Any,
                    model_name: str,
                    **kwargs) -> CacheKey:
        """Generate intelligent cache key."""
        
        # Extract relevant features from input
        feature_extractor = self.feature_extractors.get(operation_type)
        if feature_extractor:
            features = feature_extractor(input_data, **kwargs)
        else:
            features = self._default_feature_extraction(input_data, **kwargs)
        
        # Create input hash from features
        input_hash = self._hash_features(features)
        
        # Get model version
        model_version = self.model_versions.get(model_name, "unknown")
        
        # Determine cache category and subcategory
        category, subcategory = self._categorize_operation(operation_type, **kwargs)
        
        cache_key = CacheKey(
            key=f"{category}_{subcategory}_{model_version}_{input_hash}",
            category=category,
            subcategory=subcategory,
            model_version=model_version,
            input_hash=input_hash,
            created_at=datetime.utcnow().isoformat(),
            metadata={
                'operation_type': operation_type,
                'model_name': model_name,
                'features': features,
                **kwargs
            }
        )
        
        return cache_key
    
    def _default_feature_extraction(self, input_data: Any, **kwargs) -> Dict[str, Any]:
        """Default feature extraction for cache key generation."""
        features = {}
        
        # Handle different input types
        if isinstance(input_data, str):
            # File path or text input
            if input_data.endswith(('.mp4', '.avi', '.mov', '.mkv')):
                # Video file
                features['file_path'] = input_data
                features['file_size'] = kwargs.get('file_size', 0)
                features['duration'] = kwargs.get('duration', 0)
                features['resolution'] = kwargs.get('resolution', '0x0')
            else:
                # Text input
                features['text_length'] = len(input_data)
                features['text_hash'] = hashlib.md5(input_data.encode()).hexdigest()[:16]
        
        elif isinstance(input_data, dict):
            # Dictionary input
            features['dict_keys'] = sorted(input_data.keys())
            features['dict_size'] = len(input_data)
        
        elif hasattr(input_data, 'shape'):
            # Array-like input (numpy, tensor)
            features['shape'] = str(input_data.shape)
            features['dtype'] = str(input_data.dtype) if hasattr(input_data, 'dtype') else 'unknown'
        
        # Add processing parameters
        features.update({
            'batch_size': kwargs.get('batch_size', 1),
            'quality_level': kwargs.get('quality_level', 'standard'),
            'platform_target': kwargs.get('platform_target', 'general')
        })
        
        return features
    
    def _hash_features(self, features: Dict[str, Any]) -> str:
        """Create hash from features dictionary."""
        # Sort features for consistent hashing
        sorted_features = json.dumps(features, sort_keys=True, default=str)
        return hashlib.md5(sorted_features.encode()).hexdigest()[:16]
    
    def _categorize_operation(self, operation_type: str, **kwargs) -> Tuple[str, str]:
        """Categorize operation for cache organization."""
        
        # Video processing operations
        if 'video' in operation_type.lower():
            if 'viral' in operation_type.lower():
                return 'video', 'viral_prediction'
            elif 'pattern' in operation_type.lower():
                return 'video', 'pattern_recognition'
            elif 'content' in operation_type.lower():
                return 'video', 'content_moderation'
            else:
                return 'video', 'general'
        
        # Audio processing operations
        elif 'audio' in operation_type.lower():
            if 'transcription' in operation_type.lower():
                return 'audio', 'transcription'
            elif 'emotion' in operation_type.lower():
                return 'audio', 'emotion_analysis'
            else:
                return 'audio', 'general'
        
        # Text processing operations
        elif 'text' in operation_type.lower():
            return 'text', 'nlp'
        
        # Image processing operations
        elif 'image' in operation_type.lower():
            return 'image', 'vision'
        
        # Default categorization
        else:
            return 'general', operation_type.lower()


class InMemoryCache:
    """High-speed in-memory cache (L1)."""
    
    def __init__(self, max_size_mb: int = 100):
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.cache: Dict[str, CacheEntry] = {}
        self.access_order: List[str] = []  # For LRU eviction
        self.current_size_bytes = 0
        self.lock = threading.RLock()
        
        # Statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'size_mb': 0
        }
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        with self.lock:
            if key in self.cache:
                entry = self.cache[key]
                
                # Check expiration
                if entry.is_expired:
                    self._remove_entry(key)
                    self.stats['misses'] += 1
                    return None
                
                # Update access info
                entry.accessed_at = datetime.utcnow().isoformat()
                entry.access_count += 1
                
                # Update LRU order
                if key in self.access_order:
                    self.access_order.remove(key)
                self.access_order.append(key)
                
                self.stats['hits'] += 1
                return entry.value
            
            self.stats['misses'] += 1
            return None
    
    def set(self, key: str, entry: CacheEntry) -> bool:
        """Set value in cache."""
        with self.lock:
            # Calculate entry size
            try:
                entry_size = len(pickle.dumps(entry.value))
                entry.size_bytes = entry_size
            except Exception:
                entry_size = 1024  # Estimate if pickle fails
                entry.size_bytes = entry_size
            
            # Check if entry fits
            if entry_size > self.max_size_bytes:
                logger.warning(f"Entry too large for memory cache: {entry_size} bytes")
                return False
            
            # Evict entries if needed
            while self.current_size_bytes + entry_size > self.max_size_bytes and self.access_order:
                self._evict_lru()
            
            # Remove existing entry if updating
            if key in self.cache:
                self._remove_entry(key)
            
            # Add new entry
            self.cache[key] = entry
            self.access_order.append(key)
            self.current_size_bytes += entry_size
            self.stats['size_mb'] = self.current_size_bytes / (1024 * 1024)
            
            return True
    
    def _remove_entry(self, key: str):
        """Remove entry from cache."""
        if key in self.cache:
            entry = self.cache[key]
            self.current_size_bytes -= entry.size_bytes
            del self.cache[key]
            
            if key in self.access_order:
                self.access_order.remove(key)
    
    def _evict_lru(self):
        """Evict least recently used entry."""
        if self.access_order:
            lru_key = self.access_order[0]
            self._remove_entry(lru_key)
            self.stats['evictions'] += 1
    
    def clear(self):
        """Clear all cache entries."""
        with self.lock:
            self.cache.clear()
            self.access_order.clear()
            self.current_size_bytes = 0
            self.stats['size_mb'] = 0
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self.lock:
            hit_rate = self.stats['hits'] / max(1, self.stats['hits'] + self.stats['misses'])
            return {
                **self.stats,
                'hit_rate': hit_rate,
                'entries': len(self.cache),
                'current_size_mb': self.current_size_bytes / (1024 * 1024)
            }


class RedisCache:
    """Redis-based distributed cache (L2)."""
    
    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        self.redis_url = redis_url
        self.redis_client: Optional[redis.Redis] = None
        self.connected = False
        
        # Compression settings
        self.compression_threshold = 1024  # Compress entries larger than 1KB
        self.compression_level = 6
        
        # Statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'errors': 0,
            'compressed_entries': 0
        }
    
    async def connect(self):
        """Connect to Redis."""
        if not REDIS_AVAILABLE:
            logger.error("Redis not available - install redis package")
            return False
        
        try:
            self.redis_client = redis.from_url(self.redis_url)
            await self.redis_client.ping()
            self.connected = True
            logger.info(f"Connected to Redis: {self.redis_url}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            return False
    
    async def disconnect(self):
        """Disconnect from Redis."""
        if self.redis_client:
            await self.redis_client.close()
            self.connected = False
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from Redis cache."""
        if not self.connected:
            return None
        
        try:
            # Get data and metadata
            redis_key = f"ai_cache:data:{key}"
            meta_key = f"ai_cache:meta:{key}"
            
            data_bytes = await self.redis_client.get(redis_key)
            meta_data = await self.redis_client.get(meta_key)
            
            if data_bytes is None or meta_data is None:
                self.stats['misses'] += 1
                return None
            
            # Parse metadata
            metadata = json.loads(meta_data)
            
            # Check expiration
            if metadata.get('ttl_seconds', 0) > 0:
                created_at = datetime.fromisoformat(metadata['created_at'])
                expiry = created_at + timedelta(seconds=metadata['ttl_seconds'])
                if datetime.utcnow() > expiry:
                    await self.delete(key)
                    self.stats['misses'] += 1
                    return None
            
            # Decompress if needed
            if metadata.get('compressed', False):
                data_bytes = gzip.decompress(data_bytes)
            
            # Deserialize value
            value = pickle.loads(data_bytes)
            
            # Update access statistics
            await self._update_access_stats(meta_key, metadata)
            
            self.stats['hits'] += 1
            return value
            
        except Exception as e:
            logger.error(f"Redis get error for key {key}: {e}")
            self.stats['errors'] += 1
            return None
    
    async def set(self, key: str, entry: CacheEntry) -> bool:
        """Set value in Redis cache."""
        if not self.connected:
            return False
        
        try:
            # Serialize value
            data_bytes = pickle.dumps(entry.value)
            
            # Compress if large enough
            compressed = False
            if len(data_bytes) > self.compression_threshold:
                compressed_data = gzip.compress(data_bytes, compresslevel=self.compression_level)
                if len(compressed_data) < len(data_bytes):
                    data_bytes = compressed_data
                    compressed = True
                    entry.compression_ratio = len(compressed_data) / len(data_bytes)
                    self.stats['compressed_entries'] += 1
            
            entry.size_bytes = len(data_bytes)
            
            # Prepare metadata
            metadata = {
                **entry.to_dict(),
                'compressed': compressed,
                'original_size': entry.size_bytes,
                'redis_key': key
            }
            
            # Store data and metadata
            redis_key = f"ai_cache:data:{key}"
            meta_key = f"ai_cache:meta:{key}"
            
            # Use pipeline for atomic operation
            pipe = self.redis_client.pipeline()
            
            # Set data with TTL if specified
            if entry.ttl_seconds > 0:
                pipe.setex(redis_key, entry.ttl_seconds, data_bytes)
                pipe.setex(meta_key, entry.ttl_seconds, json.dumps(metadata))
            else:
                pipe.set(redis_key, data_bytes)
                pipe.set(meta_key, json.dumps(metadata))
            
            await pipe.execute()
            
            self.stats['sets'] += 1
            return True
            
        except Exception as e:
            logger.error(f"Redis set error for key {key}: {e}")
            self.stats['errors'] += 1
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete entry from Redis cache."""
        if not self.connected:
            return False
        
        try:
            redis_key = f"ai_cache:data:{key}"
            meta_key = f"ai_cache:meta:{key}"
            
            result = await self.redis_client.delete(redis_key, meta_key)
            return result > 0
            
        except Exception as e:
            logger.error(f"Redis delete error for key {key}: {e}")
            self.stats['errors'] += 1
            return False
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate all keys matching pattern."""
        if not self.connected:
            return 0
        
        try:
            # Find matching keys
            data_pattern = f"ai_cache:data:{pattern}"
            meta_pattern = f"ai_cache:meta:{pattern}"
            
            data_keys = []
            meta_keys = []
            
            async for key in self.redis_client.scan_iter(match=data_pattern):
                data_keys.append(key)
            
            async for key in self.redis_client.scan_iter(match=meta_pattern):
                meta_keys.append(key)
            
            # Delete keys
            if data_keys or meta_keys:
                await self.redis_client.delete(*(data_keys + meta_keys))
            
            return len(data_keys)
            
        except Exception as e:
            logger.error(f"Redis pattern invalidation error: {e}")
            self.stats['errors'] += 1
            return 0
    
    async def _update_access_stats(self, meta_key: str, metadata: Dict[str, Any]):
        """Update access statistics."""
        try:
            metadata['accessed_at'] = datetime.utcnow().isoformat()
            metadata['access_count'] = metadata.get('access_count', 0) + 1
            
            await self.redis_client.set(meta_key, json.dumps(metadata))
        except Exception:
            pass  # Non-critical operation
    
    async def get_cache_info(self) -> Dict[str, Any]:
        """Get Redis cache information."""
        if not self.connected:
            return {}
        
        try:
            info = await self.redis_client.info()
            memory_info = info.get('memory', {})
            
            # Count cache entries
            entry_count = 0
            async for _ in self.redis_client.scan_iter(match="ai_cache:data:*"):
                entry_count += 1
            
            return {
                'connected': True,
                'entries': entry_count,
                'memory_used_mb': memory_info.get('used_memory', 0) / (1024 * 1024),
                'memory_peak_mb': memory_info.get('used_memory_peak', 0) / (1024 * 1024),
                'stats': self.stats
            }
            
        except Exception as e:
            logger.error(f"Error getting Redis info: {e}")
            return {'connected': False, 'error': str(e)}
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        hit_rate = self.stats['hits'] / max(1, self.stats['hits'] + self.stats['misses'])
        return {
            **self.stats,
            'hit_rate': hit_rate,
            'connected': self.connected
        }


class IntelligentCache:
    """Multi-level intelligent cache system."""
    
    def __init__(self,
                 redis_url: str = "redis://localhost:6379/0",
                 memory_cache_size_mb: int = 100,
                 default_ttl_seconds: int = 3600,
                 enable_compression: bool = True):
        
        self.key_generator = CacheKeyGenerator()
        self.memory_cache = InMemoryCache(memory_cache_size_mb)
        self.redis_cache = RedisCache(redis_url)
        
        self.default_ttl_seconds = default_ttl_seconds
        self.enable_compression = enable_compression
        
        # Cache levels priority
        self.cache_levels = [
            (CacheLevel.L1_MEMORY, self.memory_cache),
            (CacheLevel.L2_REDIS, self.redis_cache)
        ]
        
        # Invalidation strategies
        self.invalidation_handlers: Dict[str, List[Callable]] = defaultdict(list)
        
        # Global statistics
        self.global_stats = {
            'total_gets': 0,
            'total_sets': 0,
            'l1_hits': 0,
            'l2_hits': 0,
            'misses': 0,
            'invalidations': 0
        }
        
        logger.info("Intelligent cache system initialized")
    
    async def initialize(self):
        """Initialize cache system."""
        # Connect to Redis
        await self.redis_cache.connect()
        
        # Register default feature extractors
        self._register_default_extractors()
        
        logger.info("Cache system initialized successfully")
    
    async def get(self, 
                 operation_type: str,
                 input_data: Any,
                 model_name: str,
                 **kwargs) -> Optional[Any]:
        """Get cached result for operation."""
        
        self.global_stats['total_gets'] += 1
        
        # Generate cache key
        cache_key = self.key_generator.generate_key(
            operation_type, input_data, model_name, **kwargs
        )
        
        # Try each cache level
        for level, cache in self.cache_levels:
            try:
                if level == CacheLevel.L1_MEMORY:
                    value = cache.get(cache_key.key)
                elif level == CacheLevel.L2_REDIS:
                    value = await cache.get(cache_key.key)
                else:
                    continue
                
                if value is not None:
                    if level == CacheLevel.L1_MEMORY:
                        self.global_stats['l1_hits'] += 1
                    elif level == CacheLevel.L2_REDIS:
                        self.global_stats['l2_hits'] += 1
                        # Promote to L1 cache
                        await self._promote_to_l1(cache_key.key, value)
                    
                    logger.debug(f"Cache hit for {operation_type} at {level.value}")
                    return value
                    
            except Exception as e:
                logger.error(f"Cache get error at {level.value}: {e}")
        
        self.global_stats['misses'] += 1
        logger.debug(f"Cache miss for {operation_type}")
        return None
    
    async def set(self,
                 operation_type: str,
                 input_data: Any,
                 model_name: str,
                 result: Any,
                 ttl_seconds: Optional[int] = None,
                 confidence_score: Optional[float] = None,
                 **kwargs) -> bool:
        """Set cached result for operation."""
        
        self.global_stats['total_sets'] += 1
        
        # Generate cache key
        cache_key = self.key_generator.generate_key(
            operation_type, input_data, model_name, **kwargs
        )
        
        # Create cache entry
        entry = CacheEntry(
            key=cache_key.key,
            value=result,
            created_at=datetime.utcnow().isoformat(),
            accessed_at=datetime.utcnow().isoformat(),
            access_count=1,
            ttl_seconds=ttl_seconds or self.default_ttl_seconds,
            size_bytes=0,  # Will be calculated by cache implementation
            compression_ratio=1.0,
            model_version=cache_key.model_version,
            confidence_score=confidence_score
        )
        
        # Store in all cache levels
        success = True
        
        # L1 Memory Cache
        try:
            l1_success = self.memory_cache.set(cache_key.key, entry)
            if not l1_success:
                logger.debug(f"Failed to store in L1 cache: {cache_key.key}")
        except Exception as e:
            logger.error(f"L1 cache set error: {e}")
            success = False
        
        # L2 Redis Cache
        try:
            l2_success = await self.redis_cache.set(cache_key.key, entry)
            if not l2_success:
                logger.debug(f"Failed to store in L2 cache: {cache_key.key}")
        except Exception as e:
            logger.error(f"L2 cache set error: {e}")
            success = False
        
        if success:
            logger.debug(f"Cached result for {operation_type}")
        
        return success
    
    async def invalidate(self, 
                        operation_type: Optional[str] = None,
                        model_name: Optional[str] = None,
                        pattern: Optional[str] = None) -> int:
        """Invalidate cache entries."""
        
        self.global_stats['invalidations'] += 1
        total_invalidated = 0
        
        if pattern:
            # Use provided pattern
            invalidation_pattern = pattern
        else:
            # Build pattern from parameters
            parts = ["*"]
            if operation_type:
                parts.append(operation_type)
            if model_name:
                parts.append(model_name)
            invalidation_pattern = ":".join(parts)
        
        # Invalidate from all cache levels
        
        # L1 Memory Cache
        try:
            # Memory cache doesn't support pattern matching, so clear all if pattern is general
            if pattern == "*" or (not operation_type and not model_name):
                self.memory_cache.clear()
                logger.info("Cleared all L1 cache entries")
        except Exception as e:
            logger.error(f"L1 cache invalidation error: {e}")
        
        # L2 Redis Cache
        try:
            redis_invalidated = await self.redis_cache.invalidate_pattern(invalidation_pattern)
            total_invalidated += redis_invalidated
            logger.info(f"Invalidated {redis_invalidated} entries from Redis cache")
        except Exception as e:
            logger.error(f"Redis cache invalidation error: {e}")
        
        # Trigger registered invalidation handlers
        for handler in self.invalidation_handlers.get(operation_type or 'all', []):
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(operation_type, model_name, pattern)
                else:
                    handler(operation_type, model_name, pattern)
            except Exception as e:
                logger.error(f"Invalidation handler error: {e}")
        
        return total_invalidated
    
    async def _promote_to_l1(self, key: str, value: Any):
        """Promote Redis cache hit to L1 memory cache."""
        try:
            # Create temporary entry for L1
            entry = CacheEntry(
                key=key,
                value=value,
                created_at=datetime.utcnow().isoformat(),
                accessed_at=datetime.utcnow().isoformat(),
                access_count=1,
                ttl_seconds=self.default_ttl_seconds,
                size_bytes=0,
                compression_ratio=1.0,
                model_version="promoted"
            )
            
            self.memory_cache.set(key, entry)
        except Exception as e:
            logger.debug(f"Failed to promote to L1: {e}")
    
    def register_invalidation_handler(self, operation_type: str, handler: Callable):
        """Register invalidation handler for operation type."""
        self.invalidation_handlers[operation_type].append(handler)
        logger.info(f"Registered invalidation handler for {operation_type}")
    
    def register_model_version(self, model_name: str, version: str):
        """Register model version for cache key generation."""
        self.key_generator.register_model_version(model_name, version)
        
        # Invalidate old cache entries for this model
        asyncio.create_task(self.invalidate(model_name=model_name))
    
    def _register_default_extractors(self):
        """Register default feature extractors."""
        
        def video_extractor(video_path: str, **kwargs) -> Dict[str, Any]:
            """Extract features from video file path."""
            import os
            return {
                'file_path': video_path,
                'file_size': os.path.getsize(video_path) if os.path.exists(video_path) else 0,
                'duration': kwargs.get('duration', 0),
                'resolution': kwargs.get('resolution', '0x0'),
                'fps': kwargs.get('fps', 0),
                'platform_target': kwargs.get('platform_target', 'general')
            }
        
        def text_extractor(text: str, **kwargs) -> Dict[str, Any]:
            """Extract features from text input."""
            return {
                'text_length': len(text),
                'text_hash': hashlib.md5(text.encode()).hexdigest()[:16],
                'language': kwargs.get('language', 'en'),
                'processing_mode': kwargs.get('processing_mode', 'standard')
            }
        
        self.key_generator.register_feature_extractor('video_processing', video_extractor)
        self.key_generator.register_feature_extractor('text_processing', text_extractor)
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get comprehensive cache performance metrics."""
        
        # Get individual cache stats
        l1_stats = self.memory_cache.get_stats()
        l2_stats = self.redis_cache.get_stats()
        
        # Calculate overall hit rate
        total_requests = self.global_stats['total_gets']
        total_hits = self.global_stats['l1_hits'] + self.global_stats['l2_hits']
        overall_hit_rate = total_hits / max(1, total_requests)
        
        return {
            'global_stats': {
                **self.global_stats,
                'overall_hit_rate': overall_hit_rate
            },
            'l1_memory_cache': l1_stats,
            'l2_redis_cache': l2_stats,
            'cache_efficiency': {
                'l1_hit_rate': self.global_stats['l1_hits'] / max(1, total_requests),
                'l2_hit_rate': self.global_stats['l2_hits'] / max(1, total_requests),
                'miss_rate': self.global_stats['misses'] / max(1, total_requests)
            }
        }
    
    async def optimize_cache(self):
        """Optimize cache performance."""
        logger.info("Starting cache optimization")
        
        # Get current metrics
        metrics = await self.get_performance_metrics()
        
        # Optimize based on hit rates and usage patterns
        if metrics['cache_efficiency']['l1_hit_rate'] < 0.3:
            logger.info("Low L1 hit rate detected - consider increasing memory cache size")
        
        if metrics['cache_efficiency']['miss_rate'] > 0.5:
            logger.info("High miss rate detected - consider reviewing caching strategy")
        
        # Cleanup expired entries from Redis
        try:
            await self.redis_cache.invalidate_pattern("ai_cache:data:*")
            logger.info("Cleaned up Redis cache")
        except Exception as e:
            logger.error(f"Redis cleanup error: {e}")
    
    async def cleanup(self):
        """Cleanup cache resources."""
        logger.info("Cleaning up cache system")
        
        # Clear memory cache
        self.memory_cache.clear()
        
        # Disconnect from Redis
        await self.redis_cache.disconnect()
        
        logger.info("Cache cleanup completed")


# Integration decorator for automatic caching
def cache_ai_result(operation_type: str, 
                   model_name: str,
                   ttl_seconds: int = 3600,
                   cache_instance: Optional[IntelligentCache] = None):
    """Decorator for automatic AI result caching."""
    
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            # Get or create cache instance
            cache = cache_instance or getattr(func, '_cache', None)
            if not cache:
                logger.warning("No cache instance available for caching")
                return await func(*args, **kwargs)
            
            # Extract input data (assume first argument is main input)
            input_data = args[0] if args else kwargs.get('input_data', 'unknown')
            
            # Try to get from cache
            cached_result = await cache.get(operation_type, input_data, model_name, **kwargs)
            if cached_result is not None:
                return cached_result
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Cache result
            confidence = kwargs.get('confidence_score')
            await cache.set(operation_type, input_data, model_name, result, 
                          ttl_seconds=ttl_seconds, confidence_score=confidence, **kwargs)
            
            return result
        
        def sync_wrapper(*args, **kwargs):
            # For sync functions, we can't easily integrate async cache
            logger.warning(f"Sync function {func.__name__} called with cache decorator - caching disabled")
            return func(*args, **kwargs)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


# Utility functions
async def create_intelligent_cache(redis_url: str = "redis://localhost:6379/0",
                                 memory_size_mb: int = 100) -> IntelligentCache:
    """Create and initialize intelligent cache system."""
    cache = IntelligentCache(
        redis_url=redis_url,
        memory_cache_size_mb=memory_size_mb
    )
    await cache.initialize()
    return cache