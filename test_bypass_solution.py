#!/usr/bin/env python3
"""
Test script to verify the bypass solution works
"""

import sys
import asyncio
from pathlib import Path

# Add src directory to path for imports
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

# Add infrastructure utilities path
infrastructure_path = Path(__file__).parent / 'infrastructure' / 'scripts' / 'cross-platform' / 'utilities'
sys.path.insert(0, str(infrastructure_path))

async def test_bypass():
    """Test that the bypass solution works"""
    print("[TEST] Testing bypass solution...")
    
    try:
        from simplified_ai_orchestrator import get_orchestrator
        
        orchestrator = get_orchestrator()
        print(f"[TEST] Orchestrator initialized with {orchestrator.get_active_systems_count()} active systems")
        
        # Create a dummy video path for testing
        test_video_path = "test_video.mp4"
        
        # Mock progress callback
        async def mock_progress_callback(status, progress, systems, clips):
            print(f"[PROGRESS] {status}: {progress:.1f}% | Systems: {systems} | Clips: {clips}")
        
        print("[TEST] Starting video processing with bypass...")
        result = await orchestrator.process_video_with_progress(
            video_path=test_video_path,
            user_id="test_user",
            progress_callback=mock_progress_callback
        )
        
        print("[TEST] Processing completed!")
        print(f"[TEST] Success: {result.get('success', False)}")
        print(f"[TEST] Systems processed: {result.get('systems_processed', 0)}")
        print(f"[TEST] Clips generated: {result.get('clips_generated', 0)}")
        print(f"[TEST] Processing time: {result.get('processing_time', 0):.2f}s")
        
        if result.get('success', False) and result.get('clips_generated', 0) > 0:
            print("[SUCCESS] Bypass solution is working - clips are being generated!")
        else:
            print("[WARNING] Bypass solution may not be fully working")
            
        return result.get('success', False)
        
    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_bypass())
    sys.exit(0 if success else 1)