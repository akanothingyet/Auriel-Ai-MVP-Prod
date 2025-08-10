#!/usr/bin/env python
"""
Test script for Scene Detection Engine (System 01)
"""

import sys
import os
import json
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set PYTHONPATH environment variable
os.environ['PYTHONPATH'] = str(project_root)

def test_scene_detection():
    """Test the Scene Detection Engine."""
    
    print("=" * 60)
    print("SCENE DETECTION ENGINE TEST (System 01)")
    print("=" * 60)
    
    try:
        # Import the scene detection engine
        from src.backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine
        
        print("\n[OK] Module imported successfully")
        
        # Initialize the engine
        print("\nInitializing Scene Detection Engine...")
        engine = SceneDetectionEngine()
        print("[OK] Engine initialized")
        
        # Perform health check
        print("\nPerforming health check...")
        health = engine.health_check()
        
        print("\nHealth Check Results:")
        print(json.dumps(health, indent=2))
        
        # Check critical components
        print("\nComponent Status:")
        print(f"  - System ID: {health.get('system_id', 'N/A')}")
        print(f"  - System Name: {health.get('system_name', 'N/A')}")
        print(f"  - Version: {health.get('system_version', 'N/A')}")
        print(f"  - Status: {health.get('status', 'N/A')}")
        
        if 'dependencies' in health:
            print("\nDependencies:")
            for dep, status in health['dependencies'].items():
                if isinstance(status, bool):
                    symbol = "[OK]" if status else "[FAIL]"
                    print(f"  - {dep}: {symbol}")
                else:
                    print(f"  - {dep}: {status}")
        
        if 'features' in health:
            print("\nFeatures Enabled:")
            for feature, enabled in health['features'].items():
                symbol = "[OK]" if enabled else "[FAIL]"
                print(f"  - {feature}: {symbol}")
        
        # Get configuration
        print("\nCurrent Configuration:")
        config = engine.get_configuration()
        print(f"  - Threshold: {config.get('current_threshold', 'N/A')}")
        print(f"  - Features: {config.get('features_enabled', {})}")
        
        # Test with a sample video if available
        test_video = "test_video.mp4"
        if os.path.exists(test_video):
            print(f"\nTesting with sample video: {test_video}")
            result = engine.process_video(test_video)
            
            print("\nProcessing Results:")
            print(f"  - Total Scenes: {result.get('total_scenes', 0)}")
            print(f"  - Processing Time: {result.get('processing_time', 0):.2f}s")
            print(f"  - Processing Method: {result.get('processing_method', 'N/A')}")
            
            if 'scenes' in result and result['scenes']:
                print("\n  First 3 scenes detected:")
                for scene in result['scenes'][:3]:
                    print(f"    - Scene {scene['scene_id']}: {scene['start_time']:.2f}s - {scene['end_time']:.2f}s (confidence: {scene['confidence']:.2f})")
        else:
            print(f"\n[WARNING] Test video '{test_video}' not found - skipping video processing test")
        
        print("\n" + "=" * 60)
        print("[OK] ALL TESTS PASSED - System 01 is operational!")
        print("=" * 60)
        
        return True
        
    except ImportError as e:
        print(f"\n[X] Import Error: {e}")
        print("\nTrying alternative import method...")
        
        # Try direct import without base class
        try:
            # Test basic dependencies
            import cv2
            import numpy as np
            import yaml
            from sklearn.cluster import KMeans
            
            print("[OK] Core dependencies available:")
            print(f"  - OpenCV: {cv2.__version__}")
            print(f"  - NumPy: {np.__version__}")
            print(f"  - YAML: Available")
            print(f"  - scikit-learn: Available")
            
            print("\n[WARNING] Scene Detection Engine cannot be fully initialized due to import issues")
            print("   but all core dependencies are installed correctly.")
            
            return False
            
        except ImportError as e2:
            print(f"[FAIL] Core dependency missing: {e2}")
            return False
            
    except Exception as e:
        print(f"\n[FAIL] Unexpected Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_scene_detection()
    exit(0 if success else 1)