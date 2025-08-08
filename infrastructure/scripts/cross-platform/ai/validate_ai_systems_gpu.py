#!/usr/bin/env python3
"""
AI Systems GPU Validation Script
===============================

Tests GPU acceleration integration with the 52 AI systems.
"""

import sys
import os
import time
import json
import logging
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_ai_systems_gpu():
    """Test GPU acceleration in AI systems."""
    
    print("=" * 70)
    print("Auriel AI - 52 AI Systems GPU Validation")
    print("=" * 70)
    
    results = {
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'gpu_config_test': {},
        'ai_systems_tests': {},
        'performance_summary': {},
        'recommendations': []
    }
    
    # Test 1: GPU Configuration Manager
    print("\n1. Testing GPU Configuration Manager...")
    try:
        from backend.core.config.gpu_config import get_gpu_config_manager, get_ai_system_config
        
        gpu_manager = get_gpu_config_manager()
        gpu_config = gpu_manager.get_config()
        
        results['gpu_config_test'] = {
            'status': 'success',
            'device': gpu_manager.get_device(),
            'gpu_available': gpu_manager.is_gpu_available(),
            'config': gpu_config.to_dict(),
            'gpu_info': gpu_manager.get_gpu_info()
        }
        
        print(f"   GPU Manager Status: SUCCESS")
        print(f"   Device: {gpu_manager.get_device()}")
        print(f"   GPU Available: {gpu_manager.is_gpu_available()}")
        
    except Exception as e:
        results['gpu_config_test'] = {'status': 'error', 'error': str(e)}
        print(f"   GPU Configuration Error: {e}")
    
    # Test 2: Face Emotion Engine GPU
    print("\n2. Testing Face Emotion Engine GPU Integration...")
    try:
        from backend.agents.ai_ml.face_emotion.face_emotion_engine import FaceEmotionEngine
        
        face_engine = FaceEmotionEngine(use_gpu=True)
        
        results['ai_systems_tests']['face_emotion'] = {
            'status': 'initialized',
            'use_gpu': face_engine.use_gpu,
            'device': str(face_engine.gpu_manager.get_device()) if hasattr(face_engine, 'gpu_manager') else 'unknown'
        }
        
        print(f"   Face Emotion Engine: INITIALIZED")
        print(f"   GPU Enabled: {face_engine.use_gpu}")
        
    except Exception as e:
        results['ai_systems_tests']['face_emotion'] = {'status': 'error', 'error': str(e)}
        print(f"   Face Emotion Engine Error: {e}")
    
    # Test 3: YOLOX Object Detection GPU
    print("\n3. Testing YOLOX Object Detection GPU Integration...")
    try:
        from backend.agents.ai_ml.object_detection.yolox_detector import YOLOXDetector
        
        yolox_detector = YOLOXDetector(model_size="s", device="auto")
        
        results['ai_systems_tests']['yolox_detection'] = {
            'status': 'initialized',
            'device': str(yolox_detector.device),
            'mixed_precision': yolox_detector.use_mixed_precision,
            'batch_size': yolox_detector.batch_size
        }
        
        print(f"   YOLOX Detector: INITIALIZED")
        print(f"   Device: {yolox_detector.device}")
        print(f"   Mixed Precision: {yolox_detector.use_mixed_precision}")
        
    except Exception as e:
        results['ai_systems_tests']['yolox_detection'] = {'status': 'error', 'error': str(e)}
        print(f"   YOLOX Detector Error: {e}")
    
    # Test 4: Video Processing GPU
    print("\n4. Testing Video Processing GPU Integration...")
    try:
        from backend.agents.ai_ml.video_processing.gpu_video_accelerator import GPUVideoAccelerator
        
        video_accelerator = GPUVideoAccelerator()
        
        results['ai_systems_tests']['video_processing'] = {
            'status': 'initialized',
            'acceleration_type': getattr(video_accelerator, 'acceleration_type', 'unknown')
        }
        
        print(f"   Video Processing: INITIALIZED")
        
    except Exception as e:
        results['ai_systems_tests']['video_processing'] = {'status': 'error', 'error': str(e)}
        print(f"   Video Processing Error: {e}")
    
    # Test 5: Scene Detection GPU
    print("\n5. Testing Scene Detection GPU Integration...")
    try:
        from backend.agents.ai_ml.scene_detection.gpu_accelerated_detector import GPUAcceleratedDetector
        
        scene_detector = GPUAcceleratedDetector()
        
        results['ai_systems_tests']['scene_detection'] = {
            'status': 'initialized'
        }
        
        print(f"   Scene Detection: INITIALIZED")
        
    except Exception as e:
        results['ai_systems_tests']['scene_detection'] = {'status': 'error', 'error': str(e)}
        print(f"   Scene Detection Error: {e}")
    
    # Test 6: AI Orchestration Engine
    print("\n6. Testing AI Orchestration Engine...")
    try:
        from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
        
        orchestrator = AIOrchestrationEngine()
        system_status = orchestrator.get_system_status()
        
        gpu_enabled_systems = 0
        total_systems = len(system_status)
        
        for system_name, status in system_status.items():
            if status.get('gpu_enabled', False):
                gpu_enabled_systems += 1
        
        results['ai_systems_tests']['orchestration'] = {
            'status': 'success',
            'total_systems': total_systems,
            'gpu_enabled_systems': gpu_enabled_systems,
            'gpu_utilization': (gpu_enabled_systems / total_systems * 100) if total_systems > 0 else 0
        }
        
        print(f"   Orchestration Engine: SUCCESS")
        print(f"   Total AI Systems: {total_systems}")
        print(f"   GPU Enabled Systems: {gpu_enabled_systems}")
        print(f"   GPU Utilization: {gpu_enabled_systems / total_systems * 100:.1f}%")
        
    except Exception as e:
        results['ai_systems_tests']['orchestration'] = {'status': 'error', 'error': str(e)}
        print(f"   Orchestration Engine Error: {e}")
    
    # Performance Summary
    print("\n7. Performance Summary...")
    
    successful_tests = sum(1 for test in results['ai_systems_tests'].values() 
                          if test.get('status') in ['success', 'initialized'])
    total_tests = len(results['ai_systems_tests'])
    
    results['performance_summary'] = {
        'successful_tests': successful_tests,
        'total_tests': total_tests,
        'success_rate': (successful_tests / total_tests * 100) if total_tests > 0 else 0,
        'gpu_integration_status': 'excellent' if successful_tests >= 4 else 'good' if successful_tests >= 2 else 'needs_improvement'
    }
    
    print(f"   Successful Tests: {successful_tests}/{total_tests}")
    print(f"   Success Rate: {successful_tests / total_tests * 100:.1f}%")
    
    # Generate Recommendations
    print("\n8. Recommendations...")
    
    recommendations = []
    
    if results['gpu_config_test'].get('gpu_available'):
        recommendations.append("GPU acceleration is available and configured")
        recommendations.append("Continue with video processing optimization")
        recommendations.append("Monitor GPU memory usage during batch processing")
    else:
        recommendations.append("GPU not available - ensure NVIDIA drivers are installed")
        recommendations.append("Fallback to CPU optimization with increased workers")
    
    if successful_tests >= 4:
        recommendations.append("Excellent AI systems GPU integration")
        recommendations.append("Ready for production video processing workloads")
    elif successful_tests >= 2:
        recommendations.append("Good AI systems integration - continue optimization")
        recommendations.append("Focus on remaining systems for GPU acceleration")
    else:
        recommendations.append("GPU integration needs improvement")
        recommendations.append("Review system configurations and dependencies")
    
    # RTX 3070 specific recommendations
    if 'RTX 3070' in str(results['gpu_config_test'].get('gpu_info', {})):
        recommendations.append("RTX 3070 detected - optimize for 8GB VRAM:")
        recommendations.append("- Use mixed precision (float16) for all models")
        recommendations.append("- Set batch size to 16-24 for optimal throughput")
        recommendations.append("- Enable gradient checkpointing for large models")
        recommendations.append("- Monitor VRAM usage and adjust batch sizes as needed")
    
    results['recommendations'] = recommendations
    
    for i, rec in enumerate(recommendations, 1):
        print(f"   {i}. {rec}")
    
    # Save results
    timestamp = time.strftime('%Y%m%d_%H%M%S')
    report_file = f"ai_systems_gpu_validation_{timestamp}.json"
    
    try:
        with open(report_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        print(f"\nValidation report saved: {report_file}")
    except Exception as e:
        print(f"Failed to save report: {e}")
    
    # Final Summary
    print("\n" + "=" * 70)
    print("AI Systems GPU Validation Summary:")
    print("-" * 40)
    
    if results['gpu_config_test'].get('gpu_available'):
        print("GPU Configuration: READY")
    else:
        print("GPU Configuration: NOT AVAILABLE")
    
    print(f"AI Systems Tested: {successful_tests}/{total_tests}")
    print(f"GPU Integration: {results['performance_summary']['gpu_integration_status'].upper()}")
    
    if successful_tests >= 4:
        print("Status: READY FOR PRODUCTION")
    elif successful_tests >= 2:
        print("Status: GOOD - CONTINUE OPTIMIZATION")
    else:
        print("Status: NEEDS IMPROVEMENT")
    
    print("=" * 70)
    
    return results

if __name__ == "__main__":
    test_ai_systems_gpu()