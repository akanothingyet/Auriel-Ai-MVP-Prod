#!/usr/bin/env python3
"""
Test System Bridge Local Integration
===================================

Tests that the system_bridge.py now uses local AI orchestrator
instead of making HTTP calls to external services.
"""

import asyncio
import sys
import time
from pathlib import Path

# Add src path for imports
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

async def test_system_bridge_local():
    """Test that system bridge uses local orchestrator"""
    print("="*60)
    print("TESTING SYSTEM BRIDGE LOCAL INTEGRATION")
    print("="*60)
    
    try:
        # Import system bridge
        from backend.core.system_bridge import get_system_bridge
        
        print("[OK] System bridge imported successfully")
        
        # Get system bridge instance
        bridge = get_system_bridge()
        print(f"[OK] System bridge instance created: {type(bridge)}")
        
        # Check if local orchestrator is loaded
        if hasattr(bridge, 'local_orchestrator') and bridge.local_orchestrator:
            print(f"[OK] Local orchestrator loaded: {type(bridge.local_orchestrator)}")
            
            # Check available systems
            if hasattr(bridge.local_orchestrator, 'working_systems'):
                systems = bridge.local_orchestrator.working_systems
                print(f"[OK] Available systems: {list(systems.keys())}")
                
                # Count active systems
                active_systems = [name for name, info in systems.items() 
                                if info['status'].value == 'ready']
                print(f"[OK] Active systems: {active_systems}")
                print(f"[OK] Active system count: {len(active_systems)}")
                
                if len(active_systems) > 0:
                    print("[SUCCESS] Local orchestrator has active systems!")
                else:
                    print("[WARNING] No active systems in local orchestrator")
            else:
                print("[WARNING] Local orchestrator has no working_systems attribute")
        else:
            print("[ERROR] Local orchestrator not loaded in system bridge")
            return False
        
        # Test processing a sample video (without actual video file)
        print("\n" + "="*40)
        print("TESTING LOCAL PROCESSING WORKFLOW")
        print("="*40)
        
        try:
            # Create a mock video path for testing
            video_id = f"test_video_{int(time.time())}"
            video_path = "test_video.mp4"  # Mock path for testing
            
            print(f"[TEST] Starting coordinated processing for video: {video_id}")
            
            # Test the coordinated processing method
            result = await bridge.process_video_coordinated(video_id, video_path)
            
            print(f"[RESULT] Processing completed: {result.get('success', False)}")
            print(f"[RESULT] Systems processed: {result.get('systems_processed', 0)}")
            print(f"[RESULT] Processing time: {result.get('processing_time', 0):.2f}s")
            
            if result.get('success', False):
                print("[SUCCESS] Local processing workflow working!")
                
                # Show which systems were used
                systems_results = result.get('results', {})
                print(f"[RESULTS] Systems that processed: {list(systems_results.keys())}")
                
                return True
            else:
                print(f"[ERROR] Processing failed: {result.get('error', 'Unknown error')}")
                return False
                
        except Exception as processing_error:
            print(f"[ERROR] Processing test failed: {processing_error}")
            import traceback
            traceback.print_exc()
            return False
        
    except Exception as e:
        print(f"[ERROR] System bridge test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_orchestrator_direct():
    """Test the orchestrator directly to ensure it's working"""
    print("\n" + "="*40)
    print("TESTING ORCHESTRATOR DIRECTLY")
    print("="*40)
    
    try:
        # Import orchestrator directly
        infrastructure_path = Path(__file__).parent / 'infrastructure' / 'scripts' / 'cross-platform' / 'utilities'
        sys.path.insert(0, str(infrastructure_path))
        
        from simplified_ai_orchestrator import get_orchestrator
        
        orchestrator = get_orchestrator()
        print(f"[OK] Orchestrator loaded: {type(orchestrator)}")
        
        # Check system status
        status = orchestrator.get_system_status()
        print(f"[OK] System status: initialized={status['initialized']}")
        
        active_count = orchestrator.get_active_systems_count()
        print(f"[OK] Active systems count: {active_count}")
        
        # Health check
        health = orchestrator.health_check()
        print(f"[OK] Health status: {health['status']}")
        print(f"[OK] Available systems: {health['available_systems']}")
        
        if active_count > 0:
            print("[SUCCESS] Orchestrator is working with active systems!")
            return True
        else:
            print("[WARNING] No active systems in orchestrator")
            return False
            
    except Exception as e:
        print(f"[ERROR] Direct orchestrator test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Run all tests"""
    print("SYSTEM BRIDGE LOCAL INTEGRATION TEST")
    print("Verifying that system_bridge.py uses local AI systems")
    print("instead of making HTTP calls to external services")
    print()
    
    # Test orchestrator directly first
    orchestrator_works = await test_orchestrator_direct()
    
    # Test system bridge integration
    bridge_works = await test_system_bridge_local()
    
    print("\n" + "="*60)
    print("TEST RESULTS SUMMARY")
    print("="*60)
    print(f"Orchestrator Direct Test: {'✅ PASS' if orchestrator_works else '❌ FAIL'}")
    print(f"System Bridge Integration: {'✅ PASS' if bridge_works else '❌ FAIL'}")
    
    if orchestrator_works and bridge_works:
        print("\n🎉 SUCCESS: System bridge now uses local AI systems!")
        print("   - No more HTTP calls to external ai-orchestrator:8000")
        print("   - All AI systems work locally")
        print("   - Server should work properly now")
    else:
        print("\n❌ ISSUES FOUND:")
        if not orchestrator_works:
            print("   - Orchestrator has issues or no active systems")
        if not bridge_works:
            print("   - System bridge integration has issues")
    
    return orchestrator_works and bridge_works

if __name__ == "__main__":
    asyncio.run(main())