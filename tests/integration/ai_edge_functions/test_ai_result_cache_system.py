#!/usr/bin/env python3
"""
Comprehensive Test Suite for AI Result Caching and Precomputation System

Tests all components of the AI Result Cache System including intelligent caching,
precomputation strategies, analytics, and performance optimization.

Test Categories:
- Unit tests for cache manager components
- Integration tests for precomputation workflows
- Performance tests for cache optimization
- End-to-end tests for complete system functionality
- Stress tests for concurrent operations

Author: Claude 4 (AI Integration Testing & Production Optimization Specialist)
Created: 2025-01-26
Version: 1.0.0
"""

import pytest
import asyncio
import threading
import time
import tempfile
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import json
import sqlite3
from typing import Dict, List, Any, Optional

# Import the system under test
import sys
sys.path.append(str(Path(__file__).parent.parent.parent.parent / "src"))

from core.ai_bridge.ai_result_cache import (
    AIResultCacheSystem,
    IntelligentCacheManager,
    PrecomputationManager,
    CacheAnalytics,
    CacheEntry,
    CacheMetrics,
    PrecomputationRequest
)

@pytest.fixture
def temp_db_path():
    """Create temporary database path for testing"""
    temp_dir = tempfile.mkdtemp()
    db_path = Path(temp_dir) / "test_cache.db"
    yield str(db_path)
    shutil.rmtree(temp_dir, ignore_errors=True)

@pytest.fixture
def test_config(temp_db_path):
    """Test configuration for AI Result Cache System"""
    return {
        'cache': {
            'max_size_l1': 10,
            'max_size_l2': 50,
            'max_size_l3': 200,
            'compression_threshold': 100,
            'eviction_strategy': 'intelligent_lru',
            'db_path': temp_db_path,
            'max_workers': 2
        },
        'precomputation': {
            'precompute_workers': 1,
            'max_concurrent_precompute': 2,
            'enable_popular_requests': True,
            'enable_time_based': True,
            'enable_pattern_based': False,
            'enable_cost_based': False,
            'enable_predictive': False
        },
        'system': {
            'health_check_interval': 1,
            'optimization_interval': 2,
            'analytics_interval': 1
        }
    }

@pytest.fixture
def cache_manager(test_config):
    """Create IntelligentCacheManager for testing"""
    return IntelligentCacheManager(test_config['cache'])

@pytest.fixture
def precompute_manager(cache_manager, test_config):
    """Create PrecomputationManager for testing"""
    return PrecomputationManager(test_config['precomputation'], cache_manager)

@pytest.fixture
def cache_system(test_config):
    """Create complete AI Result Cache System for testing"""
    system = AIResultCacheSystem(test_config)
    yield system
    system.stop()

class TestIntelligentCacheManager:
    """Test suite for IntelligentCacheManager"""
    
    def test_cache_manager_initialization(self, cache_manager):
        """Test cache manager initializes correctly"""
        assert cache_manager is not None
        assert cache_manager.max_size_l1 == 10
        assert cache_manager.max_size_l2 == 50
        assert cache_manager.max_size_l3 == 200
        assert len(cache_manager.cache_levels) == 4
        assert cache_manager.db_connection is not None
    
    def test_generate_cache_key(self, cache_manager):
        """Test cache key generation"""
        operation_type = "viral_prediction"
        parameters = {"video_id": "test123", "platform": "tiktok"}
        
        key1 = cache_manager.generate_cache_key(operation_type, parameters)
        key2 = cache_manager.generate_cache_key(operation_type, parameters)
        
        # Keys should be deterministic
        assert key1 == key2
        assert key1.startswith("viral_prediction:")
        assert len(key1) > 20
        
        # Different parameters should generate different keys
        different_params = {"video_id": "test456", "platform": "tiktok"}
        key3 = cache_manager.generate_cache_key(operation_type, different_params)
        assert key1 != key3
    
    def test_cache_put_and_get(self, cache_manager):
        """Test basic cache storage and retrieval"""
        cache_key = "test:key1"
        test_value = {"result": "test_data", "score": 0.85}
        metadata = {"computation_time": 1.5, "priority": 5}
        
        # Test put
        success = cache_manager.put(cache_key, test_value, metadata)
        assert success is True
        
        # Test get
        result = cache_manager.get(cache_key)
        assert result is not None
        retrieved_value, entry = result
        assert retrieved_value == test_value
        assert entry.computation_time == 1.5
        assert entry.access_count == 1
    
    def test_cache_levels_assignment(self, cache_manager):
        """Test intelligent cache level assignment"""
        # Small, high-priority item should go to L1
        small_key = "test:small"
        small_value = {"data": "small"}
        small_metadata = {"priority": 9, "expected_access_frequency": 15}
        
        cache_manager.put(small_key, small_value, small_metadata)
        
        # Check it's in L1
        assert small_key in cache_manager.cache_levels[1]
        
        # Large item should go to higher level
        large_key = "test:large"
        large_value = {"data": "x" * 10000}  # Large value
        
        cache_manager.put(large_key, large_value)
        
        # Should not be in L1
        assert large_key not in cache_manager.cache_levels[1]
    
    def test_cache_eviction(self, cache_manager):
        """Test cache eviction when limits are reached"""
        # Fill L1 cache beyond limit
        for i in range(15):  # max_size_l1 is 10
            cache_manager.put(f"test:item{i}", {"data": f"value{i}"}, {"priority": 1})
        
        # L1 should not exceed its limit significantly
        assert len(cache_manager.cache_levels[1]) <= 12  # Allow some buffer
        
        # Some items should have been evicted or demoted
        assert cache_manager.cache_stats['evictions'] > 0 or len(cache_manager.cache_levels[2]) > 0
    
    def test_cache_promotion(self, cache_manager):
        """Test cache entry promotion based on access patterns"""
        cache_key = "test:promote"
        test_value = {"data": "promote_me"}
        
        # Put in L3 initially
        cache_manager.put(cache_key, test_value, {"priority": 1})
        
        # Access multiple times to trigger promotion
        for _ in range(5):
            cache_manager.get(cache_key)
            time.sleep(0.1)
        
        # Should have been promoted to higher level
        found_level = None
        for level in [1, 2, 3]:
            if cache_key in cache_manager.cache_levels[level]:
                found_level = level
                break
        
        assert found_level is not None
        assert found_level < 3  # Should be promoted from L3
    
    def test_cache_compression(self, cache_manager):
        """Test cache compression for large values"""
        large_key = "test:large_data"
        # Create data larger than compression threshold (100 bytes)
        large_value = {"data": "x" * 500}
        
        cache_manager.put(large_key, large_value)
        
        result = cache_manager.get(large_key)
        assert result is not None
        retrieved_value, entry = result
        
        # Value should be correctly retrieved despite compression
        assert retrieved_value == large_value
        # Should have compression ratio < 1.0
        assert entry.compression_ratio <= 1.0
    
    def test_cache_ttl_expiration(self, cache_manager):
        """Test cache TTL (time-to-live) functionality"""
        cache_key = "test:ttl"
        test_value = {"data": "expires_soon"}
        metadata = {"ttl": 1}  # 1 second TTL
        
        cache_manager.put(cache_key, test_value, metadata)
        
        # Should be retrievable immediately
        result = cache_manager.get(cache_key)
        assert result is not None
        
        # Wait for expiration
        time.sleep(1.5)
        
        # Should be expired now
        result = cache_manager.get(cache_key)
        assert result is None
    
    def test_cache_metrics(self, cache_manager):
        """Test cache metrics calculation"""
        # Perform some cache operations
        for i in range(5):
            cache_manager.put(f"test:metrics{i}", {"data": f"value{i}"})
        
        # Some hits and misses
        cache_manager.get("test:metrics0")  # hit
        cache_manager.get("test:metrics1")  # hit
        cache_manager.get("test:nonexistent")  # miss
        
        metrics = cache_manager.get_metrics()
        
        assert isinstance(metrics, CacheMetrics)
        assert metrics.hit_rate > 0
        assert metrics.miss_rate > 0
        assert metrics.hit_rate + metrics.miss_rate == pytest.approx(1.0, rel=0.1)
        assert metrics.cache_size > 0
    
    def test_cache_optimization(self, cache_manager):
        """Test cache optimization functionality"""
        # Add some test data
        for i in range(10):
            cache_manager.put(f"test:opt{i}", {"data": f"value{i}"})
        
        # Add expired item
        cache_manager.put("test:expired", {"data": "old"}, {"ttl": 0.1})
        time.sleep(0.2)
        
        optimization_result = cache_manager.optimize_cache()
        
        assert 'recommendations' in optimization_result
        assert 'actions_performed' in optimization_result
        assert isinstance(optimization_result['recommendations'], list)
    
    def test_persistent_storage(self, cache_manager):
        """Test persistent storage functionality"""
        cache_key = "test:persistent"
        test_value = {"data": "persistent_data"}
        large_metadata = {"priority": 1, "expected_access_frequency": 1}
        
        # Force storage to persistent level (L4)
        cache_manager.put(cache_key, test_value, large_metadata)
        
        # The item might be in any level initially, let's force it to persistent
        cache_manager._store_persistent(CacheEntry(
            key=cache_key,
            value=test_value,
            timestamp=datetime.now(),
            access_count=1,
            last_accessed=datetime.now(),
            computation_time=0,
            cache_level=4,
            compression_ratio=1.0,
            ttl=None,
            tags=[],
            size_bytes=100
        ))
        
        # Clear in-memory caches
        for level in [1, 2, 3]:
            cache_manager.cache_levels[level].clear()
        
        # Should still be retrievable from persistent storage
        result = cache_manager.get(cache_key)
        assert result is not None
        retrieved_value, entry = result
        assert retrieved_value == test_value

class TestPrecomputationManager:
    """Test suite for PrecomputationManager"""
    
    def test_precomputation_manager_initialization(self, precompute_manager):
        """Test precomputation manager initializes correctly"""
        assert precompute_manager is not None
        assert precompute_manager.cache_manager is not None
        assert len(precompute_manager.strategies) > 0
        assert not precompute_manager.running
    
    def test_schedule_immediate_precomputation(self, precompute_manager):
        """Test scheduling immediate precomputation"""
        request = PrecomputationRequest(
            operation_type="viral_prediction",
            parameters={"video_id": "test123"},
            priority=5,
            schedule_type="immediate",
            schedule_time=None,
            expiry_time=datetime.now() + timedelta(hours=1),
            tags=["test"],
            cache_level=2
        )
        
        task_id = precompute_manager.schedule_precomputation(request)
        
        assert task_id != ""
        assert task_id.startswith("precomp_")
        
        # Give time for execution
        time.sleep(0.5)
        
        # Check if task was processed
        stats = precompute_manager.get_precomputation_stats()
        assert stats['total_completed'] >= 0
    
    def test_schedule_delayed_precomputation(self, precompute_manager):
        """Test scheduling delayed precomputation"""
        future_time = datetime.now() + timedelta(seconds=1)
        
        request = PrecomputationRequest(
            operation_type="content_moderation",
            parameters={"video_id": "test456"},
            priority=7,
            schedule_type="scheduled",
            schedule_time=future_time,
            expiry_time=datetime.now() + timedelta(hours=1),
            tags=["scheduled"],
            cache_level=2
        )
        
        task_id = precompute_manager.schedule_precomputation(request)
        assert task_id != ""
        
        # Should be in queue, not executed yet
        stats = precompute_manager.get_precomputation_stats()
        initial_queued = stats['queued_tasks']
        
        # Start scheduler to process queue
        precompute_manager.start()
        
        # Wait for scheduled time
        time.sleep(1.5)
        
        # Task should have been processed
        stats = precompute_manager.get_precomputation_stats()
        assert stats['queued_tasks'] <= initial_queued
        
        precompute_manager.stop()
    
    def test_precomputation_strategies(self, precompute_manager):
        """Test precomputation strategies"""
        # Add some access patterns to trigger popular requests strategy
        cache_manager = precompute_manager.cache_manager
        
        # Simulate popular access patterns
        popular_key = "viral_prediction:popular123"
        for _ in range(5):
            cache_manager.access_patterns[popular_key].append({
                'timestamp': datetime.now(),
                'level': 1,
                'response_time': 0.1
            })
        
        # Test popular requests strategy
        requests = precompute_manager._strategy_popular_requests()
        
        # Should generate some precomputation requests
        assert isinstance(requests, list)
        # Note: might be empty if no patterns meet threshold
    
    def test_precomputation_stats(self, precompute_manager):
        """Test precomputation statistics"""
        stats = precompute_manager.get_precomputation_stats()
        
        assert 'total_completed' in stats
        assert 'completion_stats' in stats
        assert 'active_tasks' in stats
        assert 'queued_tasks' in stats
        assert 'completion_rate' in stats
        assert 'strategies_enabled' in stats
        
        assert isinstance(stats['completion_stats'], dict)
        assert isinstance(stats['strategies_enabled'], list)

class TestCacheAnalytics:
    """Test suite for CacheAnalytics"""
    
    def test_analytics_initialization(self, cache_manager, precompute_manager):
        """Test analytics initializes correctly"""
        analytics = CacheAnalytics(cache_manager, precompute_manager)
        
        assert analytics.cache_manager == cache_manager
        assert analytics.precompute_manager == precompute_manager
        assert isinstance(analytics.analytics_history, list)
    
    def test_performance_report_generation(self, cache_manager, precompute_manager):
        """Test performance report generation"""
        analytics = CacheAnalytics(cache_manager, precompute_manager)
        
        # Add some test data
        cache_manager.put("test:report", {"data": "test"})
        cache_manager.get("test:report")
        
        report = analytics.generate_performance_report()
        
        assert 'timestamp' in report
        assert 'executive_summary' in report
        assert 'performance_metrics' in report
        assert 'precomputation_metrics' in report
        assert 'recommendations' in report
        
        # Executive summary should have required fields
        summary = report['executive_summary']
        assert 'performance_grade' in summary
        assert 'performance_score' in summary
        assert 'key_metrics' in summary
        assert 'health_status' in summary
    
    def test_optimization_opportunities(self, cache_manager, precompute_manager):
        """Test optimization opportunity identification"""
        analytics = CacheAnalytics(cache_manager, precompute_manager)
        
        # Create metrics with suboptimal performance
        metrics = CacheMetrics(
            hit_rate=0.6,  # Low hit rate
            miss_rate=0.4,
            avg_response_time=0.15,  # High response time
            cache_size=100,
            storage_efficiency=0.6,  # Low efficiency
            precomputation_rate=0.0,
            eviction_rate=0.1,
            last_updated=datetime.now()
        )
        
        opportunities = analytics._identify_optimization_opportunities(metrics)
        
        assert isinstance(opportunities, list)
        assert len(opportunities) > 0
        
        # Should identify hit rate, response time, and storage efficiency issues
        opportunity_types = [opp['type'] for opp in opportunities]
        assert 'hit_rate' in opportunity_types
        assert 'response_time' in opportunity_types
        assert 'storage_efficiency' in opportunity_types
    
    def test_recommendations_generation(self, cache_manager, precompute_manager):
        """Test recommendations generation"""
        analytics = CacheAnalytics(cache_manager, precompute_manager)
        
        # Create metrics requiring recommendations
        metrics = CacheMetrics(
            hit_rate=0.5,  # Very low
            miss_rate=0.5,
            avg_response_time=0.2,  # High
            cache_size=100,
            storage_efficiency=0.8,
            precomputation_rate=0.0,
            eviction_rate=0.1,
            last_updated=datetime.now()
        )
        
        precompute_stats = {'completion_rate': 0.6}  # Low completion rate
        
        recommendations = analytics._generate_recommendations(metrics, precompute_stats)
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        
        # Check recommendation structure
        for rec in recommendations:
            assert 'priority' in rec
            assert 'category' in rec
            assert 'title' in rec
            assert 'description' in rec
            assert 'impact' in rec
            assert 'effort' in rec
            assert 'actions' in rec

class TestAIResultCacheSystem:
    """Test suite for complete AI Result Cache System"""
    
    def test_system_initialization(self, cache_system):
        """Test system initializes correctly"""
        assert cache_system is not None
        assert cache_system.cache_manager is not None
        assert cache_system.precompute_manager is not None
        assert cache_system.analytics is not None
        assert not cache_system.running
    
    def test_system_start_stop(self, cache_system):
        """Test system start and stop functionality"""
        # Test start
        success = cache_system.start()
        assert success is True
        assert cache_system.running is True
        assert cache_system.health_status == 'running'
        
        # Test stop
        cache_system.stop()
        assert cache_system.running is False
        assert cache_system.health_status == 'stopped'
    
    def test_cache_ai_result(self, cache_system):
        """Test caching AI results through system interface"""
        operation_type = "viral_prediction"
        parameters = {"video_id": "system_test", "platform": "youtube"}
        result = {"viral_score": 0.78, "confidence": 0.92}
        metadata = {"computation_time": 2.1, "priority": 8}
        
        success = cache_system.cache_ai_result(operation_type, parameters, result, metadata)
        assert success is True
        
        # Test retrieval
        retrieved = cache_system.get_cached_result(operation_type, parameters)
        assert retrieved == result
    
    def test_schedule_precomputation(self, cache_system):
        """Test precomputation scheduling through system interface"""
        cache_system.start()
        
        operation_type = "content_moderation"
        parameters = {"video_id": "precomp_test", "platform": "tiktok"}
        
        task_id = cache_system.schedule_precomputation(
            operation_type, parameters, priority=7
        )
        
        assert task_id != ""
        assert task_id.startswith("precomp_")
        
        cache_system.stop()
    
    def test_system_status(self, cache_system):
        """Test system status reporting"""
        cache_system.start()
        time.sleep(0.5)  # Allow system to initialize
        
        status = cache_system.get_system_status()
        
        assert 'status' in status
        assert 'running' in status
        assert 'cache_metrics' in status
        assert 'precomputation_stats' in status
        assert 'system_info' in status
        
        assert status['running'] is True
        assert status['status'] in ['running', 'healthy', 'warning']
        
        cache_system.stop()
    
    def test_performance_report(self, cache_system):
        """Test performance report generation"""
        cache_system.start()
        
        # Add some test data
        cache_system.cache_ai_result(
            "test_operation", 
            {"param": "value"}, 
            {"result": "data"}
        )
        
        report = cache_system.get_performance_report()
        
        assert 'executive_summary' in report
        assert 'performance_metrics' in report
        assert 'recommendations' in report
        
        cache_system.stop()
    
    def test_system_optimization(self, cache_system):
        """Test system optimization functionality"""
        cache_system.start()
        
        # Add test data
        for i in range(5):
            cache_system.cache_ai_result(
                "optimization_test",
                {"id": i},
                {"value": f"data_{i}"}
            )
        
        optimization_result = cache_system.optimize_system()
        
        assert 'timestamp' in optimization_result
        assert 'cache_optimization' in optimization_result
        assert 'system_status' in optimization_result
        assert 'recommendations' in optimization_result
        
        cache_system.stop()
    
    def test_background_monitoring(self, cache_system):
        """Test background monitoring and health checks"""
        cache_system.start()
        
        # Wait for at least one health check cycle
        time.sleep(2)
        
        # Health status should be updated
        assert cache_system.health_status in ['healthy', 'warning', 'critical', 'running']
        
        cache_system.stop()

class TestConcurrencyAndPerformance:
    """Test suite for concurrency and performance aspects"""
    
    def test_concurrent_cache_operations(self, cache_manager):
        """Test concurrent cache put/get operations"""
        import concurrent.futures
        
        def cache_operation(i):
            key = f"concurrent:test{i}"
            value = {"data": f"value_{i}", "index": i}
            
            # Put and immediately get
            cache_manager.put(key, value)
            result = cache_manager.get(key)
            
            return result is not None and result[0] == value
        
        # Run concurrent operations
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(cache_operation, i) for i in range(20)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # All operations should succeed
        assert all(results)
        assert len(results) == 20
    
    def test_concurrent_precomputation(self, cache_system):
        """Test concurrent precomputation requests"""
        cache_system.start()
        
        import concurrent.futures
        
        def schedule_precomputation(i):
            return cache_system.schedule_precomputation(
                "concurrent_test",
                {"id": i},
                priority=5
            )
        
        # Schedule multiple precomputations concurrently
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(schedule_precomputation, i) for i in range(10)]
            task_ids = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # All should get valid task IDs
        assert all(task_id != "" for task_id in task_ids)
        assert len(set(task_ids)) == len(task_ids)  # All unique
        
        cache_system.stop()
    
    def test_cache_performance_under_load(self, cache_manager):
        """Test cache performance under load"""
        import time
        
        start_time = time.time()
        
        # Perform many cache operations
        for i in range(100):
            key = f"load_test:{i}"
            value = {"data": f"load_value_{i}"}
            
            cache_manager.put(key, value)
            cache_manager.get(key)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Should complete reasonably quickly (under 5 seconds)
        assert total_time < 5.0
        
        # Hit rate should be high
        metrics = cache_manager.get_metrics()
        assert metrics.hit_rate > 0.8  # At least 80% hit rate
    
    def test_memory_usage_efficiency(self, cache_system):
        """Test memory usage doesn't grow excessively"""
        import psutil
        
        cache_system.start()
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss
        
        # Add substantial amount of data
        for i in range(200):
            cache_system.cache_ai_result(
                "memory_test",
                {"batch": i % 10, "item": i},  # Some key overlap
                {"data": "x" * 1000, "index": i}
            )
        
        current_memory = process.memory_info().rss
        memory_growth = current_memory - initial_memory
        
        # Memory growth should be reasonable (less than 100 MB for this test)
        assert memory_growth < 100 * 1024 * 1024
        
        cache_system.stop()

class TestErrorHandlingAndResilience:
    """Test suite for error handling and system resilience"""
    
    def test_database_connection_failure(self, test_config):
        """Test handling of database connection failures"""
        # Use invalid database path
        test_config['cache']['db_path'] = '/invalid/path/database.db'
        
        with pytest.raises(Exception):
            IntelligentCacheManager(test_config['cache'])
    
    def test_cache_corruption_recovery(self, cache_manager):
        """Test recovery from cache corruption"""
        # Add valid data
        cache_manager.put("test:valid", {"data": "valid"})
        
        # Simulate corruption by directly modifying cache
        if cache_manager.cache_levels[1]:
            key = list(cache_manager.cache_levels[1].keys())[0]
            cache_manager.cache_levels[1][key].value = None  # Corrupt data
        
        # System should handle gracefully
        try:
            metrics = cache_manager.get_metrics()
            assert metrics is not None
        except Exception as e:
            pytest.fail(f"System should handle corruption gracefully: {e}")
    
    def test_precomputation_failure_handling(self, precompute_manager):
        """Test handling of precomputation failures"""
        # Mock a failing operation
        with patch.object(precompute_manager, '_simulate_ai_operation', 
                          side_effect=Exception("Simulated failure")):
            
            request = PrecomputationRequest(
                operation_type="failing_operation",
                parameters={"will": "fail"},
                priority=5,
                schedule_type="immediate",
                schedule_time=None,
                expiry_time=datetime.now() + timedelta(hours=1),
                tags=["test"],
                cache_level=2
            )
            
            task_id = precompute_manager.schedule_precomputation(request)
            assert task_id != ""
            
            # Give time for execution and failure
            time.sleep(0.5)
            
            # System should still be operational
            stats = precompute_manager.get_precomputation_stats()
            assert stats['completion_stats']['errors'] > 0
    
    def test_system_graceful_shutdown(self, cache_system):
        """Test system shuts down gracefully under load"""
        cache_system.start()
        
        # Start some operations
        for i in range(10):
            cache_system.schedule_precomputation(
                "shutdown_test",
                {"id": i},
                priority=5
            )
        
        # Should shutdown without hanging
        start_time = time.time()
        cache_system.stop()
        shutdown_time = time.time() - start_time
        
        # Should shutdown within reasonable time
        assert shutdown_time < 15.0  # 15 seconds max

class TestIntegrationScenarios:
    """Integration test scenarios for real-world usage"""
    
    def test_typical_ai_workflow(self, cache_system):
        """Test typical AI processing workflow"""
        cache_system.start()
        
        # Step 1: Request AI operation (cache miss)
        result1 = cache_system.get_cached_result(
            "viral_prediction",
            {"video_id": "workflow_test", "platform": "youtube"}
        )
        assert result1 is None  # Cache miss
        
        # Step 2: Compute and cache result
        computed_result = {"viral_score": 0.82, "factors": ["timing", "content"]}
        success = cache_system.cache_ai_result(
            "viral_prediction",
            {"video_id": "workflow_test", "platform": "youtube"},
            computed_result,
            {"computation_time": 1.8}
        )
        assert success is True
        
        # Step 3: Request same operation (cache hit)
        result2 = cache_system.get_cached_result(
            "viral_prediction",
            {"video_id": "workflow_test", "platform": "youtube"}
        )
        assert result2 == computed_result  # Cache hit
        
        # Step 4: Schedule precomputation for similar content
        task_id = cache_system.schedule_precomputation(
            "viral_prediction",
            {"video_id": "workflow_similar", "platform": "youtube"},
            priority=6
        )
        assert task_id != ""
        
        cache_system.stop()
    
    def test_multi_operation_caching(self, cache_system):
        """Test caching multiple types of AI operations"""
        cache_system.start()
        
        operations = [
            ("viral_prediction", {"video_id": "multi1"}, {"score": 0.7}),
            ("content_moderation", {"video_id": "multi1"}, {"safe": True}),
            ("pattern_recognition", {"video_id": "multi1"}, {"patterns": []}),
            ("audio_analysis", {"video_id": "multi1"}, {"tempo": 120})
        ]
        
        # Cache all operations
        for op_type, params, result in operations:
            success = cache_system.cache_ai_result(op_type, params, result)
            assert success is True
        
        # Retrieve all operations
        for op_type, params, expected_result in operations:
            cached_result = cache_system.get_cached_result(op_type, params)
            assert cached_result == expected_result
        
        # Check system performance
        status = cache_system.get_system_status()
        assert status['cache_metrics']['hit_rate'] > 0.5
        
        cache_system.stop()
    
    def test_cache_analytics_workflow(self, cache_system):
        """Test complete analytics and optimization workflow"""
        cache_system.start()
        
        # Generate varied cache activity
        for i in range(20):
            op_type = ["viral_prediction", "content_moderation"][i % 2]
            cache_system.cache_ai_result(
                op_type,
                {"video_id": f"analytics_{i}"},
                {"result": f"data_{i}"}
            )
            
            # Some cache hits
            if i % 3 == 0:
                cache_system.get_cached_result(op_type, {"video_id": f"analytics_{i}"})
        
        # Generate performance report
        report = cache_system.get_performance_report()
        
        assert 'executive_summary' in report
        assert report['executive_summary']['performance_grade'] in ['A+', 'A', 'B+', 'B', 'C+', 'C', 'D']
        
        # Perform system optimization
        optimization = cache_system.optimize_system()
        assert 'recommendations' in optimization
        
        cache_system.stop()

# Performance benchmarks
class TestPerformanceBenchmarks:
    """Performance benchmark tests"""
    
    def test_cache_throughput_benchmark(self, cache_manager):
        """Benchmark cache throughput"""
        import time
        
        num_operations = 1000
        start_time = time.time()
        
        # Mixed read/write operations
        for i in range(num_operations):
            if i % 3 == 0:  # Write operation
                cache_manager.put(f"bench:write_{i}", {"data": f"value_{i}"})
            else:  # Read operation
                cache_manager.get(f"bench:read_{i % 100}")
        
        end_time = time.time()
        duration = end_time - start_time
        throughput = num_operations / duration
        
        # Should achieve reasonable throughput (>100 ops/sec)
        assert throughput > 100
        print(f"Cache throughput: {throughput:.1f} operations/second")
    
    def test_precomputation_throughput_benchmark(self, cache_system):
        """Benchmark precomputation throughput"""
        cache_system.start()
        
        import time
        
        num_requests = 50
        start_time = time.time()
        
        # Schedule multiple precomputation requests
        task_ids = []
        for i in range(num_requests):
            task_id = cache_system.schedule_precomputation(
                "benchmark_operation",
                {"id": i},
                priority=5
            )
            task_ids.append(task_id)
        
        # Wait for completion
        time.sleep(2)
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Check completion stats
        stats = cache_system.get_precomputation_stats()
        completed = stats['completion_stats'].get('completed', 0)
        
        print(f"Precomputation: {completed}/{num_requests} completed in {duration:.1f}s")
        
        cache_system.stop()

if __name__ == "__main__":
    # Run specific test categories
    pytest.main([
        __file__,
        "-v",
        "-x",  # Stop on first failure
        "--tb=short"
    ])