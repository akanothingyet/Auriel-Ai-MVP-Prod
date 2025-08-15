#!/usr/bin/env python3
"""
Test script to verify all AI systems can load without "Class not found" errors.
Tests the specific systems mentioned in the requirements.
"""

import sys
import os
import traceback
from pathlib import Path

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src" / "backend"))

def test_system_import(system_id, expected_class_name, module_path):
    """Test importing a specific system and instantiating its engine."""
    print(f"\n=== Testing System {system_id}: {expected_class_name} ===")
    
    try:
        # Add the system directory to the path
        system_dir = project_root / "src" / "backend" / "systems" / module_path
        sys.path.insert(0, str(system_dir))
        
        # Import the main engine module
        from main_engine import *
        
        # Try to find the expected class
        if expected_class_name in globals():
            engine_class = globals()[expected_class_name]
            print(f"✓ Found class: {expected_class_name}")
            
            # Try to instantiate the class
            engine_instance = engine_class()
            print(f"✓ Successfully instantiated: {engine_instance}")
            
            # Check if it has the required methods
            required_methods = ['_load_model', 'process']
            for method in required_methods:
                if hasattr(engine_instance, method):
                    print(f"✓ Has required method: {method}")
                else:
                    print(f"✗ Missing required method: {method}")
            
            # Try to call health_check if available
            if hasattr(engine_instance, 'health_check'):
                try:
                    health_result = engine_instance.health_check()
                    print(f"✓ Health check completed")
                except Exception as e:
                    print(f"⚠ Health check failed: {e}")
            
            return True
            
        else:
            print(f"✗ Class not found: {expected_class_name}")
            print(f"Available classes: {[name for name in globals() if not name.startswith('_')]}")
            return False
            
    except Exception as e:
        print(f"✗ Failed to import system {system_id}: {e}")
        print(f"Traceback: {traceback.format_exc()}")
        return False
    finally:
        # Remove the system directory from path
        if str(system_dir) in sys.path:
            sys.path.remove(str(system_dir))

def main():
    """Test all the specified AI systems."""
    print("Testing AI System Implementations")
    print("=================================")
    
    # Systems to test based on the requirements
    systems_to_test = [
        ("21", "AudioQualityEngine", "system_21_audio_quality"),
        ("22", "LoopDetectionEngine", "system_22_loop_detection"), 
        ("32", "MultimodalClipEngine", "system_32_multimodal_clip"),
        ("12", "StoryArcEngine", "system_12_story_arc"),
        ("17", "AdvancedTranscriptionEngine", "system_17_advanced_transcription"),
        ("26", "EditSuggestionEngine", "system_26_edit_suggestion"),
        ("27", "ViralIntelligenceEngine", "system_27_viral_intelligence"),
        ("40", "ExportOptimizationEngine", "system_40_export_optimization"),
    ]
    
    results = {}
    
    for system_id, class_name, module_path in systems_to_test:
        success = test_system_import(system_id, class_name, module_path)
        results[system_id] = success
    
    print(f"\n=== Test Results Summary ===")
    print(f"Total systems tested: {len(systems_to_test)}")
    
    successful = sum(results.values())
    failed = len(results) - successful
    
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    
    if failed > 0:
        print(f"\nFailed systems:")
        for system_id, success in results.items():
            if not success:
                print(f"  - System {system_id}")
    
    print(f"\nDetailed results:")
    for system_id, success in results.items():
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"  System {system_id}: {status}")
    
    return failed == 0

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)