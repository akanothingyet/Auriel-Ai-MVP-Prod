"""
System 2: Object Detection - Monitoring and Metrics Dashboard
============================================================

This module provides comprehensive monitoring capabilities for System 2 Object Detection,
including performance metrics, health monitoring, resource tracking, and alerting.

Features:
- Real-time performance metrics
- GPU and memory usage tracking
- Detection quality analytics
- Alert system for anomalies
- Performance optimization recommendations
"""

import asyncio
import logging
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from collections import deque, defaultdict
import json
import statistics

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    logging.warning("psutil not available - system monitoring limited")

try:
    import GPUtil
    GPUTIL_AVAILABLE = True
except ImportError:
    GPUTIL_AVAILABLE = False
    logging.warning("GPUtil not available - GPU monitoring disabled")

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logging.warning("PyTorch not available - GPU memory monitoring disabled")

logger = logging.getLogger(__name__)

@dataclass
class DetectionMetrics:
    """Metrics for detection performance"""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_processing_time: float = 0.0
    total_objects_detected: int = 0
    total_frames_processed: int = 0
    
    # Performance tracking
    processing_times: deque = field(default_factory=lambda: deque(maxlen=100))
    detection_counts: deque = field(default_factory=lambda: deque(maxlen=100))
    confidence_scores: deque = field(default_factory=lambda: deque(maxlen=1000))
    
    # Error tracking
    error_counts: Dict[str, int] = field(default_factory=dict)
    last_errors: deque = field(default_factory=lambda: deque(maxlen=10))
    
    def add_request(self, success: bool, processing_time: float, 
                   objects_detected: int = 0, frames_processed: int = 0,
                   avg_confidence: float = None, error: str = None):
        """Add metrics from a processing request"""
        self.total_requests += 1
        
        if success:
            self.successful_requests += 1
            self.total_processing_time += processing_time
            self.total_objects_detected += objects_detected
            self.total_frames_processed += frames_processed
            
            self.processing_times.append(processing_time)
            self.detection_counts.append(objects_detected)
            
            if avg_confidence is not None:
                self.confidence_scores.append(avg_confidence)
        else:
            self.failed_requests += 1
            if error:
                self.error_counts[error] = self.error_counts.get(error, 0) + 1
                self.last_errors.append({
                    'timestamp': datetime.now().isoformat(),
                    'error': error
                })
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate percentage"""
        if self.total_requests == 0:
            return 100.0
        return (self.successful_requests / self.total_requests) * 100
    
    @property
    def avg_processing_time(self) -> float:
        """Calculate average processing time"""
        if not self.processing_times:
            return 0.0
        return statistics.mean(self.processing_times)
    
    @property
    def avg_detections_per_request(self) -> float:
        """Calculate average detections per request"""
        if self.successful_requests == 0:
            return 0.0
        return self.total_objects_detected / self.successful_requests
    
    @property
    def avg_confidence(self) -> float:
        """Calculate average confidence score"""
        if not self.confidence_scores:
            return 0.0
        return statistics.mean(self.confidence_scores)

@dataclass
class SystemHealthMetrics:
    """System health and resource metrics"""
    cpu_usage: float = 0.0
    memory_usage_mb: float = 0.0
    memory_usage_percent: float = 0.0
    gpu_usage: float = 0.0
    gpu_memory_usage_mb: float = 0.0
    gpu_memory_percent: float = 0.0
    
    # Thresholds for alerts
    cpu_alert_threshold: float = 85.0
    memory_alert_threshold: float = 80.0
    gpu_alert_threshold: float = 90.0
    
    @property
    def cpu_alert(self) -> bool:
        return self.cpu_usage > self.cpu_alert_threshold
    
    @property
    def memory_alert(self) -> bool:
        return self.memory_usage_percent > self.memory_alert_threshold
    
    @property
    def gpu_alert(self) -> bool:
        return self.gpu_usage > self.gpu_alert_threshold

class System02Monitor:
    """
    Comprehensive monitoring system for System 2 Object Detection Engine
    
    Features:
    - Performance metrics collection
    - Resource usage monitoring
    - Health checks and alerting
    - Analytics and reporting
    """
    
    def __init__(self, 
                 collection_interval: float = 5.0,
                 enable_alerts: bool = True,
                 alert_callbacks: Optional[List[Callable]] = None):
        """
        Initialize monitoring system
        
        Args:
            collection_interval: Seconds between metric collections
            enable_alerts: Whether to enable alerting system
            alert_callbacks: List of functions to call on alerts
        """
        self.collection_interval = collection_interval
        self.enable_alerts = enable_alerts
        self.alert_callbacks = alert_callbacks or []
        
        # Metrics storage
        self.detection_metrics = DetectionMetrics()
        self.system_health = SystemHealthMetrics()
        
        # Historical data
        self.historical_metrics = deque(maxlen=1440)  # 24 hours at 1-minute intervals
        
        # Monitoring state
        self.monitoring_active = False
        self.monitoring_thread = None
        self.start_time = datetime.now()
        
        # Alert tracking
        self.active_alerts = {}
        self.alert_history = deque(maxlen=100)
        
        # Performance analytics
        self.performance_baseline = None
        self.anomaly_threshold = 2.0  # Standard deviations
        
        logger.info("System 2 Monitor initialized")
    
    def start_monitoring(self):
        """Start the monitoring system"""
        if self.monitoring_active:
            logger.warning("Monitoring already active")
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        logger.info("System 2 monitoring started")
    
    def stop_monitoring(self):
        """Stop the monitoring system"""
        self.monitoring_active = False
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5.0)
        
        logger.info("System 2 monitoring stopped")
    
    def record_detection_request(self, 
                                success: bool, 
                                processing_time: float,
                                objects_detected: int = 0,
                                frames_processed: int = 0,
                                confidence_scores: List[float] = None,
                                error: str = None):
        """Record metrics from a detection request"""
        avg_confidence = None
        if confidence_scores:
            avg_confidence = statistics.mean(confidence_scores)
        
        self.detection_metrics.add_request(
            success=success,
            processing_time=processing_time,
            objects_detected=objects_detected,
            frames_processed=frames_processed,
            avg_confidence=avg_confidence,
            error=error
        )
        
        # Check for performance anomalies
        if success:
            self._check_performance_anomalies(processing_time, objects_detected)
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                # Collect system metrics
                self._collect_system_metrics()
                
                # Check for alerts
                if self.enable_alerts:
                    self._check_alerts()
                
                # Store historical data
                self._store_historical_metrics()
                
                time.sleep(self.collection_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(self.collection_interval)
    
    def _collect_system_metrics(self):
        """Collect current system resource metrics"""
        try:
            # CPU and Memory
            if PSUTIL_AVAILABLE:
                self.system_health.cpu_usage = psutil.cpu_percent(interval=None)
                
                memory = psutil.virtual_memory()
                self.system_health.memory_usage_mb = memory.used / (1024 * 1024)
                self.system_health.memory_usage_percent = memory.percent
            
            # GPU metrics
            if GPUTIL_AVAILABLE:
                try:
                    gpus = GPUtil.getGPUs()
                    if gpus:
                        gpu = gpus[0]  # Use first GPU
                        self.system_health.gpu_usage = gpu.load * 100
                        self.system_health.gpu_memory_usage_mb = gpu.memoryUsed
                        self.system_health.gpu_memory_percent = (gpu.memoryUsed / gpu.memoryTotal) * 100
                except Exception as e:
                    logger.debug(f"GPU monitoring error: {e}")
            
            # PyTorch GPU memory if available
            if TORCH_AVAILABLE and torch.cuda.is_available():
                try:
                    gpu_memory_allocated = torch.cuda.memory_allocated() / (1024 * 1024)  # MB
                    gpu_memory_cached = torch.cuda.memory_reserved() / (1024 * 1024)  # MB
                    
                    # Update GPU memory usage if not available from GPUtil
                    if not GPUTIL_AVAILABLE:
                        self.system_health.gpu_memory_usage_mb = gpu_memory_allocated
                except Exception as e:
                    logger.debug(f"PyTorch GPU memory monitoring error: {e}")
        
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
    
    def _check_alerts(self):
        """Check for alert conditions and trigger notifications"""
        current_time = datetime.now()
        new_alerts = []
        
        # CPU Alert
        if self.system_health.cpu_alert:
            alert_key = "high_cpu_usage"
            if alert_key not in self.active_alerts:
                alert = {
                    'type': 'resource',
                    'severity': 'warning',
                    'message': f"High CPU usage: {self.system_health.cpu_usage:.1f}%",
                    'timestamp': current_time.isoformat(),
                    'value': self.system_health.cpu_usage,
                    'threshold': self.system_health.cpu_alert_threshold
                }
                self.active_alerts[alert_key] = alert
                new_alerts.append(alert)
        elif "high_cpu_usage" in self.active_alerts:
            # CPU usage back to normal
            del self.active_alerts["high_cpu_usage"]
        
        # Memory Alert
        if self.system_health.memory_alert:
            alert_key = "high_memory_usage"
            if alert_key not in self.active_alerts:
                alert = {
                    'type': 'resource',
                    'severity': 'warning',
                    'message': f"High memory usage: {self.system_health.memory_usage_percent:.1f}%",
                    'timestamp': current_time.isoformat(),
                    'value': self.system_health.memory_usage_percent,
                    'threshold': self.system_health.memory_alert_threshold
                }
                self.active_alerts[alert_key] = alert
                new_alerts.append(alert)
        elif "high_memory_usage" in self.active_alerts:
            del self.active_alerts["high_memory_usage"]
        
        # GPU Alert
        if self.system_health.gpu_alert:
            alert_key = "high_gpu_usage"
            if alert_key not in self.active_alerts:
                alert = {
                    'type': 'resource',
                    'severity': 'warning',
                    'message': f"High GPU usage: {self.system_health.gpu_usage:.1f}%",
                    'timestamp': current_time.isoformat(),
                    'value': self.system_health.gpu_usage,
                    'threshold': self.system_health.gpu_alert_threshold
                }
                self.active_alerts[alert_key] = alert
                new_alerts.append(alert)
        elif "high_gpu_usage" in self.active_alerts:
            del self.active_alerts["high_gpu_usage"]
        
        # Performance Alerts
        if self.detection_metrics.success_rate < 90.0 and self.detection_metrics.total_requests > 10:
            alert_key = "low_success_rate"
            if alert_key not in self.active_alerts:
                alert = {
                    'type': 'performance',
                    'severity': 'critical',
                    'message': f"Low success rate: {self.detection_metrics.success_rate:.1f}%",
                    'timestamp': current_time.isoformat(),
                    'value': self.detection_metrics.success_rate,
                    'threshold': 90.0
                }
                self.active_alerts[alert_key] = alert
                new_alerts.append(alert)
        elif "low_success_rate" in self.active_alerts:
            if self.detection_metrics.success_rate >= 95.0:
                del self.active_alerts["low_success_rate"]
        
        # Trigger alert callbacks
        for alert in new_alerts:
            self.alert_history.append(alert)
            logger.warning(f"ALERT: {alert['message']}")
            
            for callback in self.alert_callbacks:
                try:
                    callback(alert)
                except Exception as e:
                    logger.error(f"Alert callback error: {e}")
    
    def _check_performance_anomalies(self, processing_time: float, objects_detected: int):
        """Check for performance anomalies using statistical analysis"""
        try:
            # Only check after sufficient data
            if len(self.detection_metrics.processing_times) < 20:
                return
            
            # Calculate z-score for processing time
            times = list(self.detection_metrics.processing_times)
            mean_time = statistics.mean(times)
            stdev_time = statistics.stdev(times) if len(times) > 1 else 0
            
            if stdev_time > 0:
                z_score = abs(processing_time - mean_time) / stdev_time
                
                if z_score > self.anomaly_threshold:
                    alert = {
                        'type': 'anomaly',
                        'severity': 'warning',
                        'message': f"Processing time anomaly: {processing_time:.2f}s (z-score: {z_score:.2f})",
                        'timestamp': datetime.now().isoformat(),
                        'value': processing_time,
                        'mean': mean_time,
                        'z_score': z_score
                    }
                    
                    self.alert_history.append(alert)
                    logger.warning(f"ANOMALY: {alert['message']}")
        
        except Exception as e:
            logger.debug(f"Anomaly detection error: {e}")
    
    def _store_historical_metrics(self):
        """Store current metrics for historical analysis"""
        timestamp = datetime.now()
        
        metrics_snapshot = {
            'timestamp': timestamp.isoformat(),
            'detection_metrics': {
                'total_requests': self.detection_metrics.total_requests,
                'success_rate': self.detection_metrics.success_rate,
                'avg_processing_time': self.detection_metrics.avg_processing_time,
                'avg_detections': self.detection_metrics.avg_detections_per_request,
                'avg_confidence': self.detection_metrics.avg_confidence
            },
            'system_health': {
                'cpu_usage': self.system_health.cpu_usage,
                'memory_usage_percent': self.system_health.memory_usage_percent,
                'memory_usage_mb': self.system_health.memory_usage_mb,
                'gpu_usage': self.system_health.gpu_usage,
                'gpu_memory_usage_mb': self.system_health.gpu_memory_usage_mb
            },
            'active_alerts_count': len(self.active_alerts)
        }
        
        self.historical_metrics.append(metrics_snapshot)
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive dashboard data"""
        uptime = datetime.now() - self.start_time
        
        # Recent performance trend
        recent_times = list(self.detection_metrics.processing_times)[-10:]
        performance_trend = "stable"
        if len(recent_times) >= 5:
            first_half_avg = statistics.mean(recent_times[:len(recent_times)//2])
            second_half_avg = statistics.mean(recent_times[len(recent_times)//2:])
            
            if second_half_avg > first_half_avg * 1.2:
                performance_trend = "degrading"
            elif second_half_avg < first_half_avg * 0.8:
                performance_trend = "improving"
        
        return {
            'system_info': {
                'system_id': '02',
                'system_name': 'Object Detection Engine',
                'uptime_seconds': uptime.total_seconds(),
                'uptime_formatted': str(uptime).split('.')[0],
                'status': 'healthy' if len(self.active_alerts) == 0 else 'alert'
            },
            'detection_metrics': {
                'total_requests': self.detection_metrics.total_requests,
                'successful_requests': self.detection_metrics.successful_requests,
                'failed_requests': self.detection_metrics.failed_requests,
                'success_rate': round(self.detection_metrics.success_rate, 2),
                'avg_processing_time': round(self.detection_metrics.avg_processing_time, 3),
                'total_objects_detected': self.detection_metrics.total_objects_detected,
                'total_frames_processed': self.detection_metrics.total_frames_processed,
                'avg_detections_per_request': round(self.detection_metrics.avg_detections_per_request, 2),
                'avg_confidence': round(self.detection_metrics.avg_confidence, 3),
                'performance_trend': performance_trend
            },
            'system_resources': {
                'cpu_usage': round(self.system_health.cpu_usage, 1),
                'memory_usage_percent': round(self.system_health.memory_usage_percent, 1),
                'memory_usage_mb': round(self.system_health.memory_usage_mb, 1),
                'gpu_usage': round(self.system_health.gpu_usage, 1),
                'gpu_memory_usage_mb': round(self.system_health.gpu_memory_usage_mb, 1),
                'gpu_memory_percent': round(self.system_health.gpu_memory_percent, 1)
            },
            'alerts': {
                'active_alerts': list(self.active_alerts.values()),
                'recent_alerts': list(self.alert_history)[-5:],
                'total_alerts': len(self.alert_history)
            },
            'error_summary': {
                'error_types': dict(self.detection_metrics.error_counts),
                'recent_errors': list(self.detection_metrics.last_errors)[-3:]
            },
            'performance_history': list(self.historical_metrics)[-60:],  # Last 60 data points
            'recommendations': self._generate_recommendations()
        }
    
    def _generate_recommendations(self) -> List[Dict[str, str]]:
        """Generate performance optimization recommendations"""
        recommendations = []
        
        # Success rate recommendations
        if self.detection_metrics.success_rate < 95.0 and self.detection_metrics.total_requests > 10:
            recommendations.append({
                'type': 'performance',
                'priority': 'high',
                'message': f"Success rate is {self.detection_metrics.success_rate:.1f}%. Check error logs and consider adjusting confidence thresholds."
            })
        
        # Processing time recommendations
        if self.detection_metrics.avg_processing_time > 30.0:
            recommendations.append({
                'type': 'performance',
                'priority': 'medium',
                'message': f"Average processing time is {self.detection_metrics.avg_processing_time:.1f}s. Consider reducing input resolution or using a smaller model."
            })
        
        # Resource recommendations
        if self.system_health.memory_usage_percent > 75.0:
            recommendations.append({
                'type': 'resource',
                'priority': 'medium',
                'message': f"Memory usage is {self.system_health.memory_usage_percent:.1f}%. Consider implementing memory cleanup or reducing batch size."
            })
        
        if self.system_health.gpu_usage > 85.0:
            recommendations.append({
                'type': 'resource',
                'priority': 'medium',
                'message': f"GPU usage is {self.system_health.gpu_usage:.1f}%. Consider scaling to multiple GPUs or optimizing model inference."
            })
        
        # Confidence recommendations
        if self.detection_metrics.avg_confidence < 0.5:
            recommendations.append({
                'type': 'quality',
                'priority': 'low',
                'message': f"Average confidence is {self.detection_metrics.avg_confidence:.3f}. Consider adjusting detection thresholds or improving input quality."
            })
        
        return recommendations
    
    def export_metrics(self, file_path: str = None) -> Dict[str, Any]:
        """Export all metrics to JSON file"""
        if file_path is None:
            file_path = f"system_02_metrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        export_data = self.get_dashboard_data()
        
        try:
            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)
            
            logger.info(f"Metrics exported to: {file_path}")
            return export_data
        
        except Exception as e:
            logger.error(f"Failed to export metrics: {e}")
            raise
    
    def reset_metrics(self):
        """Reset all metrics (useful for testing)"""
        self.detection_metrics = DetectionMetrics()
        self.active_alerts.clear()
        self.alert_history.clear()
        self.historical_metrics.clear()
        
        logger.info("All metrics reset")

# Global monitor instance
_monitor_instance = None

def get_monitor() -> System02Monitor:
    """Get the global monitor instance"""
    global _monitor_instance
    if _monitor_instance is None:
        _monitor_instance = System02Monitor()
    return _monitor_instance

def start_monitoring():
    """Start the global monitoring system"""
    monitor = get_monitor()
    monitor.start_monitoring()

def stop_monitoring():
    """Stop the global monitoring system"""
    monitor = get_monitor()
    monitor.stop_monitoring()

def record_detection(success: bool, processing_time: float, **kwargs):
    """Record a detection event in the global monitor"""
    monitor = get_monitor()
    monitor.record_detection_request(success, processing_time, **kwargs)

def get_dashboard() -> Dict[str, Any]:
    """Get dashboard data from the global monitor"""
    monitor = get_monitor()
    return monitor.get_dashboard_data()

# Example alert callback
def email_alert_callback(alert: Dict[str, Any]):
    """Example alert callback that would send email notifications"""
    # This is a placeholder - implement actual email sending
    logger.info(f"EMAIL ALERT: {alert['message']}")

def webhook_alert_callback(alert: Dict[str, Any]):
    """Example alert callback that would send webhook notifications"""
    # This is a placeholder - implement actual webhook sending
    logger.info(f"WEBHOOK ALERT: {alert['message']}")

if __name__ == "__main__":
    # Demo usage
    logging.basicConfig(level=logging.INFO)
    
    monitor = System02Monitor(
        collection_interval=2.0,
        alert_callbacks=[email_alert_callback, webhook_alert_callback]
    )
    
    monitor.start_monitoring()
    
    # Simulate some detection requests
    import random
    
    for i in range(10):
        success = random.choice([True, True, True, False])  # 75% success rate
        processing_time = random.uniform(0.5, 3.0)
        objects_detected = random.randint(0, 10) if success else 0
        confidence_scores = [random.uniform(0.3, 0.95) for _ in range(objects_detected)]
        error = "Model loading failed" if not success else None
        
        monitor.record_detection_request(
            success=success,
            processing_time=processing_time,
            objects_detected=objects_detected,
            confidence_scores=confidence_scores,
            error=error
        )
        
        time.sleep(1)
    
    # Get dashboard data
    dashboard = monitor.get_dashboard_data()
    print("Dashboard Data:")
    print(json.dumps(dashboard, indent=2, default=str))
    
    monitor.stop_monitoring()