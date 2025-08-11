#!/usr/bin/env python3
"""
System Health Check
===================

Quick health check for all key AI systems
"""

import os
import sys
from pathlib import Path

# Add src to path for imports
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

def test_system_health():
    """Test health of all key systems"""
    
    print("="*50)
    print("SYSTEM HEALTH CHECK")
    print("="*50)
    
    results = {}
    
    # Test 1: Object Detection Engine
    print("\n1. Object Detection Engine (System 02)")
    try:
        from backend.agents.ai_ml.video_analysis.object_detection.object_detection_engine import ObjectDetectionEngine
        engine = ObjectDetectionEngine()
        health = engine.health_check()
        
        status = health.get('status', 'unknown')
        gpu = health.get('gpu_available', False)
        model = health.get('model_loaded', False)
        
        print(f"   Status: {status}")
        print(f"   GPU Available: {gpu}")
        print(f"   Model Loaded: {model}")
        
        results['object_detection'] = {
            'available': True,
            'status': status,
            'gpu': gpu,
            'model': model
        }
        
    except Exception as e:
        print(f"   ERROR: {e}")
        results['object_detection'] = {'available': False, 'error': str(e)}
    
    # Test 2: Scene Detection Engine
    print("\n2. Scene Detection Engine (System 01)")
    try:
        from backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine
        engine = SceneDetectionEngine()
        health = engine.health_check()
        
        status = health.get('status', 'unknown')
        healthy = health.get('healthy', False)
        
        print(f"   Status: {status}")
        print(f"   Healthy: {healthy}")
        
        results['scene_detection'] = {
            'available': True,
            'status': status,
            'healthy': healthy
        }
        
    except Exception as e:
        print(f"   ERROR: {e}")
        results['scene_detection'] = {'available': False, 'error': str(e)}
    
    # Test 3: Video Pipeline Orchestrator
    print("\n3. Video Pipeline Orchestrator")
    try:
        from backend.core.video_pipeline_orchestrator import VideoPipelineOrchestrator
        orchestrator = VideoPipelineOrchestrator()
        
        print(f"   Status: Available")
        print(f"   Working Dir: {orchestrator.working_dir}")
        print(f"   Max Workers: {orchestrator.max_workers}")
        
        results['orchestrator'] = {
            'available': True,
            'working_dir': str(orchestrator.working_dir),
            'max_workers': orchestrator.max_workers
        }
        
    except Exception as e:
        print(f"   ERROR: {e}")
        results['orchestrator'] = {'available': False, 'error': str(e)}
    
    # Test 4: AI Core Orchestrator
    print("\n4. AI Core Orchestrator")
    try:
        from ai_core.orchestrator import get_orchestrator
        orch = get_orchestrator()
        
        print(f"   Status: Available")
        print(f"   Type: {type(orch)}")
        
        results['ai_core'] = {
            'available': True,
            'type': str(type(orch))
        }
        
    except Exception as e:
        print(f"   ERROR: {e}")
        results['ai_core'] = {'available': False, 'error': str(e)}
    
    # Summary
    print("\n" + "="*50)
    print("HEALTH CHECK SUMMARY")
    print("="*50)
    
    available_systems = 0
    total_systems = len(results)
    
    for system, data in results.items():
        if data.get('available', False):
            print(f"[OK] {system}")
            available_systems += 1
        else:
            print(f"[ERROR] {system}: {data.get('error', 'Unknown error')}")
    
    print(f"\nSystems Available: {available_systems}/{total_systems}")
    
    if available_systems == total_systems:
        print("\n[SUCCESS] All systems are healthy!")
        return True
    else:
        print(f"\n[WARNING] {total_systems - available_systems} systems have issues")
        return False

if __name__ == "__main__":
    success = test_system_health()
    exit(0 if success else 1)