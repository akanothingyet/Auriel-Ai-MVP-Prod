"""
Performance Optimization Engine - Checkpoint 2.3
===============================================

Central orchestration engine for continuous system optimization based on usage patterns.
Provides intelligent resource allocation, predictive optimization, and adaptive improvements.
"""

import asyncio
import logging
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import json
import numpy as np
from collections import defaultdict, deque

from ..core.base_model import BaseModel
from ..config.model_config import ModelConfig
from backend.core.platform.detector import PlatformDetector
from backend.core.gpu.manager import GPUManager

logger = logging.getLogger(__name__)


class OptimizationStrategy(Enum):
    """Different optimization strategies."""
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"
    CUSTOM = "custom"


class ResourceType(Enum):
    """Types of system resources."""
    CPU = "cpu"
    GPU = "gpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"


@dataclass
class PerformanceMetrics:
    """System performance metrics."""
    timestamp: datetime
    cpu_usage: float
    gpu_usage: float
    memory_usage: float
    disk_io: float
    network_io: float
    processing_time: float
    queue_length: int
    active_tasks: int
    error_rate: float
    throughput: float


@dataclass
class OptimizationRecommendation:
    """Performance optimization recommendation."""
    resource_type: ResourceType
    current_usage: float
    recommended_action: str
    expected_improvement: float
    confidence_score: float
    urgency_level: str
    implementation_steps: List[str]


@dataclass
class SystemBottleneck:
    """Detected system bottleneck."""
    resource_type: ResourceType
    severity: float
    impact_score: float
    duration: timedelta
    affected_components: List[str]
    suggested_solutions: List[str]


class PerformanceOptimizationEngine:
    """
    Main orchestration engine for performance optimization.
    
    Coordinates all performance optimization components and provides
    intelligent resource allocation and predictive optimization.
    """
    
    def __init__(self, config: Optional[ModelConfig] = None):
        self.config = config or self._create_default_config()
        self.platform_detector = PlatformDetector()
        self.gpu_manager = GPUManager()
        
        # Core components
        self.resource_monitor = None
        self.bottleneck_detector = None
        self.dynamic_allocator = None
        self.intelligent_cache = None
        self.load_balancer = None
        self.usage_learner = None
        self.performance_forecaster = None
        
        # Performance tracking
        self.metrics_history: deque = deque(maxlen=1000)
        self.optimization_history: List[OptimizationRecommendation] = []
        self.bottleneck_history: List[SystemBottleneck] = []
        
        # Execution control
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.is_running = False
        self.optimization_thread = None
        
        # Performance state
        self.current_strategy = OptimizationStrategy.BALANCED
        self.optimization_interval = 30.0  # seconds
        self.performance_targets = {
            ResourceType.CPU: 70.0,
            ResourceType.GPU: 85.0,
            ResourceType.MEMORY: 80.0,
            ResourceType.DISK: 60.0,
            ResourceType.NETWORK: 50.0
        }
        
        # Initialize components
        self._initialize_components()
        
        logger.info("Performance Optimization Engine initialized")
    
    def _create_default_config(self) -> ModelConfig:
        """Create default configuration."""
        return ModelConfig(
            name="performance_optimization",
            version="1.0.0",
            description="Performance optimization engine configuration",
            input_shape=(256,),
            output_dim=128,
            hidden_dims=[256, 128, 64],
            dropout_rate=0.1,
            activation="relu",
            use_pretrained=False,
            feature_dim=128,
            normalize_features=True
        )
    
    def _initialize_components(self):
        """Initialize all performance optimization components."""
        try:
            from .resource_monitor import ResourceMonitor
            from .bottleneck_detector import BottleneckDetector
            from .dynamic_allocator import DynamicResourceAllocator
            from .intelligent_cache import IntelligentCacheManager
            from .load_balancer import LoadBalancer
            from .usage_learner import UsagePatternLearner
            from .performance_forecaster import PerformanceForecaster
            
            # Initialize components
            self.resource_monitor = ResourceMonitor()
            self.bottleneck_detector = BottleneckDetector()
            self.dynamic_allocator = DynamicResourceAllocator()
            self.intelligent_cache = IntelligentCacheManager()
            self.load_balancer = LoadBalancer()
            self.usage_learner = UsagePatternLearner()
            self.performance_forecaster = PerformanceForecaster()
            
            logger.info("All performance optimization components initialized")
            
        except ImportError as e:
            logger.warning(f"Some components not available: {e}")
    
    def start_optimization(self) -> bool:
        """Start the performance optimization engine."""
        try:
            if self.is_running:
                logger.warning("Performance optimization already running")
                return False
            
            self.is_running = True
            self.optimization_thread = threading.Thread(
                target=self._optimization_loop,
                daemon=True
            )
            self.optimization_thread.start()
            
            logger.info("Performance optimization engine started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start performance optimization: {e}")
            return False
    
    def stop_optimization(self) -> bool:
        """Stop the performance optimization engine."""
        try:
            self.is_running = False
            
            if self.optimization_thread:
                self.optimization_thread.join(timeout=10.0)
            
            logger.info("Performance optimization engine stopped")
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop performance optimization: {e}")
            return False
    
    def _optimization_loop(self):
        """Main optimization loop."""
        logger.info("Starting performance optimization loop")
        
        while self.is_running:
            try:
                # Collect current metrics
                metrics = self._collect_metrics()
                if metrics:
                    self.metrics_history.append(metrics)
                
                # Detect bottlenecks
                bottlenecks = self._detect_bottlenecks()
                if bottlenecks:
                    self.bottleneck_history.extend(bottlenecks)
                
                # Generate optimization recommendations
                recommendations = self._generate_recommendations(metrics, bottlenecks)
                if recommendations:
                    self.optimization_history.extend(recommendations)
                
                # Apply optimizations
                self._apply_optimizations(recommendations)
                
                # Update learning models
                self._update_learning()
                
                # Sleep until next optimization cycle
                time.sleep(self.optimization_interval)
                
            except Exception as e:
                logger.error(f"Error in optimization loop: {e}")
                time.sleep(5.0)  # Brief pause before retrying
    
    def _collect_metrics(self) -> Optional[PerformanceMetrics]:
        """Collect current system performance metrics."""
        try:
            if not self.resource_monitor:
                return None
            
            # Get resource usage
            cpu_usage = self.resource_monitor.get_cpu_usage()
            gpu_usage = self.resource_monitor.get_gpu_usage()
            memory_usage = self.resource_monitor.get_memory_usage()
            disk_io = self.resource_monitor.get_disk_io()
            network_io = self.resource_monitor.get_network_io()
            
            # Get processing metrics
            processing_time = self.resource_monitor.get_average_processing_time()
            queue_length = self.load_balancer.get_queue_length() if self.load_balancer else 0
            active_tasks = self.resource_monitor.get_active_tasks()
            error_rate = self.resource_monitor.get_error_rate()
            throughput = self.resource_monitor.get_throughput()
            
            metrics = PerformanceMetrics(
                timestamp=datetime.now(),
                cpu_usage=cpu_usage,
                gpu_usage=gpu_usage,
                memory_usage=memory_usage,
                disk_io=disk_io,
                network_io=network_io,
                processing_time=processing_time,
                queue_length=queue_length,
                active_tasks=active_tasks,
                error_rate=error_rate,
                throughput=throughput
            )
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")
            return None
    
    def _detect_bottlenecks(self) -> List[SystemBottleneck]:
        """Detect system bottlenecks."""
        try:
            if not self.bottleneck_detector or len(self.metrics_history) < 5:
                return []
            
            # Convert metrics to analysis format
            recent_metrics = list(self.metrics_history)[-10:]
            return self.bottleneck_detector.analyze_bottlenecks(recent_metrics)
            
        except Exception as e:
            logger.error(f"Error detecting bottlenecks: {e}")
            return []
    
    def _generate_recommendations(self, metrics: Optional[PerformanceMetrics], 
                                bottlenecks: List[SystemBottleneck]) -> List[OptimizationRecommendation]:
        """Generate optimization recommendations."""
        try:
            recommendations = []
            
            if not metrics:
                return recommendations
            
            # Resource-based recommendations
            if metrics.cpu_usage > self.performance_targets[ResourceType.CPU]:
                recommendations.append(OptimizationRecommendation(
                    resource_type=ResourceType.CPU,
                    current_usage=metrics.cpu_usage,
                    recommended_action="Reduce CPU load through parallel processing",
                    expected_improvement=15.0,
                    confidence_score=0.8,
                    urgency_level="medium",
                    implementation_steps=[
                        "Enable parallel processing for video tasks",
                        "Optimize CPU-intensive operations",
                        "Consider task distribution"
                    ]
                ))
            
            if metrics.gpu_usage > self.performance_targets[ResourceType.GPU]:
                recommendations.append(OptimizationRecommendation(
                    resource_type=ResourceType.GPU,
                    current_usage=metrics.gpu_usage,
                    recommended_action="Optimize GPU memory usage",
                    expected_improvement=20.0,
                    confidence_score=0.85,
                    urgency_level="high",
                    implementation_steps=[
                        "Implement GPU memory pooling",
                        "Optimize batch sizes",
                        "Enable GPU memory defragmentation"
                    ]
                ))
            
            if metrics.memory_usage > self.performance_targets[ResourceType.MEMORY]:
                recommendations.append(OptimizationRecommendation(
                    resource_type=ResourceType.MEMORY,
                    current_usage=metrics.memory_usage,
                    recommended_action="Improve memory management",
                    expected_improvement=25.0,
                    confidence_score=0.9,
                    urgency_level="high",
                    implementation_steps=[
                        "Enable intelligent caching",
                        "Implement memory pooling",
                        "Optimize object lifecycle"
                    ]
                ))
            
            # Bottleneck-based recommendations
            for bottleneck in bottlenecks:
                if bottleneck.severity > 0.7:
                    recommendations.append(OptimizationRecommendation(
                        resource_type=bottleneck.resource_type,
                        current_usage=bottleneck.impact_score * 100,
                        recommended_action=f"Address {bottleneck.resource_type.value} bottleneck",
                        expected_improvement=bottleneck.impact_score * 30,
                        confidence_score=0.75,
                        urgency_level="high" if bottleneck.severity > 0.9 else "medium",
                        implementation_steps=bottleneck.suggested_solutions
                    ))
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            return []
    
    def _apply_optimizations(self, recommendations: List[OptimizationRecommendation]):
        """Apply optimization recommendations."""
        try:
            for rec in recommendations:
                if rec.confidence_score < 0.6:
                    continue
                
                # Apply based on resource type
                if rec.resource_type == ResourceType.CPU:
                    self._optimize_cpu(rec)
                elif rec.resource_type == ResourceType.GPU:
                    self._optimize_gpu(rec)
                elif rec.resource_type == ResourceType.MEMORY:
                    self._optimize_memory(rec)
                elif rec.resource_type == ResourceType.DISK:
                    self._optimize_disk(rec)
                elif rec.resource_type == ResourceType.NETWORK:
                    self._optimize_network(rec)
                
                logger.info(f"Applied optimization for {rec.resource_type.value}")
                
        except Exception as e:
            logger.error(f"Error applying optimizations: {e}")
    
    def _optimize_cpu(self, recommendation: OptimizationRecommendation):
        """Optimize CPU usage."""
        try:
            if self.dynamic_allocator:
                self.dynamic_allocator.optimize_cpu_allocation()
            
            if self.load_balancer:
                self.load_balancer.balance_cpu_load()
                
        except Exception as e:
            logger.error(f"Error optimizing CPU: {e}")
    
    def _optimize_gpu(self, recommendation: OptimizationRecommendation):
        """Optimize GPU usage."""
        try:
            if self.dynamic_allocator:
                self.dynamic_allocator.optimize_gpu_allocation()
            
            # GPU-specific optimizations
            if hasattr(self.gpu_manager, 'optimize_memory'):
                self.gpu_manager.optimize_memory()
                
        except Exception as e:
            logger.error(f"Error optimizing GPU: {e}")
    
    def _optimize_memory(self, recommendation: OptimizationRecommendation):
        """Optimize memory usage."""
        try:
            if self.intelligent_cache:
                self.intelligent_cache.optimize_cache()
            
            if self.dynamic_allocator:
                self.dynamic_allocator.optimize_memory_allocation()
                
        except Exception as e:
            logger.error(f"Error optimizing memory: {e}")
    
    def _optimize_disk(self, recommendation: OptimizationRecommendation):
        """Optimize disk usage."""
        try:
            if self.intelligent_cache:
                self.intelligent_cache.optimize_disk_cache()
                
        except Exception as e:
            logger.error(f"Error optimizing disk: {e}")
    
    def _optimize_network(self, recommendation: OptimizationRecommendation):
        """Optimize network usage."""
        try:
            if self.load_balancer:
                self.load_balancer.optimize_network_load()
                
        except Exception as e:
            logger.error(f"Error optimizing network: {e}")
    
    def _update_learning(self):
        """Update learning models with recent performance data."""
        try:
            if self.usage_learner and len(self.metrics_history) >= 10:
                # Update usage pattern learning
                recent_metrics = list(self.metrics_history)[-10:]
                self.usage_learner.update_patterns(recent_metrics)
            
            if self.performance_forecaster and len(self.metrics_history) >= 20:
                # Update performance forecasting
                historical_data = list(self.metrics_history)[-20:]
                self.performance_forecaster.update_forecast(historical_data)
                
        except Exception as e:
            logger.error(f"Error updating learning: {e}")
    
    def get_current_performance(self) -> Dict[str, Any]:
        """Get current performance status."""
        try:
            if not self.metrics_history:
                return {'status': 'no_data'}
            
            latest_metrics = self.metrics_history[-1]
            
            return {
                'timestamp': latest_metrics.timestamp.isoformat(),
                'cpu_usage': latest_metrics.cpu_usage,
                'gpu_usage': latest_metrics.gpu_usage,
                'memory_usage': latest_metrics.memory_usage,
                'disk_io': latest_metrics.disk_io,
                'network_io': latest_metrics.network_io,
                'processing_time': latest_metrics.processing_time,
                'queue_length': latest_metrics.queue_length,
                'active_tasks': latest_metrics.active_tasks,
                'error_rate': latest_metrics.error_rate,
                'throughput': latest_metrics.throughput,
                'optimization_strategy': self.current_strategy.value,
                'is_running': self.is_running
            }
            
        except Exception as e:
            logger.error(f"Error getting current performance: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def get_optimization_history(self) -> List[Dict[str, Any]]:
        """Get optimization history."""
        try:
            return [
                {
                    'resource_type': rec.resource_type.value,
                    'current_usage': rec.current_usage,
                    'recommended_action': rec.recommended_action,
                    'expected_improvement': rec.expected_improvement,
                    'confidence_score': rec.confidence_score,
                    'urgency_level': rec.urgency_level,
                    'implementation_steps': rec.implementation_steps
                }
                for rec in self.optimization_history[-50:]  # Last 50 recommendations
            ]
            
        except Exception as e:
            logger.error(f"Error getting optimization history: {e}")
            return []
    
    def get_bottleneck_analysis(self) -> List[Dict[str, Any]]:
        """Get bottleneck analysis."""
        try:
            return [
                {
                    'resource_type': bottleneck.resource_type.value,
                    'severity': bottleneck.severity,
                    'impact_score': bottleneck.impact_score,
                    'duration': str(bottleneck.duration),
                    'affected_components': bottleneck.affected_components,
                    'suggested_solutions': bottleneck.suggested_solutions
                }
                for bottleneck in self.bottleneck_history[-20:]  # Last 20 bottlenecks
            ]
            
        except Exception as e:
            logger.error(f"Error getting bottleneck analysis: {e}")
            return []
    
    def set_optimization_strategy(self, strategy: OptimizationStrategy) -> bool:
        """Set optimization strategy."""
        try:
            self.current_strategy = strategy
            
            # Update optimization parameters based on strategy
            if strategy == OptimizationStrategy.CONSERVATIVE:
                self.optimization_interval = 60.0
                self.performance_targets = {
                    ResourceType.CPU: 60.0,
                    ResourceType.GPU: 75.0,
                    ResourceType.MEMORY: 70.0,
                    ResourceType.DISK: 50.0,
                    ResourceType.NETWORK: 40.0
                }
            elif strategy == OptimizationStrategy.AGGRESSIVE:
                self.optimization_interval = 15.0
                self.performance_targets = {
                    ResourceType.CPU: 85.0,
                    ResourceType.GPU: 95.0,
                    ResourceType.MEMORY: 90.0,
                    ResourceType.DISK: 80.0,
                    ResourceType.NETWORK: 70.0
                }
            else:  # BALANCED
                self.optimization_interval = 30.0
                self.performance_targets = {
                    ResourceType.CPU: 70.0,
                    ResourceType.GPU: 85.0,
                    ResourceType.MEMORY: 80.0,
                    ResourceType.DISK: 60.0,
                    ResourceType.NETWORK: 50.0
                }
            
            logger.info(f"Optimization strategy set to {strategy.value}")
            return True
            
        except Exception as e:
            logger.error(f"Error setting optimization strategy: {e}")
            return False
    
    def get_performance_forecast(self, hours_ahead: int = 24) -> Dict[str, Any]:
        """Get performance forecast."""
        try:
            if not self.performance_forecaster:
                return {'status': 'unavailable'}
            
            return self.performance_forecaster.forecast_performance(hours_ahead)
            
        except Exception as e:
            logger.error(f"Error getting performance forecast: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def cleanup(self):
        """Clean up resources."""
        try:
            logger.info("Cleaning up Performance Optimization Engine...")
            
            # Stop optimization
            self.stop_optimization()
            
            # Cleanup components
            if self.resource_monitor:
                self.resource_monitor.cleanup()
            
            if self.intelligent_cache:
                self.intelligent_cache.cleanup()
            
            if self.usage_learner:
                self.usage_learner.cleanup()
            
            if self.performance_forecaster:
                self.performance_forecaster.cleanup()
            
            # Shutdown executor
            self.executor.shutdown(wait=True)
            
            logger.info("Performance Optimization Engine cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")