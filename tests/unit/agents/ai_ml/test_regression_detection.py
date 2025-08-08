"""
ML Model Regression Detection System
Detects performance degradation across model versions and updates
"""

import pytest
import numpy as np
import torch
import json
from typing import Dict, List, Tuple, Any, Optional
from datetime import datetime
from pathlib import Path
import tempfile
from dataclasses import dataclass, asdict
from collections import defaultdict
import warnings

from backend.agents.ai_ml.core.base_model import BaseModel
from backend.agents.ai_ml.config.model_config import ModelConfig
from backend.agents.ai_ml.learning.model_version_manager import ModelVersionManager


@dataclass
class ModelPerformanceMetrics:
    """Store model performance metrics for comparison"""
    version: str
    timestamp: str
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    inference_time: float
    memory_usage: float
    loss: float
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class RegressionDetector:
    """Detect regression in model performance"""
    
    def __init__(self, threshold: float = 0.05):
        """
        Initialize regression detector
        
        Args:
            threshold: Maximum allowed performance degradation (default 5%)
        """
        self.threshold = threshold
        self.performance_history = []
        self.regression_alerts = []
        self.baseline_metrics = None
    
    def set_baseline(self, metrics: ModelPerformanceMetrics):
        """Set baseline metrics for comparison"""
        self.baseline_metrics = metrics
        self.performance_history.append(metrics)
    
    def check_regression(
        self,
        current_metrics: ModelPerformanceMetrics,
        comparison_metrics: Optional[ModelPerformanceMetrics] = None
    ) -> Dict[str, Any]:
        """
        Check for performance regression
        
        Args:
            current_metrics: Current model metrics
            comparison_metrics: Metrics to compare against (uses baseline if None)
            
        Returns:
            Dict with regression analysis
        """
        if comparison_metrics is None:
            comparison_metrics = self.baseline_metrics
            
        if comparison_metrics is None:
            raise ValueError("No baseline metrics set for comparison")
        
        regression_detected = False
        regression_details = {}
        
        # Check accuracy regression
        accuracy_diff = comparison_metrics.accuracy - current_metrics.accuracy
        if accuracy_diff > self.threshold:
            regression_detected = True
            regression_details['accuracy'] = {
                'baseline': comparison_metrics.accuracy,
                'current': current_metrics.accuracy,
                'degradation': accuracy_diff,
                'percentage': (accuracy_diff / comparison_metrics.accuracy) * 100
            }
        
        # Check F1 score regression
        f1_diff = comparison_metrics.f1_score - current_metrics.f1_score
        if f1_diff > self.threshold:
            regression_detected = True
            regression_details['f1_score'] = {
                'baseline': comparison_metrics.f1_score,
                'current': current_metrics.f1_score,
                'degradation': f1_diff,
                'percentage': (f1_diff / comparison_metrics.f1_score) * 100
            }
        
        # Check inference time regression (increase is bad)
        time_increase = current_metrics.inference_time - comparison_metrics.inference_time
        time_threshold = comparison_metrics.inference_time * 0.2  # 20% threshold
        if time_increase > time_threshold:
            regression_detected = True
            regression_details['inference_time'] = {
                'baseline': comparison_metrics.inference_time,
                'current': current_metrics.inference_time,
                'increase': time_increase,
                'percentage': (time_increase / comparison_metrics.inference_time) * 100
            }
        
        # Check memory usage regression
        memory_increase = current_metrics.memory_usage - comparison_metrics.memory_usage
        memory_threshold = comparison_metrics.memory_usage * 0.5  # 50% threshold
        if memory_increase > memory_threshold:
            regression_detected = True
            regression_details['memory_usage'] = {
                'baseline': comparison_metrics.memory_usage,
                'current': current_metrics.memory_usage,
                'increase': memory_increase,
                'percentage': (memory_increase / comparison_metrics.memory_usage) * 100
            }
        
        result = {
            'regression_detected': regression_detected,
            'regression_details': regression_details,
            'current_version': current_metrics.version,
            'baseline_version': comparison_metrics.version,
            'timestamp': datetime.now().isoformat()
        }
        
        if regression_detected:
            self.regression_alerts.append(result)
        
        self.performance_history.append(current_metrics)
        return result
    
    def check_gradual_degradation(
        self,
        window_size: int = 5,
        degradation_threshold: float = 0.02
    ) -> Dict[str, Any]:
        """
        Check for gradual performance degradation over time
        
        Args:
            window_size: Number of versions to analyze
            degradation_threshold: Threshold for gradual degradation
            
        Returns:
            Dict with gradual degradation analysis
        """
        if len(self.performance_history) < window_size:
            return {'error': 'Insufficient history for gradual degradation analysis'}
        
        recent_history = self.performance_history[-window_size:]
        
        # Analyze trends
        accuracy_trend = []
        f1_trend = []
        time_trend = []
        
        for i in range(1, len(recent_history)):
            accuracy_trend.append(
                recent_history[i].accuracy - recent_history[i-1].accuracy
            )
            f1_trend.append(
                recent_history[i].f1_score - recent_history[i-1].f1_score
            )
            time_trend.append(
                recent_history[i].inference_time - recent_history[i-1].inference_time
            )
        
        # Check for consistent degradation
        gradual_degradation_detected = False
        degradation_patterns = {}
        
        # Accuracy degradation
        if all(change < -degradation_threshold for change in accuracy_trend):
            gradual_degradation_detected = True
            degradation_patterns['accuracy'] = {
                'trend': accuracy_trend,
                'average_degradation': np.mean(accuracy_trend),
                'total_degradation': sum(accuracy_trend)
            }
        
        # F1 score degradation
        if all(change < -degradation_threshold for change in f1_trend):
            gradual_degradation_detected = True
            degradation_patterns['f1_score'] = {
                'trend': f1_trend,
                'average_degradation': np.mean(f1_trend),
                'total_degradation': sum(f1_trend)
            }
        
        # Inference time increase
        if all(change > degradation_threshold for change in time_trend):
            gradual_degradation_detected = True
            degradation_patterns['inference_time'] = {
                'trend': time_trend,
                'average_increase': np.mean(time_trend),
                'total_increase': sum(time_trend)
            }
        
        return {
            'gradual_degradation_detected': gradual_degradation_detected,
            'degradation_patterns': degradation_patterns,
            'window_size': window_size,
            'versions_analyzed': [m.version for m in recent_history]
        }
    
    def compare_model_versions(
        self,
        version1_metrics: ModelPerformanceMetrics,
        version2_metrics: ModelPerformanceMetrics
    ) -> Dict[str, Any]:
        """
        Compare two specific model versions
        
        Args:
            version1_metrics: First version metrics
            version2_metrics: Second version metrics
            
        Returns:
            Dict with detailed comparison
        """
        comparison = {
            'version1': version1_metrics.version,
            'version2': version2_metrics.version,
            'metrics_comparison': {},
            'overall_assessment': 'equivalent'
        }
        
        # Compare all metrics
        metrics_to_compare = [
            'accuracy', 'precision', 'recall', 'f1_score',
            'inference_time', 'memory_usage', 'loss'
        ]
        
        improvements = 0
        degradations = 0
        
        for metric in metrics_to_compare:
            v1_value = getattr(version1_metrics, metric)
            v2_value = getattr(version2_metrics, metric)
            
            # For accuracy metrics, higher is better
            if metric in ['accuracy', 'precision', 'recall', 'f1_score']:
                diff = v2_value - v1_value
                improved = diff > 0
            # For cost metrics, lower is better
            else:
                diff = v1_value - v2_value
                improved = diff > 0
            
            comparison['metrics_comparison'][metric] = {
                'version1': v1_value,
                'version2': v2_value,
                'difference': abs(diff),
                'percentage_change': (abs(diff) / v1_value * 100) if v1_value != 0 else 0,
                'improved': improved
            }
            
            if improved and abs(diff) > 0.01:  # Significant improvement
                improvements += 1
            elif not improved and abs(diff) > 0.01:  # Significant degradation
                degradations += 1
        
        # Overall assessment
        if improvements > degradations:
            comparison['overall_assessment'] = 'version2_better'
        elif degradations > improvements:
            comparison['overall_assessment'] = 'version1_better'
        
        return comparison
    
    def generate_regression_report(self) -> Dict[str, Any]:
        """Generate comprehensive regression report"""
        report = {
            'total_versions_tracked': len(self.performance_history),
            'baseline_version': self.baseline_metrics.version if self.baseline_metrics else None,
            'regression_alerts': len(self.regression_alerts),
            'regression_details': self.regression_alerts,
            'performance_trend': self._calculate_performance_trend(),
            'recommendations': self._generate_recommendations()
        }
        
        return report
    
    def _calculate_performance_trend(self) -> Dict[str, Any]:
        """Calculate overall performance trend"""
        if len(self.performance_history) < 2:
            return {'error': 'Insufficient data for trend analysis'}
        
        first_metrics = self.performance_history[0]
        last_metrics = self.performance_history[-1]
        
        return {
            'accuracy_change': last_metrics.accuracy - first_metrics.accuracy,
            'f1_change': last_metrics.f1_score - first_metrics.f1_score,
            'inference_time_change': last_metrics.inference_time - first_metrics.inference_time,
            'memory_change': last_metrics.memory_usage - first_metrics.memory_usage,
            'overall_trend': 'improving' if last_metrics.accuracy > first_metrics.accuracy else 'degrading'
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on regression analysis"""
        recommendations = []
        
        if self.regression_alerts:
            recommendations.append(
                f"⚠️ {len(self.regression_alerts)} regression alerts detected. Review model changes."
            )
            
            # Analyze common regression patterns
            regression_types = defaultdict(int)
            for alert in self.regression_alerts:
                for metric in alert['regression_details']:
                    regression_types[metric] += 1
            
            for metric, count in regression_types.items():
                if metric == 'accuracy':
                    recommendations.append(
                        f"Accuracy regression in {count} versions. Check training data quality."
                    )
                elif metric == 'inference_time':
                    recommendations.append(
                        f"Inference time regression in {count} versions. Profile model performance."
                    )
                elif metric == 'memory_usage':
                    recommendations.append(
                        f"Memory usage regression in {count} versions. Consider model optimization."
                    )
        
        # Check gradual degradation
        gradual_check = self.check_gradual_degradation()
        if gradual_check.get('gradual_degradation_detected'):
            recommendations.append(
                "Gradual performance degradation detected. Review recent changes systematically."
            )
        
        return recommendations


class TestRegressionDetection:
    """Test cases for regression detection"""
    
    @pytest.fixture
    def sample_metrics(self):
        """Create sample metrics for testing"""
        return [
            ModelPerformanceMetrics(
                version="v1.0.0",
                timestamp=datetime.now().isoformat(),
                accuracy=0.92,
                precision=0.91,
                recall=0.93,
                f1_score=0.92,
                inference_time=0.05,
                memory_usage=512.0,
                loss=0.15
            ),
            ModelPerformanceMetrics(
                version="v1.1.0",
                timestamp=datetime.now().isoformat(),
                accuracy=0.88,  # Regression
                precision=0.87,
                recall=0.89,
                f1_score=0.88,
                inference_time=0.06,
                memory_usage=520.0,
                loss=0.20
            ),
            ModelPerformanceMetrics(
                version="v1.2.0",
                timestamp=datetime.now().isoformat(),
                accuracy=0.94,  # Improvement
                precision=0.93,
                recall=0.95,
                f1_score=0.94,
                inference_time=0.04,
                memory_usage=500.0,
                loss=0.12
            )
        ]
    
    @pytest.fixture
    def regression_detector(self):
        """Create regression detector instance"""
        return RegressionDetector(threshold=0.03)
    
    def test_regression_detection(self, sample_metrics, regression_detector):
        """Test basic regression detection"""
        # Set baseline
        regression_detector.set_baseline(sample_metrics[0])
        
        # Check regression (v1.1.0 has lower accuracy)
        result = regression_detector.check_regression(sample_metrics[1])
        
        assert result['regression_detected'] is True
        assert 'accuracy' in result['regression_details']
        assert result['regression_details']['accuracy']['degradation'] > 0.03
        
        # Check improvement (v1.2.0 has better accuracy)
        result = regression_detector.check_regression(sample_metrics[2])
        
        assert result['regression_detected'] is False
        assert result['regression_details'] == {}
    
    def test_gradual_degradation_detection(self, regression_detector):
        """Test gradual degradation detection"""
        # Create metrics with gradual degradation
        for i in range(6):
            metrics = ModelPerformanceMetrics(
                version=f"v1.{i}.0",
                timestamp=datetime.now().isoformat(),
                accuracy=0.92 - (i * 0.025),  # Gradual decrease
                precision=0.91 - (i * 0.025),
                recall=0.93 - (i * 0.025),
                f1_score=0.92 - (i * 0.025),
                inference_time=0.05 + (i * 0.01),  # Gradual increase
                memory_usage=512.0 + (i * 20),
                loss=0.15 + (i * 0.03)
            )
            if i == 0:
                regression_detector.set_baseline(metrics)
            else:
                regression_detector.check_regression(metrics)
        
        # Check for gradual degradation
        result = regression_detector.check_gradual_degradation(window_size=5)
        
        assert result['gradual_degradation_detected'] is True
        assert 'accuracy' in result['degradation_patterns']
        assert result['degradation_patterns']['accuracy']['total_degradation'] < 0
    
    def test_model_version_comparison(self, sample_metrics, regression_detector):
        """Test model version comparison"""
        result = regression_detector.compare_model_versions(
            sample_metrics[0], sample_metrics[2]
        )
        
        assert result['overall_assessment'] == 'version2_better'
        assert result['metrics_comparison']['accuracy']['improved'] is True
        assert result['metrics_comparison']['inference_time']['improved'] is True
        
        # Compare with regression version
        result = regression_detector.compare_model_versions(
            sample_metrics[0], sample_metrics[1]
        )
        
        assert result['overall_assessment'] == 'version1_better'
        assert result['metrics_comparison']['accuracy']['improved'] is False
    
    def test_regression_report_generation(self, sample_metrics, regression_detector):
        """Test regression report generation"""
        # Add metrics history
        regression_detector.set_baseline(sample_metrics[0])
        regression_detector.check_regression(sample_metrics[1])
        regression_detector.check_regression(sample_metrics[2])
        
        # Generate report
        report = regression_detector.generate_regression_report()
        
        assert report['total_versions_tracked'] == 3
        assert report['regression_alerts'] == 1
        assert len(report['recommendations']) > 0
        assert 'performance_trend' in report
        
    def test_edge_cases(self, regression_detector):
        """Test edge cases"""
        # No baseline set
        metrics = ModelPerformanceMetrics(
            version="v1.0.0",
            timestamp=datetime.now().isoformat(),
            accuracy=0.9,
            precision=0.9,
            recall=0.9,
            f1_score=0.9,
            inference_time=0.05,
            memory_usage=512.0,
            loss=0.2
        )
        
        with pytest.raises(ValueError):
            regression_detector.check_regression(metrics)
        
        # Insufficient history for gradual degradation
        regression_detector.set_baseline(metrics)
        result = regression_detector.check_gradual_degradation()
        assert 'error' in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])