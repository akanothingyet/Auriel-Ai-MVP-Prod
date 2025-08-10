#\!/usr/bin/env python3
"""
Test Script for Video Processing Fix
Tests the fixed orchestrator to ensure it doesn't hang
"""

import asyncio
import sys
import time
from pathlib import Path

# Add the infrastructure utilities path
infrastructure_path = Path(__file__).parent / 'infrastructure' / 'scripts' / 'cross-platform' / 'utilities'
sys.path.insert(0, str(infrastructure_path))

from simplified_ai_orchestrator import get_orchestrator

async def test_video_processing():
    """Test the fixed video processing"""
    print("=" * 60)
    print("TESTING FIXED VIDEO PROCESSING")
    print("=" * 60)
    
    # Get orchestrator
    orchestrator = get_orchestrator()
    print(f"Orchestrator initialized with {orchestrator.get_active_systems_count()} active systems")
    
    # Create a fake video path for testing
    fake_video_path = "test_video.mp4"
    
    # Progress callback
    progress_messages = []
    async def progress_callback(message, progress, systems_done, clips_done):
        progress_msg = f"PROGRESS: {message} | {progress:.1f}% | Systems: {systems_done} | Clips: {clips_done}"
        progress_messages.append(progress_msg)
        print(progress_msg)
    
    # Test the fixed process_video_with_progress method
    print("\n[TEST] Starting process_video_with_progress...")
    start_time = time.time()
    
    try:
        result = await orchestrator.process_video_with_progress(
            fake_video_path, 
            user_id="test_user",
            progress_callback=progress_callback
        )
        
        processing_time = time.time() - start_time
        
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60)
        print(f"Processing completed in {processing_time:.2f} seconds")
        print(f"Success: {result.get('success', False)}")
        print(f"Systems processed: {result.get('systems_processed', 0)}")
        print(f"Clips generated: {result.get('clips_generated', 0)}")
        print(f"Error (if any): {result.get('error', 'None')}")
        
        if result.get('results', {}).get('clips'):
            print(f"\nClips details:")
            for i, clip in enumerate(result['results']['clips'], 1):
                print(f"  Clip {i}: {clip.get('output_path', 'unknown path')} ({clip.get('duration', 0):.1f}s)")
        
        print(f"\nProgress messages received: {len(progress_messages)}")
        
        if processing_time < 2.0:
            print("\n✅ SUCCESS: Processing completed quickly - no hanging detected\!")
        else:
            print(f"\n⚠️  WARNING: Processing took {processing_time:.2f}s - may still have issues")
            
        if result.get('success', False) and result.get('clips_generated', 0) > 0:
            print("✅ SUCCESS: Clips were generated\!")
        else:
            print("⚠️  WARNING: No clips were generated")
            
    except Exception as e:
        processing_time = time.time() - start_time
        print(f"\n❌ ERROR: Processing failed after {processing_time:.2f}s")
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_video_processing())
EOF < /dev/null
