"""
Comprehensive ML Model Validation Framework
Tests model accuracy, predictions, and validation metrics
"""

import pytest
import numpy as np
import torch
import torch.nn as nn
from typing import Dict, List, Tuple, Any
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, roc_auc_score
from sklearn.model_selection import KFold
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from backend.agents.ai_ml.core.base_model import BaseModel
from backend.agents.ai_ml.config.model_config import ModelConfig, ModelType


class MockModel(BaseModel):
    """Mock model for testing validation framework"""
    
    def __init__(self, config: ModelConfig):
        super().__init__(config)
        self.model = nn.Sequential(
            nn.Linear(10, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 2)
        )
        self.trained = False
    
    def train_model(self, train_data: Any, val_data: Any = None) -> Dict[str, float]:
        """Mock training"""
        self.trained = True
        return {
            'train_loss': 0.15,
            'train_accuracy': 0.92,
            'val_loss': 0.18,
            'val_accuracy': 0.89
        }
    
    def predict(self, data: Any) -> np.ndarray:
        """Mock predictions"""
        if not self.trained:
            raise ValueError("Model not trained")
        
        # Simulate predictions with some noise
        n_samples = len(data) if hasattr(data, '__len__') else 100
        predictions = np.random.rand(n_samples, 2)
        predictions = predictions / predictions.sum(axis=1, keepdims=True)
        return predictions
    
    def evaluate(self, test_data: Any) -> Dict[str, float]:
        """Mock evaluation"""
        return {
            'test_loss': 0.20,
            'test_accuracy': 0.87,
            'test_precision': 0.88,
            'test_recall': 0.86,
            'test_f1': 0.87
        }


class MLValidationFramework:
    """Comprehensive ML validation framework"""
    
    def __init__(self):
        self.metrics_history = []
        self.validation_results = {}
    
    def validate_model_accuracy(
        self, 
        model: BaseModel, 
        test_data: Tuple[np.ndarray, np.ndarray],
        threshold: float = 0.85
    ) -> Dict[str, Any]:
        """
        Validate model accuracy against threshold
        
        Args:
            model: Model to validate
            test_data: Tuple of (features, labels)
            threshold: Minimum accuracy threshold
            
        Returns:
            Dict with validation results
        """
        X_test, y_test = test_data
        
        # Get predictions
        predictions = model.predict(X_test)
        y_pred = np.argmax(predictions, axis=1)
        
        # Calculate metrics
        accuracy = accuracy_score(y_test, y_pred)
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_test, y_pred, average='weighted'
        )
        
        # Calculate AUC if binary classification
        auc = None
        if predictions.shape[1] == 2:
            auc = roc_auc_score(y_test, predictions[:, 1])
        
        results = {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1_score': f1,
            'auc': auc,
            'meets_threshold': accuracy >= threshold,
            'threshold': threshold
        }
        
        self.validation_results['accuracy_validation'] = results
        return results
    
    def validate_predictions(
        self,
        model: BaseModel,
        test_data: np.ndarray,
        expected_ranges: Dict[str, Tuple[float, float]] = None
    ) -> Dict[str, Any]:
        """
        Validate predictions are within expected ranges
        
        Args:
            model: Model to validate
            test_data: Test features
            expected_ranges: Expected ranges for predictions
            
        Returns:
            Dict with validation results
        """
        predictions = model.predict(test_data)
        
        results = {
            'prediction_shape': predictions.shape,
            'prediction_range': (predictions.min(), predictions.max()),
            'contains_nan': np.any(np.isnan(predictions)),
            'contains_inf': np.any(np.isinf(predictions)),
            'valid_probabilities': True
        }
        
        # Check if predictions are valid probabilities
        if predictions.shape[1] > 1:  # Multi-class
            # Check probabilities sum to 1
            prob_sums = predictions.sum(axis=1)
            results['valid_probabilities'] = np.allclose(prob_sums, 1.0, rtol=1e-5)
            results['probability_sum_stats'] = {
                'mean': prob_sums.mean(),
                'std': prob_sums.std(),
                'min': prob_sums.min(),
                'max': prob_sums.max()
            }
        
        # Check expected ranges if provided
        if expected_ranges:
            results['range_validation'] = {}
            for metric, (min_val, max_val) in expected_ranges.items():
                if metric == 'predictions':
                    in_range = np.all((predictions >= min_val) & (predictions <= max_val))
                    results['range_validation'][metric] = in_range
        
        self.validation_results['prediction_validation'] = results
        return results
    
    def cross_validate(
        self,
        model_class: type,
        config: ModelConfig,
        data: Tuple[np.ndarray, np.ndarray],
        n_folds: int = 5
    ) -> Dict[str, Any]:
        """
        Perform k-fold cross-validation
        
        Args:
            model_class: Model class to instantiate
            config: Model configuration
            data: Tuple of (features, labels)
            n_folds: Number of folds
            
        Returns:
            Dict with cross-validation results
        """
        X, y = data
        kf = KFold(n_splits=n_folds, shuffle=True, random_state=42)
        
        fold_results = []
        
        for fold, (train_idx, val_idx) in enumerate(kf.split(X)):
            # Split data
            X_train, X_val = X[train_idx], X[val_idx]
            y_train, y_val = y[train_idx], y[val_idx]
            
            # Create and train model
            model = model_class(config)
            train_results = model.train_model((X_train, y_train), (X_val, y_val))
            
            # Evaluate on validation fold
            predictions = model.predict(X_val)
            y_pred = np.argmax(predictions, axis=1)
            
            fold_accuracy = accuracy_score(y_val, y_pred)
            
            fold_results.append({
                'fold': fold + 1,
                'train_accuracy': train_results.get('train_accuracy', 0),
                'val_accuracy': fold_accuracy,
                'n_train': len(train_idx),
                'n_val': len(val_idx)
            })
        
        # Calculate aggregate statistics
        val_accuracies = [r['val_accuracy'] for r in fold_results]
        
        results = {
            'n_folds': n_folds,
            'fold_results': fold_results,
            'mean_accuracy': np.mean(val_accuracies),
            'std_accuracy': np.std(val_accuracies),
            'min_accuracy': np.min(val_accuracies),
            'max_accuracy': np.max(val_accuracies),
            'accuracy_variance': np.var(val_accuracies)
        }
        
        self.validation_results['cross_validation'] = results
        return results
    
    def detect_overfitting(
        self,
        train_metrics: Dict[str, float],
        val_metrics: Dict[str, float],
        threshold: float = 0.1
    ) -> Dict[str, Any]:
        """
        Detect overfitting by comparing train and validation metrics
        
        Args:
            train_metrics: Training metrics
            val_metrics: Validation metrics
            threshold: Maximum allowed difference
            
        Returns:
            Dict with overfitting detection results
        """
        results = {
            'overfitting_detected': False,
            'metrics_comparison': {},
            'threshold': threshold
        }
        
        for metric in ['accuracy', 'loss']:
            if metric in train_metrics and metric in val_metrics:
                train_val = train_metrics[metric]
                val_val = val_metrics[metric]
                
                if metric == 'accuracy':
                    diff = train_val - val_val
                else:  # loss
                    diff = val_val - train_val
                
                results['metrics_comparison'][metric] = {
                    'train': train_val,
                    'validation': val_val,
                    'difference': diff,
                    'overfitting': diff > threshold
                }
                
                if diff > threshold:
                    results['overfitting_detected'] = True
        
        self.validation_results['overfitting_detection'] = results
        return results
    
    def validate_learning_curve(
        self,
        metrics_history: List[Dict[str, float]],
        min_improvement: float = 0.001
    ) -> Dict[str, Any]:
        """
        Validate learning curve shows improvement
        
        Args:
            metrics_history: List of metrics over epochs
            min_improvement: Minimum improvement threshold
            
        Returns:
            Dict with learning curve validation
        """
        if not metrics_history:
            return {'error': 'No metrics history provided'}
        
        # Extract accuracy history
        accuracies = [m.get('accuracy', m.get('val_accuracy', 0)) for m in metrics_history]
        
        # Calculate improvements
        improvements = []
        for i in range(1, len(accuracies)):
            improvements.append(accuracies[i] - accuracies[i-1])
        
        # Analyze learning curve
        results = {
            'initial_accuracy': accuracies[0],
            'final_accuracy': accuracies[-1],
            'total_improvement': accuracies[-1] - accuracies[0],
            'average_improvement': np.mean(improvements) if improvements else 0,
            'is_improving': accuracies[-1] > accuracies[0] + min_improvement,
            'plateaued': False,
            'epochs_analyzed': len(accuracies)
        }
        
        # Check for plateau (no improvement in last 25% of epochs)
        if len(accuracies) > 4:
            last_quarter = len(accuracies) // 4
            recent_improvements = improvements[-last_quarter:]
            if recent_improvements and max(recent_improvements) < min_improvement:
                results['plateaued'] = True
        
        self.validation_results['learning_curve'] = results
        return results
    
    def generate_validation_report(self) -> Dict[str, Any]:
        """Generate comprehensive validation report"""
        report = {
            'timestamp': str(np.datetime64('now')),
            'validation_results': self.validation_results,
            'summary': {
                'total_validations': len(self.validation_results),
                'passed_validations': 0,
                'failed_validations': 0
            }
        }
        
        # Count passed/failed validations
        for val_type, results in self.validation_results.items():
            if val_type == 'accuracy_validation' and results.get('meets_threshold'):
                report['summary']['passed_validations'] += 1
            elif val_type == 'prediction_validation' and results.get('valid_probabilities'):
                report['summary']['passed_validations'] += 1
            elif val_type == 'overfitting_detection' and not results.get('overfitting_detected'):
                report['summary']['passed_validations'] += 1
            elif val_type == 'learning_curve' and results.get('is_improving'):
                report['summary']['passed_validations'] += 1
            else:
                report['summary']['failed_validations'] += 1
        
        return report


class TestMLValidationFramework:
    """Test cases for ML validation framework"""
    
    @pytest.fixture
    def mock_config(self):
        """Create mock model configuration"""
        return ModelConfig(
            name='MockModel',
            model_type=ModelType.CUSTOM,
            input_shape=(10,),
            output_dim=2,
            hidden_dims=[64, 32],
            feature_dim=32
        )
    
    @pytest.fixture
    def mock_data(self):
        """Create mock training and test data"""
        np.random.seed(42)
        n_samples = 1000
        
        # Generate synthetic data
        X = np.random.randn(n_samples, 10)
        y = (X[:, 0] + X[:, 1] > 0).astype(int)
        
        # Add some noise
        noise_idx = np.random.choice(n_samples, size=50, replace=False)
        y[noise_idx] = 1 - y[noise_idx]
        
        return X, y
    
    @pytest.fixture
    def validation_framework(self):
        """Create validation framework instance"""
        return MLValidationFramework()
    
    def test_model_accuracy_validation(self, mock_config, mock_data, validation_framework):
        """Test model accuracy validation"""
        X, y = mock_data
        model = MockModel(mock_config)
        model.train_model((X[:800], y[:800]), (X[800:], y[800:]))
        
        # Validate accuracy
        results = validation_framework.validate_model_accuracy(
            model, (X[800:], y[800:]), threshold=0.85
        )
        
        assert 'accuracy' in results
        assert 'precision' in results
        assert 'recall' in results
        assert 'f1_score' in results
        assert 'meets_threshold' in results
        assert isinstance(results['accuracy'], float)
        assert 0 <= results['accuracy'] <= 1
    
    def test_prediction_validation(self, mock_config, mock_data, validation_framework):
        """Test prediction validation"""
        X, y = mock_data
        model = MockModel(mock_config)
        model.train_model((X[:800], y[:800]))
        
        # Validate predictions
        results = validation_framework.validate_predictions(
            model, X[800:], expected_ranges={'predictions': (0, 1)}
        )
        
        assert results['prediction_shape'] == (200, 2)
        assert not results['contains_nan']
        assert not results['contains_inf']
        assert results['valid_probabilities']
        assert 'probability_sum_stats' in results
    
    def test_cross_validation(self, mock_config, mock_data, validation_framework):
        """Test k-fold cross-validation"""
        X, y = mock_data
        
        # Perform cross-validation
        results = validation_framework.cross_validate(
            MockModel, mock_config, (X, y), n_folds=5
        )
        
        assert results['n_folds'] == 5
        assert len(results['fold_results']) == 5
        assert 'mean_accuracy' in results
        assert 'std_accuracy' in results
        assert results['mean_accuracy'] > 0
        assert results['std_accuracy'] >= 0
    
    def test_overfitting_detection(self, validation_framework):
        """Test overfitting detection"""
        # Case 1: No overfitting
        train_metrics = {'accuracy': 0.92, 'loss': 0.15}
        val_metrics = {'accuracy': 0.89, 'loss': 0.18}
        
        results = validation_framework.detect_overfitting(
            train_metrics, val_metrics, threshold=0.1
        )
        
        assert not results['overfitting_detected']
        assert results['metrics_comparison']['accuracy']['difference'] < 0.1
        
        # Case 2: Overfitting detected
        train_metrics = {'accuracy': 0.98, 'loss': 0.05}
        val_metrics = {'accuracy': 0.75, 'loss': 0.45}
        
        results = validation_framework.detect_overfitting(
            train_metrics, val_metrics, threshold=0.1
        )
        
        assert results['overfitting_detected']
        assert results['metrics_comparison']['accuracy']['overfitting']
    
    def test_learning_curve_validation(self, validation_framework):
        """Test learning curve validation"""
        # Case 1: Improving model
        metrics_history = [
            {'accuracy': 0.60},
            {'accuracy': 0.70},
            {'accuracy': 0.80},
            {'accuracy': 0.85},
            {'accuracy': 0.88}
        ]
        
        results = validation_framework.validate_learning_curve(
            metrics_history, min_improvement=0.01
        )
        
        assert results['is_improving']
        assert not results['plateaued']
        assert results['total_improvement'] > 0.2
        
        # Case 2: Plateaued model
        metrics_history = [
            {'accuracy': 0.80},
            {'accuracy': 0.85},
            {'accuracy': 0.86},
            {'accuracy': 0.86},
            {'accuracy': 0.86}
        ]
        
        results = validation_framework.validate_learning_curve(
            metrics_history, min_improvement=0.01
        )
        
        assert results['plateaued']
    
    def test_validation_report_generation(self, mock_config, mock_data, validation_framework):
        """Test comprehensive validation report generation"""
        X, y = mock_data
        model = MockModel(mock_config)
        model.train_model((X[:800], y[:800]))
        
        # Run various validations
        validation_framework.validate_model_accuracy(model, (X[800:], y[800:]))
        validation_framework.validate_predictions(model, X[800:])
        validation_framework.detect_overfitting(
            {'accuracy': 0.92, 'loss': 0.15},
            {'accuracy': 0.89, 'loss': 0.18}
        )
        
        # Generate report
        report = validation_framework.generate_validation_report()
        
        assert 'timestamp' in report
        assert 'validation_results' in report
        assert 'summary' in report
        assert report['summary']['total_validations'] >= 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])