"""
Scene Detection Engine Monitoring
==================================

Prometheus metrics and monitoring for the Scene Detection Engine (System 01).
"""

import time
import psutil
import os
from typing import Dict, Any, Optional
from datetime import datetime
import logging
from prometheus_client import Counter, Histogram, Gauge, Info, start_http_server, REGISTRY

logger = logging.getLogger(__name__)


class SceneDetectionMonitoring:
    """
    Monitoring and metrics collection for Scene Detection Engine.
    
    Provides Prometheus metrics, performance tracking, and health monitoring.
    """
    
    def __init__(self, port: int = 8001):
        """
        Initialize monitoring system.
        
        Args:
            port: Port for Prometheus metrics endpoint
        """
        self.port = port
        self.start_time = time.time()
        
        # Initialize Prometheus metrics
        self._init_metrics()
        
        # Start metrics server
        try:
            start_http_server(self.port)
            logger.info(f"Prometheus metrics server started on port {self.port}")
        except Exception as e:
            logger.error(f"Failed to start metrics server: {e}")
    
    def _init_metrics(self):
        """Initialize Prometheus metrics."""
        
        # System information
        self.system_info = Info(
            'scene_detection_info',
            'Scene Detection Engine system information'
        )
        self.system_info.info({
            'system_id': '01',
            'system_name': 'Scene Detection Engine',
            'version': '1.0.0'
        })
        
        # Processing metrics
        self.processing_time = Histogram(
            'scene_detection_processing_seconds',
            'Time spent processing videos',
            buckets=(1, 5, 10, 30, 60, 120, 300, 600, 1800, 3600)
        )
        
        self.scenes_detected = Counter(
            'scene_detection_scenes_total',
            'Total number of scenes detected'
        )
        
        self.videos_processed = Counter(
            'scene_detection_videos_processed_total',
            'Total number of videos processed',
            ['status']  # success, failure, fallback
        )
        
        self.frames_processed = Counter(
            'scene_detection_frames_processed_total',
            'Total number of frames processed'
        )
        
        # Performance metrics
        self.processing_fps = Gauge(
            'scene_detection_fps',
            'Current processing frame rate'
        )
        
        self.scene_confidence = Histogram(
            'scene_detection_confidence',
            'Confidence scores for detected scenes',
            buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
        )
        
        self.adaptive_threshold = Gauge(
            'scene_detection_adaptive_threshold',
            'Current adaptive threshold value'
        )
        
        # Resource metrics
        self.memory_usage = Gauge(
            'scene_detection_memory_mb',
            'Memory usage in megabytes'
        )
        
        self.cpu_usage = Gauge(
            'scene_detection_cpu_percent',
            'CPU usage percentage'
        )
        
        self.active_threads = Gauge(
            'scene_detection_active_threads',
            'Number of active processing threads'
        )
        
        # Health and status metrics
        self.system_health = Gauge(
            'scene_detection_health_status',
            'System health status (1 = healthy, 0 = unhealthy)'
        )
        
        self.error_count = Counter(
            'scene_detection_errors_total',
            'Total number of errors',
            ['error_type']  # processing, io, memory, timeout
        )
        
        self.last_processing_timestamp = Gauge(
            'scene_detection_last_processing_timestamp',
            'Timestamp of last video processing'
        )
        
        # Queue metrics
        self.queue_size = Gauge(
            'scene_detection_queue_size',
            'Number of videos in processing queue'
        )
        
        self.queue_wait_time = Histogram(
            'scene_detection_queue_wait_seconds',
            'Time videos spend waiting in queue',
            buckets=(1, 5, 10, 30, 60, 120, 300, 600)
        )
        
        # Feature usage metrics
        self.feature_usage = Counter(
            'scene_detection_feature_usage_total',
            'Usage count for different detection features',
            ['feature']  # histogram, motion, edge, color
        )
        
        # Method usage metrics
        self.method_usage = Counter(
            'scene_detection_method_total',
            'Detection method usage count',
            ['method']  # primary, fallback, error
        )
    
    def record_processing_start(self, video_id: str) -> Dict[str, Any]:
        """
        Record the start of video processing.
        
        Args:
            video_id: Unique identifier for the video
            
        Returns:
            Processing context dictionary
        """
        context = {
            'video_id': video_id,
            'start_time': time.time(),
            'start_memory': self._get_memory_usage(),
            'start_cpu': psutil.cpu_percent(interval=0.1)
        }
        
        self.last_processing_timestamp.set(time.time())
        
        return context
    
    def record_processing_complete(self, context: Dict[str, Any], result: Dict[str, Any]):
        """
        Record completion of video processing.
        
        Args:
            context: Processing context from record_processing_start
            result: Processing result dictionary
        """
        # Calculate processing time
        processing_time = time.time() - context['start_time']
        self.processing_time.observe(processing_time)
        
        # Record video processed
        status = 'success' if 'error' not in result else 'failure'
        if result.get('processing_method') == 'fallback':
            status = 'fallback'
        self.videos_processed.labels(status=status).inc()
        
        # Record scenes detected
        if 'scenes' in result:
            scene_count = len(result['scenes'])
            self.scenes_detected.inc(scene_count)
            
            # Record confidence scores
            for scene in result['scenes']:
                if 'confidence' in scene:
                    self.scene_confidence.observe(scene['confidence'])
        
        # Record frames processed
        if 'video_properties' in result:
            frames = result['video_properties'].get('total_frames', 0)
            self.frames_processed.inc(frames)
            
            # Calculate FPS
            if processing_time > 0 and frames > 0:
                fps = frames / processing_time
                self.processing_fps.set(fps)
        
        # Record method used
        method = result.get('processing_method', 'unknown')
        self.method_usage.labels(method=method).inc()
        
        # Update resource metrics
        self._update_resource_metrics()
    
    def record_error(self, error_type: str, error_message: str):
        """
        Record an error occurrence.
        
        Args:
            error_type: Type of error (processing, io, memory, timeout)
            error_message: Error message
        """
        self.error_count.labels(error_type=error_type).inc()
        logger.error(f"Error recorded - Type: {error_type}, Message: {error_message}")
    
    def record_feature_usage(self, feature: str):
        """
        Record usage of a detection feature.
        
        Args:
            feature: Feature name (histogram, motion, edge, color)
        """
        self.feature_usage.labels(feature=feature).inc()
    
    def update_health_status(self, is_healthy: bool):
        """
        Update system health status.
        
        Args:
            is_healthy: True if system is healthy
        """
        self.system_health.set(1 if is_healthy else 0)
    
    def update_adaptive_threshold(self, threshold_value: float):
        """
        Update adaptive threshold metric.
        
        Args:
            threshold_value: Current threshold value
        """
        self.adaptive_threshold.set(threshold_value)
    
    def update_queue_metrics(self, queue_size: int, wait_time: Optional[float] = None):
        """
        Update queue-related metrics.
        
        Args:
            queue_size: Current queue size
            wait_time: Optional wait time for processed video
        """
        self.queue_size.set(queue_size)
        
        if wait_time is not None:
            self.queue_wait_time.observe(wait_time)
    
    def update_thread_count(self, active_threads: int):
        """
        Update active thread count.
        
        Args:
            active_threads: Number of active threads
        """
        self.active_threads.set(active_threads)
    
    def _update_resource_metrics(self):
        """Update resource usage metrics."""
        # Memory usage
        memory_mb = self._get_memory_usage()
        self.memory_usage.set(memory_mb)
        
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=0.1)
        self.cpu_usage.set(cpu_percent)
    
    def _get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        process = psutil.Process(os.getpid())
        memory_info = process.memory_info()
        return memory_info.rss / 1024 / 1024
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """
        Get summary of current metrics.
        
        Returns:
            Dictionary containing metric summaries
        """
        uptime = time.time() - self.start_time
        
        return {
            'uptime_seconds': uptime,
            'system_health': self.system_health._value.get(),
            'memory_usage_mb': self.memory_usage._value.get(),
            'cpu_usage_percent': self.cpu_usage._value.get(),
            'processing_fps': self.processing_fps._value.get(),
            'active_threads': self.active_threads._value.get(),
            'queue_size': self.queue_size._value.get(),
            'adaptive_threshold': self.adaptive_threshold._value.get(),
            'timestamp': datetime.now().isoformat()
        }
    
    def export_metrics(self, filepath: str):
        """
        Export metrics to a file.
        
        Args:
            filepath: Path to export metrics
        """
        try:
            from prometheus_client import generate_latest, CollectorRegistry
            
            # Get current metrics
            metrics_data = generate_latest(REGISTRY)
            
            # Write to file
            with open(filepath, 'wb') as f:
                f.write(metrics_data)
            
            logger.info(f"Metrics exported to {filepath}")
            
        except Exception as e:
            logger.error(f"Failed to export metrics: {e}")
    
    def reset_metrics(self):
        """Reset all metrics to initial state."""
        # Note: Counters cannot be reset in Prometheus client
        # This would typically require restarting the process
        logger.warning("Metric reset requested - restart service to fully reset counters")
        
        # Reset gauges
        self.processing_fps.set(0)
        self.adaptive_threshold.set(0.7)
        self.queue_size.set(0)
        self.active_threads.set(0)


# Standalone monitoring instance
_monitoring_instance = None


def get_monitoring() -> SceneDetectionMonitoring:
    """
    Get or create the monitoring instance.
    
    Returns:
        SceneDetectionMonitoring instance
    """
    global _monitoring_instance
    
    if _monitoring_instance is None:
        _monitoring_instance = SceneDetectionMonitoring()
    
    return _monitoring_instance


def test_monitoring():
    """Test monitoring functionality."""
    monitor = get_monitoring()
    
    # Simulate processing
    context = monitor.record_processing_start("test_video_001")
    
    # Simulate some processing time
    time.sleep(2)
    
    # Create fake result
    result = {
        'video_properties': {'total_frames': 1800},
        'scenes': [
            {'scene_id': 1, 'confidence': 0.85},
            {'scene_id': 2, 'confidence': 0.92},
            {'scene_id': 3, 'confidence': 0.78}
        ],
        'processing_method': 'primary'
    }
    
    # Record completion
    monitor.record_processing_complete(context, result)
    
    # Record feature usage
    monitor.record_feature_usage('histogram')
    monitor.record_feature_usage('motion')
    
    # Update health
    monitor.update_health_status(True)
    monitor.update_adaptive_threshold(0.72)
    
    # Get summary
    summary = monitor.get_metrics_summary()
    print(f"Metrics Summary: {summary}")
    
    return monitor


if __name__ == "__main__":
    test_monitoring()
    
    # Keep the server running
    print("Metrics server running on http://localhost:8001/metrics")
    print("Press Ctrl+C to stop...")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down...")