"""
Resource Allocator for Batch Processing
========================================

Manages GPU, CPU, and memory resources across concurrent video processing
to optimize performance and prevent system overload.
"""

import asyncio
import logging
import psutil
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import threading
from collections import defaultdict, deque

from backend.core.gpu.manager import GPUManager
from .ai_orchestration_engine import AISystemType


logger = logging.getLogger(__name__)


class ResourceType(Enum):
    """Types of system resources."""
    GPU_MEMORY = "gpu_memory"
    GPU_COMPUTE = "gpu_compute"
    CPU_CORES = "cpu_cores"
    SYSTEM_MEMORY = "system_memory"
    DISK_IO = "disk_io"


@dataclass
class ResourceRequirement:
    """Resource requirement for an AI system."""
    system_type: AISystemType
    gpu_memory_mb: int = 0
    gpu_compute_percent: float = 0.0
    cpu_cores: float = 0.0
    system_memory_mb: int = 0
    disk_io_mbps: float = 0.0
    processing_time_estimate: float = 0.0  # seconds


@dataclass
class ResourceAllocation:
    """Resource allocation for a video processing job."""
    job_id: str
    video_id: str
    allocated_resources: Dict[ResourceType, float]
    allocated_systems: List[AISystemType]
    allocation_time: float
    estimated_completion_time: float
    priority: int = 1  # 1=low, 2=medium, 3=high, 4=critical


class ResourceMonitor:
    """Monitors system resource usage."""
    
    def __init__(self, update_interval=5.0):
        self.update_interval = update_interval
        self.running = False
        self.monitor_thread = None
        
        # Resource usage tracking
        self.current_usage = {
            ResourceType.CPU_CORES: 0.0,
            ResourceType.SYSTEM_MEMORY: 0.0,
            ResourceType.DISK_IO: 0.0,
            ResourceType.GPU_MEMORY: 0.0,
            ResourceType.GPU_COMPUTE: 0.0
        }
        
        # Usage history for trend analysis
        self.usage_history = defaultdict(lambda: deque(maxlen=60))  # 5 minutes at 5s intervals
        
        # Initialize GPU manager
        try:
            self.gpu_manager = GPUManager()
            self.has_gpu = True
        except Exception as e:
            logger.warning(f"GPU manager initialization failed: {e}")
            self.has_gpu = False
            self.gpu_manager = None
    
    def start_monitoring(self):
        """Start resource monitoring."""
        if self.running:
            return
        
        self.running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("Resource monitoring started")
    
    def stop_monitoring(self):
        """Stop resource monitoring."""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=10)
        logger.info("Resource monitoring stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop."""
        while self.running:
            try:
                self._update_system_usage()
                time.sleep(self.update_interval)
            except Exception as e:
                logger.error(f"Resource monitoring error: {e}")
                time.sleep(self.update_interval)
    
    def _update_system_usage(self):
        """Update system resource usage."""
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        self.current_usage[ResourceType.CPU_CORES] = (cpu_percent / 100.0) * cpu_count
        
        # Memory usage
        memory = psutil.virtual_memory()
        self.current_usage[ResourceType.SYSTEM_MEMORY] = memory.used / (1024 * 1024)  # MB
        
        # Disk I/O
        disk_io = psutil.disk_io_counters()
        if hasattr(self, '_last_disk_io'):
            read_speed = (disk_io.read_bytes - self._last_disk_io.read_bytes) / (1024 * 1024 * self.update_interval)
            write_speed = (disk_io.write_bytes - self._last_disk_io.write_bytes) / (1024 * 1024 * self.update_interval)
            self.current_usage[ResourceType.DISK_IO] = read_speed + write_speed
        self._last_disk_io = disk_io
        
        # GPU usage
        if self.has_gpu and self.gpu_manager:
            try:
                gpu_info = self.gpu_manager.get_gpu_info()
                if gpu_info:
                    self.current_usage[ResourceType.GPU_MEMORY] = gpu_info.get('memory_used_mb', 0)
                    self.current_usage[ResourceType.GPU_COMPUTE] = gpu_info.get('utilization_percent', 0)
            except Exception as e:
                logger.debug(f"GPU monitoring error: {e}")
        
        # Update history
        timestamp = time.time()
        for resource_type, usage in self.current_usage.items():
            self.usage_history[resource_type].append((timestamp, usage))
    
    def get_current_usage(self) -> Dict[ResourceType, float]:
        """Get current resource usage."""
        return self.current_usage.copy()
    
    def get_usage_trend(self, resource_type: ResourceType, window_seconds: int = 60) -> List[Tuple[float, float]]:
        """Get usage trend for a resource type."""
        current_time = time.time()
        cutoff_time = current_time - window_seconds
        
        history = self.usage_history[resource_type]
        return [(timestamp, usage) for timestamp, usage in history if timestamp >= cutoff_time]
    
    def predict_usage(self, resource_type: ResourceType, seconds_ahead: int = 30) -> float:
        """Predict future resource usage based on trend."""
        trend_data = self.get_usage_trend(resource_type, window_seconds=120)
        
        if len(trend_data) < 3:
            return self.current_usage[resource_type]
        
        # Simple linear regression for trend prediction
        timestamps = [t for t, _ in trend_data]
        usages = [u for _, u in trend_data]
        
        n = len(trend_data)
        sum_t = sum(timestamps)
        sum_u = sum(usages)
        sum_tu = sum(t * u for t, u in trend_data)
        sum_t2 = sum(t * t for t in timestamps)
        
        # Calculate slope and intercept
        slope = (n * sum_tu - sum_t * sum_u) / (n * sum_t2 - sum_t * sum_t)
        intercept = (sum_u - slope * sum_t) / n
        
        # Predict usage
        future_time = time.time() + seconds_ahead
        predicted_usage = slope * future_time + intercept
        
        return max(0, predicted_usage)


class ResourceAllocator:
    """
    Allocates system resources for AI processing jobs.
    
    Features:
    - Intelligent resource allocation based on system capacity
    - Priority-based scheduling
    - Resource contention resolution
    - Performance optimization
    """
    
    def __init__(self, gpu_manager=None):
        self.gpu_manager = gpu_manager or GPUManager()
        self.monitor = ResourceMonitor()
        
        # Resource limits (will be determined dynamically)
        self.max_resources = self._determine_system_limits()
        
        # Active allocations
        self.active_allocations: Dict[str, ResourceAllocation] = {}
        self.allocation_lock = asyncio.Lock()
        
        # AI system resource profiles (estimated requirements)
        self.system_resource_profiles = self._initialize_system_profiles()
        
        # Performance tracking
        self.allocation_history = deque(maxlen=1000)
        self.performance_metrics = defaultdict(list)
        
        # Start monitoring
        self.monitor.start_monitoring()
        
        logger.info(f"Resource Allocator initialized with limits: {self.max_resources}")
    
    def _determine_system_limits(self) -> Dict[ResourceType, float]:
        """Determine maximum available resources."""
        limits = {}
        
        # CPU cores (leave 1 core for system)
        limits[ResourceType.CPU_CORES] = max(1, psutil.cpu_count() - 1)
        
        # System memory (use 80% of available)
        memory = psutil.virtual_memory()
        limits[ResourceType.SYSTEM_MEMORY] = (memory.total * 0.8) / (1024 * 1024)  # MB
        
        # Disk I/O (conservative estimate)
        limits[ResourceType.DISK_IO] = 100.0  # MB/s
        
        # GPU resources
        try:
            gpu_info = self.gpu_manager.get_gpu_info()
            if gpu_info:
                limits[ResourceType.GPU_MEMORY] = gpu_info.get('memory_total_mb', 0) * 0.9  # 90% usable
                limits[ResourceType.GPU_COMPUTE] = 90.0  # 90% utilization max
            else:
                limits[ResourceType.GPU_MEMORY] = 0
                limits[ResourceType.GPU_COMPUTE] = 0
        except Exception:
            limits[ResourceType.GPU_MEMORY] = 0
            limits[ResourceType.GPU_COMPUTE] = 0
        
        return limits
    
    def _initialize_system_profiles(self) -> Dict[AISystemType, ResourceRequirement]:
        """Initialize resource requirement profiles for each AI system."""
        profiles = {}
        
        # These are estimated requirements - should be calibrated based on actual usage
        profiles[AISystemType.INTAKE] = ResourceRequirement(
            system_type=AISystemType.INTAKE,
            gpu_memory_mb=500,
            gpu_compute_percent=10.0,
            cpu_cores=0.5,
            system_memory_mb=1024,
            disk_io_mbps=20.0,
            processing_time_estimate=30.0
        )
        
        profiles[AISystemType.CLIP_SELECTION] = ResourceRequirement(
            system_type=AISystemType.CLIP_SELECTION,
            gpu_memory_mb=1500,
            gpu_compute_percent=30.0,
            cpu_cores=1.0,
            system_memory_mb=2048,
            disk_io_mbps=15.0,
            processing_time_estimate=45.0
        )
        
        profiles[AISystemType.FACE_EMOTION] = ResourceRequirement(
            system_type=AISystemType.FACE_EMOTION,
            gpu_memory_mb=1200,
            gpu_compute_percent=25.0,
            cpu_cores=0.8,
            system_memory_mb=1536,
            disk_io_mbps=10.0,
            processing_time_estimate=40.0
        )
        
        profiles[AISystemType.TRANSCRIPTION] = ResourceRequirement(
            system_type=AISystemType.TRANSCRIPTION,
            gpu_memory_mb=800,
            gpu_compute_percent=15.0,
            cpu_cores=0.6,
            system_memory_mb=1024,
            disk_io_mbps=5.0,
            processing_time_estimate=60.0
        )
        
        profiles[AISystemType.PATTERN_RECOGNITION] = ResourceRequirement(
            system_type=AISystemType.PATTERN_RECOGNITION,
            gpu_memory_mb=1000,
            gpu_compute_percent=20.0,
            cpu_cores=0.7,
            system_memory_mb=1536,
            disk_io_mbps=8.0,
            processing_time_estimate=35.0
        )
        
        profiles[AISystemType.AUDIO_INTELLIGENCE] = ResourceRequirement(
            system_type=AISystemType.AUDIO_INTELLIGENCE,
            gpu_memory_mb=600,
            gpu_compute_percent=12.0,
            cpu_cores=0.5,
            system_memory_mb=1024,
            disk_io_mbps=12.0,
            processing_time_estimate=25.0
        )
        
        profiles[AISystemType.VISUAL_LEARNING] = ResourceRequirement(
            system_type=AISystemType.VISUAL_LEARNING,
            gpu_memory_mb=1800,
            gpu_compute_percent=35.0,
            cpu_cores=1.2,
            system_memory_mb=2560,
            disk_io_mbps=18.0,
            processing_time_estimate=50.0
        )
        
        profiles[AISystemType.QUALITY_PREDICTION] = ResourceRequirement(
            system_type=AISystemType.QUALITY_PREDICTION,
            gpu_memory_mb=900,
            gpu_compute_percent=18.0,
            cpu_cores=0.6,
            system_memory_mb=1280,
            disk_io_mbps=10.0,
            processing_time_estimate=30.0
        )
        
        profiles[AISystemType.PLATFORM_INTELLIGENCE] = ResourceRequirement(
            system_type=AISystemType.PLATFORM_INTELLIGENCE,
            gpu_memory_mb=700,
            gpu_compute_percent=15.0,
            cpu_cores=0.5,
            system_memory_mb=1024,
            disk_io_mbps=8.0,
            processing_time_estimate=20.0
        )
        
        profiles[AISystemType.VIRAL_INTELLIGENCE] = ResourceRequirement(
            system_type=AISystemType.VIRAL_INTELLIGENCE,
            gpu_memory_mb=1300,
            gpu_compute_percent=28.0,
            cpu_cores=1.0,
            system_memory_mb=2048,
            disk_io_mbps=15.0,
            processing_time_estimate=40.0
        )
        
        return profiles
    
    async def allocate_resources(
        self,
        job_id: str,
        video_id: str,
        required_systems: List[AISystemType],
        priority: int = 1
    ) -> Optional[ResourceAllocation]:
        """
        Allocate resources for a video processing job.
        
        Args:
            job_id: Unique job identifier
            video_id: Video being processed
            required_systems: List of AI systems needed
            priority: Processing priority (1=low, 4=critical)
            
        Returns:
            ResourceAllocation if successful, None if resources unavailable
        """
        async with self.allocation_lock:
            # Calculate total resource requirements
            total_requirements = self._calculate_total_requirements(required_systems)
            
            # Check if resources are available
            if not await self._check_resource_availability(total_requirements, priority):
                logger.warning(f"Insufficient resources for job {job_id}")
                return None
            
            # Create allocation
            allocation = ResourceAllocation(
                job_id=job_id,
                video_id=video_id,
                allocated_resources=self._convert_requirements_to_allocation(total_requirements),
                allocated_systems=required_systems,
                allocation_time=time.time(),
                estimated_completion_time=time.time() + max(
                    self.system_resource_profiles[sys].processing_time_estimate 
                    for sys in required_systems
                ),
                priority=priority
            )
            
            # Record allocation
            self.active_allocations[job_id] = allocation
            self.allocation_history.append({
                'timestamp': time.time(),
                'job_id': job_id,
                'action': 'allocated',
                'resources': allocation.allocated_resources,
                'systems': [sys.value for sys in required_systems]
            })
            
            logger.info(f"Allocated resources for job {job_id}: {allocation.allocated_resources}")
            return allocation
    
    def _calculate_total_requirements(self, systems: List[AISystemType]) -> Dict[ResourceType, float]:
        """Calculate total resource requirements for multiple systems."""
        totals = defaultdict(float)
        
        for system in systems:
            if system in self.system_resource_profiles:
                profile = self.system_resource_profiles[system]
                totals[ResourceType.GPU_MEMORY] += profile.gpu_memory_mb
                totals[ResourceType.GPU_COMPUTE] += profile.gpu_compute_percent
                totals[ResourceType.CPU_CORES] += profile.cpu_cores
                totals[ResourceType.SYSTEM_MEMORY] += profile.system_memory_mb
                totals[ResourceType.DISK_IO] += profile.disk_io_mbps
        
        # Apply concurrency factor (systems may run in parallel)
        concurrency_factor = min(len(systems) / 3.0, 1.0)  # Assume 3-way parallelism max
        
        # GPU resources are shared differently than CPU
        totals[ResourceType.GPU_COMPUTE] *= concurrency_factor
        totals[ResourceType.CPU_CORES] *= concurrency_factor
        totals[ResourceType.DISK_IO] *= concurrency_factor
        
        return dict(totals)
    
    async def _check_resource_availability(
        self, 
        requirements: Dict[ResourceType, float], 
        priority: int
    ) -> bool:
        """Check if required resources are available."""
        current_usage = self.monitor.get_current_usage()
        
        # Calculate currently allocated resources
        allocated_usage = defaultdict(float)
        for allocation in self.active_allocations.values():
            for resource_type, amount in allocation.allocated_resources.items():
                allocated_usage[resource_type] += amount
        
        # Check each resource type
        for resource_type, required in requirements.items():
            current = current_usage.get(resource_type, 0)
            allocated = allocated_usage[resource_type]
            max_available = self.max_resources.get(resource_type, 0)
            
            # Calculate available capacity
            available = max_available - current - allocated
            
            # Apply priority-based preemption logic
            if required > available:
                if priority >= 3:  # High/Critical priority can preempt lower priority
                    freed_resources = self._calculate_preemptable_resources(resource_type, priority)
                    if required <= available + freed_resources:
                        continue
                
                logger.debug(f"Insufficient {resource_type.value}: need {required}, available {available}")
                return False
        
        return True
    
    def _calculate_preemptable_resources(self, resource_type: ResourceType, priority: int) -> float:
        """Calculate how much of a resource can be freed by preempting lower priority jobs."""
        freed = 0.0
        
        for allocation in self.active_allocations.values():
            if allocation.priority < priority:
                freed += allocation.allocated_resources.get(resource_type, 0)
        
        return freed
    
    def _convert_requirements_to_allocation(self, requirements: Dict[ResourceType, float]) -> Dict[ResourceType, float]:
        """Convert requirements to allocation format."""
        return dict(requirements)
    
    async def release_resources(self, job_id: str):
        """Release resources for a completed job."""
        async with self.allocation_lock:
            allocation = self.active_allocations.pop(job_id, None)
            
            if allocation:
                # Record completion metrics
                completion_time = time.time()
                actual_duration = completion_time - allocation.allocation_time
                estimated_duration = allocation.estimated_completion_time - allocation.allocation_time
                
                self.performance_metrics['completion_times'].append(actual_duration)
                self.performance_metrics['estimation_accuracy'].append(
                    abs(actual_duration - estimated_duration) / estimated_duration
                )
                
                self.allocation_history.append({
                    'timestamp': completion_time,
                    'job_id': job_id,
                    'action': 'released',
                    'duration': actual_duration,
                    'estimated_duration': estimated_duration
                })
                
                logger.info(f"Released resources for job {job_id} after {actual_duration:.1f}s")
    
    def get_resource_utilization(self) -> Dict[str, Any]:
        """Get current resource utilization statistics."""
        current_usage = self.monitor.get_current_usage()
        
        # Calculate allocated resources
        allocated_usage = defaultdict(float)
        for allocation in self.active_allocations.values():
            for resource_type, amount in allocation.allocated_resources.items():
                allocated_usage[resource_type] += amount
        
        utilization = {}
        for resource_type, max_capacity in self.max_resources.items():
            current = current_usage.get(resource_type, 0)
            allocated = allocated_usage[resource_type]
            
            utilization[resource_type.value] = {
                'current_usage': current,
                'allocated_usage': allocated,
                'total_usage': current + allocated,
                'max_capacity': max_capacity,
                'utilization_percent': ((current + allocated) / max_capacity * 100) if max_capacity > 0 else 0,
                'available_capacity': max_capacity - current - allocated
            }
        
        return {
            'resource_utilization': utilization,
            'active_jobs': len(self.active_allocations),
            'total_allocations': len(self.allocation_history),
            'average_completion_time': sum(self.performance_metrics['completion_times'][-50:]) / 
                                     min(50, len(self.performance_metrics['completion_times'])) 
                                     if self.performance_metrics['completion_times'] else 0
        }
    
    def optimize_allocations(self):
        """Optimize current resource allocations for better performance."""
        pass
    
    def get_job_queue_estimate(self, required_systems: List[AISystemType], priority: int = 1) -> Dict[str, Any]:
        """Estimate when a new job could be allocated resources."""
        requirements = self._calculate_total_requirements(required_systems)
        
        # Check immediate availability
        if asyncio.run(self._check_resource_availability(requirements, priority)):
            return {
                'can_start_immediately': True,
                'estimated_start_time': time.time(),
                'queue_position': 0
            }
        
        # Estimate when resources will become available
        # Simple heuristic: look at completion times of active jobs
        completion_times = [
            alloc.estimated_completion_time 
            for alloc in self.active_allocations.values()
        ]
        
        if completion_times:
            earliest_completion = min(completion_times)
            return {
                'can_start_immediately': False,
                'estimated_start_time': earliest_completion,
                'queue_position': len([t for t in completion_times if t <= earliest_completion])
            }
        
        return {
            'can_start_immediately': False,
            'estimated_start_time': time.time() + 60,  # Default 1 minute
            'queue_position': 1
        }
    
    def cleanup(self):
        """Cleanup resources."""
        logger.info("Cleaning up Resource Allocator...")
        self.monitor.stop_monitoring()
        self.active_allocations.clear()
        self.allocation_history.clear()
        self.performance_metrics.clear()
        logger.info("Resource Allocator cleanup completed")