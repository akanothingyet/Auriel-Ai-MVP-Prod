"""
AI Prediction Accuracy Tracking and Alerting System
Checkpoint 15.2.2: Create prediction accuracy tracking and alerting

This module provides comprehensive prediction accuracy tracking including:
- Accuracy monitoring for all AI predictions
- Accuracy trend analysis and degradation detection
- Real-time accuracy alerting and escalation
- Accuracy reporting and compliance tracking
"""

import asyncio
import json
import time
import sqlite3
import statistics
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import threading
from enum import Enum
import smtplib
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart

# Accuracy Tracking Configuration Classes
class AccuracyMetricType(Enum):
    """Types of accuracy metrics"""
    CLASSIFICATION_ACCURACY = "classification_accuracy"
    PRECISION = "precision"
    RECALL = "recall"
    F1_SCORE = "f1_score"
    AUC_ROC = "auc_roc"
    MEAN_ABSOLUTE_ERROR = "mae"
    MEAN_SQUARED_ERROR = "mse"
    R_SQUARED = "r_squared"
    CUSTOM = "custom"

class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"

@dataclass
class AccuracyMetric:
    """Single accuracy metric measurement"""
    metric_id: str
    model_name: str
    metric_type: AccuracyMetricType
    value: float
    sample_size: int
    confidence_interval: Tuple[float, float]
    metadata: Dict[str, Any]
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

@dataclass
class AccuracyThreshold:
    """Accuracy threshold configuration for alerting"""
    threshold_id: str
    model_name: str
    metric_type: AccuracyMetricType
    warning_threshold: float
    critical_threshold: float
    emergency_threshold: float
    evaluation_window_hours: int = 24
    min_sample_size: int = 100
    trend_analysis_enabled: bool = True
    
@dataclass
class AccuracyAlert:
    """Accuracy alert definition"""
    alert_id: str
    model_name: str
    metric_type: AccuracyMetricType
    severity: AlertSeverity
    current_value: float
    threshold_value: float
    trend_direction: str  # improving, degrading, stable
    sample_size: int
    confidence_level: float
    message: str
    recommendations: List[str]
    timestamp: str = None
    acknowledged: bool = False
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

@dataclass
class AccuracyTrend:
    """Accuracy trend analysis result"""
    model_name: str
    metric_type: AccuracyMetricType
    trend_direction: str  # improving, degrading, stable
    trend_magnitude: float
    confidence_level: float
    period_days: int
    data_points: int
    statistical_significance: bool
    projected_value_7d: Optional[float] = None
    projected_value_30d: Optional[float] = None

class AIPredictionAccuracyTracker:
    """
    Comprehensive AI prediction accuracy tracking and alerting system
    Monitors accuracy metrics, detects degradation, and triggers alerts
    """
    
    def __init__(self, db_path: str = "ai_accuracy_tracking.db"):
        self.db_path = db_path
        self._init_database()
        
        # Tracking configuration
        self.accuracy_metrics: List[AccuracyMetric] = []
        self.accuracy_thresholds: Dict[str, AccuracyThreshold] = {}
        self.active_alerts: Dict[str, AccuracyAlert] = {}
        
        # Monitoring state
        self.monitoring_active = False
        self.monitoring_thread: Optional[threading.Thread] = None
        
        # Alert channels
        self.alert_channels = {
            "email": EmailAlertChannel(),
            "webhook": WebhookAlertChannel(),
            "database": DatabaseAlertChannel(self.db_path)
        }
        
        # Initialize default thresholds for AI models
        self._init_default_thresholds()
    
    def _init_database(self):
        """Initialize SQLite database for accuracy tracking"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS accuracy_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    metric_id TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    value REAL NOT NULL,
                    sample_size INTEGER,
                    confidence_lower REAL,
                    confidence_upper REAL,
                    metadata TEXT,
                    timestamp TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS accuracy_thresholds (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    threshold_id TEXT UNIQUE NOT NULL,
                    model_name TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    warning_threshold REAL,
                    critical_threshold REAL,
                    emergency_threshold REAL,
                    evaluation_window_hours INTEGER,
                    min_sample_size INTEGER,
                    trend_analysis_enabled BOOLEAN,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS accuracy_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_id TEXT UNIQUE NOT NULL,
                    model_name TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    current_value REAL,
                    threshold_value REAL,
                    trend_direction TEXT,
                    sample_size INTEGER,
                    confidence_level REAL,
                    message TEXT,
                    recommendations TEXT,
                    acknowledged BOOLEAN DEFAULT FALSE,
                    timestamp TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS accuracy_trends (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model_name TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    trend_direction TEXT,
                    trend_magnitude REAL,
                    confidence_level REAL,
                    period_days INTEGER,
                    data_points INTEGER,
                    statistical_significance BOOLEAN,
                    projected_value_7d REAL,
                    projected_value_30d REAL,
                    analysis_timestamp TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes for performance
            conn.execute('CREATE INDEX IF NOT EXISTS idx_accuracy_metrics_model_time ON accuracy_metrics(model_name, timestamp)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_accuracy_alerts_model_severity ON accuracy_alerts(model_name, severity)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_accuracy_trends_model ON accuracy_trends(model_name, metric_type)')
    
    def _init_default_thresholds(self):
        """Initialize default accuracy thresholds for AI models"""
        default_thresholds = [
            # Viral Prediction Model
            AccuracyThreshold(
                threshold_id="viral_pred_accuracy",
                model_name="viral-predictor",
                metric_type=AccuracyMetricType.CLASSIFICATION_ACCURACY,
                warning_threshold=0.80,
                critical_threshold=0.75,
                emergency_threshold=0.70,
                evaluation_window_hours=6,
                min_sample_size=50
            ),
            AccuracyThreshold(
                threshold_id="viral_pred_f1",
                model_name="viral-predictor",
                metric_type=AccuracyMetricType.F1_SCORE,
                warning_threshold=0.75,
                critical_threshold=0.70,
                emergency_threshold=0.65,
                evaluation_window_hours=6,
                min_sample_size=50
            ),
            
            # Pattern Recognition Model
            AccuracyThreshold(
                threshold_id="pattern_rec_precision",
                model_name="pattern-recognizer",
                metric_type=AccuracyMetricType.PRECISION,
                warning_threshold=0.85,
                critical_threshold=0.80,
                emergency_threshold=0.75,
                evaluation_window_hours=12,
                min_sample_size=100
            ),
            AccuracyThreshold(
                threshold_id="pattern_rec_recall",
                model_name="pattern-recognizer",
                metric_type=AccuracyMetricType.RECALL,
                warning_threshold=0.80,
                critical_threshold=0.75,
                emergency_threshold=0.70,
                evaluation_window_hours=12,
                min_sample_size=100
            ),
            
            # Content Moderation Model
            AccuracyThreshold(
                threshold_id="content_mod_accuracy",
                model_name="content-moderator",
                metric_type=AccuracyMetricType.CLASSIFICATION_ACCURACY,
                warning_threshold=0.95,
                critical_threshold=0.90,
                emergency_threshold=0.85,
                evaluation_window_hours=4,
                min_sample_size=200
            ),
            
            # Video Processing Model
            AccuracyThreshold(
                threshold_id="video_proc_mse",
                model_name="video-processor",
                metric_type=AccuracyMetricType.MEAN_SQUARED_ERROR,
                warning_threshold=0.1,
                critical_threshold=0.15,
                emergency_threshold=0.2,
                evaluation_window_hours=24,
                min_sample_size=50
            ),
            
            # ML Inference Generic
            AccuracyThreshold(
                threshold_id="ml_inference_auc",
                model_name="ml-inference",
                metric_type=AccuracyMetricType.AUC_ROC,
                warning_threshold=0.85,
                critical_threshold=0.80,
                emergency_threshold=0.75,
                evaluation_window_hours=8,
                min_sample_size=100
            )
        ]
        
        for threshold in default_thresholds:
            self.add_accuracy_threshold(threshold)
    
    def add_accuracy_threshold(self, threshold: AccuracyThreshold):
        """Add or update accuracy threshold configuration"""
        self.accuracy_thresholds[threshold.threshold_id] = threshold
        
        # Store in database
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO accuracy_thresholds 
                    (threshold_id, model_name, metric_type, warning_threshold,
                     critical_threshold, emergency_threshold, evaluation_window_hours,
                     min_sample_size, trend_analysis_enabled, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    threshold.threshold_id,
                    threshold.model_name,
                    threshold.metric_type.value,
                    threshold.warning_threshold,
                    threshold.critical_threshold,
                    threshold.emergency_threshold,
                    threshold.evaluation_window_hours,
                    threshold.min_sample_size,
                    threshold.trend_analysis_enabled,
                    datetime.now().isoformat()
                ))
        except Exception as e:
            print(f"Failed to store accuracy threshold: {e}")
    
    def track_accuracy_metric(self, metric: AccuracyMetric):
        """Track a single accuracy metric measurement"""
        # Store metric
        self.accuracy_metrics.append(metric)
        self._store_accuracy_metric(metric)
        
        # Check for threshold violations
        self._check_accuracy_thresholds(metric)
        
        # Update trend analysis if needed
        if self._should_update_trend_analysis(metric.model_name, metric.metric_type):
            trend = self._analyze_accuracy_trend(metric.model_name, metric.metric_type)
            if trend:
                self._store_accuracy_trend(trend)
    
    def _store_accuracy_metric(self, metric: AccuracyMetric):
        """Store accuracy metric in database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO accuracy_metrics 
                    (metric_id, model_name, metric_type, value, sample_size,
                     confidence_lower, confidence_upper, metadata, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    metric.metric_id,
                    metric.model_name,
                    metric.metric_type.value,
                    metric.value,
                    metric.sample_size,
                    metric.confidence_interval[0],
                    metric.confidence_interval[1],
                    json.dumps(metric.metadata),
                    metric.timestamp
                ))
        except Exception as e:
            print(f"Failed to store accuracy metric: {e}")
    
    def _check_accuracy_thresholds(self, metric: AccuracyMetric):
        """Check accuracy metric against configured thresholds"""
        # Find applicable thresholds
        applicable_thresholds = [
            threshold for threshold in self.accuracy_thresholds.values()
            if threshold.model_name == metric.model_name and threshold.metric_type == metric.metric_type
        ]
        
        for threshold in applicable_thresholds:
            # Get recent metrics for window evaluation
            recent_metrics = self._get_recent_accuracy_metrics(
                metric.model_name,
                metric.metric_type,
                threshold.evaluation_window_hours
            )
            
            if len(recent_metrics) < threshold.min_sample_size:
                continue  # Not enough samples for evaluation
            
            # Calculate windowed accuracy
            windowed_accuracy = self._calculate_windowed_accuracy(recent_metrics)
            
            # Determine alert severity
            alert_severity = self._determine_alert_severity(windowed_accuracy, threshold)
            
            if alert_severity:
                # Analyze trend
                trend = self._analyze_accuracy_trend(metric.model_name, metric.metric_type, days=7)
                trend_direction = trend.trend_direction if trend else "unknown"
                
                # Create and trigger alert
                alert = AccuracyAlert(
                    alert_id=f"{metric.model_name}_{metric.metric_type.value}_{int(time.time())}",
                    model_name=metric.model_name,
                    metric_type=metric.metric_type,
                    severity=alert_severity,
                    current_value=windowed_accuracy,
                    threshold_value=self._get_threshold_value(threshold, alert_severity),
                    trend_direction=trend_direction,
                    sample_size=len(recent_metrics),
                    confidence_level=0.95,  # Default confidence level
                    message=self._generate_alert_message(metric.model_name, metric.metric_type, windowed_accuracy, alert_severity),
                    recommendations=self._generate_alert_recommendations(metric.model_name, metric.metric_type, alert_severity, trend_direction)
                )
                
                self._trigger_accuracy_alert(alert)
    
    def _get_recent_accuracy_metrics(self, model_name: str, metric_type: AccuracyMetricType, 
                                   window_hours: int) -> List[AccuracyMetric]:
        """Get recent accuracy metrics within specified time window"""
        cutoff_time = (datetime.now() - timedelta(hours=window_hours)).isoformat()
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute('''
                    SELECT metric_id, model_name, metric_type, value, sample_size,
                           confidence_lower, confidence_upper, metadata, timestamp
                    FROM accuracy_metrics
                    WHERE model_name = ? AND metric_type = ? AND timestamp > ?
                    ORDER BY timestamp DESC
                ''', (model_name, metric_type.value, cutoff_time))
                
                metrics = []
                for row in cursor.fetchall():
                    metrics.append(AccuracyMetric(
                        metric_id=row[0],
                        model_name=row[1],
                        metric_type=AccuracyMetricType(row[2]),
                        value=row[3],
                        sample_size=row[4],
                        confidence_interval=(row[5], row[6]),
                        metadata=json.loads(row[7]) if row[7] else {},
                        timestamp=row[8]
                    ))
                
                return metrics
                
        except Exception as e:
            print(f"Failed to get recent accuracy metrics: {e}")
            return []
    
    def _calculate_windowed_accuracy(self, metrics: List[AccuracyMetric]) -> float:
        """Calculate weighted accuracy over a window of metrics"""
        if not metrics:
            return 0.0
        
        # Weight by sample size and recency
        total_weighted_value = 0.0
        total_weight = 0.0
        
        now = datetime.now()
        
        for metric in metrics:
            try:
                metric_time = datetime.fromisoformat(metric.timestamp)
                # Recency weight (more recent = higher weight)
                time_diff_hours = (now - metric_time).total_seconds() / 3600
                recency_weight = max(0.1, 1.0 - (time_diff_hours / 168))  # Decay over 1 week
                
                # Sample size weight
                sample_weight = min(1.0, metric.sample_size / 100)  # Normalize around 100 samples
                
                combined_weight = recency_weight * sample_weight
                total_weighted_value += metric.value * combined_weight
                total_weight += combined_weight
                
            except Exception:
                # Fallback to simple average if timestamp parsing fails
                total_weighted_value += metric.value
                total_weight += 1.0
        
        return total_weighted_value / total_weight if total_weight > 0 else 0.0
    
    def _determine_alert_severity(self, current_value: float, threshold: AccuracyThreshold) -> Optional[AlertSeverity]:
        """Determine alert severity based on current value and thresholds"""
        # For metrics where higher is better (accuracy, precision, recall, f1, auc)
        if threshold.metric_type in [AccuracyMetricType.CLASSIFICATION_ACCURACY, AccuracyMetricType.PRECISION, 
                                   AccuracyMetricType.RECALL, AccuracyMetricType.F1_SCORE, AccuracyMetricType.AUC_ROC, AccuracyMetricType.R_SQUARED]:
            if current_value <= threshold.emergency_threshold:
                return AlertSeverity.EMERGENCY
            elif current_value <= threshold.critical_threshold:
                return AlertSeverity.CRITICAL
            elif current_value <= threshold.warning_threshold:
                return AlertSeverity.WARNING
        
        # For metrics where lower is better (MSE, MAE)
        elif threshold.metric_type in [AccuracyMetricType.MEAN_SQUARED_ERROR, AccuracyMetricType.MEAN_ABSOLUTE_ERROR]:
            if current_value >= threshold.emergency_threshold:
                return AlertSeverity.EMERGENCY
            elif current_value >= threshold.critical_threshold:
                return AlertSeverity.CRITICAL
            elif current_value >= threshold.warning_threshold:
                return AlertSeverity.WARNING
        
        return None  # No alert needed
    
    def _get_threshold_value(self, threshold: AccuracyThreshold, severity: AlertSeverity) -> float:
        """Get the threshold value for given severity"""
        if severity == AlertSeverity.WARNING:
            return threshold.warning_threshold
        elif severity == AlertSeverity.CRITICAL:
            return threshold.critical_threshold
        elif severity == AlertSeverity.EMERGENCY:
            return threshold.emergency_threshold
        return 0.0
    
    def _generate_alert_message(self, model_name: str, metric_type: AccuracyMetricType, 
                              current_value: float, severity: AlertSeverity) -> str:
        """Generate human-readable alert message"""
        severity_text = {
            AlertSeverity.WARNING: "WARNING",
            AlertSeverity.CRITICAL: "CRITICAL",
            AlertSeverity.EMERGENCY: "EMERGENCY"
        }.get(severity, "ALERT")
        
        metric_name = metric_type.value.replace('_', ' ').title()
        
        return f"{severity_text}: {model_name} {metric_name} is {current_value:.3f}, below acceptable threshold"
    
    def _generate_alert_recommendations(self, model_name: str, metric_type: AccuracyMetricType, 
                                      severity: AlertSeverity, trend_direction: str) -> List[str]:
        """Generate actionable recommendations for accuracy alerts"""
        recommendations = []
        
        # Severity-based recommendations
        if severity == AlertSeverity.EMERGENCY:
            recommendations.extend([
                "Immediately investigate model performance degradation",
                "Consider rolling back to previous model version",
                "Implement emergency fallback mechanisms"
            ])
        elif severity == AlertSeverity.CRITICAL:
            recommendations.extend([
                "Investigate recent changes to model or data pipeline",
                "Review training data quality and distribution",
                "Consider retraining model with recent data"
            ])
        elif severity == AlertSeverity.WARNING:
            recommendations.extend([
                "Monitor model performance closely",
                "Review recent prediction patterns",
                "Schedule model performance review"
            ])
        
        # Trend-based recommendations
        if trend_direction == "degrading":
            recommendations.extend([
                "Analyze trend causes (data drift, concept drift)",
                "Implement continuous learning or retraining pipeline",
                "Review feature engineering and data preprocessing"
            ])
        
        # Model-specific recommendations
        if model_name == "viral-predictor":
            recommendations.append("Check for changes in social media trends or user behavior")
        elif model_name == "pattern-recognizer":
            recommendations.append("Verify pattern detection algorithm parameters")
        elif model_name == "content-moderator":
            recommendations.append("Review content moderation rules and emerging content types")
        
        # Metric-specific recommendations
        if metric_type == AccuracyMetricType.PRECISION:
            recommendations.append("Focus on reducing false positive predictions")
        elif metric_type == AccuracyMetricType.RECALL:
            recommendations.append("Focus on reducing false negative predictions")
        elif metric_type in [AccuracyMetricType.MEAN_SQUARED_ERROR, AccuracyMetricType.MEAN_ABSOLUTE_ERROR]:
            recommendations.append("Review regression model parameters and feature scaling")
        
        return recommendations
    
    def _trigger_accuracy_alert(self, alert: AccuracyAlert):
        """Trigger accuracy alert through configured channels"""
        # Store alert
        self.active_alerts[alert.alert_id] = alert
        self._store_accuracy_alert(alert)
        
        # Send through all configured alert channels
        for channel_name, channel in self.alert_channels.items():
            try:
                channel.send_alert(alert)
            except Exception as e:
                print(f"Failed to send alert through {channel_name}: {e}")
        
        print(f"🚨 ACCURACY ALERT: {alert.message}")
    
    def _store_accuracy_alert(self, alert: AccuracyAlert):
        """Store accuracy alert in database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO accuracy_alerts 
                    (alert_id, model_name, metric_type, severity, current_value,
                     threshold_value, trend_direction, sample_size, confidence_level,
                     message, recommendations, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    alert.alert_id,
                    alert.model_name,
                    alert.metric_type.value,
                    alert.severity.value,
                    alert.current_value,
                    alert.threshold_value,
                    alert.trend_direction,
                    alert.sample_size,
                    alert.confidence_level,
                    alert.message,
                    json.dumps(alert.recommendations),
                    alert.timestamp
                ))
        except Exception as e:
            print(f"Failed to store accuracy alert: {e}")
    
    def _should_update_trend_analysis(self, model_name: str, metric_type: AccuracyMetricType) -> bool:
        """Determine if trend analysis should be updated"""
        # Update trend analysis every hour or after significant metric changes
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute('''
                    SELECT analysis_timestamp FROM accuracy_trends
                    WHERE model_name = ? AND metric_type = ?
                    ORDER BY analysis_timestamp DESC LIMIT 1
                ''', (model_name, metric_type.value))
                
                row = cursor.fetchone()
                if not row:
                    return True  # No previous analysis
                
                last_analysis = datetime.fromisoformat(row[0])
                time_since_analysis = (datetime.now() - last_analysis).total_seconds() / 3600
                
                return time_since_analysis >= 1.0  # Update every hour
                
        except Exception:
            return True  # Default to updating
    
    def _analyze_accuracy_trend(self, model_name: str, metric_type: AccuracyMetricType, 
                              days: int = 7) -> Optional[AccuracyTrend]:
        """Analyze accuracy trend over specified period"""
        # Get historical metrics
        cutoff_time = (datetime.now() - timedelta(days=days)).isoformat()
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute('''
                    SELECT value, timestamp FROM accuracy_metrics
                    WHERE model_name = ? AND metric_type = ? AND timestamp > ?
                    ORDER BY timestamp ASC
                ''', (model_name, metric_type.value, cutoff_time))
                
                data_points = cursor.fetchall()
                
            if len(data_points) < 3:
                return None  # Not enough data for trend analysis
            
            # Extract values and timestamps
            values = [row[0] for row in data_points]
            timestamps = [datetime.fromisoformat(row[1]) for row in data_points]
            
            # Convert timestamps to numeric values (hours since first point)
            base_time = timestamps[0]
            numeric_times = [(t - base_time).total_seconds() / 3600 for t in timestamps]
            
            # Calculate linear trend using least squares
            n = len(values)
            sum_x = sum(numeric_times)
            sum_y = sum(values)
            sum_xy = sum(x * y for x, y in zip(numeric_times, values))
            sum_x2 = sum(x * x for x in numeric_times)
            
            # Calculate slope (trend)
            if n * sum_x2 - sum_x ** 2 == 0:
                slope = 0
            else:
                slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
            
            # Determine trend direction and magnitude
            if abs(slope) < 0.001:  # Very small slope threshold
                trend_direction = "stable"
                trend_magnitude = 0.0
            elif slope > 0:
                trend_direction = "improving"
                trend_magnitude = slope
            else:
                trend_direction = "degrading"
                trend_magnitude = abs(slope)
            
            # Calculate statistical significance (simple correlation test)
            mean_x = sum_x / n
            mean_y = sum_y / n
            numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(numeric_times, values))
            denom_x = sum((x - mean_x) ** 2 for x in numeric_times)
            denom_y = sum((y - mean_y) ** 2 for y in values)
            
            if denom_x > 0 and denom_y > 0:
                correlation = numerator / (denom_x * denom_y) ** 0.5
                confidence_level = abs(correlation)
                statistical_significance = confidence_level > 0.3  # Threshold for significance
            else:
                correlation = 0
                confidence_level = 0
                statistical_significance = False
            
            # Project future values
            current_time = (datetime.now() - base_time).total_seconds() / 3600
            projected_7d = values[-1] + slope * (7 * 24)  # 7 days in hours
            projected_30d = values[-1] + slope * (30 * 24)  # 30 days in hours
            
            return AccuracyTrend(
                model_name=model_name,
                metric_type=metric_type,
                trend_direction=trend_direction,
                trend_magnitude=trend_magnitude,
                confidence_level=confidence_level,
                period_days=days,
                data_points=len(data_points),
                statistical_significance=statistical_significance,
                projected_value_7d=projected_7d,
                projected_value_30d=projected_30d
            )
            
        except Exception as e:
            print(f"Failed to analyze accuracy trend: {e}")
            return None
    
    def _store_accuracy_trend(self, trend: AccuracyTrend):
        """Store accuracy trend analysis in database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO accuracy_trends 
                    (model_name, metric_type, trend_direction, trend_magnitude,
                     confidence_level, period_days, data_points, statistical_significance,
                     projected_value_7d, projected_value_30d, analysis_timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    trend.model_name,
                    trend.metric_type.value,
                    trend.trend_direction,
                    trend.trend_magnitude,
                    trend.confidence_level,
                    trend.period_days,
                    trend.data_points,
                    trend.statistical_significance,
                    trend.projected_value_7d,
                    trend.projected_value_30d,
                    datetime.now().isoformat()
                ))
        except Exception as e:
            print(f"Failed to store accuracy trend: {e}")
    
    def get_accuracy_summary(self, model_name: Optional[str] = None, 
                           hours: int = 24) -> Dict[str, Any]:
        """Get comprehensive accuracy summary for models"""
        cutoff_time = (datetime.now() - timedelta(hours=hours)).isoformat()
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Build query based on model filter
                if model_name:
                    query = '''
                        SELECT model_name, metric_type, AVG(value) as avg_value,
                               COUNT(*) as measurement_count, MIN(value) as min_value,
                               MAX(value) as max_value
                        FROM accuracy_metrics
                        WHERE model_name = ? AND timestamp > ?
                        GROUP BY model_name, metric_type
                    '''
                    cursor = conn.execute(query, (model_name, cutoff_time))
                else:
                    query = '''
                        SELECT model_name, metric_type, AVG(value) as avg_value,
                               COUNT(*) as measurement_count, MIN(value) as min_value,
                               MAX(value) as max_value
                        FROM accuracy_metrics
                        WHERE timestamp > ?
                        GROUP BY model_name, metric_type
                    '''
                    cursor = conn.execute(query, (cutoff_time,))
                
                results = cursor.fetchall()
                
                summary = {}
                for row in results:
                    model_name_key = row[0]
                    if model_name_key not in summary:
                        summary[model_name_key] = {}
                    
                    summary[model_name_key][row[1]] = {
                        "average_value": row[2],
                        "measurement_count": row[3],
                        "min_value": row[4],
                        "max_value": row[5]
                    }
                
                # Add trend information
                for model_key in summary.keys():
                    for metric_type in summary[model_key].keys():
                        trend = self._analyze_accuracy_trend(model_key, AccuracyMetricType(metric_type))
                        if trend:
                            summary[model_key][metric_type]["trend"] = {
                                "direction": trend.trend_direction,
                                "magnitude": trend.trend_magnitude,
                                "confidence": trend.confidence_level,
                                "statistical_significance": trend.statistical_significance
                            }
                
                return summary
                
        except Exception as e:
            print(f"Failed to get accuracy summary: {e}")
            return {}
    
    def get_active_alerts(self, severity: Optional[AlertSeverity] = None) -> List[AccuracyAlert]:
        """Get currently active accuracy alerts"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if severity:
                    query = '''
                        SELECT alert_id, model_name, metric_type, severity, current_value,
                               threshold_value, trend_direction, sample_size, confidence_level,
                               message, recommendations, acknowledged, timestamp
                        FROM accuracy_alerts
                        WHERE severity = ? AND acknowledged = FALSE
                        ORDER BY timestamp DESC
                    '''
                    cursor = conn.execute(query, (severity.value,))
                else:
                    query = '''
                        SELECT alert_id, model_name, metric_type, severity, current_value,
                               threshold_value, trend_direction, sample_size, confidence_level,
                               message, recommendations, acknowledged, timestamp
                        FROM accuracy_alerts
                        WHERE acknowledged = FALSE
                        ORDER BY timestamp DESC
                    '''
                    cursor = conn.execute(query)
                
                alerts = []
                for row in cursor.fetchall():
                    alerts.append(AccuracyAlert(
                        alert_id=row[0],
                        model_name=row[1],
                        metric_type=AccuracyMetricType(row[2]),
                        severity=AlertSeverity(row[3]),
                        current_value=row[4],
                        threshold_value=row[5],
                        trend_direction=row[6],
                        sample_size=row[7],
                        confidence_level=row[8],
                        message=row[9],
                        recommendations=json.loads(row[10]) if row[10] else [],
                        acknowledged=row[11],
                        timestamp=row[12]
                    ))
                
                return alerts
                
        except Exception as e:
            print(f"Failed to get active alerts: {e}")
            return []
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an accuracy alert"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute('''
                    UPDATE accuracy_alerts 
                    SET acknowledged = TRUE 
                    WHERE alert_id = ?
                ''', (alert_id,))
                
                if cursor.rowcount > 0:
                    # Remove from active alerts
                    if alert_id in self.active_alerts:
                        del self.active_alerts[alert_id]
                    return True
                
                return False
                
        except Exception as e:
            print(f"Failed to acknowledge alert: {e}")
            return False
    
    def start_monitoring(self, check_interval_seconds: int = 300):
        """Start continuous accuracy monitoring"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            args=(check_interval_seconds,),
            daemon=True
        )
        self.monitoring_thread.start()
        print(f"🔍 Started accuracy monitoring (checking every {check_interval_seconds}s)")
    
    def stop_monitoring(self):
        """Stop continuous accuracy monitoring"""
        self.monitoring_active = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        print("⏹️ Stopped accuracy monitoring")
    
    def _monitoring_loop(self, check_interval_seconds: int):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                # Check all configured thresholds
                for threshold in self.accuracy_thresholds.values():
                    recent_metrics = self._get_recent_accuracy_metrics(
                        threshold.model_name,
                        threshold.metric_type,
                        threshold.evaluation_window_hours
                    )
                    
                    if len(recent_metrics) >= threshold.min_sample_size:
                        # Create a synthetic metric for threshold checking
                        windowed_accuracy = self._calculate_windowed_accuracy(recent_metrics)
                        synthetic_metric = AccuracyMetric(
                            metric_id=f"monitoring_{threshold.threshold_id}_{int(time.time())}",
                            model_name=threshold.model_name,
                            metric_type=threshold.metric_type,
                            value=windowed_accuracy,
                            sample_size=len(recent_metrics),
                            confidence_interval=(windowed_accuracy * 0.95, windowed_accuracy * 1.05),
                            metadata={"source": "monitoring_loop"}
                        )
                        
                        self._check_accuracy_thresholds(synthetic_metric)
                
                time.sleep(check_interval_seconds)
                
            except Exception as e:
                print(f"Error in monitoring loop: {e}")
                time.sleep(check_interval_seconds)

# Alert Channel Implementations

class EmailAlertChannel:
    """Email alert channel implementation"""
    
    def __init__(self, smtp_server: str = "localhost", smtp_port: int = 587,
                 username: str = "", password: str = "", recipients: List[str] = None):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.recipients = recipients or ["ai-team@company.com"]
    
    def send_alert(self, alert: AccuracyAlert):
        """Send alert via email"""
        try:
            # Create email message
            msg = MimeMultipart()
            msg['From'] = self.username
            msg['To'] = ", ".join(self.recipients)
            msg['Subject'] = f"AI Accuracy Alert: {alert.severity.value.upper()} - {alert.model_name}"
            
            # Create email body
            body = f"""
AI Accuracy Alert

Model: {alert.model_name}
Metric: {alert.metric_type.value}
Severity: {alert.severity.value.upper()}
Current Value: {alert.current_value:.4f}
Threshold: {alert.threshold_value:.4f}
Trend: {alert.trend_direction}
Sample Size: {alert.sample_size}

Message: {alert.message}

Recommendations:
{chr(10).join('- ' + rec for rec in alert.recommendations)}

Alert ID: {alert.alert_id}
Timestamp: {alert.timestamp}
"""
            
            msg.attach(MimeText(body, 'plain'))
            
            # Send email (mock implementation)
            print(f"📧 Email alert sent to {self.recipients}: {alert.message}")
            
        except Exception as e:
            print(f"Failed to send email alert: {e}")

class WebhookAlertChannel:
    """Webhook alert channel implementation"""
    
    def __init__(self, webhook_url: str = "https://hooks.slack.com/webhook"):
        self.webhook_url = webhook_url
    
    def send_alert(self, alert: AccuracyAlert):
        """Send alert via webhook"""
        try:
            # Create webhook payload
            payload = {
                "text": f"AI Accuracy Alert: {alert.severity.value.upper()}",
                "attachments": [
                    {
                        "color": self._get_color_for_severity(alert.severity),
                        "fields": [
                            {"title": "Model", "value": alert.model_name, "short": True},
                            {"title": "Metric", "value": alert.metric_type.value, "short": True},
                            {"title": "Current Value", "value": f"{alert.current_value:.4f}", "short": True},
                            {"title": "Threshold", "value": f"{alert.threshold_value:.4f}", "short": True},
                            {"title": "Trend", "value": alert.trend_direction, "short": True},
                            {"title": "Sample Size", "value": str(alert.sample_size), "short": True}
                        ],
                        "text": alert.message,
                        "footer": f"Alert ID: {alert.alert_id}",
                        "ts": int(datetime.fromisoformat(alert.timestamp).timestamp())
                    }
                ]
            }
            
            # Send webhook (mock implementation)
            print(f"🔗 Webhook alert sent: {alert.message}")
            
        except Exception as e:
            print(f"Failed to send webhook alert: {e}")
    
    def _get_color_for_severity(self, severity: AlertSeverity) -> str:
        """Get color code for alert severity"""
        colors = {
            AlertSeverity.INFO: "#36a64f",
            AlertSeverity.WARNING: "#ffeb3b",
            AlertSeverity.CRITICAL: "#ff9800",
            AlertSeverity.EMERGENCY: "#f44336"
        }
        return colors.get(severity, "#808080")

class DatabaseAlertChannel:
    """Database alert channel implementation"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
    
    def send_alert(self, alert: AccuracyAlert):
        """Store alert notification in database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT OR IGNORE INTO alert_notifications
                    (alert_id, notification_type, channel, status, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    alert.alert_id,
                    "accuracy_alert",
                    "database",
                    "sent",
                    datetime.now().isoformat()
                ))
            
            print(f"💾 Database alert notification stored: {alert.alert_id}")
            
        except Exception as e:
            print(f"Failed to store database alert notification: {e}")

# Utility functions for testing and simulation
def simulate_accuracy_data(tracker: AIPredictionAccuracyTracker, 
                         model_name: str, metric_type: AccuracyMetricType,
                         base_accuracy: float = 0.85, num_points: int = 100):
    """Simulate accuracy data for testing purposes"""
    import random
    
    for i in range(num_points):
        # Add some noise and trend
        noise = random.gauss(0, 0.02)
        trend = -0.0001 * i  # Slight degradation over time
        value = base_accuracy + noise + trend
        
        metric = AccuracyMetric(
            metric_id=f"sim_{model_name}_{i}",
            model_name=model_name,
            metric_type=metric_type,
            value=max(0, min(1, value)),  # Clamp to [0, 1]
            sample_size=random.randint(50, 200),
            confidence_interval=(value - 0.01, value + 0.01),
            metadata={"source": "simulation"},
            timestamp=(datetime.now() - timedelta(hours=num_points-i)).isoformat()
        )
        
        tracker.track_accuracy_metric(metric)

if __name__ == "__main__":
    # Example usage
    tracker = AIPredictionAccuracyTracker()
    
    # Start monitoring
    tracker.start_monitoring(check_interval_seconds=60)
    
    # Simulate some accuracy data
    simulate_accuracy_data(tracker, "viral-predictor", AccuracyMetricType.CLASSIFICATION_ACCURACY)
    simulate_accuracy_data(tracker, "pattern-recognizer", AccuracyMetricType.PRECISION)
    
    # Get accuracy summary
    summary = tracker.get_accuracy_summary(hours=24)
    print("Accuracy Summary:", json.dumps(summary, indent=2))
    
    # Get active alerts
    alerts = tracker.get_active_alerts()
    print(f"Active Alerts: {len(alerts)}")
    
    # Stop monitoring
    tracker.stop_monitoring()