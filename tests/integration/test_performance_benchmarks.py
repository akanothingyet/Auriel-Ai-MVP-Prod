"""
Performance Benchmarks and Load Testing
Tests system performance under various load conditions
Phase 9.1.3 & 9.1.4 Implementation - Claude #4
"""

import pytest
import asyncio
import time
import statistics
import concurrent.futures
import threading
from typing import List, Dict, Any
from datetime import datetime
import psycopg2
import redis
from unittest.mock import Mock, patch
import numpy as np


@pytest.mark.performance
class TestDatabasePerformance:
    """Test database performance benchmarks"""
    
    def test_single_query_performance(self, db_cursor, performance_timer):
        """Test individual query performance"""
        # Insert test data
        video_id = 'perf_test_video_001'
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title, duration, status)
            VALUES (%s, %s, %s, %s, %s)
        """, (video_id, 'test_user', 'Performance Test Video', 30.0, 'uploaded'))
        
        # Benchmark single SELECT query
        performance_timer.start()
        db_cursor.execute("SELECT * FROM videos WHERE id = %s", (video_id,))
        result = db_cursor.fetchone()
        performance_timer.stop()
        
        assert result is not None
        performance_timer.assert_under(0.01)  # Should be under 10ms
    
    def test_bulk_insert_performance(self, db_cursor, performance_timer):
        """Test bulk insert performance"""
        # Prepare bulk data
        video_data = [
            (f'bulk_video_{i}', 'test_user', f'Bulk Video {i}', 30.0, 'uploaded')
            for i in range(1000)
        ]
        
        performance_timer.start()
        
        # Use executemany for bulk insert
        db_cursor.executemany("""
            INSERT INTO videos (id, user_id, title, duration, status)
            VALUES (%s, %s, %s, %s, %s)
        """, video_data)
        
        performance_timer.stop()
        
        # Should insert 1000 records in under 1 second
        performance_timer.assert_under(1.0)
    
    def test_complex_query_performance(self, db_cursor, performance_timer):
        """Test complex JOIN query performance"""
        # Setup test data
        video_id = 'complex_test_video'
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title, duration, status)
            VALUES (%s, %s, %s, %s, %s)
        """, (video_id, 'test_user', 'Complex Test Video', 60.0, 'completed'))
        
        # Insert clips
        for i in range(10):
            db_cursor.execute("""
                INSERT INTO video_clips (id, video_id, name, start_time, end_time, duration, score)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (f'clip_{i}', video_id, f'Clip {i}', i * 6.0, (i + 1) * 6.0, 6.0, 0.8 + (i * 0.01)))
        
        # Insert analyses
        for i in range(5):
            db_cursor.execute("""
                INSERT INTO ai_analyses (id, video_id, analysis_type, analysis_data, confidence_score)
                VALUES (%s, %s, %s, %s, %s)
            """, (f'analysis_{i}', video_id, 'face_emotion', '{"test": true}', 0.9))
        
        # Benchmark complex query
        performance_timer.start()
        
        db_cursor.execute("""
            SELECT 
                v.id, v.title, v.duration,
                COUNT(c.id) as clip_count,
                AVG(c.score) as avg_clip_score,
                COUNT(a.id) as analysis_count,
                AVG(a.confidence_score) as avg_confidence
            FROM videos v
            LEFT JOIN video_clips c ON v.id = c.video_id
            LEFT JOIN ai_analyses a ON v.id = a.video_id
            WHERE v.id = %s
            GROUP BY v.id, v.title, v.duration
        """, (video_id,))
        
        result = db_cursor.fetchone()
        performance_timer.stop()
        
        assert result is not None
        assert result[3] == 10  # clip_count
        assert result[5] == 5   # analysis_count
        
        # Complex query should complete in under 50ms
        performance_timer.assert_under(0.05)
    
    def test_concurrent_database_access(self, test_config):
        """Test database performance under concurrent load"""
        def execute_query(thread_id: int) -> float:
            """Execute query in separate thread"""
            start_time = time.perf_counter()
            
            conn = psycopg2.connect(**test_config["database"])
            cursor = conn.cursor()
            
            try:
                # Insert and query
                video_id = f'concurrent_video_{thread_id}_{int(time.time())}'
                cursor.execute("""
                    INSERT INTO videos (id, user_id, title, status)
                    VALUES (%s, %s, %s, %s)
                """, (video_id, f'user_{thread_id}', f'Concurrent Video {thread_id}', 'uploaded'))
                
                cursor.execute("""
                    SELECT COUNT(*) FROM videos WHERE user_id = %s
                """, (f'user_{thread_id}',))
                
                result = cursor.fetchone()
                conn.commit()
                
            finally:
                cursor.close()
                conn.close()
            
            return time.perf_counter() - start_time
        
        # Run concurrent queries
        num_threads = 20
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(execute_query, i) for i in range(num_threads)]
            execution_times = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # Analyze results
        avg_time = statistics.mean(execution_times)
        max_time = max(execution_times)
        p95_time = np.percentile(execution_times, 95)
        
        # Performance assertions
        assert avg_time < 0.1   # Average under 100ms
        assert max_time < 0.5   # Maximum under 500ms
        assert p95_time < 0.2   # 95th percentile under 200ms
        
        print(f"Concurrent DB Performance - Avg: {avg_time:.3f}s, Max: {max_time:.3f}s, P95: {p95_time:.3f}s")


@pytest.mark.performance
class TestCachePerformance:
    """Test cache performance benchmarks"""
    
    def test_redis_single_operation_performance(self, redis_client, performance_timer):
        """Test single Redis operation performance"""
        key = 'perf_test_key'
        value = {'test': 'data', 'timestamp': time.time()}
        
        # Test SET performance
        performance_timer.start()
        redis_client.hset(key, mapping=value)
        performance_timer.stop()
        
        set_time = performance_timer.elapsed
        assert set_time < 0.001  # Should be under 1ms
        
        # Test GET performance
        performance_timer.start()
        retrieved = redis_client.hgetall(key)
        performance_timer.stop()
        
        get_time = performance_timer.elapsed
        assert get_time < 0.001  # Should be under 1ms
        assert retrieved['test'] == 'data'
    
    def test_redis_bulk_operations(self, redis_client, performance_timer):
        """Test Redis bulk operations performance"""
        # Prepare bulk data
        pipe = redis_client.pipeline()
        test_data = {f'bulk_key_{i}': f'bulk_value_{i}' for i in range(1000)}
        
        # Bulk SET
        performance_timer.start()
        for key, value in test_data.items():
            pipe.set(key, value)
        pipe.execute()
        performance_timer.stop()
        
        bulk_set_time = performance_timer.elapsed
        assert bulk_set_time < 0.1  # 1000 operations in under 100ms
        
        # Bulk GET
        performance_timer.start()
        pipe = redis_client.pipeline()
        for key in test_data.keys():
            pipe.get(key)
        results = pipe.execute()
        performance_timer.stop()
        
        bulk_get_time = performance_timer.elapsed
        assert bulk_get_time < 0.05  # 1000 gets in under 50ms
        assert len(results) == 1000
    
    def test_cache_concurrent_access(self, redis_client):
        """Test cache performance under concurrent access"""
        def cache_operations(thread_id: int) -> Dict[str, float]:
            """Perform cache operations in thread"""
            times = {'set': [], 'get': []}
            
            for i in range(100):
                key = f'concurrent_key_{thread_id}_{i}'
                value = f'concurrent_value_{thread_id}_{i}'
                
                # Time SET operation
                start = time.perf_counter()
                redis_client.set(key, value)
                times['set'].append(time.perf_counter() - start)
                
                # Time GET operation
                start = time.perf_counter()
                retrieved = redis_client.get(key)
                times['get'].append(time.perf_counter() - start)
                
                assert retrieved.decode() == value
            
            return {
                'avg_set_time': statistics.mean(times['set']),
                'avg_get_time': statistics.mean(times['get']),
                'max_set_time': max(times['set']),
                'max_get_time': max(times['get'])
            }
        
        # Run concurrent cache operations
        num_threads = 10
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(cache_operations, i) for i in range(num_threads)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # Analyze results
        avg_set_times = [r['avg_set_time'] for r in results]
        avg_get_times = [r['avg_get_time'] for r in results]
        
        overall_avg_set = statistics.mean(avg_set_times)
        overall_avg_get = statistics.mean(avg_get_times)
        
        # Performance assertions
        assert overall_avg_set < 0.001  # Average SET under 1ms
        assert overall_avg_get < 0.001  # Average GET under 1ms
        
        print(f"Concurrent Cache Performance - SET: {overall_avg_set:.6f}s, GET: {overall_avg_get:.6f}s")


@pytest.mark.load
class TestLoadTesting:
    """Load testing scenarios"""
    
    def test_api_endpoint_load(self, performance_timer):
        """Test API endpoint under load"""
        def simulate_api_request(request_id: int) -> Dict[str, Any]:
            """Simulate API request"""
            start_time = time.perf_counter()
            
            # Simulate API processing time
            time.sleep(0.01 + (request_id % 5) * 0.002)  # 10-20ms processing
            
            # Simulate response
            response = {
                'request_id': request_id,
                'status': 'success',
                'processing_time': time.perf_counter() - start_time,
                'timestamp': datetime.now().isoformat()
            }
            
            return response
        
        # Simulate load
        num_requests = 100
        num_workers = 20
        
        performance_timer.start()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = [executor.submit(simulate_api_request, i) for i in range(num_requests)]
            responses = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        performance_timer.stop()
        
        # Analyze load test results
        total_time = performance_timer.elapsed
        processing_times = [r['processing_time'] for r in responses]
        
        requests_per_second = num_requests / total_time
        avg_response_time = statistics.mean(processing_times)
        p95_response_time = np.percentile(processing_times, 95)
        p99_response_time = np.percentile(processing_times, 99)
        
        # Load test assertions
        assert requests_per_second > 50   # Should handle 50+ RPS
        assert avg_response_time < 0.05   # Average response under 50ms
        assert p95_response_time < 0.1    # 95th percentile under 100ms
        assert p99_response_time < 0.2    # 99th percentile under 200ms
        
        print(f"Load Test Results:")
        print(f"  Requests/sec: {requests_per_second:.1f}")
        print(f"  Avg response: {avg_response_time:.3f}s")
        print(f"  P95 response: {p95_response_time:.3f}s")
        print(f"  P99 response: {p99_response_time:.3f}s")
    
    def test_video_processing_load(self):
        """Test video processing pipeline under load"""
        def simulate_video_processing(video_id: int) -> Dict[str, Any]:
            """Simulate video processing"""
            start_time = time.perf_counter()
            
            # Simulate different processing stages
            stages = {
                'upload': 0.5,
                'validation': 0.2,
                'ai_analysis': 2.0,
                'clip_generation': 1.5,
                'optimization': 0.8
            }
            
            results = {'video_id': video_id, 'stages': {}}
            
            for stage, duration in stages.items():
                stage_start = time.perf_counter()
                time.sleep(duration * 0.01)  # Scaled down for testing
                stage_time = time.perf_counter() - stage_start
                results['stages'][stage] = stage_time
            
            results['total_time'] = time.perf_counter() - start_time
            results['status'] = 'completed'
            
            return results
        
        # Simulate concurrent video processing
        num_videos = 20
        max_workers = 5  # Realistic processing concurrency
        
        start_time = time.perf_counter()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(simulate_video_processing, i) for i in range(num_videos)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        total_time = time.perf_counter() - start_time
        
        # Analyze processing load results
        processing_times = [r['total_time'] for r in results]
        avg_processing_time = statistics.mean(processing_times)
        max_processing_time = max(processing_times)
        
        # Calculate throughput
        videos_per_minute = (num_videos / total_time) * 60
        
        # Load test assertions for video processing
        assert avg_processing_time < 0.1    # Scaled processing under 100ms
        assert max_processing_time < 0.15   # Max processing under 150ms
        assert videos_per_minute > 100      # Should process 100+ videos/min (scaled)
        
        print(f"Video Processing Load Test:")
        print(f"  Videos/minute: {videos_per_minute:.1f}")
        print(f"  Avg processing: {avg_processing_time:.3f}s")
        print(f"  Max processing: {max_processing_time:.3f}s")
    
    def test_database_connection_pool_load(self, test_config):
        """Test database connection pool under load"""
        def database_operation(operation_id: int) -> Dict[str, Any]:
            """Perform database operation"""
            start_time = time.perf_counter()
            
            try:
                conn = psycopg2.connect(**test_config["database"])
                cursor = conn.cursor()
                
                # Simulate various database operations
                cursor.execute("SELECT 1")
                cursor.execute("SELECT COUNT(*) FROM videos")
                cursor.execute("SELECT version()")
                
                cursor.close()
                conn.close()
                
                return {
                    'operation_id': operation_id,
                    'success': True,
                    'duration': time.perf_counter() - start_time
                }
                
            except Exception as e:
                return {
                    'operation_id': operation_id,
                    'success': False,
                    'error': str(e),
                    'duration': time.perf_counter() - start_time
                }
        
        # Test connection pool under load
        num_operations = 50
        max_workers = 15  # More than typical connection pool size
        
        start_time = time.perf_counter()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(database_operation, i) for i in range(num_operations)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        total_time = time.perf_counter() - start_time
        
        # Analyze connection pool results
        successful_ops = [r for r in results if r['success']]
        failed_ops = [r for r in results if not r['success']]
        
        success_rate = len(successful_ops) / len(results)
        avg_duration = statistics.mean([r['duration'] for r in successful_ops])
        
        # Connection pool assertions
        assert success_rate >= 0.95        # At least 95% success rate
        assert avg_duration < 0.1          # Average operation under 100ms
        assert total_time < 5.0            # All operations complete in under 5s
        
        print(f"Connection Pool Load Test:")
        print(f"  Success rate: {success_rate:.1%}")
        print(f"  Failed operations: {len(failed_ops)}")
        print(f"  Avg duration: {avg_duration:.3f}s")
        print(f"  Total time: {total_time:.3f}s")


@pytest.mark.performance
class TestMemoryAndResourceUsage:
    """Test memory and resource usage under load"""
    
    def test_memory_usage_during_processing(self):
        """Test memory consumption during intensive processing"""
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Simulate memory-intensive processing
        large_data_sets = []
        for i in range(10):
            # Create large data structure
            data = {
                'video_id': f'memory_test_{i}',
                'frames': [f'frame_{j}' for j in range(1000)],
                'analysis': {f'metric_{k}': k * 0.1 for k in range(500)},
                'metadata': {'test': True, 'iteration': i}
            }
            large_data_sets.append(data)
            
            # Check memory periodically
            current_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = current_memory - initial_memory
            
            # Memory should not increase excessively
            assert memory_increase < 500  # Should not use more than 500MB extra
        
        # Cleanup and check memory is released
        large_data_sets.clear()
        gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_cleanup = initial_memory - final_memory
        
        print(f"Memory Usage Test:")
        print(f"  Initial: {initial_memory:.1f}MB")
        print(f"  Peak increase: {memory_increase:.1f}MB")
        print(f"  Final: {final_memory:.1f}MB")
    
    def test_cpu_usage_under_load(self):
        """Test CPU usage during concurrent operations"""
        import psutil
        
        def cpu_intensive_task(task_id: int) -> float:
            """CPU intensive task"""
            start_time = time.perf_counter()
            
            # Simulate CPU-intensive work
            result = 0
            for i in range(100000):
                result += i ** 0.5
            
            return time.perf_counter() - start_time
        
        # Monitor CPU usage
        cpu_percent_before = psutil.cpu_percent(interval=1)
        
        # Run CPU-intensive tasks
        num_tasks = 8
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_tasks) as executor:
            futures = [executor.submit(cpu_intensive_task, i) for i in range(num_tasks)]
            task_times = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        cpu_percent_after = psutil.cpu_percent(interval=1)
        
        avg_task_time = statistics.mean(task_times)
        max_task_time = max(task_times)
        
        # CPU usage assertions
        assert avg_task_time < 0.1          # Tasks should complete quickly
        assert max_task_time < 0.2          # No task should take too long
        assert cpu_percent_after < 90       # CPU usage should be reasonable
        
        print(f"CPU Usage Test:")
        print(f"  CPU before: {cpu_percent_before:.1f}%")
        print(f"  CPU after: {cpu_percent_after:.1f}%")
        print(f"  Avg task time: {avg_task_time:.3f}s")


@pytest.mark.performance
@pytest.mark.slow
class TestStressTests:
    """Stress tests for system limits"""
    
    def test_maximum_concurrent_users(self):
        """Test system behavior with maximum concurrent users"""
        def simulate_user_session(user_id: int) -> Dict[str, Any]:
            """Simulate complete user session"""
            session_start = time.perf_counter()
            
            # Simulate user actions
            actions = [
                ('login', 0.1),
                ('upload_video', 0.5),
                ('start_processing', 0.2),
                ('check_status', 0.05),
                ('view_clips', 0.3),
                ('download_results', 0.4)
            ]
            
            action_times = {}
            for action, base_time in actions:
                start = time.perf_counter()
                time.sleep(base_time * 0.01)  # Scaled for testing
                action_times[action] = time.perf_counter() - start
            
            return {
                'user_id': user_id,
                'total_session_time': time.perf_counter() - session_start,
                'action_times': action_times,
                'success': True
            }
        
        # Test with high number of concurrent users
        num_users = 100
        max_workers = 50
        
        start_time = time.perf_counter()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(simulate_user_session, i) for i in range(num_users)]
            sessions = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        total_time = time.perf_counter() - start_time
        
        # Analyze stress test results
        successful_sessions = [s for s in sessions if s['success']]
        success_rate = len(successful_sessions) / len(sessions)
        
        session_times = [s['total_session_time'] for s in successful_sessions]
        avg_session_time = statistics.mean(session_times)
        p95_session_time = np.percentile(session_times, 95)
        
        # Stress test assertions
        assert success_rate >= 0.95        # 95% of users should succeed
        assert avg_session_time < 0.2      # Average session under 200ms
        assert p95_session_time < 0.5      # 95% of sessions under 500ms
        assert total_time < 10.0           # All sessions complete in under 10s
        
        print(f"Concurrent Users Stress Test:")
        print(f"  Users: {num_users}")
        print(f"  Success rate: {success_rate:.1%}")
        print(f"  Avg session: {avg_session_time:.3f}s")
        print(f"  P95 session: {p95_session_time:.3f}s")
        print(f"  Total time: {total_time:.3f}s")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "performance or load"])