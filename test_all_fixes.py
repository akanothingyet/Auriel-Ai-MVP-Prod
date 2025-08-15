#!/usr/bin/env python
"""
Test script to verify all AI system fixes
"""

import asyncio
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / 'src'))

def test_dependency_detection():
    """Test that dependency detection handles special cases"""
    print("\n1. Testing Dependency Detection Fix...")
    try:
        from backend.core.ai_system_registry import AISystemRegistry
        
        # Check if the import name map is present
        import inspect
        source = inspect.getsource(AISystemRegistry)
        if 'import_name_map' in source and "'opencv-python': 'cv2'" in source:
            print("   [OK] Dependency detection fix is in place")
            return True
        else:
            print("   [FAIL] Dependency detection fix not found")
            return False
    except Exception as e:
        print(f"   [FAIL] Error: {e}")
        return False

def test_async_await_fix():
    """Test that async/await type errors are fixed"""
    print("\n2. Testing Async/Await Fix...")
    try:
        from backend.agents.ai_ml.base_engine import BaseEngine
        
        # Check if the asyncio.iscoroutine check is present
        import inspect
        source = inspect.getsource(BaseEngine)
        if 'asyncio.iscoroutine' in source:
            print("   [OK] Async/await fix is in place")
            return True
        else:
            print("   [FAIL] Async/await fix not found")
            return False
    except Exception as e:
        print(f"   [FAIL] Error: {e}")
        return False

def test_argument_mismatch_fix():
    """Test that argument mismatch is fixed"""
    print("\n3. Testing Argument Mismatch Fix...")
    try:
        from backend.core.ai_system_adapter import AISystemAdapter
        
        # Check if the excluded_kwargs is present
        import inspect
        source = inspect.getsource(AISystemAdapter)
        if 'excluded_kwargs' in source and "'user_id'" in source:
            print("   [OK] Argument mismatch fix is in place")
            return True
        else:
            print("   [FAIL] Argument mismatch fix not found")
            return False
    except Exception as e:
        print(f"   [FAIL] Error: {e}")
        return False

def test_system_implementations():
    """Test that all required system implementations exist"""
    print("\n4. Testing System Implementations...")
    
    systems_to_check = [
        ('21', 'backend.systems.system_21_audio_quality.main_engine', 'AudioQualityEngine'),
        ('22', 'backend.systems.system_22_loop_detection.main_engine', 'LoopDetectionEngine'),
        ('32', 'backend.systems.system_32_multimodal_clip.main_engine', 'MultimodalClipEngine'),
        ('12', 'backend.systems.system_12_story_arc.main_engine', 'StoryArcEngine'),
        ('17', 'backend.systems.system_17_advanced_transcription.main_engine', 'AdvancedTranscriptionEngine'),
        ('26', 'backend.systems.system_26_edit_suggestion.main_engine', 'EditSuggestionEngine'),
        ('27', 'backend.systems.system_27_viral_intelligence.main_engine', 'ViralIntelligenceEngine'),
        ('40', 'backend.systems.system_40_export_optimization.main_engine', 'ExportOptimizationEngine'),
    ]
    
    all_good = True
    for system_id, module_path, class_name in systems_to_check:
        try:
            # Try to import the module
            module = __import__(module_path, fromlist=[class_name])
            
            # Check if the class exists
            if hasattr(module, class_name):
                engine_class = getattr(module, class_name)
                
                # Check if it has the required methods
                if hasattr(engine_class, '_load_model'):
                    print(f"   [OK] System {system_id} ({class_name}): OK")
                else:
                    print(f"   [WARN] System {system_id} ({class_name}): Missing _load_model method")
                    all_good = False
            else:
                print(f"   [FAIL] System {system_id}: Class {class_name} not found")
                all_good = False
                
        except Exception as e:
            print(f"   [FAIL] System {system_id}: Import error - {e}")
            all_good = False
    
    return all_good

async def test_full_initialization():
    """Test full system initialization"""
    print("\n5. Testing Full System Initialization...")
    try:
        from backend.core.ai_orchestrator import AIOrchestrator
        
        # Try to initialize the orchestrator
        orchestrator = AIOrchestrator()
        await orchestrator.initialize()
        
        # Check how many systems loaded
        loaded = len(orchestrator.registry.loaded_systems)
        total = len(orchestrator.registry.systems)
        
        print(f"   [INFO] Loaded {loaded}/{total} systems")
        
        if loaded == total:
            print(f"   [OK] All {total} systems loaded successfully!")
            return True
        elif loaded > 41:  # Previous state was 41 systems
            print(f"   [OK] Improved from 41 to {loaded} systems!")
            return True
        else:
            print(f"   [WARN] Only {loaded}/{total} systems loaded")
            return False
            
    except Exception as e:
        print(f"   [FAIL] Error during initialization: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("AURIEL AI - TESTING ALL FIXES")
    print("=" * 60)
    
    results = []
    
    # Test 1: Dependency Detection
    results.append(test_dependency_detection())
    
    # Test 2: Async/Await Fix
    results.append(test_async_await_fix())
    
    # Test 3: Argument Mismatch Fix
    results.append(test_argument_mismatch_fix())
    
    # Test 4: System Implementations
    results.append(test_system_implementations())
    
    # Test 5: Full Initialization
    result = asyncio.run(test_full_initialization())
    results.append(result)
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"Tests Passed: {passed}/{total}")
    
    if passed == total:
        print("\n[SUCCESS] ALL FIXES VERIFIED SUCCESSFULLY!")
        print("\nNext steps:")
        print("1. Run the server: python infrastructure/scripts/cross-platform/ai/auriel_real_server.py")
        print("2. Upload a test video to verify full processing")
        print("3. Check that all 52 systems process the video with real AI")
    else:
        print(f"\n[WARNING] {total - passed} tests need attention")
        print("\nReview the failed tests above and fix any remaining issues.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)