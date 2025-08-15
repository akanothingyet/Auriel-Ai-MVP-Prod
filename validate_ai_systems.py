#!/usr/bin/env python3
"""
Validation script to check if AI systems can be imported and have correct class names.
"""

import sys
import os
from pathlib import Path

# Add project paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src" / "backend"))

def check_system(system_name, expected_classes):
    """Check if a system can be imported and has expected classes."""
    print(f"\n--- Checking {system_name} ---")
    
    try:
        system_path = project_root / "src" / "backend" / "systems" / system_name
        if not system_path.exists():
            print(f"❌ System directory not found: {system_path}")
            return False
        
        main_engine_path = system_path / "main_engine.py"
        if not main_engine_path.exists():
            print(f"❌ main_engine.py not found in: {system_path}")
            return False
        
        # Add system path temporarily
        original_path = sys.path.copy()
        sys.path.insert(0, str(system_path))
        
        try:
            # Import the main_engine module
            import importlib.util
            spec = importlib.util.spec_from_file_location("main_engine", main_engine_path)
            main_engine = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(main_engine)
            
            print(f"✅ Successfully imported main_engine.py")
            
            # Check for expected classes
            found_classes = []
            for class_name in expected_classes:
                if hasattr(main_engine, class_name):
                    found_classes.append(class_name)
                    print(f"✅ Found class: {class_name}")
                else:
                    print(f"❌ Missing class: {class_name}")
            
            # List all available classes for debugging
            all_classes = [name for name in dir(main_engine) 
                          if isinstance(getattr(main_engine, name), type) 
                          and not name.startswith('_')]
            
            if all_classes:
                print(f"📋 Available classes: {', '.join(all_classes)}")
            
            return len(found_classes) > 0
            
        finally:
            # Restore original path
            sys.path = original_path
            
    except Exception as e:
        print(f"❌ Error checking {system_name}: {e}")
        return False

def main():
    """Check all required AI systems."""
    print("🔍 AI Systems Validation")
    print("========================")
    
    systems_to_check = {
        "system_21_audio_quality": ["AudioQualityEngine", "AudioQualityAssessmentEngine"],
        "system_22_loop_detection": ["LoopDetectionEngine"],
        "system_32_multimodal_clip": ["MultimodalClipEngine"],
        "system_12_story_arc": ["StoryArcEngine"],
        "system_17_advanced_transcription": ["AdvancedTranscriptionEngine"],
        "system_26_edit_suggestion": ["EditSuggestionEngine"],
        "system_27_viral_intelligence": ["ViralIntelligenceEngine"],
        "system_40_export_optimization": ["ExportOptimizationEngine"],
    }
    
    results = {}
    
    for system_name, expected_classes in systems_to_check.items():
        success = check_system(system_name, expected_classes)
        results[system_name] = success
    
    print(f"\n📊 Summary")
    print("===========")
    
    passed = sum(results.values())
    total = len(results)
    
    print(f"✅ Passed: {passed}/{total}")
    
    if passed < total:
        print(f"❌ Failed: {total - passed}")
        for system, success in results.items():
            if not success:
                print(f"   - {system}")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    if success:
        print(f"\n🎉 All systems validated successfully!")
        exit(0)
    else:
        print(f"\n💥 Some systems failed validation!")
        exit(1)