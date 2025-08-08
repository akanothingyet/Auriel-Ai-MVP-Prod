"""
Memory Optimization for Edge Function Constraints - Checkpoint 12.2.5
=====================================================================

Implements memory-efficient data structures and monitoring for AI operations
within Edge Function memory constraints, with garbage collection optimization.
"""

import asyncio
import gc
import logging
import psutil
import threading
import weakref
from typing import Dict, Any, Optional, List, Callable, TypeVar, Union, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import sys
import tracemalloc
from contextlib import contextmanager
import json

logger = logging.getLogger(__name__)

T = TypeVar('T')


class MemoryPriority(Enum):
    """Memory allocation priorities."""
    CRITICAL = "critical"    # Core processing data
    HIGH = "high"           # Active operations
    MEDIUM = "medium"       # Cached results
    LOW = "low"            # Optional data


class MemoryStrategy(Enum):
    """Memory management strategies."""
    AGGRESSIVE = "aggressive"     # Minimal memory usage
    BALANCED = "balanced"        # Balance speed vs memory
    CONSERVATIVE = "conservative" # Favor performance


@dataclass
class MemoryLimits:
    """Memory limits configuration."""
    max_total_mb: int = 256        # Edge Function limit
    max_per_operation_mb: int = 64  # Per AI operation
    warning_threshold_mb: int = 192 # Warning at 75%
    cleanup_threshold_mb: int = 205 # Cleanup at 80%
    cache_limit_mb: int = 32       # Cache limit
    buffer_limit_mb: int = 16      # Buffer limit


@dataclass
class MemoryStats:
    """Memory usage statistics."""
    total_allocated_mb: float = 0.0
    peak_usage_mb: float = 0.0
    cache_usage_mb: float = 0.0
    buffer_usage_mb: float = 0.0
    operations_active: int = 0
    gc_collections: int = 0
    memory_cleanups: int = 0
    oom_events: int = 0
    last_cleanup: Optional[datetime] = None
    
    @property
    def utilization_percent(self) -> float:
        """Calculate memory utilization percentage."""
        return (self.total_allocated_mb / 256.0) * 100


class MemoryPool:
    """Memory pool for efficient allocation and reuse."""
    
    def __init__(self, name: str, max_size_mb: int):
        self.name = name
        self.max_size_mb = max_size_mb
        self.allocated_size_mb = 0.0
        self.objects: Dict[str, Any] = {}
        self.weak_refs: Set[weakref.ref] = set()
        self._lock = threading.Lock()
    
    def allocate(self, key: str, size_mb: float, factory: Callable[[], T]) -> Optional[T]:
        """Allocate object in pool."""
        with self._lock:
            if self.allocated_size_mb + size_mb > self.max_size_mb:
                # Try cleanup first
                self._cleanup_weak_refs()
                if self.allocated_size_mb + size_mb > self.max_size_mb:
                    logger.warning(f"Memory pool '{self.name}' full, cannot allocate {size_mb}MB")
                    return None
            
            if key in self.objects:
                return self.objects[key]
            
            try:
                obj = factory()
                self.objects[key] = obj
                self.allocated_size_mb += size_mb
                
                # Track with weak reference
                weak_ref = weakref.ref(obj, self._on_object_deleted)
                self.weak_refs.add(weak_ref)
                
                logger.debug(f"Allocated {size_mb}MB in pool '{self.name}', total: {self.allocated_size_mb}MB")
                return obj
                
            except Exception as e:
                logger.error(f"Failed to allocate object in pool '{self.name}': {e}")
                return None
    
    def deallocate(self, key: str, size_mb: float):
        """Deallocate object from pool."""
        with self._lock:
            if key in self.objects:
                del self.objects[key]
                self.allocated_size_mb -= size_mb
                logger.debug(f"Deallocated {size_mb}MB from pool '{self.name}', remaining: {self.allocated_size_mb}MB")
    
    def clear(self):
        """Clear all objects from pool."""
        with self._lock:
            self.objects.clear()
            self.allocated_size_mb = 0.0
            self.weak_refs.clear()
            logger.info(f"Cleared memory pool '{self.name}'")
    
    def _cleanup_weak_refs(self):
        """Clean up dead weak references."""
        dead_refs = {ref for ref in self.weak_refs if ref() is None}
        self.weak_refs -= dead_refs
    
    def _on_object_deleted(self, weak_ref):
        """Callback when tracked object is deleted."""
        self.weak_refs.discard(weak_ref)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get pool statistics."""
        with self._lock:
            return {
                'name': self.name,
                'max_size_mb': self.max_size_mb,
                'allocated_size_mb': self.allocated_size_mb,
                'utilization_percent': (self.allocated_size_mb / self.max_size_mb) * 100,
                'objects_count': len(self.objects),
                'weak_refs_count': len(self.weak_refs)
            }


class MemoryBuffer:
    """Circular buffer for streaming data with memory limits."""
    
    def __init__(self, max_size_mb: int):
        self.max_size_mb = max_size_mb
        self.current_size_mb = 0.0
        self.buffer: List[Any] = []
        self.max_items = 1000  # Prevent unlimited item count
        self._lock = threading.Lock()
    
    def add(self, item: Any, size_mb: float) -> bool:
        """Add item to buffer, removing old items if necessary."""
        with self._lock:
            # Remove items if we'd exceed limits
            while (self.current_size_mb + size_mb > self.max_size_mb or 
                   len(self.buffer) >= self.max_items):
                if not self.buffer:
                    break
                removed_item = self.buffer.pop(0)
                # Estimate removed size
                removed_size = self._estimate_size(removed_item)
                self.current_size_mb -= removed_size
            
            self.buffer.append(item)
            self.current_size_mb += size_mb
            return True
    
    def get_recent(self, count: int) -> List[Any]:
        """Get most recent items."""
        with self._lock:
            return self.buffer[-count:] if count < len(self.buffer) else self.buffer.copy()
    
    def clear(self):
        """Clear buffer."""
        with self._lock:
            self.buffer.clear()
            self.current_size_mb = 0.0
    
    def _estimate_size(self, item: Any) -> float:
        """Estimate size of item in MB."""
        try:
            if isinstance(item, (str, bytes)):
                return len(item) / (1024 * 1024)
            elif isinstance(item, dict):
                return len(json.dumps(item)) / (1024 * 1024)
            else:
                return sys.getsizeof(item) / (1024 * 1024)
        except:
            return 0.1  # Default 100KB estimate
    
    def get_stats(self) -> Dict[str, Any]:
        """Get buffer statistics."""
        with self._lock:
            return {
                'max_size_mb': self.max_size_mb,
                'current_size_mb': self.current_size_mb,
                'items_count': len(self.buffer),
                'utilization_percent': (self.current_size_mb / self.max_size_mb) * 100
            }


class MemoryMonitor:
    """Monitors system memory usage and triggers cleanup."""
    
    def __init__(self, limits: MemoryLimits):
        self.limits = limits
        self.stats = MemoryStats()
        self.monitoring_active = False
        self.monitor_task: Optional[asyncio.Task] = None
        self.cleanup_callbacks: List[Callable] = []
        self._process = psutil.Process()
        
        # Enable tracemalloc for detailed tracking
        if not tracemalloc.is_tracing():
            tracemalloc.start()
    
    def register_cleanup_callback(self, callback: Callable):
        """Register callback for memory cleanup."""
        self.cleanup_callbacks.append(callback)
    
    async def start_monitoring(self, interval_seconds: float = 5.0):
        """Start continuous memory monitoring."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitor_task = asyncio.create_task(self._monitor_loop(interval_seconds))
        logger.info("Started memory monitoring")
    
    async def stop_monitoring(self):
        """Stop memory monitoring."""
        self.monitoring_active = False
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
        logger.info("Stopped memory monitoring")
    
    async def _monitor_loop(self, interval_seconds: float):
        """Main monitoring loop."""
        while self.monitoring_active:
            try:
                await self._update_stats()
                await self._check_thresholds()
                await asyncio.sleep(interval_seconds)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in memory monitoring: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _update_stats(self):
        """Update memory statistics."""
        try:
            # Get process memory info
            memory_info = self._process.memory_info()
            current_mb = memory_info.rss / (1024 * 1024)
            
            self.stats.total_allocated_mb = current_mb
            self.stats.peak_usage_mb = max(self.stats.peak_usage_mb, current_mb)
            
            # Get garbage collection stats
            gc_stats = gc.get_stats()
            self.stats.gc_collections = sum(stat['collections'] for stat in gc_stats)
            
        except Exception as e:
            logger.warning(f"Failed to update memory stats: {e}")
    
    async def _check_thresholds(self):
        """Check memory thresholds and trigger actions."""
        current_mb = self.stats.total_allocated_mb
        
        if current_mb > self.limits.cleanup_threshold_mb:
            logger.warning(f"Memory usage {current_mb:.1f}MB exceeds cleanup threshold {self.limits.cleanup_threshold_mb}MB")
            await self._trigger_cleanup()
            
        elif current_mb > self.limits.warning_threshold_mb:
            logger.info(f"Memory usage {current_mb:.1f}MB exceeds warning threshold {self.limits.warning_threshold_mb}MB")
        
        if current_mb > self.limits.max_total_mb:
            logger.error(f"Memory usage {current_mb:.1f}MB exceeds limit {self.limits.max_total_mb}MB")
            self.stats.oom_events += 1
            await self._emergency_cleanup()
    
    async def _trigger_cleanup(self):
        """Trigger memory cleanup."""
        logger.info("Triggering memory cleanup")
        
        # Run cleanup callbacks
        for callback in self.cleanup_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                logger.error(f"Error in cleanup callback: {e}")
        
        # Force garbage collection
        gc.collect()
        
        self.stats.memory_cleanups += 1
        self.stats.last_cleanup = datetime.now()
    
    async def _emergency_cleanup(self):
        """Emergency cleanup when memory limit exceeded."""
        logger.warning("Performing emergency memory cleanup")
        
        # Aggressive cleanup
        await self._trigger_cleanup()
        
        # Multiple GC passes
        for _ in range(3):
            gc.collect()
        
        # Clear import caches
        sys.modules.clear()
    
    def get_memory_info(self) -> Dict[str, Any]:
        """Get detailed memory information."""
        try:
            process_info = self._process.memory_info()
            system_memory = psutil.virtual_memory()
            
            return {
                'process': {
                    'rss_mb': process_info.rss / (1024 * 1024),
                    'vms_mb': process_info.vms / (1024 * 1024),
                },
                'system': {
                    'total_mb': system_memory.total / (1024 * 1024),
                    'available_mb': system_memory.available / (1024 * 1024),
                    'percent_used': system_memory.percent
                },
                'limits': {
                    'max_total_mb': self.limits.max_total_mb,
                    'warning_threshold_mb': self.limits.warning_threshold_mb,
                    'cleanup_threshold_mb': self.limits.cleanup_threshold_mb
                },
                'stats': {
                    'total_allocated_mb': self.stats.total_allocated_mb,
                    'peak_usage_mb': self.stats.peak_usage_mb,
                    'utilization_percent': self.stats.utilization_percent,
                    'gc_collections': self.stats.gc_collections,
                    'memory_cleanups': self.stats.memory_cleanups,
                    'oom_events': self.stats.oom_events
                }
            }
        except Exception as e:
            logger.error(f"Failed to get memory info: {e}")
            return {}


class MemoryOptimizer:
    """Main memory optimization coordinator for AI operations."""
    
    def __init__(self, 
                 limits: Optional[MemoryLimits] = None,
                 strategy: MemoryStrategy = MemoryStrategy.BALANCED):
        self.limits = limits or MemoryLimits()
        self.strategy = strategy
        self.monitor = MemoryMonitor(self.limits)
        
        # Memory pools
        self.pools: Dict[str, MemoryPool] = {
            'models': MemoryPool('models', self.limits.cache_limit_mb // 2),
            'results': MemoryPool('results', self.limits.cache_limit_mb // 2),
            'buffers': MemoryPool('buffers', self.limits.buffer_limit_mb)
        }
        
        # Memory buffers
        self.buffers: Dict[str, MemoryBuffer] = {
            'streaming': MemoryBuffer(self.limits.buffer_limit_mb // 2),
            'logs': MemoryBuffer(self.limits.buffer_limit_mb // 2)
        }
        
        # Active operations tracking
        self.active_operations: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        
        # Register cleanup callbacks
        self.monitor.register_cleanup_callback(self._cleanup_pools)
        self.monitor.register_cleanup_callback(self._cleanup_buffers)
        self.monitor.register_cleanup_callback(self._cleanup_operations)
        
        logger.info(f"MemoryOptimizer initialized with strategy: {strategy.value}")
    
    async def start(self):
        """Start memory optimization."""
        await self.monitor.start_monitoring()
        logger.info("Memory optimization started")
    
    async def stop(self):
        """Stop memory optimization."""
        await self.monitor.stop_monitoring()
        logger.info("Memory optimization stopped")
    
    @contextmanager
    def track_operation(self, operation_id: str, operation_type: str, estimated_memory_mb: float):
        """Context manager to track memory usage of an operation."""
        start_time = datetime.now()
        
        with self._lock:
            self.active_operations[operation_id] = {
                'type': operation_type,
                'estimated_memory_mb': estimated_memory_mb,
                'start_time': start_time,
                'peak_memory_mb': 0.0
            }
            self.monitor.stats.operations_active += 1
        
        try:
            yield
        finally:
            with self._lock:
                if operation_id in self.active_operations:
                    operation = self.active_operations[operation_id]
                    duration = (datetime.now() - start_time).total_seconds()
                    
                    logger.debug(
                        f"Operation '{operation_id}' completed in {duration:.2f}s, "
                        f"peak memory: {operation['peak_memory_mb']:.1f}MB"
                    )
                    
                    del self.active_operations[operation_id]
                    self.monitor.stats.operations_active -= 1
    
    def allocate_from_pool(self, pool_name: str, key: str, size_mb: float, factory: Callable[[], T]) -> Optional[T]:
        """Allocate object from memory pool."""
        if pool_name not in self.pools:
            logger.error(f"Unknown memory pool: {pool_name}")
            return None
        
        return self.pools[pool_name].allocate(key, size_mb, factory)
    
    def deallocate_from_pool(self, pool_name: str, key: str, size_mb: float):
        """Deallocate object from memory pool."""
        if pool_name in self.pools:
            self.pools[pool_name].deallocate(key, size_mb)
    
    def add_to_buffer(self, buffer_name: str, item: Any, size_mb: float) -> bool:
        """Add item to memory buffer."""
        if buffer_name not in self.buffers:
            logger.error(f"Unknown memory buffer: {buffer_name}")
            return False
        
        return self.buffers[buffer_name].add(item, size_mb)
    
    def get_from_buffer(self, buffer_name: str, count: int) -> List[Any]:
        """Get items from memory buffer."""
        if buffer_name not in self.buffers:
            return []
        
        return self.buffers[buffer_name].get_recent(count)
    
    def optimize_for_operation(self, operation_type: str) -> Dict[str, Any]:
        """Get memory optimization settings for operation type."""
        base_config = {
            'max_memory_mb': self.limits.max_per_operation_mb,
            'use_streaming': True,
            'batch_size': 32,
            'cache_enabled': True
        }
        
        # Operation-specific optimizations
        if operation_type == 'predict_viral_score':
            if self.strategy == MemoryStrategy.AGGRESSIVE:
                base_config.update({
                    'max_memory_mb': 16,
                    'batch_size': 16,
                    'use_streaming': False
                })
        
        elif operation_type == 'process_video':
            if self.strategy == MemoryStrategy.AGGRESSIVE:
                base_config.update({
                    'max_memory_mb': 32,
                    'batch_size': 8,
                    'chunk_size_mb': 8
                })
        
        elif operation_type == 'recognize_patterns':
            if self.strategy == MemoryStrategy.AGGRESSIVE:
                base_config.update({
                    'max_memory_mb': 24,
                    'batch_size': 12
                })
        
        return base_config
    
    async def _cleanup_pools(self):
        """Clean up memory pools."""
        logger.info("Cleaning up memory pools")
        
        # Clear least important pools first
        if self.strategy == MemoryStrategy.AGGRESSIVE:
            for pool in self.pools.values():
                pool.clear()
        else:
            # More selective cleanup
            self.pools['results'].clear()
    
    async def _cleanup_buffers(self):
        """Clean up memory buffers."""
        logger.info("Cleaning up memory buffers")
        
        for buffer in self.buffers.values():
            buffer.clear()
    
    async def _cleanup_operations(self):
        """Clean up stale operations."""
        now = datetime.now()
        stale_operations = []
        
        with self._lock:
            for op_id, operation in self.active_operations.items():
                if (now - operation['start_time']).total_seconds() > 300:  # 5 minutes
                    stale_operations.append(op_id)
        
        for op_id in stale_operations:
            with self._lock:
                if op_id in self.active_operations:
                    logger.warning(f"Cleaning up stale operation: {op_id}")
                    del self.active_operations[op_id]
                    self.monitor.stats.operations_active -= 1
    
    def get_optimization_metrics(self) -> Dict[str, Any]:
        """Get comprehensive memory optimization metrics."""
        return {
            'memory_info': self.monitor.get_memory_info(),
            'pools': {name: pool.get_stats() for name, pool in self.pools.items()},
            'buffers': {name: buffer.get_stats() for name, buffer in self.buffers.items()},
            'active_operations': len(self.active_operations),
            'strategy': self.strategy.value,
            'limits': {
                'max_total_mb': self.limits.max_total_mb,
                'max_per_operation_mb': self.limits.max_per_operation_mb,
                'cache_limit_mb': self.limits.cache_limit_mb,
                'buffer_limit_mb': self.limits.buffer_limit_mb
            }
        }


# Memory-efficient data structures for AI operations
class StreamingDataProcessor:
    """Memory-efficient streaming data processor."""
    
    def __init__(self, max_chunk_size_mb: int = 8):
        self.max_chunk_size_mb = max_chunk_size_mb
        self.current_chunk: List[Any] = []
        self.current_size_mb = 0.0
    
    def add_data(self, data: Any) -> Optional[List[Any]]:
        """Add data and return completed chunk if ready."""
        data_size = self._estimate_size(data)
        
        if self.current_size_mb + data_size > self.max_chunk_size_mb:
            # Return current chunk and start new one
            completed_chunk = self.current_chunk
            self.current_chunk = [data]
            self.current_size_mb = data_size
            return completed_chunk
        else:
            self.current_chunk.append(data)
            self.current_size_mb += data_size
            return None
    
    def get_remaining(self) -> List[Any]:
        """Get remaining data in current chunk."""
        remaining = self.current_chunk
        self.current_chunk = []
        self.current_size_mb = 0.0
        return remaining
    
    def _estimate_size(self, data: Any) -> float:
        """Estimate data size in MB."""
        return sys.getsizeof(data) / (1024 * 1024)


# Global memory optimizer instance
global_memory_optimizer = MemoryOptimizer()


# Decorator for memory-optimized operations
def memory_optimized(operation_type: str, estimated_memory_mb: float = 16):
    """Decorator to add memory optimization to functions."""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            operation_id = f"{operation_type}_{id(func)}_{hash(str(args))}"
            
            with global_memory_optimizer.track_operation(operation_id, operation_type, estimated_memory_mb):
                # Get optimization settings
                config = global_memory_optimizer.optimize_for_operation(operation_type)
                kwargs['memory_config'] = config
                
                return await func(*args, **kwargs)
        
        return wrapper
    return decorator