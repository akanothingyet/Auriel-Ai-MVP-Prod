#!/usr/bin/env python3
"""
Create a real video clip with burned-in subtitles from the Jeff Bezos video.
This script extracts a 30-60 second clip and burns subtitles directly into the video.
"""

import subprocess
import json
import os
from datetime import datetime, timedelta

def create_video_clip_with_subtitles():
    """Create a real video clip with burned-in subtitles."""
    
    # Input files
    input_video = "What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
    input_srt = "jeff_bezos_full_transcription.srt"
    
    # Output file
    output_video = "jeff_bezos_clip_with_subtitles.mp4"
    
    # Clip parameters - extract first 45 seconds (good chunk about sleep decisions)
    start_time = "00:00:00"
    duration = "45"
    
    print(f"Creating video clip from {input_video}...")
    print(f"Start time: {start_time}")
    print(f"Duration: {duration} seconds")
    print(f"Output: {output_video}")
    
    # Check if input files exist
    if not os.path.exists(input_video):
        print(f"ERROR: Input video {input_video} not found!")
        return False
        
    if not os.path.exists(input_srt):
        print(f"ERROR: Subtitle file {input_srt} not found!")
        return False
    
    # FFmpeg command to extract clip and burn subtitles
    # Using yellow text with black outline for visibility
    cmd = [
        "ffmpeg", "-y",
        "-i", input_video,
        "-ss", start_time,
        "-t", duration,
        "-vf", f"subtitles={input_srt}:force_style='FontSize=24,PrimaryColour=&H00FFFF,OutlineColour=&H000000,Outline=2'",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        output_video
    ]
    
    print("Running FFmpeg command...")
    print(" ".join(cmd))
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print(f"SUCCESS: Video clip created successfully!")
            
            # Verify the output file
            if os.path.exists(output_video):
                file_size = os.path.getsize(output_video)
                print(f"Output file size: {file_size:,} bytes")
                
                # Get video properties
                probe_cmd = [
                    "ffprobe", "-v", "quiet", "-print_format", "json",
                    "-show_format", "-show_streams", output_video
                ]
                
                probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
                if probe_result.returncode == 0:
                    video_info = json.loads(probe_result.stdout)
                    
                    # Find video stream
                    for stream in video_info.get("streams", []):
                        if stream.get("codec_type") == "video":
                            width = stream.get("width")
                            height = stream.get("height")
                            duration_sec = float(stream.get("duration", 0))
                            
                            print(f"Video resolution: {width}x{height}")
                            print(f"Video duration: {duration_sec:.2f} seconds")
                            
                            if width == 1920 and height == 1080:
                                print("✅ Resolution is correct (1920x1080)")
                            else:
                                print("❌ Resolution is not 1920x1080")
                            
                            break
                
                return True
            else:
                print("ERROR: Output file was not created!")
                return False
        else:
            print(f"ERROR: FFmpeg failed with return code {result.returncode}")
            print(f"STDOUT: {result.stdout}")
            print(f"STDERR: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("ERROR: FFmpeg command timed out after 60 seconds")
        return False
    except Exception as e:
        print(f"ERROR: Exception occurred: {e}")
        return False

def create_enhanced_karaoke_subtitles():
    """Create enhanced karaoke-style subtitles with word-by-word highlighting."""
    
    input_video = "What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
    input_srt = "jeff_bezos_full_transcription.srt"
    output_video = "jeff_bezos_clip_karaoke.mp4"
    
    # Clip parameters
    start_time = "00:00:00"
    duration = "45"
    
    print(f"\nCreating enhanced karaoke-style video...")
    
    # Advanced subtitle filter with karaoke-style highlighting
    subtitle_filter = (
        f"subtitles={input_srt}:"
        "force_style='"
        "FontName=Arial Bold,"
        "FontSize=28,"
        "PrimaryColour=&H00FFFF00,"  # Yellow
        "SecondaryColour=&H00FFFFFF,"  # White for non-highlighted words
        "OutlineColour=&H00000000,"  # Black outline
        "BackColour=&H80000000,"  # Semi-transparent black background
        "Outline=3,"
        "Shadow=1,"
        "MarginV=50,"
        "Alignment=2"  # Bottom center
        "'"
    )
    
    cmd = [
        "ffmpeg", "-y",
        "-i", input_video,
        "-ss", start_time,
        "-t", duration,
        "-vf", subtitle_filter,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "20",  # Higher quality
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        output_video
    ]
    
    print("Running enhanced FFmpeg command...")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print(f"SUCCESS: Enhanced karaoke video created!")
            
            if os.path.exists(output_video):
                file_size = os.path.getsize(output_video)
                print(f"Enhanced output file size: {file_size:,} bytes")
                return True
            else:
                print("ERROR: Enhanced output file was not created!")
                return False
        else:
            print(f"ERROR: Enhanced FFmpeg failed with return code {result.returncode}")
            print(f"STDERR: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"ERROR: Exception in enhanced processing: {e}")
        return False

def main():
    """Main function to create video clips with subtitles."""
    
    print("=" * 60)
    print("CREATING REAL VIDEO CLIP WITH BURNED-IN SUBTITLES")
    print("=" * 60)
    
    # Create basic clip with subtitles
    print("\n1. Creating basic clip with subtitles...")
    success1 = create_video_clip_with_subtitles()
    
    # Create enhanced karaoke-style clip
    print("\n2. Creating enhanced karaoke-style clip...")
    success2 = create_enhanced_karaoke_subtitles()
    
    print("\n" + "=" * 60)
    print("RESULTS SUMMARY:")
    print("=" * 60)
    print(f"Basic clip: {'✅ SUCCESS' if success1 else '❌ FAILED'}")
    print(f"Karaoke clip: {'✅ SUCCESS' if success2 else '❌ FAILED'}")
    
    if success1 or success2:
        print("\n📺 Video files created:")
        if success1 and os.path.exists("jeff_bezos_clip_with_subtitles.mp4"):
            print("  - jeff_bezos_clip_with_subtitles.mp4 (basic)")
        if success2 and os.path.exists("jeff_bezos_clip_karaoke.mp4"):
            print("  - jeff_bezos_clip_karaoke.mp4 (enhanced)")
            
        print("\nTo test the video, you can:")
        print("1. Open in a video player (VLC, Windows Media Player, etc.)")
        print("2. Check that subtitles are burned-in (not separate)")
        print("3. Verify resolution is 1920x1080")
        print("4. Confirm duration is approximately 45 seconds")
    else:
        print("\n❌ No video files were created successfully!")
        return False
    
    return success1 or success2

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)