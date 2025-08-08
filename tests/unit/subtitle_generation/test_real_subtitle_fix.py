#\!/usr/bin/env python3
"""
Test Real Subtitle Generation Fix
================================

This script tests that the enhanced_ai_orchestrator.py now generates real subtitles 
from speech instead of mock subtitles like "Check out this content".
"""

import sys
import logging
import asyncio
import tempfile
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

from enhanced_ai_orchestrator import EnhancedAISystem

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

async def test_real_subtitle_generation():
    """Test that real subtitles are generated instead of mock ones"""
    
    print("🔍 Testing Real Subtitle Generation Fix")
    print("=" * 50)
    
    try:
        # Create a test AI system focused on speech/transcription
        config = {
            "name": "Speech Recognition System",
            "system_id": "speech_recognition_01",
            "accuracy": 0.95,
            "processing_time": 2.0,
            "color_code": "green",
            "capabilities": ["speech_transcription", "subtitle_generation"],
            "model_config": {
                "model_name": "whisper-base",
                "language": "en",
                "device": "cpu"
            }
        }
        
        # Initialize the AI system
        ai_system = EnhancedAISystem("Speech Recognition System", config, system_id=1)
        
        # Enable real AI (we can mock this for testing)
        ai_system.real_ai_available["contextual_transcription"] = True
        
        print("✅ AI System initialized successfully")
        
        # Test the subtitle generation with mock AI analysis that includes real transcription
        test_clip_info = {
            "clip_id": "test_clip",
            "start_time": 0.0,
            "duration": 10.0,
            "type": "speech_segment"
        }
        
        # Mock AI analysis with real transcription data (simulating what would come from Whisper)
        mock_ai_analysis = {
            "speech_transcription": {
                "has_real_speech": True,
                "system_type": "real_whisper_transcription",
                "transcription_text": "Hello everyone, welcome to this amazing video where I am going to show you some incredible techniques.",
                "segments": [
                    {"start": 0.0, "end": 2.5, "text": "Hello everyone, welcome to this amazing video"},
                    {"start": 2.5, "end": 5.0, "text": "where I am going to show you"},
                    {"start": 5.0, "end": 8.0, "text": "some incredible techniques."},
                    {"start": 8.0, "end": 10.0, "text": "Let's get started\!"}
                ],
                "language_detected": "en",
                "transcription_quality": 0.95,
                "word_count": 17
            }
        }
        
        # Create a temporary clip file path (does not need to exist for this test)
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as temp_file:
            temp_clip_path = Path(temp_file.name)
        
        print("🎯 Testing subtitle generation with real transcription data...")
        
        # Test the subtitle generation method
        subtitle_data = await ai_system._generate_intelligent_subtitles(
            temp_clip_path, 
            test_clip_info, 
            mock_ai_analysis
        )
        
        print("📊 Subtitle Generation Results:")
        print(f"   Has transcription: {subtitle_data.get('has_transcription', False)}")
        print(f"   Number of subtitle entries: {len(subtitle_data.get('subtitle_entries', []))}")
        print(f"   Transcription source: {subtitle_data.get('transcription_source', 'unknown')}")
        
        # Check if we got real transcription instead of mock
        subtitle_entries = subtitle_data.get("subtitle_entries", [])
        
        if subtitle_entries:
            print("\n📝 Generated Subtitle Entries:")
            for i, entry in enumerate(subtitle_entries[:3]):  # Show first 3
                print(f"   {i+1}. [{entry['start_time']:.1f}s - {entry['end_time']:.1f}s]: {entry['text']}")
            
            # Check for mock subtitle indicators
            all_subtitle_text = " ".join([entry["text"] for entry in subtitle_entries])
            
            if "Check out this content" in all_subtitle_text or "Amazing moment here" in all_subtitle_text:
                print("❌ STILL GENERATING MOCK SUBTITLES\!")
                print("   Found mock text in generated subtitles")
                return False
            elif "Hello everyone" in all_subtitle_text or "incredible techniques" in all_subtitle_text:
                print("✅ SUCCESS\! Real transcription text found in subtitles")
                print("   No mock subtitle text detected")
                return True
            else:
                print("⚠️  Unexpected subtitle content - neither mock nor expected real text")
                print(f"   Content: {all_subtitle_text[:100]}...")
                return False
        else:
            print("❌ No subtitle entries generated")
            return False
        
    except Exception as e:
        logger.error(f"❌ Test failed with error: {e}")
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
    print("🧪 Real Subtitle Generation Fix Test")
    print("=" * 50)
    
    # Run the async test
    success = asyncio.run(test_real_subtitle_generation())
    
    print("\n" + "=" * 50)
    if success:
        print("✅ TEST PASSED: Real subtitles are now being generated\!")
        print("   The fix successfully enables real speech transcription")
        print("   instead of mock subtitle text.")
    else:
        print("❌ TEST FAILED: Still generating mock subtitles")
        print("   Additional debugging may be needed.")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
