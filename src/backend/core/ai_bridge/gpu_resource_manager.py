"""
GPU Resource Manager - Checkpoint 12.1.5
=========================================

GPU resource pool management system for AI tasks with allocation, deallocation,
utilization monitoring, and CPU fallback capabilities.
"""

import asyncio
import logging
import time
import json
import os
import uuid
from typing import Dict, Any, Optional, List, Set, Tuple
from datetime import datetime, timedelta  
from dataclasses import dataclass, asdict
from enum import Enum
import threading
from concurrent.futures import ThreadPoolExecutor
import queue

try:
    import nvidia_ml_py3 as nvml
    import torch
    NVIDIA_AVAILABLE = True
except ImportError:
    NVIDIA_AVAILABLE = False
    nvml = None
    torch = None

try:
    import tensorflow as tf
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False
    tf = None

logger = logging.getLogger(__name__)


class GPUDevice(Enum):
    """GPU device types."""
    NVIDIA_CUDA = "nvidia_cuda"
    AMD_ROCM = "amd_rocm" 
    INTEL_GPU = "intel_gpu"
    APPLE_METAL = "apple_metal"
    CPU_FALLBACK = "cpu_fallback"


class ResourceStatus(Enum):
    """Resource allocation status."""
    AVAILABLE = "available"
    ALLOCATED = "allocated"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"


@dataclass
class GPUInfo:
    """GPU device information."""
    device_id: int
    device_type: GPUDevice
    name: str
    memory_total_mb: int
    memory_free_mb: int
    memory_used_mb: int
    utilization_percent: float
    temperature_celsius: Optional[float] = None
    power_usage_watts: Optional[float] = None
    driver_version: Optional[str] = None
    compute_capability: Optional[str] = None
    status: ResourceStatus = ResourceStatus.AVAILABLE
    last_updated: str = None
    
    def __post_init__(self):
        if self.last_updated is None:
            self.last_updated = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = asdict(self)
        result['device_type'] = self.device_type.value
        result['status'] = self.status.value
        return result
    
    @property
    def memory_utilization_percent(self) -> float:
        """Calculate memory utilization percentage."""
        if self.memory_total_mb == 0:
            return 0.0
        return (self.memory_used_mb / self.memory_total_mb) * 100.0
    
    @property
    def is_available(self) -> bool:
        """Check if GPU is available for allocation."""
        return (self.status == ResourceStatus.AVAILABLE and 
                self.memory_utilization_percent < 90.0 and
                self.utilization_percent < 95.0)


@dataclass
class GPUAllocation:
    """GPU resource allocation record."""
    allocation_id: str
    job_id: str
    device_id: int
    memory_requested_mb: int
    memory_allocated_mb: int
    compute_requested_percent: float
    priority: int = 5
    allocated_at: str = None
    expires_at: Optional[str] = None
    task_type: str = "general"
    worker_id: Optional[str] = None
    estimated_duration_seconds: Optional[int] = None
    
    def __post_init__(self):
        if self.allocated_at is None:
            self.allocated_at = datetime.utcnow().isoformat()
        if not self.allocation_id:
            self.allocation_id = str(uuid.uuid4())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @property
    def is_expired(self) -> bool:
        """Check if allocation has expired."""
        if not self.expires_at:
            return False
        
        expiry = datetime.fromisoformat(self.expires_at)
        return datetime.utcnow() > expiry


class GPUResourceManager:
    """Manages GPU resource allocation and monitoring."""
    
    def __init__(self, 
                 enable_monitoring: bool = True,
                 allocation_timeout_minutes: int = 30,
                 monitor_interval_seconds: int = 10):
        self.enable_monitoring = enable_monitoring
        self.allocation_timeout_minutes = allocation_timeout_minutes
        self.monitor_interval_seconds = monitor_interval_seconds
        
        # Resource tracking
        self.gpu_devices: Dict[int, GPUInfo] = {}
        self.allocations: Dict[str, GPUAllocation] = {}
        self.allocation_queue = queue.PriorityQueue()
        self.device_locks: Dict[int, threading.Lock] = {}
        
        # Background tasks
        self.monitor_task: Optional[asyncio.Task] = None
        self.cleanup_task: Optional[asyncio.Task] = None
        self.running = False
        
        # Statistics
        self.stats = {
            'total_allocations': 0,
            'successful_allocations': 0,
            'failed_allocations': 0,
            'cpu_fallbacks': 0,
            'allocation_history': []
        }
        
        # Thread pool for GPU operations
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        logger.info("GPU Resource Manager initialized")
    
    async def initialize(self):
        """Initialize GPU resource manager."""
        try:
            # Discover available GPUs
            await self.discover_gpu_devices()
            
            # Start monitoring if enabled
            if self.enable_monitoring:
                await self.start_monitoring()
            
            logger.info(f"GPU Resource Manager ready with {len(self.gpu_devices)} devices")
            
        except Exception as e:
            logger.error(f"Failed to initialize GPU Resource Manager: {e}")
            raise
    
    async def discover_gpu_devices(self):
        """Discover and catalog available GPU devices."""
        discovered_devices = []
        
        # Discover NVIDIA GPUs
        if NVIDIA_AVAILABLE:
            nvidia_devices = await self._discover_nvidia_gpus()
            discovered_devices.extend(nvidia_devices)
        
        # Discover AMD GPUs (ROCm)
        amd_devices = await self._discover_amd_gpus()
        discovered_devices.extend(amd_devices)
        
        # Discover Intel GPUs
        intel_devices = await self._discover_intel_gpus()
        discovered_devices.extend(intel_devices)
        
        # Add CPU fallback
        cpu_device = await self._create_cpu_fallback()
        discovered_devices.append(cpu_device)
        
        # Store devices and create locks
        for device in discovered_devices:
            self.gpu_devices[device.device_id] = device
            self.device_locks[device.device_id] = threading.Lock()
        
        logger.info(f"Discovered {len(discovered_devices)} compute devices")
    
    async def _discover_nvidia_gpus(self) -> List[GPUInfo]:
        """Discover NVIDIA GPUs using nvidia-ml-py."""
        devices = []
        
        if not NVIDIA_AVAILABLE:
            logger.info("NVIDIA GPU support not available")
            return devices
        
        try:
            nvml.nvmlInit()
            device_count = nvml.nvmlDeviceGetCount()
            
            for i in range(device_count):
                handle = nvml.nvmlDeviceGetHandleByIndex(i)
                
                # Get device info
                name = nvml.nvmlDeviceGetName(handle).decode('utf-8')
                memory_info = nvml.nvmlDeviceGetMemoryInfo(handle)
                utilization = nvml.nvmlDeviceGetUtilizationRates(handle)
                
                # Get additional info
                try:
                    temp = nvml.nvmlDeviceGetTemperature(handle, nvml.NVML_TEMPERATURE_GPU)
                except:
                    temp = None
                
                try:
                    power = nvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # Convert to watts
                except:
                    power = None
                
                try:
                    driver_version = nvml.nvmlSystemGetDriverVersion().decode('utf-8')
                except:
                    driver_version = None
                
                # Create GPU info
                gpu_info = GPUInfo(
                    device_id=i,
                    device_type=GPUDevice.NVIDIA_CUDA,
                    name=name,
                    memory_total_mb=memory_info.total // (1024 * 1024),
                    memory_free_mb=memory_info.free // (1024 * 1024),
                    memory_used_mb=memory_info.used // (1024 * 1024),
                    utilization_percent=utilization.gpu,
                    temperature_celsius=temp,
                    power_usage_watts=power,
                    driver_version=driver_version
                )
                
                devices.append(gpu_info)
                logger.info(f"Found NVIDIA GPU {i}: {name}")
            
        except Exception as e:
            logger.error(f"Error discovering NVIDIA GPUs: {e}")
        
        return devices
    
    async def _discover_amd_gpus(self) -> List[GPUInfo]:
        """Discover AMD GPUs (placeholder - ROCm integration)."""
        devices = []
        
        # TODO: Implement ROCm GPU discovery
        # This would require ROCm SDK and appropriate Python bindings
        
        logger.info("AMD GPU discovery not yet implemented")
        return devices
    
    async def _discover_intel_gpus(self) -> List[GPUInfo]:
        """Discover Intel GPUs (placeholder)."""
        devices = []
        
        # TODO: Implement Intel GPU discovery
        # This would require Intel GPU drivers and appropriate bindings
        
        logger.info("Intel GPU discovery not yet implemented")
        return devices
    
    async def _create_cpu_fallback(self) -> GPUInfo:
        """Create CPU fallback device."""
        import psutil
        
        # Get system memory info
        memory = psutil.virtual_memory()
        cpu_percent = psutil.cpu_percent(interval=1)
        
        cpu_device = GPUInfo(
            device_id=9999,  # Special ID for CPU
            device_type=GPUDevice.CPU_FALLBACK,
            name="CPU Fallback",
            memory_total_mb=memory.total // (1024 * 1024),
            memory_free_mb=memory.available // (1024 * 1024),
            memory_used_mb=memory.used // (1024 * 1024),
            utilization_percent=cpu_percent,
            status=ResourceStatus.AVAILABLE
        )
        
        logger.info("Created CPU fallback device")
        return cpu_device
    
    async def start_monitoring(self):
        """Start background monitoring tasks."""
        if self.running:
            return
        
        self.running = True
        
        # Start device monitoring
        self.monitor_task = asyncio.create_task(self._monitor_devices())
        
        # Start allocation cleanup
        self.cleanup_task = asyncio.create_task(self._cleanup_expired_allocations())
        
        logger.info("GPU monitoring started")
    
    async def stop_monitoring(self):
        """Stop background monitoring tasks."""
        self.running = False
        
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
        
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        logger.info("GPU monitoring stopped")
    
    async def _monitor_devices(self):
        """Background task to monitor GPU device status."""
        while self.running:
            try:
                for device_id, device in self.gpu_devices.items():
                    if device.device_type == GPUDevice.NVIDIA_CUDA and NVIDIA_AVAILABLE:
                        await self._update_nvidia_device_info(device)
                    elif device.device_type == GPUDevice.CPU_FALLBACK:
                        await self._update_cpu_device_info(device)
                
                await asyncio.sleep(self.monitor_interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in device monitoring: {e}")
                await asyncio.sleep(5)
    
    async def _update_nvidia_device_info(self, device: GPUInfo):
        """Update NVIDIA GPU device information."""
        try:
            handle = nvml.nvmlDeviceGetHandleByIndex(device.device_id)
            
            # Update memory info
            memory_info = nvml.nvmlDeviceGetMemoryInfo(handle)
            device.memory_total_mb = memory_info.total // (1024 * 1024)
            device.memory_free_mb = memory_info.free // (1024 * 1024)
            device.memory_used_mb = memory_info.used // (1024 * 1024)
            
            # Update utilization
            utilization = nvml.nvmlDeviceGetUtilizationRates(handle)
            device.utilization_percent = utilization.gpu
            
            # Update temperature
            try:
                device.temperature_celsius = nvml.nvmlDeviceGetTemperature(
                    handle, nvml.NVML_TEMPERATURE_GPU)
            except:
                pass
            
            # Update power usage
            try:
                device.power_usage_watts = nvml.nvmlDeviceGetPowerUsage(handle) / 1000.0
            except:
                pass
            
            device.last_updated = datetime.utcnow().isoformat()
            
        except Exception as e:
            logger.error(f"Error updating NVIDIA device {device.device_id}: {e}")
            device.status = ResourceStatus.ERROR
    
    async def _update_cpu_device_info(self, device: GPUInfo):
        """Update CPU device information."""
        try:
            import psutil
            
            memory = psutil.virtual_memory()
            device.memory_total_mb = memory.total // (1024 * 1024)
            device.memory_free_mb = memory.available // (1024 * 1024)
            device.memory_used_mb = memory.used // (1024 * 1024)
            device.utilization_percent = psutil.cpu_percent(interval=0.1)
            device.last_updated = datetime.utcnow().isoformat()
            
        except Exception as e:
            logger.error(f"Error updating CPU device info: {e}")
    
    async def _cleanup_expired_allocations(self):
        """Background task to clean up expired allocations."""
        while self.running:
            try:
                expired_allocations = []
                
                for allocation_id, allocation in self.allocations.items():
                    if allocation.is_expired:
                        expired_allocations.append(allocation_id)
                
                for allocation_id in expired_allocations:
                    await self.deallocate_gpu(allocation_id)
                    logger.info(f"Cleaned up expired allocation {allocation_id}")
                
                await asyncio.sleep(60)  # Check every minute
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in allocation cleanup: {e}")
                await asyncio.sleep(5)
    
    async def allocate_gpu(self, 
                          job_id: str,
                          memory_mb: int = 1024,
                          compute_percent: float = 50.0,
                          priority: int = 5,
                          task_type: str = "ai_inference",
                          duration_seconds: Optional[int] = None,
                          worker_id: Optional[str] = None,
                          preferred_device_type: Optional[GPUDevice] = None) -> Optional[GPUAllocation]:
        """Allocate GPU resources for a job."""
        
        try:
            self.stats['total_allocations'] += 1
            
            # Find best available device
            best_device = await self._find_best_device(
                memory_mb, compute_percent, preferred_device_type
            )
            
            if not best_device:
                logger.warning(f"No suitable GPU found for job {job_id}, using CPU fallback")
                best_device = self.gpu_devices.get(9999)  # CPU fallback
                self.stats['cpu_fallbacks'] += 1
            
            if not best_device:
                logger.error(f"No compute resources available for job {job_id}")
                self.stats['failed_allocations'] += 1
                return None
            
            # Create allocation
            expires_at = None
            if duration_seconds:
                expires_at = (datetime.utcnow() + 
                            timedelta(seconds=duration_seconds + 300)).isoformat()  # 5 min buffer
            
            allocation = GPUAllocation(
                allocation_id=str(uuid.uuid4()),
                job_id=job_id,
                device_id=best_device.device_id,
                memory_requested_mb=memory_mb,
                memory_allocated_mb=min(memory_mb, best_device.memory_free_mb),
                compute_requested_percent=compute_percent,
                priority=priority,
                expires_at=expires_at,
                task_type=task_type,
                worker_id=worker_id,
                estimated_duration_seconds=duration_seconds
            )
            
            # Lock device and update status
            with self.device_locks[best_device.device_id]:
                if best_device.device_type != GPUDevice.CPU_FALLBACK:
                    best_device.status = ResourceStatus.ALLOCATED
                
                self.allocations[allocation.allocation_id] = allocation
            
            # Record allocation in history
            self.stats['successful_allocations'] += 1
            self.stats['allocation_history'].append({
                'allocation_id': allocation.allocation_id,
                'job_id': job_id,
                'device_id': best_device.device_id,
                'device_type': best_device.device_type.value,
                'allocated_at': allocation.allocated_at,
                'memory_mb': allocation.memory_allocated_mb
            })
            
            # Keep only last 100 allocations in history
            if len(self.stats['allocation_history']) > 100:
                self.stats['allocation_history'] = self.stats['allocation_history'][-100:]
            
            logger.info(f"Allocated {best_device.device_type.value} device {best_device.device_id} "
                       f"to job {job_id} (allocation: {allocation.allocation_id})")
            
            return allocation
            
        except Exception as e:
            logger.error(f"Error allocating GPU for job {job_id}: {e}")
            self.stats['failed_allocations'] += 1
            return None
    
    async def _find_best_device(self, 
                               memory_mb: int, 
                               compute_percent: float,
                               preferred_type: Optional[GPUDevice] = None) -> Optional[GPUInfo]:
        """Find the best available device for allocation."""
        
        candidates = []
        
        for device in self.gpu_devices.values():
            # Skip if not available
            if not device.is_available:
                continue
            
            # Skip if insufficient memory
            if device.memory_free_mb < memory_mb:
                continue
            
            # Skip if too busy (except CPU fallback)
            if (device.device_type != GPUDevice.CPU_FALLBACK and 
                device.utilization_percent > (100 - compute_percent)):
                continue
            
            # Prefer specific device type if requested
            if preferred_type and device.device_type != preferred_type:
                continue
            
            # Calculate suitability score
            memory_score = device.memory_free_mb / max(memory_mb, 1)
            utilization_score = (100 - device.utilization_percent) / 100
            type_score = 1.0
            
            # Device type preferences
            if device.device_type == GPUDevice.NVIDIA_CUDA:
                type_score = 1.0
            elif device.device_type == GPUDevice.AMD_ROCM:
                type_score = 0.9
            elif device.device_type == GPUDevice.INTEL_GPU:
                type_score = 0.8
            elif device.device_type == GPUDevice.CPU_FALLBACK:
                type_score = 0.1  # Lowest preference
            
            overall_score = (memory_score * 0.4 + 
                           utilization_score * 0.4 + 
                           type_score * 0.2)
            
            candidates.append((device, overall_score))
        
        if not candidates:
            return None
        
        # Return device with highest score
        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates[0][0]
    
    async def deallocate_gpu(self, allocation_id: str) -> bool:
        """Deallocate GPU resources."""
        try:
            allocation = self.allocations.get(allocation_id)
            if not allocation:
                logger.warning(f"Allocation {allocation_id} not found")
                return False
            
            device = self.gpu_devices.get(allocation.device_id)
            if device:
                with self.device_locks[allocation.device_id]:
                    if device.device_type != GPUDevice.CPU_FALLBACK:
                        device.status = ResourceStatus.AVAILABLE
            
            del self.allocations[allocation_id]
            
            logger.info(f"Deallocated GPU resources for allocation {allocation_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deallocating GPU {allocation_id}: {e}")
            return False
    
    async def get_device_status(self) -> Dict[str, Any]:
        """Get status of all devices."""
        devices = {}
        for device_id, device in self.gpu_devices.items():
            devices[str(device_id)] = device.to_dict()
        
        return {
            'devices': devices,
            'total_devices': len(self.gpu_devices),
            'available_devices': len([d for d in self.gpu_devices.values() if d.is_available]),
            'active_allocations': len(self.allocations),
            'stats': self.stats
        }
    
    async def get_allocation_info(self, allocation_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific allocation."""
        allocation = self.allocations.get(allocation_id)
        if allocation:
            return allocation.to_dict()
        return None
    
    async def get_job_allocations(self, job_id: str) -> List[Dict[str, Any]]:
        """Get all allocations for a specific job."""
        job_allocations = []
        for allocation in self.allocations.values():
            if allocation.job_id == job_id:
                job_allocations.append(allocation.to_dict())
        return job_allocations
    
    async def set_device_maintenance(self, device_id: int, maintenance: bool = True):
        """Set device maintenance mode."""
        device = self.gpu_devices.get(device_id)
        if device:
            with self.device_locks[device_id]:
                if maintenance:
                    device.status = ResourceStatus.MAINTENANCE
                else:
                    device.status = ResourceStatus.AVAILABLE
            
            logger.info(f"Device {device_id} maintenance mode: {maintenance}")
    
    async def get_resource_utilization(self) -> Dict[str, Any]:
        """Get overall resource utilization metrics."""
        total_memory = sum(d.memory_total_mb for d in self.gpu_devices.values())
        used_memory = sum(d.memory_used_mb for d in self.gpu_devices.values())
        avg_utilization = sum(d.utilization_percent for d in self.gpu_devices.values()) / len(self.gpu_devices)
        
        return {
            'memory_utilization': {
                'total_mb': total_memory,
                'used_mb': used_memory,
                'free_mb': total_memory - used_memory,
                'utilization_percent': (used_memory / total_memory * 100) if total_memory > 0 else 0
            },
            'compute_utilization': {
                'average_percent': avg_utilization,
                'per_device': {str(d.device_id): d.utilization_percent for d in self.gpu_devices.values()}
            },
            'allocations': {
                'active': len(self.allocations),
                'by_device': {str(d.device_id): len([a for a in self.allocations.values() if a.device_id == d.device_id]) for d in self.gpu_devices.values()}
            }
        }
    
    async def optimize_allocations(self):
        """Optimize current allocations for better resource usage."""
        # This is a placeholder for allocation optimization logic
        # Could implement defragmentation, load balancing, etc.
        logger.info("Allocation optimization not yet implemented")
    
    async def shutdown(self):
        """Shutdown GPU resource manager."""
        await self.stop_monitoring()
        
        # Deallocate all resources
        for allocation_id in list(self.allocations.keys()):
            await self.deallocate_gpu(allocation_id)
        
        # Shutdown thread pool
        self.executor.shutdown(wait=True)
        
        logger.info("GPU Resource Manager shutdown complete")


# Utility functions
async def create_gpu_manager(enable_monitoring: bool = True) -> GPUResourceManager:
    """Create and initialize a GPU resource manager."""
    manager = GPUResourceManager(enable_monitoring=enable_monitoring)
    await manager.initialize()
    return manager


# Integration with existing AI bridge
class GPUAwareModelManager:
    """Model manager that integrates with GPU resource allocation."""
    
    def __init__(self, gpu_manager: GPUResourceManager):
        self.gpu_manager = gpu_manager
        self.model_gpu_requirements = {
            'viral_prediction': {'memory_mb': 2048, 'compute_percent': 70},
            'pattern_recognition': {'memory_mb': 1536, 'compute_percent': 60},
            'video_processing': {'memory_mb': 4096, 'compute_percent': 80},
            'content_moderation': {'memory_mb': 1024, 'compute_percent': 40}
        }
    
    async def process_with_gpu_allocation(self, 
                                        job_id: str, 
                                        task_type: str, 
                                        processing_func: callable,
                                        **kwargs) -> Any:
        """Process a task with automatic GPU allocation."""
        
        # Get GPU requirements for task type
        requirements = self.model_gpu_requirements.get(task_type, {
            'memory_mb': 1024, 'compute_percent': 50
        })
        
        # Allocate GPU resources
        allocation = await self.gpu_manager.allocate_gpu(
            job_id=job_id,
            memory_mb=requirements['memory_mb'],
            compute_percent=requirements['compute_percent'],
            task_type=task_type,
            duration_seconds=kwargs.get('estimated_duration', 300)
        )
        
        if not allocation:
            raise RuntimeError(f"Failed to allocate GPU resources for job {job_id}")
        
        try:
            # Set device context if GPU allocated
            device_context = None
            if allocation.device_id != 9999:  # Not CPU fallback
                device_context = allocation.device_id
            
            # Execute processing with device context
            result = await processing_func(device_context=device_context, **kwargs)
            
            return result
            
        finally:
            # Always deallocate resources
            await self.gpu_manager.deallocate_gpu(allocation.allocation_id)