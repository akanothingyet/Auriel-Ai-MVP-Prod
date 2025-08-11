#!/usr/bin/env python3
"""
Test the fixed subtitle path escaping and generate a working clip
"""

import os
import sys
import tempfile
import logging
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

# Set up logging to see all details
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def create_test_subtitle():
    """Create a proper ASS subtitle file with karaoke effects"""
    ass_content = """[Script Info]
Title: Test Karaoke Subtitles
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,32,&H00FFFF00,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,2,2,2,10,10,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:01.00,0:00:05.00,Default,,0,0,0,,This is a test subtitle
Dialogue: 0,0:00:05.00,0:00:10.00,Default,,0,0,0,,With proper escaping fixed!
Dialogue: 0,0:00:10.00,0:00:15.00,Default,,0,0,0,,No more excessive backslashes
"""
    return ass_content

def test_clip_generation():
    """Test clip generation with the fixed subtitle escaping"""
    try:
        from backend.agents.ai_ml.video_processing.advanced_video_processor import AdvancedVideoProcessor
        
        logger.info("=== Testing Fixed Subtitle Path Escaping ===")
        
        # Initialize processor
        processor = AdvancedVideoProcessor()
        logger.info("✅ Advanced video processor initialized")
        
        # Look for the test video file mentioned in the issue
        test_video_path = Path("I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4")
        
        # Check various possible locations
        possible_locations = [
            Path.cwd() / "I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4",
            Path.cwd() / "storage" / "uploads" / "I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4",
            Path.cwd() / "videos" / "I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4",
            Path("C:\\Users\\Tony\\Downloads") / "I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4",
        ]
        
        input_video = None
        for location in possible_locations:
            if location.exists():
                input_video = str(location)
                logger.info(f"✅ Found test video at: {input_video}")
                break
        
        if not input_video:
            logger.warning("❌ Test video not found in expected locations:")
            for loc in possible_locations:
                logger.warning(f"   - {loc}")
            
            # Create a fallback test using a color video
            logger.info("Creating a test color video for testing...")
            
            # Create test video with ffmpeg
            test_video_dir = Path("test_outputs")
            test_video_dir.mkdir(exist_ok=True)
            test_video_path = test_video_dir / "test_input.mp4"
            
            import subprocess
            cmd = [
                'ffmpeg', '-y',
                '-f', 'lavfi', 
                '-i', 'color=c=blue:s=1920x1080:d=20',
                '-f', 'lavfi',
                '-i', 'sine=frequency=440:duration=20',
                '-c:v', 'libx264',
                '-c:a', 'aac',
                '-shortest',
                str(test_video_path)
            ]
            
            try:
                subprocess.run(cmd, check=True, capture_output=True)
                input_video = str(test_video_path)
                logger.info(f"✅ Created test video: {input_video}")
            except Exception as e:
                logger.error(f"❌ Failed to create test video: {e}")
                return False
        
        # Create subtitle file in storage/clips directory (matching production)
        clips_dir = Path("storage/clips")
        clips_dir.mkdir(parents=True, exist_ok=True)
        
        subtitle_file = clips_dir / "subtitle_mtgfk71r.ass"  # Same name from the error
        with open(subtitle_file, 'w', encoding='utf-8') as f:
            f.write(create_test_subtitle())
        
        logger.info(f"✅ Created subtitle file: {subtitle_file}")
        logger.info(f"Absolute subtitle path: {subtitle_file.resolve()}")
        
        # Create output path
        output_file = clips_dir / "test_clip_fixed.mp4"
        
        logger.info(f"Output will be: {output_file}")
        logger.info(f"Absolute output path: {output_file.resolve()}")
        
        # Extract clip with subtitles using the fixed processor
        logger.info("🚀 Extracting clip with fixed subtitle escaping...")
        
        result = processor.extract_clip(
            input_path=input_video,
            output_path=str(output_file),
            start_time=0.0,
            duration=15.0,  # 15 second clip
            subtitle_file=str(subtitle_file),
            vertical_format=True  # TikTok style 1080x1920
        )
        
        if result.success:
            logger.info("🎉 SUCCESS! Clip generated with subtitles!")
            logger.info(f"✅ Output path: {result.output_path}")
            logger.info(f"✅ Processing time: {result.processing_time:.2f} seconds")
            logger.info(f"✅ File size: {result.compressed_size:,} bytes")
            logger.info(f"✅ Resolution: {result.metadata.get('resolution', 'unknown')}")
            logger.info(f"✅ Vertical format: {result.metadata.get('vertical_format', False)}")
            logger.info(f"✅ GPU accelerated: {result.metadata.get('gpu_accelerated', False)}")
            
            # Verify the file exists and has reasonable size
            output_path = Path(result.output_path)
            if output_path.exists():
                file_size = output_path.stat().st_size
                if file_size > 100000:  # At least 100KB for a 15 second clip
                    logger.info(f"✅ Output file verification passed ({file_size:,} bytes)")
                    
                    # Try to get video info to confirm it's a valid video
                    try:
                        video_info = processor.get_video_info(str(output_path))
                        if video_info:
                            logger.info(f"✅ Video validation passed:")
                            logger.info(f"   Duration: {video_info.get('duration', 'unknown')}s")
                            if 'video' in video_info:
                                width = video_info['video'].get('width', 0)
                                height = video_info['video'].get('height', 0)
                                logger.info(f"   Resolution: {width}x{height}")
                                if width == 1080 and height == 1920:
                                    logger.info("✅ Perfect! 9:16 vertical format confirmed")
                                
                    except Exception as e:
                        logger.warning(f"Could not validate video info: {e}")
                    
                    logger.info("🎯 SUBTITLE PATH ESCAPING FIX CONFIRMED WORKING!")
                    return True
                else:
                    logger.error(f"❌ Output file too small: {file_size} bytes")
                    return False
            else:
                logger.error("❌ Output file was not created")
                return False
        else:
            logger.error(f"❌ Clip extraction failed: {result.error_message}")
            return False
            
    except ImportError as e:
        logger.error(f"❌ Import error: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False
    finally:
        # Keep subtitle file for inspection but clean up test video if we created it
        try:
            if 'test_video_path' in locals() and Path(test_video_path).exists():
                Path(test_video_path).unlink()
                logger.info("Cleaned up test input video")
        except:
            pass

def main():
    """Main test function"""
    logger.info("🔧 CRITICAL SUBTITLE PATH ESCAPING FIX TEST")
    logger.info("Testing the fix for excessive backslash escaping in ffmpeg-python")
    
    success = test_clip_generation()
    
    if success:
        logger.info("🎉 SUCCESS! The subtitle path escaping fix is working!")
        logger.info("✅ Clips should now generate with burned-in subtitles")
        logger.info("🎯 Production video processing should now work correctly")
    else:
        logger.error("❌ FAILED! The fix did not resolve the issue")
        sys.exit(1)

if __name__ == "__main__":
    main()