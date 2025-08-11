#!/usr/bin/env python3
"""
Debug Clip Generation Issues
============================
"""

import sys
import os
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, 'src')

def debug_intake_system():
    """Debug the intelligent intake system."""
    try:
        from backend.agents.ai_ml.video_processing.intelligent_intake_system import IntelligentIntakeSystem
        
        print("Debugging Intelligent Intake System...")
        
        intake = IntelligentIntakeSystem()
        video_path = "test_video_30s.mp4"
        
        print(f"Testing with: {video_path}")
        
        # Test async analysis
        import asyncio
        async def test_intake():
            result = await intake.analyze_video_async(video_path)
            return result
        
        result = asyncio.run(test_intake())
        
        print(f"Intake analysis success: {result.get('success', False)}")
        
        if result.get('success'):
            analysis = result.get('analysis', {})
            print(f"Analysis keys: {list(analysis.keys())}")
            
            if 'video_metadata' in analysis:
                metadata = analysis['video_metadata']
                print(f"Metadata: {metadata}")
            
            if 'content_overview' in analysis:
                content = analysis['content_overview']
                print(f"Content: {content}")
                
            if 'recommendations' in analysis:
                recommendations = analysis['recommendations']
                print(f"Recommendations: {recommendations}")
        else:
            error = result.get('error', 'Unknown error')
            print(f"Intake analysis failed: {error}")
        
        return result
        
    except ImportError as e:
        print(f"IntelligentIntakeSystem not available: {e}")
        return None
    except Exception as e:
        print(f"Intake system error: {e}")
        import traceback
        traceback.print_exc()
        return None

def debug_advanced_processor():
    """Debug the advanced video processor."""
    try:
        from backend.agents.ai_ml.video_processing.advanced_video_processor import AdvancedVideoProcessor
        
        print("Debugging Advanced Video Processor...")
        
        processor = AdvancedVideoProcessor(".", max_workers=1)
        print("Advanced processor created")
        
        # Test simple method
        if hasattr(processor, 'get_info'):
            info = processor.get_info()
            print(f"Processor info: {info}")
        
        return True
        
    except ImportError as e:
        print(f"AdvancedVideoProcessor not available: {e}")
        return False
    except Exception as e:
        print(f"Advanced processor error: {e}")
        import traceback
        traceback.print_exc()
        return False

def debug_clip_identification():
    """Debug the clip identification process."""
    try:
        from backend.core.video_processor import VideoProcessor
        
        print("Debugging Clip Identification...")
        
        processor = VideoProcessor(max_workers=1)
        
        # Create fake scenes and analysis for testing
        fake_scenes = [
            {'start_time': 0, 'end_time': 10, 'duration': 10, 'change_magnitude': 50},
            {'start_time': 10, 'end_time': 20, 'duration': 10, 'change_magnitude': 40},
            {'start_time': 20, 'end_time': 30, 'duration': 10, 'change_magnitude': 30}
        ]
        
        fake_analysis = {
            'recommendations': {'suggested_target_duration': 15.0},
            'technical_analysis': {'video_quality': 0.8},
            'content_overview': {'motion_level': 'moderate', 'face_detection_confidence': 0.7}
        }
        
        fake_key_frames = []  # Empty for now
        
        clips = processor._identify_best_clips(fake_scenes, fake_key_frames, fake_analysis)
        
        print(f"Identified {len(clips)} clips:")
        for i, clip in enumerate(clips):
            print(f"  Clip {i+1}: {clip['start_time']:.1f}s-{clip['end_time']:.1f}s (score: {clip['viral_score']:.2f})")
        
        return clips
        
    except Exception as e:
        print(f"Clip identification debug failed: {e}")
        import traceback
        traceback.print_exc()
        return []

def debug_scene_detection_output():
    """Debug scene detection output."""
    try:
        from backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine
        
        print("Debugging Scene Detection Output...")
        
        engine = SceneDetectionEngine()
        
        # Speed optimizations
        engine.use_motion_detection = False
        engine.use_edge_detection = False
        engine.frame_skip = 5
        
        video_path = "test_video_30s.mp4"
        
        result = engine.process_video(video_path)
        
        print(f"Scene detection result keys: {list(result.keys())}")
        print(f"Total scenes: {result.get('total_scenes', 0)}")
        
        scenes = result.get('scenes', [])
        if scenes:
            print("Scene details:")
            for i, scene in enumerate(scenes[:3]):
                print(f"  Scene {i+1}: {scene}")
        else:
            print("No scenes found!")
        
        return result
        
    except Exception as e:
        print(f"Scene detection debug failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """Main debug runner."""
    print("Debugging Clip Generation Issues")
    print("=" * 40)
    
    # Change to project directory
    os.chdir(Path(__file__).parent)
    
    # Test 1: Intake System
    print("\n1. INTAKE SYSTEM DEBUG")
    intake_result = debug_intake_system()
    
    # Test 2: Advanced Processor
    print("\n2. ADVANCED PROCESSOR DEBUG")
    advanced_available = debug_advanced_processor()
    
    # Test 3: Clip Identification Logic
    print("\n3. CLIP IDENTIFICATION DEBUG")
    clips = debug_clip_identification()
    
    # Test 4: Scene Detection Output
    print("\n4. SCENE DETECTION DEBUG")
    scene_result = debug_scene_detection_output()
    
    # Summary
    print("\n" + "=" * 40)
    print("DEBUG SUMMARY")
    print("=" * 40)
    print(f"Intake System: {'OK' if intake_result and intake_result.get('success') else 'FAIL'}")
    print(f"Advanced Processor: {'OK' if advanced_available else 'FAIL'}")
    print(f"Clip Identification: {'OK' if clips else 'FAIL'} ({len(clips)} clips)")
    print(f"Scene Detection: {'OK' if scene_result else 'FAIL'}")
    
    if scene_result:
        scenes_count = scene_result.get('total_scenes', 0)
        print(f"Scenes detected: {scenes_count}")
    
    print("\nDebug completed!")

if __name__ == "__main__":
    main()