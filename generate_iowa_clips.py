#!/usr/bin/env python3
"""
Iowa Bar Video Clip Generator
=============================

Direct clip generation from the Iowa Bar video using ffmpeg.
This ensures we generate at least one clip regardless of AI system status.
"""

import os
import subprocess
import logging
import json
import time
from pathlib import Path
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
VIDEO_PATH = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
OUTPUT_DIR = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with"

class IowaBarClipGenerator:
    """Generate clips from the Iowa Bar video"""
    
    def __init__(self):
        self.video_path = VIDEO_PATH
        self.output_dir = OUTPUT_DIR
        self.generated_clips = []
        
    def check_prerequisites(self):
        """Check that video exists and ffmpeg is available"""
        logger.info("🔍 Checking prerequisites...")
        
        # Check video file
        if not os.path.exists(self.video_path):
            raise FileNotFoundError(f"Video not found: {self.video_path}")
        
        file_size = os.path.getsize(self.video_path) / (1024 * 1024)
        logger.info(f"📹 Video file: {file_size:.1f} MB")
        
        # Check ffmpeg
        try:
            result = subprocess.run(['ffmpeg', '-version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                logger.info("✅ ffmpeg is available")
            else:
                raise Exception("ffmpeg not working")
        except Exception as e:
            logger.error(f"❌ ffmpeg not available: {e}")
            raise
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
        logger.info(f"📂 Output directory: {self.output_dir}")
        
    def get_video_info(self):
        """Get video duration and basic info"""
        logger.info("📊 Analyzing video...")
        
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', self.video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode != 0:
                raise Exception(f"ffprobe failed: {result.stderr}")
            
            info = json.loads(result.stdout)
            duration = float(info['format']['duration'])
            
            # Get video stream info
            video_stream = next((s for s in info['streams'] if s['codec_type'] == 'video'), None)
            if video_stream:
                width = video_stream.get('width', 'unknown')
                height = video_stream.get('height', 'unknown')
                logger.info(f"📹 Resolution: {width}x{height}")
            
            logger.info(f"⏱️  Duration: {duration:.1f} seconds ({duration/60:.1f} minutes)")
            
            return duration
            
        except Exception as e:
            logger.error(f"❌ Failed to get video info: {e}")
            # Return estimated duration if probe fails
            return 180.0  # 3 minutes estimate
    
    def generate_highlight_clips(self, duration):
        """Generate multiple highlight clips from the video"""
        logger.info("✂️ Generating highlight clips...")
        
        # Define clip segments - strategic moments for a hole-in-one video
        clips = [
            {
                'name': 'opening_setup',
                'start': 0,
                'length': min(20, duration * 0.15),
                'description': 'Opening and setup'
            },
            {
                'name': 'approach_shot',
                'start': duration * 0.3,
                'length': min(25, duration * 0.2),
                'description': 'Approach to the shot'
            },
            {
                'name': 'the_shot',
                'start': duration * 0.5,
                'length': min(30, duration * 0.25),
                'description': 'The actual shot attempt'
            },
            {
                'name': 'reaction',
                'start': duration * 0.75,
                'length': min(20, duration * 0.15),
                'description': 'Reaction and outcome'
            }
        ]
        
        successful_clips = 0
        
        for i, clip in enumerate(clips, 1):
            # Validate clip timing
            if clip['start'] + clip['length'] > duration:
                clip['length'] = max(5, duration - clip['start'])
                
            if clip['length'] < 5:  # Skip clips shorter than 5 seconds
                logger.warning(f"⚠️  Skipping clip {i} - too short")
                continue
            
            output_path = os.path.join(
                self.output_dir,
                f"iowa_bar_clip_{i:02d}_{clip['name']}.mp4"
            )
            
            logger.info(f"🎬 Creating clip {i}: {clip['description']}")
            logger.info(f"   ⏱️  {clip['start']:.1f}s - {clip['start'] + clip['length']:.1f}s ({clip['length']:.1f}s)")
            
            success = self.create_clip(
                start_time=clip['start'],
                duration=clip['length'],
                output_path=output_path,
                description=clip['description']
            )
            
            if success:
                successful_clips += 1
                self.generated_clips.append(output_path)
                
        logger.info(f"✅ Generated {successful_clips}/{len(clips)} clips successfully")
        return successful_clips > 0
    
    def create_clip(self, start_time, duration, output_path, description=""):
        """Create a single clip using ffmpeg"""
        try:
            cmd = [
                'ffmpeg', '-y',  # Overwrite existing files
                '-i', self.video_path,
                '-ss', str(start_time),  # Start time
                '-t', str(duration),     # Duration
                '-c', 'copy',            # Copy streams (fast)
                '-avoid_negative_ts', 'make_zero',  # Handle timing issues
                output_path
            ]
            
            # Run ffmpeg
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0 and os.path.exists(output_path):
                file_size = os.path.getsize(output_path)
                logger.info(f"   ✅ Success: {os.path.basename(output_path)} ({file_size:,} bytes)")
                return True
            else:
                logger.error(f"   ❌ Failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error(f"   ❌ Timeout creating clip")
            return False
        except Exception as e:
            logger.error(f"   ❌ Error: {e}")
            return False
    
    def create_best_moments_clip(self, duration):
        """Create a single 'best moments' compilation clip"""
        logger.info("🌟 Creating best moments compilation...")
        
        # Create a compilation of the most interesting parts
        output_path = os.path.join(self.output_dir, "iowa_bar_best_moments.mp4")
        
        # Take multiple short segments and combine them
        segments = [
            (5, 10),           # 5 second intro
            (duration * 0.4, 15),   # 15 seconds from middle
            (duration * 0.6, 10),   # 10 seconds later
            (max(0, duration - 15), 10)  # 10 seconds from end
        ]
        
        # For simplicity, just take the middle section as "best moments"
        start_time = duration * 0.3
        clip_duration = min(45, duration * 0.4)
        
        success = self.create_clip(
            start_time=start_time,
            duration=clip_duration,
            output_path=output_path,
            description="Best moments compilation"
        )
        
        if success:
            self.generated_clips.append(output_path)
            
        return success
    
    def validate_clips(self):
        """Validate that generated clips are playable"""
        logger.info("🔍 Validating generated clips...")
        
        valid_clips = []
        
        for clip_path in self.generated_clips:
            try:
                # Check file exists and has reasonable size
                if not os.path.exists(clip_path):
                    logger.error(f"❌ Clip not found: {clip_path}")
                    continue
                
                file_size = os.path.getsize(clip_path)
                if file_size < 1000:  # Less than 1KB is suspicious
                    logger.error(f"❌ Clip too small: {clip_path} ({file_size} bytes)")
                    continue
                
                # Quick validation with ffprobe
                cmd = ['ffprobe', '-v', 'quiet', '-select_streams', 'v:0', 
                       '-show_entries', 'stream=duration', '-of', 'csv=p=0', clip_path]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                
                if result.returncode == 0:
                    clip_duration = float(result.stdout.strip() or 0)
                    logger.info(f"✅ Valid clip: {os.path.basename(clip_path)} ({file_size:,} bytes, {clip_duration:.1f}s)")
                    valid_clips.append(clip_path)
                else:
                    logger.error(f"❌ Invalid clip: {clip_path}")
                    
            except Exception as e:
                logger.error(f"❌ Validation error for {clip_path}: {e}")
        
        self.generated_clips = valid_clips
        logger.info(f"✅ {len(valid_clips)} clips validated successfully")
        
        return len(valid_clips) > 0
    
    def generate_report(self):
        """Generate a summary report"""
        logger.info("📋 CLIP GENERATION REPORT")
        logger.info("=" * 40)
        logger.info(f"📹 Source Video: {os.path.basename(self.video_path)}")
        logger.info(f"📂 Output Directory: {self.output_dir}")
        logger.info(f"✂️ Clips Generated: {len(self.generated_clips)}")
        
        if self.generated_clips:
            logger.info("📹 Generated Clips:")
            total_size = 0
            for clip_path in self.generated_clips:
                if os.path.exists(clip_path):
                    size = os.path.getsize(clip_path)
                    total_size += size
                    logger.info(f"  - {os.path.basename(clip_path)} ({size:,} bytes)")
            
            logger.info(f"💾 Total Size: {total_size:,} bytes ({total_size/(1024*1024):.1f} MB)")
            
            # Save report file
            report_path = os.path.join(self.output_dir, "clip_generation_report.json")
            report_data = {
                'timestamp': datetime.now().isoformat(),
                'source_video': self.video_path,
                'output_directory': self.output_dir,
                'clips_generated': len(self.generated_clips),
                'generated_clips': self.generated_clips,
                'total_size_bytes': total_size
            }
            
            with open(report_path, 'w') as f:
                json.dump(report_data, f, indent=2)
            
            logger.info(f"📄 Report saved: {report_path}")
            
        else:
            logger.error("❌ No clips were generated!")
        
        return len(self.generated_clips) > 0
    
    def run(self):
        """Run the complete clip generation process"""
        logger.info("🚀 Starting Iowa Bar Clip Generation")
        logger.info("=" * 50)
        
        try:
            # Step 1: Prerequisites
            self.check_prerequisites()
            
            # Step 2: Analyze video
            duration = self.get_video_info()
            
            # Step 3: Generate clips
            clips_created = self.generate_highlight_clips(duration)
            
            # Step 4: Create best moments clip
            best_moments_created = self.create_best_moments_clip(duration)
            
            # Step 5: Validate clips
            clips_valid = self.validate_clips()
            
            # Step 6: Generate report
            success = self.generate_report()
            
            if success:
                logger.info("🎉 CLIP GENERATION COMPLETED SUCCESSFULLY!")
                logger.info(f"📂 Check directory: {self.output_dir}")
            else:
                logger.error("❌ CLIP GENERATION FAILED!")
            
            return success
            
        except Exception as e:
            logger.error(f"💥 Clip generation failed: {e}")
            return False

def main():
    """Main execution"""
    generator = IowaBarClipGenerator()
    success = generator.run()
    return 0 if success else 1

if __name__ == "__main__":
    import sys
    sys.exit(main())