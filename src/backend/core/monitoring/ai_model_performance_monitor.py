"""
AI Model Performance Monitoring System - Checkpoint 15.2.1
==========================================================

Implements comprehensive AI model performance monitoring with real-time metrics collection,
model-specific performance dashboards, trend analysis, capacity planning, and performance
anomaly detection with alerting.

This system monitors all AI operations across Edge Functions and provides granular
insights into model performance, prediction quality, and resource utilization.
"""

import asyncio
import logging
import time
import statistics
import json
from typing import Dict, Any, Optional, List, Callable, Union, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import threading
from collections import deque, defaultdict
import numpy as np
from pathlib import Path
import pickle
import psutil
import gc

# Import base performance monitoring
from ..ai_bridge.performance_monitor import (
    PerformanceMonitor, MetricDataPoint, AlertSeverity, MetricType,
    PerformanceAlert, PerformanceThreshold
)

logger = logging.getLogger(__name__)


class AIModelType(Enum):
    """Types of AI models being monitored."""
    VIRAL_PREDICTION = "viral_prediction"
    PATTERN_RECOGNITION = "pattern_recognition"
    CONTENT_MODERATION = "content_moderation"
    VIDEO_PROCESSING = "video_processing"
    ML_INFERENCE = "ml_inference"
    ADAPTIVE_LEARNING = "adaptive_learning"
    BATCH_PROCESSING = "batch_processing"
    AI_ANALYTICS = "ai_analytics"
    FACE_EMOTION = "face_emotion"
    AUDIO_INTELLIGENCE = "audio_intelligence"


class PerformanceMetricType(Enum):
    """AI-specific performance metric types."""
    PREDICTION_LATENCY = "prediction_latency"
    MODEL_LOAD_TIME = "model_load_time"
    INFERENCE_THROUGHPUT = "inference_throughput"
    PREDICTION_CONFIDENCE = "prediction_confidence"
    MODEL_ACCURACY = "model_accuracy"
    RESOURCE_EFFICIENCY = "resource_efficiency"
    MEMORY_UTILIZATION = "memory_utilization"
    GPU_UTILIZATION = "gpu_utilization"
    CACHE_PERFORMANCE = "cache_performance"
    ERROR_RATE = "error_rate"
    QUEUE_PROCESSING_TIME = "queue_processing_time"


class PerformanceCategory(Enum):
    """Performance monitoring categories."""
    LATENCY = "latency"
    ACCURACY = "accuracy"
    THROUGHPUT = "throughput"
    RESOURCE_USAGE = "resource_usage"
    ERROR_HANDLING = "error_handling"
    SCALABILITY = "scalability"


@dataclass
class AIModelPerformanceMetric:
    """AI model-specific performance metric."""
    model_type: AIModelType
    metric_type: PerformanceMetricType
    category: PerformanceCategory
    timestamp: datetime
    value: float
    model_version: str
    edge_function: str
    request_id: Optional[str] = None
    input_size: Optional[int] = None
    batch_size: Optional[int] = None
    model_configuration: Dict[str, Any] = field(default_factory=dict)
    execution_context: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ModelPerformanceProfile:
    """Performance profile for a specific AI model."""
    model_type: AIModelType
    model_version: str
    edge_function: str
    baseline_metrics: Dict[PerformanceMetricType, float] = field(default_factory=dict)
    performance_targets: Dict[PerformanceMetricType, float] = field(default_factory=dict)
    sla_thresholds: Dict[PerformanceMetricType, Tuple[float, float, float]] = field(default_factory=dict)  # warning, error, critical
    optimization_recommendations: List[str] = field(default_factory=list)
    last_updated: datetime = field(default_factory=datetime.now)


@dataclass
class PerformanceTrendAnalysis:
    """Trend analysis for AI model performance."""
    model_type: AIModelType
    metric_type: PerformanceMetricType
    trend_direction: str  # improving, stable, degrading, critical
    slope: float
    r_squared: float
    volatility: float
    prediction_1h: float
    prediction_24h: float
    prediction_7d: float
    data_points: int
    analysis_window_hours: int
    confidence_level: float
    anomaly_score: float = 0.0


@dataclass
class ModelPerformanceDashboardData:
    """Dashboard data for AI model performance."""
    model_type: AIModelType
    edge_function: str
    current_metrics: Dict[PerformanceMetricType, float]
    trend_analysis: Dict[PerformanceMetricType, PerformanceTrendAnalysis]
    performance_score: float  # 0-100
    health_status: str  # healthy, warning, error, critical
    active_alerts: List[PerformanceAlert]
    capacity_utilization: Dict[str, float]
    optimization_opportunities: List[str]
    last_updated: datetime


class AIModelPerformanceAggregator:
    """Advanced aggregator for AI model performance metrics."""
    
    def __init__(self, max_data_points: int = 50000):
        self.max_data_points = max_data_points
        self.metrics: Dict[str, deque[AIModelPerformanceMetric]] = defaultdict(
            lambda: deque(maxlen=max_data_points)
        )
        self.model_profiles: Dict[str, ModelPerformanceProfile] = {}
        self._lock = threading.Lock()
        
        # Initialize default model profiles
        self._initialize_model_profiles()
    
    def add_metric(self, metric: AIModelPerformanceMetric):
        """Add an AI model performance metric."""
        metric_key = self._get_metric_key(metric)
        
        with self._lock:
            self.metrics[metric_key].append(metric)
            
            # Update model profile
            profile_key = f"{metric.model_type.value}:{metric.model_version}:{metric.edge_function}"
            if profile_key not in self.model_profiles:
                self._create_model_profile(metric)
    
    def get_model_metrics(self, 
                         model_type: AIModelType,
                         edge_function: str,
                         metric_type: Optional[PerformanceMetricType] = None,
                         time_window_hours: int = 24) -> List[AIModelPerformanceMetric]:
        """Get metrics for a specific model."""
        cutoff_time = datetime.now() - timedelta(hours=time_window_hours)
        
        with self._lock:
            all_metrics = []
            for key, metrics in self.metrics.items():
                if model_type.value in key and edge_function in key:
                    if metric_type is None or metric_type.value in key:
                        filtered_metrics = [
                            m for m in metrics 
                            if m.timestamp >= cutoff_time
                        ]
                        all_metrics.extend(filtered_metrics)
            
            return sorted(all_metrics, key=lambda x: x.timestamp)
    
    def get_aggregated_performance(self,
                                 model_type: AIModelType,
                                 edge_function: str,
                                 metric_type: PerformanceMetricType,
                                 time_window_hours: int = 1) -> Dict[str, float]:
        """Get aggregated performance metrics."""
        metrics = self.get_model_metrics(model_type, edge_function, metric_type, time_window_hours)
        
        if not metrics:
            return {}
        
        values = [m.value for m in metrics]
        
        aggregated = {
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "std_dev": statistics.stdev(values) if len(values) > 1 else 0.0,
            "p50": statistics.median(values),
            "p95": self._percentile(values, 0.95),
            "p99": self._percentile(values, 0.99),
            "latest": values[-1] if values else 0.0,
            "window_hours": time_window_hours
        }
        
        # Add model-specific calculations
        if metric_type == PerformanceMetricType.PREDICTION_LATENCY:
            aggregated["sla_compliance"] = len([v for v in values if v <= 2000]) / len(values)  # 2s SLA
        elif metric_type == PerformanceMetricType.MODEL_ACCURACY:
            aggregated["accuracy_trend"] = "improving" if len(values) > 1 and values[-1] > values[0] else "stable"
        
        return aggregated
    
    def _get_metric_key(self, metric: AIModelPerformanceMetric) -> str:
        """Generate unique key for metric storage."""
        return f"{metric.model_type.value}:{metric.edge_function}:{metric.metric_type.value}"
    
    def _percentile(self, values: List[float], percentile: float) -> float:
        """Calculate percentile value."""
        if not values:
            return 0.0
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile)
        return sorted_values[min(index, len(sorted_values) - 1)]
    
    def _initialize_model_profiles(self):
        """Initialize default performance profiles for all AI models."""
        model_configs = {
            AIModelType.VIRAL_PREDICTION: {
                "baseline_latency": 1500,  # ms
                "target_accuracy": 0.85,
                "max_memory_mb": 512
            },
            AIModelType.PATTERN_RECOGNITION: {
                "baseline_latency": 2000,
                "target_accuracy": 0.90,
                "max_memory_mb": 1024
            },
            AIModelType.CONTENT_MODERATION: {
                "baseline_latency": 800,
                "target_accuracy": 0.95,
                "max_memory_mb": 256
            },
            AIModelType.VIDEO_PROCESSING: {
                "baseline_latency": 5000,
                "target_accuracy": 0.88,
                "max_memory_mb": 2048
            },
            AIModelType.ML_INFERENCE: {
                "baseline_latency": 1000,
                "target_accuracy": 0.92,
                "max_memory_mb": 512
            }
        }
        
        for model_type, config in model_configs.items():
            self._create_default_profile(model_type, config)
    
    def _create_default_profile(self, model_type: AIModelType, config: Dict[str, Any]):
        """Create default performance profile for a model type."""
        profile = ModelPerformanceProfile(
            model_type=model_type,
            model_version="default",
            edge_function=f"{model_type.value.replace('_', '-')}",
            baseline_metrics={
                PerformanceMetricType.PREDICTION_LATENCY: config["baseline_latency"],
                PerformanceMetricType.MODEL_ACCURACY: config["target_accuracy"],
                PerformanceMetricType.MEMORY_UTILIZATION: config["max_memory_mb"]
            },
            performance_targets={
                PerformanceMetricType.PREDICTION_LATENCY: config["baseline_latency"] * 0.8,
                PerformanceMetricType.MODEL_ACCURACY: config["target_accuracy"] * 1.05,
                PerformanceMetricType.MEMORY_UTILIZATION: config["max_memory_mb"] * 0.9
            },
            sla_thresholds={
                PerformanceMetricType.PREDICTION_LATENCY: (
                    config["baseline_latency"] * 1.2,
                    config["baseline_latency"] * 1.5,
                    config["baseline_latency"] * 2.0
                ),
                PerformanceMetricType.MODEL_ACCURACY: (
                    config["target_accuracy"] * 0.95,
                    config["target_accuracy"] * 0.90,
                    config["target_accuracy"] * 0.85
                )
            }
        )
        
        profile_key = f"{model_type.value}:default:{model_type.value.replace('_', '-')}"
        self.model_profiles[profile_key] = profile
    
    def _create_model_profile(self, metric: AIModelPerformanceMetric):
        """Create performance profile for new model."""
        profile_key = f"{metric.model_type.value}:{metric.model_version}:{metric.edge_function}"
        
        if profile_key not in self.model_profiles:
            # Use default profile as template
            default_key = f"{metric.model_type.value}:default:{metric.model_type.value.replace('_', '-')}"
            
            if default_key in self.model_profiles:
                default_profile = self.model_profiles[default_key]
                
                self.model_profiles[profile_key] = ModelPerformanceProfile(
                    model_type=metric.model_type,
                    model_version=metric.model_version,
                    edge_function=metric.edge_function,
                    baseline_metrics=default_profile.baseline_metrics.copy(),
                    performance_targets=default_profile.performance_targets.copy(),
                    sla_thresholds=default_profile.sla_thresholds.copy()
                )


class AIPerformanceTrendAnalyzer:
    """Advanced trend analysis for AI model performance."""
    
    def analyze_model_trends(self,
                           aggregator: AIModelPerformanceAggregator,
                           model_type: AIModelType,
                           edge_function: str,
                           analysis_window_hours: int = 24) -> Dict[PerformanceMetricType, PerformanceTrendAnalysis]:
        """Analyze trends for all metrics of a specific model."""
        trends = {}
        
        for metric_type in PerformanceMetricType:
            trend = self._analyze_single_metric_trend(
                aggregator, model_type, edge_function, metric_type, analysis_window_hours
            )
            if trend.data_points >= 5:  # Minimum data points for meaningful analysis
                trends[metric_type] = trend
        
        return trends
    
    def _analyze_single_metric_trend(self,
                                   aggregator: AIModelPerformanceAggregator,
                                   model_type: AIModelType,
                                   edge_function: str,
                                   metric_type: PerformanceMetricType,
                                   analysis_window_hours: int) -> PerformanceTrendAnalysis:
        """Analyze trend for a single metric."""
        metrics = aggregator.get_model_metrics(model_type, edge_function, metric_type, analysis_window_hours)
        
        if len(metrics) < 5:
            return PerformanceTrendAnalysis(
                model_type=model_type,
                metric_type=metric_type,
                trend_direction="stable",
                slope=0.0,
                r_squared=0.0,
                volatility=0.0,
                prediction_1h=0.0,
                prediction_24h=0.0,
                prediction_7d=0.0,
                data_points=len(metrics),
                analysis_window_hours=analysis_window_hours,
                confidence_level=0.0
            )
        
        # Prepare data for analysis
        timestamps = [(m.timestamp - metrics[0].timestamp).total_seconds() for m in metrics]
        values = [m.value for m in metrics]
        
        # Perform statistical analysis
        slope, r_squared = self._linear_regression(timestamps, values)
        volatility = self._calculate_volatility(values)
        anomaly_score = self._detect_anomalies(values)
        
        # Generate predictions
        last_timestamp = timestamps[-1]
        current_value = values[-1]
        
        prediction_1h = current_value + slope * 3600
        prediction_24h = current_value + slope * 86400
        prediction_7d = current_value + slope * 604800
        
        # Determine trend direction
        trend_direction = self._determine_trend_direction(slope, r_squared, volatility, anomaly_score)
        
        # Calculate confidence level
        confidence_level = min(r_squared * (1 - volatility) * (1 - anomaly_score), 1.0)
        
        return PerformanceTrendAnalysis(
            model_type=model_type,
            metric_type=metric_type,
            trend_direction=trend_direction,
            slope=slope,
            r_squared=r_squared,
            volatility=volatility,
            prediction_1h=prediction_1h,
            prediction_24h=prediction_24h,
            prediction_7d=prediction_7d,
            data_points=len(metrics),
            analysis_window_hours=analysis_window_hours,
            confidence_level=confidence_level,
            anomaly_score=anomaly_score
        )
    
    def _linear_regression(self, x: List[float], y: List[float]) -> Tuple[float, float]:
        """Perform linear regression."""
        if len(x) != len(y) or len(x) < 2:
            return 0.0, 0.0
        
        n = len(x)
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(xi * yi for xi, yi in zip(x, y))
        sum_x2 = sum(xi * xi for xi in x)
        sum_y2 = sum(yi * yi for yi in y)
        
        denominator = n * sum_x2 - sum_x * sum_x
        if denominator == 0:
            return 0.0, 0.0
        
        slope = (n * sum_xy - sum_x * sum_y) / denominator
        
        y_mean = sum_y / n
        ss_tot = sum((yi - y_mean) ** 2 for yi in y)
        ss_res = sum((yi - (slope * xi + (sum_y - slope * sum_x) / n)) ** 2 
                    for xi, yi in zip(x, y))
        
        r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0.0
        
        return slope, max(0.0, r_squared)
    
    def _calculate_volatility(self, values: List[float]) -> float:
        """Calculate volatility (coefficient of variation)."""
        if not values or len(values) < 2:
            return 0.0
        
        mean_val = statistics.mean(values)
        if mean_val == 0:
            return 0.0
        
        std_val = statistics.stdev(values)
        return std_val / mean_val
    
    def _detect_anomalies(self, values: List[float]) -> float:
        """Detect anomalies using z-score method."""
        if len(values) < 3:
            return 0.0
        
        mean_val = statistics.mean(values)
        std_val = statistics.stdev(values)
        
        if std_val == 0:
            return 0.0
        
        z_scores = [abs(v - mean_val) / std_val for v in values]
        anomaly_count = len([z for z in z_scores if z > 2.0])  # 2 standard deviations
        
        return anomaly_count / len(values)
    
    def _determine_trend_direction(self, slope: float, r_squared: float, volatility: float, anomaly_score: float) -> str:
        """Determine trend direction with AI-specific logic."""
        # High anomaly score indicates critical issues
        if anomaly_score > 0.3:
            return "critical"
        
        # Low correlation means unstable/noisy data
        if r_squared < 0.3:
            return "stable"
        
        # High volatility with significant slope indicates critical trend
        if volatility > 0.5 and abs(slope) > 0.1:
            return "critical"
        
        # Determine direction based on slope
        if slope > 0.05:
            return "degrading"
        elif slope < -0.05:
            return "improving"
        else:
            return "stable"


class AIModelPerformanceAlertManager:
    """AI-specific performance alert management."""
    
    def __init__(self, aggregator: AIModelPerformanceAggregator):
        self.aggregator = aggregator
        self.active_alerts: Dict[str, PerformanceAlert] = {}
        self.alert_history: deque[PerformanceAlert] = deque(maxlen=2000)
        self.alert_callbacks: List[Callable[[PerformanceAlert], None]] = []
        self.model_alert_rules: Dict[str, List[Dict[str, Any]]] = {}
        
        self._initialize_ai_alert_rules()
    
    def check_model_performance(self,
                              model_type: AIModelType,
                              edge_function: str) -> List[PerformanceAlert]:
        """Check performance for a specific AI model."""
        alerts = []
        
        # Get model profile
        profile_key = f"{model_type.value}:default:{edge_function}"
        profile = self.aggregator.model_profiles.get(profile_key)
        
        if not profile:
            return alerts
        
        # Check each performance metric
        for metric_type, thresholds in profile.sla_thresholds.items():
            alert = self._check_metric_threshold(
                model_type, edge_function, metric_type, thresholds
            )
            if alert:
                alerts.append(alert)
        
        return alerts
    
    def _check_metric_threshold(self,
                              model_type: AIModelType,
                              edge_function: str,
                              metric_type: PerformanceMetricType,
                              thresholds: Tuple[float, float, float]) -> Optional[PerformanceAlert]:
        """Check if metric violates thresholds."""
        warning_threshold, error_threshold, critical_threshold = thresholds
        
        # Get recent performance
        aggregated = self.aggregator.get_aggregated_performance(
            model_type, edge_function, metric_type, time_window_hours=1
        )
        
        if not aggregated or aggregated["count"] == 0:
            return None
        
        current_value = aggregated["latest"]
        severity = None
        
        # Determine severity based on metric type and value
        if metric_type == PerformanceMetricType.PREDICTION_LATENCY:
            # Higher latency is worse
            if current_value > critical_threshold:
                severity = AlertSeverity.CRITICAL
            elif current_value > error_threshold:
                severity = AlertSeverity.ERROR
            elif current_value > warning_threshold:
                severity = AlertSeverity.WARNING
        elif metric_type == PerformanceMetricType.MODEL_ACCURACY:
            # Lower accuracy is worse
            if current_value < critical_threshold:
                severity = AlertSeverity.CRITICAL
            elif current_value < error_threshold:
                severity = AlertSeverity.ERROR
            elif current_value < warning_threshold:
                severity = AlertSeverity.WARNING
        
        if not severity:
            return None
        
        # Create alert
        alert_id = f"{model_type.value}:{edge_function}:{metric_type.value}:{int(time.time())}"
        
        alert = PerformanceAlert(
            alert_id=alert_id,
            severity=severity,
            metric_name=metric_type.value,
            metric_type=MetricType.MODEL_ACCURACY if metric_type == PerformanceMetricType.MODEL_ACCURACY else MetricType.LATENCY,
            current_value=current_value,
            threshold_value=self._get_threshold_for_severity(severity, thresholds),
            service_name=model_type.value,
            operation_name=edge_function,
            message=self._generate_ai_alert_message(model_type, metric_type, current_value, severity),
            timestamp=datetime.now(),
            trend_data=[current_value],
            resolution_steps=self._get_ai_resolution_steps(model_type, metric_type, severity),
            metadata={
                "model_type": model_type.value,
                "edge_function": edge_function,
                "metric_type": metric_type.value,
                "aggregated_data": aggregated
            }
        )
        
        # Store and track
        self.active_alerts[alert_id] = alert
        self.alert_history.append(alert)
        self._notify_alert(alert)
        
        return alert
    
    def _get_threshold_for_severity(self, severity: AlertSeverity, thresholds: Tuple[float, float, float]) -> float:
        """Get threshold value for severity."""
        warning, error, critical = thresholds
        if severity == AlertSeverity.CRITICAL:
            return critical
        elif severity == AlertSeverity.ERROR:
            return error
        else:
            return warning
    
    def _generate_ai_alert_message(self,
                                 model_type: AIModelType,
                                 metric_type: PerformanceMetricType,
                                 current_value: float,
                                 severity: AlertSeverity) -> str:
        """Generate AI-specific alert message."""
        return (f"{severity.value.upper()}: {model_type.value} {metric_type.value} "
                f"is {current_value:.2f}, violating {severity.value} threshold")
    
    def _get_ai_resolution_steps(self,
                               model_type: AIModelType,
                               metric_type: PerformanceMetricType,
                               severity: AlertSeverity) -> List[str]:
        """Get AI-specific resolution steps."""
        resolution_map = {
            PerformanceMetricType.PREDICTION_LATENCY: [
                "Check model loading and caching",
                "Optimize model inference pipeline",
                "Scale GPU/CPU resources",
                "Review batch processing configuration",
                "Check for memory leaks in model execution"
            ],
            PerformanceMetricType.MODEL_ACCURACY: [
                "Validate input data quality",
                "Check model version and integrity",
                "Review recent training data",
                "Verify feature extraction pipeline",
                "Consider model retraining"
            ],
            PerformanceMetricType.MEMORY_UTILIZATION: [
                "Optimize model memory usage",
                "Review batch sizes",
                "Check for memory leaks",
                "Scale memory resources",
                "Optimize model quantization"
            ]
        }
        
        return resolution_map.get(metric_type, ["Check AI model health", "Review recent deployments"])
    
    def _notify_alert(self, alert: PerformanceAlert):
        """Notify about AI performance alert."""
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in AI alert callback: {e}")
    
    def _initialize_ai_alert_rules(self):
        """Initialize AI-specific alerting rules."""
        # Define model-specific alert rules
        self.model_alert_rules = {
            "viral_prediction": [
                {"metric": "prediction_latency", "warning": 2000, "error": 5000, "critical": 10000},
                {"metric": "model_accuracy", "warning": 0.80, "error": 0.75, "critical": 0.70}
            ],
            "content_moderation": [
                {"metric": "prediction_latency", "warning": 1000, "error": 2000, "critical": 5000},
                {"metric": "model_accuracy", "warning": 0.90, "error": 0.85, "critical": 0.80}
            ]
        }


class AIModelPerformanceMonitor:
    """Comprehensive AI Model Performance Monitoring System."""
    
    def __init__(self):
        self.aggregator = AIModelPerformanceAggregator()
        self.trend_analyzer = AIPerformanceTrendAnalyzer()
        self.alert_manager = AIModelPerformanceAlertManager(self.aggregator)
        
        self.monitoring_active = False
        self.monitor_task = None
        self.dashboard_cache: Dict[str, ModelPerformanceDashboardData] = {}
        self.cache_ttl = 60  # Cache TTL in seconds
        
        # Performance baselines for capacity planning
        self.performance_baselines: Dict[str, Dict[str, float]] = {}
        
        logger.info("AI Model Performance Monitor initialized")
    
    async def start_monitoring(self, check_interval_seconds: int = 30):
        """Start AI model performance monitoring."""
        self.monitoring_active = True
        
        async def monitor_loop():
            while self.monitoring_active:
                try:
                    await self._perform_monitoring_cycle()
                    await asyncio.sleep(check_interval_seconds)
                except Exception as e:
                    logger.error(f"Error in AI performance monitoring cycle: {e}")
                    await asyncio.sleep(check_interval_seconds)
        
        self.monitor_task = asyncio.create_task(monitor_loop())
        logger.info("Started AI model performance monitoring")
    
    def stop_monitoring(self):
        """Stop AI model performance monitoring."""
        self.monitoring_active = False
        if self.monitor_task:
            self.monitor_task.cancel()
        logger.info("Stopped AI model performance monitoring")
    
    def record_ai_metric(self,
                        model_type: AIModelType,
                        edge_function: str,
                        metric_type: PerformanceMetricType,
                        value: float,
                        model_version: str = "default",
                        request_id: Optional[str] = None,
                        **metadata):
        """Record an AI model performance metric."""
        metric = AIModelPerformanceMetric(
            model_type=model_type,
            metric_type=metric_type,
            category=self._determine_category(metric_type),
            timestamp=datetime.now(),
            value=value,
            model_version=model_version,
            edge_function=edge_function,
            request_id=request_id,
            metadata=metadata
        )
        
        self.aggregator.add_metric(metric)
        
        # Log significant metrics
        if metric_type in [PerformanceMetricType.PREDICTION_LATENCY, PerformanceMetricType.MODEL_ACCURACY]:
            logger.debug(f"AI Metric: {model_type.value}.{metric_type.value} = {value}")
    
    async def _perform_monitoring_cycle(self):
        """Perform one complete monitoring cycle."""
        # Check all active AI models
        for model_type in AIModelType:
            edge_function = model_type.value.replace('_', '-')
            
            # Check for alerts
            alerts = self.alert_manager.check_model_performance(model_type, edge_function)
            
            if alerts:
                logger.warning(f"Found {len(alerts)} performance alerts for {model_type.value}")
            
            # Update dashboard cache
            await self._update_dashboard_cache(model_type, edge_function)
    
    async def _update_dashboard_cache(self, model_type: AIModelType, edge_function: str):
        """Update dashboard cache for a model."""
        cache_key = f"{model_type.value}:{edge_function}"
        
        # Get current metrics
        current_metrics = {}
        for metric_type in PerformanceMetricType:
            aggregated = self.aggregator.get_aggregated_performance(
                model_type, edge_function, metric_type, time_window_hours=1
            )
            if aggregated:
                current_metrics[metric_type] = aggregated["latest"]
        
        # Get trend analysis
        trend_analysis = self.trend_analyzer.analyze_model_trends(
            self.aggregator, model_type, edge_function, analysis_window_hours=24
        )
        
        # Calculate performance score
        performance_score = self._calculate_performance_score(current_metrics, trend_analysis)
        
        # Determine health status
        health_status = self._determine_health_status(performance_score, trend_analysis)
        
        # Get active alerts
        active_alerts = [
            alert for alert in self.alert_manager.active_alerts.values()
            if alert.service_name == model_type.value and alert.operation_name == edge_function
        ]
        
        # Generate optimization opportunities
        optimization_opportunities = self._generate_optimization_opportunities(
            current_metrics, trend_analysis
        )
        
        # Create dashboard data
        dashboard_data = ModelPerformanceDashboardData(
            model_type=model_type,
            edge_function=edge_function,
            current_metrics=current_metrics,
            trend_analysis=trend_analysis,
            performance_score=performance_score,
            health_status=health_status,
            active_alerts=active_alerts,
            capacity_utilization=self._calculate_capacity_utilization(current_metrics),
            optimization_opportunities=optimization_opportunities,
            last_updated=datetime.now()
        )
        
        self.dashboard_cache[cache_key] = dashboard_data
    
    def _determine_category(self, metric_type: PerformanceMetricType) -> PerformanceCategory:
        """Determine performance category for metric type."""
        category_map = {
            PerformanceMetricType.PREDICTION_LATENCY: PerformanceCategory.LATENCY,
            PerformanceMetricType.MODEL_LOAD_TIME: PerformanceCategory.LATENCY,
            PerformanceMetricType.INFERENCE_THROUGHPUT: PerformanceCategory.THROUGHPUT,
            PerformanceMetricType.MODEL_ACCURACY: PerformanceCategory.ACCURACY,
            PerformanceMetricType.PREDICTION_CONFIDENCE: PerformanceCategory.ACCURACY,
            PerformanceMetricType.MEMORY_UTILIZATION: PerformanceCategory.RESOURCE_USAGE,
            PerformanceMetricType.GPU_UTILIZATION: PerformanceCategory.RESOURCE_USAGE,
            PerformanceMetricType.ERROR_RATE: PerformanceCategory.ERROR_HANDLING
        }
        
        return category_map.get(metric_type, PerformanceCategory.RESOURCE_USAGE)
    
    def _calculate_performance_score(self,
                                   current_metrics: Dict[PerformanceMetricType, float],
                                   trend_analysis: Dict[PerformanceMetricType, PerformanceTrendAnalysis]) -> float:
        """Calculate overall performance score (0-100)."""
        if not current_metrics:
            return 50.0  # Neutral score when no data
        
        scores = []
        
        # Latency score (lower is better)
        if PerformanceMetricType.PREDICTION_LATENCY in current_metrics:
            latency = current_metrics[PerformanceMetricType.PREDICTION_LATENCY]
            latency_score = max(0, 100 - (latency / 50))  # 50ms = 1 point deduction
            scores.append(latency_score)
        
        # Accuracy score (higher is better)
        if PerformanceMetricType.MODEL_ACCURACY in current_metrics:
            accuracy = current_metrics[PerformanceMetricType.MODEL_ACCURACY]
            accuracy_score = accuracy * 100
            scores.append(accuracy_score)
        
        # Throughput score
        if PerformanceMetricType.INFERENCE_THROUGHPUT in current_metrics:
            throughput = current_metrics[PerformanceMetricType.INFERENCE_THROUGHPUT]
            throughput_score = min(100, throughput * 10)  # 10 req/s = 100 points
            scores.append(throughput_score)
        
        # Apply trend penalties
        for metric_type, trend in trend_analysis.items():
            if trend.trend_direction == "degrading":
                scores = [s * 0.9 for s in scores]  # 10% penalty
            elif trend.trend_direction == "critical":
                scores = [s * 0.7 for s in scores]  # 30% penalty
        
        return statistics.mean(scores) if scores else 50.0
    
    def _determine_health_status(self,
                               performance_score: float,
                               trend_analysis: Dict[PerformanceMetricType, PerformanceTrendAnalysis]) -> str:
        """Determine overall health status."""
        # Check for critical trends
        critical_trends = [t for t in trend_analysis.values() if t.trend_direction == "critical"]
        if critical_trends:
            return "critical"
        
        # Check performance score
        if performance_score >= 80:
            return "healthy"
        elif performance_score >= 60:
            return "warning"
        else:
            return "error"
    
    def _generate_optimization_opportunities(self,
                                           current_metrics: Dict[PerformanceMetricType, float],
                                           trend_analysis: Dict[PerformanceMetricType, PerformanceTrendAnalysis]) -> List[str]:
        """Generate optimization opportunities."""
        opportunities = []
        
        # Check latency optimization
        if PerformanceMetricType.PREDICTION_LATENCY in current_metrics:
            latency = current_metrics[PerformanceMetricType.PREDICTION_LATENCY]
            if latency > 2000:  # 2 seconds
                opportunities.append("Optimize model inference pipeline to reduce latency")
        
        # Check accuracy optimization
        if PerformanceMetricType.MODEL_ACCURACY in current_metrics:
            accuracy = current_metrics[PerformanceMetricType.MODEL_ACCURACY]
            if accuracy < 0.85:
                opportunities.append("Review model training data and consider retraining")
        
        # Check resource optimization
        if PerformanceMetricType.MEMORY_UTILIZATION in current_metrics:
            memory = current_metrics[PerformanceMetricType.MEMORY_UTILIZATION]
            if memory > 80:  # 80% memory usage
                opportunities.append("Optimize memory usage or scale resources")
        
        # Check trends for optimization opportunities
        for metric_type, trend in trend_analysis.items():
            if trend.trend_direction == "degrading":
                opportunities.append(f"Address degrading trend in {metric_type.value}")
        
        return opportunities[:5]  # Limit to top 5 opportunities
    
    def _calculate_capacity_utilization(self, current_metrics: Dict[PerformanceMetricType, float]) -> Dict[str, float]:
        """Calculate capacity utilization metrics."""
        utilization = {}
        
        if PerformanceMetricType.MEMORY_UTILIZATION in current_metrics:
            utilization["memory"] = current_metrics[PerformanceMetricType.MEMORY_UTILIZATION]
        
        if PerformanceMetricType.GPU_UTILIZATION in current_metrics:
            utilization["gpu"] = current_metrics[PerformanceMetricType.GPU_UTILIZATION]
        
        if PerformanceMetricType.INFERENCE_THROUGHPUT in current_metrics:
            # Assume max throughput of 100 req/s
            utilization["throughput"] = min(100, current_metrics[PerformanceMetricType.INFERENCE_THROUGHPUT])
        
        return utilization
    
    def get_model_dashboard_data(self, model_type: AIModelType, edge_function: str) -> Optional[ModelPerformanceDashboardData]:
        """Get dashboard data for a specific model."""
        cache_key = f"{model_type.value}:{edge_function}"
        return self.dashboard_cache.get(cache_key)
    
    def get_all_dashboard_data(self) -> Dict[str, ModelPerformanceDashboardData]:
        """Get dashboard data for all monitored models."""
        return self.dashboard_cache.copy()
    
    def get_capacity_planning_insights(self) -> Dict[str, Any]:
        """Get capacity planning insights across all AI models."""
        insights = {
            "overall_health": self._calculate_overall_health(),
            "resource_trends": self._analyze_resource_trends(),
            "capacity_recommendations": self._generate_capacity_recommendations(),
            "performance_forecasts": self._generate_performance_forecasts(),
            "anomaly_alerts": self._get_anomaly_alerts(),
            "optimization_roadmap": self._create_optimization_roadmap()
        }
        
        return insights
    
    def _calculate_overall_health(self) -> Dict[str, Any]:
        """Calculate overall AI system health."""
        if not self.dashboard_cache:
            return {"status": "unknown", "score": 0, "models_count": 0}
        
        health_scores = [data.performance_score for data in self.dashboard_cache.values()]
        health_statuses = [data.health_status for data in self.dashboard_cache.values()]
        
        overall_score = statistics.mean(health_scores) if health_scores else 0
        
        status_counts = {
            "healthy": len([s for s in health_statuses if s == "healthy"]),
            "warning": len([s for s in health_statuses if s == "warning"]),
            "error": len([s for s in health_statuses if s == "error"]),
            "critical": len([s for s in health_statuses if s == "critical"])
        }
        
        overall_status = "healthy"
        if status_counts["critical"] > 0:
            overall_status = "critical"
        elif status_counts["error"] > 0:
            overall_status = "error"
        elif status_counts["warning"] > 0:
            overall_status = "warning"
        
        return {
            "status": overall_status,
            "score": overall_score,
            "models_count": len(self.dashboard_cache),
            "status_breakdown": status_counts
        }
    
    def _analyze_resource_trends(self) -> Dict[str, Any]:
        """Analyze resource usage trends across all models."""
        trends = {}
        
        for cache_key, data in self.dashboard_cache.items():
            for metric_type, trend in data.trend_analysis.items():
                if metric_type in [PerformanceMetricType.MEMORY_UTILIZATION, PerformanceMetricType.GPU_UTILIZATION]:
                    if metric_type.value not in trends:
                        trends[metric_type.value] = []
                    
                    trends[metric_type.value].append({
                        "model": cache_key,
                        "direction": trend.trend_direction,
                        "prediction_24h": trend.prediction_24h,
                        "confidence": trend.confidence_level
                    })
        
        return trends
    
    def _generate_capacity_recommendations(self) -> List[str]:
        """Generate capacity planning recommendations."""
        recommendations = []
        
        # Analyze trends and generate recommendations
        for cache_key, data in self.dashboard_cache.items():
            for metric_type, trend in data.trend_analysis.items():
                if trend.trend_direction == "degrading" and trend.confidence_level > 0.7:
                    if metric_type == PerformanceMetricType.PREDICTION_LATENCY:
                        recommendations.append(f"Scale resources for {cache_key} - latency trending upward")
                    elif metric_type == PerformanceMetricType.MEMORY_UTILIZATION:
                        recommendations.append(f"Monitor memory usage for {cache_key} - approaching limits")
        
        return recommendations[:10]  # Top 10 recommendations
    
    def _generate_performance_forecasts(self) -> Dict[str, Any]:
        """Generate performance forecasts."""
        forecasts = {}
        
        for cache_key, data in self.dashboard_cache.items():
            model_forecasts = {}
            
            for metric_type, trend in data.trend_analysis.items():
                if trend.confidence_level > 0.5:  # Only include confident predictions
                    model_forecasts[metric_type.value] = {
                        "current": data.current_metrics.get(metric_type, 0),
                        "prediction_1h": trend.prediction_1h,
                        "prediction_24h": trend.prediction_24h,
                        "prediction_7d": trend.prediction_7d,
                        "confidence": trend.confidence_level
                    }
            
            if model_forecasts:
                forecasts[cache_key] = model_forecasts
        
        return forecasts
    
    def _get_anomaly_alerts(self) -> List[Dict[str, Any]]:
        """Get anomaly-based alerts."""
        anomaly_alerts = []
        
        for cache_key, data in self.dashboard_cache.items():
            for metric_type, trend in data.trend_analysis.items():
                if trend.anomaly_score > 0.3:  # High anomaly score
                    anomaly_alerts.append({
                        "model": cache_key,
                        "metric": metric_type.value,
                        "anomaly_score": trend.anomaly_score,
                        "severity": "high" if trend.anomaly_score > 0.5 else "medium",
                        "message": f"Anomalous behavior detected in {metric_type.value}"
                    })
        
        return sorted(anomaly_alerts, key=lambda x: x["anomaly_score"], reverse=True)
    
    def _create_optimization_roadmap(self) -> Dict[str, List[str]]:
        """Create optimization roadmap."""
        roadmap = {
            "immediate": [],
            "short_term": [],
            "long_term": []
        }
        
        # Collect all optimization opportunities
        all_opportunities = []
        for data in self.dashboard_cache.values():
            all_opportunities.extend(data.optimization_opportunities)
        
        # Categorize by urgency
        for opportunity in all_opportunities:
            if "critical" in opportunity.lower() or "error" in opportunity.lower():
                roadmap["immediate"].append(opportunity)
            elif "optimize" in opportunity.lower() or "scale" in opportunity.lower():
                roadmap["short_term"].append(opportunity)
            else:
                roadmap["long_term"].append(opportunity)
        
        return roadmap


# Global AI model performance monitor
global_ai_performance_monitor = AIModelPerformanceMonitor()