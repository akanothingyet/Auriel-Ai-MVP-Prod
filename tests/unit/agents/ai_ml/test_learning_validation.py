"""
Learning Validation and Improvement Measurement System
Tests for continuous learning, improvement tracking, and learning rate optimization
"""

import pytest
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
from pathlib import Path
import tempfile
from collections import deque
import matplotlib.pyplot as plt
from unittest.mock import Mock, patch

from backend.agents.ai_ml.core.base_model import BaseModel
from backend.agents.ai_ml.config.model_config import ModelConfig, ModelType
from backend.agents.ai_ml.learning.continuous_learner import ContinuousLearner
from backend.agents.ai_ml.learning.improvement_tracker import ImprovementTracker


@dataclass
class LearningMetrics:
    """Metrics for tracking learning progress"""
    epoch: int
    timestamp: datetime
    train_loss: float
    val_loss: float
    train_accuracy: float
    val_accuracy: float
    learning_rate: float
    gradient_norm: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'epoch': self.epoch,
            'timestamp': self.timestamp.isoformat(),
            'train_loss': self.train_loss,
            'val_loss': self.val_loss,
            'train_accuracy': self.train_accuracy,
            'val_accuracy': self.val_accuracy,
            'learning_rate': self.learning_rate,
            'gradient_norm': self.gradient_norm
        }


class LearningValidator:
    """Validate and measure learning improvements"""
    
    def __init__(self):
        self.metrics_history = []
        self.improvement_thresholds = {
            'minimal': 0.001,
            'significant': 0.01,
            'substantial': 0.05
        }
        self.validation_results = {}
    
    def measure_improvement(
        self,
        baseline_metrics: LearningMetrics,
        current_metrics: LearningMetrics
    ) -> Dict[str, Any]:
        """
        Measure improvement between baseline and current metrics
        
        Args:
            baseline_metrics: Baseline learning metrics
            current_metrics: Current learning metrics
            
        Returns:
            Dict with improvement analysis
        """
        improvements = {
            'accuracy_improvement': current_metrics.val_accuracy - baseline_metrics.val_accuracy,
            'loss_improvement': baseline_metrics.val_loss - current_metrics.val_loss,
            'train_accuracy_improvement': current_metrics.train_accuracy - baseline_metrics.train_accuracy,
            'train_loss_improvement': baseline_metrics.train_loss - current_metrics.train_loss
        }
        
        # Classify improvement level
        improvement_level = 'none'
        val_acc_improvement = improvements['accuracy_improvement']
        
        if val_acc_improvement >= self.improvement_thresholds['substantial']:
            improvement_level = 'substantial'
        elif val_acc_improvement >= self.improvement_thresholds['significant']:
            improvement_level = 'significant'
        elif val_acc_improvement >= self.improvement_thresholds['minimal']:
            improvement_level = 'minimal'
        
        # Calculate relative improvements
        relative_improvements = {}
        if baseline_metrics.val_accuracy > 0:
            relative_improvements['accuracy'] = (
                val_acc_improvement / baseline_metrics.val_accuracy * 100
            )
        if baseline_metrics.val_loss > 0:
            relative_improvements['loss'] = (
                improvements['loss_improvement'] / baseline_metrics.val_loss * 100
            )
        
        results = {
            'absolute_improvements': improvements,
            'relative_improvements': relative_improvements,
            'improvement_level': improvement_level,
            'time_elapsed': (current_metrics.timestamp - baseline_metrics.timestamp).total_seconds(),
            'epochs_elapsed': current_metrics.epoch - baseline_metrics.epoch
        }
        
        self.validation_results['improvement_measurement'] = results
        return results
    
    def test_learning_rate_optimization(
        self,
        model_class: type,
        config: ModelConfig,
        train_data: Tuple[np.ndarray, np.ndarray],
        val_data: Tuple[np.ndarray, np.ndarray],
        learning_rates: List[float] = [0.0001, 0.001, 0.01, 0.1]
    ) -> Dict[str, Any]:
        """
        Test different learning rates to find optimal
        
        Args:
            model_class: Model class to test
            config: Base model configuration
            train_data: Training data
            val_data: Validation data
            learning_rates: Learning rates to test
            
        Returns:
            Dict with learning rate optimization results
        """
        lr_results = {}
        best_lr = None
        best_val_accuracy = 0
        
        X_train, y_train = train_data
        X_val, y_val = val_data
        
        for lr in learning_rates:
            # Update config with new learning rate
            test_config = ModelConfig(**config.__dict__)
            test_config.learning_rate = lr
            
            # Train model with this learning rate
            model = model_class(test_config)
            metrics_history = []
            
            try:
                for epoch in range(10):  # Quick test with 10 epochs
                    train_metrics = model.train_model((X_train, y_train), (X_val, y_val))
                    
                    metrics = LearningMetrics(
                        epoch=epoch,
                        timestamp=datetime.now(),
                        train_loss=train_metrics.get('train_loss', 0),
                        val_loss=train_metrics.get('val_loss', 0),
                        train_accuracy=train_metrics.get('train_accuracy', 0),
                        val_accuracy=train_metrics.get('val_accuracy', 0),
                        learning_rate=lr,
                        gradient_norm=train_metrics.get('gradient_norm', 0)
                    )
                    metrics_history.append(metrics)
                
                # Analyze results for this learning rate
                final_metrics = metrics_history[-1]
                convergence_speed = self._calculate_convergence_speed(metrics_history)
                stability = self._calculate_stability(metrics_history)
                
                lr_results[lr] = {
                    'final_val_accuracy': final_metrics.val_accuracy,
                    'final_val_loss': final_metrics.val_loss,
                    'convergence_speed': convergence_speed,
                    'stability_score': stability,
                    'diverged': final_metrics.val_loss > metrics_history[0].val_loss * 2,
                    'metrics_history': [m.to_dict() for m in metrics_history]
                }
                
                if final_metrics.val_accuracy > best_val_accuracy:
                    best_val_accuracy = final_metrics.val_accuracy
                    best_lr = lr
                    
            except Exception as e:
                lr_results[lr] = {
                    'error': str(e),
                    'diverged': True
                }
        
        results = {
            'learning_rate_results': lr_results,
            'optimal_learning_rate': best_lr,
            'best_val_accuracy': best_val_accuracy,
            'recommendations': self._generate_lr_recommendations(lr_results)
        }
        
        self.validation_results['learning_rate_optimization'] = results
        return results
    
    def detect_overfitting(
        self,
        metrics_history: List[LearningMetrics],
        patience: int = 5
    ) -> Dict[str, Any]:
        """
        Detect overfitting in learning history
        
        Args:
            metrics_history: History of learning metrics
            patience: Number of epochs to check for overfitting
            
        Returns:
            Dict with overfitting analysis
        """
        if len(metrics_history) < patience:
            return {'error': 'Insufficient history for overfitting detection'}
        
        overfitting_detected = False
        overfitting_epoch = None
        max_gap = 0
        
        for i in range(patience, len(metrics_history)):
            # Check recent epochs
            recent_metrics = metrics_history[i-patience:i]
            
            # Calculate average gap between train and val accuracy
            gaps = [m.train_accuracy - m.val_accuracy for m in recent_metrics]
            avg_gap = np.mean(gaps)
            
            # Check if validation accuracy is decreasing while train accuracy increases
            val_accuracies = [m.val_accuracy for m in recent_metrics]
            train_accuracies = [m.train_accuracy for m in recent_metrics]
            
            val_trend = np.polyfit(range(len(val_accuracies)), val_accuracies, 1)[0]
            train_trend = np.polyfit(range(len(train_accuracies)), train_accuracies, 1)[0]
            
            if avg_gap > 0.1 and val_trend < 0 and train_trend > 0:
                overfitting_detected = True
                overfitting_epoch = i - patience
                max_gap = max(max_gap, avg_gap)
        
        # Additional overfitting indicators
        final_metrics = metrics_history[-1]
        initial_metrics = metrics_history[0]
        
        generalization_gap = final_metrics.train_accuracy - final_metrics.val_accuracy
        early_stopping_recommended = False
        
        # Find best validation accuracy
        best_val_accuracy = max(m.val_accuracy for m in metrics_history)
        best_epoch = next(i for i, m in enumerate(metrics_history) if m.val_accuracy == best_val_accuracy)
        
        if best_epoch < len(metrics_history) - patience:
            early_stopping_recommended = True
        
        results = {
            'overfitting_detected': overfitting_detected,
            'overfitting_epoch': overfitting_epoch,
            'generalization_gap': generalization_gap,
            'max_gap_observed': max_gap,
            'early_stopping_recommended': early_stopping_recommended,
            'best_epoch': best_epoch,
            'best_val_accuracy': best_val_accuracy,
            'current_val_accuracy': final_metrics.val_accuracy,
            'performance_degradation': best_val_accuracy - final_metrics.val_accuracy
        }
        
        self.validation_results['overfitting_detection'] = results
        return results
    
    def test_generalization(
        self,
        model: BaseModel,
        test_datasets: Dict[str, Tuple[np.ndarray, np.ndarray]]
    ) -> Dict[str, Any]:
        """
        Test model generalization on multiple test sets
        
        Args:
            model: Trained model to test
            test_datasets: Dict of dataset name to (X, y) tuples
            
        Returns:
            Dict with generalization test results
        """
        generalization_results = {}
        accuracies = []
        
        for dataset_name, (X_test, y_test) in test_datasets.items():
            # Evaluate on test set
            eval_results = model.evaluate((X_test, y_test))
            
            generalization_results[dataset_name] = {
                'accuracy': eval_results.get('test_accuracy', 0),
                'loss': eval_results.get('test_loss', 0),
                'precision': eval_results.get('test_precision', 0),
                'recall': eval_results.get('test_recall', 0),
                'f1_score': eval_results.get('test_f1', 0),
                'n_samples': len(X_test)
            }
            
            accuracies.append(eval_results.get('test_accuracy', 0))
        
        # Calculate generalization metrics
        avg_accuracy = np.mean(accuracies)
        std_accuracy = np.std(accuracies)
        min_accuracy = np.min(accuracies)
        max_accuracy = np.max(accuracies)
        
        # Coefficient of variation (lower is better)
        cv = std_accuracy / avg_accuracy if avg_accuracy > 0 else float('inf')
        
        results = {
            'dataset_results': generalization_results,
            'average_accuracy': avg_accuracy,
            'std_accuracy': std_accuracy,
            'min_accuracy': min_accuracy,
            'max_accuracy': max_accuracy,
            'accuracy_range': max_accuracy - min_accuracy,
            'coefficient_of_variation': cv,
            'generalization_score': 1 - cv,  # Higher is better
            'consistent_performance': cv < 0.1  # CV < 10% indicates good consistency
        }
        
        self.validation_results['generalization_testing'] = results
        return results
    
    def test_transfer_learning(
        self,
        base_model: BaseModel,
        target_data: Tuple[np.ndarray, np.ndarray],
        fine_tune_epochs: int = 10
    ) -> Dict[str, Any]:
        """
        Test transfer learning capabilities
        
        Args:
            base_model: Pre-trained base model
            target_data: Target domain data
            fine_tune_epochs: Number of fine-tuning epochs
            
        Returns:
            Dict with transfer learning results
        """
        X_target, y_target = target_data
        
        # Split target data
        split_idx = int(0.8 * len(X_target))
        X_train = X_target[:split_idx]
        y_train = y_target[:split_idx]
        X_val = X_target[split_idx:]
        y_val = y_target[split_idx:]
        
        # Baseline: evaluate without fine-tuning
        baseline_results = base_model.evaluate((X_val, y_val))
        baseline_accuracy = baseline_results.get('test_accuracy', 0)
        
        # Fine-tune on target domain
        fine_tune_history = []
        for epoch in range(fine_tune_epochs):
            metrics = base_model.train_model((X_train, y_train), (X_val, y_val))
            fine_tune_history.append(metrics)
        
        # Evaluate after fine-tuning
        final_results = base_model.evaluate((X_val, y_val))
        final_accuracy = final_results.get('test_accuracy', 0)
        
        # Calculate transfer learning effectiveness
        improvement = final_accuracy - baseline_accuracy
        relative_improvement = (improvement / baseline_accuracy * 100) if baseline_accuracy > 0 else 0
        
        # Analyze adaptation speed
        adaptation_speed = self._calculate_adaptation_speed(fine_tune_history)
        
        results = {
            'baseline_accuracy': baseline_accuracy,
            'final_accuracy': final_accuracy,
            'absolute_improvement': improvement,
            'relative_improvement': relative_improvement,
            'adaptation_speed': adaptation_speed,
            'fine_tune_epochs': fine_tune_epochs,
            'transfer_successful': improvement > 0.05,
            'fine_tune_history': fine_tune_history
        }
        
        self.validation_results['transfer_learning'] = results
        return results
    
    def validate_continuous_learning(
        self,
        learner: ContinuousLearner,
        data_stream: List[Tuple[np.ndarray, np.ndarray]],
        evaluation_interval: int = 5
    ) -> Dict[str, Any]:
        """
        Validate continuous learning capabilities
        
        Args:
            learner: Continuous learner instance
            data_stream: Stream of data batches
            evaluation_interval: Interval for evaluation
            
        Returns:
            Dict with continuous learning validation
        """
        performance_history = []
        catastrophic_forgetting_detected = False
        
        # Keep test sets from each batch for forgetting detection
        test_sets = []
        
        for i, (X_batch, y_batch) in enumerate(data_stream):
            # Split batch for training and testing
            split_idx = int(0.8 * len(X_batch))
            X_train = X_batch[:split_idx]
            y_train = y_batch[:split_idx]
            X_test = X_batch[split_idx:]
            y_test = y_batch[split_idx:]
            
            test_sets.append((X_test, y_test))
            
            # Learn from batch
            learner.learn_from_batch((X_train, y_train))
            
            # Evaluate at intervals
            if (i + 1) % evaluation_interval == 0:
                batch_performance = {
                    'batch': i + 1,
                    'current_batch_accuracy': learner.evaluate((X_test, y_test))['accuracy']
                }
                
                # Test on previous batches (catastrophic forgetting check)
                if len(test_sets) > 1:
                    previous_accuracies = []
                    for j, (X_prev, y_prev) in enumerate(test_sets[:-1]):
                        acc = learner.evaluate((X_prev, y_prev))['accuracy']
                        previous_accuracies.append(acc)
                    
                    batch_performance['avg_previous_accuracy'] = np.mean(previous_accuracies)
                    batch_performance['min_previous_accuracy'] = np.min(previous_accuracies)
                    
                    # Check for catastrophic forgetting
                    if batch_performance['min_previous_accuracy'] < 0.5:
                        catastrophic_forgetting_detected = True
                
                performance_history.append(batch_performance)
        
        # Analyze continuous learning performance
        final_performance = performance_history[-1] if performance_history else {}
        
        results = {
            'total_batches': len(data_stream),
            'performance_history': performance_history,
            'catastrophic_forgetting_detected': catastrophic_forgetting_detected,
            'final_performance': final_performance,
            'learning_stability': self._calculate_learning_stability(performance_history),
            'continuous_improvement': self._check_continuous_improvement(performance_history)
        }
        
        self.validation_results['continuous_learning'] = results
        return results
    
    def generate_learning_report(self) -> Dict[str, Any]:
        """Generate comprehensive learning validation report"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'validation_results': self.validation_results,
            'summary': {
                'tests_performed': len(self.validation_results),
                'key_findings': [],
                'recommendations': []
            }
        }
        
        # Analyze results and generate findings
        if 'improvement_measurement' in self.validation_results:
            improvement = self.validation_results['improvement_measurement']
            report['summary']['key_findings'].append(
                f"Model showed {improvement['improvement_level']} improvement"
            )
        
        if 'learning_rate_optimization' in self.validation_results:
            lr_results = self.validation_results['learning_rate_optimization']
            report['summary']['key_findings'].append(
                f"Optimal learning rate: {lr_results['optimal_learning_rate']}"
            )
        
        if 'overfitting_detection' in self.validation_results:
            overfit = self.validation_results['overfitting_detection']
            if overfit['overfitting_detected']:
                report['summary']['recommendations'].append(
                    f"Implement early stopping at epoch {overfit['best_epoch']}"
                )
        
        if 'generalization_testing' in self.validation_results:
            gen = self.validation_results['generalization_testing']
            if not gen['consistent_performance']:
                report['summary']['recommendations'].append(
                    "Improve model generalization through data augmentation or regularization"
                )
        
        return report
    
    def _calculate_convergence_speed(self, metrics_history: List[LearningMetrics]) -> float:
        """Calculate how quickly the model converges"""
        if len(metrics_history) < 2:
            return 0
        
        # Find 90% of final accuracy
        final_accuracy = metrics_history[-1].val_accuracy
        target_accuracy = final_accuracy * 0.9
        
        # Find epoch where this was first achieved
        for i, metrics in enumerate(metrics_history):
            if metrics.val_accuracy >= target_accuracy:
                return 1.0 / (i + 1)  # Higher score for faster convergence
        
        return 0
    
    def _calculate_stability(self, metrics_history: List[LearningMetrics]) -> float:
        """Calculate training stability (lower variance is better)"""
        if len(metrics_history) < 3:
            return 1.0
        
        val_losses = [m.val_loss for m in metrics_history[2:]]  # Skip initial epochs
        stability = 1.0 / (1.0 + np.std(val_losses))
        return stability
    
    def _generate_lr_recommendations(self, lr_results: Dict[float, Any]) -> List[str]:
        """Generate learning rate recommendations"""
        recommendations = []
        
        # Find learning rates that diverged
        diverged_lrs = [lr for lr, result in lr_results.items() if result.get('diverged', False)]
        if diverged_lrs:
            recommendations.append(f"Avoid learning rates >= {min(diverged_lrs)}")
        
        # Check for optimal range
        valid_results = {lr: r for lr, r in lr_results.items() if not r.get('diverged', False)}
        if valid_results:
            best_lr = max(valid_results.keys(), key=lambda lr: valid_results[lr]['final_val_accuracy'])
            recommendations.append(f"Use learning rate around {best_lr} for best results")
        
        return recommendations
    
    def _calculate_adaptation_speed(self, fine_tune_history: List[Dict[str, float]]) -> float:
        """Calculate how quickly model adapts to new domain"""
        if not fine_tune_history:
            return 0
        
        # Check improvement in first few epochs
        initial_acc = fine_tune_history[0].get('val_accuracy', 0)
        if len(fine_tune_history) >= 3:
            third_epoch_acc = fine_tune_history[2].get('val_accuracy', 0)
            improvement = third_epoch_acc - initial_acc
            return improvement  # Higher is better
        
        return 0
    
    def _calculate_learning_stability(self, performance_history: List[Dict[str, Any]]) -> float:
        """Calculate stability of continuous learning"""
        if len(performance_history) < 2:
            return 1.0
        
        accuracies = [p['current_batch_accuracy'] for p in performance_history]
        return 1.0 / (1.0 + np.std(accuracies))
    
    def _check_continuous_improvement(self, performance_history: List[Dict[str, Any]]) -> bool:
        """Check if model continuously improves"""
        if len(performance_history) < 2:
            return True
        
        accuracies = [p['current_batch_accuracy'] for p in performance_history]
        # Fit linear trend
        trend = np.polyfit(range(len(accuracies)), accuracies, 1)[0]
        return trend > 0


class TestLearningValidation:
    """Test cases for learning validation"""
    
    @pytest.fixture
    def sample_metrics_history(self):
        """Create sample metrics history"""
        history = []
        base_time = datetime.now()
        
        # Simulate improving model
        for i in range(20):
            metrics = LearningMetrics(
                epoch=i,
                timestamp=base_time + timedelta(minutes=i*5),
                train_loss=0.5 * np.exp(-i/10) + 0.1,
                val_loss=0.6 * np.exp(-i/10) + 0.15,
                train_accuracy=0.6 + 0.3 * (1 - np.exp(-i/5)),
                val_accuracy=0.55 + 0.3 * (1 - np.exp(-i/5)),
                learning_rate=0.001,
                gradient_norm=1.0 / (i + 1)
            )
            history.append(metrics)
        
        return history
    
    @pytest.fixture
    def learning_validator(self):
        """Create learning validator instance"""
        return LearningValidator()
    
    def test_improvement_measurement(self, sample_metrics_history, learning_validator):
        """Test improvement measurement"""
        baseline = sample_metrics_history[0]
        current = sample_metrics_history[-1]
        
        results = learning_validator.measure_improvement(baseline, current)
        
        assert 'absolute_improvements' in results
        assert 'relative_improvements' in results
        assert 'improvement_level' in results
        assert results['absolute_improvements']['accuracy_improvement'] > 0
        assert results['improvement_level'] in ['none', 'minimal', 'significant', 'substantial']
    
    def test_overfitting_detection(self, learning_validator):
        """Test overfitting detection"""
        # Create overfitting scenario
        history = []
        for i in range(15):
            metrics = LearningMetrics(
                epoch=i,
                timestamp=datetime.now(),
                train_loss=0.1 * np.exp(-i/5),
                val_loss=0.2 if i < 5 else 0.2 + 0.1 * (i - 5),
                train_accuracy=0.6 + 0.4 * (1 - np.exp(-i/3)),
                val_accuracy=0.6 + 0.2 * (1 - np.exp(-i/3)) if i < 5 else 0.8 - 0.02 * (i - 5),
                learning_rate=0.001,
                gradient_norm=1.0
            )
            history.append(metrics)
        
        results = learning_validator.detect_overfitting(history)
        
        assert results['overfitting_detected'] is True
        assert results['early_stopping_recommended'] is True
        assert 'best_epoch' in results
        assert 'generalization_gap' in results
    
    def test_generalization(self, learning_validator):
        """Test generalization testing"""
        # Mock model
        model = Mock(spec=BaseModel)
        model.evaluate = Mock(side_effect=[
            {'test_accuracy': 0.85, 'test_loss': 0.3},
            {'test_accuracy': 0.82, 'test_loss': 0.35},
            {'test_accuracy': 0.88, 'test_loss': 0.28}
        ])
        
        # Test datasets
        test_datasets = {
            'test_set_1': (np.random.randn(100, 10), np.random.randint(0, 2, 100)),
            'test_set_2': (np.random.randn(100, 10), np.random.randint(0, 2, 100)),
            'test_set_3': (np.random.randn(100, 10), np.random.randint(0, 2, 100))
        }
        
        results = learning_validator.test_generalization(model, test_datasets)
        
        assert 'dataset_results' in results
        assert 'average_accuracy' in results
        assert 'generalization_score' in results
        assert 'consistent_performance' in results
        assert len(results['dataset_results']) == 3
    
    def test_learning_report_generation(self, sample_metrics_history, learning_validator):
        """Test learning report generation"""
        # Run some validations
        learning_validator.measure_improvement(
            sample_metrics_history[0], sample_metrics_history[-1]
        )
        learning_validator.detect_overfitting(sample_metrics_history)
        
        # Generate report
        report = learning_validator.generate_learning_report()
        
        assert 'timestamp' in report
        assert 'validation_results' in report
        assert 'summary' in report
        assert len(report['summary']['key_findings']) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])