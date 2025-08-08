"""
Performance Benchmark Tests - Checkpoint 1.17
=============================================

Performance benchmarks for the AI Orchestration Engine and Master GUI
to ensure optimal performance across all platforms.
"""

import pytest
import asyncio
import time
import tempfile
import sys
import statistics
from pathlib import Path
from unittest.mock import Mock, patch
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import threading
import psutil
import gc

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from backend.agents.ai_ml.orchestration.ai_orchestration_engine import (
    AIOrchestrationEngine,
    ProcessingRequest,
    ProcessingResult,
    AISystemType,
    ProcessingPriority
)
from backend.core.platform.detector import PlatformDetector


class TestPerformanceBenchmarks:
    """Performance benchmark test suite."""
    
    @pytest.fixture
    def orchestration_engine(self):
        """Create orchestration engine for benchmarking."""
        return AIOrchestrationEngine()
    
    @pytest.fixture
    def sample_requests(self):
        """Create sample processing requests for benchmarking."""
        requests = []
        for i in range(10):
            with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as f:
                f.write(b'fake video content for benchmark')
                
                request = ProcessingRequest(
                    request_id=f"benchmark-{i}",
                    video_path=f.name,
                    platform_target="tiktok",
                    priority=ProcessingPriority.MEDIUM,
                    systems_required=[
                        AISystemType.INTAKE,
                        AISystemType.CLIP_SELECTION,
                        AISystemType.QUALITY_PREDICTION
                    ],
                    user_preferences={},
                    processing_config={},
                    timestamp=datetime.now()
                )
                requests.append(request)
        
        return requests
    
    def test_initialization_performance(self):
        """Test initialization performance of orchestration engine."""
        start_time = time.time()
        
        # Time the initialization
        engine = AIOrchestrationEngine()
        
        initialization_time = time.time() - start_time
        
        # Should initialize within 30 seconds
        assert initialization_time < 30.0, f"Initialization took {initialization_time:.2f}s, expected < 30s"
        
        # Should have reasonable system availability
        system_status = engine.get_system_status()
        available_systems = sum(1 for status in system_status.values() if status['available'])
        total_systems = len(system_status)
        
        availability_percentage = (available_systems / total_systems) * 100
        assert availability_percentage >= 50, f"Only {availability_percentage:.1f}% systems available"
        
        print(f"Initialization time: {initialization_time:.2f}s")
        print(f"System availability: {availability_percentage:.1f}%")
        
        # Cleanup
        engine.cleanup()
    
    def test_memory_usage_baseline(self, orchestration_engine):
        """Test memory usage baseline and ensure no memory leaks."""
        import psutil
        process = psutil.Process()
        
        # Get initial memory usage
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Get system status multiple times
        for _ in range(10):
            system_status = orchestration_engine.get_system_status()
            performance_metrics = orchestration_engine.get_performance_metrics()
        
        # Force garbage collection
        gc.collect()
        
        # Get final memory usage
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (< 100MB for basic operations)
        assert memory_increase < 100, f"Memory increased by {memory_increase:.1f}MB, expected < 100MB"
        
        print(f"Initial memory: {initial_memory:.1f}MB")
        print(f"Final memory: {final_memory:.1f}MB")
        print(f"Memory increase: {memory_increase:.1f}MB")
    
    @pytest.mark.asyncio
    async def test_single_request_performance(self, orchestration_engine, sample_requests):
        """Test performance of processing a single request."""
        request = sample_requests[0]
        
        # Mock AI systems to avoid actual processing
        with patch.object(orchestration_engine, '_process_with_system') as mock_process:
            mock_process.return_value = {
                'success': True,
                'score': 0.85,
                'recommendations': ['Mock recommendation']
            }
            
            start_time = time.time()
            result = await orchestration_engine.process_video(request)
            processing_time = time.time() - start_time
            
            # Should complete within 5 seconds (with mocked systems)
            assert processing_time < 5.0, f"Processing took {processing_time:.2f}s, expected < 5s"
            
            # Should return valid result
            assert isinstance(result, ProcessingResult)
            assert result.success is True
            assert result.processing_time > 0
            
            print(f"Single request processing time: {processing_time:.2f}s")
            print(f"Result processing time: {result.processing_time:.2f}s")
    
    @pytest.mark.asyncio
    async def test_concurrent_processing_performance(self, orchestration_engine, sample_requests):
        """Test performance of concurrent processing."""
        # Use first 5 requests for concurrent testing
        concurrent_requests = sample_requests[:5]
        
        # Mock AI systems to avoid actual processing
        with patch.object(orchestration_engine, '_process_with_system') as mock_process:
            mock_process.return_value = {
                'success': True,
                'score': 0.85,
                'recommendations': ['Mock recommendation']
            }
            
            start_time = time.time()
            
            # Process all requests concurrently
            tasks = [
                orchestration_engine.process_video(request) 
                for request in concurrent_requests
            ]
            results = await asyncio.gather(*tasks)
            
            total_time = time.time() - start_time
            
            # Should complete within 10 seconds for 5 concurrent requests
            assert total_time < 10.0, f"Concurrent processing took {total_time:.2f}s, expected < 10s"
            
            # All should succeed
            assert len(results) == 5
            for result in results:
                assert isinstance(result, ProcessingResult)
                assert result.success is True
            
            avg_time = total_time / len(results)
            
            print(f"Concurrent processing time: {total_time:.2f}s")
            print(f"Average time per request: {avg_time:.2f}s")
            print(f"Requests processed: {len(results)}")
    
    def test_system_status_performance(self, orchestration_engine):
        """Test performance of system status retrieval."""
        # Test multiple status retrievals
        times = []
        
        for _ in range(20):
            start_time = time.time()
            system_status = orchestration_engine.get_system_status()
            performance_metrics = orchestration_engine.get_performance_metrics()
            elapsed = time.time() - start_time
            times.append(elapsed)
            
            # Each call should complete quickly
            assert elapsed < 1.0, f"Status retrieval took {elapsed:.3f}s, expected < 1s"
        
        avg_time = statistics.mean(times)
        max_time = max(times)
        
        # Average should be very fast
        assert avg_time < 0.1, f"Average status retrieval time {avg_time:.3f}s, expected < 0.1s"
        
        print(f"Average status retrieval time: {avg_time:.3f}s")
        print(f"Max status retrieval time: {max_time:.3f}s")
    
    def test_resource_utilization(self, orchestration_engine):
        """Test resource utilization patterns."""
        import psutil
        process = psutil.Process()
        
        # Monitor resource usage during operations
        cpu_usage = []
        memory_usage = []
        
        for i in range(10):
            # Perform operations
            system_status = orchestration_engine.get_system_status()
            performance_metrics = orchestration_engine.get_performance_metrics()
            
            # Record resource usage
            cpu_usage.append(process.cpu_percent())
            memory_usage.append(process.memory_info().rss / 1024 / 1024)  # MB
            
            time.sleep(0.1)
        
        avg_cpu = statistics.mean(cpu_usage)
        avg_memory = statistics.mean(memory_usage)
        
        # CPU usage should be reasonable
        assert avg_cpu < 50, f"Average CPU usage {avg_cpu:.1f}%, expected < 50%"
        
        # Memory usage should be stable
        memory_std = statistics.stdev(memory_usage) if len(memory_usage) > 1 else 0
        assert memory_std < 10, f"Memory usage std dev {memory_std:.1f}MB, expected < 10MB"
        
        print(f"Average CPU usage: {avg_cpu:.1f}%")
        print(f"Average memory usage: {avg_memory:.1f}MB")
        print(f"Memory usage std dev: {memory_std:.1f}MB")
    
    def test_scalability_performance(self, orchestration_engine):
        """Test scalability with increasing load."""
        # Test with increasing number of status requests
        load_levels = [1, 5, 10, 20, 50]
        results = {}
        
        for load in load_levels:
            start_time = time.time()
            
            # Create threads for concurrent status requests
            threads = []
            for _ in range(load):
                thread = threading.Thread(
                    target=lambda: orchestration_engine.get_system_status()
                )
                threads.append(thread)
                thread.start()
            
            # Wait for all threads to complete
            for thread in threads:
                thread.join()
            
            elapsed = time.time() - start_time
            results[load] = elapsed
            
            # Should scale reasonably (not exponentially)
            requests_per_second = load / elapsed
            assert requests_per_second > 1, f"Only {requests_per_second:.1f} requests/sec at load {load}"
        
        # Performance should degrade gracefully
        for i in range(1, len(load_levels)):
            prev_load = load_levels[i-1]
            curr_load = load_levels[i]
            
            prev_rps = prev_load / results[prev_load]
            curr_rps = curr_load / results[curr_load]
            
            # Should not degrade more than 50% per order of magnitude
            degradation = (prev_rps - curr_rps) / prev_rps
            assert degradation < 0.5, f"Performance degraded by {degradation:.1%} from {prev_load} to {curr_load}"
        
        print("Scalability results:")
        for load, time_taken in results.items():
            rps = load / time_taken
            print(f"  Load {load}: {time_taken:.3f}s ({rps:.1f} requests/sec)")
    
    def test_thread_safety_performance(self, orchestration_engine):
        """Test thread safety under concurrent access."""
        import threading
        import random
        
        errors = []
        results = []
        
        def worker():
            """Worker function for concurrent testing."""
            try:
                for _ in range(10):
                    # Random operations
                    operation = random.choice([
                        lambda: orchestration_engine.get_system_status(),
                        lambda: orchestration_engine.get_performance_metrics()
                    ])
                    
                    start_time = time.time()
                    result = operation()
                    elapsed = time.time() - start_time
                    
                    results.append(elapsed)
                    
                    # Brief delay to increase contention
                    time.sleep(0.001)
                    
            except Exception as e:
                errors.append(str(e))
        
        # Create multiple threads
        threads = []
        for _ in range(10):
            thread = threading.Thread(target=worker)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Should not have any errors
        assert len(errors) == 0, f"Thread safety errors: {errors}"
        
        # Should have reasonable performance under contention
        avg_time = statistics.mean(results)
        max_time = max(results)
        
        assert avg_time < 0.5, f"Average operation time {avg_time:.3f}s under contention"
        assert max_time < 2.0, f"Max operation time {max_time:.3f}s under contention"
        
        print(f"Thread safety test completed: {len(results)} operations")
        print(f"Average operation time: {avg_time:.3f}s")
        print(f"Max operation time: {max_time:.3f}s")
    
    def test_platform_specific_performance(self, orchestration_engine):
        """Test platform-specific performance characteristics."""
        detector = PlatformDetector()
        platform = detector.get_platform()
        
        # Test platform-specific optimizations
        start_time = time.time()
        
        # Platform detection should be fast
        platform_info = detector.get_system_info()
        capabilities = detector.get_capabilities()
        
        platform_time = time.time() - start_time
        
        assert platform_time < 0.1, f"Platform detection took {platform_time:.3f}s"
        
        # Test GPU manager performance
        gpu_manager = orchestration_engine.gpu_manager
        
        start_time = time.time()
        gpu_available = gpu_manager.is_available()
        gpu_time = time.time() - start_time
        
        assert gpu_time < 0.5, f"GPU detection took {gpu_time:.3f}s"
        
        print(f"Platform: {platform.value}")
        print(f"Platform detection time: {platform_time:.3f}s")
        print(f"GPU available: {gpu_available}")
        print(f"GPU detection time: {gpu_time:.3f}s")
    
    def test_cleanup_performance(self, orchestration_engine):
        """Test cleanup performance."""
        # Test that cleanup completes quickly
        start_time = time.time()
        
        orchestration_engine.cleanup()
        
        cleanup_time = time.time() - start_time
        
        # Cleanup should complete within 10 seconds
        assert cleanup_time < 10.0, f"Cleanup took {cleanup_time:.2f}s, expected < 10s"
        
        print(f"Cleanup time: {cleanup_time:.2f}s")
    
    def test_memory_leak_detection(self):
        """Test for memory leaks during repeated operations."""
        import psutil
        process = psutil.Process()
        
        # Record initial memory
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform repeated operations
        for i in range(5):
            # Create and destroy orchestration engine
            engine = AIOrchestrationEngine()
            
            # Perform operations
            for _ in range(10):
                engine.get_system_status()
                engine.get_performance_metrics()
            
            # Cleanup
            engine.cleanup()
            
            # Force garbage collection
            gc.collect()
            
            # Check memory usage
            current_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = current_memory - initial_memory
            
            # Memory increase should be reasonable
            assert memory_increase < 200, f"Memory increased by {memory_increase:.1f}MB after {i+1} cycles"
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        total_increase = final_memory - initial_memory
        
        print(f"Initial memory: {initial_memory:.1f}MB")
        print(f"Final memory: {final_memory:.1f}MB")
        print(f"Total increase: {total_increase:.1f}MB")
        
        # Total increase should be reasonable
        assert total_increase < 300, f"Total memory increase {total_increase:.1f}MB, expected < 300MB"


class TestWebUIPerformance:
    """Test web UI performance characteristics."""
    
    def test_flask_app_startup_time(self):
        """Test Flask app startup time."""
        from backend.gui.app_integrated_master import app
        
        start_time = time.time()
        
        # Create test client (simulates app startup)
        with app.test_client() as client:
            startup_time = time.time() - start_time
            
            # Should start within 5 seconds
            assert startup_time < 5.0, f"App startup took {startup_time:.2f}s, expected < 5s"
            
            print(f"Flask app startup time: {startup_time:.2f}s")
    
    def test_api_response_times(self):
        """Test API response times."""
        from backend.gui.app_integrated_master import app
        
        with app.test_client() as client:
            # Test status endpoint
            response_times = []
            
            for _ in range(10):
                start_time = time.time()
                response = client.get('/api/status')
                elapsed = time.time() - start_time
                response_times.append(elapsed)
                
                # Should respond quickly
                assert elapsed < 2.0, f"API response took {elapsed:.3f}s, expected < 2s"
                assert response.status_code == 200
            
            avg_response_time = statistics.mean(response_times)
            max_response_time = max(response_times)
            
            print(f"Average API response time: {avg_response_time:.3f}s")
            print(f"Max API response time: {max_response_time:.3f}s")
    
    def test_static_file_serving(self):
        """Test static file serving performance."""
        from backend.gui.app_integrated_master import app
        
        with app.test_client() as client:
            # Test main page
            start_time = time.time()
            response = client.get('/')
            elapsed = time.time() - start_time
            
            assert response.status_code == 200
            assert elapsed < 1.0, f"Page load took {elapsed:.3f}s, expected < 1s"
            
            # Test health endpoint
            start_time = time.time()
            response = client.get('/health')
            elapsed = time.time() - start_time
            
            assert response.status_code == 200
            assert elapsed < 0.5, f"Health check took {elapsed:.3f}s, expected < 0.5s"
            
            print(f"Main page load time: {elapsed:.3f}s")


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short', '-x'])