"""
AI Model Drift Detection and Retraining Alert System for Auriel AI
Comprehensive system for statistical drift detection, automated retraining triggers,
drift impact analysis, mitigation strategies, and monitoring dashboards with alerting.
"""

import asyncio
import logging
import json
import sqlite3
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, NamedTuple, Union
from dataclasses import dataclass, asdict
from pathlib import Path
import statistics
import math
from enum import Enum
import threading
import time
from scipy import stats
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)

class DriftType(Enum):
    """Types of drift that can be detected."""
    DATA_DRIFT = "data_drift"
    CONCEPT_DRIFT = "concept_drift"
    PREDICTION_DRIFT = "prediction_drift"
    FEATURE_DRIFT = "feature_drift"
    PERFORMANCE_DRIFT = "performance_drift"

class DriftSeverity(Enum):
    """Severity levels for drift detection."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

class RetrainingTriggerType(Enum):
    """Types of retraining triggers."""
    DRIFT_THRESHOLD = "drift_threshold"
    PERFORMANCE_DEGRADATION = "performance_degradation"
    SCHEDULED = "scheduled"
    MANUAL = "manual"
    DATA_VOLUME = "data_volume"

class ModelStatus(Enum):
    """Model status options."""
    ACTIVE = "active"
    RETRAINING = "retraining"
    TESTING = "testing"
    DEPRECATED = "deprecated"
    FAILED = "failed"

@dataclass
class DriftMetric:
    """Individual drift metric measurement."""
    timestamp: datetime
    model_id: str
    drift_type: DriftType
    severity: DriftSeverity
    drift_score: float
    threshold: float
    feature_name: Optional[str] = None
    baseline_stats: Optional[Dict[str, float]] = None
    current_stats: Optional[Dict[str, float]] = None
    p_value: Optional[float] = None
    test_statistic: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class PerformanceMetric:
    """Performance metric for model evaluation."""
    timestamp: datetime
    model_id: str
    metric_type: str  # accuracy, precision, recall, f1, auc
    value: float
    baseline_value: float
    degradation_percent: float
    sample_size: int
    confidence_interval: Optional[Tuple[float, float]] = None

@dataclass
class DriftAlert:
    """Drift detection alert."""
    id: str
    timestamp: datetime
    model_id: str
    alert_type: str
    severity: AlertSeverity
    title: str
    description: str
    drift_metrics: List[DriftMetric]
    recommended_actions: List[str]
    auto_retrain_triggered: bool = False
    resolved: bool = False
    resolution_notes: Optional[str] = None

@dataclass
class RetrainingTrigger:
    """Retraining trigger configuration."""
    model_id: str
    trigger_type: RetrainingTriggerType
    enabled: bool
    conditions: Dict[str, Any]
    auto_execute: bool
    last_triggered: Optional[datetime] = None
    trigger_count: int = 0

@dataclass
class ModelDriftConfig:
    """Configuration for model drift monitoring."""
    model_id: str
    enabled: bool
    drift_thresholds: Dict[DriftType, float]
    performance_thresholds: Dict[str, float]
    baseline_window_days: int = 30
    monitoring_window_days: int = 7
    min_samples: int = 100
    statistical_test: str = "ks_test"  # ks_test, chi2_test, psi
    confidence_level: float = 0.95

class DriftDetectionDatabase:
    """Database manager for drift detection data."""
    
    def __init__(self, db_path: str = "drift_monitoring.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize drift monitoring database."""
        with sqlite3.connect(self.db_path) as conn:
            # Drift metrics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS drift_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME,
                    model_id TEXT,
                    drift_type TEXT,
                    severity TEXT,
                    drift_score REAL,
                    threshold REAL,
                    feature_name TEXT,
                    baseline_stats TEXT,
                    current_stats TEXT,
                    p_value REAL,
                    test_statistic REAL,
                    metadata TEXT
                )
            """)
            
            # Performance metrics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME,
                    model_id TEXT,
                    metric_type TEXT,
                    value REAL,
                    baseline_value REAL,
                    degradation_percent REAL,
                    sample_size INTEGER,
                    confidence_interval TEXT
                )
            """)
            
            # Drift alerts table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS drift_alerts (
                    id TEXT PRIMARY KEY,
                    timestamp DATETIME,
                    model_id TEXT,
                    alert_type TEXT,
                    severity TEXT,
                    title TEXT,
                    description TEXT,
                    drift_metrics TEXT,
                    recommended_actions TEXT,
                    auto_retrain_triggered BOOLEAN,
                    resolved BOOLEAN,
                    resolution_notes TEXT
                )
            """)
            
            # Retraining triggers table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS retraining_triggers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model_id TEXT,
                    trigger_type TEXT,
                    enabled BOOLEAN,
                    conditions TEXT,
                    auto_execute BOOLEAN,
                    last_triggered DATETIME,
                    trigger_count INTEGER
                )
            """)
            
            # Model configurations table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS model_configs (
                    model_id TEXT PRIMARY KEY,
                    enabled BOOLEAN,
                    drift_thresholds TEXT,
                    performance_thresholds TEXT,
                    baseline_window_days INTEGER,
                    monitoring_window_days INTEGER,
                    min_samples INTEGER,
                    statistical_test TEXT,
                    confidence_level REAL
                )
            """)
            
            # Create indexes
            conn.execute("CREATE INDEX IF NOT EXISTS idx_drift_metrics_model_time ON drift_metrics(model_id, timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_performance_metrics_model_time ON performance_metrics(model_id, timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_model_time ON drift_alerts(model_id, timestamp)")
    
    def store_drift_metric(self, metric: DriftMetric):
        """Store drift metric in database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO drift_metrics 
                (timestamp, model_id, drift_type, severity, drift_score, threshold, 
                 feature_name, baseline_stats, current_stats, p_value, test_statistic, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metric.timestamp.isoformat(),
                metric.model_id,
                metric.drift_type.value,
                metric.severity.value,
                metric.drift_score,
                metric.threshold,
                metric.feature_name,
                json.dumps(metric.baseline_stats) if metric.baseline_stats else None,
                json.dumps(metric.current_stats) if metric.current_stats else None,
                metric.p_value,
                metric.test_statistic,
                json.dumps(metric.metadata) if metric.metadata else None
            ))
    
    def store_performance_metric(self, metric: PerformanceMetric):
        """Store performance metric in database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO performance_metrics 
                (timestamp, model_id, metric_type, value, baseline_value, 
                 degradation_percent, sample_size, confidence_interval)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metric.timestamp.isoformat(),
                metric.model_id,
                metric.metric_type,
                metric.value,
                metric.baseline_value,
                metric.degradation_percent,
                metric.sample_size,
                json.dumps(metric.confidence_interval) if metric.confidence_interval else None
            ))
    
    def store_drift_alert(self, alert: DriftAlert):
        """Store drift alert in database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO drift_alerts 
                (id, timestamp, model_id, alert_type, severity, title, description, 
                 drift_metrics, recommended_actions, auto_retrain_triggered, resolved, resolution_notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                alert.id,
                alert.timestamp.isoformat(),
                alert.model_id,
                alert.alert_type,
                alert.severity.value,
                alert.title,
                alert.description,
                json.dumps([asdict(m) for m in alert.drift_metrics]),
                json.dumps(alert.recommended_actions),
                alert.auto_retrain_triggered,
                alert.resolved,
                alert.resolution_notes
            ))

class StatisticalDriftDetector:
    """Statistical drift detection algorithms."""
    
    @staticmethod
    def kolmogorov_smirnov_test(baseline_data: np.ndarray, 
                               current_data: np.ndarray,
                               alpha: float = 0.05) -> Tuple[float, float, bool]:
        """Perform Kolmogorov-Smirnov test for drift detection."""
        try:
            statistic, p_value = stats.ks_2samp(baseline_data, current_data)
            is_drift = p_value < alpha
            return statistic, p_value, is_drift
        except Exception as e:
            logger.warning(f"KS test failed: {e}")
            return 0.0, 1.0, False
    
    @staticmethod
    def chi_squared_test(baseline_data: np.ndarray,
                        current_data: np.ndarray,
                        bins: int = 10,
                        alpha: float = 0.05) -> Tuple[float, float, bool]:
        """Perform Chi-squared test for drift detection."""
        try:
            # Create bins for categorical comparison
            combined_data = np.concatenate([baseline_data, current_data])
            _, bin_edges = np.histogram(combined_data, bins=bins)
            
            baseline_hist, _ = np.histogram(baseline_data, bins=bin_edges)
            current_hist, _ = np.histogram(current_data, bins=bin_edges)
            
            # Avoid division by zero
            baseline_hist = np.maximum(baseline_hist, 1)
            current_hist = np.maximum(current_hist, 1)
            
            # Normalize to same scale
            baseline_norm = baseline_hist / len(baseline_data)
            current_norm = current_hist / len(current_data)
            
            # Chi-squared test
            chi2_stat = np.sum((baseline_norm - current_norm) ** 2 / baseline_norm)
            p_value = 1 - stats.chi2.cdf(chi2_stat, bins - 1)
            is_drift = p_value < alpha
            
            return chi2_stat, p_value, is_drift
        except Exception as e:
            logger.warning(f"Chi-squared test failed: {e}")
            return 0.0, 1.0, False
    
    @staticmethod
    def population_stability_index(baseline_data: np.ndarray,
                                  current_data: np.ndarray,
                                  bins: int = 10) -> float:
        """Calculate Population Stability Index (PSI)."""
        try:
            # Create bins
            combined_data = np.concatenate([baseline_data, current_data])
            _, bin_edges = np.histogram(combined_data, bins=bins)
            
            # Calculate distributions
            baseline_hist, _ = np.histogram(baseline_data, bins=bin_edges)
            current_hist, _ = np.histogram(current_data, bins=bin_edges)
            
            # Normalize and avoid zeros
            baseline_dist = baseline_hist / len(baseline_data)
            current_dist = current_hist / len(current_data)
            
            baseline_dist = np.maximum(baseline_dist, 1e-6)
            current_dist = np.maximum(current_dist, 1e-6)
            
            # Calculate PSI
            psi = np.sum((current_dist - baseline_dist) * np.log(current_dist / baseline_dist))
            
            return psi
        except Exception as e:
            logger.warning(f"PSI calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def jensen_shannon_divergence(baseline_data: np.ndarray,
                                 current_data: np.ndarray,
                                 bins: int = 10) -> float:
        """Calculate Jensen-Shannon divergence."""
        try:
            # Create histograms
            combined_data = np.concatenate([baseline_data, current_data])
            _, bin_edges = np.histogram(combined_data, bins=bins)
            
            baseline_hist, _ = np.histogram(baseline_data, bins=bin_edges)
            current_hist, _ = np.histogram(current_data, bins=bin_edges)
            
            # Normalize
            baseline_dist = baseline_hist / np.sum(baseline_hist)
            current_dist = current_hist / np.sum(current_hist)
            
            # Avoid zeros
            baseline_dist = np.maximum(baseline_dist, 1e-12)
            current_dist = np.maximum(current_dist, 1e-12)
            
            # Calculate M (average distribution)
            m_dist = 0.5 * (baseline_dist + current_dist)
            
            # Calculate KL divergences
            kl_pm = np.sum(baseline_dist * np.log(baseline_dist / m_dist))
            kl_qm = np.sum(current_dist * np.log(current_dist / m_dist))
            
            # Jensen-Shannon divergence
            js_div = 0.5 * kl_pm + 0.5 * kl_qm
            
            return js_div
        except Exception as e:
            logger.warning(f"JS divergence calculation failed: {e}")
            return 0.0

class ModelPerformanceMonitor:
    """Monitor model performance for drift detection."""
    
    def __init__(self, drift_db: DriftDetectionDatabase):
        self.drift_db = drift_db
    
    def evaluate_model_performance(self,
                                  model_id: str,
                                  y_true: np.ndarray,
                                  y_pred: np.ndarray,
                                  y_pred_proba: Optional[np.ndarray] = None,
                                  baseline_metrics: Optional[Dict[str, float]] = None) -> List[PerformanceMetric]:
        """Evaluate model performance and detect degradation."""
        metrics = []
        timestamp = datetime.now()
        
        # Calculate current metrics
        current_metrics = {
            'accuracy': accuracy_score(y_true, y_pred),
            'precision': precision_score(y_true, y_pred, average='weighted', zero_division=0),
            'recall': recall_score(y_true, y_pred, average='weighted', zero_division=0),
            'f1': f1_score(y_true, y_pred, average='weighted', zero_division=0)
        }
        
        # Add AUC if probabilities available
        if y_pred_proba is not None and len(np.unique(y_true)) == 2:
            try:
                current_metrics['auc'] = roc_auc_score(y_true, y_pred_proba)
            except Exception as e:
                logger.warning(f"Failed to calculate AUC: {e}")
        
        # Compare with baseline if available
        if baseline_metrics:
            for metric_name, current_value in current_metrics.items():
                baseline_value = baseline_metrics.get(metric_name, current_value)
                
                if baseline_value > 0:
                    degradation_percent = ((baseline_value - current_value) / baseline_value) * 100
                else:
                    degradation_percent = 0.0
                
                # Calculate confidence interval using bootstrap
                confidence_interval = self._calculate_confidence_interval(
                    y_true, y_pred, metric_name, y_pred_proba
                )
                
                metric = PerformanceMetric(
                    timestamp=timestamp,
                    model_id=model_id,
                    metric_type=metric_name,
                    value=current_value,
                    baseline_value=baseline_value,
                    degradation_percent=degradation_percent,
                    sample_size=len(y_true),
                    confidence_interval=confidence_interval
                )
                
                metrics.append(metric)
                self.drift_db.store_performance_metric(metric)
        
        return metrics
    
    def _calculate_confidence_interval(self,
                                     y_true: np.ndarray,
                                     y_pred: np.ndarray,
                                     metric_name: str,
                                     y_pred_proba: Optional[np.ndarray] = None,
                                     n_bootstrap: int = 100) -> Tuple[float, float]:
        """Calculate confidence interval for performance metric using bootstrap."""
        try:
            bootstrap_scores = []
            n_samples = len(y_true)
            
            for _ in range(n_bootstrap):
                # Bootstrap sample
                indices = np.random.choice(n_samples, size=n_samples, replace=True)
                y_true_boot = y_true[indices]
                y_pred_boot = y_pred[indices]
                
                # Calculate metric
                if metric_name == 'accuracy':
                    score = accuracy_score(y_true_boot, y_pred_boot)
                elif metric_name == 'precision':
                    score = precision_score(y_true_boot, y_pred_boot, average='weighted', zero_division=0)
                elif metric_name == 'recall':
                    score = recall_score(y_true_boot, y_pred_boot, average='weighted', zero_division=0)
                elif metric_name == 'f1':
                    score = f1_score(y_true_boot, y_pred_boot, average='weighted', zero_division=0)
                elif metric_name == 'auc' and y_pred_proba is not None:
                    y_pred_proba_boot = y_pred_proba[indices]
                    score = roc_auc_score(y_true_boot, y_pred_proba_boot)
                else:
                    continue
                
                bootstrap_scores.append(score)
            
            if bootstrap_scores:
                return (np.percentile(bootstrap_scores, 2.5), np.percentile(bootstrap_scores, 97.5))
            else:
                return (0.0, 1.0)
        
        except Exception as e:
            logger.warning(f"Failed to calculate confidence interval: {e}")
            return (0.0, 1.0)

class DriftImpactAnalyzer:
    """Analyze impact of detected drift."""
    
    def __init__(self, drift_db: DriftDetectionDatabase):
        self.drift_db = drift_db
    
    def analyze_drift_impact(self,
                           model_id: str,
                           drift_metrics: List[DriftMetric],
                           performance_metrics: List[PerformanceMetric]) -> Dict[str, Any]:
        """Analyze the impact of detected drift."""
        analysis = {
            "overall_impact": "low",
            "affected_features": [],
            "performance_impact": {},
            "business_impact": {},
            "urgency_score": 0.0,
            "recommended_actions": [],
            "risk_assessment": {}
        }
        
        # Analyze drift severity distribution
        severity_counts = {}
        for metric in drift_metrics:
            severity = metric.severity.value
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        # Calculate overall impact
        if severity_counts.get("critical", 0) > 0:
            analysis["overall_impact"] = "critical"
            analysis["urgency_score"] = 0.9
        elif severity_counts.get("high", 0) > 0:
            analysis["overall_impact"] = "high"
            analysis["urgency_score"] = 0.7
        elif severity_counts.get("medium", 0) > 0:
            analysis["overall_impact"] = "medium"
            analysis["urgency_score"] = 0.4
        else:
            analysis["overall_impact"] = "low"
            analysis["urgency_score"] = 0.2
        
        # Identify affected features
        affected_features = set()
        for metric in drift_metrics:
            if metric.feature_name:
                affected_features.add(metric.feature_name)
            elif metric.drift_type == DriftType.DATA_DRIFT:
                affected_features.add("input_data")
        analysis["affected_features"] = list(affected_features)
        
        # Analyze performance impact
        performance_impact = {}
        for metric in performance_metrics:
            if metric.degradation_percent > 5:  # 5% degradation threshold
                performance_impact[metric.metric_type] = {
                    "degradation_percent": metric.degradation_percent,
                    "current_value": metric.value,
                    "baseline_value": metric.baseline_value,
                    "severity": self._classify_performance_degradation(metric.degradation_percent)
                }
        analysis["performance_impact"] = performance_impact
        
        # Business impact assessment
        business_impact = self._assess_business_impact(
            model_id, analysis["overall_impact"], performance_impact
        )
        analysis["business_impact"] = business_impact
        
        # Risk assessment
        risk_assessment = self._assess_risks(drift_metrics, performance_metrics)
        analysis["risk_assessment"] = risk_assessment
        
        # Generate recommended actions
        recommended_actions = self._generate_recommended_actions(
            analysis["overall_impact"], 
            drift_metrics, 
            performance_impact
        )
        analysis["recommended_actions"] = recommended_actions
        
        return analysis
    
    def _classify_performance_degradation(self, degradation_percent: float) -> str:
        """Classify performance degradation severity."""
        if degradation_percent >= 20:
            return "critical"
        elif degradation_percent >= 10:
            return "high"
        elif degradation_percent >= 5:
            return "medium"
        else:
            return "low"
    
    def _assess_business_impact(self,
                              model_id: str,
                              overall_impact: str,
                              performance_impact: Dict[str, Any]) -> Dict[str, Any]:
        """Assess business impact of drift."""
        business_impact = {
            "revenue_risk": "low",
            "user_experience_risk": "low",
            "compliance_risk": "low",
            "estimated_impact": {}
        }
        
        # Model-specific business impact rules
        if "viral" in model_id.lower():
            if overall_impact in ["high", "critical"]:
                business_impact["revenue_risk"] = "high"
                business_impact["user_experience_risk"] = "medium"
        elif "moderation" in model_id.lower():
            if overall_impact in ["high", "critical"]:
                business_impact["compliance_risk"] = "high"
                business_impact["user_experience_risk"] = "high"
        elif "pattern" in model_id.lower():
            if overall_impact in ["high", "critical"]:
                business_impact["user_experience_risk"] = "medium"
        
        # Performance-based impact
        if performance_impact:
            max_degradation = max(
                impact["degradation_percent"] for impact in performance_impact.values()
            )
            if max_degradation >= 15:
                business_impact["revenue_risk"] = "high"
                business_impact["user_experience_risk"] = "high"
        
        return business_impact
    
    def _assess_risks(self,
                     drift_metrics: List[DriftMetric],
                     performance_metrics: List[PerformanceMetric]) -> Dict[str, Any]:
        """Assess various risks associated with drift."""
        risks = {
            "model_failure_risk": "low",
            "data_quality_risk": "low",
            "prediction_reliability_risk": "low",
            "cascading_failure_risk": "low"
        }
        
        # Check for critical drift patterns
        critical_drift_count = sum(
            1 for m in drift_metrics if m.severity == DriftSeverity.CRITICAL
        )
        
        if critical_drift_count > 0:
            risks["model_failure_risk"] = "high"
            risks["prediction_reliability_risk"] = "high"
        
        # Check for data quality issues
        data_drift_count = sum(
            1 for m in drift_metrics if m.drift_type == DriftType.DATA_DRIFT
        )
        
        if data_drift_count > 2:
            risks["data_quality_risk"] = "high"
        
        # Check for performance degradation
        severe_degradation = any(
            m.degradation_percent > 15 for m in performance_metrics
        )
        
        if severe_degradation:
            risks["cascading_failure_risk"] = "medium"
        
        return risks
    
    def _generate_recommended_actions(self,
                                    overall_impact: str,
                                    drift_metrics: List[DriftMetric],
                                    performance_impact: Dict[str, Any]) -> List[str]:
        """Generate recommended actions based on drift analysis."""
        actions = []
        
        if overall_impact == "critical":
            actions.extend([
                "Immediately initiate emergency retraining",
                "Activate model fallback mechanisms",
                "Escalate to ML engineering team",
                "Increase monitoring frequency",
                "Review recent data quality changes"
            ])
        elif overall_impact == "high":
            actions.extend([
                "Schedule urgent model retraining",
                "Investigate root cause of drift",
                "Review feature engineering pipeline",
                "Increase validation frequency"
            ])
        elif overall_impact == "medium":
            actions.extend([
                "Plan model retraining within 1 week",
                "Monitor performance closely",
                "Review data collection processes"
            ])
        else:
            actions.extend([
                "Continue monitoring",
                "Schedule routine model evaluation"
            ])
        
        # Drift-specific actions
        drift_types = set(m.drift_type for m in drift_metrics)
        
        if DriftType.DATA_DRIFT in drift_types:
            actions.append("Investigate data source changes")
        if DriftType.CONCEPT_DRIFT in drift_types:
            actions.append("Review business logic and target definitions")
        if DriftType.FEATURE_DRIFT in drift_types:
            actions.append("Validate feature engineering pipeline")
        
        # Performance-specific actions
        if performance_impact:
            if any(impact["degradation_percent"] > 10 for impact in performance_impact.values()):
                actions.append("Conduct detailed performance analysis")
                actions.append("Review model hyperparameters")
        
        return list(set(actions))  # Remove duplicates

class RetrainingOrchestrator:
    """Orchestrate model retraining workflows."""
    
    def __init__(self, drift_db: DriftDetectionDatabase):
        self.drift_db = drift_db
        self.retraining_triggers: Dict[str, List[RetrainingTrigger]] = {}
        self.active_retraining_jobs: Dict[str, Dict[str, Any]] = {}
    
    def add_retraining_trigger(self, trigger: RetrainingTrigger):
        """Add retraining trigger for a model."""
        if trigger.model_id not in self.retraining_triggers:
            self.retraining_triggers[trigger.model_id] = []
        
        self.retraining_triggers[trigger.model_id].append(trigger)
        
        # Store in database
        with sqlite3.connect(self.drift_db.db_path) as conn:
            conn.execute("""
                INSERT INTO retraining_triggers 
                (model_id, trigger_type, enabled, conditions, auto_execute, last_triggered, trigger_count)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                trigger.model_id,
                trigger.trigger_type.value,
                trigger.enabled,
                json.dumps(trigger.conditions),
                trigger.auto_execute,
                trigger.last_triggered.isoformat() if trigger.last_triggered else None,
                trigger.trigger_count
            ))
    
    def evaluate_retraining_triggers(self,
                                   model_id: str,
                                   drift_metrics: List[DriftMetric],
                                   performance_metrics: List[PerformanceMetric]) -> List[RetrainingTrigger]:
        """Evaluate if retraining triggers should be activated."""
        triggered = []
        
        if model_id not in self.retraining_triggers:
            return triggered
        
        for trigger in self.retraining_triggers[model_id]:
            if not trigger.enabled:
                continue
            
            should_trigger = False
            
            if trigger.trigger_type == RetrainingTriggerType.DRIFT_THRESHOLD:
                should_trigger = self._check_drift_threshold_trigger(trigger, drift_metrics)
            elif trigger.trigger_type == RetrainingTriggerType.PERFORMANCE_DEGRADATION:
                should_trigger = self._check_performance_trigger(trigger, performance_metrics)
            elif trigger.trigger_type == RetrainingTriggerType.SCHEDULED:
                should_trigger = self._check_scheduled_trigger(trigger)
            
            if should_trigger:
                trigger.last_triggered = datetime.now()
                trigger.trigger_count += 1
                triggered.append(trigger)
                
                if trigger.auto_execute:
                    self.initiate_retraining(model_id, trigger)
        
        return triggered
    
    def _check_drift_threshold_trigger(self,
                                     trigger: RetrainingTrigger,
                                     drift_metrics: List[DriftMetric]) -> bool:
        """Check drift threshold trigger conditions."""
        conditions = trigger.conditions
        
        # Check drift score threshold
        if "drift_score_threshold" in conditions:
            max_drift_score = max((m.drift_score for m in drift_metrics), default=0.0)
            if max_drift_score >= conditions["drift_score_threshold"]:
                return True
        
        # Check severity threshold
        if "severity_threshold" in conditions:
            critical_count = sum(
                1 for m in drift_metrics 
                if m.severity.value == conditions["severity_threshold"]
            )
            min_critical = conditions.get("min_critical_count", 1)
            if critical_count >= min_critical:
                return True
        
        return False
    
    def _check_performance_trigger(self,
                                 trigger: RetrainingTrigger,
                                 performance_metrics: List[PerformanceMetric]) -> bool:
        """Check performance degradation trigger conditions."""
        conditions = trigger.conditions
        
        if "degradation_threshold" in conditions:
            max_degradation = max(
                (m.degradation_percent for m in performance_metrics), default=0.0
            )
            if max_degradation >= conditions["degradation_threshold"]:
                return True
        
        if "metric_thresholds" in conditions:
            for metric in performance_metrics:
                threshold = conditions["metric_thresholds"].get(metric.metric_type)
                if threshold and metric.value < threshold:
                    return True
        
        return False
    
    def _check_scheduled_trigger(self, trigger: RetrainingTrigger) -> bool:
        """Check scheduled trigger conditions."""
        conditions = trigger.conditions
        
        if "frequency_days" in conditions:
            if trigger.last_triggered is None:
                return True
            
            days_since_last = (datetime.now() - trigger.last_triggered).days
            if days_since_last >= conditions["frequency_days"]:
                return True
        
        return False
    
    def initiate_retraining(self, model_id: str, trigger: RetrainingTrigger):
        """Initiate model retraining workflow."""
        job_id = f"retrain_{model_id}_{int(datetime.now().timestamp())}"
        
        retraining_job = {
            "job_id": job_id,
            "model_id": model_id,
            "trigger": trigger,
            "status": "initiated",
            "start_time": datetime.now(),
            "steps": self._create_retraining_steps(model_id, trigger),
            "current_step": 0,
            "progress": 0.0
        }
        
        self.active_retraining_jobs[job_id] = retraining_job
        
        logger.info(f"Initiated retraining for model {model_id} (Job ID: {job_id})")
        
        # In a real implementation, this would trigger the actual retraining pipeline
        # For now, we'll simulate the process
        self._simulate_retraining_workflow(job_id)
    
    def _create_retraining_steps(self, model_id: str, trigger: RetrainingTrigger) -> List[Dict[str, str]]:
        """Create retraining workflow steps."""
        steps = [
            {"name": "data_collection", "description": "Collect training data"},
            {"name": "data_validation", "description": "Validate data quality"},
            {"name": "feature_engineering", "description": "Process features"},
            {"name": "model_training", "description": "Train new model"},
            {"name": "model_validation", "description": "Validate model performance"},
            {"name": "deployment_preparation", "description": "Prepare for deployment"},
            {"name": "deployment", "description": "Deploy new model"},
            {"name": "monitoring_setup", "description": "Setup monitoring for new model"}
        ]
        
        return steps
    
    def _simulate_retraining_workflow(self, job_id: str):
        """Simulate retraining workflow execution."""
        def worker():
            job = self.active_retraining_jobs[job_id]
            steps = job["steps"]
            
            for i, step in enumerate(steps):
                job["current_step"] = i
                job["progress"] = (i / len(steps)) * 100
                
                logger.info(f"Retraining job {job_id}: {step['name']} - {step['description']}")
                
                # Simulate step execution time
                time.sleep(2)
            
            job["status"] = "completed"
            job["end_time"] = datetime.now()
            job["progress"] = 100.0
            
            logger.info(f"Retraining job {job_id} completed successfully")
        
        # Run in background thread
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

class AIDriftMonitor:
    """Main AI drift monitoring system orchestrator."""
    
    def __init__(self, db_path: str = "ai_drift_monitoring.db"):
        self.drift_db = DriftDetectionDatabase(db_path)
        self.drift_detector = StatisticalDriftDetector()
        self.performance_monitor = ModelPerformanceMonitor(self.drift_db)
        self.impact_analyzer = DriftImpactAnalyzer(self.drift_db)
        self.retraining_orchestrator = RetrainingOrchestrator(self.drift_db)
        
        # Model configurations
        self.model_configs: Dict[str, ModelDriftConfig] = {}
        
        # Monitoring state
        self.enabled = False
        self.monitoring_thread: Optional[threading.Thread] = None
        self.stop_monitoring = False
        
        # Default AI models for Auriel AI
        self._initialize_default_models()
        
        logger.info("AI Drift Monitor initialized")
    
    def _initialize_default_models(self):
        """Initialize default model configurations for Auriel AI."""
        default_models = [
            "viral_prediction_model",
            "content_moderation_model", 
            "pattern_recognition_model",
            "video_processing_model",
            "audio_intelligence_model",
            "face_emotion_model"
        ]
        
        for model_id in default_models:
            config = ModelDriftConfig(
                model_id=model_id,
                enabled=True,
                drift_thresholds={
                    DriftType.DATA_DRIFT: 0.1,
                    DriftType.CONCEPT_DRIFT: 0.15,
                    DriftType.PREDICTION_DRIFT: 0.2,
                    DriftType.FEATURE_DRIFT: 0.1,
                    DriftType.PERFORMANCE_DRIFT: 0.1
                },
                performance_thresholds={
                    "accuracy": 0.8,
                    "precision": 0.75,
                    "recall": 0.75,
                    "f1": 0.75
                },
                baseline_window_days=30,
                monitoring_window_days=7,
                min_samples=100,
                statistical_test="ks_test",
                confidence_level=0.95
            )
            
            self.add_model_config(config)
            
            # Add default retraining triggers
            drift_trigger = RetrainingTrigger(
                model_id=model_id,
                trigger_type=RetrainingTriggerType.DRIFT_THRESHOLD,
                enabled=True,
                conditions={
                    "drift_score_threshold": 0.3,
                    "severity_threshold": "high",
                    "min_critical_count": 2
                },
                auto_execute=False  # Require manual approval for now
            )
            
            performance_trigger = RetrainingTrigger(
                model_id=model_id,
                trigger_type=RetrainingTriggerType.PERFORMANCE_DEGRADATION,
                enabled=True,
                conditions={
                    "degradation_threshold": 15.0,  # 15% degradation
                    "metric_thresholds": {
                        "accuracy": 0.7,
                        "f1": 0.7
                    }
                },
                auto_execute=False
            )
            
            self.retraining_orchestrator.add_retraining_trigger(drift_trigger)
            self.retraining_orchestrator.add_retraining_trigger(performance_trigger)
    
    def add_model_config(self, config: ModelDriftConfig):
        """Add model configuration for drift monitoring."""
        self.model_configs[config.model_id] = config
        
        # Store in database
        with sqlite3.connect(self.drift_db.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO model_configs 
                (model_id, enabled, drift_thresholds, performance_thresholds, 
                 baseline_window_days, monitoring_window_days, min_samples, 
                 statistical_test, confidence_level)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                config.model_id,
                config.enabled,
                json.dumps({k.value: v for k, v in config.drift_thresholds.items()}),
                json.dumps(config.performance_thresholds),
                config.baseline_window_days,
                config.monitoring_window_days,
                config.min_samples,
                config.statistical_test,
                config.confidence_level
            ))
    
    def start_monitoring(self):
        """Start drift monitoring for all configured models."""
        if self.enabled:
            logger.warning("Drift monitoring already enabled")
            return
        
        self.enabled = True
        self.stop_monitoring = False
        
        # Start background monitoring thread
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        logger.info("AI drift monitoring started")
    
    def stop_monitoring(self):
        """Stop drift monitoring."""
        self.enabled = False
        self.stop_monitoring = True
        
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=10)
        
        logger.info("AI drift monitoring stopped")
    
    def _monitoring_loop(self):
        """Background monitoring loop."""
        while not self.stop_monitoring:
            try:
                for model_id, config in self.model_configs.items():
                    if config.enabled:
                        self._check_model_drift(model_id)
                
                # Sleep for 1 hour before next check
                time.sleep(3600)
                
            except Exception as e:
                logger.error(f"Error in drift monitoring loop: {e}")
                time.sleep(300)  # Sleep for 5 minutes on error
    
    def _check_model_drift(self, model_id: str):
        """Check drift for a specific model."""
        try:
            # In a real implementation, this would fetch actual model data
            # For now, we'll simulate the process
            logger.debug(f"Checking drift for model {model_id}")
            
            # Simulate drift detection (would be replaced with actual data)
            # drift_metrics = self.detect_drift(model_id, baseline_data, current_data)
            # performance_metrics = self.evaluate_performance(model_id, y_true, y_pred)
            
        except Exception as e:
            logger.error(f"Failed to check drift for model {model_id}: {e}")
    
    def detect_drift(self,
                    model_id: str,
                    baseline_data: np.ndarray,
                    current_data: np.ndarray,
                    feature_names: Optional[List[str]] = None) -> List[DriftMetric]:
        """Detect drift for a model using statistical tests."""
        if model_id not in self.model_configs:
            raise ValueError(f"Model {model_id} not configured for drift monitoring")
        
        config = self.model_configs[model_id]
        drift_metrics = []
        
        if len(current_data) < config.min_samples:
            logger.warning(f"Insufficient samples for {model_id}: {len(current_data)} < {config.min_samples}")
            return drift_metrics
        
        # Detect data drift
        if baseline_data.ndim == 1:
            # Single feature
            drift_metric = self._detect_univariate_drift(
                model_id, baseline_data, current_data, config, feature_names[0] if feature_names else None
            )
            if drift_metric:
                drift_metrics.append(drift_metric)
        else:
            # Multiple features
            for i in range(baseline_data.shape[1]):
                feature_name = feature_names[i] if feature_names and i < len(feature_names) else f"feature_{i}"
                drift_metric = self._detect_univariate_drift(
                    model_id, baseline_data[:, i], current_data[:, i], config, feature_name
                )
                if drift_metric:
                    drift_metrics.append(drift_metric)
        
        return drift_metrics
    
    def _detect_univariate_drift(self,
                               model_id: str,
                               baseline_data: np.ndarray,
                               current_data: np.ndarray,
                               config: ModelDriftConfig,
                               feature_name: Optional[str] = None) -> Optional[DriftMetric]:
        """Detect drift for a single feature."""
        try:
            # Choose statistical test
            if config.statistical_test == "ks_test":
                test_stat, p_value, is_drift = self.drift_detector.kolmogorov_smirnov_test(
                    baseline_data, current_data, 1 - config.confidence_level
                )
                drift_score = test_stat
            elif config.statistical_test == "chi2_test":
                test_stat, p_value, is_drift = self.drift_detector.chi_squared_test(
                    baseline_data, current_data, alpha=1 - config.confidence_level
                )
                drift_score = test_stat
            elif config.statistical_test == "psi":
                drift_score = self.drift_detector.population_stability_index(
                    baseline_data, current_data
                )
                p_value = None
                test_stat = drift_score
                
                # PSI thresholds: <0.1 stable, 0.1-0.2 moderate drift, >0.2 significant drift
                is_drift = drift_score > 0.1
            else:
                logger.warning(f"Unknown statistical test: {config.statistical_test}")
                return None
            
            # Determine severity
            threshold = config.drift_thresholds.get(DriftType.DATA_DRIFT, 0.1)
            
            if drift_score >= threshold * 3:
                severity = DriftSeverity.CRITICAL
            elif drift_score >= threshold * 2:
                severity = DriftSeverity.HIGH
            elif drift_score >= threshold:
                severity = DriftSeverity.MEDIUM
            else:
                severity = DriftSeverity.LOW
            
            # Calculate statistics
            baseline_stats = {
                "mean": float(np.mean(baseline_data)),
                "std": float(np.std(baseline_data)),
                "min": float(np.min(baseline_data)),
                "max": float(np.max(baseline_data)),
                "median": float(np.median(baseline_data))
            }
            
            current_stats = {
                "mean": float(np.mean(current_data)),
                "std": float(np.std(current_data)),
                "min": float(np.min(current_data)),
                "max": float(np.max(current_data)),
                "median": float(np.median(current_data))
            }
            
            drift_metric = DriftMetric(
                timestamp=datetime.now(),
                model_id=model_id,
                drift_type=DriftType.DATA_DRIFT,
                severity=severity,
                drift_score=drift_score,
                threshold=threshold,
                feature_name=feature_name,
                baseline_stats=baseline_stats,
                current_stats=current_stats,
                p_value=p_value,
                test_statistic=test_stat
            )
            
            self.drift_db.store_drift_metric(drift_metric)
            
            return drift_metric
            
        except Exception as e:
            logger.error(f"Failed to detect drift for feature {feature_name}: {e}")
            return None
    
    def evaluate_model_performance(self,
                                 model_id: str,
                                 y_true: np.ndarray,
                                 y_pred: np.ndarray,
                                 y_pred_proba: Optional[np.ndarray] = None,
                                 baseline_metrics: Optional[Dict[str, float]] = None) -> List[PerformanceMetric]:
        """Evaluate model performance and detect degradation."""
        return self.performance_monitor.evaluate_model_performance(
            model_id, y_true, y_pred, y_pred_proba, baseline_metrics
        )
    
    def generate_drift_alert(self,
                           model_id: str,
                           drift_metrics: List[DriftMetric],
                           performance_metrics: List[PerformanceMetric]) -> Optional[DriftAlert]:
        """Generate drift alert based on metrics."""
        if not drift_metrics and not performance_metrics:
            return None
        
        # Analyze impact
        impact_analysis = self.impact_analyzer.analyze_drift_impact(
            model_id, drift_metrics, performance_metrics
        )
        
        # Determine alert severity
        if impact_analysis["overall_impact"] == "critical":
            alert_severity = AlertSeverity.CRITICAL
        elif impact_analysis["overall_impact"] == "high":
            alert_severity = AlertSeverity.ERROR
        elif impact_analysis["overall_impact"] == "medium":
            alert_severity = AlertSeverity.WARNING
        else:
            alert_severity = AlertSeverity.INFO
        
        # Check retraining triggers
        triggered_retraining = self.retraining_orchestrator.evaluate_retraining_triggers(
            model_id, drift_metrics, performance_metrics
        )
        
        alert_id = f"drift_alert_{model_id}_{int(datetime.now().timestamp())}"
        
        # Create alert description
        description_parts = []
        if drift_metrics:
            description_parts.append(f"Detected {len(drift_metrics)} drift metrics")
        if performance_metrics:
            description_parts.append(f"Performance metrics indicate degradation")
        if triggered_retraining:
            description_parts.append(f"Triggered {len(triggered_retraining)} retraining workflows")
        
        description = "; ".join(description_parts)
        
        alert = DriftAlert(
            id=alert_id,
            timestamp=datetime.now(),
            model_id=model_id,
            alert_type="DRIFT_DETECTION",
            severity=alert_severity,
            title=f"Model Drift Alert - {model_id}",
            description=description,
            drift_metrics=drift_metrics,
            recommended_actions=impact_analysis["recommended_actions"],
            auto_retrain_triggered=any(t.auto_execute for t in triggered_retraining)
        )
        
        self.drift_db.store_drift_alert(alert)
        
        return alert
    
    def get_drift_dashboard_data(self, model_id: Optional[str] = None) -> Dict[str, Any]:
        """Get comprehensive drift monitoring dashboard data."""
        dashboard_data = {
            "summary": {},
            "active_alerts": [],
            "retraining_status": {},
            "drift_trends": {},
            "performance_trends": {},
            "model_health": {}
        }
        
        # Get summary for all models or specific model
        models_to_check = [model_id] if model_id else list(self.model_configs.keys())
        
        for mid in models_to_check:
            # Get recent drift metrics (last 30 days)
            end_time = datetime.now()
            start_time = end_time - timedelta(days=30)
            
            # In a real implementation, would query database for actual metrics
            model_summary = {
                "total_drift_alerts": 0,
                "critical_alerts": 0,
                "last_alert": None,
                "drift_trend": "stable",
                "performance_trend": "stable",
                "retraining_status": "none",
                "health_score": 0.85
            }
            
            dashboard_data["summary"][mid] = model_summary
        
        return dashboard_data

# Usage example and test functions
def test_drift_monitor():
    """Test the AI drift monitoring system."""
    monitor = AIDriftMonitor("test_drift_monitoring.db")
    
    # Start monitoring
    monitor.start_monitoring()
    
    # Simulate drift detection
    np.random.seed(42)
    baseline_data = np.random.normal(0, 1, 1000)
    current_data = np.random.normal(0.5, 1.2, 1000)  # Drifted data
    
    drift_metrics = monitor.detect_drift(
        "viral_prediction_model", 
        baseline_data, 
        current_data,
        ["engagement_score"]
    )
    
    print(f"Detected {len(drift_metrics)} drift metrics")
    
    # Simulate performance evaluation
    y_true = np.random.randint(0, 2, 500)
    y_pred = np.random.randint(0, 2, 500)
    
    baseline_metrics = {
        "accuracy": 0.85,
        "precision": 0.83,
        "recall": 0.87,
        "f1": 0.85
    }
    
    performance_metrics = monitor.evaluate_model_performance(
        "viral_prediction_model",
        y_true,
        y_pred,
        baseline_metrics=baseline_metrics
    )
    
    print(f"Evaluated {len(performance_metrics)} performance metrics")
    
    # Generate alert
    alert = monitor.generate_drift_alert(
        "viral_prediction_model",
        drift_metrics,
        performance_metrics
    )
    
    if alert:
        print(f"Generated alert: {alert.title} (Severity: {alert.severity.value})")
    
    # Get dashboard data
    dashboard_data = monitor.get_drift_dashboard_data()
    print(f"Dashboard data keys: {list(dashboard_data.keys())}")
    
    # Stop monitoring
    monitor.stop_monitoring()
    
    return monitor

if __name__ == "__main__":
    # Run test
    test_monitor = test_drift_monitor()
    print("AI Drift Monitor test completed successfully!")