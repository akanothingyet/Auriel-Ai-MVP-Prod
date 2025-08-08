#!/usr/bin/env python3
"""
Auriel AI Consistent Video Processing Configuration
Fixed parameters to ensure consistent output across all video processing operations.
"""

import os
from dataclasses import dataclass
from typing import Dict, Tuple
from pathlib import Path

@dataclass
class VideoProcessingConfig:
    """Fixed configuration for consistent video processing"""
    
    # Core video parameters (never change these)
    QUALITY: int = 80
    FORMAT: str = "mp4"
    CODEC: str = "h264"
    PRESET: str = "medium"
    CRF: int = 23
    VIDEO_BITRATE: str = "2000k"
    AUDIO_BITRATE: str = "128k"
    FRAMERATE: int = 30
    KEYFRAME_INTERVAL: int = 60
    
    # Platform-specific resolutions (fixed for consistency)
    PLATFORM_RESOLUTIONS: Dict[str, str] = None
    
    # Storage paths
    OUTPUT_DIR: str = "./uploads/clips"
    TEMP_DIR: str = "./uploads/temp"
    
    # FFmpeg optimization
    MAX_CONCURRENT: int = 4
    CACHE_TTL: str = "30m"
    
    def __post_init__(self):
        if self.PLATFORM_RESOLUTIONS is None:
            self.PLATFORM_RESOLUTIONS = {
                "tiktok": "1080:1920",      # 9:16 aspect ratio
                "youtube": "1080:1920",     # 9:16 aspect ratio (Shorts dominance)  
                "instagram": "1080:1920",   # 9:16 aspect ratio
                "twitter": "1080:1920",     # 9:16 aspect ratio (vertical preference)
                "linkedin": "1080:1920",    # 9:16 aspect ratio (video feed optimization)
            }

class AurielVideoProcessor:
    """Consistent video processing with fixed parameters"""
    
    def __init__(self, config: VideoProcessingConfig = None):
        self.config = config or self._load_from_env()
        self._ensure_directories()
    
    def _load_from_env(self) -> VideoProcessingConfig:
        """Load configuration from environment variables with fallbacks"""
        return VideoProcessingConfig(
            QUALITY=int(os.getenv("AURIEL_VIDEO_QUALITY", "80")),
            FORMAT=os.getenv("AURIEL_VIDEO_FORMAT", "mp4"),
            CODEC=os.getenv("AURIEL_VIDEO_CODEC", "h264"),
            PRESET=os.getenv("AURIEL_VIDEO_PRESET", "medium"),
            CRF=int(os.getenv("AURIEL_VIDEO_CRF", "23")),
            VIDEO_BITRATE=os.getenv("AURIEL_VIDEO_BITRATE_VIDEO", "2000k"),
            AUDIO_BITRATE=os.getenv("AURIEL_VIDEO_BITRATE_AUDIO", "128k"),
            FRAMERATE=int(os.getenv("AURIEL_VIDEO_FRAMERATE", "30")),
            KEYFRAME_INTERVAL=int(os.getenv("AURIEL_VIDEO_KEYFRAME_INTERVAL", "60")),
            OUTPUT_DIR=os.getenv("AURIEL_CLIP_OUTPUT_DIR", "./uploads/clips"),
            TEMP_DIR=os.getenv("AURIEL_TEMP_DIR", "./uploads/temp"),
            MAX_CONCURRENT=int(os.getenv("ASSETS_TRANSFORM_MAX_CONCURRENT", "4")),
            CACHE_TTL=os.getenv("ASSETS_CACHE_TTL", "30m"),
            PLATFORM_RESOLUTIONS={
                "tiktok": os.getenv("AURIEL_TIKTOK_RESOLUTION", "1080:1920"),
                "youtube": os.getenv("AURIEL_YOUTUBE_RESOLUTION", "1080:1920"),
                "instagram": os.getenv("AURIEL_INSTAGRAM_RESOLUTION", "1080:1920"),
                "twitter": os.getenv("AURIEL_TWITTER_RESOLUTION", "1080:1920"),
                "linkedin": os.getenv("AURIEL_LINKEDIN_RESOLUTION", "1080:1920"),
            }
        )
    
    def _ensure_directories(self):
        """Create necessary directories"""
        Path(self.config.OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
        Path(self.config.TEMP_DIR).mkdir(parents=True, exist_ok=True)
    
    def get_platform_resolution(self, platform: str) -> Tuple[int, int]:
        """Get fixed resolution for platform"""
        resolution_str = self.config.PLATFORM_RESOLUTIONS.get(platform.lower(), "1920:1080")
        width, height = map(int, resolution_str.split(":"))
        return width, height
    
    def get_ffmpeg_base_params(self) -> list:
        """Get consistent FFmpeg base parameters"""
        return [
            "-c:v", self.config.CODEC,
            "-preset", self.config.PRESET,
            "-crf", str(self.config.CRF),
            "-c:a", "aac",
            "-b:a", self.config.AUDIO_BITRATE,
            "-r", str(self.config.FRAMERATE),
            "-g", str(self.config.KEYFRAME_INTERVAL),
            "-movflags", "+faststart",
            "-avoid_negative_ts", "make_zero",
            "-fflags", "+genpts"
        ]
    
    def get_platform_ffmpeg_params(self, platform: str) -> list:
        """Get platform-specific FFmpeg parameters with fixed settings"""
        width, height = self.get_platform_resolution(platform)
        
        # Platform-specific optimizations
        platform_params = {
            "tiktok": [
                "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1:1",
                "-profile:v", "high",
                "-level", "4.0",
                "-pix_fmt", "yuv420p"
            ],
            "youtube": [
                "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1:1",
                "-profile:v", "high",
                "-level", "4.0",
                "-pix_fmt", "yuv420p"
            ],
            "instagram": [
                "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1:1",
                "-profile:v", "main",
                "-level", "3.1",
                "-pix_fmt", "yuv420p"
            ]
        }
        
        return platform_params.get(platform.lower(), platform_params["tiktok"])  # Default to 9:16 format
    
    def build_ffmpeg_command(self, input_file: str, output_file: str, platform: str, 
                           start_time: float, duration: float) -> list:
        """Build complete FFmpeg command with consistent parameters"""
        
        cmd = [
            "ffmpeg",
            "-y",  # Overwrite output files
            "-i", input_file,
            "-ss", str(start_time),
            "-t", str(duration)
        ]
        
        # Add base parameters
        cmd.extend(self.get_ffmpeg_base_params())
        
        # Add platform-specific parameters
        cmd.extend(self.get_platform_ffmpeg_params(platform))
        
        # Output file
        cmd.append(output_file)
        
        return cmd
    
    def get_directus_transform_url(self, file_id: str, platform: str, 
                                 start_time: float = None, duration: float = None) -> str:
        """Generate consistent Directus transform URL with fixed parameters"""
        width, height = self.get_platform_resolution(platform)
        
        # Base transform parameters
        params = [
            f"width={width}",
            f"height={height}",
            f"format={self.config.FORMAT}",
            f"quality={self.config.QUALITY}",
            "fit=cover"
        ]
        
        # Add time parameters for clips
        if start_time is not None and duration is not None:
            params.extend([
                f"start={start_time}",
                f"duration={duration}"
            ])
        
        transform_string = "&".join(params)
        return f"/assets/{file_id}?{transform_string}"
    
    def get_processing_metadata(self, platform: str) -> dict:
        """Get consistent metadata for processed files"""
        width, height = self.get_platform_resolution(platform)
        
        return {
            "processing_config": {
                "version": "1.0",
                "processor": "auriel_ai_consistent",
                "parameters": {
                    "quality": self.config.QUALITY,
                    "format": self.config.FORMAT,
                    "codec": self.config.CODEC,
                    "preset": self.config.PRESET,
                    "crf": self.config.CRF,
                    "video_bitrate": self.config.VIDEO_BITRATE,
                    "audio_bitrate": self.config.AUDIO_BITRATE,
                    "framerate": self.config.FRAMERATE,
                    "keyframe_interval": self.config.KEYFRAME_INTERVAL,
                    "resolution": f"{width}x{height}",
                    "platform": platform
                }
            },
            "auriel_ai": {
                "consistent_processing": True,
                "config_hash": self._config_hash(),
                "platform_optimized": True
            }
        }
    
    def _config_hash(self) -> str:
        """Generate hash of configuration for consistency tracking"""
        import hashlib
        config_str = f"{self.config.QUALITY}_{self.config.CRF}_{self.config.PRESET}_{self.config.VIDEO_BITRATE}"
        return hashlib.md5(config_str.encode()).hexdigest()[:8]
    
    def validate_consistency(self, metadata: dict) -> bool:
        """Validate that file was processed with consistent parameters"""
        if "processing_config" not in metadata:
            return False
            
        config = metadata["processing_config"]["parameters"]
        return (
            config.get("quality") == self.config.QUALITY and
            config.get("crf") == self.config.CRF and
            config.get("preset") == self.config.PRESET and
            config.get("codec") == self.config.CODEC
        )

# Global instance for consistent processing
AURIEL_PROCESSOR = AurielVideoProcessor()

def get_consistent_processor() -> AurielVideoProcessor:
    """Get the global consistent processor instance"""
    return AURIEL_PROCESSOR

def get_platform_transform_url(file_id: str, platform: str, start_time: float = None, 
                             duration: float = None) -> str:
    """Quick access to consistent transform URL"""
    return AURIEL_PROCESSOR.get_directus_transform_url(file_id, platform, start_time, duration)

def get_platform_ffmpeg_command(input_file: str, output_file: str, platform: str,
                               start_time: float, duration: float) -> list:
    """Quick access to consistent FFmpeg command"""
    return AURIEL_PROCESSOR.build_ffmpeg_command(input_file, output_file, platform, start_time, duration)

# Export configuration constants for use in other modules
CONSISTENT_CONFIG = AURIEL_PROCESSOR.config
PLATFORM_RESOLUTIONS = AURIEL_PROCESSOR.config.PLATFORM_RESOLUTIONS