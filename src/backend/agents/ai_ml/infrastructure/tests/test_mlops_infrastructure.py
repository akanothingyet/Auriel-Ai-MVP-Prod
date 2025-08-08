"""
Comprehensive Test Suite for MLOps Infrastructure
Tests all components: MLOps Manager, A/B Testing, Retraining Pipeline, Model Serving
"""

import asyncio
import pytest
import tempfile
import shutil
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import json
from unittest.mock import Mock, patch

# Import the MLOps components
import sys
sys.path.append(str(Path(__file__).parent.parent))

from mlops_manager import (
    MLOpsManager, ModelVersion, ExperimentTracker, ModelRegistry, PerformanceMonitor,
    get_mlops_manager, register_model_for_claude, track_model_performance_for_claude
)
from ab_testing_engine import (
    ABTestManager, ABTestConfig, TestObservation, StatisticalAnalyzer, TriggerCondition, TestStatus,
    get_ab_test_manager, create_model_ab_test_for_claude, record_model_performance_for_claude
)
from retraining_pipeline import (
    RetrainingPipeline, RetrainingConfig, RetrainingJob, TriggerType, RetrainingStatus,
    get_retraining_pipeline, setup_automated_retraining_for_claude
)
from model_serving_engine import (
    ModelServingEngine, ModelConfig, InferenceRequest, InferenceResult, ServingBackend,
    get_serving_engine, deploy_model_for_claude, infer_model_for_claude
)


class TestMLOpsManager:
    """Test suite for MLOps Manager."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for tests."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mlops_manager(self, temp_dir):
        """Create MLOps manager for testing."""
        return MLOpsManager(registry_path=temp_dir)
    
    @pytest.mark.asyncio
    async def test_experiment_tracker(self, mlops_manager):
        """Test experiment tracking functionality."""
        
        # Start experiment
        experiment_config = {
            'model_type': 'caption_generator',
            'learning_rate': 0.001,
            'batch_size': 32
        }
        
        experiment_id = await mlops_manager.experiment_tracker.start_experiment(experiment_config)
        assert experiment_id is not None
        assert experiment_id in mlops_manager.experiment_tracker.experiments
        
        # Log metrics
        await mlops_manager.experiment_tracker.log_metric(experiment_id, 'accuracy', 0.85)
        await mlops_manager.experiment_tracker.log_metric(experiment_id, 'loss', 0.25)
        
        # Check metrics are logged
        experiment = mlops_manager.experiment_tracker.experiments[experiment_id]
        assert 'accuracy' in experiment['metrics']
        assert 'loss' in experiment['metrics']
        assert experiment['metrics']['accuracy'][0]['value'] == 0.85
        
        # End experiment
        summary = await mlops_manager.experiment_tracker.end_experiment(experiment_id)
        assert summary['experiment_id'] == experiment_id
        assert summary['total_metrics'] == 2
    
    @pytest.mark.asyncio
    async def test_model_registry(self, mlops_manager):
        """Test model registry functionality."""
        
        # Register a model
        model_version = await mlops_manager.model_registry.register_model(
            model_id="test_model",
            model_path="./test_model.pkl",
            metrics={"accuracy": 0.85, "f1_score": 0.82}
        )
        
        assert model_version.model_id == "test_model"
        assert model_version.version == "v1.0"
        assert model_version.metrics["accuracy"] == 0.85
        
        # Get model versions
        versions = await mlops_manager.model_registry.get_model_versions("test_model")
        assert len(versions) == 1
        assert versions[0].version == "v1.0"
        
        # Register another version
        model_version_2 = await mlops_manager.model_registry.register_model(
            model_id="test_model",
            model_path="./test_model_v2.pkl",
            metrics={"accuracy": 0.88, "f1_score": 0.85}
        )
        
        assert model_version_2.version == "v2.0"
        
        # Get best model
        best_model = await mlops_manager.model_registry.get_best_model(
            "test_model", "accuracy", higher_is_better=True
        )
        assert best_model.version == "v2.0"
        assert best_model.metrics["accuracy"] == 0.88
        
        # Promote model
        promoted = await mlops_manager.model_registry.promote_model("test_model", "v2.0")
        assert promoted == True
        
        # Check active model
        active_model = await mlops_manager.model_registry.get_active_model("test_model")
        assert active_model.version == "v2.0"
        assert active_model.deployment_status == "active"
    
    @pytest.mark.asyncio
    async def test_performance_monitor(self, mlops_manager):
        """Test performance monitoring and drift detection."""
        
        monitor = mlops_manager.performance_monitor
        
        # Set baseline
        await monitor.set_baseline("test_model", {"accuracy": 0.85, "latency": 100})
        assert "test_model" in monitor.baseline_metrics
        
        # Record normal performance
        for i in range(20):
            await monitor.record_performance("test_model", {
                "accuracy": 0.85 + np.random.normal(0, 0.01),
                "latency": 100 + np.random.normal(0, 5)
            })
        
        # Check no drift detected
        drift_result = await monitor.detect_drift("test_model")
        assert drift_result['drift_detected'] == False
        
        # Simulate performance degradation
        for i in range(15):
            await monitor.record_performance("test_model", {
                "accuracy": 0.75 + np.random.normal(0, 0.01),  # Significant drop
                "latency": 120 + np.random.normal(0, 5)
            })
        
        # Check drift is detected
        drift_result = await monitor.detect_drift("test_model")
        assert drift_result['drift_detected'] == True
        assert 'accuracy' in drift_result['metrics']
        assert drift_result['metrics']['accuracy']['drift_detected'] == True
    
    @pytest.mark.asyncio
    async def test_claude_integration_api(self, temp_dir):
        """Test integration APIs for Claude instances."""
        
        # Test model registration API
        result = await register_model_for_claude(
            model_id="claude_test_model",
            model_data={"weights": [1, 2, 3]},
            performance_metrics={"accuracy": 0.87},
            claude_instance="claude_1_phase3"
        )
        
        assert result['success'] == True
        assert result['model_id'] == "claude_test_model"
        assert result['metrics']['accuracy'] == 0.87
        
        # Test performance tracking API
        tracking_result = await track_model_performance_for_claude(
            model_id="claude_test_model",
            metrics={"accuracy": 0.85}
        )
        
        assert tracking_result['drift_detected'] == False  # No baseline set yet


class TestABTestingEngine:
    """Test suite for A/B Testing Engine."""
    
    @pytest.fixture
    def temp_dir(self):
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def ab_manager(self, temp_dir):
        return ABTestManager(storage_path=temp_dir)
    
    @pytest.mark.asyncio
    async def test_statistical_analyzer(self):
        """Test statistical analysis functionality."""
        
        analyzer = StatisticalAnalyzer()
        
        # Test sample size calculation
        sample_size = analyzer.calculate_sample_size(
            baseline_rate=0.1,
            effect_size=0.05
        )
        assert sample_size > 0
        assert isinstance(sample_size, int)
        
        # Test significance testing with clear difference
        variant_a_data = np.random.normal(0.10, 0.02, 100).tolist()  # 10% conversion
        variant_b_data = np.random.normal(0.15, 0.02, 100).tolist()  # 15% conversion
        
        test_result = analyzer.perform_significance_test(variant_a_data, variant_b_data)
        
        assert 'p_value' in test_result
        assert 'significant' in test_result
        assert 'effect_size' in test_result
        assert test_result['p_value'] < 0.05  # Should be significant
        assert test_result['significant'] == True
    
    @pytest.mark.asyncio
    async def test_ab_test_creation(self, ab_manager):
        """Test A/B test creation and configuration."""
        
        config = ABTestConfig(
            test_id="test_caption_ab",
            name="Caption Generator A vs B",
            description="Testing new caption generation model",
            variant_a_model_id="caption_gen_v1",
            variant_b_model_id="caption_gen_v2",
            primary_metric="engagement_rate",
            secondary_metrics=["click_through_rate", "watch_time"]
        )
        
        result = await ab_manager.create_ab_test(config)
        
        assert result['success'] == True
        assert result['test_id'] == "test_caption_ab"
        assert 'power_analysis' in result
    
    @pytest.mark.asyncio
    async def test_variant_assignment(self, ab_manager):
        """Test consistent variant assignment."""
        
        config = ABTestConfig(
            test_id="test_assignment",
            name="Assignment Test",
            description="Test variant assignment",
            variant_a_model_id="model_a",
            variant_b_model_id="model_b",
            primary_metric="accuracy",
            secondary_metrics=[]
        )
        
        await ab_manager.create_ab_test(config)
        
        # Test consistent assignment for same user
        user_id = "test_user_123"
        
        assignment_1 = await ab_manager.assign_variant("test_assignment", user_id)
        assignment_2 = await ab_manager.assign_variant("test_assignment", user_id)
        
        assert assignment_1['success'] == True
        assert assignment_2['success'] == True
        assert assignment_1['variant'] == assignment_2['variant']  # Should be consistent
    
    @pytest.mark.asyncio
    async def test_ab_test_analysis(self, ab_manager):
        """Test A/B test analysis with simulated data."""
        
        config = ABTestConfig(
            test_id="test_analysis",
            name="Analysis Test",
            description="Test result analysis",
            variant_a_model_id="model_a",
            variant_b_model_id="model_b",
            primary_metric="engagement_rate",
            secondary_metrics=["accuracy"],
            minimum_sample_size=50
        )
        
        await ab_manager.create_ab_test(config)
        await ab_manager.start_ab_test("test_analysis")
        
        # Simulate observations with clear winner
        for i in range(60):
            user_id = f"user_{i}"
            assignment = await ab_manager.assign_variant("test_analysis", user_id)
            
            if assignment['success']:
                # Variant B performs better
                if assignment['variant'] == 'A':
                    engagement_rate = 0.15 + np.random.normal(0, 0.02)
                else:
                    engagement_rate = 0.20 + np.random.normal(0, 0.02)
                
                observation = TestObservation(
                    test_id="test_analysis",
                    variant=assignment['variant'],
                    user_id=user_id,
                    timestamp=datetime.now(),
                    metrics={
                        "engagement_rate": max(0, engagement_rate),
                        "accuracy": np.random.uniform(0.7, 0.9)
                    }
                )
                
                await ab_manager.record_observation(observation)
        
        # Analyze results
        analysis = await ab_manager.analyze_test_results("test_analysis")
        
        assert analysis['success'] == True
        assert analysis['test_result'] in ['variant_a_wins', 'variant_b_wins']
        assert 'primary_metric_analysis' in analysis
        assert analysis['primary_metric_analysis']['significant'] == True
    
    @pytest.mark.asyncio
    async def test_claude_integration_api(self, temp_dir):
        """Test A/B testing integration APIs for Claude instances."""
        
        # Create A/B test
        result = await create_model_ab_test_for_claude(
            test_name="Claude Caption Test",
            model_a_id="caption_v1",
            model_b_id="caption_v2",
            primary_metric="engagement_rate",
            claude_instance="claude_1_phase3"
        )
        
        assert result['success'] == True
        assert 'test_id' in result
        
        test_id = result['test_id']
        
        # Record performance
        performance_result = await record_model_performance_for_claude(
            test_id=test_id,
            user_id="test_user_1",
            performance_metrics={"engagement_rate": 0.18, "accuracy": 0.85},
            claude_instance="claude_1_phase3"
        )
        
        assert performance_result['success'] == True
        assert 'assigned_variant' in performance_result


class TestRetrainingPipeline:
    """Test suite for Retraining Pipeline."""
    
    @pytest.fixture
    def temp_dir(self):
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def pipeline(self, temp_dir):
        return RetrainingPipeline(storage_path=temp_dir)
    
    @pytest.mark.asyncio
    async def test_model_registration(self, pipeline):
        """Test model registration for retraining."""
        
        config = RetrainingConfig(
            model_id="test_retrain_model",
            training_function="train_test_model",
            validation_function="validate_test_model",
            data_source_config={"type": "test_data"},
            hyperparameters={"learning_rate": 0.001},
            resource_requirements={"gpu_memory_gb": 4},
            success_criteria={"accuracy": 0.80}
        )
        
        result = await pipeline.register_model_for_retraining(config)
        
        assert result['success'] == True
        assert result['model_id'] == "test_retrain_model"
        assert "test_retrain_model" in pipeline.model_configs
    
    @pytest.mark.asyncio
    async def test_trigger_conditions(self, pipeline):
        """Test trigger condition evaluation."""
        
        # Register model first
        config = RetrainingConfig(
            model_id="trigger_test_model",
            training_function="train_test",
            validation_function="validate_test",
            data_source_config={},
            hyperparameters={},
            resource_requirements={},
            success_criteria={"accuracy": 0.75}
        )
        
        await pipeline.register_model_for_retraining(config)
        
        # Simulate performance degradation
        performance_history = []
        for i in range(50):
            # Gradual performance decline
            accuracy = 0.85 - (i * 0.002)  # Decline from 85% to 75%
            performance_history.append({
                'timestamp': (datetime.now() - timedelta(hours=i)).isoformat(),
                'metrics': {'accuracy': accuracy}
            })
        
        # Check triggers
        result = await pipeline.check_and_trigger_retraining("trigger_test_model", performance_history)
        
        assert result['success'] == True
        assert result['retraining_triggered'] == True
        assert 'job_id' in result
    
    @pytest.mark.asyncio
    async def test_retraining_job_execution(self, pipeline):
        """Test retraining job execution."""
        
        # Register model
        config = RetrainingConfig(
            model_id="job_test_model",
            training_function="train_test",
            validation_function="validate_test",
            data_source_config={},
            hyperparameters={},
            resource_requirements={},
            success_criteria={"accuracy": 0.75}
        )
        
        await pipeline.register_model_for_retraining(config)
        
        # Trigger retraining
        performance_history = [
            {
                'timestamp': (datetime.now() - timedelta(hours=i)).isoformat(),
                'metrics': {'accuracy': 0.70}  # Below threshold
            }
            for i in range(10)
        ]
        
        result = await pipeline.check_and_trigger_retraining("job_test_model", performance_history)
        
        if result['retraining_triggered']:
            job_id = result['job_id']
            
            # Wait for job to process
            await asyncio.sleep(2)
            
            # Check job status
            status = await pipeline.get_job_status(job_id)
            
            assert status['success'] == True
            assert 'status' in status
            assert 'progress_percentage' in status
    
    @pytest.mark.asyncio
    async def test_claude_integration_api(self, temp_dir):
        """Test retraining pipeline integration APIs."""
        
        # Setup automated retraining
        result = await setup_automated_retraining_for_claude(
            model_id="claude_retrain_test",
            claude_instance="claude_1_phase3",
            performance_threshold=0.05
        )
        
        assert result['success'] == True
        assert result['model_id'] == "claude_retrain_test"
        assert 'trigger_setup' in result


class TestModelServingEngine:
    """Test suite for Model Serving Engine."""
    
    @pytest.fixture
    def engine(self):
        return ModelServingEngine(max_concurrent_requests=2)
    
    @pytest.mark.asyncio
    async def test_model_deployment(self, engine):
        """Test model deployment functionality."""
        
        await engine.start()
        
        config = ModelConfig(
            model_id="test_serve_model",
            model_name="test_serve_model",
            version="1.0",
            backend=ServingBackend.LOCAL_PYTHON,
            model_path="./test_model.pkl",
            input_shapes={"input": [128]},
            output_shapes={"output": [10]}
        )
        
        result = await engine.deploy_model(config)
        
        assert result['success'] == True
        assert result['model_id'] == "test_serve_model"
        
        await engine.stop()
    
    @pytest.mark.asyncio
    async def test_inference_execution(self, engine):
        """Test model inference execution."""
        
        await engine.start()
        
        # Deploy model first
        config = ModelConfig(
            model_id="inference_test_model",
            model_name="inference_test_model",
            version="1.0",
            backend=ServingBackend.LOCAL_PYTHON,
            model_path="./test_model.pkl",
            input_shapes={"input": [128]},
            output_shapes={"output": [10]}
        )
        
        deployment_result = await engine.deploy_model(config)
        assert deployment_result['success'] == True
        
        # Create inference request
        request = InferenceRequest(
            request_id="test_inference_1",
            model_id="inference_test_model",
            inputs={"input": np.random.random((1, 128)).astype(np.float32)},
            timeout_seconds=10.0
        )
        
        # Perform inference
        result = await engine.infer_sync(request)
        
        assert result.success == True
        assert result.request_id == "test_inference_1"
        assert "output" in result.outputs
        assert result.latency_ms > 0
        
        await engine.stop()
    
    @pytest.mark.asyncio
    async def test_inference_queue(self, engine):
        """Test inference queue and priority handling."""
        
        await engine.start()
        
        # Deploy model
        config = ModelConfig(
            model_id="queue_test_model",
            model_name="queue_test_model",
            version="1.0",
            backend=ServingBackend.LOCAL_PYTHON,
            model_path="./test_model.pkl",
            input_shapes={"input": [64]},
            output_shapes={"output": [5]}
        )
        
        await engine.deploy_model(config)
        
        # Submit multiple requests with different priorities
        requests = []
        for i in range(5):
            request = InferenceRequest(
                request_id=f"queue_test_{i}",
                model_id="queue_test_model",
                inputs={"input": np.random.random((1, 64)).astype(np.float32)},
                priority=i % 3 + 1  # Priorities 1, 2, 3
            )
            requests.append(request)
        
        # Submit all requests asynchronously
        request_ids = []
        for request in requests:
            request_id = await engine.infer_async(request)
            request_ids.append(request_id)
        
        # Wait for results
        results = []
        for request_id in request_ids:
            result = await engine.inference_queue.get_result(request_id, timeout_seconds=15.0)
            if result:
                results.append(result)
        
        assert len(results) == 5
        
        # Check all requests succeeded
        for result in results:
            assert result.success == True
            assert result.latency_ms > 0
        
        await engine.stop()
    
    @pytest.mark.asyncio
    async def test_claude_integration_api(self):
        """Test model serving integration APIs."""
        
        # Deploy model
        result = await deploy_model_for_claude(
            model_id="claude_serve_test",
            model_path="./test_model.pkl",
            input_shape=[128],
            output_shape=[10],
            claude_instance="claude_1_phase3",
            gpu_required=False
        )
        
        assert result['success'] == True
        assert result['model_id'] == "claude_serve_test"
        assert 'serving_ready' in result
        
        # Perform inference
        input_data = {"input": np.random.random((1, 128)).astype(np.float32)}
        
        inference_result = await infer_model_for_claude(
            model_id="claude_serve_test",
            input_data=input_data,
            claude_instance="claude_1_phase3",
            priority=2
        )
        
        assert inference_result['success'] == True
        assert 'outputs' in inference_result
        assert 'latency_ms' in inference_result
        
        # Stop engine
        engine = get_serving_engine()
        await engine.stop()


class TestIntegrationScenarios:
    """Test suite for end-to-end integration scenarios."""
    
    @pytest.mark.asyncio
    async def test_full_mlops_workflow(self):
        """Test complete MLOps workflow: train -> deploy -> monitor -> retrain."""
        
        # 1. Register and train a model
        result = await register_model_for_claude(
            model_id="integration_test_model",
            model_data={"weights": np.random.random((100, 10))},
            performance_metrics={"accuracy": 0.85, "f1_score": 0.82},
            claude_instance="claude_integration_test"
        )
        
        assert result['success'] == True
        
        # 2. Deploy model for serving
        serving_result = await deploy_model_for_claude(
            model_id="integration_test_model",
            model_path="./integration_test_model.pkl",
            input_shape=[50],
            output_shape=[5],
            claude_instance="claude_integration_test"
        )
        
        assert serving_result['success'] == True
        
        # 3. Set up automated retraining
        retraining_result = await setup_automated_retraining_for_claude(
            model_id="integration_test_model",
            claude_instance="claude_integration_test",
            performance_threshold=0.1
        )
        
        assert retraining_result['success'] == True
        
        # 4. Simulate model performance tracking
        performance_data = [
            {"accuracy": 0.85, "latency": 50},
            {"accuracy": 0.84, "latency": 52},
            {"accuracy": 0.83, "latency": 55},
        ]
        
        for perf in performance_data:
            tracking_result = await track_model_performance_for_claude(
                model_id="integration_test_model",
                metrics=perf
            )
            assert tracking_result is not None
        
        # 5. Perform inference
        input_data = {"input": np.random.random((1, 50)).astype(np.float32)}
        
        inference_result = await infer_model_for_claude(
            model_id="integration_test_model",
            input_data=input_data,
            claude_instance="claude_integration_test"
        )
        
        assert inference_result['success'] == True
        
        # Clean up
        engine = get_serving_engine()
        if engine.running:
            await engine.stop()
    
    @pytest.mark.asyncio
    async def test_ab_test_to_production_workflow(self):
        """Test A/B test workflow: create test -> collect data -> promote winner."""
        
        # 1. Create A/B test
        ab_result = await create_model_ab_test_for_claude(
            test_name="Integration A/B Test",
            model_a_id="baseline_model",
            model_b_id="challenger_model",
            primary_metric="engagement_rate",
            claude_instance="claude_ab_test"
        )
        
        assert ab_result['success'] == True
        test_id = ab_result['test_id']
        
        # 2. Simulate user interactions and data collection
        for i in range(20):
            user_id = f"integration_user_{i}"
            
            # Simulate variant B performing better
            if i % 2 == 0:  # Variant A
                metrics = {"engagement_rate": 0.15, "accuracy": 0.80}
            else:  # Variant B
                metrics = {"engagement_rate": 0.20, "accuracy": 0.82}
            
            record_result = await record_model_performance_for_claude(
                test_id=test_id,
                user_id=user_id,
                performance_metrics=metrics,
                claude_instance="claude_ab_test"
            )
            
            assert record_result['success'] == True
        
        # 3. Check test results
        from ab_testing_engine import get_ab_test_winner_for_claude
        
        winner_result = await get_ab_test_winner_for_claude(test_id)
        
        # May not have statistical significance with small sample, but should work
        assert winner_result['success'] == True
        assert 'simplified_result' in winner_result


class TestPerformanceAndScalability:
    """Test suite for performance and scalability."""
    
    @pytest.mark.asyncio
    async def test_concurrent_inference_requests(self):
        """Test handling of concurrent inference requests."""
        
        engine = ModelServingEngine(max_concurrent_requests=5)
        await engine.start()
        
        # Deploy model
        config = ModelConfig(
            model_id="concurrent_test_model",
            model_name="concurrent_test_model",
            version="1.0",
            backend=ServingBackend.LOCAL_PYTHON,
            model_path="./test_model.pkl",
            input_shapes={"input": [32]},
            output_shapes={"output": [3]}
        )
        
        await engine.deploy_model(config)
        
        # Submit many concurrent requests
        tasks = []
        for i in range(20):
            request = InferenceRequest(
                request_id=f"concurrent_test_{i}",
                model_id="concurrent_test_model",
                inputs={"input": np.random.random((1, 32)).astype(np.float32)},
                priority=np.random.randint(1, 4)
            )
            
            task = engine.infer_sync(request)
            tasks.append(task)
        
        # Wait for all requests to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Check results
        successful_results = [r for r in results if isinstance(r, InferenceResult) and r.success]
        assert len(successful_results) == 20
        
        # Verify reasonable latencies
        avg_latency = np.mean([r.latency_ms for r in successful_results])
        assert avg_latency < 5000  # Should be under 5 seconds
        
        await engine.stop()
    
    @pytest.mark.asyncio
    async def test_memory_usage_tracking(self):
        """Test memory usage doesn't grow excessively."""
        
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform many operations
        manager = MLOpsManager()
        
        # Register many models
        for i in range(10):
            await manager.model_registry.register_model(
                model_id=f"memory_test_model_{i}",
                model_path=f"./test_model_{i}.pkl",
                metrics={"accuracy": 0.8 + i * 0.01}
            )
        
        # Record lots of performance data
        for model_i in range(5):
            for perf_i in range(100):
                await manager.performance_monitor.record_performance(
                    f"memory_test_model_{model_i}",
                    {"accuracy": 0.8 + np.random.normal(0, 0.01)}
                )
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 100MB for this test)
        assert memory_increase < 100, f"Memory increased by {memory_increase:.1f}MB"


# Helper function to run all tests
def run_all_tests():
    """Run all MLOps infrastructure tests."""
    
    print("Running MLOps Infrastructure Test Suite...")
    
    # Run tests using pytest
    import subprocess
    result = subprocess.run([
        'python', '-m', 'pytest', __file__, '-v', '--asyncio-mode=auto'
    ], capture_output=True, text=True)
    
    print("Test Results:")
    print(result.stdout)
    
    if result.stderr:
        print("Errors:")
        print(result.stderr)
    
    return result.returncode == 0


if __name__ == "__main__":
    # Run a simple test to verify components are working
    async def simple_integration_test():
        print("Running simple integration test...")
        
        try:
            # Test MLOps Manager
            manager = MLOpsManager()
            
            # Test model registration
            version = await manager.model_registry.register_model(
                model_id="simple_test_model",
                model_path="./simple_test.pkl", 
                metrics={"accuracy": 0.85}
            )
            
            print(f"✓ Model registered: {version.model_id} v{version.version}")
            
            # Test A/B testing
            ab_manager = ABTestManager()
            
            config = ABTestConfig(
                test_id="simple_ab_test",
                name="Simple Test",
                description="Simple integration test",
                variant_a_model_id="model_a",
                variant_b_model_id="model_b", 
                primary_metric="accuracy",
                secondary_metrics=[]
            )
            
            ab_result = await ab_manager.create_ab_test(config)
            print(f"✓ A/B test created: {ab_result['success']}")
            
            # Test model serving
            engine = ModelServingEngine()
            await engine.start()
            
            serve_config = ModelConfig(
                model_id="simple_serve_model",
                model_name="simple_serve_model",
                version="1.0",
                backend=ServingBackend.LOCAL_PYTHON,
                model_path="./simple_serve.pkl",
                input_shapes={"input": [10]},
                output_shapes={"output": [2]}
            )
            
            deploy_result = await engine.deploy_model(serve_config)
            print(f"✓ Model deployed for serving: {deploy_result['success']}")
            
            await engine.stop()
            
            print("✓ All components working correctly!")
            
        except Exception as e:
            print(f"✗ Integration test failed: {e}")
            raise
    
    # Run the simple test
    asyncio.run(simple_integration_test())