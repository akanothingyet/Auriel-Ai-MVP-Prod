"""
Batch Processing Optimizer
===========================
Optimizes batch processing for AI systems
"""

import logging
import asyncio
from typing import List, Dict, Any, Optional, Callable, TypeVar, Generic
from dataclasses import dataclass
from collections import deque
import time
import threading

logger = logging.getLogger(__name__)

T = TypeVar('T')

@dataclass
class BatchConfig:
    """Configuration for batch processing"""
    min_batch_size: int = 1
    max_batch_size: int = 32
    max_wait_time: float = 1.0  # seconds
    adaptive: bool = True
    priority_enabled: bool = False


class BatchQueue(Generic[T]):
    """Queue for batch processing"""
    
    def __init__(self, config: BatchConfig):
        self.config = config
        self.queue: deque = deque()
        self.priority_queue: deque = deque()
        self.last_batch_time = time.time()
        self._lock = threading.Lock()
        
        # Adaptive batch sizing
        self.current_batch_size = config.min_batch_size
        self.processing_times: deque = deque(maxlen=10)
    
    def add(self, item: T, priority: bool = False):
        """Add item to queue"""
        with self._lock:
            if priority and self.config.priority_enabled:
                self.priority_queue.append(item)
            else:
                self.queue.append(item)
    
    def get_batch(self) -> Optional[List[T]]:
        """Get a batch of items"""
        with self._lock:
            batch = []
            
            # First take from priority queue
            while self.priority_queue and len(batch) < self.current_batch_size:
                batch.append(self.priority_queue.popleft())
            
            # Then from regular queue
            while self.queue and len(batch) < self.current_batch_size:
                batch.append(self.queue.popleft())
            
            return batch if batch else None
    
    def should_process(self) -> bool:
        """Check if batch should be processed"""
        with self._lock:
            total_items = len(self.queue) + len(self.priority_queue)
            
            # Process if we have enough items
            if total_items >= self.current_batch_size:
                return True
            
            # Process if timeout reached and we have items
            if total_items > 0:
                time_waited = time.time() - self.last_batch_time
                if time_waited >= self.config.max_wait_time:
                    return True
            
            return False
    
    def update_batch_size(self, processing_time: float, batch_size: int):
        """Update batch size based on processing time"""
        if not self.config.adaptive:
            return
        
        with self._lock:
            # Track processing time per item
            time_per_item = processing_time / batch_size if batch_size > 0 else 0
            self.processing_times.append(time_per_item)
            
            if len(self.processing_times) >= 5:
                avg_time = sum(self.processing_times) / len(self.processing_times)
                
                # Adjust batch size based on processing time
                if avg_time < 0.01:  # Very fast processing
                    self.current_batch_size = min(
                        self.current_batch_size * 2,
                        self.config.max_batch_size
                    )
                elif avg_time > 0.1:  # Slow processing
                    self.current_batch_size = max(
                        self.current_batch_size // 2,
                        self.config.min_batch_size
                    )
                
                logger.debug(f"Adjusted batch size to {self.current_batch_size} "
                           f"(avg time per item: {avg_time:.3f}s)")


class BatchProcessor:
    """Manages batch processing for AI systems"""
    
    def __init__(self):
        self.processors: Dict[str, Dict[str, Any]] = {}
        self.queues: Dict[str, BatchQueue] = {}
        self.stats: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        
        logger.info("Batch Processor initialized")
    
    def register_processor(
        self,
        name: str,
        process_func: Callable,
        config: Optional[BatchConfig] = None
    ):
        """Register a batch processor"""
        with self._lock:
            if config is None:
                config = BatchConfig()
            
            self.processors[name] = {
                'func': process_func,
                'config': config
            }
            self.queues[name] = BatchQueue(config)
            self.stats[name] = {
                'batches_processed': 0,
                'items_processed': 0,
                'total_time': 0.0,
                'errors': 0
            }
            
            logger.info(f"Registered batch processor: {name}")
    
    async def add_item(self, processor_name: str, item: Any, priority: bool = False):
        """Add item for batch processing"""
        if processor_name not in self.queues:
            raise ValueError(f"Unknown processor: {processor_name}")
        
        queue = self.queues[processor_name]
        queue.add(item, priority)
        
        # Check if we should process
        if queue.should_process():
            await self._process_batch(processor_name)
    
    async def _process_batch(self, processor_name: str):
        """Process a batch of items"""
        queue = self.queues[processor_name]
        processor = self.processors[processor_name]
        
        batch = queue.get_batch()
        if not batch:
            return
        
        start_time = time.time()
        
        try:
            # Get the processing function
            process_func = processor['func']
            
            # Process the batch
            if asyncio.iscoroutinefunction(process_func):
                results = await process_func(batch)
            else:
                # Run sync function in executor
                loop = asyncio.get_event_loop()
                results = await loop.run_in_executor(None, process_func, batch)
            
            # Update statistics
            processing_time = time.time() - start_time
            with self._lock:
                stats = self.stats[processor_name]
                stats['batches_processed'] += 1
                stats['items_processed'] += len(batch)
                stats['total_time'] += processing_time
            
            # Update adaptive batch size
            queue.update_batch_size(processing_time, len(batch))
            queue.last_batch_time = time.time()
            
            logger.debug(f"Processed batch of {len(batch)} items for {processor_name} "
                        f"in {processing_time:.3f}s")
            
            return results
            
        except Exception as e:
            logger.error(f"Error processing batch for {processor_name}: {e}")
            with self._lock:
                self.stats[processor_name]['errors'] += 1
            raise
    
    async def flush(self, processor_name: str):
        """Force process all pending items"""
        if processor_name not in self.queues:
            raise ValueError(f"Unknown processor: {processor_name}")
        
        queue = self.queues[processor_name]
        
        # Process all remaining batches
        while True:
            batch = queue.get_batch()
            if not batch:
                break
            
            await self._process_batch(processor_name)
    
    async def flush_all(self):
        """Flush all processors"""
        tasks = []
        for processor_name in self.processors:
            tasks.append(self.flush(processor_name))
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
    
    def optimize_batch_sizes(self):
        """Optimize batch sizes across all processors"""
        with self._lock:
            for name, stats in self.stats.items():
                if stats['batches_processed'] > 0:
                    avg_batch_time = stats['total_time'] / stats['batches_processed']
                    avg_items_per_batch = stats['items_processed'] / stats['batches_processed']
                    
                    queue = self.queues[name]
                    config = self.processors[name]['config']
                    
                    # Optimize based on performance
                    if avg_batch_time < 0.1 and avg_items_per_batch == config.max_batch_size:
                        # Can handle larger batches
                        config.max_batch_size = min(config.max_batch_size * 2, 128)
                        logger.info(f"Increased max batch size for {name} to {config.max_batch_size}")
                    elif avg_batch_time > 2.0:
                        # Reduce batch size for better responsiveness
                        config.max_batch_size = max(config.max_batch_size // 2, 1)
                        logger.info(f"Decreased max batch size for {name} to {config.max_batch_size}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get batch processing statistics"""
        with self._lock:
            return {
                'processors': list(self.processors.keys()),
                'stats': dict(self.stats),
                'queue_sizes': {
                    name: len(queue.queue) + len(queue.priority_queue)
                    for name, queue in self.queues.items()
                },
                'batch_sizes': {
                    name: queue.current_batch_size
                    for name, queue in self.queues.items()
                }
            }


# Singleton instance
_batch_processor = None

def get_batch_processor() -> BatchProcessor:
    """Get singleton batch processor instance"""
    global _batch_processor
    if _batch_processor is None:
        _batch_processor = BatchProcessor()
    return _batch_processor


# Helper function for video frame batching
def create_frame_batcher(max_batch_size: int = 16) -> BatchProcessor:
    """Create a batch processor optimized for video frames"""
    processor = BatchProcessor()
    
    # Configure for frame processing
    config = BatchConfig(
        min_batch_size=4,
        max_batch_size=max_batch_size,
        max_wait_time=0.5,  # 500ms max wait
        adaptive=True,
        priority_enabled=True  # Key frames get priority
    )
    
    return processor, config