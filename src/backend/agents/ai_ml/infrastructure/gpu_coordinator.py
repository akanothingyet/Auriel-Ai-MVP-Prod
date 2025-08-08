#!/usr/bin/env python3

"""
Auriel AI - Multi-GPU Coordination System
Enterprise Cloud Infrastructure (Checkpoint 8.3)

Advanced GPU resource management for A100/V100/T4 GPUs with intelligent
allocation, load balancing, and performance optimization.
"""

import asyncio
import logging
import json
import threading
import time
import subprocess
import psutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, asdict
from enum import Enum
import torch
import nvidia_ml_py as nvml
from concurrent.futures import ThreadPoolExecutor, as_completed
import queue
import uuid

class GPUType(Enum):
    """Supported GPU types"""
    A100 = "A100"
    V100 = "V100" 
    T4 = "T4"
    RTX_4090 = "RTX_4090"
    RTX_3090 = "RTX_3090"
    UNKNOWN = "UNKNOWN"

class TaskPriority(Enum):
    """Task priority levels"""
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4

@dataclass
class GPUInfo:
    """GPU device information"""
    device_id: int
    name: str
    gpu_type: GPUType
    memory_total: int  # MB
    memory_free: int   # MB
    memory_used: int   # MB
    utilization: float # Percentage
    temperature: float # Celsius
    power_usage: float # Watts
    power_limit: float # Watts
    compute_capability: Tuple[int, int]
    multiprocessor_count: int
    is_available: bool
    current_tasks: List[str]
    last_updated: datetime

@dataclass
class GPUTask:
    """GPU computation task"""
    task_id: str
    task_type: str
    priority: TaskPriority
    estimated_duration: float  # seconds
    memory_requirement: int    # MB
    compute_requirement: float # relative scale 0-1
    preferred_gpu_types: List[GPUType]
    callback: Optional[callable] = None
    metadata: Dict[str, Any] = None
    created_at: datetime = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.metadata is None:
            self.metadata = {}

@dataclass
class AllocationStrategy:
    """GPU allocation strategy configuration"""
    strategy_type: str
    load_balance_threshold: float = 0.8
    memory_buffer_mb: int = 1024
    temperature_limit: float = 80.0
    power_efficiency_weight: float = 0.3
    utilization_weight: float = 0.4
    memory_weight: float = 0.3
    allow_task_preemption: bool = False
    max_tasks_per_gpu: int = 4

class MultiGPUCoordinator:
    """
    Advanced Multi-GPU coordination system for Auriel AI.
    
    Features:
    - Intelligent GPU allocation based on task requirements
    - Dynamic load balancing across GPU types
    - Memory and thermal management
    - Task queuing and prioritization
    - Performance monitoring and optimization
    - Fault tolerance and recovery
    """
    
    def __init__(self, allocation_strategy: Optional[AllocationStrategy] = None):
        self.logger = self._setup_logging()
        
        # Initialize NVIDIA ML
        try:
            nvml.nvmlInit()
            self.nvml_available = True
        except Exception as e:
            self.logger.warning(f"NVIDIA ML not available: {e}")
            self.nvml_available = False
        
        # GPU management
        self.gpus: Dict[int, GPUInfo] = {}
        self.task_queue = queue.PriorityQueue()
        self.running_tasks: Dict[str, GPUTask] = {}
        self.completed_tasks: Dict[str, GPUTask] = {}
        self.failed_tasks: Dict[str, GPUTask] = {}
        
        # Configuration
        self.allocation_strategy = allocation_strategy or AllocationStrategy(
            strategy_type="intelligent"
        )
        
        # Threading
        self.monitoring_active = False
        self.scheduling_active = False
        self.monitor_thread: Optional[threading.Thread] = None
        self.scheduler_thread: Optional[threading.Thread] = None
        self.executor = ThreadPoolExecutor(max_workers=16)
        
        # Performance tracking
        self.performance_history: List[Dict[str, Any]] = []
        self.allocation_history: List[Dict[str, Any]] = []
        
        # AI service task templates
        self.task_templates = {
            "clip_selection": {
                "memory_requirement": 4096,  # 4GB
                "compute_requirement": 0.8,
                "preferred_gpu_types": [GPUType.A100, GPUType.V100],
                "estimated_duration": 30.0
            },
            "audio_analysis": {
                "memory_requirement": 2048,  # 2GB
                "compute_requirement": 0.5,
                "preferred_gpu_types": [GPUType.T4, GPUType.V100],
                "estimated_duration": 15.0
            },
            "scene_detection": {
                "memory_requirement": 6144,  # 6GB
                "compute_requirement": 0.9,
                "preferred_gpu_types": [GPUType.A100, GPUType.V100],
                "estimated_duration": 45.0
            },
            "transcription": {
                "memory_requirement": 1024,  # 1GB
                "compute_requirement": 0.3,
                "preferred_gpu_types": [GPUType.T4],
                "estimated_duration": 20.0
            },
            "thumbnail_generation": {
                "memory_requirement": 3072,  # 3GB
                "compute_requirement": 0.7,
                "preferred_gpu_types": [GPUType.V100, GPUType.A100],
                "estimated_duration": 10.0
            }
        }
        
        self.logger.info("Multi-GPU Coordinator initialized")

    def _setup_logging(self) -> logging.Logger:
        """Setup comprehensive logging"""
        logger = logging.getLogger(f"auriel.gpu.coordinator")
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    def initialize(self) -> bool:
        """Initialize GPU coordinator and discover devices"""
        try:
            # Discover GPUs
            self._discover_gpus()
            
            # Start monitoring
            self.start_monitoring()
            
            # Start scheduler
            self.start_scheduler()
            
            self.logger.info(f"GPU Coordinator initialized with {len(self.gpus)} GPUs")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize GPU coordinator: {e}")
            return False

    def _discover_gpus(self):
        """Discover and initialize GPU devices"""
        self.gpus.clear()
        
        # Check PyTorch CUDA availability
        if not torch.cuda.is_available():
            self.logger.warning("CUDA not available - GPU coordination limited")
            return
        
        device_count = torch.cuda.device_count()
        self.logger.info(f"Found {device_count} CUDA devices")
        
        for device_id in range(device_count):
            try:
                gpu_info = self._get_gpu_info(device_id)
                self.gpus[device_id] = gpu_info
                self.logger.info(f"GPU {device_id}: {gpu_info.name} ({gpu_info.gpu_type.value})")
                
            except Exception as e:
                self.logger.error(f"Failed to initialize GPU {device_id}: {e}")

    def _get_gpu_info(self, device_id: int) -> GPUInfo:
        """Get comprehensive GPU information"""
        # Basic PyTorch info
        props = torch.cuda.get_device_properties(device_id)
        
        # Default values
        memory_free = 0
        memory_used = 0
        utilization = 0.0
        temperature = 0.0
        power_usage = 0.0
        power_limit = 0.0
        
        # Try to get NVML info if available
        if self.nvml_available:
            try:
                handle = nvml.nvmlDeviceGetHandleByIndex(device_id)
                
                # Memory info
                mem_info = nvml.nvmlDeviceGetMemoryInfo(handle)
                memory_free = mem_info.free // (1024 * 1024)  # Convert to MB
                memory_used = mem_info.used // (1024 * 1024)
                
                # Utilization
                util = nvml.nvmlDeviceGetUtilizationRates(handle)
                utilization = util.gpu
                
                # Temperature
                try:
                    temperature = nvml.nvmlDeviceGetTemperature(handle, nvml.NVML_TEMPERATURE_GPU)
                except:
                    pass
                
                # Power
                try:
                    power_usage = nvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # Convert to watts
                    power_limit = nvml.nvmlDeviceGetPowerManagementLimitConstraints(handle)[1] / 1000.0
                except:
                    pass
                    
            except Exception as e:
                self.logger.warning(f"Failed to get NVML info for GPU {device_id}: {e}")
        
        # Determine GPU type from name
        gpu_type = self._classify_gpu_type(props.name)
        
        # Calculate total memory
        memory_total = props.total_memory // (1024 * 1024)  # Convert to MB
        if memory_free == 0:  # Fallback if NVML not available
            memory_free = memory_total - memory_used
        
        return GPUInfo(
            device_id=device_id,
            name=props.name,
            gpu_type=gpu_type,
            memory_total=memory_total,
            memory_free=memory_free,
            memory_used=memory_used,
            utilization=utilization,
            temperature=temperature,
            power_usage=power_usage,
            power_limit=power_limit,
            compute_capability=props.major_cc_minor_cc,
            multiprocessor_count=props.multi_processor_count,
            is_available=True,
            current_tasks=[],
            last_updated=datetime.now()
        )

    def _classify_gpu_type(self, gpu_name: str) -> GPUType:
        """Classify GPU type based on name"""
        name_lower = gpu_name.lower()
        
        if "a100" in name_lower:
            return GPUType.A100
        elif "v100" in name_lower:
            return GPUType.V100
        elif "t4" in name_lower:
            return GPUType.T4
        elif "rtx 4090" in name_lower or "rtx4090" in name_lower:
            return GPUType.RTX_4090
        elif "rtx 3090" in name_lower or "rtx3090" in name_lower:
            return GPUType.RTX_3090
        else:
            return GPUType.UNKNOWN

    def submit_task(self, task_type: str, priority: TaskPriority = TaskPriority.NORMAL,
                   custom_config: Optional[Dict[str, Any]] = None,
                   callback: Optional[callable] = None) -> str:
        """Submit a task for GPU processing"""
        
        # Generate task ID
        task_id = str(uuid.uuid4())
        
        # Get task configuration
        if task_type in self.task_templates:
            config = self.task_templates[task_type].copy()
        else:
            # Default configuration
            config = {
                "memory_requirement": 2048,
                "compute_requirement": 0.5,
                "preferred_gpu_types": [GPUType.T4, GPUType.V100],
                "estimated_duration": 30.0
            }
        
        # Apply custom configuration
        if custom_config:
            config.update(custom_config)
        
        # Create task
        task = GPUTask(
            task_id=task_id,
            task_type=task_type,
            priority=priority,
            estimated_duration=config["estimated_duration"],
            memory_requirement=config["memory_requirement"],
            compute_requirement=config["compute_requirement"],
            preferred_gpu_types=config["preferred_gpu_types"],
            callback=callback,
            metadata=config.get("metadata", {})
        )
        
        # Add to queue with priority
        self.task_queue.put((priority.value, task))
        
        self.logger.info(f"Submitted task {task_id} ({task_type}) with priority {priority.name}")
        return task_id

    def start_monitoring(self):
        """Start GPU monitoring thread"""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitor_thread = threading.Thread(target=self._monitor_gpus)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
            self.logger.info("GPU monitoring started")

    def start_scheduler(self):
        """Start task scheduling thread"""
        if not self.scheduling_active:
            self.scheduling_active = True
            self.scheduler_thread = threading.Thread(target=self._schedule_tasks)
            self.scheduler_thread.daemon = True
            self.scheduler_thread.start()
            self.logger.info("Task scheduler started")

    def _monitor_gpus(self):
        """Continuous GPU monitoring loop"""
        while self.monitoring_active:
            try:
                for device_id in self.gpus:
                    updated_info = self._get_gpu_info(device_id)
                    self.gpus[device_id] = updated_info
                
                # Record performance history
                self._record_performance_snapshot()
                
                # Check for thermal/power issues
                self._check_gpu_health()
                
                time.sleep(10)  # Monitor every 10 seconds
                
            except Exception as e:
                self.logger.error(f"GPU monitoring error: {e}")
                time.sleep(30)

    def _schedule_tasks(self):
        """Task scheduling and allocation loop"""
        while self.scheduling_active:
            try:
                if not self.task_queue.empty():
                    # Get next task
                    priority, task = self.task_queue.get()
                    
                    # Find best GPU for task
                    best_gpu = self._find_best_gpu(task)
                    
                    if best_gpu is not None:
                        # Allocate task to GPU
                        self._allocate_task(task, best_gpu)
                    else:
                        # No available GPU, put task back in queue
                        self.task_queue.put((priority, task))
                        time.sleep(5)  # Wait before retrying
                
                time.sleep(1)  # Check queue every second
                
            except Exception as e:
                self.logger.error(f"Task scheduling error: {e}")
                time.sleep(10)

    def _find_best_gpu(self, task: GPUTask) -> Optional[int]:
        """Find the best GPU for a given task"""
        available_gpus = []
        
        for gpu_id, gpu_info in self.gpus.items():
            if not gpu_info.is_available:
                continue
                
            # Check memory requirement
            required_memory = task.memory_requirement + self.allocation_strategy.memory_buffer_mb
            if gpu_info.memory_free < required_memory:
                continue
            
            # Check temperature limit
            if gpu_info.temperature > self.allocation_strategy.temperature_limit:
                continue
                
            # Check max tasks per GPU
            if len(gpu_info.current_tasks) >= self.allocation_strategy.max_tasks_per_gpu:
                continue
                
            # Check utilization threshold
            if gpu_info.utilization > (self.allocation_strategy.load_balance_threshold * 100):
                continue
            
            available_gpus.append(gpu_id)
        
        if not available_gpus:
            return None
        
        # Score available GPUs
        best_gpu = None
        best_score = -1
        
        for gpu_id in available_gpus:
            score = self._calculate_gpu_score(gpu_id, task)
            if score > best_score:
                best_score = score
                best_gpu = gpu_id
        
        return best_gpu

    def _calculate_gpu_score(self, gpu_id: int, task: GPUTask) -> float:
        """Calculate a score for GPU allocation"""
        gpu_info = self.gpus[gpu_id]
        strategy = self.allocation_strategy
        
        # Base score
        score = 0.0
        
        # Prefer GPU types in task preferences
        if gpu_info.gpu_type in task.preferred_gpu_types:
            type_index = task.preferred_gpu_types.index(gpu_info.gpu_type)
            score += (len(task.preferred_gpu_types) - type_index) * 10
        
        # Memory availability score (more free memory = better)
        memory_ratio = gpu_info.memory_free / gpu_info.memory_total
        score += memory_ratio * strategy.memory_weight * 10
        
        # Utilization score (lower utilization = better)
        utilization_score = (100 - gpu_info.utilization) / 100
        score += utilization_score * strategy.utilization_weight * 10
        
        # Power efficiency score
        if gpu_info.power_limit > 0:
            power_ratio = gpu_info.power_usage / gpu_info.power_limit
            power_efficiency = 1.0 - power_ratio
            score += power_efficiency * strategy.power_efficiency_weight * 10
        
        # Current task load penalty
        task_penalty = len(gpu_info.current_tasks) * 2
        score -= task_penalty
        
        return score

    def _allocate_task(self, task: GPUTask, gpu_id: int):
        """Allocate a task to a specific GPU"""
        try:
            # Update GPU info
            self.gpus[gpu_id].current_tasks.append(task.task_id)
            
            # Add to running tasks
            task.started_at = datetime.now()
            self.running_tasks[task.task_id] = task
            
            # Execute task asynchronously
            future = self.executor.submit(self._execute_task, task, gpu_id)
            
            # Record allocation
            self._record_allocation(task, gpu_id)
            
            self.logger.info(f"Allocated task {task.task_id} to GPU {gpu_id}")
            
        except Exception as e:
            self.logger.error(f"Failed to allocate task {task.task_id}: {e}")
            self._handle_task_failure(task, str(e))

    def _execute_task(self, task: GPUTask, gpu_id: int):
        """Execute a task on a specific GPU"""
        try:
            # Set CUDA device
            torch.cuda.set_device(gpu_id)
            
            # Simulate task execution (replace with actual AI processing)
            start_time = time.time()
            
            # Example: Mock different task types
            if task.task_type == "clip_selection":
                self._mock_clip_selection(gpu_id)
            elif task.task_type == "audio_analysis":
                self._mock_audio_analysis(gpu_id)
            elif task.task_type == "scene_detection":
                self._mock_scene_detection(gpu_id)
            elif task.task_type == "transcription":
                self._mock_transcription(gpu_id)
            elif task.task_type == "thumbnail_generation":
                self._mock_thumbnail_generation(gpu_id)
            else:
                # Generic task simulation
                time.sleep(task.estimated_duration)
            
            execution_time = time.time() - start_time
            
            # Mark task as completed
            task.completed_at = datetime.now()
            self.completed_tasks[task.task_id] = task
            
            # Remove from running tasks and GPU
            if task.task_id in self.running_tasks:
                del self.running_tasks[task.task_id]
            
            if task.task_id in self.gpus[gpu_id].current_tasks:
                self.gpus[gpu_id].current_tasks.remove(task.task_id)
            
            # Execute callback if provided
            if task.callback:
                task.callback(task.task_id, True, None)
            
            self.logger.info(f"Completed task {task.task_id} in {execution_time:.2f}s")
            
        except Exception as e:
            self.logger.error(f"Task execution failed {task.task_id}: {e}")
            self._handle_task_failure(task, str(e))

    def _mock_clip_selection(self, gpu_id: int):
        """Mock clip selection processing"""
        # Simulate GPU-intensive video analysis
        time.sleep(25)  # Base processing time
        
        # Simulate GPU memory usage
        if torch.cuda.is_available():
            dummy_tensor = torch.randn(1024, 1024, 16, device=f'cuda:{gpu_id}')
            time.sleep(5)
            del dummy_tensor
            torch.cuda.empty_cache()

    def _mock_audio_analysis(self, gpu_id: int):
        """Mock audio analysis processing"""
        time.sleep(12)
        
        if torch.cuda.is_available():
            dummy_tensor = torch.randn(512, 512, 8, device=f'cuda:{gpu_id}')
            time.sleep(3)
            del dummy_tensor
            torch.cuda.empty_cache()

    def _mock_scene_detection(self, gpu_id: int):
        """Mock scene detection processing"""
        time.sleep(40)
        
        if torch.cuda.is_available():
            dummy_tensor = torch.randn(2048, 2048, 8, device=f'cuda:{gpu_id}')
            time.sleep(5)
            del dummy_tensor
            torch.cuda.empty_cache()

    def _mock_transcription(self, gpu_id: int):
        """Mock transcription processing"""
        time.sleep(18)
        
        if torch.cuda.is_available():
            dummy_tensor = torch.randn(256, 256, 4, device=f'cuda:{gpu_id}')
            time.sleep(2)
            del dummy_tensor
            torch.cuda.empty_cache()

    def _mock_thumbnail_generation(self, gpu_id: int):
        """Mock thumbnail generation processing"""
        time.sleep(8)
        
        if torch.cuda.is_available():
            dummy_tensor = torch.randn(1024, 1024, 4, device=f'cuda:{gpu_id}')
            time.sleep(2)
            del dummy_tensor
            torch.cuda.empty_cache()

    def _handle_task_failure(self, task: GPUTask, error_message: str):
        """Handle task execution failure"""
        task.completed_at = datetime.now()
        task.metadata["error"] = error_message
        self.failed_tasks[task.task_id] = task
        
        # Remove from running tasks and GPU
        if task.task_id in self.running_tasks:
            del self.running_tasks[task.task_id]
        
        # Find and remove from GPU
        for gpu_info in self.gpus.values():
            if task.task_id in gpu_info.current_tasks:
                gpu_info.current_tasks.remove(task.task_id)
                break
        
        # Execute callback with error
        if task.callback:
            task.callback(task.task_id, False, error_message)

    def _record_performance_snapshot(self):
        """Record performance metrics snapshot"""
        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "gpus": {},
            "queue_size": self.task_queue.qsize(),
            "running_tasks": len(self.running_tasks),
            "completed_tasks": len(self.completed_tasks),
            "failed_tasks": len(self.failed_tasks)
        }
        
        for gpu_id, gpu_info in self.gpus.items():
            snapshot["gpus"][gpu_id] = {
                "utilization": gpu_info.utilization,
                "memory_used_percent": (gpu_info.memory_used / gpu_info.memory_total) * 100,
                "temperature": gpu_info.temperature,
                "power_usage": gpu_info.power_usage,
                "active_tasks": len(gpu_info.current_tasks)
            }
        
        # Keep only last 1000 snapshots
        self.performance_history.append(snapshot)
        if len(self.performance_history) > 1000:
            self.performance_history = self.performance_history[-1000:]

    def _record_allocation(self, task: GPUTask, gpu_id: int):
        """Record task allocation for analysis"""
        allocation = {
            "timestamp": datetime.now().isoformat(),
            "task_id": task.task_id,
            "task_type": task.task_type,
            "gpu_id": gpu_id,
            "gpu_type": self.gpus[gpu_id].gpu_type.value,
            "memory_requirement": task.memory_requirement,
            "priority": task.priority.name
        }
        
        self.allocation_history.append(allocation)
        if len(self.allocation_history) > 10000:
            self.allocation_history = self.allocation_history[-10000:]

    def _check_gpu_health(self):
        """Check GPU health and trigger alerts"""
        for gpu_id, gpu_info in self.gpus.items():
            # Temperature check
            if gpu_info.temperature > 85:
                self.logger.error(f"GPU {gpu_id} overheating: {gpu_info.temperature}°C")
                
            # Memory check
            memory_usage = (gpu_info.memory_used / gpu_info.memory_total) * 100
            if memory_usage > 90:
                self.logger.warning(f"GPU {gpu_id} high memory usage: {memory_usage:.1f}%")
                
            # Power check
            if gpu_info.power_limit > 0 and gpu_info.power_usage > gpu_info.power_limit * 0.95:
                self.logger.warning(f"GPU {gpu_id} near power limit: {gpu_info.power_usage}W")

    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        return {
            "gpus": {
                gpu_id: asdict(gpu_info) 
                for gpu_id, gpu_info in self.gpus.items()
            },
            "tasks": {
                "queued": self.task_queue.qsize(),
                "running": len(self.running_tasks),
                "completed": len(self.completed_tasks),
                "failed": len(self.failed_tasks)
            },
            "performance": self.performance_history[-1] if self.performance_history else None,
            "allocation_strategy": asdict(self.allocation_strategy),
            "timestamp": datetime.now().isoformat()
        }

    def get_gpu_utilization(self) -> Dict[int, float]:
        """Get current GPU utilization percentages"""
        return {
            gpu_id: gpu_info.utilization 
            for gpu_id, gpu_info in self.gpus.items()
        }

    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific task"""
        if task_id in self.running_tasks:
            task = self.running_tasks[task_id]
            return {"status": "running", "task": asdict(task)}
        elif task_id in self.completed_tasks:
            task = self.completed_tasks[task_id]
            return {"status": "completed", "task": asdict(task)}
        elif task_id in self.failed_tasks:
            task = self.failed_tasks[task_id]
            return {"status": "failed", "task": asdict(task)}
        else:
            return None

    def stop_monitoring(self):
        """Stop GPU monitoring"""
        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=10)

    def stop_scheduler(self):
        """Stop task scheduler"""
        self.scheduling_active = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=10)

    def shutdown(self):
        """Shutdown GPU coordinator"""
        self.stop_monitoring()
        self.stop_scheduler()
        self.executor.shutdown(wait=True)
        
        if self.nvml_available:
            try:
                nvml.nvmlShutdown()
            except:
                pass
                
        self.logger.info("GPU Coordinator shut down")

# Example usage and testing
async def main():
    """Example usage of Multi-GPU Coordinator"""
    coordinator = MultiGPUCoordinator()
    
    # Initialize
    if not coordinator.initialize():
        print("Failed to initialize GPU coordinator")
        return
    
    print("\nGPU Status:")
    status = coordinator.get_status()
    print(json.dumps(status, indent=2, default=str))
    
    # Submit some test tasks
    print("\nSubmitting test tasks...")
    
    tasks = []
    for i in range(5):
        task_type = ["clip_selection", "audio_analysis", "scene_detection", "transcription", "thumbnail_generation"][i % 5]
        task_id = coordinator.submit_task(task_type, TaskPriority.NORMAL)
        tasks.append(task_id)
    
    # Wait and check progress
    for _ in range(10):
        time.sleep(10)
        print(f"\nRunning tasks: {len(coordinator.running_tasks)}")
        print(f"Completed tasks: {len(coordinator.completed_tasks)}")
        print(f"Queue size: {coordinator.task_queue.qsize()}")
        
        utilization = coordinator.get_gpu_utilization()
        print(f"GPU utilization: {utilization}")
    
    # Shutdown
    coordinator.shutdown()

if __name__ == "__main__":
    asyncio.run(main())