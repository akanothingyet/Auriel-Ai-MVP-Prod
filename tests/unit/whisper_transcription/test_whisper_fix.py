#!/usr/bin/env python3
"""
Test Whisper Fix - Verify transcription capture works
"""

import logging
import sys
import os
import asyncio
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

async def test_whisper_fix():
    """Test the Whisper fix with Speech Recognition fallback"""
    logger.info("🔍 Testing Whisper fix with Speech Recognition fallback...")
    
    try:
        from enhanced_ai_orchestrator import EnhancedAIOrchestrator
        
        # Initialize orchestrator
        orchestrator = EnhancedAIOrchestrator()
        
        # Create a small test video file using FFmpeg (if available)
        test_video = "test_video_fix.mp4"
        
        # Create a simple test video
        logger.info("🎬 Creating test video...")
        import subprocess
        
        # Create a 5-second silent video
        cmd = [
            "ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=duration=5:size=640x480:rate=30",
            "-f", "lavfi", "-i", "sine=frequency=1000:duration=5",
            "-c:v", "libx264", "-c:a", "aac", "-shortest", test_video
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            logger.warning("⚠️ Could not create test video with FFmpeg")
            logger.info("Using existing corrupted file to test error handling...")
            test_video = "uploads/test_video.mp4"
        else:
            logger.info(f"✅ Created test video: {test_video}")
        
        # Test the orchestrator processing
        logger.info("🚀 Testing video processing with Speech Recognition fallback...")
        
        # Process a small portion to test transcription capture
        result = await orchestrator.process_video(test_video)
        
        if result and result.get("success"):
            logger.info("✅ Video processing completed successfully")
            
            # Check if transcription was captured
            if hasattr(orchestrator, "_main_video_transcription") and orchestrator._main_video_transcription:
                logger.info("✅ Main video transcription was captured\!")
                logger.info(f"Text length: {len(orchestrator._main_video_transcription.get(text, ))}")
                logger.info(f"Segments: {len(orchestrator._main_video_transcription.get(segments, []))}")
                return True
            else:
                logger.warning("⚠️ Main video transcription was NOT captured")
                return False
        else:
            logger.error("❌ Video processing failed")
            return False
            
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

async def main():
    logger.info("🚀 Starting Whisper Fix Test")
    logger.info("=" * 50)
    
    success = await test_whisper_fix()
    
    logger.info("=" * 50)
    logger.info("📋 TEST RESULTS:")
    
    if success:
        logger.info("✅ Whisper fix is working correctly\!")
        logger.info("✅ Speech Recognition system transcription capture is functional")
    else:
        logger.info("❌ Whisper fix needs more work")
        logger.info("🔧 Check if Speech Recognition system is producing real transcription data")

if __name__ == "__main__":
    asyncio.run(main())
