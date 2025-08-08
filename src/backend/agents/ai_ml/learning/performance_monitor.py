"""
Performance Monitor
===================

Monitors and tracks model performance metrics over time.
"""

from typing import Dict, List, Any, Optional, Tuple, Union
import numpy as np
from datetime import datetime, timedelta
from collections import defaultdict, deque
import json
from pathlib import Path
import threading
import time

import logging

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """Monitors model performance and detects degradation."""
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize performance monitor.
        
        Args:
            config_path: Path to monitor configuration
        """
        self.config_path = config_path or Path("config/performance_monitor.json")
        self.config = self._load_config()
        
        # Model metrics storage
        self.model_metrics = defaultdict(lambda: {
            'predictions': deque(maxlen=10000),
            'actuals': deque(maxlen=10000),
            'timestamps': deque(maxlen=10000),
            'latencies': deque(maxlen=1000),
            'errors': deque(maxlen=100),
            'resource_usage': deque(maxlen=1000)
        })
        
        # Baseline metrics
        self.baseline_metrics = {}
        
        # Alert thresholds
        self.alert_thresholds = self.config.get('alert_thresholds', {})
        
        # Performance history
        self.performance_history = defaultdict(list)
        
        # Real-time metrics
        self.realtime_metrics = defaultdict(lambda: {
            'requests_per_minute': 0,
            'avg_latency_ms': 0,
            'error_rate': 0,
            'resource_usage': {}
        })
        
        # Alert callbacks
        self.alert_callbacks = []
        
        # Thread safety
        self.lock = threading.Lock()
        
        # Monitoring thread
        self.monitoring_thread = None
        self.stop_monitoring = threading.Event()
        
        # Start monitoring
        self._start_monitoring()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load monitor configuration."""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                return json.load(f)
        
        # Default configuration
        return {
            'monitoring_interval_seconds': 60,
            'metrics_retention_days': 30,
            'alert_thresholds': {
                'latency_ms': 1000,
                'error_rate': 0.05,
                'accuracy_drop': 0.1,
                'memory_usage_gb': 8,
                'gpu_usage_percent': 90
            },
            'baseline_update_interval_hours': 24,
            'anomaly_detection': {
                'enabled': True,
                'sensitivity': 'medium',
                'methods': ['statistical', 'trend']
            }
        }
    
    def register_model(self, model_name: str, baseline_metrics: Optional[Dict[str, float]] = None):
        """
        Register a model for monitoring.
        
        Args:
            model_name: Model identifier
            baseline_metrics: Optional baseline performance metrics
        """
        with self.lock:
            if baseline_metrics:
                self.baseline_metrics[model_name] = baseline_metrics
            else:
                # Initialize with default baseline
                self.baseline_metrics[model_name] = {
                    'accuracy': 0.0,
                    'precision': 0.0,
                    'recall': 0.0,
                    'f1_score': 0.0,
                    'latency_ms': 0.0
                }
            
            logger.info(f"Registered model '{model_name}' for performance monitoring")
    
    def record_prediction(self,
                         model_name: str,
                         prediction: Any,
                         actual: Optional[Any] = None,
                         latency_ms: Optional[float] = None,
                         metadata: Optional[Dict[str, Any]] = None):
        """
        Record a model prediction for monitoring.
        
        Args:
            model_name: Model identifier
            prediction: Model prediction
            actual: Actual value (if available)
            latency_ms: Prediction latency in milliseconds
            metadata: Additional metadata
        """
        with self.lock:
            metrics = self.model_metrics[model_name]
            
            # Store prediction data
            metrics['predictions'].append(prediction)
            if actual is not None:
                metrics['actuals'].append(actual)
            metrics['timestamps'].append(datetime.now())
            
            if latency_ms is not None:
                metrics['latencies'].append(latency_ms)
            
            # Update real-time metrics
            self._update_realtime_metrics(model_name, latency_ms)
            
            # Check for performance issues
            if len(metrics['predictions']) > 100:
                self._check_performance_alerts(model_name)
    
    def record_error(self,
                    model_name: str,
                    error_type: str,
                    error_message: str,
                    metadata: Optional[Dict[str, Any]] = None):
        """
        Record a model error.
        
        Args:
            model_name: Model identifier
            error_type: Type of error
            error_message: Error message
            metadata: Additional metadata
        """
        with self.lock:
            error_data = {
                'timestamp': datetime.now(),
                'type': error_type,
                'message': error_message,
                'metadata': metadata or {}
            }
            
            self.model_metrics[model_name]['errors'].append(error_data)
            
            # Update error rate
            self._update_error_rate(model_name)
            
            # Check for error alerts
            self._check_error_alerts(model_name)
    
    def record_resource_usage(self,
                            model_name: str,
                            cpu_percent: float,
                            memory_mb: float,
                            gpu_percent: Optional[float] = None,
                            gpu_memory_mb: Optional[float] = None):
        """
        Record resource usage for a model.
        
        Args:
            model_name: Model identifier
            cpu_percent: CPU usage percentage
            memory_mb: Memory usage in MB
            gpu_percent: GPU usage percentage
            gpu_memory_mb: GPU memory usage in MB
        """
        with self.lock:
            usage_data = {
                'timestamp': datetime.now(),
                'cpu_percent': cpu_percent,
                'memory_mb': memory_mb,
                'gpu_percent': gpu_percent,
                'gpu_memory_mb': gpu_memory_mb
            }
            
            self.model_metrics[model_name]['resource_usage'].append(usage_data)
            
            # Update real-time resource metrics
            self.realtime_metrics[model_name]['resource_usage'] = {
                'cpu_percent': cpu_percent,
                'memory_gb': memory_mb / 1024,
                'gpu_percent': gpu_percent,
                'gpu_memory_gb': gpu_memory_mb / 1024 if gpu_memory_mb else None
            }
            
            # Check resource alerts
            self._check_resource_alerts(model_name, usage_data)
    
    def record_feedback(self,
                       model_name: str,
                       prediction: Any,
                       actual: Any,
                       metadata: Optional[Dict[str, Any]] = None):
        """
        Record user feedback on model predictions.
        
        Args:
            model_name: Model identifier
            prediction: Model prediction
            actual: Actual/corrected value
            metadata: Additional metadata
        """
        with self.lock:
            # Update actuals for previous predictions
            metrics = self.model_metrics[model_name]
            
            # Find matching prediction and update
            # This is simplified - in practice would use better matching
            if metrics['predictions']:
                metrics['actuals'].append(actual)
                
                # Calculate accuracy metrics
                self._update_accuracy_metrics(model_name)
    
    def get_model_metrics(self, model_name: str) -> Dict[str, Any]:
        """
        Get current metrics for a model.
        
        Args:
            model_name: Model identifier
            
        Returns:
            Current performance metrics
        """
        with self.lock:
            metrics = self.model_metrics[model_name]
            
            # Calculate current metrics
            current_metrics = self._calculate_current_metrics(model_name)
            
            # Add baseline comparison
            if model_name in self.baseline_metrics:
                baseline = self.baseline_metrics[model_name]
                current_metrics['baseline_comparison'] = {
                    metric: {
                        'baseline': baseline.get(metric, 0),
                        'current': current_metrics.get(metric, 0),
                        'change': current_metrics.get(metric, 0) - baseline.get(metric, 0)
                    }
                    for metric in baseline
                }
            
            # Add real-time metrics
            current_metrics['realtime'] = dict(self.realtime_metrics[model_name])
            
            return current_metrics
    
    def _calculate_current_metrics(self, model_name: str) -> Dict[str, float]:
        """Calculate current performance metrics."""
        metrics = self.model_metrics[model_name]
        
        result = {
            'total_predictions': len(metrics['predictions']),
            'total_errors': len(metrics['errors'])
        }
        
        # Latency metrics
        if metrics['latencies']:
            latencies = list(metrics['latencies'])
            result.update({
                'avg_latency_ms': np.mean(latencies),
                'p50_latency_ms': np.percentile(latencies, 50),
                'p95_latency_ms': np.percentile(latencies, 95),
                'p99_latency_ms': np.percentile(latencies, 99)
            })
        
        # Accuracy metrics (if actuals available)
        if len(metrics['actuals']) >= len(metrics['predictions']) * 0.1:  # At least 10% labeled
            accuracy_metrics = self._calculate_accuracy_metrics(
                list(metrics['predictions'][-1000:]),  # Last 1000
                list(metrics['actuals'][-1000:])
            )
            result.update(accuracy_metrics)
        
        # Error rate
        recent_timestamps = [t for t in metrics['timestamps'] if t > datetime.now() - timedelta(minutes=5)]
        recent_errors = [e for e in metrics['errors'] if e['timestamp'] > datetime.now() - timedelta(minutes=5)]
        
        if recent_timestamps:
            result['error_rate'] = len(recent_errors) / len(recent_timestamps)
        
        # Resource usage
        if metrics['resource_usage']:
            recent_usage = list(metrics['resource_usage'])[-10:]  # Last 10 readings
            result['avg_cpu_percent'] = np.mean([u['cpu_percent'] for u in recent_usage])
            result['avg_memory_gb'] = np.mean([u['memory_mb'] / 1024 for u in recent_usage])
            
            gpu_usages = [u['gpu_percent'] for u in recent_usage if u['gpu_percent'] is not None]
            if gpu_usages:
                result['avg_gpu_percent'] = np.mean(gpu_usages)
        
        # Get baseline score
        if model_name in self.baseline_metrics:
            baseline_score = self.baseline_metrics[model_name].get('accuracy', 0.5)
        else:
            baseline_score = 0.5
        
        result['baseline_score'] = baseline_score
        result['current_score'] = result.get('accuracy', baseline_score)
        
        return result
    
    def _calculate_accuracy_metrics(self, predictions: List, actuals: List) -> Dict[str, float]:
        """Calculate accuracy metrics from predictions and actuals."""
        # Simplified calculation - in practice would handle different types
        if not predictions or not actuals or len(predictions) != len(actuals):
            return {}
        
        # Convert to numpy arrays for easier calculation
        preds = np.array(predictions)
        acts = np.array(actuals)
        
        # Binary classification metrics (simplified)
        try:
            # Accuracy
            accuracy = np.mean(preds == acts)
            
            # Precision, recall, F1 (for binary)
            true_positives = np.sum((preds == 1) & (acts == 1))
            false_positives = np.sum((preds == 1) & (acts == 0))
            false_negatives = np.sum((preds == 0) & (acts == 1))
            
            precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
            recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
            f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
            
            return {
                'accuracy': float(accuracy),
                'precision': float(precision),
                'recall': float(recall),
                'f1_score': float(f1_score)
            }
        except Exception as e:
            logger.error(f"Error calculating accuracy metrics: {e}")
            return {}
    
    def _update_realtime_metrics(self, model_name: str, latency_ms: Optional[float]):
        """Update real-time metrics."""
        realtime = self.realtime_metrics[model_name]
        
        # Update request rate (simplified - counts in last minute)
        recent_count = sum(
            1 for t in self.model_metrics[model_name]['timestamps']
            if t > datetime.now() - timedelta(minutes=1)
        )
        realtime['requests_per_minute'] = recent_count
        
        # Update average latency
        if latency_ms is not None:
            recent_latencies = list(self.model_metrics[model_name]['latencies'])[-100:]
            if recent_latencies:
                realtime['avg_latency_ms'] = np.mean(recent_latencies)
    
    def _update_error_rate(self, model_name: str):
        """Update error rate metric."""
        metrics = self.model_metrics[model_name]
        realtime = self.realtime_metrics[model_name]
        
        # Calculate error rate in last 5 minutes
        cutoff_time = datetime.now() - timedelta(minutes=5)
        
        recent_requests = sum(1 for t in metrics['timestamps'] if t > cutoff_time)
        recent_errors = sum(1 for e in metrics['errors'] if e['timestamp'] > cutoff_time)
        
        if recent_requests > 0:
            realtime['error_rate'] = recent_errors / recent_requests
    
    def _update_accuracy_metrics(self, model_name: str):
        """Update accuracy metrics based on feedback."""
        metrics = self.model_metrics[model_name]
        
        # Calculate accuracy on recent predictions with actuals
        if len(metrics['actuals']) >= 100:
            accuracy_metrics = self._calculate_accuracy_metrics(
                list(metrics['predictions'][-100:]),
                list(metrics['actuals'][-100:])
            )
            
            # Store in history
            self.performance_history[model_name].append({
                'timestamp': datetime.now(),
                'metrics': accuracy_metrics
            })
    
    def _check_performance_alerts(self, model_name: str):
        """Check for performance degradation alerts."""
        current_metrics = self._calculate_current_metrics(model_name)
        baseline = self.baseline_metrics.get(model_name, {})
        
        alerts = []
        
        # Check accuracy drop
        if 'accuracy' in current_metrics and 'accuracy' in baseline:
            accuracy_drop = baseline['accuracy'] - current_metrics['accuracy']
            if accuracy_drop > self.alert_thresholds.get('accuracy_drop', 0.1):
                alerts.append({
                    'type': 'accuracy_degradation',
                    'severity': 'high',
                    'message': f"Accuracy dropped by {accuracy_drop:.2%}",
                    'current_value': current_metrics['accuracy'],
                    'baseline_value': baseline['accuracy']
                })
        
        # Check latency increase
        if 'avg_latency_ms' in current_metrics:
            if current_metrics['avg_latency_ms'] > self.alert_thresholds.get('latency_ms', 1000):
                alerts.append({
                    'type': 'high_latency',
                    'severity': 'medium',
                    'message': f"Average latency {current_metrics['avg_latency_ms']:.0f}ms exceeds threshold",
                    'current_value': current_metrics['avg_latency_ms'],
                    'threshold': self.alert_thresholds['latency_ms']
                })
        
        # Trigger alerts
        for alert in alerts:
            self._trigger_alert(model_name, alert)
    
    def _check_error_alerts(self, model_name: str):
        """Check for error rate alerts."""
        error_rate = self.realtime_metrics[model_name]['error_rate']
        
        if error_rate > self.alert_thresholds.get('error_rate', 0.05):
            alert = {
                'type': 'high_error_rate',
                'severity': 'high',
                'message': f"Error rate {error_rate:.2%} exceeds threshold",
                'current_value': error_rate,
                'threshold': self.alert_thresholds['error_rate']
            }
            
            self._trigger_alert(model_name, alert)
    
    def _check_resource_alerts(self, model_name: str, usage_data: Dict[str, Any]):
        """Check for resource usage alerts."""
        alerts = []
        
        # Check memory usage
        memory_gb = usage_data['memory_mb'] / 1024
        if memory_gb > self.alert_thresholds.get('memory_usage_gb', 8):
            alerts.append({
                'type': 'high_memory_usage',
                'severity': 'medium',
                'message': f"Memory usage {memory_gb:.1f}GB exceeds threshold",
                'current_value': memory_gb,
                'threshold': self.alert_thresholds['memory_usage_gb']
            })
        
        # Check GPU usage
        if usage_data['gpu_percent'] is not None:
            if usage_data['gpu_percent'] > self.alert_thresholds.get('gpu_usage_percent', 90):
                alerts.append({
                    'type': 'high_gpu_usage',
                    'severity': 'low',
                    'message': f"GPU usage {usage_data['gpu_percent']:.0f}% exceeds threshold",
                    'current_value': usage_data['gpu_percent'],
                    'threshold': self.alert_thresholds['gpu_usage_percent']
                })
        
        # Trigger alerts
        for alert in alerts:
            self._trigger_alert(model_name, alert)
    
    def _trigger_alert(self, model_name: str, alert: Dict[str, Any]):
        """Trigger an alert."""
        alert['model_name'] = model_name
        alert['timestamp'] = datetime.now()
        
        logger.warning(
            f"Performance alert for {model_name}: "
            f"{alert['type']} - {alert['message']}"
        )
        
        # Call registered callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
    
    def register_alert_callback(self, callback: callable):
        """Register a callback for performance alerts."""
        self.alert_callbacks.append(callback)
    
    def _start_monitoring(self):
        """Start the monitoring thread."""
        self.stop_monitoring.clear()
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            name="PerformanceMonitor"
        )
        self.monitoring_thread.daemon = True
        self.monitoring_thread.start()
    
    def _monitoring_loop(self):
        """Main monitoring loop."""
        while not self.stop_monitoring.is_set():
            try:
                # Periodic tasks
                self._cleanup_old_metrics()
                self._update_baselines()
                self._detect_anomalies()
                
                # Sleep
                self.stop_monitoring.wait(
                    timeout=self.config['monitoring_interval_seconds']
                )
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
    
    def _cleanup_old_metrics(self):
        """Clean up old metrics based on retention policy."""
        retention_days = self.config.get('metrics_retention_days', 30)
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        with self.lock:
            # Clean performance history
            for model_name in list(self.performance_history.keys()):
                self.performance_history[model_name] = [
                    h for h in self.performance_history[model_name]
                    if h['timestamp'] > cutoff_date
                ]
    
    def _update_baselines(self):
        """Periodically update baseline metrics."""
        # Check if update is due
        update_interval = timedelta(
            hours=self.config.get('baseline_update_interval_hours', 24)
        )
        
        for model_name in self.model_metrics:
            if model_name not in self.baseline_metrics:
                continue
            
            # Get recent performance
            recent_history = [
                h for h in self.performance_history[model_name]
                if h['timestamp'] > datetime.now() - update_interval
            ]
            
            if len(recent_history) >= 10:
                # Calculate new baseline as average of recent good performance
                new_baseline = {}
                
                for metric in ['accuracy', 'precision', 'recall', 'f1_score']:
                    values = [h['metrics'].get(metric, 0) for h in recent_history]
                    if values:
                        # Use 75th percentile as baseline (optimistic)
                        new_baseline[metric] = float(np.percentile(values, 75))
                
                # Update baseline
                self.baseline_metrics[model_name].update(new_baseline)
                
                logger.info(f"Updated baseline for {model_name}: {new_baseline}")
    
    def _detect_anomalies(self):
        """Detect anomalies in model performance."""
        if not self.config.get('anomaly_detection', {}).get('enabled', True):
            return
        
        for model_name in self.model_metrics:
            try:
                self._detect_model_anomalies(model_name)
            except Exception as e:
                logger.error(f"Error detecting anomalies for {model_name}: {e}")
    
    def _detect_model_anomalies(self, model_name: str):
        """Detect anomalies for a specific model."""
        metrics = self.model_metrics[model_name]
        
        # Statistical anomaly detection on latencies
        if len(metrics['latencies']) >= 100:
            latencies = np.array(list(metrics['latencies']))
            
            # Calculate z-scores
            mean_latency = np.mean(latencies)
            std_latency = np.std(latencies)
            
            if std_latency > 0:
                recent_latencies = latencies[-10:]
                z_scores = (recent_latencies - mean_latency) / std_latency
                
                # Check for anomalies (z-score > 3)
                anomalies = np.abs(z_scores) > 3
                
                if np.any(anomalies):
                    alert = {
                        'type': 'latency_anomaly',
                        'severity': 'medium',
                        'message': f"Anomalous latency detected: {recent_latencies[anomalies].tolist()}ms",
                        'z_scores': z_scores[anomalies].tolist()
                    }
                    
                    self._trigger_alert(model_name, alert)
    
    def get_performance_report(self, 
                             model_name: Optional[str] = None,
                             days: int = 7) -> Dict[str, Any]:
        """
        Generate performance report.
        
        Args:
            model_name: Model to report on (None for all)
            days: Number of days to include
            
        Returns:
            Performance report
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        
        report = {
            'report_date': datetime.now().isoformat(),
            'period_days': days,
            'models': {}
        }
        
        models_to_report = [model_name] if model_name else list(self.model_metrics.keys())
        
        for model in models_to_report:
            # Get current metrics
            current_metrics = self.get_model_metrics(model)
            
            # Get historical data
            history = [
                h for h in self.performance_history[model]
                if h['timestamp'] > cutoff_date
            ]
            
            # Calculate trends
            trends = {}
            if history:
                for metric in ['accuracy', 'precision', 'recall', 'f1_score']:
                    values = [h['metrics'].get(metric, 0) for h in history]
                    if len(values) >= 2:
                        # Simple linear trend
                        x = np.arange(len(values))
                        if np.std(values) > 0:
                            trend = np.polyfit(x, values, 1)[0]
                            trends[metric] = 'improving' if trend > 0 else 'degrading'
                        else:
                            trends[metric] = 'stable'
            
            # Count alerts
            recent_alerts = sum(
                1 for callback_args in self.alert_callbacks
                if callback_args[0].get('model_name') == model and
                callback_args[0].get('timestamp', datetime.min) > cutoff_date
            )
            
            report['models'][model] = {
                'current_metrics': current_metrics,
                'trends': trends,
                'total_predictions': current_metrics.get('total_predictions', 0),
                'total_errors': current_metrics.get('total_errors', 0),
                'alerts_triggered': recent_alerts,
                'baseline_metrics': self.baseline_metrics.get(model, {}),
                'performance_score': self._calculate_performance_score(current_metrics)
            }
        
        return report
    
    def _calculate_performance_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate overall performance score (0-1)."""
        score_components = []
        
        # Accuracy component
        if 'accuracy' in metrics:
            score_components.append(metrics['accuracy'])
        
        # Latency component (inverted)
        if 'avg_latency_ms' in metrics:
            # Normalize latency (lower is better)
            max_acceptable_latency = 1000  # 1 second
            latency_score = max(0, 1 - metrics['avg_latency_ms'] / max_acceptable_latency)
            score_components.append(latency_score)
        
        # Error rate component (inverted)
        if 'error_rate' in metrics:
            score_components.append(1 - metrics['error_rate'])
        
        # Average all components
        if score_components:
            return float(np.mean(score_components))
        
        return 0.5  # Default neutral score
    
    def stop(self):
        """Stop the performance monitor."""
        self.stop_monitoring.set()
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)