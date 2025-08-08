#\!/usr/bin/env python3
"""
Debug Pre-transcription Process
"""

import logging
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def test_pre_transcription():
    """Test the pre-transcription process"""
    logger.info("🔍 Testing pre-transcription process...")
    
    try:
        from backend.core.shared_whisper_service import get_shared_whisper_service
        
        whisper_service = get_shared_whisper_service()
        
        # Check if we have any video files to test with
        sample_paths = [
            "uploads/test_video.mp4",
            "uploads/sample.mp4", 
            "test_video.mp4",
            "test_file.txt"  # This should fail
        ]
        
        test_file = None
        for path in sample_paths:
            if os.path.exists(path):
                test_file = path
                logger.info(f"Found test file: {path}")
                break
                
        if not test_file:
            logger.warning("⚠️ No sample files found for transcription test")
            # Create a dummy file for testing error handling
            with open("dummy_test.txt", "w") as f:
                f.write("This is a test file")
            test_file = "dummy_test.txt"
            
        logger.info(f"🎤 Testing pre-transcription on: {test_file}")
        
        # Initialize if needed
        init_success = whisper_service.initialize()
        if not init_success:
            logger.error("❌ Failed to initialize Whisper service")
            return False
            
        # Try transcription
        transcription_result = whisper_service.transcribe(test_file)
        
        if transcription_result and transcription_result.get("text") and transcription_result.get("segments"):
            logger.info("✅ Pre-transcription would SUCCEED")
            text_len = len(transcription_result["text"])
            segments_len = len(transcription_result["segments"])
            sample_text = transcription_result["text"][:100]
            logger.info(f"Text length: {text_len}")
            logger.info(f"Segments: {segments_len}")
            logger.info(f"Sample text: '{sample_text}...'")
            return True
        else:
            logger.warning("⚠️ Pre-transcription would FAIL - no usable content")
            logger.info(f"Result: {transcription_result}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Pre-transcription ERROR: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def main():
    logger.info("🚀 Starting Pre-transcription Debug")
    logger.info("=" * 50)
    
    success = test_pre_transcription()
    
    logger.info("=" * 50)
    logger.info("📋 DIAGNOSIS:")
    
    if success:
        logger.info("✅ Pre-transcription process works correctly")
        logger.info("🔧 Issue might be elsewhere in the flow")
    else:
        logger.info("❌ Pre-transcription process is FAILING")
        logger.info("🔧 This is why _main_video_transcription is None")
        logger.info("🔧 Clips fall back to mock data because no real transcription available")

if __name__ == "__main__":
    main()
