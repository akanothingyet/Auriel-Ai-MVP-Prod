"""
Memory Manager for Large Video File Processing
==============================================

Advanced memory management system optimized for concurrent batch video processing
with intelligent memory allocation, caching, and garbage collection strategies.
"""

import asyncio
import gc
import logging
import mmap
import os
import psutil
import time
import threading
from typing import Dict, List, Optional, Any, Tuple, Set, Union
from dataclasses import dataclass, asdict
from enum import Enum
from collections import defaultdict, deque
import weakref
from datetime import datetime, timedelta
import numpy as np
import tempfile
import shutil


logger = logging.getLogger(__name__)


class MemoryPriority(Enum):
    """Memory allocation priority levels."""
    CRITICAL = "critical"     # Essential system operations
    HIGH = "high"            # Active video processing
    MEDIUM = "medium"        # Cached analysis results
    LOW = "low"              # Temporary data, previews


class MemorySegmentType(Enum):
    """Types of memory segments for video processing."""
    VIDEO_FRAMES = "video_frames"
    AUDIO_DATA = "audio_data"
    ANALYSIS_FEATURES = "analysis_features"
    PROCESSED_CLIPS = "processed_clips"
    TEMPORARY_BUFFERS = "temporary_buffers"
    CACHED_RESULTS = "cached_results"


@dataclass
class MemorySegment:
    """Represents a memory segment for video data."""
    segment_id: str
    segment_type: MemorySegmentType
    size_bytes: int
    priority: MemoryPriority
    created_at: datetime
    last_accessed: datetime
    access_count: int = 0
    is_locked: bool = False
    video_id: Optional[str] = None
    job_id: Optional[str] = None
    data_reference: Optional[Any] = None  # Weak reference to actual data
    disk_backed: bool = False
    disk_path: Optional[str] = None
    
    def update_access(self):
        """Update access statistics."""
        self.last_accessed = datetime.now()
        self.access_count += 1


@dataclass
class MemoryUsageStats:
    """Memory usage statistics."""
    total_system_memory: int = 0
    available_system_memory: int = 0
    process_memory_usage: int = 0
    process_memory_percent: float = 0.0
    managed_memory_usage: int = 0
    cache_memory_usage: int = 0
    temp_memory_usage: int = 0
    swap_usage: int = 0
    memory_fragmentation: float = 0.0
    gc_collections: int = 0


class MemoryPool:
    """Memory pool for efficient allocation and reuse of video processing buffers."""
    
    def __init__(self, pool_name: str, buffer_size: int, max_buffers: int = 10):
        self.pool_name = pool_name
        self.buffer_size = buffer_size
        self.max_buffers = max_buffers
        self.available_buffers = deque()
        self.allocated_buffers = set()
        self.allocation_count = 0
        self.pool_lock = threading.Lock()
        
        # Pre-allocate initial buffers
        self._preallocate_buffers()
    
    def _preallocate_buffers(self):
        """Pre-allocate initial buffers."""
        initial_count = min(3, self.max_buffers)  # Start with 3 buffers
        
        for _ in range(initial_count):
            try:
                buffer = np.empty(self.buffer_size, dtype=np.uint8)
                self.available_buffers.append(buffer)
                logger.debug(f"Pre-allocated buffer for pool {self.pool_name}")
            except MemoryError:
                logger.warning(f"Failed to pre-allocate buffer for pool {self.pool_name}")
                break
    
    def acquire_buffer(self) -> Optional[np.ndarray]:
        """Acquire a buffer from the pool."""
        with self.pool_lock:
            if self.available_buffers:
                buffer = self.available_buffers.popleft()
                self.allocated_buffers.add(id(buffer))
                self.allocation_count += 1
                return buffer
            
            # Try to allocate new buffer if under limit
            if len(self.allocated_buffers) < self.max_buffers:
                try:
                    buffer = np.empty(self.buffer_size, dtype=np.uint8)
                    self.allocated_buffers.add(id(buffer))
                    self.allocation_count += 1
                    logger.debug(f"Allocated new buffer for pool {self.pool_name}")
                    return buffer
                except MemoryError:
                    logger.warning(f"Failed to allocate new buffer for pool {self.pool_name}")
            
            return None
    
    def release_buffer(self, buffer: np.ndarray):
        """Release a buffer back to the pool."""
        with self.pool_lock:
            buffer_id = id(buffer)
            
            if buffer_id in self.allocated_buffers:
                self.allocated_buffers.remove(buffer_id)
                
                # Only keep buffer if pool isn't full
                if len(self.available_buffers) < self.max_buffers // 2:
                    # Clear buffer data for security
                    buffer.fill(0)
                    self.available_buffers.append(buffer)
                else:
                    # Let garbage collector handle excess buffers
                    del buffer
    
    def get_pool_stats(self) -> Dict[str, Any]:
        """Get pool statistics."""
        with self.pool_lock:
            return {
                'pool_name': self.pool_name,
                'buffer_size': self.buffer_size,
                'max_buffers': self.max_buffers,
                'available_buffers': len(self.available_buffers),
                'allocated_buffers': len(self.allocated_buffers),
                'total_allocations': self.allocation_count,
                'utilization_percent': (len(self.allocated_buffers) / self.max_buffers) * 100
            }


class DiskBackedCache:
    """Disk-backed cache for large video data with intelligent eviction."""
    
    def __init__(self, cache_dir: str, max_disk_usage: int = 10 * 1024 * 1024 * 1024):  # 10GB default
        self.cache_dir = cache_dir
        self.max_disk_usage = max_disk_usage
        self.cache_entries: Dict[str, Dict[str, Any]] = {}
        self.access_order = deque()  # LRU tracking
        self.current_usage = 0
        self.cache_lock = threading.Lock()
        
        # Ensure cache directory exists
        os.makedirs(cache_dir, exist_ok=True)
        
        # Initialize cache state
        self._scan_existing_cache()
    
    def _scan_existing_cache(self):
        """Scan existing cache files and update state."""
        try:
            for filename in os.listdir(self.cache_dir):
                filepath = os.path.join(self.cache_dir, filename)
                if os.path.isfile(filepath):
                    file_size = os.path.getsize(filepath)
                    self.current_usage += file_size
                    
                    # Simple metadata from filename (could be enhanced)
                    cache_key = filename.replace('.cache', '')
                    self.cache_entries[cache_key] = {
                        'filepath': filepath,
                        'size': file_size,
                        'created_at': datetime.fromtimestamp(os.path.getctime(filepath)),
                        'accessed_at': datetime.fromtimestamp(os.path.getatime(filepath))
                    }
                    self.access_order.append(cache_key)
            
            logger.info(f"Initialized disk cache with {len(self.cache_entries)} entries, "
                       f"{self.current_usage / 1024 / 1024:.1f}MB used")
        
        except Exception as e:
            logger.error(f"Error scanning cache directory: {e}")
    
    def store(self, cache_key: str, data: bytes, metadata: Dict[str, Any] = None) -> bool:
        """Store data in disk cache."""
        with self.cache_lock:
            try:
                # Check if we need to evict data
                data_size = len(data)
                if self.current_usage + data_size > self.max_disk_usage:
                    self._evict_to_make_space(data_size)
                
                # Store data to disk
                filepath = os.path.join(self.cache_dir, f"{cache_key}.cache")
                with open(filepath, 'wb') as f:
                    f.write(data)
                
                # Update cache metadata
                self.cache_entries[cache_key] = {
                    'filepath': filepath,
                    'size': data_size,
                    'created_at': datetime.now(),
                    'accessed_at': datetime.now(),
                    'metadata': metadata or {}
                }
                
                self.current_usage += data_size
                
                # Update LRU order
                if cache_key in self.access_order:
                    self.access_order.remove(cache_key)
                self.access_order.append(cache_key)
                
                logger.debug(f"Stored {data_size} bytes to disk cache: {cache_key}")
                return True
                
            except Exception as e:
                logger.error(f"Error storing to disk cache: {e}")
                return False
    
    def retrieve(self, cache_key: str) -> Optional[bytes]:
        """Retrieve data from disk cache."""
        with self.cache_lock:
            if cache_key not in self.cache_entries:
                return None
            
            try:
                entry = self.cache_entries[cache_key]
                filepath = entry['filepath']
                
                if not os.path.exists(filepath):
                    # File was deleted externally, clean up entry
                    del self.cache_entries[cache_key]
                    if cache_key in self.access_order:
                        self.access_order.remove(cache_key)
                    return None
                
                # Read data
                with open(filepath, 'rb') as f:
                    data = f.read()
                
                # Update access time and LRU order
                entry['accessed_at'] = datetime.now()
                if cache_key in self.access_order:
                    self.access_order.remove(cache_key)
                self.access_order.append(cache_key)
                
                logger.debug(f"Retrieved {len(data)} bytes from disk cache: {cache_key}")
                return data
                
            except Exception as e:
                logger.error(f"Error retrieving from disk cache: {e}")
                return None
    
    def _evict_to_make_space(self, required_space: int):
        """Evict least recently used items to make space."""
        space_to_free = required_space + (self.max_disk_usage * 0.1)  # Free 10% extra
        freed_space = 0
        
        while freed_space < space_to_free and self.access_order:
            # Remove least recently used item
            cache_key = self.access_order.popleft()
            
            if cache_key in self.cache_entries:
                entry = self.cache_entries[cache_key]
                filepath = entry['filepath']
                file_size = entry['size']
                
                try:
                    if os.path.exists(filepath):
                        os.remove(filepath)
                    
                    del self.cache_entries[cache_key]
                    self.current_usage -= file_size
                    freed_space += file_size
                    
                    logger.debug(f"Evicted cache entry: {cache_key} ({file_size} bytes)")
                    
                except Exception as e:
                    logger.error(f"Error evicting cache entry {cache_key}: {e}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self.cache_lock:
            return {
                'total_entries': len(self.cache_entries),
                'current_usage_bytes': self.current_usage,
                'current_usage_mb': self.current_usage / 1024 / 1024,
                'max_usage_bytes': self.max_disk_usage,
                'utilization_percent': (self.current_usage / self.max_disk_usage) * 100,
                'cache_directory': self.cache_dir
            }


class VideoMemoryManager:
    """
    Advanced memory manager for large video file processing.
    
    Features:
    - Intelligent memory allocation with priority-based management
    - Memory pools for efficient buffer reuse
    - Disk-backed caching for large datasets
    - Automatic garbage collection optimization
    - Memory pressure detection and response
    - Per-job memory tracking and limits
    - Memory fragmentation monitoring
    """
    
    def __init__(self, max_memory_usage: Optional[int] = None, temp_dir: Optional[str] = None):
        # Memory configuration
        system_memory = psutil.virtual_memory().total
        self.max_memory_usage = max_memory_usage or int(system_memory * 0.7)  # Use 70% of system memory
        self.memory_warning_threshold = int(self.max_memory_usage * 0.8)  # 80% warning
        self.memory_critical_threshold = int(self.max_memory_usage * 0.95)  # 95% critical
        
        # Memory tracking
        self.memory_segments: Dict[str, MemorySegment] = {}
        self.job_memory_usage: Dict[str, int] = defaultdict(int)
        self.segment_lock = threading.Lock()
        
        # Memory pools for different buffer sizes
        self.memory_pools: Dict[str, MemoryPool] = {}
        self._initialize_memory_pools()
        
        # Disk-backed cache
        self.temp_dir = temp_dir or tempfile.gettempdir()
        self.cache_dir = os.path.join(self.temp_dir, 'auriel_video_cache')
        self.disk_cache = DiskBackedCache(self.cache_dir)
        
        # Memory monitoring
        self.memory_stats = MemoryUsageStats()
        self.monitoring_active = False
        self.monitor_thread = None
        self.gc_optimization_enabled = True
        
        # Memory pressure handling
        self.pressure_callbacks = []
        self.last_gc_time = time.time()
        self.gc_interval = 30  # Seconds between forced GC
        
        # Start monitoring
        self._start_monitoring()
        
        logger.info(f"Video Memory Manager initialized with {self.max_memory_usage / 1024 / 1024:.1f}MB limit")
    
    def _initialize_memory_pools(self):
        """Initialize memory pools for different buffer sizes."""
        # Common buffer sizes for video processing
        buffer_configs = [
            ('frame_1080p', 1920 * 1080 * 3, 10),      # Full HD RGB frames
            ('frame_4k', 3840 * 2160 * 3, 5),          # 4K RGB frames  
            ('audio_1sec', 48000 * 2 * 4, 15),         # 1 second stereo audio (float32)
            ('features_small', 1024 * 1024, 20),       # 1MB feature vectors
            ('features_large', 10 * 1024 * 1024, 8),   # 10MB feature vectors
            ('temp_buffer', 512 * 1024, 25)            # 512KB temp buffers
        ]
        
        for pool_name, buffer_size, max_buffers in buffer_configs:
            self.memory_pools[pool_name] = MemoryPool(pool_name, buffer_size, max_buffers)
    
    def _start_monitoring(self):
        """Start memory monitoring thread."""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
            self.monitor_thread.start()
            logger.info("Memory monitoring started")
    
    def _monitoring_loop(self):
        """Main memory monitoring loop."""
        while self.monitoring_active:
            try:
                self._update_memory_stats()
                self._check_memory_pressure()
                self._optimize_garbage_collection()
                self._cleanup_expired_segments()
                time.sleep(10)  # Monitor every 10 seconds
            except Exception as e:
                logger.error(f"Memory monitoring error: {e}")
                time.sleep(10)
    
    def _update_memory_stats(self):
        """Update memory usage statistics."""
        # System memory
        memory = psutil.virtual_memory()
        self.memory_stats.total_system_memory = memory.total
        self.memory_stats.available_system_memory = memory.available
        
        # Process memory
        process = psutil.Process()
        process_memory = process.memory_info()
        self.memory_stats.process_memory_usage = process_memory.rss
        self.memory_stats.process_memory_percent = process.memory_percent()
        
        # Swap usage
        swap = psutil.swap_memory()
        self.memory_stats.swap_usage = swap.used
        
        # Managed memory usage
        with self.segment_lock:
            managed_usage = sum(segment.size_bytes for segment in self.memory_segments.values()
                              if not segment.disk_backed)
            cache_usage = sum(segment.size_bytes for segment in self.memory_segments.values()
                            if segment.segment_type == MemorySegmentType.CACHED_RESULTS)
            temp_usage = sum(segment.size_bytes for segment in self.memory_segments.values()
                           if segment.segment_type == MemorySegmentType.TEMPORARY_BUFFERS)
            
            self.memory_stats.managed_memory_usage = managed_usage
            self.memory_stats.cache_memory_usage = cache_usage
            self.memory_stats.temp_memory_usage = temp_usage
        
        # Garbage collection stats
        self.memory_stats.gc_collections = sum(gc.get_stats()) if hasattr(gc, 'get_stats') else 0
    
    def _check_memory_pressure(self):
        """Check for memory pressure and trigger responses."""
        current_usage = self.memory_stats.process_memory_usage
        
        if current_usage > self.memory_critical_threshold:
            logger.warning("Critical memory pressure detected, triggering emergency cleanup")
            self._handle_critical_memory_pressure()
        
        elif current_usage > self.memory_warning_threshold:
            logger.info("Memory warning threshold exceeded, performing optimization")
            self._handle_memory_warning()
    
    def _handle_memory_warning(self):
        """Handle memory warning by optimizing usage."""
        # 1. Clean up low-priority segments
        self._cleanup_low_priority_segments()
        
        # 2. Move segments to disk cache
        self._move_segments_to_disk()
        
        # 3. Force garbage collection
        self._force_garbage_collection()
        
        # 4. Notify pressure callbacks
        for callback in self.pressure_callbacks:
            try:
                callback('warning')
            except Exception as e:
                logger.error(f"Error in memory pressure callback: {e}")
    
    def _handle_critical_memory_pressure(self):
        """Handle critical memory pressure with aggressive cleanup."""
        # 1. Aggressive cleanup of all non-critical segments
        with self.segment_lock:
            segments_to_remove = []
            for segment_id, segment in self.memory_segments.items():
                if segment.priority in [MemoryPriority.LOW, MemoryPriority.MEDIUM] and not segment.is_locked:
                    segments_to_remove.append(segment_id)
            
            for segment_id in segments_to_remove:
                self._remove_segment_internal(segment_id)
        
        # 2. Force aggressive garbage collection
        for _ in range(3):
            gc.collect()
        
        # 3. Clear memory pools
        for pool in self.memory_pools.values():
            with pool.pool_lock:
                pool.available_buffers.clear()
        
        # 4. Notify critical pressure
        for callback in self.pressure_callbacks:
            try:
                callback('critical')
            except Exception as e:
                logger.error(f"Error in critical pressure callback: {e}")
    
    def _cleanup_low_priority_segments(self):
        """Clean up low-priority memory segments."""
        with self.segment_lock:
            current_time = datetime.now()
            segments_to_remove = []
            
            for segment_id, segment in self.memory_segments.items():
                # Remove low-priority segments that haven't been accessed recently
                if (segment.priority == MemoryPriority.LOW and 
                    not segment.is_locked and
                    current_time - segment.last_accessed > timedelta(minutes=10)):
                    segments_to_remove.append(segment_id)
                
                # Remove medium-priority segments that are very old
                elif (segment.priority == MemoryPriority.MEDIUM and
                      not segment.is_locked and
                      current_time - segment.last_accessed > timedelta(hours=1)):
                    segments_to_remove.append(segment_id)
            
            for segment_id in segments_to_remove:
                self._remove_segment_internal(segment_id)
                logger.debug(f"Cleaned up low-priority segment: {segment_id}")
    
    def _move_segments_to_disk(self):
        """Move eligible segments to disk cache to free memory."""
        with self.segment_lock:
            segments_to_move = []
            
            for segment_id, segment in self.memory_segments.items():
                if (not segment.disk_backed and 
                    not segment.is_locked and
                    segment.priority in [MemoryPriority.LOW, MemoryPriority.MEDIUM] and
                    segment.data_reference is not None):
                    segments_to_move.append(segment_id)
            
            for segment_id in segments_to_move[:5]:  # Move max 5 segments at a time
                self._move_segment_to_disk(segment_id)
    
    def _move_segment_to_disk(self, segment_id: str) -> bool:
        """Move a specific segment to disk cache."""
        segment = self.memory_segments.get(segment_id)
        if not segment or segment.disk_backed:
            return False
        
        try:
            # Serialize data
            data_ref = segment.data_reference
            if data_ref is None:
                return False
            
            # Convert data to bytes
            if isinstance(data_ref, np.ndarray):
                data_bytes = data_ref.tobytes()
                metadata = {
                    'dtype': str(data_ref.dtype),
                    'shape': data_ref.shape,
                    'data_type': 'numpy'
                }
            else:
                # For other data types, use pickle (could be enhanced)
                import pickle
                data_bytes = pickle.dumps(data_ref)
                metadata = {'data_type': 'pickle'}
            
            # Store in disk cache
            cache_key = f"segment_{segment_id}"
            if self.disk_cache.store(cache_key, data_bytes, metadata):
                # Update segment to point to disk
                segment.disk_backed = True
                segment.disk_path = cache_key
                segment.data_reference = None  # Clear memory reference
                
                logger.debug(f"Moved segment {segment_id} to disk ({len(data_bytes)} bytes)")
                return True
        
        except Exception as e:
            logger.error(f"Error moving segment {segment_id} to disk: {e}")
        
        return False
    
    def _optimize_garbage_collection(self):
        """Optimize garbage collection based on memory usage."""
        current_time = time.time()
        
        if current_time - self.last_gc_time < self.gc_interval:
            return
        
        if self.gc_optimization_enabled:
            # Tune GC thresholds based on memory pressure
            current_usage = self.memory_stats.process_memory_usage
            usage_ratio = current_usage / self.max_memory_usage
            
            if usage_ratio > 0.8:
                # High memory usage - more aggressive GC
                gc.set_threshold(100, 5, 5)
            elif usage_ratio > 0.6:
                # Medium memory usage - balanced GC
                gc.set_threshold(200, 10, 10)
            else:
                # Low memory usage - less aggressive GC
                gc.set_threshold(700, 10, 10)
            
            # Force collection if needed
            if usage_ratio > 0.7:
                collected = gc.collect()
                logger.debug(f"Forced GC collected {collected} objects")
        
        self.last_gc_time = current_time
    
    def _force_garbage_collection(self):
        """Force garbage collection."""
        for generation in range(3):
            collected = gc.collect(generation)
            logger.debug(f"GC generation {generation}: collected {collected} objects")
    
    def _cleanup_expired_segments(self):
        """Clean up expired memory segments."""
        current_time = datetime.now()
        expired_segments = []
        
        with self.segment_lock:
            for segment_id, segment in self.memory_segments.items():
                # Clean up temporary segments older than 1 hour
                if (segment.segment_type == MemorySegmentType.TEMPORARY_BUFFERS and
                    current_time - segment.created_at > timedelta(hours=1)):
                    expired_segments.append(segment_id)
                
                # Clean up cached results older than 4 hours and not recently accessed
                elif (segment.segment_type == MemorySegmentType.CACHED_RESULTS and
                      current_time - segment.created_at > timedelta(hours=4) and
                      current_time - segment.last_accessed > timedelta(hours=1)):
                    expired_segments.append(segment_id)
        
        for segment_id in expired_segments:
            self.remove_memory_segment(segment_id)
            logger.debug(f"Cleaned up expired segment: {segment_id}")
    
    def allocate_memory_segment(self, segment_id: str, segment_type: MemorySegmentType,
                               size_bytes: int, priority: MemoryPriority = MemoryPriority.MEDIUM,
                               video_id: Optional[str] = None, job_id: Optional[str] = None) -> bool:
        """Allocate a memory segment for video processing."""
        # Check if we have enough memory
        if self.memory_stats.process_memory_usage + size_bytes > self.max_memory_usage:
            logger.warning(f"Allocation would exceed memory limit for segment {segment_id}")
            
            # Try to free up memory
            self._handle_memory_warning()
            
            # Check again
            if self.memory_stats.process_memory_usage + size_bytes > self.max_memory_usage:
                return False
        
        with self.segment_lock:
            if segment_id in self.memory_segments:
                logger.warning(f"Memory segment {segment_id} already exists")
                return False
            
            # Create memory segment
            segment = MemorySegment(
                segment_id=segment_id,
                segment_type=segment_type,
                size_bytes=size_bytes,
                priority=priority,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                video_id=video_id,
                job_id=job_id
            )
            
            self.memory_segments[segment_id] = segment
            
            # Update job memory usage
            if job_id:
                self.job_memory_usage[job_id] += size_bytes
            
            logger.debug(f"Allocated memory segment {segment_id}: {size_bytes} bytes")
            return True
    
    def get_memory_buffer(self, pool_name: str) -> Optional[np.ndarray]:
        """Get a buffer from a memory pool."""
        if pool_name not in self.memory_pools:
            logger.error(f"Memory pool {pool_name} not found")
            return None
        
        return self.memory_pools[pool_name].acquire_buffer()
    
    def release_memory_buffer(self, pool_name: str, buffer: np.ndarray):
        """Release a buffer back to a memory pool."""
        if pool_name in self.memory_pools:
            self.memory_pools[pool_name].release_buffer(buffer)
    
    def store_segment_data(self, segment_id: str, data: Any) -> bool:
        """Store data in a memory segment."""
        with self.segment_lock:
            segment = self.memory_segments.get(segment_id)
            if not segment:
                logger.error(f"Memory segment {segment_id} not found")
                return False
            
            # Store weak reference to data
            segment.data_reference = data
            segment.update_access()
            
            return True
    
    def retrieve_segment_data(self, segment_id: str) -> Optional[Any]:
        """Retrieve data from a memory segment."""
        with self.segment_lock:
            segment = self.memory_segments.get(segment_id)
            if not segment:
                return None
            
            segment.update_access()
            
            # If data is in memory
            if segment.data_reference is not None:
                return segment.data_reference
            
            # If data is on disk
            if segment.disk_backed and segment.disk_path:
                try:
                    data_bytes = self.disk_cache.retrieve(segment.disk_path)
                    if data_bytes:
                        # Deserialize data
                        metadata = self.disk_cache.cache_entries[segment.disk_path].get('metadata', {})
                        
                        if metadata.get('data_type') == 'numpy':
                            data = np.frombuffer(data_bytes, dtype=metadata['dtype'])
                            data = data.reshape(metadata['shape'])
                        else:
                            import pickle
                            data = pickle.loads(data_bytes)
                        
                        # Keep in memory for future access
                        segment.data_reference = data
                        return data
                
                except Exception as e:
                    logger.error(f"Error retrieving segment {segment_id} from disk: {e}")
            
            return None
    
    def lock_memory_segment(self, segment_id: str) -> bool:
        """Lock a memory segment to prevent cleanup."""
        with self.segment_lock:
            segment = self.memory_segments.get(segment_id)
            if segment:
                segment.is_locked = True
                return True
            return False
    
    def unlock_memory_segment(self, segment_id: str) -> bool:
        """Unlock a memory segment."""
        with self.segment_lock:
            segment = self.memory_segments.get(segment_id)
            if segment:
                segment.is_locked = False
                return True
            return False
    
    def remove_memory_segment(self, segment_id: str) -> bool:
        """Remove a memory segment."""
        with self.segment_lock:
            return self._remove_segment_internal(segment_id)
    
    def _remove_segment_internal(self, segment_id: str) -> bool:
        """Internal method to remove segment (assumes lock is held)."""
        segment = self.memory_segments.get(segment_id)
        if not segment:
            return False
        
        if segment.is_locked:
            logger.warning(f"Cannot remove locked segment {segment_id}")
            return False
        
        # Clean up disk cache if needed
        if segment.disk_backed and segment.disk_path:
            try:
                cache_entry = self.disk_cache.cache_entries.get(segment.disk_path)
                if cache_entry:
                    os.remove(cache_entry['filepath'])
                    del self.disk_cache.cache_entries[segment.disk_path]
            except Exception as e:
                logger.debug(f"Error cleaning up disk cache for segment {segment_id}: {e}")
        
        # Update job memory usage
        if segment.job_id:
            self.job_memory_usage[segment.job_id] -= segment.size_bytes
            if self.job_memory_usage[segment.job_id] <= 0:
                del self.job_memory_usage[segment.job_id]
        
        # Remove segment
        del self.memory_segments[segment_id]
        
        logger.debug(f"Removed memory segment {segment_id}")
        return True
    
    def cleanup_job_memory(self, job_id: str):
        """Clean up all memory segments associated with a job."""
        segments_to_remove = []
        
        with self.segment_lock:
            for segment_id, segment in self.memory_segments.items():
                if segment.job_id == job_id and not segment.is_locked:
                    segments_to_remove.append(segment_id)
        
        for segment_id in segments_to_remove:
            self.remove_memory_segment(segment_id)
        
        logger.info(f"Cleaned up memory for job {job_id}: {len(segments_to_remove)} segments")
    
    def register_pressure_callback(self, callback):
        """Register callback for memory pressure events."""
        self.pressure_callbacks.append(callback)
    
    def get_memory_statistics(self) -> Dict[str, Any]:
        """Get comprehensive memory statistics."""
        with self.segment_lock:
            segment_stats = defaultdict(lambda: {'count': 0, 'total_size': 0})
            
            for segment in self.memory_segments.values():
                category = segment.segment_type.value
                segment_stats[category]['count'] += 1
                segment_stats[category]['total_size'] += segment.size_bytes
            
            job_stats = dict(self.job_memory_usage)
            
            pool_stats = {
                pool_name: pool.get_pool_stats() 
                for pool_name, pool in self.memory_pools.items()
            }
        
        return {
            'memory_usage': asdict(self.memory_stats),
            'segment_statistics': dict(segment_stats),
            'job_memory_usage': job_stats,
            'memory_pool_statistics': pool_stats,
            'disk_cache_statistics': self.disk_cache.get_cache_stats(),
            'total_managed_segments': len(self.memory_segments),
            'memory_limits': {
                'max_usage': self.max_memory_usage,
                'warning_threshold': self.memory_warning_threshold,
                'critical_threshold': self.memory_critical_threshold
            }
        }
    
    def stop_monitoring(self):
        """Stop memory monitoring."""
        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=10)
        logger.info("Memory monitoring stopped")
    
    def cleanup(self):
        """Cleanup memory manager resources."""
        logger.info("Cleaning up Video Memory Manager...")
        
        # Stop monitoring
        self.stop_monitoring()
        
        # Clean up all segments
        with self.segment_lock:
            segment_ids = list(self.memory_segments.keys())
            for segment_id in segment_ids:
                self._remove_segment_internal(segment_id)
        
        # Clear memory pools
        for pool in self.memory_pools.values():
            with pool.pool_lock:
                pool.available_buffers.clear()
                pool.allocated_buffers.clear()
        
        # Force garbage collection
        self._force_garbage_collection()
        
        logger.info("Video Memory Manager cleanup completed")


# Singleton instance for global access
_video_memory_manager_instance = None

def get_video_memory_manager(max_memory_usage: Optional[int] = None, 
                            temp_dir: Optional[str] = None) -> VideoMemoryManager:
    """Get or create the global video memory manager instance."""
    global _video_memory_manager_instance
    if _video_memory_manager_instance is None:
        _video_memory_manager_instance = VideoMemoryManager(max_memory_usage, temp_dir)
    return _video_memory_manager_instance