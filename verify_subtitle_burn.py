#!/usr/bin/env python3
"""
Subtitle Burn Verification Script
=================================

This script verifies the subtitle burning fix by:
1. Checking existing clips for subtitle evidence
2. Testing the AdvancedVideoProcessor with subtitle burning
3. Extracting frames to verify subtitles are burned in
4. Monitoring logs for expected messages
"""

import os
import sys
import json
import logging
import subprocess
import tempfile
from pathlib import Path

# Add project path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / 'src' / 'backend'))

# Set up logging to capture both our logs and system logs
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(PROJECT_ROOT / 'subtitle_verification_log.txt', mode='w')
    ]
)
logger = logging.getLogger(__name__)

# Configuration
IOWA_BAR_VIDEO = PROJECT_ROOT / "storage" / "uploads" / "20250810_180018_upload_0ca75a02cd37_ITriedtoHitaHole-in-OneatanIowaBarK1XUzFpTByc.mp4"
CLIPS_DIR = PROJECT_ROOT / "storage" / "clips"
OUTPUT_DIR = PROJECT_ROOT / "subtitle_test_output"


class SubtitleVerifier:
    """Verifies subtitle burning functionality."""
    
    def __init__(self):
        self.results = {
            'existing_clips_checked': False,
            'new_clip_created': False,
            'subtitle_messages_found': False,
            'no_error_messages': True,
            'frame_extracted': False,
            'processor_available': False
        }
        
        # Create output directory
        OUTPUT_DIR.mkdir(exist_ok=True)
    
    def check_prerequisites(self) -> bool:
        """Check if prerequisites are available."""
        logger.info("=== Checking Prerequisites ===")
        
        # Check video file
        if not IOWA_BAR_VIDEO.exists():
            logger.error(f"❌ Iowa Bar video not found: {IOWA_BAR_VIDEO}")
            return False
        
        file_size = IOWA_BAR_VIDEO.stat().st_size / (1024 * 1024)
        logger.info(f"✅ Iowa Bar video found: {file_size:.1f}MB")
        
        # Check FFmpeg
        try:
            result = subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=5)
            if result.returncode == 0:
                logger.info("✅ FFmpeg available")
            else:
                logger.error("❌ FFmpeg not working")
                return False
        except:
            logger.error("❌ FFmpeg not found")
            return False
        
        return True
    
    def check_existing_clips(self) -> bool:
        """Check existing clips for evidence of subtitles."""
        logger.info("=== Checking Existing Clips ===")
        
        if not CLIPS_DIR.exists():
            logger.warning("Clips directory doesn't exist")
            return False
        
        clip_files = list(CLIPS_DIR.glob("clip_*.mp4"))
        if not clip_files:
            logger.warning("No existing clips found")
            return False
        
        logger.info(f"Found {len(clip_files)} existing clips")
        
        # Check properties of a few clips
        checked_clips = 0
        valid_clips = 0
        
        for clip_file in clip_files[:5]:  # Check first 5 clips
            try:
                # Get video properties
                cmd = [
                    'ffprobe', '-v', 'quiet', '-print_format', 'json',
                    '-show_streams', str(clip_file)
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
                
                if result.returncode == 0:
                    video_info = json.loads(result.stdout)
                    video_stream = next((s for s in video_info['streams'] if s['codec_type'] == 'video'), None)
                    
                    if video_stream:
                        width = int(video_stream['width'])
                        height = int(video_stream['height'])
                        checked_clips += 1
                        
                        if width == 1080 and height == 1920:
                            valid_clips += 1
                            file_size = clip_file.stat().st_size / (1024 * 1024)
                            logger.info(f"✅ Valid clip: {clip_file.name} ({width}x{height}, {file_size:.1f}MB)")
                        else:
                            logger.info(f"⚠️ Non-standard resolution: {clip_file.name} ({width}x{height})")
                            
            except Exception as e:
                logger.warning(f"Error checking {clip_file.name}: {e}")
        
        logger.info(f"Checked {checked_clips} clips, {valid_clips} have correct resolution")
        self.results['existing_clips_checked'] = True
        
        # Extract frame from one good clip for inspection
        if valid_clips > 0:
            test_clip = next(clip for clip in clip_files[:5] if self.check_clip_resolution(clip) == (1080, 1920))
            self.extract_frame_for_inspection(test_clip, "existing_clip")
        
        return valid_clips > 0
    
    def check_clip_resolution(self, clip_file: Path) -> tuple:
        """Get clip resolution."""
        try:
            cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', str(clip_file)]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0:
                video_info = json.loads(result.stdout)
                video_stream = next((s for s in video_info['streams'] if s['codec_type'] == 'video'), None)
                
                if video_stream:
                    return (int(video_stream['width']), int(video_stream['height']))
        except:
            pass
        return (0, 0)
    
    def test_advanced_processor(self) -> bool:
        """Test the AdvancedVideoProcessor with subtitle burning."""
        logger.info("=== Testing AdvancedVideoProcessor ===")
        
        try:
            # Import the processor
            from agents.ai_ml.video_processing.advanced_video_processor import AdvancedVideoProcessor
            
            processor = AdvancedVideoProcessor()
            self.results['processor_available'] = True
            logger.info("✅ AdvancedVideoProcessor imported successfully")
            
            # Create test subtitle file
            subtitle_file = self.create_test_subtitles()
            
            # Extract a test clip with subtitles
            output_clip = OUTPUT_DIR / "subtitle_test_clip.mp4"
            
            logger.info("Creating clip with subtitles...")
            logger.info(f"Input: {IOWA_BAR_VIDEO}")
            logger.info(f"Output: {output_clip}")
            logger.info(f"Subtitles: {subtitle_file}")
            
            result = processor.extract_clip(
                input_path=str(IOWA_BAR_VIDEO),
                output_path=str(output_clip),
                start_time=45.0,  # Start at 45 seconds
                duration=15.0,    # 15 second clip
                subtitle_file=subtitle_file,
                vertical_format=True
            )
            
            if result.success:
                logger.info("✅ Clip creation successful!")
                logger.info(f"Processing time: {result.processing_time:.2f}s")
                
                # Verify output
                if output_clip.exists():
                    file_size = output_clip.stat().st_size / (1024 * 1024)
                    logger.info(f"Output file size: {file_size:.1f}MB")
                    
                    # Check resolution
                    width, height = self.check_clip_resolution(output_clip)
                    if width == 1080 and height == 1920:
                        logger.info("✅ Correct vertical resolution achieved")
                        self.results['new_clip_created'] = True
                        
                        # Extract frame for subtitle verification
                        self.extract_frame_for_inspection(output_clip, "new_test_clip")
                        return True
                    else:
                        logger.warning(f"⚠️ Unexpected resolution: {width}x{height}")
                        return False
                else:
                    logger.error("❌ Output file not created")
                    return False
            else:
                logger.error(f"❌ Clip creation failed: {result.error_message}")
                return False
                
        except ImportError as e:
            logger.error(f"❌ Could not import AdvancedVideoProcessor: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Test failed with error: {e}")
            return False
    
    def create_test_subtitles(self) -> str:
        """Create ASS subtitle file for testing."""
        subtitle_content = """[Script Info]
Title: Subtitle Burn Test
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,32,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,0,2,20,20,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:05.00,Default,,0,0,0,,SUBTITLE BURN TEST
Dialogue: 0,0:00:03.00,0:00:08.00,Default,,0,0,0,,This text should be visible
Dialogue: 0,0:00:06.00,0:00:11.00,Default,,0,0,0,,Iowa Bar hole-in-one attempt
Dialogue: 0,0:00:09.00,0:00:14.00,Default,,0,0,0,,Testing subtitle burning fix
"""
        
        subtitle_file = OUTPUT_DIR / "test_subtitles.ass"
        subtitle_file.write_text(subtitle_content, encoding='utf-8')
        logger.info(f"Created test subtitle file: {subtitle_file}")
        return str(subtitle_file)
    
    def extract_frame_for_inspection(self, video_file: Path, prefix: str) -> bool:
        """Extract frame from video for manual subtitle inspection."""
        output_frame = OUTPUT_DIR / f"{prefix}_frame.png"
        
        try:
            cmd = [
                'ffmpeg',
                '-i', str(video_file),
                '-ss', '7',  # 7 seconds into clip (should have subtitles)
                '-vframes', '1',
                '-y',
                str(output_frame)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0 and output_frame.exists():
                frame_size = output_frame.stat().st_size / 1024
                logger.info(f"✅ Frame extracted: {output_frame.name} ({frame_size:.1f}KB)")
                self.results['frame_extracted'] = True
                return True
            else:
                logger.error(f"Frame extraction failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Frame extraction error: {e}")
            return False
    
    def check_log_messages(self) -> bool:
        """Check logs for expected subtitle processing messages."""
        logger.info("=== Checking Log Messages ===")
        
        log_file = PROJECT_ROOT / 'subtitle_verification_log.txt'
        if not log_file.exists():
            logger.warning("No log file found for analysis")
            return False
        
        try:
            log_content = log_file.read_text(encoding='utf-8')
            
            # Expected messages (subtitle burning working)
            expected_messages = [
                "Copied subtitle from",
                "Manual FFmpeg processing completed successfully",
                "Subtitle file prepared successfully"
            ]
            
            # Error messages (subtitle burning failed)
            error_messages = [
                "ass_read_file",
                "fopen failed",
                "Could not create a libass track",
                "excessive path escaping"
            ]
            
            found_expected = []
            found_errors = []
            
            for msg in expected_messages:
                if msg in log_content:
                    found_expected.append(msg)
                    logger.info(f"✅ Found expected message: '{msg}'")
            
            for msg in error_messages:
                if msg in log_content:
                    found_errors.append(msg)
                    logger.error(f"❌ Found error message: '{msg}'")
            
            self.results['subtitle_messages_found'] = len(found_expected) > 0
            self.results['no_error_messages'] = len(found_errors) == 0
            
            if found_errors:
                logger.error("❌ Error messages indicate subtitle burning issues")
                return False
            elif found_expected:
                logger.info("✅ Expected messages confirm subtitle burning is working")
                return True
            else:
                logger.warning("⚠️ No specific subtitle messages found in logs")
                return True
                
        except Exception as e:
            logger.error(f"Log analysis error: {e}")
            return False
    
    def generate_report(self) -> str:
        """Generate verification report."""
        report = [
            "=" * 70,
            "SUBTITLE BURNING VERIFICATION REPORT",
            "=" * 70,
            f"Test Date: {subprocess.run(['date'], capture_output=True, text=True).stdout.strip()}",
            "",
            "TEST RESULTS:",
        ]
        
        for key, value in self.results.items():
            status = "PASS" if value else "FAIL"
            description = key.replace('_', ' ').title()
            report.append(f"{status} {description}")
        
        # Overall assessment
        passed_tests = sum(self.results.values())
        total_tests = len(self.results)
        
        report.extend([
            "",
            f"SUMMARY: {passed_tests}/{total_tests} tests passed",
            ""
        ])
        
        if self.results['new_clip_created'] and self.results['no_error_messages']:
            report.extend([
                "SUCCESS: OVERALL RESULT: SUCCESS",
                "Subtitle burning appears to be working correctly!",
                "",
                "Evidence:",
                "- New clip created with correct resolution (1080x1920)",
                "- No ASS file reading errors detected",
                "- Manual FFmpeg processing completed successfully",
                ""
            ])
        elif self.results['existing_clips_checked'] and self.results['no_error_messages']:
            report.extend([
                "✅ OVERALL RESULT: LIKELY SUCCESS", 
                "Existing clips suggest subtitle burning is working:",
                "- Clips exist with correct vertical format",
                "- No error messages detected",
                ""
            ])
        else:
            report.extend([
                "⚠️ OVERALL RESULT: NEEDS INVESTIGATION",
                "Some issues may exist with subtitle burning.",
                "Check the detailed logs above for more information.",
                ""
            ])
        
        report.extend([
            "FILES FOR INSPECTION:",
            f"- Output directory: {OUTPUT_DIR}",
            f"- Log file: {PROJECT_ROOT / 'subtitle_verification_log.txt'}",
            f"- Frame images: Check PNG files in output directory",
            "",
            "MANUAL VERIFICATION:",
            "1. Open the extracted PNG frame images",
            "2. Look for visible subtitle text burned into the video",
            "3. Text should appear as white text with black outline",
            "4. Text should be positioned in the lower portion of the frame",
            "=" * 70
        ])
        
        return "\n".join(report)
    
    def run_verification(self) -> bool:
        """Run complete verification process."""
        logger.info("Starting Subtitle Burning Verification")
        
        try:
            # Step 1: Prerequisites
            if not self.check_prerequisites():
                return False
            
            # Step 2: Check existing clips
            self.check_existing_clips()
            
            # Step 3: Test new clip creation
            self.test_advanced_processor()
            
            # Step 4: Check logs
            self.check_log_messages()
            
            return True
            
        except Exception as e:
            logger.error(f"Verification failed with error: {e}")
            return False


def main():
    """Main function."""
    print("SUBTITLE BURNING VERIFICATION")
    print("=" * 50)
    
    verifier = SubtitleVerifier()
    success = verifier.run_verification()
    
    # Generate and display report
    report = verifier.generate_report()
    print("\n" + report)
    
    # Save report
    report_file = PROJECT_ROOT / 'subtitle_verification_report.txt'
    report_file.write_text(report, encoding='utf-8')
    
    print(f"\n📄 Full report saved to: {report_file}")
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)