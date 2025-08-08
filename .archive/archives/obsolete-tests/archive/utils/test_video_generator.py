#!/usr/bin/env python3
"""
Test Video Generator for Auriel AI
==================================

Generates test videos with various characteristics for testing the video processing pipeline.
Supports different formats, resolutions, durations, and content types.
"""

import os
import subprocess
import tempfile
import shutil
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class TestVideoGenerator:
    """Generate test videos for pipeline testing"""
    
    # Preset configurations for different platforms
    PLATFORM_PRESETS = {
        "tiktok": {
            "resolution": "1080x1920",
            "fps": 30,
            "duration": 60,
            "aspect": "9:16"
        },
        "youtube_shorts": {
            "resolution": "1080x1920", 
            "fps": 30,
            "duration": 60,
            "aspect": "9:16"
        },
        "instagram_reels": {
            "resolution": "1080x1080",
            "fps": 30,
            "duration": 30,
            "aspect": "1:1"
        },
        "instagram_story": {
            "resolution": "1080x1920",
            "fps": 30,
            "duration": 15,
            "aspect": "9:16"
        },
        "standard": {
            "resolution": "1920x1080",
            "fps": 30,
            "duration": 120,
            "aspect": "16:9"
        }
    }
    
    def __init__(self):
        """Initialize video generator"""
        self.ffmpeg_available = self._check_ffmpeg()
        
    def _check_ffmpeg(self) -> bool:
        """Check if FFmpeg is available"""
        try:
            result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
            return result.returncode == 0
        except Exception:
            return False
    
    def generate_test_video(
        self,
        output_path: str,
        preset: str = "standard",
        duration: Optional[int] = None,
        include_audio: bool = True,
        include_text: bool = True,
        include_motion: bool = True,
        complexity: str = "medium"  # low, medium, high
    ) -> Dict[str, Any]:
        """
        Generate a test video with specified characteristics
        
        Args:
            output_path: Path to save the video
            preset: Platform preset or "standard"
            duration: Override preset duration (seconds)
            include_audio: Include audio track
            include_text: Include text overlays
            include_motion: Include motion/animation
            complexity: Visual complexity level
            
        Returns:
            Dictionary with video metadata
        """
        if not self.ffmpeg_available:
            return self._generate_mock_video(output_path, preset, duration)
        
        # Get preset configuration
        config = self.PLATFORM_PRESETS.get(preset, self.PLATFORM_PRESETS["standard"])
        
        # Override duration if specified
        if duration:
            config["duration"] = duration
        
        # Build FFmpeg command
        cmd = self._build_ffmpeg_command(
            output_path=output_path,
            config=config,
            include_audio=include_audio,
            include_text=include_text,
            include_motion=include_motion,
            complexity=complexity
        )
        
        logger.info(f"Generating test video: {preset} preset, {config['duration']}s")
        
        try:
            # Run FFmpeg
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                logger.error(f"FFmpeg error: {result.stderr}")
                return self._generate_mock_video(output_path, preset, duration)
            
            # Get file info
            file_size = os.path.getsize(output_path)
            
            metadata = {
                "path": output_path,
                "preset": preset,
                "resolution": config["resolution"],
                "fps": config["fps"],
                "duration": config["duration"],
                "aspect_ratio": config["aspect"],
                "file_size": file_size,
                "include_audio": include_audio,
                "include_text": include_text,
                "include_motion": include_motion,
                "complexity": complexity,
                "generated_with": "ffmpeg"
            }
            
            logger.info(f"Generated test video: {output_path} ({file_size} bytes)")
            return metadata
            
        except Exception as e:
            logger.error(f"Failed to generate video with FFmpeg: {e}")
            return self._generate_mock_video(output_path, preset, duration)
    
    def _build_ffmpeg_command(
        self,
        output_path: str,
        config: Dict[str, Any],
        include_audio: bool,
        include_text: bool,
        include_motion: bool,
        complexity: str
    ) -> list:
        """Build FFmpeg command based on parameters"""
        cmd = ["ffmpeg", "-y"]  # -y to overwrite
        
        # Video source based on complexity
        if complexity == "high":
            # Complex pattern with noise
            video_filter = f"nullsrc=s={config['resolution']}:d={config['duration']}:r={config['fps']},geq=random(1)*255:128:128"
        elif complexity == "medium":
            # Test pattern with motion
            video_filter = f"testsrc2=s={config['resolution']}:d={config['duration']}:r={config['fps']}"
        else:
            # Simple color pattern
            video_filter = f"testsrc=s={config['resolution']}:d={config['duration']}:r={config['fps']}"
        
        # Add motion if requested
        if include_motion:
            video_filter += ",hue=H=2*PI*t:s=sin(2*PI*t)+1"
        
        # Add text overlay if requested
        if include_text:
            text_content = f"Auriel AI Test Video\\n{config['resolution']} @ {config['fps']}fps\\nDuration: {config['duration']}s"
            video_filter += f",drawtext=text='{text_content}':fontsize=24:fontcolor=white:box=1:boxcolor=black@0.5:x=(w-text_w)/2:y=h-text_h-50"
        
        cmd.extend(["-f", "lavfi", "-i", video_filter])
        
        # Audio source if requested
        if include_audio:
            # Generate a sine wave that changes frequency
            audio_filter = f"sine=frequency=440:beep_factor=4:duration={config['duration']}"
            cmd.extend(["-f", "lavfi", "-i", audio_filter])
        
        # Video encoding settings
        cmd.extend([
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-pix_fmt", "yuv420p"
        ])
        
        # Audio encoding settings if audio included
        if include_audio:
            cmd.extend([
                "-c:a", "aac",
                "-b:a", "128k"
            ])
        
        # Output file
        cmd.append(output_path)
        
        return cmd
    
    def _generate_mock_video(
        self,
        output_path: str,
        preset: str,
        duration: Optional[int]
    ) -> Dict[str, Any]:
        """Generate a mock video file when FFmpeg is not available"""
        config = self.PLATFORM_PRESETS.get(preset, self.PLATFORM_PRESETS["standard"])
        
        if duration:
            config["duration"] = duration
        
        # Create a mock MP4 file
        mock_size = config["duration"] * config["fps"] * 1024  # Rough size estimate
        
        with open(output_path, 'wb') as f:
            # Write a simplified MP4 header
            f.write(b'\x00\x00\x00\x20ftypisom\x00\x00\x02\x00isomiso2mp41')
            # Write mock video data
            f.write(b'MOCKVIDEO' * (mock_size // 9))
        
        file_size = os.path.getsize(output_path)
        
        metadata = {
            "path": output_path,
            "preset": preset,
            "resolution": config["resolution"],
            "fps": config["fps"],
            "duration": config["duration"],
            "aspect_ratio": config["aspect"],
            "file_size": file_size,
            "include_audio": False,
            "include_text": False,
            "include_motion": False,
            "complexity": "mock",
            "generated_with": "mock"
        }
        
        logger.warning(f"Generated mock video (FFmpeg not available): {output_path}")
        return metadata
    
    def generate_test_suite(self, output_dir: str) -> Dict[str, Dict[str, Any]]:
        """Generate a complete suite of test videos"""
        os.makedirs(output_dir, exist_ok=True)
        
        test_videos = {}
        
        # Generate videos for each platform
        for platform in ["tiktok", "youtube_shorts", "instagram_reels", "standard"]:
            output_path = os.path.join(output_dir, f"test_{platform}.mp4")
            metadata = self.generate_test_video(
                output_path=output_path,
                preset=platform,
                include_audio=True,
                include_text=True,
                include_motion=True,
                complexity="medium"
            )
            test_videos[platform] = metadata
        
        # Generate edge case videos
        edge_cases = [
            ("short_video", {"duration": 5, "complexity": "low"}),
            ("long_video", {"duration": 300, "complexity": "medium"}),
            ("no_audio", {"include_audio": False}),
            ("high_complexity", {"complexity": "high"}),
            ("static_video", {"include_motion": False}),
        ]
        
        for case_name, params in edge_cases:
            output_path = os.path.join(output_dir, f"test_{case_name}.mp4")
            metadata = self.generate_test_video(
                output_path=output_path,
                preset="standard",
                **params
            )
            test_videos[case_name] = metadata
        
        # Generate summary
        summary_path = os.path.join(output_dir, "test_videos_summary.txt")
        with open(summary_path, 'w') as f:
            f.write("Auriel AI Test Videos Summary\n")
            f.write("=" * 50 + "\n\n")
            
            for name, metadata in test_videos.items():
                f.write(f"Video: {name}\n")
                f.write(f"  Resolution: {metadata['resolution']}\n")
                f.write(f"  Duration: {metadata['duration']}s\n")
                f.write(f"  FPS: {metadata['fps']}\n")
                f.write(f"  Size: {metadata['file_size']} bytes\n")
                f.write(f"  Path: {metadata['path']}\n\n")
        
        logger.info(f"Generated {len(test_videos)} test videos in {output_dir}")
        return test_videos


def main():
    """Generate test videos for manual testing"""
    generator = TestVideoGenerator()
    
    # Check if FFmpeg is available
    if generator.ffmpeg_available:
        print("✅ FFmpeg is available - generating real test videos")
    else:
        print("⚠️  FFmpeg not found - will generate mock videos")
    
    # Generate test suite
    output_dir = "test_videos"
    print(f"\nGenerating test videos in: {output_dir}")
    
    test_videos = generator.generate_test_suite(output_dir)
    
    print(f"\n✅ Generated {len(test_videos)} test videos:")
    for name, metadata in test_videos.items():
        print(f"  - {name}: {metadata['resolution']} @ {metadata['duration']}s ({metadata['file_size']} bytes)")
    
    print(f"\nTest videos saved to: {os.path.abspath(output_dir)}")


if __name__ == "__main__":
    main()