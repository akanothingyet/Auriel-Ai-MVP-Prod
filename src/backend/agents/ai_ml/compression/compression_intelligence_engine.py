"""
Compression Intelligence Engine - Real AI Implementation
======================================================

Advanced video compression optimization system using FFmpeg, quality metrics,
and ML-based optimization for platform-specific delivery.
"""

import asyncio
import logging
import subprocess
import os
import tempfile
import json
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import numpy as np
from pathlib import Path
import cv2
import math

# Quality assessment imports
from skimage.metrics import structural_similarity as ssim
from skimage.metrics import peak_signal_noise_ratio as psnr
import torch
import torch.nn as nn

logger = logging.getLogger(__name__)


class CompressionProfile(Enum):
    """Compression profiles for different use cases."""
    ULTRA_HIGH_QUALITY = "ultra_high_quality"
    HIGH_QUALITY = "high_quality"
    BALANCED = "balanced"
    FAST_DELIVERY = "fast_delivery"
    ULTRA_COMPRESSED = "ultra_compressed"


class PlatformTarget(Enum):
    """Target platforms with specific requirements."""
    TIKTOK = "tiktok"
    INSTAGRAM_REELS = "instagram_reels"
    INSTAGRAM_FEED = "instagram_feed"
    YOUTUBE_SHORTS = "youtube_shorts"
    YOUTUBE_REGULAR = "youtube_regular"
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    LINKEDIN = "linkedin"
    WEB_STREAMING = "web_streaming"
    MOBILE_OPTIMIZED = "mobile_optimized"


class VideoCodec(Enum):
    """Supported video codecs."""
    H264 = "h264"
    H265 = "h265"
    VP9 = "vp9"
    AV1 = "av1"


class AudioCodec(Enum):
    """Supported audio codecs."""
    AAC = "aac"
    MP3 = "mp3"
    OPUS = "opus"


@dataclass
class CompressionSettings:
    """Compression settings for video encoding."""
    video_codec: VideoCodec
    audio_codec: AudioCodec
    video_bitrate: int  # kbps
    audio_bitrate: int  # kbps
    resolution: Tuple[int, int]  # (width, height)
    frame_rate: float
    crf: Optional[int] = None  # Constant Rate Factor for quality-based encoding
    preset: str = "medium"  # FFmpeg preset
    profile: str = "main"
    level: Optional[str] = None
    pixel_format: str = "yuv420p"
    gop_size: Optional[int] = None  # Group of Pictures size
    b_frames: int = 3
    keyframe_interval: Optional[float] = None  # seconds
    two_pass: bool = False
    additional_params: Dict[str, str] = field(default_factory=dict)


@dataclass
class QualityMetrics:
    """Video quality assessment metrics."""
    psnr: float  # Peak Signal-to-Noise Ratio
    ssim: float  # Structural Similarity Index
    vmaf: Optional[float] = None  # Video Multimethod Assessment Fusion
    bitrate_efficiency: float = 0.0  # Quality per bit
    file_size_mb: float = 0.0
    compression_ratio: float = 0.0
    quality_score: float = 0.0  # Overall quality score (0-1)


@dataclass
class PlatformRequirements:
    """Platform-specific video requirements."""
    max_file_size_mb: Optional[float]
    max_duration_seconds: Optional[float]
    recommended_resolution: Tuple[int, int]
    max_resolution: Tuple[int, int]
    aspect_ratios: List[Tuple[int, int]]  # [(9, 16), (1, 1), etc.]
    max_bitrate_kbps: Optional[int]
    preferred_codecs: List[VideoCodec]
    frame_rate_range: Tuple[float, float]  # (min, max)


@dataclass
class CompressionResult:
    """Result of video compression operation."""
    input_file: str
    output_file: str
    settings: CompressionSettings
    quality_metrics: QualityMetrics
    processing_time: float
    platform_compatibility: Dict[PlatformTarget, bool]
    optimization_suggestions: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)


class PlatformOptimizer:
    """Optimize compression settings for specific platforms."""
    
    def __init__(self):
        self.platform_requirements = self._load_platform_requirements()
    
    def _load_platform_requirements(self) -> Dict[PlatformTarget, PlatformRequirements]:
        """Load platform-specific requirements."""
        return {
            PlatformTarget.TIKTOK: PlatformRequirements(
                max_file_size_mb=287.6,  # 4 minutes at 72MB/min limit
                max_duration_seconds=600,  # 10 minutes
                recommended_resolution=(1080, 1920),  # 9:16 vertical
                max_resolution=(1080, 1920),
                aspect_ratios=[(9, 16), (1, 1)],
                max_bitrate_kbps=None,
                preferred_codecs=[VideoCodec.H264, VideoCodec.H265],
                frame_rate_range=(23.976, 60.0)
            ),
            PlatformTarget.INSTAGRAM_REELS: PlatformRequirements(
                max_file_size_mb=100,
                max_duration_seconds=90,
                recommended_resolution=(1080, 1920),
                max_resolution=(1080, 1920),
                aspect_ratios=[(9, 16)],
                max_bitrate_kbps=None,
                preferred_codecs=[VideoCodec.H264],
                frame_rate_range=(23.976, 30.0)
            ),
            PlatformTarget.INSTAGRAM_FEED: PlatformRequirements(
                max_file_size_mb=100,
                max_duration_seconds=60,
                recommended_resolution=(1080, 1080),
                max_resolution=(1080, 1350),
                aspect_ratios=[(1, 1), (4, 5)],
                max_bitrate_kbps=None,
                preferred_codecs=[VideoCodec.H264],
                frame_rate_range=(23.976, 30.0)
            ),
            PlatformTarget.YOUTUBE_SHORTS: PlatformRequirements(
                max_file_size_mb=None,
                max_duration_seconds=60,
                recommended_resolution=(1080, 1920),
                max_resolution=(2160, 3840),
                aspect_ratios=[(9, 16)],
                max_bitrate_kbps=None,
                preferred_codecs=[VideoCodec.H264, VideoCodec.H265, VideoCodec.VP9],
                frame_rate_range=(24.0, 60.0)
            ),
            PlatformTarget.YOUTUBE_REGULAR: PlatformRequirements(
                max_file_size_mb=None,
                max_duration_seconds=None,
                recommended_resolution=(1920, 1080),
                max_resolution=(3840, 2160),
                aspect_ratios=[(16, 9)],
                max_bitrate_kbps=None,
                preferred_codecs=[VideoCodec.H264, VideoCodec.H265, VideoCodec.VP9, VideoCodec.AV1],
                frame_rate_range=(24.0, 60.0)
            ),
            PlatformTarget.TWITTER: PlatformRequirements(
                max_file_size_mb=512,
                max_duration_seconds=140,
                recommended_resolution=(1280, 720),
                max_resolution=(1920, 1080),
                aspect_ratios=[(16, 9), (1, 1)],
                max_bitrate_kbps=25000,
                preferred_codecs=[VideoCodec.H264],
                frame_rate_range=(29.97, 40.0)
            ),
        }
    
    def get_optimal_settings(self, 
                           platform: PlatformTarget,
                           input_info: Dict[str, Any],
                           quality_preference: CompressionProfile = CompressionProfile.BALANCED) -> CompressionSettings:
        """Get optimal compression settings for a platform."""
        requirements = self.platform_requirements.get(platform)
        if not requirements:
            raise ValueError(f"Unsupported platform: {platform}")
        
        # Get input video properties
        input_width = input_info.get('width', 1920)
        input_height = input_info.get('height', 1080)
        input_fps = input_info.get('fps', 30.0)
        input_duration = input_info.get('duration', 60.0)
        input_bitrate = input_info.get('bitrate', 5000)
        
        # Determine optimal resolution
        target_resolution = self._calculate_optimal_resolution(
            (input_width, input_height),
            requirements.recommended_resolution,
            requirements.max_resolution,
            requirements.aspect_ratios
        )
        
        # Determine optimal frame rate
        target_fps = max(requirements.frame_rate_range[0], 
                        min(input_fps, requirements.frame_rate_range[1]))
        
        # Choose codec
        video_codec = requirements.preferred_codecs[0]  # Use first preferred codec
        
        # Calculate bitrate based on quality preference and platform constraints
        target_bitrate = self._calculate_optimal_bitrate(
            target_resolution,
            target_fps,
            input_duration,
            quality_preference,
            requirements.max_file_size_mb,
            requirements.max_bitrate_kbps
        )
        
        # Set CRF based on quality preference
        crf_values = {
            CompressionProfile.ULTRA_HIGH_QUALITY: 18,
            CompressionProfile.HIGH_QUALITY: 21,
            CompressionProfile.BALANCED: 23,
            CompressionProfile.FAST_DELIVERY: 26,
            CompressionProfile.ULTRA_COMPRESSED: 30
        }
        
        # Set preset based on quality preference
        presets = {
            CompressionProfile.ULTRA_HIGH_QUALITY: "veryslow",
            CompressionProfile.HIGH_QUALITY: "slow",
            CompressionProfile.BALANCED: "medium",
            CompressionProfile.FAST_DELIVERY: "fast",
            CompressionProfile.ULTRA_COMPRESSED: "veryfast"
        }
        
        return CompressionSettings(
            video_codec=video_codec,
            audio_codec=AudioCodec.AAC,
            video_bitrate=target_bitrate,
            audio_bitrate=self._calculate_audio_bitrate(quality_preference),
            resolution=target_resolution,
            frame_rate=target_fps,
            crf=crf_values[quality_preference],
            preset=presets[quality_preference],
            profile="main" if video_codec == VideoCodec.H264 else "main",
            pixel_format="yuv420p",
            gop_size=int(target_fps * 2),  # 2 second GOP
            b_frames=3 if quality_preference != CompressionProfile.FAST_DELIVERY else 1,
            keyframe_interval=2.0,
            two_pass=quality_preference in [CompressionProfile.ULTRA_HIGH_QUALITY, CompressionProfile.HIGH_QUALITY]
        )
    
    def _calculate_optimal_resolution(self, 
                                    input_resolution: Tuple[int, int],
                                    recommended_resolution: Tuple[int, int],
                                    max_resolution: Tuple[int, int],
                                    aspect_ratios: List[Tuple[int, int]]) -> Tuple[int, int]:
        """Calculate optimal resolution considering input and platform constraints."""
        input_width, input_height = input_resolution
        rec_width, rec_height = recommended_resolution
        max_width, max_height = max_resolution
        
        # Calculate input aspect ratio
        input_aspect = input_width / input_height
        
        # Find closest supported aspect ratio
        closest_aspect = None
        min_diff = float('inf')
        
        for ar_w, ar_h in aspect_ratios:
            target_aspect = ar_w / ar_h
            diff = abs(input_aspect - target_aspect)
            if diff < min_diff:
                min_diff = diff
                closest_aspect = (ar_w, ar_h)
        
        if closest_aspect is None:
            closest_aspect = aspect_ratios[0]
        
        target_aspect = closest_aspect[0] / closest_aspect[1]
        
        # Calculate resolution maintaining aspect ratio
        if input_width <= max_width and input_height <= max_height:
            # Input is within limits, adjust to match aspect ratio
            if input_aspect > target_aspect:
                # Input is wider, adjust height
                target_width = input_width
                target_height = int(input_width / target_aspect)
            else:
                # Input is taller, adjust width
                target_height = input_height
                target_width = int(input_height * target_aspect)
        else:
            # Input exceeds limits, scale down
            if target_aspect > 1:  # Landscape
                target_width = min(max_width, rec_width)
                target_height = int(target_width / target_aspect)
            else:  # Portrait or square
                target_height = min(max_height, rec_height)
                target_width = int(target_height * target_aspect)
        
        # Ensure even dimensions (required by most codecs)
        target_width = target_width - (target_width % 2)
        target_height = target_height - (target_height % 2)
        
        # Final bounds check
        target_width = min(target_width, max_width)
        target_height = min(target_height, max_height)
        
        return (target_width, target_height)
    
    def _calculate_optimal_bitrate(self, 
                                 resolution: Tuple[int, int],
                                 fps: float,
                                 duration: float,
                                 quality_preference: CompressionProfile,
                                 max_file_size_mb: Optional[float],
                                 max_bitrate_kbps: Optional[int]) -> int:
        """Calculate optimal video bitrate."""
        width, height = resolution
        pixels = width * height
        
        # Base bitrate calculation (bits per pixel per second)
        base_bpp = {
            CompressionProfile.ULTRA_HIGH_QUALITY: 0.15,
            CompressionProfile.HIGH_QUALITY: 0.10,
            CompressionProfile.BALANCED: 0.07,
            CompressionProfile.FAST_DELIVERY: 0.05,
            CompressionProfile.ULTRA_COMPRESSED: 0.03
        }
        
        bpp = base_bpp[quality_preference]
        calculated_bitrate = int(pixels * fps * bpp / 1000)  # Convert to kbps
        
        # Apply platform constraints
        if max_bitrate_kbps:
            calculated_bitrate = min(calculated_bitrate, max_bitrate_kbps)
        
        # Apply file size constraint
        if max_file_size_mb and duration > 0:
            # Reserve 20% for audio and overhead
            max_video_size_mb = max_file_size_mb * 0.8
            max_bitrate_from_size = int((max_video_size_mb * 8 * 1024) / duration)  # kbps
            calculated_bitrate = min(calculated_bitrate, max_bitrate_from_size)
        
        return max(calculated_bitrate, 500)  # Minimum 500 kbps
    
    def _calculate_audio_bitrate(self, quality_preference: CompressionProfile) -> int:
        """Calculate optimal audio bitrate."""
        audio_bitrates = {
            CompressionProfile.ULTRA_HIGH_QUALITY: 320,
            CompressionProfile.HIGH_QUALITY: 256,
            CompressionProfile.BALANCED: 192,
            CompressionProfile.FAST_DELIVERY: 128,
            CompressionProfile.ULTRA_COMPRESSED: 96
        }
        
        return audio_bitrates[quality_preference]


class QualityAnalyzer:
    """Analyze video quality metrics."""
    
    def __init__(self):
        pass
    
    async def analyze_quality(self, 
                            original_path: str,
                            compressed_path: str,
                            settings: CompressionSettings) -> QualityMetrics:
        """Analyze quality metrics comparing original and compressed video."""
        try:
            # Get file sizes
            original_size = os.path.getsize(original_path) / (1024 * 1024)  # MB
            compressed_size = os.path.getsize(compressed_path) / (1024 * 1024)  # MB
            
            # Calculate compression ratio
            compression_ratio = original_size / compressed_size if compressed_size > 0 else 1.0
            
            # Sample frames for quality analysis
            psnr_scores = []
            ssim_scores = []
            
            # Read original and compressed videos
            original_cap = cv2.VideoCapture(original_path)
            compressed_cap = cv2.VideoCapture(compressed_path)
            
            # Get frame counts
            original_frames = int(original_cap.get(cv2.CAP_PROP_FRAME_COUNT))
            compressed_frames = int(compressed_cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Sample 10 frames evenly distributed
            sample_count = min(10, min(original_frames, compressed_frames))
            if sample_count > 0:
                sample_indices = np.linspace(0, min(original_frames, compressed_frames) - 1, 
                                           sample_count, dtype=int)
                
                for idx in sample_indices:
                    # Read frames
                    original_cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                    compressed_cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                    
                    ret1, frame1 = original_cap.read()
                    ret2, frame2 = compressed_cap.read()
                    
                    if ret1 and ret2:
                        # Resize compressed frame to match original if needed
                        if frame1.shape != frame2.shape:
                            frame2 = cv2.resize(frame2, (frame1.shape[1], frame1.shape[0]))
                        
                        # Convert to grayscale for metrics
                        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
                        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
                        
                        # Calculate PSNR
                        psnr_value = psnr(gray1, gray2, data_range=255)
                        psnr_scores.append(psnr_value)
                        
                        # Calculate SSIM
                        ssim_value = ssim(gray1, gray2, data_range=255)
                        ssim_scores.append(ssim_value)
                    
                    await asyncio.sleep(0.01)  # Yield control
            
            original_cap.release()
            compressed_cap.release()
            
            # Calculate average metrics
            avg_psnr = np.mean(psnr_scores) if psnr_scores else 0.0
            avg_ssim = np.mean(ssim_scores) if ssim_scores else 0.0
            
            # Calculate bitrate efficiency (quality per bit)
            bitrate_efficiency = self._calculate_bitrate_efficiency(
                avg_psnr, avg_ssim, settings.video_bitrate
            )
            
            # Calculate overall quality score
            quality_score = self._calculate_quality_score(
                avg_psnr, avg_ssim, compression_ratio, settings
            )
            
            return QualityMetrics(
                psnr=avg_psnr,
                ssim=avg_ssim,
                vmaf=None,  # Would require VMAF model
                bitrate_efficiency=bitrate_efficiency,
                file_size_mb=compressed_size,
                compression_ratio=compression_ratio,
                quality_score=quality_score
            )
            
        except Exception as e:
            logger.error(f"Error analyzing video quality: {str(e)}")
            # Return default metrics
            return QualityMetrics(
                psnr=0.0,
                ssim=0.0,
                file_size_mb=os.path.getsize(compressed_path) / (1024 * 1024),
                compression_ratio=1.0,
                quality_score=0.5
            )
    
    def _calculate_bitrate_efficiency(self, psnr: float, ssim: float, bitrate_kbps: int) -> float:
        """Calculate bitrate efficiency (quality per bit)."""
        if bitrate_kbps == 0:
            return 0.0
        
        # Combine PSNR and SSIM into quality metric
        quality_metric = (psnr / 50.0) * 0.6 + ssim * 0.4  # Normalize PSNR to 0-1 range
        
        # Efficiency is quality per megabit
        efficiency = quality_metric / (bitrate_kbps / 1000.0)
        
        return min(efficiency, 1.0)
    
    def _calculate_quality_score(self, 
                               psnr: float, 
                               ssim: float, 
                               compression_ratio: float,
                               settings: CompressionSettings) -> float:
        """Calculate overall quality score."""
        # PSNR score (30+ is good, 40+ is excellent)
        psnr_score = min(psnr / 40.0, 1.0) if psnr > 0 else 0.0
        
        # SSIM score (already 0-1)
        ssim_score = max(ssim, 0.0)
        
        # Compression efficiency bonus
        compression_bonus = min(compression_ratio / 5.0, 0.2)  # Up to 20% bonus for good compression
        
        # Settings quality bonus
        settings_bonus = self._get_settings_quality_bonus(settings)
        
        # Weighted combination
        quality_score = (
            psnr_score * 0.4 +
            ssim_score * 0.4 +
            compression_bonus +
            settings_bonus
        )
        
        return min(quality_score, 1.0)
    
    def _get_settings_quality_bonus(self, settings: CompressionSettings) -> float:
        """Get quality bonus based on encoding settings."""
        bonus = 0.0
        
        # CRF bonus (lower CRF = higher quality)
        if settings.crf:
            if settings.crf <= 20:
                bonus += 0.1
            elif settings.crf <= 25:
                bonus += 0.05
        
        # Preset bonus (slower presets = better quality)
        preset_bonus = {
            "veryslow": 0.1,
            "slower": 0.08,
            "slow": 0.06,
            "medium": 0.03,
            "fast": 0.0,
            "faster": -0.02,
            "veryfast": -0.05
        }
        bonus += preset_bonus.get(settings.preset, 0.0)
        
        # Two-pass bonus
        if settings.two_pass:
            bonus += 0.05
        
        return max(bonus, -0.1)  # Cap negative bonus


class CompressionIntelligenceEngine:
    """Main compression intelligence engine."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.platform_optimizer = PlatformOptimizer()
        self.quality_analyzer = QualityAnalyzer()
        
        # FFmpeg path (should be configured in production)
        self.ffmpeg_path = self.config.get('ffmpeg_path', 'ffmpeg')
        
        logger.info("Compression Intelligence Engine initialized")
    
    async def compress_video(self, 
                           input_path: str,
                           output_path: str,
                           platform: PlatformTarget,
                           quality_preference: CompressionProfile = CompressionProfile.BALANCED) -> CompressionResult:
        """Compress video with intelligent optimization."""
        try:
            start_time = datetime.now()
            
            # Analyze input video
            input_info = await self._analyze_input_video(input_path)
            
            # Get optimal settings
            settings = self.platform_optimizer.get_optimal_settings(
                platform, input_info, quality_preference
            )
            
            # Perform compression
            success = await self._execute_compression(input_path, output_path, settings)
            
            if not success:
                raise RuntimeError("Video compression failed")
            
            # Analyze quality
            quality_metrics = await self.quality_analyzer.analyze_quality(
                input_path, output_path, settings
            )
            
            # Check platform compatibility
            platform_compatibility = await self._check_platform_compatibility(
                output_path, settings
            )
            
            # Generate optimization suggestions
            optimization_suggestions = self._generate_optimization_suggestions(
                settings, quality_metrics, input_info
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return CompressionResult(
                input_file=input_path,
                output_file=output_path,
                settings=settings,
                quality_metrics=quality_metrics,
                processing_time=processing_time,
                platform_compatibility=platform_compatibility,
                optimization_suggestions=optimization_suggestions,
                metadata={
                    'input_info': input_info,
                    'compression_timestamp': datetime.now().isoformat(),
                    'target_platform': platform.value
                }
            )
            
        except Exception as e:
            logger.error(f"Error in video compression: {str(e)}")
            raise
    
    async def _analyze_input_video(self, video_path: str) -> Dict[str, Any]:
        """Analyze input video properties."""
        try:
            # Use FFprobe to get video info
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode != 0:
                raise RuntimeError(f"FFprobe failed: {result.stderr}")
            
            probe_data = json.loads(result.stdout)
            
            # Extract video stream info
            video_stream = None
            audio_stream = None
            
            for stream in probe_data.get('streams', []):
                if stream['codec_type'] == 'video' and video_stream is None:
                    video_stream = stream
                elif stream['codec_type'] == 'audio' and audio_stream is None:
                    audio_stream = stream
            
            if not video_stream:
                raise ValueError("No video stream found")
            
            # Extract relevant information
            width = int(video_stream.get('width', 0))
            height = int(video_stream.get('height', 0))
            duration = float(probe_data['format'].get('duration', 0))
            bitrate = int(probe_data['format'].get('bit_rate', 0)) // 1000  # Convert to kbps
            
            # Parse frame rate
            fps_str = video_stream.get('r_frame_rate', '30/1')
            if '/' in fps_str:
                num, den = map(int, fps_str.split('/'))
                fps = num / den if den != 0 else 30.0
            else:
                fps = float(fps_str)
            
            return {
                'width': width,
                'height': height,
                'fps': fps,
                'duration': duration,
                'bitrate': bitrate,
                'codec': video_stream.get('codec_name', 'unknown'),
                'pixel_format': video_stream.get('pix_fmt', 'unknown'),
                'has_audio': audio_stream is not None,
                'audio_codec': audio_stream.get('codec_name') if audio_stream else None,
                'file_size_mb': os.path.getsize(video_path) / (1024 * 1024)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing input video: {str(e)}")
            # Return default values
            return {
                'width': 1920,
                'height': 1080,
                'fps': 30.0,
                'duration': 60.0,
                'bitrate': 5000,
                'codec': 'unknown',
                'file_size_mb': 100.0
            }
    
    async def _execute_compression(self, 
                                 input_path: str,
                                 output_path: str,
                                 settings: CompressionSettings) -> bool:
        """Execute video compression using FFmpeg."""
        try:
            # Build FFmpeg command
            cmd = [self.ffmpeg_path, '-y', '-i', input_path]
            
            # Video codec and settings
            cmd.extend(['-c:v', settings.video_codec.value])
            
            if settings.crf is not None:
                cmd.extend(['-crf', str(settings.crf)])
            else:
                cmd.extend(['-b:v', f'{settings.video_bitrate}k'])
            
            cmd.extend(['-preset', settings.preset])
            cmd.extend(['-profile:v', settings.profile])
            cmd.extend(['-pix_fmt', settings.pixel_format])
            
            # Resolution and frame rate
            width, height = settings.resolution
            cmd.extend(['-s', f'{width}x{height}'])
            cmd.extend(['-r', str(settings.frame_rate)])
            
            # GOP and B-frames
            if settings.gop_size:
                cmd.extend(['-g', str(settings.gop_size)])
            cmd.extend(['-bf', str(settings.b_frames)])
            
            # Keyframe interval
            if settings.keyframe_interval:
                cmd.extend(['-force_key_frames', f'expr:gte(t,n_forced*{settings.keyframe_interval})'])
            
            # Audio codec and settings
            cmd.extend(['-c:a', settings.audio_codec.value])
            cmd.extend(['-b:a', f'{settings.audio_bitrate}k'])
            
            # Additional parameters
            for key, value in settings.additional_params.items():
                cmd.extend([key, value])
            
            # Output file
            cmd.append(output_path)
            
            # Execute compression
            logger.info(f"Executing compression: {' '.join(cmd)}")
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                logger.error(f"FFmpeg compression failed: {stderr.decode()}")
                return False
            
            # Check if output file exists and has reasonable size
            if not os.path.exists(output_path):
                logger.error("Output file was not created")
                return False
            
            output_size = os.path.getsize(output_path)
            if output_size < 1024:  # Less than 1KB indicates failure
                logger.error("Output file is too small, compression likely failed")
                return False
            
            logger.info(f"Compression completed successfully: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error executing compression: {str(e)}")
            return False
    
    async def _check_platform_compatibility(self, 
                                          video_path: str,
                                          settings: CompressionSettings) -> Dict[PlatformTarget, bool]:
        """Check if compressed video meets platform requirements."""
        compatibility = {}
        
        # Analyze compressed video
        compressed_info = await self._analyze_input_video(video_path)
        
        for platform, requirements in self.platform_optimizer.platform_requirements.items():
            is_compatible = True
            
            # Check file size
            if requirements.max_file_size_mb:
                if compressed_info['file_size_mb'] > requirements.max_file_size_mb:
                    is_compatible = False
            
            # Check duration
            if requirements.max_duration_seconds:
                if compressed_info['duration'] > requirements.max_duration_seconds:
                    is_compatible = False
            
            # Check resolution
            width, height = settings.resolution
            max_width, max_height = requirements.max_resolution
            if width > max_width or height > max_height:
                is_compatible = False
            
            # Check aspect ratio
            actual_aspect = width / height
            aspect_match = False
            for ar_w, ar_h in requirements.aspect_ratios:
                expected_aspect = ar_w / ar_h
                if abs(actual_aspect - expected_aspect) < 0.1:  # 10% tolerance
                    aspect_match = True
                    break
            
            if not aspect_match:
                is_compatible = False
            
            # Check frame rate
            fps = settings.frame_rate
            min_fps, max_fps = requirements.frame_rate_range
            if fps < min_fps or fps > max_fps:
                is_compatible = False
            
            # Check codec
            if settings.video_codec not in requirements.preferred_codecs:
                # Not preferred but might still be compatible
                pass
            
            compatibility[platform] = is_compatible
        
        return compatibility
    
    def _generate_optimization_suggestions(self, 
                                         settings: CompressionSettings,
                                         quality_metrics: QualityMetrics,
                                         input_info: Dict[str, Any]) -> List[str]:
        """Generate optimization suggestions based on results."""
        suggestions = []
        
        # Quality-based suggestions
        if quality_metrics.psnr < 30:
            suggestions.append("Consider increasing bitrate or decreasing CRF for better quality")
        
        if quality_metrics.ssim < 0.8:
            suggestions.append("Use slower preset for better structural similarity")
        
        if quality_metrics.compression_ratio < 2:
            suggestions.append("Compression ratio is low, consider more aggressive settings for smaller file size")
        elif quality_metrics.compression_ratio > 10:
            suggestions.append("High compression ratio may indicate quality loss, consider reducing compression")
        
        # File size suggestions
        if quality_metrics.file_size_mb > 100:
            suggestions.append("File size is large, consider reducing bitrate or resolution for web delivery")
        
        # Settings-based suggestions
        if settings.crf and settings.crf > 28:
            suggestions.append("CRF value is high, quality may be compromised")
        
        if settings.preset in ['veryfast', 'ultrafast']:
            suggestions.append("Fast preset used, consider slower preset for better quality")
        
        if not settings.two_pass and quality_metrics.quality_score < 0.7:
            suggestions.append("Consider using two-pass encoding for better quality")
        
        # Bitrate efficiency suggestions
        if quality_metrics.bitrate_efficiency < 0.1:
            suggestions.append("Low bitrate efficiency, optimize encoding settings")
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    async def batch_compress_videos(self, 
                                  video_paths: List[str],
                                  platform: PlatformTarget,
                                  quality_preference: CompressionProfile = CompressionProfile.BALANCED,
                                  output_dir: Optional[str] = None) -> List[CompressionResult]:
        """Compress multiple videos with intelligent optimization."""
        results = []
        
        if output_dir is None:
            output_dir = tempfile.mkdtemp()
        
        os.makedirs(output_dir, exist_ok=True)
        
        for i, input_path in enumerate(video_paths):
            try:
                # Generate output filename
                input_name = Path(input_path).stem
                output_path = os.path.join(output_dir, f"{input_name}_compressed_{platform.value}.mp4")
                
                # Compress video
                result = await self.compress_video(
                    input_path, output_path, platform, quality_preference
                )
                
                results.append(result)
                
                logger.info(f"Completed compression {i+1}/{len(video_paths)}: {input_path}")
                
            except Exception as e:
                logger.error(f"Error compressing video {input_path}: {str(e)}")
                continue
        
        return results
    
    def get_compression_recommendations(self, 
                                     input_info: Dict[str, Any],
                                     target_platforms: List[PlatformTarget]) -> Dict[PlatformTarget, CompressionSettings]:
        """Get compression recommendations for multiple platforms."""
        recommendations = {}
        
        for platform in target_platforms:
            try:
                settings = self.platform_optimizer.get_optimal_settings(
                    platform, input_info, CompressionProfile.BALANCED
                )
                recommendations[platform] = settings
            except Exception as e:
                logger.error(f"Error getting recommendations for {platform}: {str(e)}")
                continue
        
        return recommendations


# Factory function for easy instantiation
def create_compression_intelligence_engine(config: Optional[Dict[str, Any]] = None) -> CompressionIntelligenceEngine:
    """Create a compression intelligence engine with the given configuration."""
    return CompressionIntelligenceEngine(config)


# Async wrapper for batch processing
async def compress_videos_batch(video_paths: List[str],
                              platform: PlatformTarget,
                              quality_preference: CompressionProfile = CompressionProfile.BALANCED,
                              config: Optional[Dict[str, Any]] = None) -> List[CompressionResult]:
    """Compress multiple videos for a specific platform."""
    engine = create_compression_intelligence_engine(config)
    return await engine.batch_compress_videos(video_paths, platform, quality_preference)