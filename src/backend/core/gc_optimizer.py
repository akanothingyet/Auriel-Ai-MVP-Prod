"""
Garbage Collection Optimizer
=============================
Optimizes garbage collection for AI systems
"""

import gc
import logging
import weakref
from typing import Any, Dict, List, Optional
import threading
import time

logger = logging.getLogger(__name__)

class GCOptimizer:
    """Manages garbage collection optimization for AI systems"""
    
    def __init__(self):
        # Configure GC thresholds for better performance
        # Default is (700, 10, 10) - we'll make it more aggressive
        gc.set_threshold(500, 10, 10)
        
        # Track weak references to large objects
        self.large_objects = weakref.WeakValueDictionary()
        self.gc_stats = {
            'collections': 0,
            'objects_freed': 0,
            'time_spent': 0.0
        }
        
        # GC scheduling
        self.auto_gc_enabled = True
        self.gc_interval = 60  # seconds
        self.last_gc_time = time.time()
        self._lock = threading.Lock()
        
        logger.info("GC Optimizer initialized with thresholds: %s", gc.get_threshold())
    
    def register_large_object(self, obj_id: str, obj: Any):
        """Register a large object for tracking"""
        try:
            self.large_objects[obj_id] = obj
            logger.debug(f"Registered large object: {obj_id}")
        except TypeError:
            # Object doesn't support weak references
            logger.debug(f"Cannot track object {obj_id} with weak reference")
    
    def unregister_object(self, obj_id: str):
        """Unregister a tracked object"""
        if obj_id in self.large_objects:
            del self.large_objects[obj_id]
            logger.debug(f"Unregistered object: {obj_id}")
    
    def optimize_collection(self):
        """Perform optimized garbage collection"""
        with self._lock:
            start_time = time.time()
            
            # Disable GC temporarily to batch operations
            was_enabled = gc.isenabled()
            gc.disable()
            
            try:
                # Collect in generations
                gen0_collected = gc.collect(0)  # Fast, young objects
                gen1_collected = gc.collect(1)  # Medium age
                gen2_collected = gc.collect(2)  # Old objects
                
                total_collected = gen0_collected + gen1_collected + gen2_collected
                
                # Update stats
                self.gc_stats['collections'] += 1
                self.gc_stats['objects_freed'] += total_collected
                self.gc_stats['time_spent'] += (time.time() - start_time)
                
                logger.info(f"GC collected {total_collected} objects "
                          f"(gen0: {gen0_collected}, gen1: {gen1_collected}, gen2: {gen2_collected})")
                
                # Clean up weak references
                self._cleanup_weak_refs()
                
                return total_collected
                
            finally:
                # Re-enable GC if it was enabled
                if was_enabled:
                    gc.enable()
                
                self.last_gc_time = time.time()
    
    def _cleanup_weak_refs(self):
        """Clean up dead weak references"""
        # WeakValueDictionary automatically removes dead refs
        alive_count = len(self.large_objects)
        if alive_count > 0:
            logger.debug(f"Tracking {alive_count} large objects")
    
    def should_collect(self) -> bool:
        """Determine if GC should run"""
        if not self.auto_gc_enabled:
            return False
        
        # Check time interval
        time_since_gc = time.time() - self.last_gc_time
        if time_since_gc < self.gc_interval:
            return False
        
        # Check memory pressure
        gc_stats = gc.get_stats()
        if gc_stats:
            # Check if generation 0 is getting full
            gen0_stats = gc_stats[0] if len(gc_stats) > 0 else {}
            if gen0_stats.get('collected', 0) > 1000:
                return True
        
        return True
    
    def configure_for_ai_workload(self):
        """Configure GC for AI/ML workloads"""
        # AI workloads often have:
        # - Large tensors/arrays that should be collected quickly
        # - Many small temporary objects
        # - Cyclic references in model graphs
        
        # More aggressive collection for young objects
        gc.set_threshold(400, 5, 5)
        
        # Enable automatic collection
        gc.enable()
        
        logger.info("GC configured for AI workload")
    
    def configure_for_batch_processing(self):
        """Configure GC for batch processing"""
        # Batch processing benefits from:
        # - Less frequent but more thorough collection
        # - Collection between batches
        
        # Less frequent collection
        gc.set_threshold(800, 20, 20)
        self.gc_interval = 120  # Collect every 2 minutes
        
        logger.info("GC configured for batch processing")
    
    def force_cleanup(self):
        """Force aggressive cleanup"""
        logger.info("Forcing aggressive cleanup...")
        
        # Clear all tracked objects
        self.large_objects.clear()
        
        # Multiple collection passes
        for _ in range(3):
            gc.collect()
        
        # Try to free memory from libraries
        self._cleanup_ml_libraries()
        
        logger.info("Aggressive cleanup completed")
    
    def _cleanup_ml_libraries(self):
        """Clean up ML library caches"""
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                torch.cuda.synchronize()
                logger.debug("Cleared PyTorch CUDA cache")
        except ImportError:
            pass
        
        try:
            import tensorflow as tf
            tf.keras.backend.clear_session()
            logger.debug("Cleared TensorFlow session")
        except ImportError:
            pass
        
        try:
            import numpy as np
            # Clear numpy cache if exists
            if hasattr(np, 'clear_cache'):
                np.clear_cache()
        except ImportError:
            pass
    
    def get_stats(self) -> Dict[str, Any]:
        """Get GC statistics"""
        with self._lock:
            gc_info = gc.get_stats() if hasattr(gc, 'get_stats') else []
            
            return {
                'enabled': gc.isenabled(),
                'thresholds': gc.get_threshold(),
                'collections': self.gc_stats['collections'],
                'objects_freed': self.gc_stats['objects_freed'],
                'time_spent': self.gc_stats['time_spent'],
                'tracked_objects': len(self.large_objects),
                'gc_counts': gc.get_count(),
                'gc_stats': gc_info
            }


# Singleton instance
_gc_optimizer = None

def get_gc_optimizer() -> GCOptimizer:
    """Get singleton GC optimizer instance"""
    global _gc_optimizer
    if _gc_optimizer is None:
        _gc_optimizer = GCOptimizer()
    return _gc_optimizer