#!/usr/bin/env python3
"""
Debug script to test subtitle path escaping issues with ffmpeg-python
"""

import os
import sys
import tempfile
import logging
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent / 'src' / 'backend'))

# Set up logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_subtitle_path_escaping():
    """Test different ways of handling subtitle paths"""
    try:
        import ffmpeg
        
        # Create test subtitle file in storage/clips directory (matching production)
        clips_dir = Path("storage/clips")
        clips_dir.mkdir(parents=True, exist_ok=True)
        
        subtitle_file = clips_dir / "subtitle_mtgfk71r.ass"
        
        # Create a test subtitle
        ass_content = """[Script Info]
Title: Test
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,20,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,2,0,2,10,10,10,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:05.00,Default,,0,0,0,,Test subtitle
"""
        with open(subtitle_file, 'w', encoding='utf-8') as f:
            f.write(ass_content)
        
        logger.info(f"Created test subtitle file: {subtitle_file}")
        logger.info(f"Absolute path: {subtitle_file.resolve()}")
        
        # Test different path formats
        test_paths = [
            str(subtitle_file),                          # Raw Path object
            str(subtitle_file.resolve()),                # Absolute path
            str(subtitle_file).replace('\\', '/'),       # Forward slashes
            str(subtitle_file.resolve()).replace('\\', '/'),  # Absolute with forward slashes
        ]
        
        for i, path in enumerate(test_paths):
            logger.info(f"\nTesting path format {i+1}: {path}")
            
            try:
                # Create a test input stream
                input_stream = ffmpeg.input('color=size=1920x1080:duration=5', f='lavfi')
                
                # Try to apply ass filter with this path
                video_stream = ffmpeg.filter(input_stream, 'ass', path)
                
                # Compile the command to see what ffmpeg-python generates
                output = ffmpeg.output(video_stream, 'test_out.mp4', vcodec='libx264', t=5)
                cmd = ffmpeg.compile(output)
                
                logger.info(f"Generated FFmpeg command: {' '.join(cmd)}")
                
                # Look for the ass filter in the command
                cmd_str = ' '.join(cmd)
                if 'ass=' in cmd_str:
                    # Extract just the ass filter part
                    ass_part = [part for part in cmd if 'ass=' in part]
                    logger.info(f"ASS filter part: {ass_part}")
                
            except Exception as e:
                logger.error(f"Failed to compile command with path {path}: {e}")
        
        # Clean up
        subtitle_file.unlink()
        
    except Exception as e:
        logger.error(f"Test failed: {e}")

def main():
    logger.info("=== Subtitle Path Escaping Debug ===")
    test_subtitle_path_escaping()

if __name__ == "__main__":
    main()