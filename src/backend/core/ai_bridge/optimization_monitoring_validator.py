"""
Model Optimization Monitoring and Validation System
==================================================

This system provides comprehensive monitoring and validation capabilities
for optimized AI models deployed in Edge environments.

Key Features:
- Real-time optimization performance monitoring
- Model optimization validation and testing
- Performance regression detection
- Optimization quality assessment
- Edge deployment health monitoring
- Automated optimization recommendations

Created: 2025-01-26
Author: Claude #4 - Production Optimization Specialist
"""

import os
import json
import time
import sqlite3
import logging
import threading
from typing import Dict, List, Any, Optional, Tuple, Callable
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
from enum import Enum
import statistics
import warnings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ValidationMetric(Enum):
    """Types of validation metrics"""
    ACCURACY = "accuracy"
    LATENCY = "latency"
    MEMORY_USAGE = "memory_usage"
    MODEL_SIZE = "model_size"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    QUALITY_SCORE = "quality_score"
    PERFORMANCE_SCORE = "performance_score"
    DEPLOYMENT_HEALTH = "deployment_health"

class MonitoringAlert(Enum):
    """Types of monitoring alerts"""
    PERFORMANCE_DEGRADATION = "performance_degradation"
    ACCURACY_DROP = "accuracy_drop"
    LATENCY_INCREASE = "latency_increase"
    MEMORY_SPIKE = "memory_spike"
    ERROR_THRESHOLD_EXCEEDED = "error_threshold_exceeded"
    DEPLOYMENT_FAILURE = "deployment_failure"
    OPTIMIZATION_REGRESSION = "optimization_regression"
    QUALITY_DECLINE = "quality_decline"

@dataclass
class ValidationResult:
    """Results of optimization validation"""
    validation_id: str
    model_variant_id: str
    optimization_id: str
    validation_type: str
    metrics: Dict[str, float]
    baseline_metrics: Dict[str, float]
    comparison_results: Dict[str, Any]
    validation_passed: bool
    validation_score: float
    issues_found: List[str]
    recommendations: List[str]
    validation_duration_seconds: float
    created_at: datetime

@dataclass
class MonitoringAlert:
    """Monitoring alert for optimization issues"""
    alert_id: str
    alert_type: MonitoringAlert
    model_variant_id: str
    optimization_id: str
    metric_name: str
    current_value: float
    threshold_value: float
    severity: str  # low, medium, high, critical
    description: str
    alert_data: Dict[str, Any]
    resolved: bool
    created_at: datetime
    resolved_at: Optional[datetime] = None

@dataclass
class OptimizationHealthStatus:
    """Health status of an optimized model"""
    model_variant_id: str
    optimization_id: str
    overall_health_score: float
    metric_scores: Dict[str, float]
    active_alerts: List[MonitoringAlert]
    performance_trend: str  # improving, stable, degrading
    deployment_status: str  # healthy, warning, critical
    last_validated: datetime
    next_validation_due: datetime

class OptimizationMonitoringValidator:
    """
    Comprehensive monitoring and validation system for model optimizations
    """
    
    def __init__(self, db_path: str = "optimization_monitoring.db",
                 validation_interval_minutes: int = 60):
        """Initialize the monitoring and validation system"""
        self.db_path = db_path
        self.validation_interval_minutes = validation_interval_minutes
        self.executor = ThreadPoolExecutor(max_workers=3)
        self.monitoring_active = False
        self.monitoring_thread = None
        self.validation_lock = threading.Lock()
        
        # Validation thresholds
        self.validation_thresholds = {
            ValidationMetric.ACCURACY: {"min": 0.8, "degradation_threshold": 0.05},
            ValidationMetric.LATENCY: {"max": 1000.0, "increase_threshold": 0.2},
            ValidationMetric.MEMORY_USAGE: {"max": 512.0, "increase_threshold": 0.3},
            ValidationMetric.ERROR_RATE: {"max": 0.05, "increase_threshold": 0.02},
            ValidationMetric.THROUGHPUT: {"min": 10.0, "decrease_threshold": 0.2},
            ValidationMetric.QUALITY_SCORE: {"min": 7.0, "degradation_threshold": 1.0},
            ValidationMetric.PERFORMANCE_SCORE: {"min": 7.0, "degradation_threshold": 1.0}
        }
        
        # Alert severity mapping
        self.alert_severity_mapping = {
            "accuracy_drop": "high",
            "latency_increase": "medium",
            "memory_spike": "medium",
            "error_threshold_exceeded": "critical",
            "deployment_failure": "critical",
            "optimization_regression": "high",
            "quality_decline": "medium",
            "performance_degradation": "medium"
        }
        
        # Validation test suites
        self.validation_test_suites = {
            "accuracy_validation": self._validate_accuracy,
            "performance_validation": self._validate_performance,
            "stability_validation": self._validate_stability,
            "edge_deployment_validation": self._validate_edge_deployment,
            "regression_validation": self._validate_regression,
            "quality_validation": self._validate_quality
        }
        
        # Initialize database
        self._init_database()
        
        logger.info("Optimization Monitoring Validator initialized")
    
    def _init_database(self):
        """Initialize SQLite database for monitoring and validation"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Validation results table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS validation_results (
                validation_id TEXT PRIMARY KEY,
                model_variant_id TEXT,
                optimization_id TEXT,
                validation_type TEXT,
                metrics TEXT,
                baseline_metrics TEXT,
                comparison_results TEXT,
                validation_passed BOOLEAN,
                validation_score REAL,
                issues_found TEXT,
                recommendations TEXT,
                validation_duration_seconds REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Monitoring alerts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS monitoring_alerts (
                alert_id TEXT PRIMARY KEY,
                alert_type TEXT,
                model_variant_id TEXT,
                optimization_id TEXT,
                metric_name TEXT,
                current_value REAL,
                threshold_value REAL,
                severity TEXT,
                description TEXT,
                alert_data TEXT,
                resolved BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP
            )
        ''')
        
        # Performance metrics history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS performance_metrics_history (
                metric_id TEXT PRIMARY KEY,
                model_variant_id TEXT,
                optimization_id TEXT,
                metric_name TEXT,
                metric_value REAL,
                measurement_context TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Health status table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS optimization_health_status (
                model_variant_id TEXT PRIMARY KEY,
                optimization_id TEXT,
                overall_health_score REAL,
                metric_scores TEXT,
                performance_trend TEXT,
                deployment_status TEXT,
                last_validated TIMESTAMP,
                next_validation_due TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def start_monitoring(self):
        """Start continuous monitoring of optimized models"""
        if self.monitoring_active:
            logger.warning("Monitoring is already active")
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        logger.info("Optimization monitoring started")
    
    def stop_monitoring(self):
        """Stop continuous monitoring"""
        self.monitoring_active = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=10)
        
        logger.info("Optimization monitoring stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                # Get all model variants that need validation
                variants_to_validate = self._get_variants_for_validation()
                
                # Validate each variant
                for variant_info in variants_to_validate:
                    if not self.monitoring_active:
                        break
                    
                    try:
                        self._validate_model_variant(variant_info)
                    except Exception as e:
                        logger.error(f"Failed to validate variant {variant_info['variant_id']}: {str(e)}")
                
                # Update health statuses
                self._update_health_statuses()
                
                # Check for alerts
                self._check_and_generate_alerts()
                
                # Sleep until next validation cycle
                time.sleep(self.validation_interval_minutes * 60)
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {str(e)}")
                time.sleep(60)  # Short sleep on error
    
    def validate_optimization(self, model_variant_id: str, 
                            validation_types: List[str] = None) -> ValidationResult:
        """
        Validate a specific model optimization
        """
        validation_id = f"val_{int(time.time())}_{model_variant_id}"
        start_time = time.time()
        
        if validation_types is None:
            validation_types = list(self.validation_test_suites.keys())
        
        logger.info(f"Starting optimization validation {validation_id}")
        
        try:
            with self.validation_lock:
                # Get baseline metrics
                baseline_metrics = self._get_baseline_metrics(model_variant_id)
                
                # Run validation tests
                validation_results = {}
                current_metrics = {}
                issues_found = []
                
                for validation_type in validation_types:
                    if validation_type in self.validation_test_suites:
                        test_function = self.validation_test_suites[validation_type]
                        test_result = test_function(model_variant_id, baseline_metrics)
                        
                        validation_results[validation_type] = test_result
                        current_metrics.update(test_result.get("metrics", {}))
                        issues_found.extend(test_result.get("issues", []))
                
                # Compare with baseline
                comparison_results = self._compare_with_baseline(current_metrics, baseline_metrics)
                
                # Calculate validation score
                validation_score = self._calculate_validation_score(validation_results, comparison_results)
                
                # Determine if validation passed
                validation_passed = validation_score >= 7.0 and len(issues_found) == 0
                
                # Generate recommendations
                recommendations = self._generate_validation_recommendations(
                    validation_results, comparison_results, issues_found
                )
                
                # Create validation result
                result = ValidationResult(
                    validation_id=validation_id,
                    model_variant_id=model_variant_id,
                    optimization_id=self._get_optimization_id(model_variant_id),
                    validation_type=",".join(validation_types),
                    metrics=current_metrics,
                    baseline_metrics=baseline_metrics,
                    comparison_results=comparison_results,
                    validation_passed=validation_passed,
                    validation_score=validation_score,
                    issues_found=issues_found,
                    recommendations=recommendations,
                    validation_duration_seconds=time.time() - start_time,
                    created_at=datetime.now()
                )
                
                # Store validation result
                self._store_validation_result(result)
                
                # Update performance metrics history
                self._update_metrics_history(model_variant_id, current_metrics)
                
                logger.info(f"Optimization validation {validation_id} completed successfully")
                return result
                
        except Exception as e:
            logger.error(f"Optimization validation {validation_id} failed: {str(e)}")
            raise
    
    def _get_baseline_metrics(self, model_variant_id: str) -> Dict[str, float]:
        """Get baseline metrics for comparison"""
        # In a real implementation, this would load from the optimization database
        return {
            "accuracy": 0.94,
            "latency_ms": 200.0,
            "memory_usage_mb": 256.0,
            "model_size_mb": 100.0,
            "throughput_ops_per_sec": 25.0,
            "error_rate": 0.01,
            "quality_score": 8.5,
            "performance_score": 8.0
        }
    
    def _validate_accuracy(self, model_variant_id: str, baseline_metrics: Dict[str, float]) -> Dict[str, Any]:
        """Validate model accuracy"""
        logger.info(f"Validating accuracy for {model_variant_id}")
        
        # Simulate accuracy testing
        current_accuracy = max(0.75, np.random.uniform(0.85, 0.96))
        baseline_accuracy = baseline_metrics.get("accuracy", 0.94)
        
        accuracy_loss = baseline_accuracy - current_accuracy
        accuracy_retention_ratio = current_accuracy / baseline_accuracy
        
        issues = []
        if current_accuracy < self.validation_thresholds[ValidationMetric.ACCURACY]["min"]:
            issues.append(f"Accuracy {current_accuracy:.3f} below minimum threshold")
        
        if accuracy_loss > self.validation_thresholds[ValidationMetric.ACCURACY]["degradation_threshold"]:
            issues.append(f"Accuracy degradation {accuracy_loss:.3f} exceeds threshold")
        
        return {
            "metrics": {
                "accuracy": current_accuracy,
                "accuracy_loss": accuracy_loss,
                "accuracy_retention_ratio": accuracy_retention_ratio
            },
            "issues": issues,
            "test_passed": len(issues) == 0,
            "confidence_score": min(10.0, current_accuracy * 10)
        }
    
    def _validate_performance(self, model_variant_id: str, baseline_metrics: Dict[str, float]) -> Dict[str, Any]:
        """Validate model performance metrics"""
        logger.info(f"Validating performance for {model_variant_id}")
        
        # Simulate performance testing
        current_latency = np.random.uniform(50, 250)
        current_memory = np.random.uniform(64, 200)
        current_throughput = np.random.uniform(30, 80)
        
        baseline_latency = baseline_metrics.get("latency_ms", 200.0)
        baseline_memory = baseline_metrics.get("memory_usage_mb", 256.0)
        baseline_throughput = baseline_metrics.get("throughput_ops_per_sec", 25.0)
        
        latency_improvement = baseline_latency / current_latency
        memory_reduction = baseline_memory / current_memory
        throughput_improvement = current_throughput / baseline_throughput
        
        issues = []
        if current_latency > self.validation_thresholds[ValidationMetric.LATENCY]["max"]:
            issues.append(f"Latency {current_latency:.1f}ms exceeds maximum threshold")
        
        if current_memory > self.validation_thresholds[ValidationMetric.MEMORY_USAGE]["max"]:
            issues.append(f"Memory usage {current_memory:.1f}MB exceeds maximum threshold")
        
        if current_throughput < self.validation_thresholds[ValidationMetric.THROUGHPUT]["min"]:
            issues.append(f"Throughput {current_throughput:.1f} ops/sec below minimum threshold")
        
        return {
            "metrics": {
                "latency_ms": current_latency,
                "memory_usage_mb": current_memory,
                "throughput_ops_per_sec": current_throughput,
                "latency_improvement": latency_improvement,
                "memory_reduction": memory_reduction,
                "throughput_improvement": throughput_improvement
            },
            "issues": issues,
            "test_passed": len(issues) == 0,
            "confidence_score": min(10.0, (latency_improvement + memory_reduction + throughput_improvement) / 3 * 3)
        }
    
    def _validate_stability(self, model_variant_id: str, baseline_metrics: Dict[str, float]) -> Dict[str, Any]:
        """Validate model stability and error rates"""
        logger.info(f"Validating stability for {model_variant_id}")
        
        # Simulate stability testing
        error_rate = max(0.001, np.random.uniform(0.005, 0.025))
        prediction_variance = np.random.uniform(0.01, 0.08)
        failure_rate = max(0.0001, np.random.uniform(0.001, 0.01))
        
        baseline_error_rate = baseline_metrics.get("error_rate", 0.01)
        
        issues = []
        if error_rate > self.validation_thresholds[ValidationMetric.ERROR_RATE]["max"]:
            issues.append(f"Error rate {error_rate:.4f} exceeds maximum threshold")
        
        if prediction_variance > 0.05:
            issues.append(f"Prediction variance {prediction_variance:.4f} indicates instability")
        
        if failure_rate > 0.005:
            issues.append(f"Failure rate {failure_rate:.4f} is too high")
        
        stability_score = max(0, 10 - (error_rate * 100) - (prediction_variance * 50) - (failure_rate * 200))
        
        return {
            "metrics": {
                "error_rate": error_rate,
                "prediction_variance": prediction_variance,
                "failure_rate": failure_rate,
                "stability_score": stability_score
            },
            "issues": issues,
            "test_passed": len(issues) == 0,
            "confidence_score": stability_score
        }
    
    def _validate_edge_deployment(self, model_variant_id: str, baseline_metrics: Dict[str, float]) -> Dict[str, Any]:
        """Validate Edge deployment compatibility and health"""
        logger.info(f"Validating Edge deployment for {model_variant_id}")
        
        # Simulate Edge deployment testing
        startup_time_ms = np.random.uniform(100, 1000)
        cold_start_time_ms = np.random.uniform(500, 3000)
        memory_footprint_mb = np.random.uniform(32, 128)
        deployment_success_rate = np.random.uniform(0.95, 1.0)
        
        issues = []
        if startup_time_ms > 2000:
            issues.append(f"Startup time {startup_time_ms:.1f}ms is too slow for Edge deployment")
        
        if cold_start_time_ms > 5000:
            issues.append(f"Cold start time {cold_start_time_ms:.1f}ms exceeds Edge limits")
        
        if memory_footprint_mb > 128:
            issues.append(f"Memory footprint {memory_footprint_mb:.1f}MB exceeds Edge limits")
        
        if deployment_success_rate < 0.99:
            issues.append(f"Deployment success rate {deployment_success_rate:.3f} is below threshold")
        
        deployment_health_score = (
            max(0, 10 - startup_time_ms / 200) * 0.3 +
            max(0, 10 - cold_start_time_ms / 500) * 0.3 +
            max(0, 10 - memory_footprint_mb / 12.8) * 0.2 +
            deployment_success_rate * 10 * 0.2
        )
        
        return {
            "metrics": {
                "startup_time_ms": startup_time_ms,
                "cold_start_time_ms": cold_start_time_ms,
                "memory_footprint_mb": memory_footprint_mb,
                "deployment_success_rate": deployment_success_rate,
                "deployment_health_score": deployment_health_score
            },
            "issues": issues,
            "test_passed": len(issues) == 0,
            "confidence_score": deployment_health_score
        }
    
    def _validate_regression(self, model_variant_id: str, baseline_metrics: Dict[str, float]) -> Dict[str, Any]:
        """Validate against regression in optimization benefits"""
        logger.info(f"Validating regression for {model_variant_id}")
        
        # Get historical performance data
        historical_metrics = self._get_historical_metrics(model_variant_id)
        
        regression_detected = False
        regression_issues = []
        
        # Check for accuracy regression
        if len(historical_metrics) > 5:
            recent_accuracy = [m["accuracy"] for m in historical_metrics[-5:]]
            accuracy_trend = np.polyfit(range(len(recent_accuracy)), recent_accuracy, 1)[0]
            
            if accuracy_trend < -0.01:  # Decreasing trend
                regression_detected = True
                regression_issues.append("Accuracy showing downward trend")
        
        # Check for performance regression
        if len(historical_metrics) > 5:
            recent_latency = [m["latency_ms"] for m in historical_metrics[-5:]]
            latency_trend = np.polyfit(range(len(recent_latency)), recent_latency, 1)[0]
            
            if latency_trend > 10:  # Increasing trend
                regression_detected = True
                regression_issues.append("Latency showing upward trend")
        
        regression_score = 10.0 if not regression_detected else max(5.0, 10.0 - len(regression_issues) * 2)
        
        return {
            "metrics": {
                "regression_detected": regression_detected,
                "regression_score": regression_score,
                "historical_data_points": len(historical_metrics)
            },
            "issues": regression_issues,
            "test_passed": not regression_detected,
            "confidence_score": regression_score
        }
    
    def _validate_quality(self, model_variant_id: str, baseline_metrics: Dict[str, float]) -> Dict[str, Any]:
        """Validate overall optimization quality"""
        logger.info(f"Validating quality for {model_variant_id}")
        
        # Simulate quality assessment
        prediction_consistency = np.random.uniform(0.85, 0.98)
        output_reliability = np.random.uniform(0.9, 0.99)
        user_satisfaction_score = np.random.uniform(7.0, 9.5)
        
        quality_metrics = {
            "prediction_consistency": prediction_consistency,
            "output_reliability": output_reliability,
            "user_satisfaction_score": user_satisfaction_score
        }
        
        overall_quality_score = (
            prediction_consistency * 10 * 0.4 +
            output_reliability * 10 * 0.3 +
            user_satisfaction_score * 0.3
        )
        
        issues = []
        if prediction_consistency < 0.9:
            issues.append(f"Prediction consistency {prediction_consistency:.3f} below quality threshold")
        
        if output_reliability < 0.95:
            issues.append(f"Output reliability {output_reliability:.3f} below quality threshold")
        
        if user_satisfaction_score < 7.0:
            issues.append(f"User satisfaction score {user_satisfaction_score:.1f} below quality threshold")
        
        return {
            "metrics": {
                **quality_metrics,
                "overall_quality_score": overall_quality_score
            },
            "issues": issues,
            "test_passed": len(issues) == 0,
            "confidence_score": overall_quality_score
        }
    
    def _compare_with_baseline(self, current_metrics: Dict[str, float], 
                              baseline_metrics: Dict[str, float]) -> Dict[str, Any]:
        """Compare current metrics with baseline"""
        comparison_results = {}
        
        for metric_name, current_value in current_metrics.items():
            if metric_name in baseline_metrics:
                baseline_value = baseline_metrics[metric_name]
                
                if baseline_value != 0:
                    improvement_ratio = current_value / baseline_value
                    percentage_change = ((current_value - baseline_value) / baseline_value) * 100
                else:
                    improvement_ratio = 1.0
                    percentage_change = 0.0
                
                comparison_results[metric_name] = {
                    "current_value": current_value,
                    "baseline_value": baseline_value,
                    "improvement_ratio": improvement_ratio,
                    "percentage_change": percentage_change,
                    "better": self._is_metric_better(metric_name, current_value, baseline_value)
                }
        
        return comparison_results
    
    def _is_metric_better(self, metric_name: str, current: float, baseline: float) -> bool:
        """Determine if current metric is better than baseline"""
        # For these metrics, higher is better
        higher_is_better = ["accuracy", "throughput_ops_per_sec", "quality_score", 
                           "performance_score", "deployment_success_rate"]
        
        # For these metrics, lower is better
        lower_is_better = ["latency_ms", "memory_usage_mb", "model_size_mb", 
                          "error_rate", "startup_time_ms", "cold_start_time_ms"]
        
        if metric_name in higher_is_better:
            return current > baseline
        elif metric_name in lower_is_better:
            return current < baseline
        else:
            return abs(current - baseline) < 0.1  # Similar is considered better for unknown metrics
    
    def _calculate_validation_score(self, validation_results: Dict[str, Any], 
                                   comparison_results: Dict[str, Any]) -> float:
        """Calculate overall validation score"""
        scores = []
        
        # Collect confidence scores from each validation test
        for test_name, test_result in validation_results.items():
            confidence_score = test_result.get("confidence_score", 5.0)
            scores.append(confidence_score)
        
        # Add bonus for improvements
        improvement_bonus = 0.0
        for metric_name, comparison in comparison_results.items():
            if comparison["better"]:
                improvement_bonus += 0.5
        
        base_score = statistics.mean(scores) if scores else 5.0
        final_score = min(10.0, base_score + improvement_bonus)
        
        return final_score
    
    def _generate_validation_recommendations(self, validation_results: Dict[str, Any],
                                           comparison_results: Dict[str, Any],
                                           issues_found: List[str]) -> List[str]:
        """Generate recommendations based on validation results"""
        recommendations = []
        
        # General recommendations based on issues
        if issues_found:
            recommendations.append("Address identified issues to improve optimization quality")
        
        # Specific metric-based recommendations
        for metric_name, comparison in comparison_results.items():
            if not comparison["better"]:
                if metric_name == "accuracy":
                    recommendations.append("Consider less aggressive quantization to preserve accuracy")
                elif metric_name == "latency_ms":
                    recommendations.append("Optimize model architecture or use hardware acceleration")
                elif metric_name == "memory_usage_mb":
                    recommendations.append("Apply more aggressive compression techniques")
                elif metric_name == "error_rate":
                    recommendations.append("Improve model stability through better calibration")
        
        # Performance trend recommendations
        for test_name, test_result in validation_results.items():
            if not test_result.get("test_passed", True):
                if test_name == "stability_validation":
                    recommendations.append("Implement better error handling and fallback mechanisms")
                elif test_name == "edge_deployment_validation":
                    recommendations.append("Optimize for Edge deployment constraints")
                elif test_name == "regression_validation":
                    recommendations.append("Monitor for performance regression and implement rollback procedures")
        
        return list(set(recommendations))  # Remove duplicates
    
    def _get_optimization_id(self, model_variant_id: str) -> str:
        """Get optimization ID for a model variant"""
        # In a real implementation, this would query the optimization database
        return f"opt_{model_variant_id.split('_')[-1]}"
    
    def _store_validation_result(self, result: ValidationResult):
        """Store validation result in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO validation_results 
            (validation_id, model_variant_id, optimization_id, validation_type,
             metrics, baseline_metrics, comparison_results, validation_passed,
             validation_score, issues_found, recommendations, validation_duration_seconds, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            result.validation_id, result.model_variant_id, result.optimization_id,
            result.validation_type, json.dumps(result.metrics), json.dumps(result.baseline_metrics),
            json.dumps(result.comparison_results), result.validation_passed,
            result.validation_score, json.dumps(result.issues_found),
            json.dumps(result.recommendations), result.validation_duration_seconds,
            result.created_at.isoformat()
        ))
        
        conn.commit()
        conn.close()
    
    def _update_metrics_history(self, model_variant_id: str, metrics: Dict[str, float]):
        """Update performance metrics history"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        timestamp = datetime.now()
        for metric_name, metric_value in metrics.items():
            metric_id = f"{model_variant_id}_{metric_name}_{int(timestamp.timestamp())}"
            
            cursor.execute('''
                INSERT INTO performance_metrics_history 
                (metric_id, model_variant_id, optimization_id, metric_name,
                 metric_value, measurement_context, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                metric_id, model_variant_id, self._get_optimization_id(model_variant_id),
                metric_name, metric_value, "validation", timestamp.isoformat()
            ))
        
        conn.commit()
        conn.close()
    
    def _get_historical_metrics(self, model_variant_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get historical metrics for a model variant"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT metric_name, metric_value, created_at 
            FROM performance_metrics_history 
            WHERE model_variant_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        ''', (model_variant_id, limit))
        
        metrics_data = {}
        for row in cursor.fetchall():
            timestamp = row[2]
            if timestamp not in metrics_data:
                metrics_data[timestamp] = {}
            metrics_data[timestamp][row[0]] = row[1]
        
        conn.close()
        
        # Convert to list of metric dictionaries
        historical_metrics = []
        for timestamp in sorted(metrics_data.keys()):
            metric_dict = metrics_data[timestamp]
            metric_dict["timestamp"] = timestamp
            historical_metrics.append(metric_dict)
        
        return historical_metrics
    
    def _get_variants_for_validation(self) -> List[Dict[str, str]]:
        """Get model variants that need validation"""
        # In a real implementation, this would query the model variants database
        # For now, return sample variants
        return [
            {"variant_id": "variant_opt_001", "optimization_id": "opt_001"},
            {"variant_id": "variant_opt_002", "optimization_id": "opt_002"}
        ]
    
    def _validate_model_variant(self, variant_info: Dict[str, str]):
        """Validate a specific model variant"""
        try:
            result = self.validate_optimization(variant_info["variant_id"])
            
            # Generate alerts if validation failed
            if not result.validation_passed:
                self._generate_alert_for_validation_failure(result)
            
        except Exception as e:
            logger.error(f"Failed to validate variant {variant_info['variant_id']}: {str(e)}")
    
    def _update_health_statuses(self):
        """Update health statuses for all model variants"""
        logger.info("Updating optimization health statuses")
        
        # Get all model variants
        variants = self._get_variants_for_validation()
        
        for variant_info in variants:
            try:
                health_status = self._calculate_health_status(variant_info["variant_id"])
                self._store_health_status(health_status)
            except Exception as e:
                logger.error(f"Failed to update health status for {variant_info['variant_id']}: {str(e)}")
    
    def _calculate_health_status(self, model_variant_id: str) -> OptimizationHealthStatus:
        """Calculate health status for a model variant"""
        # Get recent validation results
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT validation_score, validation_passed, metrics, created_at
            FROM validation_results 
            WHERE model_variant_id = ?
            ORDER BY created_at DESC
            LIMIT 10
        ''', (model_variant_id,))
        
        recent_validations = cursor.fetchall()
        conn.close()
        
        if not recent_validations:
            # No validation data available
            return OptimizationHealthStatus(
                model_variant_id=model_variant_id,
                optimization_id=self._get_optimization_id(model_variant_id),
                overall_health_score=5.0,
                metric_scores={},
                active_alerts=[],
                performance_trend="unknown",
                deployment_status="unknown",
                last_validated=datetime.now(),
                next_validation_due=datetime.now() + timedelta(hours=1)
            )
        
        # Calculate overall health score
        recent_scores = [row[0] for row in recent_validations]
        overall_health_score = statistics.mean(recent_scores)
        
        # Calculate metric scores
        metric_scores = {}
        for row in recent_validations:
            metrics = json.loads(row[2])
            for metric_name, metric_value in metrics.items():
                if metric_name not in metric_scores:
                    metric_scores[metric_name] = []
                metric_scores[metric_name].append(metric_value)
        
        # Average metric scores
        for metric_name in metric_scores:
            metric_scores[metric_name] = statistics.mean(metric_scores[metric_name])
        
        # Determine performance trend
        if len(recent_scores) >= 3:
            trend_slope = np.polyfit(range(len(recent_scores)), recent_scores, 1)[0]
            if trend_slope > 0.1:
                performance_trend = "improving"
            elif trend_slope < -0.1:
                performance_trend = "degrading"
            else:
                performance_trend = "stable"
        else:
            performance_trend = "insufficient_data"
        
        # Determine deployment status
        if overall_health_score >= 8.0:
            deployment_status = "healthy"
        elif overall_health_score >= 6.0:
            deployment_status = "warning"
        else:
            deployment_status = "critical"
        
        # Get active alerts
        active_alerts = self._get_active_alerts(model_variant_id)
        
        return OptimizationHealthStatus(
            model_variant_id=model_variant_id,
            optimization_id=self._get_optimization_id(model_variant_id),
            overall_health_score=overall_health_score,
            metric_scores=metric_scores,
            active_alerts=active_alerts,
            performance_trend=performance_trend,
            deployment_status=deployment_status,
            last_validated=datetime.fromisoformat(recent_validations[0][3]),
            next_validation_due=datetime.now() + timedelta(minutes=self.validation_interval_minutes)
        )
    
    def _store_health_status(self, health_status: OptimizationHealthStatus):
        """Store health status in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO optimization_health_status 
            (model_variant_id, optimization_id, overall_health_score, metric_scores,
             performance_trend, deployment_status, last_validated, next_validation_due, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            health_status.model_variant_id, health_status.optimization_id,
            health_status.overall_health_score, json.dumps(health_status.metric_scores),
            health_status.performance_trend, health_status.deployment_status,
            health_status.last_validated.isoformat(), health_status.next_validation_due.isoformat(),
            datetime.now().isoformat()
        ))
        
        conn.commit()
        conn.close()
    
    def _check_and_generate_alerts(self):
        """Check for conditions that should generate alerts"""
        logger.info("Checking for alert conditions")
        
        # Get all health statuses
        health_statuses = self.get_all_health_statuses()
        
        for health_status in health_statuses:
            try:
                # Check for critical health score
                if health_status.overall_health_score < 5.0:
                    self._create_alert(
                        model_variant_id=health_status.model_variant_id,
                        optimization_id=health_status.optimization_id,
                        alert_type="quality_decline",
                        metric_name="overall_health_score",
                        current_value=health_status.overall_health_score,
                        threshold_value=5.0,
                        description=f"Overall health score {health_status.overall_health_score:.2f} is critically low"
                    )
                
                # Check for performance degradation
                if health_status.performance_trend == "degrading":
                    self._create_alert(
                        model_variant_id=health_status.model_variant_id,
                        optimization_id=health_status.optimization_id,
                        alert_type="performance_degradation",
                        metric_name="performance_trend",
                        current_value=0.0,  # Categorical value
                        threshold_value=1.0,
                        description="Performance trend is degrading"
                    )
                
                # Check specific metric thresholds
                for metric_name, metric_value in health_status.metric_scores.items():
                    self._check_metric_threshold(
                        health_status.model_variant_id,
                        health_status.optimization_id,
                        metric_name,
                        metric_value
                    )
                
            except Exception as e:
                logger.error(f"Failed to check alerts for {health_status.model_variant_id}: {str(e)}")
    
    def _check_metric_threshold(self, model_variant_id: str, optimization_id: str,
                               metric_name: str, metric_value: float):
        """Check if a metric exceeds threshold and create alert if needed"""
        # Define metric-specific thresholds for alerts
        alert_thresholds = {
            "accuracy": {"min": 0.85, "alert_type": "accuracy_drop"},
            "latency_ms": {"max": 500.0, "alert_type": "latency_increase"},
            "memory_usage_mb": {"max": 256.0, "alert_type": "memory_spike"},
            "error_rate": {"max": 0.03, "alert_type": "error_threshold_exceeded"}
        }
        
        if metric_name in alert_thresholds:
            threshold_config = alert_thresholds[metric_name]
            
            should_alert = False
            threshold_value = 0.0
            
            if "min" in threshold_config and metric_value < threshold_config["min"]:
                should_alert = True
                threshold_value = threshold_config["min"]
            elif "max" in threshold_config and metric_value > threshold_config["max"]:
                should_alert = True
                threshold_value = threshold_config["max"]
            
            if should_alert:
                self._create_alert(
                    model_variant_id=model_variant_id,
                    optimization_id=optimization_id,
                    alert_type=threshold_config["alert_type"],
                    metric_name=metric_name,
                    current_value=metric_value,
                    threshold_value=threshold_value,
                    description=f"{metric_name} value {metric_value} exceeds threshold {threshold_value}"
                )
    
    def _create_alert(self, model_variant_id: str, optimization_id: str,
                     alert_type: str, metric_name: str, current_value: float,
                     threshold_value: float, description: str):
        """Create a monitoring alert"""
        alert_id = f"alert_{int(time.time())}_{model_variant_id}_{metric_name}"
        
        # Check if similar alert already exists
        existing_alerts = self._get_active_alerts(model_variant_id)
        for alert in existing_alerts:
            if (alert.alert_type == alert_type and 
                alert.metric_name == metric_name and 
                not alert.resolved):
                logger.debug(f"Similar alert already exists: {alert.alert_id}")
                return
        
        severity = self.alert_severity_mapping.get(alert_type, "medium")
        
        alert = MonitoringAlert(
            alert_id=alert_id,
            alert_type=alert_type,
            model_variant_id=model_variant_id,
            optimization_id=optimization_id,
            metric_name=metric_name,
            current_value=current_value,
            threshold_value=threshold_value,
            severity=severity,
            description=description,
            alert_data={
                "detection_time": datetime.now().isoformat(),
                "alert_context": "automated_monitoring"
            },
            resolved=False,
            created_at=datetime.now()
        )
        
        self._store_alert(alert)
        logger.warning(f"Alert created: {alert_id} - {description}")
    
    def _store_alert(self, alert: MonitoringAlert):
        """Store alert in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO monitoring_alerts 
            (alert_id, alert_type, model_variant_id, optimization_id, metric_name,
             current_value, threshold_value, severity, description, alert_data,
             resolved, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            alert.alert_id, alert.alert_type, alert.model_variant_id, alert.optimization_id,
            alert.metric_name, alert.current_value, alert.threshold_value, alert.severity,
            alert.description, json.dumps(alert.alert_data), alert.resolved,
            alert.created_at.isoformat()
        ))
        
        conn.commit()
        conn.close()
    
    def _get_active_alerts(self, model_variant_id: str) -> List[MonitoringAlert]:
        """Get active alerts for a model variant"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM monitoring_alerts 
            WHERE model_variant_id = ? AND resolved = FALSE
            ORDER BY created_at DESC
        ''', (model_variant_id,))
        
        alerts = []
        for row in cursor.fetchall():
            alert = MonitoringAlert(
                alert_id=row[0],
                alert_type=row[1],
                model_variant_id=row[2],
                optimization_id=row[3],
                metric_name=row[4],
                current_value=row[5],
                threshold_value=row[6],
                severity=row[7],
                description=row[8],
                alert_data=json.loads(row[9]),
                resolved=bool(row[10]),
                created_at=datetime.fromisoformat(row[11]),
                resolved_at=datetime.fromisoformat(row[12]) if row[12] else None
            )
            alerts.append(alert)
        
        conn.close()
        return alerts
    
    def _generate_alert_for_validation_failure(self, validation_result: ValidationResult):
        """Generate alert when validation fails"""
        if validation_result.issues_found:
            issue_description = "; ".join(validation_result.issues_found[:3])  # First 3 issues
            
            self._create_alert(
                model_variant_id=validation_result.model_variant_id,
                optimization_id=validation_result.optimization_id,
                alert_type="optimization_regression",
                metric_name="validation_score",
                current_value=validation_result.validation_score,
                threshold_value=7.0,
                description=f"Validation failed: {issue_description}"
            )
    
    def get_validation_results(self, model_variant_id: Optional[str] = None,
                              limit: int = 50) -> List[ValidationResult]:
        """Get validation results"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if model_variant_id:
            cursor.execute('''
                SELECT * FROM validation_results 
                WHERE model_variant_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            ''', (model_variant_id, limit))
        else:
            cursor.execute('''
                SELECT * FROM validation_results 
                ORDER BY created_at DESC
                LIMIT ?
            ''', (limit,))
        
        results = []
        for row in cursor.fetchall():
            result = ValidationResult(
                validation_id=row[0],
                model_variant_id=row[1],
                optimization_id=row[2],
                validation_type=row[3],
                metrics=json.loads(row[4]),
                baseline_metrics=json.loads(row[5]),
                comparison_results=json.loads(row[6]),
                validation_passed=bool(row[7]),
                validation_score=row[8],
                issues_found=json.loads(row[9]),
                recommendations=json.loads(row[10]),
                validation_duration_seconds=row[11],
                created_at=datetime.fromisoformat(row[12])
            )
            results.append(result)
        
        conn.close()
        return results
    
    def get_all_health_statuses(self) -> List[OptimizationHealthStatus]:
        """Get all optimization health statuses"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM optimization_health_status 
            ORDER BY updated_at DESC
        ''')
        
        statuses = []
        for row in cursor.fetchall():
            # Get active alerts for this variant
            active_alerts = self._get_active_alerts(row[0])
            
            status = OptimizationHealthStatus(
                model_variant_id=row[0],
                optimization_id=row[1],
                overall_health_score=row[2],
                metric_scores=json.loads(row[3]),
                active_alerts=active_alerts,
                performance_trend=row[4],
                deployment_status=row[5],
                last_validated=datetime.fromisoformat(row[6]),
                next_validation_due=datetime.fromisoformat(row[7])
            )
            statuses.append(status)
        
        conn.close()
        return statuses
    
    def resolve_alert(self, alert_id: str, resolution_notes: str = ""):
        """Resolve a monitoring alert"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE monitoring_alerts 
            SET resolved = TRUE, resolved_at = ?
            WHERE alert_id = ?
        ''', (datetime.now().isoformat(), alert_id))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Alert {alert_id} resolved: {resolution_notes}")
    
    def generate_monitoring_dashboard(self) -> Dict[str, Any]:
        """Generate comprehensive monitoring dashboard data"""
        # Get overall statistics
        all_health_statuses = self.get_all_health_statuses()
        recent_validations = self.get_validation_results(limit=100)
        
        # Calculate summary statistics
        if all_health_statuses:
            avg_health_score = statistics.mean([h.overall_health_score for h in all_health_statuses])
            healthy_count = len([h for h in all_health_statuses if h.deployment_status == "healthy"])
            warning_count = len([h for h in all_health_statuses if h.deployment_status == "warning"])
            critical_count = len([h for h in all_health_statuses if h.deployment_status == "critical"])
        else:
            avg_health_score = 0.0
            healthy_count = warning_count = critical_count = 0
        
        # Calculate validation statistics
        if recent_validations:
            validation_success_rate = len([v for v in recent_validations if v.validation_passed]) / len(recent_validations)
            avg_validation_score = statistics.mean([v.validation_score for v in recent_validations])
        else:
            validation_success_rate = 0.0
            avg_validation_score = 0.0
        
        # Get active alerts summary
        all_active_alerts = []
        for health_status in all_health_statuses:
            all_active_alerts.extend(health_status.active_alerts)
        
        alert_summary = {}
        for alert in all_active_alerts:
            severity = alert.severity
            if severity not in alert_summary:
                alert_summary[severity] = 0
            alert_summary[severity] += 1
        
        dashboard = {
            "summary": {
                "total_optimized_models": len(all_health_statuses),
                "average_health_score": avg_health_score,
                "validation_success_rate": validation_success_rate * 100,
                "average_validation_score": avg_validation_score,
                "deployment_status_distribution": {
                    "healthy": healthy_count,
                    "warning": warning_count,
                    "critical": critical_count
                },
                "active_alerts": len(all_active_alerts),
                "alert_severity_distribution": alert_summary
            },
            "health_statuses": [
                {
                    "model_variant_id": h.model_variant_id,
                    "overall_health_score": h.overall_health_score,
                    "deployment_status": h.deployment_status,
                    "performance_trend": h.performance_trend,
                    "active_alerts_count": len(h.active_alerts),
                    "last_validated": h.last_validated.isoformat(),
                    "next_validation_due": h.next_validation_due.isoformat()
                }
                for h in all_health_statuses
            ],
            "recent_validations": [
                {
                    "validation_id": v.validation_id,
                    "model_variant_id": v.model_variant_id,
                    "validation_passed": v.validation_passed,
                    "validation_score": v.validation_score,
                    "issues_count": len(v.issues_found),
                    "created_at": v.created_at.isoformat()
                }
                for v in recent_validations[:20]
            ],
            "active_alerts": [
                {
                    "alert_id": a.alert_id,
                    "model_variant_id": a.model_variant_id,
                    "alert_type": a.alert_type,
                    "severity": a.severity,
                    "description": a.description,
                    "created_at": a.created_at.isoformat()
                }
                for a in all_active_alerts
            ],
            "generated_at": datetime.now().isoformat()
        }
        
        return dashboard

# Example usage and testing
if __name__ == "__main__":
    # Initialize monitoring validator
    validator = OptimizationMonitoringValidator()
    
    print("Testing Optimization Monitoring Validator...")
    
    # Test validation of a model optimization
    test_variant_id = "variant_test_001"
    
    print(f"\n--- Testing Validation for {test_variant_id} ---")
    try:
        validation_result = validator.validate_optimization(test_variant_id)
        
        print(f"Validation ID: {validation_result.validation_id}")
        print(f"Validation Passed: {validation_result.validation_passed}")
        print(f"Validation Score: {validation_result.validation_score:.2f}")
        print(f"Issues Found: {len(validation_result.issues_found)}")
        print(f"Recommendations: {len(validation_result.recommendations)}")
        
        if validation_result.issues_found:
            print("Issues:")
            for issue in validation_result.issues_found[:3]:
                print(f"  - {issue}")
        
        if validation_result.recommendations:
            print("Recommendations:")
            for rec in validation_result.recommendations[:3]:
                print(f"  - {rec}")
        
    except Exception as e:
        print(f"Validation failed: {str(e)}")
    
    # Test continuous monitoring (run briefly)
    print(f"\n--- Testing Continuous Monitoring ---")
    validator.start_monitoring()
    time.sleep(5)  # Let it run for 5 seconds
    validator.stop_monitoring()
    
    # Generate monitoring dashboard
    print(f"\n--- Generating Monitoring Dashboard ---")
    dashboard = validator.generate_monitoring_dashboard()
    
    print(f"Total Optimized Models: {dashboard['summary']['total_optimized_models']}")
    print(f"Average Health Score: {dashboard['summary']['average_health_score']:.2f}")
    print(f"Validation Success Rate: {dashboard['summary']['validation_success_rate']:.1f}%")
    print(f"Active Alerts: {dashboard['summary']['active_alerts']}")
    
    # Show recent validations
    if dashboard['recent_validations']:
        print(f"\nRecent Validations:")
        for validation in dashboard['recent_validations'][:3]:
            status = "PASSED" if validation['validation_passed'] else "FAILED"
            print(f"  {validation['validation_id']}: {status} (Score: {validation['validation_score']:.2f})")
    
    # Show active alerts
    if dashboard['active_alerts']:
        print(f"\nActive Alerts:")
        for alert in dashboard['active_alerts'][:3]:
            print(f"  {alert['alert_id']}: {alert['severity'].upper()} - {alert['description']}")
    
    print("\nOptimization Monitoring Validator testing completed successfully!")