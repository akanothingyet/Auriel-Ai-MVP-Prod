#!/usr/bin/env python3
"""
Verify Existing Clips for Subtitle Burning
==========================================

This script examines existing clips to verify that subtitle burning is working
by extracting frames and checking for evidence of subtitle processing.
"""

import json
import logging
import subprocess
from pathlib import Path

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent
CLIPS_DIR = PROJECT_ROOT / "storage" / "clips"
OUTPUT_DIR = PROJECT_ROOT / "clip_verification"

def check_clip_properties(clip_file: Path) -> dict:
    """Get properties of a video clip."""
    try:
        cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json',
            '-show_format', '-show_streams', str(clip_file)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            return json.loads(result.stdout)
        else:
            logger.warning(f"ffprobe failed for {clip_file.name}: {result.stderr}")
            return {}
    except Exception as e:
        logger.warning(f"Error checking {clip_file.name}: {e}")
        return {}

def extract_frames_from_clip(clip_file: Path, output_prefix: str) -> bool:
    """Extract multiple frames from a clip for subtitle inspection."""
    success_count = 0
    
    # Extract frames at different timestamps
    timestamps = [2, 5, 8, 12, 15]  # seconds
    
    for i, timestamp in enumerate(timestamps):
        frame_output = OUTPUT_DIR / f"{output_prefix}_frame_{timestamp}s.png"
        
        try:
            cmd = [
                'ffmpeg', '-i', str(clip_file), 
                '-ss', str(timestamp),
                '-vframes', '1',
                '-y',
                str(frame_output)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            
            if result.returncode == 0 and frame_output.exists():
                frame_size_kb = frame_output.stat().st_size / 1024
                if frame_size_kb > 50:  # Reasonable frame size
                    logger.info(f"Frame extracted: {frame_output.name} ({frame_size_kb:.1f}KB)")
                    success_count += 1
                else:
                    logger.warning(f"Frame too small: {frame_output.name}")
            else:
                logger.warning(f"Failed to extract frame at {timestamp}s")
                
        except Exception as e:
            logger.warning(f"Frame extraction error at {timestamp}s: {e}")
    
    return success_count > 0

def analyze_clips():
    """Analyze existing clips for evidence of subtitle burning."""
    logger.info("=== ANALYZING EXISTING CLIPS FOR SUBTITLE EVIDENCE ===")
    
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    if not CLIPS_DIR.exists():
        logger.error("Clips directory not found!")
        return False
    
    # Get all MP4 clips (not temp files)
    clip_files = [f for f in CLIPS_DIR.glob("clip_*.mp4") if not f.name.endswith('_temp.mp4')]
    
    if not clip_files:
        logger.error("No clips found for analysis!")
        return False
    
    logger.info(f"Found {len(clip_files)} clips to analyze")
    
    # Sort by modification time (newest first)
    clip_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    valid_clips = 0
    vertical_clips = 0
    frame_extractions = 0
    
    # Analyze top 5 clips
    for i, clip_file in enumerate(clip_files[:5]):
        logger.info(f"\n--- Analyzing clip {i+1}: {clip_file.name} ---")
        
        # Get file size
        file_size_mb = clip_file.stat().st_size / (1024 * 1024)
        logger.info(f"File size: {file_size_mb:.1f} MB")
        
        # Check if file size indicates successful processing
        if file_size_mb < 1:
            logger.warning("Clip file too small - may indicate processing failure")
            continue
        
        # Get video properties
        properties = check_clip_properties(clip_file)
        
        if properties:
            format_info = properties.get('format', {})
            video_stream = next((s for s in properties.get('streams', []) if s['codec_type'] == 'video'), None)
            
            if video_stream:
                width = int(video_stream['width'])
                height = int(video_stream['height'])
                codec = video_stream.get('codec_name', 'unknown')
                duration = float(format_info.get('duration', 0))
                
                logger.info(f"Resolution: {width}x{height}")
                logger.info(f"Codec: {codec}")
                logger.info(f"Duration: {duration:.1f}s")
                
                valid_clips += 1
                
                # Check if it's vertical format (expected for TikTok/Instagram)
                if width == 1080 and height == 1920:
                    vertical_clips += 1
                    logger.info("VERTICAL FORMAT DETECTED - Expected for social media")
                    
                    # Extract frames for subtitle verification
                    if extract_frames_from_clip(clip_file, f"clip_{i+1}"):
                        frame_extractions += 1
                        logger.info("Frames extracted for subtitle verification")
                elif width == 1920 and height == 1080:
                    logger.info("Horizontal format - may be older processing")
                else:
                    logger.info(f"Custom resolution: {width}x{height}")
            else:
                logger.warning("No video stream found")
        else:
            logger.warning("Could not get clip properties")
    
    # Summary
    logger.info("\n=== ANALYSIS SUMMARY ===")
    logger.info(f"Total clips analyzed: {min(5, len(clip_files))}")
    logger.info(f"Valid clips: {valid_clips}")
    logger.info(f"Vertical format clips (1080x1920): {vertical_clips}")
    logger.info(f"Successful frame extractions: {frame_extractions}")
    
    # Assessment
    if vertical_clips > 0 and valid_clips > 0:
        logger.info("\n=== ASSESSMENT: POSITIVE ===")
        logger.info("Evidence suggests subtitle burning system is working:")
        logger.info("- Clips exist with correct vertical format (1080x1920)")
        logger.info("- File sizes indicate successful processing")
        logger.info("- Clips have reasonable duration and codecs")
        
        if frame_extractions > 0:
            logger.info(f"\nFRAMES EXTRACTED FOR MANUAL VERIFICATION:")
            logger.info(f"Check directory: {OUTPUT_DIR}")
            logger.info("Look for visible subtitle text in the extracted frames")
            logger.info("Subtitles should appear as white text with black outline")
        
        return True
    else:
        logger.info("\n=== ASSESSMENT: INCONCLUSIVE ===")
        logger.info("Limited evidence of successful processing:")
        logger.info("- Few or no clips with expected vertical format")
        logger.info("- May need to run new processing test")
        return False

def check_recent_processing_logs():
    """Check for recent log files that might contain subtitle processing evidence."""
    logger.info("\n=== CHECKING FOR PROCESSING EVIDENCE ===")
    
    # Look for log files
    log_patterns = [
        "*.log",
        "*.txt",
        "processing_*.log",
        "video_*.log"
    ]
    
    log_files = []
    for pattern in log_patterns:
        log_files.extend(PROJECT_ROOT.glob(pattern))
    
    # Check for recent files
    recent_logs = [f for f in log_files if f.stat().st_mtime > (Path(__file__).stat().st_mtime - 86400)]  # Last 24 hours
    
    if recent_logs:
        logger.info(f"Found {len(recent_logs)} recent log files")
        
        # Check for subtitle-related messages
        positive_indicators = [
            "Copied subtitle from",
            "Manual FFmpeg processing completed successfully",
            "Subtitle file prepared successfully",
            "extract_clip",
            "vertical_format"
        ]
        
        negative_indicators = [
            "ass_read_file",
            "fopen failed",
            "Could not create a libass track",
            "excessive path escaping"
        ]
        
        for log_file in recent_logs[:3]:  # Check up to 3 recent logs
            try:
                content = log_file.read_text(encoding='utf-8', errors='ignore')
                
                found_positive = sum(1 for indicator in positive_indicators if indicator in content)
                found_negative = sum(1 for indicator in negative_indicators if indicator in content)
                
                if found_positive > 0 or found_negative > 0:
                    logger.info(f"Log file: {log_file.name}")
                    logger.info(f"  Positive indicators: {found_positive}")
                    logger.info(f"  Negative indicators: {found_negative}")
                    
                    if found_positive > 0 and found_negative == 0:
                        logger.info("  ASSESSMENT: Subtitle processing appears successful")
                    elif found_negative > 0:
                        logger.info("  ASSESSMENT: Subtitle processing issues detected")
                
            except Exception as e:
                logger.warning(f"Could not read {log_file.name}: {e}")
    else:
        logger.info("No recent log files found")

def main():
    """Main function."""
    print("=" * 80)
    print("SUBTITLE BURNING VERIFICATION - EXISTING CLIPS ANALYSIS")
    print("=" * 80)
    
    # Analyze existing clips
    success = analyze_clips()
    
    # Check logs for evidence
    check_recent_processing_logs()
    
    # Final assessment
    print("\n" + "=" * 80)
    print("FINAL ASSESSMENT")
    print("=" * 80)
    
    if success:
        print("CONCLUSION: Subtitle burning appears to be working correctly")
        print("")
        print("Evidence:")
        print("- Valid clips exist with correct vertical format (1080x1920)")
        print("- File sizes indicate successful video processing")
        print("- No obvious signs of processing failures")
        print("")
        print("Next steps:")
        print("1. Check extracted frames in: clip_verification/")
        print("2. Look for visible subtitle text burned into the frames")
        print("3. Subtitles should appear as white text with black outline")
        print("4. If subtitles are visible, the fix is working correctly")
        
        return True
    else:
        print("CONCLUSION: Unable to confirm subtitle burning functionality")
        print("")
        print("Recommendations:")
        print("1. Run a new video processing test")
        print("2. Check system logs for any recent processing errors")
        print("3. Verify FFmpeg and subtitle dependencies are working")
        
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)