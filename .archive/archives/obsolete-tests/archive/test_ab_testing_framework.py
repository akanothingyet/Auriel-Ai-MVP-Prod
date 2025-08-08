"""
Comprehensive Test Suite for A/B Testing Framework
Tests all components of the A/B testing system including cross-platform compatibility
"""

import pytest
import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any
import numpy as np
import threading
from unittest.mock import Mock, patch, MagicMock

# Import A/B testing components
from backend.intelligence.ab_testing_engine import (
    ABTestingEngine, StatisticalAnalyzer, VariantGenerator, 
    TestType, TestStatus, TestVariant, ABTest
)
from backend.intelligence.ab_test_scheduler import (
    ABTestScheduler, AutomatedTestManager, ScheduleType, TestSchedule
)
from backend.intelligence.ab_security_manager import (
    ABSecurityManager, InputValidator, RateLimiter, AuditLogger,
    SecurityLevel, ThreatType
)
from backend.intelligence.ab_model_testing import (
    ModelComparator, FeatureAblationTester, ModelVariant, ModelTestType
)
from backend.intelligence.ab_pipeline_integration import (
    ABPipelineOrchestrator, VideoProcessingIntegration, PipelineTestConfig
)

class TestABTestingEngine:
    """Test the core A/B testing engine"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.engine = ABTestingEngine()
        self.test_config = {
            "test_parameter": 1.0,
            "optimization_level": 0.8,
            "quality_threshold": 0.5
        }
    
    def test_create_test(self):
        """Test creating a new A/B test"""
        test_id = self.engine.create_test(
            name="Test Create",
            description="Test creating a new test",
            test_type=TestType.CONTENT_VARIANT,
            base_config=self.test_config,
            variant_count=3
        )
        
        assert test_id is not None
        assert test_id in self.engine.active_tests
        
        test = self.engine.active_tests[test_id]
        assert test.name == "Test Create"
        assert test.test_type == TestType.CONTENT_VARIANT
        assert len(test.variants) == 3
        assert test.status == TestStatus.CREATED
    
    def test_start_test(self):
        """Test starting a test"""
        test_id = self.engine.create_test(
            name="Test Start",
            description="Test starting a test",
            test_type=TestType.CONTENT_VARIANT,
            base_config=self.test_config
        )
        
        result = self.engine.start_test(test_id)
        assert result is True
        
        test = self.engine.active_tests[test_id]
        assert test.status == TestStatus.RUNNING
        assert test.started_at is not None
    
    def test_add_result(self):
        """Test adding results to a test"""
        test_id = self.engine.create_test(
            name="Test Results",
            description="Test adding results",
            test_type=TestType.CONTENT_VARIANT,
            base_config=self.test_config
        )
        
        self.engine.start_test(test_id)
        test = self.engine.active_tests[test_id]
        variant = test.variants[0]
        
        # Add multiple results
        for i in range(10):
            result = self.engine.add_result(test_id, variant.variant_id, 0.5 + i * 0.01)
            assert result is True
        
        assert variant.sample_size == 10
        assert len(variant.performance_data) == 10
        assert variant.metrics is not None
        assert 'mean' in variant.metrics
    
    def test_analyze_test(self):
        """Test analyzing test results"""
        test_id = self.engine.create_test(
            name="Test Analysis",
            description="Test analyzing results",
            test_type=TestType.CONTENT_VARIANT,
            base_config=self.test_config
        )
        
        self.engine.start_test(test_id)
        test = self.engine.active_tests[test_id]
        
        # Add data to variants
        for i, variant in enumerate(test.variants):
            for j in range(15):
                self.engine.add_result(test_id, variant.variant_id, 0.5 + i * 0.1 + j * 0.01)
        
        # Analyze
        results = self.engine.analyze_test(test_id)
        
        assert 'test_id' in results
        assert 'variants' in results
        assert 'comparisons' in results
        assert len(results['variants']) == len(test.variants)
        
        # Should have comparisons between variants
        expected_comparisons = (len(test.variants) * (len(test.variants) - 1)) // 2
        assert len(results['comparisons']) == expected_comparisons
    
    def test_complete_test(self):
        """Test completing a test"""
        test_id = self.engine.create_test(
            name="Test Complete",
            description="Test completing a test",
            test_type=TestType.CONTENT_VARIANT,
            base_config=self.test_config
        )
        
        self.engine.start_test(test_id)
        result = self.engine.complete_test(test_id)
        
        assert result is True
        assert test_id not in self.engine.active_tests
        assert any(test.test_id == test_id for test in self.engine.test_history)

class TestStatisticalAnalyzer:
    """Test the statistical analyzer"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.analyzer = StatisticalAnalyzer()
    
    def test_calculate_sample_size(self):
        """Test sample size calculation"""
        sample_size = self.analyzer.calculate_sample_size(effect_size=0.5, alpha=0.05, power=0.8)
        assert sample_size >= 30
        assert isinstance(sample_size, int)
    
    def test_t_test(self):
        """Test t-test functionality"""
        # Generate test data
        np.random.seed(42)
        variant_a = np.random.normal(0.5, 0.1, 50).tolist()
        variant_b = np.random.normal(0.6, 0.1, 50).tolist()
        
        result = self.analyzer.perform_t_test(variant_a, variant_b)
        
        assert 'significant' in result
        assert 'p_value' in result
        assert 'effect_size' in result
        assert 'confidence_interval' in result
        assert isinstance(result['significant'], bool)
        assert 0 <= result['p_value'] <= 1
    
    def test_bayesian_analysis(self):
        """Test Bayesian analysis"""
        # Generate test data
        np.random.seed(42)
        variant_a = np.random.beta(2, 3, 100).tolist()
        variant_b = np.random.beta(3, 2, 100).tolist()
        
        result = self.analyzer.bayesian_analysis(variant_a, variant_b)
        
        assert 'probability_a_better' in result
        assert 'expected_difference' in result
        assert 'credible_interval' in result
        assert 0 <= result['probability_a_better'] <= 1

class TestVariantGenerator:
    """Test the variant generator"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.generator = VariantGenerator()
        self.base_config = {
            "parameter_1": 1.0,
            "parameter_2": 100,
            "parameter_3": "test_value"
        }
    
    def test_parameter_sweep(self):
        """Test parameter sweep variant generation"""
        variants = self.generator.generate_variants(
            self.base_config, 
            variant_count=4, 
            strategy="parameter_sweep"
        )
        
        assert len(variants) == 4
        assert all(isinstance(v, TestVariant) for v in variants)
        assert variants[0].name == "Control"
        
        # Check that parameters are varied
        control_params = variants[0].parameters
        for variant in variants[1:]:
            assert variant.parameters != control_params
    
    def test_random_sampling(self):
        """Test random sampling variant generation"""
        variants = self.generator.generate_variants(
            self.base_config, 
            variant_count=3, 
            strategy="random_sampling"
        )
        
        assert len(variants) == 3
        assert all(isinstance(v, TestVariant) for v in variants)
        assert variants[0].name == "Control"
    
    def test_grid_search(self):
        """Test grid search variant generation"""
        variants = self.generator.generate_variants(
            self.base_config, 
            variant_count=3, 
            strategy="grid_search"
        )
        
        assert len(variants) == 3
        assert all(isinstance(v, TestVariant) for v in variants)

class TestABTestScheduler:
    """Test the automated test scheduler"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.engine = ABTestingEngine()
        self.scheduler = ABTestScheduler(self.engine)
        self.test_config = {
            "name": "Scheduled Test",
            "test_type": "content_variant",
            "base_config": {"param": 1.0},
            "variant_count": 2
        }
    
    def test_schedule_immediate_test(self):
        """Test scheduling an immediate test"""
        schedule_id = self.scheduler.schedule_test(
            test_config=self.test_config,
            schedule_type=ScheduleType.IMMEDIATE
        )
        
        assert schedule_id is not None
        assert schedule_id in self.scheduler.scheduled_tests
        
        schedule = self.scheduler.scheduled_tests[schedule_id]
        assert schedule.schedule_type == ScheduleType.IMMEDIATE
        assert schedule.execution_count == 0
    
    def test_schedule_delayed_test(self):
        """Test scheduling a delayed test"""
        future_time = datetime.now() + timedelta(minutes=30)
        
        schedule_id = self.scheduler.schedule_test(
            test_config=self.test_config,
            schedule_type=ScheduleType.DELAYED,
            scheduled_time=future_time
        )
        
        assert schedule_id is not None
        schedule = self.scheduler.scheduled_tests[schedule_id]
        assert schedule.schedule_type == ScheduleType.DELAYED
        assert schedule.scheduled_time == future_time
    
    def test_schedule_recurring_test(self):
        """Test scheduling a recurring test"""
        schedule_id = self.scheduler.schedule_recurring_test(
            test_config=self.test_config,
            interval_hours=24,
            max_executions=5
        )
        
        assert schedule_id is not None
        schedule = self.scheduler.scheduled_tests[schedule_id]
        assert schedule.schedule_type == ScheduleType.RECURRING
        assert schedule.max_executions == 5
    
    def test_cancel_scheduled_test(self):
        """Test canceling a scheduled test"""
        schedule_id = self.scheduler.schedule_test(
            test_config=self.test_config,
            schedule_type=ScheduleType.IMMEDIATE
        )
        
        result = self.scheduler.cancel_scheduled_test(schedule_id)
        assert result is True
        assert schedule_id not in self.scheduler.scheduled_tests

class TestSecurityManager:
    """Test the security manager"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.security_manager = ABSecurityManager()
        self.security_manager.enable_security(True)
    
    def test_input_validation(self):
        """Test input validation"""
        # Safe input
        safe_data = {"parameter": "safe_value", "count": 10}
        result = self.security_manager.validate_request(
            safe_data, "127.0.0.1", "test_user"
        )
        assert result["valid"] is True
        
        # Dangerous input
        dangerous_data = {"parameter": "<script>alert('xss')</script>"}
        result = self.security_manager.validate_request(
            dangerous_data, "127.0.0.1", "test_user"
        )
        assert result["valid"] is False
        assert len(result["threats"]) > 0
    
    def test_rate_limiting(self):
        """Test rate limiting"""
        # First request should be allowed
        result = self.security_manager.validate_request(
            {"data": "test"}, "127.0.0.1", "test_user", "test_creation"
        )
        assert result["valid"] is True
        
        # Exceed rate limit
        for i in range(15):  # Limit is 10 per minute
            self.security_manager.validate_request(
                {"data": f"test_{i}"}, "127.0.0.1", "test_user", "test_creation"
            )
        
        # This should be rate limited
        result = self.security_manager.validate_request(
            {"data": "test_exceeded"}, "127.0.0.1", "test_user", "test_creation"
        )
        assert result["valid"] is False
        assert "rate limit" in result["error"].lower()
    
    def test_api_key_authentication(self):
        """Test API key authentication"""
        # Create API key
        api_key = self.security_manager.create_api_key(
            "test_user", ["read", "write"], expires_in_days=30
        )
        
        assert api_key is not None
        assert api_key.startswith("ak_")
        
        # Authenticate with valid key
        key_info = self.security_manager.authenticate_api_key(api_key)
        assert key_info is not None
        assert key_info["user_id"] == "test_user"
        assert "read" in key_info["permissions"]
        
        # Authenticate with invalid key
        invalid_key_info = self.security_manager.authenticate_api_key("invalid_key")
        assert invalid_key_info is None
    
    def test_ip_blocking(self):
        """Test IP blocking functionality"""
        ip_address = "192.168.1.100"
        
        # Initially should be allowed
        result = self.security_manager.validate_request(
            {"data": "test"}, ip_address, "test_user"
        )
        assert result["valid"] is True
        
        # Block IP
        self.security_manager.block_ip(ip_address, "test_block")
        
        # Should now be blocked
        result = self.security_manager.validate_request(
            {"data": "test"}, ip_address, "test_user"
        )
        assert result["valid"] is False
        assert "access denied" in result["error"].lower()
        
        # Unblock IP
        self.security_manager.unblock_ip(ip_address)
        
        # Should be allowed again
        result = self.security_manager.validate_request(
            {"data": "test"}, ip_address, "test_user"
        )
        assert result["valid"] is True

class TestInputValidator:
    """Test the input validator"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.validator = InputValidator()
    
    def test_safe_input(self):
        """Test validation of safe input"""
        safe_data = {
            "name": "Test Name",
            "count": 10,
            "rate": 0.5,
            "enabled": True
        }
        
        result = self.validator.validate_input(safe_data)
        assert result["valid"] is True
        assert len(result["threats"]) == 0
    
    def test_dangerous_patterns(self):
        """Test detection of dangerous patterns"""
        dangerous_inputs = [
            "<script>alert('xss')</script>",
            "javascript:alert('xss')",
            "SELECT * FROM users",
            "DROP TABLE users",
            "eval(malicious_code)"
        ]
        
        for dangerous_input in dangerous_inputs:
            result = self.validator.validate_input({"data": dangerous_input})
            assert result["valid"] is False
            assert len(result["threats"]) > 0
    
    def test_data_size_limits(self):
        """Test data size limits"""
        # Large string
        large_string = "a" * 20000  # Exceeds max_string_length
        result = self.validator.validate_input({"data": large_string})
        assert len(result["warnings"]) > 0
        
        # Large list
        large_list = list(range(2000))  # Exceeds max_list_length
        result = self.validator.validate_input({"data": large_list})
        assert len(result["warnings"]) > 0
    
    def test_data_sanitization(self):
        """Test data sanitization"""
        dirty_data = {
            "html": "<div>Test</div>",
            "script": "<script>alert('test')</script>",
            "quotes": "It's a \"test\""
        }
        
        result = self.validator.validate_input(dirty_data)
        sanitized = result["sanitized_data"]
        
        assert "&lt;div&gt;" in sanitized["html"]
        assert "&lt;script&gt;" in sanitized["script"]
        assert "&quot;" in sanitized["quotes"]

class TestModelComparator:
    """Test the model comparator"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.comparator = ModelComparator()
        
        # Create mock models
        self.model_a = Mock()
        self.model_a.predict.return_value = [1, 0, 1, 0, 1]
        
        self.model_b = Mock()
        self.model_b.predict.return_value = [0, 1, 1, 0, 1]
        
        self.models = [
            ModelVariant(
                model_id="model_a",
                model_name="Model A",
                model_instance=self.model_a,
                parameters={"param1": 1.0},
                features=["feature1", "feature2"]
            ),
            ModelVariant(
                model_id="model_b",
                model_name="Model B",
                model_instance=self.model_b,
                parameters={"param1": 2.0},
                features=["feature1", "feature2"]
            )
        ]
        
        self.test_data = {
            "features": [[1, 2], [3, 4], [5, 6], [7, 8], [9, 10]],
            "labels": [1, 0, 1, 0, 1]
        }
    
    def test_compare_models(self):
        """Test model comparison"""
        results = self.comparator.compare_models(
            self.models, self.test_data, cross_validation=False
        )
        
        assert "comparison_id" in results
        assert "models" in results
        assert "rankings" in results
        assert len(results["models"]) == 2
        
        # Check that models were evaluated
        for model_result in results["models"]:
            assert "accuracy" in model_result
            assert "precision" in model_result
            assert "recall" in model_result
            assert "f1_score" in model_result
    
    def test_model_rankings(self):
        """Test model ranking calculation"""
        results = self.comparator.compare_models(
            self.models, self.test_data, cross_validation=False
        )
        
        rankings = results["rankings"]
        assert "accuracy" in rankings
        assert len(rankings["accuracy"]) == 2
        
        # Rankings should contain model names
        for metric_ranking in rankings.values():
            assert all(name in ["Model A", "Model B"] for name in metric_ranking)

class TestFeatureAblationTester:
    """Test the feature ablation tester"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.tester = FeatureAblationTester()
        
        # Create mock model
        self.model = Mock()
        self.model.predict.return_value = [1, 0, 1, 0, 1]
        
        self.model_variant = ModelVariant(
            model_id="test_model",
            model_name="Test Model",
            model_instance=self.model,
            parameters={"param1": 1.0},
            features=["feature1", "feature2", "feature3"]
        )
        
        self.test_data = {
            "features": [[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12], [13, 14, 15]],
            "labels": [1, 0, 1, 0, 1]
        }
    
    def test_single_feature_ablation(self):
        """Test single feature ablation"""
        with patch.object(self.tester, '_create_modified_model', return_value=self.model):
            results = self.tester.run_ablation_study(
                self.model_variant, self.test_data, "single_feature_removal"
            )
            
            assert "ablation_id" in results
            assert "baseline_performance" in results
            assert "ablation_results" in results
            assert "feature_importance" in results
            
            # Should have results for each feature
            assert len(results["ablation_results"]) == len(self.model_variant.features)

class TestPipelineIntegration:
    """Test pipeline integration"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.engine = ABTestingEngine()
        self.security_manager = ABSecurityManager()
        self.integration = VideoProcessingIntegration(self.engine, self.security_manager)
    
    def test_create_pipeline_test(self):
        """Test creating a pipeline test"""
        config = PipelineTestConfig(
            test_name="Pipeline Test",
            test_type=TestType.CONTENT_VARIANT,
            pipeline_stage="clip_selection",
            test_parameters={"param1": 1.0},
            success_metrics=["success_score"]
        )
        
        test_id = self.integration.create_pipeline_test(config)
        
        assert test_id is not None
        assert test_id in self.integration.test_configs
        assert test_id in self.engine.active_tests
        
        test = self.engine.active_tests[test_id]
        assert test.status == TestStatus.RUNNING
    
    @pytest.mark.asyncio
    async def test_process_video_with_test(self):
        """Test processing video with A/B test"""
        # Create test
        config = PipelineTestConfig(
            test_name="Video Processing Test",
            test_type=TestType.CONTENT_VARIANT,
            pipeline_stage="clip_selection",
            test_parameters={"param1": 1.0},
            success_metrics=["success_score"]
        )
        
        test_id = self.integration.create_pipeline_test(config)
        
        # Mock processing callback
        async def mock_callback(video_id, processing_config):
            return {
                "processing_time": 30.0,
                "quality_score": 0.8,
                "clips_generated": 5,
                "viral_score": 0.7
            }
        
        self.integration.register_processing_callback("clip_selection", mock_callback)
        
        # Process video
        results = await self.integration.process_video_with_test(
            "test_video_123",
            {"pipeline_stage": "clip_selection"},
            test_id
        )
        
        assert results["video_id"] == "test_video_123"
        assert results["variant_used"] is not None
        assert "processing_results" in results
        assert "performance_metrics" in results
    
    def test_integration_status(self):
        """Test getting integration status"""
        status = self.integration.get_integration_status("test_video_123")
        assert status["status"] == "no_integration"
        
        # Create test and integration
        config = PipelineTestConfig(
            test_name="Status Test",
            test_type=TestType.CONTENT_VARIANT,
            pipeline_stage="clip_selection",
            test_parameters={"param1": 1.0},
            success_metrics=["success_score"]
        )
        
        test_id = self.integration.create_pipeline_test(config)
        self.integration.active_integrations["test_video_123"] = test_id
        
        status = self.integration.get_integration_status("test_video_123")
        assert status["status"] == "active"
        assert status["test_id"] == test_id

class TestCrossPlatformCompatibility:
    """Test cross-platform compatibility"""
    
    def test_import_compatibility(self):
        """Test that all modules can be imported"""
        # This test ensures imports work across platforms
        from backend.intelligence.ab_testing_engine import ab_testing_engine
        from backend.intelligence.ab_test_scheduler import automated_test_manager
        from backend.intelligence.ab_security_manager import ab_security_manager
        from backend.intelligence.ab_pipeline_integration import ab_pipeline_orchestrator
        
        assert ab_testing_engine is not None
        assert automated_test_manager is not None
        assert ab_security_manager is not None
        assert ab_pipeline_orchestrator is not None
    
    def test_threading_compatibility(self):
        """Test threading compatibility across platforms"""
        results = []
        
        def worker():
            engine = ABTestingEngine()
            test_id = engine.create_test(
                "Thread Test",
                "Test threading",
                TestType.CONTENT_VARIANT,
                {"param": 1.0}
            )
            results.append(test_id)
        
        # Create multiple threads
        threads = []
        for i in range(5):
            thread = threading.Thread(target=worker)
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        # Check results
        assert len(results) == 5
        assert all(result is not None for result in results)
    
    def test_datetime_compatibility(self):
        """Test datetime handling across platforms"""
        engine = ABTestingEngine()
        test_id = engine.create_test(
            "DateTime Test",
            "Test datetime handling",
            TestType.CONTENT_VARIANT,
            {"param": 1.0}
        )
        
        test = engine.active_tests[test_id]
        
        # Test datetime serialization
        test_dict = {
            "created_at": test.created_at.isoformat(),
            "status": test.status.value
        }
        
        # Should be able to serialize/deserialize
        json_str = json.dumps(test_dict)
        recovered = json.loads(json_str)
        
        assert recovered["created_at"] == test.created_at.isoformat()
        assert recovered["status"] == test.status.value

class TestPerformanceAndScalability:
    """Test performance and scalability"""
    
    def test_large_test_creation(self):
        """Test creating many tests"""
        engine = ABTestingEngine()
        test_ids = []
        
        start_time = time.time()
        
        # Create 100 tests
        for i in range(100):
            test_id = engine.create_test(
                f"Performance Test {i}",
                f"Test {i}",
                TestType.CONTENT_VARIANT,
                {"param": i}
            )
            test_ids.append(test_id)
        
        end_time = time.time()
        
        # Should complete within reasonable time
        assert end_time - start_time < 10.0  # 10 seconds
        assert len(test_ids) == 100
        assert len(engine.active_tests) == 100
    
    def test_large_result_processing(self):
        """Test processing many results"""
        engine = ABTestingEngine()
        test_id = engine.create_test(
            "Large Results Test",
            "Test large result processing",
            TestType.CONTENT_VARIANT,
            {"param": 1.0}
        )
        
        engine.start_test(test_id)
        test = engine.active_tests[test_id]
        variant = test.variants[0]
        
        start_time = time.time()
        
        # Add 1000 results
        for i in range(1000):
            engine.add_result(test_id, variant.variant_id, 0.5 + i * 0.0001)
        
        end_time = time.time()
        
        # Should complete within reasonable time
        assert end_time - start_time < 5.0  # 5 seconds
        assert variant.sample_size == 1000
        assert len(variant.performance_data) == 1000
    
    def test_memory_usage(self):
        """Test memory usage stays reasonable"""
        engine = ABTestingEngine()
        
        # Create many tests and complete them
        for i in range(50):
            test_id = engine.create_test(
                f"Memory Test {i}",
                f"Test {i}",
                TestType.CONTENT_VARIANT,
                {"param": i}
            )
            
            engine.start_test(test_id)
            test = engine.active_tests[test_id]
            
            # Add some results
            for j in range(20):
                engine.add_result(test_id, test.variants[0].variant_id, 0.5 + j * 0.01)
            
            # Complete test
            engine.complete_test(test_id)
        
        # Check memory usage
        assert len(engine.active_tests) == 0
        assert len(engine.test_history) == 50
        
        # History should be manageable
        total_results = sum(
            sum(len(variant.performance_data) for variant in test.variants)
            for test in engine.test_history
        )
        assert total_results == 50 * 20  # 50 tests * 20 results each

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])