"""
Memory Monitor for AI Systems
==============================
Monitors and manages memory consumption for all AI systems
"""

import gc
import logging
import psutil
import threading
import time
from typing import Dict, Any, Optional
from collections import defaultdict
import tracemalloc

logger = logging.getLogger(__name__)

class MemoryMonitor:
    """Monitors and manages memory for AI systems"""
    
    def __init__(self):
        self.system_memory = defaultdict(dict)
        self.peak_memory = defaultdict(float)
        self.monitoring = False
        self.monitor_thread = None
        self._lock = threading.Lock()
        
        # Memory thresholds (in MB)
        self.WARNING_THRESHOLD = 500  # 500MB per system
        self.CRITICAL_THRESHOLD = 1000  # 1GB per system
        self.TOTAL_WARNING = 4000  # 4GB total
        
        # Start tracemalloc for detailed tracking
        try:
            tracemalloc.start()
        except:
            logger.warning("Could not start tracemalloc")
    
    def start_monitoring(self):
        """Start background memory monitoring"""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("Memory monitoring started")
    
    def stop_monitoring(self):
        """Stop memory monitoring"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
        logger.info("Memory monitoring stopped")
    
    def _monitor_loop(self):
        """Background monitoring loop"""
        while self.monitoring:
            try:
                # Get current memory usage
                process = psutil.Process()
                memory_info = process.memory_info()
                
                # Convert to MB
                rss_mb = memory_info.rss / 1024 / 1024
                
                # Check thresholds
                if rss_mb > self.TOTAL_WARNING:
                    logger.warning(f"High total memory usage: {rss_mb:.1f}MB")
                    self._trigger_cleanup()
                
                # Sleep for monitoring interval
                time.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"Error in memory monitoring: {e}")
                time.sleep(30)  # Wait longer on error
    
    def record_system_memory(self, system_id: str, memory_mb: float):
        """Record memory usage for a specific system"""
        with self._lock:
            self.system_memory[system_id]['current'] = memory_mb
            self.system_memory[system_id]['timestamp'] = time.time()
            
            # Update peak
            if memory_mb > self.peak_memory[system_id]:
                self.peak_memory[system_id] = memory_mb
            
            # Check system threshold
            if memory_mb > self.WARNING_THRESHOLD:
                logger.warning(f"System {system_id} using {memory_mb:.1f}MB (threshold: {self.WARNING_THRESHOLD}MB)")
            
            if memory_mb > self.CRITICAL_THRESHOLD:
                logger.critical(f"System {system_id} using {memory_mb:.1f}MB - consider optimization!")
    
    def get_system_memory(self, system_id: str) -> Optional[float]:
        """Get current memory usage for a system"""
        with self._lock:
            return self.system_memory.get(system_id, {}).get('current')
    
    def get_total_memory(self) -> float:
        """Get total memory usage across all systems"""
        with self._lock:
            return sum(
                data.get('current', 0) 
                for data in self.system_memory.values()
            )
    
    def get_memory_report(self) -> Dict[str, Any]:
        """Generate memory usage report"""
        with self._lock:
            process = psutil.Process()
            memory_info = process.memory_info()
            
            return {
                'total_rss_mb': memory_info.rss / 1024 / 1024,
                'total_vms_mb': memory_info.vms / 1024 / 1024,
                'system_memory': dict(self.system_memory),
                'peak_memory': dict(self.peak_memory),
                'cpu_percent': process.cpu_percent(),
                'num_threads': process.num_threads(),
                'gc_stats': gc.get_stats()
            }
    
    def _trigger_cleanup(self):
        """Trigger memory cleanup"""
        logger.info("Triggering memory cleanup...")
        
        # Force garbage collection
        collected = gc.collect()
        logger.info(f"Garbage collection freed {collected} objects")
        
        # Clear system caches if implemented
        self._clear_system_caches()
    
    def _clear_system_caches(self):
        """Clear caches from AI systems"""
        # This would interface with actual AI systems
        # For now, just log the action
        logger.info("Clearing AI system caches...")
        
        # Clear any module-level caches
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                logger.info("Cleared PyTorch CUDA cache")
        except ImportError:
            pass
        
        try:
            import tensorflow as tf
            tf.keras.backend.clear_session()
            logger.info("Cleared TensorFlow session")
        except ImportError:
            pass
    
    def optimize_memory(self):
        """Perform memory optimization"""
        logger.info("Running memory optimization...")
        
        # Garbage collection levels
        gc.collect(0)  # Collect youngest generation
        gc.collect(1)  # Collect middle generation  
        gc.collect(2)  # Collect oldest generation
        
        # Get memory snapshot if tracemalloc is running
        try:
            snapshot = tracemalloc.take_snapshot()
            top_stats = snapshot.statistics('lineno')[:10]
            
            logger.info("Top memory consumers:")
            for stat in top_stats:
                logger.info(f"  {stat}")
        except:
            pass
        
        # Clear system caches
        self._clear_system_caches()
        
        # Report results
        report = self.get_memory_report()
        logger.info(f"Memory after optimization: {report['total_rss_mb']:.1f}MB")
        
        return report


# Singleton instance
_memory_monitor = None

def get_memory_monitor() -> MemoryMonitor:
    """Get singleton memory monitor instance"""
    global _memory_monitor
    if _memory_monitor is None:
        _memory_monitor = MemoryMonitor()
    return _memory_monitor