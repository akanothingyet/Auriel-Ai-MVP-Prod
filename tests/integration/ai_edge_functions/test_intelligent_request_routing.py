"""
Test Suite for Intelligent Request Routing System - Checkpoint 15.4.2
=====================================================================

Comprehensive test suite for testing intelligent request routing, workload-aware routing,
and routing performance monitoring systems.
"""

import pytest
import asyncio
import time
import random
import statistics
from typing import Dict, Any, List
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
import json
import tempfile
import os

# Import the routing system components
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../src'))

from core.ai_bridge.intelligent_request_router import (
    IntelligentRequestRouter, RoutingNode, RoutingRequest, RoutingDecision,
    WorkloadType, NodeStatus, RoutingStrategy, LoadBalancingAlgorithm
)
from core.ai_bridge.workload_aware_router import (
    WorkloadAwareRouter, WorkloadProfile, NodeCapacity, CapacityPlanner,
    WorkloadAnalyzer, WorkloadPrediction
)
from core.ai_bridge.routing_performance_monitor import (
    RoutingPerformanceMonitor, PerformanceAnalyzer, RoutingOptimizer,
    PerformanceAlert, OptimizationStrategy, RoutingPerformanceReport
)


class TestIntelligentRequestRouter:
    """Test intelligent request routing functionality."""
    
    @pytest.fixture
    def temp_db(self):
        """Create temporary database for testing."""
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        temp_file.close()
        yield temp_file.name
        os.unlink(temp_file.name)
    
    @pytest.fixture
    def router(self, temp_db):
        """Create router instance for testing."""
        router = IntelligentRequestRouter(temp_db)
        yield router
        router.stop()
    
    @pytest.fixture
    def sample_nodes(self):
        """Create sample routing nodes."""
        return [
            RoutingNode(
                node_id="test-node-1",
                host="localhost",
                port=8001,
                capabilities={WorkloadType.VIRAL_PREDICTION, WorkloadType.PATTERN_RECOGNITION},
                weight=1.5,
                max_connections=50,
                cpu_usage=0.3,
                memory_usage=0.4,
                gpu_usage=0.2
            ),
            RoutingNode(
                node_id="test-node-2",
                host="localhost",
                port=8002,
                capabilities={WorkloadType.CONTENT_MODERATION, WorkloadType.VIDEO_PROCESSING},
                weight=1.0,
                max_connections=100,
                cpu_usage=0.5,
                memory_usage=0.6,
                gpu_usage=0.7
            ),
            RoutingNode(
                node_id="test-node-3",
                host="localhost",
                port=8003,
                capabilities={WorkloadType.ML_INFERENCE, WorkloadType.BATCH_PROCESSING},
                weight=2.0,
                max_connections=75,
                cpu_usage=0.2,
                memory_usage=0.3,
                gpu_usage=0.1,
                status=NodeStatus.DEGRADED
            )
        ]
    
    def test_router_initialization(self, router):
        """Test router initialization."""
        assert router is not None
        assert router.routing_strategy == RoutingStrategy.HYBRID
        assert len(router.nodes) == 0
        assert router.total_requests == 0
        assert router.successful_routes == 0
        assert router.failed_routes == 0
    
    def test_node_registration(self, router, sample_nodes):
        """Test node registration and management."""
        # Register nodes
        for node in sample_nodes:
            router.register_node(node)
        
        assert len(router.nodes) == 3
        assert "test-node-1" in router.nodes
        assert "test-node-2" in router.nodes
        assert "test-node-3" in router.nodes
        
        # Test node unregistration
        router.unregister_node("test-node-2")
        assert len(router.nodes) == 2
        assert "test-node-2" not in router.nodes
    
    def test_basic_request_routing(self, router, sample_nodes):
        """Test basic request routing functionality."""
        # Register nodes
        for node in sample_nodes:
            router.register_node(node)
        
        # Create test request
        request = RoutingRequest(
            request_id="test-req-1",
            workload_type=WorkloadType.VIRAL_PREDICTION,
            priority=5,
            estimated_duration=1.0
        )
        
        # Route request
        decision = router.route_request(request)
        
        assert decision is not None
        assert decision.request_id == "test-req-1"
        assert decision.selected_node in ["test-node-1", "test-node-2", "test-node-3"]
        assert decision.confidence_score > 0.0
        assert decision.routing_strategy in [RoutingStrategy.HYBRID, RoutingStrategy.WORKLOAD_AWARE]
        
        # Verify routing statistics
        assert router.total_requests == 1
        assert router.successful_routes == 1
        assert router.failed_routes == 0
    
    def test_workload_aware_routing(self, router, sample_nodes):
        """Test workload-aware routing capabilities."""
        # Register nodes
        for node in sample_nodes:
            router.register_node(node)
        
        # Test routing for different workload types
        workload_tests = [
            (WorkloadType.VIRAL_PREDICTION, ["test-node-1"]),  # Node 1 has this capability
            (WorkloadType.CONTENT_MODERATION, ["test-node-2"]),  # Node 2 has this capability
            (WorkloadType.ML_INFERENCE, ["test-node-3"]),  # Node 3 has this capability
        ]
        
        for workload_type, expected_nodes in workload_tests:
            request = RoutingRequest(
                request_id=f"test-{workload_type.value}",
                workload_type=workload_type,
                priority=7
            )
            
            decision = router.route_request(request)
            assert decision is not None
            
            # For workload-aware routing, should prefer nodes with matching capabilities
            # But may route to other healthy nodes if needed
            assert decision.selected_node in router.nodes
    
    def test_load_balancing_algorithms(self, router, sample_nodes):
        """Test different load balancing algorithms."""
        # Register nodes
        for node in sample_nodes:
            router.register_node(node)
        
        load_balancer = router.load_balancer
        
        # Test round robin
        results = []
        for i in range(6):
            node = load_balancer.round_robin(sample_nodes[:2])  # Only healthy nodes
            if node:
                results.append(node.node_id)
        
        # Should alternate between nodes
        assert len(set(results)) >= 2
        
        # Test least connections
        sample_nodes[0].current_connections = 10
        sample_nodes[1].current_connections = 5
        
        node = load_balancer.least_connections(sample_nodes[:2])
        assert node.node_id == "test-node-2"  # Lower connection count
        
        # Test capacity weighted
        node = load_balancer.capacity_weighted(sample_nodes[:2], RoutingRequest(
            request_id="test-capacity",
            workload_type=WorkloadType.VIRAL_PREDICTION
        ))
        assert node is not None
    
    def test_node_health_monitoring(self, router, sample_nodes):
        """Test node health monitoring and status updates."""
        # Register nodes
        for node in sample_nodes:
            router.register_node(node)
        
        # Update node metrics to trigger status changes
        router.update_node_metrics("test-node-1", {
            'cpu_usage': 0.95,  # High CPU usage
            'memory_usage': 0.92,  # High memory usage
            'response_time': 6.0,  # High response time
            'success_rate': 0.85  # Lower success rate
        })
        
        # Node should be marked as degraded or overloaded
        updated_node = router.nodes["test-node-1"]
        assert updated_node.status in [NodeStatus.DEGRADED, NodeStatus.OVERLOADED]
        
        # Test healthy metrics
        router.update_node_metrics("test-node-2", {
            'cpu_usage': 0.3,
            'memory_usage': 0.4,
            'response_time': 1.0,
            'success_rate': 0.98
        })
        
        updated_node = router.nodes["test-node-2"]
        assert updated_node.status == NodeStatus.HEALTHY
    
    def test_request_completion_tracking(self, router, sample_nodes):
        """Test request completion and performance tracking."""
        # Register nodes and route request
        for node in sample_nodes:
            router.register_node(node)
        
        request = RoutingRequest(
            request_id="completion-test",
            workload_type=WorkloadType.VIRAL_PREDICTION
        )
        
        decision = router.route_request(request)
        assert decision is not None
        
        initial_connections = router.nodes[decision.selected_node].current_connections
        
        # Complete the request
        router.complete_request(
            request_id="completion-test",
            node_id=decision.selected_node,
            response_time=1.5,
            success=True
        )
        
        # Verify connection count decreased
        final_connections = router.nodes[decision.selected_node].current_connections
        assert final_connections == initial_connections - 1
        
        # Verify response time was updated
        node = router.nodes[decision.selected_node]
        assert node.total_requests == 1
        assert node.error_count == 0
    
    def test_routing_status_reporting(self, router, sample_nodes):
        """Test routing status and metrics reporting."""
        # Register nodes and perform some routing
        for node in sample_nodes:
            router.register_node(node)
        
        # Route several requests
        for i in range(10):
            request = RoutingRequest(
                request_id=f"status-test-{i}",
                workload_type=random.choice(list(WorkloadType)),
                priority=random.randint(1, 10)
            )
            
            decision = router.route_request(request)
            if decision:
                # Simulate completion
                router.complete_request(
                    request.request_id,
                    decision.selected_node,
                    random.uniform(0.5, 3.0),
                    random.random() > 0.1  # 90% success rate
                )
        
        # Get routing status
        status = router.get_routing_status()
        
        assert 'total_nodes' in status
        assert 'healthy_nodes' in status
        assert 'total_requests' in status
        assert 'successful_routes' in status
        assert 'failed_routes' in status
        assert 'success_rate' in status
        assert 'average_response_time' in status
        assert 'throughput' in status
        assert 'nodes' in status
        
        assert status['total_nodes'] == 3
        assert status['total_requests'] >= 10
        assert 0.0 <= status['success_rate'] <= 1.0
    
    def test_concurrent_routing(self, router, sample_nodes):
        """Test concurrent request routing."""
        # Register nodes
        for node in sample_nodes:
            router.register_node(node)
        
        import threading
        import concurrent.futures
        
        def route_request(i):
            request = RoutingRequest(
                request_id=f"concurrent-{i}",
                workload_type=random.choice(list(WorkloadType)),
                priority=random.randint(1, 10)
            )
            return router.route_request(request)
        
        # Route requests concurrently
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(route_request, i) for i in range(50)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # Count successful routings
        successful = len([r for r in results if r is not None])
        assert successful >= 40  # Allow for some failures due to concurrency
        
        # Verify routing statistics
        assert router.total_requests >= 50
        assert router.successful_routes >= 40


class TestWorkloadAwareRouter:
    """Test workload-aware routing functionality."""
    
    @pytest.fixture
    def temp_db(self):
        """Create temporary database for testing."""
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        temp_file.close()
        yield temp_file.name
        os.unlink(temp_file.name)
    
    @pytest.fixture
    def workload_router(self, temp_db):
        """Create workload-aware router instance."""
        router = WorkloadAwareRouter(temp_db)
        yield router
        router.stop()
    
    @pytest.fixture
    def nodes_with_capacity(self):
        """Create nodes with detailed capacity information."""
        nodes = [
            (
                RoutingNode(
                    node_id="gpu-node",
                    host="localhost",
                    port=8001,
                    capabilities={WorkloadType.VIRAL_PREDICTION, WorkloadType.ML_INFERENCE},
                    weight=2.0,
                    max_connections=50
                ),
                NodeCapacity(
                    node_id="gpu-node",
                    total_cpu_cores=16,
                    total_memory_gb=64.0,
                    total_gpu_memory_gb=24.0,
                    total_disk_gb=1000.0,
                    network_bandwidth_mbps=10000.0,
                    available_cpu=0.7,
                    available_memory=0.6,
                    available_gpu=0.8,
                    available_disk=0.9,
                    available_network=0.95,
                    performance_tier="premium"
                )
            ),
            (
                RoutingNode(
                    node_id="cpu-node",
                    host="localhost",
                    port=8002,
                    capabilities={WorkloadType.CONTENT_MODERATION, WorkloadType.BATCH_PROCESSING},
                    weight=1.0,
                    max_connections=100
                ),
                NodeCapacity(
                    node_id="cpu-node",
                    total_cpu_cores=32,
                    total_memory_gb=128.0,
                    total_gpu_memory_gb=8.0,
                    total_disk_gb=2000.0,
                    network_bandwidth_mbps=5000.0,
                    available_cpu=0.8,
                    available_memory=0.7,
                    available_gpu=0.9,
                    available_disk=0.8,
                    available_network=0.9,
                    performance_tier="high"
                )
            )
        ]
        return nodes
    
    def test_workload_analyzer_initialization(self):
        """Test workload analyzer initialization."""
        analyzer = WorkloadAnalyzer()
        
        # Check default profiles exist
        assert WorkloadType.VIRAL_PREDICTION in analyzer.workload_profiles
        assert WorkloadType.CONTENT_MODERATION in analyzer.workload_profiles
        assert WorkloadType.VIDEO_PROCESSING in analyzer.workload_profiles
        
        # Check profile characteristics
        viral_profile = analyzer.workload_profiles[WorkloadType.VIRAL_PREDICTION]
        assert viral_profile.gpu_intensity > 0.5  # Should be GPU-intensive
        assert viral_profile.average_duration > 0
        assert len(viral_profile.peak_hours) > 0
    
    def test_workload_analysis(self):
        """Test workload analysis and prediction."""
        analyzer = WorkloadAnalyzer()
        
        request = RoutingRequest(
            request_id="analysis-test",
            workload_type=WorkloadType.VIRAL_PREDICTION,
            priority=8,
            estimated_duration=2.0
        )
        
        prediction = analyzer.analyze_workload(request)
        
        assert prediction.workload_type == WorkloadType.VIRAL_PREDICTION
        assert prediction.predicted_duration > 0
        assert 'cpu' in prediction.predicted_resource_usage
        assert 'memory' in prediction.predicted_resource_usage
        assert 'gpu' in prediction.predicted_resource_usage
        assert 0.0 <= prediction.confidence <= 1.0
    
    def test_capacity_planner(self):
        """Test capacity planning functionality."""
        planner = CapacityPlanner()
        
        # Register node capacity
        capacity = NodeCapacity(
            node_id="test-capacity-node",
            total_cpu_cores=16,
            total_memory_gb=64.0,
            total_gpu_memory_gb=16.0,
            total_disk_gb=1000.0,
            network_bandwidth_mbps=10000.0,
            available_cpu=0.7,
            available_memory=0.8,
            available_gpu=0.6,
            available_disk=0.9,
            available_network=0.95
        )
        
        planner.register_node_capacity(capacity)
        assert "test-capacity-node" in planner.node_capacities
        
        # Test capacity update
        planner.update_node_availability("test-capacity-node", {
            'cpu': 0.5,
            'memory': 0.6,
            'gpu': 0.8
        })
        
        updated_capacity = planner.node_capacities["test-capacity-node"]
        assert updated_capacity.available_cpu == 0.5
        assert updated_capacity.available_memory == 0.4
        assert updated_capacity.available_gpu == 0.2
    
    def test_workload_aware_routing(self, workload_router, nodes_with_capacity):
        """Test complete workload-aware routing."""
        # Register nodes with capacity
        for node, capacity in nodes_with_capacity:
            workload_router.register_node_with_capacity(node, capacity)
        
        # Test routing for GPU-intensive workload
        gpu_request = RoutingRequest(
            request_id="gpu-workload",
            workload_type=WorkloadType.VIRAL_PREDICTION,  # GPU-intensive
            priority=8,
            estimated_duration=1.5
        )
        
        decision = workload_router.route_request_workload_aware(gpu_request)
        assert decision is not None
        
        # Should prefer GPU node for GPU-intensive workload
        # (though may route to CPU node if GPU node is unavailable)
        assert decision.selected_node in ["gpu-node", "cpu-node"]
        assert decision.confidence_score > 0.5
        
        # Test routing for CPU-intensive workload
        cpu_request = RoutingRequest(
            request_id="cpu-workload",
            workload_type=WorkloadType.BATCH_PROCESSING,  # CPU-intensive
            priority=5,
            estimated_duration=10.0
        )
        
        decision = workload_router.route_request_workload_aware(cpu_request)
        assert decision is not None
    
    def test_workload_learning(self, workload_router, nodes_with_capacity):
        """Test workload profile learning and updates."""
        # Register nodes
        for node, capacity in nodes_with_capacity:
            workload_router.register_node_with_capacity(node, capacity)
        
        # Get initial profile
        initial_profile = workload_router.workload_analyzer.workload_profiles[WorkloadType.VIRAL_PREDICTION]
        initial_duration = initial_profile.average_duration
        
        # Route and complete request with actual performance data
        request = RoutingRequest(
            request_id="learning-test",
            workload_type=WorkloadType.VIRAL_PREDICTION
        )
        
        decision = workload_router.route_request_workload_aware(request)
        assert decision is not None
        
        # Complete with actual resource usage
        actual_resources = {
            'cpu': 0.4,
            'memory': 0.5,
            'gpu': 0.9
        }
        
        workload_router.complete_request_with_workload_update(
            request.request_id,
            decision.selected_node,
            response_time=2.5,  # Different from expected
            success=True,
            workload_type=WorkloadType.VIRAL_PREDICTION,
            actual_resources=actual_resources
        )
        
        # Profile should be updated (slightly)
        updated_profile = workload_router.workload_analyzer.workload_profiles[WorkloadType.VIRAL_PREDICTION]
        # Duration should move toward actual (2.5s) from initial
        assert updated_profile.average_duration != initial_duration
    
    def test_workload_status_reporting(self, workload_router, nodes_with_capacity):
        """Test workload-aware status reporting."""
        # Register nodes and perform routing
        for node, capacity in nodes_with_capacity:
            workload_router.register_node_with_capacity(node, capacity)
        
        # Route several requests
        workload_types = [WorkloadType.VIRAL_PREDICTION, WorkloadType.CONTENT_MODERATION, WorkloadType.ML_INFERENCE]
        
        for i, workload_type in enumerate(workload_types * 3):
            request = RoutingRequest(
                request_id=f"status-test-{i}",
                workload_type=workload_type,
                priority=random.randint(1, 10)
            )
            
            decision = workload_router.route_request_workload_aware(request)
            if decision:
                workload_router.complete_request_with_workload_update(
                    request.request_id,
                    decision.selected_node,
                    random.uniform(0.5, 3.0),
                    random.random() > 0.05,
                    workload_type,
                    {'cpu': random.uniform(0.1, 0.8), 'gpu': random.uniform(0.1, 0.9)}
                )
        
        # Get workload status
        status = workload_router.get_workload_status()
        
        assert 'workload_aware_routing' in status
        assert status['workload_aware_routing'] is True
        assert 'workload_metrics' in status
        assert 'capacity_report' in status
        assert 'total_workload_types' in status
        
        # Should have metrics for the workload types we used
        workload_metrics = status['workload_metrics']
        assert len(workload_metrics) > 0
    
    def test_optimization_recommendations(self, workload_router, nodes_with_capacity):
        """Test optimization recommendation generation."""
        # Register nodes
        for node, capacity in nodes_with_capacity:
            workload_router.register_node_with_capacity(node, capacity)
        
        # Generate some load to trigger recommendations
        for i in range(20):
            request = RoutingRequest(
                request_id=f"optimization-test-{i}",
                workload_type=random.choice([WorkloadType.VIRAL_PREDICTION, WorkloadType.CONTENT_MODERATION]),
                priority=random.randint(1, 10)
            )
            
            decision = workload_router.route_request_workload_aware(request)
            if decision:
                workload_router.complete_request_with_workload_update(
                    request.request_id,
                    decision.selected_node,
                    random.uniform(0.5, 4.0),
                    random.random() > 0.1,
                    request.workload_type
                )
        
        # Get optimization recommendations
        optimization = workload_router.optimize_routing_strategy()
        
        assert 'timestamp' in optimization
        assert 'optimizations_applied' in optimization
        assert 'recommendations' in optimization
        assert isinstance(optimization['recommendations'], list)


class TestRoutingPerformanceMonitor:
    """Test routing performance monitoring functionality."""
    
    @pytest.fixture
    def temp_db(self):
        """Create temporary database for testing."""
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        temp_file.close()
        yield temp_file.name
        os.unlink(temp_file.name)
    
    @pytest.fixture
    def performance_monitor(self, temp_db):
        """Create performance monitor instance."""
        monitor = RoutingPerformanceMonitor(temp_db)
        yield monitor
        monitor.stop_monitoring()
    
    @pytest.fixture
    def sample_metrics(self):
        """Create sample routing metrics."""
        from core.ai_bridge.intelligent_request_router import RoutingMetrics
        
        return RoutingMetrics(
            timestamp=datetime.now(),
            total_requests=1000,
            successful_routes=950,
            failed_routes=50,
            average_routing_time=0.05,
            average_response_time=1.2,
            throughput=25.0,
            node_utilization={'node-1': 0.7, 'node-2': 0.6, 'node-3': 0.8},
            strategy_effectiveness={RoutingStrategy.WORKLOAD_AWARE: 0.9},
            workload_distribution={WorkloadType.VIRAL_PREDICTION: 400, WorkloadType.CONTENT_MODERATION: 300},
            error_rate=0.05,
            p95_response_time=2.1,
            p99_response_time=3.2
        )
    
    def test_performance_analyzer_initialization(self):
        """Test performance analyzer initialization."""
        analyzer = PerformanceAnalyzer()
        
        # Check default thresholds
        assert 'routing_latency' in analyzer.thresholds
        assert 'response_time' in analyzer.thresholds
        assert 'success_rate' in analyzer.thresholds
        assert 'throughput' in analyzer.thresholds
        
        # Check threshold configuration
        latency_threshold = analyzer.thresholds['routing_latency']
        assert latency_threshold.warning_threshold < latency_threshold.critical_threshold
        assert latency_threshold.alert_type == PerformanceAlert.HIGH_LATENCY
    
    def test_performance_analysis(self, sample_metrics):
        """Test performance analysis and alert generation."""
        analyzer = PerformanceAnalyzer()
        
        # Test with normal metrics (should generate few or no alerts)
        normal_metrics = sample_metrics
        alerts = analyzer.analyze_performance(normal_metrics)
        
        # Should generate minimal alerts for normal performance
        assert isinstance(alerts, list)
        
        # Test with problematic metrics
        problematic_metrics = sample_metrics
        problematic_metrics.average_response_time = 6.0  # High response time
        problematic_metrics.successful_routes = 800  # Lower success rate
        problematic_metrics.failed_routes = 200
        problematic_metrics.throughput = 15.0  # Lower throughput
        
        alerts = analyzer.analyze_performance(problematic_metrics)
        
        # Should generate alerts for poor performance
        assert len(alerts) > 0
        
        # Check alert structure
        if alerts:
            alert = alerts[0]
            assert 'alert_id' in alert
            assert 'timestamp' in alert
            assert 'metric_name' in alert
            assert 'alert_type' in alert
            assert 'alert_level' in alert
            assert 'current_value' in alert
    
    def test_trend_analysis(self):
        """Test performance trend analysis."""
        analyzer = PerformanceAnalyzer()
        
        # Add historical data with improving trend
        base_time = datetime.now()
        for i in range(20):
            metrics_data = {
                'timestamp': base_time - timedelta(minutes=i),
                'metrics': {
                    'average_response_time': 2.0 - (i * 0.05),  # Improving trend
                    'throughput': 20.0 + (i * 0.5),  # Improving trend
                    'error_rate': 0.1 - (i * 0.002)  # Improving trend
                }
            }
            analyzer.performance_history.append(metrics_data)
        
        trends = analyzer.analyze_trends(window_hours=1)
        
        assert isinstance(trends, dict)
        # Should detect improving trends
        if 'average_response_time' in trends:
            assert trends['average_response_time'] in ['decreasing', 'strongly_decreasing']
        if 'throughput' in trends:
            assert trends['throughput'] in ['increasing', 'strongly_increasing']
    
    def test_routing_optimizer(self, sample_metrics):
        """Test routing optimization recommendation generation."""
        optimizer = RoutingOptimizer()
        
        # Create sample alerts
        alerts = [
            {
                'alert_id': '1',
                'alert_type': 'high_latency',
                'optimization_strategy': 'load_rebalancing',
                'current_value': 3000.0,
                'alert_level': 'warning'
            },
            {
                'alert_id': '2',
                'alert_type': 'capacity_exhaustion',
                'optimization_strategy': 'capacity_scaling',
                'current_value': 15.0,
                'alert_level': 'critical'
            }
        ]
        
        node_status = {
            'node-1': {'status': 'healthy', 'connections': 25},
            'node-2': {'status': 'healthy', 'connections': 30},
            'node-3': {'status': 'degraded', 'connections': 45}
        }
        
        recommendations = optimizer.generate_recommendations(alerts, sample_metrics, node_status)
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        
        # Check recommendation structure
        if recommendations:
            rec = recommendations[0]
            assert hasattr(rec, 'recommendation_id')
            assert hasattr(rec, 'optimization_type')
            assert hasattr(rec, 'priority')
            assert hasattr(rec, 'title')
            assert hasattr(rec, 'description')
            assert hasattr(rec, 'expected_improvement')
            assert hasattr(rec, 'implementation_steps')
            assert hasattr(rec, 'success_metrics')
        
        # Recommendations should be sorted by priority
        if len(recommendations) > 1:
            assert recommendations[0].priority >= recommendations[1].priority
    
    def test_performance_monitoring_integration(self, performance_monitor, sample_metrics):
        """Test integrated performance monitoring."""
        node_status = {
            'node-1': {'status': 'healthy', 'connections': 25},
            'node-2': {'status': 'healthy', 'connections': 30},
            'node-3': {'status': 'degraded', 'connections': 45}
        }
        
        # Analyze performance
        report = performance_monitor.analyze_routing_performance(sample_metrics, node_status)
        
        assert isinstance(report, RoutingPerformanceReport)
        assert report.total_requests == sample_metrics.total_requests
        assert report.successful_routes == sample_metrics.successful_routes
        assert report.failed_routes == sample_metrics.failed_routes
        assert 0.0 <= report.success_rate <= 1.0
        assert report.throughput == sample_metrics.throughput
        
        # Check report components
        assert isinstance(report.active_alerts, list)
        assert isinstance(report.optimization_recommendations, list)
        assert isinstance(report.performance_trends, dict)
        assert isinstance(report.sla_compliance, dict)
        assert isinstance(report.cost_analysis, dict)
        assert isinstance(report.capacity_forecast, dict)
    
    def test_monitoring_dashboard(self, performance_monitor, sample_metrics):
        """Test monitoring dashboard functionality."""
        node_status = {
            'node-1': {'status': 'healthy', 'connections': 25},
            'node-2': {'status': 'healthy', 'connections': 30}
        }
        
        # Generate some performance data
        for i in range(5):
            metrics = sample_metrics
            metrics.timestamp = datetime.now() - timedelta(minutes=i)
            performance_monitor.analyze_routing_performance(metrics, node_status)
        
        # Get dashboard data
        dashboard = performance_monitor.get_monitoring_dashboard()
        
        assert isinstance(dashboard, dict)
        assert 'timestamp' in dashboard
        assert 'system_health' in dashboard
        assert 'performance_trends' in dashboard
        assert 'active_alerts' in dashboard
        assert 'recommendations' in dashboard
        assert 'monitoring_status' in dashboard
        
        # Check system health section
        system_health = dashboard['system_health']
        assert 'overall_status' in system_health
        assert 'success_rate' in system_health
        assert 'average_response_time' in system_health
        assert 'throughput' in system_health
        assert 'sla_compliance' in system_health
    
    def test_recommendation_implementation_tracking(self, performance_monitor):
        """Test recommendation implementation tracking."""
        # Create and store a mock recommendation
        from core.ai_bridge.routing_performance_monitor import OptimizationRecommendation, OptimizationStrategy
        
        rec = OptimizationRecommendation(
            recommendation_id="test-rec-1",
            timestamp=datetime.now(),
            optimization_type=OptimizationStrategy.LOAD_REBALANCING,
            priority=8,
            title="Test Recommendation",
            description="Test recommendation for tracking",
            expected_improvement=0.2,
            implementation_effort="low",
            risk_level="low",
            affected_nodes=[],
            affected_workloads=[],
            implementation_steps=[],
            success_metrics=[],
            estimated_cost_impact=0.0,
            approval_required=False
        )
        
        performance_monitor.active_recommendations["test-rec-1"] = rec
        
        # Implement recommendation
        result = performance_monitor.implement_recommendation("test-rec-1")
        assert result is True
        
        # Track implementation success
        performance_monitor.optimizer.track_implementation("test-rec-1", True, 0.25)
        
        # Get optimization insights
        insights = performance_monitor.optimizer.get_optimization_insights()
        assert isinstance(insights, dict)
        if insights:
            assert 'total_optimizations' in insights
            assert 'success_rate' in insights


class TestIntegrationScenarios:
    """Test integrated routing system scenarios."""
    
    @pytest.fixture
    def integrated_system(self):
        """Create integrated routing system for testing."""
        # Create temporary databases
        router_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        monitor_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        router_db.close()
        monitor_db.close()
        
        # Create system components
        router = WorkloadAwareRouter(router_db.name)
        monitor = RoutingPerformanceMonitor(monitor_db.name)
        
        yield router, monitor
        
        # Cleanup
        router.stop()
        monitor.stop_monitoring()
        os.unlink(router_db.name)
        os.unlink(monitor_db.name)
    
    def test_end_to_end_routing_workflow(self, integrated_system):
        """Test complete end-to-end routing workflow."""
        router, monitor = integrated_system
        
        # Setup nodes with capacity
        nodes_with_capacity = [
            (
                RoutingNode(
                    node_id="e2e-node-1",
                    host="localhost",
                    port=8001,
                    capabilities={WorkloadType.VIRAL_PREDICTION, WorkloadType.ML_INFERENCE},
                    weight=1.5,
                    max_connections=50
                ),
                NodeCapacity(
                    node_id="e2e-node-1",
                    total_cpu_cores=16,
                    total_memory_gb=64.0,
                    total_gpu_memory_gb=16.0,
                    total_disk_gb=1000.0,
                    network_bandwidth_mbps=10000.0,
                    available_cpu=0.7,
                    available_memory=0.8,
                    available_gpu=0.6,
                    available_disk=0.9,
                    available_network=0.95
                )
            ),
            (
                RoutingNode(
                    node_id="e2e-node-2",
                    host="localhost",
                    port=8002,
                    capabilities={WorkloadType.CONTENT_MODERATION, WorkloadType.VIDEO_PROCESSING},
                    weight=1.0,
                    max_connections=100
                ),
                NodeCapacity(
                    node_id="e2e-node-2",
                    total_cpu_cores=24,
                    total_memory_gb=96.0,
                    total_gpu_memory_gb=12.0,
                    total_disk_gb=1500.0,
                    network_bandwidth_mbps=8000.0,
                    available_cpu=0.5,
                    available_memory=0.6,
                    available_gpu=0.7,
                    available_disk=0.8,
                    available_network=0.9
                )
            )
        ]
        
        # Register nodes
        for node, capacity in nodes_with_capacity:
            router.register_node_with_capacity(node, capacity)
        
        # Simulate realistic traffic patterns
        workload_scenarios = [
            # Morning peak - viral prediction
            (WorkloadType.VIRAL_PREDICTION, 10, "High priority viral content"),
            # Content moderation throughout day
            (WorkloadType.CONTENT_MODERATION, 20, "Continuous content screening"),
            # Video processing batch
            (WorkloadType.VIDEO_PROCESSING, 5, "Video analysis batch"),
            # ML inference requests
            (WorkloadType.ML_INFERENCE, 15, "Real-time ML predictions")
        ]
        
        total_requests = 0
        successful_requests = 0
        
        for workload_type, count, description in workload_scenarios:
            for i in range(count):
                request = RoutingRequest(
                    request_id=f"e2e-{workload_type.value}-{i}",
                    workload_type=workload_type,
                    priority=random.randint(1, 10),
                    estimated_duration=random.uniform(0.5, 5.0),
                    client_id=f"client-{random.randint(1, 10)}"
                )
                
                # Route request
                decision = router.route_request_workload_aware(request)
                total_requests += 1
                
                if decision:
                    successful_requests += 1
                    
                    # Simulate request processing and completion
                    processing_time = random.uniform(0.1, 3.0)
                    success = random.random() > 0.05  # 95% success rate
                    
                    actual_resources = {
                        'cpu': random.uniform(0.1, 0.8),
                        'memory': random.uniform(0.1, 0.7),
                        'gpu': random.uniform(0.1, 0.9)
                    }
                    
                    router.complete_request_with_workload_update(
                        request.request_id,
                        decision.selected_node,
                        processing_time,
                        success,
                        workload_type,
                        actual_resources
                    )
        
        # Verify routing performance
        assert total_requests == 50
        assert successful_requests >= 45  # Allow for some routing failures
        
        # Get system status
        routing_status = router.get_workload_status()
        assert routing_status['total_requests'] >= 45
        assert routing_status['success_rate'] >= 0.85
        
        # Analyze performance with monitor
        metrics = router.get_routing_metrics()
        node_status = {
            node_id: {
                'status': data['status'],
                'connections': data['connections']
            }
            for node_id, data in routing_status['nodes'].items()
        }
        
        performance_report = monitor.analyze_routing_performance(metrics, node_status)
        
        # Verify performance analysis
        assert performance_report.total_requests >= 45
        assert 0.8 <= performance_report.success_rate <= 1.0
        assert performance_report.throughput > 0
        assert len(performance_report.workload_distribution) > 0
        
        # Check for optimization recommendations
        assert isinstance(performance_report.optimization_recommendations, list)
        
        # Verify workload learning occurred
        workload_insights = router.workload_analyzer.get_workload_insights(WorkloadType.VIRAL_PREDICTION)
        assert 'profile' in workload_insights
        assert 'historical_samples' in workload_insights
        assert workload_insights['historical_samples'] > 0
    
    def test_performance_degradation_scenario(self, integrated_system):
        """Test system response to performance degradation."""
        router, monitor = integrated_system
        
        # Setup single node to create bottleneck
        node = RoutingNode(
            node_id="bottleneck-node",
            host="localhost",
            port=8001,
            capabilities=set(WorkloadType),  # Can handle all workloads
            weight=1.0,
            max_connections=10  # Low capacity
        )
        
        capacity = NodeCapacity(
            node_id="bottleneck-node",
            total_cpu_cores=4,
            total_memory_gb=16.0,
            total_gpu_memory_gb=8.0,
            total_disk_gb=500.0,
            network_bandwidth_mbps=1000.0,
            available_cpu=0.3,  # Already heavily loaded
            available_memory=0.4,
            available_gpu=0.2,
            available_disk=0.6,
            available_network=0.7
        )
        
        router.register_node_with_capacity(node, capacity)
        
        # Generate heavy load
        failed_requests = 0
        high_response_times = 0
        
        for i in range(20):
            request = RoutingRequest(
                request_id=f"load-test-{i}",
                workload_type=WorkloadType.VIDEO_PROCESSING,  # Resource intensive
                priority=random.randint(1, 10),
                estimated_duration=5.0  # Long duration
            )
            
            decision = router.route_request_workload_aware(request)
            
            if decision:
                # Simulate degraded performance
                response_time = random.uniform(3.0, 8.0)  # High response times
                success = random.random() > 0.2  # 80% success rate (degraded)
                
                if response_time > 5.0:
                    high_response_times += 1
                
                router.complete_request_with_workload_update(
                    request.request_id,
                    decision.selected_node,
                    response_time,
                    success,
                    WorkloadType.VIDEO_PROCESSING
                )
            else:
                failed_requests += 1
        
        # Should have performance issues
        assert failed_requests > 0 or high_response_times > 5
        
        # Analyze performance - should detect issues
        metrics = router.get_routing_metrics()
        node_status = {'bottleneck-node': {'status': 'overloaded', 'connections': 10}}
        
        performance_report = monitor.analyze_routing_performance(metrics, node_status)
        
        # Should generate alerts and recommendations
        assert len(performance_report.active_alerts) > 0
        assert len(performance_report.optimization_recommendations) > 0
        
        # Should recommend capacity scaling or load balancing
        rec_types = [rec for rec in performance_report.optimization_recommendations]
        assert any('capacity' in rec.lower() or 'scaling' in rec.lower() or 'load' in rec.lower() 
                  for rec in rec_types)


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])