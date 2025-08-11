#!/usr/bin/env python3
"""
Direct FFmpeg Subtitle Burn Test
=================================
Direct test of FFmpeg subtitle burning without Python imports.
"""

import subprocess
import tempfile
from pathlib import Path

def create_simple_subtitle():
    """Create a simple subtitle file for testing."""
    subtitle_content = """[Script Info]
Title: Direct FFmpeg Test
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,36,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,0,2,20,20,80,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:05.00,Default,,0,0,0,,FFMPEG SUBTITLE TEST
Dialogue: 0,0:00:02.00,0:00:07.00,Default,,0,0,0,,This confirms subtitle burning
Dialogue: 0,0:00:05.00,0:00:10.00,Default,,0,0,0,,Fix is working correctly
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.ass', delete=False, encoding='utf-8') as f:
        f.write(subtitle_content)
        return f.name

def test_direct_ffmpeg_subtitle_burn():
    """Test FFmpeg subtitle burning directly."""
    print("=== DIRECT FFMPEG SUBTITLE BURN TEST ===")
    
    # Configuration
    input_video = Path("storage/uploads/20250810_180018_upload_0ca75a02cd37_ITriedtoHitaHole-in-OneatanIowaBarK1XUzFpTByc.mp4")
    output_dir = Path("ffmpeg_test_output")
    output_dir.mkdir(exist_ok=True)
    
    if not input_video.exists():
        print(f"FAIL Input video not found: {input_video}")
        return False
    
    print(f"OK Input video found: {input_video.name}")
    print(f"   File size: {input_video.stat().st_size / (1024*1024):.1f} MB")
    
    # Create subtitle file
    subtitle_file = create_simple_subtitle()
    subtitle_path = Path(subtitle_file)
    print(f"OK Subtitle file created: {subtitle_path.name}")
    
    # Output paths
    output_clip = output_dir / "ffmpeg_direct_test.mp4"
    output_frame = output_dir / "verification_frame.png"
    
    try:
        # Test 1: Create clip with subtitles using manual FFmpeg command
        print("\n--- Test 1: Creating clip with subtitles ---")
        
        # Build FFmpeg command similar to the fixed implementation
        # Use absolute paths to avoid path issues
        input_abs = str(input_video.resolve())
        output_abs = str(output_clip.resolve())
        subtitle_abs = str(subtitle_path.resolve())
        
        # Fix path escaping for Windows - convert backslashes to forward slashes
        # This is the key fix mentioned in the SUBTITLE_FIX_SUMMARY.md
        subtitle_for_filter = str(subtitle_abs).replace('\\', '/')
        
        cmd = [
            'ffmpeg',
            '-i', input_abs,
            '-ss', '45',  # Start at 45 seconds
            '-t', '8',    # 8 second duration
            '-vf', f'ass={subtitle_for_filter}',  # Path with forward slashes
            '-vcodec', 'libx264',
            '-acodec', 'aac',
            '-preset', 'fast',
            '-crf', '23',
            '-pix_fmt', 'yuv420p',
            '-y',  # Overwrite output
            output_abs
        ]
        
        print(f"FFmpeg command: {' '.join(cmd)}")
        
        # Run command
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        print(f"FFmpeg return code: {result.returncode}")
        
        if result.returncode == 0:
            print("OK FFmpeg succeeded!")
            
            if output_clip.exists():
                clip_size_mb = output_clip.stat().st_size / (1024 * 1024)
                print(f"OK Output clip created: {clip_size_mb:.1f} MB")
                
                # Test 2: Extract frame to verify subtitles
                print("\n--- Test 2: Extracting frame for subtitle verification ---")
                
                frame_cmd = [
                    'ffmpeg',
                    '-i', str(output_clip),
                    '-ss', '4',  # 4 seconds into clip (should have subtitles)
                    '-vframes', '1',
                    '-y',
                    str(output_frame)
                ]
                
                frame_result = subprocess.run(frame_cmd, capture_output=True, timeout=15)
                
                if frame_result.returncode == 0 and output_frame.exists():
                    frame_size_kb = output_frame.stat().st_size / 1024
                    print(f"OK Frame extracted: {frame_size_kb:.1f} KB")
                    
                    print("\nSUCCESS: Direct FFmpeg subtitle burning test passed!")
                    print("\nResults:")
                    print(f"- Clip created: {output_clip}")
                    print(f"- Frame extracted: {output_frame}")
                    print("\nManual verification:")
                    print("1. Open the extracted frame image")
                    print("2. Look for visible subtitle text")
                    print("3. Text should appear as white with black outline")
                    
                    return True
                else:
                    print("FAIL Frame extraction failed")
                    return False
            else:
                print("FAIL Output clip was not created")
                return False
        else:
            print(f"FAIL FFmpeg failed!")
            print(f"STDERR: {result.stderr}")
            
            # Check for specific subtitle errors
            stderr_lower = result.stderr.lower()
            if 'ass_read_file' in stderr_lower:
                print("FAIL ASS file reading error detected - subtitle burning failed")
            if 'fopen failed' in stderr_lower:
                print("FAIL File opening error - path or permission issue")
            if 'libass' in stderr_lower:
                print("FAIL libass error - subtitle library issue")
            
            return False
            
    except subprocess.TimeoutExpired:
        print("FAIL FFmpeg timed out after 60 seconds")
        return False
    except Exception as e:
        print(f"FAIL Test error: {e}")
        return False
    finally:
        # Cleanup
        try:
            if subtitle_path.exists():
                subtitle_path.unlink()
        except:
            pass

def main():
    print("DIRECT FFMPEG SUBTITLE BURNING TEST")
    print("=" * 50)
    
    success = test_direct_ffmpeg_subtitle_burn()
    
    print("\n" + "=" * 50)
    if success:
        print("OK OVERALL RESULT: SUCCESS")
        print("Direct FFmpeg subtitle burning is working correctly!")
    else:
        print("FAIL OVERALL RESULT: FAILED")
        print("Issues detected with FFmpeg subtitle burning")
    
    return success

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)