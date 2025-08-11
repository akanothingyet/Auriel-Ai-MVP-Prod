#!/usr/bin/env python
"""
Test Object Detection System (System 02)
========================================

Standalone test script for the Object Detection Engine.
"""

import sys
import os
import json
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_object_detection_system():
    """Test the Object Detection Engine initialization and health check."""
    try:
        # Import the engine directly
        from src.backend.agents.ai_ml.video_analysis.object_detection.object_detection_engine import ObjectDetectionEngine
        
        logger.info("Initializing Object Detection Engine...")
        engine = ObjectDetectionEngine()
        
        # Perform health check
        logger.info("Performing health check...")
        health_status = engine.health_check()
        
        print("\n" + "="*60)
        print("OBJECT DETECTION ENGINE - HEALTH CHECK RESULTS")
        print("="*60)
        print(json.dumps(health_status, indent=2))
        print("="*60)
        
        # Check if system is ready
        if health_status['status'] == 'ready':
            print("\n[OK] System 02: Object Detection Engine is READY")
            print(f"   - GPU Available: {health_status['gpu_available']}")
            print(f"   - Model Loaded: {health_status['model_loaded']}")
            print(f"   - Version: {health_status['version']}")
        else:
            print("\n[WARNING] System 02: Object Detection Engine is in DEGRADED state")
            print("   Check the health status above for details")
        
        # Get processing stats
        stats = engine.get_processing_stats()
        print("\n[STATS] Processing Statistics:")
        print(json.dumps(stats, indent=2))
        
        return True
        
    except ImportError as e:
        logger.error(f"Failed to import Object Detection Engine: {e}")
        return False
    except Exception as e:
        logger.error(f"Error testing Object Detection Engine: {e}")
        return False

def test_with_sample_video():
    """Test object detection with a sample video if available."""
    try:
        from src.backend.agents.ai_ml.video_analysis.object_detection.object_detection_engine import ObjectDetectionEngine
        
        # Look for a test video
        test_videos = [
            "test_video.mp4",
            "test_video_30s.mp4", 
            "simple_test_video.mp4",
            "storage/uploads/*.mp4"
        ]
        
        video_path = None
        for video in test_videos:
            if os.path.exists(video):
                video_path = video
                break
        
        if video_path:
            logger.info(f"Testing with video: {video_path}")
            engine = ObjectDetectionEngine()
            
            # Process the video
            logger.info("Processing video for object detection...")
            result = engine.process_video(video_path)
            
            print("\n" + "="*60)
            print("OBJECT DETECTION RESULTS")
            print("="*60)
            print(f"Total Detections: {result.get('total_detections', 0)}")
            print(f"Unique Objects: {result.get('unique_objects', 0)}")
            print(f"Processing Time: {result.get('processing_time', 0):.2f}s")
            print(f"Processing Method: {result.get('processing_method', 'unknown')}")
            
            if 'summary' in result:
                print("\n[SUMMARY] Detection Summary:")
                for class_name, stats in result['summary'].items():
                    print(f"  - {class_name}: {stats['count']} detections")
                    print(f"    Avg Confidence: {stats['avg_confidence']:.2%}")
            
            return True
        else:
            logger.info("No test video found, skipping video processing test")
            return False
            
    except Exception as e:
        logger.error(f"Error processing test video: {e}")
        return False

if __name__ == "__main__":
    print("\n[LAUNCH] Testing Auriel AI Object Detection System (System 02)")
    print("-" * 60)
    
    # Test initialization
    init_success = test_object_detection_system()
    
    # Test with video if available
    if init_success:
        print("\n[VIDEO] Testing with sample video...")
        test_with_sample_video()
    
    print("\n[DONE] Test complete!")