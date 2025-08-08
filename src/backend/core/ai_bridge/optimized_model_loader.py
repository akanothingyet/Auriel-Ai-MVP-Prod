"""
Optimized AI Model Loading and Caching System - Checkpoint 15.4.1
==================================================================

Advanced model loading optimization with intelligent preloading, multi-level caching,
cache optimization policies, and comprehensive performance monitoring for AI operations.
"""

import asyncio
import logging
import time
import threading
import pickle
import gzip
import hashlib
import gc
import psutil
from typing import Dict, Any, Optional, List, Callable, Union, Tuple, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import json
import weakref
import numpy as np
import torch
import sqlite3
from pathlib import Path
import concurrent.futures
from statistics import mean, stdev

logger = logging.getLogger(__name__)


class ModelPriority(Enum):
    """Model loading priority levels."""
    CRITICAL = 1    # Always keep loaded (core functions)
    HIGH = 2        # Frequently used models
    MEDIUM = 3      # Moderately used models
    LOW = 4         # Rarely used models
    BACKGROUND = 5  # Only load when specifically needed


class CacheLevel(Enum):
    """Multi-level cache hierarchy."""
    L1_MEMORY = "l1_memory"         # Hot in-memory cache
    L2_GPU_MEMORY = "l2_gpu_memory" # GPU memory cache
    L3_COMPRESSED = "l3_compressed" # Compressed memory cache
    L4_DISK = "l4_disk"            # SSD/disk cache
    L5_COLD_STORAGE = "l5_cold"    # Cold storage/network


class PreloadingStrategy(Enum):
    """Model preloading strategies."""
    STARTUP = "startup"             # Load at system startup
    PREDICTIVE = "predictive"       # Load based on usage prediction
    DEMAND_BASED = "demand_based"   # Load when demand threshold reached
    TIME_BASED = "time_based"       # Load at specific times
    PATTERN_BASED = "pattern_based" # Load based on usage patterns


@dataclass
class ModelUsagePattern:
    """Tracks model usage patterns for intelligent preloading."""
    model_id: str
    hourly_usage: List[int] = field(default_factory=lambda: [0] * 24)
    daily_usage: List[int] = field(default_factory=lambda: [0] * 7)
    peak_hours: List[int] = field(default_factory=list)
    avg_session_duration: float = 0.0
    concurrent_usage_avg: float = 0.0
    last_updated: Optional[datetime] = None
    prediction_accuracy: float = 0.0
    
    def update_usage(self, hour: int, day: int, duration: float):
        """Update usage statistics."""
        self.hourly_usage[hour] += 1
        self.daily_usage[day] += 1
        self.avg_session_duration = (self.avg_session_duration + duration) / 2
        self.last_updated = datetime.now()
        self._update_peak_hours()
    
    def _update_peak_hours(self):
        """Update peak hours based on usage."""
        avg_usage = mean(self.hourly_usage)
        std_usage = stdev(self.hourly_usage) if len(set(self.hourly_usage)) > 1 else 0
        threshold = avg_usage + std_usage
        self.peak_hours = [i for i, usage in enumerate(self.hourly_usage) if usage > threshold]


@dataclass
class CacheEntry:
    """Enhanced cache entry with multi-level support."""
    model_id: str
    model_data: Any
    cache_level: CacheLevel
    created_at: datetime
    last_accessed: datetime
    access_count: int
    memory_size: int
    compression_ratio: float = 1.0
    load_time: float = 0.0
    hit_rate: float = 0.0
    eviction_score: float = 0.0
    
    def update_access(self):
        """Update access statistics."""
        self.last_accessed = datetime.now()
        self.access_count += 1
        self.hit_rate = self.access_count / max(1, (datetime.now() - self.created_at).total_seconds() / 3600)


class OptimizedModelLoader:
    """
    Advanced AI model loading and caching system with intelligent preloading,
    multi-level caching, and comprehensive performance optimization.
    """
    
    def __init__(self, 
                 cache_root: str = "./cache/models",
                 max_memory_mb: int = 4096,
                 max_gpu_memory_mb: int = 8192,
                 preload_enabled: bool = True):
        
        self.cache_root = Path(cache_root)
        self.cache_root.mkdir(parents=True, exist_ok=True)
        
        # Memory limits
        self.max_memory_mb = max_memory_mb
        self.max_gpu_memory_mb = max_gpu_memory_mb
        self.preload_enabled = preload_enabled
        
        # Multi-level cache storage
        self.l1_cache: Dict[str, CacheEntry] = {}  # Hot memory cache
        self.l2_gpu_cache: Dict[str, CacheEntry] = {}  # GPU memory cache
        self.l3_compressed_cache: Dict[str, CacheEntry] = {}  # Compressed cache
        self.l4_disk_cache: Dict[str, str] = {}  # Disk cache (paths)
        
        # Cache access tracking
        self.cache_locks = {
            CacheLevel.L1_MEMORY: threading.RLock(),
            CacheLevel.L2_GPU_MEMORY: threading.RLock(),
            CacheLevel.L3_COMPRESSED: threading.RLock(),
            CacheLevel.L4_DISK: threading.RLock()
        }
        
        # Usage pattern tracking
        self.usage_patterns: Dict[str, ModelUsagePattern] = {}
        self.usage_db_path = self.cache_root / "usage_patterns.db"
        self.access_history: deque = deque(maxlen=10000)
        
        # Preloading system
        self.preload_queue: asyncio.Queue = asyncio.Queue()
        self.preload_executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)
        self.preload_scheduler = None
        
        # Performance monitoring
        self.performance_metrics = {
            'cache_hits_l1': 0,
            'cache_hits_l2': 0,
            'cache_hits_l3': 0,
            'cache_hits_l4': 0,
            'cache_misses': 0,
            'evictions': 0,
            'preloads': 0,
            'avg_load_time': 0.0,
            'memory_usage_mb': 0.0,
            'gpu_memory_usage_mb': 0.0,
            'compression_savings_mb': 0.0
        }
        
        # Model metadata registry
        self.model_registry: Dict[str, Dict[str, Any]] = {}
        self.dependency_graph: Dict[str, Set[str]] = {}
        
        # Cache optimization policies
        self.eviction_policy = "lru_with_priority"  # LRU with priority weighting
        self.compression_threshold_mb = 100  # Compress models larger than this
        self.preload_threshold = 0.7  # Preload when prediction confidence > 70%
        
        # Initialize database
        self._init_usage_database()
        
        # Start background optimization
        if self.preload_enabled:
            self._start_background_optimization()
    
    def _init_usage_database(self):
        """Initialize SQLite database for usage pattern tracking."""
        try:
            conn = sqlite3.connect(str(self.usage_db_path))
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS model_usage (
                    model_id TEXT PRIMARY KEY,
                    hourly_usage TEXT,
                    daily_usage TEXT,
                    peak_hours TEXT,
                    avg_session_duration REAL,
                    concurrent_usage_avg REAL,
                    prediction_accuracy REAL,
                    last_updated TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS access_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model_id TEXT,
                    timestamp TEXT,
                    cache_level TEXT,
                    load_time REAL,
                    memory_size INTEGER
                )
            ''')
            
            conn.commit()
            conn.close()
            
            # Load existing usage patterns
            self._load_usage_patterns()
            
        except Exception as e:
            logger.error(f"Failed to initialize usage database: {e}")
    
    def _load_usage_patterns(self):
        """Load usage patterns from database."""
        try:
            conn = sqlite3.connect(str(self.usage_db_path))
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM model_usage')
            rows = cursor.fetchall()
            
            for row in rows:
                model_id = row[0]
                pattern = ModelUsagePattern(
                    model_id=model_id,
                    hourly_usage=json.loads(row[1]),
                    daily_usage=json.loads(row[2]),
                    peak_hours=json.loads(row[3]),
                    avg_session_duration=row[4],
                    concurrent_usage_avg=row[5],
                    prediction_accuracy=row[6],
                    last_updated=datetime.fromisoformat(row[7]) if row[7] else None
                )
                self.usage_patterns[model_id] = pattern
            
            conn.close()
            logger.info(f"Loaded {len(self.usage_patterns)} usage patterns")
            
        except Exception as e:
            logger.error(f"Failed to load usage patterns: {e}")
    
    def _save_usage_patterns(self):
        """Save usage patterns to database."""
        try:
            conn = sqlite3.connect(str(self.usage_db_path))
            cursor = conn.cursor()
            
            for pattern in self.usage_patterns.values():
                cursor.execute('''
                    INSERT OR REPLACE INTO model_usage 
                    (model_id, hourly_usage, daily_usage, peak_hours, 
                     avg_session_duration, concurrent_usage_avg, prediction_accuracy, last_updated)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    pattern.model_id,
                    json.dumps(pattern.hourly_usage),
                    json.dumps(pattern.daily_usage),
                    json.dumps(pattern.peak_hours),
                    pattern.avg_session_duration,
                    pattern.concurrent_usage_avg,
                    pattern.prediction_accuracy,
                    pattern.last_updated.isoformat() if pattern.last_updated else None
                ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to save usage patterns: {e}")
    
    def register_model(self, 
                      model_id: str, 
                      model_class: str,
                      priority: ModelPriority,
                      dependencies: Optional[List[str]] = None,
                      preload_strategy: PreloadingStrategy = PreloadingStrategy.DEMAND_BASED,
                      memory_estimate_mb: int = 100) -> bool:
        """Register a model with metadata and loading preferences."""
        try:
            self.model_registry[model_id] = {
                'model_class': model_class,
                'priority': priority,
                'dependencies': dependencies or [],
                'preload_strategy': preload_strategy,
                'memory_estimate_mb': memory_estimate_mb,
                'registered_at': datetime.now(),
                'load_count': 0,
                'avg_load_time': 0.0
            }
            
            # Update dependency graph
            if dependencies:
                self.dependency_graph[model_id] = set(dependencies)
            
            # Initialize usage pattern if not exists
            if model_id not in self.usage_patterns:
                self.usage_patterns[model_id] = ModelUsagePattern(model_id=model_id)
            
            logger.info(f"Registered model {model_id} with priority {priority.name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to register model {model_id}: {e}")
            return False
    
    async def load_model(self, 
                        model_id: str, 
                        force_reload: bool = False,
                        preferred_cache_level: Optional[CacheLevel] = None) -> Optional[Any]:
        """
        Load model with intelligent caching and optimization.
        
        Args:
            model_id: Unique model identifier
            force_reload: Force reload from source
            preferred_cache_level: Preferred cache level to load from
            
        Returns:
            Loaded model or None if failed
        """
        start_time = time.time()
        
        try:
            # Record access for pattern learning
            self._record_access(model_id)
            
            # Check cache hierarchy unless force reload
            if not force_reload:
                model = await self._check_cache_hierarchy(model_id, preferred_cache_level)
                if model is not None:
                    load_time = time.time() - start_time
                    self._update_performance_metrics('cache_hit', load_time)
                    return model
            
            # Load from source and cache
            model = await self._load_from_source(model_id)
            if model is not None:
                # Cache at optimal level
                await self._cache_model(model_id, model)
                
                load_time = time.time() - start_time
                self._update_performance_metrics('cache_miss', load_time)
                
                # Update model registry
                if model_id in self.model_registry:
                    reg = self.model_registry[model_id]
                    reg['load_count'] += 1
                    reg['avg_load_time'] = (reg['avg_load_time'] + load_time) / 2
                
                # Trigger dependent model preloading
                await self._trigger_dependent_preloading(model_id)
                
                return model
            
            self.performance_metrics['cache_misses'] += 1
            return None
            
        except Exception as e:
            logger.error(f"Failed to load model {model_id}: {e}")
            self.performance_metrics['cache_misses'] += 1
            return None
    
    async def _check_cache_hierarchy(self, 
                                    model_id: str, 
                                    preferred_level: Optional[CacheLevel] = None) -> Optional[Any]:
        """Check cache hierarchy for model, starting from fastest level."""
        
        # Define cache check order (fastest to slowest)
        cache_order = [
            (CacheLevel.L1_MEMORY, self.l1_cache),
            (CacheLevel.L2_GPU_MEMORY, self.l2_gpu_cache),
            (CacheLevel.L3_COMPRESSED, self.l3_compressed_cache),
            (CacheLevel.L4_DISK, self.l4_disk_cache)
        ]
        
        # If preferred level specified, check that first
        if preferred_level:
            cache_order = [(level, cache) for level, cache in cache_order if level == preferred_level] + \
                         [(level, cache) for level, cache in cache_order if level != preferred_level]
        
        for cache_level, cache_dict in cache_order:
            try:
                with self.cache_locks[cache_level]:
                    if model_id in cache_dict:
                        if cache_level == CacheLevel.L4_DISK:
                            # Load from disk
                            model = await self._load_from_disk(cache_dict[model_id])
                        elif cache_level == CacheLevel.L3_COMPRESSED:
                            # Decompress from L3
                            entry = cache_dict[model_id]
                            model = self._decompress_model(entry.model_data)
                        else:
                            # Direct access from L1/L2
                            entry = cache_dict[model_id]
                            model = entry.model_data
                            entry.update_access()
                        
                        if model is not None:
                            # Promote to faster cache level if beneficial
                            if cache_level != CacheLevel.L1_MEMORY:
                                await self._promote_to_faster_cache(model_id, model, cache_level)
                            
                            # Update performance metrics
                            if cache_level == CacheLevel.L1_MEMORY:
                                self.performance_metrics['cache_hits_l1'] += 1
                            elif cache_level == CacheLevel.L2_GPU_MEMORY:
                                self.performance_metrics['cache_hits_l2'] += 1
                            elif cache_level == CacheLevel.L3_COMPRESSED:
                                self.performance_metrics['cache_hits_l3'] += 1
                            elif cache_level == CacheLevel.L4_DISK:
                                self.performance_metrics['cache_hits_l4'] += 1
                            
                            return model
                            
            except Exception as e:
                logger.warning(f"Error checking {cache_level.value} cache for {model_id}: {e}")
                continue
        
        return None
    
    async def _load_from_source(self, model_id: str) -> Optional[Any]:
        """Load model from original source."""
        try:
            # This would be implemented to load from the actual model source
            # For now, simulate loading time and return a mock model
            
            if model_id not in self.model_registry:
                logger.error(f"Model {model_id} not registered")
                return None
            
            reg = self.model_registry[model_id]
            model_class = reg['model_class']
            
            # Simulate loading time based on model size
            load_time = reg['memory_estimate_mb'] / 1000.0  # Rough estimate
            await asyncio.sleep(min(load_time, 2.0))  # Cap at 2 seconds for simulation
            
            # Create mock model (in real implementation, would load actual model)
            mock_model = {
                'model_id': model_id,
                'model_class': model_class,
                'loaded_at': datetime.now(),
                'memory_size': reg['memory_estimate_mb'] * 1024 * 1024,  # Convert to bytes
                'version': '1.0.0'
            }
            
            logger.info(f"Loaded model {model_id} from source in {load_time:.2f}s")
            return mock_model
            
        except Exception as e:
            logger.error(f"Failed to load model {model_id} from source: {e}")
            return None
    
    async def _cache_model(self, model_id: str, model: Any):
        """Cache model at optimal level based on usage patterns and memory constraints."""
        try:
            model_size = self._estimate_model_size(model)
            
            # Determine optimal cache level
            optimal_level = self._determine_optimal_cache_level(model_id, model_size)
            
            # Create cache entry
            entry = CacheEntry(
                model_id=model_id,
                model_data=model,
                cache_level=optimal_level,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                access_count=1,
                memory_size=model_size,
                load_time=0.0
            )
            
            # Cache at determined level
            if optimal_level == CacheLevel.L1_MEMORY:
                await self._cache_l1_memory(model_id, entry)
            elif optimal_level == CacheLevel.L2_GPU_MEMORY:
                await self._cache_l2_gpu(model_id, entry)
            elif optimal_level == CacheLevel.L3_COMPRESSED:
                await self._cache_l3_compressed(model_id, entry)
            elif optimal_level == CacheLevel.L4_DISK:
                await self._cache_l4_disk(model_id, entry)
            
            logger.debug(f"Cached model {model_id} at level {optimal_level.value}")
            
        except Exception as e:
            logger.error(f"Failed to cache model {model_id}: {e}")
    
    def _determine_optimal_cache_level(self, model_id: str, model_size: int) -> CacheLevel:
        """Determine optimal cache level based on usage patterns and constraints."""
        
        # Get usage pattern
        pattern = self.usage_patterns.get(model_id)
        priority = ModelPriority.MEDIUM
        
        if model_id in self.model_registry:
            priority = self.model_registry[model_id]['priority']
        
        # Critical and high priority models go to L1 if space available
        if priority in [ModelPriority.CRITICAL, ModelPriority.HIGH]:
            if self._get_cache_usage_mb(CacheLevel.L1_MEMORY) + model_size / (1024*1024) < self.max_memory_mb * 0.8:
                return CacheLevel.L1_MEMORY
        
        # Frequently accessed models to L1 or L2
        if pattern and len(pattern.peak_hours) > 4:  # High usage model
            if self._get_cache_usage_mb(CacheLevel.L1_MEMORY) + model_size / (1024*1024) < self.max_memory_mb:
                return CacheLevel.L1_MEMORY
            elif torch.cuda.is_available() and self._get_cache_usage_mb(CacheLevel.L2_GPU_MEMORY) + model_size / (1024*1024) < self.max_gpu_memory_mb:
                return CacheLevel.L2_GPU_MEMORY
        
        # Large models to compressed cache if beneficial
        if model_size > self.compression_threshold_mb * 1024 * 1024:
            return CacheLevel.L3_COMPRESSED
        
        # Default to L1 if space available, otherwise L4
        if self._get_cache_usage_mb(CacheLevel.L1_MEMORY) + model_size / (1024*1024) < self.max_memory_mb:
            return CacheLevel.L1_MEMORY
        
        return CacheLevel.L4_DISK
    
    async def _cache_l1_memory(self, model_id: str, entry: CacheEntry):
        """Cache model in L1 memory cache."""
        with self.cache_locks[CacheLevel.L1_MEMORY]:
            # Check if eviction needed
            while (self._get_cache_usage_mb(CacheLevel.L1_MEMORY) + 
                   entry.memory_size / (1024*1024) > self.max_memory_mb):
                await self._evict_from_cache(CacheLevel.L1_MEMORY)
            
            self.l1_cache[model_id] = entry
    
    async def _cache_l2_gpu(self, model_id: str, entry: CacheEntry):
        """Cache model in L2 GPU memory cache."""
        if not torch.cuda.is_available():
            # Fallback to L1
            await self._cache_l1_memory(model_id, entry)
            return
        
        with self.cache_locks[CacheLevel.L2_GPU_MEMORY]:
            # Check if eviction needed
            while (self._get_cache_usage_mb(CacheLevel.L2_GPU_MEMORY) + 
                   entry.memory_size / (1024*1024) > self.max_gpu_memory_mb):
                await self._evict_from_cache(CacheLevel.L2_GPU_MEMORY)
            
            # Move model to GPU if it's a torch model
            if hasattr(entry.model_data, 'cuda'):
                entry.model_data = entry.model_data.cuda()
            
            self.l2_gpu_cache[model_id] = entry
    
    async def _cache_l3_compressed(self, model_id: str, entry: CacheEntry):
        """Cache model in L3 compressed cache."""
        with self.cache_locks[CacheLevel.L3_COMPRESSED]:
            # Compress model data
            compressed_data = self._compress_model(entry.model_data)
            original_size = entry.memory_size
            compressed_size = len(compressed_data)
            
            entry.model_data = compressed_data
            entry.memory_size = compressed_size
            entry.compression_ratio = original_size / compressed_size
            entry.cache_level = CacheLevel.L3_COMPRESSED
            
            self.l3_compressed_cache[model_id] = entry
            
            # Update performance metrics
            self.performance_metrics['compression_savings_mb'] += (original_size - compressed_size) / (1024*1024)
    
    async def _cache_l4_disk(self, model_id: str, entry: CacheEntry):
        """Cache model to disk."""
        try:
            disk_path = self.cache_root / f"{model_id}.pkl"
            
            # Save to disk
            with open(disk_path, 'wb') as f:
                pickle.dump(entry.model_data, f)
            
            # Store path reference
            self.l4_disk_cache[model_id] = str(disk_path)
            
            logger.debug(f"Cached model {model_id} to disk at {disk_path}")
            
        except Exception as e:
            logger.error(f"Failed to cache model {model_id} to disk: {e}")
    
    def _compress_model(self, model_data: Any) -> bytes:
        """Compress model data using gzip."""
        try:
            serialized = pickle.dumps(model_data)
            compressed = gzip.compress(serialized)
            return compressed
        except Exception as e:
            logger.error(f"Failed to compress model: {e}")
            return pickle.dumps(model_data)  # Fallback to uncompressed
    
    def _decompress_model(self, compressed_data: bytes) -> Any:
        """Decompress model data."""
        try:
            decompressed = gzip.decompress(compressed_data)
            return pickle.loads(decompressed)
        except:
            # Try as uncompressed
            return pickle.loads(compressed_data)
    
    async def _load_from_disk(self, disk_path: str) -> Optional[Any]:
        """Load model from disk cache."""
        try:
            with open(disk_path, 'rb') as f:
                model = pickle.load(f)
            return model
        except Exception as e:
            logger.error(f"Failed to load model from disk {disk_path}: {e}")
            return None
    
    async def _promote_to_faster_cache(self, model_id: str, model: Any, current_level: CacheLevel):
        """Promote frequently accessed model to faster cache level."""
        try:
            # Only promote if model is accessed frequently
            pattern = self.usage_patterns.get(model_id)
            if not pattern or pattern.concurrent_usage_avg < 2.0:
                return
            
            model_size = self._estimate_model_size(model)
            
            # Try to promote to L1 if not already there
            if (current_level != CacheLevel.L1_MEMORY and 
                self._get_cache_usage_mb(CacheLevel.L1_MEMORY) + model_size / (1024*1024) < self.max_memory_mb * 0.9):
                
                entry = CacheEntry(
                    model_id=model_id,
                    model_data=model,
                    cache_level=CacheLevel.L1_MEMORY,
                    created_at=datetime.now(),
                    last_accessed=datetime.now(),
                    access_count=1,
                    memory_size=model_size
                )
                
                await self._cache_l1_memory(model_id, entry)
                logger.debug(f"Promoted model {model_id} from {current_level.value} to L1")
                
        except Exception as e:
            logger.error(f"Failed to promote model {model_id}: {e}")
    
    async def _evict_from_cache(self, cache_level: CacheLevel):
        """Evict least valuable model from specified cache level."""
        try:
            cache_dict = None
            if cache_level == CacheLevel.L1_MEMORY:
                cache_dict = self.l1_cache
            elif cache_level == CacheLevel.L2_GPU_MEMORY:
                cache_dict = self.l2_gpu_cache
            elif cache_level == CacheLevel.L3_COMPRESSED:
                cache_dict = self.l3_compressed_cache
            
            if not cache_dict:
                return
            
            # Find model with lowest eviction score
            min_score = float('inf')
            evict_model_id = None
            
            for model_id, entry in cache_dict.items():
                score = self._calculate_eviction_score(model_id, entry)
                if score < min_score:
                    min_score = score
                    evict_model_id = model_id
            
            if evict_model_id:
                # Try to demote to lower cache level first
                evicted_entry = cache_dict[evict_model_id]
                
                if cache_level == CacheLevel.L1_MEMORY:
                    # Try to demote to L3 compressed
                    await self._cache_l3_compressed(evict_model_id, evicted_entry)
                elif cache_level == CacheLevel.L2_GPU_MEMORY:
                    # Try to demote to L4 disk
                    await self._cache_l4_disk(evict_model_id, evicted_entry)
                
                del cache_dict[evict_model_id]
                self.performance_metrics['evictions'] += 1
                
                logger.debug(f"Evicted model {evict_model_id} from {cache_level.value}")
                
        except Exception as e:
            logger.error(f"Failed to evict from {cache_level.value}: {e}")
    
    def _calculate_eviction_score(self, model_id: str, entry: CacheEntry) -> float:
        """Calculate eviction score (lower = more likely to evict)."""
        try:
            # Base score from LRU
            time_since_access = (datetime.now() - entry.last_accessed).total_seconds()
            lru_score = time_since_access / 3600.0  # Hours since last access
            
            # Priority weight
            priority_weight = 1.0
            if model_id in self.model_registry:
                priority = self.model_registry[model_id]['priority']
                priority_weight = {
                    ModelPriority.CRITICAL: 10.0,
                    ModelPriority.HIGH: 5.0,
                    ModelPriority.MEDIUM: 1.0,
                    ModelPriority.LOW: 0.5,
                    ModelPriority.BACKGROUND: 0.1
                }[priority]
            
            # Usage pattern weight
            usage_weight = 1.0
            pattern = self.usage_patterns.get(model_id)
            if pattern:
                current_hour = datetime.now().hour
                if current_hour in pattern.peak_hours:
                    usage_weight = 3.0
                usage_weight *= pattern.concurrent_usage_avg
            
            # Access frequency weight
            access_weight = entry.access_count / max(1, (datetime.now() - entry.created_at).total_seconds() / 3600)
            
            # Combined score (lower = more likely to evict)
            score = lru_score / (priority_weight * usage_weight * access_weight)
            
            return score
            
        except Exception as e:
            logger.error(f"Error calculating eviction score for {model_id}: {e}")
            return 1.0  # Default neutral score
    
    def _record_access(self, model_id: str):
        """Record model access for pattern learning."""
        try:
            now = datetime.now()
            
            # Update usage pattern
            if model_id not in self.usage_patterns:
                self.usage_patterns[model_id] = ModelUsagePattern(model_id=model_id)
            
            pattern = self.usage_patterns[model_id]
            pattern.update_usage(now.hour, now.weekday(), 1.0)  # Simplified duration
            
            # Add to access history
            self.access_history.append({
                'model_id': model_id,
                'timestamp': now,
                'hour': now.hour,
                'weekday': now.weekday()
            })
            
        except Exception as e:
            logger.error(f"Failed to record access for {model_id}: {e}")
    
    async def _trigger_dependent_preloading(self, model_id: str):
        """Trigger preloading of dependent models."""
        if not self.preload_enabled or model_id not in self.dependency_graph:
            return
        
        try:
            dependencies = self.dependency_graph[model_id]
            for dep_model_id in dependencies:
                # Check if dependent model should be preloaded
                if await self._should_preload_model(dep_model_id):
                    await self.preload_queue.put({
                        'model_id': dep_model_id,
                        'trigger': 'dependency',
                        'priority': 'medium'
                    })
                    
        except Exception as e:
            logger.error(f"Failed to trigger dependent preloading for {model_id}: {e}")
    
    async def _should_preload_model(self, model_id: str) -> bool:
        """Determine if model should be preloaded based on patterns."""
        try:
            # Don't preload if already loaded
            if (model_id in self.l1_cache or 
                model_id in self.l2_gpu_cache or 
                model_id in self.l3_compressed_cache):
                return False
            
            # Check usage patterns
            pattern = self.usage_patterns.get(model_id)
            if not pattern:
                return False
            
            current_hour = datetime.now().hour
            
            # Preload if in peak hours
            if current_hour in pattern.peak_hours:
                return True
            
            # Preload if high concurrent usage expected
            if pattern.concurrent_usage_avg > 2.0:
                return True
            
            # Preload if prediction accuracy is high
            if pattern.prediction_accuracy > self.preload_threshold:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error determining preload for {model_id}: {e}")
            return False
    
    def _get_cache_usage_mb(self, cache_level: CacheLevel) -> float:
        """Get current cache usage in MB."""
        try:
            if cache_level == CacheLevel.L1_MEMORY:
                return sum(entry.memory_size for entry in self.l1_cache.values()) / (1024*1024)
            elif cache_level == CacheLevel.L2_GPU_MEMORY:
                return sum(entry.memory_size for entry in self.l2_gpu_cache.values()) / (1024*1024)
            elif cache_level == CacheLevel.L3_COMPRESSED:
                return sum(entry.memory_size for entry in self.l3_compressed_cache.values()) / (1024*1024)
            return 0.0
        except Exception as e:
            logger.error(f"Error getting cache usage for {cache_level.value}: {e}")
            return 0.0
    
    def _estimate_model_size(self, model: Any) -> int:
        """Estimate model size in bytes."""
        try:
            if hasattr(model, 'get_memory_footprint'):
                return model.get_memory_footprint()
            
            # Try to serialize to estimate size
            serialized = pickle.dumps(model)
            return len(serialized)
            
        except Exception as e:
            logger.warning(f"Could not estimate model size: {e}")
            return 100 * 1024 * 1024  # Default 100MB estimate
    
    def _update_performance_metrics(self, event_type: str, load_time: float = 0.0):
        """Update performance metrics."""
        try:
            if event_type == 'cache_hit':
                # Update hit rate calculation
                total_ops = sum([
                    self.performance_metrics['cache_hits_l1'],
                    self.performance_metrics['cache_hits_l2'],
                    self.performance_metrics['cache_hits_l3'],
                    self.performance_metrics['cache_hits_l4'],
                    self.performance_metrics['cache_misses']
                ])
                
            elif event_type == 'cache_miss':
                # Update average load time
                current_avg = self.performance_metrics['avg_load_time']
                self.performance_metrics['avg_load_time'] = (current_avg + load_time) / 2
            
            # Update memory usage
            self.performance_metrics['memory_usage_mb'] = self._get_cache_usage_mb(CacheLevel.L1_MEMORY)
            self.performance_metrics['gpu_memory_usage_mb'] = self._get_cache_usage_mb(CacheLevel.L2_GPU_MEMORY)
            
        except Exception as e:
            logger.error(f"Failed to update performance metrics: {e}")
    
    def _start_background_optimization(self):
        """Start background optimization tasks."""
        try:
            # Start preload processor
            asyncio.create_task(self._process_preload_queue())
            
            # Start periodic optimization
            asyncio.create_task(self._periodic_optimization())
            
            logger.info("Started background optimization tasks")
            
        except Exception as e:
            logger.error(f"Failed to start background optimization: {e}")
    
    async def _process_preload_queue(self):
        """Process preload queue in background."""
        while True:
            try:
                # Wait for preload request
                request = await asyncio.wait_for(self.preload_queue.get(), timeout=60.0)
                
                model_id = request['model_id']
                
                # Preload model
                model = await self.load_model(model_id)
                if model:
                    self.performance_metrics['preloads'] += 1
                    logger.debug(f"Preloaded model {model_id}")
                
                # Mark task done
                self.preload_queue.task_done()
                
                # Small delay to prevent overwhelming system
                await asyncio.sleep(0.1)
                
            except asyncio.TimeoutError:
                # No preload requests, continue
                continue
            except Exception as e:
                logger.error(f"Error processing preload queue: {e}")
                await asyncio.sleep(1.0)
    
    async def _periodic_optimization(self):
        """Perform periodic cache optimization."""
        while True:
            try:
                # Wait 5 minutes between optimizations
                await asyncio.sleep(300)
                
                # Save usage patterns
                self._save_usage_patterns()
                
                # Optimize cache levels
                await self._optimize_cache_distribution()
                
                # Clean up expired entries
                await self._cleanup_expired_entries()
                
                # Update predictions
                self._update_usage_predictions()
                
                logger.debug("Completed periodic optimization")
                
            except Exception as e:
                logger.error(f"Error in periodic optimization: {e}")
                await asyncio.sleep(60)  # Wait a minute before retrying
    
    async def _optimize_cache_distribution(self):
        """Optimize distribution of models across cache levels."""
        try:
            # Collect all cached models with their access patterns
            all_entries = []
            
            for cache_dict in [self.l1_cache, self.l2_gpu_cache, self.l3_compressed_cache]:
                for model_id, entry in cache_dict.items():
                    all_entries.append((model_id, entry))
            
            # Sort by access frequency and priority
            all_entries.sort(key=lambda x: self._calculate_eviction_score(x[0], x[1]), reverse=True)
            
            # Redistribute based on optimal cache levels
            for model_id, entry in all_entries:
                optimal_level = self._determine_optimal_cache_level(model_id, entry.memory_size)
                
                if entry.cache_level != optimal_level:
                    # Move to optimal level
                    await self._move_between_cache_levels(model_id, entry, optimal_level)
            
        except Exception as e:
            logger.error(f"Failed to optimize cache distribution: {e}")
    
    async def _move_between_cache_levels(self, model_id: str, entry: CacheEntry, target_level: CacheLevel):
        """Move model between cache levels."""
        try:
            # Remove from current level
            current_level = entry.cache_level
            if current_level == CacheLevel.L1_MEMORY and model_id in self.l1_cache:
                del self.l1_cache[model_id]
            elif current_level == CacheLevel.L2_GPU_MEMORY and model_id in self.l2_gpu_cache:
                del self.l2_gpu_cache[model_id]
            elif current_level == CacheLevel.L3_COMPRESSED and model_id in self.l3_compressed_cache:
                del self.l3_compressed_cache[model_id]
            
            # Add to target level
            entry.cache_level = target_level
            await self._cache_model(model_id, entry.model_data)
            
            logger.debug(f"Moved model {model_id} from {current_level.value} to {target_level.value}")
            
        except Exception as e:
            logger.error(f"Failed to move model {model_id} between cache levels: {e}")
    
    async def _cleanup_expired_entries(self):
        """Clean up expired cache entries."""
        try:
            now = datetime.now()
            expired_models = []
            
            # Check all cache levels for expired entries
            for cache_dict in [self.l1_cache, self.l2_gpu_cache, self.l3_compressed_cache]:
                for model_id, entry in cache_dict.items():
                    # Consider expired if not accessed for 2 hours and low priority
                    hours_since_access = (now - entry.last_accessed).total_seconds() / 3600
                    
                    if hours_since_access > 2.0:
                        priority = ModelPriority.MEDIUM
                        if model_id in self.model_registry:
                            priority = self.model_registry[model_id]['priority']
                        
                        if priority in [ModelPriority.LOW, ModelPriority.BACKGROUND]:
                            expired_models.append((model_id, entry))
            
            # Remove expired models
            for model_id, entry in expired_models:
                cache_level = entry.cache_level
                if cache_level == CacheLevel.L1_MEMORY and model_id in self.l1_cache:
                    del self.l1_cache[model_id]
                elif cache_level == CacheLevel.L2_GPU_MEMORY and model_id in self.l2_gpu_cache:
                    del self.l2_gpu_cache[model_id]
                elif cache_level == CacheLevel.L3_COMPRESSED and model_id in self.l3_compressed_cache:
                    del self.l3_compressed_cache[model_id]
                
                logger.debug(f"Cleaned up expired model {model_id}")
            
        except Exception as e:
            logger.error(f"Failed to cleanup expired entries: {e}")
    
    def _update_usage_predictions(self):
        """Update usage predictions based on historical patterns."""
        try:
            current_hour = datetime.now().hour
            current_day = datetime.now().weekday()
            
            for model_id, pattern in self.usage_patterns.items():
                # Simple prediction: if usage was high at this time historically
                historical_usage = pattern.hourly_usage[current_hour]
                avg_usage = mean(pattern.hourly_usage) if pattern.hourly_usage else 0
                
                if avg_usage > 0:
                    prediction_score = historical_usage / avg_usage
                    pattern.prediction_accuracy = min(prediction_score, 1.0)
                else:
                    pattern.prediction_accuracy = 0.0
            
        except Exception as e:
            logger.error(f"Failed to update usage predictions: {e}")
    
    def get_cache_statistics(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics."""
        try:
            total_hits = (self.performance_metrics['cache_hits_l1'] +
                         self.performance_metrics['cache_hits_l2'] +
                         self.performance_metrics['cache_hits_l3'] +
                         self.performance_metrics['cache_hits_l4'])
            
            total_requests = total_hits + self.performance_metrics['cache_misses']
            hit_rate = (total_hits / total_requests * 100) if total_requests > 0 else 0
            
            return {
                'cache_statistics': {
                    'total_requests': total_requests,
                    'total_hits': total_hits,
                    'total_misses': self.performance_metrics['cache_misses'],
                    'hit_rate_percent': round(hit_rate, 2),
                    'l1_hits': self.performance_metrics['cache_hits_l1'],
                    'l2_hits': self.performance_metrics['cache_hits_l2'],
                    'l3_hits': self.performance_metrics['cache_hits_l3'],
                    'l4_hits': self.performance_metrics['cache_hits_l4'],
                    'evictions': self.performance_metrics['evictions'],
                    'preloads': self.performance_metrics['preloads']
                },
                'memory_usage': {
                    'l1_memory_mb': round(self._get_cache_usage_mb(CacheLevel.L1_MEMORY), 2),
                    'l2_gpu_memory_mb': round(self._get_cache_usage_mb(CacheLevel.L2_GPU_MEMORY), 2),
                    'l3_compressed_mb': round(self._get_cache_usage_mb(CacheLevel.L3_COMPRESSED), 2),
                    'compression_savings_mb': round(self.performance_metrics['compression_savings_mb'], 2),
                    'total_memory_mb': round(self.performance_metrics['memory_usage_mb'] + 
                                           self.performance_metrics['gpu_memory_usage_mb'], 2)
                },
                'performance': {
                    'avg_load_time_seconds': round(self.performance_metrics['avg_load_time'], 3),
                    'cache_levels_count': {
                        'l1': len(self.l1_cache),
                        'l2': len(self.l2_gpu_cache),
                        'l3': len(self.l3_compressed_cache),
                        'l4': len(self.l4_disk_cache)
                    }
                },
                'model_registry': {
                    'registered_models': len(self.model_registry),
                    'usage_patterns_tracked': len(self.usage_patterns)
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get cache statistics: {e}")
            return {'error': str(e)}
    
    async def invalidate_model(self, model_id: str, cascade: bool = False):
        """Invalidate model from all cache levels."""
        try:
            # Remove from all cache levels
            if model_id in self.l1_cache:
                del self.l1_cache[model_id]
            if model_id in self.l2_gpu_cache:
                del self.l2_gpu_cache[model_id]
            if model_id in self.l3_compressed_cache:
                del self.l3_compressed_cache[model_id]
            if model_id in self.l4_disk_cache:
                disk_path = self.l4_disk_cache[model_id]
                del self.l4_disk_cache[model_id]
                # Remove disk file
                try:
                    Path(disk_path).unlink()
                except:
                    pass
            
            # Cascade invalidation to dependent models
            if cascade:
                for dep_model_id, dependencies in self.dependency_graph.items():
                    if model_id in dependencies:
                        await self.invalidate_model(dep_model_id, cascade=False)
            
            logger.info(f"Invalidated model {model_id} from all cache levels")
            
        except Exception as e:
            logger.error(f"Failed to invalidate model {model_id}: {e}")
    
    async def preload_models(self, model_ids: List[str], priority: str = "medium") -> Dict[str, bool]:
        """Preload specific models."""
        results = {}
        
        for model_id in model_ids:
            try:
                model = await self.load_model(model_id)
                results[model_id] = model is not None
                if model:
                    self.performance_metrics['preloads'] += 1
            except Exception as e:
                logger.error(f"Failed to preload model {model_id}: {e}")
                results[model_id] = False
        
        return results
    
    async def shutdown(self):
        """Gracefully shutdown the model loader."""
        try:
            # Save usage patterns
            self._save_usage_patterns()
            
            # Clear caches
            self.l1_cache.clear()
            self.l2_gpu_cache.clear()
            self.l3_compressed_cache.clear()
            self.l4_disk_cache.clear()
            
            # Shutdown executor
            if self.preload_executor:
                self.preload_executor.shutdown(wait=True)
            
            logger.info("Model loader shutdown complete")
            
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")


# Example usage and testing
if __name__ == "__main__":
    async def main():
        # Initialize optimized model loader
        loader = OptimizedModelLoader(
            cache_root="./cache/optimized_models",
            max_memory_mb=2048,
            max_gpu_memory_mb=4096,
            preload_enabled=True
        )
        
        # Register some test models
        loader.register_model(
            "viral_prediction_model",
            "ViralityScorer",
            ModelPriority.HIGH,
            preload_strategy=PreloadingStrategy.PREDICTIVE,
            memory_estimate_mb=200
        )
        
        loader.register_model(
            "content_moderation_model",
            "NSFWDetector",
            ModelPriority.CRITICAL,
            preload_strategy=PreloadingStrategy.STARTUP,
            memory_estimate_mb=150
        )
        
        loader.register_model(
            "pattern_recognition_model",
            "PatternRecognizer",
            ModelPriority.MEDIUM,
            dependencies=["viral_prediction_model"],
            memory_estimate_mb=300
        )
        
        # Test model loading
        print("Loading models...")
        model1 = await loader.load_model("viral_prediction_model")
        model2 = await loader.load_model("content_moderation_model")
        model3 = await loader.load_model("pattern_recognition_model")
        
        print(f"Loaded models: {model1 is not None}, {model2 is not None}, {model3 is not None}")
        
        # Test cache statistics
        stats = loader.get_cache_statistics()
        print(f"Cache statistics: {json.dumps(stats, indent=2)}")
        
        # Test preloading
        preload_results = await loader.preload_models(["viral_prediction_model", "content_moderation_model"])
        print(f"Preload results: {preload_results}")
        
        # Shutdown
        await loader.shutdown()
    
    # Run the test
    asyncio.run(main())