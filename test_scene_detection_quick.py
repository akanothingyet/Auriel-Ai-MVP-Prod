#!/usr/bin/env python3
"""
Quick Scene Detection Engine Test
=================================

Tests the Scene Detection Engine (System 01) for basic functionality
"""

import os
import sys
import logging
import time
from pathlib import Path

# Add src to path for imports
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_scene_detection_quick():
    """Quick test of Scene Detection Engine"""
    
    print("=" * 60)
    print("QUICK SCENE DETECTION ENGINE TEST")
    print("=" * 60)
    
    # Test video path
    video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
    
    print(f"Test video: {os.path.basename(video_path)}")
    print(f"Video exists: {os.path.exists(video_path)}")
    
    if not os.path.exists(video_path):
        print("❌ ERROR: Test video file not found!")
        return False
    
    try:
        # Import the Scene Detection Engine
        from backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine
        print("✅ Successfully imported SceneDetectionEngine")
    except ImportError as e:
        print(f"❌ ERROR: Failed to import SceneDetectionEngine: {e}")
        return False
    
    # Initialize Engine
    print("\nInitializing Scene Detection Engine...")
    try:
        engine = SceneDetectionEngine()
        print("✅ Engine initialized successfully")
        print(f"   System ID: {engine.system_id}")
        print(f"   System Name: {engine.system_name}")
        print(f"   Version: {engine.version}")
    except Exception as e:
        print(f"❌ ERROR: Failed to initialize engine: {e}")
        return False
    
    # Health Check
    print("\nPerforming health check...")
    try:
        health = engine.health_check()
        print("✅ Health check completed")
        print(f"   Status: {health.get('status', 'unknown')}")
        print(f"   Healthy: {health.get('healthy', False)}")
        
        dependencies = health.get('dependencies', {})
        print("   Dependencies:")
        for dep, available in dependencies.items():
            status = "✅" if available else "❌"
            print(f"     {status} {dep}")
            
    except Exception as e:
        print(f"❌ ERROR: Health check failed: {e}")
    
    # Process Video
    print(f"\nProcessing video (first 10 seconds only)...")
    try:
        start_time = time.time()
        
        # Process the video
        result = engine.process_video(video_path)
        
        processing_time = time.time() - start_time
        print(f"✅ Video processing completed in {processing_time:.2f}s")
        
        # Analyze results
        if 'error' in result:
            print(f"❌ ERROR: Processing failed: {result['error']}")
            return False
        
        print(f"\nRESULTS:")
        print(f"   Total Scenes: {result.get('total_scenes', 0)}")
        print(f"   Processing Method: {result.get('processing_method', 'unknown')}")
        print(f"   Video Duration: {result.get('video_properties', {}).get('duration', 0):.1f}s")
        
        scenes = result.get('scenes', [])
        if scenes:
            print(f"\n   First 3 scenes:")
            for i, scene in enumerate(scenes[:3]):
                print(f"     {i+1}. {scene.get('start_time', 0):.1f}s - {scene.get('end_time', 0):.1f}s "
                      f"({scene.get('duration', 0):.1f}s, confidence: {scene.get('confidence', 0):.2f})")
        
        print(f"\n✅ Scene detection is working! Found {len(scenes)} scenes")
        return True
        
    except Exception as e:
        print(f"❌ ERROR: Video processing failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_scene_detection_quick()
    exit(0 if success else 1)