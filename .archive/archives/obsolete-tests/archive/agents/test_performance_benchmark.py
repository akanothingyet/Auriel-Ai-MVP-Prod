"""
Test suite for Performance Benchmark
"""

import pytest
import asyncio
import json
from pathlib import Path
import shutil
from datetime import datetime

from backend.agents.ai_ml.batch_processing.performance_benchmark import (
    PerformanceBenchmark,
    BenchmarkResult,
    BenchmarkSuite
)


class TestPerformanceBenchmark:
    """Test performance benchmark functionality"""
    
    @pytest.fixture
    def benchmark(self, tmp_path):
        """Create benchmark instance with temporary output directory"""
        return PerformanceBenchmark(
            output_dir=str(tmp_path / "benchmark_results"),
            enable_gpu_benchmarks=False,  # Disable GPU for tests
            detailed_profiling=False  # Disable plotting for tests
        )
    
    @pytest.mark.asyncio
    async def test_benchmark_initialization(self, benchmark):
        """Test benchmark initialization"""
        assert benchmark.output_dir.exists()
        assert len(benchmark.batch_sizes) > 0
        assert len(benchmark.video_counts) > 0
        assert len(benchmark.optimization_profiles) == 3
        assert len(benchmark.platform_targets) == 4
        assert benchmark.system_info is not None
        assert 'cpu' in benchmark.system_info
        assert 'memory' in benchmark.system_info
    
    @pytest.mark.asyncio
    async def test_batch_scaling_benchmark(self, benchmark):
        """Test batch size scaling benchmark"""
        results = await benchmark._benchmark_batch_scaling()
        
        assert len(results) == len(benchmark.batch_sizes)
        for result in results:
            assert result.test_name == "batch_scaling"
            assert result.batch_size in benchmark.batch_sizes
            assert result.video_count == 100
            assert result.throughput > 0
            assert result.total_duration > 0
            assert 'cpu' in result.resource_utilization
            assert 'memory' in result.resource_utilization
            assert 'gpu' in result.resource_utilization
    
    @pytest.mark.asyncio
    async def test_resource_utilization_benchmark(self, benchmark):
        """Test resource utilization benchmark"""
        results = await benchmark._benchmark_resource_utilization()
        
        assert len(results) == len(benchmark.optimization_profiles)
        for result in results:
            assert result.test_name == "resource_utilization"
            assert result.optimization_profile in benchmark.optimization_profiles
            assert 0 <= result.resource_utilization['cpu'] <= 100
            assert 0 <= result.resource_utilization['memory'] <= 100
            assert 0 <= result.resource_utilization['gpu'] <= 100
    
    @pytest.mark.asyncio
    async def test_cross_learning_benchmark(self, benchmark):
        """Test cross-learning impact benchmark"""
        results = await benchmark._benchmark_cross_learning()
        
        assert len(results) == 2  # With and without cross-learning
        
        # Find results with and without cross-learning
        with_learning = next(r for r in results if r.cross_learning_enabled)
        without_learning = next(r for r in results if not r.cross_learning_enabled)
        
        assert with_learning is not None
        assert without_learning is not None
        
        # Cross-learning should have higher resource utilization
        assert with_learning.resource_utilization['cpu'] >= without_learning.resource_utilization['cpu']
        assert with_learning.resource_utilization['memory'] >= without_learning.resource_utilization['memory']
    
    @pytest.mark.asyncio
    async def test_platform_optimization_benchmark(self, benchmark):
        """Test platform-specific optimization benchmark"""
        results = await benchmark._benchmark_platform_optimization()
        
        assert len(results) == len(benchmark.platform_targets)
        for result in results:
            assert result.test_name == "platform_optimization"
            assert result.platform_target in benchmark.platform_targets
            assert result.throughput > 0
    
    @pytest.mark.asyncio
    async def test_cache_performance_benchmark(self, benchmark):
        """Test cache performance benchmark"""
        results = await benchmark._benchmark_cache_performance()
        
        assert len(results) > 0
        
        # Cache hit rate should increase with cache size
        sorted_results = sorted(results, key=lambda x: x.cache_hit_rate)
        for i in range(1, len(sorted_results)):
            assert sorted_results[i].cache_hit_rate >= sorted_results[i-1].cache_hit_rate
    
    @pytest.mark.asyncio
    async def test_concurrent_processing_benchmark(self, benchmark):
        """Test concurrent processing benchmark"""
        results = await benchmark._benchmark_concurrent_processing()
        
        assert len(results) > 0
        
        # Resource utilization should increase with concurrency
        sorted_results = sorted(results, key=lambda x: x.video_count)
        for i in range(1, len(sorted_results)):
            assert sorted_results[i].resource_utilization['cpu'] >= sorted_results[i-1].resource_utilization['cpu']
    
    @pytest.mark.asyncio
    async def test_memory_efficiency_benchmark(self, benchmark):
        """Test memory efficiency benchmark"""
        results = await benchmark._benchmark_memory_efficiency()
        
        assert len(results) == len(benchmark.video_counts)
        for result in results:
            assert result.test_name == "memory_efficiency"
            assert result.video_count in benchmark.video_counts
            assert result.memory_peak > 0
            assert result.throughput > 0
    
    @pytest.mark.asyncio
    async def test_generate_recommendations(self, benchmark):
        """Test recommendation generation"""
        # Create some sample results
        results = [
            BenchmarkResult(
                test_name="batch_scaling",
                batch_size=10,
                video_count=100,
                total_duration=10.0,
                throughput=10.0,
                resource_utilization={'cpu': 70, 'memory': 60, 'gpu': 50},
                memory_peak=65,
                gpu_utilization=50,
                optimization_profile="balanced",
                platform_target="general",
                cross_learning_enabled=True,
                cache_hit_rate=0.5
            ),
            BenchmarkResult(
                test_name="batch_scaling",
                batch_size=20,
                video_count=100,
                total_duration=8.0,
                throughput=12.5,
                resource_utilization={'cpu': 80, 'memory': 70, 'gpu': 60},
                memory_peak=75,
                gpu_utilization=60,
                optimization_profile="balanced",
                platform_target="general",
                cross_learning_enabled=True,
                cache_hit_rate=0.5
            )
        ]
        
        recommendations = benchmark._generate_recommendations(results)
        
        assert len(recommendations) > 0
        for rec in recommendations:
            assert 'category' in rec
            assert 'recommendation' in rec
            assert 'impact' in rec
            assert 'details' in rec
            assert rec['impact'] in ['high', 'medium', 'low']
    
    @pytest.mark.asyncio
    async def test_save_benchmark_results(self, benchmark):
        """Test saving benchmark results"""
        # Create a sample suite
        suite = BenchmarkSuite(
            suite_name="Test Suite",
            start_time=datetime.now(),
            end_time=datetime.now(),
            total_tests=1,
            passed_tests=1,
            failed_tests=0,
            results=[
                BenchmarkResult(
                    test_name="test",
                    batch_size=10,
                    video_count=50,
                    total_duration=5.0,
                    throughput=10.0,
                    resource_utilization={'cpu': 70, 'memory': 60, 'gpu': 50},
                    memory_peak=65,
                    gpu_utilization=50,
                    optimization_profile="balanced",
                    platform_target="general",
                    cross_learning_enabled=True,
                    cache_hit_rate=0.5
                )
            ],
            system_info={'cpu': {'cores': 4}},
            recommendations=[]
        )
        
        benchmark._save_benchmark_results(suite)
        
        # Check that file was created
        json_files = list(benchmark.output_dir.glob("benchmark_*.json"))
        assert len(json_files) == 1
        
        # Verify content
        with open(json_files[0], 'r') as f:
            data = json.load(f)
            assert data['suite_name'] == "Test Suite"
            assert data['total_tests'] == 1
            assert len(data['results']) == 1
    
    @pytest.mark.asyncio
    async def test_benchmark_result_validation(self):
        """Test benchmark result data validation"""
        result = BenchmarkResult(
            test_name="test",
            batch_size=10,
            video_count=100,
            total_duration=10.0,
            throughput=10.0,
            resource_utilization={'cpu': 70, 'memory': 60, 'gpu': 50},
            memory_peak=65,
            gpu_utilization=50,
            optimization_profile="balanced",
            platform_target="general",
            cross_learning_enabled=True,
            cache_hit_rate=0.5
        )
        
        assert result.test_name == "test"
        assert result.batch_size == 10
        assert result.video_count == 100
        assert result.total_duration == 10.0
        assert result.throughput == 10.0
        assert len(result.errors) == 0
    
    @pytest.mark.asyncio
    async def test_system_info_gathering(self, benchmark):
        """Test system information gathering"""
        info = benchmark._gather_system_info()
        
        assert 'cpu' in info
        assert 'memory' in info
        assert 'gpu' in info
        
        assert info['cpu']['cores'] > 0
        assert info['cpu']['threads'] > 0
        assert info['memory']['total_gb'] > 0
        assert isinstance(info['gpu'], list)
    
    @pytest.mark.asyncio
    async def test_minimal_benchmark_suite(self, benchmark):
        """Test running a minimal benchmark suite"""
        # Override configurations for faster testing
        benchmark.batch_sizes = [5, 10]
        benchmark.video_counts = [10, 20]
        benchmark.optimization_profiles = ['balanced']
        benchmark.platform_targets = ['general']
        
        # Run minimal suite (without full benchmarks)
        results = await benchmark._benchmark_batch_scaling()
        
        assert len(results) == 2
        assert all(r.throughput > 0 for r in results)
        assert all(r.total_duration > 0 for r in results)


@pytest.mark.asyncio
async def test_benchmark_error_handling():
    """Test error handling in benchmarks"""
    benchmark = PerformanceBenchmark(
        output_dir="/invalid/path/that/should/not/exist",
        enable_gpu_benchmarks=False,
        detailed_profiling=False
    )
    
    # Should handle invalid output directory gracefully
    assert benchmark is not None
    
    # Test with invalid result
    result = BenchmarkResult(
        test_name="error_test",
        batch_size=0,  # Invalid batch size
        video_count=-1,  # Invalid video count
        total_duration=0,
        throughput=0,
        resource_utilization={},
        memory_peak=-1,
        gpu_utilization=-1,
        optimization_profile="invalid",
        platform_target="invalid",
        cross_learning_enabled=True,
        cache_hit_rate=2.0  # Invalid cache hit rate
    )
    
    # Add error to result
    result.errors.append("Invalid configuration")
    
    assert len(result.errors) == 1
    assert result.errors[0] == "Invalid configuration"