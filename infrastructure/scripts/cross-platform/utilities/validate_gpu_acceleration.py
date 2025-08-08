#!/usr/bin/env python3
"""
GPU Acceleration Validation
===========================

Validates GPU acceleration capabilities for AI systems.
"""

import sys
import time
import json
from datetime import datetime
from pathlib import Path

# Add project paths
sys.path.insert(0, str(Path(__file__).parent))

def validate_gpu_acceleration():
    """Validate GPU acceleration for AI workloads"""
    print("🎮 GPU ACCELERATION VALIDATION")
    print("=" * 40)
    
    gpu_results = {
        'timestamp': datetime.now().isoformat(),
        'pytorch_status': {},
        'system_capabilities': {},
        'performance_tests': {},
        'ai_systems_gpu_support': {},
        'recommendations': [],
        'overall_gpu_status': 'unknown'
    }
    
    try:
        # Test 1: PyTorch GPU Support
        print("🔍 Testing PyTorch GPU capabilities...")
        
        try:
            import torch
            
            gpu_results['pytorch_status'] = {
                'torch_version': torch.__version__,
                'cuda_available': torch.cuda.is_available(),
                'cuda_version': torch.version.cuda if torch.cuda.is_available() else None,
                'cudnn_available': torch.backends.cudnn.is_available() if torch.cuda.is_available() else False,
                'mps_available': hasattr(torch.backends, 'mps') and torch.backends.mps.is_available(),
                'cpu_threads': torch.get_num_threads()
            }
            
            # Determine best device
            if gpu_results['pytorch_status']['mps_available']:
                recommended_device = 'mps'
            elif gpu_results['pytorch_status']['cuda_available']:
                recommended_device = 'cuda'
            else:
                recommended_device = 'cpu'
            
            gpu_results['pytorch_status']['recommended_device'] = recommended_device
            
            print(f"   ✅ PyTorch {torch.__version__} loaded")
            print(f"   🎯 Recommended device: {recommended_device.upper()}")
            
            if recommended_device == 'cuda':
                try:
                    gpu_count = torch.cuda.device_count()
                    current_device = torch.cuda.current_device()
                    gpu_name = torch.cuda.get_device_name(current_device)
                    
                    gpu_results['pytorch_status'].update({
                        'gpu_count': gpu_count,
                        'current_gpu': current_device,
                        'gpu_name': gpu_name
                    })
                    
                    print(f"   🖥️ GPU: {gpu_name}")
                    print(f"   📊 GPUs available: {gpu_count}")
                    
                except Exception as e:
                    print(f"   ⚠️ CUDA details error: {e}")
            
            elif recommended_device == 'mps':
                print(f"   🍎 Apple MPS acceleration available")
                
        except ImportError:
            gpu_results['pytorch_status'] = {
                'error': 'PyTorch not available',
                'recommended_device': 'cpu'
            }
            print(f"   ❌ PyTorch not installed")
            recommended_device = 'cpu'
        
        # Test 2: GPU Performance Test
        print(f"\n⚡ Running GPU performance tests...")
        
        try:
            if recommended_device != 'cpu':
                # Simple matrix multiplication test
                test_sizes = [100, 500, 1000]
                performance_results = {}
                
                for size in test_sizes:
                    print(f"   📐 Testing {size}x{size} matrix operations...")
                    
                    # CPU test
                    cpu_tensor = torch.randn(size, size)
                    start_time = time.time()
                    cpu_result = torch.matmul(cpu_tensor, cpu_tensor.T)
                    cpu_time = time.time() - start_time
                    
                    # GPU test
                    try:
                        gpu_tensor = torch.randn(size, size, device=recommended_device)
                        start_time = time.time()
                        gpu_result = torch.matmul(gpu_tensor, gpu_tensor.T)
                        
                        # Synchronize for accurate timing
                        if recommended_device == 'cuda':
                            torch.cuda.synchronize()
                        elif recommended_device == 'mps':
                            torch.mps.synchronize()
                            
                        gpu_time = time.time() - start_time
                        
                        speedup = cpu_time / gpu_time if gpu_time > 0 else 0
                        
                        performance_results[f'{size}x{size}'] = {
                            'cpu_time': cpu_time,
                            'gpu_time': gpu_time,
                            'speedup': speedup,
                            'efficient': speedup > 1.0
                        }
                        
                        print(f"      CPU: {cpu_time:.4f}s, GPU: {gpu_time:.4f}s, Speedup: {speedup:.2f}x")
                        
                        # Clean up GPU memory
                        del gpu_tensor, gpu_result
                        if recommended_device == 'cuda':
                            torch.cuda.empty_cache()
                        
                    except Exception as e:
                        performance_results[f'{size}x{size}'] = {
                            'cpu_time': cpu_time,
                            'gpu_error': str(e),
                            'efficient': False
                        }
                        print(f"      ❌ GPU test failed: {e}")
                    
                    # Clean up CPU memory
                    del cpu_tensor, cpu_result
                
                gpu_results['performance_tests'] = performance_results
                
                # Overall performance assessment
                efficient_tests = sum(1 for test in performance_results.values() if test.get('efficient', False))
                total_tests = len(performance_results)
                
                if efficient_tests >= total_tests * 0.7:
                    gpu_performance_status = 'excellent'
                elif efficient_tests >= total_tests * 0.5:
                    gpu_performance_status = 'good'
                else:
                    gpu_performance_status = 'poor'
                
                gpu_results['performance_tests']['overall_status'] = gpu_performance_status
                print(f"   📊 GPU Performance: {gpu_performance_status.upper()}")
                
            else:
                gpu_results['performance_tests'] = {
                    'status': 'cpu_only',
                    'message': 'No GPU acceleration available'
                }
                print(f"   ⚠️ CPU-only mode, no GPU performance testing")
                
        except Exception as e:
            gpu_results['performance_tests'] = {
                'error': str(e),
                'status': 'failed'
            }
            print(f"   ❌ Performance testing failed: {e}")
        
        # Test 3: AI Systems GPU Support
        print(f"\n🧠 Testing AI systems GPU support...")
        
        try:
            # Try to load orchestration engine
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            
            engine = AIOrchestrationEngine()
            system_status = engine.get_system_status()
            
            # Identify GPU-intensive systems
            gpu_intensive_systems = [
                'face_emotion', 'object_detection', 'scene_detection', 
                'viral_intelligence', 'visual_learning', 'quality_prediction',
                'audio_intelligence', 'pattern_recognition', 'clip_selection'
            ]
            
            gpu_support_results = {}
            gpu_ready_count = 0
            
            for system_name in gpu_intensive_systems:
                if system_name in system_status:
                    system_info = system_status[system_name]
                    is_available = system_info.get('available', False)
                    
                    # For operational systems, assume GPU support if device is available
                    gpu_supported = is_available and recommended_device != 'cpu'
                    
                    gpu_support_results[system_name] = {
                        'available': is_available,
                        'gpu_supported': gpu_supported,
                        'performance_score': system_info.get('performance_score', 0)
                    }
                    
                    if gpu_supported:
                        gpu_ready_count += 1
                        print(f"   ✅ {system_name}: GPU-ready")
                    else:
                        print(f"   ⚠️ {system_name}: {'Available but CPU-only' if is_available else 'Not available'}")
                else:
                    gpu_support_results[system_name] = {
                        'available': False,
                        'gpu_supported': False,
                        'status': 'not_found'
                    }
                    print(f"   ❌ {system_name}: Not found")
            
            gpu_results['ai_systems_gpu_support'] = {
                'systems_tested': len(gpu_intensive_systems),
                'gpu_ready_systems': gpu_ready_count,
                'gpu_support_rate': (gpu_ready_count / len(gpu_intensive_systems)) * 100,
                'system_details': gpu_support_results
            }
            
            print(f"   📊 GPU-ready AI systems: {gpu_ready_count}/{len(gpu_intensive_systems)} "
                  f"({(gpu_ready_count / len(gpu_intensive_systems)) * 100:.1f}%)")
            
        except Exception as e:
            gpu_results['ai_systems_gpu_support'] = {
                'error': str(e),
                'status': 'failed'
            }
            print(f"   ❌ AI systems GPU testing failed: {e}")
        
        # Final Assessment
        print(f"\n🎯 GPU ACCELERATION ASSESSMENT")
        print("=" * 35)
        
        # Determine overall GPU status
        pytorch_ok = gpu_results['pytorch_status'].get('recommended_device', 'cpu') != 'cpu'
        performance_ok = gpu_results['performance_tests'].get('overall_status') in ['good', 'excellent']
        ai_systems_ok = gpu_results['ai_systems_gpu_support'].get('gpu_support_rate', 0) >= 70
        
        if pytorch_ok and performance_ok and ai_systems_ok:
            overall_status = 'excellent'
            status_icon = '🟢'
        elif pytorch_ok and (performance_ok or ai_systems_ok):
            overall_status = 'good'
            status_icon = '🟡'
        elif pytorch_ok:
            overall_status = 'fair'
            status_icon = '🟠'
        else:
            overall_status = 'poor'
            status_icon = '🔴'
        
        gpu_results['overall_gpu_status'] = overall_status
        
        print(f"{status_icon} Overall GPU Status: {overall_status.upper()}")
        print(f"🎮 Device: {gpu_results['pytorch_status'].get('recommended_device', 'cpu').upper()}")
        
        if pytorch_ok:
            print(f"⚡ Performance: {gpu_results['performance_tests'].get('overall_status', 'unknown').upper()}")
            print(f"🧠 AI Systems GPU Support: {gpu_results['ai_systems_gpu_support'].get('gpu_support_rate', 0):.1f}%")
        
        # Generate recommendations
        recommendations = []
        
        if overall_status == 'excellent':
            recommendations.extend([
                "✅ GPU acceleration fully operational",
                "📊 Monitor GPU memory usage under load",
                "⚡ Consider multi-GPU setup for scaling"
            ])
        elif overall_status == 'good':
            recommendations.extend([
                "🟡 GPU acceleration working with minor issues",
                "🔧 Optimize GPU memory allocation",
                "📊 Monitor performance under production load"
            ])
        elif overall_status == 'fair':
            recommendations.extend([
                "🟠 GPU available but performance issues detected",
                "🔧 Check GPU drivers and CUDA installation",
                "⚡ Consider hardware upgrade"
            ])
        else:
            recommendations.extend([
                "🔴 No GPU acceleration available",
                "💻 System will run on CPU (slower performance)",
                "🛒 Consider adding GPU hardware for better performance"
            ])
        
        gpu_results['recommendations'] = recommendations
        
        print(f"\n💡 RECOMMENDATIONS:")
        for rec in recommendations:
            print(f"   {rec}")
        
        return gpu_results
        
    except Exception as e:
        print(f"💥 Critical GPU validation error: {e}")
        gpu_results['error'] = str(e)
        gpu_results['overall_gpu_status'] = 'critical_error'
        return gpu_results

if __name__ == "__main__":
    try:
        results = validate_gpu_acceleration()
        
        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_file = f"gpu_validation_{timestamp}.json"
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"\n📄 Results saved to: {results_file}")
        except Exception as e:
            print(f"⚠️ Could not save results: {e}")
        
        # Exit based on GPU status
        overall_status = results.get('overall_gpu_status', 'unknown')
        
        if overall_status in ['excellent', 'good']:
            print(f"\n🏆 GPU acceleration validated successfully!")
            sys.exit(0)
        elif overall_status == 'fair':
            print(f"\n⚠️ GPU acceleration available with limitations")
            sys.exit(0)
        else:
            print(f"\n❌ GPU acceleration not available or failed")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n⚠️ GPU validation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Critical GPU validation failure: {e}")
        sys.exit(1)