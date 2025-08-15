#!/usr/bin/env python3
"""
Simple Video Processing Test Runner
==================================

This script runs a simplified test of the video processing system to verify
our fixes are working correctly.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

async def test_orchestrator_initialization():
    """Test basic orchestrator initialization"""
    print("Testing orchestrator initialization...")
    
    try:
        from backend.core.ai_orchestrator import get_orchestrator
        orchestrator = get_orchestrator()
        print("✓ Orchestrator created successfully")
        
        # Test system discovery
        registry = orchestrator.registry
        discovered = await registry.discover_systems()
        print(f"✓ Discovered {discovered} systems")
        
        if discovered == 0:
            print("✗ No systems discovered - this is a problem!")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Orchestrator initialization failed: {e}")
        return False

async def test_system_loading():
    """Test loading a few key systems"""
    print("\nTesting system loading...")
    
    try:
        from backend.core.ai_orchestrator import get_orchestrator
        orchestrator = get_orchestrator()
        registry = orchestrator.registry
        
        # Load all systems
        load_results = await registry.load_all_systems()
        
        successful = sum(1 for success in load_results.values() if success)
        total = len(load_results)
        
        print(f"✓ Loaded {successful}/{total} systems")
        
        if successful < 10:
            print("✗ Too few systems loaded successfully!")
            return False
        
        # Test health checks
        health_results = await registry.health_check_all()
        healthy = sum(1 for h in health_results.values() if h)
        
        print(f"✓ {healthy} systems report healthy")
        
        return successful >= 10
        
    except Exception as e:
        print(f"✗ System loading failed: {e}")
        return False

async def test_simple_processing():
    """Test simple video processing"""
    print("\nTesting video processing...")
    
    try:
        from backend.core.ai_orchestrator import get_orchestrator
        orchestrator = get_orchestrator()
        
        video_path = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
        
        if not Path(video_path).exists():
            print(f"✗ Test video not found: {video_path}")
            return False
        
        print(f"✓ Test video found: {Path(video_path).name}")
        
        # Simple processing with a few systems
        request_id = await orchestrator.submit_pipeline_request(
            pipeline_id='fast_video',  # Use faster pipeline
            input_data={'video_path': video_path},
            metadata={'test_run': True}
        )
        
        print(f"✓ Submitted processing request: {request_id}")
        
        # Wait for completion (with timeout)
        timeout = 60  # 60 seconds
        waited = 0
        
        while waited < timeout:
            status = await orchestrator.get_request_status(request_id)
            
            if not status:
                print("✗ Lost track of processing request")
                return False
            
            print(f"  Status: {status['status']} - Systems: {len(status.get('assigned_systems', []))}")
            
            if status['status'] in ['completed', 'failed', 'cancelled']:
                break
            
            await asyncio.sleep(2)
            waited += 2
        
        final_status = await orchestrator.get_request_status(request_id)
        
        if final_status and final_status['status'] == 'completed':
            print("✓ Video processing completed successfully")
            systems_processed = len(final_status.get('assigned_systems', []))
            print(f"✓ Processed by {systems_processed} systems")
            
            # Check results
            results = final_status.get('results', {})
            successful_systems = sum(1 for r in results.values() if isinstance(r, dict) and r.get('success', False))
            print(f"✓ {successful_systems} systems produced results")
            
            return True
        else:
            print(f"✗ Processing failed with status: {final_status.get('status') if final_status else 'unknown'}")
            if final_status and 'errors' in final_status:
                for error_key, error_msg in final_status['errors'].items():
                    print(f"  Error in {error_key}: {error_msg}")
            return False
        
    except Exception as e:
        print(f"✗ Video processing test failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("=" * 60)
    print("AURIEL AI - SIMPLE VIDEO PROCESSING TEST")
    print("=" * 60)
    
    tests_passed = 0
    total_tests = 3
    
    # Test 1: Orchestrator initialization
    if await test_orchestrator_initialization():
        tests_passed += 1
    
    # Test 2: System loading
    if await test_system_loading():
        tests_passed += 1
    
    # Test 3: Video processing
    if await test_simple_processing():
        tests_passed += 1
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("✓ ALL TESTS PASSED - System is working!")
    else:
        print("✗ Some tests failed - needs investigation")
    
    print("=" * 60)
    
    return tests_passed == total_tests

if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nTest interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\nTest runner failed: {e}")
        sys.exit(1)