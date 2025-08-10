#!/usr/bin/env python3
"""
Test script to verify clip generation functionality with the fixed orchestrator
"""

import sys
import asyncio
from pathlib import Path

# Add src directory to path
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

from infrastructure.scripts.cross_platform.utilities.simplified_ai_orchestrator import SimplifiedAIOrchestrator

async def test_clip_generation():
    """Test clip generation with sample video"""
    
    # Initialize orchestrator
    print("[INIT] Initializing AI orchestrator...")
    orchestrator = SimplifiedAIOrchestrator()
    print(f"[INIT] Orchestrator ready with {orchestrator.get_active_systems_count()}/5 systems active")
    
    # Create test video path (you'll need to provide a real video file)
    video_path = input("Enter path to test video file: ").strip()
    
    if not Path(video_path).exists():
        print(f"[ERROR] Video file not found: {video_path}")
        return
    
    print(f"[PROCESSING] Starting video processing: {video_path}")
    
    # Process video with progress tracking
    async def progress_callback(status, progress, systems_completed, clips_generated):
        print(f"[PROGRESS] {status}: {progress:.1f}% | Systems: {systems_completed} | Clips: {clips_generated}")
    
    try:
        result = await orchestrator.process_video_with_progress(
            video_path=video_path,
            user_id="test_user",
            progress_callback=progress_callback
        )
        
        print("\n[RESULTS] Processing Complete!")
        print(f"Success: {result['success']}")
        print(f"Systems processed: {result['systems_processed']}")
        print(f"Clips generated: {result['clips_generated']}")
        print(f"Processing time: {result.get('processing_time', 0):.2f}s")
        
        if 'results' in result and 'clips' in result['results']:
            clips = result['results']['clips']
            print(f"\n[CLIPS] Generated {len(clips)} clips:")
            
            for i, clip in enumerate(clips, 1):
                print(f"\nClip {i}:")
                print(f"  - Path: {clip.get('output_path', 'Unknown')}")
                print(f"  - Duration: {clip.get('duration', 0):.1f}s")
                print(f"  - Text: {clip.get('text', 'No text')[:100]}...")
                print(f"  - Viral Score: {clip.get('viral_score', 0):.2f}")
                print(f"  - File Size: {clip.get('file_size', 0):,} bytes")
                print(f"  - Resolution: {clip.get('actual_resolution', 'Unknown')}")
                
                # Check if file actually exists
                clip_path = clip.get('output_path')
                if clip_path and Path(clip_path).exists():
                    file_size = Path(clip_path).stat().st_size
                    print(f"  - ✅ File exists: {file_size:,} bytes")
                else:
                    print(f"  - ❌ File missing: {clip_path}")
        else:
            print("[WARNING] No clips found in results")
            if 'error' in result:
                print(f"[ERROR] Processing error: {result['error']}")
    
    except Exception as e:
        print(f"[ERROR] Processing failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("Auriel AI - Clip Generation Test (Fixed Version)")
    print("=" * 50)
    asyncio.run(test_clip_generation())