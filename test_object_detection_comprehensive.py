#!/usr/bin/env python3
"""
Comprehensive Object Detection Engine Test
==========================================

Tests the Object Detection Engine (System 02) in isolation to verify:
1. Proper initialization
2. Real object detection (not mock data)
3. YOLO model functionality
4. GPU/CPU compatibility
5. Actual video processing with real results
"""

import os
import sys
import logging
import time
import json
from pathlib import Path

# Add src to path for imports
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_object_detection_comprehensive():
    """Comprehensive test of the Object Detection Engine"""
    
    print("=" * 70)
    print("COMPREHENSIVE OBJECT DETECTION ENGINE TEST")
    print("=" * 70)
    
    # Test video path
    video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
    
    print(f"Test video: {video_path}")
    print(f"Video exists: {os.path.exists(video_path)}")
    
    if not os.path.exists(video_path):
        print("❌ ERROR: Test video file not found!")
        return False
    
    try:
        # Import the Object Detection Engine
        from backend.agents.ai_ml.video_analysis.object_detection.object_detection_engine import ObjectDetectionEngine
        print("✅ Successfully imported ObjectDetectionEngine")
    except ImportError as e:
        print(f"❌ ERROR: Failed to import ObjectDetectionEngine: {e}")
        return False
    
    # Test 1: Initialize Engine
    print("\n" + "-" * 50)
    print("TEST 1: Initialize Object Detection Engine")
    print("-" * 50)
    
    try:
        engine = ObjectDetectionEngine()
        print("✅ Engine initialized successfully")
        print(f"   System ID: {engine.system_id}")
        print(f"   System Name: {engine.system_name}")
        print(f"   Version: {engine.version}")
        print(f"   GPU Required: {engine.requires_gpu}")
        print(f"   Initialized: {engine.is_initialized}")
    except Exception as e:
        print(f"❌ ERROR: Failed to initialize engine: {e}")
        return False
    
    # Test 2: Health Check
    print("\n" + "-" * 50)
    print("TEST 2: Health Check")
    print("-" * 50)
    
    try:
        health = engine.health_check()
        print("✅ Health check completed")
        print(f"   Status: {health.get('status', 'unknown')}")
        print(f"   GPU Available: {health.get('gpu_available', False)}")
        print(f"   Model Loaded: {health.get('model_loaded', False)}")
        print(f"   Config Loaded: {health.get('config_loaded', False)}")
        
        dependencies = health.get('dependencies', {})
        print("   Dependencies:")
        for dep, available in dependencies.items():
            status = "✅" if available else "❌"
            print(f"     {status} {dep}")
            
    except Exception as e:
        print(f"❌ ERROR: Health check failed: {e}")
        return False
    
    # Test 3: Model Verification
    print("\n" + "-" * 50)
    print("TEST 3: Model Verification")
    print("-" * 50)
    
    try:
        if engine.model is not None:
            print("✅ YOLO model loaded successfully")
            print(f"   Model type: {type(engine.model)}")
            print(f"   Model classes: {len(engine.model.names) if hasattr(engine.model, 'names') else 'Unknown'}")
            if hasattr(engine.model, 'names'):
                print(f"   Sample classes: {list(engine.model.names.values())[:10]}")
        else:
            print("❌ WARNING: YOLO model is None - will use fallback")
    except Exception as e:
        print(f"❌ ERROR: Model verification failed: {e}")
    
    # Test 4: Process Video - Real Detection
    print("\n" + "-" * 50)
    print("TEST 4: Process Video - Real Object Detection")
    print("-" * 50)
    
    try:
        print(f"Processing video: {os.path.basename(video_path)}")
        start_time = time.time()
        
        result = engine.process_video(video_path)
        
        processing_time = time.time() - start_time
        print(f"✅ Video processing completed in {processing_time:.2f}s")
        
        # Analyze results
        if 'error' in result:
            print(f"❌ ERROR: Processing failed: {result['error']}")
            return False
        
        print(f"\nRESULTS ANALYSIS:")
        print(f"   System ID: {result.get('system_id')}")
        print(f"   Video Path: {os.path.basename(result.get('video_path', ''))}")
        print(f"   Total Frames: {result.get('total_frames', 0)}")
        print(f"   Frames Processed: {result.get('frames_processed', 0)}")
        print(f"   FPS: {result.get('fps', 0):.2f}")
        print(f"   Total Detections: {result.get('total_detections', 0)}")
        print(f"   Unique Objects: {result.get('unique_objects', 0)}")
        print(f"   Processing Method: {result.get('processing_method', 'unknown')}")
        print(f"   GPU Used: {result.get('gpu_used', False)}")
        
        # Verify we got real detections (not mock data)
        detections = result.get('detections', [])
        if detections:
            print(f"\n✅ REAL DETECTIONS FOUND: {len(detections)} objects detected")
            
            # Show first few detections as proof
            print("   First 5 detections:")
            for i, detection in enumerate(detections[:5]):
                print(f"     {i+1}. {detection.get('class_name')} (confidence: {detection.get('confidence', 0):.2f}) "
                      f"at {detection.get('timestamp', 0):.1f}s")
        else:
            print("❌ WARNING: No detections found - may indicate mock/fallback processing")
        
        # Analyze summary
        summary = result.get('summary', {})
        if summary:
            print(f"\n   OBJECT SUMMARY:")
            for obj_class, stats in summary.items():
                if isinstance(stats, dict):
                    print(f"     {obj_class}: {stats.get('count', 0)} detections "
                          f"(avg confidence: {stats.get('avg_confidence', 0):.2f})")
                else:
                    print(f"     {obj_class}: {stats}")
        
        # Processing stats
        print(f"\n   PROCESSING STATS:")
        stats = engine.get_processing_stats()
        print(f"     Total Videos Processed: {stats.get('total_videos_processed', 0)}")
        print(f"     Total Objects Detected: {stats.get('total_objects_detected', 0)}")
        print(f"     Last Processing Time: {stats.get('last_processing_time', 0):.2f}s")
        print(f"     Average Processing Time: {stats.get('average_processing_time', 0):.2f}s")
        
    except Exception as e:
        print(f"❌ ERROR: Video processing failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test 5: Verify Real vs Mock Data
    print("\n" + "-" * 50)
    print("TEST 5: Verify Real vs Mock Data")
    print("-" * 50)
    
    try:
        is_real_data = True
        issues = []
        
        # Check if we have actual detections
        if result.get('total_detections', 0) == 0:
            is_real_data = False
            issues.append("No objects detected")
        
        # Check processing method
        method = result.get('processing_method', '')
        if 'fallback' in method.lower() or 'mock' in method.lower():
            is_real_data = False
            issues.append(f"Using fallback method: {method}")
        
        # Check for YOLO-specific features
        if method != 'yolov8':
            is_real_data = False
            issues.append(f"Not using YOLOv8: {method}")
        
        # Check detection quality
        detections = result.get('detections', [])
        if detections:
            confidences = [d.get('confidence', 0) for d in detections]
            avg_confidence = sum(confidences) / len(confidences)
            if avg_confidence < 0.1:
                is_real_data = False
                issues.append(f"Very low confidence scores (avg: {avg_confidence:.3f})")
        
        if is_real_data:
            print("✅ VERIFIED: Real object detection is working!")
            print("   - Objects were successfully detected")
            print("   - Using YOLOv8 model")
            print("   - Reasonable confidence scores")
        else:
            print("❌ WARNING: Detected issues with object detection:")
            for issue in issues:
                print(f"   - {issue}")
        
    except Exception as e:
        print(f"❌ ERROR: Data verification failed: {e}")
    
    # Final Summary
    print("\n" + "=" * 70)
    print("COMPREHENSIVE TEST SUMMARY")
    print("=" * 70)
    
    success_count = 0
    total_tests = 5
    
    if engine.is_initialized:
        success_count += 1
        print("✅ Engine initialization: PASSED")
    else:
        print("❌ Engine initialization: FAILED")
    
    if health.get('status') == 'ready':
        success_count += 1
        print("✅ Health check: PASSED")
    else:
        print("❌ Health check: FAILED")
    
    if engine.model is not None:
        success_count += 1
        print("✅ Model loading: PASSED")
    else:
        print("❌ Model loading: FAILED")
    
    if result.get('total_detections', 0) > 0:
        success_count += 1
        print("✅ Object detection: PASSED")
    else:
        print("❌ Object detection: FAILED")
    
    if is_real_data:
        success_count += 1
        print("✅ Real data verification: PASSED")
    else:
        print("❌ Real data verification: FAILED")
    
    print(f"\nOverall Success Rate: {success_count}/{total_tests} ({success_count/total_tests*100:.1f}%)")
    
    if success_count == total_tests:
        print("\n🎉 ALL TESTS PASSED! Object Detection Engine is working correctly!")
        return True
    else:
        print(f"\n⚠️  {total_tests - success_count} tests failed. Object Detection Engine needs attention.")
        return False

if __name__ == "__main__":
    success = test_object_detection_comprehensive()
    exit(0 if success else 1)