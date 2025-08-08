"""
AI Operations Resource Utilization Monitoring - Checkpoint 15.2.3
================================================================

Implements comprehensive resource monitoring for AI operations including CPU, memory, 
GPU, network usage with optimization recommendations, resource allocation automation,
and cost tracking with optimization insights.
"""

import asyncio
import logging
import time
import statistics
import json
import threading
from typing import Dict, Any, Optional, List, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from collections import deque, defaultdict
import psutil
import subprocess
import platform
import os

logger = logging.getLogger(__name__)


class ResourceType(Enum):
    """Types of system resources being monitored."""
    CPU = "cpu"
    MEMORY = "memory"
    GPU = "gpu"
    NETWORK = "network"
    DISK = "disk"
    PROCESS = "process"


class AIOperationType(Enum):
    """Types of AI operations being monitored."""
    VIRAL_PREDICTION = "viral_prediction"
    PATTERN_RECOGNITION = "pattern_recognition"
    CONTENT_MODERATION = "content_moderation"
    VIDEO_PROCESSING = "video_processing"
    ML_INFERENCE = "ml_inference"
    BATCH_PROCESSING = "batch_processing"
    MODEL_LOADING = "model_loading"
    FEATURE_EXTRACTION = "feature_extraction"


class OptimizationLevel(Enum):
    """Resource optimization levels."""
    BASIC = "basic"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    AGGRESSIVE = "aggressive"


@dataclass
class ResourceMetric:
    """Resource utilization metric."""
    timestamp: datetime
    resource_type: ResourceType
    operation_type: AIOperationType
    utilization_percent: float
    absolute_value: float
    unit: str
    process_id: Optional[int] = None
    edge_function: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ResourceThreshold:
    """Resource utilization thresholds."""
    resource_type: ResourceType
    warning_threshold: float
    critical_threshold: float
    max_threshold: float
    optimization_threshold: float
    unit: str


@dataclass
class ResourceOptimizationRecommendation:
    """Resource optimization recommendation."""
    resource_type: ResourceType
    operation_type: AIOperationType
    current_usage: float
    recommended_allocation: float
    potential_savings: float
    confidence: float
    actions: List[str]
    priority: str  # low, medium, high, critical
    estimated_impact: str


@dataclass
class GPUMetrics:
    """GPU-specific metrics."""
    gpu_id: int
    name: str
    utilization_percent: float
    memory_used_mb: float
    memory_total_mb: float
    memory_percent: float
    temperature_c: Optional[float] = None
    power_draw_w: Optional[float] = None
    processes: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class SystemResourceSnapshot:
    """Complete system resource snapshot."""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_io_mbps: float
    gpu_metrics: List[GPUMetrics] = field(default_factory=list)
    active_processes: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    ai_operations: Dict[str, float] = field(default_factory=dict)


class GPUMonitor:
    """GPU monitoring using nvidia-ml-py or system commands."""
    
    def __init__(self):
        self.nvidia_available = self._check_nvidia_availability()
        self.gpus_detected = self._detect_gpus()
    
    def _check_nvidia_availability(self) -> bool:
        """Check if NVIDIA GPU monitoring is available."""
        try:
            result = subprocess.run(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader,nounits'], 
                                  capture_output=True, text=True, timeout=5)
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def _detect_gpus(self) -> List[Dict[str, Any]]:
        """Detect available GPUs."""
        if not self.nvidia_available:
            return []
        
        try:
            result = subprocess.run([
                'nvidia-smi', '--query-gpu=index,name,memory.total', 
                '--format=csv,noheader,nounits'
            ], capture_output=True, text=True, timeout=5)
            
            if result.returncode != 0:
                return []
            
            gpus = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    parts = line.split(', ')
                    if len(parts) >= 3:
                        gpus.append({
                            'id': int(parts[0]),
                            'name': parts[1].strip(),
                            'memory_total_mb': float(parts[2])
                        })
            
            return gpus
        except Exception as e:
            logger.warning(f"Failed to detect GPUs: {e}")
            return []
    
    def get_gpu_metrics(self) -> List[GPUMetrics]:
        """Get current GPU metrics."""
        if not self.nvidia_available or not self.gpus_detected:
            return []
        
        try:
            # Query multiple GPU metrics at once
            result = subprocess.run([
                'nvidia-smi', 
                '--query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw',
                '--format=csv,noheader,nounits'
            ], capture_output=True, text=True, timeout=10)
            
            if result.returncode != 0:
                return []
            
            gpu_metrics = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    parts = [p.strip() for p in line.split(', ')]
                    if len(parts) >= 5:
                        try:
                            gpu_id = int(parts[0])
                            name = parts[1]
                            utilization = float(parts[2]) if parts[2] != '[Not Supported]' else 0.0
                            memory_used = float(parts[3]) if parts[3] != '[Not Supported]' else 0.0
                            memory_total = float(parts[4]) if parts[4] != '[Not Supported]' else 0.0
                            temperature = float(parts[5]) if len(parts) > 5 and parts[5] != '[Not Supported]' else None
                            power_draw = float(parts[6]) if len(parts) > 6 and parts[6] != '[Not Supported]' else None
                            
                            memory_percent = (memory_used / memory_total * 100) if memory_total > 0 else 0.0
                            
                            # Get GPU processes
                            processes = self._get_gpu_processes(gpu_id)
                            
                            gpu_metrics.append(GPUMetrics(
                                gpu_id=gpu_id,
                                name=name,
                                utilization_percent=utilization,
                                memory_used_mb=memory_used,
                                memory_total_mb=memory_total,
                                memory_percent=memory_percent,
                                temperature_c=temperature,
                                power_draw_w=power_draw,
                                processes=processes
                            ))
                        
                        except (ValueError, IndexError) as e:
                            logger.warning(f"Failed to parse GPU metrics for line '{line}': {e}")
                            continue
            
            return gpu_metrics
        
        except Exception as e:
            logger.warning(f"Failed to get GPU metrics: {e}")
            return []
    
    def _get_gpu_processes(self, gpu_id: int) -> List[Dict[str, Any]]:
        """Get processes running on specific GPU."""
        try:
            result = subprocess.run([
                'nvidia-smi', '--query-compute-apps=pid,process_name,used_memory',
                '--format=csv,noheader,nounits', f'--id={gpu_id}'
            ], capture_output=True, text=True, timeout=5)
            
            if result.returncode != 0:
                return []
            
            processes = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    parts = [p.strip() for p in line.split(', ')]
                    if len(parts) >= 3:
                        try:
                            processes.append({
                                'pid': int(parts[0]),
                                'name': parts[1],
                                'memory_mb': float(parts[2])
                            })
                        except ValueError:
                            continue
            
            return processes
        
        except Exception as e:
            logger.warning(f"Failed to get GPU processes for GPU {gpu_id}: {e}")
            return []


class ProcessMonitor:
    """Monitor AI-related processes and their resource usage."""
    
    def __init__(self):
        self.ai_process_keywords = [
            'python', 'deno', 'node', 'supabase', 'edge-runtime',
            'pytorch', 'tensorflow', 'cuda', 'ml', 'ai'
        ]
        self.tracked_processes: Dict[int, Dict[str, Any]] = {}
    
    def get_ai_processes(self) -> Dict[str, Dict[str, Any]]:
        """Get all AI-related processes and their resource usage."""
        ai_processes = {}
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info', 'cmdline']):
                try:
                    proc_info = proc.info
                    name = proc_info['name'].lower()
                    cmdline = ' '.join(proc_info['cmdline'] or []).lower()
                    
                    # Check if this is an AI-related process
                    is_ai_process = any(keyword in name or keyword in cmdline 
                                      for keyword in self.ai_process_keywords)
                    
                    if is_ai_process:
                        memory_info = proc_info['memory_info']
                        memory_mb = memory_info.rss / 1024 / 1024 if memory_info else 0
                        
                        ai_processes[str(proc_info['pid'])] = {
                            'pid': proc_info['pid'],
                            'name': proc_info['name'],
                            'cpu_percent': proc_info['cpu_percent'] or 0.0,
                            'memory_mb': memory_mb,
                            'cmdline': ' '.join(proc_info['cmdline'] or [])[:100],
                            'timestamp': datetime.now().isoformat()
                        }
                
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
        
        except Exception as e:
            logger.warning(f"Failed to get AI processes: {e}")
        
        return ai_processes
    
    def get_edge_function_processes(self) -> Dict[str, Dict[str, Any]]:
        """Get Edge Function processes specifically."""
        edge_processes = {}
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info', 'cmdline']):
                try:
                    proc_info = proc.info
                    cmdline = ' '.join(proc_info['cmdline'] or []).lower()
                    
                    # Look for Edge Function indicators
                    if 'edge-runtime' in cmdline or 'supabase/functions' in cmdline or 'deno' in cmdline:
                        memory_info = proc_info['memory_info']
                        memory_mb = memory_info.rss / 1024 / 1024 if memory_info else 0
                        
                        # Try to identify which Edge Function
                        edge_function = "unknown"
                        for func_name in ['predict-viral-score', 'recognize-patterns', 'moderate-content', 
                                        'process-video', 'ml-inference', 'batch-process']:
                            if func_name in cmdline:
                                edge_function = func_name
                                break
                        
                        edge_processes[f"{edge_function}_{proc_info['pid']}"] = {
                            'pid': proc_info['pid'],
                            'name': proc_info['name'],
                            'edge_function': edge_function,
                            'cpu_percent': proc_info['cpu_percent'] or 0.0,
                            'memory_mb': memory_mb,
                            'timestamp': datetime.now().isoformat()
                        }
                
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
        
        except Exception as e:
            logger.warning(f"Failed to get Edge Function processes: {e}")
        
        return edge_processes


class ResourceOptimizer:
    """AI resource optimization engine."""
    
    def __init__(self):
        self.optimization_history: deque[ResourceOptimizationRecommendation] = deque(maxlen=1000)
        self.baseline_metrics: Dict[str, float] = {}
        self.optimization_rules = self._initialize_optimization_rules()
    
    def analyze_resource_usage(self, 
                             snapshot: SystemResourceSnapshot,
                             historical_data: List[SystemResourceSnapshot]) -> List[ResourceOptimizationRecommendation]:
        """Analyze resource usage and generate optimization recommendations."""
        recommendations = []
        
        # CPU optimization
        cpu_recommendations = self._analyze_cpu_usage(snapshot, historical_data)
        recommendations.extend(cpu_recommendations)
        
        # Memory optimization
        memory_recommendations = self._analyze_memory_usage(snapshot, historical_data)
        recommendations.extend(memory_recommendations)
        
        # GPU optimization
        gpu_recommendations = self._analyze_gpu_usage(snapshot, historical_data)
        recommendations.extend(gpu_recommendations)
        
        # Cross-resource optimization
        cross_recommendations = self._analyze_cross_resource_patterns(snapshot, historical_data)
        recommendations.extend(cross_recommendations)
        
        return sorted(recommendations, key=lambda x: self._get_priority_score(x.priority), reverse=True)
    
    def _analyze_cpu_usage(self, 
                          snapshot: SystemResourceSnapshot,
                          historical_data: List[SystemResourceSnapshot]) -> List[ResourceOptimizationRecommendation]:
        """Analyze CPU usage patterns."""
        recommendations = []
        current_cpu = snapshot.cpu_percent
        
        # Get CPU trend over time
        if len(historical_data) >= 10:
            cpu_values = [s.cpu_percent for s in historical_data[-10:]]
            cpu_trend = statistics.mean(cpu_values[-5:]) - statistics.mean(cpu_values[:5])
            cpu_volatility = statistics.stdev(cpu_values) if len(cpu_values) > 1 else 0
        else:
            cpu_trend = 0
            cpu_volatility = 0
        
        # High CPU usage
        if current_cpu > 80:
            actions = [
                "Scale up CPU resources or add more instances",
                "Optimize AI model inference pipelines",
                "Implement request queuing and load balancing",
                "Consider model quantization to reduce compute load"
            ]
            
            if cpu_trend > 5:  # Trending upward
                actions.append("CPU usage is trending upward - proactive scaling recommended")
            
            recommendations.append(ResourceOptimizationRecommendation(
                resource_type=ResourceType.CPU,
                operation_type=AIOperationType.ML_INFERENCE,
                current_usage=current_cpu,
                recommended_allocation=min(current_cpu * 1.5, 100),
                potential_savings=0,
                confidence=0.9 if cpu_trend > 5 else 0.7,
                actions=actions,
                priority="critical" if current_cpu > 90 else "high",
                estimated_impact="High performance improvement expected"
            ))
        
        # CPU underutilization
        elif current_cpu < 20 and len(historical_data) >= 5:
            avg_cpu = statistics.mean([s.cpu_percent for s in historical_data[-5:]])
            if avg_cpu < 30:
                recommendations.append(ResourceOptimizationRecommendation(
                    resource_type=ResourceType.CPU,
                    operation_type=AIOperationType.ML_INFERENCE,
                    current_usage=current_cpu,
                    recommended_allocation=current_cpu * 0.7,
                    potential_savings=25.0,  # Estimated cost savings percentage
                    confidence=0.8,
                    actions=[
                        "Consider downsizing CPU allocation",
                        "Consolidate AI workloads",
                        "Implement resource sharing between Edge Functions"
                    ],
                    priority="medium",
                    estimated_impact="Cost savings with minimal performance impact"
                ))
        
        return recommendations
    
    def _analyze_memory_usage(self,
                            snapshot: SystemResourceSnapshot,
                            historical_data: List[SystemResourceSnapshot]) -> List[ResourceOptimizationRecommendation]:
        """Analyze memory usage patterns."""
        recommendations = []
        current_memory = snapshot.memory_percent
        
        # Memory pressure
        if current_memory > 85:
            recommendations.append(ResourceOptimizationRecommendation(
                resource_type=ResourceType.MEMORY,
                operation_type=AIOperationType.MODEL_LOADING,
                current_usage=current_memory,
                recommended_allocation=current_memory * 1.3,
                potential_savings=0,
                confidence=0.95,
                actions=[
                    "Increase available memory",
                    "Implement model caching optimization",
                    "Use memory-mapped files for large models",
                    "Implement garbage collection optimization",
                    "Consider model quantization to reduce memory footprint"
                ],
                priority="critical" if current_memory > 95 else "high",
                estimated_impact="Prevent OOM errors and improve stability"
            ))
        
        # Memory fragmentation detection
        if len(historical_data) >= 10:
            memory_values = [s.memory_percent for s in historical_data[-10:]]
            memory_volatility = statistics.stdev(memory_values) if len(memory_values) > 1 else 0
            
            if memory_volatility > 15:  # High memory volatility
                recommendations.append(ResourceOptimizationRecommendation(
                    resource_type=ResourceType.MEMORY,
                    operation_type=AIOperationType.BATCH_PROCESSING,
                    current_usage=current_memory,
                    recommended_allocation=current_memory,
                    potential_savings=10.0,
                    confidence=0.7,
                    actions=[
                        "Implement memory pooling for AI operations",
                        "Optimize batch processing to reduce memory spikes",
                        "Use streaming processing for large datasets",
                        "Implement memory monitoring and alerts"
                    ],
                    priority="medium",
                    estimated_impact="Reduce memory fragmentation and improve efficiency"
                ))
        
        return recommendations
    
    def _analyze_gpu_usage(self,
                          snapshot: SystemResourceSnapshot,
                          historical_data: List[SystemResourceSnapshot]) -> List[ResourceOptimizationRecommendation]:
        """Analyze GPU usage patterns."""
        recommendations = []
        
        if not snapshot.gpu_metrics:
            return recommendations
        
        for gpu_metric in snapshot.gpu_metrics:
            gpu_utilization = gpu_metric.utilization_percent
            memory_utilization = gpu_metric.memory_percent
            
            # GPU underutilization
            if gpu_utilization < 30 and memory_utilization < 50:
                recommendations.append(ResourceOptimizationRecommendation(
                    resource_type=ResourceType.GPU,
                    operation_type=AIOperationType.ML_INFERENCE,
                    current_usage=gpu_utilization,
                    recommended_allocation=gpu_utilization,
                    potential_savings=40.0,  # High GPU cost savings potential
                    confidence=0.8,
                    actions=[
                        f"GPU {gpu_metric.gpu_id} is underutilized - consider sharing workloads",
                        "Implement GPU time-sharing between models",
                        "Batch multiple inference requests",
                        "Consider using smaller GPU instance or CPU inference"
                    ],
                    priority="medium",
                    estimated_impact="Significant cost savings on GPU resources"
                ))
            
            # GPU memory pressure
            elif memory_utilization > 85:
                recommendations.append(ResourceOptimizationRecommendation(
                    resource_type=ResourceType.GPU,
                    operation_type=AIOperationType.MODEL_LOADING,
                    current_usage=memory_utilization,
                    recommended_allocation=memory_utilization * 1.2,
                    potential_savings=0,
                    confidence=0.9,
                    actions=[
                        f"GPU {gpu_metric.gpu_id} memory pressure detected",
                        "Implement model quantization (FP16/INT8)",
                        "Use gradient checkpointing",
                        "Implement model partitioning across GPUs",
                        "Optimize batch sizes"
                    ],
                    priority="high",
                    estimated_impact="Prevent GPU OOM and improve throughput"
                ))
            
            # GPU temperature concerns
            if gpu_metric.temperature_c and gpu_metric.temperature_c > 80:
                recommendations.append(ResourceOptimizationRecommendation(
                    resource_type=ResourceType.GPU,
                    operation_type=AIOperationType.ML_INFERENCE,
                    current_usage=gpu_metric.temperature_c,
                    recommended_allocation=gpu_metric.temperature_c,
                    potential_savings=0,
                    confidence=0.9,
                    actions=[
                        f"GPU {gpu_metric.gpu_id} running hot at {gpu_metric.temperature_c}°C",
                        "Check cooling system",
                        "Reduce workload intensity",
                        "Implement thermal throttling protection"
                    ],
                    priority="high",
                    estimated_impact="Prevent hardware damage and performance degradation"
                ))
        
        return recommendations
    
    def _analyze_cross_resource_patterns(self,
                                       snapshot: SystemResourceSnapshot,
                                       historical_data: List[SystemResourceSnapshot]) -> List[ResourceOptimizationRecommendation]:
        """Analyze patterns across multiple resources."""
        recommendations = []
        
        # CPU-Memory imbalance
        cpu_ratio = snapshot.cpu_percent / 100
        memory_ratio = snapshot.memory_percent / 100
        
        if abs(cpu_ratio - memory_ratio) > 0.3:  # Significant imbalance
            if cpu_ratio > memory_ratio:
                # CPU bound
                recommendations.append(ResourceOptimizationRecommendation(
                    resource_type=ResourceType.CPU,
                    operation_type=AIOperationType.ML_INFERENCE,
                    current_usage=snapshot.cpu_percent,
                    recommended_allocation=snapshot.cpu_percent * 1.2,
                    potential_savings=0,
                    confidence=0.7,
                    actions=[
                        "System appears CPU-bound",
                        "Consider optimizing algorithms for better CPU efficiency",
                        "Implement parallel processing",
                        "Scale CPU resources to match memory capacity"
                    ],
                    priority="medium",
                    estimated_impact="Better resource balance and utilization"
                ))
            else:
                # Memory bound
                recommendations.append(ResourceOptimizationRecommendation(
                    resource_type=ResourceType.MEMORY,
                    operation_type=AIOperationType.MODEL_LOADING,
                    current_usage=snapshot.memory_percent,
                    recommended_allocation=snapshot.memory_percent * 1.1,
                    potential_savings=0,
                    confidence=0.7,
                    actions=[
                        "System appears memory-bound",
                        "Optimize memory usage patterns",
                        "Implement memory caching strategies",
                        "Scale memory to match CPU capacity"
                    ],
                    priority="medium",
                    estimated_impact="Better resource balance and utilization"
                ))
        
        return recommendations
    
    def _get_priority_score(self, priority: str) -> int:
        """Get numeric score for priority sorting."""
        priority_scores = {
            "critical": 4,
            "high": 3,
            "medium": 2,
            "low": 1
        }
        return priority_scores.get(priority, 0)
    
    def _initialize_optimization_rules(self) -> Dict[str, Any]:
        """Initialize optimization rules and thresholds."""
        return {
            "cpu_high_threshold": 80.0,
            "cpu_low_threshold": 20.0,
            "memory_high_threshold": 85.0,
            "memory_low_threshold": 30.0,
            "gpu_high_threshold": 90.0,
            "gpu_low_threshold": 30.0,
            "temperature_threshold": 80.0,
            "volatility_threshold": 15.0
        }


class AIResourceMonitor:
    """Comprehensive AI operations resource utilization monitoring system."""
    
    def __init__(self):
        self.gpu_monitor = GPUMonitor()
        self.process_monitor = ProcessMonitor()
        self.optimizer = ResourceOptimizer()
        
        self.monitoring_active = False
        self.monitor_task = None
        
        # Resource data storage
        self.resource_snapshots: deque[SystemResourceSnapshot] = deque(maxlen=2880)  # 48 hours at 1-minute intervals
        self.resource_metrics: Dict[str, deque[ResourceMetric]] = defaultdict(lambda: deque(maxlen=10000))
        
        # Thresholds and alerting
        self.resource_thresholds = self._initialize_thresholds()
        self.optimization_recommendations: List[ResourceOptimizationRecommendation] = []
        
        # Cost tracking
        self.cost_tracking_enabled = False
        self.hourly_costs: Dict[str, float] = {}
        
        logger.info("AI Resource Monitor initialized")
    
    async def start_monitoring(self, interval_seconds: int = 60):
        """Start resource monitoring."""
        self.monitoring_active = True
        
        async def monitor_loop():
            while self.monitoring_active:
                try:
                    await self._collect_resource_snapshot()
                    await self._analyze_and_optimize()
                    await asyncio.sleep(interval_seconds)
                except Exception as e:
                    logger.error(f"Error in resource monitoring cycle: {e}")
                    await asyncio.sleep(interval_seconds)
        
        self.monitor_task = asyncio.create_task(monitor_loop())
        logger.info("Started AI resource monitoring")
    
    def stop_monitoring(self):
        """Stop resource monitoring."""
        self.monitoring_active = False
        if self.monitor_task:
            self.monitor_task.cancel()
        logger.info("Stopped AI resource monitoring")
    
    async def _collect_resource_snapshot(self):
        """Collect a complete resource snapshot."""
        timestamp = datetime.now()
        
        # System-wide metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        network = psutil.net_io_counters()
        
        # Calculate network speed (simplified)
        network_mbps = 0.0  # Would need historical data for accurate calculation
        
        # GPU metrics
        gpu_metrics = self.gpu_monitor.get_gpu_metrics()
        
        # AI process metrics
        ai_processes = self.process_monitor.get_ai_processes()
        edge_processes = self.process_monitor.get_edge_function_processes()
        
        # Create snapshot
        snapshot = SystemResourceSnapshot(
            timestamp=timestamp,
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            disk_percent=(disk.used / disk.total) * 100,
            network_io_mbps=network_mbps,
            gpu_metrics=gpu_metrics,
            active_processes={**ai_processes, **edge_processes},
            ai_operations=self._calculate_ai_operation_metrics(ai_processes, edge_processes)
        )
        
        # Store snapshot
        self.resource_snapshots.append(snapshot)
        
        # Create individual resource metrics
        await self._create_resource_metrics(snapshot)
    
    def _calculate_ai_operation_metrics(self, 
                                      ai_processes: Dict[str, Dict[str, Any]],
                                      edge_processes: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
        """Calculate AI operation-specific resource usage."""
        operation_metrics = {}
        
        # Aggregate by operation type
        for process_info in edge_processes.values():
            edge_function = process_info.get('edge_function', 'unknown')
            cpu_usage = process_info.get('cpu_percent', 0)
            memory_mb = process_info.get('memory_mb', 0)
            
            if edge_function not in operation_metrics:
                operation_metrics[edge_function] = {
                    'cpu_total': 0,
                    'memory_total_mb': 0,
                    'process_count': 0
                }
            
            operation_metrics[edge_function]['cpu_total'] += cpu_usage
            operation_metrics[edge_function]['memory_total_mb'] += memory_mb
            operation_metrics[edge_function]['process_count'] += 1
        
        return operation_metrics
    
    async def _create_resource_metrics(self, snapshot: SystemResourceSnapshot):
        """Create individual resource metrics from snapshot."""
        timestamp = snapshot.timestamp
        
        # System metrics
        metrics = [
            ResourceMetric(timestamp, ResourceType.CPU, AIOperationType.ML_INFERENCE, 
                         snapshot.cpu_percent, snapshot.cpu_percent, "percent"),
            ResourceMetric(timestamp, ResourceType.MEMORY, AIOperationType.ML_INFERENCE,
                         snapshot.memory_percent, snapshot.memory_percent, "percent"),
            ResourceMetric(timestamp, ResourceType.DISK, AIOperationType.ML_INFERENCE,
                         snapshot.disk_percent, snapshot.disk_percent, "percent")
        ]
        
        # GPU metrics
        for gpu_metric in snapshot.gpu_metrics:
            metrics.extend([
                ResourceMetric(timestamp, ResourceType.GPU, AIOperationType.ML_INFERENCE,
                             gpu_metric.utilization_percent, gpu_metric.utilization_percent, "percent",
                             metadata={"gpu_id": gpu_metric.gpu_id, "gpu_name": gpu_metric.name}),
                ResourceMetric(timestamp, ResourceType.MEMORY, AIOperationType.MODEL_LOADING,
                             gpu_metric.memory_percent, gpu_metric.memory_used_mb, "MB",
                             metadata={"gpu_id": gpu_metric.gpu_id, "resource_subtype": "gpu_memory"})
            ])
        
        # Store metrics
        for metric in metrics:
            key = f"{metric.resource_type.value}:{metric.operation_type.value}"
            self.resource_metrics[key].append(metric)
    
    async def _analyze_and_optimize(self):
        """Analyze resource usage and generate optimization recommendations."""
        if len(self.resource_snapshots) < 5:
            return  # Need minimum data for analysis
        
        current_snapshot = self.resource_snapshots[-1]
        historical_snapshots = list(self.resource_snapshots)
        
        # Generate optimization recommendations
        recommendations = self.optimizer.analyze_resource_usage(current_snapshot, historical_snapshots)
        self.optimization_recommendations = recommendations
        
        # Log significant recommendations
        critical_recommendations = [r for r in recommendations if r.priority == "critical"]
        if critical_recommendations:
            logger.warning(f"Found {len(critical_recommendations)} critical resource optimization recommendations")
            for rec in critical_recommendations:
                logger.warning(f"CRITICAL: {rec.resource_type.value} - {rec.actions[0]}")
    
    def get_current_resource_usage(self) -> Optional[SystemResourceSnapshot]:
        """Get current resource usage snapshot."""
        return self.resource_snapshots[-1] if self.resource_snapshots else None
    
    def get_resource_trends(self, hours: int = 24) -> Dict[str, Any]:
        """Get resource usage trends over specified time period."""
        if not self.resource_snapshots:
            return {}
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_snapshots = [s for s in self.resource_snapshots if s.timestamp >= cutoff_time]
        
        if len(recent_snapshots) < 2:
            return {}
        
        # Calculate trends
        cpu_values = [s.cpu_percent for s in recent_snapshots]
        memory_values = [s.memory_percent for s in recent_snapshots]
        
        trends = {
            "cpu": {
                "current": cpu_values[-1],
                "average": statistics.mean(cpu_values),
                "peak": max(cpu_values),
                "trend": "stable"
            },
            "memory": {
                "current": memory_values[-1],
                "average": statistics.mean(memory_values),
                "peak": max(memory_values),
                "trend": "stable"
            }
        }
        
        # Calculate trend direction
        if len(cpu_values) >= 10:
            recent_cpu = statistics.mean(cpu_values[-5:])
            earlier_cpu = statistics.mean(cpu_values[:5])
            cpu_change = recent_cpu - earlier_cpu
            
            if cpu_change > 5:
                trends["cpu"]["trend"] = "increasing"
            elif cpu_change < -5:
                trends["cpu"]["trend"] = "decreasing"
        
        # Add GPU trends if available
        if recent_snapshots[-1].gpu_metrics:
            gpu_utilizations = []
            for snapshot in recent_snapshots:
                if snapshot.gpu_metrics:
                    avg_gpu_util = statistics.mean([g.utilization_percent for g in snapshot.gpu_metrics])
                    gpu_utilizations.append(avg_gpu_util)
            
            if gpu_utilizations:
                trends["gpu"] = {
                    "current": gpu_utilizations[-1],
                    "average": statistics.mean(gpu_utilizations),
                    "peak": max(gpu_utilizations),
                    "trend": "stable"
                }
        
        return trends
    
    def get_optimization_recommendations(self) -> List[ResourceOptimizationRecommendation]:
        """Get current optimization recommendations."""
        return self.optimization_recommendations.copy()
    
    def get_ai_operation_metrics(self) -> Dict[str, Dict[str, float]]:
        """Get resource metrics by AI operation type."""
        if not self.resource_snapshots:
            return {}
        
        latest_snapshot = self.resource_snapshots[-1]
        return latest_snapshot.ai_operations
    
    def get_cost_analysis(self) -> Dict[str, Any]:
        """Get cost analysis for AI operations."""
        if not self.cost_tracking_enabled:
            return {"cost_tracking_enabled": False}
        
        # Simple cost estimation (would be enhanced with actual pricing data)
        current_snapshot = self.get_current_resource_usage()
        if not current_snapshot:
            return {}
        
        # Estimated hourly costs (example pricing)
        cpu_cost_per_hour = 0.05  # $0.05 per vCPU hour
        memory_cost_per_gb_hour = 0.01  # $0.01 per GB hour
        gpu_cost_per_hour = 2.50  # $2.50 per GPU hour
        
        estimated_costs = {
            "cpu_hourly": (current_snapshot.cpu_percent / 100) * cpu_cost_per_hour,
            "memory_hourly": (current_snapshot.memory_percent / 100) * memory_cost_per_gb_hour,
            "gpu_hourly": len(current_snapshot.gpu_metrics) * gpu_cost_per_hour,
            "total_hourly": 0
        }
        
        estimated_costs["total_hourly"] = sum([
            estimated_costs["cpu_hourly"],
            estimated_costs["memory_hourly"],
            estimated_costs["gpu_hourly"]
        ])
        
        # Calculate potential savings from optimization recommendations
        potential_savings = sum([
            rec.potential_savings for rec in self.optimization_recommendations
            if rec.potential_savings > 0
        ])
        
        return {
            "cost_tracking_enabled": True,
            "estimated_costs": estimated_costs,
            "potential_monthly_savings": potential_savings * estimated_costs["total_hourly"] * 24 * 30 / 100,
            "optimization_opportunities": len([r for r in self.optimization_recommendations if r.potential_savings > 0])
        }
    
    def _initialize_thresholds(self) -> Dict[ResourceType, ResourceThreshold]:
        """Initialize resource thresholds."""
        return {
            ResourceType.CPU: ResourceThreshold(
                resource_type=ResourceType.CPU,
                warning_threshold=70.0,
                critical_threshold=85.0,
                max_threshold=95.0,
                optimization_threshold=30.0,
                unit="percent"
            ),
            ResourceType.MEMORY: ResourceThreshold(
                resource_type=ResourceType.MEMORY,
                warning_threshold=80.0,
                critical_threshold=90.0,
                max_threshold=95.0,
                optimization_threshold=40.0,
                unit="percent"
            ),
            ResourceType.GPU: ResourceThreshold(
                resource_type=ResourceType.GPU,
                warning_threshold=80.0,
                critical_threshold=90.0,
                max_threshold=95.0,
                optimization_threshold=30.0,
                unit="percent"
            )
        }
    
    def enable_cost_tracking(self, hourly_rates: Optional[Dict[str, float]] = None):
        """Enable cost tracking with optional custom rates."""
        self.cost_tracking_enabled = True
        if hourly_rates:
            self.hourly_costs.update(hourly_rates)
        logger.info("Cost tracking enabled for AI operations")
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive dashboard data for resource monitoring."""
        current_usage = self.get_current_resource_usage()
        trends = self.get_resource_trends()
        recommendations = self.get_optimization_recommendations()
        ai_metrics = self.get_ai_operation_metrics()
        cost_analysis = self.get_cost_analysis()
        
        return {
            "current_usage": {
                "cpu_percent": current_usage.cpu_percent if current_usage else 0,
                "memory_percent": current_usage.memory_percent if current_usage else 0,
                "disk_percent": current_usage.disk_percent if current_usage else 0,
                "gpu_count": len(current_usage.gpu_metrics) if current_usage else 0,
                "gpu_utilization": [g.utilization_percent for g in current_usage.gpu_metrics] if current_usage else [],
                "active_processes": len(current_usage.active_processes) if current_usage else 0
            },
            "trends": trends,
            "optimization": {
                "recommendations_count": len(recommendations),
                "critical_recommendations": len([r for r in recommendations if r.priority == "critical"]),
                "recommendations": recommendations[:5]  # Top 5 recommendations
            },
            "ai_operations": ai_metrics,
            "cost_analysis": cost_analysis,
            "health_status": self._calculate_overall_health_status(),
            "last_updated": datetime.now().isoformat()
        }
    
    def _calculate_overall_health_status(self) -> str:
        """Calculate overall system health status."""
        current_usage = self.get_current_resource_usage()
        if not current_usage:
            return "unknown"
        
        critical_recommendations = len([r for r in self.optimization_recommendations if r.priority == "critical"])
        
        if critical_recommendations > 0:
            return "critical"
        elif current_usage.cpu_percent > 85 or current_usage.memory_percent > 90:
            return "warning"
        elif any(g.utilization_percent > 90 for g in current_usage.gpu_metrics):
            return "warning"
        else:
            return "healthy"


# Global AI resource monitor instance
global_ai_resource_monitor = AIResourceMonitor()