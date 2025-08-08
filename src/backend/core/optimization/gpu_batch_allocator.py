"""
GPU Batch Allocator for Concurrent Video Processing
==================================================

Optimized GPU resource allocation system designed specifically for batch video processing
across all 52 AI intelligence systems with concurrent multi-video support.
"""

import asyncio
import logging
import time
import json
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass, asdict
from enum import Enum
from collections import defaultdict, deque
import threading
import psutil

from backend.core.gpu.manager import GPUManager, GPUBackend
from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AISystemType


logger = logging.getLogger(__name__)


class GPUAllocationStrategy(Enum):
    """GPU allocation strategies for batch processing."""
    ROUND_ROBIN = "round_robin"          # Distribute evenly across GPUs
    MEMORY_AWARE = "memory_aware"        # Allocate based on memory availability
    COMPUTE_AWARE = "compute_aware"      # Allocate based on compute availability
    ADAPTIVE = "adaptive"                # Dynamically adapt based on workload
    PRIORITY_BASED = "priority_based"    # Allocate based on job priority


@dataclass
class GPUDevice:
    """Enhanced GPU device information for batch processing."""
    device_id: int
    name: str
    memory_total: int           # MB
    memory_available: int       # MB
    memory_reserved: int        # MB reserved for batch jobs
    compute_capability: str
    utilization_percent: float
    temperature: Optional[float] = None
    power_usage: Optional[float] = None
    
    # Batch processing specific metrics
    active_batch_jobs: int = 0
    concurrent_video_limit: int = 3  # Max concurrent videos per GPU
    processing_efficiency: float = 1.0  # Performance multiplier
    thermal_throttling: bool = False
    
    @property
    def effective_memory_available(self) -> int:
        """Calculate effectively available memory considering reservations."""
        return max(0, self.memory_available - self.memory_reserved)
    
    @property
    def can_accept_job(self) -> bool:
        """Check if GPU can accept another batch job."""
        return (self.active_batch_jobs < self.concurrent_video_limit and 
                not self.thermal_throttling and
                self.effective_memory_available > 500)  # Minimum 500MB required


@dataclass
class GPUAllocation:
    """GPU allocation for a batch video processing job."""
    job_id: str
    video_id: str
    device_id: int
    allocated_memory_mb: int
    allocated_compute_percent: float
    ai_systems: List[AISystemType]
    allocation_time: float
    estimated_completion_time: float
    priority: int
    
    # Performance tracking
    actual_memory_usage: int = 0
    actual_compute_usage: float = 0.0
    processing_started: bool = False
    processing_completed: bool = False


class GPUMemoryPool:
    """Manages GPU memory allocation with pooling and fragmentation prevention."""
    
    def __init__(self, device_id: int, total_memory_mb: int):
        self.device_id = device_id
        self.total_memory = total_memory_mb
        self.allocated_blocks = {}  # job_id -> (start, size)
        self.free_blocks = [(0, total_memory_mb)]  # (start, size) sorted by start
        self.allocation_lock = threading.Lock()
        
        logger.debug(f"Initialized memory pool for GPU {device_id} with {total_memory_mb}MB")
    
    def allocate(self, job_id: str, size_mb: int) -> Optional[int]:
        """Allocate memory block for a job."""
        with self.allocation_lock:
            # Find suitable free block
            for i, (start, free_size) in enumerate(self.free_blocks):
                if free_size >= size_mb:
                    # Allocate from this block
                    self.allocated_blocks[job_id] = (start, size_mb)
                    
                    # Update free blocks
                    if free_size == size_mb:
                        # Exact fit - remove the free block
                        self.free_blocks.pop(i)
                    else:
                        # Partial allocation - update the free block
                        self.free_blocks[i] = (start + size_mb, free_size - size_mb)
                    
                    logger.debug(f"Allocated {size_mb}MB for job {job_id} on GPU {self.device_id}")
                    return start
            
            return None  # No suitable block found
    
    def deallocate(self, job_id: str) -> bool:
        """Deallocate memory block for a job."""
        with self.allocation_lock:
            if job_id not in self.allocated_blocks:
                return False
            
            start, size = self.allocated_blocks.pop(job_id)
            
            # Add back to free blocks and merge adjacent blocks
            self.free_blocks.append((start, size))
            self.free_blocks.sort()
            
            # Merge adjacent free blocks
            merged = []
            for block_start, block_size in self.free_blocks:
                if merged and merged[-1][0] + merged[-1][1] == block_start:
                    # Merge with previous block
                    merged[-1] = (merged[-1][0], merged[-1][1] + block_size)
                else:
                    merged.append((block_start, block_size))
            
            self.free_blocks = merged
            logger.debug(f"Deallocated {size}MB for job {job_id} on GPU {self.device_id}")
            return True
    
    def get_largest_free_block(self) -> int:
        """Get size of largest available free block."""
        return max((size for _, size in self.free_blocks), default=0)
    
    def get_utilization(self) -> Dict[str, int]:
        """Get memory utilization statistics."""
        allocated = sum(size for _, size in self.allocated_blocks.values())
        free = sum(size for _, size in self.free_blocks)
        
        return {
            'total_memory': self.total_memory,
            'allocated_memory': allocated,
            'free_memory': free,
            'utilization_percent': int((allocated / self.total_memory) * 100),
            'largest_free_block': self.get_largest_free_block(),
            'fragmentation_ratio': len(self.free_blocks) / max(1, len(self.allocated_blocks))
        }


class GPUBatchAllocator:
    """
    Advanced GPU allocation system optimized for concurrent batch video processing.
    
    Features:
    - Multi-GPU load balancing with thermal awareness
    - Memory pool management with fragmentation prevention
    - Adaptive allocation strategies based on workload patterns
    - Performance prediction and optimization
    - Automatic scaling and resource adjustment
    """
    
    def __init__(self, gpu_manager: Optional[GPUManager] = None, 
                 allocation_strategy: GPUAllocationStrategy = GPUAllocationStrategy.ADAPTIVE):
        self.gpu_manager = gpu_manager or GPUManager()
        self.allocation_strategy = allocation_strategy
        
        # GPU device management
        self.gpu_devices: Dict[int, GPUDevice] = {}
        self.memory_pools: Dict[int, GPUMemoryPool] = {}
        self.device_update_lock = asyncio.Lock()
        
        # Allocation tracking
        self.active_allocations: Dict[str, GPUAllocation] = {}
        self.allocation_queue = deque()  # Jobs waiting for allocation
        self.allocation_history = deque(maxlen=1000)
        
        # Performance monitoring
        self.performance_metrics = {
            'allocations_per_minute': deque(maxlen=60),
            'allocation_success_rate': deque(maxlen=100),
            'average_memory_utilization': deque(maxlen=60),
            'thermal_throttling_events': 0,
            'load_balancing_efficiency': 1.0
        }
        
        # Monitoring thread
        self.monitoring_active = False
        self.monitor_thread = None
        
        # AI system resource requirements (optimized profiles)
        self.ai_system_gpu_requirements = self._initialize_gpu_profiles()
        
        # Initialize GPU devices
        self._initialize_gpu_devices()
        
        # Start monitoring
        self.start_monitoring()
        
        logger.info(f"GPU Batch Allocator initialized with {len(self.gpu_devices)} GPU(s)")
    
    def _initialize_gpu_profiles(self) -> Dict[AISystemType, Dict[str, float]]:
        """Initialize optimized GPU resource profiles for AI systems."""
        profiles = {}
        
        # High GPU memory/compute systems
        high_resource_systems = [
            AISystemType.VISUAL_LEARNING,
            AISystemType.CLIP_SELECTION,
            AISystemType.FACE_EMOTION,
            AISystemType.VIRAL_INTELLIGENCE
        ]
        
        for system in high_resource_systems:
            profiles[system] = {
                'memory_mb': 1200,
                'compute_percent': 25.0,
                'concurrent_limit': 2,
                'processing_time': 45.0
            }
        
        # Medium GPU resource systems
        medium_resource_systems = [
            AISystemType.PATTERN_RECOGNITION,
            AISystemType.QUALITY_PREDICTION,
            AISystemType.INTAKE
        ]
        
        for system in medium_resource_systems:
            profiles[system] = {
                'memory_mb': 800,
                'compute_percent': 15.0,
                'concurrent_limit': 3,
                'processing_time': 30.0
            }
        
        # Low GPU resource systems (mostly CPU-based)
        low_resource_systems = [
            AISystemType.TRANSCRIPTION,
            AISystemType.AUDIO_INTELLIGENCE,
            AISystemType.PLATFORM_INTELLIGENCE
        ]
        
        for system in low_resource_systems:
            profiles[system] = {
                'memory_mb': 400,
                'compute_percent': 8.0,
                'concurrent_limit': 4,
                'processing_time': 20.0
            }
        
        return profiles
    
    def _initialize_gpu_devices(self):
        """Initialize GPU device information and memory pools."""
        try:
            gpu_info = self.gpu_manager.get_info()
            
            if not gpu_info.get('devices'):
                logger.warning("No GPU devices found, falling back to CPU-only processing")
                return
            
            for device_info in gpu_info.get('devices', []):
                device_id = device_info['id']
                
                # Create GPU device object
                gpu_device = GPUDevice(
                    device_id=device_id,
                    name=device_info['name'],
                    memory_total=device_info.get('memory_total', 0) // (1024 * 1024),  # Convert to MB
                    memory_available=device_info.get('memory_available', 0) // (1024 * 1024),
                    memory_reserved=0,
                    compute_capability=device_info.get('compute_capability', 'unknown'),
                    utilization_percent=0.0,
                    concurrent_video_limit=self._calculate_concurrent_limit(device_info)
                )
                
                self.gpu_devices[device_id] = gpu_device
                
                # Initialize memory pool
                usable_memory = int(gpu_device.memory_total * 0.85)  # Reserve 15% for system
                self.memory_pools[device_id] = GPUMemoryPool(device_id, usable_memory)
                
                logger.info(f"Initialized GPU {device_id} ({gpu_device.name}) with {usable_memory}MB usable memory")
        
        except Exception as e:
            logger.error(f"Failed to initialize GPU devices: {e}")
    
    def _calculate_concurrent_limit(self, device_info: Dict) -> int:
        """Calculate optimal concurrent video limit for a GPU device."""
        memory_gb = device_info.get('memory_total', 0) / (1024 * 1024 * 1024)
        
        if memory_gb >= 12:      # High-end GPUs (RTX 3080+, A100, etc.)
            return 4
        elif memory_gb >= 8:     # Mid-range GPUs (RTX 3060, RTX 4060, etc.)
            return 3
        elif memory_gb >= 6:     # Entry-level GPUs (GTX 1660, RTX 3050, etc.)
            return 2
        else:                    # Low-end or integrated GPUs
            return 1
    
    def start_monitoring(self):
        """Start GPU monitoring thread."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("GPU monitoring started")
    
    def stop_monitoring(self):
        """Stop GPU monitoring thread."""
        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=10)
        logger.info("GPU monitoring stopped")
    
    def _monitoring_loop(self):
        """Main GPU monitoring loop."""
        while self.monitoring_active:
            try:
                self._update_device_status()
                self._update_performance_metrics()
                self._detect_thermal_throttling()
                self._optimize_allocations()
                time.sleep(5)  # Update every 5 seconds
            except Exception as e:
                logger.error(f"GPU monitoring error: {e}")
                time.sleep(5)
    
    def _update_device_status(self):
        """Update GPU device status and utilization."""
        try:
            gpu_info = self.gpu_manager.get_info()
            
            for device_info in gpu_info.get('devices', []):
                device_id = device_info['id']
                
                if device_id in self.gpu_devices:
                    device = self.gpu_devices[device_id]
                    device.memory_available = device_info.get('memory_available', 0) // (1024 * 1024)
                    device.utilization_percent = device_info.get('memory_usage_percent', 0)
                    device.temperature = device_info.get('temperature')
                    device.power_usage = device_info.get('power_usage')
                    
                    # Update thermal throttling status
                    if device.temperature and device.temperature > 85:  # 85°C threshold
                        device.thermal_throttling = True
                        self.performance_metrics['thermal_throttling_events'] += 1
                    else:
                        device.thermal_throttling = False
        
        except Exception as e:
            logger.debug(f"Device status update error: {e}")
    
    def _update_performance_metrics(self):
        """Update performance metrics for optimization."""
        current_time = time.time()
        
        # Calculate allocations per minute
        recent_allocations = [
            alloc for alloc in self.allocation_history
            if current_time - alloc.get('timestamp', 0) < 60
        ]
        self.performance_metrics['allocations_per_minute'].append(len(recent_allocations))
        
        # Calculate average memory utilization
        total_util = 0
        device_count = 0
        for device in self.gpu_devices.values():
            if device.memory_total > 0:
                util = (device.memory_total - device.memory_available) / device.memory_total
                total_util += util
                device_count += 1
        
        if device_count > 0:
            avg_util = total_util / device_count
            self.performance_metrics['average_memory_utilization'].append(avg_util)
    
    def _detect_thermal_throttling(self):
        """Detect and handle thermal throttling events."""
        for device in self.gpu_devices.values():
            if device.thermal_throttling and device.active_batch_jobs > 0:
                logger.warning(f"Thermal throttling detected on GPU {device.device_id}, "
                             f"reducing concurrent limit from {device.concurrent_video_limit} to "
                             f"{max(1, device.concurrent_video_limit - 1)}")
                device.concurrent_video_limit = max(1, device.concurrent_video_limit - 1)
    
    def _optimize_allocations(self):
        """Optimize current allocations for better performance."""
        # Adaptive strategy adjustment based on performance
        if len(self.performance_metrics['average_memory_utilization']) >= 10:
            recent_util = list(self.performance_metrics['average_memory_utilization'])[-10:]
            avg_util = sum(recent_util) / len(recent_util)
            
            if avg_util > 0.9:  # High utilization - be more conservative
                self.allocation_strategy = GPUAllocationStrategy.MEMORY_AWARE
            elif avg_util < 0.3:  # Low utilization - be more aggressive
                self.allocation_strategy = GPUAllocationStrategy.ROUND_ROBIN
            else:
                self.allocation_strategy = GPUAllocationStrategy.ADAPTIVE
    
    async def allocate_gpu_resources(
        self,
        job_id: str,
        video_id: str,
        required_ai_systems: List[AISystemType],
        priority: int = 1
    ) -> Optional[GPUAllocation]:
        """
        Allocate GPU resources for a batch video processing job.
        
        Args:
            job_id: Unique job identifier
            video_id: Video being processed
            required_ai_systems: List of AI systems that need GPU resources
            priority: Job priority (1=low, 4=critical)
            
        Returns:
            GPUAllocation if successful, None if no resources available
        """
        async with self.device_update_lock:
            # Calculate total GPU requirements
            total_memory_mb = 0
            total_compute_percent = 0.0
            max_processing_time = 0.0
            
            for system in required_ai_systems:
                if system in self.ai_system_gpu_requirements:
                    profile = self.ai_system_gpu_requirements[system]
                    total_memory_mb += profile['memory_mb']
                    total_compute_percent += profile['compute_percent']
                    max_processing_time = max(max_processing_time, profile['processing_time'])
            
            # Apply concurrency optimization
            concurrent_factor = min(len(required_ai_systems) / 4.0, 1.0)  # Assume 4-way GPU parallelism
            total_compute_percent *= concurrent_factor
            
            # Select optimal GPU device
            selected_device_id = self._select_optimal_gpu(total_memory_mb, total_compute_percent, priority)
            
            if selected_device_id is None:
                logger.warning(f"No suitable GPU found for job {job_id}")
                return None
            
            # Allocate memory from the selected GPU
            memory_start = self.memory_pools[selected_device_id].allocate(job_id, total_memory_mb)
            
            if memory_start is None:
                logger.warning(f"Memory allocation failed for job {job_id} on GPU {selected_device_id}")
                return None
            
            # Create allocation record
            allocation = GPUAllocation(
                job_id=job_id,
                video_id=video_id,
                device_id=selected_device_id,
                allocated_memory_mb=total_memory_mb,
                allocated_compute_percent=total_compute_percent,
                ai_systems=required_ai_systems,
                allocation_time=time.time(),
                estimated_completion_time=time.time() + max_processing_time,
                priority=priority
            )
            
            # Update device status
            self.gpu_devices[selected_device_id].active_batch_jobs += 1
            self.gpu_devices[selected_device_id].memory_reserved += total_memory_mb
            
            # Record allocation
            self.active_allocations[job_id] = allocation
            self.allocation_history.append({
                'timestamp': time.time(),
                'job_id': job_id,
                'device_id': selected_device_id,
                'memory_mb': total_memory_mb,
                'compute_percent': total_compute_percent,
                'action': 'allocated'
            })
            
            logger.info(f"Allocated GPU resources for job {job_id}: GPU {selected_device_id}, "
                       f"{total_memory_mb}MB memory, {total_compute_percent:.1f}% compute")
            
            return allocation
    
    def _select_optimal_gpu(self, memory_mb: int, compute_percent: float, priority: int) -> Optional[int]:
        """Select the optimal GPU device for allocation."""
        suitable_devices = []
        
        for device_id, device in self.gpu_devices.items():
            if not device.can_accept_job:
                continue
            
            # Check memory availability
            if device.effective_memory_available < memory_mb:
                continue
            
            # Check compute availability (simplified check)
            estimated_compute_load = (device.active_batch_jobs * 25.0) + compute_percent
            if estimated_compute_load > 90.0:
                continue
            
            # Calculate suitability score
            memory_score = device.effective_memory_available / device.memory_total
            compute_score = max(0, (100 - estimated_compute_load) / 100)
            load_score = max(0, (device.concurrent_video_limit - device.active_batch_jobs) / device.concurrent_video_limit)
            efficiency_score = device.processing_efficiency
            thermal_score = 0.0 if device.thermal_throttling else 1.0
            
            total_score = (memory_score * 0.3 + compute_score * 0.25 + load_score * 0.25 + 
                          efficiency_score * 0.1 + thermal_score * 0.1)
            
            suitable_devices.append((device_id, total_score))
        
        if not suitable_devices:
            return None
        
        # Apply allocation strategy
        if self.allocation_strategy == GPUAllocationStrategy.ROUND_ROBIN:
            # Select device with lowest active jobs
            return min(suitable_devices, key=lambda x: self.gpu_devices[x[0]].active_batch_jobs)[0]
        
        elif self.allocation_strategy == GPUAllocationStrategy.MEMORY_AWARE:
            # Select device with most available memory
            return max(suitable_devices, key=lambda x: self.gpu_devices[x[0]].effective_memory_available)[0]
        
        elif self.allocation_strategy == GPUAllocationStrategy.PRIORITY_BASED and priority >= 3:
            # High priority jobs get the best available device
            return max(suitable_devices, key=lambda x: x[1])[0]
        
        else:  # ADAPTIVE or default
            # Select device with highest suitability score
            return max(suitable_devices, key=lambda x: x[1])[0]
    
    async def release_gpu_resources(self, job_id: str) -> bool:
        """Release GPU resources for a completed job."""
        async with self.device_update_lock:
            allocation = self.active_allocations.pop(job_id, None)
            
            if not allocation:
                logger.warning(f"No allocation found for job {job_id}")
                return False
            
            # Release memory
            memory_released = self.memory_pools[allocation.device_id].deallocate(job_id)
            
            # Update device status
            device = self.gpu_devices[allocation.device_id]
            device.active_batch_jobs = max(0, device.active_batch_jobs - 1)
            device.memory_reserved = max(0, device.memory_reserved - allocation.allocated_memory_mb)
            
            # Record performance metrics
            completion_time = time.time()
            actual_duration = completion_time - allocation.allocation_time
            estimated_duration = allocation.estimated_completion_time - allocation.allocation_time
            
            self.allocation_history.append({
                'timestamp': completion_time,
                'job_id': job_id,
                'device_id': allocation.device_id,
                'action': 'released',
                'duration': actual_duration,
                'estimated_duration': estimated_duration,
                'memory_released': memory_released
            })
            
            # Update device efficiency based on performance
            if estimated_duration > 0:
                efficiency_ratio = estimated_duration / actual_duration
                device.processing_efficiency = (device.processing_efficiency * 0.9 + efficiency_ratio * 0.1)
            
            logger.info(f"Released GPU resources for job {job_id} from GPU {allocation.device_id} "
                       f"after {actual_duration:.1f}s")
            
            return True
    
    def get_gpu_utilization_stats(self) -> Dict[str, any]:
        """Get comprehensive GPU utilization statistics."""
        stats = {
            'total_gpus': len(self.gpu_devices),
            'active_allocations': len(self.active_allocations),
            'allocation_strategy': self.allocation_strategy.value,
            'devices': {},
            'performance_metrics': {},
            'memory_pools': {}
        }
        
        # Device-specific stats
        for device_id, device in self.gpu_devices.items():
            stats['devices'][device_id] = {
                'name': device.name,
                'memory_total': device.memory_total,
                'memory_available': device.memory_available,
                'memory_reserved': device.memory_reserved,
                'utilization_percent': device.utilization_percent,
                'active_jobs': device.active_batch_jobs,
                'concurrent_limit': device.concurrent_video_limit,
                'processing_efficiency': device.processing_efficiency,
                'thermal_throttling': device.thermal_throttling,
                'temperature': device.temperature,
                'can_accept_job': device.can_accept_job
            }
        
        # Memory pool stats
        for device_id, pool in self.memory_pools.items():
            stats['memory_pools'][device_id] = pool.get_utilization()
        
        # Performance metrics
        stats['performance_metrics'] = {
            'allocations_per_minute': list(self.performance_metrics['allocations_per_minute'])[-10:],
            'average_memory_utilization': list(self.performance_metrics['average_memory_utilization'])[-10:],
            'thermal_throttling_events': self.performance_metrics['thermal_throttling_events'],
            'load_balancing_efficiency': self.performance_metrics['load_balancing_efficiency'],
            'total_allocations': len(self.allocation_history)
        }
        
        return stats
    
    def predict_allocation_success(self, memory_mb: int, ai_systems: List[AISystemType]) -> Dict[str, any]:
        """Predict likelihood of successful allocation for given requirements."""
        # Calculate total requirements
        total_memory = memory_mb
        total_compute = sum(
            self.ai_system_gpu_requirements.get(sys, {}).get('compute_percent', 0)
            for sys in ai_systems
        )
        
        # Check each GPU
        suitable_gpus = 0
        best_fit_score = 0.0
        estimated_wait_time = 0.0
        
        for device in self.gpu_devices.values():
            if device.effective_memory_available >= total_memory and device.can_accept_job:
                suitable_gpus += 1
                
                # Calculate fit score
                memory_fit = device.effective_memory_available / max(total_memory, 1)
                compute_fit = max(0, (100 - device.utilization_percent - total_compute) / 100)
                fit_score = min(memory_fit, compute_fit)
                best_fit_score = max(best_fit_score, fit_score)
            else:
                # Estimate when this GPU might become available
                if device.active_batch_jobs > 0:
                    avg_completion_time = 45.0  # Estimated average completion time
                    estimated_wait_time = max(estimated_wait_time, avg_completion_time)
        
        success_probability = min(1.0, suitable_gpus / max(1, len(self.gpu_devices)))
        
        return {
            'success_probability': success_probability,
            'suitable_gpus': suitable_gpus,
            'best_fit_score': best_fit_score,
            'estimated_wait_time': estimated_wait_time if suitable_gpus == 0 else 0.0,
            'can_allocate_immediately': suitable_gpus > 0,
            'recommendation': self._get_allocation_recommendation(success_probability, best_fit_score)
        }
    
    def _get_allocation_recommendation(self, success_prob: float, fit_score: float) -> str:
        """Generate allocation recommendation based on prediction."""
        if success_prob >= 0.8 and fit_score >= 0.5:
            return "optimal"
        elif success_prob >= 0.5:
            return "good"
        elif success_prob >= 0.2:
            return "possible_with_wait"
        else:
            return "retry_later"
    
    def optimize_for_batch_size(self, expected_batch_size: int):
        """Optimize allocator settings for expected batch size."""
        # Adjust concurrent limits based on expected load
        total_capacity = sum(device.concurrent_video_limit for device in self.gpu_devices.values())
        
        if expected_batch_size > total_capacity:
            # Increase limits slightly for high batch sizes
            for device in self.gpu_devices.values():
                if device.memory_total >= 8192:  # 8GB+ GPUs
                    device.concurrent_video_limit = min(device.concurrent_video_limit + 1, 5)
        
        # Adjust allocation strategy
        if expected_batch_size <= 3:
            self.allocation_strategy = GPUAllocationStrategy.MEMORY_AWARE
        elif expected_batch_size <= 8:
            self.allocation_strategy = GPUAllocationStrategy.ADAPTIVE
        else:
            self.allocation_strategy = GPUAllocationStrategy.ROUND_ROBIN
        
        logger.info(f"Optimized for batch size {expected_batch_size}, "
                   f"strategy: {self.allocation_strategy.value}")
    
    def cleanup(self):
        """Cleanup GPU allocator resources."""
        logger.info("Cleaning up GPU Batch Allocator...")
        
        # Stop monitoring
        self.stop_monitoring()
        
        # Release all active allocations
        for job_id in list(self.active_allocations.keys()):
            asyncio.run(self.release_gpu_resources(job_id))
        
        # Clear memory pools
        for pool in self.memory_pools.values():
            pool.allocated_blocks.clear()
            pool.free_blocks.clear()
        
        # Reset devices
        for device in self.gpu_devices.values():
            device.active_batch_jobs = 0
            device.memory_reserved = 0
        
        logger.info("GPU Batch Allocator cleanup completed")


# Singleton instance for global access
_gpu_batch_allocator_instance = None

def get_gpu_batch_allocator() -> GPUBatchAllocator:
    """Get or create the global GPU batch allocator instance."""
    global _gpu_batch_allocator_instance
    if _gpu_batch_allocator_instance is None:
        _gpu_batch_allocator_instance = GPUBatchAllocator()
    return _gpu_batch_allocator_instance