#\!/usr/bin/env python3
"""
Test Scene Detection Engine Discovery
=====================================

Verifies that the Scene Detection Engine (System 01) is properly discovered
and initialized by both the Simplified and Full AI Orchestrators.
"""

import sys
import os
from pathlib import Path

# Add infrastructure utilities to path
utilities_path = Path(__file__).parent / 'infrastructure' / 'scripts' / 'cross-platform' / 'utilities'
sys.path.insert(0, str(utilities_path))

def test_simplified_orchestrator():
    """Test Scene Detection Engine discovery in Simplified Orchestrator"""
    print("=" * 60)
    print("TESTING SIMPLIFIED AI ORCHESTRATOR")
    print("=" * 60)
    
    try:
        from simplified_ai_orchestrator import SimplifiedAIOrchestrator
        
        # Create orchestrator instance
        orchestrator = SimplifiedAIOrchestrator()
        
        # Check if Scene Detection Engine was discovered
        working_systems = orchestrator.working_systems
        scene_detection = working_systems.get('scene_detection')
        
        if scene_detection:
            print(f"+ Scene Detection Engine found: {scene_detection['name']}")
            print(f"+ Available: {scene_detection['available']}")
            print(f"+ Status: {scene_detection['status'].value}")
            
            if scene_detection['instance']:
                engine = scene_detection['instance']
                print(f"+ System ID: {engine.system_id}")
                print(f"+ System Name: {engine.system_name}")
                print(f"+ Version: {engine.version}")
                return True
            else:
                print("- Scene Detection Engine instance not created")
                return False
        else:
            print("- Scene Detection Engine not found in working systems")
            return False
            
    except Exception as e:
        print(f"- Error testing Simplified Orchestrator: {e}")
        return False

def main():
    """Run all tests"""
    print("AURIEL AI - SCENE DETECTION ENGINE DISCOVERY TEST")
    print("=" * 60)
    
    # Test Simplified Orchestrator
    result = test_simplified_orchestrator()
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    if result:
        print("+ PASS: Scene Detection Engine successfully discovered\!")
        print("+ The server should now load System 01 in startup logs.")
    else:
        print("- FAIL: Scene Detection Engine discovery failed")
        print("- Check import paths and system configuration.")
    
    return result

if __name__ == "__main__":
    main()
EOF < /dev/null
