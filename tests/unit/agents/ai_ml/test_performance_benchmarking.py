"""
ML Performance Benchmarking Tools
Tests for model training/inference speed, memory usage, and resource optimization
"""

import pytest
import numpy as np
import torch
import torch.nn as nn
import time
import psutil
import os
from typing import Dict, List, Tuple, Any
import json
from pathlib import Path
import threading
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import tracemalloc
from unittest.mock import Mock, patch

from backend.agents.ai_ml.core.base_model import BaseModel
from backend.agents.ai_ml.config.model_config import ModelConfig, ModelType
from backend.agents.ai_ml.core.gpu_manager import GPUManager


class PerformanceBenchmark:
    """Performance benchmarking tools for ML models"""
    
    def __init__(self):
        self.results = {}
        self.baselines = {
            'inference_time': 0.1,  # 100ms baseline
            'training_time': 60.0,  # 60s baseline per epoch
            'memory_usage': 1024,  # 1GB baseline
            'throughput': 100  # 100 samples/sec baseline
        }
    
    def benchmark_inference_speed(
        self,
        model: BaseModel,
        test_data: np.ndarray,
        batch_sizes: List[int] = [1, 16, 32, 64, 128],
        warmup_runs: int = 10
    ) -> Dict[str, Any]:
        """
        Benchmark model inference speed
        
        Args:
            model: Model to benchmark
            test_data: Test data for inference
            batch_sizes: List of batch sizes to test
            warmup_runs: Number of warmup runs
            
        Returns:
            Dict with benchmarking results
        """
        results = {
            'batch_size_results': {},
            'optimal_batch_size': None,
            'average_inference_time': None
        }
        
        for batch_size in batch_sizes:
            # Prepare batch
            if len(test_data) < batch_size:
                continue
                
            batch_data = test_data[:batch_size]
            
            # Warmup
            for _ in range(warmup_runs):
                _ = model.predict(batch_data)
            
            # Benchmark
            times = []
            for _ in range(100):
                start_time = time.perf_counter()
                _ = model.predict(batch_data)
                end_time = time.perf_counter()
                times.append(end_time - start_time)
            
            avg_time = np.mean(times)
            std_time = np.std(times)
            throughput = batch_size / avg_time
            
            results['batch_size_results'][batch_size] = {
                'average_time': avg_time,
                'std_time': std_time,
                'min_time': np.min(times),
                'max_time': np.max(times),
                'throughput': throughput,
                'samples_per_second': throughput
            }
        
        # Find optimal batch size (best throughput)
        best_throughput = 0
        best_batch_size = None
        
        for batch_size, metrics in results['batch_size_results'].items():
            if metrics['throughput'] > best_throughput:
                best_throughput = metrics['throughput']
                best_batch_size = batch_size
        
        results['optimal_batch_size'] = best_batch_size
        results['average_inference_time'] = np.mean([
            m['average_time'] for m in results['batch_size_results'].values()
        ])
        
        self.results['inference_speed'] = results
        return results
    
    def benchmark_training_speed(
        self,
        model_class: type,
        config: ModelConfig,
        train_data: Tuple[np.ndarray, np.ndarray],
        epochs: int = 5
    ) -> Dict[str, Any]:
        """
        Benchmark model training speed
        
        Args:
            model_class: Model class to instantiate
            config: Model configuration
            train_data: Training data
            epochs: Number of epochs to train
            
        Returns:
            Dict with training benchmarks
        """
        X_train, y_train = train_data
        
        # Track memory before training
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
            initial_memory = torch.cuda.memory_allocated()
        else:
            process = psutil.Process(os.getpid())
            initial_memory = process.memory_info().rss
        
        # Create model
        model = model_class(config)
        
        # Benchmark training
        epoch_times = []
        
        for epoch in range(epochs):
            start_time = time.perf_counter()
            metrics = model.train_model((X_train, y_train))
            end_time = time.perf_counter()
            
            epoch_times.append(end_time - start_time)
        
        # Track memory after training
        if torch.cuda.is_available():
            peak_memory = torch.cuda.max_memory_allocated()
            memory_used = peak_memory - initial_memory
        else:
            process = psutil.Process(os.getpid())
            final_memory = process.memory_info().rss
            memory_used = final_memory - initial_memory
        
        results = {
            'epochs_trained': epochs,
            'average_epoch_time': np.mean(epoch_times),
            'std_epoch_time': np.std(epoch_times),
            'total_training_time': sum(epoch_times),
            'memory_used_bytes': memory_used,
            'memory_used_mb': memory_used / (1024 * 1024),
            'epoch_times': epoch_times,
            'throughput': len(X_train) / np.mean(epoch_times)
        }
        
        self.results['training_speed'] = results
        return results
    
    def benchmark_memory_usage(
        self,
        model: BaseModel,
        test_data: np.ndarray,
        track_peak: bool = True
    ) -> Dict[str, Any]:
        """
        Benchmark model memory usage
        
        Args:
            model: Model to benchmark
            test_data: Test data
            track_peak: Whether to track peak memory
            
        Returns:
            Dict with memory usage statistics
        """
        # Start memory tracking
        tracemalloc.start()
        
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
            initial_gpu_memory = torch.cuda.memory_allocated()
        
        process = psutil.Process(os.getpid())
        initial_cpu_memory = process.memory_info().rss
        
        # Run inference to measure memory
        batch_sizes = [1, 16, 32, 64]
        memory_results = {}
        
        for batch_size in batch_sizes:
            if len(test_data) < batch_size:
                continue
                
            batch_data = test_data[:batch_size]
            
            # Take snapshot before
            snapshot1 = tracemalloc.take_snapshot()
            
            # Run inference
            _ = model.predict(batch_data)
            
            # Take snapshot after
            snapshot2 = tracemalloc.take_snapshot()
            
            # Calculate memory difference
            top_stats = snapshot2.compare_to(snapshot1, 'lineno')
            total_diff = sum(stat.size_diff for stat in top_stats)
            
            memory_results[batch_size] = {
                'memory_diff_bytes': total_diff,
                'memory_diff_mb': total_diff / (1024 * 1024)
            }
        
        # Get peak memory usage
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        # GPU memory if available
        gpu_memory = {}
        if torch.cuda.is_available():
            gpu_memory = {
                'peak_gpu_memory_bytes': torch.cuda.max_memory_allocated(),
                'peak_gpu_memory_mb': torch.cuda.max_memory_allocated() / (1024 * 1024),
                'current_gpu_memory_bytes': torch.cuda.memory_allocated(),
                'current_gpu_memory_mb': torch.cuda.memory_allocated() / (1024 * 1024)
            }
        
        # CPU memory
        final_cpu_memory = process.memory_info().rss
        
        results = {
            'batch_memory_usage': memory_results,
            'peak_memory_bytes': peak,
            'peak_memory_mb': peak / (1024 * 1024),
            'current_memory_bytes': current,
            'current_memory_mb': current / (1024 * 1024),
            'cpu_memory_increase_mb': (final_cpu_memory - initial_cpu_memory) / (1024 * 1024),
            **gpu_memory
        }
        
        self.results['memory_usage'] = results
        return results
    
    def benchmark_concurrent_processing(
        self,
        model: BaseModel,
        test_data: np.ndarray,
        n_workers: List[int] = [1, 2, 4, 8],
        n_requests: int = 100
    ) -> Dict[str, Any]:
        """
        Benchmark concurrent processing capabilities
        
        Args:
            model: Model to benchmark
            test_data: Test data
            n_workers: List of worker counts to test
            n_requests: Number of requests to process
            
        Returns:
            Dict with concurrency benchmarks
        """
        results = {
            'worker_results': {},
            'optimal_workers': None,
            'scalability_factor': None
        }
        
        batch_size = 32
        batch_data = test_data[:batch_size]
        
        for workers in n_workers:
            start_time = time.perf_counter()
            
            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = []
                for _ in range(n_requests):
                    future = executor.submit(model.predict, batch_data)
                    futures.append(future)
                
                # Wait for all to complete
                for future in futures:
                    _ = future.result()
            
            end_time = time.perf_counter()
            total_time = end_time - start_time
            
            throughput = n_requests / total_time
            avg_latency = total_time / n_requests
            
            results['worker_results'][workers] = {
                'total_time': total_time,
                'throughput': throughput,
                'average_latency': avg_latency,
                'requests_per_second': throughput
            }
        
        # Calculate scalability
        baseline_throughput = results['worker_results'][1]['throughput']
        
        for workers, metrics in results['worker_results'].items():
            metrics['speedup'] = metrics['throughput'] / baseline_throughput
            metrics['efficiency'] = metrics['speedup'] / workers
        
        # Find optimal workers
        best_throughput = 0
        best_workers = None
        
        for workers, metrics in results['worker_results'].items():
            if metrics['throughput'] > best_throughput:
                best_throughput = metrics['throughput']
                best_workers = workers
        
        results['optimal_workers'] = best_workers
        results['scalability_factor'] = best_throughput / baseline_throughput
        
        self.results['concurrent_processing'] = results
        return results
    
    def benchmark_gpu_utilization(
        self,
        model: BaseModel,
        test_data: np.ndarray,
        duration: int = 10
    ) -> Dict[str, Any]:
        """
        Benchmark GPU utilization
        
        Args:
            model: Model to benchmark
            test_data: Test data
            duration: Duration to monitor (seconds)
            
        Returns:
            Dict with GPU utilization metrics
        """
        if not torch.cuda.is_available():
            return {'error': 'GPU not available'}
        
        gpu_manager = GPUManager()
        
        # Monitor GPU usage during inference
        utilization_samples = []
        memory_samples = []
        temperature_samples = []
        
        stop_monitoring = False
        
        def monitor_gpu():
            while not stop_monitoring:
                try:
                    # Get GPU stats
                    handle = gpu_manager.get_gpu_handle(0)
                    utilization = gpu_manager.get_gpu_utilization(handle)
                    memory = gpu_manager.get_gpu_memory(handle)
                    temp = gpu_manager.get_gpu_temperature(handle)
                    
                    utilization_samples.append(utilization)
                    memory_samples.append(memory)
                    temperature_samples.append(temp)
                    
                    time.sleep(0.1)  # Sample every 100ms
                except Exception:
                    pass
        
        # Start monitoring thread
        monitor_thread = threading.Thread(target=monitor_gpu)
        monitor_thread.start()
        
        # Run inference for duration
        start_time = time.time()
        while time.time() - start_time < duration:
            batch_data = test_data[:64]
            _ = model.predict(batch_data)
        
        # Stop monitoring
        stop_monitoring = True
        monitor_thread.join()
        
        results = {
            'average_utilization': np.mean(utilization_samples) if utilization_samples else 0,
            'peak_utilization': np.max(utilization_samples) if utilization_samples else 0,
            'average_memory_usage': np.mean(memory_samples) if memory_samples else 0,
            'peak_memory_usage': np.max(memory_samples) if memory_samples else 0,
            'average_temperature': np.mean(temperature_samples) if temperature_samples else 0,
            'peak_temperature': np.max(temperature_samples) if temperature_samples else 0,
            'samples_collected': len(utilization_samples)
        }
        
        self.results['gpu_utilization'] = results
        return results
    
    def compare_with_baseline(self) -> Dict[str, Any]:
        """Compare results with baseline performance"""
        comparison = {}
        
        # Compare inference time
        if 'inference_speed' in self.results:
            avg_time = self.results['inference_speed']['average_inference_time']
            comparison['inference_time'] = {
                'actual': avg_time,
                'baseline': self.baselines['inference_time'],
                'ratio': avg_time / self.baselines['inference_time'],
                'meets_baseline': avg_time <= self.baselines['inference_time']
            }
        
        # Compare training time
        if 'training_speed' in self.results:
            epoch_time = self.results['training_speed']['average_epoch_time']
            comparison['training_time'] = {
                'actual': epoch_time,
                'baseline': self.baselines['training_time'],
                'ratio': epoch_time / self.baselines['training_time'],
                'meets_baseline': epoch_time <= self.baselines['training_time']
            }
        
        # Compare memory usage
        if 'memory_usage' in self.results:
            peak_memory_mb = self.results['memory_usage']['peak_memory_mb']
            comparison['memory_usage'] = {
                'actual': peak_memory_mb,
                'baseline': self.baselines['memory_usage'],
                'ratio': peak_memory_mb / self.baselines['memory_usage'],
                'meets_baseline': peak_memory_mb <= self.baselines['memory_usage']
            }
        
        # Compare throughput
        if 'inference_speed' in self.results:
            best_result = max(
                self.results['inference_speed']['batch_size_results'].values(),
                key=lambda x: x['throughput']
            )
            throughput = best_result['throughput']
            comparison['throughput'] = {
                'actual': throughput,
                'baseline': self.baselines['throughput'],
                'ratio': throughput / self.baselines['throughput'],
                'meets_baseline': throughput >= self.baselines['throughput']
            }
        
        return comparison
    
    def generate_performance_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report"""
        report = {
            'timestamp': str(np.datetime64('now')),
            'benchmarks': self.results,
            'baseline_comparison': self.compare_with_baseline(),
            'recommendations': []
        }
        
        # Generate recommendations
        comparison = report['baseline_comparison']
        
        if 'inference_time' in comparison and not comparison['inference_time']['meets_baseline']:
            report['recommendations'].append(
                "Inference time exceeds baseline. Consider model optimization or quantization."
            )
        
        if 'memory_usage' in comparison and not comparison['memory_usage']['meets_baseline']:
            report['recommendations'].append(
                "Memory usage exceeds baseline. Consider model pruning or smaller batch sizes."
            )
        
        if 'throughput' in comparison and not comparison['throughput']['meets_baseline']:
            report['recommendations'].append(
                "Throughput below baseline. Consider batch processing or GPU optimization."
            )
        
        return report


class TestPerformanceBenchmarking:
    """Test cases for performance benchmarking"""
    
    @pytest.fixture
    def mock_model(self):
        """Create mock model for testing"""
        model = Mock(spec=BaseModel)
        model.predict = Mock(return_value=np.random.rand(32, 2))
        model.train_model = Mock(return_value={'accuracy': 0.9, 'loss': 0.1})
        return model
    
    @pytest.fixture
    def test_data(self):
        """Create test data"""
        np.random.seed(42)
        X = np.random.randn(1000, 10)
        y = np.random.randint(0, 2, 1000)
        return X, y
    
    @pytest.fixture
    def perf_benchmark(self):
        """Create performance benchmark instance"""
        return PerformanceBenchmark()
    
    def test_inference_speed_benchmark(self, mock_model, test_data, perf_benchmark):
        """Test inference speed benchmarking"""
        X, _ = test_data
        
        results = perf_benchmark.benchmark_inference_speed(
            mock_model, X, batch_sizes=[1, 16, 32]
        )
        
        assert 'batch_size_results' in results
        assert 'optimal_batch_size' in results
        assert 'average_inference_time' in results
        
        # Check batch size results
        for batch_size in [1, 16, 32]:
            assert batch_size in results['batch_size_results']
            batch_results = results['batch_size_results'][batch_size]
            assert 'average_time' in batch_results
            assert 'throughput' in batch_results
            assert batch_results['average_time'] > 0
            assert batch_results['throughput'] > 0
    
    def test_memory_usage_benchmark(self, mock_model, test_data, perf_benchmark):
        """Test memory usage benchmarking"""
        X, _ = test_data
        
        results = perf_benchmark.benchmark_memory_usage(mock_model, X)
        
        assert 'batch_memory_usage' in results
        assert 'peak_memory_bytes' in results
        assert 'peak_memory_mb' in results
        assert results['peak_memory_bytes'] >= 0
        assert results['peak_memory_mb'] >= 0
    
    def test_concurrent_processing_benchmark(self, mock_model, test_data, perf_benchmark):
        """Test concurrent processing benchmarking"""
        X, _ = test_data
        
        results = perf_benchmark.benchmark_concurrent_processing(
            mock_model, X, n_workers=[1, 2], n_requests=10
        )
        
        assert 'worker_results' in results
        assert 'optimal_workers' in results
        assert 'scalability_factor' in results
        
        # Check worker results
        assert 1 in results['worker_results']
        assert 2 in results['worker_results']
        
        # Check scalability
        assert results['worker_results'][1]['speedup'] == 1.0
        assert results['scalability_factor'] >= 1.0
    
    def test_baseline_comparison(self, mock_model, test_data, perf_benchmark):
        """Test baseline comparison"""
        X, _ = test_data
        
        # Run benchmarks
        perf_benchmark.benchmark_inference_speed(mock_model, X, batch_sizes=[32])
        perf_benchmark.benchmark_memory_usage(mock_model, X)
        
        # Compare with baseline
        comparison = perf_benchmark.compare_with_baseline()
        
        assert 'inference_time' in comparison
        assert 'memory_usage' in comparison
        
        # Check comparison structure
        for metric in ['inference_time', 'memory_usage']:
            if metric in comparison:
                assert 'actual' in comparison[metric]
                assert 'baseline' in comparison[metric]
                assert 'ratio' in comparison[metric]
                assert 'meets_baseline' in comparison[metric]
    
    def test_performance_report_generation(self, mock_model, test_data, perf_benchmark):
        """Test performance report generation"""
        X, _ = test_data
        
        # Run benchmarks
        perf_benchmark.benchmark_inference_speed(mock_model, X, batch_sizes=[32])
        
        # Generate report
        report = perf_benchmark.generate_performance_report()
        
        assert 'timestamp' in report
        assert 'benchmarks' in report
        assert 'baseline_comparison' in report
        assert 'recommendations' in report
        assert isinstance(report['recommendations'], list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])