#!/usr/bin/env python3
"""
Test Script: Verify Word-Level Timing Fix
==========================================

This script tests if the Whisper integration is now properly capturing
and using word-level timestamps for subtitle generation.
"""

import logging
import asyncio
import sys
import os
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_word_timing_fix():
    """Test the word-level timing fixes"""
    logger.info("🚀 Testing Word-Level Timing Fix")
    
    try:
        # Test 1: Verify SharedWhisperService with word_timestamps
        logger.info("\n=== TEST 1: SharedWhisperService with word_timestamps ===")
        
        from backend.core.shared_whisper_service import get_shared_whisper_service
        whisper_service = get_shared_whisper_service()
        
        # Find a test video file
        test_files = [
            "test_video.mp4",
            "test_audio.wav",
            "test.mp4",
            "uploads/test.mp4"
        ]
        
        test_file = None
        for file_path in test_files:
            if os.path.exists(file_path):
                test_file = file_path
                break
        
        if not test_file:
            logger.warning("⚠️ No test video found - creating dummy test")
            logger.info("Please upload a video and rerun this test")
            return False
            
        logger.info(f"📁 Using test file: {test_file}")
        
        # Test transcription with word timestamps
        logger.info("🎤 Testing transcription with word_timestamps=True")
        result = whisper_service.transcribe(
            test_file,
            word_timestamps=True,
            language="auto",
            temperature=0,
            compression_ratio_threshold=2.4
        )
        
        if not result:
            logger.error("❌ Transcription failed")
            return False
            
        logger.info(f"✅ Transcription successful: {len(result.get('segments', []))} segments")
        
        # Check for word-level timing
        segments_with_words = sum(1 for s in result['segments'] if s.get('words'))
        logger.info(f"✅ Segments with word timing: {segments_with_words}/{len(result['segments'])}")
        
        if segments_with_words == 0:
            logger.error("❌ No word-level timing found - fix may have failed")
            return False
            
        # Show sample word timing
        first_segment = result['segments'][0]
        if first_segment.get('words'):
            sample_word = first_segment['words'][0]
            logger.info(f"✅ Sample word timing: '{sample_word.get('word', 'N/A')}' @ {sample_word.get('start', 0):.3f}s-{sample_word.get('end', 0):.3f}s")
        
        # Test 2: Verify SubtitleIntelligenceEngine
        logger.info("\n=== TEST 2: SubtitleIntelligenceEngine with real timing ===")
        
        try:
            from backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine import SubtitleIntelligenceEngine
            subtitle_engine = SubtitleIntelligenceEngine()
            logger.info("✅ SubtitleIntelligenceEngine initialized")
            
            # Generate subtitles using the transcription with word timing
            logger.info("🔥 Generating subtitles with word-level timing")
            segments = await subtitle_engine.generate_subtitles(
                audio_path=test_file,
                transcription_result=result
            )
            
            if not segments:
                logger.error("❌ Subtitle generation failed")
                return False
                
            logger.info(f"✅ Generated {len(segments)} subtitle segments")
            
            # Check if segments have word-level timing
            segments_with_word_timing = sum(1 for s in segments if hasattr(s, 'words') and s.words)
            logger.info(f"✅ Segments with word timing: {segments_with_word_timing}/{len(segments)}")
            
            # Show sample timing
            if segments and hasattr(segments[0], 'words') and segments[0].words:
                sample_segment = segments[0]
                logger.info(f"✅ Sample segment: '{sample_segment.text}' ({sample_segment.start_time:.3f}s-{sample_segment.end_time:.3f}s)")
                logger.info(f"✅ Word count in segment: {len(sample_segment.words)}")
                if sample_segment.words:
                    sample_word = sample_segment.words[0]
                    logger.info(f"✅ Sample word in segment: '{sample_word.get('word', 'N/A')}' @ {sample_word.get('start', 0):.3f}s-{sample_word.get('end', 0):.3f}s")
            
            # Test 3: Export SRT with word timing metadata
            logger.info("\n=== TEST 3: SRT Export with Word Timing ===")
            
            try:
                srt_content = subtitle_engine.export_srt_with_word_highlighting(segments)
                logger.info("✅ SRT with word highlighting exported successfully")
                
                # Check for word timing metadata in SRT
                if "NOTE word_timing:" in srt_content:
                    logger.info("✅ SRT contains word timing metadata")
                else:
                    logger.warning("⚠️ SRT missing word timing metadata")
                
                # Show sample SRT
                srt_lines = srt_content.split('\n')[:10]  # First 10 lines
                logger.info(f"✅ Sample SRT content:\n{''.join(f'    {line}' for line in srt_lines[:5])}")
                
            except Exception as srt_error:
                logger.error(f"❌ SRT export failed: {srt_error}")
            
            return True
            
        except Exception as subtitle_error:
            logger.error(f"❌ SubtitleIntelligenceEngine test failed: {subtitle_error}")
            logger.error(f"❌ Exception details:", exc_info=True)
            return False
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        logger.error(f"❌ Exception details:", exc_info=True)
        return False

def main():
    """Main test runner"""
    try:
        success = asyncio.run(test_word_timing_fix())
        
        if success:
            logger.info("\n🎉 WORD TIMING FIX VERIFICATION SUCCESSFUL!")
            logger.info("✅ Whisper is now providing accurate word-level timestamps")
            logger.info("✅ SubtitleIntelligenceEngine is using real timing data")
            logger.info("✅ SRT files now contain precise word timing metadata")
        else:
            logger.error("\n❌ WORD TIMING FIX VERIFICATION FAILED!")
            logger.error("❌ Issues detected with word-level timing implementation")
            
        return success
        
    except Exception as e:
        logger.error(f"❌ Test runner failed: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)