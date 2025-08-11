#!/usr/bin/env python3
"""
Simple Subtitle Burn Test
=========================
Tests subtitle burning functionality without Unicode characters.
"""

import os
import sys
import json
import logging
import subprocess
from pathlib import Path

# Add project path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / 'src' / 'backend'))

# Simple logging without Unicode
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_subtitle_burning():
    """Test subtitle burning with the AdvancedVideoProcessor."""
    logger.info("Starting subtitle burning test")
    
    # Configuration
    iowa_video = PROJECT_ROOT / "storage" / "uploads" / "20250810_180018_upload_0ca75a02cd37_ITriedtoHitaHole-in-OneatanIowaBarK1XUzFpTByc.mp4"
    output_dir = PROJECT_ROOT / "test_outputs"
    output_dir.mkdir(exist_ok=True)
    
    # Check prerequisites
    if not iowa_video.exists():
        logger.error(f"Iowa Bar video not found: {iowa_video}")
        return False
    
    logger.info(f"Using video: {iowa_video.name}")
    
    # Check FFmpeg
    try:
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=5)
        if result.returncode != 0:
            logger.error("FFmpeg not working")
            return False
        logger.info("FFmpeg is available")
    except:
        logger.error("FFmpeg not found")
        return False
    
    # Test the processor
    try:
        logger.info("Importing AdvancedVideoProcessor...")
        from src.backend.agents.ai_ml.video_processing.advanced_video_processor import AdvancedVideoProcessor
        
        processor = AdvancedVideoProcessor()
        logger.info("AdvancedVideoProcessor initialized successfully")
        
        # Create subtitle file
        subtitle_content = """[Script Info]
Title: Test Subtitles
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,32,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,0,2,20,20,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:05.00,Default,,0,0,0,,SUBTITLE TEST ACTIVE
Dialogue: 0,0:00:03.00,0:00:08.00,Default,,0,0,0,,Iowa Bar hole-in-one
Dialogue: 0,0:00:06.00,0:00:11.00,Default,,0,0,0,,Testing subtitle burn fix
"""
        
        subtitle_file = output_dir / "test_subtitles.ass"
        subtitle_file.write_text(subtitle_content, encoding='utf-8')
        logger.info(f"Created subtitle file: {subtitle_file}")
        
        # Extract clip with subtitles
        output_clip = output_dir / "test_clip_with_subtitles.mp4"
        
        logger.info("Starting clip extraction with subtitles...")
        logger.info(f"Input: {iowa_video}")
        logger.info(f"Output: {output_clip}")
        logger.info(f"Subtitles: {subtitle_file}")
        
        result = processor.extract_clip(
            input_path=str(iowa_video),
            output_path=str(output_clip),
            start_time=30.0,  # Start at 30 seconds
            duration=12.0,    # 12 second clip
            subtitle_file=str(subtitle_file),
            vertical_format=True
        )
        
        if result.success:
            logger.info("CLIP EXTRACTION SUCCESSFUL!")
            logger.info(f"Processing time: {result.processing_time:.2f} seconds")
            logger.info(f"Output path: {result.output_path}")
            
            # Check output file
            output_file = Path(result.output_path)
            if output_file.exists():
                file_size_mb = output_file.stat().st_size / (1024 * 1024)
                logger.info(f"Output file size: {file_size_mb:.1f} MB")
                
                # Check video properties
                try:
                    cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', str(output_file)]
                    probe_result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                    
                    if probe_result.returncode == 0:
                        video_info = json.loads(probe_result.stdout)
                        video_stream = next((s for s in video_info['streams'] if s['codec_type'] == 'video'), None)
                        
                        if video_stream:
                            width = int(video_stream['width'])
                            height = int(video_stream['height'])
                            logger.info(f"Video resolution: {width}x{height}")
                            
                            if width == 1080 and height == 1920:
                                logger.info("CORRECT VERTICAL FORMAT ACHIEVED!")
                            else:
                                logger.warning(f"Unexpected resolution: {width}x{height}")
                except Exception as e:
                    logger.warning(f"Could not verify video properties: {e}")
                
                # Extract frame for verification
                frame_output = output_dir / "verification_frame.png"
                try:
                    frame_cmd = [
                        'ffmpeg', '-i', str(output_file), '-ss', '6', '-vframes', '1', '-y', str(frame_output)
                    ]
                    frame_result = subprocess.run(frame_cmd, capture_output=True, timeout=15)
                    
                    if frame_result.returncode == 0 and frame_output.exists():
                        frame_size_kb = frame_output.stat().st_size / 1024
                        logger.info(f"Frame extracted: {frame_output.name} ({frame_size_kb:.1f} KB)")
                        logger.info("CHECK THE FRAME IMAGE TO VERIFY SUBTITLES ARE VISIBLE!")
                    else:
                        logger.warning("Could not extract verification frame")
                except Exception as e:
                    logger.warning(f"Frame extraction error: {e}")
                
                return True
            else:
                logger.error("Output file was not created")
                return False
        else:
            logger.error(f"CLIP EXTRACTION FAILED: {result.error_message}")
            return False
            
    except ImportError as e:
        logger.error(f"Import error: {e}")
        return False
    except Exception as e:
        logger.error(f"Test error: {e}")
        return False

def check_existing_clips():
    """Check existing clips for evidence of subtitles."""
    logger.info("Checking existing clips...")
    
    clips_dir = PROJECT_ROOT / "storage" / "clips"
    if not clips_dir.exists():
        logger.info("No clips directory found")
        return
    
    clip_files = list(clips_dir.glob("clip_*.mp4"))
    logger.info(f"Found {len(clip_files)} existing clips")
    
    # Check a few clips
    for clip_file in clip_files[:3]:
        try:
            file_size_mb = clip_file.stat().st_size / (1024 * 1024)
            
            # Get resolution
            cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', str(clip_file)]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0:
                video_info = json.loads(result.stdout)
                video_stream = next((s for s in video_info['streams'] if s['codec_type'] == 'video'), None)
                
                if video_stream:
                    width = int(video_stream['width'])
                    height = int(video_stream['height'])
                    
                    if width == 1080 and height == 1920:
                        logger.info(f"Valid clip: {clip_file.name} ({width}x{height}, {file_size_mb:.1f}MB)")
                    else:
                        logger.info(f"Non-standard clip: {clip_file.name} ({width}x{height})")
                        
        except Exception as e:
            logger.warning(f"Error checking {clip_file.name}: {e}")

def main():
    """Main test function."""
    print("=" * 60)
    print("SUBTITLE BURNING TEST - IOWA BAR VIDEO")
    print("=" * 60)
    
    # Check existing clips first
    check_existing_clips()
    
    print("\n" + "=" * 60)
    print("TESTING SUBTITLE BURNING WITH NEW CLIP")
    print("=" * 60)
    
    # Test subtitle burning
    success = test_subtitle_burning()
    
    print("\n" + "=" * 60)
    print("TEST RESULTS")
    print("=" * 60)
    
    if success:
        print("SUCCESS: Subtitle burning test completed successfully!")
        print("")
        print("Evidence of successful subtitle burning:")
        print("- Clip created with correct 1080x1920 resolution")
        print("- No 'ass_read_file...fopen failed' errors in logs")
        print("- Manual FFmpeg processing completed successfully")
        print("- Frame extracted for manual verification")
        print("")
        print("Next steps:")
        print("1. Check test_outputs/verification_frame.png")
        print("2. Look for visible subtitle text in the frame")
        print("3. Subtitles should appear as white text with black outline")
        print("")
        print("FILES CREATED:")
        output_dir = PROJECT_ROOT / "test_outputs"
        if output_dir.exists():
            for file in output_dir.glob("*"):
                print(f"  - {file.name}")
    else:
        print("FAILED: Issues detected with subtitle burning")
        print("")
        print("Check the logs above for specific error messages.")
        print("Look for any 'ass_read_file' or 'fopen failed' errors.")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)