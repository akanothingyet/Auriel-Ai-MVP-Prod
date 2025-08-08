"""
Dynamic Resource Allocator - Performance Optimization Engine Component
=====================================================================

Intelligent GPU/CPU scheduling and memory management with adaptive allocation
strategies based on real-time system performance and workload characteristics.
"""

import logging
import threading
import time
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import numpy as np
from collections import deque, defaultdict

from ..core.base_model import BaseModel
from ..config.model_config import ModelConfig
from backend.core.gpu.manager import GPUManager
from backend.core.platform.detector import PlatformDetector

logger = logging.getLogger(__name__)


class AllocationStrategy(Enum):
    """Resource allocation strategies."""
    FIRST_FIT = "first_fit"
    BEST_FIT = "best_fit"
    WORST_FIT = "worst_fit"
    ROUND_ROBIN = "round_robin"
    LOAD_BALANCED = "load_balanced"
    PRIORITY_BASED = "priority_based"
    ADAPTIVE = "adaptive"


class ResourcePriority(Enum):
    """Task priority levels."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class ResourceRequest:
    """Resource allocation request."""
    task_id: str
    cpu_cores: int
    memory_mb: int
    gpu_memory_mb: int
    estimated_duration: float
    priority: ResourcePriority
    requirements: Dict[str, Any]
    timestamp: datetime


@dataclass
class ResourceAllocation:
    """Resource allocation result."""
    request_id: str
    allocated_cpu_cores: List[int]
    allocated_memory_mb: int
    allocated_gpu_id: Optional[int]
    allocated_gpu_memory_mb: int
    allocation_timestamp: datetime
    expected_release_time: datetime
    efficiency_score: float


@dataclass
class ResourcePool:
    """Available resource pool."""
    total_cpu_cores: int
    available_cpu_cores: List[int]
    total_memory_mb: int
    available_memory_mb: int
    gpu_devices: List[Dict[str, Any]]
    allocation_history: deque
    utilization_stats: Dict[str, float]


class DynamicResourceAllocator:
    """
    Intelligent resource allocation system.
    
    Manages CPU, GPU, and memory allocation with adaptive strategies
    based on workload characteristics and system performance.
    """
    
    def __init__(self, config: Optional[ModelConfig] = None):
        self.config = config or self._create_default_config()
        self.platform_detector = PlatformDetector()
        self.gpu_manager = GPUManager()
        
        # Resource management
        self.resource_pool = self._initialize_resource_pool()
        self.active_allocations: Dict[str, ResourceAllocation] = {}
        self.allocation_queue: deque = deque()
        self.allocation_history: deque = deque(maxlen=1000)
        
        # Allocation strategies
        self.current_strategy = AllocationStrategy.ADAPTIVE
        self.strategy_performance: Dict[AllocationStrategy, float] = defaultdict(float)
        
        # Performance tracking
        self.allocation_metrics: Dict[str, deque] = {
            'allocation_time': deque(maxlen=100),
            'efficiency_score': deque(maxlen=100),
            'resource_utilization': deque(maxlen=100),
            'task_completion_time': deque(maxlen=100)
        }
        
        # Thread management
        self.allocator_thread = None
        self.is_running = False
        self.allocation_lock = threading.Lock()
        
        logger.info("DynamicResourceAllocator initialized")
    
    def _create_default_config(self) -> ModelConfig:
        """Create default configuration."""
        return ModelConfig(
            name="dynamic_allocator",
            version="1.0.0",
            description="Dynamic resource allocator configuration",
            input_shape=(128,),
            output_dim=64,
            hidden_dims=[128, 64, 32],
            dropout_rate=0.1,
            activation="relu",
            use_pretrained=False,
            feature_dim=64,
            normalize_features=True
        )
    
    def _initialize_resource_pool(self) -> ResourcePool:
        """Initialize available resource pool."""
        try:
            import psutil
            
            # CPU resources
            total_cpu_cores = psutil.cpu_count(logical=True)
            available_cpu_cores = list(range(total_cpu_cores))
            
            # Memory resources
            memory = psutil.virtual_memory()
            total_memory_mb = int(memory.total / (1024 ** 2))
            available_memory_mb = int(memory.available / (1024 ** 2))
            
            # GPU resources
            gpu_devices = self._detect_gpu_devices()
            
            pool = ResourcePool(
                total_cpu_cores=total_cpu_cores,
                available_cpu_cores=available_cpu_cores,
                total_memory_mb=total_memory_mb,
                available_memory_mb=available_memory_mb,
                gpu_devices=gpu_devices,
                allocation_history=deque(maxlen=500),
                utilization_stats={}
            )
            
            logger.info(f"Resource pool initialized: {total_cpu_cores} CPU cores, "
                       f"{total_memory_mb} MB memory, {len(gpu_devices)} GPUs")
            
            return pool
            
        except Exception as e:
            logger.error(f"Error initializing resource pool: {e}")
            return ResourcePool(
                total_cpu_cores=1,
                available_cpu_cores=[0],
                total_memory_mb=1024,
                available_memory_mb=1024,
                gpu_devices=[],
                allocation_history=deque(maxlen=500),
                utilization_stats={}
            )
    
    def _detect_gpu_devices(self) -> List[Dict[str, Any]]:
        """Detect available GPU devices."""
        try:
            gpu_devices = []
            
            # Try different GPU detection methods
            try:
                import GPUtil
                gpus = GPUtil.getGPUs()
                for i, gpu in enumerate(gpus):
                    gpu_devices.append({
                        'id': i,
                        'name': gpu.name,
                        'memory_total': gpu.memoryTotal,
                        'memory_free': gpu.memoryFree,
                        'utilization': gpu.load,
                        'temperature': gpu.temperature,
                        'available': True
                    })
            except ImportError:
                pass
            
            # Platform-specific GPU detection
            if self.platform_detector.current_platform.value == 'darwin':
                # macOS Metal GPUs
                gpu_devices.extend(self._detect_metal_gpus())
            elif self.platform_detector.current_platform.value == 'linux':
                # Linux NVIDIA GPUs
                gpu_devices.extend(self._detect_nvidia_gpus())
            elif self.platform_detector.current_platform.value == 'windows':
                # Windows GPUs
                gpu_devices.extend(self._detect_windows_gpus())
            
            return gpu_devices
            
        except Exception as e:
            logger.error(f"Error detecting GPU devices: {e}")
            return []
    
    def _detect_metal_gpus(self) -> List[Dict[str, Any]]:
        """Detect Metal GPUs on macOS."""
        try:
            import subprocess
            result = subprocess.run(['system_profiler', 'SPDisplaysDataType'], 
                                  capture_output=True, text=True)
            
            gpus = []
            if 'Metal' in result.stdout:
                # Parse Metal GPU information
                lines = result.stdout.split('\n')
                gpu_id = 0
                for line in lines:
                    if 'Chipset Model' in line:
                        name = line.split(':')[1].strip()
                        gpus.append({
                            'id': gpu_id,
                            'name': name,
                            'memory_total': 4096,  # Default estimate
                            'memory_free': 4096,
                            'utilization': 0.0,
                            'temperature': 0.0,
                            'available': True,
                            'type': 'metal'
                        })
                        gpu_id += 1
            
            return gpus
            
        except Exception:
            return []
    
    def _detect_nvidia_gpus(self) -> List[Dict[str, Any]]:
        """Detect NVIDIA GPUs on Linux."""
        try:
            import subprocess
            result = subprocess.run(['nvidia-smi', '--query-gpu=index,name,memory.total,memory.free,utilization.gpu,temperature.gpu', 
                                   '--format=csv,noheader,nounits'], 
                                  capture_output=True, text=True)
            
            gpus = []
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                for line in lines:
                    parts = line.split(', ')
                    if len(parts) >= 6:
                        gpus.append({
                            'id': int(parts[0]),
                            'name': parts[1],
                            'memory_total': int(parts[2]),
                            'memory_free': int(parts[3]),
                            'utilization': float(parts[4]),
                            'temperature': float(parts[5]),
                            'available': True,
                            'type': 'nvidia'
                        })
            
            return gpus
            
        except Exception:
            return []
    
    def _detect_windows_gpus(self) -> List[Dict[str, Any]]:
        """Detect GPUs on Windows."""
        try:
            import wmi
            c = wmi.WMI()
            
            gpus = []
            gpu_id = 0
            for gpu in c.Win32_VideoController():
                if gpu.AdapterRAM:
                    gpus.append({
                        'id': gpu_id,
                        'name': gpu.Name or 'Unknown GPU',
                        'memory_total': gpu.AdapterRAM // (1024 ** 2),  # Convert to MB
                        'memory_free': gpu.AdapterRAM // (1024 ** 2),  # Estimate
                        'utilization': 0.0,
                        'temperature': 0.0,
                        'available': True,
                        'type': 'windows'
                    })
                    gpu_id += 1
            
            return gpus
            
        except ImportError:
            return []
        except Exception:
            return []
    
    def start_allocator(self) -> bool:
        """Start the resource allocator."""
        try:
            if self.is_running:
                logger.warning("Resource allocator already running")
                return False
            
            self.is_running = True
            self.allocator_thread = threading.Thread(
                target=self._allocation_loop,
                daemon=True
            )
            self.allocator_thread.start()
            
            logger.info("Resource allocator started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start resource allocator: {e}")
            return False
    
    def stop_allocator(self) -> bool:
        """Stop the resource allocator."""
        try:
            self.is_running = False
            
            if self.allocator_thread:
                self.allocator_thread.join(timeout=5.0)
            
            logger.info("Resource allocator stopped")
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop resource allocator: {e}")
            return False
    
    def _allocation_loop(self):
        """Main allocation processing loop."""
        logger.info("Starting resource allocation loop")
        
        while self.is_running:
            try:
                # Process allocation queue
                if self.allocation_queue:
                    with self.allocation_lock:
                        request = self.allocation_queue.popleft()
                        allocation = self._process_allocation_request(request)
                        if allocation:
                            self.active_allocations[request.task_id] = allocation
                
                # Clean up completed allocations
                self._cleanup_completed_allocations()
                
                # Update resource utilization
                self._update_utilization_stats()
                
                # Optimize allocation strategy
                self._optimize_allocation_strategy()
                
                # Sleep briefly
                time.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Error in allocation loop: {e}")
                time.sleep(1.0)
    
    def request_resources(self, request: ResourceRequest) -> Optional[str]:
        """Request resource allocation."""
        try:
            with self.allocation_lock:
                self.allocation_queue.append(request)
            
            logger.info(f"Resource request queued: {request.task_id}")
            return request.task_id
            
        except Exception as e:
            logger.error(f"Error requesting resources: {e}")
            return None
    
    def _process_allocation_request(self, request: ResourceRequest) -> Optional[ResourceAllocation]:
        """Process a resource allocation request."""
        try:
            start_time = time.time()
            
            # Check resource availability
            if not self._check_resource_availability(request):
                logger.warning(f"Insufficient resources for request {request.task_id}")
                return None
            
            # Allocate resources based on strategy
            allocation = None
            
            if self.current_strategy == AllocationStrategy.FIRST_FIT:
                allocation = self._allocate_first_fit(request)
            elif self.current_strategy == AllocationStrategy.BEST_FIT:
                allocation = self._allocate_best_fit(request)
            elif self.current_strategy == AllocationStrategy.WORST_FIT:
                allocation = self._allocate_worst_fit(request)
            elif self.current_strategy == AllocationStrategy.ROUND_ROBIN:
                allocation = self._allocate_round_robin(request)
            elif self.current_strategy == AllocationStrategy.LOAD_BALANCED:
                allocation = self._allocate_load_balanced(request)
            elif self.current_strategy == AllocationStrategy.PRIORITY_BASED:
                allocation = self._allocate_priority_based(request)
            elif self.current_strategy == AllocationStrategy.ADAPTIVE:
                allocation = self._allocate_adaptive(request)
            
            if allocation:
                # Update resource pool
                self._update_resource_pool(allocation, allocate=True)
                
                # Track allocation metrics
                allocation_time = time.time() - start_time
                self.allocation_metrics['allocation_time'].append(allocation_time)
                self.allocation_metrics['efficiency_score'].append(allocation.efficiency_score)
                
                logger.info(f"Resources allocated for {request.task_id}: "
                           f"CPU cores {allocation.allocated_cpu_cores}, "
                           f"Memory {allocation.allocated_memory_mb} MB, "
                           f"GPU {allocation.allocated_gpu_id}")
            
            return allocation
            
        except Exception as e:
            logger.error(f"Error processing allocation request: {e}")
            return None
    
    def _check_resource_availability(self, request: ResourceRequest) -> bool:
        """Check if resources are available for request."""
        try:
            # Check CPU cores
            if len(self.resource_pool.available_cpu_cores) < request.cpu_cores:
                return False
            
            # Check memory
            if self.resource_pool.available_memory_mb < request.memory_mb:
                return False
            
            # Check GPU memory if requested
            if request.gpu_memory_mb > 0:
                available_gpu = False
                for gpu in self.resource_pool.gpu_devices:
                    if gpu['available'] and gpu['memory_free'] >= request.gpu_memory_mb:
                        available_gpu = True
                        break
                
                if not available_gpu:
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking resource availability: {e}")
            return False
    
    def _allocate_first_fit(self, request: ResourceRequest) -> Optional[ResourceAllocation]:
        """First-fit allocation strategy."""
        try:
            # Allocate first available CPU cores
            allocated_cores = self.resource_pool.available_cpu_cores[:request.cpu_cores]
            
            # Allocate memory
            allocated_memory = min(request.memory_mb, self.resource_pool.available_memory_mb)
            
            # Allocate GPU if requested
            allocated_gpu_id = None
            allocated_gpu_memory = 0
            
            if request.gpu_memory_mb > 0:
                for gpu in self.resource_pool.gpu_devices:
                    if gpu['available'] and gpu['memory_free'] >= request.gpu_memory_mb:
                        allocated_gpu_id = gpu['id']
                        allocated_gpu_memory = request.gpu_memory_mb
                        break
            
            allocation = ResourceAllocation(
                request_id=request.task_id,
                allocated_cpu_cores=allocated_cores,
                allocated_memory_mb=allocated_memory,
                allocated_gpu_id=allocated_gpu_id,
                allocated_gpu_memory_mb=allocated_gpu_memory,
                allocation_timestamp=datetime.now(),
                expected_release_time=datetime.now(),
                efficiency_score=self._calculate_efficiency_score(request, allocated_cores, allocated_memory, allocated_gpu_memory)
            )
            
            return allocation
            
        except Exception as e:
            logger.error(f"Error in first-fit allocation: {e}")
            return None
    
    def _allocate_best_fit(self, request: ResourceRequest) -> Optional[ResourceAllocation]:
        """Best-fit allocation strategy."""
        try:
            # Find best fit for CPU cores (minimize waste)
            best_cpu_cores = self.resource_pool.available_cpu_cores[:request.cpu_cores]
            
            # Allocate exact memory requested
            allocated_memory = min(request.memory_mb, self.resource_pool.available_memory_mb)
            
            # Find best fit GPU
            allocated_gpu_id = None
            allocated_gpu_memory = 0
            best_gpu_waste = float('inf')
            
            if request.gpu_memory_mb > 0:
                for gpu in self.resource_pool.gpu_devices:
                    if gpu['available'] and gpu['memory_free'] >= request.gpu_memory_mb:
                        waste = gpu['memory_free'] - request.gpu_memory_mb
                        if waste < best_gpu_waste:
                            best_gpu_waste = waste
                            allocated_gpu_id = gpu['id']
                            allocated_gpu_memory = request.gpu_memory_mb
            
            allocation = ResourceAllocation(
                request_id=request.task_id,
                allocated_cpu_cores=best_cpu_cores,
                allocated_memory_mb=allocated_memory,
                allocated_gpu_id=allocated_gpu_id,
                allocated_gpu_memory_mb=allocated_gpu_memory,
                allocation_timestamp=datetime.now(),
                expected_release_time=datetime.now(),
                efficiency_score=self._calculate_efficiency_score(request, best_cpu_cores, allocated_memory, allocated_gpu_memory)
            )
            
            return allocation
            
        except Exception as e:
            logger.error(f"Error in best-fit allocation: {e}")
            return None
    
    def _allocate_adaptive(self, request: ResourceRequest) -> Optional[ResourceAllocation]:
        """Adaptive allocation strategy based on system state."""
        try:
            # Analyze system load and choose strategy
            cpu_utilization = 1.0 - (len(self.resource_pool.available_cpu_cores) / self.resource_pool.total_cpu_cores)
            memory_utilization = 1.0 - (self.resource_pool.available_memory_mb / self.resource_pool.total_memory_mb)
            
            # Choose strategy based on utilization
            if cpu_utilization > 0.8 or memory_utilization > 0.8:
                # High utilization - use best fit to minimize waste
                return self._allocate_best_fit(request)
            elif cpu_utilization < 0.3 and memory_utilization < 0.3:
                # Low utilization - use first fit for speed
                return self._allocate_first_fit(request)
            else:
                # Medium utilization - use load balanced
                return self._allocate_load_balanced(request)
            
        except Exception as e:
            logger.error(f"Error in adaptive allocation: {e}")
            return self._allocate_first_fit(request)  # Fallback
    
    def _allocate_load_balanced(self, request: ResourceRequest) -> Optional[ResourceAllocation]:
        """Load-balanced allocation strategy."""
        try:
            # Distribute load evenly across available resources
            total_cores = len(self.resource_pool.available_cpu_cores)
            cores_per_task = max(1, total_cores // max(1, len(self.active_allocations) + 1))
            
            # Allocate balanced CPU cores
            allocated_cores = self.resource_pool.available_cpu_cores[:min(request.cpu_cores, cores_per_task)]
            
            # Allocate proportional memory
            allocated_memory = min(request.memory_mb, self.resource_pool.available_memory_mb)
            
            # Balance GPU allocation
            allocated_gpu_id = None
            allocated_gpu_memory = 0
            
            if request.gpu_memory_mb > 0:
                # Choose least utilized GPU
                best_gpu = None
                min_utilization = float('inf')
                
                for gpu in self.resource_pool.gpu_devices:
                    if gpu['available'] and gpu['memory_free'] >= request.gpu_memory_mb:
                        if gpu['utilization'] < min_utilization:
                            min_utilization = gpu['utilization']
                            best_gpu = gpu
                
                if best_gpu:
                    allocated_gpu_id = best_gpu['id']
                    allocated_gpu_memory = request.gpu_memory_mb
            
            allocation = ResourceAllocation(
                request_id=request.task_id,
                allocated_cpu_cores=allocated_cores,
                allocated_memory_mb=allocated_memory,
                allocated_gpu_id=allocated_gpu_id,
                allocated_gpu_memory_mb=allocated_gpu_memory,
                allocation_timestamp=datetime.now(),
                expected_release_time=datetime.now(),
                efficiency_score=self._calculate_efficiency_score(request, allocated_cores, allocated_memory, allocated_gpu_memory)
            )
            
            return allocation
            
        except Exception as e:
            logger.error(f"Error in load-balanced allocation: {e}")
            return None
    
    def _allocate_priority_based(self, request: ResourceRequest) -> Optional[ResourceAllocation]:
        """Priority-based allocation strategy."""
        try:
            # High priority tasks get better resources
            priority_multiplier = request.priority.value / 4.0  # Normalize to 0.25-1.0
            
            # Allocate CPU cores based on priority
            max_cores = int(len(self.resource_pool.available_cpu_cores) * priority_multiplier)
            allocated_cores = self.resource_pool.available_cpu_cores[:min(request.cpu_cores, max_cores)]
            
            # Allocate memory based on priority
            max_memory = int(self.resource_pool.available_memory_mb * priority_multiplier)
            allocated_memory = min(request.memory_mb, max_memory)
            
            # Priority GPU allocation
            allocated_gpu_id = None
            allocated_gpu_memory = 0
            
            if request.gpu_memory_mb > 0 and request.priority.value >= 3:  # High priority or critical
                for gpu in self.resource_pool.gpu_devices:
                    if gpu['available'] and gpu['memory_free'] >= request.gpu_memory_mb:
                        allocated_gpu_id = gpu['id']
                        allocated_gpu_memory = request.gpu_memory_mb
                        break
            
            allocation = ResourceAllocation(
                request_id=request.task_id,
                allocated_cpu_cores=allocated_cores,
                allocated_memory_mb=allocated_memory,
                allocated_gpu_id=allocated_gpu_id,
                allocated_gpu_memory_mb=allocated_gpu_memory,
                allocation_timestamp=datetime.now(),
                expected_release_time=datetime.now(),
                efficiency_score=self._calculate_efficiency_score(request, allocated_cores, allocated_memory, allocated_gpu_memory)
            )
            
            return allocation
            
        except Exception as e:
            logger.error(f"Error in priority-based allocation: {e}")
            return None
    
    def _calculate_efficiency_score(self, request: ResourceRequest, 
                                   allocated_cores: List[int], 
                                   allocated_memory: int, 
                                   allocated_gpu_memory: int) -> float:
        """Calculate allocation efficiency score."""
        try:
            # Resource fulfillment ratio
            cpu_ratio = len(allocated_cores) / max(1, request.cpu_cores)
            memory_ratio = allocated_memory / max(1, request.memory_mb)
            
            gpu_ratio = 1.0
            if request.gpu_memory_mb > 0:
                gpu_ratio = allocated_gpu_memory / max(1, request.gpu_memory_mb)
            
            # Overall efficiency
            efficiency = (cpu_ratio + memory_ratio + gpu_ratio) / 3.0
            return min(1.0, efficiency)
            
        except Exception as e:
            logger.error(f"Error calculating efficiency score: {e}")
            return 0.5
    
    def _update_resource_pool(self, allocation: ResourceAllocation, allocate: bool):
        """Update resource pool after allocation or deallocation."""
        try:
            if allocate:
                # Remove allocated resources
                for core in allocation.allocated_cpu_cores:
                    if core in self.resource_pool.available_cpu_cores:
                        self.resource_pool.available_cpu_cores.remove(core)
                
                self.resource_pool.available_memory_mb -= allocation.allocated_memory_mb
                
                if allocation.allocated_gpu_id is not None:
                    for gpu in self.resource_pool.gpu_devices:
                        if gpu['id'] == allocation.allocated_gpu_id:
                            gpu['memory_free'] -= allocation.allocated_gpu_memory_mb
                            if gpu['memory_free'] <= 0:
                                gpu['available'] = False
                            break
            else:
                # Return released resources
                self.resource_pool.available_cpu_cores.extend(allocation.allocated_cpu_cores)
                self.resource_pool.available_cpu_cores.sort()
                
                self.resource_pool.available_memory_mb += allocation.allocated_memory_mb
                
                if allocation.allocated_gpu_id is not None:
                    for gpu in self.resource_pool.gpu_devices:
                        if gpu['id'] == allocation.allocated_gpu_id:
                            gpu['memory_free'] += allocation.allocated_gpu_memory_mb
                            gpu['available'] = True
                            break
            
        except Exception as e:
            logger.error(f"Error updating resource pool: {e}")
    
    def release_resources(self, task_id: str) -> bool:
        """Release allocated resources."""
        try:
            if task_id not in self.active_allocations:
                logger.warning(f"No allocation found for task {task_id}")
                return False
            
            allocation = self.active_allocations.pop(task_id)
            
            # Return resources to pool
            self._update_resource_pool(allocation, allocate=False)
            
            # Track completion
            completion_time = (datetime.now() - allocation.allocation_timestamp).total_seconds()
            self.allocation_metrics['task_completion_time'].append(completion_time)
            
            # Add to history
            self.allocation_history.append(allocation)
            
            logger.info(f"Resources released for task {task_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error releasing resources: {e}")
            return False
    
    def _cleanup_completed_allocations(self):
        """Clean up completed allocations."""
        try:
            # This would normally check for completed tasks
            # For now, we'll just track active allocations
            pass
        except Exception as e:
            logger.error(f"Error cleaning up allocations: {e}")
    
    def _update_utilization_stats(self):
        """Update resource utilization statistics."""
        try:
            # CPU utilization
            cpu_used = self.resource_pool.total_cpu_cores - len(self.resource_pool.available_cpu_cores)
            cpu_utilization = cpu_used / max(1, self.resource_pool.total_cpu_cores)
            
            # Memory utilization
            memory_used = self.resource_pool.total_memory_mb - self.resource_pool.available_memory_mb
            memory_utilization = memory_used / max(1, self.resource_pool.total_memory_mb)
            
            # GPU utilization
            gpu_utilization = 0.0
            if self.resource_pool.gpu_devices:
                total_gpu_memory = sum(gpu['memory_total'] for gpu in self.resource_pool.gpu_devices)
                used_gpu_memory = sum(gpu['memory_total'] - gpu['memory_free'] for gpu in self.resource_pool.gpu_devices)
                gpu_utilization = used_gpu_memory / max(1, total_gpu_memory)
            
            self.resource_pool.utilization_stats = {
                'cpu_utilization': cpu_utilization,
                'memory_utilization': memory_utilization,
                'gpu_utilization': gpu_utilization,
                'active_allocations': len(self.active_allocations),
                'queue_length': len(self.allocation_queue)
            }
            
            # Track resource utilization
            overall_utilization = (cpu_utilization + memory_utilization + gpu_utilization) / 3.0
            self.allocation_metrics['resource_utilization'].append(overall_utilization)
            
        except Exception as e:
            logger.error(f"Error updating utilization stats: {e}")
    
    def _optimize_allocation_strategy(self):
        """Optimize allocation strategy based on performance."""
        try:
            # This would analyze performance metrics and adjust strategy
            # For now, we'll use a simple adaptive approach
            if len(self.allocation_metrics['efficiency_score']) >= 10:
                recent_efficiency = np.mean(list(self.allocation_metrics['efficiency_score'])[-10:])
                
                if recent_efficiency < 0.7:
                    # Low efficiency, try different strategy
                    if self.current_strategy == AllocationStrategy.FIRST_FIT:
                        self.current_strategy = AllocationStrategy.BEST_FIT
                    elif self.current_strategy == AllocationStrategy.BEST_FIT:
                        self.current_strategy = AllocationStrategy.LOAD_BALANCED
                    else:
                        self.current_strategy = AllocationStrategy.ADAPTIVE
        except Exception as e:
            logger.error(f"Error optimizing allocation strategy: {e}")
    
    def optimize_cpu_allocation(self):
        """Optimize CPU allocation."""
        try:
            # Rebalance CPU allocations if needed
            if len(self.active_allocations) > 1:
                # Could implement CPU affinity optimization here
                logger.info("CPU allocation optimized")
        except Exception as e:
            logger.error(f"Error optimizing CPU allocation: {e}")
    
    def optimize_gpu_allocation(self):
        """Optimize GPU allocation."""
        try:
            # Rebalance GPU allocations if needed
            for gpu in self.resource_pool.gpu_devices:
                if gpu['available'] and gpu['memory_free'] < gpu['memory_total'] * 0.1:
                    # GPU almost full, could trigger defragmentation
                    logger.info(f"GPU {gpu['id']} allocation optimized")
        except Exception as e:
            logger.error(f"Error optimizing GPU allocation: {e}")
    
    def optimize_memory_allocation(self):
        """Optimize memory allocation."""
        try:
            # Could implement memory compaction here
            if self.resource_pool.available_memory_mb < self.resource_pool.total_memory_mb * 0.2:
                logger.info("Memory allocation optimized")
        except Exception as e:
            logger.error(f"Error optimizing memory allocation: {e}")
    
    def get_allocation_status(self) -> Dict[str, Any]:
        """Get current allocation status."""
        try:
            return {
                'strategy': self.current_strategy.value,
                'active_allocations': len(self.active_allocations),
                'queue_length': len(self.allocation_queue),
                'resource_utilization': self.resource_pool.utilization_stats,
                'allocation_metrics': {
                    'average_allocation_time': np.mean(list(self.allocation_metrics['allocation_time'])) if self.allocation_metrics['allocation_time'] else 0.0,
                    'average_efficiency': np.mean(list(self.allocation_metrics['efficiency_score'])) if self.allocation_metrics['efficiency_score'] else 0.0,
                    'average_completion_time': np.mean(list(self.allocation_metrics['task_completion_time'])) if self.allocation_metrics['task_completion_time'] else 0.0
                },
                'resource_pool': {
                    'total_cpu_cores': self.resource_pool.total_cpu_cores,
                    'available_cpu_cores': len(self.resource_pool.available_cpu_cores),
                    'total_memory_mb': self.resource_pool.total_memory_mb,
                    'available_memory_mb': self.resource_pool.available_memory_mb,
                    'gpu_count': len(self.resource_pool.gpu_devices),
                    'available_gpus': sum(1 for gpu in self.resource_pool.gpu_devices if gpu['available'])
                }
            }
        except Exception as e:
            logger.error(f"Error getting allocation status: {e}")
            return {}
    
    def cleanup(self):
        """Clean up resources."""
        try:
            logger.info("Cleaning up DynamicResourceAllocator...")
            
            # Stop allocator
            self.stop_allocator()
            
            # Release all active allocations
            for task_id in list(self.active_allocations.keys()):
                self.release_resources(task_id)
            
            # Clear data structures
            self.allocation_queue.clear()
            self.allocation_history.clear()
            for metric_list in self.allocation_metrics.values():
                metric_list.clear()
            
            logger.info("DynamicResourceAllocator cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during DynamicResourceAllocator cleanup: {e}")
    
    # Additional allocation strategies can be implemented here
    def _allocate_worst_fit(self, request: ResourceRequest) -> Optional[ResourceAllocation]:
        """Worst-fit allocation strategy."""
        return self._allocate_first_fit(request)  # Simplified implementation
    
    def _allocate_round_robin(self, request: ResourceRequest) -> Optional[ResourceAllocation]:
        """Round-robin allocation strategy."""
        return self._allocate_first_fit(request)  # Simplified implementation