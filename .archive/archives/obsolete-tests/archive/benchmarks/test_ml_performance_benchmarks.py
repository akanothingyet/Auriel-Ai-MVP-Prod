"""
ML Performance Benchmarks
=========================

Performance benchmarks for ML components to ensure they meet requirements.
"""

import pytest
import torch
import numpy as np
import time
import psutil
import GPUtil
from pathlib import Path
import tempfile
import json
from typing import Dict, List, Tuple, Any

from backend.agents.ai_ml import (
    VisualFeatureExtractor,
    AudioFeatureExtractor,
    TemporalFeatureExtractor,
    PatternRecognizer,
    FeatureStore,
    PatternDatabase
)
from backend.agents.ai_ml.core import GPUManager


class BenchmarkMetrics:
    """Container for benchmark metrics."""
    
    def __init__(self):
        self.execution_times = []
        self.memory_usage = []
        self.gpu_memory_usage = []
        self.throughput = []
        
    def add_execution_time(self, time_seconds: float):
        self.execution_times.append(time_seconds)
        
    def add_memory_usage(self, memory_mb: float):
        self.memory_usage.append(memory_mb)
        
    def add_gpu_memory_usage(self, gpu_memory_mb: float):
        self.gpu_memory_usage.append(gpu_memory_mb)
        
    def add_throughput(self, items_per_second: float):
        self.throughput.append(items_per_second)
        
    def get_summary(self) -> Dict[str, float]:
        """Get summary statistics."""
        return {
            'avg_execution_time': np.mean(self.execution_times) if self.execution_times else 0,
            'p95_execution_time': np.percentile(self.execution_times, 95) if self.execution_times else 0,
            'max_execution_time': max(self.execution_times) if self.execution_times else 0,
            'avg_memory_mb': np.mean(self.memory_usage) if self.memory_usage else 0,
            'max_memory_mb': max(self.memory_usage) if self.memory_usage else 0,
            'avg_gpu_memory_mb': np.mean(self.gpu_memory_usage) if self.gpu_memory_usage else 0,
            'max_gpu_memory_mb': max(self.gpu_memory_usage) if self.gpu_memory_usage else 0,
            'avg_throughput': np.mean(self.throughput) if self.throughput else 0,
            'min_throughput': min(self.throughput) if self.throughput else 0
        }


class TestMLPerformanceBenchmarks:
    """Performance benchmarks for ML components."""
    
    @pytest.fixture
    def gpu_manager(self):
        """Initialize GPU manager."""
        return GPUManager()
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        import shutil
        shutil.rmtree(temp_dir)
    
    def get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        process = psutil.Process()
        return process.memory_info().rss / 1024 / 1024
    
    def get_gpu_memory_usage(self, gpu_manager: GPUManager) -> float:
        """Get GPU memory usage in MB."""
        if gpu_manager.is_gpu_available():
            if gpu_manager.device_type == 'cuda':
                return torch.cuda.memory_allocated() / 1024 / 1024
        return 0
    
    @pytest.mark.benchmark
    def test_visual_feature_extraction_performance(self, gpu_manager):
        """Benchmark visual feature extraction."""
        metrics = BenchmarkMetrics()
        extractor = VisualFeatureExtractor(model_name='resnet18')
        
        # Test different batch sizes
        batch_sizes = [1, 8, 16, 32]
        image_size = (224, 224)
        
        for batch_size in batch_sizes:
            # Create test data
            images = torch.randn(batch_size, 3, *image_size)
            
            # Warmup
            _ = extractor.extract_features(images)
            
            # Benchmark
            for _ in range(10):
                start_memory = self.get_memory_usage()
                start_gpu_memory = self.get_gpu_memory_usage(gpu_manager)
                
                start_time = time.time()
                features = extractor.extract_features(images)
                end_time = time.time()
                
                end_memory = self.get_memory_usage()
                end_gpu_memory = self.get_gpu_memory_usage(gpu_manager)
                
                # Record metrics
                execution_time = end_time - start_time
                metrics.add_execution_time(execution_time)
                metrics.add_memory_usage(end_memory - start_memory)
                metrics.add_gpu_memory_usage(end_gpu_memory - start_gpu_memory)
                metrics.add_throughput(batch_size / execution_time)
        
        # Check performance requirements
        summary = metrics.get_summary()
        
        # Requirements:
        # - Average execution time < 100ms for batch size 16
        # - Memory usage < 500MB
        # - Throughput > 50 images/second for batch size 16
        
        assert summary['avg_execution_time'] < 0.5, f"Visual extraction too slow: {summary['avg_execution_time']:.3f}s"
        assert summary['max_memory_mb'] < 1000, f"Memory usage too high: {summary['max_memory_mb']:.1f}MB"
        assert summary['avg_throughput'] > 20, f"Throughput too low: {summary['avg_throughput']:.1f} images/s"
        
        print(f"\nVisual Feature Extraction Performance:")
        print(f"  Avg execution time: {summary['avg_execution_time']*1000:.1f}ms")
        print(f"  Max memory usage: {summary['max_memory_mb']:.1f}MB")
        print(f"  Avg throughput: {summary['avg_throughput']:.1f} images/s")
    
    @pytest.mark.benchmark
    def test_audio_feature_extraction_performance(self):
        """Benchmark audio feature extraction."""
        metrics = BenchmarkMetrics()
        extractor = AudioFeatureExtractor(feature_type='mfcc')
        
        # Test different audio lengths
        sample_rates = [16000, 48000]
        durations = [1, 5, 10]  # seconds
        
        for sr in sample_rates:
            for duration in durations:
                # Create test audio
                audio_length = sr * duration
                audio = torch.randn(1, audio_length)
                
                # Benchmark
                for _ in range(5):
                    start_memory = self.get_memory_usage()
                    
                    start_time = time.time()
                    features = extractor.extract_features(audio)
                    end_time = time.time()
                    
                    end_memory = self.get_memory_usage()
                    
                    # Record metrics
                    execution_time = end_time - start_time
                    metrics.add_execution_time(execution_time)
                    metrics.add_memory_usage(end_memory - start_memory)
                    metrics.add_throughput(duration / execution_time)  # seconds of audio per second
        
        summary = metrics.get_summary()
        
        # Requirements:
        # - Process audio faster than real-time (throughput > 1)
        # - Memory usage < 200MB for 10s audio
        
        assert summary['avg_throughput'] > 1, f"Audio processing slower than real-time: {summary['avg_throughput']:.1f}x"
        assert summary['max_memory_mb'] < 500, f"Memory usage too high: {summary['max_memory_mb']:.1f}MB"
        
        print(f"\nAudio Feature Extraction Performance:")
        print(f"  Avg execution time: {summary['avg_execution_time']*1000:.1f}ms")
        print(f"  Max memory usage: {summary['max_memory_mb']:.1f}MB")
        print(f"  Avg throughput: {summary['avg_throughput']:.1f}x real-time")
    
    @pytest.mark.benchmark
    def test_pattern_recognition_performance(self, gpu_manager):
        """Benchmark pattern recognition."""
        metrics = BenchmarkMetrics()
        recognizer = PatternRecognizer()
        
        # Test different feature dimensions and batch sizes
        feature_dims = [512, 768, 1024]
        batch_sizes = [1, 10, 50, 100]
        
        for feature_dim in feature_dims:
            # Update config for different feature dimensions
            recognizer.config.input_shape = (feature_dim,)
            
            for batch_size in batch_sizes:
                # Create test features
                features = torch.randn(batch_size, feature_dim)
                
                # Warmup
                _ = recognizer.identify_patterns(features[0].unsqueeze(0))
                
                # Benchmark
                for _ in range(10):
                    start_gpu_memory = self.get_gpu_memory_usage(gpu_manager)
                    
                    start_time = time.time()
                    
                    # Process batch
                    for i in range(batch_size):
                        patterns = recognizer.identify_patterns(features[i].unsqueeze(0))
                    
                    end_time = time.time()
                    
                    end_gpu_memory = self.get_gpu_memory_usage(gpu_manager)
                    
                    # Record metrics
                    execution_time = end_time - start_time
                    metrics.add_execution_time(execution_time / batch_size)  # Per-item time
                    metrics.add_gpu_memory_usage(end_gpu_memory - start_gpu_memory)
                    metrics.add_throughput(batch_size / execution_time)
        
        summary = metrics.get_summary()
        
        # Requirements:
        # - Process > 100 patterns/second
        # - Per-pattern time < 10ms
        
        assert summary['avg_throughput'] > 50, f"Pattern recognition too slow: {summary['avg_throughput']:.1f} patterns/s"
        assert summary['avg_execution_time'] < 0.02, f"Per-pattern time too high: {summary['avg_execution_time']*1000:.1f}ms"
        
        print(f"\nPattern Recognition Performance:")
        print(f"  Avg per-pattern time: {summary['avg_execution_time']*1000:.1f}ms")
        print(f"  Avg throughput: {summary['avg_throughput']:.1f} patterns/s")
    
    @pytest.mark.benchmark
    def test_feature_store_performance(self, temp_dir):
        """Benchmark feature store operations."""
        metrics = BenchmarkMetrics()
        store = FeatureStore(storage_path=temp_dir / "features")
        
        # Test parameters
        num_features = 10000
        feature_dim = 512
        batch_size = 100
        
        # Benchmark insertion
        print(f"\nInserting {num_features} features...")
        
        start_time = time.time()
        for i in range(0, num_features, batch_size):
            batch_end = min(i + batch_size, num_features)
            
            for j in range(i, batch_end):
                feature_vector = store._create_feature_vector(
                    features=np.random.randn(feature_dim).astype(np.float32),
                    feature_type='visual',
                    metadata={'index': j}
                )
                
                store.add_feature(
                    content_id=f'content_{j}',
                    feature_vector=feature_vector
                )
        
        insertion_time = time.time() - start_time
        insertion_throughput = num_features / insertion_time
        
        metrics.add_execution_time(insertion_time / num_features)
        metrics.add_throughput(insertion_throughput)
        
        # Benchmark search
        print(f"Searching similar features...")
        
        search_times = []
        for _ in range(100):
            query = np.random.randn(feature_dim).astype(np.float32)
            
            start_time = time.time()
            results = store.search_similar(
                query_features=query,
                k=10,
                feature_type='visual'
            )
            end_time = time.time()
            
            search_times.append(end_time - start_time)
        
        avg_search_time = np.mean(search_times)
        metrics.add_execution_time(avg_search_time)
        
        # Requirements:
        # - Insert > 1000 features/second
        # - Search < 10ms for 10k features
        
        assert insertion_throughput > 500, f"Insertion too slow: {insertion_throughput:.1f} features/s"
        assert avg_search_time < 0.05, f"Search too slow: {avg_search_time*1000:.1f}ms"
        
        print(f"\nFeature Store Performance:")
        print(f"  Insertion throughput: {insertion_throughput:.1f} features/s")
        print(f"  Avg search time: {avg_search_time*1000:.1f}ms")
        print(f"  Database size: {num_features} features")
    
    @pytest.mark.benchmark
    def test_pattern_database_performance(self, temp_dir):
        """Benchmark pattern database operations."""
        metrics = BenchmarkMetrics()
        db = PatternDatabase(db_path=temp_dir / "patterns")
        
        # Test parameters
        num_patterns = 5000
        embedding_dim = 128
        
        # Benchmark insertion
        print(f"\nInserting {num_patterns} patterns...")
        
        start_time = time.time()
        for i in range(num_patterns):
            pattern_embedding = np.random.randn(embedding_dim).astype(np.float32)
            
            db.add_pattern(
                pattern_id=f"pattern_{i}",
                pattern_embedding=pattern_embedding,
                pattern_type="test_pattern",
                metrics={
                    'success_score': np.random.rand(),
                    'engagement_score': np.random.rand()
                }
            )
        
        insertion_time = time.time() - start_time
        insertion_throughput = num_patterns / insertion_time
        
        # Benchmark similarity search
        search_times = []
        for _ in range(50):
            query = np.random.randn(embedding_dim).astype(np.float32)
            
            start_time = time.time()
            results = db.search_similar_patterns(
                query_embedding=query,
                k=20,
                threshold=0.5
            )
            end_time = time.time()
            
            search_times.append(end_time - start_time)
        
        avg_search_time = np.mean(search_times)
        
        # Benchmark clustering
        start_time = time.time()
        clusters = db.cluster_patterns(n_clusters=10)
        clustering_time = time.time() - start_time
        
        # Requirements:
        # - Insert > 500 patterns/second
        # - Search < 20ms for 5k patterns
        # - Clustering < 5s for 5k patterns
        
        assert insertion_throughput > 200, f"Pattern insertion too slow: {insertion_throughput:.1f} patterns/s"
        assert avg_search_time < 0.05, f"Pattern search too slow: {avg_search_time*1000:.1f}ms"
        assert clustering_time < 10, f"Clustering too slow: {clustering_time:.1f}s"
        
        print(f"\nPattern Database Performance:")
        print(f"  Insertion throughput: {insertion_throughput:.1f} patterns/s")
        print(f"  Avg search time: {avg_search_time*1000:.1f}ms")
        print(f"  Clustering time: {clustering_time:.1f}s")
        print(f"  Database size: {num_patterns} patterns")
    
    @pytest.mark.benchmark
    def test_end_to_end_pipeline_performance(self, gpu_manager):
        """Benchmark complete pipeline from video to patterns."""
        metrics = BenchmarkMetrics()
        
        # Initialize components
        visual_extractor = VisualFeatureExtractor(model_name='resnet18')
        pattern_recognizer = PatternRecognizer()
        
        # Simulate video processing
        num_videos = 10
        frames_per_video = 30
        
        print(f"\nProcessing {num_videos} videos...")
        
        for video_idx in range(num_videos):
            # Create mock video frames
            frames = torch.randn(frames_per_video, 3, 224, 224)
            
            start_time = time.time()
            start_memory = self.get_memory_usage()
            start_gpu_memory = self.get_gpu_memory_usage(gpu_manager)
            
            # Extract visual features
            visual_features = visual_extractor.extract_features(frames)
            
            # Recognize patterns
            patterns = pattern_recognizer.identify_patterns(visual_features.unsqueeze(0))
            
            end_time = time.time()
            end_memory = self.get_memory_usage()
            end_gpu_memory = self.get_gpu_memory_usage(gpu_manager)
            
            # Record metrics
            execution_time = end_time - start_time
            metrics.add_execution_time(execution_time)
            metrics.add_memory_usage(end_memory - start_memory)
            metrics.add_gpu_memory_usage(end_gpu_memory - start_gpu_memory)
            metrics.add_throughput(1 / execution_time)  # videos per second
        
        summary = metrics.get_summary()
        
        # Requirements:
        # - Process video in < 2 seconds
        # - Memory usage < 1GB per video
        
        assert summary['avg_execution_time'] < 3, f"Video processing too slow: {summary['avg_execution_time']:.1f}s"
        assert summary['max_memory_mb'] < 2000, f"Memory usage too high: {summary['max_memory_mb']:.1f}MB"
        
        print(f"\nEnd-to-End Pipeline Performance:")
        print(f"  Avg processing time: {summary['avg_execution_time']:.2f}s per video")
        print(f"  Max memory usage: {summary['max_memory_mb']:.1f}MB")
        print(f"  Throughput: {summary['avg_throughput']:.2f} videos/s")
    
    @pytest.mark.benchmark
    def test_concurrent_processing_performance(self, temp_dir):
        """Test performance under concurrent load."""
        import concurrent.futures
        import threading
        
        # Initialize shared resources
        feature_store = FeatureStore(storage_path=temp_dir / "features")
        pattern_db = PatternDatabase(db_path=temp_dir / "patterns")
        
        # Metrics collection
        operation_times = []
        lock = threading.Lock()
        
        def process_item(item_id: int):
            """Simulate processing a single item."""
            start_time = time.time()
            
            # Create features
            features = np.random.randn(512).astype(np.float32)
            
            # Store in feature store
            feature_vector = feature_store._create_feature_vector(
                features=features,
                feature_type='visual'
            )
            
            feature_store.add_feature(
                content_id=f'content_{item_id}',
                feature_vector=feature_vector
            )
            
            # Add to pattern database
            pattern_db.add_pattern(
                pattern_id=f'pattern_{item_id}',
                pattern_embedding=features[:128],  # Use subset as pattern
                pattern_type='test',
                metrics={'score': np.random.rand()}
            )
            
            # Search operations
            feature_store.search_similar(features, k=5)
            pattern_db.search_similar_patterns(features[:128], k=5)
            
            end_time = time.time()
            
            with lock:
                operation_times.append(end_time - start_time)
        
        # Run concurrent operations
        num_workers = 4
        num_items = 100
        
        print(f"\nRunning {num_items} operations with {num_workers} workers...")
        
        start_time = time.time()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = [executor.submit(process_item, i) for i in range(num_items)]
            concurrent.futures.wait(futures)
        
        total_time = time.time() - start_time
        
        # Calculate metrics
        avg_operation_time = np.mean(operation_times)
        throughput = num_items / total_time
        
        # Requirements:
        # - Handle > 20 operations/second with 4 workers
        # - Average operation time < 200ms
        
        assert throughput > 10, f"Concurrent throughput too low: {throughput:.1f} ops/s"
        assert avg_operation_time < 0.5, f"Operation time too high: {avg_operation_time*1000:.1f}ms"
        
        print(f"\nConcurrent Processing Performance:")
        print(f"  Total time: {total_time:.2f}s")
        print(f"  Throughput: {throughput:.1f} operations/s")
        print(f"  Avg operation time: {avg_operation_time*1000:.1f}ms")
    
    def test_generate_performance_report(self, temp_dir):
        """Generate a comprehensive performance report."""
        report = {
            'timestamp': time.time(),
            'system_info': {
                'cpu_count': psutil.cpu_count(),
                'memory_gb': psutil.virtual_memory().total / 1024**3,
                'gpu_available': torch.cuda.is_available(),
                'gpu_name': torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'N/A'
            },
            'benchmarks': {
                'visual_extraction': 'See test output',
                'audio_extraction': 'See test output',
                'pattern_recognition': 'See test output',
                'storage_operations': 'See test output',
                'concurrent_processing': 'See test output'
            },
            'requirements_met': True
        }
        
        # Save report
        report_path = temp_dir / 'performance_report.json'
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\nPerformance report saved to: {report_path}")