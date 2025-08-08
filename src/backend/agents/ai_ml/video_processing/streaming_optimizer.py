"""
Streaming Optimization Engine
============================

Advanced video optimization for streaming platforms with adaptive bitrate,
quality-based encoding, and platform-specific optimizations.

Features:
- Adaptive bitrate encoding
- Multi-resolution output generation  
- Platform-specific optimization presets
- Real-time streaming preparation
- Quality-preserving compression
- Bandwidth optimization
- Mobile-first encoding strategies
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple
import json
import math

import ffmpeg
from concurrent.futures import ThreadPoolExecutor

from .advanced_video_processor import (
    VideoProcessingOptions, VideoCodec, AudioCodec, VideoContainer,
    StreamingPlatform, QualityPreset, ProcessingResult
)

logger = logging.getLogger(__name__)


class StreamingProtocol(Enum):
    """Streaming protocol types."""
    HLS = "hls"
    DASH = "dash"
    RTMP = "rtmp"
    WEBRTC = "webrtc"
    PROGRESSIVE = "progressive"


class BitrateLevel(Enum):
    """Adaptive bitrate quality levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    ULTRA_HIGH = "ultra_high"
    MOBILE = "mobile"
    WIFI = "wifi"
    CELLULAR = "cellular"


@dataclass
class StreamingProfile:
    """Streaming quality profile definition."""
    name: str
    resolution: Tuple[int, int]
    fps: float
    video_bitrate: str
    audio_bitrate: str
    max_bitrate: str
    buffer_size: str
    codec: VideoCodec = VideoCodec.H264
    profile: str = "main"
    level: str = "3.1"
    keyframe_interval: int = 60  # GOP size
    

@dataclass
class AdaptiveBitrateSet:
    """Adaptive bitrate streaming configuration."""
    profiles: List[StreamingProfile]
    protocol: StreamingProtocol
    segment_duration: float = 6.0  # seconds
    playlist_type: str = "vod"  # vod, live, event
    target_directory: Optional[str] = None
    

@dataclass
class StreamingResult:
    """Streaming optimization result."""
    success: bool
    output_paths: Dict[str, str] = field(default_factory=dict)
    manifest_path: Optional[str] = None
    total_processing_time: float = 0.0
    profiles_generated: int = 0
    total_size: int = 0
    compression_ratios: Dict[str, float] = field(default_factory=dict)
    quality_metrics: Dict[str, Dict[str, float]] = field(default_factory=dict)
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class StreamingOptimizer:
    """Advanced streaming optimization engine."""
    
    def __init__(self, working_directory: Optional[str] = None):
        """Initialize streaming optimizer."""
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "streaming_output"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize platform-specific ABR profiles
        self.abr_profiles = self._initialize_abr_profiles()
        
        # Streaming protocol templates
        self.protocol_templates = self._initialize_protocol_templates()
        
        logger.info(f"Streaming Optimizer initialized")
        logger.info(f"Working directory: {self.working_dir}")
        
    def _initialize_abr_profiles(self) -> Dict[StreamingPlatform, AdaptiveBitrateSet]:
        """Initialize adaptive bitrate profiles for different platforms."""
        profiles = {}
        
        # YouTube ABR profiles
        youtube_profiles = [
            StreamingProfile(
                name="mobile_low",
                resolution=(640, 360),
                fps=30,
                video_bitrate="400k",
                audio_bitrate="64k",
                max_bitrate="600k",
                buffer_size="800k"
            ),
            StreamingProfile(
                name="mobile_medium",
                resolution=(854, 480),
                fps=30,
                video_bitrate="800k",
                audio_bitrate="128k", 
                max_bitrate="1200k",
                buffer_size="1600k"
            ),
            StreamingProfile(
                name="standard_hd",
                resolution=(1280, 720),
                fps=30,
                video_bitrate="2500k",
                audio_bitrate="128k",
                max_bitrate="3500k",
                buffer_size="5000k"
            ),
            StreamingProfile(
                name="full_hd",
                resolution=(1920, 1080),
                fps=30,
                video_bitrate="5000k", 
                audio_bitrate="192k",
                max_bitrate="7000k",
                buffer_size="10000k"
            ),
            StreamingProfile(
                name="4k_uhd",
                resolution=(3840, 2160),
                fps=30,
                video_bitrate="15000k",
                audio_bitrate="256k",
                max_bitrate="20000k",
                buffer_size="30000k"
            )
        ]
        profiles[StreamingPlatform.YOUTUBE] = AdaptiveBitrateSet(
            profiles=youtube_profiles,
            protocol=StreamingProtocol.HLS
        )
        
        # TikTok optimization (vertical format)
        tiktok_profiles = [
            StreamingProfile(
                name="mobile_vertical",
                resolution=(720, 1280),
                fps=30,
                video_bitrate="1500k",
                audio_bitrate="128k",
                max_bitrate="2000k",
                buffer_size="3000k"
            ),
            StreamingProfile(
                name="hd_vertical",
                resolution=(1080, 1920),
                fps=30,
                video_bitrate="3000k",
                audio_bitrate="128k",
                max_bitrate="4000k",
                buffer_size="6000k"
            )
        ]
        profiles[StreamingPlatform.TIKTOK] = AdaptiveBitrateSet(
            profiles=tiktok_profiles,
            protocol=StreamingProtocol.PROGRESSIVE
        )
        
        # Instagram profiles (square and vertical)
        instagram_profiles = [
            StreamingProfile(
                name="square_mobile",
                resolution=(720, 720),
                fps=30,
                video_bitrate="1200k",
                audio_bitrate="128k",
                max_bitrate="1800k",
                buffer_size="2400k"
            ),
            StreamingProfile(
                name="square_hd",
                resolution=(1080, 1080),
                fps=30,
                video_bitrate="2500k",
                audio_bitrate="128k",
                max_bitrate="3500k",
                buffer_size="5000k"
            ),
            StreamingProfile(
                name="story_vertical",
                resolution=(1080, 1920),
                fps=30,
                video_bitrate="2000k",
                audio_bitrate="128k",
                max_bitrate="3000k",
                buffer_size="4000k"
            )
        ]
        profiles[StreamingPlatform.INSTAGRAM] = AdaptiveBitrateSet(
            profiles=instagram_profiles,
            protocol=StreamingProtocol.PROGRESSIVE
        )
        
        # Twitter profiles
        twitter_profiles = [
            StreamingProfile(
                name="mobile_twitter",
                resolution=(640, 360),
                fps=30,
                video_bitrate="500k",
                audio_bitrate="128k",
                max_bitrate="750k",
                buffer_size="1000k"
            ),
            StreamingProfile(
                name="standard_twitter", 
                resolution=(1280, 720),
                fps=30,
                video_bitrate="1500k",
                audio_bitrate="128k",
                max_bitrate="2000k",
                buffer_size="3000k"
            )
        ]
        profiles[StreamingPlatform.TWITTER] = AdaptiveBitrateSet(
            profiles=twitter_profiles,
            protocol=StreamingProtocol.PROGRESSIVE
        )
        
        return profiles
        
    def _initialize_protocol_templates(self) -> Dict[StreamingProtocol, Dict[str, Any]]:
        """Initialize streaming protocol configuration templates."""
        return {
            StreamingProtocol.HLS: {
                'segment_format': 'ts',
                'playlist_extension': 'm3u8',
                'segment_pattern': 'segment_%03d.ts',
                'master_playlist': 'master.m3u8'
            },
            StreamingProtocol.DASH: {
                'segment_format': 'mp4',
                'manifest_extension': 'mpd', 
                'segment_pattern': 'segment_$Number$.mp4',
                'manifest_file': 'manifest.mpd'
            },
            StreamingProtocol.PROGRESSIVE: {
                'format': 'mp4',
                'container': VideoContainer.MP4
            }
        }
        
    async def optimize_for_streaming(self, input_path: str, platform: StreamingPlatform,
                                   protocol: Optional[StreamingProtocol] = None) -> StreamingResult:
        """
        Optimize video for streaming on specified platform.
        
        Args:
            input_path: Path to input video
            platform: Target streaming platform
            protocol: Streaming protocol (optional, uses platform default)
            
        Returns:
            StreamingResult with optimization details
        """
        start_time = time.time()
        
        if platform not in self.abr_profiles:
            return StreamingResult(
                success=False,
                error_message=f"Unsupported platform: {platform}"
            )
            
        abr_set = self.abr_profiles[platform]
        if protocol:
            abr_set.protocol = protocol
            
        try:
            # Create platform-specific output directory
            output_dir = self.working_dir / platform.value
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate optimized profiles
            results = await self._generate_streaming_profiles(
                input_path, abr_set, str(output_dir)
            )
            
            # Create streaming manifest/playlist
            manifest_path = None
            if abr_set.protocol in [StreamingProtocol.HLS, StreamingProtocol.DASH]:
                manifest_path = await self._generate_streaming_manifest(
                    abr_set, results, str(output_dir)
                )
                
            # Calculate totals
            total_size = sum(Path(path).stat().st_size for path in results.values() if Path(path).exists())
            processing_time = time.time() - start_time
            
            return StreamingResult(
                success=True,
                output_paths=results,
                manifest_path=manifest_path,
                total_processing_time=processing_time,
                profiles_generated=len(results),
                total_size=total_size,
                metadata={
                    'platform': platform.value,
                    'protocol': abr_set.protocol.value,
                    'profiles_count': len(abr_set.profiles)
                }
            )
            
        except Exception as e:
            logger.error(f"Streaming optimization failed: {e}")
            return StreamingResult(
                success=False,
                error_message=str(e),
                total_processing_time=time.time() - start_time
            )
            
    async def _generate_streaming_profiles(self, input_path: str, 
                                         abr_set: AdaptiveBitrateSet,
                                         output_dir: str) -> Dict[str, str]:
        """Generate multiple quality profiles for adaptive streaming."""
        tasks = []
        
        for profile in abr_set.profiles:
            task = self._generate_single_profile(input_path, profile, output_dir, abr_set.protocol)
            tasks.append(task)
            
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        output_paths = {}
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Profile generation failed: {result}")
            else:
                profile_name = abr_set.profiles[i].name
                output_paths[profile_name] = result
                
        return output_paths
        
    async def _generate_single_profile(self, input_path: str, profile: StreamingProfile,
                                     output_dir: str, protocol: StreamingProtocol) -> str:
        """Generate a single streaming quality profile."""
        try:
            # Build output filename
            if protocol == StreamingProtocol.HLS:
                output_name = f"{profile.name}.m3u8"
            elif protocol == StreamingProtocol.DASH:
                output_name = f"{profile.name}.mp4"
            else:  # Progressive
                output_name = f"{profile.name}.mp4"
                
            output_path = Path(output_dir) / output_name
            
            # Build FFmpeg processing pipeline
            input_stream = ffmpeg.input(input_path)
            
            # Video processing
            video_stream = ffmpeg.filter(
                input_stream.video,
                'scale',
                profile.resolution[0],
                profile.resolution[1],
                force_original_aspect_ratio='decrease'
            )
            
            # Pad to exact resolution if needed
            video_stream = ffmpeg.filter(
                video_stream,
                'pad',
                profile.resolution[0],
                profile.resolution[1],
                '(ow-iw)/2',
                '(oh-ih)/2',
                color='black'
            )
            
            # Frame rate
            video_stream = ffmpeg.filter(video_stream, 'fps', fps=profile.fps)
            
            # Audio processing
            audio_stream = input_stream.audio
            
            # Build output arguments
            output_args = {
                'vcodec': profile.codec.value,
                'acodec': AudioCodec.AAC.value,
                'video_bitrate': profile.video_bitrate,
                'maxrate': profile.max_bitrate,
                'bufsize': profile.buffer_size,
                'audio_bitrate': profile.audio_bitrate,
                'profile:v': profile.profile,
                'level:v': profile.level,
                'g': profile.keyframe_interval,  # GOP size
                'keyint_min': profile.keyframe_interval,
                'preset': 'fast',  # Balance speed vs compression
                'threads': 0,  # Auto-detect threads
                'y': None  # Overwrite output
            }
            
            # Protocol-specific settings
            if protocol == StreamingProtocol.HLS:
                output_args.update({
                    'f': 'hls',
                    'hls_time': 6,  # 6 second segments
                    'hls_list_size': 0,  # Keep all segments in playlist
                    'hls_segment_filename': str(Path(output_dir) / f"{profile.name}_%03d.ts")
                })
            elif protocol == StreamingProtocol.DASH:
                output_args.update({
                    'f': 'dash',
                    'seg_duration': 6,  # 6 second segments
                    'adaptation_sets': 'id=0,streams=v id=1,streams=a'
                })
            else:  # Progressive
                output_args['f'] = 'mp4'
                
            # Create and run FFmpeg command
            out = ffmpeg.output(video_stream, audio_stream, str(output_path), **output_args)
            
            await asyncio.get_event_loop().run_in_executor(
                None, lambda: ffmpeg.run(out, capture_stdout=True, capture_stderr=True)
            )
            
            logger.info(f"Generated streaming profile: {profile.name}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Failed to generate profile {profile.name}: {e}")
            raise
            
    async def _generate_streaming_manifest(self, abr_set: AdaptiveBitrateSet,
                                         profile_paths: Dict[str, str],
                                         output_dir: str) -> str:
        """Generate streaming manifest/playlist file."""
        try:
            if abr_set.protocol == StreamingProtocol.HLS:
                return await self._generate_hls_master_playlist(abr_set, profile_paths, output_dir)
            elif abr_set.protocol == StreamingProtocol.DASH:
                return await self._generate_dash_manifest(abr_set, profile_paths, output_dir)
            else:
                return None
                
        except Exception as e:
            logger.error(f"Failed to generate manifest: {e}")
            raise
            
    async def _generate_hls_master_playlist(self, abr_set: AdaptiveBitrateSet,
                                          profile_paths: Dict[str, str],
                                          output_dir: str) -> str:
        """Generate HLS master playlist."""
        master_playlist_path = Path(output_dir) / "master.m3u8"
        
        with open(master_playlist_path, 'w') as f:
            f.write("#EXTM3U\n")
            f.write("#EXT-X-VERSION:3\n")
            
            for profile in abr_set.profiles:
                if profile.name in profile_paths:
                    playlist_name = f"{profile.name}.m3u8"
                    bandwidth = self._calculate_bandwidth(profile)
                    resolution = f"{profile.resolution[0]}x{profile.resolution[1]}"
                    
                    f.write(f"#EXT-X-STREAM-INF:BANDWIDTH={bandwidth},RESOLUTION={resolution}\n")
                    f.write(f"{playlist_name}\n")
                    
        return str(master_playlist_path)
        
    async def _generate_dash_manifest(self, abr_set: AdaptiveBitrateSet,
                                    profile_paths: Dict[str, str],
                                    output_dir: str) -> str:
        """Generate DASH manifest."""
        manifest_path = Path(output_dir) / "manifest.mpd"
        
        # This would generate a full DASH manifest XML
        # For brevity, returning a simple implementation
        with open(manifest_path, 'w') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
            f.write('<MPD xmlns="urn:mpeg:dash:schema:mpd:2011" ')
            f.write('profiles="urn:mpeg:dash:profile:isoff-live:2011" ')
            f.write('type="static">\n')
            f.write('  <Period>\n')
            
            for profile in abr_set.profiles:
                if profile.name in profile_paths:
                    bandwidth = self._calculate_bandwidth(profile)
                    f.write(f'    <AdaptationSet mimeType="video/mp4">\n')
                    f.write(f'      <Representation bandwidth="{bandwidth}" ')
                    f.write(f'width="{profile.resolution[0]}" height="{profile.resolution[1]}">\n')
                    f.write(f'        <BaseURL>{profile.name}.mp4</BaseURL>\n')
                    f.write(f'      </Representation>\n')
                    f.write(f'    </AdaptationSet>\n')
                    
            f.write('  </Period>\n')
            f.write('</MPD>\n')
            
        return str(manifest_path)
        
    def _calculate_bandwidth(self, profile: StreamingProfile) -> int:
        """Calculate total bandwidth for profile."""
        video_bw = int(profile.video_bitrate.rstrip('k')) * 1000
        audio_bw = int(profile.audio_bitrate.rstrip('k')) * 1000
        return video_bw + audio_bw
        
    async def optimize_for_mobile(self, input_path: str, output_path: str) -> ProcessingResult:
        """
        Optimize video specifically for mobile devices.
        
        Args:
            input_path: Path to input video
            output_path: Path for mobile-optimized output
            
        Returns:
            ProcessingResult with optimization details
        """
        start_time = time.time()
        
        try:
            # Mobile-optimized settings
            mobile_options = VideoProcessingOptions(
                video_codec=VideoCodec.H264,
                audio_codec=AudioCodec.AAC,
                container=VideoContainer.MP4,
                quality_preset=QualityPreset.MEDIUM,
                crf=24,  # Good balance of quality vs size
                bitrate="1M",
                max_bitrate="1.5M",
                audio_bitrate="96k",  # Lower for mobile
                resolution=(854, 480),  # Mobile-friendly resolution
                fps=30,
                preset="fast",  # Faster encoding for mobile
                use_gpu=True
            )
            
            # Add mobile-specific filters
            mobile_options.additional_filters = [
                "deinterlace",  # Remove interlacing
                "scale=854:480:force_original_aspect_ratio=decrease",
                "pad=854:480:(ow-iw)/2:(oh-ih)/2:black"
            ]
            
            # Process video
            from .advanced_video_processor import AdvancedVideoProcessor
            processor = AdvancedVideoProcessor()
            result = await processor.process_video(input_path, output_path, mobile_options)
            
            return result
            
        except Exception as e:
            return ProcessingResult(
                success=False,
                error_message=str(e),
                processing_time=time.time() - start_time
            )
            
    async def create_preview_clips(self, input_path: str, output_dir: str,
                                 clip_duration: float = 15.0,
                                 num_clips: int = 3) -> List[str]:
        """
        Create preview clips from video for streaming platforms.
        
        Args:
            input_path: Path to input video
            output_dir: Directory for preview clips
            clip_duration: Duration of each clip in seconds
            num_clips: Number of preview clips to create
            
        Returns:
            List of paths to generated preview clips
        """
        try:
            # Get video duration
            probe = ffmpeg.probe(input_path)
            duration = float(probe['format']['duration'])
            
            if duration < clip_duration * num_clips:
                logger.warning("Video too short for requested number of clips")
                num_clips = max(1, int(duration / clip_duration))
                
            # Calculate clip start times
            segment_length = (duration - clip_duration) / (num_clips - 1) if num_clips > 1 else 0
            start_times = [i * segment_length for i in range(num_clips)]
            
            # Generate clips
            output_paths = []
            tasks = []
            
            for i, start_time in enumerate(start_times):
                clip_path = Path(output_dir) / f"preview_clip_{i:02d}.mp4"
                
                task = self._create_single_preview_clip(
                    input_path, str(clip_path), start_time, clip_duration
                )
                tasks.append(task)
                output_paths.append(str(clip_path))
                
            await asyncio.gather(*tasks)
            
            return output_paths
            
        except Exception as e:
            logger.error(f"Failed to create preview clips: {e}")
            return []
            
    async def _create_single_preview_clip(self, input_path: str, output_path: str,
                                        start_time: float, duration: float):
        """Create a single preview clip."""
        try:
            input_stream = ffmpeg.input(input_path, ss=start_time, t=duration)
            
            # Apply preview-specific optimizations
            video_stream = ffmpeg.filter(
                input_stream.video,
                'scale', 1280, 720,  # Standard HD for previews
                force_original_aspect_ratio='decrease'
            )
            
            out = ffmpeg.output(
                video_stream,
                input_stream.audio,
                output_path,
                vcodec='libx264',
                acodec='aac',
                crf=23,
                preset='fast',
                video_bitrate='2M',
                audio_bitrate='128k'
            )
            
            await asyncio.get_event_loop().run_in_executor(
                None, lambda: ffmpeg.run(out, capture_stdout=True, capture_stderr=True, overwrite_output=True)
            )
            
        except Exception as e:
            logger.error(f"Failed to create preview clip: {e}")
            raise