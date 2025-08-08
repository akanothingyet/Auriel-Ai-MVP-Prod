"""
Comprehensive Test Suite for Performance Optimization Engine - Checkpoint 2.3
==============================================================================

Cross-platform testing for all performance optimization components
including Linux, Windows, macOS, and mobile GUI testing.
"""

import unittest
import asyncio
import time
import threading
import tempfile
import shutil
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import numpy as np
import torch

# Test imports
try:
    from backend.agents.ai_ml.performance_optimization.performance_optimization_engine import (
        PerformanceOptimizationEngine, OptimizationStrategy, ResourceType
    )
    from backend.agents.ai_ml.performance_optimization.resource_monitor import ResourceMonitor
    from backend.agents.ai_ml.performance_optimization.bottleneck_detector import BottleneckDetector
    from backend.agents.ai_ml.performance_optimization.dynamic_allocator import DynamicResourceAllocator
    from backend.agents.ai_ml.performance_optimization.intelligent_cache import IntelligentCacheManager
    from backend.agents.ai_ml.performance_optimization.load_balancer import LoadBalancer
    from backend.agents.ai_ml.performance_optimization.usage_learner import UsagePatternLearner
    from backend.agents.ai_ml.performance_optimization.performance_forecaster import PerformanceForecaster
    from backend.agents.ai_ml.performance_optimization.security.secure_performance_optimizer import SecurePerformanceOptimizer
    PERFORMANCE_OPTIMIZATION_AVAILABLE = True
except ImportError as e:
    print(f"Performance optimization components not available for testing: {e}")
    PERFORMANCE_OPTIMIZATION_AVAILABLE = False


class TestPerformanceOptimizationEngine(unittest.TestCase):
    """Test the main Performance Optimization Engine."""
    
    def setUp(self):
        """Set up test environment."""
        if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
            self.skipTest("Performance optimization components not available")
        
        self.engine = PerformanceOptimizationEngine()
    
    def tearDown(self):
        """Clean up test environment."""
        if hasattr(self, 'engine') and self.engine:
            self.engine.cleanup()
    
    def test_engine_initialization(self):
        """Test engine initialization."""
        self.assertIsNotNone(self.engine)
        self.assertIsNotNone(self.engine.config)
        self.assertEqual(self.engine.current_strategy, OptimizationStrategy.BALANCED)
        self.assertFalse(self.engine.is_running)
    
    def test_start_stop_optimization(self):
        """Test starting and stopping optimization."""
        # Test start
        result = self.engine.start_optimization()
        self.assertTrue(result)
        self.assertTrue(self.engine.is_running)
        
        # Test stop
        result = self.engine.stop_optimization()
        self.assertTrue(result)
        self.assertFalse(self.engine.is_running)
    
    def test_strategy_setting(self):
        """Test setting optimization strategies."""
        strategies = [
            OptimizationStrategy.CONSERVATIVE,
            OptimizationStrategy.BALANCED,
            OptimizationStrategy.AGGRESSIVE
        ]
        
        for strategy in strategies:
            result = self.engine.set_optimization_strategy(strategy)
            self.assertTrue(result)
            self.assertEqual(self.engine.current_strategy, strategy)
    
    def test_performance_metrics_collection(self):
        """Test performance metrics collection."""
        performance = self.engine.get_current_performance()
        self.assertIsInstance(performance, dict)
        
        # Check for required keys
        expected_keys = ['cpu_usage', 'memory_usage', 'gpu_usage', 'is_running']
        for key in expected_keys:
            self.assertIn(key, performance)
    
    def test_optimization_history(self):
        """Test optimization history tracking."""
        history = self.engine.get_optimization_history()
        self.assertIsInstance(history, list)
    
    def test_bottleneck_analysis(self):
        """Test bottleneck analysis."""
        analysis = self.engine.get_bottleneck_analysis()
        self.assertIsInstance(analysis, list)
    
    def test_performance_forecast(self):
        """Test performance forecasting."""
        forecast = self.engine.get_performance_forecast(24)
        self.assertIsInstance(forecast, dict)


class TestResourceMonitor(unittest.TestCase):
    """Test the Resource Monitor component."""
    
    def setUp(self):
        """Set up test environment."""
        if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
            self.skipTest("Performance optimization components not available")
        
        self.monitor = ResourceMonitor()
    
    def tearDown(self):
        """Clean up test environment."""
        if hasattr(self, 'monitor') and self.monitor:
            self.monitor.cleanup()
    
    def test_monitor_initialization(self):
        """Test monitor initialization."""
        self.assertIsNotNone(self.monitor)
        self.assertFalse(self.monitor.is_monitoring)
        self.assertIn(self.monitor.platform, ['windows', 'darwin', 'linux'])
    
    def test_start_stop_monitoring(self):
        """Test starting and stopping monitoring."""
        # Test start
        result = self.monitor.start_monitoring()
        self.assertTrue(result)
        self.assertTrue(self.monitor.is_monitoring)
        
        # Wait a moment for monitoring to start
        time.sleep(1)
        
        # Test stop
        result = self.monitor.stop_monitoring()
        self.assertTrue(result)
        self.assertFalse(self.monitor.is_monitoring)
    
    def test_resource_usage_methods(self):
        """Test resource usage retrieval methods."""
        # Test CPU usage
        cpu_usage = self.monitor.get_cpu_usage()
        self.assertIsInstance(cpu_usage, float)
        self.assertGreaterEqual(cpu_usage, 0.0)
        self.assertLessEqual(cpu_usage, 100.0)
        
        # Test memory usage
        memory_usage = self.monitor.get_memory_usage()
        self.assertIsInstance(memory_usage, float)
        self.assertGreaterEqual(memory_usage, 0.0)
        self.assertLessEqual(memory_usage, 100.0)
        
        # Test GPU usage
        gpu_usage = self.monitor.get_gpu_usage()
        self.assertIsInstance(gpu_usage, float)
        self.assertGreaterEqual(gpu_usage, 0.0)
    
    def test_task_tracking(self):
        """Test task tracking functionality."""
        task_id = "test_task_1"
        
        # Track task start
        self.monitor.track_task_start(task_id)
        active_tasks = self.monitor.get_active_tasks()
        self.assertEqual(active_tasks, 1)
        
        # Track task end
        time.sleep(0.1)  # Simulate processing time
        self.monitor.track_task_end(task_id, success=True)
        active_tasks = self.monitor.get_active_tasks()
        self.assertEqual(active_tasks, 0)
        
        # Check processing time was recorded
        avg_time = self.monitor.get_average_processing_time()
        self.assertGreater(avg_time, 0)
    
    def test_system_info(self):
        """Test system information retrieval."""
        system_info = self.monitor.get_system_info()
        self.assertIsInstance(system_info, dict)
        
        expected_keys = ['platform', 'cpu_count', 'memory_total', 'monitoring_active']
        for key in expected_keys:
            self.assertIn(key, system_info)


class TestBottleneckDetector(unittest.TestCase):
    """Test the Bottleneck Detector component."""
    
    def setUp(self):
        """Set up test environment."""
        if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
            self.skipTest("Performance optimization components not available")
        
        self.detector = BottleneckDetector()
    
    def tearDown(self):
        """Clean up test environment."""
        if hasattr(self, 'detector') and self.detector:
            self.detector.cleanup()
    
    def test_detector_initialization(self):
        """Test detector initialization."""
        self.assertIsNotNone(self.detector)
        self.assertIsNotNone(self.detector.analyzer_network)
        self.assertFalse(self.detector.is_trained)
    
    def test_bottleneck_analysis_with_insufficient_data(self):
        """Test bottleneck analysis with insufficient data."""
        # Create mock metrics
        mock_metrics = []
        for i in range(3):  # Less than required minimum
            mock_metric = Mock()
            mock_metric.cpu_percent = 50.0
            mock_metric.memory_percent = 60.0
            mock_metric.gpu_percent = 30.0
            mock_metric.disk_io_read = 10.0
            mock_metric.disk_io_write = 5.0
            mock_metric.network_io_sent = 1.0
            mock_metric.network_io_recv = 2.0
            mock_metrics.append(mock_metric)
        
        bottlenecks = self.detector.analyze_bottlenecks(mock_metrics)
        self.assertIsInstance(bottlenecks, list)
    
    def test_bottleneck_analysis_with_sufficient_data(self):
        """Test bottleneck analysis with sufficient data."""
        # Create mock metrics simulating high CPU usage
        mock_metrics = []
        for i in range(10):
            mock_metric = Mock()
            mock_metric.cpu_percent = 95.0  # High CPU usage
            mock_metric.memory_percent = 40.0
            mock_metric.gpu_percent = 20.0
            mock_metric.disk_io_read = 10.0
            mock_metric.disk_io_write = 5.0
            mock_metric.network_io_sent = 1.0
            mock_metric.network_io_recv = 2.0
            mock_metrics.append(mock_metric)
        
        bottlenecks = self.detector.analyze_bottlenecks(mock_metrics)
        self.assertIsInstance(bottlenecks, list)
        
        # Should detect CPU bottleneck
        if bottlenecks:
            self.assertTrue(any('cpu' in str(b.resource_type).lower() for b in bottlenecks))


class TestDynamicResourceAllocator(unittest.TestCase):
    """Test the Dynamic Resource Allocator component."""
    
    def setUp(self):
        """Set up test environment."""
        if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
            self.skipTest("Performance optimization components not available")
        
        self.allocator = DynamicResourceAllocator()
    
    def tearDown(self):
        """Clean up test environment."""
        if hasattr(self, 'allocator') and self.allocator:
            self.allocator.cleanup()
    
    def test_allocator_initialization(self):
        """Test allocator initialization."""
        self.assertIsNotNone(self.allocator)
        self.assertIsNotNone(self.allocator.resource_pool)
        self.assertFalse(self.allocator.is_running)
    
    def test_start_stop_allocator(self):
        """Test starting and stopping allocator."""
        # Test start
        result = self.allocator.start_allocator()
        self.assertTrue(result)
        self.assertTrue(self.allocator.is_running)
        
        # Test stop
        result = self.allocator.stop_allocator()
        self.assertTrue(result)
        self.assertFalse(self.allocator.is_running)
    
    def test_worker_management(self):
        """Test worker addition and removal."""
        # Add worker
        result = self.allocator.add_worker(
            node_id="test_worker",
            capacity=100.0,
            max_tasks=5,
            capabilities=["test_capability"]
        )
        self.assertTrue(result)
        self.assertIn("test_worker", self.allocator.workers)
        
        # Remove worker
        result = self.allocator.remove_worker("test_worker")
        self.assertTrue(result)
        self.assertNotIn("test_worker", self.allocator.workers)
    
    def test_allocation_status(self):
        """Test allocation status retrieval."""
        status = self.allocator.get_allocation_status()
        self.assertIsInstance(status, dict)
        
        expected_keys = ['strategy', 'active_allocations', 'queue_length', 'resource_pool']
        for key in expected_keys:
            self.assertIn(key, status)


class TestIntelligentCacheManager(unittest.TestCase):
    """Test the Intelligent Cache Manager component."""
    
    def setUp(self):
        """Set up test environment."""
        if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
            self.skipTest("Performance optimization components not available")
        
        self.cache = IntelligentCacheManager(max_size_mb=10)  # Small cache for testing
    
    def tearDown(self):
        """Clean up test environment."""
        if hasattr(self, 'cache') and self.cache:
            self.cache.cleanup()
    
    def test_cache_initialization(self):
        """Test cache initialization."""
        self.assertIsNotNone(self.cache)
        self.assertEqual(self.cache.max_size_bytes, 10 * 1024 * 1024)
        self.assertTrue(self.cache.is_optimizing)
    
    def test_cache_operations(self):
        """Test basic cache operations."""
        # Test put operation
        result = self.cache.put("test_key", "test_value")
        self.assertTrue(result)
        
        # Test get operation
        value = self.cache.get("test_key")
        self.assertEqual(value, "test_value")
        
        # Test delete operation
        result = self.cache.delete("test_key")
        self.assertTrue(result)
        
        # Verify deletion
        value = self.cache.get("test_key")
        self.assertIsNone(value)
    
    def test_cache_expiry(self):
        """Test cache expiry functionality."""
        # Put item with TTL
        result = self.cache.put("expiry_key", "expiry_value", ttl_seconds=1)
        self.assertTrue(result)
        
        # Verify item exists
        value = self.cache.get("expiry_key")
        self.assertEqual(value, "expiry_value")
        
        # Wait for expiry
        time.sleep(1.5)
        
        # Verify item expired
        value = self.cache.get("expiry_key")
        self.assertIsNone(value)
    
    def test_cache_statistics(self):
        """Test cache statistics."""
        # Add some items
        self.cache.put("stats_key1", "value1")
        self.cache.put("stats_key2", "value2")
        
        # Get statistics
        stats = self.cache.get_cache_stats()
        self.assertIsInstance(stats, dict)
        
        expected_keys = ['total_entries', 'hit_rate', 'miss_rate', 'current_policy']
        for key in expected_keys:
            self.assertIn(key, stats)


class TestUsagePatternLearner(unittest.TestCase):
    """Test the Usage Pattern Learner component."""
    
    def setUp(self):
        """Set up test environment."""
        if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
            self.skipTest("Performance optimization components not available")
        
        self.learner = UsagePatternLearner()
    
    def tearDown(self):
        """Clean up test environment."""
        if hasattr(self, 'learner') and self.learner:
            self.learner.cleanup()
    
    def test_learner_initialization(self):
        """Test learner initialization."""
        self.assertIsNotNone(self.learner)
        self.assertIsNotNone(self.learner.network)
        self.assertFalse(self.learner.is_fitted)
    
    def test_pattern_learning(self):
        """Test pattern learning with mock data."""
        # Create mock metrics
        mock_metrics = []
        for i in range(50):
            mock_metric = Mock()
            mock_metric.cpu_percent = 50.0 + (i % 20)
            mock_metric.memory_percent = 60.0 + (i % 15)
            mock_metric.gpu_percent = 30.0 + (i % 10)
            mock_metric.active_tasks = i % 5
            mock_metrics.append(mock_metric)
        
        # Update patterns
        result = self.learner.update_patterns(mock_metrics)
        self.assertTrue(result)
    
    def test_feature_extraction(self):
        """Test feature extraction."""
        # Create mock metrics
        mock_metrics = []
        for i in range(5):
            mock_metric = Mock()
            mock_metric.cpu_percent = 50.0
            mock_metric.memory_percent = 60.0
            mock_metric.gpu_percent = 30.0
            mock_metric.active_tasks = 2
            mock_metrics.append(mock_metric)
        
        features = self.learner.extract_features(mock_metrics)
        self.assertIsNotNone(features)
        self.assertEqual(len(features), 32)  # Expected feature dimension
    
    def test_learned_patterns_retrieval(self):
        """Test learned patterns retrieval."""
        patterns = self.learner.get_learned_patterns()
        self.assertIsInstance(patterns, dict)
        
        expected_keys = ['patterns', 'total_patterns', 'is_trained']
        for key in expected_keys:
            self.assertIn(key, patterns)


class TestSecurePerformanceOptimizer(unittest.TestCase):
    """Test the Secure Performance Optimizer component."""
    
    def setUp(self):
        """Set up test environment."""
        if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
            self.skipTest("Performance optimization components not available")
        
        self.security = SecurePerformanceOptimizer()
    
    def tearDown(self):
        """Clean up test environment."""
        if hasattr(self, 'security') and self.security:
            self.security.cleanup()
    
    def test_security_initialization(self):
        """Test security system initialization."""
        self.assertIsNotNone(self.security)
        self.assertIsNotNone(self.security.api_key)
        self.assertTrue(self.security.monitoring_enabled)
    
    def test_authentication(self):
        """Test authentication functionality."""
        # Test with correct API key
        auth_result, session_token = self.security.authenticate_request(
            self.security.api_key, "test_user", "127.0.0.1"
        )
        self.assertTrue(auth_result)
        self.assertIsNotNone(session_token)
        
        # Test with incorrect API key
        auth_result, _ = self.security.authenticate_request(
            "wrong_key", "test_user", "127.0.0.1"
        )
        self.assertFalse(auth_result)
    
    def test_session_validation(self):
        """Test session validation."""
        # Create valid session
        auth_result, session_token = self.security.authenticate_request(
            self.security.api_key, "test_user", "127.0.0.1"
        )
        self.assertTrue(auth_result)
        
        # Validate session
        valid = self.security.validate_session(session_token, "127.0.0.1")
        self.assertTrue(valid)
        
        # Test invalid session
        invalid = self.security.validate_session("invalid_token", "127.0.0.1")
        self.assertFalse(invalid)
    
    def test_rate_limiting(self):
        """Test rate limiting functionality."""
        source_ip = "192.168.1.100"
        
        # Test normal requests
        for i in range(5):
            allowed, _ = self.security.check_rate_limit(source_ip, "default")
            self.assertTrue(allowed)
    
    def test_input_validation(self):
        """Test input validation."""
        # Test valid operation
        valid, _ = self.security.validate_input(
            {"test": "data"}, "get_performance_status", "127.0.0.1"
        )
        self.assertTrue(valid)
        
        # Test invalid operation
        invalid, _ = self.security.validate_input(
            {}, "invalid_operation", "127.0.0.1"
        )
        self.assertFalse(invalid)
    
    def test_security_status(self):
        """Test security status retrieval."""
        status = self.security.get_security_status()
        self.assertIsInstance(status, dict)
        
        expected_keys = ['active_sessions', 'blocked_ips', 'total_security_events']
        for key in expected_keys:
            self.assertIn(key, status)


class TestCrossPlatformCompatibility(unittest.TestCase):
    """Test cross-platform compatibility."""
    
    def setUp(self):
        """Set up test environment."""
        if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
            self.skipTest("Performance optimization components not available")
    
    def test_platform_detection(self):
        """Test platform detection."""
        from backend.core.platform.detector import PlatformDetector
        detector = PlatformDetector()
        
        # Platform should be detected
        self.assertIsNotNone(detector.current_platform)
        self.assertIn(detector.current_platform.value, ['windows', 'darwin', 'linux'])
    
    def test_resource_monitor_cross_platform(self):
        """Test resource monitor on current platform."""
        monitor = ResourceMonitor()
        
        # Basic functionality should work on all platforms
        system_info = monitor.get_system_info()
        self.assertIsInstance(system_info, dict)
        self.assertIn('platform', system_info)
        
        monitor.cleanup()
    
    def test_gpu_detection_cross_platform(self):
        """Test GPU detection across platforms."""
        allocator = DynamicResourceAllocator()
        
        # GPU detection should work (even if no GPUs found)
        status = allocator.get_allocation_status()
        self.assertIsInstance(status, dict)
        self.assertIn('resource_pool', status)
        
        allocator.cleanup()


class TestPerformanceOptimizationGUI(unittest.TestCase):
    """Test Performance Optimization GUI components."""
    
    def setUp(self):
        """Set up test environment."""
        if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
            self.skipTest("Performance optimization components not available")
    
    @patch('src.gui.app_integrated_performance_optimization.initialize_performance_optimization')
    def test_gui_initialization(self, mock_init):
        """Test GUI initialization."""
        mock_init.return_value = True
        
        # Import should work
        from backend.gui.app_integrated_performance_optimization import app
        self.assertIsNotNone(app)
    
    def test_gui_responsiveness_mobile(self):
        """Test GUI responsiveness for mobile devices."""
        # This would be tested with selenium or similar tools in a real environment
        # For now, we just verify the template exists
        import os
        template_path = "/mnt/c/Users/Tony/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp/src/gui/templates/performance_optimization_dashboard.html"
        
        if os.path.exists(template_path):
            with open(template_path, 'r') as f:
                content = f.read()
                
            # Check for responsive design elements
            self.assertIn('viewport', content)
            self.assertIn('mobile', content.lower())
            self.assertIn('@media', content)


class TestIntegrationWithAIOrchestration(unittest.TestCase):
    """Test integration with AI Orchestration Engine."""
    
    def setUp(self):
        """Set up test environment."""
        if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
            self.skipTest("Performance optimization components not available")
    
    def test_orchestration_integration(self):
        """Test integration with AI orchestration."""
        try:
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine, AISystemType
            
            # Check that performance optimization is included
            self.assertIn(AISystemType.PERFORMANCE_OPTIMIZATION, AISystemType)
            
        except ImportError:
            self.skipTest("AI Orchestration Engine not available")


def create_test_suite():
    """Create comprehensive test suite."""
    test_suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestPerformanceOptimizationEngine,
        TestResourceMonitor,
        TestBottleneckDetector,
        TestDynamicResourceAllocator,
        TestIntelligentCacheManager,
        TestUsagePatternLearner,
        TestSecurePerformanceOptimizer,
        TestCrossPlatformCompatibility,
        TestPerformanceOptimizationGUI,
        TestIntegrationWithAIOrchestration
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    return test_suite


if __name__ == '__main__':
    # Run comprehensive test suite
    print("Running Performance Optimization Engine Test Suite")
    print("=" * 60)
    
    if not PERFORMANCE_OPTIMIZATION_AVAILABLE:
        print("WARNING: Performance optimization components not available")
        print("Please ensure all dependencies are installed")
        exit(1)
    
    # Create and run test suite
    suite = create_test_suite()
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun) * 100:.1f}%")
    
    if result.failures:
        print("\nFAILURES:")
        for test, traceback in result.failures:
            print(f"- {test}")
    
    if result.errors:
        print("\nERRORS:")
        for test, traceback in result.errors:
            print(f"- {test}")
    
    # Exit with appropriate code
    exit(0 if result.wasSuccessful() else 1)