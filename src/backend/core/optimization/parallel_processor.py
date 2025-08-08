"""
Parallel Processing Optimizer for AI Model Inference
===================================================

Optimizes parallel processing for AI model inference and video analysis
to achieve maximum GPU utilization and minimize processing time.
"""

import logging
import asyncio
import threading
import time
from typing import Dict, List, Any, Optional, Callable, Tuple
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from enum import Enum
import queue
import multiprocessing
import numpy as np

from ..gpu.gpu_manager import GPUManager, get_gpu_manager
from ..cache.video_processing_cache import VideoProcessingCache

logger = logging.getLogger(__name__)


class ProcessingMode(Enum):
    """Processing execution modes"""
    SEQUENTIAL = "sequential"
    PARALLEL_THREADS = "parallel_threads"
    PARALLEL_PROCESSES = "parallel_processes"
    ASYNC_BATCH = "async_batch"
    GPU_PIPELINE = "gpu_pipeline"


@dataclass
class ProcessingTask:
    """Individual processing task"""
    task_id: str
    model_name: str
    input_data: Any
    processing_function: Callable
    priority: int = 1  # 1 = highest
    estimated_time: float = 0.0
    dependencies: List[str] = None
    cache_key: Optional[str] = None


@dataclass
class BatchProcessingConfig:
    """Configuration for batch processing"""
    batch_size: int
    max_workers: int
    gpu_memory_limit: float
    timeout_seconds: float
    retry_attempts: int = 2
    enable_caching: bool = True


class ParallelProcessor:
    """
    High-performance parallel processor for AI model inference
    with intelligent batching, GPU optimization, and caching.
    """
    
    def __init__(self, 
                 gpu_manager: Optional[GPUManager] = None,
                 cache: Optional[VideoProcessingCache] = None,
                 max_workers: int = None):
        
        self.gpu_manager = gpu_manager or get_gpu_manager()
        self.cache = cache
        
        # Determine optimal worker count
        cpu_count = multiprocessing.cpu_count()
        if max_workers is None:
            if self.gpu_manager.is_gpu_available():
                # GPU available - fewer workers to avoid memory contention
                max_workers = min(4, cpu_count // 2)
            else:
                # CPU only - more workers
                max_workers = min(8, cpu_count)
        
        self.max_workers = max_workers
        
        # Thread pools for different types of processing
        self.thread_executor = ThreadPoolExecutor(max_workers=max_workers)
        self.process_executor = ProcessPoolExecutor(max_workers=min(max_workers, 4))
        
        # Task queues
        self.high_priority_queue = queue.PriorityQueue()
        self.normal_priority_queue = queue.PriorityQueue()
        self.batch_queue = queue.Queue()
        
        # Processing state
        self.active_tasks = {}
        self.completed_tasks = {}
        self.failed_tasks = {}
        
        # Performance tracking
        self.stats = {
            'total_tasks_processed': 0,
            'successful_tasks': 0,
            'failed_tasks': 0,
            'total_processing_time': 0.0,
            'avg_processing_time': 0.0,
            'gpu_utilization_avg': 0.0,
            'cache_hits': 0,
            'parallel_efficiency': 0.0
        }
        
        # Batch processing configurations for different models
        self.batch_configs = {
            'face_detection': BatchProcessingConfig(
                batch_size=16,
                max_workers=2,
                gpu_memory_limit=2.0,
                timeout_seconds=30.0
            ),
            'emotion_analysis': BatchProcessingConfig(
                batch_size=32,
                max_workers=2,
                gpu_memory_limit=1.5,
                timeout_seconds=20.0
            ),
            'clip_selection': BatchProcessingConfig(
                batch_size=8,
                max_workers=1,
                gpu_memory_limit=3.0,
                timeout_seconds=60.0
            ),
            'video_analysis': BatchProcessingConfig(
                batch_size=4,
                max_workers=1,
                gpu_memory_limit=4.0,
                timeout_seconds=120.0
            )
        }
        
        logger.info(f"ParallelProcessor initialized with {max_workers} workers")
    
    async def process_tasks_parallel(self, tasks: List[ProcessingTask], 
                                   mode: ProcessingMode = ProcessingMode.PARALLEL_THREADS) -> Dict[str, Any]:
        """
        Process multiple tasks in parallel with optimal strategy
        
        Args:
            tasks: List of processing tasks
            mode: Processing execution mode
            
        Returns:
            Results dictionary with task results and performance metrics
        """
        start_time = time.time()
        results = {}
        
        try:
            # Check cache first for all tasks
            cached_results, remaining_tasks = await self._check_cache_batch(tasks)
            results.update(cached_results)
            
            if not remaining_tasks:
                # All results were cached
                processing_time = time.time() - start_time
                return {
                    'results': results,
                    'processing_time': processing_time,
                    'cache_hit_ratio': 1.0,
                    'tasks_processed': len(tasks),
                    'mode': mode.value
                }
            
            # Process remaining tasks based on mode
            if mode == ProcessingMode.ASYNC_BATCH:
                batch_results = await self._process_async_batch(remaining_tasks)
            elif mode == ProcessingMode.GPU_PIPELINE:
                batch_results = await self._process_gpu_pipeline(remaining_tasks)
            elif mode == ProcessingMode.PARALLEL_THREADS:
                batch_results = await self._process_parallel_threads(remaining_tasks)
            elif mode == ProcessingMode.PARALLEL_PROCESSES:
                batch_results = await self._process_parallel_processes(remaining_tasks)
            else:
                batch_results = await self._process_sequential(remaining_tasks)
            
            results.update(batch_results)
            
            # Cache new results
            await self._cache_results_batch(remaining_tasks, batch_results)
            
        except Exception as e:
            logger.error(f"Error in parallel processing: {e}")
            # Return partial results
            pass
        
        processing_time = time.time() - start_time
        cache_hit_ratio = len(cached_results) / len(tasks) if tasks else 0.0
        
        # Update statistics
        self._update_stats(tasks, processing_time, cache_hit_ratio)
        
        return {
            'results': results,
            'processing_time': processing_time,
            'cache_hit_ratio': cache_hit_ratio,
            'tasks_processed': len(tasks),
            'mode': mode.value,
            'gpu_utilization': self._get_current_gpu_utilization()
        }
    
    async def _check_cache_batch(self, tasks: List[ProcessingTask]) -> Tuple[Dict[str, Any], List[ProcessingTask]]:
        """Check cache for multiple tasks in batch"""
        cached_results = {}
        remaining_tasks = []
        
        if not self.cache:
            return cached_results, tasks
        
        for task in tasks:
            if task.cache_key:
                cached_result = self.cache.get_model_result(task.model_name, task.cache_key)
                if cached_result is not None:
                    cached_results[task.task_id] = cached_result
                    self.stats['cache_hits'] += 1
                    continue
            
            remaining_tasks.append(task)
        
        return cached_results, remaining_tasks
    
    async def _cache_results_batch(self, tasks: List[ProcessingTask], results: Dict[str, Any]):
        """Cache results for multiple tasks"""
        if not self.cache:
            return
        
        for task in tasks:
            if task.task_id in results and task.cache_key:
                processing_time = task.estimated_time
                self.cache.cache_model_result(
                    task.model_name, 
                    task.cache_key, 
                    results[task.task_id],
                    processing_time
                )
    
    async def _process_async_batch(self, tasks: List[ProcessingTask]) -> Dict[str, Any]:
        """Process tasks using async batch processing"""
        results = {}
        
        # Group tasks by model for efficient batching
        model_groups = {}
        for task in tasks:
            if task.model_name not in model_groups:
                model_groups[task.model_name] = []
            model_groups[task.model_name].append(task)
        
        # Process each model group in optimal batches
        batch_futures = []
        
        for model_name, model_tasks in model_groups.items():
            config = self.batch_configs.get(model_name, self.batch_configs['video_analysis'])
            
            # Split into batches
            for i in range(0, len(model_tasks), config.batch_size):
                batch = model_tasks[i:i + config.batch_size]
                future = asyncio.create_task(self._process_model_batch(batch, config))
                batch_futures.append(future)
        
        # Wait for all batches to complete
        batch_results = await asyncio.gather(*batch_futures, return_exceptions=True)
        
        # Combine results
        for batch_result in batch_results:
            if isinstance(batch_result, dict):
                results.update(batch_result)
            elif isinstance(batch_result, Exception):
                logger.error(f"Batch processing error: {batch_result}")
        
        return results
    
    async def _process_model_batch(self, tasks: List[ProcessingTask], 
                                 config: BatchProcessingConfig) -> Dict[str, Any]:
        """Process a batch of tasks for the same model"""
        results = {}
        
        try:
            # Optimize GPU memory and batch size
            if self.gpu_manager.is_gpu_available():
                optimal_batch_size = self.gpu_manager.optimize_batch_size(
                    config.batch_size, 
                    config.gpu_memory_limit * 1024
                )
                
                # Further split if needed
                if len(tasks) > optimal_batch_size:
                    sub_batches = [tasks[i:i + optimal_batch_size] 
                                 for i in range(0, len(tasks), optimal_batch_size)]
                    
                    for sub_batch in sub_batches:
                        sub_results = await self._execute_batch(sub_batch, config)
                        results.update(sub_results)
                else:
                    results = await self._execute_batch(tasks, config)
            else:
                # CPU processing
                results = await self._execute_batch(tasks, config)
                
        except Exception as e:
            logger.error(f"Error processing model batch: {e}")
            # Process tasks individually as fallback
            for task in tasks:
                try:
                    result = await self._execute_single_task(task)
                    results[task.task_id] = result
                except Exception as task_error:
                    logger.error(f"Individual task {task.task_id} failed: {task_error}")
        
        return results
    
    async def _execute_batch(self, tasks: List[ProcessingTask], 
                           config: BatchProcessingConfig) -> Dict[str, Any]:
        """Execute a batch of tasks"""
        results = {}
        
        if not tasks:
            return results
        
        try:
            # Prepare batch input
            batch_inputs = [task.input_data for task in tasks]
            
            # Execute batch processing
            loop = asyncio.get_event_loop()
            
            # Use thread pool for blocking operations
            batch_results = await loop.run_in_executor(
                self.thread_executor,
                self._run_batch_processing,
                tasks[0].processing_function,  # Assume same function for batch
                batch_inputs,
                config.timeout_seconds
            )
            
            # Map results back to task IDs
            for i, task in enumerate(tasks):
                if i < len(batch_results):
                    results[task.task_id] = batch_results[i]
                    
        except Exception as e:
            logger.error(f"Batch execution error: {e}")
            # Fallback to individual processing
            for task in tasks:
                try:
                    result = await self._execute_single_task(task)
                    results[task.task_id] = result
                except:
                    pass
        
        return results
    
    def _run_batch_processing(self, processing_function: Callable, 
                            batch_inputs: List[Any], timeout: float) -> List[Any]:
        """Run batch processing in thread pool"""
        try:
            # This would call the actual batch processing function
            # For now, simulate batch processing
            return [processing_function(input_data) for input_data in batch_inputs]
        except Exception as e:
            logger.error(f"Batch processing function error: {e}")
            return []
    
    async def _execute_single_task(self, task: ProcessingTask) -> Any:
        """Execute a single task"""
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.thread_executor,
                task.processing_function,
                task.input_data
            )
            return result
        except Exception as e:
            logger.error(f"Single task execution error: {e}")
            raise
    
    async def _process_gpu_pipeline(self, tasks: List[ProcessingTask]) -> Dict[str, Any]:
        """Process tasks using GPU pipeline optimization"""
        results = {}
        
        if not self.gpu_manager.is_gpu_available():
            # Fall back to thread processing
            return await self._process_parallel_threads(tasks)
        
        try:
            # Create memory pool for efficient GPU usage
            self.gpu_manager.create_memory_pool(4.0)
            
            # Sort tasks by estimated GPU usage
            gpu_tasks = sorted(tasks, key=lambda t: t.estimated_time, reverse=True)
            
            # Process in GPU-optimized batches
            pipeline_results = await self._process_async_batch(gpu_tasks)
            results.update(pipeline_results)
            
        except Exception as e:
            logger.error(f"GPU pipeline error: {e}")
            # Fallback to parallel threads
            results = await self._process_parallel_threads(tasks)
        
        return results
    
    async def _process_parallel_threads(self, tasks: List[ProcessingTask]) -> Dict[str, Any]:
        """Process tasks using parallel threads"""
        results = {}
        
        try:
            # Create futures for all tasks
            loop = asyncio.get_event_loop()
            futures = {
                loop.run_in_executor(
                    self.thread_executor,
                    task.processing_function,
                    task.input_data
                ): task.task_id
                for task in tasks
            }
            
            # Wait for completion
            for future in as_completed(futures.keys()):
                try:
                    result = await future
                    task_id = futures[future]
                    results[task_id] = result
                except Exception as e:
                    task_id = futures[future]
                    logger.error(f"Thread task {task_id} failed: {e}")
                    
        except Exception as e:
            logger.error(f"Parallel threads error: {e}")
        
        return results
    
    async def _process_parallel_processes(self, tasks: List[ProcessingTask]) -> Dict[str, Any]:
        """Process tasks using parallel processes"""
        results = {}
        
        try:
            # Use process pool for CPU-intensive tasks
            loop = asyncio.get_event_loop()
            futures = {
                loop.run_in_executor(
                    self.process_executor,
                    task.processing_function,
                    task.input_data
                ): task.task_id
                for task in tasks
            }
            
            # Wait for completion
            for future in as_completed(futures.keys()):
                try:
                    result = await future
                    task_id = futures[future]
                    results[task_id] = result
                except Exception as e:
                    task_id = futures[future]
                    logger.error(f"Process task {task_id} failed: {e}")
                    
        except Exception as e:
            logger.error(f"Parallel processes error: {e}")
        
        return results
    
    async def _process_sequential(self, tasks: List[ProcessingTask]) -> Dict[str, Any]:
        """Process tasks sequentially (fallback)"""
        results = {}
        
        for task in tasks:
            try:
                result = await self._execute_single_task(task)
                results[task.task_id] = result
            except Exception as e:
                logger.error(f"Sequential task {task.task_id} failed: {e}")
        
        return results
    
    def _get_current_gpu_utilization(self) -> float:
        """Get current GPU utilization"""
        try:
            if self.gpu_manager.is_gpu_available():
                metrics = self.gpu_manager.get_utilization_metrics()
                return metrics.get('gpu_utilization_percent', 0.0)
        except:
            pass
        return 0.0
    
    def _update_stats(self, tasks: List[ProcessingTask], processing_time: float, cache_hit_ratio: float):
        """Update processing statistics"""
        self.stats['total_tasks_processed'] += len(tasks)
        self.stats['total_processing_time'] += processing_time
        
        # Update average processing time
        if self.stats['total_tasks_processed'] > 0:
            self.stats['avg_processing_time'] = (
                self.stats['total_processing_time'] / self.stats['total_tasks_processed']
            )
        
        # Update GPU utilization average
        current_gpu_util = self._get_current_gpu_utilization()
        self.stats['gpu_utilization_avg'] = (
            (self.stats['gpu_utilization_avg'] + current_gpu_util) / 2
        )
        
        # Calculate parallel efficiency
        sequential_time = sum(task.estimated_time for task in tasks)
        if sequential_time > 0:
            efficiency = min(1.0, sequential_time / processing_time)
            self.stats['parallel_efficiency'] = (
                (self.stats['parallel_efficiency'] + efficiency) / 2
            )
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get comprehensive performance statistics"""
        return {
            'total_tasks_processed': self.stats['total_tasks_processed'],
            'avg_processing_time': self.stats['avg_processing_time'],
            'gpu_utilization_avg': self.stats['gpu_utilization_avg'],
            'parallel_efficiency': self.stats['parallel_efficiency'],
            'cache_hits': self.stats['cache_hits'],
            'max_workers': self.max_workers,
            'gpu_available': self.gpu_manager.is_gpu_available(),
            'gpu_backend': self.gpu_manager.get_backend().value,
            'performance_rating': self._calculate_performance_rating()
        }
    
    def _calculate_performance_rating(self) -> str:
        """Calculate overall performance rating"""
        gpu_util = self.stats['gpu_utilization_avg']
        efficiency = self.stats['parallel_efficiency']
        
        if gpu_util >= 70 and efficiency >= 0.8:
            return 'excellent'
        elif gpu_util >= 60 and efficiency >= 0.7:
            return 'good'
        elif gpu_util >= 50 and efficiency >= 0.6:
            return 'fair'
        else:
            return 'needs_improvement'
    
    def optimize_for_video_processing(self) -> Dict[str, Any]:
        """Optimize parallel processor specifically for video processing"""
        optimizations = []
        
        # Adjust batch sizes based on current GPU utilization
        gpu_util = self._get_current_gpu_utilization()
        
        if gpu_util < 60:  # Under-utilized GPU
            # Increase batch sizes
            for model_name, config in self.batch_configs.items():
                old_batch_size = config.batch_size
                config.batch_size = min(config.batch_size * 1.5, 64)
                if config.batch_size != old_batch_size:
                    optimizations.append(f"Increased {model_name} batch size to {config.batch_size}")
        
        elif gpu_util > 85:  # Over-utilized GPU
            # Decrease batch sizes
            for model_name, config in self.batch_configs.items():
                old_batch_size = config.batch_size
                config.batch_size = max(config.batch_size * 0.8, 4)
                if config.batch_size != old_batch_size:
                    optimizations.append(f"Decreased {model_name} batch size to {config.batch_size}")
        
        # Adjust worker count based on performance
        efficiency = self.stats['parallel_efficiency']
        if efficiency < 0.7 and self.max_workers > 2:
            self.max_workers = max(2, self.max_workers - 1)
            optimizations.append(f"Reduced worker count to {self.max_workers}")
        elif efficiency > 0.9 and self.max_workers < 8:
            self.max_workers = min(8, self.max_workers + 1)
            optimizations.append(f"Increased worker count to {self.max_workers}")
        
        return {
            'optimizations_applied': optimizations,
            'current_gpu_utilization': gpu_util,
            'parallel_efficiency': efficiency,
            'max_workers': self.max_workers
        }
    
    def cleanup(self):
        """Clean up resources"""
        try:
            self.thread_executor.shutdown(wait=True)
            self.process_executor.shutdown(wait=True)
            logger.info("ParallelProcessor cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


# Utility functions for creating processing tasks
def create_video_analysis_task(video_id: str, video_data: Any, 
                             processing_function: Callable) -> ProcessingTask:
    """Create a video analysis processing task"""
    return ProcessingTask(
        task_id=f"video_analysis_{video_id}",
        model_name="video_analysis",
        input_data=video_data,
        processing_function=processing_function,
        priority=1,
        estimated_time=30.0,
        cache_key=f"video_{video_id}"
    )


def create_clip_selection_task(video_id: str, clip_data: Any, 
                             processing_function: Callable) -> ProcessingTask:
    """Create a clip selection processing task"""
    return ProcessingTask(
        task_id=f"clip_selection_{video_id}",
        model_name="clip_selection",
        input_data=clip_data,
        processing_function=processing_function,
        priority=2,
        estimated_time=15.0,
        cache_key=f"clips_{video_id}"
    )


def create_emotion_analysis_task(video_id: str, frame_data: Any, 
                                processing_function: Callable) -> ProcessingTask:
    """Create an emotion analysis processing task"""
    return ProcessingTask(
        task_id=f"emotion_analysis_{video_id}",
        model_name="emotion_analysis",
        input_data=frame_data,
        processing_function=processing_function,
        priority=3,
        estimated_time=5.0,
        cache_key=f"emotion_{video_id}"
    )