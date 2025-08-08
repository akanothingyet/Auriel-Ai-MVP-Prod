"""
ML Validation Integration Tests
Comprehensive integration tests for all ML validation components
"""

import pytest
import numpy as np
import torch
from typing import Dict, List, Tuple, Any
from datetime import datetime
import tempfile
from pathlib import Path
import json

# Import all validation components
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from unit.agents.ai_ml.test_ml_validation_framework import (
    MLValidationFramework, MockModel
)
from unit.agents.ai_ml.test_performance_benchmarking import (
    PerformanceBenchmark
)
from unit.agents.ai_ml.test_regression_detection import (
    RegressionDetector, ModelPerformanceMetrics
)
from unit.agents.ai_ml.test_pattern_recognition_accuracy import (
    PatternRecognitionAccuracyTester, Pattern
)
from unit.agents.ai_ml.test_learning_validation import (
    LearningValidator, LearningMetrics
)

from backend.agents.ai_ml.config.model_config import ModelConfig, ModelType
from backend.agents.ai_ml.core.base_model import BaseModel


class MLValidationIntegrationSuite:
    """Integration test suite for ML validation"""
    
    def __init__(self):
        self.validation_framework = MLValidationFramework()
        self.performance_benchmark = PerformanceBenchmark()
        self.regression_detector = RegressionDetector()
        self.pattern_accuracy_tester = PatternRecognitionAccuracyTester()
        self.learning_validator = LearningValidator()
        self.test_results = {}
    
    def run_complete_validation_suite(
        self,
        model_class: type,
        config: ModelConfig,
        train_data: Tuple[np.ndarray, np.ndarray],
        val_data: Tuple[np.ndarray, np.ndarray],
        test_data: Tuple[np.ndarray, np.ndarray]
    ) -> Dict[str, Any]:
        """
        Run complete validation suite on a model
        
        Args:
            model_class: Model class to validate
            config: Model configuration
            train_data: Training data
            val_data: Validation data
            test_data: Test data
            
        Returns:
            Dict with comprehensive validation results
        """
        results = {
            'timestamp': datetime.now().isoformat(),
            'model_class': model_class.__name__,
            'validation_stages': {}
        }
        
        # Stage 1: Model Training and Basic Validation
        print("Stage 1: Training and Basic Validation")
        model = model_class(config)
        
        # Track training metrics
        training_history = []
        for epoch in range(20):
            metrics = model.train_model(train_data, val_data)
            training_history.append(LearningMetrics(
                epoch=epoch,
                timestamp=datetime.now(),
                train_loss=metrics.get('train_loss', 0),
                val_loss=metrics.get('val_loss', 0),
                train_accuracy=metrics.get('train_accuracy', 0),
                val_accuracy=metrics.get('val_accuracy', 0),
                learning_rate=config.learning_rate,
                gradient_norm=metrics.get('gradient_norm', 0)
            ))
        
        # Validate model accuracy
        accuracy_results = self.validation_framework.validate_model_accuracy(
            model, test_data, threshold=0.85
        )
        results['validation_stages']['accuracy_validation'] = accuracy_results
        
        # Validate predictions
        prediction_results = self.validation_framework.validate_predictions(
            model, test_data[0]
        )
        results['validation_stages']['prediction_validation'] = prediction_results
        
        # Stage 2: Performance Benchmarking
        print("Stage 2: Performance Benchmarking")
        
        # Benchmark inference speed
        inference_results = self.performance_benchmark.benchmark_inference_speed(
            model, test_data[0], batch_sizes=[1, 16, 32, 64]
        )
        results['validation_stages']['inference_performance'] = inference_results
        
        # Benchmark memory usage
        memory_results = self.performance_benchmark.benchmark_memory_usage(
            model, test_data[0]
        )
        results['validation_stages']['memory_usage'] = memory_results
        
        # Stage 3: Learning Validation
        print("Stage 3: Learning Validation")
        
        # Measure improvement
        improvement_results = self.learning_validator.measure_improvement(
            training_history[0], training_history[-1]
        )
        results['validation_stages']['improvement_measurement'] = improvement_results
        
        # Detect overfitting
        overfitting_results = self.learning_validator.detect_overfitting(
            training_history
        )
        results['validation_stages']['overfitting_detection'] = overfitting_results
        
        # Test generalization
        test_datasets = {
            'original_test': test_data,
            'noisy_test': (test_data[0] + np.random.randn(*test_data[0].shape) * 0.1, test_data[1]),
            'shifted_test': (test_data[0] + 0.5, test_data[1])
        }
        generalization_results = self.learning_validator.test_generalization(
            model, test_datasets
        )
        results['validation_stages']['generalization'] = generalization_results
        
        # Stage 4: Regression Detection
        print("Stage 4: Regression Detection")
        
        # Create performance metrics for regression detection
        current_metrics = ModelPerformanceMetrics(
            version="current",
            timestamp=datetime.now().isoformat(),
            accuracy=accuracy_results['accuracy'],
            precision=accuracy_results['precision'],
            recall=accuracy_results['recall'],
            f1_score=accuracy_results['f1_score'],
            inference_time=inference_results['average_inference_time'],
            memory_usage=memory_results['peak_memory_mb'],
            loss=training_history[-1].val_loss
        )
        
        # Set baseline (simulate previous version)
        baseline_metrics = ModelPerformanceMetrics(
            version="baseline",
            timestamp=datetime.now().isoformat(),
            accuracy=0.90,
            precision=0.89,
            recall=0.91,
            f1_score=0.90,
            inference_time=0.05,
            memory_usage=500.0,
            loss=0.15
        )
        
        self.regression_detector.set_baseline(baseline_metrics)
        regression_results = self.regression_detector.check_regression(current_metrics)
        results['validation_stages']['regression_detection'] = regression_results
        
        # Stage 5: Cross-Validation
        print("Stage 5: Cross-Validation")
        
        # Combine train and val data for cross-validation
        X_all = np.vstack([train_data[0], val_data[0]])
        y_all = np.hstack([train_data[1], val_data[1]])
        
        cv_results = self.validation_framework.cross_validate(
            model_class, config, (X_all, y_all), n_folds=5
        )
        results['validation_stages']['cross_validation'] = cv_results
        
        # Stage 6: Learning Rate Optimization
        print("Stage 6: Learning Rate Optimization")
        
        lr_results = self.learning_validator.test_learning_rate_optimization(
            model_class, config, train_data, val_data,
            learning_rates=[0.0001, 0.001, 0.01]
        )
        results['validation_stages']['learning_rate_optimization'] = lr_results
        
        # Generate Summary
        results['summary'] = self._generate_validation_summary(results)
        
        return results
    
    def _generate_validation_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary of validation results"""
        summary = {
            'passed_tests': 0,
            'failed_tests': 0,
            'warnings': [],
            'recommendations': [],
            'overall_status': 'PASS'
        }
        
        # Check accuracy validation
        if results['validation_stages']['accuracy_validation']['meets_threshold']:
            summary['passed_tests'] += 1
        else:
            summary['failed_tests'] += 1
            summary['warnings'].append("Model accuracy below threshold")
            summary['overall_status'] = 'FAIL'
        
        # Check prediction validation
        if results['validation_stages']['prediction_validation']['valid_probabilities']:
            summary['passed_tests'] += 1
        else:
            summary['failed_tests'] += 1
            summary['warnings'].append("Invalid probability predictions")
        
        # Check overfitting
        if results['validation_stages']['overfitting_detection']['overfitting_detected']:
            summary['warnings'].append("Overfitting detected")
            summary['recommendations'].append("Implement early stopping or regularization")
        else:
            summary['passed_tests'] += 1
        
        # Check generalization
        if results['validation_stages']['generalization']['consistent_performance']:
            summary['passed_tests'] += 1
        else:
            summary['warnings'].append("Poor generalization across test sets")
            summary['recommendations'].append("Improve model robustness")
        
        # Check regression
        if not results['validation_stages']['regression_detection']['regression_detected']:
            summary['passed_tests'] += 1
        else:
            summary['failed_tests'] += 1
            summary['warnings'].append("Performance regression detected")
            summary['overall_status'] = 'FAIL'
        
        # Performance checks
        inference_time = results['validation_stages']['inference_performance']['average_inference_time']
        if inference_time > 0.1:  # 100ms threshold
            summary['warnings'].append(f"Slow inference time: {inference_time:.3f}s")
            summary['recommendations'].append("Optimize model for faster inference")
        
        memory_usage = results['validation_stages']['memory_usage']['peak_memory_mb']
        if memory_usage > 1024:  # 1GB threshold
            summary['warnings'].append(f"High memory usage: {memory_usage:.1f}MB")
            summary['recommendations'].append("Consider model compression techniques")
        
        return summary


class TestMLValidationIntegration:
    """Integration test cases"""
    
    @pytest.fixture
    def test_config(self):
        """Create test configuration"""
        return ModelConfig(
            name='TestModel',
            model_type=ModelType.CUSTOM,
            input_shape=(10,),
            output_dim=2,
            hidden_dims=[64, 32],
            feature_dim=32
        )
    
    @pytest.fixture
    def synthetic_data(self):
        """Create synthetic test data"""
        np.random.seed(42)
        
        # Create linearly separable data
        n_samples = 1000
        X = np.random.randn(n_samples, 10)
        w = np.random.randn(10)
        y = (X @ w + np.random.randn(n_samples) * 0.1 > 0).astype(int)
        
        # Split data
        train_idx = int(0.6 * n_samples)
        val_idx = int(0.8 * n_samples)
        
        train_data = (X[:train_idx], y[:train_idx])
        val_data = (X[train_idx:val_idx], y[train_idx:val_idx])
        test_data = (X[val_idx:], y[val_idx:])
        
        return train_data, val_data, test_data
    
    @pytest.fixture
    def validation_suite(self):
        """Create validation suite"""
        return MLValidationIntegrationSuite()
    
    def test_complete_validation_suite(self, test_config, synthetic_data, validation_suite):
        """Test complete validation suite"""
        train_data, val_data, test_data = synthetic_data
        
        # Run complete validation
        results = validation_suite.run_complete_validation_suite(
            MockModel, test_config, train_data, val_data, test_data
        )
        
        # Verify structure
        assert 'timestamp' in results
        assert 'validation_stages' in results
        assert 'summary' in results
        
        # Verify all stages completed
        expected_stages = [
            'accuracy_validation',
            'prediction_validation',
            'inference_performance',
            'memory_usage',
            'improvement_measurement',
            'overfitting_detection',
            'generalization',
            'regression_detection',
            'cross_validation',
            'learning_rate_optimization'
        ]
        
        for stage in expected_stages:
            assert stage in results['validation_stages']
        
        # Verify summary
        assert 'passed_tests' in results['summary']
        assert 'failed_tests' in results['summary']
        assert 'overall_status' in results['summary']
    
    def test_validation_with_poor_model(self, test_config, synthetic_data, validation_suite):
        """Test validation with intentionally poor model"""
        # Create a model that always predicts the same class
        class PoorModel(MockModel):
            def predict(self, data):
                n_samples = len(data) if hasattr(data, '__len__') else 100
                # Always predict class 0
                predictions = np.zeros((n_samples, 2))
                predictions[:, 0] = 1.0
                return predictions
        
        train_data, val_data, test_data = synthetic_data
        
        results = validation_suite.run_complete_validation_suite(
            PoorModel, test_config, train_data, val_data, test_data
        )
        
        # Should detect issues
        assert results['summary']['failed_tests'] > 0
        assert len(results['summary']['warnings']) > 0
        assert results['summary']['overall_status'] == 'FAIL'
    
    def test_validation_report_export(self, test_config, synthetic_data, validation_suite):
        """Test exporting validation results"""
        train_data, val_data, test_data = synthetic_data
        
        results = validation_suite.run_complete_validation_suite(
            MockModel, test_config, train_data, val_data, test_data
        )
        
        # Export to file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(results, f, indent=2, default=str)
            report_path = f.name
        
        # Verify file exists and is valid JSON
        assert Path(report_path).exists()
        
        with open(report_path, 'r') as f:
            loaded_results = json.load(f)
        
        assert loaded_results['model_class'] == 'MockModel'
        assert 'validation_stages' in loaded_results
        
        # Cleanup
        Path(report_path).unlink()


if __name__ == "__main__":
    # Run integration tests
    pytest.main([__file__, "-v", "-s"])
    
    # Example of running full validation suite
    print("\n=== Running Full ML Validation Suite ===\n")
    
    # Create test data
    np.random.seed(42)
    n_samples = 1000
    X = np.random.randn(n_samples, 10)
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
    
    train_data = (X[:600], y[:600])
    val_data = (X[600:800], y[600:800])
    test_data = (X[800:], y[800:])
    
    # Create config
    config = ModelConfig(
        name='TestModel',
        model_type=ModelType.CUSTOM,
        input_shape=(10,),
        output_dim=2,
        hidden_dims=[64, 32],
        feature_dim=32
    )
    
    # Run validation
    suite = MLValidationIntegrationSuite()
    results = suite.run_complete_validation_suite(
        MockModel, config, train_data, val_data, test_data
    )
    
    # Print summary
    print(f"\nValidation Summary:")
    print(f"- Passed Tests: {results['summary']['passed_tests']}")
    print(f"- Failed Tests: {results['summary']['failed_tests']}")
    print(f"- Overall Status: {results['summary']['overall_status']}")
    
    if results['summary']['warnings']:
        print(f"\nWarnings:")
        for warning in results['summary']['warnings']:
            print(f"  - {warning}")
    
    if results['summary']['recommendations']:
        print(f"\nRecommendations:")
        for rec in results['summary']['recommendations']:
            print(f"  - {rec}")