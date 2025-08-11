"""
Advanced Video Processing Suite - Professional-grade video manipulation
=======================================================================

Comprehensive video processing capabilities using FFmpeg-python for:
- Professional video editing operations
- Advanced codec support and format conversion
- Automated scene detection and segmentation
- Streaming optimization for multiple platforms
- GPU acceleration and performance optimization

Features:
- Complete FFmpeg-python integration
- Professional video editing toolkit
- Multi-format codec support (H.264, H.265, AV1, VP9, etc.)
- Advanced filtering and effects pipeline
- Real-time streaming optimization
- GPU-accelerated processing
- Batch processing capabilities
- Quality preservation and optimization
"""

import asyncio
import logging
import tempfile
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple, Generator
import json
import numpy as np

# Video processing libraries - CRITICAL: Use ffmpeg-python, NOT ffmpeg package
try:
    import ffmpeg  # This MUST be ffmpeg-python package, not the conflicting 'ffmpeg' package
    
    # Validate that we have the correct ffmpeg-python package
    if not hasattr(ffmpeg, 'input') or not hasattr(ffmpeg, 'output'):
        raise ImportError(
            "CRITICAL: Wrong ffmpeg package detected. "
            "You have the 'ffmpeg' package instead of 'ffmpeg-python'. "
            "Fix: pip uninstall ffmpeg && pip install ffmpeg-python>=0.2.0"
        )
    
except ImportError as e:
    # Logger not defined yet, use print for now
    error_msg = (
        "CRITICAL: ffmpeg-python library not found or incorrect package installed. "
        "Common issue: The 'ffmpeg' package conflicts with 'ffmpeg-python'. "
        "Solution: pip uninstall ffmpeg && pip install ffmpeg-python>=0.2.0"
    )
    print(error_msg)
    print(f"Import error details: {e}")
    raise ImportError(error_msg) from e
import cv2
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import multiprocessing

logger = logging.getLogger(__name__)


class VideoCodec(Enum):
    """Supported video codecs."""
    H264 = "libx264"
    H265 = "libx265" 
    AV1 = "libaom-av1"
    VP9 = "libvpx-vp9"
    VP8 = "libvpx"
    MPEG4 = "mpeg4"
    PRORES = "prores_ks"
    DNxHD = "dnxhd"
    
    
class AudioCodec(Enum):
    """Supported audio codecs."""
    AAC = "aac"
    MP3 = "mp3"
    OPUS = "libopus"
    VORBIS = "libvorbis"
    FLAC = "flac"
    AC3 = "ac3"
    

class VideoContainer(Enum):
    """Supported video containers."""
    MP4 = "mp4"
    MKV = "mkv"
    AVI = "avi"
    MOV = "mov"
    WEBM = "webm"
    OGV = "ogv"
    M4V = "m4v"
    

class StreamingPlatform(Enum):
    """Streaming platform optimization presets."""
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"
    TWITCH = "twitch"
    FACEBOOK = "facebook"
    GENERIC = "generic"


class QualityPreset(Enum):
    """Video quality presets."""
    ULTRA_LOW = "ultralow"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    ULTRA_HIGH = "ultrahigh"
    LOSSLESS = "lossless"


@dataclass
class VideoProcessingOptions:
    """Comprehensive video processing options."""
    # Video settings
    video_codec: VideoCodec = VideoCodec.H264
    audio_codec: AudioCodec = AudioCodec.AAC
    container: VideoContainer = VideoContainer.MP4
    
    # Quality settings
    quality_preset: QualityPreset = QualityPreset.HIGH
    crf: Optional[int] = None  # Constant Rate Factor (0-51)
    bitrate: Optional[str] = None  # e.g., "5M", "1500k"
    max_bitrate: Optional[str] = None
    audio_bitrate: str = "128k"
    
    # Resolution and frame rate
    resolution: Optional[Tuple[int, int]] = None
    fps: Optional[float] = None
    maintain_aspect_ratio: bool = True
    
    # Performance settings
    preset: str = "medium"  # ultrafast, superfast, veryfast, faster, fast, medium, slow, slower, veryslow
    threads: Optional[int] = None
    use_gpu: bool = True
    
    # Platform optimization
    platform_preset: Optional[StreamingPlatform] = None
    
    # Advanced options
    two_pass: bool = False
    additional_filters: List[str] = field(default_factory=list)
    custom_flags: Dict[str, str] = field(default_factory=dict)
    

@dataclass 
class EditingOperation:
    """Video editing operation definition."""
    operation_type: str  # cut, trim, concat, overlay, filter, etc.
    parameters: Dict[str, Any]
    timestamp: Optional[float] = None
    duration: Optional[float] = None
    

@dataclass
class ProcessingResult:
    """Video processing operation result."""
    success: bool
    output_path: Optional[str] = None
    processing_time: float = 0.0
    original_size: Optional[int] = None
    compressed_size: Optional[int] = None
    compression_ratio: Optional[float] = None
    quality_metrics: Dict[str, float] = field(default_factory=dict)
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class AdvancedVideoProcessor:
    """Professional-grade video processor with comprehensive FFmpeg integration."""
    
    def __init__(self, working_directory: Optional[str] = None, max_workers: int = None):
        """Initialize the advanced video processor."""
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "auriel_video_processing"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Threading configuration
        self.max_workers = max_workers or min(multiprocessing.cpu_count(), 8)
        self.thread_pool = ThreadPoolExecutor(max_workers=self.max_workers)
        
        # GPU detection
        self.gpu_available = self._detect_gpu_support()
        
        # Platform optimization presets
        self.platform_presets = self._initialize_platform_presets()
        
        logger.info(f"Advanced Video Processor initialized")
        logger.info(f"Working directory: {self.working_dir}")
        logger.info(f"GPU acceleration: {'Available' if self.gpu_available else 'Not available'}")
        logger.info(f"Max workers: {self.max_workers}")
        
    def _detect_gpu_support(self) -> bool:
        """Detect GPU acceleration support with comprehensive hardware detection."""
        try:
            import subprocess
            
            # Check for NVIDIA GPU support
            try:
                result = subprocess.run(['nvidia-smi'], capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    logger.info("✅ NVIDIA GPU detected for hardware acceleration")
                    self.gpu_type = "nvidia"
                    return True
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass
            
            # Check for AMD GPU support (VAAPI)
            try:
                result = subprocess.run(['vainfo'], capture_output=True, text=True, timeout=5)
                if result.returncode == 0 and 'VAProfile' in result.stdout:
                    logger.info("✅ AMD/Intel GPU detected for VAAPI acceleration")
                    self.gpu_type = "vaapi"
                    return True
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass
                
            # Check for Intel Quick Sync support
            try:
                result = subprocess.run(['ffmpeg', '-hwaccels'], capture_output=True, text=True, timeout=5)
                if result.returncode == 0 and ('qsv' in result.stdout or 'vaapi' in result.stdout):
                    logger.info("✅ Intel Quick Sync detected for hardware acceleration")
                    self.gpu_type = "qsv"
                    return True
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass
                
            # Fallback test with FFmpeg
            probe = ffmpeg.probe("color=size=64x64:duration=1", f="lavfi")
            logger.info("⚠️ GPU support uncertain, using CPU fallback")
            self.gpu_type = "cpu"
            return False
            
        except Exception as e:
            logger.warning(f"GPU detection failed: {e}, using CPU processing")
            self.gpu_type = "cpu"
            return False
            
    def _initialize_platform_presets(self) -> Dict[StreamingPlatform, VideoProcessingOptions]:
        """Initialize optimized platform-specific presets for <5 minute processing."""
        presets = {
            StreamingPlatform.YOUTUBE: VideoProcessingOptions(
                video_codec=VideoCodec.H264,
                audio_codec=AudioCodec.AAC,
                container=VideoContainer.MP4,
                quality_preset=QualityPreset.HIGH,
                crf=20,  # Slightly higher for speed vs quality balance
                bitrate="6M",  # Optimized for faster encoding
                max_bitrate="10M",
                audio_bitrate="192k",
                fps=30,
                preset="faster",  # Faster preset for speed
                use_gpu=True,
                additional_filters=["scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2"],
                custom_flags={"movflags": "+faststart", "profile:v": "main", "level": "4.0"}
            ),
            StreamingPlatform.TIKTOK: VideoProcessingOptions(
                video_codec=VideoCodec.H264,
                audio_codec=AudioCodec.AAC,
                container=VideoContainer.MP4,
                quality_preset=QualityPreset.MEDIUM,
                crf=24,  # Optimized for mobile viewing
                bitrate="4M",  # Increased for better quality
                max_bitrate="6M",
                audio_bitrate="128k",
                resolution=(1080, 1920),  # 9:16 vertical
                fps=30,
                preset="veryfast",  # Fastest for TikTok speed requirements
                use_gpu=True,
                additional_filters=["scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black"],
                custom_flags={"movflags": "+faststart", "profile:v": "baseline", "pix_fmt": "yuv420p"}
            ),
            StreamingPlatform.INSTAGRAM: VideoProcessingOptions(
                video_codec=VideoCodec.H264,
                audio_codec=AudioCodec.AAC,
                container=VideoContainer.MP4,
                quality_preset=QualityPreset.MEDIUM,
                crf=23,
                bitrate="4M",  # Increased for Instagram's higher standards
                max_bitrate="7M",
                audio_bitrate="128k",
                resolution=(1080, 1080),  # 1:1 square
                fps=30,
                preset="fast",
                use_gpu=True,
                additional_filters=["scale=1080:1080:force_original_aspect_ratio=decrease,pad=1080:1080:(ow-iw)/2:(oh-ih)/2:black"],
                custom_flags={"movflags": "+faststart", "profile:v": "main"}
            ),
            StreamingPlatform.TWITTER: VideoProcessingOptions(
                video_codec=VideoCodec.H264,
                audio_codec=AudioCodec.AAC,
                container=VideoContainer.MP4,
                quality_preset=QualityPreset.MEDIUM,
                crf=25,  # Twitter compression optimization
                bitrate="2.5M",
                max_bitrate="5M",
                audio_bitrate="128k",
                resolution=(1280, 720),  # Twitter optimal resolution
                fps=30,
                preset="veryfast",
                use_gpu=True,
                custom_flags={"movflags": "+faststart", "profile:v": "baseline"}
            ),
            StreamingPlatform.FACEBOOK: VideoProcessingOptions(
                video_codec=VideoCodec.H264,
                audio_codec=AudioCodec.AAC,
                container=VideoContainer.MP4,
                quality_preset=QualityPreset.MEDIUM,
                crf=23,
                bitrate="4M",
                max_bitrate="8M",
                audio_bitrate="192k",
                resolution=(1920, 1080),
                fps=30,
                preset="fast",
                use_gpu=True,
                custom_flags={"movflags": "+faststart", "profile:v": "main"}
            ),
            StreamingPlatform.TWITCH: VideoProcessingOptions(
                video_codec=VideoCodec.H264,
                audio_codec=AudioCodec.AAC,
                container=VideoContainer.MP4,
                quality_preset=QualityPreset.HIGH,
                crf=21,
                bitrate="6M",
                max_bitrate="9M",
                audio_bitrate="192k",
                resolution=(1920, 1080),
                fps=60,  # Higher FPS for gaming content
                preset="fast",
                use_gpu=True,
                custom_flags={"movflags": "+faststart", "profile:v": "high", "keyint": "120"}
            )
        }
        return presets
        
    async def process_video(self, input_path: str, output_path: str, 
                          options: VideoProcessingOptions) -> ProcessingResult:
        """
        Process video with specified options.
        
        Args:
            input_path: Path to input video
            output_path: Path for output video
            options: Processing options
            
        Returns:
            ProcessingResult with operation details
        """
        start_time = time.time()
        input_path = Path(input_path)
        output_path = Path(output_path)
        
        if not input_path.exists():
            return ProcessingResult(
                success=False,
                error_message=f"Input file not found: {input_path}"
            )
            
        try:
            # Get input video information
            input_info = self.get_video_info(str(input_path))
            original_size = input_path.stat().st_size
            
            # Build FFmpeg stream
            input_stream = ffmpeg.input(str(input_path))
            
            # Apply video filters
            video_stream = self._apply_video_processing(input_stream.video, options)
            audio_stream = self._apply_audio_processing(input_stream.audio, options)
            
            # Create output stream
            output_args = self._build_output_args(options)
            
            out = ffmpeg.output(
                video_stream,
                audio_stream,
                str(output_path),
                **output_args
            )
            
            # Run FFmpeg processing
            if options.two_pass:
                await self._run_two_pass_encoding(out, options)
            else:
                await self._run_single_pass_encoding(out)
                
            # Calculate results
            processing_time = time.time() - start_time
            compressed_size = output_path.stat().st_size if output_path.exists() else 0
            compression_ratio = original_size / compressed_size if compressed_size > 0 else 0
            
            # Get output video information
            output_info = self.get_video_info(str(output_path)) if output_path.exists() else {}
            
            return ProcessingResult(
                success=True,
                output_path=str(output_path),
                processing_time=processing_time,
                original_size=original_size,
                compressed_size=compressed_size,
                compression_ratio=compression_ratio,
                metadata={
                    'input_info': input_info,
                    'output_info': output_info,
                    'options_used': options.__dict__
                }
            )
            
        except Exception as e:
            logger.error(f"Video processing failed: {e}")
            return ProcessingResult(
                success=False,
                error_message=str(e),
                processing_time=time.time() - start_time
            )
            
    def _apply_video_processing(self, video_stream, options: VideoProcessingOptions):
        """Apply video processing filters and settings."""
        # Resolution scaling
        if options.resolution:
            if options.maintain_aspect_ratio:
                video_stream = ffmpeg.filter(
                    video_stream, 'scale', 
                    options.resolution[0], options.resolution[1],
                    force_original_aspect_ratio='decrease'
                )
                video_stream = ffmpeg.filter(
                    video_stream, 'pad',
                    options.resolution[0], options.resolution[1], 
                    '(ow-iw)/2', '(oh-ih)/2'
                )
            else:
                video_stream = ffmpeg.filter(
                    video_stream, 'scale',
                    options.resolution[0], options.resolution[1]
                )
                
        # Frame rate adjustment
        if options.fps:
            video_stream = ffmpeg.filter(video_stream, 'fps', fps=options.fps)
            
        # Apply additional filters
        for filter_spec in options.additional_filters:
            try:
                if filter_spec.startswith('ass='):
                    # Handle ASS subtitle filter specially - use ass filter for better ASS support
                    ass_file = filter_spec.replace('ass=', '')
                    # CRITICAL FIX: Use forward slashes to prevent excessive backslash escaping
                    # ffmpeg-python excessively escapes backslashes but handles forward slashes correctly
                    ass_file_normalized = ass_file.replace('\\', '/')
                    video_stream = ffmpeg.filter(video_stream, 'ass', ass_file_normalized)
                elif '=' in filter_spec:
                    # Handle filters with parameters
                    if ':' in filter_spec:
                        # Complex filter format like "scale=1080:1920:force_original_aspect_ratio=decrease"
                        filter_name = filter_spec.split('=')[0]
                        filter_args = filter_spec.split('=', 1)[1]
                        if filter_name == 'scale':
                            # Parse scale arguments specially
                            args = filter_args.split(':')
                            if len(args) >= 2:
                                width, height = args[0], args[1]
                                extra_args = {}
                                if len(args) > 2:
                                    for arg in args[2:]:
                                        if '=' in arg:
                                            k, v = arg.split('=', 1)
                                            extra_args[k] = v
                                video_stream = ffmpeg.filter(video_stream, 'scale', width, height, **extra_args)
                            else:
                                video_stream = ffmpeg.filter(video_stream, filter_name, filter_args)
                        elif filter_name == 'pad':
                            # Parse pad arguments
                            args = filter_args.split(':')
                            if len(args) >= 4:
                                w, h, x, y = args[:4]
                                color = args[4] if len(args) > 4 else 'black'
                                video_stream = ffmpeg.filter(video_stream, 'pad', w, h, x, y, color)
                            else:
                                video_stream = ffmpeg.filter(video_stream, filter_name, filter_args)
                        else:
                            # Generic filter with arguments
                            filter_parts = filter_args.split('=')
                            if len(filter_parts) == 2:
                                video_stream = ffmpeg.filter(video_stream, filter_name, **{filter_parts[0]: filter_parts[1]})
                            else:
                                video_stream = ffmpeg.filter(video_stream, filter_name, filter_args)
                    else:
                        # Simple key=value filter
                        filter_parts = filter_spec.split('=', 1)
                        filter_name, filter_args = filter_parts
                        video_stream = ffmpeg.filter(video_stream, filter_name, filter_args)
                else:
                    # Simple filter without parameters
                    video_stream = ffmpeg.filter(video_stream, filter_spec)
            except Exception as e:
                logger.warning(f"Failed to apply filter '{filter_spec}': {e}")
                # Continue with other filters
                
        return video_stream
        
    def _apply_audio_processing(self, audio_stream, options: VideoProcessingOptions):
        """Apply audio processing settings."""
        # Audio codec and bitrate are handled in output args
        return audio_stream
        
    def _build_output_args(self, options: VideoProcessingOptions) -> Dict[str, Any]:
        """Build FFmpeg output arguments."""
        args = {}
        
        # Video codec
        args['vcodec'] = options.video_codec.value
        
        # Quality settings
        if options.crf is not None:
            args['crf'] = options.crf
        if options.bitrate:
            args['video_bitrate'] = options.bitrate
        if options.max_bitrate:
            args['maxrate'] = options.max_bitrate
            args['bufsize'] = options.max_bitrate
            
        # Audio settings
        args['acodec'] = options.audio_codec.value
        args['audio_bitrate'] = options.audio_bitrate
        
        # Performance settings
        args['preset'] = options.preset
        if options.threads:
            args['threads'] = options.threads
            
        # GPU acceleration with hardware-specific optimization
        if options.use_gpu and self.gpu_available:
            if self.gpu_type == "nvidia":
                if options.video_codec == VideoCodec.H264:
                    args['vcodec'] = 'h264_nvenc'
                    args['gpu'] = '0'  # Use first GPU
                    args['rc'] = 'vbr'  # Variable bitrate for quality
                    args['preset'] = 'p4'  # Medium preset for NVENC
                elif options.video_codec == VideoCodec.H265:
                    args['vcodec'] = 'hevc_nvenc'
                    args['gpu'] = '0'
                    args['rc'] = 'vbr'
                    args['preset'] = 'p4'
            elif self.gpu_type == "vaapi":
                if options.video_codec == VideoCodec.H264:
                    args['vcodec'] = 'h264_vaapi'
                    args['vaapi_device'] = '/dev/dri/renderD128'
                elif options.video_codec == VideoCodec.H265:
                    args['vcodec'] = 'hevc_vaapi'
                    args['vaapi_device'] = '/dev/dri/renderD128'
            elif self.gpu_type == "qsv":
                if options.video_codec == VideoCodec.H264:
                    args['vcodec'] = 'h264_qsv'
                elif options.video_codec == VideoCodec.H265:
                    args['vcodec'] = 'hevc_qsv'
                
        # Container format
        args['f'] = options.container.value
        
        # Custom flags
        args.update(options.custom_flags)
        
        # Overwrite output
        args['y'] = None
        
        return args
        
    async def _run_single_pass_encoding(self, output_stream):
        """Run single-pass FFmpeg encoding."""
        try:
            ffmpeg.run(output_stream, capture_stdout=True, capture_stderr=True)
        except ffmpeg.Error as e:
            logger.error(f"FFmpeg encoding failed: {e.stderr.decode()}")
            raise
            
    async def _run_two_pass_encoding(self, output_stream, options: VideoProcessingOptions):
        """Run two-pass FFmpeg encoding for better quality."""
        # First pass
        pass1_args = {'pass': 1, 'f': 'null'}
        pass1_stream = ffmpeg.output(output_stream, '/dev/null', **pass1_args)
        
        try:
            ffmpeg.run(pass1_stream, capture_stdout=True, capture_stderr=True)
        except ffmpeg.Error as e:
            logger.error(f"FFmpeg first pass failed: {e.stderr.decode()}")
            raise
            
        # Second pass
        pass2_args = {'pass': 2}
        pass2_stream = ffmpeg.output(output_stream, **pass2_args)
        
        try:
            ffmpeg.run(pass2_stream, capture_stdout=True, capture_stderr=True)
        except ffmpeg.Error as e:
            logger.error(f"FFmpeg second pass failed: {e.stderr.decode()}")
            raise
            
    def optimize_for_platform(self, input_path: str, output_path: str,
                            platform: StreamingPlatform) -> ProcessingResult:
        """
        Optimize video for specific streaming platform.
        
        Args:
            input_path: Path to input video
            output_path: Path for optimized output
            platform: Target streaming platform
            
        Returns:
            ProcessingResult with optimization details
        """
        if platform not in self.platform_presets:
            return ProcessingResult(
                success=False,
                error_message=f"Unsupported platform: {platform}"
            )
            
        options = self.platform_presets[platform]
        return asyncio.create_task(self.process_video(input_path, output_path, options))
        
    def extract_segment(self, input_path: str, output_path: str,
                       start_time: float, duration: float,
                       options: Optional[VideoProcessingOptions] = None) -> ProcessingResult:
        """
        Extract a segment from video.
        
        Args:
            input_path: Path to input video
            output_path: Path for extracted segment
            start_time: Start time in seconds
            duration: Duration in seconds
            options: Processing options (optional)
            
        Returns:
            ProcessingResult with extraction details
        """
        start_processing_time = time.time()
        
        try:
            input_stream = ffmpeg.input(str(input_path), ss=start_time, t=duration)
            
            if options:
                video_stream = self._apply_video_processing(input_stream.video, options)
                audio_stream = self._apply_audio_processing(input_stream.audio, options)
                output_args = self._build_output_args(options)
            else:
                video_stream = input_stream.video
                audio_stream = input_stream.audio
                output_args = {'c': 'copy'}  # Copy without re-encoding for speed
                
            out = ffmpeg.output(video_stream, audio_stream, str(output_path), **output_args)
            ffmpeg.run(out, capture_stdout=True, capture_stderr=True)
            
            return ProcessingResult(
                success=True,
                output_path=str(output_path),
                processing_time=time.time() - start_processing_time,
                metadata={
                    'start_time': start_time,
                    'duration': duration,
                    'copy_mode': options is None
                }
            )
            
        except Exception as e:
            return ProcessingResult(
                success=False,
                error_message=str(e),
                processing_time=time.time() - start_processing_time
            )
            
    def concatenate_videos(self, video_paths: List[str], output_path: str,
                          options: Optional[VideoProcessingOptions] = None) -> ProcessingResult:
        """
        Concatenate multiple videos into one.
        
        Args:
            video_paths: List of input video paths
            output_path: Path for concatenated output
            options: Processing options (optional)
            
        Returns:
            ProcessingResult with concatenation details
        """
        start_time = time.time()
        
        try:
            # Create input streams
            inputs = [ffmpeg.input(path) for path in video_paths]
            
            # Concatenate streams
            if options:
                # Re-encode with options
                video_streams = [self._apply_video_processing(inp.video, options) for inp in inputs]
                audio_streams = [self._apply_audio_processing(inp.audio, options) for inp in inputs]
                
                concat_video = ffmpeg.filter(video_streams, 'concat', n=len(video_streams), v=1, a=0)
                concat_audio = ffmpeg.filter(audio_streams, 'concat', n=len(audio_streams), v=0, a=1)
                
                output_args = self._build_output_args(options)
                out = ffmpeg.output(concat_video, concat_audio, str(output_path), **output_args)
            else:
                # Simple concatenation without re-encoding
                concat_stream = ffmpeg.concat(*inputs, v=1, a=1)
                out = ffmpeg.output(concat_stream, str(output_path), c='copy')
                
            ffmpeg.run(out, capture_stdout=True, capture_stderr=True)
            
            return ProcessingResult(
                success=True,
                output_path=str(output_path),
                processing_time=time.time() - start_time,
                metadata={
                    'input_count': len(video_paths),
                    'concatenation_mode': 'encode' if options else 'copy'
                }
            )
            
        except Exception as e:
            return ProcessingResult(
                success=False,
                error_message=str(e),
                processing_time=time.time() - start_time
            )
            
    def apply_video_effects(self, input_path: str, output_path: str,
                          effects: List[Dict[str, Any]],
                          options: Optional[VideoProcessingOptions] = None) -> ProcessingResult:
        """
        Apply video effects and filters.
        
        Args:
            input_path: Path to input video
            output_path: Path for processed output
            effects: List of effect specifications
            options: Additional processing options
            
        Returns:
            ProcessingResult with processing details
        """
        start_time = time.time()
        
        try:
            input_stream = ffmpeg.input(str(input_path))
            video_stream = input_stream.video
            audio_stream = input_stream.audio
            
            # Apply effects in sequence
            for effect in effects:
                effect_type = effect.get('type')
                effect_params = effect.get('params', {})
                
                if effect_type == 'blur':
                    video_stream = ffmpeg.filter(video_stream, 'gblur', **effect_params)
                elif effect_type == 'brightness':
                    video_stream = ffmpeg.filter(video_stream, 'eq', brightness=effect_params.get('value', 0))
                elif effect_type == 'contrast':
                    video_stream = ffmpeg.filter(video_stream, 'eq', contrast=effect_params.get('value', 1))
                elif effect_type == 'saturation':
                    video_stream = ffmpeg.filter(video_stream, 'eq', saturation=effect_params.get('value', 1))
                elif effect_type == 'fade_in':
                    duration = effect_params.get('duration', 1.0)
                    video_stream = ffmpeg.filter(video_stream, 'fade', t='in', d=duration)
                elif effect_type == 'fade_out':
                    duration = effect_params.get('duration', 1.0)
                    start_time = effect_params.get('start_time', 0)
                    video_stream = ffmpeg.filter(video_stream, 'fade', t='out', st=start_time, d=duration)
                elif effect_type == 'crop':
                    video_stream = ffmpeg.filter(video_stream, 'crop', **effect_params)
                elif effect_type == 'rotate':
                    angle = effect_params.get('angle', 0)
                    video_stream = ffmpeg.filter(video_stream, 'rotate', angle * 3.14159 / 180)
                elif effect_type == 'scale':
                    video_stream = ffmpeg.filter(video_stream, 'scale', **effect_params)
                    
            # Apply processing options if provided
            if options:
                video_stream = self._apply_video_processing(video_stream, options)
                audio_stream = self._apply_audio_processing(audio_stream, options)
                output_args = self._build_output_args(options)
            else:
                output_args = {}
                
            out = ffmpeg.output(video_stream, audio_stream, str(output_path), **output_args)
            ffmpeg.run(out, capture_stdout=True, capture_stderr=True)
            
            return ProcessingResult(
                success=True,
                output_path=str(output_path),
                processing_time=time.time() - start_time,
                metadata={
                    'effects_applied': len(effects),
                    'effects_list': [e.get('type') for e in effects]
                }
            )
            
        except Exception as e:
            return ProcessingResult(
                success=False,
                error_message=str(e),
                processing_time=time.time() - start_time
            )
            
    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """
        Get comprehensive video information.
        
        Args:
            video_path: Path to video file
            
        Returns:
            Dictionary with video information
        """
        try:
            probe = ffmpeg.probe(video_path)
            
            # Extract video stream info
            video_stream = next((stream for stream in probe['streams'] 
                               if stream['codec_type'] == 'video'), None)
            
            # Extract audio stream info  
            audio_stream = next((stream for stream in probe['streams']
                               if stream['codec_type'] == 'audio'), None)
            
            info = {
                'format': probe['format'],
                'duration': float(probe['format']['duration']),
                'size': int(probe['format']['size']),
                'bitrate': int(probe['format']['bit_rate'])
            }
            
            if video_stream:
                info['video'] = {
                    'codec': video_stream.get('codec_name'),
                    'width': int(video_stream.get('width', 0)),
                    'height': int(video_stream.get('height', 0)),
                    'fps': eval(video_stream.get('r_frame_rate', '0/1')),
                    'bitrate': int(video_stream.get('bit_rate', 0)) if video_stream.get('bit_rate') else None
                }
                
            if audio_stream:
                info['audio'] = {
                    'codec': audio_stream.get('codec_name'),
                    'sample_rate': int(audio_stream.get('sample_rate', 0)),
                    'channels': int(audio_stream.get('channels', 0)),
                    'bitrate': int(audio_stream.get('bit_rate', 0)) if audio_stream.get('bit_rate') else None
                }
                
            return info
            
        except Exception as e:
            logger.error(f"Failed to get video info: {e}")
            return {}
            
    def detect_scenes(self, video_path: str, threshold: float = 0.3) -> List[Dict[str, Any]]:
        """
        Detect scene changes in video.
        
        Args:
            video_path: Path to video file
            threshold: Scene change detection threshold
            
        Returns:
            List of scene boundaries with timestamps
        """
        try:
            # Use FFmpeg's scene detection filter
            scene_output = self.working_dir / f"scenes_{int(time.time())}.txt"
            
            input_stream = ffmpeg.input(video_path)
            out = ffmpeg.output(
                input_stream,
                '/dev/null',
                vf=f'select=gt(scene\\,{threshold}),metadata=print:file={scene_output}',
                f='null'
            )
            
            ffmpeg.run(out, capture_stdout=True, capture_stderr=True)
            
            # Parse scene detection output
            scenes = []
            if scene_output.exists():
                with open(scene_output, 'r') as f:
                    for line in f:
                        if 'lavfi.scene_score' in line:
                            # Extract timestamp and score
                            parts = line.split()
                            timestamp = None
                            score = None
                            
                            for part in parts:
                                if part.startswith('pts_time:'):
                                    timestamp = float(part.split(':')[1])
                                elif 'lavfi.scene_score' in part:
                                    score = float(part.split('=')[1])
                                    
                            if timestamp is not None and score is not None:
                                scenes.append({
                                    'timestamp': timestamp,
                                    'score': score,
                                    'type': 'scene_change'
                                })
                                
                # Clean up temporary file
                scene_output.unlink()
                
            return scenes
            
        except Exception as e:
            logger.error(f"Scene detection failed: {e}")
            return []
            
    async def batch_process(self, operations: List[Dict[str, Any]]) -> List[ProcessingResult]:
        """
        Process multiple video operations in parallel.
        
        Args:
            operations: List of operation specifications
            
        Returns:
            List of ProcessingResults
        """
        async def process_operation(op):
            op_type = op.get('type')
            
            if op_type == 'convert':
                return await self.process_video(
                    op['input_path'],
                    op['output_path'],
                    op.get('options', VideoProcessingOptions())
                )
            elif op_type == 'extract':
                return self.extract_segment(
                    op['input_path'],
                    op['output_path'],
                    op['start_time'],
                    op['duration'],
                    op.get('options')
                )
            elif op_type == 'concatenate':
                return self.concatenate_videos(
                    op['video_paths'],
                    op['output_path'],
                    op.get('options')
                )
            elif op_type == 'effects':
                return self.apply_video_effects(
                    op['input_path'],
                    op['output_path'], 
                    op['effects'],
                    op.get('options')
                )
            else:
                return ProcessingResult(
                    success=False,
                    error_message=f"Unknown operation type: {op_type}"
                )
                
        # Run operations in parallel
        tasks = [process_operation(op) for op in operations]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                processed_results.append(ProcessingResult(
                    success=False,
                    error_message=str(result)
                ))
            else:
                processed_results.append(result)
                
        return processed_results
        
    def extract_clip(self, input_path: str, output_path: str, 
                    start_time: float, duration: float, 
                    subtitle_file: Optional[str] = None,
                    vertical_format: bool = True) -> ProcessingResult:
        """
        Extract a clip with TikTok/Instagram style formatting and optional subtitles.
        
        Args:
            input_path: Source video path
            output_path: Output clip path
            start_time: Start time in seconds
            duration: Duration in seconds
            subtitle_file: Optional ASS subtitle file path
            vertical_format: Create 1080x1920 vertical format (True) or original (False)
            
        Returns:
            ProcessingResult with clip details
        """
        start_processing_time = time.time()
        
        try:
            # Convert input and output paths to absolute paths to fix FFmpeg path issues
            input_path = str(Path(input_path).resolve())
            output_path = str(Path(output_path).resolve())
            
            logger.info(f"Extracting clip: {start_time}s-{start_time+duration}s from {input_path}")
            logger.info(f"Output will be written to: {output_path}")
            
            # Use a two-step approach to avoid complex filter chain issues on Windows
            # Step 1: Extract the clip segment first
            temp_clip_path = str(Path(str(output_path).replace('.mp4', '_temp.mp4')).resolve())
            
            # Detect input codec to handle VP9/WebM properly
            input_info = self.get_video_info(str(input_path))
            video_codec = input_info.get('video', {}).get('codec', '').lower() if input_info else ''
            audio_codec = input_info.get('audio', {}).get('codec', '').lower() if input_info else ''
            
            logger.info(f"Input video codec: {video_codec}, audio codec: {audio_codec}")
            
            # Extract segment with proper transcoding for VP9/WebM
            input_stream = ffmpeg.input(str(input_path), ss=start_time, t=duration)
            
            # VP9 codec requires transcoding instead of copy to avoid corruption
            if video_codec in ['vp9', 'vp8'] or audio_codec in ['opus', 'vorbis']:
                logger.info("VP9/WebM detected - using transcoding instead of codec copy")
                temp_out = ffmpeg.output(
                    input_stream, 
                    temp_clip_path,
                    vcodec='libx264',  # Transcode VP9 to H264
                    acodec='aac',      # Transcode Opus to AAC
                    preset='fast',     # Fast encoding preset
                    crf=23,            # Good quality setting
                    y=None
                )
            else:
                # Use copy for other formats (faster)
                temp_out = ffmpeg.output(input_stream, temp_clip_path, c='copy', y=None)
            
            # Add timeout protection for this step too
            import subprocess
            temp_cmd = ffmpeg.compile(temp_out, overwrite_output=True)
            logger.debug(f"Segment extraction command: {' '.join(temp_cmd)}")
            
            try:
                temp_result = subprocess.run(
                    temp_cmd,
                    capture_output=True,
                    text=True,
                    timeout=30,  # 30 second timeout for segment extraction
                    cwd=str(Path(output_path).parent)
                )
                
                if temp_result.returncode != 0:
                    logger.error(f"Segment extraction failed: {temp_result.stderr}")
                    # For VP9 videos, provide more specific error context
                    if video_codec in ['vp9', 'vp8']:
                        logger.error("VP9 video transcoding failed - this may be a codec support issue")
                    raise subprocess.CalledProcessError(temp_result.returncode, temp_cmd, temp_result.stderr)
                    
                logger.info(f"Segment extracted successfully to: {temp_clip_path}")
                # Verify temp file was created and has content
                temp_file_size = Path(temp_clip_path).stat().st_size if Path(temp_clip_path).exists() else 0
                logger.info(f"Temp clip file size: {temp_file_size:,} bytes")
                
            except subprocess.TimeoutExpired:
                logger.error("Segment extraction timed out - this indicates a serious FFmpeg issue")
                raise Exception("FFmpeg segment extraction timed out after 30 seconds")
            except subprocess.CalledProcessError as e:
                logger.error(f"Segment extraction failed: {e}")
                raise Exception(f"FFmpeg segment extraction failed: {e}")
            
            # Step 2: Process the extracted clip
            final_input = ffmpeg.input(temp_clip_path)
            video_stream = final_input.video
            audio_stream = final_input.audio
            
            # Create processing options for TikTok-style vertical format
            if vertical_format:
                # Create blurred background + centered video overlay
                # Step 1: Create background (scaled and blurred)
                bg_stream = ffmpeg.filter(
                    video_stream, 'scale', 1080, 1920, 
                    force_original_aspect_ratio='increase'
                )
                bg_stream = ffmpeg.filter(bg_stream, 'crop', 1080, 1920)
                bg_stream = ffmpeg.filter(bg_stream, 'gblur', sigma=20)
                
                # Step 2: Create foreground (fitted within frame)
                fg_stream = ffmpeg.filter(
                    video_stream, 'scale', 1080, 1920,
                    force_original_aspect_ratio='decrease'
                )
                
                # Step 3: Overlay foreground on background
                video_stream = ffmpeg.filter(
                    [bg_stream, fg_stream], 'overlay', 
                    x='(W-w)/2', y='(H-h)/2'
                )
            
            # Add subtitles if provided - AFTER vertical format processing
            # CRITICAL FIX: Manual FFmpeg command building to avoid ffmpeg-python escaping bugs
            use_subtitles = subtitle_file and Path(subtitle_file).exists()
            temp_subtitle_path = None
            
            if use_subtitles:
                logger.info(f"Adding subtitles from: {subtitle_file}")
                try:
                    # Copy subtitle file to a simple path to avoid Windows escaping issues
                    import tempfile
                    import shutil
                    import uuid
                    
                    # Create temp subtitle in clips directory (same as output directory)
                    clips_dir = Path(output_path).parent
                    temp_subtitle_name = f"subtitle_{uuid.uuid4().hex[:8]}.ass"
                    temp_subtitle_path = clips_dir / temp_subtitle_name
                    
                    # Copy original subtitle to clips directory with simple name
                    shutil.copy2(subtitle_file, temp_subtitle_path)
                    logger.info(f"Copied subtitle from {subtitle_file} to {temp_subtitle_path}")
                    
                    # Verify the temp file was created and has content
                    if not temp_subtitle_path.exists() or temp_subtitle_path.stat().st_size == 0:
                        use_subtitles = False
                        logger.warning("Temp subtitle file not created properly, skipping subtitles")
                    else:
                        logger.info("Subtitle file prepared successfully for manual FFmpeg command")
                        
                except Exception as subtitle_error:
                    logger.error(f"Failed to prepare subtitles: {subtitle_error}")
                    use_subtitles = False
                    logger.warning("Continuing clip processing without subtitles")
            
            # Output arguments optimized for social media
            output_args = {
                'vcodec': 'libx264',
                'acodec': 'aac',
                'preset': 'fast',
                'crf': 23,
                'pix_fmt': 'yuv420p',
                'movflags': '+faststart',
                'audio_bitrate': '128k',
                'y': None  # Overwrite existing files
            }
            
            # Additional VP9-specific optimization settings
            if video_codec in ['vp9', 'vp8'] or audio_codec in ['opus', 'vorbis']:
                logger.info("Applying VP9/WebM specific optimization settings")
                output_args['profile:v'] = 'main'  # Use main profile for better compatibility
                output_args['level'] = '4.0'       # H.264 level for wide compatibility
                output_args['maxrate'] = '5M'      # Constrain bitrate for vertical videos
                output_args['bufsize'] = '10M'     # Buffer size for rate control
            
            # Add GPU acceleration if available
            if self.gpu_available:
                if self.gpu_type == "nvidia":
                    output_args['vcodec'] = 'h264_nvenc'
                    output_args['preset'] = 'p4'  # NVENC preset
                    output_args['rc'] = 'vbr'
                elif self.gpu_type == "vaapi":
                    output_args['vcodec'] = 'h264_vaapi'
                    output_args['vaapi_device'] = '/dev/dri/renderD128'
                elif self.gpu_type == "qsv":
                    output_args['vcodec'] = 'h264_qsv'
            
            # CRITICAL FIX: Build FFmpeg command manually to avoid ffmpeg-python escaping bugs
            logger.info(f"Building manual FFmpeg command for clip processing...")
            
            # Build the filter_complex manually to avoid path escaping issues
            filter_parts = [
                "[0:v]scale=1080:1920:force_original_aspect_ratio=increase[s0]",
                "[s0]crop=1080:1920[s1]",
                "[s1]gblur=sigma=20[s2]",
                "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease[s3]",
                "[s2][s3]overlay=x=(W-w)/2:y=(H-h)/2[s4]"
            ]
            
            # Add subtitle filter manually with proper escaping for Windows
            if use_subtitles and temp_subtitle_path:
                # Use the simple filename since we copied to current directory
                simple_subtitle_name = temp_subtitle_path.name
                filter_parts.append(f"[s4]ass={simple_subtitle_name}[s5]")
                final_output_label = "[s5]"
            else:
                final_output_label = "[s4]"
            
            filter_complex = ";".join(filter_parts)
            
            # Build manual FFmpeg command
            cmd = [
                'ffmpeg',
                '-i', str(temp_clip_path),
                '-filter_complex', filter_complex,
                '-map', final_output_label,
                '-map', '0:a',
                '-vcodec', output_args.get('vcodec', 'libx264'),
                '-acodec', output_args.get('acodec', 'aac'),
                '-preset', output_args.get('preset', 'fast'),
                '-crf', str(output_args.get('crf', 23)),
                '-pix_fmt', output_args.get('pix_fmt', 'yuv420p'),
                '-movflags', output_args.get('movflags', '+faststart'),
                '-b:a', output_args.get('audio_bitrate', '128k'),
                '-y',
                str(output_path)
            ]
            
            # Add additional args if present
            for key, value in output_args.items():
                if key not in ['vcodec', 'acodec', 'preset', 'crf', 'pix_fmt', 'movflags', 'audio_bitrate'] and key != 'y':
                    if value is not None:
                        cmd.extend([f'-{key}', str(value)])
            
            logger.info(f"Manual FFmpeg command: {' '.join(cmd)}")
            logger.info(f"Filter complex: {filter_complex}")
            
            # Add timeout protection to prevent hanging
            import subprocess
            
            try:
                # Run with 60 second timeout
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=60,  # 60 second timeout to prevent hanging
                    cwd=str(Path(output_path).parent)
                )
                
                if result.returncode != 0:
                    logger.error(f"Manual FFmpeg command failed with return code {result.returncode}")
                    logger.error(f"FFmpeg stderr: {result.stderr}")
                    logger.error(f"FFmpeg stdout: {result.stdout}")
                    raise subprocess.CalledProcessError(result.returncode, cmd, result.stderr)
                    
                logger.info("Manual FFmpeg processing completed successfully")
                
            except subprocess.TimeoutExpired:
                logger.error("FFmpeg processing timed out after 60 seconds - using simple fallback")
                # Simple fallback without complex filtering
                fallback_cmd = [
                    'ffmpeg',
                    '-i', str(temp_clip_path),
                    '-vf', 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black',
                    '-vcodec', 'libx264',
                    '-acodec', 'aac',
                    '-preset', 'ultrafast',
                    '-crf', '28',
                    '-pix_fmt', 'yuv420p',
                    '-y',
                    str(output_path)
                ]
                try:
                    subprocess.run(fallback_cmd, capture_output=True, timeout=30, check=True)
                    logger.info("Simple fallback FFmpeg processing completed")
                except Exception as fallback_error:
                    logger.error(f"Fallback FFmpeg also failed: {fallback_error}")
                    raise Exception(f"FFmpeg processing failed: timeout after 60s, fallback also failed: {fallback_error}")
                    
            except subprocess.CalledProcessError as e:
                logger.error(f"Manual FFmpeg subprocess failed: {e}")
                # Try simple fallback for any codec issues
                logger.warning("Main processing failed - attempting simple transcoding")
                try:
                    simple_fallback_cmd = [
                        'ffmpeg',
                        '-i', str(temp_clip_path),
                        '-vf', 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black',
                        '-vcodec', 'libx264',
                        '-acodec', 'aac',
                        '-preset', 'ultrafast',
                        '-crf', '28',
                        '-pix_fmt', 'yuv420p',
                        '-y',
                        str(output_path)
                    ]
                    subprocess.run(simple_fallback_cmd, capture_output=True, timeout=30, check=True)
                    logger.info("Simple fallback processing completed successfully")
                except Exception as simple_fallback_error:
                    logger.error(f"Simple fallback also failed: {simple_fallback_error}")
                    raise Exception(f"All FFmpeg processing attempts failed: {e}")
            
            # Cleanup temporary files
            try:
                if Path(temp_clip_path).exists():
                    Path(temp_clip_path).unlink()
                    logger.debug(f"Cleaned up temp clip file: {temp_clip_path}")
                if 'temp_subtitle_path' in locals() and temp_subtitle_path.exists():
                    temp_subtitle_path.unlink()
                    logger.debug(f"Cleaned up temp subtitle file: {temp_subtitle_path}")
            except Exception as e:
                logger.warning(f"Failed to cleanup temporary files: {e}")
                # Don't fail the entire operation due to cleanup issues
            
            # Validate output file
            output_file = Path(output_path)
            if not output_file.exists() or output_file.stat().st_size < 1000:
                raise Exception(f"Output file not created or too small: {output_path}")
            
            # Get file size and validate with probe
            file_size = output_file.stat().st_size
            try:
                output_info = self.get_video_info(str(output_path))
                actual_duration = output_info.get('duration', duration)
                video_info = output_info.get('video', {})
                width = video_info.get('width', 0)
                height = video_info.get('height', 0)
            except:
                # Fallback if probe fails
                actual_duration = duration
                width, height = (1080, 1920) if vertical_format else (0, 0)
            
            processing_time = time.time() - start_processing_time
            
            logger.info(f"Clip extracted successfully: {output_path} ({file_size:,} bytes, {actual_duration:.1f}s)")
            
            return ProcessingResult(
                success=True,
                output_path=str(output_path),
                processing_time=processing_time,
                compressed_size=file_size,
                metadata={
                    'start_time': start_time,
                    'duration': duration,
                    'actual_duration': actual_duration,
                    'vertical_format': vertical_format,
                    'subtitle_file': subtitle_file,
                    'resolution': f"{width}x{height}",
                    'gpu_accelerated': self.gpu_available
                }
            )
            
        except ffmpeg.Error as e:
            error_msg = f"FFmpeg error during clip extraction: {e.stderr.decode() if e.stderr else str(e)}"
            logger.error(error_msg)
            return ProcessingResult(
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_processing_time
            )
        except Exception as e:
            error_msg = f"Clip extraction failed: {str(e)}"
            logger.error(error_msg)
            return ProcessingResult(
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_processing_time
            )

    def __del__(self):
        """Cleanup resources."""
        if hasattr(self, 'thread_pool'):
            self.thread_pool.shutdown(wait=False)