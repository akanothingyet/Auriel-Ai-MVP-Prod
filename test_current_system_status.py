#!/usr/bin/env python3
"""Test current status of all 52 AI systems."""

import sys
import os
import importlib
from pathlib import Path

# Add src to path
sys.path.insert(0, 'src')

def test_system_loading():
    """Test which AI systems can actually be loaded."""
    
    results = {
        'total': 0,
        'loaded': 0,
        'failed': 0,
        'using_mock': 0,
        'details': {}
    }
    
    # Check all 52 systems
    for i in range(1, 53):
        system_id = f"{i:02d}"
        system_name = f"system_{system_id}"
        
        # Map to actual system names
        system_map = {
            "01": "scene_detection",
            "02": "object_detection", 
            "03": "motion_tracking",
            "04": "action_recognition",
            "05": "face_recognition",
            "06": "emotion_detection",
            "07": "text_extraction",
            "08": "color_analysis",
            "09": "scene_motion",
            "10": "pattern_recognition",
            "11": "synchronized_pattern",
            "12": "story_arc",
            "13": "audio_analysis",
            "14": "music_recognition",
            "15": "speech_analysis",
            "16": "music_copyright",
            "17": "advanced_transcription",
            "18": "audio_intelligence",
            "19": "advanced_audio",
            "20": "music_speech_separator",
            "21": "audio_quality",
            "22": "loop_detection",
            "23": "viral_prediction",
            "24": "trend_analysis",
            "25": "quality_scoring",
            "26": "edit_suggestion",
            "27": "viral_intelligence",
            "28": "quality_prediction",
            "29": "platform_intelligence",
            "30": "duration_intelligence",
            "31": "competitive_intelligence",
            "32": "multimodal_clip",
            "33": "caption_hook",
            "34": "scene_classification",
            "35": "thumbnail_generator",
            "36": "brand_detection",
            "37": "color_grading",
            "38": "content_creation",
            "39": "video_processing",
            "40": "export_optimization",
            "41": "hashtag_intelligence",
            "42": "trend_prediction",
            "43": "posting_time_optimization",
            "44": "real_time_trend_surfing",
            "45": "content_moderation",
            "46": "trend_analysis_engine",
            "47": "engagement_prediction",
            "48": "auto_editing",
            "49": "performance_analytics",
            "50": "ab_testing",
            "51": "performance_optimization",
            "52": "quality_assurance"
        }
        
        results['total'] += 1
        system_dir_name = f"system_{system_id}_{system_map.get(system_id, 'unknown')}"
        
        try:
            # Try to import the system
            module_path = f"src.backend.systems.{system_dir_name}.main_engine"
            module = importlib.import_module(module_path)
            
            # Check if it has the expected engine class
            engine_classes = [
                name for name in dir(module) 
                if name.endswith('Engine') and not name.startswith('_')
            ]
            
            if engine_classes:
                # Try to instantiate
                engine_class = getattr(module, engine_classes[0])
                
                # Check if it's a mock engine
                if 'Mock' in engine_class.__name__ or hasattr(engine_class, '_is_mock'):
                    results['using_mock'] += 1
                    results['details'][system_id] = f"Mock: {engine_class.__name__}"
                else:
                    results['loaded'] += 1
                    results['details'][system_id] = f"Real: {engine_class.__name__}"
            else:
                results['failed'] += 1
                results['details'][system_id] = "No engine class found"
                
        except ImportError as e:
            results['failed'] += 1
            results['details'][system_id] = f"Import error: {str(e)}"
        except Exception as e:
            results['failed'] += 1
            results['details'][system_id] = f"Error: {str(e)}"
    
    return results

def main():
    print("=" * 60)
    print("AURIEL AI - 52 SYSTEMS STATUS CHECK")
    print("=" * 60)
    
    results = test_system_loading()
    
    print(f"\nSUMMARY:")
    print(f"  Total Systems: {results['total']}")
    print(f"  Successfully Loaded: {results['loaded']}")
    print(f"  Using Mock Engines: {results['using_mock']}")
    print(f"  Failed to Load: {results['failed']}")
    print(f"  Success Rate: {(results['loaded'] / results['total'] * 100):.1f}%")
    
    if results['failed'] > 0:
        print(f"\nFAILED SYSTEMS ({results['failed']}):")
        for system_id, error in results['details'].items():
            if "error" in error.lower() or "No engine" in error:
                print(f"  System {system_id}: {error}")
    
    if results['using_mock'] > 0:
        print(f"\nMOCK SYSTEMS ({results['using_mock']}):")
        for system_id, status in results['details'].items():
            if "Mock" in status:
                print(f"  System {system_id}: {status}")
    
    print(f"\nREAL AI SYSTEMS ({results['loaded']}):")
    real_count = 0
    for system_id, status in results['details'].items():
        if "Real:" in status:
            real_count += 1
            if real_count <= 10:  # Show first 10
                print(f"  System {system_id}: {status}")
    if real_count > 10:
        print(f"  ... and {real_count - 10} more")
    
    # Return success if we have at least 67% real systems
    success_threshold = 0.67
    success_rate = results['loaded'] / results['total']
    
    print(f"\n{'=' * 60}")
    if success_rate >= success_threshold:
        print(f"✓ SUCCESS: {success_rate * 100:.1f}% of systems using real AI")
    else:
        print(f"✗ NEEDS WORK: Only {success_rate * 100:.1f}% using real AI (target: 67%)")
    print(f"{'=' * 60}")
    
    return 0 if success_rate >= success_threshold else 1

if __name__ == "__main__":
    sys.exit(main())