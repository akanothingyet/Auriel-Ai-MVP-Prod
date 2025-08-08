"""
Optimization Manager - Parallel processing, memory management, caching, and progress tracking
"""

import os
import psutil
import threading
import multiprocessing
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any, Union, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import logging
import json
import hashlib
import pickle
import shutil
from functools import lru_cache
from collections import OrderedDict
import asyncio
from contextlib import contextmanager
import numpy as np

from backend.core.platform import Platform
from backend.core.filesystem import SafePath

logger = logging.getLogger(__name__)

@dataclass
class TaskProgress:
    """Progress tracking for individual tasks"""
    task_id: str
    task_name: str
    total_steps: int
    current_step: int
    start_time: datetime
    estimated_completion: Optional[datetime] = None
    status: str = "pending"  # pending, running, completed, failed
    error_message: Optional[str] = None
    
    @property
    def progress_percentage(self) -> float:
        if self.total_steps == 0:
            return 0.0
        return (self.current_step / self.total_steps) * 100
        
    @property
    def elapsed_time(self) -> timedelta:
        return datetime.now() - self.start_time
        
    def estimate_completion(self):
        """Estimate completion time based on current progress"""
        if self.current_step == 0 or self.current_step >= self.total_steps:
            return None
            
        elapsed = self.elapsed_time.total_seconds()
        rate = self.current_step / elapsed
        remaining_steps = self.total_steps - self.current_step
        remaining_seconds = remaining_steps / rate
        
        self.estimated_completion = datetime.now() + timedelta(seconds=remaining_seconds)
        return self.estimated_completion

class MemoryManager:
    """Manages memory usage for video processing"""
    
    def __init__(self, max_memory_percent: float = 80.0):
        self.max_memory_percent = max_memory_percent
        self.platform = Platform()
        
    def get_available_memory(self) -> int:
        """Get available memory in bytes"""
        memory = psutil.virtual_memory()
        return memory.available
        
    def get_memory_usage(self) -> float:
        """Get current memory usage percentage"""
        memory = psutil.virtual_memory()
        return memory.percent
        
    def can_allocate(self, size_bytes: int) -> bool:
        """Check if we can allocate memory without exceeding limits"""
        memory = psutil.virtual_memory()
        after_allocation = ((memory.used + size_bytes) / memory.total) * 100
        return after_allocation < self.max_memory_percent
        
    @contextmanager
    def memory_limit(self, limit_mb: int):
        """Context manager to limit memory usage"""
        if self.platform.get_os() != "windows":
            import resource
            
            # Get current limits
            soft, hard = resource.getrlimit(resource.RLIMIT_AS)
            
            # Set new limit
            limit_bytes = limit_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (limit_bytes, hard))
            
            try:
                yield
            finally:
                # Restore original limits
                resource.setrlimit(resource.RLIMIT_AS, (soft, hard))
        else:
            # Windows doesn't support resource limits in the same way
            yield
            
    def optimize_chunk_size(self, total_size: int, 
                          target_chunks: int = 10) -> int:
        """Calculate optimal chunk size based on available memory"""
        available = self.get_available_memory()
        max_chunk = int(available * 0.2)  # Use up to 20% of available memory
        
        ideal_chunk = total_size // target_chunks
        return min(ideal_chunk, max_chunk)

class CacheManager:
    """Manages caching for processed video data"""
    
    def __init__(self, cache_dir: Optional[Path] = None, 
                 max_cache_size_gb: float = 10.0):
        self.safe_path = SafePath()
        
        if cache_dir:
            self.cache_dir = self.safe_path.validate(cache_dir)
        else:
            self.cache_dir = self.safe_path.get_temp_dir() / "auriel_cache"
            
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.max_cache_size = max_cache_size_gb * 1024 * 1024 * 1024
        self.cache_index = self._load_cache_index()
        
    def _load_cache_index(self) -> OrderedDict:
        """Load cache index from disk"""
        index_file = self.cache_dir / "cache_index.json"
        if index_file.exists():
            try:
                with open(index_file, 'r') as f:
                    data = json.load(f)
                    return OrderedDict(data)
            except:
                pass
        return OrderedDict()
        
    def _save_cache_index(self):
        """Save cache index to disk"""
        index_file = self.cache_dir / "cache_index.json"
        with open(index_file, 'w') as f:
            json.dump(dict(self.cache_index), f)
            
    def _get_cache_key(self, operation: str, params: Dict[str, Any]) -> str:
        """Generate cache key from operation and parameters"""
        key_data = f"{operation}:{json.dumps(params, sort_keys=True)}"
        return hashlib.sha256(key_data.encode()).hexdigest()
        
    def get(self, operation: str, params: Dict[str, Any]) -> Optional[Any]:
        """Get cached result"""
        key = self._get_cache_key(operation, params)
        
        if key in self.cache_index:
            cache_file = self.cache_dir / f"{key}.pkl"
            if cache_file.exists():
                try:
                    with open(cache_file, 'rb') as f:
                        # Update access time
                        self.cache_index[key] = datetime.now().isoformat()
                        self.cache_index.move_to_end(key)
                        self._save_cache_index()
                        return pickle.load(f)
                except Exception as e:
                    logger.error(f"Error loading cache: {e}")
                    
        return None
        
    def set(self, operation: str, params: Dict[str, Any], result: Any):
        """Cache result"""
        key = self._get_cache_key(operation, params)
        cache_file = self.cache_dir / f"{key}.pkl"
        
        try:
            # Check cache size and evict if necessary
            self._enforce_cache_limit()
            
            # Save to cache
            with open(cache_file, 'wb') as f:
                pickle.dump(result, f)
                
            # Update index
            self.cache_index[key] = datetime.now().isoformat()
            self._save_cache_index()
            
        except Exception as e:
            logger.error(f"Error saving to cache: {e}")
            
    def _enforce_cache_limit(self):
        """Remove old items if cache exceeds size limit"""
        total_size = sum(f.stat().st_size for f in self.cache_dir.glob("*.pkl"))
        
        while total_size > self.max_cache_size and len(self.cache_index) > 0:
            # Remove oldest item
            oldest_key = next(iter(self.cache_index))
            cache_file = self.cache_dir / f"{oldest_key}.pkl"
            
            if cache_file.exists():
                file_size = cache_file.stat().st_size
                cache_file.unlink()
                total_size -= file_size
                
            del self.cache_index[oldest_key]
            
    def clear(self):
        """Clear all cache"""
        for cache_file in self.cache_dir.glob("*.pkl"):
            cache_file.unlink()
        self.cache_index.clear()
        self._save_cache_index()

class OptimizationManager:
    """Manages optimization strategies for video processing"""
    
    def __init__(self, max_workers: Optional[int] = None,
                 enable_memory_management: bool = True,
                 enable_caching: bool = True):
        self.platform = Platform()
        self.safe_path = SafePath()
        
        # Determine optimal worker count
        if max_workers is None:
            cpu_count = multiprocessing.cpu_count()
            self.max_workers = max(1, cpu_count - 1)  # Leave one CPU free
        else:
            self.max_workers = max_workers
            
        # Initialize thread and process pools
        self.thread_pool = ThreadPoolExecutor(max_workers=self.max_workers)
        self.process_pool = ProcessPoolExecutor(max_workers=max(1, self.max_workers // 2))
        
        # Initialize managers
        self.memory_manager = MemoryManager() if enable_memory_management else None
        self.cache_manager = CacheManager() if enable_caching else None
        
        # Progress tracking
        self.active_tasks: Dict[str, TaskProgress] = {}
        self.task_lock = threading.Lock()
        
        # I/O optimization
        self.io_buffer_size = 8 * 1024 * 1024  # 8MB buffer
        
    def create_task(self, task_id: str, task_name: str, 
                   total_steps: int) -> TaskProgress:
        """Create a new task for progress tracking"""
        task = TaskProgress(
            task_id=task_id,
            task_name=task_name,
            total_steps=total_steps,
            current_step=0,
            start_time=datetime.now(),
            status="pending"
        )
        
        with self.task_lock:
            self.active_tasks[task_id] = task
            
        return task
        
    def update_progress(self, task_id: str, current_step: int, 
                       status: Optional[str] = None):
        """Update task progress"""
        with self.task_lock:
            if task_id in self.active_tasks:
                task = self.active_tasks[task_id]
                task.current_step = current_step
                if status:
                    task.status = status
                task.estimate_completion()
                
    def get_progress(self, task_id: Optional[str] = None) -> Union[TaskProgress, Dict[str, TaskProgress]]:
        """Get progress for specific task or all tasks"""
        with self.task_lock:
            if task_id:
                return self.active_tasks.get(task_id)
            return self.active_tasks.copy()
            
    def parallel_process_frames(self, frames: List[np.ndarray], 
                              process_func: Callable,
                              task_name: str = "Frame Processing") -> List[Any]:
        """Process frames in parallel"""
        task_id = f"frames_{datetime.now().timestamp()}"
        task = self.create_task(task_id, task_name, len(frames))
        
        results = [None] * len(frames)
        
        try:
            # Check memory before processing
            if self.memory_manager:
                frame_size = frames[0].nbytes if frames else 0
                total_size = frame_size * len(frames)
                
                if not self.memory_manager.can_allocate(total_size):
                    logger.warning("Insufficient memory for parallel processing, using sequential")
                    # Fall back to sequential processing
                    for i, frame in enumerate(frames):
                        results[i] = process_func(frame)
                        self.update_progress(task_id, i + 1, "running")
                    self.update_progress(task_id, len(frames), "completed")
                    return results
                    
            # Submit tasks to thread pool
            futures = {}
            for i, frame in enumerate(frames):
                future = self.thread_pool.submit(process_func, frame)
                futures[future] = i
                
            # Collect results
            for future in as_completed(futures):
                idx = futures[future]
                try:
                    results[idx] = future.result()
                    self.update_progress(task_id, idx + 1, "running")
                except Exception as e:
                    logger.error(f"Error processing frame {idx}: {e}")
                    task.error_message = str(e)
                    
            self.update_progress(task_id, len(frames), "completed")
            
        except Exception as e:
            logger.error(f"Error in parallel frame processing: {e}")
            self.update_progress(task_id, task.current_step, "failed")
            
        return results
        
    def parallel_process_videos(self, video_paths: List[Path], 
                              process_func: Callable,
                              use_processes: bool = True) -> Dict[str, Any]:
        """Process multiple videos in parallel"""
        task_id = f"videos_{datetime.now().timestamp()}"
        task = self.create_task(task_id, "Video Processing", len(video_paths))
        
        results = {}
        pool = self.process_pool if use_processes else self.thread_pool
        
        try:
            # Submit tasks
            futures = {}
            for video_path in video_paths:
                # Check cache first
                if self.cache_manager:
                    cached = self.cache_manager.get("video_process", {"path": str(video_path)})
                    if cached is not None:
                        results[str(video_path)] = cached
                        self.update_progress(task_id, len(results), "running")
                        continue
                        
                future = pool.submit(process_func, video_path)
                futures[future] = video_path
                
            # Collect results
            for future in as_completed(futures):
                video_path = futures[future]
                try:
                    result = future.result()
                    results[str(video_path)] = result
                    
                    # Cache result
                    if self.cache_manager:
                        self.cache_manager.set("video_process", 
                                             {"path": str(video_path)}, result)
                        
                    self.update_progress(task_id, len(results), "running")
                    
                except Exception as e:
                    logger.error(f"Error processing {video_path}: {e}")
                    results[str(video_path)] = {"error": str(e)}
                    
            self.update_progress(task_id, len(video_paths), "completed")
            
        except Exception as e:
            logger.error(f"Error in parallel video processing: {e}")
            self.update_progress(task_id, task.current_step, "failed")
            
        return results
        
    @contextmanager
    def optimized_io(self, file_path: Path, mode: str = 'rb'):
        """Optimized file I/O with buffering"""
        file_handle = None
        try:
            # Use larger buffer for better I/O performance
            file_handle = open(file_path, mode, buffering=self.io_buffer_size)
            yield file_handle
        finally:
            if file_handle:
                file_handle.close()
                
    def optimize_video_chunks(self, video_path: Path, 
                            chunk_duration: float = 60.0) -> List[Tuple[float, float]]:
        """Split video into optimal chunks for processing"""
        # Get video duration
        import subprocess
        cmd = ['ffprobe', '-v', 'error', '-show_entries', 
               'format=duration', '-of', 'default=nw=1:nk=1', str(video_path)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        try:
            total_duration = float(result.stdout.strip())
        except:
            logger.error("Could not determine video duration")
            return [(0, None)]
            
        # Calculate optimal chunk size based on available memory
        if self.memory_manager:
            # Estimate memory usage per second of video
            # Rough estimate: 1080p @ 30fps ≈ 200MB/minute uncompressed
            mb_per_minute = 200
            available_mb = self.memory_manager.get_available_memory() / (1024 * 1024)
            max_chunk_minutes = available_mb * 0.3 / mb_per_minute  # Use 30% of available
            chunk_duration = min(chunk_duration, max_chunk_minutes * 60)
            
        # Generate chunks
        chunks = []
        current = 0
        while current < total_duration:
            end = min(current + chunk_duration, total_duration)
            chunks.append((current, end))
            current = end
            
        return chunks
        
    async def async_process_queue(self, queue: asyncio.Queue, 
                                process_func: Callable,
                                num_workers: int = 4):
        """Asynchronously process items from a queue"""
        async def worker(worker_id: int):
            while True:
                item = await queue.get()
                if item is None:  # Poison pill
                    break
                    
                try:
                    # Run in thread pool to avoid blocking
                    loop = asyncio.get_event_loop()
                    await loop.run_in_executor(self.thread_pool, process_func, item)
                except Exception as e:
                    logger.error(f"Worker {worker_id} error: {e}")
                finally:
                    queue.task_done()
                    
        # Create workers
        workers = [asyncio.create_task(worker(i)) for i in range(num_workers)]
        
        # Wait for queue to be processed
        await queue.join()
        
        # Stop workers
        for _ in workers:
            await queue.put(None)
            
        await asyncio.gather(*workers)
        
    def cleanup(self):
        """Clean up resources"""
        self.thread_pool.shutdown(wait=True)
        self.process_pool.shutdown(wait=True)
        
        if self.cache_manager:
            # Clean old cache entries
            cutoff = datetime.now() - timedelta(days=7)
            for key, timestamp in list(self.cache_index.items()):
                if datetime.fromisoformat(timestamp) < cutoff:
                    cache_file = self.cache_dir / f"{key}.pkl"
                    if cache_file.exists():
                        cache_file.unlink()
                    del self.cache_index[key]
            self.cache_manager._save_cache_index()
            
    def get_system_stats(self) -> Dict[str, Any]:
        """Get current system performance statistics"""
        stats = {
            'cpu_percent': psutil.cpu_percent(interval=0.1),
            'memory_percent': psutil.virtual_memory().percent,
            'memory_available_gb': psutil.virtual_memory().available / (1024**3),
            'disk_usage_percent': psutil.disk_usage('/').percent,
            'active_tasks': len(self.active_tasks),
            'thread_pool_active': self.thread_pool._threads,
            'process_pool_active': len(self.process_pool._processes)
        }
        
        # Add GPU stats if available
        try:
            import GPUtil
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]
                stats['gpu_usage_percent'] = gpu.load * 100
                stats['gpu_memory_percent'] = gpu.memoryUtil * 100
                stats['gpu_temperature'] = gpu.temperature
        except:
            pass
            
        return stats