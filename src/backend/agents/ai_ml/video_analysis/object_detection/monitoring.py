"""
Object Detection Monitoring
===========================

Monitoring and metrics collection for the Object Detection Engine.
"""

import time
import torch
import psutil
import logging
from typing import Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

# Try to import prometheus_client, but don't fail if not available
try:
    from prometheus_client import Counter, Histogram, Gauge, start_http_server
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    logger.warning("prometheus_client not available, metrics will be logged only")


class ObjectDetectionMonitoring:
    """Monitoring system for Object Detection Engine."""
    
    def __init__(self, port: int = 8002):
        """
        Initialize monitoring system.
        
        Args:
            port: Port for Prometheus metrics endpoint
        """
        self.port = port
        self.metrics_enabled = PROMETHEUS_AVAILABLE
        
        if self.metrics_enabled:
            # Initialize Prometheus metrics
            self.detection_time = Histogram(
                'object_detection_processing_seconds',
                'Time spent detecting objects'
            )
            self.objects_detected = Counter(
                'object_detection_objects_total',
                'Total objects detected',
                ['class_name']
            )
            self.gpu_memory_usage = Gauge(
                'object_detection_gpu_memory_mb',
                'GPU memory usage in MB'
            )
            self.model_inference_time = Histogram(
                'object_detection_inference_seconds',
                'Model inference time'
            )
            self.system_health = Gauge(
                'object_detection_health_status',
                'System health status'
            )
            self.videos_processed = Counter(
                'object_detection_videos_total',
                'Total videos processed'
            )
            self.processing_errors = Counter(
                'object_detection_errors_total',
                'Total processing errors'
            )
            
            # Start metrics server
            try:
                start_http_server(port)
                logger.info(f"Prometheus metrics server started on port {port}")
            except Exception as e:
                logger.error(f"Failed to start metrics server: {e}")
                self.metrics_enabled = False
        
        # Local metrics storage
        self.local_metrics = {
            'total_detections': 0,
            'total_videos': 0,
            'total_errors': 0,
            'last_update': datetime.now(),
            'detection_times': [],
            'inference_times': [],
            'class_counts': {}
        }
    
    def record_detection_time(self, duration: float):
        """Record time taken for object detection."""
        if self.metrics_enabled:
            self.detection_time.observe(duration)
        
        self.local_metrics['detection_times'].append(duration)
        # Keep only last 100 measurements
        if len(self.local_metrics['detection_times']) > 100:
            self.local_metrics['detection_times'].pop(0)
        
        logger.debug(f"Detection completed in {duration:.2f} seconds")
    
    def record_inference_time(self, duration: float):
        """Record model inference time."""
        if self.metrics_enabled:
            self.model_inference_time.observe(duration)
        
        self.local_metrics['inference_times'].append(duration)
        # Keep only last 100 measurements
        if len(self.local_metrics['inference_times']) > 100:
            self.local_metrics['inference_times'].pop(0)
    
    def increment_objects_detected(self, class_name: str, count: int = 1):
        """Increment counter for detected objects."""
        if self.metrics_enabled:
            self.objects_detected.labels(class_name=class_name).inc(count)
        
        if class_name not in self.local_metrics['class_counts']:
            self.local_metrics['class_counts'][class_name] = 0
        self.local_metrics['class_counts'][class_name] += count
        self.local_metrics['total_detections'] += count
    
    def increment_videos_processed(self):
        """Increment counter for processed videos."""
        if self.metrics_enabled:
            self.videos_processed.inc()
        
        self.local_metrics['total_videos'] += 1
    
    def increment_errors(self):
        """Increment error counter."""
        if self.metrics_enabled:
            self.processing_errors.inc()
        
        self.local_metrics['total_errors'] += 1
    
    def update_gpu_memory_usage(self):
        """Update GPU memory usage metric."""
        if torch.cuda.is_available():
            memory_mb = torch.cuda.memory_allocated() / 1024 / 1024
            
            if self.metrics_enabled:
                self.gpu_memory_usage.set(memory_mb)
            
            return memory_mb
        return 0
    
    def update_health_status(self, status: str):
        """
        Update system health status.
        
        Args:
            status: 'healthy', 'degraded', or 'unhealthy'
        """
        status_map = {'healthy': 1, 'degraded': 0.5, 'unhealthy': 0}
        status_value = status_map.get(status, 0)
        
        if self.metrics_enabled:
            self.system_health.set(status_value)
        
        logger.info(f"System health status: {status}")
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get current system metrics."""
        metrics = {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent,
            'gpu_memory_mb': self.update_gpu_memory_usage() if torch.cuda.is_available() else 0,
            'gpu_available': torch.cuda.is_available()
        }
        
        if torch.cuda.is_available():
            metrics['gpu_name'] = torch.cuda.get_device_name(0)
            metrics['gpu_count'] = torch.cuda.device_count()
        
        return metrics
    
    def get_processing_metrics(self) -> Dict[str, Any]:
        """Get processing metrics summary."""
        metrics = {
            'total_detections': self.local_metrics['total_detections'],
            'total_videos': self.local_metrics['total_videos'],
            'total_errors': self.local_metrics['total_errors'],
            'class_distribution': self.local_metrics['class_counts'].copy(),
            'last_update': self.local_metrics['last_update'].isoformat()
        }
        
        # Calculate average times
        if self.local_metrics['detection_times']:
            metrics['avg_detection_time'] = sum(self.local_metrics['detection_times']) / len(self.local_metrics['detection_times'])
        else:
            metrics['avg_detection_time'] = 0
        
        if self.local_metrics['inference_times']:
            metrics['avg_inference_time'] = sum(self.local_metrics['inference_times']) / len(self.local_metrics['inference_times'])
        else:
            metrics['avg_inference_time'] = 0
        
        return metrics
    
    def log_summary(self):
        """Log a summary of current metrics."""
        processing_metrics = self.get_processing_metrics()
        system_metrics = self.get_system_metrics()
        
        logger.info("=== Object Detection Metrics Summary ===")
        logger.info(f"Videos Processed: {processing_metrics['total_videos']}")
        logger.info(f"Total Detections: {processing_metrics['total_detections']}")
        logger.info(f"Errors: {processing_metrics['total_errors']}")
        logger.info(f"Avg Detection Time: {processing_metrics['avg_detection_time']:.2f}s")
        logger.info(f"CPU Usage: {system_metrics['cpu_percent']:.1f}%")
        logger.info(f"Memory Usage: {system_metrics['memory_percent']:.1f}%")
        
        if system_metrics['gpu_available']:
            logger.info(f"GPU Memory: {system_metrics['gpu_memory_mb']:.1f} MB")
        
        logger.info("Top Detected Classes:")
        for class_name, count in sorted(
            processing_metrics['class_distribution'].items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]:
            logger.info(f"  - {class_name}: {count}")
    
    def reset_metrics(self):
        """Reset all metrics."""
        self.local_metrics = {
            'total_detections': 0,
            'total_videos': 0,
            'total_errors': 0,
            'last_update': datetime.now(),
            'detection_times': [],
            'inference_times': [],
            'class_counts': {}
        }
        logger.info("Metrics reset")


# Global monitoring instance
_monitoring_instance = None


def get_monitoring_instance(port: int = 8002) -> ObjectDetectionMonitoring:
    """Get or create the global monitoring instance."""
    global _monitoring_instance
    if _monitoring_instance is None:
        _monitoring_instance = ObjectDetectionMonitoring(port)
    return _monitoring_instance