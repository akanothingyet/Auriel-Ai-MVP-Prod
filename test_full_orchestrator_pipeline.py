#!/usr/bin/env python3
"""
Full Orchestrator Pipeline Test
===============================

Tests the complete video pipeline orchestrator with all AI systems
including object detection, scene detection, whisper transcription, etc.
"""

import os
import sys
import logging
import time
import asyncio
from pathlib import Path

# Add src to path for imports
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_full_orchestrator_pipeline():
    """Test the complete orchestrator pipeline"""
    
    print("="*70)
    print("FULL ORCHESTRATOR PIPELINE TEST")
    print("="*70)
    
    # Test video path - use a shorter segment for testing
    video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
    
    print(f"Test video: {os.path.basename(video_path)}")
    print(f"Video exists: {os.path.exists(video_path)}")
    
    if not os.path.exists(video_path):
        print("[ERROR] Test video file not found!")
        return False
    
    # Step 1: Import Video Pipeline Orchestrator
    print("\n" + "-"*50)
    print("STEP 1: Import Video Pipeline Orchestrator")
    print("-"*50)
    
    try:
        from backend.core.video_pipeline_orchestrator import VideoPipelineOrchestrator
        print("[SUCCESS] Successfully imported VideoPipelineOrchestrator")
    except ImportError as e:
        print(f"[ERROR] Failed to import VideoPipelineOrchestrator: {e}")
        return False
    
    # Step 2: Initialize Orchestrator
    print("\n" + "-"*50)
    print("STEP 2: Initialize Orchestrator")
    print("-"*50)
    
    try:
        orchestrator = VideoPipelineOrchestrator(
            working_directory="./test_pipeline_output",
            max_workers=4
        )
        print("[SUCCESS] Orchestrator initialized")
        print(f"   Working Directory: {orchestrator.working_dir}")
        print(f"   Max Workers: {orchestrator.max_workers}")
    except Exception as e:
        print(f"[ERROR] Failed to initialize orchestrator: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Step 3: Discover Available Systems
    print("\n" + "-"*50)
    print("STEP 3: Discover Available AI Systems")
    print("-"*50)
    
    try:
        available_systems = await orchestrator._discover_available_systems()
        print(f"[SUCCESS] Discovered {len(available_systems)} AI systems")
        
        for system_id, system_data in available_systems.items():
            tier = system_data.get('tier', 'unknown')
            capabilities = system_data.get('capabilities', [])
            print(f"   - {system_id}: {tier} tier, {len(capabilities)} capabilities")
            
    except Exception as e:
        print(f"[ERROR] Failed to discover systems: {e}")
        available_systems = {}
    
    # Step 4: Test Individual Systems
    print("\n" + "-"*50)
    print("STEP 4: Test Key Individual Systems")
    print("-"*50)
    
    systems_tested = 0
    systems_passed = 0
    
    # Test Object Detection Engine directly
    try:
        from backend.agents.ai_ml.video_analysis.object_detection.object_detection_engine import ObjectDetectionEngine
        obj_engine = ObjectDetectionEngine()
        health = obj_engine.health_check()
        if health.get('status') == 'ready':
            print("[SUCCESS] Object Detection Engine - Ready")
            systems_passed += 1
        else:
            print("[WARNING] Object Detection Engine - Not Ready")
        systems_tested += 1
    except Exception as e:
        print(f"[ERROR] Object Detection Engine: {e}")
        systems_tested += 1
    
    # Test Scene Detection Engine directly
    try:
        from backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine
        scene_engine = SceneDetectionEngine()
        health = scene_engine.health_check()
        if health.get('healthy', False):
            print("[SUCCESS] Scene Detection Engine - Ready")
            systems_passed += 1
        else:
            print("[WARNING] Scene Detection Engine - Not Ready")
        systems_tested += 1
    except Exception as e:
        print(f"[ERROR] Scene Detection Engine: {e}")
        systems_tested += 1
    
    print(f"\nIndividual System Test Results: {systems_passed}/{systems_tested} systems ready")
    
    # Step 5: Process Short Video Segment
    print("\n" + "-"*50)
    print("STEP 5: Process Video Through Pipeline")
    print("-"*50)
    
    # Define progress callback
    def progress_callback(message, percent, systems_completed, clips_generated):
        print(f"   Progress: {percent:.1f}% - {message} (Systems: {systems_completed}, Clips: {clips_generated})")
    
    try:
        print(f"Processing video through complete pipeline...")
        start_time = time.time()
        
        # Process with limited options for faster testing
        options = {
            'max_clips': 3,  # Limit to 3 clips for testing
            'quality': 'fast',
            'timeout': 300  # 5 minute timeout
        }
        
        result = await orchestrator.process_video_complete(
            video_path=video_path,
            options=options,
            progress_callback=progress_callback
        )
        
        processing_time = time.time() - start_time
        print(f"\n[SUCCESS] Pipeline processing completed in {processing_time:.2f}s")
        
        # Analyze results
        print(f"\nPIPELINE RESULTS:")
        print(f"   Video ID: {result.video_id}")
        print(f"   Success: {result.success}")
        print(f"   Total Processing Time: {result.total_processing_time:.2f}s")
        print(f"   AI Systems Used: {len(result.ai_systems_used)}")
        print(f"   Systems Successful: {result.systems_successful}")
        print(f"   Systems Failed: {result.systems_failed}")
        print(f"   Clips Generated: {len(result.clips_generated)}")
        print(f"   Edit Decisions: {len(result.edit_decisions)}")
        print(f"   Viral Score: {result.viral_score:.2f}")
        
        # Show AI system contributions
        if result.ai_contributions:
            print(f"\n   AI SYSTEM CONTRIBUTIONS:")
            for system_id, contrib in result.ai_contributions.items():
                status = "SUCCESS" if contrib.success else "FAILED"
                print(f"     {system_id}: {status} (confidence: {contrib.confidence:.2f}, "
                      f"time: {contrib.processing_time:.2f}s)")
        
        # Show generated clips
        if result.clips_generated:
            print(f"\n   GENERATED CLIPS:")
            for i, clip in enumerate(result.clips_generated):
                print(f"     Clip {i+1}: {clip.get('start_time', 0):.1f}s-{clip.get('end_time', 0):.1f}s "
                      f"(viral score: {clip.get('viral_score', 0):.2f})")
                print(f"                Output: {os.path.basename(clip.get('output_path', 'unknown'))}")
        
        # Show errors if any
        if result.error_summary:
            print(f"\n   ERRORS:")
            for error in result.error_summary:
                print(f"     - {error}")
        
        return result.success
        
    except Exception as e:
        print(f"[ERROR] Pipeline processing failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Cleanup orchestrator
        try:
            await orchestrator.shutdown()
            print("\n[SUCCESS] Orchestrator shutdown complete")
        except Exception as e:
            print(f"[WARNING] Orchestrator shutdown error: {e}")

def main():
    """Main test function"""
    try:
        success = asyncio.run(test_full_orchestrator_pipeline())
        
        print("\n" + "="*70)
        print("FULL PIPELINE TEST SUMMARY")
        print("="*70)
        
        if success:
            print("[SUCCESS] Full orchestrator pipeline test completed successfully!")
            print("- All key systems are functional")
            print("- Video processing pipeline works end-to-end")
            print("- AI systems can coordinate through orchestrator")
            return True
        else:
            print("[FAILURE] Full orchestrator pipeline test failed!")
            print("- Some systems may not be working correctly")
            print("- Check individual system logs for details")
            return False
            
    except Exception as e:
        print(f"[ERROR] Test execution failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)