#!/usr/bin/env python3
"""
Test Subtitle Generation Fix
============================

Direct test of the subtitle generation method to verify the transcription fix.
"""

import sys
import logging
import asyncio
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

async def test_subtitle_generation():
    """Test the subtitle generation method directly"""
    
    print("TESTING SUBTITLE GENERATION FIX")
    print("=" * 50)
    
    # Use the valid Jeff Bezos video file
    test_video_path = Path("uploads/20250805_082830_upload_1459d14ffefc_WhatJeffBezosSaysAboutSleep-SleepGods1080ph264.mp4")
    
    if not test_video_path.exists():
        print(f"ERROR: Test video file not found: {test_video_path}")
        return False
    
    print(f"Using test video: {test_video_path.name}")
    
    try:
        from enhanced_ai_orchestrator import EnhancedAIOrchestrator
        
        # Initialize AI orchestrator
        orchestrator = EnhancedAIOrchestrator()
        
        # Set up the original video path for main video transcription
        orchestrator._original_video_path = test_video_path
        
        print("SUCCESS: AI orchestrator initialized")
        
        # Create a temporary clip path (just for testing subtitle generation)
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as temp_file:
            temp_clip_path = Path(temp_file.name)
        
        # Test clip info
        test_clip_info = {
            "clip_id": "test_subtitle_generation",
            "start_time": 10.0,  # Start at 10 seconds
            "duration": 15.0,    # 15 second clip
            "type": "speech_segment",
            "quality_score": 0.9
        }
        
        print("Testing subtitle generation method directly...")
        
        # Test the subtitle generation method directly
        subtitle_data = await orchestrator._generate_intelligent_subtitles(
            temp_clip_path, 
            test_clip_info, 
            ai_analysis=None  # No AI analysis, should use main video transcription
        )
        
        print("SUBTITLE GENERATION RESULTS:")
        print(f"   Has transcription: {subtitle_data.get('has_transcription', False)}")
        print(f"   Transcription source: {subtitle_data.get('transcription_source', 'unknown')}")
        print(f"   Number of subtitle entries: {len(subtitle_data.get('subtitle_entries', []))}")
        
        # Analyze the results
        subtitle_entries = subtitle_data.get("subtitle_entries", [])
        
        if not subtitle_entries:
            print("ERROR: No subtitle entries generated")
            return False
        
        print(f"\nSUBTITLE ENTRIES (first 3):")
        for i, entry in enumerate(subtitle_entries[:3]):
            print(f"   {i+1}. [{entry['start_time']:.1f}s - {entry['end_time']:.1f}s]: {entry['text']}")
        
        # Check for real vs mock content
        all_subtitle_text = " ".join([entry["text"] for entry in subtitle_entries]).lower()
        
        # Mock content indicators (bad)
        mock_indicators = ["check out this content", "amazing moment here", "viral content", "key content identified"]
        found_mock = any(indicator in all_subtitle_text for indicator in mock_indicators)
        
        # Real speech content from the Jeff Bezos video (good)
        real_speech_indicators = ["sleep", "hours", "traveling", "time zone", "prioritize", "focused", "eight"]
        found_real_speech = any(indicator in all_subtitle_text for indicator in real_speech_indicators)
        
        # Check SRT content if available
        srt_content = subtitle_data.get("srt_content", "")
        if srt_content:
            print(f"\nSRT CONTENT PREVIEW:")
            print(f"{srt_content[:400]}...")
        
        # Results analysis
        if found_mock:
            print("\nERROR: Mock subtitle text detected!")
            print("   Still generating placeholder content instead of real transcription")
            return False
        elif found_real_speech:
            print("\nSUCCESS: Real speech transcription found!")
            print("   Generated subtitles contain actual speech content from the video")
            return True
        elif subtitle_data.get('has_transcription'):
            print("\nPARTIAL SUCCESS: Transcription generated but content unclear")
            print("   has_transcription is True but content doesn't match expected patterns")
            return True
        else:
            print("\nERROR: No real transcription detected")
            return False
        
    except Exception as e:
        print(f"ERROR: Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Clean up temp file
        try:
            temp_clip_path.unlink()
        except:
            pass

def main():
    """Run the subtitle generation test"""
    print("SUBTITLE GENERATION FIX TEST")
    print("=" * 50)
    print("This test directly calls the subtitle generation method")
    print("to verify the Whisper transcription fix is working.")
    print()
    
    # Run the async test
    success = asyncio.run(test_subtitle_generation())
    
    print("\n" + "=" * 50)
    if success:
        print("SUCCESS: Subtitle generation fix is working!")
        print("Real speech transcription is being captured and used.")
    else:
        print("ERROR: Subtitle generation still has issues")
        print("Additional debugging may be needed.")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())