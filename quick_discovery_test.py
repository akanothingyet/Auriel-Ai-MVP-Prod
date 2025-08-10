#!/usr/bin/env python3
"""Quick test of Scene Detection Engine discovery"""

import sys
from pathlib import Path

# Add paths
root_path = Path(__file__).parent
src_path = root_path / 'src'
sys.path.insert(0, str(src_path))
sys.path.insert(0, str(root_path))

def test_discovery():
    """Test discovery"""
    try:
        print("Testing Scene Detection Engine discovery...")
        
        # Test the discovery logic manually
        scene_file = src_path / "backend" / "agents" / "ai_ml" / "video_analysis" / "scene_detection" / "scene_detection_engine.py"
        print(f"Scene file exists: {scene_file.exists()}")
        print(f"Scene file path: {scene_file}")
        
        # Generate expected system ID
        parts = scene_file.parts[-3:-1]  # Get last 2 directory parts
        filename = scene_file.stem
        expected_id = f"{'.'.join(parts)}.{filename}".replace('_', '-')
        print(f"Expected system ID: {expected_id}")
        
        # Test importing the class
        from backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine
        print(f"✓ Successfully imported SceneDetectionEngine")
        print(f"Class name: {SceneDetectionEngine.__name__}")
        print(f"Ends with 'Engine': {SceneDetectionEngine.__name__.endswith('Engine')}")
        
        # Test orchestrator import
        from ai_core.orchestrator import DynamicSystemLoader
        print("✓ Orchestrator imported")
        
        # Test discovery
        search_paths = [str(src_path / "backend" / "agents" / "ai_ml")]
        loader = DynamicSystemLoader(search_paths)
        print(f"Search paths: {search_paths}")
        
        discovered = loader.discover_systems()
        print(f"Discovered {len(discovered)} systems:")
        for sid, scls in discovered.items():
            print(f"  {sid}: {scls.__name__}")
            
        # Check if our system was found
        if expected_id in discovered:
            print(f"🎉 Scene Detection Engine found with ID: {expected_id}")
            return True
        else:
            print(f"❌ Scene Detection Engine not found. Looking for ID: {expected_id}")
            # Check for partial matches
            for sid in discovered.keys():
                if 'scene' in sid.lower():
                    print(f"  Found similar: {sid}")
            return False
            
    except Exception as e:
        import traceback
        print(f"❌ Error: {e}")
        print("Full traceback:")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_discovery()
    if success:
        print("\n🎉 Discovery test PASSED!")
    else:
        print("\n❌ Discovery test FAILED!")