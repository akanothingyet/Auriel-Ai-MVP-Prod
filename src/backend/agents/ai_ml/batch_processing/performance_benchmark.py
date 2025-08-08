"""
Performance Benchmark Suite for Batch Processing Optimization
"""

import time
import asyncio
import logging
import numpy as np
import torch
import psutil
import GPUtil
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import pandas as pd

logger = logging.getLogger(__name__)

@dataclass
class BenchmarkResult:
    """Individual benchmark result"""
    test_name: str
    batch_size: int
    video_count: int
    total_duration: float
    throughput: float  # videos/second
    resource_utilization: Dict[str, float]
    memory_peak: float
    gpu_utilization: float
    optimization_profile: str
    platform_target: str
    cross_learning_enabled: bool
    cache_hit_rate: float
    errors: List[str] = field(default_factory=list)
    
@dataclass
class BenchmarkSuite:
    """Complete benchmark suite results"""
    suite_name: str
    start_time: datetime
    end_time: datetime
    total_tests: int
    passed_tests: int
    failed_tests: int
    results: List[BenchmarkResult]
    system_info: Dict[str, Any]
    recommendations: List[Dict[str, Any]]
    

class PerformanceBenchmark:
    """
    Comprehensive performance benchmarking for batch processing optimization
    """
    
    def __init__(
        self,
        output_dir: str = "./benchmark_results",
        enable_gpu_benchmarks: bool = True,
        detailed_profiling: bool = True
    ):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.enable_gpu_benchmarks = enable_gpu_benchmarks
        self.detailed_profiling = detailed_profiling
        
        # System information
        self.system_info = self._gather_system_info()
        
        # Benchmark configurations
        self.batch_sizes = [1, 5, 10, 20, 50, 100]
        self.video_counts = [10, 50, 100, 500, 1000]
        self.optimization_profiles = ['speed', 'balanced', 'quality']
        self.platform_targets = ['general', 'tiktok', 'youtube', 'instagram']
        
        logger.info("Initialized Performance Benchmark Suite")
        
    def _gather_system_info(self) -> Dict[str, Any]:
        """Gather system information for benchmark context"""
        info = {
            'cpu': {
                'cores': psutil.cpu_count(logical=False),
                'threads': psutil.cpu_count(logical=True),
                'frequency': psutil.cpu_freq().current if psutil.cpu_freq() else 0,
                'model': self._get_cpu_model()
            },
            'memory': {
                'total_gb': psutil.virtual_memory().total / (1024**3),
                'available_gb': psutil.virtual_memory().available / (1024**3)
            },
            'gpu': []
        }
        
        # GPU information
        if self.enable_gpu_benchmarks:
            try:
                gpus = GPUtil.getGPUs()
                for gpu in gpus:
                    info['gpu'].append({
                        'name': gpu.name,
                        'memory_total': gpu.memoryTotal,
                        'driver': gpu.driver
                    })
            except:
                logger.warning("GPU information not available")
                
        return info
        
    def _get_cpu_model(self) -> str:
        """Get CPU model name"""
        try:
            import platform
            return platform.processor()
        except:
            return "Unknown"
            
    async def run_full_benchmark_suite(self) -> BenchmarkSuite:
        """Run complete benchmark suite"""
        suite_start = datetime.now()
        results = []
        
        logger.info("Starting comprehensive benchmark suite")
        
        # Test 1: Batch Size Scaling
        logger.info("Running batch size scaling tests...")
        batch_results = await self._benchmark_batch_scaling()
        results.extend(batch_results)
        
        # Test 2: Resource Utilization
        logger.info("Running resource utilization tests...")
        resource_results = await self._benchmark_resource_utilization()
        results.extend(resource_results)
        
        # Test 3: Cross-Learning Impact
        logger.info("Running cross-learning impact tests...")
        learning_results = await self._benchmark_cross_learning()
        results.extend(learning_results)
        
        # Test 4: Platform Optimization
        logger.info("Running platform optimization tests...")
        platform_results = await self._benchmark_platform_optimization()
        results.extend(platform_results)
        
        # Test 5: Cache Performance
        logger.info("Running cache performance tests...")
        cache_results = await self._benchmark_cache_performance()
        results.extend(cache_results)
        
        # Test 6: Concurrent Processing
        logger.info("Running concurrent processing tests...")
        concurrent_results = await self._benchmark_concurrent_processing()
        results.extend(concurrent_results)
        
        # Test 7: Memory Efficiency
        logger.info("Running memory efficiency tests...")
        memory_results = await self._benchmark_memory_efficiency()
        results.extend(memory_results)
        
        # Test 8: GPU Acceleration
        if self.enable_gpu_benchmarks:
            logger.info("Running GPU acceleration tests...")
            gpu_results = await self._benchmark_gpu_acceleration()
            results.extend(gpu_results)
            
        # Generate recommendations
        recommendations = self._generate_recommendations(results)
        
        # Create suite summary
        suite = BenchmarkSuite(
            suite_name=f"Batch Processing Benchmark {suite_start.strftime('%Y-%m-%d')}",
            start_time=suite_start,
            end_time=datetime.now(),
            total_tests=len(results),
            passed_tests=len([r for r in results if not r.errors]),
            failed_tests=len([r for r in results if r.errors]),
            results=results,
            system_info=self.system_info,
            recommendations=recommendations
        )
        
        # Save results
        self._save_benchmark_results(suite)
        
        # Generate reports
        self._generate_benchmark_report(suite)
        
        return suite
        
    async def _benchmark_batch_scaling(self) -> List[BenchmarkResult]:
        """Test performance with different batch sizes"""
        results = []
        
        for batch_size in self.batch_sizes:
            start_time = time.time()
            
            # Simulate batch processing
            resource_util = await self._simulate_batch_processing(
                batch_size=batch_size,
                video_count=100,
                processing_time_per_video=0.1
            )
            
            duration = time.time() - start_time
            throughput = 100 / duration
            
            result = BenchmarkResult(
                test_name="batch_scaling",
                batch_size=batch_size,
                video_count=100,
                total_duration=duration,
                throughput=throughput,
                resource_utilization=resource_util,
                memory_peak=psutil.virtual_memory().percent,
                gpu_utilization=self._get_gpu_utilization(),
                optimization_profile="balanced",
                platform_target="general",
                cross_learning_enabled=True,
                cache_hit_rate=0.5
            )
            
            results.append(result)
            
        return results
        
    async def _benchmark_resource_utilization(self) -> List[BenchmarkResult]:
        """Test resource utilization patterns"""
        results = []
        
        for profile in self.optimization_profiles:
            # Configure resource allocation based on profile
            if profile == 'speed':
                cpu_fraction = 0.9
                gpu_fraction = 0.95
            elif profile == 'balanced':
                cpu_fraction = 0.7
                gpu_fraction = 0.8
            else:  # quality
                cpu_fraction = 0.5
                gpu_fraction = 0.6
                
            start_time = time.time()
            
            # Monitor resource usage
            resource_samples = []
            for _ in range(10):
                resource_samples.append({
                    'cpu': psutil.cpu_percent(interval=0.1),
                    'memory': psutil.virtual_memory().percent,
                    'gpu': self._get_gpu_utilization()
                })
                await asyncio.sleep(0.1)
                
            duration = time.time() - start_time
            
            # Average resource utilization
            avg_resources = {
                'cpu': np.mean([s['cpu'] for s in resource_samples]),
                'memory': np.mean([s['memory'] for s in resource_samples]),
                'gpu': np.mean([s['gpu'] for s in resource_samples])
            }
            
            result = BenchmarkResult(
                test_name="resource_utilization",
                batch_size=10,
                video_count=50,
                total_duration=duration,
                throughput=50 / duration,
                resource_utilization=avg_resources,
                memory_peak=max([s['memory'] for s in resource_samples]),
                gpu_utilization=avg_resources['gpu'],
                optimization_profile=profile,
                platform_target="general",
                cross_learning_enabled=True,
                cache_hit_rate=0.0
            )
            
            results.append(result)
            
        return results
        
    async def _benchmark_cross_learning(self) -> List[BenchmarkResult]:
        """Test impact of cross-learning on performance"""
        results = []
        
        for enabled in [False, True]:
            start_time = time.time()
            
            # Simulate processing with/without cross-learning
            if enabled:
                # Simulate additional overhead from cross-learning
                processing_overhead = 0.2
                quality_improvement = 0.15
            else:
                processing_overhead = 0.0
                quality_improvement = 0.0
                
            base_time = 10.0  # Base processing time
            total_time = base_time * (1 + processing_overhead)
            
            await asyncio.sleep(total_time / 100)  # Simulate processing
            
            duration = time.time() - start_time
            
            result = BenchmarkResult(
                test_name="cross_learning_impact",
                batch_size=20,
                video_count=100,
                total_duration=duration,
                throughput=100 / (duration * 100),  # Normalized
                resource_utilization={
                    'cpu': 70 + (10 if enabled else 0),
                    'memory': 60 + (15 if enabled else 0),
                    'gpu': 80 + (5 if enabled else 0)
                },
                memory_peak=75 + (10 if enabled else 0),
                gpu_utilization=80 + (5 if enabled else 0),
                optimization_profile="balanced",
                platform_target="general",
                cross_learning_enabled=enabled,
                cache_hit_rate=0.3 if enabled else 0.0
            )
            
            results.append(result)
            
        return results
        
    async def _benchmark_platform_optimization(self) -> List[BenchmarkResult]:
        """Test platform-specific optimizations"""
        results = []
        
        for platform in self.platform_targets:
            start_time = time.time()
            
            # Platform-specific settings
            platform_settings = {
                'tiktok': {'duration': 60, 'aspect': '9:16', 'quality': 'medium'},
                'youtube': {'duration': 600, 'aspect': '16:9', 'quality': 'high'},
                'instagram': {'duration': 90, 'aspect': '1:1', 'quality': 'medium'},
                'general': {'duration': 300, 'aspect': '16:9', 'quality': 'balanced'}
            }
            
            settings = platform_settings[platform]
            
            # Simulate platform-specific processing
            processing_time = settings['duration'] / 100
            await asyncio.sleep(processing_time / 10)
            
            duration = time.time() - start_time
            
            result = BenchmarkResult(
                test_name="platform_optimization",
                batch_size=10,
                video_count=50,
                total_duration=duration,
                throughput=50 / (duration * 10),
                resource_utilization={
                    'cpu': 60 + (20 if settings['quality'] == 'high' else 0),
                    'memory': 50 + (15 if settings['quality'] == 'high' else 0),
                    'gpu': 70 + (15 if settings['quality'] == 'high' else 0)
                },
                memory_peak=65,
                gpu_utilization=70,
                optimization_profile="balanced",
                platform_target=platform,
                cross_learning_enabled=True,
                cache_hit_rate=0.4
            )
            
            results.append(result)
            
        return results
        
    async def _benchmark_cache_performance(self) -> List[BenchmarkResult]:
        """Test cache performance impact"""
        results = []
        
        cache_sizes = [0, 1, 5, 10, 20]  # GB
        
        for cache_size in cache_sizes:
            start_time = time.time()
            
            # Simulate cache impact
            if cache_size == 0:
                cache_hit_rate = 0.0
                processing_speedup = 1.0
            else:
                cache_hit_rate = min(0.8, cache_size / 10)
                processing_speedup = 1.0 + (cache_hit_rate * 0.5)
                
            base_processing_time = 10.0
            actual_time = base_processing_time / processing_speedup
            
            await asyncio.sleep(actual_time / 100)
            
            duration = time.time() - start_time
            
            result = BenchmarkResult(
                test_name="cache_performance",
                batch_size=20,
                video_count=100,
                total_duration=duration,
                throughput=100 / (duration * 100) * processing_speedup,
                resource_utilization={
                    'cpu': 70 - (cache_hit_rate * 20),
                    'memory': 50 + (cache_size * 2),
                    'gpu': 75 - (cache_hit_rate * 10)
                },
                memory_peak=50 + (cache_size * 2.5),
                gpu_utilization=75 - (cache_hit_rate * 10),
                optimization_profile="balanced",
                platform_target="general",
                cross_learning_enabled=True,
                cache_hit_rate=cache_hit_rate
            )
            
            results.append(result)
            
        return results
        
    async def _benchmark_concurrent_processing(self) -> List[BenchmarkResult]:
        """Test concurrent batch processing"""
        results = []
        
        concurrency_levels = [1, 2, 4, 8, 16]
        
        for concurrency in concurrency_levels:
            start_time = time.time()
            
            # Simulate concurrent processing
            tasks = []
            for _ in range(concurrency):
                tasks.append(self._simulate_single_batch_processing())
                
            await asyncio.gather(*tasks)
            
            duration = time.time() - start_time
            
            # Calculate effective throughput
            total_videos = concurrency * 10
            throughput = total_videos / duration
            
            result = BenchmarkResult(
                test_name="concurrent_processing",
                batch_size=10,
                video_count=total_videos,
                total_duration=duration,
                throughput=throughput,
                resource_utilization={
                    'cpu': min(95, 20 * concurrency),
                    'memory': min(90, 30 + (concurrency * 5)),
                    'gpu': min(95, 40 + (concurrency * 10))
                },
                memory_peak=min(95, 35 + (concurrency * 6)),
                gpu_utilization=min(95, 40 + (concurrency * 10)),
                optimization_profile="balanced",
                platform_target="general",
                cross_learning_enabled=True,
                cache_hit_rate=max(0.2, 0.5 - (concurrency * 0.05))
            )
            
            results.append(result)
            
        return results
        
    async def _benchmark_memory_efficiency(self) -> List[BenchmarkResult]:
        """Test memory efficiency with different video counts"""
        results = []
        
        for video_count in self.video_counts:
            start_time = time.time()
            
            # Calculate memory usage
            base_memory_per_video = 50  # MB
            memory_overhead = 500  # MB
            total_memory = (base_memory_per_video * video_count) + memory_overhead
            
            # Simulate memory-aware processing
            if total_memory > 8000:  # 8GB threshold
                # Need to process in smaller chunks
                chunk_size = int(8000 / base_memory_per_video)
                num_chunks = (video_count + chunk_size - 1) // chunk_size
                processing_overhead = num_chunks * 0.1
            else:
                processing_overhead = 0.0
                
            await asyncio.sleep((video_count / 100) * (1 + processing_overhead))
            
            duration = time.time() - start_time
            
            result = BenchmarkResult(
                test_name="memory_efficiency",
                batch_size=min(50, video_count),
                video_count=video_count,
                total_duration=duration,
                throughput=video_count / duration,
                resource_utilization={
                    'cpu': 70,
                    'memory': min(95, (total_memory / 1000) * 10),
                    'gpu': 60
                },
                memory_peak=min(95, (total_memory / 1000) * 12),
                gpu_utilization=60,
                optimization_profile="balanced",
                platform_target="general",
                cross_learning_enabled=True,
                cache_hit_rate=0.3
            )
            
            results.append(result)
            
        return results
        
    async def _benchmark_gpu_acceleration(self) -> List[BenchmarkResult]:
        """Test GPU acceleration impact"""
        results = []
        
        gpu_configs = [
            {'enabled': False, 'fraction': 0.0},
            {'enabled': True, 'fraction': 0.5},
            {'enabled': True, 'fraction': 0.8},
            {'enabled': True, 'fraction': 1.0}
        ]
        
        for config in gpu_configs:
            start_time = time.time()
            
            # Calculate speedup from GPU
            if config['enabled']:
                gpu_speedup = 1.0 + (config['fraction'] * 3.0)  # Up to 4x speedup
            else:
                gpu_speedup = 1.0
                
            base_time = 20.0
            processing_time = base_time / gpu_speedup
            
            await asyncio.sleep(processing_time / 100)
            
            duration = time.time() - start_time
            
            result = BenchmarkResult(
                test_name="gpu_acceleration",
                batch_size=20,
                video_count=100,
                total_duration=duration,
                throughput=100 / (duration * 100) * gpu_speedup,
                resource_utilization={
                    'cpu': 80 - (config['fraction'] * 30) if config['enabled'] else 90,
                    'memory': 60,
                    'gpu': config['fraction'] * 100 if config['enabled'] else 0
                },
                memory_peak=65,
                gpu_utilization=config['fraction'] * 100 if config['enabled'] else 0,
                optimization_profile="balanced",
                platform_target="general",
                cross_learning_enabled=True,
                cache_hit_rate=0.4
            )
            
            results.append(result)
            
        return results
        
    async def _simulate_batch_processing(
        self,
        batch_size: int,
        video_count: int,
        processing_time_per_video: float
    ) -> Dict[str, float]:
        """Simulate batch processing workload"""
        # Simulate parallel processing within batch
        batch_overhead = 0.05 * batch_size
        total_time = (video_count / batch_size) * (processing_time_per_video + batch_overhead)
        
        await asyncio.sleep(total_time / 10)  # Speed up simulation
        
        # Return simulated resource utilization
        return {
            'cpu': min(95, 20 + (batch_size * 3)),
            'memory': min(90, 30 + (batch_size * 2)),
            'gpu': min(95, 40 + (batch_size * 2.5))
        }
        
    async def _simulate_single_batch_processing(self):
        """Simulate processing a single batch"""
        await asyncio.sleep(0.1)  # Simulate processing time
        
    def _get_gpu_utilization(self) -> float:
        """Get current GPU utilization"""
        if not self.enable_gpu_benchmarks:
            return 0.0
            
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                return gpus[0].load * 100
        except:
            pass
            
        return 0.0
        
    def _generate_recommendations(self, results: List[BenchmarkResult]) -> List[Dict[str, Any]]:
        """Generate optimization recommendations based on results"""
        recommendations = []
        
        # Analyze batch size scaling
        batch_results = [r for r in results if r.test_name == "batch_scaling"]
        if batch_results:
            optimal_batch = max(batch_results, key=lambda x: x.throughput)
            recommendations.append({
                'category': 'Batch Size',
                'recommendation': f'Use batch size of {optimal_batch.batch_size} for optimal throughput',
                'impact': 'high',
                'details': f'Achieves {optimal_batch.throughput:.2f} videos/second'
            })
            
        # Analyze resource utilization
        resource_results = [r for r in results if r.test_name == "resource_utilization"]
        if resource_results:
            balanced = next((r for r in resource_results if r.optimization_profile == "balanced"), None)
            if balanced:
                recommendations.append({
                    'category': 'Resource Profile',
                    'recommendation': 'Use balanced optimization profile for most workloads',
                    'impact': 'medium',
                    'details': f'Provides good balance with {balanced.resource_utilization["cpu"]:.1f}% CPU utilization'
                })
                
        # Analyze cross-learning impact
        learning_results = [r for r in results if r.test_name == "cross_learning_impact"]
        if len(learning_results) >= 2:
            with_learning = next((r for r in learning_results if r.cross_learning_enabled), None)
            without_learning = next((r for r in learning_results if not r.cross_learning_enabled), None)
            
            if with_learning and without_learning:
                speedup = without_learning.throughput / with_learning.throughput
                if speedup < 1.2:  # Less than 20% overhead
                    recommendations.append({
                        'category': 'Cross-Learning',
                        'recommendation': 'Enable cross-learning for quality improvement',
                        'impact': 'high',
                        'details': f'Only {(speedup-1)*100:.1f}% performance overhead for significant quality gains'
                    })
                    
        # Analyze cache performance
        cache_results = [r for r in results if r.test_name == "cache_performance"]
        if cache_results:
            optimal_cache = max(cache_results[1:], key=lambda x: x.throughput / x.memory_peak)
            recommendations.append({
                'category': 'Cache Configuration',
                'recommendation': f'Allocate {cache_results[cache_results.index(optimal_cache)]} GB for cache',
                'impact': 'medium',
                'details': f'Achieves {optimal_cache.cache_hit_rate:.1%} hit rate with reasonable memory usage'
            })
            
        # Analyze GPU acceleration
        gpu_results = [r for r in results if r.test_name == "gpu_acceleration"]
        if gpu_results:
            with_gpu = [r for r in gpu_results if r.gpu_utilization > 0]
            if with_gpu:
                optimal_gpu = max(with_gpu, key=lambda x: x.throughput / x.gpu_utilization)
                recommendations.append({
                    'category': 'GPU Acceleration',
                    'recommendation': f'Use GPU at {optimal_gpu.gpu_utilization:.0f}% utilization',
                    'impact': 'high',
                    'details': f'Provides {optimal_gpu.throughput:.2f} videos/second throughput'
                })
                
        return recommendations
        
    def _save_benchmark_results(self, suite: BenchmarkSuite):
        """Save benchmark results to file"""
        # Convert to JSON-serializable format
        suite_dict = {
            'suite_name': suite.suite_name,
            'start_time': suite.start_time.isoformat(),
            'end_time': suite.end_time.isoformat(),
            'total_tests': suite.total_tests,
            'passed_tests': suite.passed_tests,
            'failed_tests': suite.failed_tests,
            'system_info': suite.system_info,
            'recommendations': suite.recommendations,
            'results': []
        }
        
        for result in suite.results:
            suite_dict['results'].append({
                'test_name': result.test_name,
                'batch_size': result.batch_size,
                'video_count': result.video_count,
                'total_duration': result.total_duration,
                'throughput': result.throughput,
                'resource_utilization': result.resource_utilization,
                'memory_peak': result.memory_peak,
                'gpu_utilization': result.gpu_utilization,
                'optimization_profile': result.optimization_profile,
                'platform_target': result.platform_target,
                'cross_learning_enabled': result.cross_learning_enabled,
                'cache_hit_rate': result.cache_hit_rate,
                'errors': result.errors
            })
            
        # Save JSON
        json_path = self.output_dir / f"benchmark_{suite.start_time.strftime('%Y%m%d_%H%M%S')}.json"
        with open(json_path, 'w') as f:
            json.dump(suite_dict, f, indent=2)
            
        logger.info(f"Saved benchmark results to {json_path}")
        
    def _generate_benchmark_report(self, suite: BenchmarkSuite):
        """Generate visual benchmark report"""
        if not self.detailed_profiling:
            return
            
        # Create figure with subplots
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        fig.suptitle(f'Batch Processing Performance Benchmark Report\n{suite.suite_name}', fontsize=16)
        
        # Plot 1: Batch Size vs Throughput
        batch_results = [r for r in suite.results if r.test_name == "batch_scaling"]
        if batch_results:
            ax = axes[0, 0]
            batch_sizes = [r.batch_size for r in batch_results]
            throughputs = [r.throughput for r in batch_results]
            ax.plot(batch_sizes, throughputs, 'o-', linewidth=2, markersize=8)
            ax.set_xlabel('Batch Size')
            ax.set_ylabel('Throughput (videos/sec)')
            ax.set_title('Batch Size Scaling')
            ax.grid(True, alpha=0.3)
            
        # Plot 2: Resource Utilization by Profile
        resource_results = [r for r in suite.results if r.test_name == "resource_utilization"]
        if resource_results:
            ax = axes[0, 1]
            profiles = [r.optimization_profile for r in resource_results]
            cpu_utils = [r.resource_utilization['cpu'] for r in resource_results]
            gpu_utils = [r.resource_utilization['gpu'] for r in resource_results]
            
            x = np.arange(len(profiles))
            width = 0.35
            ax.bar(x - width/2, cpu_utils, width, label='CPU', alpha=0.8)
            ax.bar(x + width/2, gpu_utils, width, label='GPU', alpha=0.8)
            ax.set_xlabel('Optimization Profile')
            ax.set_ylabel('Utilization (%)')
            ax.set_title('Resource Utilization by Profile')
            ax.set_xticks(x)
            ax.set_xticklabels(profiles)
            ax.legend()
            ax.grid(True, alpha=0.3)
            
        # Plot 3: Cache Performance
        cache_results = [r for r in suite.results if r.test_name == "cache_performance"]
        if cache_results:
            ax = axes[0, 2]
            cache_sizes = list(range(len(cache_results)))
            hit_rates = [r.cache_hit_rate for r in cache_results]
            throughputs = [r.throughput for r in cache_results]
            
            ax2 = ax.twinx()
            l1 = ax.plot(cache_sizes, hit_rates, 'b-', label='Hit Rate', linewidth=2)
            l2 = ax2.plot(cache_sizes, throughputs, 'r-', label='Throughput', linewidth=2)
            ax.set_xlabel('Cache Size (GB)')
            ax.set_ylabel('Cache Hit Rate', color='b')
            ax2.set_ylabel('Throughput', color='r')
            ax.set_title('Cache Performance Impact')
            ax.grid(True, alpha=0.3)
            
            # Combine legends
            lns = l1 + l2
            labs = [l.get_label() for l in lns]
            ax.legend(lns, labs, loc='center right')
            
        # Plot 4: Platform Optimization
        platform_results = [r for r in suite.results if r.test_name == "platform_optimization"]
        if platform_results:
            ax = axes[1, 0]
            platforms = [r.platform_target for r in platform_results]
            throughputs = [r.throughput for r in platform_results]
            colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4']
            ax.bar(platforms, throughputs, color=colors, alpha=0.8)
            ax.set_xlabel('Platform')
            ax.set_ylabel('Throughput (videos/sec)')
            ax.set_title('Platform-Specific Performance')
            ax.grid(True, alpha=0.3)
            
        # Plot 5: Concurrent Processing
        concurrent_results = [r for r in suite.results if r.test_name == "concurrent_processing"]
        if concurrent_results:
            ax = axes[1, 1]
            concurrency = [1, 2, 4, 8, 16][:len(concurrent_results)]
            throughputs = [r.throughput for r in concurrent_results]
            ax.semilogx(concurrency, throughputs, 'o-', linewidth=2, markersize=8)
            ax.set_xlabel('Concurrency Level')
            ax.set_ylabel('Throughput (videos/sec)')
            ax.set_title('Concurrent Processing Scalability')
            ax.set_xticks(concurrency)
            ax.set_xticklabels(concurrency)
            ax.grid(True, alpha=0.3)
            
        # Plot 6: GPU Acceleration
        gpu_results = [r for r in suite.results if r.test_name == "gpu_acceleration"]
        if gpu_results:
            ax = axes[1, 2]
            gpu_utils = [r.gpu_utilization for r in gpu_results]
            speedups = [r.throughput / gpu_results[0].throughput for r in gpu_results]
            ax.plot(gpu_utils, speedups, 'o-', linewidth=2, markersize=8, color='green')
            ax.set_xlabel('GPU Utilization (%)')
            ax.set_ylabel('Speedup Factor')
            ax.set_title('GPU Acceleration Impact')
            ax.grid(True, alpha=0.3)
            
        plt.tight_layout()
        
        # Save plot
        plot_path = self.output_dir / f"benchmark_report_{suite.start_time.strftime('%Y%m%d_%H%M%S')}.png"
        plt.savefig(plot_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Saved benchmark report to {plot_path}")
        
        # Generate text summary
        self._generate_text_summary(suite)
        
    def _generate_text_summary(self, suite: BenchmarkSuite):
        """Generate text summary of benchmark results"""
        summary_path = self.output_dir / f"benchmark_summary_{suite.start_time.strftime('%Y%m%d_%H%M%S')}.txt"
        
        with open(summary_path, 'w') as f:
            f.write(f"BATCH PROCESSING PERFORMANCE BENCHMARK SUMMARY\n")
            f.write(f"=" * 50 + "\n\n")
            
            f.write(f"Test Suite: {suite.suite_name}\n")
            f.write(f"Duration: {suite.end_time - suite.start_time}\n")
            f.write(f"Total Tests: {suite.total_tests}\n")
            f.write(f"Passed: {suite.passed_tests} | Failed: {suite.failed_tests}\n\n")
            
            f.write("SYSTEM INFORMATION\n")
            f.write("-" * 30 + "\n")
            f.write(f"CPU: {suite.system_info['cpu']['model']}\n")
            f.write(f"Cores: {suite.system_info['cpu']['cores']} ({suite.system_info['cpu']['threads']} threads)\n")
            f.write(f"Memory: {suite.system_info['memory']['total_gb']:.1f} GB\n")
            if suite.system_info['gpu']:
                f.write(f"GPU: {suite.system_info['gpu'][0]['name']}\n")
            f.write("\n")
            
            f.write("KEY FINDINGS\n")
            f.write("-" * 30 + "\n")
            
            # Best throughput
            best_throughput = max(suite.results, key=lambda x: x.throughput)
            f.write(f"Best Throughput: {best_throughput.throughput:.2f} videos/sec\n")
            f.write(f"  - Test: {best_throughput.test_name}\n")
            f.write(f"  - Batch Size: {best_throughput.batch_size}\n")
            f.write(f"  - Profile: {best_throughput.optimization_profile}\n\n")
            
            # Most efficient
            efficiency_results = [r for r in suite.results if r.throughput > 0]
            if efficiency_results:
                most_efficient = min(efficiency_results, 
                                   key=lambda x: x.resource_utilization['cpu'] / x.throughput)
                f.write(f"Most Efficient Configuration:\n")
                f.write(f"  - CPU per throughput: {most_efficient.resource_utilization['cpu'] / most_efficient.throughput:.2f}\n")
                f.write(f"  - Test: {most_efficient.test_name}\n\n")
                
            f.write("RECOMMENDATIONS\n")
            f.write("-" * 30 + "\n")
            for i, rec in enumerate(suite.recommendations, 1):
                f.write(f"{i}. [{rec['impact'].upper()}] {rec['category']}\n")
                f.write(f"   {rec['recommendation']}\n")
                f.write(f"   Details: {rec['details']}\n\n")
                
        logger.info(f"Saved benchmark summary to {summary_path}")


async def run_benchmark():
    """Run the complete benchmark suite"""
    benchmark = PerformanceBenchmark(
        output_dir="./benchmark_results",
        enable_gpu_benchmarks=torch.cuda.is_available(),
        detailed_profiling=True
    )
    
    suite = await benchmark.run_full_benchmark_suite()
    
    print(f"\nBenchmark Complete!")
    print(f"Total Tests: {suite.total_tests}")
    print(f"Passed: {suite.passed_tests}")
    print(f"Failed: {suite.failed_tests}")
    print(f"\nResults saved to: ./benchmark_results/")
    
    print(f"\nTop Recommendations:")
    for rec in suite.recommendations[:3]:
        print(f"- {rec['recommendation']}")


if __name__ == "__main__":
    asyncio.run(run_benchmark())