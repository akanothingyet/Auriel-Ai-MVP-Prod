#!/usr/bin/env python3
"""
Test System 13: Audio Analysis Engine
"""

import sys
import json
from pathlib import Path

# Add src directory to path
src_path = Path(__file__).parent / 'src'
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

def test_system_13():
    """Test System 13 Audio Analysis Engine"""
    print("\n" + "="*60)
    print("Testing System 13: Audio Analysis Engine")
    print("="*60)
    
    try:
        # Import the engine directly
        from backend.systems.system_13_audio_analysis.main_engine import AudioAnalysisEngine
        
        # Create instance
        engine = AudioAnalysisEngine()
        
        # Perform health check
        health = engine.health_check()
        
        print("\nHealth Check Results:")
        print(json.dumps(health, indent=2))
        
        # Check if healthy
        if health['status'] == 'healthy':
            print("\n[SUCCESS] System 13 is healthy and ready!")
            print(f"  - System ID: {health['system_id']}")
            print(f"  - Name: {health['system_name']}")
            print(f"  - Version: {health['version']}")
            print(f"  - GPU Required: {health['requires_gpu']}")
            print(f"  - Dependencies: {health['dependencies']}")
            return True
        else:
            print(f"\n[WARNING] System 13 status: {health['status']}")
            return False
            
    except Exception as e:
        print(f"\n[ERROR] Failed to test System 13: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_system_13()
    sys.exit(0 if success else 1)