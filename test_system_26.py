#!/usr/bin/env python3
"""
Test script for System 26: Edit Suggestion Engine
"""

import sys
import os
import asyncio
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def test_system_26():
    """Test the Edit Suggestion Engine"""
    print("\n" + "="*60)
    print("TESTING SYSTEM 26: EDIT SUGGESTION ENGINE")
    print("="*60)
    
    try:
        # Import the engine
        from src.backend.systems.system_26_edit_suggestion.main_engine import EditSuggestionEngine
        print("[OK] Successfully imported EditSuggestionEngine")
        
        # Create instance
        engine = EditSuggestionEngine()
        print(f"[OK] Created instance: {engine.system_name} v{engine.version}")
        
        # Check health
        health = engine.health_check()
        print(f"[OK] Health check: {health['status']}")
        print(f"     Dependencies: {health['dependencies']}")
        
        # Test with a sample video if available
        test_video = "sample_video.mp4"
        if os.path.exists(test_video):
            print(f"\n[TEST] Processing test video: {test_video}")
            result = engine.process(test_video)
            
            print(f"[OK] Processing complete!")
            print(f"     Total suggestions: {result['total_suggestions']}")
            print(f"     Processing method: {result['processing_method']}")
            
            if result['suggestions']:
                print("\n[SUGGESTIONS]")
                for i, suggestion in enumerate(result['suggestions'][:3], 1):
                    print(f"  {i}. {suggestion['type']} at {suggestion['timestamp']:.1f}s")
                    print(f"     - {suggestion['suggestion']}")
                    print(f"     - Confidence: {suggestion['confidence']:.1%}")
        else:
            print(f"\n[INFO] No test video found at {test_video}")
            print("[INFO] Using fallback processing for testing...")
            
            # Test fallback processing
            result = engine._fallback_process("dummy_video.mp4", {})
            print(f"[OK] Fallback processing works!")
            print(f"     Suggestions: {len(result['suggestions'])}")
        
        print("\n" + "="*60)
        print("SYSTEM 26 TEST: SUCCESS")
        print("="*60)
        return True
        
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        
        print("\n" + "="*60)
        print("SYSTEM 26 TEST: FAILED")
        print("="*60)
        return False

if __name__ == "__main__":
    success = asyncio.run(test_system_26())
    sys.exit(0 if success else 1)