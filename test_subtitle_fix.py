#!/usr/bin/env python3
"""
Test script to verify subtitle burning fix in advanced_video_processor.py
"""

import os
import sys
import tempfile
import logging
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent / 'src' / 'backend'))

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def create_test_ass_subtitle():
    """Create a test ASS subtitle file"""
    ass_content = """[Script Info]
Title: Test Subtitles
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,20,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,2,0,2,10,10,10,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:05.00,Default,,0,0,0,,Test subtitle line 1
Dialogue: 0,0:00:02.00,0:00:07.00,Default,,0,0,0,,Test subtitle line 2
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.ass', delete=False, encoding='utf-8') as f:
        f.write(ass_content)
        return f.name

def test_subtitle_burning():
    """Test the subtitle burning functionality"""
    try:
        from agents.ai_ml.video_processing.advanced_video_processor import AdvancedVideoProcessor
        
        logger.info("Testing subtitle burning fix...")
        
        # Initialize processor
        processor = AdvancedVideoProcessor()
        logger.info("Advanced video processor initialized")
        
        # Create test subtitle file
        subtitle_path = create_test_ass_subtitle()
        logger.info(f"Created test subtitle file: {subtitle_path}")
        
        # Use the actual Iowa Bar video
        input_video = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\storage\uploads\20250810_180018_upload_0ca75a02cd37_ITriedtoHitaHole-in-OneatanIowaBarK1XUzFpTByc.mp4"
        
        if not Path(input_video).exists():
            logger.warning(f"Test video not found: {input_video}")
            logger.info("Please update the input_video path in the script to point to a real video file")
            return False
        
        # Output path
        output_dir = Path(__file__).parent / "test_outputs"
        output_dir.mkdir(exist_ok=True)
        output_video = output_dir / "test_clip_with_subtitles.mp4"
        
        # Extract clip with subtitles
        logger.info("Extracting clip with subtitles...")
        result = processor.extract_clip(
            input_path=str(input_video),
            output_path=str(output_video),
            start_time=0.0,
            duration=10.0,
            subtitle_file=subtitle_path,
            vertical_format=True
        )
        
        if result.success:
            logger.info(f"✅ Clip extracted successfully with subtitles: {result.output_path}")
            logger.info(f"Processing time: {result.processing_time:.2f}s")
            logger.info(f"File size: {result.compressed_size:,} bytes")
            
            # Verify output file exists and has content
            if Path(result.output_path).exists() and Path(result.output_path).stat().st_size > 1000:
                logger.info("✅ Output file created and has reasonable size")
                return True
            else:
                logger.error("❌ Output file missing or too small")
                return False
        else:
            logger.error(f"❌ Clip extraction failed: {result.error_message}")
            return False
            
    except ImportError as e:
        logger.error(f"Import error: {e}")
        logger.info("Make sure you're running this from the correct directory and dependencies are installed")
        return False
    except Exception as e:
        logger.error(f"Test failed with error: {e}")
        return False
    finally:
        # Cleanup
        try:
            if 'subtitle_path' in locals() and Path(subtitle_path).exists():
                Path(subtitle_path).unlink()
                logger.info("Cleaned up test subtitle file")
        except Exception as e:
            logger.warning(f"Failed to cleanup subtitle file: {e}")

def main():
    """Main test function"""
    logger.info("=== Auriel AI Subtitle Burning Fix Test ===")
    
    success = test_subtitle_burning()
    
    if success:
        logger.info("🎉 All tests passed! Subtitle burning should now work correctly.")
    else:
        logger.error("❌ Tests failed. Please check the logs above for issues.")
        sys.exit(1)

if __name__ == "__main__":
    main()