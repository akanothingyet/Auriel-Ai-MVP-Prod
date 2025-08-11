#!/usr/bin/env python3
"""
Critical Systems Test
=====================

Tests the most critical AI systems with actual video processing
"""

import os
import sys
import time
from pathlib import Path

# Add src to path for imports
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

def test_critical_systems():
    """Test critical AI systems with real video"""
    
    print("="*60)
    print("CRITICAL SYSTEMS TEST")
    print("="*60)
    
    video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
    
    print(f"Test video: {os.path.basename(video_path)}")
    print(f"Video exists: {os.path.exists(video_path)}")
    
    if not os.path.exists(video_path):
        print("[ERROR] Test video not found!")
        return False
    
    results = {}
    
    # Test 1: Object Detection Engine - Process first 30 seconds
    print("\n" + "-"*50)
    print("TEST 1: Object Detection Engine (First 30 seconds)")
    print("-"*50)
    
    try:
        from backend.agents.ai_ml.video_analysis.object_detection.object_detection_engine import ObjectDetectionEngine
        
        engine = ObjectDetectionEngine()
        
        # Create a shorter test video clip first
        print("Creating 30-second test clip...")
        import cv2
        
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        # Create temporary short clip for testing
        temp_path = "temp_test_clip_30s.mp4"
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(temp_path, fourcc, fps, 
                             (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                              int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))))
        
        frame_count = 0
        max_frames = int(fps * 30)  # 30 seconds
        
        while frame_count < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            out.write(frame)
            frame_count += 1
        
        cap.release()
        out.release()
        
        print(f"Created {frame_count} frame test clip")
        
        # Now process the short clip
        start_time = time.time()
        result = engine.process_video(temp_path)
        processing_time = time.time() - start_time
        
        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        if 'error' not in result:
            print(f"[SUCCESS] Object Detection completed in {processing_time:.2f}s")
            print(f"   Total Detections: {result.get('total_detections', 0)}")
            print(f"   Unique Objects: {result.get('unique_objects', 0)}")
            print(f"   Processing Method: {result.get('processing_method', 'unknown')}")
            print(f"   GPU Used: {result.get('gpu_used', False)}")
            
            # Show object summary
            summary = result.get('summary', {})
            if summary:
                print("   Detected Objects:")
                for obj_class, stats in summary.items():
                    if isinstance(stats, dict):
                        count = stats.get('count', 0)
                        confidence = stats.get('avg_confidence', 0)
                        print(f"     {obj_class}: {count} detections (avg confidence: {confidence:.2f})")
            
            results['object_detection'] = {
                'success': True,
                'detections': result.get('total_detections', 0),
                'processing_time': processing_time,
                'method': result.get('processing_method', 'unknown')
            }
        else:
            print(f"[ERROR] Object Detection failed: {result['error']}")
            results['object_detection'] = {'success': False, 'error': result['error']}
            
    except Exception as e:
        print(f"[ERROR] Object Detection test failed: {e}")
        results['object_detection'] = {'success': False, 'error': str(e)}
    
    # Test 2: Scene Detection Engine - Process first 60 seconds
    print("\n" + "-"*50)
    print("TEST 2: Scene Detection Engine (First 60 seconds)")
    print("-"*50)
    
    try:
        from backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine
        
        engine = SceneDetectionEngine()
        
        # Create 60-second test clip
        print("Creating 60-second test clip...")
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        temp_path = "temp_test_clip_60s.mp4"
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(temp_path, fourcc, fps,
                             (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                              int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))))
        
        frame_count = 0
        max_frames = int(fps * 60)  # 60 seconds
        
        while frame_count < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            out.write(frame)
            frame_count += 1
        
        cap.release()
        out.release()
        
        print(f"Created {frame_count} frame test clip")
        
        # Process the clip
        start_time = time.time()
        result = engine.process_video(temp_path)
        processing_time = time.time() - start_time
        
        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        if 'error' not in result:
            print(f"[SUCCESS] Scene Detection completed in {processing_time:.2f}s")
            print(f"   Total Scenes: {result.get('total_scenes', 0)}")
            print(f"   Processing Method: {result.get('processing_method', 'unknown')}")
            print(f"   Video Duration: {result.get('video_properties', {}).get('duration', 0):.1f}s")
            
            # Show first few scenes
            scenes = result.get('scenes', [])
            if scenes:
                print("   First 3 Scenes:")
                for i, scene in enumerate(scenes[:3]):
                    print(f"     {i+1}. {scene.get('start_time', 0):.1f}s - {scene.get('end_time', 0):.1f}s "
                          f"({scene.get('duration', 0):.1f}s, confidence: {scene.get('confidence', 0):.2f})")
            
            results['scene_detection'] = {
                'success': True,
                'scenes': result.get('total_scenes', 0),
                'processing_time': processing_time,
                'method': result.get('processing_method', 'unknown')
            }
        else:
            print(f"[ERROR] Scene Detection failed: {result['error']}")
            results['scene_detection'] = {'success': False, 'error': result['error']}
            
    except Exception as e:
        print(f"[ERROR] Scene Detection test failed: {e}")
        results['scene_detection'] = {'success': False, 'error': str(e)}
    
    # Test 3: Check for other AI systems
    print("\n" + "-"*50)
    print("TEST 3: Check Other Available Systems")
    print("-"*50)
    
    # Check for whisper/transcription
    try:
        # Look for whisper systems
        whisper_found = False
        try:
            import whisper
            whisper_found = True
            print("[SUCCESS] Whisper library available")
        except ImportError:
            print("[INFO] Whisper library not available")
        
        results['whisper'] = {'available': whisper_found}
        
    except Exception as e:
        print(f"[INFO] Whisper check error: {e}")
        results['whisper'] = {'available': False}
    
    # Summary
    print("\n" + "="*60)
    print("CRITICAL SYSTEMS TEST SUMMARY")
    print("="*60)
    
    successful_tests = 0
    total_tests = 0
    
    if 'object_detection' in results:
        total_tests += 1
        if results['object_detection'].get('success', False):
            successful_tests += 1
            detections = results['object_detection'].get('detections', 0)
            method = results['object_detection'].get('method', 'unknown')
            print(f"[SUCCESS] Object Detection: {detections} objects detected using {method}")
        else:
            error = results['object_detection'].get('error', 'Unknown error')
            print(f"[FAILED] Object Detection: {error}")
    
    if 'scene_detection' in results:
        total_tests += 1
        if results['scene_detection'].get('success', False):
            successful_tests += 1
            scenes = results['scene_detection'].get('scenes', 0)
            method = results['scene_detection'].get('method', 'unknown')
            print(f"[SUCCESS] Scene Detection: {scenes} scenes detected using {method}")
        else:
            error = results['scene_detection'].get('error', 'Unknown error')
            print(f"[FAILED] Scene Detection: {error}")
    
    print(f"\nTest Results: {successful_tests}/{total_tests} systems working")
    
    # Final assessment
    if successful_tests >= 2:
        print("\n[SUCCESS] Critical AI systems are functional!")
        print("- Object detection is working with real results")
        print("- Scene detection is identifying video segments")
        print("- Systems are ready for full pipeline testing")
        return True
    else:
        print(f"\n[WARNING] Only {successful_tests} critical systems are working")
        print("- Full pipeline may have issues")
        print("- Check individual system logs for details")
        return False

if __name__ == "__main__":
    success = test_critical_systems()
    exit(0 if success else 1)