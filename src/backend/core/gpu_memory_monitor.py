"""
GPU Memory Monitor
==================

Monitor GPU memory usage and prevent overload during AI system initialization.
Designed to prevent the user's monitors from going black due to GPU overload.
"""

import logging
import time
import threading
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass
from datetime import datetime

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    import nvidia_ml_py3 as nvml
    NVIDIA_ML_AVAILABLE = True
except ImportError:
    NVIDIA_ML_AVAILABLE = False

logger = logging.getLogger(__name__)

@dataclass
class GPUMemoryInfo:
    """GPU memory information"""
    total_mb: int
    used_mb: int
    free_mb: int
    utilization_percent: float
    temperature: Optional[int] = None
    power_usage: Optional[int] = None

@dataclass
class MemoryThreshold:
    """Memory usage thresholds"""
    warning_percent: float = 70.0
    critical_percent: float = 85.0
    emergency_percent: float = 95.0

class GPUMemoryMonitor:
    """
    Real-time GPU memory monitoring with overload prevention
    """
    
    def __init__(self, check_interval: float = 1.0):
        self.check_interval = check_interval
        self.is_monitoring = False
        self.thresholds = MemoryThreshold()
        self.callbacks: Dict[str, List[Callable]] = {
            'warning': [],
            'critical': [],
            'emergency': []
        }
        self.memory_history: List[GPUMemoryInfo] = []
        self.max_history = 300  # 5 minutes at 1-second intervals
        
        # Initialize NVIDIA ML if available
        self._init_nvidia_ml()
        
        logger.info("🔍 GPU Memory Monitor initialized")
    
    def _init_nvidia_ml(self):
        """Initialize NVIDIA Management Library"""
        if NVIDIA_ML_AVAILABLE:
            try:
                nvml.nvmlInit()
                self.nvidia_ml_available = True
                device_count = nvml.nvmlDeviceGetCount()
                logger.info(f"✅ NVIDIA ML initialized. Found {device_count} GPU(s)")
            except Exception as e:
                logger.warning(f"⚠️ NVIDIA ML initialization failed: {e}")
                self.nvidia_ml_available = False
        else:
            self.nvidia_ml_available = False
    
    def get_gpu_memory_info(self, device_id: int = 0) -> Optional[GPUMemoryInfo]:
        """Get current GPU memory information"""
        try:
            if self.nvidia_ml_available:
                # Use NVIDIA ML for detailed info
                handle = nvml.nvmlDeviceGetHandleByIndex(device_id)
                mem_info = nvml.nvmlDeviceGetMemoryInfo(handle)
                
                # Convert to MB
                total_mb = mem_info.total // (1024 * 1024)
                used_mb = mem_info.used // (1024 * 1024)
                free_mb = mem_info.free // (1024 * 1024)
                
                utilization_percent = (used_mb / total_mb) * 100
                
                # Get additional info if available
                try:
                    temp = nvml.nvmlDeviceGetTemperature(handle, nvml.NVML_TEMPERATURE_GPU)
                except:
                    temp = None
                
                try:
                    power = nvml.nvmlDeviceGetPowerUsage(handle) // 1000  # Convert to watts
                except:
                    power = None
                
                return GPUMemoryInfo(
                    total_mb=total_mb,
                    used_mb=used_mb,
                    free_mb=free_mb,
                    utilization_percent=utilization_percent,
                    temperature=temp,
                    power_usage=power
                )
                
            elif TORCH_AVAILABLE and torch.cuda.is_available():
                # Fallback to PyTorch
                total_bytes = torch.cuda.get_device_properties(device_id).total_memory
                allocated_bytes = torch.cuda.memory_allocated(device_id)
                cached_bytes = torch.cuda.memory_reserved(device_id)
                
                total_mb = total_bytes // (1024 * 1024)
                used_mb = cached_bytes // (1024 * 1024)
                free_mb = total_mb - used_mb
                
                utilization_percent = (used_mb / total_mb) * 100
                
                return GPUMemoryInfo(
                    total_mb=total_mb,
                    used_mb=used_mb,
                    free_mb=free_mb,
                    utilization_percent=utilization_percent
                )
            else:
                logger.warning("No GPU monitoring method available")
                return None
                
        except Exception as e:
            logger.error(f"Failed to get GPU memory info: {e}")
            return None
    
    def add_callback(self, threshold_type: str, callback: Callable[[GPUMemoryInfo], None]):
        """Add callback for memory threshold events"""
        if threshold_type in self.callbacks:
            self.callbacks[threshold_type].append(callback)
            logger.info(f"📋 Added {threshold_type} callback")
    
    def set_thresholds(self, warning: float = 70.0, critical: float = 85.0, emergency: float = 95.0):
        """Set memory usage thresholds"""
        self.thresholds = MemoryThreshold(warning, critical, emergency)
        logger.info(f"🎯 Updated thresholds: Warning={warning}%, Critical={critical}%, Emergency={emergency}%")
    
    def start_monitoring(self):
        """Start continuous GPU memory monitoring"""
        if self.is_monitoring:
            logger.warning("⚠️ GPU monitoring already running")
            return
        
        self.is_monitoring = True
        
        def monitor_loop():
            logger.info("🔄 Starting GPU memory monitoring loop")
            last_status = None
            
            while self.is_monitoring:
                try:
                    memory_info = self.get_gpu_memory_info()
                    if memory_info:
                        # Add to history
                        self.memory_history.append(memory_info)
                        if len(self.memory_history) > self.max_history:
                            self.memory_history = self.memory_history[-self.max_history:]
                        
                        # Check thresholds
                        current_status = self._check_thresholds(memory_info)
                        
                        # Log status changes
                        if current_status != last_status:
                            self._log_status_change(memory_info, current_status)
                            last_status = current_status
                        
                        # Trigger callbacks
                        if current_status and current_status in self.callbacks:
                            for callback in self.callbacks[current_status]:
                                try:
                                    callback(memory_info)
                                except Exception as e:
                                    logger.error(f"Callback error: {e}")
                    
                    time.sleep(self.check_interval)
                    
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    time.sleep(self.check_interval)
            
            logger.info("🛑 GPU memory monitoring stopped")
        
        # Start monitoring in background thread
        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
        logger.info("✅ GPU memory monitoring started")
    
    def stop_monitoring(self):
        """Stop GPU memory monitoring"""
        self.is_monitoring = False
        logger.info("🛑 GPU memory monitoring stop requested")
    
    def _check_thresholds(self, memory_info: GPUMemoryInfo) -> Optional[str]:
        """Check if memory usage exceeds thresholds"""
        utilization = memory_info.utilization_percent
        
        if utilization >= self.thresholds.emergency_percent:
            return 'emergency'
        elif utilization >= self.thresholds.critical_percent:
            return 'critical'
        elif utilization >= self.thresholds.warning_percent:
            return 'warning'
        else:
            return None
    
    def _log_status_change(self, memory_info: GPUMemoryInfo, status: Optional[str]):
        """Log memory status changes"""
        if status == 'emergency':
            logger.error(f"🚨 EMERGENCY: GPU memory at {memory_info.utilization_percent:.1f}% ({memory_info.used_mb}MB/{memory_info.total_mb}MB)")
        elif status == 'critical':
            logger.warning(f"🔴 CRITICAL: GPU memory at {memory_info.utilization_percent:.1f}% ({memory_info.used_mb}MB/{memory_info.total_mb}MB)")
        elif status == 'warning':
            logger.warning(f"🟡 WARNING: GPU memory at {memory_info.utilization_percent:.1f}% ({memory_info.used_mb}MB/{memory_info.total_mb}MB)")
        else:
            logger.info(f"✅ NORMAL: GPU memory at {memory_info.utilization_percent:.1f}% ({memory_info.used_mb}MB/{memory_info.total_mb}MB)")
    
    def get_memory_summary(self) -> Dict[str, Any]:
        """Get current memory usage summary"""
        memory_info = self.get_gpu_memory_info()
        if not memory_info:
            return {"status": "unavailable"}
        
        status = self._check_thresholds(memory_info) or "normal"
        
        return {
            "status": status,
            "utilization_percent": memory_info.utilization_percent,
            "used_mb": memory_info.used_mb,
            "total_mb": memory_info.total_mb,
            "free_mb": memory_info.free_mb,
            "temperature": memory_info.temperature,
            "power_usage": memory_info.power_usage,
            "thresholds": {
                "warning": self.thresholds.warning_percent,
                "critical": self.thresholds.critical_percent,
                "emergency": self.thresholds.emergency_percent
            }
        }
    
    def get_memory_trend(self, minutes: int = 5) -> Dict[str, Any]:
        """Get memory usage trend over time"""
        if not self.memory_history:
            return {"status": "no_data"}
        
        # Get samples from the last N minutes
        samples_needed = min(len(self.memory_history), int(minutes * 60 / self.check_interval))
        recent_samples = self.memory_history[-samples_needed:]
        
        if len(recent_samples) < 2:
            return {"status": "insufficient_data"}
        
        # Calculate trend
        start_usage = recent_samples[0].utilization_percent
        end_usage = recent_samples[-1].utilization_percent
        avg_usage = sum(s.utilization_percent for s in recent_samples) / len(recent_samples)
        max_usage = max(s.utilization_percent for s in recent_samples)
        
        trend = "stable"
        change = end_usage - start_usage
        if change > 5:
            trend = "increasing"
        elif change < -5:
            trend = "decreasing"
        
        return {
            "trend": trend,
            "change_percent": change,
            "avg_usage": avg_usage,
            "max_usage": max_usage,
            "sample_count": len(recent_samples),
            "minutes": minutes
        }
    
    def force_gpu_cleanup(self):
        """Force GPU memory cleanup"""
        logger.info("🧹 Forcing GPU memory cleanup...")
        
        try:
            if TORCH_AVAILABLE and torch.cuda.is_available():
                torch.cuda.empty_cache()
                torch.cuda.synchronize()
                logger.info("✅ PyTorch GPU cache cleared")
            
            # Force garbage collection
            import gc
            gc.collect()
            logger.info("✅ Python garbage collection completed")
            
        except Exception as e:
            logger.error(f"❌ GPU cleanup failed: {e}")

# Global instance
_monitor_instance = None
_monitor_lock = threading.Lock()

def get_gpu_monitor() -> GPUMemoryMonitor:
    """Get global GPU memory monitor instance"""
    global _monitor_instance
    
    if _monitor_instance is None:
        with _monitor_lock:
            if _monitor_instance is None:
                _monitor_instance = GPUMemoryMonitor()
    
    return _monitor_instance

def setup_emergency_callbacks():
    """Setup emergency callbacks to prevent system overload"""
    monitor = get_gpu_monitor()
    
    def emergency_callback(memory_info: GPUMemoryInfo):
        """Emergency callback when GPU memory is critically high"""
        logger.error("🚨 EMERGENCY GPU MEMORY OVERLOAD DETECTED!")
        logger.error(f"Memory usage: {memory_info.utilization_percent:.1f}% ({memory_info.used_mb}MB/{memory_info.total_mb}MB)")
        logger.error("🛑 Triggering emergency memory cleanup...")
        
        # Force cleanup
        monitor.force_gpu_cleanup()
        
        # Log current memory state
        time.sleep(1)  # Wait for cleanup
        updated_info = monitor.get_gpu_memory_info()
        if updated_info:
            logger.info(f"📊 After cleanup: {updated_info.utilization_percent:.1f}% ({updated_info.used_mb}MB/{updated_info.total_mb}MB)")
    
    def critical_callback(memory_info: GPUMemoryInfo):
        """Critical callback to warn about high memory usage"""
        logger.warning("🔴 CRITICAL GPU MEMORY USAGE!")
        logger.warning(f"Memory usage: {memory_info.utilization_percent:.1f}% ({memory_info.used_mb}MB/{memory_info.total_mb}MB)")
        logger.warning("Consider reducing concurrent AI model loads or using shared services")
    
    # Register callbacks
    monitor.add_callback('emergency', emergency_callback)
    monitor.add_callback('critical', critical_callback)