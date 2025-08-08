#\!/usr/bin/env python3
"""
Debug script to identify subtitle generation issues
"""

import sys
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

sys.path.append('.')

def debug_subtitle_issue():
    """Debug why subtitles are showing as mock instead of real transcription"""
    
    print("=== SUBTITLE DEBUG ANALYSIS ===")
    
    # Test 1: Check Whisper availability
    print("\n1. Testing Whisper Service...")
    try:
        from backend.core.shared_whisper_service import get_shared_whisper_service, WHISPER_AVAILABLE
        print(f"   Whisper Available: {WHISPER_AVAILABLE}")
        
        if WHISPER_AVAILABLE:
            service = get_shared_whisper_service()
            status = service.get_status()
            print(f"   Service Status: {status}")
            
            if not status['loaded']:
                success = service.initialize('tiny')
                print(f"   Initialization: {success}")
                if success:
                    new_status = service.get_status()
                    print(f"   Final Status: {new_status}")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    # Test 2: Check AI Orchestrator transcription storage
    print("\n2. Testing AI Orchestrator transcription handling...")
    try:
        from enhanced_ai_orchestrator import EnhancedAIOrchestrator
        orchestrator = EnhancedAIOrchestrator()
        
        # Check if transcription attributes exist
        has_main_transcription = hasattr(orchestrator, '_main_video_transcription')
        print(f"   Has _main_video_transcription: {has_main_transcription}")
        
        if has_main_transcription:
            print(f"   Current value: {orchestrator._main_video_transcription}")
        
        has_original_path = hasattr(orchestrator, '_original_video_path')
        print(f"   Has _original_video_path: {has_original_path}")
        
        if has_original_path:
            print(f"   Current value: {orchestrator._original_video_path}")
            
    except Exception as e:
        print(f"   ERROR: {e}")
    
    # Test 3: Simulate subtitle generation with mock data
    print("\n3. Testing subtitle generation logic...")
    try:
        # Mock transcription data
        mock_transcription = {
            "success": True,
            "text": "This is a test transcription with multiple segments",
            "segments": [
                {"start": 1.0, "end": 3.0, "text": "This is a test"},
                {"start": 3.5, "end": 6.0, "text": "transcription with multiple"},
                {"start": 6.5, "end": 8.0, "text": "segments"}
            ]
        }
        
        # Mock clip info
        clip_info = {
            "clip_id": "test_clip_001",
            "duration": 5.0,
            "start_time": 2.0  # Clip starts at 2 seconds into main video
        }
        
        print(f"   Mock transcription segments: {len(mock_transcription['segments'])}")
        print(f"   Clip timeframe: {clip_info['start_time']}s to {clip_info['start_time'] + clip_info['duration']}s")
        
        # Extract relevant segments (simulate the logic from _generate_intelligent_subtitles)
        relevant_segments = []
        clip_start_time = clip_info["start_time"]
        clip_duration = clip_info["duration"]
        clip_end_time = clip_start_time + clip_duration
        
        for segment in mock_transcription["segments"]:
            segment_start = segment.get("start", 0)
            segment_end = segment.get("end", segment_start + 1)
            segment_text = segment.get("text", "").strip()
            
            print(f"   Checking segment: '{segment_text}' ({segment_start}s-{segment_end}s)")
            
            # Check if segment overlaps with clip timeframe
            if segment_end > clip_start_time and segment_start < clip_end_time:
                overlap_start = max(segment_start, clip_start_time)
                overlap_end = min(segment_end, clip_end_time)
                
                clip_relative_start = overlap_start - clip_start_time
                clip_relative_end = overlap_end - clip_start_time
                
                clip_relative_start = max(0, clip_relative_start)
                clip_relative_end = min(clip_duration, clip_relative_end)
                
                if clip_relative_end > clip_relative_start and segment_text:
                    subtitle_entry = {
                        "start_time": clip_relative_start,
                        "end_time": clip_relative_end,
                        "text": segment_text
                    }
                    relevant_segments.append(subtitle_entry)
                    print(f"     -> INCLUDED: {subtitle_entry}")
                else:
                    print(f"     -> EXCLUDED: Invalid timing or empty text")
            else:
                print(f"     -> EXCLUDED: No overlap")
        
        print(f"   Final relevant segments: {len(relevant_segments)}")
        
        if relevant_segments:
            print("   SUCCESS: Would generate real subtitles")
            has_transcription = True
        else:
            print("   ISSUE: No relevant segments found - would fall back to mock")
            has_transcription = False
            
        print(f"   has_transcription would be: {has_transcription}")
        
    except Exception as e:
        print(f"   ERROR: {e}")
        
    print("\n=== DEBUG ANALYSIS COMPLETE ===")

if __name__ == "__main__":
    debug_subtitle_issue()
EOF < /dev/null
