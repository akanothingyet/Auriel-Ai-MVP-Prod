"""
Live Optimizer for real-time processing adjustments.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
import threading
from collections import deque, defaultdict
import time
import logging
from enum import Enum

from ..core.base_model import BaseIntelligentModel
from ..core.gpu_manager import GPUManager


class OptimizationMode(Enum):
    """Optimization modes for different scenarios."""
    QUALITY = "quality"
    SPEED = "speed"
    BALANCED = "balanced"
    ADAPTIVE = "adaptive"


class ProcessingMetric:
    """Container for processing metrics."""
    
    def __init__(self):
        self.fps = 0.0
        self.frame_time = 0.0
        self.cpu_usage = 0.0
        self.gpu_usage = 0.0
        self.memory_usage = 0.0
        self.queue_size = 0
        self.dropped_frames = 0
        self.quality_score = 0.0
        self.bitrate = 0.0
        self.encoding_speed = 0.0
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            'fps': self.fps,
            'frame_time': self.frame_time,
            'cpu_usage': self.cpu_usage,
            'gpu_usage': self.gpu_usage,
            'memory_usage': self.memory_usage,
            'queue_size': self.queue_size,
            'dropped_frames': self.dropped_frames,
            'quality_score': self.quality_score,
            'bitrate': self.bitrate,
            'encoding_speed': self.encoding_speed
        }


class LiveOptimizer(BaseIntelligentModel):
    """
    Real-time optimization for video processing.
    
    Features:
    - Dynamic parameter adjustment
    - Resource reallocation
    - Quality vs speed balancing
    - Platform-specific optimization
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the live optimizer."""
        super().__init__(config)
        
        # Configuration
        self.mode = OptimizationMode(self.config.get('mode', 'balanced'))
        self.target_fps = self.config.get('target_fps', 30)
        self.min_quality = self.config.get('min_quality', 0.7)
        self.max_cpu_usage = self.config.get('max_cpu_usage', 80)
        self.max_gpu_usage = self.config.get('max_gpu_usage', 90)
        self.adjustment_interval = self.config.get('adjustment_interval', 2.0)
        
        # Platform-specific settings
        self.platform_settings = self._init_platform_settings()
        
        # Optimization state
        self.current_metrics = ProcessingMetric()
        self.metric_history = deque(maxlen=100)
        self.adjustment_history = deque(maxlen=50)
        self.active_optimizations = {}
        
        # Resource allocation
        self.resource_allocations = {
            'cpu_threads': 4,
            'gpu_memory': 2048,  # MB
            'buffer_size': 100,
            'queue_limit': 50
        }
        
        # Thresholds
        self.thresholds = {
            'fps_critical': 15,
            'fps_warning': 25,
            'quality_critical': 0.5,
            'quality_warning': 0.7,
            'cpu_critical': 90,
            'gpu_critical': 95,
            'memory_critical': 90
        }
        
        # Threading
        self.optimization_lock = threading.Lock()
        self.monitoring_thread = None
        self.is_monitoring = False
        
        # GPU manager
        self.gpu_manager = GPUManager()
        
        self.logger.info(f"LiveOptimizer initialized with mode: {self.mode.value}")
    
    def _init_platform_settings(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific optimization settings."""
        return {
            'tiktok': {
                'target_resolution': (1080, 1920),
                'target_fps': 30,
                'max_bitrate': 6000,
                'preferred_codec': 'h264',
                'optimization_profile': 'mobile'
            },
            'youtube': {
                'target_resolution': (1920, 1080),
                'target_fps': 60,
                'max_bitrate': 8000,
                'preferred_codec': 'h264',
                'optimization_profile': 'quality'
            },
            'instagram': {
                'target_resolution': (1080, 1080),
                'target_fps': 30,
                'max_bitrate': 5000,
                'preferred_codec': 'h264',
                'optimization_profile': 'balanced'
            },
            'general': {
                'target_resolution': (1920, 1080),
                'target_fps': 30,
                'max_bitrate': 6000,
                'preferred_codec': 'h264',
                'optimization_profile': 'balanced'
            }
        }
    
    def start_monitoring(self):
        """Start monitoring for optimization."""
        if self.is_monitoring:
            return
        
        self.is_monitoring = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            name="LiveOptimizerMonitor",
            daemon=True
        )
        self.monitoring_thread.start()
        
        self.logger.info("Live optimization monitoring started")
    
    def stop_monitoring(self):
        """Stop monitoring."""
        self.is_monitoring = False
        
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        
        self.logger.info("Live optimization monitoring stopped")
    
    def update_metrics(self, metrics: ProcessingMetric):
        """Update current processing metrics."""
        with self.optimization_lock:
            self.current_metrics = metrics
            self.metric_history.append({
                'timestamp': datetime.utcnow(),
                'metrics': metrics.to_dict()
            })
    
    def optimize_parameters(
        self,
        current_params: Dict[str, Any],
        platform: str = 'general'
    ) -> Dict[str, Any]:
        """
        Optimize processing parameters based on current performance.
        
        Args:
            current_params: Current processing parameters
            platform: Target platform
            
        Returns:
            Optimized parameters
        """
        # Get platform settings
        platform_config = self.platform_settings.get(platform, self.platform_settings['general'])
        
        # Analyze current performance
        performance_analysis = self._analyze_performance()
        
        # Determine optimization strategy
        strategy = self._determine_strategy(performance_analysis, platform_config)
        
        # Apply optimizations
        optimized_params = self._apply_optimizations(
            current_params.copy(),
            strategy,
            platform_config
        )
        
        # Record optimization
        self._record_optimization(current_params, optimized_params, strategy)
        
        return optimized_params
    
    def optimize_resource_allocation(
        self,
        available_resources: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Optimize resource allocation based on current load.
        
        Args:
            available_resources: Available system resources
            
        Returns:
            Optimized resource allocations
        """
        with self.optimization_lock:
            metrics = self.current_metrics
            
            # CPU thread optimization
            if metrics.cpu_usage > self.max_cpu_usage:
                self.resource_allocations['cpu_threads'] = max(
                    2,
                    self.resource_allocations['cpu_threads'] - 1
                )
            elif metrics.cpu_usage < 50 and metrics.fps < self.target_fps:
                self.resource_allocations['cpu_threads'] = min(
                    available_resources.get('max_threads', 16),
                    self.resource_allocations['cpu_threads'] + 1
                )
            
            # GPU memory optimization
            if self.gpu_manager.get_device().type != 'cpu':
                if metrics.gpu_usage > self.max_gpu_usage:
                    self.resource_allocations['gpu_memory'] = int(
                        self.resource_allocations['gpu_memory'] * 0.9
                    )
                elif metrics.gpu_usage < 60:
                    self.resource_allocations['gpu_memory'] = int(
                        self.resource_allocations['gpu_memory'] * 1.1
                    )
            
            # Buffer optimization
            if metrics.queue_size > self.resource_allocations['queue_limit'] * 0.8:
                self.resource_allocations['buffer_size'] = int(
                    self.resource_allocations['buffer_size'] * 1.2
                )
            elif metrics.queue_size < self.resource_allocations['queue_limit'] * 0.2:
                self.resource_allocations['buffer_size'] = max(
                    20,
                    int(self.resource_allocations['buffer_size'] * 0.8)
                )
            
            return self.resource_allocations.copy()
    
    def get_quality_vs_speed_balance(self) -> float:
        """
        Get current quality vs speed balance (0.0 = full speed, 1.0 = full quality).
        
        Returns:
            Balance value between 0 and 1
        """
        if self.mode == OptimizationMode.QUALITY:
            return 0.9
        elif self.mode == OptimizationMode.SPEED:
            return 0.1
        elif self.mode == OptimizationMode.BALANCED:
            return 0.5
        else:  # ADAPTIVE
            # Dynamically adjust based on performance
            metrics = self.current_metrics
            
            if metrics.fps < self.thresholds['fps_critical']:
                return 0.2  # Prioritize speed
            elif metrics.quality_score < self.thresholds['quality_critical']:
                return 0.8  # Prioritize quality
            else:
                # Balance based on target achievement
                fps_ratio = metrics.fps / self.target_fps
                quality_ratio = metrics.quality_score / 1.0
                
                return quality_ratio / (fps_ratio + quality_ratio)
    
    def _monitoring_loop(self):
        """Main monitoring loop."""
        last_optimization = time.time()
        
        while self.is_monitoring:
            try:
                current_time = time.time()
                
                # Check if optimization is needed
                if current_time - last_optimization >= self.adjustment_interval:
                    self._check_and_optimize()
                    last_optimization = current_time
                
                # Check for critical conditions
                self._check_critical_conditions()
                
                time.sleep(0.5)
                
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
    
    def _analyze_performance(self) -> Dict[str, Any]:
        """Analyze current performance metrics."""
        if not self.metric_history:
            return {
                'status': 'insufficient_data',
                'fps_trend': 'stable',
                'quality_trend': 'stable',
                'resource_status': 'normal'
            }
        
        # Get recent metrics
        recent_metrics = [m['metrics'] for m in list(self.metric_history)[-10:]]
        
        # Calculate trends
        fps_values = [m['fps'] for m in recent_metrics]
        quality_values = [m['quality_score'] for m in recent_metrics]
        cpu_values = [m['cpu_usage'] for m in recent_metrics]
        gpu_values = [m['gpu_usage'] for m in recent_metrics]
        
        # Determine trends
        fps_trend = self._calculate_trend(fps_values)
        quality_trend = self._calculate_trend(quality_values)
        
        # Resource status
        avg_cpu = np.mean(cpu_values)
        avg_gpu = np.mean(gpu_values)
        
        resource_status = 'normal'
        if avg_cpu > self.thresholds['cpu_critical'] or avg_gpu > self.thresholds['gpu_critical']:
            resource_status = 'critical'
        elif avg_cpu > self.max_cpu_usage or avg_gpu > self.max_gpu_usage:
            resource_status = 'high'
        
        return {
            'status': 'analyzed',
            'fps_trend': fps_trend,
            'quality_trend': quality_trend,
            'resource_status': resource_status,
            'avg_fps': np.mean(fps_values),
            'avg_quality': np.mean(quality_values),
            'avg_cpu': avg_cpu,
            'avg_gpu': avg_gpu,
            'dropped_frames': sum(m['dropped_frames'] for m in recent_metrics)
        }
    
    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend from values (increasing, decreasing, stable)."""
        if len(values) < 3:
            return 'stable'
        
        # Simple linear regression
        x = np.arange(len(values))
        slope = np.polyfit(x, values, 1)[0]
        
        # Determine trend based on slope
        avg_value = np.mean(values)
        relative_slope = abs(slope) / (avg_value + 1e-6)
        
        if relative_slope < 0.05:
            return 'stable'
        elif slope > 0:
            return 'increasing'
        else:
            return 'decreasing'
    
    def _determine_strategy(
        self,
        analysis: Dict[str, Any],
        platform_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Determine optimization strategy."""
        strategy = {
            'action': 'maintain',
            'priority': 'balanced',
            'adjustments': []
        }
        
        if analysis['status'] != 'analyzed':
            return strategy
        
        # Check resource status
        if analysis['resource_status'] == 'critical':
            strategy['action'] = 'reduce_load'
            strategy['priority'] = 'speed'
            strategy['adjustments'].extend([
                'reduce_resolution',
                'lower_quality',
                'simplify_effects'
            ])
        
        # Check FPS
        elif analysis['avg_fps'] < self.thresholds['fps_critical']:
            strategy['action'] = 'boost_performance'
            strategy['priority'] = 'speed'
            strategy['adjustments'].extend([
                'reduce_resolution',
                'optimize_encoding',
                'reduce_filters'
            ])
        
        # Check quality
        elif analysis['avg_quality'] < self.thresholds['quality_critical']:
            strategy['action'] = 'improve_quality'
            strategy['priority'] = 'quality'
            strategy['adjustments'].extend([
                'increase_bitrate',
                'enhance_filters',
                'improve_encoding'
            ])
        
        # Check trends
        elif analysis['fps_trend'] == 'decreasing' and analysis['avg_fps'] < self.target_fps:
            strategy['action'] = 'prevent_degradation'
            strategy['priority'] = 'balanced'
            strategy['adjustments'].append('optimize_pipeline')
        
        return strategy
    
    def _apply_optimizations(
        self,
        params: Dict[str, Any],
        strategy: Dict[str, Any],
        platform_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply optimization strategy to parameters."""
        
        for adjustment in strategy['adjustments']:
            if adjustment == 'reduce_resolution':
                current_res = params.get('resolution', [1920, 1080])
                params['resolution'] = [
                    int(current_res[0] * 0.8),
                    int(current_res[1] * 0.8)
                ]
            
            elif adjustment == 'lower_quality':
                params['quality'] = max(
                    self.min_quality,
                    params.get('quality', 0.8) * 0.9
                )
                params['crf'] = min(51, params.get('crf', 23) + 2)
            
            elif adjustment == 'simplify_effects':
                params['enable_filters'] = False
                params['enable_transitions'] = False
            
            elif adjustment == 'increase_bitrate':
                max_bitrate = platform_config['max_bitrate']
                params['bitrate'] = min(
                    max_bitrate,
                    int(params.get('bitrate', 4000) * 1.2)
                )
            
            elif adjustment == 'optimize_encoding':
                params['preset'] = 'faster'
                params['tune'] = 'fastdecode'
            
            elif adjustment == 'enhance_filters':
                params['enable_filters'] = True
                params['filter_quality'] = 'high'
            
            elif adjustment == 'reduce_filters':
                params['filter_quality'] = 'low'
                params['filter_passes'] = 1
            
            elif adjustment == 'improve_encoding':
                params['preset'] = 'slow'
                params['tune'] = 'film'
            
            elif adjustment == 'optimize_pipeline':
                params['pipeline_mode'] = 'optimized'
                params['parallel_encoding'] = True
        
        # Ensure platform compliance
        target_res = platform_config['target_resolution']
        if 'resolution' in params:
            params['resolution'][0] = min(params['resolution'][0], target_res[0])
            params['resolution'][1] = min(params['resolution'][1], target_res[1])
        
        params['fps'] = min(params.get('fps', 30), platform_config['target_fps'])
        
        return params
    
    def _record_optimization(
        self,
        original: Dict[str, Any],
        optimized: Dict[str, Any],
        strategy: Dict[str, Any]
    ):
        """Record optimization for analysis."""
        optimization_record = {
            'timestamp': datetime.utcnow(),
            'original_params': original,
            'optimized_params': optimized,
            'strategy': strategy,
            'metrics': self.current_metrics.to_dict()
        }
        
        with self.optimization_lock:
            self.adjustment_history.append(optimization_record)
            
            # Track active optimizations
            for adjustment in strategy['adjustments']:
                self.active_optimizations[adjustment] = datetime.utcnow()
    
    def _check_and_optimize(self):
        """Check if optimization is needed and apply if necessary."""
        analysis = self._analyze_performance()
        
        if analysis['status'] == 'analyzed' and analysis.get('action') != 'maintain':
            self.logger.info(f"Optimization needed: {analysis}")
            
            # Notify listeners about optimization
            if hasattr(self, 'optimization_callback'):
                self.optimization_callback(analysis)
    
    def _check_critical_conditions(self):
        """Check for critical conditions requiring immediate action."""
        metrics = self.current_metrics
        
        critical_conditions = []
        
        if metrics.fps < self.thresholds['fps_critical']:
            critical_conditions.append('fps_critical')
        
        if metrics.quality_score < self.thresholds['quality_critical']:
            critical_conditions.append('quality_critical')
        
        if metrics.dropped_frames > 10:
            critical_conditions.append('dropping_frames')
        
        if metrics.cpu_usage > self.thresholds['cpu_critical']:
            critical_conditions.append('cpu_overload')
        
        if metrics.gpu_usage > self.thresholds['gpu_critical']:
            critical_conditions.append('gpu_overload')
        
        if critical_conditions:
            self.logger.warning(f"Critical conditions detected: {critical_conditions}")
            
            # Notify about critical conditions
            if hasattr(self, 'critical_callback'):
                self.critical_callback(critical_conditions)
    
    def get_optimization_report(self) -> Dict[str, Any]:
        """Get optimization report."""
        recent_optimizations = list(self.adjustment_history)[-10:]
        
        report = {
            'current_mode': self.mode.value,
            'current_metrics': self.current_metrics.to_dict(),
            'active_optimizations': list(self.active_optimizations.keys()),
            'recent_adjustments': len(recent_optimizations),
            'resource_allocation': self.resource_allocations,
            'quality_vs_speed_balance': self.get_quality_vs_speed_balance()
        }
        
        # Calculate effectiveness
        if recent_optimizations:
            improvements = []
            for opt in recent_optimizations:
                before_fps = opt['metrics']['fps']
                # Compare with current metrics
                improvement = (self.current_metrics.fps - before_fps) / before_fps if before_fps > 0 else 0
                improvements.append(improvement)
            
            report['average_improvement'] = np.mean(improvements) if improvements else 0
        
        return report
    
    def set_optimization_callback(self, callback: callable):
        """Set callback for optimization events."""
        self.optimization_callback = callback
    
    def set_critical_callback(self, callback: callable):
        """Set callback for critical conditions."""
        self.critical_callback = callback