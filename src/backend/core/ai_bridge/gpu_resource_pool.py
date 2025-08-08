"""
GPU Resource Pool Management System for Auriel AI
Implements GPU resource pooling, allocation optimization, memory management, and performance monitoring

Phase 15.4.4: GPU Resource Pooling and Optimization
- Create GPU resource pool management and allocation
- Implement GPU utilization optimization and sharing
- Design GPU memory management and optimization
- Build GPU performance monitoring and optimization
"""

import asyncio
import json
import logging
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Callable
import subprocess
import psutil

# GPU monitoring imports (with fallbacks)
try:
    import pynvml
    NVML_AVAILABLE = True
    try:
        pynvml.nvmlInit()
    except:
        NVML_AVAILABLE = False
except ImportError:
    NVML_AVAILABLE = False


class GPUDeviceType(Enum):
    """GPU device types"""
    NVIDIA = "nvidia"
    AMD = "amd"
    INTEL = "intel"
    APPLE_SILICON = "apple_silicon"
    VIRTUAL = "virtual"


class GPUResourceState(Enum):
    """GPU resource allocation states"""
    AVAILABLE = "available"
    ALLOCATED = "allocated"
    RESERVED = "reserved"
    MAINTENANCE = "maintenance"
    OVERLOADED = "overloaded"
    OFFLINE = "offline"


class GPUWorkloadType(Enum):
    """AI workload types for GPU optimization"""
    INFERENCE = "inference"
    TRAINING = "training"
    VIDEO_PROCESSING = "video_processing"
    PATTERN_RECOGNITION = "pattern_recognition"
    CONTENT_MODERATION = "content_moderation"
    BATCH_PROCESSING = "batch_processing"
    REAL_TIME = "real_time"
    MIXED = "mixed"


@dataclass
class GPUDevice:
    """GPU device information"""
    device_id: str
    device_type: GPUDeviceType
    name: str
    memory_total: int  # MB
    memory_available: int  # MB
    compute_capability: str
    power_limit: int  # Watts
    temperature: float  # Celsius
    utilization: float  # Percentage
    state: GPUResourceState
    last_updated: datetime
    performance_score: float
    cost_per_hour: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['device_type'] = self.device_type.value
        data['state'] = self.state.value
        data['last_updated'] = self.last_updated.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'GPUDevice':
        """Create from dictionary"""
        data['device_type'] = GPUDeviceType(data['device_type'])
        data['state'] = GPUResourceState(data['state'])
        data['last_updated'] = datetime.fromisoformat(data['last_updated'])
        return cls(**data)


@dataclass
class GPUAllocation:
    """GPU resource allocation"""
    allocation_id: str
    device_id: str
    workload_type: GPUWorkloadType
    memory_allocated: int  # MB
    allocated_at: datetime
    expires_at: Optional[datetime]
    priority: int  # 1-10, higher is more important
    client_id: str
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['workload_type'] = self.workload_type.value
        data['allocated_at'] = self.allocated_at.isoformat()
        data['expires_at'] = self.expires_at.isoformat() if self.expires_at else None
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'GPUAllocation':
        """Create from dictionary"""
        data['workload_type'] = GPUWorkloadType(data['workload_type'])
        data['allocated_at'] = datetime.fromisoformat(data['allocated_at'])
        if data['expires_at']:
            data['expires_at'] = datetime.fromisoformat(data['expires_at'])
        return cls(**data)


@dataclass
class GPUOptimizationRecommendation:
    """GPU optimization recommendation"""
    recommendation_id: str
    device_id: str
    recommendation_type: str
    title: str
    description: str
    impact_score: float  # 0-10
    effort_required: str  # "low", "medium", "high"
    estimated_savings: Dict[str, float]  # cost, memory, performance improvements
    implementation_steps: List[str]
    created_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        return data


class GPUResourcePool:
    """GPU Resource Pool Management System"""
    
    def __init__(self, db_path: str = "gpu_resource_pool.db"):
        self.db_path = db_path
        self.devices: Dict[str, GPUDevice] = {}
        self.allocations: Dict[str, GPUAllocation] = {}
        self.lock = threading.RLock()
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.monitoring_active = False
        self.optimization_active = False
        
        # Configuration
        self.config = {
            'monitoring_interval': 30,  # seconds
            'optimization_interval': 300,  # seconds
            'memory_reservation_buffer': 512,  # MB
            'max_allocation_duration': 3600,  # seconds
            'overload_threshold': 0.9,  # 90% utilization
            'temperature_limit': 85.0,  # Celsius
            'auto_cleanup_expired': True,
            'performance_weight': {
                'utilization': 0.3,
                'memory_efficiency': 0.25,
                'temperature': 0.2,
                'power_efficiency': 0.15,
                'reliability': 0.1
            }
        }
        
        self._init_database()
        self._discover_gpus()
        self._start_monitoring()
        
        self.logger = logging.getLogger(__name__)
    
    def _init_database(self):
        """Initialize SQLite database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS gpu_devices (
                    device_id TEXT PRIMARY KEY,
                    device_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                
                CREATE TABLE IF NOT EXISTS gpu_allocations (
                    allocation_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    allocation_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (device_id) REFERENCES gpu_devices (device_id)
                );
                
                CREATE TABLE IF NOT EXISTS gpu_metrics (
                    device_id TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    utilization REAL,
                    memory_used REAL,
                    memory_total REAL,
                    temperature REAL,
                    power_draw REAL,
                    performance_score REAL,
                    PRIMARY KEY (device_id, timestamp)
                );
                
                CREATE TABLE IF NOT EXISTS gpu_recommendations (
                    recommendation_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    recommendation_data TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                
                CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON gpu_metrics(timestamp);
                CREATE INDEX IF NOT EXISTS idx_allocations_device ON gpu_allocations(device_id);
                CREATE INDEX IF NOT EXISTS idx_recommendations_device ON gpu_recommendations(device_id);
            """)
    
    def _discover_gpus(self):
        """Discover available GPU devices"""
        discovered_devices = []
        
        # NVIDIA GPUs via NVML
        if NVML_AVAILABLE:
            try:
                device_count = pynvml.nvmlDeviceGetCount()
                for i in range(device_count):
                    handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                    
                    # Get device info
                    name = pynvml.nvmlDeviceGetName(handle).decode('utf-8')
                    memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                    temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                    util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                    
                    # Get compute capability
                    try:
                        major, minor = pynvml.nvmlDeviceGetCudaComputeCapability(handle)
                        compute_capability = f"{major}.{minor}"
                    except:
                        compute_capability = "unknown"
                    
                    # Get power limit
                    try:
                        power_limit = pynvml.nvmlDeviceGetPowerManagementLimitConstraints(handle)[1] // 1000
                    except:
                        power_limit = 300  # default
                    
                    device = GPUDevice(
                        device_id=f"nvidia-{i}",
                        device_type=GPUDeviceType.NVIDIA,
                        name=name,
                        memory_total=memory_info.total // (1024 * 1024),
                        memory_available=(memory_info.total - memory_info.used) // (1024 * 1024),
                        compute_capability=compute_capability,
                        power_limit=power_limit,
                        temperature=temp,
                        utilization=util.gpu,
                        state=GPUResourceState.AVAILABLE,
                        last_updated=datetime.now(),
                        performance_score=self._calculate_performance_score(util.gpu, temp, memory_info),
                        cost_per_hour=self._estimate_cost_per_hour(name, power_limit)
                    )
                    discovered_devices.append(device)
                    
            except Exception as e:
                self.logger.warning(f"NVML GPU discovery failed: {e}")
        
        # AMD GPUs (basic detection)
        try:
            result = subprocess.run(['rocm-smi', '--showallinfo'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                # Parse rocm-smi output (simplified)
                lines = result.stdout.split('\n')
                device_count = 0
                for line in lines:
                    if 'GPU[' in line and 'Name' in line:
                        device_count += 1
                        name = line.split('Name:')[-1].strip() if 'Name:' in line else f"AMD GPU {device_count}"
                        
                        device = GPUDevice(
                            device_id=f"amd-{device_count-1}",
                            device_type=GPUDeviceType.AMD,
                            name=name,
                            memory_total=8192,  # Default estimate
                            memory_available=6144,  # Default estimate
                            compute_capability="unknown",
                            power_limit=250,
                            temperature=50.0,
                            utilization=0.0,
                            state=GPUResourceState.AVAILABLE,
                            last_updated=datetime.now(),
                            performance_score=7.0,
                            cost_per_hour=0.15
                        )
                        discovered_devices.append(device)
        except:
            pass
        
        # Intel GPUs (basic detection)
        try:
            result = subprocess.run(['intel_gpu_top', '-l'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                device = GPUDevice(
                    device_id="intel-0",
                    device_type=GPUDeviceType.INTEL,
                    name="Intel Integrated GPU",
                    memory_total=2048,  # Shared system memory
                    memory_available=1536,
                    compute_capability="unknown",
                    power_limit=50,
                    temperature=45.0,
                    utilization=0.0,
                    state=GPUResourceState.AVAILABLE,
                    last_updated=datetime.now(),
                    performance_score=5.0,
                    cost_per_hour=0.05
                )
                discovered_devices.append(device)
        except:
            pass
        
        # Apple Silicon (detect if on macOS)
        import platform
        if platform.system() == "Darwin" and platform.machine() in ["arm64", "aarch64"]:
            device = GPUDevice(
                device_id="apple-0",
                device_type=GPUDeviceType.APPLE_SILICON,
                name="Apple Silicon GPU",
                memory_total=8192,  # Unified memory
                memory_available=6144,
                compute_capability="apple_silicon",
                power_limit=20,
                temperature=40.0,
                utilization=0.0,
                state=GPUResourceState.AVAILABLE,
                last_updated=datetime.now(),
                performance_score=8.0,
                cost_per_hour=0.08
            )
            discovered_devices.append(device)
        
        # If no GPUs found, create virtual GPU for testing
        if not discovered_devices:
            device = GPUDevice(
                device_id="virtual-0",
                device_type=GPUDeviceType.VIRTUAL,
                name="Virtual GPU (CPU Fallback)",
                memory_total=4096,
                memory_available=3072,
                compute_capability="virtual",
                power_limit=100,
                temperature=35.0,
                utilization=0.0,
                state=GPUResourceState.AVAILABLE,
                last_updated=datetime.now(),
                performance_score=3.0,
                cost_per_hour=0.10
            )
            discovered_devices.append(device)
        
        # Store discovered devices
        for device in discovered_devices:
            self.devices[device.device_id] = device
            self._store_device(device)
        
        self.logger.info(f"Discovered {len(discovered_devices)} GPU devices")
    
    def _calculate_performance_score(self, utilization: float, temperature: float, 
                                   memory_info: Any) -> float:
        """Calculate GPU performance score (0-10)"""
        # Base score
        score = 10.0
        
        # Utilization penalty (too high or too low is bad)
        if utilization > 90:
            score -= (utilization - 90) * 0.1
        elif utilization < 10:
            score -= (10 - utilization) * 0.05
        
        # Temperature penalty
        if temperature > 80:
            score -= (temperature - 80) * 0.1
        
        # Memory efficiency
        if hasattr(memory_info, 'used') and hasattr(memory_info, 'total'):
            memory_usage = memory_info.used / memory_info.total
            if memory_usage > 0.9:
                score -= (memory_usage - 0.9) * 10
        
        return max(0.0, min(10.0, score))
    
    def _estimate_cost_per_hour(self, gpu_name: str, power_limit: int) -> float:
        """Estimate GPU cost per hour based on name and power"""
        # Simple cost estimation based on GPU tier
        gpu_name_lower = gpu_name.lower()
        
        if any(tier in gpu_name_lower for tier in ['4090', 'a100', 'h100']):
            return 0.50  # High-end
        elif any(tier in gpu_name_lower for tier in ['3080', '3090', 'a40', 'v100']):
            return 0.30  # Mid-high
        elif any(tier in gpu_name_lower for tier in ['2080', '3070', 't4']):
            return 0.20  # Mid
        elif any(tier in gpu_name_lower for tier in ['1080', '2070', 'gtx']):
            return 0.15  # Entry
        else:
            # Base on power consumption
            return max(0.05, power_limit * 0.0008)  # $0.0008 per watt-hour
    
    def _store_device(self, device: GPUDevice):
        """Store device in database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO gpu_devices (device_id, device_data, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            """, (device.device_id, json.dumps(device.to_dict())))
    
    def _store_allocation(self, allocation: GPUAllocation):
        """Store allocation in database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO gpu_allocations (allocation_id, device_id, allocation_data)
                VALUES (?, ?, ?)
            """, (allocation.allocation_id, allocation.device_id, json.dumps(allocation.to_dict())))
    
    def _store_metrics(self, device_id: str, metrics: Dict[str, float]):
        """Store device metrics"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO gpu_metrics 
                (device_id, timestamp, utilization, memory_used, memory_total, 
                 temperature, power_draw, performance_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                device_id, datetime.now().isoformat(),
                metrics.get('utilization', 0),
                metrics.get('memory_used', 0),
                metrics.get('memory_total', 0),
                metrics.get('temperature', 0),
                metrics.get('power_draw', 0),
                metrics.get('performance_score', 0)
            ))
    
    def _start_monitoring(self):
        """Start background monitoring"""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.executor.submit(self._monitoring_loop)
            self.executor.submit(self._optimization_loop)
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        while self.monitoring_active:
            try:
                self._update_device_metrics()
                self._cleanup_expired_allocations()
                time.sleep(self.config['monitoring_interval'])
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                time.sleep(60)  # Wait before retrying
    
    def _optimization_loop(self):
        """Background optimization loop"""
        while self.optimization_active:
            try:
                self._generate_optimization_recommendations()
                self._auto_optimize_allocations()
                time.sleep(self.config['optimization_interval'])
            except Exception as e:
                self.logger.error(f"Optimization loop error: {e}")
                time.sleep(300)  # Wait before retrying
    
    def _update_device_metrics(self):
        """Update device metrics"""
        for device_id, device in self.devices.items():
            try:
                if device.device_type == GPUDeviceType.NVIDIA and NVML_AVAILABLE:
                    # Update NVIDIA GPU metrics
                    device_index = int(device_id.split('-')[1])
                    handle = pynvml.nvmlDeviceGetHandleByIndex(device_index)
                    
                    memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                    temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                    util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                    
                    try:
                        power = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # Convert to watts
                    except:
                        power = 0.0
                    
                    # Update device
                    device.memory_available = (memory_info.total - memory_info.used) // (1024 * 1024)
                    device.temperature = temp
                    device.utilization = util.gpu
                    device.performance_score = self._calculate_performance_score(util.gpu, temp, memory_info)
                    device.last_updated = datetime.now()
                    
                    # Update state based on metrics
                    if util.gpu > self.config['overload_threshold'] * 100:
                        device.state = GPUResourceState.OVERLOADED
                    elif temp > self.config['temperature_limit']:
                        device.state = GPUResourceState.MAINTENANCE
                    elif device.memory_available < self.config['memory_reservation_buffer']:
                        device.state = GPUResourceState.OVERLOADED
                    else:
                        device.state = GPUResourceState.AVAILABLE
                    
                    # Store metrics
                    metrics = {
                        'utilization': util.gpu,
                        'memory_used': memory_info.used // (1024 * 1024),
                        'memory_total': memory_info.total // (1024 * 1024),
                        'temperature': temp,
                        'power_draw': power,
                        'performance_score': device.performance_score
                    }
                    self._store_metrics(device_id, metrics)
                    self._store_device(device)
                
                else:
                    # For other GPU types, simulate or use basic monitoring
                    device.last_updated = datetime.now()
                    
                    # Basic CPU/memory monitoring as proxy
                    cpu_percent = psutil.cpu_percent(interval=1)
                    memory = psutil.virtual_memory()
                    
                    device.utilization = min(cpu_percent, 100)
                    device.temperature = 40 + (cpu_percent * 0.3)  # Simulate temp
                    device.performance_score = max(1.0, 10.0 - (cpu_percent * 0.05))
                    
                    metrics = {
                        'utilization': device.utilization,
                        'memory_used': device.memory_total - device.memory_available,
                        'memory_total': device.memory_total,
                        'temperature': device.temperature,
                        'power_draw': device.power_limit * (device.utilization / 100),
                        'performance_score': device.performance_score
                    }
                    self._store_metrics(device_id, metrics)
                    
            except Exception as e:
                self.logger.error(f"Failed to update metrics for {device_id}: {e}")
    
    def _cleanup_expired_allocations(self):
        """Clean up expired allocations"""
        if not self.config['auto_cleanup_expired']:
            return
        
        current_time = datetime.now()
        expired_allocations = []
        
        with self.lock:
            for allocation_id, allocation in self.allocations.items():
                if allocation.expires_at and allocation.expires_at < current_time:
                    expired_allocations.append(allocation_id)
        
        for allocation_id in expired_allocations:
            self.release_gpu(allocation_id)
    
    def allocate_gpu(self, workload_type: GPUWorkloadType, memory_required: int,
                    duration_seconds: Optional[int] = None, priority: int = 5,
                    client_id: str = "default", metadata: Dict[str, Any] = None) -> Optional[GPUAllocation]:
        """Allocate GPU resources"""
        with self.lock:
            # Find best available GPU
            best_device = self._find_best_gpu_for_workload(workload_type, memory_required)
            
            if not best_device:
                self.logger.warning(f"No suitable GPU found for workload {workload_type}")
                return None
            
            # Create allocation
            allocation_id = f"alloc_{int(time.time())}_{client_id}"
            expires_at = None
            if duration_seconds:
                expires_at = datetime.now() + timedelta(seconds=duration_seconds)
            elif self.config['max_allocation_duration']:
                expires_at = datetime.now() + timedelta(seconds=self.config['max_allocation_duration'])
            
            allocation = GPUAllocation(
                allocation_id=allocation_id,
                device_id=best_device.device_id,
                workload_type=workload_type,
                memory_allocated=memory_required,
                allocated_at=datetime.now(),
                expires_at=expires_at,
                priority=priority,
                client_id=client_id,
                metadata=metadata or {}
            )
            
            # Update device state
            best_device.memory_available -= memory_required
            if best_device.memory_available < self.config['memory_reservation_buffer']:
                best_device.state = GPUResourceState.ALLOCATED
            
            # Store allocation
            self.allocations[allocation_id] = allocation
            self._store_allocation(allocation)
            self._store_device(best_device)
            
            self.logger.info(f"Allocated GPU {best_device.device_id} for {workload_type}: {allocation_id}")
            return allocation
    
    def release_gpu(self, allocation_id: str) -> bool:
        """Release GPU allocation"""
        with self.lock:
            if allocation_id not in self.allocations:
                return False
            
            allocation = self.allocations[allocation_id]
            device = self.devices.get(allocation.device_id)
            
            if device:
                # Return memory to available pool
                device.memory_available += allocation.memory_allocated
                device.memory_available = min(device.memory_available, device.memory_total)
                
                # Update device state
                if device.state == GPUResourceState.ALLOCATED:
                    device.state = GPUResourceState.AVAILABLE
                
                self._store_device(device)
            
            # Remove allocation
            del self.allocations[allocation_id]
            
            # Remove from database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM gpu_allocations WHERE allocation_id = ?", (allocation_id,))
            
            self.logger.info(f"Released GPU allocation: {allocation_id}")
            return True
    
    def _find_best_gpu_for_workload(self, workload_type: GPUWorkloadType, 
                                   memory_required: int) -> Optional[GPUDevice]:
        """Find the best GPU for a specific workload"""
        available_devices = [
            device for device in self.devices.values()
            if device.state in [GPUResourceState.AVAILABLE, GPUResourceState.ALLOCATED]
            and device.memory_available >= memory_required + self.config['memory_reservation_buffer']
        ]
        
        if not available_devices:
            return None
        
        # Score devices based on workload requirements
        scored_devices = []
        for device in available_devices:
            score = self._calculate_workload_suitability_score(device, workload_type, memory_required)
            scored_devices.append((score, device))
        
        # Return best device
        scored_devices.sort(key=lambda x: x[0], reverse=True)
        return scored_devices[0][1]
    
    def _calculate_workload_suitability_score(self, device: GPUDevice, 
                                            workload_type: GPUWorkloadType, 
                                            memory_required: int) -> float:
        """Calculate suitability score for device-workload combination"""
        score = 0.0
        
        # Base performance score
        score += device.performance_score * 0.3
        
        # Memory efficiency
        memory_efficiency = (device.memory_available - memory_required) / device.memory_total
        score += memory_efficiency * 0.25
        
        # Utilization preference (moderate utilization is best)
        utilization_score = 1.0 - abs(device.utilization - 50) / 50
        score += utilization_score * 0.2
        
        # Temperature consideration
        temp_score = max(0, 1.0 - (device.temperature - 40) / 40)
        score += temp_score * 0.15
        
        # Workload-specific preferences
        workload_bonus = 0.0
        if workload_type == GPUWorkloadType.INFERENCE:
            # Prefer lower latency, moderate memory
            if device.device_type == GPUDeviceType.NVIDIA:
                workload_bonus += 0.2
        elif workload_type == GPUWorkloadType.TRAINING:
            # Prefer high memory, high performance
            if device.memory_total > 8192:
                workload_bonus += 0.3
        elif workload_type == GPUWorkloadType.VIDEO_PROCESSING:
            # Prefer NVIDIA for video encoding
            if device.device_type == GPUDeviceType.NVIDIA:
                workload_bonus += 0.25
        elif workload_type == GPUWorkloadType.REAL_TIME:
            # Prefer low latency, available devices
            if device.utilization < 30:
                workload_bonus += 0.2
        
        score += workload_bonus * 0.1
        
        return score
    
    def _generate_optimization_recommendations(self):
        """Generate GPU optimization recommendations"""
        recommendations = []
        
        for device_id, device in self.devices.items():
            # Underutilization recommendation
            if device.utilization < 20 and device.state == GPUResourceState.AVAILABLE:
                recommendations.append(GPUOptimizationRecommendation(
                    recommendation_id=f"underutil_{device_id}_{int(time.time())}",
                    device_id=device_id,
                    recommendation_type="underutilization",
                    title="GPU Underutilization Detected",
                    description=f"GPU {device.name} is underutilized ({device.utilization:.1f}%). Consider consolidating workloads or powering down.",
                    impact_score=6.0,
                    effort_required="low",
                    estimated_savings={"cost": device.cost_per_hour * 0.8, "power": device.power_limit * 0.7},
                    implementation_steps=[
                        "Analyze current workload distribution",
                        "Consider workload consolidation",
                        "Evaluate power management options"
                    ],
                    created_at=datetime.now()
                ))
            
            # Overutilization recommendation
            if device.utilization > 85:
                recommendations.append(GPUOptimizationRecommendation(
                    recommendation_id=f"overutil_{device_id}_{int(time.time())}",
                    device_id=device_id,
                    recommendation_type="overutilization",
                    title="GPU Overutilization Detected",
                    description=f"GPU {device.name} is overutilized ({device.utilization:.1f}%). Consider load balancing or adding resources.",
                    impact_score=8.0,
                    effort_required="medium",
                    estimated_savings={"performance": 0.3, "reliability": 0.4},
                    implementation_steps=[
                        "Implement load balancing",
                        "Consider scaling out to additional GPUs",
                        "Optimize workload scheduling"
                    ],
                    created_at=datetime.now()
                ))
            
            # Temperature recommendation
            if device.temperature > 75:
                recommendations.append(GPUOptimizationRecommendation(
                    recommendation_id=f"temp_{device_id}_{int(time.time())}",
                    device_id=device_id,
                    recommendation_type="temperature",
                    title="High GPU Temperature",
                    description=f"GPU {device.name} temperature is high ({device.temperature:.1f}°C). Consider cooling optimization.",
                    impact_score=7.0,
                    effort_required="medium",
                    estimated_savings={"reliability": 0.2, "lifespan": 0.15},
                    implementation_steps=[
                        "Check cooling system",
                        "Reduce power limit if necessary",
                        "Improve case ventilation"
                    ],
                    created_at=datetime.now()
                ))
            
            # Memory optimization recommendation
            memory_usage = (device.memory_total - device.memory_available) / device.memory_total
            if memory_usage > 0.8:
                recommendations.append(GPUOptimizationRecommendation(
                    recommendation_id=f"memory_{device_id}_{int(time.time())}",
                    device_id=device_id,
                    recommendation_type="memory",
                    title="High GPU Memory Usage",
                    description=f"GPU {device.name} memory usage is high ({memory_usage:.1%}). Consider memory optimization.",
                    impact_score=6.5,
                    effort_required="low",
                    estimated_savings={"performance": 0.2, "memory_efficiency": 0.3},
                    implementation_steps=[
                        "Review memory allocation patterns",
                        "Implement memory pooling",
                        "Consider model quantization"
                    ],
                    created_at=datetime.now()
                ))
        
        # Store recommendations
        for recommendation in recommendations:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO gpu_recommendations (recommendation_id, device_id, recommendation_data)
                    VALUES (?, ?, ?)
                """, (recommendation.recommendation_id, recommendation.device_id, 
                     json.dumps(recommendation.to_dict())))
    
    def _auto_optimize_allocations(self):
        """Automatically optimize GPU allocations"""
        with self.lock:
            # Rebalance allocations if needed
            overloaded_devices = [
                device for device in self.devices.values()
                if device.state == GPUResourceState.OVERLOADED
            ]
            
            underutilized_devices = [
                device for device in self.devices.values()
                if device.utilization < 30 and device.state == GPUResourceState.AVAILABLE
            ]
            
            if overloaded_devices and underutilized_devices:
                self._rebalance_allocations(overloaded_devices, underutilized_devices)
    
    def _rebalance_allocations(self, overloaded_devices: List[GPUDevice], 
                              underutilized_devices: List[GPUDevice]):
        """Rebalance allocations between devices"""
        # Find moveable allocations (low priority, not time-critical)
        moveable_allocations = []
        
        for allocation in self.allocations.values():
            if (allocation.priority <= 5 and 
                allocation.device_id in [d.device_id for d in overloaded_devices] and
                allocation.workload_type not in [GPUWorkloadType.REAL_TIME]):
                moveable_allocations.append(allocation)
        
        # Move allocations to underutilized devices
        for allocation in moveable_allocations[:len(underutilized_devices)]:
            target_device = underutilized_devices[0]
            
            if target_device.memory_available >= allocation.memory_allocated:
                # Move allocation
                old_device = self.devices[allocation.device_id]
                
                # Update old device
                old_device.memory_available += allocation.memory_allocated
                if old_device.state == GPUResourceState.OVERLOADED:
                    old_device.state = GPUResourceState.AVAILABLE
                
                # Update new device
                target_device.memory_available -= allocation.memory_allocated
                
                # Update allocation
                allocation.device_id = target_device.device_id
                allocation.metadata['rebalanced'] = True
                allocation.metadata['rebalanced_at'] = datetime.now().isoformat()
                
                # Store updates
                self._store_device(old_device)
                self._store_device(target_device)
                self._store_allocation(allocation)
                
                self.logger.info(f"Rebalanced allocation {allocation.allocation_id} to {target_device.device_id}")
                underutilized_devices.remove(target_device)
                
                if not underutilized_devices:
                    break
    
    def get_pool_status(self) -> Dict[str, Any]:
        """Get comprehensive pool status"""
        total_devices = len(self.devices)
        available_devices = sum(1 for d in self.devices.values() 
                               if d.state == GPUResourceState.AVAILABLE)
        total_memory = sum(d.memory_total for d in self.devices.values())
        available_memory = sum(d.memory_available for d in self.devices.values())
        active_allocations = len(self.allocations)
        
        # Calculate average metrics
        avg_utilization = sum(d.utilization for d in self.devices.values()) / total_devices if total_devices > 0 else 0
        avg_temperature = sum(d.temperature or 0 for d in self.devices.values()) / total_devices if total_devices > 0 else 0
        avg_performance = sum(d.performance_score for d in self.devices.values()) / total_devices if total_devices > 0 else 0
        
        # Calculate costs
        total_cost_per_hour = sum(d.cost_per_hour for d in self.devices.values())
        estimated_monthly_cost = total_cost_per_hour * 24 * 30
        
        return {
            'pool_summary': {
                'total_devices': total_devices,
                'available_devices': available_devices,
                'active_allocations': active_allocations,
                'total_memory_mb': total_memory,
                'available_memory_mb': available_memory,
                'memory_utilization': (total_memory - available_memory) / total_memory if total_memory > 0 else 0
            },
            'performance_metrics': {
                'average_utilization': avg_utilization,
                'average_temperature': avg_temperature,
                'average_performance_score': avg_performance,
                'pool_health_score': min(10.0, avg_performance * (available_devices / total_devices if total_devices > 0 else 0))
            },
            'cost_metrics': {
                'total_cost_per_hour': total_cost_per_hour,
                'estimated_monthly_cost': estimated_monthly_cost,
                'cost_per_gb_hour': total_cost_per_hour / (total_memory / 1024) if total_memory > 0 else 0
            },
            'device_breakdown': {
                device.device_type.value: {
                    'count': sum(1 for d in self.devices.values() if d.device_type == device.device_type),
                    'total_memory': sum(d.memory_total for d in self.devices.values() if d.device_type == device.device_type),
                    'avg_utilization': sum(d.utilization for d in self.devices.values() if d.device_type == device.device_type) / 
                                    max(1, sum(1 for d in self.devices.values() if d.device_type == device.device_type))
                }
                for device in self.devices.values()
            }
        }
    
    def get_optimization_recommendations(self, limit: int = 10) -> List[GPUOptimizationRecommendation]:
        """Get optimization recommendations"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT recommendation_data FROM gpu_recommendations 
                WHERE status = 'pending'
                ORDER BY created_at DESC 
                LIMIT ?
            """, (limit,))
            
            recommendations = []
            for row in cursor.fetchall():
                data = json.loads(row[0])
                recommendation = GPUOptimizationRecommendation(**data)
                recommendations.append(recommendation)
            
            return recommendations
    
    def get_device_metrics_history(self, device_id: str, hours: int = 24) -> List[Dict[str, Any]]:
        """Get device metrics history"""
        since_time = datetime.now() - timedelta(hours=hours)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT * FROM gpu_metrics 
                WHERE device_id = ? AND timestamp > ?
                ORDER BY timestamp ASC
            """, (device_id, since_time.isoformat()))
            
            columns = [description[0] for description in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    def get_allocation_history(self, hours: int = 24) -> List[GPUAllocation]:
        """Get allocation history"""
        since_time = datetime.now() - timedelta(hours=hours)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT allocation_data FROM gpu_allocations 
                WHERE created_at > ?
                ORDER BY created_at DESC
            """, (since_time.isoformat(),))
            
            allocations = []
            for row in cursor.fetchall():
                data = json.loads(row[0])
                allocation = GPUAllocation.from_dict(data)
                allocations.append(allocation)
            
            return allocations
    
    def generate_pool_report(self) -> Dict[str, Any]:
        """Generate comprehensive pool report"""
        status = self.get_pool_status()
        recommendations = self.get_optimization_recommendations()
        
        # Calculate efficiency metrics
        efficiency_metrics = {
            'resource_efficiency': status['pool_summary']['memory_utilization'],
            'cost_efficiency': 10.0 - (status['cost_metrics']['cost_per_gb_hour'] * 10),
            'performance_efficiency': status['performance_metrics']['average_performance_score'],
            'availability_score': (status['pool_summary']['available_devices'] / 
                                 max(1, status['pool_summary']['total_devices'])) * 10
        }
        
        overall_efficiency = sum(efficiency_metrics.values()) / len(efficiency_metrics)
        
        # Generate insights
        insights = []
        
        if status['performance_metrics']['average_utilization'] < 30:
            insights.append("Pool utilization is low - consider consolidating workloads")
        
        if status['performance_metrics']['average_temperature'] > 70:
            insights.append("Average temperature is high - review cooling strategies")
        
        if len(recommendations) > 5:
            insights.append("Multiple optimization opportunities identified")
        
        if status['pool_summary']['memory_utilization'] > 0.8:
            insights.append("Memory utilization is high - consider adding capacity")
        
        return {
            'timestamp': datetime.now().isoformat(),
            'pool_status': status,
            'efficiency_metrics': efficiency_metrics,
            'overall_efficiency_score': overall_efficiency,
            'recommendations_count': len(recommendations),
            'top_recommendations': recommendations[:3],
            'insights': insights,
            'health_status': 'healthy' if overall_efficiency > 7 else 'needs_attention' if overall_efficiency > 4 else 'critical'
        }
    
    def shutdown(self):
        """Shutdown the GPU resource pool"""
        self.monitoring_active = False
        self.optimization_active = False
        self.executor.shutdown(wait=True)
        
        # Release all allocations
        for allocation_id in list(self.allocations.keys()):
            self.release_gpu(allocation_id)
        
        self.logger.info("GPU Resource Pool shutdown complete")


# Example usage and testing
if __name__ == "__main__":
    # Initialize GPU resource pool
    pool = GPUResourcePool()
    
    try:
        # Test allocation
        allocation = pool.allocate_gpu(
            workload_type=GPUWorkloadType.INFERENCE,
            memory_required=2048,  # 2GB
            duration_seconds=300,  # 5 minutes
            client_id="test_client"
        )
        
        if allocation:
            print(f"Allocated GPU: {allocation.device_id}")
            
            # Wait a bit
            time.sleep(5)
            
            # Get pool status
            status = pool.get_pool_status()
            print(f"Pool status: {json.dumps(status, indent=2)}")
            
            # Release allocation
            pool.release_gpu(allocation.allocation_id)
            print("Released allocation")
        
        # Generate report
        report = pool.generate_pool_report()
        print(f"Pool report: {json.dumps(report, indent=2)}")
        
    finally:
        pool.shutdown()