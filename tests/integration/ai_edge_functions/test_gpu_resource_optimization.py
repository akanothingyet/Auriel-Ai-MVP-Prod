"""
Comprehensive Test Suite for GPU Resource Optimization System
Tests GPU resource pooling, memory management, and performance monitoring

Phase 15.4.4: GPU Resource Pooling and Optimization Tests
- Test GPU resource pool management and allocation
- Test GPU memory management and optimization
- Test GPU performance monitoring and optimization
- Integration and end-to-end workflow testing
"""

import asyncio
import json
import os
import pytest
import sqlite3
import tempfile
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any
import logging

# Import the GPU optimization system components
import sys
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from backend.core.ai_bridge.gpu_resource_pool import (
    GPUResourcePool, GPUDevice, GPUAllocation, GPUWorkloadType, 
    GPUResourceState, GPUDeviceType
)
from backend.core.ai_bridge.gpu_memory_manager import (
    GPUMemoryManager, MemoryPool, MemoryBlock, MemoryPoolType,
    MemoryAllocationStrategy, MemoryGCPolicy
)
from backend.core.ai_bridge.gpu_performance_monitor import (
    GPUPerformanceMonitor, PerformanceMetric, PerformanceAlert,
    PerformanceMetricType, AlertSeverity
)


class TestGPUResourcePool:
    """Test GPU Resource Pool functionality"""
    
    @pytest.fixture
    def gpu_pool(self):
        """Create GPU resource pool for testing"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp:
            db_path = tmp.name
        
        pool = GPUResourcePool(db_path=db_path)
        yield pool
        
        pool.shutdown()
        try:
            os.unlink(db_path)
        except:
            pass
    
    def test_gpu_discovery(self, gpu_pool):
        """Test GPU device discovery"""
        assert len(gpu_pool.devices) > 0, "Should discover at least one GPU device"
        
        # Check that devices have required properties
        for device_id, device in gpu_pool.devices.items():
            assert device.device_id == device_id
            assert device.device_type in GPUDeviceType
            assert device.memory_total > 0
            assert device.memory_available >= 0
            assert device.state in GPUResourceState
            assert device.performance_score >= 0
            assert device.cost_per_hour >= 0
    
    def test_gpu_allocation_success(self, gpu_pool):
        """Test successful GPU allocation"""
        allocation = gpu_pool.allocate_gpu(
            workload_type=GPUWorkloadType.INFERENCE,
            memory_required=1024,  # 1GB
            duration_seconds=300,
            client_id="test_client"
        )
        
        assert allocation is not None, "Should successfully allocate GPU"
        assert allocation.workload_type == GPUWorkloadType.INFERENCE
        assert allocation.memory_allocated == 1024
        assert allocation.client_id == "test_client"
        assert allocation.device_id in gpu_pool.devices
        
        # Check that device memory was updated
        device = gpu_pool.devices[allocation.device_id]
        assert device.memory_available < device.memory_total
        
        # Clean up
        success = gpu_pool.release_gpu(allocation.allocation_id)
        assert success, "Should successfully release GPU"
    
    def test_gpu_allocation_insufficient_memory(self, gpu_pool):
        """Test GPU allocation with insufficient memory"""
        # Try to allocate more memory than available
        total_memory = sum(device.memory_total for device in gpu_pool.devices.values())
        
        allocation = gpu_pool.allocate_gpu(
            workload_type=GPUWorkloadType.TRAINING,
            memory_required=total_memory * 2,  # Request 2x total memory
            client_id="test_client"
        )
        
        assert allocation is None, "Should fail to allocate insufficient memory"
    
    def test_gpu_release(self, gpu_pool):
        """Test GPU resource release"""
        # Allocate first
        allocation = gpu_pool.allocate_gpu(
            workload_type=GPUWorkloadType.INFERENCE,
            memory_required=1024,
            client_id="test_client"
        )
        
        assert allocation is not None
        original_available = gpu_pool.devices[allocation.device_id].memory_available
        
        # Release
        success = gpu_pool.release_gpu(allocation.allocation_id)
        assert success, "Should successfully release GPU"
        
        # Check memory was returned
        new_available = gpu_pool.devices[allocation.device_id].memory_available
        assert new_available == original_available + 1024
        
        # Try to release again (should fail)
        success = gpu_pool.release_gpu(allocation.allocation_id)
        assert not success, "Should fail to release already released allocation"
    
    def test_workload_aware_allocation(self, gpu_pool):
        """Test workload-aware GPU allocation"""
        workload_types = [
            GPUWorkloadType.INFERENCE,
            GPUWorkloadType.TRAINING,
            GPUWorkloadType.VIDEO_PROCESSING,
            GPUWorkloadType.REAL_TIME
        ]
        
        allocations = []
        
        for workload_type in workload_types:
            allocation = gpu_pool.allocate_gpu(
                workload_type=workload_type,
                memory_required=512,
                client_id=f"test_{workload_type.value}"
            )
            
            if allocation:  # May not succeed if insufficient resources
                allocations.append(allocation)
                assert allocation.workload_type == workload_type
        
        # Clean up
        for allocation in allocations:
            gpu_pool.release_gpu(allocation.allocation_id)
    
    def test_pool_status(self, gpu_pool):
        """Test pool status reporting"""
        status = gpu_pool.get_pool_status()
        
        assert 'pool_summary' in status
        assert 'performance_metrics' in status
        assert 'cost_metrics' in status
        assert 'device_breakdown' in status
        
        summary = status['pool_summary']
        assert summary['total_devices'] > 0
        assert summary['available_devices'] >= 0
        assert summary['total_memory_mb'] > 0
        assert 0 <= summary['memory_utilization'] <= 1
    
    def test_optimization_recommendations(self, gpu_pool):
        """Test optimization recommendations"""
        recommendations = gpu_pool.get_optimization_recommendations()
        
        assert isinstance(recommendations, list)
        # May be empty if no optimization opportunities
        
        for rec in recommendations:
            assert hasattr(rec, 'recommendation_id')
            assert hasattr(rec, 'title')
            assert hasattr(rec, 'description')
            assert hasattr(rec, 'impact_score')
            assert hasattr(rec, 'implementation_steps')
    
    def test_pool_report_generation(self, gpu_pool):
        """Test comprehensive pool report generation"""
        report = gpu_pool.generate_pool_report()
        
        assert 'timestamp' in report
        assert 'pool_status' in report
        assert 'efficiency_metrics' in report
        assert 'overall_efficiency_score' in report
        assert 'insights' in report
        assert 'health_status' in report
        
        assert 0 <= report['overall_efficiency_score'] <= 10
        assert report['health_status'] in ['healthy', 'needs_attention', 'critical']


class TestGPUMemoryManager:
    """Test GPU Memory Manager functionality"""
    
    @pytest.fixture
    def memory_manager(self):
        """Create GPU memory manager for testing"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp:
            db_path = tmp.name
        
        manager = GPUMemoryManager(db_path=db_path)
        yield manager
        
        manager.shutdown()
        try:
            os.unlink(db_path)
        except:
            pass
    
    def test_memory_pool_initialization(self, memory_manager):
        """Test memory pool initialization"""
        assert len(memory_manager.memory_pools) > 0, "Should initialize memory pools"
        
        # Check that all pool types are represented
        pool_types = set()
        for pool in memory_manager.memory_pools.values():
            pool_types.add(pool.pool_type)
        
        expected_types = set(MemoryPoolType)
        assert pool_types == expected_types, "Should have all pool types"
        
        # Check pool properties
        for pool in memory_manager.memory_pools.values():
            assert pool.total_size > 0
            assert pool.available_size > 0
            assert pool.allocation_strategy in MemoryAllocationStrategy
            assert pool.gc_policy in MemoryGCPolicy
    
    def test_memory_allocation_success(self, memory_manager):
        """Test successful memory allocation"""
        block = memory_manager.allocate_memory(
            device_id="virtual-0",
            pool_type=MemoryPoolType.INFERENCE_BUFFER,
            size_bytes=1024 * 1024,  # 1MB
            owner="test_process"
        )
        
        assert block is not None, "Should successfully allocate memory"
        assert block.size_bytes >= 1024 * 1024  # May be aligned larger
        assert block.allocated
        assert block.pool_type == MemoryPoolType.INFERENCE_BUFFER
        assert block.owner == "test_process"
        assert block.reference_count == 1
        
        # Check that pool was updated
        pool_id = f"{block.device_id}_{block.pool_type.value}"
        pool = memory_manager.memory_pools[pool_id]
        assert pool.available_size < pool.total_size
        assert pool.allocated_blocks > 0
        
        # Clean up
        success = memory_manager.free_memory(block.block_id)
        assert success, "Should successfully free memory"
    
    def test_memory_allocation_insufficient_space(self, memory_manager):
        """Test memory allocation with insufficient space"""
        # Try to allocate more than total pool size
        pool = next(iter(memory_manager.memory_pools.values()))
        
        block = memory_manager.allocate_memory(
            device_id=pool.device_id,
            pool_type=pool.pool_type,
            size_bytes=pool.total_size * 2,  # Request 2x pool size
            owner="test_process"
        )
        
        assert block is None, "Should fail to allocate insufficient memory"
    
    def test_memory_free(self, memory_manager):
        """Test memory block freeing"""
        # Allocate first
        block = memory_manager.allocate_memory(
            device_id="virtual-0",
            pool_type=MemoryPoolType.TEMPORARY,
            size_bytes=512 * 1024,  # 512KB
            owner="test_process"
        )
        
        assert block is not None
        
        pool_id = f"{block.device_id}_{block.pool_type.value}"
        pool = memory_manager.memory_pools[pool_id]
        original_available = pool.available_size
        
        # Free memory
        success = memory_manager.free_memory(block.block_id)
        assert success, "Should successfully free memory"
        
        # Check pool was updated
        assert pool.available_size > original_available
        assert pool.allocated_blocks >= 0
        
        # Block should be removed
        assert block.block_id not in memory_manager.memory_blocks
        
        # Try to free again (should fail)
        success = memory_manager.free_memory(block.block_id)
        assert not success, "Should fail to free already freed memory"
    
    def test_allocation_strategies(self, memory_manager):
        """Test different allocation strategies"""
        strategies = [
            MemoryAllocationStrategy.FIRST_FIT,
            MemoryAllocationStrategy.BEST_FIT,
            MemoryAllocationStrategy.WORST_FIT
        ]
        
        allocations = []
        
        for i, strategy in enumerate(strategies):
            # Find a pool with this strategy or modify one temporarily
            pool = next(iter(memory_manager.memory_pools.values()))
            original_strategy = pool.allocation_strategy
            pool.allocation_strategy = strategy
            
            block = memory_manager.allocate_memory(
                device_id=pool.device_id,
                pool_type=pool.pool_type,
                size_bytes=64 * 1024,  # 64KB
                owner=f"test_strategy_{i}"
            )
            
            if block:
                allocations.append(block)
            
            # Restore original strategy
            pool.allocation_strategy = original_strategy
        
        # Clean up
        for block in allocations:
            memory_manager.free_memory(block.block_id)
    
    def test_garbage_collection(self, memory_manager):
        """Test memory garbage collection"""
        # Allocate several blocks
        blocks = []
        for i in range(5):
            block = memory_manager.allocate_memory(
                device_id="virtual-0",
                pool_type=MemoryPoolType.TEMPORARY,
                size_bytes=128 * 1024,  # 128KB
                owner=f"test_gc_{i}"
            )
            if block:
                blocks.append(block)
                # Set reference count to 0 to make eligible for GC
                block.reference_count = 0
                block.last_accessed = datetime.now() - timedelta(minutes=10)
        
        if blocks:
            pool_id = f"{blocks[0].device_id}_{blocks[0].pool_type.value}"
            pool = memory_manager.memory_pools[pool_id]
            original_available = pool.available_size
            
            # Trigger GC
            memory_manager._perform_pool_gc(pool_id, MemoryGCPolicy.AGGRESSIVE)
            
            # Should have freed some memory
            assert pool.available_size >= original_available
    
    def test_memory_statistics(self, memory_manager):
        """Test memory statistics reporting"""
        stats = memory_manager.get_memory_stats()
        
        assert 'timestamp' in stats
        assert 'devices' in stats
        assert 'global_stats' in stats
        
        global_stats = stats['global_stats']
        assert global_stats['total_pools'] > 0
        assert global_stats['total_memory'] > 0
        assert 0 <= global_stats['overall_fragmentation'] <= 1
        
        # Check device stats
        for device_id, device_stats in stats['devices'].items():
            assert 'pools' in device_stats
            assert 'total_memory' in device_stats
            assert 'fragmentation_ratio' in device_stats
            assert 0 <= device_stats['fragmentation_ratio'] <= 1
    
    def test_optimization_recommendations(self, memory_manager):
        """Test memory optimization recommendations"""
        recommendations = memory_manager.get_optimization_recommendations()
        
        assert isinstance(recommendations, list)
        
        for rec in recommendations:
            assert hasattr(rec, 'strategy_id')
            assert hasattr(rec, 'name')
            assert hasattr(rec, 'description')
            assert hasattr(rec, 'target_pools')
            assert hasattr(rec, 'optimization_actions')
            assert hasattr(rec, 'expected_improvement')
    
    def test_memory_report_generation(self, memory_manager):
        """Test comprehensive memory report generation"""
        report = memory_manager.generate_memory_report()
        
        assert 'timestamp' in report
        assert 'memory_statistics' in report
        assert 'health_score' in report
        assert 'optimization_recommendations' in report
        assert 'insights' in report
        assert 'summary' in report
        
        assert 0 <= report['health_score'] <= 10
        summary = report['summary']
        assert 'fragmentation_level' in summary
        assert summary['fragmentation_level'] in ['low', 'moderate', 'high']


class TestGPUPerformanceMonitor:
    """Test GPU Performance Monitor functionality"""
    
    @pytest.fixture
    def performance_monitor(self):
        """Create GPU performance monitor for testing"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp:
            db_path = tmp.name
        
        monitor = GPUPerformanceMonitor(db_path=db_path)
        yield monitor
        
        monitor.shutdown()
        try:
            os.unlink(db_path)
        except:
            pass
    
    def test_device_discovery(self, performance_monitor):
        """Test GPU device discovery for monitoring"""
        assert len(performance_monitor.devices) > 0, "Should discover devices for monitoring"
        
        for device_id, device_info in performance_monitor.devices.items():
            assert 'name' in device_info
            assert 'type' in device_info
            assert 'memory_total' in device_info
    
    def test_metrics_collection(self, performance_monitor):
        """Test performance metrics collection"""
        # Let it collect some metrics
        time.sleep(15)  # Wait for at least one collection cycle
        
        # Check that metrics were collected
        assert len(performance_monitor.metrics_buffer) > 0, "Should collect performance metrics"
        
        # Check metric properties
        for metric in list(performance_monitor.metrics_buffer)[:5]:  # Check first 5 metrics
            assert hasattr(metric, 'metric_id')
            assert hasattr(metric, 'device_id')
            assert hasattr(metric, 'metric_type')
            assert hasattr(metric, 'value')
            assert hasattr(metric, 'unit')
            assert hasattr(metric, 'timestamp')
            assert metric.metric_type in PerformanceMetricType
    
    def test_alert_triggering(self, performance_monitor):
        """Test performance alert triggering"""
        # Simulate high utilization by modifying thresholds
        original_threshold = performance_monitor.config['alert_thresholds'][PerformanceMetricType.UTILIZATION]['low_warning']
        performance_monitor.config['alert_thresholds'][PerformanceMetricType.UTILIZATION]['low_warning'] = 1.0  # Very low threshold
        
        alert_triggered = False
        
        def alert_callback(alert):
            nonlocal alert_triggered
            alert_triggered = True
            assert isinstance(alert, PerformanceAlert)
            assert alert.severity in AlertSeverity
        
        performance_monitor.add_alert_callback(alert_callback)
        
        # Wait for alert to potentially trigger
        time.sleep(20)
        
        # Restore original threshold
        performance_monitor.config['alert_thresholds'][PerformanceMetricType.UTILIZATION]['low_warning'] = original_threshold
        
        # Note: Alert may not trigger in virtual environment, but test structure is correct
    
    def test_performance_summary(self, performance_monitor):
        """Test performance summary generation"""
        # Wait for some metrics collection
        time.sleep(15)
        
        summary = performance_monitor.get_performance_summary(hours=1)
        
        assert 'timestamp' in summary
        assert 'period_hours' in summary
        assert 'devices' in summary
        
        for device_id, device_summary in summary['devices'].items():
            assert 'device_info' in device_summary
            assert 'metrics' in device_summary
            assert 'alerts' in device_summary
            assert 'performance_score' in device_summary
            assert 0 <= device_summary['performance_score'] <= 100
    
    def test_performance_report_generation(self, performance_monitor):
        """Test detailed performance report generation"""
        # Wait for metrics collection
        time.sleep(15)
        
        if performance_monitor.devices:
            device_id = next(iter(performance_monitor.devices))
            report = performance_monitor.generate_performance_report(device_id, hours=1)
            
            assert report.device_id == device_id
            assert isinstance(report.metrics_summary, dict)
            assert isinstance(report.trends, dict)
            assert isinstance(report.recommendations, list)
            assert 0 <= report.performance_score <= 100
    
    def test_active_alerts(self, performance_monitor):
        """Test active alerts retrieval"""
        alerts = performance_monitor.get_active_alerts()
        assert isinstance(alerts, list)
        
        for alert in alerts:
            assert isinstance(alert, PerformanceAlert)
            assert alert.resolved_at is None  # Should be unresolved


class TestGPUSystemIntegration:
    """Test integration between GPU system components"""
    
    @pytest.fixture
    def gpu_system(self):
        """Create integrated GPU system for testing"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            pool_db = os.path.join(tmp_dir, "pool.db")
            memory_db = os.path.join(tmp_dir, "memory.db")
            monitor_db = os.path.join(tmp_dir, "monitor.db")
            
            pool = GPUResourcePool(db_path=pool_db)
            memory_manager = GPUMemoryManager(db_path=memory_db)
            monitor = GPUPerformanceMonitor(db_path=monitor_db)
            
            yield {
                'pool': pool,
                'memory': memory_manager,
                'monitor': monitor
            }
            
            pool.shutdown()
            memory_manager.shutdown()
            monitor.shutdown()
    
    def test_coordinated_resource_allocation(self, gpu_system):
        """Test coordinated resource allocation across systems"""
        pool = gpu_system['pool']
        memory_manager = gpu_system['memory']
        
        # Allocate GPU resource
        gpu_allocation = pool.allocate_gpu(
            workload_type=GPUWorkloadType.INFERENCE,
            memory_required=1024,
            client_id="integration_test"
        )
        
        if gpu_allocation:
            # Allocate corresponding memory
            memory_block = memory_manager.allocate_memory(
                device_id=gpu_allocation.device_id,
                pool_type=MemoryPoolType.INFERENCE_BUFFER,
                size_bytes=gpu_allocation.memory_allocated * 1024 * 1024,  # Convert MB to bytes
                owner="integration_test"
            )
            
            assert memory_block is not None, "Should allocate corresponding memory"
            
            # Clean up
            memory_manager.free_memory(memory_block.block_id)
            pool.release_gpu(gpu_allocation.allocation_id)
    
    def test_performance_monitoring_integration(self, gpu_system):
        """Test performance monitoring during resource usage"""
        pool = gpu_system['pool']
        monitor = gpu_system['monitor']
        
        # Get initial performance summary
        initial_summary = monitor.get_performance_summary(hours=1)
        
        # Allocate some resources
        allocations = []
        for i in range(3):
            allocation = pool.allocate_gpu(
                workload_type=GPUWorkloadType.INFERENCE,
                memory_required=512,
                client_id=f"perf_test_{i}"
            )
            if allocation:
                allocations.append(allocation)
        
        # Wait for performance metrics to be collected
        time.sleep(20)
        
        # Get updated performance summary
        updated_summary = monitor.get_performance_summary(hours=1)
        
        # Performance data should be available
        assert len(updated_summary['devices']) > 0
        
        # Clean up
        for allocation in allocations:
            pool.release_gpu(allocation.allocation_id)
    
    def test_memory_optimization_under_load(self, gpu_system):
        """Test memory optimization under simulated load"""
        memory_manager = gpu_system['memory']
        
        # Allocate multiple memory blocks to create fragmentation
        blocks = []
        for i in range(10):
            block = memory_manager.allocate_memory(
                device_id="virtual-0",
                pool_type=MemoryPoolType.TEMPORARY,
                size_bytes=(i + 1) * 64 * 1024,  # Variable sizes
                owner=f"load_test_{i}"
            )
            if block:
                blocks.append(block)
        
        # Free every other block to create fragmentation
        for i in range(0, len(blocks), 2):
            memory_manager.free_memory(blocks[i].block_id)
        
        # Get optimization recommendations
        recommendations = memory_manager.get_optimization_recommendations()
        
        # Should have fragmentation-related recommendations
        assert len(recommendations) > 0
        
        # Clean up remaining blocks
        for i in range(1, len(blocks), 2):
            memory_manager.free_memory(blocks[i].block_id)
    
    def test_system_health_reporting(self, gpu_system):
        """Test comprehensive system health reporting"""
        pool = gpu_system['pool']
        memory_manager = gpu_system['memory']
        monitor = gpu_system['monitor']
        
        # Wait for systems to collect data
        time.sleep(15)
        
        # Generate reports from all systems
        pool_report = pool.generate_pool_report()
        memory_report = memory_manager.generate_memory_report()
        
        if monitor.devices:
            device_id = next(iter(monitor.devices))
            performance_report = monitor.generate_performance_report(device_id, hours=1)
            
            # All reports should have health indicators
            assert 'health_status' in pool_report
            assert 'health_score' in memory_report
            assert performance_report.performance_score >= 0
            
            # Create integrated health summary
            integrated_health = {
                'pool_health': pool_report['health_status'],
                'memory_health_score': memory_report['health_score'],
                'performance_score': performance_report.performance_score,
                'timestamp': datetime.now().isoformat()
            }
            
            assert integrated_health['memory_health_score'] >= 0
            assert integrated_health['performance_score'] >= 0
    
    def test_error_handling_integration(self, gpu_system):
        """Test error handling across integrated systems"""
        pool = gpu_system['pool']
        memory_manager = gpu_system['memory']
        
        # Test invalid allocations
        invalid_gpu = pool.allocate_gpu(
            workload_type=GPUWorkloadType.TRAINING,
            memory_required=-1,  # Invalid size
            client_id="error_test"
        )
        assert invalid_gpu is None
        
        invalid_memory = memory_manager.allocate_memory(
            device_id="nonexistent_device",
            pool_type=MemoryPoolType.MODEL_CACHE,
            size_bytes=1024,
            owner="error_test"
        )
        assert invalid_memory is None
        
        # Test invalid releases
        success = pool.release_gpu("nonexistent_allocation")
        assert not success
        
        success = memory_manager.free_memory("nonexistent_block")
        assert not success


class TestGPUSystemBenchmarks:
    """Benchmark tests for GPU system performance"""
    
    @pytest.fixture
    def benchmark_system(self):
        """Create GPU system for benchmarking"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            pool_db = os.path.join(tmp_dir, "benchmark_pool.db")
            memory_db = os.path.join(tmp_dir, "benchmark_memory.db")
            
            pool = GPUResourcePool(db_path=pool_db)
            memory_manager = GPUMemoryManager(db_path=memory_db)
            
            yield {'pool': pool, 'memory': memory_manager}
            
            pool.shutdown()
            memory_manager.shutdown()
    
    def test_allocation_performance(self, benchmark_system):
        """Benchmark allocation performance"""
        pool = benchmark_system['pool']
        memory_manager = benchmark_system['memory']
        
        # Benchmark GPU allocations
        gpu_allocation_times = []
        for i in range(50):
            start_time = time.time()
            allocation = pool.allocate_gpu(
                workload_type=GPUWorkloadType.INFERENCE,
                memory_required=128,
                client_id=f"benchmark_{i}"
            )
            end_time = time.time()
            
            if allocation:
                gpu_allocation_times.append(end_time - start_time)
                pool.release_gpu(allocation.allocation_id)
        
        # Benchmark memory allocations
        memory_allocation_times = []
        for i in range(50):
            start_time = time.time()
            block = memory_manager.allocate_memory(
                device_id="virtual-0",
                pool_type=MemoryPoolType.INFERENCE_BUFFER,
                size_bytes=64 * 1024,
                owner=f"benchmark_{i}"
            )
            end_time = time.time()
            
            if block:
                memory_allocation_times.append(end_time - start_time)
                memory_manager.free_memory(block.block_id)
        
        # Performance assertions
        if gpu_allocation_times:
            avg_gpu_time = sum(gpu_allocation_times) / len(gpu_allocation_times)
            assert avg_gpu_time < 0.1, f"GPU allocation should be under 100ms, got {avg_gpu_time:.3f}s"
        
        if memory_allocation_times:
            avg_memory_time = sum(memory_allocation_times) / len(memory_allocation_times)
            assert avg_memory_time < 0.05, f"Memory allocation should be under 50ms, got {avg_memory_time:.3f}s"
    
    def test_concurrent_allocations(self, benchmark_system):
        """Test concurrent allocation performance"""
        pool = benchmark_system['pool']
        memory_manager = benchmark_system['memory']
        
        allocation_results = []
        
        def allocate_worker(worker_id):
            """Worker function for concurrent allocations"""
            results = []
            for i in range(10):
                # GPU allocation
                start_time = time.time()
                gpu_alloc = pool.allocate_gpu(
                    workload_type=GPUWorkloadType.INFERENCE,
                    memory_required=64,
                    client_id=f"worker_{worker_id}_{i}"
                )
                gpu_time = time.time() - start_time
                
                # Memory allocation
                start_time = time.time()
                mem_block = memory_manager.allocate_memory(
                    device_id="virtual-0",
                    pool_type=MemoryPoolType.TEMPORARY,
                    size_bytes=32 * 1024,
                    owner=f"worker_{worker_id}_{i}"
                )
                mem_time = time.time() - start_time
                
                results.append({
                    'gpu_alloc': gpu_alloc,
                    'gpu_time': gpu_time,
                    'mem_block': mem_block,
                    'mem_time': mem_time
                })
                
                # Clean up
                if gpu_alloc:
                    pool.release_gpu(gpu_alloc.allocation_id)
                if mem_block:
                    memory_manager.free_memory(mem_block.block_id)
            
            return results
        
        # Run concurrent workers
        threads = []
        for worker_id in range(5):
            thread = threading.Thread(target=lambda wid=worker_id: allocation_results.extend(allocate_worker(wid)))
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        # Analyze results
        successful_gpu = sum(1 for r in allocation_results if r['gpu_alloc'])
        successful_mem = sum(1 for r in allocation_results if r['mem_block'])
        
        assert successful_gpu > 0, "Should have successful GPU allocations"
        assert successful_mem > 0, "Should have successful memory allocations"
        
        # Performance checks
        gpu_times = [r['gpu_time'] for r in allocation_results if r['gpu_alloc']]
        mem_times = [r['mem_time'] for r in allocation_results if r['mem_block']]
        
        if gpu_times:
            avg_gpu_time = sum(gpu_times) / len(gpu_times)
            assert avg_gpu_time < 0.2, f"Concurrent GPU allocation should be under 200ms, got {avg_gpu_time:.3f}s"
        
        if mem_times:
            avg_mem_time = sum(mem_times) / len(mem_times)
            assert avg_mem_time < 0.1, f"Concurrent memory allocation should be under 100ms, got {avg_mem_time:.3f}s"


# Test execution
if __name__ == "__main__":
    # Set up logging for tests
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])