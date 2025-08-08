#!/usr/bin/env python3
"""
GPU Acceleration Test Script for Auriel AI
==========================================

Tests GPU acceleration for NVIDIA RTX 3070 and PyTorch/TensorFlow integration.
"""

import os
import sys
import time
import json
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_gpu_configuration():
    """Test GPU configuration and performance."""
    results = {
        'gpu_detection': {},
        'pytorch_test': {},
        'tensorflow_test': {},
        'performance_benchmark': {},
        'recommendations': []
    }
    
    print("=" * 60)
    print("Auriel AI - GPU Acceleration Test")
    print("=" * 60)
    
    # Test 1: GPU Detection
    print("\n1. Testing GPU Detection...")
    try:
        import subprocess
        result = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', 
                               '--format=csv,noheader,nounits'], 
                              capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            gpu_data = result.stdout.strip().split(',')
            gpu_name = gpu_data[0].strip()
            memory_mb = int(gpu_data[1].strip())
            driver_version = gpu_data[2].strip()
            
            results['gpu_detection'] = {
                'status': 'success',
                'gpu_name': gpu_name,
                'memory_gb': round(memory_mb / 1024, 1),
                'driver_version': driver_version
            }
            print(f"   GPU Found: {gpu_name}")
            print(f"   Memory: {memory_mb // 1024}GB")
            print(f"   Driver: {driver_version}")
        else:
            results['gpu_detection'] = {'status': 'failed', 'error': 'nvidia-smi failed'}
            print("   No NVIDIA GPU detected")
    except Exception as e:
        results['gpu_detection'] = {'status': 'error', 'error': str(e)}
        print(f"   GPU detection error: {e}")
    
    # Test 2: PyTorch GPU
    print("\n2. Testing PyTorch GPU Support...")
    try:
        import torch
        
        cuda_available = torch.cuda.is_available()
        device_count = torch.cuda.device_count() if cuda_available else 0
        current_device = torch.cuda.current_device() if cuda_available else -1
        
        results['pytorch_test'] = {
            'torch_version': torch.__version__,
            'cuda_available': cuda_available,
            'device_count': device_count,
            'current_device': current_device
        }
        
        print(f"   PyTorch Version: {torch.__version__}")
        print(f"   CUDA Available: {cuda_available}")
        
        if cuda_available:
            device_name = torch.cuda.get_device_name(0)
            print(f"   GPU Device: {device_name}")
            
            # Test GPU functionality
            try:
                test_tensor = torch.randn(1000, 1000, device='cuda')
                start_time = time.time()
                result_tensor = torch.mm(test_tensor, test_tensor.T)
                gpu_time = time.time() - start_time
                
                results['pytorch_test']['functional'] = True
                results['pytorch_test']['test_time'] = gpu_time
                print(f"   GPU Test: PASSED ({gpu_time:.3f}s)")
                
                # Memory info
                memory_allocated = torch.cuda.memory_allocated() / 1024**2
                print(f"   GPU Memory Used: {memory_allocated:.1f}MB")
                
                # Cleanup
                del test_tensor, result_tensor
                torch.cuda.empty_cache()
                
            except Exception as e:
                results['pytorch_test']['functional'] = False
                results['pytorch_test']['error'] = str(e)
                print(f"   GPU Test: FAILED - {e}")
        else:
            print("   CUDA not available")
            
    except ImportError:
        results['pytorch_test'] = {'status': 'not_installed'}
        print("   PyTorch not installed")
    except Exception as e:
        results['pytorch_test'] = {'status': 'error', 'error': str(e)}
        print(f"   PyTorch error: {e}")
    
    # Test 3: TensorFlow GPU
    print("\n3. Testing TensorFlow GPU Support...")
    try:
        # Set environment for TensorFlow GPU
        os.environ['TF_GPU_ALLOCATOR'] = 'cuda_malloc_async'
        
        import tensorflow as tf
        
        gpus = tf.config.list_physical_devices('GPU')
        gpu_available = len(gpus) > 0
        
        results['tensorflow_test'] = {
            'tf_version': tf.__version__,
            'gpu_available': gpu_available,
            'gpu_count': len(gpus)
        }
        
        print(f"   TensorFlow Version: {tf.__version__}")
        print(f"   GPU Available: {gpu_available}")
        
        if gpu_available:
            # Configure memory growth
            try:
                for gpu in gpus:
                    tf.config.experimental.set_memory_growth(gpu, True)
                print("   Memory growth enabled")
            except RuntimeError as e:
                print(f"   Memory growth setup failed: {e}")
            
            # Test GPU functionality
            try:
                with tf.device('/GPU:0'):
                    test_tensor = tf.random.normal([1000, 1000])
                    start_time = time.time()
                    result_tensor = tf.matmul(test_tensor, test_tensor)
                    gpu_time = time.time() - start_time
                
                results['tensorflow_test']['functional'] = True
                results['tensorflow_test']['test_time'] = gpu_time
                print(f"   GPU Test: PASSED ({gpu_time:.3f}s)")
                
            except Exception as e:
                results['tensorflow_test']['functional'] = False
                results['tensorflow_test']['error'] = str(e)
                print(f"   GPU Test: FAILED - {e}")
        else:
            print("   No GPU devices found")
            
    except ImportError:
        results['tensorflow_test'] = {'status': 'not_installed'}
        print("   TensorFlow not installed")
    except Exception as e:
        results['tensorflow_test'] = {'status': 'error', 'error': str(e)}
        print(f"   TensorFlow error: {e}")
    
    # Test 4: Performance Benchmark
    print("\n4. Running Performance Benchmark...")
    try:
        import torch
        
        if torch.cuda.is_available():
            # GPU benchmark
            device = 'cuda'
            size = 2048
            
            a = torch.randn(size, size, device=device, dtype=torch.float16)
            b = torch.randn(size, size, device=device, dtype=torch.float16)
            
            # Warmup
            for _ in range(5):
                _ = torch.mm(a, b)
            torch.cuda.synchronize()
            
            # Benchmark
            start_time = time.time()
            for _ in range(20):
                result = torch.mm(a, b)
            torch.cuda.synchronize()
            
            gpu_time = (time.time() - start_time) / 20
            flops = 2 * size**3
            gpu_gflops = (flops / gpu_time) / 1e9
            
            # CPU baseline
            a_cpu = torch.randn(size, size, device='cpu', dtype=torch.float32)
            b_cpu = torch.randn(size, size, device='cpu', dtype=torch.float32)
            
            start_time = time.time()
            for _ in range(5):  # Fewer iterations for CPU
                result_cpu = torch.mm(a_cpu, b_cpu)
            cpu_time = (time.time() - start_time) / 5
            cpu_gflops = (flops / cpu_time) / 1e9
            
            speedup = cpu_time / gpu_time
            
            results['performance_benchmark'] = {
                'gpu_gflops': gpu_gflops,
                'cpu_gflops': cpu_gflops,
                'speedup': speedup,
                'gpu_time': gpu_time,
                'cpu_time': cpu_time
            }
            
            print(f"   GPU Performance: {gpu_gflops:.1f} GFLOPS")
            print(f"   CPU Performance: {cpu_gflops:.1f} GFLOPS")
            print(f"   GPU Speedup: {speedup:.1f}x")
            
            # Cleanup
            del a, b, result, a_cpu, b_cpu, result_cpu
            torch.cuda.empty_cache()
            
        else:
            print("   GPU not available for benchmarking")
            results['performance_benchmark'] = {'status': 'gpu_not_available'}
            
    except Exception as e:
        results['performance_benchmark'] = {'status': 'error', 'error': str(e)}
        print(f"   Benchmark error: {e}")
    
    # Generate recommendations
    print("\n5. Generating Recommendations...")
    recommendations = []
    
    if results['gpu_detection'].get('status') == 'success':
        gpu_name = results['gpu_detection']['gpu_name']
        memory_gb = results['gpu_detection']['memory_gb']
        
        if 'RTX 3070' in gpu_name:
            recommendations.append(f"RTX 3070 detected with {memory_gb}GB VRAM - excellent for AI workloads")
            recommendations.append("Use mixed precision (float16) for optimal VRAM usage")
            recommendations.append("Set batch size to 16-32 for best performance")
        
        if results['pytorch_test'].get('functional'):
            gflops = results['performance_benchmark'].get('gpu_gflops', 0)
            if gflops > 15:
                recommendations.append(f"Excellent GPU performance: {gflops:.1f} GFLOPS")
            elif gflops > 8:
                recommendations.append(f"Good GPU performance: {gflops:.1f} GFLOPS")
            else:
                recommendations.append("Consider updating GPU drivers for better performance")
        
        recommendations.append("Enable GPU acceleration in AI systems:")
        recommendations.append("- Face detection and emotion analysis")
        recommendations.append("- Object detection and tracking") 
        recommendations.append("- Video frame analysis")
        recommendations.append("- Scene classification")
        
    else:
        recommendations.append("No GPU detected - using CPU fallback mode")
        recommendations.append("Consider upgrading to system with dedicated GPU")
        recommendations.append("Optimize CPU usage with multi-threading")
    
    results['recommendations'] = recommendations
    
    for i, rec in enumerate(recommendations, 1):
        print(f"   {i}. {rec}")
    
    # Save results
    timestamp = time.strftime('%Y%m%d_%H%M%S')
    report_file = f"gpu_test_report_{timestamp}.json"
    
    try:
        with open(report_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        print(f"\nReport saved: {report_file}")
    except Exception as e:
        print(f"Failed to save report: {e}")
    
    # Summary
    print("\n" + "=" * 60)
    print("GPU Test Summary:")
    print("-" * 20)
    
    if results['gpu_detection'].get('status') == 'success':
        print("GPU: DETECTED")
    else:
        print("GPU: NOT DETECTED")
    
    if results['pytorch_test'].get('functional'):
        print("PyTorch GPU: WORKING")
    else:
        print("PyTorch GPU: NOT WORKING")
    
    if results['tensorflow_test'].get('functional'):
        print("TensorFlow GPU: WORKING")
    else:
        print("TensorFlow GPU: NOT WORKING")
    
    speedup = results['performance_benchmark'].get('speedup', 0)
    if speedup > 1:
        print(f"Performance: {speedup:.1f}x GPU speedup")
    else:
        print("Performance: CPU fallback")
    
    print("=" * 60)
    
    return results

if __name__ == "__main__":
    test_gpu_configuration()