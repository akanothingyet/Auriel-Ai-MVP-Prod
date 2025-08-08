#!/usr/bin/env python3

"""
Auriel AI - Auto-scaling Pipeline System
Enterprise Cloud Infrastructure (Checkpoint 8.3)

Dynamic resource allocation system that automatically scales infrastructure
based on demand, performance metrics, and predictive analytics.
"""

import asyncio
import logging
import json
import threading
import time
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, asdict
from enum import Enum
import psutil
import numpy as np
from collections import deque, defaultdict
import math

class ScalingDirection(Enum):
    """Scaling direction options"""
    UP = "up"
    DOWN = "down" 
    STABLE = "stable"

class ScalingTrigger(Enum):
    """Scaling trigger types"""
    CPU_UTILIZATION = "cpu"
    MEMORY_UTILIZATION = "memory"
    GPU_UTILIZATION = "gpu"
    REQUEST_QUEUE_LENGTH = "queue"
    RESPONSE_TIME = "latency"
    ERROR_RATE = "errors"
    PREDICTIVE = "predictive"

@dataclass
class ScalingMetric:
    """Scaling metric configuration"""
    trigger: ScalingTrigger
    threshold_up: float
    threshold_down: float
    measurement_window: int  # seconds
    evaluation_period: int   # seconds
    weight: float = 1.0
    enabled: bool = True

@dataclass
class ScalingPolicy:
    """Auto-scaling policy configuration"""
    min_instances: int
    max_instances: int
    target_instances: int
    scale_up_cooldown: int    # seconds
    scale_down_cooldown: int  # seconds
    scale_up_increment: int
    scale_down_increment: int
    metrics: List[ScalingMetric]
    predictive_enabled: bool = True
    aggressive_scaling: bool = False

@dataclass
class ResourceMetrics:
    """System resource metrics snapshot"""
    timestamp: datetime
    cpu_utilization: float
    memory_utilization: float
    gpu_utilization: float
    disk_io_rate: float
    network_io_rate: float
    request_queue_length: int
    average_response_time: float
    error_rate: float
    active_connections: int
    throughput: float

@dataclass
class ScalingEvent:
    """Scaling event record"""
    timestamp: datetime
    service_name: str
    trigger: ScalingTrigger
    direction: ScalingDirection
    from_instances: int
    to_instances: int
    reason: str
    success: bool
    duration: float = 0.0

class PredictiveScaler:
    """Predictive scaling using time series analysis"""
    
    def __init__(self, history_size: int = 1440):  # 24 hours of minute data
        self.history_size = history_size
        self.metric_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=history_size))
        
    def add_metrics(self, timestamp: datetime, metrics: Dict[str, float]):
        """Add metrics to history"""
        for metric_name, value in metrics.items():
            self.metric_history[metric_name].append((timestamp, value))
    
    def predict_load(self, metric_name: str, minutes_ahead: int = 15) -> Optional[float]:
        """Predict future load using simple trend analysis"""
        if metric_name not in self.metric_history:
            return None
            
        history = list(self.metric_history[metric_name])
        if len(history) < 10:  # Need minimum data
            return None
        
        # Extract recent values (last hour)
        recent_cutoff = datetime.now() - timedelta(hours=1)
        recent_values = [val for ts, val in history if ts > recent_cutoff]
        
        if len(recent_values) < 5:
            return None
        
        # Simple linear trend prediction
        x = np.arange(len(recent_values))
        y = np.array(recent_values)
        
        # Calculate trend
        if len(x) > 1:
            slope = np.polyfit(x, y, 1)[0]
            intercept = recent_values[-1]
            
            # Predict future value
            predicted_value = intercept + (slope * minutes_ahead)
            
            # Clamp to reasonable bounds
            return max(0, min(100, predicted_value))
        
        return recent_values[-1]
    
    def detect_patterns(self, metric_name: str) -> Dict[str, Any]:
        """Detect usage patterns in historical data"""
        if metric_name not in self.metric_history:
            return {}
            
        history = list(self.metric_history[metric_name])
        if len(history) < 100:
            return {}
        
        values = [val for _, val in history]
        
        # Calculate pattern metrics
        patterns = {
            "average": statistics.mean(values),
            "peak": max(values),
            "valley": min(values),
            "volatility": statistics.stdev(values) if len(values) > 1 else 0,
            "trend": "stable"
        }
        
        # Detect trend over last 30 data points
        if len(values) >= 30:
            recent = values[-30:]
            first_half = statistics.mean(recent[:15])
            second_half = statistics.mean(recent[15:])
            
            if second_half > first_half * 1.1:
                patterns["trend"] = "increasing"
            elif second_half < first_half * 0.9:
                patterns["trend"] = "decreasing"
        
        return patterns

class AutoScalingPipeline:
    """
    Advanced auto-scaling pipeline for Auriel AI infrastructure.
    
    Features:
    - Multi-metric scaling decisions
    - Predictive scaling using historical patterns
    - Cooldown periods to prevent flapping
    - Integration with Kubernetes and GPU coordinator
    - Performance optimization and cost control
    """
    
    def __init__(self, kubernetes_orchestrator=None, gpu_coordinator=None):
        self.logger = self._setup_logging()
        
        # External integrations
        self.k8s_orchestrator = kubernetes_orchestrator
        self.gpu_coordinator = gpu_coordinator
        
        # Scaling configuration
        self.scaling_policies: Dict[str, ScalingPolicy] = {}
        self.current_instances: Dict[str, int] = {}
        self.last_scaling_action: Dict[str, datetime] = {}
        
        # Metrics and monitoring
        self.metrics_history: deque = deque(maxlen=10080)  # 1 week of minute data
        self.scaling_events: deque = deque(maxlen=1000)
        self.predictive_scaler = PredictiveScaler()
        
        # Threading
        self.monitoring_active = False
        self.evaluation_active = False
        self.monitor_thread: Optional[threading.Thread] = None
        self.evaluator_thread: Optional[threading.Thread] = None
        
        # AI service scaling configurations
        self._setup_default_policies()
        
        self.logger.info("Auto-scaling Pipeline initialized")

    def _setup_logging(self) -> logging.Logger:
        """Setup comprehensive logging"""
        logger = logging.getLogger(f"auriel.autoscaling.pipeline")
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    def _setup_default_policies(self):
        """Setup default scaling policies for AI services"""
        
        # Clip Selection Service
        self.scaling_policies["clip-selection"] = ScalingPolicy(
            min_instances=2,
            max_instances=20,
            target_instances=5,
            scale_up_cooldown=300,    # 5 minutes
            scale_down_cooldown=600,  # 10 minutes
            scale_up_increment=2,
            scale_down_increment=1,
            metrics=[
                ScalingMetric(ScalingTrigger.GPU_UTILIZATION, 75.0, 30.0, 300, 120, 2.0),
                ScalingMetric(ScalingTrigger.REQUEST_QUEUE_LENGTH, 10.0, 3.0, 180, 60, 1.5),
                ScalingMetric(ScalingTrigger.RESPONSE_TIME, 30.0, 10.0, 240, 120, 1.0)
            ]
        )
        
        # Audio Analysis Service
        self.scaling_policies["audio-analysis"] = ScalingPolicy(
            min_instances=2,
            max_instances=15,
            target_instances=4,
            scale_up_cooldown=240,
            scale_down_cooldown=480,
            scale_up_increment=2,
            scale_down_increment=1,
            metrics=[
                ScalingMetric(ScalingTrigger.CPU_UTILIZATION, 70.0, 25.0, 300, 120, 1.5),
                ScalingMetric(ScalingTrigger.MEMORY_UTILIZATION, 80.0, 40.0, 300, 120, 1.0),
                ScalingMetric(ScalingTrigger.REQUEST_QUEUE_LENGTH, 8.0, 2.0, 180, 60, 1.8)
            ]
        )
        
        # Scene Detection Service
        self.scaling_policies["scene-detection"] = ScalingPolicy(
            min_instances=2,
            max_instances=12,
            target_instances=4,
            scale_up_cooldown=300,
            scale_down_cooldown=600,
            scale_up_increment=1,
            scale_down_increment=1,
            metrics=[
                ScalingMetric(ScalingTrigger.GPU_UTILIZATION, 80.0, 35.0, 300, 120, 2.0),
                ScalingMetric(ScalingTrigger.MEMORY_UTILIZATION, 85.0, 45.0, 300, 120, 1.2),
                ScalingMetric(ScalingTrigger.RESPONSE_TIME, 45.0, 15.0, 240, 120, 1.0)
            ]
        )
        
        # Transcription Service
        self.scaling_policies["transcription"] = ScalingPolicy(
            min_instances=3,
            max_instances=25,
            target_instances=6,
            scale_up_cooldown=180,
            scale_down_cooldown=360,
            scale_up_increment=3,
            scale_down_increment=2,
            metrics=[
                ScalingMetric(ScalingTrigger.CPU_UTILIZATION, 65.0, 20.0, 240, 90, 1.5),
                ScalingMetric(ScalingTrigger.REQUEST_QUEUE_LENGTH, 15.0, 4.0, 180, 60, 2.0),
                ScalingMetric(ScalingTrigger.RESPONSE_TIME, 25.0, 8.0, 180, 90, 1.0)
            ]
        )
        
        # Trend Analysis Service
        self.scaling_policies["trend-analysis"] = ScalingPolicy(
            min_instances=3,
            max_instances=30,
            target_instances=8,
            scale_up_cooldown=120,
            scale_down_cooldown=300,
            scale_up_increment=4,
            scale_down_increment=2,
            metrics=[
                ScalingMetric(ScalingTrigger.CPU_UTILIZATION, 60.0, 20.0, 180, 60, 1.0),
                ScalingMetric(ScalingTrigger.REQUEST_QUEUE_LENGTH, 20.0, 5.0, 120, 60, 2.0),
                ScalingMetric(ScalingTrigger.THROUGHPUT, 50.0, 10.0, 180, 90, 1.5)
            ],
            aggressive_scaling=True  # Trend analysis needs quick response
        )

    def initialize(self) -> bool:
        """Initialize auto-scaling pipeline"""
        try:
            # Initialize current instance counts
            for service_name in self.scaling_policies:
                self.current_instances[service_name] = self.scaling_policies[service_name].target_instances
                self.last_scaling_action[service_name] = datetime.now() - timedelta(hours=1)
            
            # Start monitoring and evaluation threads
            self.start_monitoring()
            self.start_evaluation()
            
            self.logger.info("Auto-scaling pipeline initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize auto-scaling pipeline: {e}")
            return False

    def start_monitoring(self):
        """Start metrics monitoring thread"""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitor_thread = threading.Thread(target=self._monitor_metrics)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
            self.logger.info("Metrics monitoring started")

    def start_evaluation(self):
        """Start scaling evaluation thread"""
        if not self.evaluation_active:
            self.evaluation_active = True
            self.evaluator_thread = threading.Thread(target=self._evaluate_scaling)
            self.evaluator_thread.daemon = True
            self.evaluator_thread.start()
            self.logger.info("Scaling evaluation started")

    def _monitor_metrics(self):
        """Continuous metrics monitoring loop"""
        while self.monitoring_active:
            try:
                # Collect system metrics
                metrics = self._collect_system_metrics()
                
                # Add to history
                self.metrics_history.append(metrics)
                
                # Update predictive scaler
                metric_values = {
                    "cpu": metrics.cpu_utilization,
                    "memory": metrics.memory_utilization,
                    "gpu": metrics.gpu_utilization,
                    "queue": float(metrics.request_queue_length),
                    "response_time": metrics.average_response_time,
                    "error_rate": metrics.error_rate
                }
                self.predictive_scaler.add_metrics(metrics.timestamp, metric_values)
                
                time.sleep(60)  # Collect metrics every minute
                
            except Exception as e:
                self.logger.error(f"Metrics monitoring error: {e}")
                time.sleep(120)

    def _evaluate_scaling(self):
        """Continuous scaling evaluation loop"""
        while self.evaluation_active:
            try:
                # Evaluate each service
                for service_name, policy in self.scaling_policies.items():
                    scaling_decision = self._evaluate_service_scaling(service_name, policy)
                    
                    if scaling_decision != ScalingDirection.STABLE:
                        await asyncio.create_task(self._execute_scaling_action(
                            service_name, scaling_decision, policy
                        ))
                
                time.sleep(30)  # Evaluate every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Scaling evaluation error: {e}")
                time.sleep(60)

    def _collect_system_metrics(self) -> ResourceMetrics:
        """Collect comprehensive system metrics"""
        
        # Basic system metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk_io = psutil.disk_io_counters()
        network_io = psutil.net_io_counters()
        
        # GPU metrics from coordinator
        gpu_utilization = 0.0
        if self.gpu_coordinator:
            gpu_utils = self.gpu_coordinator.get_gpu_utilization()
            if gpu_utils:
                gpu_utilization = statistics.mean(gpu_utils.values())
        
        # Mock service metrics (in production, these would come from actual services)
        request_queue_length = self._get_mock_queue_length()
        response_time = self._get_mock_response_time()
        error_rate = self._get_mock_error_rate()
        
        return ResourceMetrics(
            timestamp=datetime.now(),
            cpu_utilization=cpu_percent,
            memory_utilization=memory.percent,
            gpu_utilization=gpu_utilization,
            disk_io_rate=self._calculate_io_rate("disk", disk_io),
            network_io_rate=self._calculate_io_rate("network", network_io),
            request_queue_length=request_queue_length,
            average_response_time=response_time,
            error_rate=error_rate,
            active_connections=self._get_mock_connections(),
            throughput=self._get_mock_throughput()
        )

    def _get_mock_queue_length(self) -> int:
        """Mock request queue length (replace with real metrics)"""
        # Simulate queue length based on time patterns
        hour = datetime.now().hour
        if 9 <= hour <= 17:  # Business hours
            base_queue = 8
        elif 18 <= hour <= 22:  # Evening peak
            base_queue = 15
        else:  # Off hours
            base_queue = 3
        
        # Add some randomness
        import random
        return base_queue + random.randint(-2, 5)

    def _get_mock_response_time(self) -> float:
        """Mock average response time"""
        import random
        base_time = 12.0  # Base response time
        return base_time + random.uniform(-3, 8)

    def _get_mock_error_rate(self) -> float:
        """Mock error rate percentage"""
        import random
        return random.uniform(0.1, 2.5)

    def _get_mock_connections(self) -> int:
        """Mock active connections"""
        import random
        return random.randint(50, 300)

    def _get_mock_throughput(self) -> float:
        """Mock throughput (requests per second)"""
        import random
        return random.uniform(20, 80)

    def _calculate_io_rate(self, io_type: str, io_counters) -> float:
        """Calculate IO rate from counters"""
        # This would typically track deltas over time
        # For simplicity, returning a mock rate
        if io_counters:
            return float(io_counters.bytes_sent + io_counters.bytes_recv) / (1024 * 1024)  # MB/s
        return 0.0

    def _evaluate_service_scaling(self, service_name: str, policy: ScalingPolicy) -> ScalingDirection:
        """Evaluate if a service needs scaling"""
        
        # Check cooldown periods
        last_action = self.last_scaling_action.get(service_name, datetime.min)
        current_instances = self.current_instances.get(service_name, policy.target_instances)
        
        # Get recent metrics
        if not self.metrics_history:
            return ScalingDirection.STABLE
        
        recent_metrics = list(self.metrics_history)[-10:]  # Last 10 minutes
        
        # Calculate scaling score
        scale_up_score = 0.0
        scale_down_score = 0.0
        
        for metric_config in policy.metrics:
            if not metric_config.enabled:
                continue
                
            metric_values = self._extract_metric_values(recent_metrics, metric_config.trigger)
            if not metric_values:
                continue
            
            avg_value = statistics.mean(metric_values)
            
            # Check thresholds
            if avg_value > metric_config.threshold_up:
                excess = (avg_value - metric_config.threshold_up) / metric_config.threshold_up
                scale_up_score += excess * metric_config.weight
            elif avg_value < metric_config.threshold_down:
                deficit = (metric_config.threshold_down - avg_value) / metric_config.threshold_down
                scale_down_score += deficit * metric_config.weight
        
        # Add predictive scaling input
        if policy.predictive_enabled:
            predictive_score = self._calculate_predictive_score(service_name, policy)
            scale_up_score += predictive_score
        
        # Make scaling decision
        min_scale_threshold = 0.5 if not policy.aggressive_scaling else 0.3
        
        # Scale up decision
        if (scale_up_score > min_scale_threshold and 
            current_instances < policy.max_instances and
            datetime.now() - last_action > timedelta(seconds=policy.scale_up_cooldown)):
            return ScalingDirection.UP
        
        # Scale down decision
        elif (scale_down_score > min_scale_threshold and 
              current_instances > policy.min_instances and
              datetime.now() - last_action > timedelta(seconds=policy.scale_down_cooldown)):
            return ScalingDirection.DOWN
        
        return ScalingDirection.STABLE

    def _extract_metric_values(self, metrics_list: List[ResourceMetrics], 
                             trigger: ScalingTrigger) -> List[float]:
        """Extract specific metric values from metrics history"""
        values = []
        
        for metrics in metrics_list:
            if trigger == ScalingTrigger.CPU_UTILIZATION:
                values.append(metrics.cpu_utilization)
            elif trigger == ScalingTrigger.MEMORY_UTILIZATION:
                values.append(metrics.memory_utilization)
            elif trigger == ScalingTrigger.GPU_UTILIZATION:
                values.append(metrics.gpu_utilization)
            elif trigger == ScalingTrigger.REQUEST_QUEUE_LENGTH:
                values.append(float(metrics.request_queue_length))
            elif trigger == ScalingTrigger.RESPONSE_TIME:
                values.append(metrics.average_response_time)
            elif trigger == ScalingTrigger.ERROR_RATE:
                values.append(metrics.error_rate)
        
        return values

    def _calculate_predictive_score(self, service_name: str, policy: ScalingPolicy) -> float:
        """Calculate predictive scaling score"""
        predictive_score = 0.0
        
        # Get predictions for key metrics
        cpu_prediction = self.predictive_scaler.predict_load("cpu", 15)
        gpu_prediction = self.predictive_scaler.predict_load("gpu", 15)
        queue_prediction = self.predictive_scaler.predict_load("queue", 10)
        
        # Weight predictions based on service type
        if service_name in ["clip-selection", "scene-detection"]:
            # GPU-heavy services
            if gpu_prediction and gpu_prediction > 70:
                predictive_score += 0.3
        elif service_name == "transcription":
            # CPU-heavy service
            if cpu_prediction and cpu_prediction > 60:
                predictive_score += 0.2
        
        # Queue-based prediction for all services
        if queue_prediction and queue_prediction > 10:
            predictive_score += 0.2
        
        return predictive_score

    async def _execute_scaling_action(self, service_name: str, direction: ScalingDirection,
                                    policy: ScalingPolicy):
        """Execute scaling action"""
        current_instances = self.current_instances.get(service_name, policy.target_instances)
        
        if direction == ScalingDirection.UP:
            new_instances = min(
                current_instances + policy.scale_up_increment,
                policy.max_instances
            )
        else:  # Scale down
            new_instances = max(
                current_instances - policy.scale_down_increment,
                policy.min_instances
            )
        
        if new_instances == current_instances:
            return  # No change needed
        
        # Record scaling event
        event = ScalingEvent(
            timestamp=datetime.now(),
            service_name=service_name,
            trigger=ScalingTrigger.PREDICTIVE,  # Simplified for this example
            direction=direction,
            from_instances=current_instances,
            to_instances=new_instances,
            reason=f"Auto-scaling based on metrics evaluation",
            success=False
        )
        
        start_time = time.time()
        
        try:
            # Execute scaling through Kubernetes orchestrator
            if self.k8s_orchestrator:
                success = await self.k8s_orchestrator.scale_service(service_name, new_instances)
            else:
                # Mock scaling for testing
                success = True
                await asyncio.sleep(2)  # Simulate scaling time
            
            if success:
                self.current_instances[service_name] = new_instances
                self.last_scaling_action[service_name] = datetime.now()
                event.success = True
                event.duration = time.time() - start_time
                
                self.logger.info(
                    f"Scaled {service_name} from {current_instances} to {new_instances} instances"
                )
            else:
                self.logger.error(f"Failed to scale {service_name}")
                
        except Exception as e:
            self.logger.error(f"Scaling execution failed for {service_name}: {e}")
            event.reason += f" (Error: {str(e)})"
        
        # Record event
        self.scaling_events.append(event)

    def get_scaling_status(self) -> Dict[str, Any]:
        """Get comprehensive scaling status"""
        current_metrics = self.metrics_history[-1] if self.metrics_history else None
        
        return {
            "services": {
                service_name: {
                    "current_instances": self.current_instances.get(service_name, 0),
                    "policy": asdict(policy),
                    "last_scaling": self.last_scaling_action.get(service_name, datetime.min).isoformat()
                }
                for service_name, policy in self.scaling_policies.items()
            },
            "current_metrics": asdict(current_metrics) if current_metrics else None,
            "recent_events": [
                asdict(event) for event in list(self.scaling_events)[-10:]
            ],
            "predictive_patterns": {
                service: self.predictive_scaler.detect_patterns(service)
                for service in ["cpu", "gpu", "memory", "queue"]
            },
            "timestamp": datetime.now().isoformat()
        }

    def get_performance_report(self) -> Dict[str, Any]:
        """Generate performance report"""
        if not self.scaling_events:
            return {"message": "No scaling events recorded yet"}
        
        events = list(self.scaling_events)
        
        # Calculate statistics
        total_events = len(events)
        successful_events = sum(1 for e in events if e.success)
        scale_up_events = sum(1 for e in events if e.direction == ScalingDirection.UP)
        scale_down_events = sum(1 for e in events if e.direction == ScalingDirection.DOWN)
        
        # Average scaling duration
        successful_durations = [e.duration for e in events if e.success and e.duration > 0]
        avg_duration = statistics.mean(successful_durations) if successful_durations else 0
        
        # Service-specific statistics
        service_stats = defaultdict(lambda: {"scale_ups": 0, "scale_downs": 0, "failures": 0})
        for event in events:
            if event.direction == ScalingDirection.UP:
                service_stats[event.service_name]["scale_ups"] += 1
            elif event.direction == ScalingDirection.DOWN:
                service_stats[event.service_name]["scale_downs"] += 1
            
            if not event.success:
                service_stats[event.service_name]["failures"] += 1
        
        return {
            "total_scaling_events": total_events,
            "success_rate": (successful_events / total_events * 100) if total_events > 0 else 0,
            "scale_up_events": scale_up_events,
            "scale_down_events": scale_down_events,
            "average_scaling_duration_seconds": avg_duration,
            "service_statistics": dict(service_stats),
            "monitoring_duration_hours": len(self.metrics_history) / 60,
            "timestamp": datetime.now().isoformat()
        }

    def update_scaling_policy(self, service_name: str, policy: ScalingPolicy):
        """Update scaling policy for a service"""
        self.scaling_policies[service_name] = policy
        self.logger.info(f"Updated scaling policy for {service_name}")

    def stop_monitoring(self):
        """Stop metrics monitoring"""
        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=10)

    def stop_evaluation(self):
        """Stop scaling evaluation"""
        self.evaluation_active = False
        if self.evaluator_thread:
            self.evaluator_thread.join(timeout=10)

    def shutdown(self):
        """Shutdown auto-scaling pipeline"""
        self.stop_monitoring()
        self.stop_evaluation()
        self.logger.info("Auto-scaling pipeline shut down")

# Example usage and testing
async def main():
    """Example usage of Auto-scaling Pipeline"""
    pipeline = AutoScalingPipeline()
    
    # Initialize
    if not pipeline.initialize():
        print("Failed to initialize auto-scaling pipeline")
        return
    
    print("Auto-scaling pipeline running...")
    print("\nInitial Status:")
    status = pipeline.get_scaling_status()
    print(json.dumps(status, indent=2, default=str))
    
    # Let it run for a while
    await asyncio.sleep(300)  # 5 minutes
    
    print("\nPerformance Report:")
    report = pipeline.get_performance_report()
    print(json.dumps(report, indent=2))
    
    # Shutdown
    pipeline.shutdown()

if __name__ == "__main__":
    asyncio.run(main())