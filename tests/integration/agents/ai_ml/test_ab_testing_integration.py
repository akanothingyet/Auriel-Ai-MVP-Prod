"""
Integration Tests for A/B Testing and Improvement Tracking
==========================================================

Tests for A/B testing framework and improvement tracking integration.
"""

import pytest
import numpy as np
import torch
from pathlib import Path
import tempfile
import shutil
from datetime import datetime, timedelta
import time

from backend.agents.ai_ml.learning import (
    ABTestingFramework,
    ImprovementTracker,
    PerformanceMonitor,
    ModelVersionManager
)
from backend.agents.ai_ml import PatternRecognizer, EngagementPredictor
from backend.agents.ai_ml.config import ModelConfig


class TestABTestingIntegration:
    """Test A/B testing framework integration."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def ab_framework(self, temp_dir):
        """Initialize A/B testing framework."""
        return ABTestingFramework(config_path=temp_dir / "ab_config.json")
    
    @pytest.fixture
    def improvement_tracker(self, temp_dir):
        """Initialize improvement tracker."""
        return ImprovementTracker(storage_path=temp_dir / "improvements")
    
    @pytest.fixture
    def test_models(self):
        """Create test models for A/B testing."""
        # Model A - baseline
        model_a = PatternRecognizer(
            config=ModelConfig(
                name="pattern_recognizer_a",
                description="Baseline model"
            )
        )
        
        # Model B - improved version
        model_b = PatternRecognizer(
            config=ModelConfig(
                name="pattern_recognizer_b",
                description="Improved model",
                hidden_dims=[512, 256, 128, 64]  # Different architecture
            )
        )
        
        return {
            'model_a': model_a,
            'model_b': model_b
        }
    
    def test_ab_test_creation_and_routing(self, ab_framework, test_models):
        """Test A/B test creation and traffic routing."""
        # Register models
        ab_framework.register_model('model_a', test_models['model_a'])
        ab_framework.register_model('model_b', test_models['model_b'])
        
        # Create A/B test
        test_id = ab_framework.create_test(
            test_name="Pattern Recognition Improvement Test",
            model_a_name='model_a',
            model_b_name='model_b',
            metrics=['accuracy', 'latency', 'engagement'],
            traffic_split=0.5,
            metadata={'test_type': 'architecture_change'}
        )
        
        assert test_id is not None
        
        # Start test
        success = ab_framework.start_test(test_id)
        assert success
        
        # Test traffic routing
        variant_counts = {'variant_a': 0, 'variant_b': 0}
        
        for i in range(1000):
            variant = ab_framework.route_request(test_id, f"request_{i}")
            variant_counts[variant] += 1
        
        # Check roughly 50/50 split (with some tolerance)
        assert 400 < variant_counts['variant_a'] < 600
        assert 400 < variant_counts['variant_b'] < 600
    
    def test_ab_test_result_recording(self, ab_framework, test_models):
        """Test recording and analyzing A/B test results."""
        # Setup test
        ab_framework.register_model('model_a', test_models['model_a'])
        ab_framework.register_model('model_b', test_models['model_b'])
        
        test_id = ab_framework.create_test(
            test_name="Performance Test",
            model_a_name='model_a',
            model_b_name='model_b',
            metrics=['accuracy', 'latency'],
            traffic_split=0.5
        )
        
        ab_framework.start_test(test_id)
        
        # Simulate results - Model B performs better
        np.random.seed(42)
        
        for i in range(200):
            request_id = f"request_{i}"
            variant = ab_framework.route_request(test_id, request_id)
            
            # Simulate metrics (Model B has higher accuracy, lower latency)
            if variant == 'variant_a':
                accuracy = np.random.normal(0.75, 0.1)
                latency = np.random.normal(50, 10)
            else:
                accuracy = np.random.normal(0.85, 0.08)  # Better accuracy
                latency = np.random.normal(40, 8)        # Lower latency
            
            ab_framework.record_result(
                test_id=test_id,
                variant=variant,
                metric_values={
                    'accuracy': max(0, min(1, accuracy)),
                    'latency': max(0, latency)
                }
            )
        
        # Analyze results
        analysis = ab_framework.analyze_test(test_id)
        
        assert 'metrics' in analysis
        assert 'accuracy' in analysis['metrics']
        assert 'latency' in analysis['metrics']
        
        # Check that Model B is identified as winner
        accuracy_analysis = analysis['metrics']['accuracy']
        assert accuracy_analysis['variant_b']['mean'] > accuracy_analysis['variant_a']['mean']
        assert accuracy_analysis['winner'] == 'variant_b'
        
        # Check recommendation
        assert analysis['recommendation']['action'] in ['deploy_variant_b', 'continue_testing']
    
    def test_improvement_tracking_workflow(self, improvement_tracker):
        """Test improvement tracking over multiple versions."""
        model_name = "test_model"
        
        # Record baseline
        improvement_tracker.record_improvement(
            model_name=model_name,
            version="1.0.0",
            metrics={
                'accuracy': 0.70,
                'precision': 0.68,
                'recall': 0.72,
                'f1_score': 0.70
            },
            training_info={
                'epochs': 10,
                'batch_size': 32
            }
        )
        
        # Simulate improvements over versions
        versions = [
            ("1.1.0", {'accuracy': 0.75, 'precision': 0.73, 'recall': 0.77, 'f1_score': 0.75}),
            ("1.2.0", {'accuracy': 0.78, 'precision': 0.76, 'recall': 0.80, 'f1_score': 0.78}),
            ("2.0.0", {'accuracy': 0.85, 'precision': 0.84, 'recall': 0.86, 'f1_score': 0.85})
        ]
        
        for version, metrics in versions:
            time.sleep(0.1)  # Small delay to ensure different timestamps
            improvement_tracker.record_improvement(
                model_name=model_name,
                version=version,
                metrics=metrics,
                training_info={'epochs': 20, 'batch_size': 64}
            )
        
        # Get improvement summary
        summary = improvement_tracker.get_improvement_summary(model_name)
        
        assert summary['total_versions'] == 4
        assert summary['metrics']['accuracy']['total_improvement'] > 20  # >20% improvement
        assert summary['metrics']['accuracy']['trend'] == 'improving'
        
        # Check milestones
        assert len(summary['milestones']) > 0
        milestone_types = [m['type'] for m in summary['milestones']]
        assert 'medium_improvement' in milestone_types or 'large_improvement' in milestone_types
    
    def test_improvement_velocity_analysis(self, improvement_tracker):
        """Test improvement velocity calculations."""
        model_name = "velocity_test_model"
        
        # Simulate rapid improvements
        base_accuracy = 0.60
        for i in range(10):
            improvement_tracker.record_improvement(
                model_name=model_name,
                version=f"1.{i}.0",
                metrics={
                    'accuracy': base_accuracy + (i * 0.03),  # 3% improvement per version
                    'loss': 1.0 - (base_accuracy + (i * 0.03))
                }
            )
            time.sleep(0.05)
        
        # Calculate velocity
        velocity = improvement_tracker.get_improvement_velocity(
            model_name=model_name,
            metric='accuracy',
            window_days=1  # 1 day window
        )
        
        assert velocity['current_velocity'] > 0  # Positive velocity (improving)
        assert velocity['velocity_trend'] == 'accelerating' or velocity['velocity_trend'] == 'decelerating'
    
    def test_model_comparison(self, improvement_tracker):
        """Test comparing multiple models."""
        # Create data for three models
        models = ['model_a', 'model_b', 'model_c']
        
        for i, model in enumerate(models):
            base_accuracy = 0.60 + (i * 0.10)  # Different starting points
            
            for v in range(3):
                improvement_tracker.record_improvement(
                    model_name=model,
                    version=f"1.{v}.0",
                    metrics={
                        'accuracy': base_accuracy + (v * 0.05),
                        'f1_score': base_accuracy + (v * 0.04)
                    }
                )
        
        # Compare models
        comparison = improvement_tracker.compare_models(
            model_names=models,
            metric='accuracy'
        )
        
        assert len(comparison['models']) == 3
        assert 'rankings' in comparison
        assert comparison['rankings']['by_current_value'][0] == 'model_c'  # Highest accuracy
    
    def test_future_performance_prediction(self, improvement_tracker):
        """Test predicting future performance."""
        model_name = "prediction_test_model"
        
        # Create historical data with clear trend
        for i in range(20):
            improvement_tracker.record_improvement(
                model_name=model_name,
                version=f"1.{i}.0",
                metrics={
                    'accuracy': 0.60 + (i * 0.01),  # Linear improvement
                    'loss': 0.40 - (i * 0.01)
                }
            )
            time.sleep(0.01)
        
        # Predict future performance
        prediction = improvement_tracker.predict_future_performance(
            model_name=model_name,
            metric='accuracy',
            days_ahead=30
        )
        
        assert 'predicted_value' in prediction
        assert prediction['predicted_value'] > prediction['current_value']
        assert prediction['confidence'] > 0.5  # Should have decent confidence for linear trend
        assert prediction['expected_improvement'] > 0
    
    def test_integrated_ab_testing_with_monitoring(self, ab_framework, temp_dir):
        """Test A/B testing integrated with performance monitoring."""
        # Create performance monitor
        monitor = PerformanceMonitor(config_path=temp_dir / "monitor_config.json")
        
        # Create and register models
        model_a = EngagementPredictor()
        model_b = EngagementPredictor()
        
        ab_framework.register_model('engagement_a', model_a)
        ab_framework.register_model('engagement_b', model_b)
        
        # Create test
        test_id = ab_framework.create_test(
            test_name="Engagement Prediction Test",
            model_a_name='engagement_a',
            model_b_name='engagement_b',
            metrics=['prediction_accuracy', 'latency_ms']
        )
        
        ab_framework.start_test(test_id)
        
        # Simulate production traffic
        for i in range(100):
            request_id = f"video_{i}"
            variant = ab_framework.route_request(test_id, request_id)
            
            # Record in performance monitor
            model_name = f"{test_id}_{variant}"
            
            # Simulate prediction
            prediction = np.random.rand()
            actual = np.random.rand()
            latency = np.random.uniform(20, 80)
            
            monitor.record_prediction(
                model_name=model_name,
                prediction=prediction,
                actual=actual,
                latency_ms=latency
            )
            
            # Record in A/B test
            ab_framework.record_result(
                test_id=test_id,
                variant=variant,
                metric_values={
                    'prediction_accuracy': 1.0 - abs(prediction - actual),
                    'latency_ms': latency,
                    'prediction': prediction,
                    'actual': actual
                }
            )
        
        # Get combined analysis
        ab_analysis = ab_framework.analyze_test(test_id)
        
        # Get performance metrics
        metrics_a = monitor.get_model_metrics(f"{test_id}_variant_a")
        metrics_b = monitor.get_model_metrics(f"{test_id}_variant_b")
        
        assert metrics_a['total_predictions'] > 0
        assert metrics_b['total_predictions'] > 0
        assert 'avg_latency_ms' in metrics_a
        assert 'avg_latency_ms' in metrics_b
    
    def test_model_versioning_with_ab_testing(self, ab_framework, temp_dir):
        """Test model versioning integrated with A/B testing."""
        version_manager = ModelVersionManager(base_path=temp_dir / "models")
        
        # Create base model
        model = PatternRecognizer()
        model_name = "pattern_model"
        
        # Initialize versioning
        v1_info = version_manager.initialize_model(model_name, model)
        
        # Create improved version
        improved_model = PatternRecognizer(
            config=ModelConfig(
                name="pattern_model_v2",
                hidden_dims=[512, 256, 128, 64]
            )
        )
        
        v2_info = version_manager.create_version(
            model_name,
            improved_model,
            metadata={'changes': 'Deeper architecture'}
        )
        
        # Register versions for A/B testing
        ab_framework.register_model(f"{model_name}_v1", model)
        ab_framework.register_model(f"{model_name}_v2", improved_model)
        
        # Create A/B test between versions
        test_id = ab_framework.create_test(
            test_name="Version Comparison Test",
            model_a_name=f"{model_name}_v1",
            model_b_name=f"{model_name}_v2",
            metrics=['accuracy', 'latency'],
            metadata={
                'version_a': v1_info['version'],
                'version_b': v2_info['version']
            }
        )
        
        # Run test
        ab_framework.start_test(test_id)
        
        # Simulate results
        for i in range(50):
            request_id = f"request_{i}"
            variant = ab_framework.route_request(test_id, request_id)
            
            # V2 performs better
            if variant == 'variant_a':
                accuracy = np.random.normal(0.75, 0.1)
            else:
                accuracy = np.random.normal(0.82, 0.08)
            
            ab_framework.record_result(
                test_id=test_id,
                variant=variant,
                metric_values={'accuracy': accuracy}
            )
        
        # Analyze and decide on deployment
        analysis = ab_framework.analyze_test(test_id)
        
        if analysis['recommendation']['action'] == 'deploy_variant_b':
            # Deploy winning version
            version_manager.deploy_version(model_name, v2_info['version'])
            
            assert version_manager.active_versions[model_name] == v2_info['version']
    
    def test_improvement_insights_generation(self, improvement_tracker):
        """Test generating actionable insights from improvements."""
        model_name = "insights_test_model"
        
        # Create varied improvement history
        metrics_history = [
            {'accuracy': 0.65, 'precision': 0.63, 'recall': 0.67},
            {'accuracy': 0.70, 'precision': 0.69, 'recall': 0.71},
            {'accuracy': 0.72, 'precision': 0.71, 'recall': 0.73},
            {'accuracy': 0.71, 'precision': 0.70, 'recall': 0.72},  # Slight degradation
            {'accuracy': 0.75, 'precision': 0.74, 'recall': 0.76},
            {'accuracy': 0.80, 'precision': 0.79, 'recall': 0.81},  # Big jump
        ]
        
        for i, metrics in enumerate(metrics_history):
            improvement_tracker.record_improvement(
                model_name=model_name,
                version=f"1.{i}.0",
                metrics=metrics
            )
            time.sleep(0.05)
        
        # Get insights
        insights = improvement_tracker.get_improvement_insights(model_name)
        
        assert 'insights' in insights
        assert len(insights['insights']) > 0
        
        # Check for specific insight types
        insight_types = [i['type'] for i in insights['insights']]
        assert 'positive' in insight_types  # Should detect improvement
        
        # Verify insight messages are meaningful
        for insight in insights['insights']:
            assert 'message' in insight
            assert len(insight['message']) > 10  # Not empty