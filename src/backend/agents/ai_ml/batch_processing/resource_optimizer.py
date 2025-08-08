"""
Resource Optimizer - Intelligent resource allocation and GPU scheduling
"""

import logging
import psutil
import torch
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import threading
import asyncio
from collections import defaultdict
import numpy as np

logger = logging.getLogger(__name__)

@dataclass
class ResourceAllocation:
    """Resource allocation for a processing group"""
    group_id: str
    cpu_cores: List[int] = field(default_factory=list)
    memory_mb: int = 0
    gpu_devices: List[int] = field(default_factory=list)
    gpu_memory_mb: Dict[int, int] = field(default_factory=dict)
    allocated_at: datetime = field(default_factory=datetime.now)
    

class ResourceOptimizer:
    """
    Optimizes resource allocation for batch video processing
    including CPU, memory, and GPU scheduling
    """
    
    def __init__(
        self,
        gpu_memory_fraction: float = 0.8,
        cpu_reserve_fraction: float = 0.2,
        memory_reserve_gb: float = 4.0,
        enable_dynamic_allocation: bool = True
    ):
        self.gpu_memory_fraction = gpu_memory_fraction
        self.cpu_reserve_fraction = cpu_reserve_fraction
        self.memory_reserve_gb = memory_reserve_gb
        self.enable_dynamic_allocation = enable_dynamic_allocation
        
        # Resource tracking
        self.total_resources = self._detect_system_resources()
        self.available_resources = self.total_resources.copy()
        self.allocations: Dict[str, ResourceAllocation] = {}
        
        # GPU management
        self.gpu_memory_pools: Dict[int, int] = {}
        self.gpu_utilization: Dict[int, float] = {}
        
        # Resource monitoring
        self.resource_lock = threading.Lock()
        self.monitoring_enabled = True
        self.monitoring_thread = threading.Thread(
            target=self._monitor_resources,
            daemon=True
        )
        self.monitoring_thread.start()
        
        # Performance tracking
        self.allocation_history: List[Dict[str, Any]] = []
        self.performance_metrics: Dict[str, List[float]] = defaultdict(list)
        
        logger.info(f"Initialized Resource Optimizer with {self.total_resources}")
        
    def _detect_system_resources(self) -> Dict[str, Any]:
        """Detect available system resources"""
        resources = {
            'cpu_count': psutil.cpu_count(logical=False),
            'cpu_threads': psutil.cpu_count(logical=True),
            'memory_gb': psutil.virtual_memory().total / (1024**3),
            'gpu_count': 0,
            'gpu_memory_gb': {},
            'gpu_compute_capability': {}
        }
        
        # Detect GPUs
        if torch.cuda.is_available():
            resources['gpu_count'] = torch.cuda.device_count()
            for i in range(resources['gpu_count']):
                props = torch.cuda.get_device_properties(i)
                resources['gpu_memory_gb'][i] = props.total_memory / (1024**3)
                resources['gpu_compute_capability'][i] = f"{props.major}.{props.minor}"
                
                # Initialize memory pools
                self.gpu_memory_pools[i] = int(
                    props.total_memory * self.gpu_memory_fraction
                )
                
        return resources
        
    def get_available_resources(self) -> Dict[str, float]:
        """Get currently available resources"""
        with self.resource_lock:
            # Calculate CPU availability
            cpu_available = max(0, self.available_resources['cpu_threads'] - 
                              int(self.total_resources['cpu_threads'] * self.cpu_reserve_fraction))
            
            # Calculate memory availability
            current_memory = psutil.virtual_memory()
            memory_available_gb = max(0, 
                (current_memory.available / (1024**3)) - self.memory_reserve_gb
            )
            
            # Calculate GPU availability
            gpu_available = 0
            gpu_memory_available = 0
            
            if self.available_resources['gpu_count'] > 0:
                for gpu_id in range(self.available_resources['gpu_count']):
                    if gpu_id not in self.allocations:
                        gpu_available += 1
                        gpu_memory_available += self.gpu_memory_pools.get(gpu_id, 0) / (1024**3)
                        
            return {
                'cpu': cpu_available / self.total_resources['cpu_threads'],
                'memory': memory_available_gb,
                'gpu': gpu_available / max(1, self.total_resources['gpu_count']),
                'gpu_memory': gpu_memory_available
            }
            
    async def can_process_batch(self, min_requirements: Optional[Dict[str, float]] = None) -> bool:
        """Check if system can process a new batch"""
        available = self.get_available_resources()
        
        if min_requirements is None:
            # Default minimum requirements
            min_requirements = {
                'cpu': 0.25,  # 25% of CPU
                'memory': 2.0,  # 2GB RAM
                'gpu': 0.0  # GPU optional
            }
            
        for resource, required in min_requirements.items():
            if available.get(resource, 0) < required:
                logger.debug(f"Insufficient {resource}: {available.get(resource, 0)} < {required}")
                return False
                
        return True
        
    async def allocate_for_group(
        self,
        video_count: int,
        optimization_profile: str = "balanced"
    ) -> ResourceAllocation:
        """Allocate resources for a video processing group"""
        with self.resource_lock:
            group_id = f"group_{datetime.now().timestamp()}"
            
            # Calculate resource needs based on profile
            resource_needs = self._calculate_resource_needs(
                video_count,
                optimization_profile
            )
            
            # Allocate CPU cores
            cpu_cores = self._allocate_cpu_cores(resource_needs['cpu_cores'])
            
            # Allocate memory
            memory_mb = self._allocate_memory(resource_needs['memory_mb'])
            
            # Allocate GPU if needed and available
            gpu_devices = []
            gpu_memory_mb = {}
            
            if resource_needs['gpu_needed'] and self.available_resources['gpu_count'] > 0:
                gpu_allocation = self._allocate_gpu(resource_needs['gpu_memory_mb'])
                if gpu_allocation:
                    gpu_devices = gpu_allocation['devices']
                    gpu_memory_mb = gpu_allocation['memory']
                    
            # Create allocation record
            allocation = ResourceAllocation(
                group_id=group_id,
                cpu_cores=cpu_cores,
                memory_mb=memory_mb,
                gpu_devices=gpu_devices,
                gpu_memory_mb=gpu_memory_mb
            )
            
            self.allocations[group_id] = allocation
            
            # Record allocation
            self._record_allocation(allocation, video_count, optimization_profile)
            
            logger.info(f"Allocated resources for group {group_id}: "
                       f"{len(cpu_cores)} CPU cores, {memory_mb}MB RAM, "
                       f"{len(gpu_devices)} GPUs")
            
            return allocation
            
    def _calculate_resource_needs(
        self,
        video_count: int,
        optimization_profile: str
    ) -> Dict[str, Any]:
        """Calculate resource needs based on video count and profile"""
        base_needs = {
            'cpu_cores': max(1, min(4, video_count)),  # 1-4 cores
            'memory_mb': 2048 * video_count,  # 2GB per video base
            'gpu_needed': True,
            'gpu_memory_mb': 2048 * video_count  # 2GB GPU memory per video
        }
        
        # Adjust based on profile
        if optimization_profile == "quality":
            base_needs['cpu_cores'] = min(base_needs['cpu_cores'] * 2, 
                                         self.total_resources['cpu_threads'])
            base_needs['memory_mb'] = int(base_needs['memory_mb'] * 1.5)
            base_needs['gpu_memory_mb'] = int(base_needs['gpu_memory_mb'] * 2)
        elif optimization_profile == "speed":
            base_needs['memory_mb'] = int(base_needs['memory_mb'] * 0.7)
            base_needs['gpu_memory_mb'] = int(base_needs['gpu_memory_mb'] * 0.5)
            
        return base_needs
        
    def _allocate_cpu_cores(self, requested_cores: int) -> List[int]:
        """Allocate specific CPU cores"""
        available_cores = []
        
        # Get list of available cores
        for i in range(self.total_resources['cpu_threads']):
            allocated = False
            for allocation in self.allocations.values():
                if i in allocation.cpu_cores:
                    allocated = True
                    break
            if not allocated:
                available_cores.append(i)
                
        # Allocate requested number of cores
        allocated_cores = available_cores[:requested_cores]
        
        # Update available resources
        self.available_resources['cpu_threads'] -= len(allocated_cores)
        
        return allocated_cores
        
    def _allocate_memory(self, requested_mb: int) -> int:
        """Allocate memory"""
        current_memory = psutil.virtual_memory()
        available_mb = (current_memory.available / (1024**2)) - (self.memory_reserve_gb * 1024)
        
        allocated_mb = min(requested_mb, int(available_mb * 0.8))
        
        return allocated_mb
        
    def _allocate_gpu(self, requested_memory_mb: int) -> Optional[Dict[str, Any]]:
        """Allocate GPU resources"""
        best_gpu = None
        best_available_memory = 0
        
        # Find best available GPU
        for gpu_id in range(self.total_resources['gpu_count']):
            # Check if GPU is not fully allocated
            allocated_memory = sum(
                alloc.gpu_memory_mb.get(gpu_id, 0)
                for alloc in self.allocations.values()
            )
            
            available_memory = self.gpu_memory_pools[gpu_id] - allocated_memory
            
            if available_memory >= requested_memory_mb and available_memory > best_available_memory:
                best_gpu = gpu_id
                best_available_memory = available_memory
                
        if best_gpu is not None:
            return {
                'devices': [best_gpu],
                'memory': {best_gpu: requested_memory_mb}
            }
            
        # Try to allocate across multiple GPUs if needed
        if self.enable_dynamic_allocation:
            return self._allocate_multi_gpu(requested_memory_mb)
            
        return None
        
    def _allocate_multi_gpu(self, requested_memory_mb: int) -> Optional[Dict[str, Any]]:
        """Allocate across multiple GPUs if single GPU not sufficient"""
        gpu_allocations = {}
        remaining_memory = requested_memory_mb
        
        for gpu_id in range(self.total_resources['gpu_count']):
            allocated_memory = sum(
                alloc.gpu_memory_mb.get(gpu_id, 0)
                for alloc in self.allocations.values()
            )
            
            available_memory = self.gpu_memory_pools[gpu_id] - allocated_memory
            
            if available_memory > 0:
                allocate_amount = min(available_memory, remaining_memory)
                gpu_allocations[gpu_id] = allocate_amount
                remaining_memory -= allocate_amount
                
                if remaining_memory <= 0:
                    break
                    
        if remaining_memory <= 0:
            return {
                'devices': list(gpu_allocations.keys()),
                'memory': gpu_allocations
            }
            
        return None
        
    async def release_group_resources(self, group_id: str):
        """Release resources allocated to a group"""
        with self.resource_lock:
            allocation = self.allocations.get(group_id)
            if not allocation:
                return
                
            # Release CPU cores
            self.available_resources['cpu_threads'] += len(allocation.cpu_cores)
            
            # GPU memory is tracked separately and will be freed by monitoring
            
            # Remove allocation
            del self.allocations[group_id]
            
            logger.info(f"Released resources for group {group_id}")
            
    async def release_batch_resources(self, batch_id: str):
        """Release all resources associated with a batch"""
        groups_to_release = []
        
        for group_id in list(self.allocations.keys()):
            if group_id.startswith(f"batch_{batch_id}"):
                groups_to_release.append(group_id)
                
        for group_id in groups_to_release:
            await self.release_group_resources(group_id)
            
    def _monitor_resources(self):
        """Background thread to monitor resource usage"""
        while self.monitoring_enabled:
            try:
                # Update CPU utilization
                cpu_percent = psutil.cpu_percent(interval=1)
                
                # Update memory usage
                memory = psutil.virtual_memory()
                
                # Update GPU utilization if available
                if torch.cuda.is_available():
                    for i in range(torch.cuda.device_count()):
                        # Get GPU utilization (requires nvidia-ml-py)
                        try:
                            torch.cuda.synchronize(i)
                            # This is a simplified version - real implementation
                            # would use nvidia-ml-py for accurate utilization
                            self.gpu_utilization[i] = 0.5  # Placeholder
                        except:
                            pass
                            
                # Dynamic reallocation if enabled
                if self.enable_dynamic_allocation:
                    self._optimize_allocations()
                    
            except Exception as e:
                logger.error(f"Error in resource monitoring: {e}")
                
            # Sleep for monitoring interval
            threading.Event().wait(5.0)
            
    def _optimize_allocations(self):
        """Dynamically optimize resource allocations"""
        # This would implement dynamic reallocation based on actual usage
        # For now, it's a placeholder
        pass
        
    def _record_allocation(
        self,
        allocation: ResourceAllocation,
        video_count: int,
        profile: str
    ):
        """Record allocation for performance tracking"""
        record = {
            'timestamp': datetime.now(),
            'group_id': allocation.group_id,
            'video_count': video_count,
            'profile': profile,
            'cpu_cores': len(allocation.cpu_cores),
            'memory_mb': allocation.memory_mb,
            'gpu_count': len(allocation.gpu_devices),
            'gpu_memory_mb': sum(allocation.gpu_memory_mb.values())
        }
        
        self.allocation_history.append(record)
        
        # Trim history
        if len(self.allocation_history) > 1000:
            self.allocation_history = self.allocation_history[-500:]
            
    def get_resource_stats(self) -> Dict[str, Any]:
        """Get resource utilization statistics"""
        current_resources = self.get_available_resources()
        
        stats = {
            'total_resources': self.total_resources,
            'available_resources': current_resources,
            'active_allocations': len(self.allocations),
            'cpu_utilization': psutil.cpu_percent(),
            'memory_utilization': psutil.virtual_memory().percent,
            'gpu_utilization': self.gpu_utilization.copy(),
            'allocation_efficiency': self._calculate_allocation_efficiency()
        }
        
        return stats
        
    def _calculate_allocation_efficiency(self) -> float:
        """Calculate how efficiently resources are being used"""
        if not self.allocations:
            return 1.0
            
        # Calculate ratio of allocated to total resources
        total_cpu_allocated = sum(
            len(alloc.cpu_cores) for alloc in self.allocations.values()
        )
        
        cpu_efficiency = total_cpu_allocated / self.total_resources['cpu_threads']
        
        # GPU efficiency
        gpu_efficiency = 0.0
        if self.total_resources['gpu_count'] > 0:
            total_gpu_memory_allocated = sum(
                sum(alloc.gpu_memory_mb.values())
                for alloc in self.allocations.values()
            )
            total_gpu_memory = sum(self.gpu_memory_pools.values())
            
            if total_gpu_memory > 0:
                gpu_efficiency = total_gpu_memory_allocated / total_gpu_memory
                
        # Average efficiency
        return (cpu_efficiency + gpu_efficiency) / 2
        
    def optimize_gpu_memory_pools(self):
        """Optimize GPU memory pool sizes based on usage patterns"""
        if not self.allocation_history:
            return
            
        # Analyze recent GPU memory usage
        recent_allocations = self.allocation_history[-100:]
        gpu_memory_usage = defaultdict(list)
        
        for alloc in recent_allocations:
            gpu_memory_usage['total'].append(alloc.get('gpu_memory_mb', 0))
            
        if gpu_memory_usage['total']:
            avg_usage = np.mean(gpu_memory_usage['total'])
            max_usage = np.max(gpu_memory_usage['total'])
            
            # Adjust pool sizes
            for gpu_id in self.gpu_memory_pools:
                current_pool = self.gpu_memory_pools[gpu_id]
                
                # If consistently using less than pool, reduce it
                if max_usage < current_pool * 0.6:
                    new_pool = int(max_usage * 1.5)
                    self.gpu_memory_pools[gpu_id] = max(new_pool, int(current_pool * 0.7))
                    logger.info(f"Reduced GPU {gpu_id} memory pool to {self.gpu_memory_pools[gpu_id]}MB")
                    
    def cleanup(self):
        """Clean up resource optimizer"""
        self.monitoring_enabled = False
        if self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5.0)