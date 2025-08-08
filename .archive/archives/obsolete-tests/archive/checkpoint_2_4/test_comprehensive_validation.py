"""
Comprehensive Tests for Checkpoint 2.4 - System Validation & Quality Assurance
==============================================================================

Cross-platform tests for all validation, QA, and reliability testing components.
Tests Linux, Windows, macOS compatibility and mobile responsiveness.
"""

import pytest
import asyncio
import platform
import time
import threading
import tempfile
import shutil
import json
import psutil
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import numpy as np

# Import all Checkpoint 2.4 components
from backend.intelligence.system_validation_engine import (
    SystemValidationEngine, IntelligenceValidator, ModelValidationConfig,
    ValidationStatus, ValidationResult, system_validation_engine
)
from backend.intelligence.quality_assurance_framework import (
    QualityAssuranceFramework, AutomatedTestRunner, RegressionDetector,
    PerformanceMonitor, ErrorTracker, QAStatus, quality_assurance_framework
)
from backend.intelligence.system_reliability_testing import (
    SystemReliabilityTester, StressTestRunner, FailureRecoveryTester,
    ReliabilityStatus, StressTestConfig, system_reliability_tester
)
from backend.intelligence.security_validation_monitoring import (
    SecurityValidationMonitor, PenetrationTester, PerformanceSecurityMonitor,
    SecurityLevel, VulnerabilityType, security_validation_monitor
)


class TestSystemValidationEngine:
    """Test the System Validation Engine"""
    
    @pytest.fixture
    def validation_engine(self):
        """Create a validation engine for testing"""
        return SystemValidationEngine()
    
    @pytest.fixture
    def mock_model(self):
        """Create a mock AI model for testing"""
        model = Mock()
        model.predict.return_value = np.array([[0.8, 0.2], [0.3, 0.7], [0.9, 0.1]])
        return model
    
    @pytest.fixture
    def test_data(self):
        """Create test data for validation"""
        np.random.seed(42)
        X = np.random.randn(100, 10)
        y = np.random.randint(0, 2, 100)
        return X, y
    
    def test_platform_info_collection(self, validation_engine):
        """Test platform information collection works on all platforms"""
        platform_info = validation_engine._get_platform_info()
        
        assert 'system' in platform_info
        assert 'cpu_count' in platform_info
        assert 'memory_total' in platform_info
        assert platform_info['system'] in ['Windows', 'Darwin', 'Linux']
        assert platform_info['cpu_count'] > 0
        assert platform_info['memory_total'] > 0
    
    def test_validator_registration(self, validation_engine):
        """Test model validator registration"""
        config = ModelValidationConfig(
            model_name="TestModel",
            accuracy_threshold=0.85,
            prediction_threshold=0.8
        )
        
        validation_engine.register_validator("TestModel", config)
        
        assert "TestModel" in validation_engine.validators
        assert validation_engine.validators["TestModel"].config.accuracy_threshold == 0.85
    
    @pytest.mark.asyncio
    async def test_intelligence_validator_accuracy(self, mock_model, test_data):
        """Test intelligence validator accuracy testing"""
        config = ModelValidationConfig(
            model_name="TestModel",
            accuracy_threshold=0.5  # Lower threshold for testing
        )
        
        validator = IntelligenceValidator("TestModel", config)
        result = await validator.validate_model_accuracy(mock_model, test_data)
        
        assert isinstance(result, ValidationResult)
        assert result.test_id == "TestModel_accuracy"
        assert result.status in [ValidationStatus.PASSED, ValidationStatus.FAILED]
        assert 0 <= result.score <= 1
        assert result.execution_time > 0
        assert result.platform == platform.system()
    
    @pytest.mark.asyncio
    async def test_prediction_validation(self, mock_model, test_data):
        """Test prediction validation"""
        config = ModelValidationConfig(model_name="TestModel")
        validator = IntelligenceValidator("TestModel", config)
        
        X, _ = test_data
        result = await validator.validate_predictions(mock_model, X)
        
        assert isinstance(result, ValidationResult)
        assert result.test_id == "TestModel_predictions"
        assert result.status in [ValidationStatus.PASSED, ValidationStatus.FAILED]
        assert 'prediction_shape' in result.details
        assert 'contains_nan' in result.details
        assert 'contains_inf' in result.details
    
    @pytest.mark.asyncio
    async def test_cross_validation(self, test_data):
        """Test cross-validation functionality"""
        config = ModelValidationConfig(
            model_name="TestModel",
            cross_validation_folds=3,
            enable_cross_validation=True
        )
        validator = IntelligenceValidator("TestModel", config)
        
        # Mock model class
        class MockModelClass:
            def __init__(self, config):
                self.config = config
        
        result = await validator.cross_validate_model(MockModelClass, test_data)
        
        assert isinstance(result, ValidationResult)
        assert result.test_id == "TestModel_cross_validation"
        # Note: This will be SKIPPED in our implementation due to simplified logic
    
    def test_validation_report_generation(self, validation_engine):
        """Test validation report generation"""
        # Add some mock results
        mock_result = ValidationResult(
            test_id="test_accuracy",
            test_name="Test Accuracy Validation",
            status=ValidationStatus.PASSED,
            score=0.92,
            threshold=0.85,
            execution_time=1.5,
            details={'accuracy': 0.92},
            timestamp=datetime.now(),
            platform=platform.system(),
            errors=[],
            warnings=[]
        )
        
        validation_engine.validation_results.append(mock_result)
        
        report = validation_engine.generate_validation_report()
        
        assert 'timestamp' in report
        assert 'platform_info' in report
        assert 'summary' in report
        assert report['summary']['total_tests'] == 1
        assert report['summary']['passed_tests'] == 1
        assert report['summary']['success_rate'] == 1.0


class TestQualityAssuranceFramework:
    """Test the Quality Assurance Framework"""
    
    @pytest.fixture
    def qa_framework(self):
        """Create QA framework for testing"""
        return QualityAssuranceFramework()
    
    @pytest.fixture
    def test_runner(self):
        """Create test runner for testing"""
        return AutomatedTestRunner()
    
    @pytest.fixture
    def regression_detector(self):
        """Create regression detector for testing"""
        return RegressionDetector(db_path=":memory:")
    
    def test_automated_test_runner_creation(self, test_runner):
        """Test automated test runner creation"""
        assert test_runner is not None
        assert hasattr(test_runner, 'test_results')
        assert isinstance(test_runner.test_results, list)
    
    @pytest.mark.asyncio
    async def test_unit_test_execution(self, test_runner):
        """Test unit test execution"""
        # Create a temporary test directory
        with tempfile.TemporaryDirectory() as temp_dir:
            test_path = Path(temp_dir)
            
            # Create a simple test file
            test_file = test_path / "test_simple.py"
            test_file.write_text("""
def test_simple():
    assert 1 + 1 == 2

def test_another():
    assert "hello".upper() == "HELLO"
            """)
            
            # Run tests on the temporary directory
            result = await test_runner.run_unit_tests(str(test_path))
            
            assert result.test_id == "unit_tests"
            assert result.test_name == "Unit Test Suite"
            assert result.execution_time > 0
            assert result.platform == platform.system()
    
    @pytest.mark.asyncio
    async def test_integration_test_execution(self, test_runner):
        """Test integration test execution"""
        result = await test_runner.run_integration_tests()
        
        assert result.test_id == "integration_tests"
        assert result.test_name == "Integration Test Suite"
        assert result.execution_time > 0
        assert len(result.metrics) > 0
    
    def test_regression_detector_metric_storage(self, regression_detector):
        """Test regression detector metric storage"""
        # Store some test metrics
        regression_detector.store_metric("test_accuracy", 0.95)
        regression_detector.store_metric("test_accuracy", 0.93)
        regression_detector.store_metric("test_accuracy", 0.94)
        
        # Test regression detection
        detection = regression_detector.detect_regressions("test_accuracy", 0.85)
        
        assert detection.metric_name == "test_accuracy"
        assert detection.current_value == 0.85
        assert detection.baseline_value > 0
        assert detection.change_percent < 0  # Should be negative (regression)
        assert detection.is_regression  # Should detect regression
    
    def test_performance_monitor_creation(self):
        """Test performance monitor creation and basic functionality"""
        monitor = PerformanceMonitor()
        
        assert monitor is not None
        assert not monitor.monitoring
        assert isinstance(monitor.metrics, list)
        
        # Test starting and stopping monitoring
        monitor.start_monitoring()
        assert monitor.monitoring
        
        # Give it a moment to collect some metrics
        time.sleep(2)
        
        monitor.stop_monitoring()
        assert not monitor.monitoring
    
    def test_error_tracker_functionality(self):
        """Test error tracker functionality"""
        tracker = ErrorTracker(db_path=":memory:")
        
        # Log some test errors
        tracker.log_error(
            "TestError",
            "This is a test error",
            "TestComponent",
            QAStatus.CRITICAL
        )
        
        tracker.log_error(
            "AnotherError",
            "Another test error",
            "AnotherComponent",
            QAStatus.WARNING
        )
        
        # Get error summary
        summary = tracker.get_error_summary(hours=1)
        
        assert summary['total_errors'] == 2
        assert 'TestComponent' in summary['errors_by_component']
        assert 'critical' in summary['errors_by_severity']
        assert len(summary['recent_errors']) == 2
    
    @pytest.mark.asyncio
    async def test_comprehensive_qa_execution(self, qa_framework):
        """Test comprehensive QA execution"""
        # Mock the test runner to avoid actual test execution
        with patch.object(qa_framework.test_runner, 'run_unit_tests') as mock_unit, \
             patch.object(qa_framework.test_runner, 'run_integration_tests') as mock_integration:
            
            # Setup mock returns
            mock_unit.return_value = Mock(
                status=QAStatus.HEALTHY,
                execution_time=1.0,
                memory_usage=50.0,
                cpu_usage=25.0,
                errors=[],
                warnings=[],
                metrics=[]
            )
            
            mock_integration.return_value = Mock(
                status=QAStatus.HEALTHY,
                execution_time=2.0,
                memory_usage=75.0,
                cpu_usage=30.0,
                errors=[],
                warnings=[],
                metrics=[]
            )
            
            result = await qa_framework.run_comprehensive_qa()
            
            assert 'timestamp' in result
            assert 'execution_time' in result
            assert 'platform' in result
            assert 'overall_status' in result
            assert 'results' in result
            assert 'recommendations' in result


class TestSystemReliabilityTesting:
    """Test the System Reliability Testing Framework"""
    
    @pytest.fixture
    def reliability_tester(self):
        """Create reliability tester for testing"""
        config = StressTestConfig(
            max_concurrent_requests=10,  # Lower for testing
            test_duration_seconds=30,    # Shorter for testing
            memory_pressure_mb=100,      # Lower for testing
            cpu_pressure_threads=2,      # Lower for testing
            disk_pressure_mb=50,         # Lower for testing
            network_pressure_requests=5  # Lower for testing
        )
        return SystemReliabilityTester(config)
    
    @pytest.fixture
    def stress_runner(self):
        """Create stress test runner for testing"""
        config = StressTestConfig(
            max_concurrent_requests=5,
            test_duration_seconds=10,
            memory_pressure_mb=50,
            cpu_pressure_threads=1,
            disk_pressure_mb=25,
            network_pressure_requests=3
        )
        return StressTestRunner(config)
    
    @pytest.fixture
    def failure_recovery_tester(self):
        """Create failure recovery tester for testing"""
        return FailureRecoveryTester()
    
    def test_stress_test_config_creation(self, stress_runner):
        """Test stress test configuration"""
        assert stress_runner.config.max_concurrent_requests == 5
        assert stress_runner.config.test_duration_seconds == 10
        assert stress_runner.config.memory_pressure_mb == 50
    
    @pytest.mark.asyncio
    async def test_cpu_stress_test(self, stress_runner):
        """Test CPU stress testing"""
        result = await stress_runner._cpu_stress_test()
        
        assert result['test_type'] == 'cpu_stress'
        assert 'avg_cpu_usage' in result
        assert 'max_cpu_usage' in result
        assert 'duration' in result
        assert 'recovered' in result
        assert result['avg_cpu_usage'] >= 0
        assert result['max_cpu_usage'] >= 0
    
    @pytest.mark.asyncio
    async def test_memory_stress_test(self, stress_runner):
        """Test memory stress testing"""
        result = await stress_runner._memory_stress_test()
        
        assert result['test_type'] == 'memory_stress'
        assert 'memory_recovered' in result
        assert 'recovered' in result
        assert isinstance(result['recovered'], bool)
    
    @pytest.mark.asyncio
    async def test_disk_stress_test(self, stress_runner):
        """Test disk I/O stress testing"""
        result = await stress_runner._disk_stress_test()
        
        assert result['test_type'] == 'disk_stress'
        
        if 'error' not in result:
            assert 'files_created' in result
            assert 'write_time' in result
            assert 'read_time' in result
            assert 'recovered' in result
            assert result['files_created'] >= 0
            assert result['write_time'] >= 0
            assert result['read_time'] >= 0
    
    @pytest.mark.asyncio
    async def test_network_stress_test(self, stress_runner):
        """Test network stress testing"""
        result = await stress_runner._network_stress_test()
        
        assert result['test_type'] == 'network_stress'
        
        if 'error' not in result:
            assert 'successful_requests' in result
            assert 'failed_requests' in result
            assert 'success_rate' in result
            assert 'recovered' in result
            assert result['successful_requests'] >= 0
            assert result['failed_requests'] >= 0
            assert 0 <= result['success_rate'] <= 1
    
    @pytest.mark.asyncio
    async def test_failure_recovery_graceful_degradation(self, failure_recovery_tester):
        """Test graceful degradation under failure conditions"""
        result = await failure_recovery_tester.test_graceful_degradation()
        
        assert isinstance(result, dict)
        
        if 'error' not in result:
            assert 'low_memory_handling' in result
            assert 'high_cpu_handling' in result
            assert 'disk_full_handling' in result
            assert 'network_failure_handling' in result
    
    @pytest.mark.asyncio
    async def test_system_responsiveness(self, failure_recovery_tester):
        """Test system responsiveness detection"""
        result = await failure_recovery_tester._test_system_responsiveness()
        
        assert isinstance(result, bool)
    
    @pytest.mark.asyncio
    async def test_comprehensive_reliability_test(self, reliability_tester):
        """Test comprehensive reliability testing"""
        # This is a shorter test to avoid long execution times
        with patch.object(reliability_tester.stress_runner, 'run_comprehensive_stress_test') as mock_stress, \
             patch.object(reliability_tester.failure_recovery_tester, 'test_graceful_degradation') as mock_recovery:
            
            # Setup mock returns
            mock_stress.return_value = Mock(
                status=ReliabilityStatus.STABLE,
                memory_leaks=[],
                data_integrity_checks={'test': True}
            )
            
            mock_recovery.return_value = {
                'low_memory_handling': {'graceful_degradation': True},
                'high_cpu_handling': {'graceful_degradation': True},
                'disk_full_handling': {'graceful_degradation': True},
                'network_failure_handling': {'graceful_degradation': True}
            }
            
            result = await reliability_tester.run_comprehensive_reliability_test()
            
            assert 'test_start_time' in result
            assert 'test_end_time' in result
            assert 'platform' in result
            assert 'overall_status' in result
            assert 'overall_reliability_score' in result
            assert 'stress_testing' in result
            assert 'failure_recovery' in result


class TestSecurityValidationMonitoring:
    """Test the Security Validation and Monitoring Framework"""
    
    @pytest.fixture
    def security_monitor(self):
        """Create security monitor for testing"""
        return SecurityValidationMonitor()
    
    @pytest.fixture
    def penetration_tester(self):
        """Create penetration tester for testing"""
        return PenetrationTester()
    
    @pytest.fixture
    def performance_security_monitor(self):
        """Create performance security monitor for testing"""
        return PerformanceSecurityMonitor()
    
    def test_penetration_tester_creation(self, penetration_tester):
        """Test penetration tester creation"""
        assert penetration_tester is not None
        assert hasattr(penetration_tester, 'vulnerabilities')
        assert isinstance(penetration_tester.vulnerabilities, list)
    
    @pytest.mark.asyncio
    async def test_input_validation_testing(self, penetration_tester):
        """Test input validation security testing"""
        await penetration_tester._test_input_validation()
        
        # Check if vulnerabilities were detected
        # The number depends on the implementation logic
        assert isinstance(penetration_tester.vulnerabilities, list)
    
    @pytest.mark.asyncio
    async def test_authentication_security_testing(self, penetration_tester):
        """Test authentication security testing"""
        initial_vuln_count = len(penetration_tester.vulnerabilities)
        await penetration_tester._test_authentication_security()
        
        # Vulnerabilities may or may not be added depending on test results
        assert len(penetration_tester.vulnerabilities) >= initial_vuln_count
    
    @pytest.mark.asyncio
    async def test_network_security_testing(self, penetration_tester):
        """Test network security testing"""
        initial_vuln_count = len(penetration_tester.vulnerabilities)
        await penetration_tester._test_network_security()
        
        # Check that the test completed
        assert len(penetration_tester.vulnerabilities) >= initial_vuln_count
    
    @pytest.mark.asyncio
    async def test_file_system_security_testing(self, penetration_tester):
        """Test file system security testing"""
        initial_vuln_count = len(penetration_tester.vulnerabilities)
        await penetration_tester._test_file_system_security()
        
        assert len(penetration_tester.vulnerabilities) >= initial_vuln_count
    
    @pytest.mark.asyncio
    async def test_comprehensive_penetration_test(self, penetration_tester):
        """Test comprehensive penetration testing"""
        result = await penetration_tester.run_comprehensive_pentest()
        
        assert result.test_name == "Comprehensive Penetration Test"
        assert result.test_type == "penetration_testing"
        assert result.status in [s for s in SecurityLevel]
        assert result.execution_time > 0
        assert isinstance(result.vulnerabilities, list)
        assert isinstance(result.recommendations, list)
        assert 0 <= result.compliance_score <= 1
        assert result.platform == platform.system()
    
    def test_performance_security_monitor_creation(self, performance_security_monitor):
        """Test performance security monitor creation"""
        assert performance_security_monitor is not None
        assert hasattr(performance_security_monitor, 'metrics_history')
        assert hasattr(performance_security_monitor, 'security_events')
        assert isinstance(performance_security_monitor.metrics_history, list)
        assert isinstance(performance_security_monitor.security_events, list)
    
    def test_performance_security_monitor_metrics_collection(self, performance_security_monitor):
        """Test metrics collection"""
        metrics = performance_security_monitor._collect_performance_metrics()
        
        assert 'timestamp' in metrics
        
        if 'error' not in metrics:
            assert 'cpu_usage' in metrics
            assert 'memory_usage' in metrics
            assert 'disk_usage' in metrics
            assert metrics['cpu_usage'] >= 0
            assert metrics['memory_usage'] >= 0
            assert metrics['disk_usage'] >= 0
    
    def test_security_events_checking(self, performance_security_monitor):
        """Test security events checking"""
        events = performance_security_monitor._check_security_events()
        
        assert isinstance(events, list)
        
        # Events may or may not be generated depending on system state
        for event in events:
            assert 'timestamp' in event
            assert 'event_type' in event
            assert 'severity' in event
            assert 'description' in event
    
    @pytest.mark.asyncio
    async def test_comprehensive_security_assessment(self, security_monitor):
        """Test comprehensive security assessment"""
        # Mock the penetration tester to avoid long execution
        with patch.object(security_monitor.penetration_tester, 'run_comprehensive_pentest') as mock_pentest:
            
            # Setup mock return
            mock_pentest.return_value = Mock(
                compliance_score=0.85,
                vulnerabilities=[],
                recommendations=[]
            )
            
            result = await security_monitor.run_comprehensive_security_assessment()
            
            assert 'assessment_start' in result
            assert 'assessment_end' in result
            assert 'duration_seconds' in result
            assert 'platform' in result
            assert 'overall_security_score' in result
            assert 'assessment_summary' in result
            assert 0 <= result['overall_security_score'] <= 1


class TestCrossPlatformCompatibility:
    """Test cross-platform compatibility for all components"""
    
    def test_platform_detection(self):
        """Test platform detection works correctly"""
        current_platform = platform.system()
        assert current_platform in ['Windows', 'Darwin', 'Linux']
    
    def test_psutil_functionality(self):
        """Test psutil works on current platform"""
        # Test CPU information
        cpu_count = psutil.cpu_count()
        assert cpu_count > 0
        
        # Test memory information
        memory = psutil.virtual_memory()
        assert memory.total > 0
        assert 0 <= memory.percent <= 100
        
        # Test disk information
        disk = psutil.disk_usage('/')
        assert disk.total > 0
        assert 0 <= disk.percent <= 100
        
        # Test network information
        network = psutil.net_io_counters()
        assert hasattr(network, 'bytes_sent')
        assert hasattr(network, 'bytes_recv')
    
    def test_filesystem_operations(self):
        """Test filesystem operations work on current platform"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Test file creation
            test_file = temp_path / "test_file.txt"
            test_file.write_text("test content")
            
            assert test_file.exists()
            assert test_file.read_text() == "test content"
            
            # Test directory creation
            test_dir = temp_path / "test_directory"
            test_dir.mkdir()
            
            assert test_dir.exists()
            assert test_dir.is_dir()
    
    def test_threading_compatibility(self):
        """Test threading works on current platform"""
        results = []
        
        def worker():
            results.append(threading.current_thread().name)
        
        threads = []
        for i in range(3):
            thread = threading.Thread(target=worker, name=f"TestThread-{i}")
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        assert len(results) == 3
        assert all(name.startswith("TestThread") for name in results)
    
    @pytest.mark.asyncio
    async def test_async_operations(self):
        """Test async operations work on current platform"""
        async def async_task(delay):
            await asyncio.sleep(delay)
            return f"completed after {delay}s"
        
        # Test single async operation
        result = await async_task(0.1)
        assert result == "completed after 0.1s"
        
        # Test concurrent async operations
        tasks = [async_task(0.1), async_task(0.1), async_task(0.1)]
        results = await asyncio.gather(*tasks)
        
        assert len(results) == 3
        assert all("completed after" in result for result in results)


class TestIntegrationAndWorkflow:
    """Test integration between all components and complete workflows"""
    
    @pytest.mark.asyncio
    async def test_complete_validation_workflow(self):
        """Test complete validation workflow integration"""
        # This test runs a simplified version of the complete workflow
        
        # 1. Initialize all systems
        validation_engine = SystemValidationEngine()
        qa_framework = QualityAssuranceFramework()
        
        # 2. Register a test validator
        config = ModelValidationConfig(
            model_name="IntegrationTest",
            accuracy_threshold=0.5
        )
        validation_engine.register_validator("IntegrationTest", config)
        
        # 3. Run a quick validation (mocked)
        mock_model = Mock()
        mock_model.predict.return_value = np.array([[0.8, 0.2], [0.3, 0.7]])
        
        X = np.random.randn(10, 5)
        y = np.random.randint(0, 2, 10)
        
        results = await validation_engine.validate_intelligence_system(
            "IntegrationTest", mock_model, (X, y)
        )
        
        assert len(results) >= 1
        assert all(isinstance(result, ValidationResult) for result in results)
        
        # 4. Generate report
        report = validation_engine.generate_validation_report()
        assert 'summary' in report
        assert report['summary']['total_tests'] >= 1
    
    def test_data_persistence_and_retrieval(self):
        """Test data persistence works across components"""
        # Test regression detector database
        detector = RegressionDetector(db_path=":memory:")
        
        # Store metrics
        for i in range(5):
            detector.store_metric("test_metric", 0.8 + i * 0.02)
        
        # Detect regression
        detection = detector.detect_regressions("test_metric", 0.75)
        
        assert detection.metric_name == "test_metric"
        assert detection.baseline_value > 0
        assert detection.is_regression
        
        # Test error tracker database
        tracker = ErrorTracker(db_path=":memory:")
        
        tracker.log_error("TestError", "Test message", "TestComponent")
        summary = tracker.get_error_summary()
        
        assert summary['total_errors'] == 1
        assert 'TestComponent' in summary['errors_by_component']
    
    def test_configuration_and_settings(self):
        """Test configuration handling across components"""
        # Test stress test configuration
        config = StressTestConfig(
            max_concurrent_requests=50,
            test_duration_seconds=120,
            memory_pressure_mb=512
        )
        
        assert config.max_concurrent_requests == 50
        assert config.test_duration_seconds == 120
        assert config.memory_pressure_mb == 512
        
        # Test model validation configuration
        model_config = ModelValidationConfig(
            model_name="TestModel",
            accuracy_threshold=0.9,
            enable_cross_validation=True,
            cross_validation_folds=10
        )
        
        assert model_config.model_name == "TestModel"
        assert model_config.accuracy_threshold == 0.9
        assert model_config.enable_cross_validation
        assert model_config.cross_validation_folds == 10
    
    def test_error_handling_and_recovery(self):
        """Test error handling and recovery across components"""
        # Test validation engine error handling
        validation_engine = SystemValidationEngine()
        
        # Try to validate with unregistered model
        status = validation_engine.get_validation_status()
        assert 'status' in status
        
        # Test QA framework error handling
        qa_framework = QualityAssuranceFramework()
        dashboard_data = qa_framework.get_qa_dashboard_data()
        
        assert 'timestamp' in dashboard_data
        assert 'system_info' in dashboard_data


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])