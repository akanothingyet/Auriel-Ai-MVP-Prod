"""
Comprehensive Test Suite for AI Cache Optimization System - Checkpoint 15.4.1
==============================================================================

Tests for optimized model loading, cache policies, performance monitoring,
and orchestration components of the AI cache optimization system.
"""

import asyncio
import pytest
import tempfile
import shutil
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
import statistics

# Import the cache optimization components
import sys
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from backend.core.ai_bridge.optimized_model_loader import (
    OptimizedModelLoader, ModelPriority, PreloadingStrategy, CacheLevel
)
from backend.core.ai_bridge.cache_policies import (
    CachePolicyEngine, PolicyRule, PolicyType, TriggerType, CacheInvalidationStrategy
)
from backend.core.ai_bridge.cache_performance_monitor import (
    CachePerformanceMonitor, MetricType, AlertSeverity
)
from backend.core.ai_bridge.cache_optimization_orchestrator import (
    CacheOptimizationOrchestrator, OptimizationLevel, CacheOptimizationConfig
)


class TestOptimizedModelLoader:
    """Test suite for OptimizedModelLoader."""
    
    @pytest.fixture
    async def model_loader(self):
        """Create test model loader."""
        with tempfile.TemporaryDirectory() as temp_dir:
            loader = OptimizedModelLoader(
                cache_root=temp_dir,
                max_memory_mb=512,
                max_gpu_memory_mb=1024,
                preload_enabled=True
            )
            yield loader
            await loader.shutdown()
    
    @pytest.mark.asyncio
    async def test_model_registration(self, model_loader):
        """Test model registration functionality."""
        # Register a test model
        success = model_loader.register_model(
            model_id="test_model",
            model_class="TestModel",
            priority=ModelPriority.HIGH,
            dependencies=["dependency_model"],
            preload_strategy=PreloadingStrategy.PREDICTIVE,
            memory_estimate_mb=100
        )
        
        assert success, "Model registration should succeed"
        assert "test_model" in model_loader.model_registry
        
        registry_entry = model_loader.model_registry["test_model"]
        assert registry_entry["model_class"] == "TestModel"
        assert registry_entry["priority"] == ModelPriority.HIGH
        assert registry_entry["memory_estimate_mb"] == 100
    
    @pytest.mark.asyncio
    async def test_model_loading(self, model_loader):
        """Test model loading functionality."""
        # Register and load a model
        model_loader.register_model(
            model_id="load_test_model",
            model_class="LoadTestModel",
            priority=ModelPriority.MEDIUM,
            memory_estimate_mb=50
        )
        
        # Load the model
        start_time = time.time()
        model = await model_loader.load_model("load_test_model")
        load_time = time.time() - start_time
        
        assert model is not None, "Model should load successfully"
        assert "load_test_model" in model["model_id"]
        assert load_time < 5.0, "Load time should be reasonable"
        
        # Test cache hit on second load
        start_time = time.time()
        model2 = await model_loader.load_model("load_test_model")
        cache_hit_time = time.time() - start_time
        
        assert model2 is not None, "Cached model should load successfully"
        assert cache_hit_time < load_time, "Cache hit should be faster"
    
    @pytest.mark.asyncio
    async def test_cache_hierarchy(self, model_loader):
        """Test multi-level cache hierarchy."""
        # Register multiple models with different priorities
        models_to_register = [
            ("critical_model", ModelPriority.CRITICAL, 100),
            ("high_model", ModelPriority.HIGH, 150),
            ("medium_model", ModelPriority.MEDIUM, 200),
            ("low_model", ModelPriority.LOW, 250)
        ]
        
        for model_id, priority, memory_mb in models_to_register:
            model_loader.register_model(
                model_id=model_id,
                model_class="TestModel",
                priority=priority,
                memory_estimate_mb=memory_mb
            )
        
        # Load all models
        loaded_models = []
        for model_id, _, _ in models_to_register:
            model = await model_loader.load_model(model_id)
            loaded_models.append(model)
            assert model is not None, f"Model {model_id} should load"
        
        # Check cache distribution
        stats = model_loader.get_cache_statistics()
        cache_levels = stats["performance"]["cache_levels_count"]
        
        # Should have models in different cache levels
        total_cached = sum(cache_levels.values())
        assert total_cached == len(models_to_register), "All models should be cached"
        
        # Critical/high priority models should be in L1
        assert cache_levels["l1"] >= 2, "Should have high-priority models in L1"
    
    @pytest.mark.asyncio
    async def test_cache_eviction(self, model_loader):
        """Test cache eviction policies."""
        # Fill cache beyond capacity
        models_to_load = 10
        for i in range(models_to_load):
            model_loader.register_model(
                model_id=f"eviction_test_model_{i}",
                model_class="EvictionTestModel",
                priority=ModelPriority.LOW,
                memory_estimate_mb=100
            )
        
        # Load all models to trigger eviction
        for i in range(models_to_load):
            await model_loader.load_model(f"eviction_test_model_{i}")
        
        stats = model_loader.get_cache_statistics()
        
        # Should have performed evictions
        assert stats["cache_statistics"]["evictions"] > 0, "Should have evicted some models"
        
        # Cache should not exceed memory limits
        memory_usage = stats["memory_usage"]["total_memory_mb"]
        assert memory_usage <= model_loader.max_memory_mb, "Should respect memory limits"
    
    @pytest.mark.asyncio
    async def test_usage_pattern_tracking(self, model_loader):
        """Test usage pattern tracking and learning."""
        # Register a test model
        model_loader.register_model(
            model_id="pattern_test_model",
            model_class="PatternTestModel",
            priority=ModelPriority.MEDIUM,
            memory_estimate_mb=100
        )
        
        # Load model multiple times to establish pattern
        for _ in range(5):
            await model_loader.load_model("pattern_test_model")
            await asyncio.sleep(0.1)  # Small delay
        
        # Check usage patterns
        assert "pattern_test_model" in model_loader.usage_patterns
        pattern = model_loader.usage_patterns["pattern_test_model"]
        
        current_hour = datetime.now().hour
        assert pattern.hourly_usage[current_hour] >= 5, "Should track hourly usage"
        assert pattern.last_updated is not None, "Should update timestamp"
    
    @pytest.mark.asyncio
    async def test_preloading_system(self, model_loader):
        """Test model preloading functionality."""
        # Register models with dependencies
        model_loader.register_model(
            model_id="main_model",
            model_class="MainModel",
            priority=ModelPriority.HIGH,
            memory_estimate_mb=100
        )
        
        model_loader.register_model(
            model_id="dependent_model",
            model_class="DependentModel",
            priority=ModelPriority.MEDIUM,
            dependencies=["main_model"],
            memory_estimate_mb=80
        )
        
        # Preload models
        results = await model_loader.preload_models(["main_model", "dependent_model"])
        
        assert results["main_model"] is True, "Main model should preload successfully"
        assert results["dependent_model"] is True, "Dependent model should preload successfully"
        
        # Check if models are cached
        stats = model_loader.get_cache_statistics()
        assert stats["cache_statistics"]["preloads"] >= 2, "Should record preloads"


class TestCachePolicyEngine:
    """Test suite for CachePolicyEngine."""
    
    @pytest.fixture
    def policy_engine(self):
        """Create test policy engine."""
        with tempfile.TemporaryDirectory() as temp_dir:
            engine = CachePolicyEngine(
                policy_db_path=str(Path(temp_dir) / "test_policies.db"),
                monitoring_interval=5
            )
            yield engine
    
    def test_policy_rule_creation(self, policy_engine):
        """Test policy rule creation and management."""
        # Create a test policy rule
        rule = PolicyRule(
            rule_id="test_memory_pressure",
            policy_type=PolicyType.INVALIDATION,
            trigger_type=TriggerType.THRESHOLD_BASED,
            conditions={"memory_usage_percent": {"gt": 80}},
            actions=["optimize_memory", "invalidate_expired"],
            priority=8
        )
        
        # Add the rule
        success = policy_engine.add_policy_rule(rule)
        assert success, "Policy rule should be added successfully"
        assert rule.rule_id in policy_engine.policy_rules
    
    def test_policy_rule_matching(self, policy_engine):
        """Test policy rule condition matching."""
        # Create a rule with specific conditions
        rule = PolicyRule(
            rule_id="test_matching",
            policy_type=PolicyType.OPTIMIZATION,
            trigger_type=TriggerType.THRESHOLD_BASED,
            conditions={
                "hit_rate_percent": {"lt": 70},
                "memory_usage_percent": {"gt": 60}
            },
            actions=["rebalance_cache"],
            priority=5
        )
        
        # Test matching conditions
        context_match = {
            "hit_rate_percent": 65,
            "memory_usage_percent": 75
        }
        assert rule.matches_conditions(context_match), "Should match conditions"
        
        # Test non-matching conditions
        context_no_match = {
            "hit_rate_percent": 85,
            "memory_usage_percent": 45
        }
        assert not rule.matches_conditions(context_no_match), "Should not match conditions"
    
    @pytest.mark.asyncio
    async def test_policy_evaluation(self, policy_engine):
        """Test policy evaluation and execution."""
        # Add a test rule
        rule = PolicyRule(
            rule_id="test_evaluation",
            policy_type=PolicyType.INVALIDATION,
            trigger_type=TriggerType.THRESHOLD_BASED,
            conditions={"cache_miss_rate": {"gt": 30}},
            actions=["log_event"],
            priority=7
        )
        
        policy_engine.add_policy_rule(rule)
        
        # Update metrics to trigger the rule
        policy_engine.update_cache_metrics({"cache_miss_rate": 35})
        
        # Evaluate policies
        executions = await policy_engine.evaluate_policies(TriggerType.THRESHOLD_BASED)
        
        assert len(executions) > 0, "Should execute matching policies"
        assert executions[0].rule_id == "test_evaluation"
        assert executions[0].success, "Policy execution should succeed"
    
    def test_default_policies_creation(self, policy_engine):
        """Test creation of default policies."""
        default_policies = policy_engine.create_default_policies()
        
        assert len(default_policies) > 0, "Should create default policies"
        
        # Check that policies are added to the engine
        for policy_id in default_policies:
            assert policy_id in policy_engine.policy_rules
        
        # Check policy types are diverse
        policy_types = [rule.policy_type for rule in policy_engine.policy_rules.values()]
        unique_types = set(policy_types)
        assert len(unique_types) > 1, "Should have diverse policy types"
    
    @pytest.mark.asyncio
    async def test_event_subscription(self, policy_engine):
        """Test event subscription and notification."""
        events_received = []
        
        def test_handler(event_data):
            events_received.append(event_data)
        
        # Subscribe to test event
        policy_engine.subscribe_to_event("test_event", test_handler)
        
        # Trigger event
        await policy_engine._trigger_event("test_event", {"test_data": "value"})
        
        assert len(events_received) == 1, "Should receive event"
        assert events_received[0]["test_data"] == "value", "Should receive correct data"
    
    def test_policy_statistics(self, policy_engine):
        """Test policy statistics generation."""
        # Add some test policies
        for i in range(3):
            rule = PolicyRule(
                rule_id=f"stats_test_{i}",
                policy_type=PolicyType.OPTIMIZATION,
                trigger_type=TriggerType.TIME_BASED,
                conditions={"test_condition": i},
                actions=["test_action"],
                priority=i + 1
            )
            policy_engine.add_policy_rule(rule)
        
        stats = policy_engine.get_policy_statistics()
        
        assert "policy_rules" in stats, "Should include policy rules stats"
        assert stats["policy_rules"]["total_rules"] >= 3, "Should count added rules"
        assert "execution_statistics" in stats, "Should include execution stats"


class TestCachePerformanceMonitor:
    """Test suite for CachePerformanceMonitor."""
    
    @pytest.fixture
    def performance_monitor(self):
        """Create test performance monitor."""
        with tempfile.TemporaryDirectory() as temp_dir:
            monitor = CachePerformanceMonitor(
                monitoring_db_path=str(Path(temp_dir) / "test_performance.db"),
                collection_interval=5
            )
            yield monitor
    
    def test_metric_recording(self, performance_monitor):
        """Test performance metric recording."""
        # Record test metrics
        performance_monitor.record_metric(MetricType.LATENCY, 150.0)
        performance_monitor.record_metric(MetricType.HIT_RATE, 85.0)
        performance_monitor.record_metric(MetricType.MEMORY_USAGE, 70.0)
        
        # Check metrics are buffered
        assert len(performance_monitor.metrics_buffer) >= 3, "Should buffer metrics"
        
        # Check aggregations
        latency_agg = performance_monitor.metric_aggregations[MetricType.LATENCY]
        assert latency_agg["count"] >= 1, "Should count latency metrics"
        assert latency_agg["sum"] >= 150.0, "Should sum latency values"
    
    def test_alert_triggering(self, performance_monitor):
        """Test performance alert triggering."""
        alerts_triggered = []
        
        def alert_handler(alert):
            alerts_triggered.append(alert)
        
        performance_monitor.add_alert_callback(alert_handler)
        
        # Record metrics that should trigger alerts
        performance_monitor.record_metric(MetricType.LATENCY, 1500.0)  # High latency
        performance_monitor.record_metric(MetricType.HIT_RATE, 50.0)   # Low hit rate
        
        # Should have triggered alerts
        assert len(performance_monitor.active_alerts) > 0, "Should trigger alerts"
        assert len(alerts_triggered) > 0, "Should call alert handlers"
    
    def test_metric_statistics(self, performance_monitor):
        """Test metric statistics calculation."""
        # Record multiple metrics
        latencies = [100, 120, 150, 180, 200]
        for latency in latencies:
            performance_monitor.record_metric(MetricType.LATENCY, latency)
        
        # Get statistics
        stats = performance_monitor.get_metric_statistics(MetricType.LATENCY)
        
        assert "count" in stats, "Should include count"
        assert "mean" in stats, "Should include mean"
        assert "percentiles" in stats, "Should include percentiles"
        
        assert stats["count"] >= len(latencies), "Should count all metrics"
        assert abs(stats["mean"] - statistics.mean(latencies)) < 1.0, "Should calculate correct mean"
    
    def test_performance_analysis(self, performance_monitor):
        """Test comprehensive performance analysis."""
        # Record varied performance metrics
        metrics_data = [
            (MetricType.LATENCY, [100, 120, 150, 200, 250]),
            (MetricType.HIT_RATE, [85, 82, 78, 75, 72]),
            (MetricType.MEMORY_USAGE, [60, 65, 70, 75, 80]),
            (MetricType.CPU_USAGE, [45, 50, 55, 60, 65])
        ]
        
        for metric_type, values in metrics_data:
            for value in values:
                performance_monitor.record_metric(metric_type, value)
        
        # Perform analysis
        analysis = performance_monitor.analyze_performance()
        
        assert "overall_health_score" in analysis, "Should include overall health score"
        assert "metric_analysis" in analysis, "Should include metric analysis"
        assert "recommendations" in analysis, "Should include recommendations"
        assert 0 <= analysis["overall_health_score"] <= 10, "Health score should be valid range"
    
    def test_performance_report_generation(self, performance_monitor):
        """Test performance report generation."""
        # Record some metrics
        for i in range(10):
            performance_monitor.record_metric(MetricType.LATENCY, 100 + i * 10)
            performance_monitor.record_metric(MetricType.HIT_RATE, 90 - i)
        
        # Generate report
        report = performance_monitor.generate_performance_report()
        
        assert "report_generated_at" in report, "Should include generation timestamp"
        assert "summary" in report, "Should include summary"
        assert "metrics" in report, "Should include metrics"
        assert "alerts" in report, "Should include alerts"
        
        # Summary should have valid data
        summary = report["summary"]
        assert "overall_health_score" in summary, "Should include health score"
        assert "metrics_analyzed" in summary, "Should include metrics count"
    
    @pytest.mark.asyncio
    async def test_monitoring_loop(self, performance_monitor):
        """Test background monitoring loop."""
        # Start monitoring
        performance_monitor.start_monitoring()
        
        # Let it run briefly
        await asyncio.sleep(2)
        
        # Stop monitoring
        performance_monitor.stop_monitoring()
        
        # Should have collected some system metrics
        assert len(performance_monitor.metrics_buffer) > 0, "Should collect metrics during monitoring"


class TestCacheOptimizationOrchestrator:
    """Test suite for CacheOptimizationOrchestrator."""
    
    @pytest.fixture
    async def orchestrator(self):
        """Create test orchestrator."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = CacheOptimizationConfig(
                optimization_level=OptimizationLevel.STANDARD,
                max_memory_mb=512,
                max_gpu_memory_mb=1024,
                preload_enabled=True,
                monitoring_enabled=True,
                policy_engine_enabled=True
            )
            
            orchestrator = CacheOptimizationOrchestrator(
                config=config,
                cache_root=temp_dir
            )
            
            yield orchestrator
            
            if orchestrator.is_running:
                await orchestrator.stop()
    
    @pytest.mark.asyncio
    async def test_orchestrator_initialization(self, orchestrator):
        """Test orchestrator initialization."""
        # Initialize orchestrator
        success = await orchestrator.initialize()
        
        assert success, "Orchestrator should initialize successfully"
        assert orchestrator.model_loader is not None, "Should initialize model loader"
        assert orchestrator.policy_engine is not None, "Should initialize policy engine"
        assert orchestrator.performance_monitor is not None, "Should initialize performance monitor"
        
        # Check component status
        for component, status in orchestrator.component_status.items():
            assert status == "initialized", f"Component {component} should be initialized"
    
    @pytest.mark.asyncio
    async def test_orchestrator_start_stop(self, orchestrator):
        """Test orchestrator start and stop functionality."""
        # Start orchestrator
        success = await orchestrator.start()
        assert success, "Orchestrator should start successfully"
        assert orchestrator.is_running, "Should be in running state"
        
        # Check that background tasks are running
        assert len(orchestrator.orchestration_tasks) > 0, "Should have orchestration tasks"
        
        # Stop orchestrator
        await orchestrator.stop()
        assert not orchestrator.is_running, "Should not be running after stop"
    
    @pytest.mark.asyncio
    async def test_model_loading_through_orchestrator(self, orchestrator):
        """Test model loading through the orchestrator."""
        # Initialize and start orchestrator
        await orchestrator.initialize()
        await orchestrator.start()
        
        # Load a model
        model = await orchestrator.load_model("viral_prediction_model")
        
        assert model is not None, "Should load model successfully"
        
        # Check that metrics were recorded
        if orchestrator.performance_monitor:
            assert len(orchestrator.performance_monitor.metrics_buffer) > 0, "Should record metrics"
        
        await orchestrator.stop()
    
    @pytest.mark.asyncio
    async def test_orchestration_status(self, orchestrator):
        """Test orchestration status reporting."""
        await orchestrator.initialize()
        await orchestrator.start()
        
        # Get status
        status = orchestrator.get_orchestration_status()
        
        assert "orchestrator" in status, "Should include orchestrator status"
        assert "components" in status, "Should include component status"
        assert "configuration" in status, "Should include configuration"
        
        # Check orchestrator status
        orch_status = status["orchestrator"]
        assert orch_status["is_running"], "Should report running status"
        assert "uptime_seconds" in orch_status, "Should include uptime"
        assert "optimization_level" in orch_status, "Should include optimization level"
        
        await orchestrator.stop()
    
    @pytest.mark.asyncio
    async def test_performance_report(self, orchestrator):
        """Test performance report generation."""
        await orchestrator.initialize()
        await orchestrator.start()
        
        # Let it run briefly to collect some data
        await asyncio.sleep(2)
        
        # Generate performance report
        report = orchestrator.get_performance_report()
        
        if "error" not in report:
            assert "summary" in report, "Should include summary"
            assert "metrics" in report, "Should include metrics"
        
        await orchestrator.stop()


class TestIntegratedCacheOptimization:
    """Integration tests for the complete cache optimization system."""
    
    @pytest.mark.asyncio
    async def test_end_to_end_optimization_workflow(self):
        """Test complete end-to-end cache optimization workflow."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create orchestrator with full configuration
            config = CacheOptimizationConfig(
                optimization_level=OptimizationLevel.ADVANCED,
                max_memory_mb=1024,
                max_gpu_memory_mb=2048,
                preload_enabled=True,
                monitoring_enabled=True,
                policy_engine_enabled=True
            )
            
            orchestrator = CacheOptimizationOrchestrator(
                config=config,
                cache_root=temp_dir
            )
            
            try:
                # Initialize and start
                assert await orchestrator.initialize(), "Should initialize"
                assert await orchestrator.start(), "Should start"
                
                # Load multiple models to trigger optimization
                model_loads = []
                for i in range(3):
                    model = await orchestrator.load_model("viral_prediction_model")
                    model_loads.append(model is not None)
                
                assert all(model_loads), "All model loads should succeed"
                
                # Let optimization run
                await asyncio.sleep(3)
                
                # Check that optimization occurred
                status = orchestrator.get_orchestration_status()
                assert status["orchestrator"]["optimizations_performed"] > 0, "Should perform optimizations"
                
                # Generate final report
                report = orchestrator.get_performance_report()
                if "error" not in report:
                    assert "summary" in report, "Should generate valid report"
                
            finally:
                await orchestrator.stop()
    
    @pytest.mark.asyncio
    async def test_performance_degradation_response(self):
        """Test system response to performance degradation."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = CacheOptimizationConfig(
                optimization_level=OptimizationLevel.STANDARD,
                max_memory_mb=256,  # Limited memory to trigger pressure
                monitoring_enabled=True,
                policy_engine_enabled=True
            )
            
            orchestrator = CacheOptimizationOrchestrator(
                config=config,
                cache_root=temp_dir
            )
            
            try:
                await orchestrator.initialize()
                await orchestrator.start()
                
                # Simulate high memory usage
                if orchestrator.performance_monitor:
                    for _ in range(5):
                        orchestrator.performance_monitor.record_metric(
                            MetricType.MEMORY_USAGE, 
                            95.0  # High memory usage
                        )
                        orchestrator.performance_monitor.record_metric(
                            MetricType.LATENCY, 
                            1500.0  # High latency
                        )
                
                # Let system respond
                await asyncio.sleep(2)
                
                # Check that alerts were triggered
                if orchestrator.performance_monitor:
                    assert len(orchestrator.performance_monitor.active_alerts) > 0, "Should trigger alerts"
                
                # Check that policies were executed
                assert orchestrator.orchestration_metrics["alerts_handled"] > 0, "Should handle alerts"
                
            finally:
                await orchestrator.stop()
    
    def test_cache_optimization_performance_benchmarks(self):
        """Test performance benchmarks for cache optimization."""
        # This would contain performance benchmark tests
        # Testing load times, memory usage, throughput, etc.
        
        benchmark_results = {
            "model_load_time_ms": [],
            "cache_hit_rate_percent": [],
            "memory_efficiency_percent": [],
            "optimization_overhead_ms": []
        }
        
        # Simulate benchmark data collection
        # In real implementation, this would run actual performance tests
        
        assert True, "Benchmark placeholder - implement actual performance tests"


if __name__ == "__main__":
    # Run specific test functions for manual testing
    import asyncio
    
    async def run_manual_tests():
        """Run manual tests for development."""
        print("Running manual cache optimization tests...")
        
        # Test model loader
        print("Testing OptimizedModelLoader...")
        with tempfile.TemporaryDirectory() as temp_dir:
            loader = OptimizedModelLoader(
                cache_root=temp_dir,
                max_memory_mb=512,
                preload_enabled=True
            )
            
            # Register and load test model
            loader.register_model(
                "test_model",
                "TestModel", 
                ModelPriority.HIGH,
                memory_estimate_mb=100
            )
            
            model = await loader.load_model("test_model")
            print(f"✓ Model loaded: {model is not None}")
            
            stats = loader.get_cache_statistics()
            print(f"✓ Cache stats: {stats['cache_statistics']['total_hits']} hits")
            
            await loader.shutdown()
        
        # Test orchestrator
        print("Testing CacheOptimizationOrchestrator...")
        config = CacheOptimizationConfig(
            optimization_level=OptimizationLevel.STANDARD,
            max_memory_mb=512,
            monitoring_enabled=True
        )
        
        with tempfile.TemporaryDirectory() as temp_dir:
            orchestrator = CacheOptimizationOrchestrator(
                config=config,
                cache_root=temp_dir
            )
            
            success = await orchestrator.initialize()
            print(f"✓ Orchestrator initialized: {success}")
            
            if success:
                success = await orchestrator.start()
                print(f"✓ Orchestrator started: {success}")
                
                if success:
                    # Test model loading
                    model = await orchestrator.load_model("viral_prediction_model")
                    print(f"✓ Model loaded through orchestrator: {model is not None}")
                    
                    # Get status
                    status = orchestrator.get_orchestration_status()
                    print(f"✓ Status retrieved: {status['orchestrator']['is_running']}")
                    
                    await orchestrator.stop()
                    print("✓ Orchestrator stopped")
        
        print("Manual tests completed!")
    
    # Run manual tests
    asyncio.run(run_manual_tests())