"""
Resource Monitoring Tests
=========================

Tests for memory and GPU usage monitoring in ML components.
"""

import pytest
import torch
import numpy as np
import psutil
import GPUtil
import time
import gc
from pathlib import Path
import tempfile
import shutil
from typing import Dict, List, Optional
import json

from backend.agents.ai_ml import (
    VisualFeatureExtractor,
    AudioFeatureExtractor,
    PatternRecognizer,
    ContinuousLearner,
    FeatureStore
)
from backend.agents.ai_ml.core import GPUManager
from backend.agents.ai_ml.learning import PerformanceMonitor


class ResourceMonitor:
    """Helper class for monitoring system resources."""
    
    def __init__(self):
        self.gpu_manager = GPUManager()
        self.process = psutil.Process()
        self.measurements = []
        
    def get_memory_info(self) -> Dict[str, float]:
        """Get current memory usage information."""
        mem_info = self.process.memory_info()
        
        return {
            'rss_mb': mem_info.rss / 1024 / 1024,
            'vms_mb': mem_info.vms / 1024 / 1024,
            'percent': self.process.memory_percent(),
            'available_mb': psutil.virtual_memory().available / 1024 / 1024
        }
    
    def get_gpu_info(self) -> Optional[Dict[str, float]]:
        """Get GPU memory usage information."""
        if not self.gpu_manager.is_gpu_available():
            return None
            
        gpu_info = {}
        
        if self.gpu_manager.device_type == 'cuda':
            gpu_info['allocated_mb'] = torch.cuda.memory_allocated() / 1024 / 1024
            gpu_info['reserved_mb'] = torch.cuda.memory_reserved() / 1024 / 1024
            gpu_info['max_allocated_mb'] = torch.cuda.max_memory_allocated() / 1024 / 1024
            
            # Get GPU utilization if available
            try:
                gpus = GPUtil.getGPUs()
                if gpus:
                    gpu = gpus[0]
                    gpu_info['gpu_util_percent'] = gpu.load * 100
                    gpu_info['gpu_memory_percent'] = gpu.memoryUtil * 100
                    gpu_info['gpu_temp_c'] = gpu.temperature
            except:
                pass
                
        return gpu_info
    
    def measure_operation(self, operation_name: str, operation_func, *args, **kwargs):
        """Measure resource usage during an operation."""
        # Force garbage collection
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            
        # Get baseline measurements
        start_mem = self.get_memory_info()
        start_gpu = self.get_gpu_info()
        start_time = time.time()
        
        # Run operation
        result = operation_func(*args, **kwargs)
        
        # Get final measurements
        end_time = time.time()
        end_mem = self.get_memory_info()
        end_gpu = self.get_gpu_info()
        
        # Calculate deltas
        measurement = {
            'operation': operation_name,
            'duration_ms': (end_time - start_time) * 1000,
            'memory_delta_mb': end_mem['rss_mb'] - start_mem['rss_mb'],
            'peak_memory_mb': end_mem['rss_mb']
        }
        
        if start_gpu and end_gpu:
            measurement['gpu_memory_delta_mb'] = end_gpu['allocated_mb'] - start_gpu['allocated_mb']
            measurement['gpu_peak_memory_mb'] = end_gpu['max_allocated_mb']
            measurement['gpu_util_percent'] = end_gpu.get('gpu_util_percent', 0)
        
        self.measurements.append(measurement)
        
        return result, measurement
    
    def get_summary(self) -> Dict[str, float]:
        """Get summary of all measurements."""
        if not self.measurements:
            return {}
            
        return {
            'total_operations': len(self.measurements),
            'avg_duration_ms': np.mean([m['duration_ms'] for m in self.measurements]),
            'max_memory_delta_mb': max(m['memory_delta_mb'] for m in self.measurements),
            'avg_memory_delta_mb': np.mean([m['memory_delta_mb'] for m in self.measurements]),
            'max_gpu_memory_mb': max(m.get('gpu_peak_memory_mb', 0) for m in self.measurements),
            'measurements': self.measurements
        }


class TestResourceMonitoring:
    """Tests for resource monitoring in ML components."""
    
    @pytest.fixture
    def resource_monitor(self):
        """Create resource monitor."""
        return ResourceMonitor()
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    def test_memory_usage_visual_extractor(self, resource_monitor):
        """Test memory usage of visual feature extractor."""
        extractor = VisualFeatureExtractor(model_name='resnet18')
        
        # Test with different batch sizes
        batch_sizes = [1, 8, 16, 32]
        
        for batch_size in batch_sizes:
            # Create test images
            images = torch.randn(batch_size, 3, 224, 224)
            
            # Measure extraction
            _, measurement = resource_monitor.measure_operation(
                f"visual_extraction_batch_{batch_size}",
                extractor.extract_features,
                images
            )
            
            print(f"\nVisual Extraction (batch={batch_size}):")
            print(f"  Memory delta: {measurement['memory_delta_mb']:.1f} MB")
            print(f"  Duration: {measurement['duration_ms']:.1f} ms")
            
            if 'gpu_memory_delta_mb' in measurement:
                print(f"  GPU memory delta: {measurement['gpu_memory_delta_mb']:.1f} MB")
        
        # Check memory requirements
        summary = resource_monitor.get_summary()
        assert summary['max_memory_delta_mb'] < 500, f"Memory usage too high: {summary['max_memory_delta_mb']:.1f} MB"
    
    def test_memory_leak_detection(self, resource_monitor):
        """Test for memory leaks in repeated operations."""
        extractor = VisualFeatureExtractor(model_name='resnet18')
        
        # Get baseline memory
        baseline_mem = resource_monitor.get_memory_info()
        
        # Run multiple iterations
        num_iterations = 50
        batch_size = 8
        
        memory_usage = []
        
        for i in range(num_iterations):
            images = torch.randn(batch_size, 3, 224, 224)
            
            # Extract features
            features = extractor.extract_features(images)
            
            # Force cleanup
            del features
            if i % 10 == 0:
                gc.collect()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            
            # Record memory
            current_mem = resource_monitor.get_memory_info()
            memory_usage.append(current_mem['rss_mb'])
        
        # Check for memory leak
        # Memory should stabilize, not continuously increase
        first_quarter = np.mean(memory_usage[:num_iterations//4])
        last_quarter = np.mean(memory_usage[-num_iterations//4:])
        
        memory_increase = last_quarter - first_quarter
        
        print(f"\nMemory Leak Test:")
        print(f"  Initial memory: {first_quarter:.1f} MB")
        print(f"  Final memory: {last_quarter:.1f} MB")
        print(f"  Memory increase: {memory_increase:.1f} MB")
        
        # Allow small increase due to caching, but not continuous growth
        assert memory_increase < 100, f"Potential memory leak detected: {memory_increase:.1f} MB increase"
    
    def test_gpu_memory_management(self, resource_monitor):
        """Test GPU memory management."""
        if not resource_monitor.gpu_manager.is_gpu_available():
            pytest.skip("GPU not available")
        
        model = PatternRecognizer()
        
        # Test with increasing batch sizes
        batch_sizes = [1, 10, 50, 100]
        gpu_measurements = []
        
        for batch_size in batch_sizes:
            # Clear GPU memory
            torch.cuda.empty_cache()
            
            # Create test data
            features = torch.randn(batch_size, 768)
            
            # Measure GPU usage
            _, measurement = resource_monitor.measure_operation(
                f"pattern_recognition_batch_{batch_size}",
                lambda: model(features)
            )
            
            if 'gpu_memory_delta_mb' in measurement:
                gpu_measurements.append({
                    'batch_size': batch_size,
                    'gpu_memory_mb': measurement['gpu_peak_memory_mb']
                })
        
        if gpu_measurements:
            print(f"\nGPU Memory Usage:")
            for m in gpu_measurements:
                print(f"  Batch {m['batch_size']}: {m['gpu_memory_mb']:.1f} MB")
            
            # Check that memory scales reasonably with batch size
            # Should not exceed 2GB for reasonable batch sizes
            max_gpu_memory = max(m['gpu_memory_mb'] for m in gpu_measurements)
            assert max_gpu_memory < 2048, f"GPU memory usage too high: {max_gpu_memory:.1f} MB"
    
    def test_feature_store_memory_usage(self, resource_monitor, temp_dir):
        """Test memory usage of feature store."""
        store = FeatureStore(storage_path=temp_dir / "features")
        
        # Test adding many features
        num_features = 1000
        feature_dim = 512
        
        # Measure batch insertion
        def add_features():
            for i in range(num_features):
                feature_vector = store._create_feature_vector(
                    features=np.random.randn(feature_dim).astype(np.float32),
                    feature_type='test'
                )
                store.add_feature(f'content_{i}', feature_vector)
        
        _, measurement = resource_monitor.measure_operation(
            "feature_store_insertion",
            add_features
        )
        
        print(f"\nFeature Store Memory Usage ({num_features} features):")
        print(f"  Memory delta: {measurement['memory_delta_mb']:.1f} MB")
        print(f"  Duration: {measurement['duration_ms']:.1f} ms")
        print(f"  Features/second: {num_features / (measurement['duration_ms'] / 1000):.1f}")
        
        # Memory should be reasonable for 1000 features
        assert measurement['memory_delta_mb'] < 200, f"Feature store memory usage too high: {measurement['memory_delta_mb']:.1f} MB"
    
    def test_continuous_learner_resource_usage(self, resource_monitor, temp_dir):
        """Test resource usage of continuous learning system."""
        learner = ContinuousLearner(config_path=temp_dir / "config.json")
        
        # Register a model
        model = PatternRecognizer()
        learner.register_model('test_model', model)
        
        # Add training data
        num_samples = 100
        
        def add_training_data():
            for i in range(num_samples):
                learner.add_training_data('features', {
                    'content_id': f'content_{i}',
                    'features': np.random.randn(768).astype(np.float32)
                })
        
        _, measurement = resource_monitor.measure_operation(
            "continuous_learner_data_addition",
            add_training_data
        )
        
        print(f"\nContinuous Learner Resource Usage:")
        print(f"  Memory delta: {measurement['memory_delta_mb']:.1f} MB")
        print(f"  Duration: {measurement['duration_ms']:.1f} ms")
        
        # Start and stop learner
        learner.start()
        time.sleep(1)  # Let it run briefly
        learner.stop()
        
        # Check resource usage is reasonable
        assert measurement['memory_delta_mb'] < 100, f"Continuous learner memory usage too high"
    
    def test_performance_monitor_integration(self, resource_monitor):
        """Test performance monitor resource tracking."""
        monitor = PerformanceMonitor()
        
        # Register model and record metrics
        model_name = "test_model"
        monitor.register_model(model_name)
        
        # Simulate high-frequency monitoring
        num_records = 1000
        
        def record_metrics():
            for i in range(num_records):
                monitor.record_prediction(
                    model_name=model_name,
                    prediction=np.random.rand(),
                    actual=np.random.rand() if i % 10 == 0 else None,
                    latency_ms=np.random.uniform(10, 100)
                )
                
                if i % 100 == 0:
                    monitor.record_resource_usage(
                        model_name=model_name,
                        cpu_percent=psutil.cpu_percent(),
                        memory_mb=resource_monitor.get_memory_info()['rss_mb'],
                        gpu_percent=50.0 if resource_monitor.gpu_manager.is_gpu_available() else None
                    )
        
        _, measurement = resource_monitor.measure_operation(
            "performance_monitoring",
            record_metrics
        )
        
        print(f"\nPerformance Monitor Resource Usage ({num_records} records):")
        print(f"  Memory delta: {measurement['memory_delta_mb']:.1f} MB")
        print(f"  Duration: {measurement['duration_ms']:.1f} ms")
        print(f"  Records/second: {num_records / (measurement['duration_ms'] / 1000):.1f}")
        
        # Get performance report
        report = monitor.get_performance_report(model_name, days=1)
        assert report is not None
        
        # Stop monitor
        monitor.stop()
    
    def test_resource_cleanup(self, resource_monitor):
        """Test proper resource cleanup."""
        # Get baseline
        baseline_mem = resource_monitor.get_memory_info()
        baseline_gpu = resource_monitor.get_gpu_info()
        
        # Create and destroy multiple models
        for i in range(5):
            # Create models
            visual = VisualFeatureExtractor()
            audio = AudioFeatureExtractor()
            pattern = PatternRecognizer()
            
            # Use them
            visual.extract_features(torch.randn(1, 3, 224, 224))
            audio.extract_features(torch.randn(1, 16000))
            pattern(torch.randn(1, 768))
            
            # Delete references
            del visual, audio, pattern
            
            # Force cleanup
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        
        # Check memory returned close to baseline
        time.sleep(1)  # Allow cleanup to complete
        
        final_mem = resource_monitor.get_memory_info()
        final_gpu = resource_monitor.get_gpu_info()
        
        memory_leak = final_mem['rss_mb'] - baseline_mem['rss_mb']
        
        print(f"\nResource Cleanup Test:")
        print(f"  Baseline memory: {baseline_mem['rss_mb']:.1f} MB")
        print(f"  Final memory: {final_mem['rss_mb']:.1f} MB")
        print(f"  Memory difference: {memory_leak:.1f} MB")
        
        if baseline_gpu and final_gpu:
            gpu_leak = final_gpu['allocated_mb'] - baseline_gpu.get('allocated_mb', 0)
            print(f"  GPU memory difference: {gpu_leak:.1f} MB")
            assert gpu_leak < 50, f"GPU memory not properly cleaned up: {gpu_leak:.1f} MB"
        
        # Allow some memory overhead but not significant leaks
        assert memory_leak < 200, f"Memory not properly cleaned up: {memory_leak:.1f} MB"
    
    def test_generate_resource_report(self, resource_monitor, temp_dir):
        """Generate comprehensive resource usage report."""
        # Run some operations to get measurements
        extractor = VisualFeatureExtractor()
        
        for i in range(3):
            images = torch.randn(8, 3, 224, 224)
            resource_monitor.measure_operation(
                f"test_operation_{i}",
                extractor.extract_features,
                images
            )
        
        # Generate report
        summary = resource_monitor.get_summary()
        
        report = {
            'timestamp': time.time(),
            'system_info': {
                'total_memory_gb': psutil.virtual_memory().total / 1024**3,
                'available_memory_gb': psutil.virtual_memory().available / 1024**3,
                'cpu_count': psutil.cpu_count(),
                'gpu_available': resource_monitor.gpu_manager.is_gpu_available(),
                'gpu_device': str(resource_monitor.gpu_manager.device)
            },
            'resource_summary': summary,
            'recommendations': []
        }
        
        # Add recommendations based on usage
        if summary.get('max_memory_delta_mb', 0) > 1000:
            report['recommendations'].append("Consider optimizing memory usage for large batches")
        
        if summary.get('max_gpu_memory_mb', 0) > 4096:
            report['recommendations'].append("GPU memory usage high - consider model optimization")
        
        # Save report
        report_path = temp_dir / 'resource_usage_report.json'
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\nResource usage report saved to: {report_path}")
        print(f"Summary: {summary['total_operations']} operations measured")
        print(f"Max memory usage: {summary.get('max_memory_delta_mb', 0):.1f} MB")