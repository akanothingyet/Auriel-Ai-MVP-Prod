#!/usr/bin/env python3
"""
Test real clip generation with the fixed orchestrator using a sample video
"""

import sys
import asyncio
import tempfile
import subprocess
from pathlib import Path

# Add src directory to path
current_dir = Path(__file__).parent
src_path = current_dir / 'src'
sys.path.insert(0, str(src_path))
sys.path.insert(0, str(current_dir))

def create_test_video():
    """Create a small test video using FFmpeg for testing"""
    test_video_path = Path("test_video.mp4")
    
    try:
        # Create a 30-second test video with color bars and beeping sound
        cmd = [
            'ffmpeg', '-y',  # Overwrite existing file
            '-f', 'lavfi', '-i', 'testsrc=duration=30:size=1280x720:rate=30',  # Video source
            '-f', 'lavfi', '-i', 'sine=frequency=1000:duration=30',  # Audio source  
            '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
            '-c:a', 'aac', '-b:a', '64k',
            str(test_video_path)
        ]
        
        print(f"Creating test video: {test_video_path}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0 and test_video_path.exists():
            print(f"Test video created successfully: {test_video_path} ({test_video_path.stat().st_size:,} bytes)")
            return str(test_video_path)
        else:
            print(f"Failed to create test video: {result.stderr}")
            return None
            
    except Exception as e:
        print(f"Error creating test video: {e}")
        return None

async def test_real_clip_generation():
    """Test actual clip generation with a real video file"""
    
    print("Real Clip Generation Test")
    print("=" * 40)
    
    # Create a test video if needed
    test_video_path = create_test_video()
    
    if not test_video_path:
        # Try to use any existing video file
        print("No test video available. Please provide a video file path:")
        video_path = input("Enter video file path (or press Enter to skip): ").strip()
        if not video_path or not Path(video_path).exists():
            print("No valid video file provided. Test skipped.")
            return False
    else:
        video_path = test_video_path
    
    try:
        # Initialize orchestrator
        print(f"\nInitializing orchestrator...")
        sys.path.insert(0, str(current_dir / "infrastructure" / "scripts" / "cross-platform" / "utilities"))
        
        # Import from the correct path
        import os
        os.chdir(current_dir / "infrastructure" / "scripts" / "cross-platform" / "utilities")
        from simplified_ai_orchestrator import SimplifiedAIOrchestrator
        
        orchestrator = SimplifiedAIOrchestrator()
        print(f"Orchestrator ready: {orchestrator.get_active_systems_count()}/5 systems active")
        
        # Clear any existing clips
        clips_dir = Path("storage/clips")
        if clips_dir.exists():
            for clip_file in clips_dir.glob("*.mp4"):
                clip_file.unlink()
                print(f"Removed old clip: {clip_file}")
        
        # Test clip generation with absolute path
        abs_video_path = str(Path(video_path).resolve())
        print(f"\nTesting clip generation with: {abs_video_path}")
        
        async def progress_callback(status, progress, systems_completed, clips_generated):
            print(f"[PROGRESS] {status}: {progress:.1f}% | Systems: {systems_completed} | Clips: {clips_generated}")
        
        # Process video
        result = await orchestrator.process_video_with_progress(
            video_path=abs_video_path,
            user_id="test_user", 
            progress_callback=progress_callback
        )
        
        print(f"\n[RESULTS] Processing Complete!")
        print(f"Success: {result['success']}")
        print(f"Systems processed: {result['systems_processed']}")
        print(f"Clips generated: {result['clips_generated']}")
        print(f"Processing time: {result.get('processing_time', 0):.2f}s")
        
        # Check clips
        if 'results' in result and 'clips' in result['results']:
            clips = result['results']['clips']
            print(f"\n[CLIPS] Found {len(clips)} clips in results:")
            
            actual_clips_found = 0
            for i, clip in enumerate(clips, 1):
                clip_path = clip.get('output_path')
                print(f"\nClip {i}:")
                print(f"  - Path: {clip_path}")
                print(f"  - Duration: {clip.get('duration', 0):.1f}s")
                print(f"  - Text: {clip.get('text', 'No text')[:50]}...")
                print(f"  - Viral Score: {clip.get('viral_score', 0):.2f}")
                
                # Verify file exists
                if clip_path and Path(clip_path).exists():
                    file_size = Path(clip_path).stat().st_size
                    print(f"  - Status: File exists ({file_size:,} bytes)")
                    actual_clips_found += 1
                else:
                    print(f"  - Status: FILE MISSING")
            
            print(f"\n[VERIFICATION] {actual_clips_found}/{len(clips)} clips actually exist on disk")
            
            # Check clips directory
            clips_dir = Path("storage/clips")
            if clips_dir.exists():
                all_clips = list(clips_dir.glob("*.mp4"))
                print(f"[STORAGE] Found {len(all_clips)} total clip files in {clips_dir}:")
                for clip_file in all_clips:
                    file_size = clip_file.stat().st_size
                    print(f"  - {clip_file.name}: {file_size:,} bytes")
            
            return actual_clips_found > 0
        else:
            print("[ERROR] No clips found in processing results")
            return False
            
    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Cleanup test video if we created it
        if test_video_path and test_video_path == str(Path("test_video.mp4")):
            try:
                Path("test_video.mp4").unlink()
                print(f"\nCleaned up test video")
            except:
                pass

if __name__ == "__main__":
    success = asyncio.run(test_real_clip_generation())
    if success:
        print("\nSUCCESS: Real clip generation test passed!")
    else:
        print("\nFAILED: Real clip generation test failed.")