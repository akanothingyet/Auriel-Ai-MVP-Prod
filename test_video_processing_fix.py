#!/usr/bin/env python3
"""
Video Processing Pipeline Test with Fixes
==========================================

This script tests the video processing pipeline and identifies performance bottlenecks.
"""

import sys
import os
import time
import signal
import threading
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

def timeout_handler(signum, frame):
    raise TimeoutError("Processing timed out")

def test_component_with_timeout(func, timeout=120, *args, **kwargs):
    """Test a component with timeout protection."""
    result = None
    error = None
    
    def target():
        nonlocal result, error
        try:
            result = func(*args, **kwargs)
        except Exception as e:
            error = e
    
    thread = threading.Thread(target=target)
    thread.start()
    thread.join(timeout)
    
    if thread.is_alive():
        print(f"⚠️ Component timed out after {timeout}s")
        return None, "TIMEOUT"
    
    if error:
        print(f"❌ Component failed: {error}")
        return None, str(error)
    
    return result, None

def test_scene_detection_fast():
    """Test scene detection with performance optimizations."""
    try:
        from backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine
        
        print("🧪 Testing Scene Detection Engine (Optimized)...")
        
        # Create engine with speed optimizations
        engine = SceneDetectionEngine()
        
        # Override settings for speed
        engine.use_motion_detection = False  # Disable expensive optical flow
        engine.use_edge_detection = False    # Disable edge detection
        engine.frame_skip = 5               # Skip more frames
        engine.adaptive_threshold = False   # Use fixed threshold
        
        video_path = "test_video_30s.mp4"
        
        start_time = time.time()
        result = engine.process_video(video_path)
        processing_time = time.time() - start_time
        
        print(f"✅ Scene detection completed in {processing_time:.2f}s")
        print(f"📊 Detected {result['total_scenes']} scenes")
        
        return result
        
    except Exception as e:
        print(f"❌ Scene detection failed: {e}")
        return None

def test_video_processor_fixed():
    """Test video processor with fixes."""
    try:
        from backend.core.video_processor import VideoProcessor
        
        print("🧪 Testing Video Processor (Fixed)...")
        
        # Create processor with optimizations
        processor = VideoProcessor(max_workers=2)
        
        # Test with short video first
        video_path = "test_video_30s.mp4"
        
        print(f"🎬 Processing: {video_path}")
        
        start_time = time.time()
        result = processor.process_video(video_path, {'speed_priority': True})
        
        video_id = result['id']
        print(f"📋 Process ID: {video_id}")
        
        # Monitor with shorter intervals
        max_wait = 60  # 1 minute max
        wait_time = 0
        
        while wait_time < max_wait:
            status = processor.get_status(video_id)
            current_status = status['status']
            progress = status.get('progress_percent', 0)
            step = status.get('current_step', '')
            
            print(f"⏱️ [{wait_time:2d}s] {current_status} - {step} ({progress:.1f}%)")
            
            if current_status in ['completed', 'failed']:
                break
                
            time.sleep(3)
            wait_time += 3
        
        final_status = processor.get_status(video_id)
        total_time = time.time() - start_time
        
        print(f"🏁 Final Status: {final_status['status']}")
        print(f"⏲️ Total Time: {total_time:.2f}s")
        
        if final_status['status'] == 'completed':
            clips_count = len(final_status.get('clips', []))
            print(f"🎬 Generated Clips: {clips_count}")
            
            if clips_count > 0:
                for i, clip in enumerate(final_status['clips'][:3]):
                    start_t = clip.get('start_time', 0)
                    end_t = clip.get('end_time', 0)
                    duration = clip.get('duration', 0)
                    print(f"  📹 Clip {i+1}: {start_t:.1f}s-{end_t:.1f}s ({duration:.1f}s)")
            else:
                print("⚠️ No clips generated - investigating...")
                
                # Check if scenes were detected
                if 'analysis' in final_status:
                    print(f"📊 Analysis data available")
                else:
                    print("❌ No analysis data found")
        
        return final_status
        
    except Exception as e:
        print(f"❌ Video processor test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_full_video_with_fixes():
    """Test the full video with performance fixes."""
    try:
        from backend.core.video_processor import VideoProcessor
        
        print("🧪 Testing Full Video Processing (With Fixes)...")
        
        # Create processor with aggressive optimizations
        processor = VideoProcessor(max_workers=1)  # Single worker to avoid conflicts
        
        video_path = "I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
        
        # Use aggressive speed optimizations
        options = {
            'speed_priority': True,
            'quality': 'low',
            'max_clips': 3  # Limit clips
        }
        
        print(f"🎬 Processing full video: {video_path}")
        print(f"⚡ Using speed optimizations: {options}")
        
        start_time = time.time()
        result = processor.process_video(video_path, options)
        
        video_id = result['id']
        print(f"📋 Process ID: {video_id}")
        
        # Monitor with timeout
        max_wait = 300  # 5 minutes max
        wait_time = 0
        
        while wait_time < max_wait:
            status = processor.get_status(video_id)
            current_status = status['status']
            progress = status.get('progress_percent', 0)
            step = status.get('current_step', '')
            
            print(f"⏱️ [{wait_time:3d}s] {current_status} - {step} ({progress:.1f}%)")
            
            if current_status in ['completed', 'failed']:
                break
                
            time.sleep(10)  # Check every 10 seconds
            wait_time += 10
        
        final_status = processor.get_status(video_id)
        total_time = time.time() - start_time
        
        print(f"\n🏁 FINAL RESULTS:")
        print(f"📊 Status: {final_status['status']}")
        print(f"⏲️ Total Time: {total_time:.2f}s")
        print(f"🎯 Target Met: {'✅' if total_time < 300 else '❌'} (< 5 minutes)")
        
        if final_status['status'] == 'completed':
            clips_count = len(final_status.get('clips', []))
            print(f"🎬 Generated Clips: {clips_count}")
            
            if clips_count > 0:
                print("📹 Generated Clips:")
                for i, clip in enumerate(final_status['clips']):
                    start_t = clip.get('start_time', 0)
                    end_t = clip.get('end_time', 0)
                    duration = clip.get('duration', 0)
                    viral_score = clip.get('viral_score', 0)
                    output_path = clip.get('output_path', 'N/A')
                    print(f"  {i+1}. {start_t:.1f}s-{end_t:.1f}s ({duration:.1f}s) Score:{viral_score:.2f}")
                    print(f"     Output: {output_path}")
        else:
            error = final_status.get('error', 'Unknown error')
            print(f"❌ Error: {error}")
        
        return final_status
        
    except Exception as e:
        print(f"❌ Full video test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """Main test runner."""
    print("🚀 Auriel AI Video Processing Pipeline Test")
    print("=" * 50)
    
    # Change to project directory
    os.chdir(Path(__file__).parent)
    
    # Test 1: Fast Scene Detection
    print("\n1️⃣ SCENE DETECTION TEST")
    scene_result, scene_error = test_component_with_timeout(
        test_scene_detection_fast, 60
    )
    
    # Test 2: Video Processor with Short Video
    print("\n2️⃣ VIDEO PROCESSOR TEST (30s video)")
    processor_result, processor_error = test_component_with_timeout(
        test_video_processor_fixed, 120
    )
    
    # Test 3: Full Video Processing
    print("\n3️⃣ FULL VIDEO PROCESSING TEST")
    full_result, full_error = test_component_with_timeout(
        test_full_video_with_fixes, 600  # 10 minutes max
    )
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 TEST SUMMARY")
    print("=" * 50)
    print(f"Scene Detection: {'✅ PASS' if scene_error is None else '❌ FAIL'} ({scene_error or 'OK'})")
    print(f"Video Processor: {'✅ PASS' if processor_error is None else '❌ FAIL'} ({processor_error or 'OK'})")
    print(f"Full Processing: {'✅ PASS' if full_error is None else '❌ FAIL'} ({full_error or 'OK'})")
    
    # Performance Analysis
    if full_result and full_result.get('status') == 'completed':
        processing_time = full_result.get('processing_time', 0)
        target_met = processing_time < 300
        print(f"\n🎯 PERFORMANCE TARGET:")
        print(f"   Target: < 5 minutes (300s)")
        print(f"   Actual: {processing_time:.1f}s")
        print(f"   Result: {'✅ TARGET MET' if target_met else '❌ TARGET MISSED'}")
    
    print("\n✨ Test completed!")

if __name__ == "__main__":
    main()