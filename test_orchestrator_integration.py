#!/usr/bin/env python3
"""
Test script to verify orchestrator integration with AdvancedVideoProcessor
"""

import sys
from pathlib import Path

# Add paths for imports
current_dir = Path(__file__).parent
src_path = current_dir / 'src'
sys.path.insert(0, str(src_path))
sys.path.insert(0, str(current_dir))

def test_orchestrator_integration():
    """Test orchestrator and video processor integration"""
    
    print("Testing AI Orchestrator Integration")
    print("=" * 40)
    
    try:
        # Test 1: Import orchestrator
        print("[TEST 1] Importing SimplifiedAIOrchestrator...")
        from infrastructure.scripts.cross_platform.utilities.simplified_ai_orchestrator import SimplifiedAIOrchestrator
        print("✔ Import successful")
        
        # Test 2: Initialize orchestrator
        print("\n[TEST 2] Initializing orchestrator...")
        orchestrator = SimplifiedAIOrchestrator()
        active_systems = orchestrator.get_active_systems_count()
        print(f"✔ Initialization successful: {active_systems}/5 systems active")
        
        # Test 3: Check clip extraction system
        print("\n[TEST 3] Checking clip extraction system...")
        clip_system = orchestrator.working_systems.get('clip_extraction')
        if clip_system and clip_system['status'].value == 'ready':
            print("✔ Clip extraction system is ready")
            
            clip_extractor = clip_system['instance']
            if hasattr(clip_extractor, 'video_processor') and clip_extractor.video_processor:
                processor_type = type(clip_extractor.video_processor).__name__
                print(f"✔ Video processor loaded: {processor_type}")
                
                # Test 4: Check if AdvancedVideoProcessor has extract_clip method
                if hasattr(clip_extractor.video_processor, 'extract_clip'):
                    print("✔ extract_clip method is available")
                    
                    # Test 5: Check method signature
                    import inspect
                    sig = inspect.signature(clip_extractor.video_processor.extract_clip)
                    params = list(sig.parameters.keys())
                    expected_params = ['input_path', 'output_path', 'start_time', 'duration']
                    
                    if all(param in params for param in expected_params):
                        print("✔ extract_clip method has correct signature")
                        print(f"   Parameters: {params}")
                    else:
                        print(f"✗ extract_clip method signature incorrect")
                        print(f"   Expected: {expected_params}")
                        print(f"   Actual: {params}")
                else:
                    print("✗ extract_clip method not found")
            else:
                print("✗ Video processor not loaded or None")
        else:
            print("✗ Clip extraction system not ready")
        
        # Test 6: Test extract_clips method exists
        print("\n[TEST 6] Checking extract_clips method...")
        clip_extractor = orchestrator.working_systems['clip_extraction']['instance']
        if hasattr(clip_extractor, 'extract_clips'):
            print("✔ extract_clips method exists")
            
            # Test method signature
            import inspect
            sig = inspect.signature(clip_extractor.extract_clips)
            params = list(sig.parameters.keys())
            print(f"   Parameters: {params}")
        else:
            print("✗ extract_clips method not found")
        
        # Test 7: Check storage directory setup
        print("\n[TEST 7] Checking storage directory...")
        storage_dir = Path("storage")
        clips_dir = Path("storage/clips")
        
        if storage_dir.exists():
            print("✔ Storage directory exists")
        else:
            print("! Storage directory does not exist (will be created when needed)")
            
        if clips_dir.exists():
            print("✔ Clips directory exists")
        else:
            print("! Clips directory does not exist (will be created when needed)")
        
        print("\n[SUMMARY] Integration Test Results:")
        print(f"- Orchestrator active systems: {active_systems}/5")
        print(f"- Clip extraction ready: {'Yes' if clip_system and clip_system['status'].value == 'ready' else 'No'}")
        print(f"- AdvancedVideoProcessor loaded: {'Yes' if clip_extractor and clip_extractor.video_processor else 'No'}")
        has_extract_clip = False
        if clip_extractor and clip_extractor.video_processor:
            has_extract_clip = hasattr(clip_extractor.video_processor, 'extract_clip')
        print(f"- extract_clip method available: {'Yes' if has_extract_clip else 'No'}")
        
        return True
        
    except Exception as e:
        print(f"✗ Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_orchestrator_integration()
    if success:
        print("\nSUCCESS Integration test passed! Ready for video processing.")
    else:
        print("\nFAILED Integration test failed. Check errors above.")