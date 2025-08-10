#!/usr/bin/env python3
"""
Simple test to verify AdvancedVideoProcessor extract_clip functionality
"""

import sys
import tempfile
import subprocess
from pathlib import Path

# Add src directory to path
current_dir = Path(__file__).parent
src_path = current_dir / 'src'
sys.path.insert(0, str(src_path))

def create_test_video():
    """Create a simple test video"""
    test_video_path = current_dir / "simple_test_video.mp4"
    
    try:
        # Create a simple 10-second test video
        cmd = [
            'ffmpeg', '-y',
            '-f', 'lavfi', '-i', 'testsrc=duration=10:size=640x480:rate=25',
            '-f', 'lavfi', '-i', 'sine=frequency=800:duration=10',
            '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '30',
            '-c:a', 'aac', '-b:a', '64k',
            str(test_video_path)
        ]
        
        print(f"Creating simple test video: {test_video_path}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0 and test_video_path.exists():
            print(f"Test video created: {test_video_path} ({test_video_path.stat().st_size:,} bytes)")
            return str(test_video_path)
        else:
            print(f"Failed to create test video: {result.stderr}")
            return None
            
    except Exception as e:
        print(f"Error creating test video: {e}")
        return None

def test_simple_clip_extraction():
    """Test the AdvancedVideoProcessor extract_clip method directly"""
    
    print("Simple Clip Extraction Test")
    print("=" * 30)
    
    # Create test video
    video_path = create_test_video()
    if not video_path:
        print("Could not create test video")
        return False
    
    try:
        # Import AdvancedVideoProcessor directly
        from backend.agents.ai_ml.video_processing.advanced_video_processor import AdvancedVideoProcessor
        
        # Initialize processor
        print("Initializing AdvancedVideoProcessor...")
        processor = AdvancedVideoProcessor(working_directory=str(current_dir / "test_output"))
        
        # Create output path
        output_path = current_dir / "test_output" / "test_clip.mp4"
        output_path.parent.mkdir(exist_ok=True)
        
        # Create a simple ASS subtitle file for testing
        subtitle_content = """[Script Info]
Title: Test Subtitles
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,60,&HFFFFFF,&H00FFD7,&H000000,&H80000000,1,0,0,0,100,100,0,0,1,2,2,2,40,40,100,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:05.00,Default,,0,0,0,,Test subtitle text
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.ass', delete=False, encoding='utf-8') as f:
            f.write(subtitle_content)
            subtitle_path = f.name
        
        print(f"Testing clip extraction...")
        print(f"Input: {video_path}")
        print(f"Output: {output_path}")
        print(f"Subtitle: {subtitle_path}")
        
        # Extract clip
        result = processor.extract_clip(
            input_path=video_path,
            output_path=str(output_path),
            start_time=2.0,
            duration=5.0,
            subtitle_file=subtitle_path,
            vertical_format=True
        )
        
        print(f"\n[RESULT] Success: {result.success}")
        if result.success:
            print(f"Output path: {result.output_path}")
            print(f"Processing time: {result.processing_time:.2f}s")
            print(f"File size: {result.compressed_size:,} bytes")
            print(f"Metadata: {result.metadata}")
            
            # Verify output file
            if Path(result.output_path).exists():
                actual_size = Path(result.output_path).stat().st_size
                print(f"✓ Output file exists: {actual_size:,} bytes")
                return True
            else:
                print("✗ Output file does not exist")
                return False
        else:
            print(f"Error: {result.error_message}")
            return False
    
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Cleanup
        try:
            if video_path and Path(video_path).exists():
                Path(video_path).unlink()
            if 'subtitle_path' in locals() and Path(subtitle_path).exists():
                Path(subtitle_path).unlink()
        except:
            pass

if __name__ == "__main__":
    success = test_simple_clip_extraction()
    if success:
        print("\n✓ Simple clip extraction test PASSED!")
    else:
        print("\n✗ Simple clip extraction test FAILED!")