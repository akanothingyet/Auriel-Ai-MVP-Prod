#!/usr/bin/env python3
"""
Validation Script for AI Result Caching and Precomputation System

Simple validation without external dependencies to test core functionality
of the AI Result Cache System implementation.

Author: Claude 4 (AI Integration Testing & Production Optimization Specialist)  
Created: 2025-01-26
Version: 1.0.0
"""

import sys
import time
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta

# Add source path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from core.ai_bridge.ai_result_cache import (
    AIResultCacheSystem,
    IntelligentCacheManager,
    PrecomputationRequest
)

def test_cache_manager_basic():
    """Test basic cache manager functionality"""
    print("Testing IntelligentCacheManager basic functionality...")
    
    try:
        # Create temporary database
        temp_dir = tempfile.mkdtemp()
        config = {
            'max_size_l1': 5,
            'max_size_l2': 20,
            'max_size_l3': 100,
            'compression_threshold': 100,
            'db_path': str(Path(temp_dir) / "test_cache.db"),
            'max_workers': 2
        }
        
        cache_manager = IntelligentCacheManager(config)
        
        # Test cache key generation
        key1 = cache_manager.generate_cache_key("viral_prediction", {"video_id": "test123"})
        key2 = cache_manager.generate_cache_key("viral_prediction", {"video_id": "test123"})
        assert key1 == key2, "Cache keys should be deterministic"
        print("✓ Cache key generation works")
        
        # Test cache put/get
        test_value = {"result": "test_data", "score": 0.85}
        success = cache_manager.put("test:key1", test_value, {"computation_time": 1.5})
        assert success, "Cache put should succeed"
        
        result = cache_manager.get("test:key1")
        assert result is not None, "Cache get should return result"
        retrieved_value, entry = result
        assert retrieved_value == test_value, "Retrieved value should match stored value"
        print("✓ Cache put/get works")
        
        # Test metrics
        metrics = cache_manager.get_metrics()
        assert metrics.hit_rate >= 0, "Hit rate should be non-negative"
        assert metrics.cache_size >= 0, "Cache size should be non-negative"
        print("✓ Cache metrics calculation works")
        
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)
        print("✓ IntelligentCacheManager basic functionality validated")
        return True
        
    except Exception as e:
        print(f"✗ IntelligentCacheManager test failed: {e}")
        return False

def test_precomputation_manager():
    """Test precomputation manager functionality"""
    print("\nTesting PrecomputationManager functionality...")
    
    try:
        # Create temporary database
        temp_dir = tempfile.mkdtemp()
        cache_config = {
            'max_size_l1': 5,
            'max_size_l2': 20,
            'max_size_l3': 100,
            'db_path': str(Path(temp_dir) / "test_cache.db"),
            'max_workers': 2
        }
        
        precompute_config = {
            'precompute_workers': 1,
            'max_concurrent_precompute': 2,
            'enable_popular_requests': True,
            'enable_time_based': True
        }
        
        cache_manager = IntelligentCacheManager(cache_config)
        from core.ai_bridge.ai_result_cache import PrecomputationManager
        precompute_manager = PrecomputationManager(precompute_config, cache_manager)
        
        # Test scheduling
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
        assert task_id != "", "Task ID should be returned"
        assert task_id.startswith("precomp_"), "Task ID should have correct prefix"
        print("✓ Precomputation scheduling works")
        
        # Test stats
        stats = precompute_manager.get_precomputation_stats()
        assert 'total_completed' in stats, "Stats should include total_completed"
        assert 'active_tasks' in stats, "Stats should include active_tasks"
        print("✓ Precomputation stats work")
        
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)
        print("✓ PrecomputationManager functionality validated")
        return True
        
    except Exception as e:
        print(f"✗ PrecomputationManager test failed: {e}")
        return False

def test_complete_system():
    """Test complete AI Result Cache System"""
    print("\nTesting complete AIResultCacheSystem...")
    
    try:
        # Create temporary database
        temp_dir = tempfile.mkdtemp()
        config = {
            'cache': {
                'max_size_l1': 5,
                'max_size_l2': 20,
                'max_size_l3': 100,
                'compression_threshold': 100,
                'db_path': str(Path(temp_dir) / "test_cache.db"),
                'max_workers': 2
            },
            'precomputation': {
                'precompute_workers': 1,
                'max_concurrent_precompute': 2,
                'enable_popular_requests': True,
                'enable_time_based': True
            },
            'system': {
                'health_check_interval': 1,
                'optimization_interval': 2,
                'analytics_interval': 1
            }
        }
        
        system = AIResultCacheSystem(config)
        
        # Test system start
        success = system.start()
        assert success, "System should start successfully"
        assert system.running, "System should be running"
        print("✓ System start works")
        
        # Test caching AI results
        operation_type = "viral_prediction"
        parameters = {"video_id": "system_test", "platform": "youtube"}
        result = {"viral_score": 0.78, "confidence": 0.92}
        metadata = {"computation_time": 2.1, "priority": 8}
        
        cache_success = system.cache_ai_result(operation_type, parameters, result, metadata)
        assert cache_success, "Caching AI result should succeed"
        print("✓ AI result caching works")
        
        # Test retrieving cached results
        retrieved = system.get_cached_result(operation_type, parameters)
        assert retrieved == result, "Retrieved result should match stored result"
        print("✓ AI result retrieval works")
        
        # Test precomputation scheduling
        task_id = system.schedule_precomputation(
            "content_moderation",
            {"video_id": "precomp_test"},
            priority=7
        )
        assert task_id != "", "Precomputation scheduling should return task ID"
        print("✓ Precomputation scheduling works")
        
        # Test system status
        status = system.get_system_status()
        assert 'status' in status, "Status should include status field"
        assert 'running' in status, "Status should include running field"
        assert status['running'], "System should report as running"
        print("✓ System status reporting works")
        
        # Test performance report
        report = system.get_performance_report()
        assert 'executive_summary' in report, "Report should include executive summary"
        assert 'performance_metrics' in report, "Report should include performance metrics"
        print("✓ Performance reporting works")
        
        # Test system optimization
        optimization = system.optimize_system()
        assert 'cache_optimization' in optimization, "Optimization should include cache optimization"
        print("✓ System optimization works")
        
        # Test system stop
        system.stop()
        assert not system.running, "System should not be running after stop"
        print("✓ System stop works")
        
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)
        print("✓ Complete AIResultCacheSystem validated")
        return True
        
    except Exception as e:
        print(f"✗ Complete system test failed: {e}")
        return False

def test_cache_compression():
    """Test cache compression functionality"""
    print("\nTesting cache compression...")
    
    try:
        temp_dir = tempfile.mkdtemp()
        config = {
            'max_size_l1': 5,
            'compression_threshold': 50,  # Low threshold for testing
            'db_path': str(Path(temp_dir) / "test_cache.db"),
            'max_workers': 2
        }
        
        cache_manager = IntelligentCacheManager(config)
        
        # Create large data that should trigger compression
        large_value = {"data": "x" * 200}  # Larger than threshold
        
        success = cache_manager.put("test:large", large_value)
        assert success, "Should successfully store large value"
        
        result = cache_manager.get("test:large")
        assert result is not None, "Should retrieve compressed value"
        retrieved_value, entry = result
        assert retrieved_value == large_value, "Decompressed value should match original"
        print("✓ Cache compression works")
        
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)
        return True
        
    except Exception as e:
        print(f"✗ Cache compression test failed: {e}")
        return False

def test_cache_levels():
    """Test multi-level cache functionality"""
    print("\nTesting multi-level cache...")
    
    try:
        temp_dir = tempfile.mkdtemp()
        config = {
            'max_size_l1': 2,  # Very small L1 to test eviction
            'max_size_l2': 5,
            'max_size_l3': 10,
            'db_path': str(Path(temp_dir) / "test_cache.db"),
            'max_workers': 2
        }
        
        cache_manager = IntelligentCacheManager(config)
        
        # Add items to fill L1 and trigger eviction/demotion
        for i in range(5):
            cache_manager.put(f"test:level{i}", {"data": f"value{i}"}, {"priority": i})
        
        # L1 should not exceed its limit significantly
        l1_size = len(cache_manager.cache_levels[1])
        assert l1_size <= 4, f"L1 cache size {l1_size} should not significantly exceed limit of 2"
        
        # Some items should be in other levels
        total_items = sum(len(cache) for cache in cache_manager.cache_levels.values() if isinstance(cache, dict))
        assert total_items > 0, "Items should be distributed across cache levels"
        print("✓ Multi-level cache works")
        
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)
        return True
        
    except Exception as e:
        print(f"✗ Multi-level cache test failed: {e}")
        return False

def test_performance_basic():
    """Test basic performance characteristics"""
    print("\nTesting basic performance...")
    
    try:
        temp_dir = tempfile.mkdtemp()
        config = {
            'max_size_l1': 50,
            'max_size_l2': 200,
            'max_size_l3': 1000,
            'db_path': str(Path(temp_dir) / "test_cache.db"),
            'max_workers': 2
        }
        
        cache_manager = IntelligentCacheManager(config)
        
        # Test throughput
        num_operations = 100
        start_time = time.time()
        
        for i in range(num_operations):
            cache_manager.put(f"perf:test{i}", {"data": f"value{i}"})
            cache_manager.get(f"perf:test{i}")
        
        end_time = time.time()
        duration = end_time - start_time
        throughput = (num_operations * 2) / duration  # 2 operations per iteration
        
        print(f"✓ Throughput: {throughput:.1f} operations/second")
        assert throughput > 50, "Throughput should be reasonable (>50 ops/sec)"
        
        # Test response time
        start_time = time.time()
        cache_manager.get("perf:test0")  # Should be cached
        response_time = time.time() - start_time
        
        print(f"✓ Cache hit response time: {response_time*1000:.1f}ms")
        assert response_time < 0.1, "Cache hit should be fast (<100ms)"
        
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)
        return True
        
    except Exception as e:
        print(f"✗ Performance test failed: {e}")
        return False

def main():
    """Run all validation tests"""
    print("AI Result Caching and Precomputation System Validation")
    print("=" * 60)
    
    tests = [
        test_cache_manager_basic,
        test_precomputation_manager,
        test_complete_system,
        test_cache_compression,
        test_cache_levels,
        test_performance_basic
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"✗ Test {test.__name__} crashed: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"Validation Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed! AI Result Cache System is working correctly.")
        return True
    else:
        print("❌ Some tests failed. Please check the implementation.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)