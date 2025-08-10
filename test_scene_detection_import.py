#!/usr/bin/env python3
"""
Test Scene Detection Engine import and orchestrator compatibility
"""

import sys
import os
from pathlib import Path

# Add src directory to path
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

def test_scene_detection_import():
    """Test importing Scene Detection Engine"""
    try:
        print("Testing Scene Detection Engine import...")
        
        # Test direct import
        from backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine
        print("✓ Scene Detection Engine imported successfully")
        
        # Test instantiation
        engine = SceneDetectionEngine()
        print("✓ Scene Detection Engine instantiated successfully")
        
        # Test orchestrator interface methods
        has_get_info = hasattr(engine, 'get_info')
        has_initialize = hasattr(engine, 'initialize')
        has_process = hasattr(engine, 'process')
        has_health_check = hasattr(engine, 'health_check')
        has_shutdown = hasattr(engine, 'shutdown')
        has_get_capabilities = hasattr(engine, 'get_capabilities')
        
        print(f"✓ get_info method: {'✓' if has_get_info else '✗'}")
        print(f"✓ initialize method: {'✓' if has_initialize else '✗'}")
        print(f"✓ process method: {'✓' if has_process else '✗'}")
        print(f"✓ health_check method: {'✓' if has_health_check else '✗'}")
        print(f"✓ shutdown method: {'✓' if has_shutdown else '✗'}")
        print(f"✓ get_capabilities method: {'✓' if has_get_capabilities else '✗'}")
        
        if all([has_get_info, has_initialize, has_process, has_health_check, has_shutdown, has_get_capabilities]):
            print("\n🎉 Scene Detection Engine has all required orchestrator interface methods!")
        else:
            print("\n❌ Scene Detection Engine is missing required orchestrator interface methods")
            return False
            
        # Test system info
        try:
            info = engine.get_info()
            print(f"✓ System info: {info}")
        except Exception as e:
            print(f"⚠ Warning getting system info: {e}")
        
        # Test capabilities
        try:
            capabilities = engine.get_capabilities()
            print(f"✓ Capabilities: {capabilities}")
        except Exception as e:
            print(f"⚠ Warning getting capabilities: {e}")
        
        # Test health check
        try:
            health = engine.health_check()
            print(f"✓ Health check: {health}")
        except Exception as e:
            print(f"⚠ Warning with health check: {e}")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_orchestrator_discovery():
    """Test if orchestrator can discover Scene Detection Engine"""
    try:
        print("\nTesting orchestrator discovery...")
        
        # Test orchestrator import
        from ai_core.orchestrator import DynamicSystemLoader
        print("✓ Orchestrator imported successfully")
        
        # Create loader with search path
        search_paths = [str(src_path / "backend" / "agents" / "ai_ml")]
        loader = DynamicSystemLoader(search_paths)
        print(f"✓ System loader created with paths: {search_paths}")
        
        # Discover systems
        discovered = loader.discover_systems()
        print(f"✓ Discovered {len(discovered)} systems:")
        
        # Look for our Scene Detection Engine
        scene_detection_found = False
        for system_id, system_class in discovered.items():
            print(f"  - {system_id}: {system_class}")
            if "scene" in system_id.lower() or "SceneDetectionEngine" in str(system_class):
                scene_detection_found = True
                print(f"    🎯 Found Scene Detection Engine: {system_id}")
        
        if scene_detection_found:
            print("\n🎉 Scene Detection Engine discovered by orchestrator!")
            return True
        else:
            print("\n❌ Scene Detection Engine NOT discovered by orchestrator")
            return False
            
    except Exception as e:
        print(f"❌ Orchestrator discovery test failed: {e}")
        return False

if __name__ == "__main__":
    print("Scene Detection Engine Compatibility Test")
    print("=" * 50)
    
    success1 = test_scene_detection_import()
    success2 = test_orchestrator_discovery()
    
    if success1 and success2:
        print("\n🎉 ALL TESTS PASSED - Scene Detection Engine is ready for server testing!")
        exit(0)
    else:
        print("\n❌ TESTS FAILED - Scene Detection Engine needs fixes before server testing")
        exit(1)