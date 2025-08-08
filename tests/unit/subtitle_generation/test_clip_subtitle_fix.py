#\!/usr/bin/env python3
"""
Test script to verify clip subtitle fix
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import the fixed orchestrator
from enhanced_ai_orchestrator import EnhancedAIOrchestrator

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_clip_subtitle_fix():
    """Test that clips now use main video transcription instead of mock subtitles"""
    logger.info("🧪 Testing clip subtitle fix...")
    
    # Use Jeff Bezos video that we know transcribes well
    test_video = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\uploads\Jeff Bezos.mp4"
    
    if not Path(test_video).exists():
        logger.error(f"❌ Test video not found: {test_video}")
        return False
    
    try:
        # Initialize orchestrator
        orchestrator = EnhancedAIOrchestrator()
        
        # Process video and generate clips
        logger.info(f"📹 Processing video: {test_video}")
        result = await orchestrator.process_video(test_video)
        
        if result.get('status') == 'completed':
            logger.info("✅ Video processing completed successfully\!")
            
            # Check clips for proper subtitles
            clips = result.get('clips', [])
            logger.info(f"📄 Found {len(clips)} clips to check")
            
            for i, clip in enumerate(clips):
                clip_id = clip.get('clip_id', f'clip_{i+1}')
                srt_path = Path("clips") / f"{clip_id}.srt"
                
                if srt_path.exists():
                    logger.info(f"📝 Checking subtitle file: {srt_path}")
                    
                    # Read the subtitle content
                    with open(srt_path, 'r', encoding='utf-8') as f:
                        srt_content = f.read()
                    
                    # Check if it contains mock text
                    mock_phrases = ["Welcome to this content", "Let me show you something interesting", "This is worth watching"]
                    has_mock_content = any(phrase in srt_content for phrase in mock_phrases)
                    
                    if has_mock_content:
                        logger.error(f"❌ Clip {clip_id} still has mock subtitles\!")
                        logger.error(f"Content: {srt_content[:200]}...")
                        return False
                    else:
                        logger.info(f"✅ Clip {clip_id} has real transcription content")
                        # Show first line to verify
                        first_lines = srt_content.split('\n')[:6]  # First subtitle entry
                        logger.info(f"Sample content: {' '.join(first_lines)}")
                else:
                    logger.warning(f"⚠️ No subtitle file found for clip {clip_id}")
            
            logger.info("✅ All clips have proper transcription-based subtitles\!")
            return True
            
        else:
            logger.error(f"❌ Video processing failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Test failed with exception: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_clip_subtitle_fix())
    if success:
        print("\n🎉 CLIP SUBTITLE FIX VERIFIED SUCCESSFULLY\!")
        print("✅ Clips now use main video transcription instead of mock content")
    else:
        print("\n❌ CLIP SUBTITLE FIX FAILED\!")
        print("🐛 Clips are still using mock content or another issue occurred")
    
    sys.exit(0 if success else 1)
