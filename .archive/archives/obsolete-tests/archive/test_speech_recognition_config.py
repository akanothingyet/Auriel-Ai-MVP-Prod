#\!/usr/bin/env python3
"""
Test Speech Recognition Transcription Capture
"""

import logging
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def test_speech_recognition_system():
    """Test if Speech Recognition system produces real transcription data"""
    logger.info("🔍 Testing Speech Recognition system transcription...")
    
    try:
        from enhanced_ai_orchestrator import EnhancedAIOrchestrator
        
        # Initialize orchestrator
        orchestrator = EnhancedAIOrchestrator()
        
        # Get the Speech Recognition system
        speech_system = orchestrator.systems.get("Speech Recognition")
        if not speech_system:
            logger.error("❌ Speech Recognition system not found")
            return False
            
        logger.info(f"✅ Found Speech Recognition system")
        logger.info(f"Real AI available: {speech_system.real_ai_available}")
        
        # Check if it has contextual transcription enabled
        has_transcription = speech_system.real_ai_available.get("contextual_transcription", False)
        logger.info(f"Contextual transcription enabled: {has_transcription}")
        
        if has_transcription:
            logger.info("✅ Speech Recognition system should produce real transcription")
            logger.info("🔧 The fix should work when this system processes a valid video")
            return True
        else:
            logger.error("❌ Speech Recognition system does not have transcription enabled")
            return False
            
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def main():
    logger.info("🚀 Testing Speech Recognition Transcription Capture")
    logger.info("=" * 60)
    
    success = test_speech_recognition_system()
    
    logger.info("=" * 60)
    logger.info("📋 RESULTS:")
    
    if success:
        logger.info("✅ Speech Recognition system is properly configured")
        logger.info("✅ Fix should work - system will capture transcription when processing valid videos")
        logger.info("🔧 NEXT: Test with a valid video file to verify end-to-end flow")
    else:
        logger.info("❌ Speech Recognition system configuration issue")
        logger.info("🔧 Check system initialization and real AI availability")

if __name__ == "__main__":
    main()
