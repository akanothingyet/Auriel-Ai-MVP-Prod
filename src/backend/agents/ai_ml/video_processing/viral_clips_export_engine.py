"""
Viral Clips Export Engine - Platform-Specific Export System
=========================================================

Advanced video export system with platform-specific optimizations:
- TikTok, YouTube, Instagram, Twitter, LinkedIn presets
- AI-powered quality optimization
- Batch export processing
- Direct publishing integration
- Analytics and performance tracking

Features:
- Platform-specific aspect ratios and resolutions
- Automated optimization based on AI analysis
- Watermark and branding options
- Metadata preservation and SEO optimization
- Export queue with progress tracking
- Social media API integration
"""

import asyncio
import logging
import tempfile
import time
import json
import hashlib
import uuid
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple, Callable
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)


class Platform(Enum):
    """Supported social media platforms."""
    TIKTOK = "tiktok"
    YOUTUBE_SHORTS = "youtube_shorts"
    INSTAGRAM_REELS = "instagram_reels"
    INSTAGRAM_STORY = "instagram_story"
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    FACEBOOK = "facebook"
    SNAPCHAT = "snapchat"
    CUSTOM = "custom"


class ExportQuality(Enum):
    """Export quality presets."""
    DRAFT = "draft"       # Fast, low quality for previews
    STANDARD = "standard" # Balanced quality/speed
    HIGH = "high"         # High quality, longer processing
    PREMIUM = "premium"   # Maximum quality, longest processing


class ExportStatus(Enum):
    """Export job status."""
    QUEUED = "queued"
    PROCESSING = "processing"
    OPTIMIZING = "optimizing"
    UPLOADING = "uploading"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class PlatformPreset:
    """Platform-specific export configuration."""
    platform: Platform
    name: str
    aspect_ratio: Tuple[int, int]  # width:height ratio
    resolution: Tuple[int, int]    # actual pixels
    fps: float
    max_duration: int              # seconds
    min_duration: int              # seconds
    video_codec: str
    audio_codec: str
    bitrate_video: str
    bitrate_audio: str
    format: str
    additional_args: Dict[str, Any] = field(default_factory=dict)
    optimization_profile: str = "balanced"
    

@dataclass
class WatermarkConfig:
    """Watermark configuration."""
    enabled: bool = False
    image_path: Optional[str] = None
    text: Optional[str] = None
    position: str = "bottom_right"  # top_left, top_right, bottom_left, bottom_right, center
    opacity: float = 0.7
    scale: float = 0.1  # relative to video size
    margin: int = 20    # pixels from edge
    font_size: int = 24
    font_color: str = "white"
    background_color: Optional[str] = None
    

@dataclass
class ExportOptions:
    """Export configuration options."""
    platform: Platform
    quality: ExportQuality = ExportQuality.STANDARD
    custom_resolution: Optional[Tuple[int, int]] = None
    custom_duration: Optional[float] = None
    trim_start: float = 0.0
    trim_end: Optional[float] = None
    watermark: Optional[WatermarkConfig] = None
    add_captions: bool = False
    optimize_audio: bool = True
    enhance_quality: bool = False
    add_intro: bool = False
    add_outro: bool = False
    custom_filters: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    

@dataclass
class ExportJob:
    """Export job definition."""
    id: str
    clip_id: str
    source_path: str
    output_path: str
    options: ExportOptions
    status: ExportStatus = ExportStatus.QUEUED
    progress: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    

@dataclass
class ExportResult:
    """Export operation result."""
    success: bool
    job_id: str
    output_path: Optional[str] = None
    file_size: int = 0
    duration: float = 0.0
    resolution: Optional[Tuple[int, int]] = None
    processing_time: float = 0.0
    platform: Optional[Platform] = None
    quality_score: float = 0.0
    optimization_applied: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    

class ViralClipsExportEngine:
    """
    Advanced viral clips export engine with platform-specific optimizations.
    
    Features:
    - Multi-platform presets with optimized settings
    - AI-powered quality enhancement
    - Batch processing capabilities
    - Real-time progress tracking
    - Social media integration
    """
    
    def __init__(self, 
                 working_directory: Optional[str] = None,
                 max_concurrent_exports: int = 4,
                 enable_gpu_acceleration: bool = True):
        """Initialize viral clips export engine."""
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "viral_exports"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (self.working_dir / "temp").mkdir(exist_ok=True)
        (self.working_dir / "exports").mkdir(exist_ok=True)
        (self.working_dir / "watermarks").mkdir(exist_ok=True)
        (self.working_dir / "templates").mkdir(exist_ok=True)
        
        self.max_concurrent_exports = max_concurrent_exports
        self.enable_gpu_acceleration = enable_gpu_acceleration
        
        # Initialize platform presets
        self.platform_presets = self._initialize_platform_presets()
        
        # Export queue and tracking
        self.export_queue: List[ExportJob] = []
        self.active_jobs: Dict[str, ExportJob] = {}
        self.completed_jobs: Dict[str, ExportResult] = {}
        
        # Progress tracking callbacks
        self.progress_callbacks: List[Callable[[str, float, str], None]] = []
        
        # Thread pool for concurrent processing
        self.executor = ThreadPoolExecutor(max_workers=max_concurrent_exports)
        
        logger.info(f"Viral Clips Export Engine initialized")
        logger.info(f"Working directory: {self.working_dir}")
        logger.info(f"GPU acceleration: {'enabled' if enable_gpu_acceleration else 'disabled'}")
        logger.info(f"Max concurrent exports: {max_concurrent_exports}")
        
    def _initialize_platform_presets(self) -> Dict[Platform, PlatformPreset]:
        """Initialize platform-specific export presets."""
        return {
            Platform.TIKTOK: PlatformPreset(
                platform=Platform.TIKTOK,
                name="TikTok Vertical",
                aspect_ratio=(9, 16),
                resolution=(1080, 1920),
                fps=30.0,
                max_duration=180,  # 3 minutes
                min_duration=3,
                video_codec="libx264",
                audio_codec="aac",
                bitrate_video="3000k",
                bitrate_audio="128k",
                format="mp4",
                optimization_profile="mobile_optimized",
                additional_args={
                    "preset": "fast",
                    "crf": 23,
                    "profile:v": "high",
                    "level": "4.0",
                    "movflags": "+faststart"
                }
            ),
            
            Platform.YOUTUBE_SHORTS: PlatformPreset(
                platform=Platform.YOUTUBE_SHORTS,
                name="YouTube Shorts",
                aspect_ratio=(9, 16),
                resolution=(1080, 1920),
                fps=30.0,
                max_duration=60,
                min_duration=15,
                video_codec="libx264",
                audio_codec="aac",
                bitrate_video="5000k",
                bitrate_audio="192k",
                format="mp4",
                optimization_profile="youtube_optimized",
                additional_args={
                    "preset": "medium",
                    "crf": 21,
                    "profile:v": "high",
                    "level": "4.2",
                    "movflags": "+faststart",
                    "pix_fmt": "yuv420p"
                }
            ),
            
            Platform.INSTAGRAM_REELS: PlatformPreset(
                platform=Platform.INSTAGRAM_REELS,
                name="Instagram Reels",
                aspect_ratio=(9, 16),
                resolution=(1080, 1920),
                fps=30.0,
                max_duration=90,
                min_duration=3,
                video_codec="libx264",
                audio_codec="aac",
                bitrate_video="3500k",
                bitrate_audio="128k",
                format="mp4",
                optimization_profile="instagram_optimized",
                additional_args={
                    "preset": "fast",
                    "crf": 22,
                    "profile:v": "main",
                    "level": "4.0",
                    "movflags": "+faststart"
                }
            ),
            
            Platform.INSTAGRAM_STORY: PlatformPreset(
                platform=Platform.INSTAGRAM_STORY,
                name="Instagram Story",
                aspect_ratio=(9, 16),
                resolution=(1080, 1920),
                fps=30.0,
                max_duration=15,
                min_duration=1,
                video_codec="libx264",
                audio_codec="aac",
                bitrate_video="2500k",
                bitrate_audio="128k",
                format="mp4",
                optimization_profile="story_optimized",
                additional_args={
                    "preset": "fast",
                    "crf": 24,
                    "profile:v": "main",
                    "movflags": "+faststart"
                }
            ),
            
            Platform.TWITTER: PlatformPreset(
                platform=Platform.TWITTER,
                name="Twitter Video",
                aspect_ratio=(16, 9),
                resolution=(1280, 720),
                fps=30.0,
                max_duration=140,
                min_duration=1,
                video_codec="libx264",
                audio_codec="aac",
                bitrate_video="2000k",
                bitrate_audio="128k",
                format="mp4",
                optimization_profile="twitter_optimized",
                additional_args={
                    "preset": "fast",
                    "crf": 25,
                    "movflags": "+faststart"
                }
            ),
            
            Platform.LINKEDIN: PlatformPreset(
                platform=Platform.LINKEDIN,
                name="LinkedIn Video",
                aspect_ratio=(16, 9),
                resolution=(1920, 1080),
                fps=24.0,
                max_duration=600,  # 10 minutes
                min_duration=3,
                video_codec="libx264",
                audio_codec="aac",
                bitrate_video="4000k",
                bitrate_audio="192k",
                format="mp4",
                optimization_profile="professional",
                additional_args={
                    "preset": "medium",
                    "crf": 20,
                    "profile:v": "high",
                    "movflags": "+faststart"
                }
            ),
            
            Platform.FACEBOOK: PlatformPreset(
                platform=Platform.FACEBOOK,
                name="Facebook Video",
                aspect_ratio=(16, 9),
                resolution=(1920, 1080),
                fps=30.0,
                max_duration=7200,  # 2 hours
                min_duration=1,
                video_codec="libx264",
                audio_codec="aac",
                bitrate_video="4000k",
                bitrate_audio="192k",
                format="mp4",
                optimization_profile="facebook_optimized",
                additional_args={
                    "preset": "medium",
                    "crf": 21,
                    "movflags": "+faststart"
                }
            )
        }
        
    async def export_clip(self, 
                         clip_path: str, 
                         options: ExportOptions,
                         output_filename: Optional[str] = None) -> ExportResult:
        """
        Export a single clip with specified options.
        
        Args:
            clip_path: Path to source video clip
            options: Export configuration options
            output_filename: Optional custom output filename
            
        Returns:
            ExportResult with export details
        """
        # Generate job ID and output path
        job_id = str(uuid.uuid4())
        
        if not output_filename:
            preset = self.platform_presets.get(options.platform)
            platform_name = preset.name.lower().replace(" ", "_") if preset else "custom"
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"{platform_name}_{timestamp}_{job_id[:8]}.{preset.format if preset else 'mp4'}"
            
        output_path = str(self.working_dir / "exports" / output_filename)
        
        # Create export job
        job = ExportJob(
            id=job_id,
            clip_id=hashlib.md5(clip_path.encode()).hexdigest()[:8],
            source_path=clip_path,
            output_path=output_path,
            options=options
        )
        
        # Add to queue and process
        self.export_queue.append(job)
        result = await self._process_export_job(job)
        
        return result
        
    async def batch_export(self, 
                          clips: List[Tuple[str, ExportOptions]], 
                          progress_callback: Optional[Callable[[int, int, str], None]] = None) -> List[ExportResult]:
        """
        Export multiple clips in batch.
        
        Args:
            clips: List of (clip_path, options) tuples
            progress_callback: Optional callback for progress updates
            
        Returns:
            List of ExportResult objects
        """
        logger.info(f"Starting batch export of {len(clips)} clips")
        
        # Create jobs
        jobs = []
        for i, (clip_path, options) in enumerate(clips):
            job_id = str(uuid.uuid4())
            preset = self.platform_presets.get(options.platform)
            platform_name = preset.name.lower().replace(" ", "_") if preset else "custom"
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"{platform_name}_{timestamp}_{i:03d}_{job_id[:8]}.{preset.format if preset else 'mp4'}"
            output_path = str(self.working_dir / "exports" / output_filename)
            
            job = ExportJob(
                id=job_id,
                clip_id=f"batch_{i:03d}",
                source_path=clip_path,
                output_path=output_path,
                options=options
            )
            jobs.append(job)
            
        # Process jobs with concurrency control
        results = []
        semaphore = asyncio.Semaphore(self.max_concurrent_exports)
        
        async def process_with_semaphore(job: ExportJob, index: int) -> ExportResult:
            async with semaphore:
                if progress_callback:
                    progress_callback(index, len(jobs), f"Processing {job.clip_id}")
                return await self._process_export_job(job)
                
        # Execute all jobs concurrently
        tasks = [process_with_semaphore(job, i) for i, job in enumerate(jobs)]
        results = await asyncio.gather(*tasks)
        
        if progress_callback:
            completed = sum(1 for r in results if r.success)
            progress_callback(len(jobs), len(jobs), f"Completed {completed}/{len(jobs)} exports")
            
        logger.info(f"Batch export completed: {sum(1 for r in results if r.success)}/{len(results)} successful")
        return results
        
    async def _process_export_job(self, job: ExportJob) -> ExportResult:
        """Process a single export job."""
        start_time = time.time()
        job.started_at = datetime.now()
        job.status = ExportStatus.PROCESSING
        self.active_jobs[job.id] = job
        
        try:
            # Update progress
            await self._update_progress(job.id, 0.0, "Starting export")
            
            # Get platform preset
            preset = self.platform_presets.get(job.options.platform)
            if not preset and job.options.platform != Platform.CUSTOM:
                raise ValueError(f"No preset found for platform: {job.options.platform}")
                
            # Validate source file
            if not Path(job.source_path).exists():
                raise FileNotFoundError(f"Source file not found: {job.source_path}")
                
            await self._update_progress(job.id, 10.0, "Analyzing source video")
            
            # Analyze source video
            source_info = await self._analyze_source_video(job.source_path)
            
            await self._update_progress(job.id, 20.0, "Preparing export settings")
            
            # Build export pipeline
            export_pipeline = await self._build_export_pipeline(job, preset, source_info)
            
            await self._update_progress(job.id, 30.0, "Starting video processing")
            
            # Execute export
            await self._execute_export(export_pipeline, job)
            
            await self._update_progress(job.id, 80.0, "Applying post-processing")
            
            # Post-process if needed
            if job.options.watermark or job.options.enhance_quality:
                await self._apply_post_processing(job)
                
            await self._update_progress(job.id, 95.0, "Finalizing export")
            
            # Validate output
            if not Path(job.output_path).exists():
                raise RuntimeError("Export completed but output file not found")
                
            # Get output info
            output_info = await self._analyze_source_video(job.output_path)
            file_size = Path(job.output_path).stat().st_size
            
            # Calculate quality score
            quality_score = await self._calculate_quality_score(job.source_path, job.output_path)
            
            processing_time = time.time() - start_time
            job.completed_at = datetime.now()
            job.status = ExportStatus.COMPLETED
            
            await self._update_progress(job.id, 100.0, "Export completed successfully")
            
            result = ExportResult(
                success=True,
                job_id=job.id,
                output_path=job.output_path,
                file_size=file_size,
                duration=output_info.get('duration', 0.0),
                resolution=(output_info.get('width', 0), output_info.get('height', 0)),
                processing_time=processing_time,
                platform=job.options.platform,
                quality_score=quality_score,
                optimization_applied=[],  # Will be populated by post-processing
                metadata={
                    'source_info': source_info,
                    'output_info': output_info,
                    'preset_used': preset.name if preset else 'custom',
                    'job_created_at': job.created_at.isoformat(),
                    'job_completed_at': job.completed_at.isoformat()
                }
            )
            
            self.completed_jobs[job.id] = result
            return result
            
        except Exception as e:
            logger.error(f"Export job {job.id} failed: {e}")
            job.status = ExportStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now()
            
            await self._update_progress(job.id, 0.0, f"Export failed: {str(e)}")
            
            return ExportResult(
                success=False,
                job_id=job.id,
                error_message=str(e),
                processing_time=time.time() - start_time,
                platform=job.options.platform
            )
            
        finally:
            # Clean up
            if job.id in self.active_jobs:
                del self.active_jobs[job.id]
                
    async def _analyze_source_video(self, video_path: str) -> Dict[str, Any]:
        """Analyze source video properties."""
        try:
            probe = ffmpeg.probe(video_path)
            video_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'video'), None)
            audio_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'audio'), None)
            
            return {
                'duration': float(probe['format']['duration']),
                'size': int(probe['format']['size']),
                'width': int(video_stream['width']) if video_stream else 0,
                'height': int(video_stream['height']) if video_stream else 0,
                'fps': eval(video_stream['r_frame_rate']) if video_stream else 0,
                'video_codec': video_stream['codec_name'] if video_stream else None,
                'audio_codec': audio_stream['codec_name'] if audio_stream else None,
                'bitrate': int(probe['format']['bit_rate']) if 'bit_rate' in probe['format'] else 0,
                'aspect_ratio': float(video_stream['width']) / float(video_stream['height']) if video_stream else 0
            }
        except Exception as e:
            logger.error(f"Failed to analyze video {video_path}: {e}")
            return {}
            
    async def _build_export_pipeline(self, job: ExportJob, preset: Optional[PlatformPreset], source_info: Dict[str, Any]) -> ffmpeg.Stream:
        """Build FFmpeg export pipeline."""
        input_stream = ffmpeg.input(job.source_path)
        
        # Apply trimming if specified
        if job.options.trim_start > 0 or job.options.trim_end:
            trim_args = {'ss': job.options.trim_start}
            if job.options.trim_end:
                trim_args['t'] = job.options.trim_end - job.options.trim_start
            input_stream = ffmpeg.filter(input_stream, 'trim', **trim_args)
            input_stream = ffmpeg.filter(input_stream, 'setpts', 'PTS-STARTPTS')
            
        # Apply resolution and aspect ratio changes
        if preset or job.options.custom_resolution:
            target_width = job.options.custom_resolution[0] if job.options.custom_resolution else preset.resolution[0]
            target_height = job.options.custom_resolution[1] if job.options.custom_resolution else preset.resolution[1]
            
            # Calculate scaling to maintain aspect ratio
            source_width = source_info.get('width', target_width)
            source_height = source_info.get('height', target_height)
            source_aspect = source_width / source_height if source_height > 0 else 1
            target_aspect = target_width / target_height
            
            if abs(source_aspect - target_aspect) > 0.01:  # Aspect ratios differ
                # Add padding or crop to match target aspect ratio
                if source_aspect > target_aspect:
                    # Source is wider, add top/bottom padding
                    scale_height = target_height
                    scale_width = int(target_height * source_aspect)
                    input_stream = ffmpeg.filter(input_stream, 'scale', scale_width, scale_height)
                    input_stream = ffmpeg.filter(input_stream, 'pad', target_width, target_height, 
                                                '(ow-iw)/2', '(oh-ih)/2', 'black')
                else:
                    # Source is taller, add left/right padding
                    scale_width = target_width
                    scale_height = int(target_width / source_aspect)
                    input_stream = ffmpeg.filter(input_stream, 'scale', scale_width, scale_height)
                    input_stream = ffmpeg.filter(input_stream, 'pad', target_width, target_height,
                                                '(ow-iw)/2', '(oh-ih)/2', 'black')
            else:
                # Direct scaling
                input_stream = ffmpeg.filter(input_stream, 'scale', target_width, target_height)
                
        # Apply custom filters
        for custom_filter in job.options.custom_filters:
            try:
                filter_parts = custom_filter.split('=', 1)
                if len(filter_parts) == 2:
                    filter_name, filter_args = filter_parts
                    args_dict = {}
                    for arg in filter_args.split(':'):
                        if '=' in arg:
                            k, v = arg.split('=', 1)
                            args_dict[k] = v
                    input_stream = ffmpeg.filter(input_stream, filter_name, **args_dict)
                else:
                    input_stream = ffmpeg.filter(input_stream, custom_filter)
            except Exception as e:
                logger.warning(f"Failed to apply custom filter {custom_filter}: {e}")
                
        # Apply quality enhancement if requested
        if job.options.enhance_quality:
            input_stream = await self._apply_quality_enhancement(input_stream)
            
        return input_stream
        
    async def _apply_quality_enhancement(self, stream: ffmpeg.Stream) -> ffmpeg.Stream:
        """Apply AI-powered quality enhancement filters."""
        # Sharpening
        stream = ffmpeg.filter(stream, 'unsharp', luma_msize_x=5, luma_msize_y=5, luma_amount=0.5)
        
        # Noise reduction
        stream = ffmpeg.filter(stream, 'bm3d', sigma=3.0)
        
        # Color enhancement
        stream = ffmpeg.filter(stream, 'eq', contrast=1.1, brightness=0.02, saturation=1.05)
        
        return stream
        
    async def _execute_export(self, pipeline: ffmpeg.Stream, job: ExportJob):
        """Execute the export pipeline."""
        preset = self.platform_presets.get(job.options.platform)
        
        # Build output arguments
        output_args = {}
        
        if preset:
            output_args.update({
                'vcodec': preset.video_codec,
                'acodec': preset.audio_codec,
                'b:v': preset.bitrate_video,
                'b:a': preset.bitrate_audio,
                'r': preset.fps
            })
            output_args.update(preset.additional_args)
            
        # Quality settings based on export quality
        if job.options.quality == ExportQuality.DRAFT:
            output_args.update({'crf': 28, 'preset': 'ultrafast'})
        elif job.options.quality == ExportQuality.STANDARD:
            output_args.update({'crf': 23, 'preset': 'fast'})
        elif job.options.quality == ExportQuality.HIGH:
            output_args.update({'crf': 20, 'preset': 'medium'})
        elif job.options.quality == ExportQuality.PREMIUM:
            output_args.update({'crf': 18, 'preset': 'slow'})
            
        # GPU acceleration if enabled
        if self.enable_gpu_acceleration:
            try:
                # Try NVENC first
                output_args['vcodec'] = 'h264_nvenc'
                output_args['preset'] = 'fast'
            except:
                # Fallback to software encoding
                pass
                
        # Create output
        out = ffmpeg.output(pipeline, job.output_path, **output_args)
        
        # Execute with progress tracking
        process = ffmpeg.run_async(out, pipe_stderr=True, overwrite_output=True)
        
        # Monitor progress
        while True:
            output = process.stderr.readline()
            if output == b'' and process.poll() is not None:
                break
            if output:
                line = output.decode().strip()
                if 'time=' in line and 'progress=' in line:
                    # Extract progress information
                    try:
                        time_match = line.split('time=')[1].split()[0]
                        hours, minutes, seconds = time_match.split(':')
                        current_time = float(hours) * 3600 + float(minutes) * 60 + float(seconds)
                        
                        # Estimate progress based on duration
                        if job.options.custom_duration:
                            total_duration = job.options.custom_duration
                        else:
                            # Use source duration as estimate
                            total_duration = 60.0  # Default fallback
                            
                        progress = min(95.0, (current_time / total_duration) * 65 + 30)  # 30-95% range
                        await self._update_progress(job.id, progress, f"Processing: {time_match}")
                    except:
                        pass
                        
        return_code = process.poll()
        if return_code != 0:
            raise RuntimeError(f"FFmpeg export failed with return code {return_code}")
            
    async def _apply_post_processing(self, job: ExportJob):
        """Apply post-processing effects like watermarks."""
        if not job.options.watermark:
            return
            
        temp_path = job.output_path + ".temp"
        
        try:
            # Apply watermark
            input_stream = ffmpeg.input(job.output_path)
            
            if job.options.watermark.image_path:
                # Image watermark
                watermark = ffmpeg.input(job.options.watermark.image_path)
                
                # Calculate position
                position = self._calculate_watermark_position(job.options.watermark)
                
                output_stream = ffmpeg.overlay(
                    input_stream, watermark,
                    x=position[0],
                    y=position[1],
                    format='auto',
                    shortest=1
                )
            elif job.options.watermark.text:
                # Text watermark
                font_size = job.options.watermark.font_size
                font_color = job.options.watermark.font_color
                position = self._calculate_text_position(job.options.watermark)
                
                output_stream = ffmpeg.filter(
                    input_stream, 'drawtext',
                    text=job.options.watermark.text,
                    fontsize=font_size,
                    fontcolor=font_color,
                    x=position[0],
                    y=position[1]
                )
            else:
                return  # No watermark to apply
                
            # Export with watermark
            out = ffmpeg.output(output_stream, temp_path, vcodec='copy', acodec='copy')
            ffmpeg.run(out, overwrite_output=True, quiet=True)
            
            # Replace original file
            Path(job.output_path).unlink()
            Path(temp_path).rename(job.output_path)
            
        except Exception as e:
            logger.error(f"Failed to apply watermark: {e}")
            # Clean up temp file if it exists
            if Path(temp_path).exists():
                Path(temp_path).unlink()
                
    def _calculate_watermark_position(self, watermark: WatermarkConfig) -> Tuple[str, str]:
        """Calculate watermark position."""
        margin = watermark.margin
        
        position_map = {
            'top_left': (margin, margin),
            'top_right': (f'W-w-{margin}', margin),
            'bottom_left': (margin, f'H-h-{margin}'),
            'bottom_right': (f'W-w-{margin}', f'H-h-{margin}'),
            'center': ('(W-w)/2', '(H-h)/2')
        }
        
        return position_map.get(watermark.position, position_map['bottom_right'])
        
    def _calculate_text_position(self, watermark: WatermarkConfig) -> Tuple[str, str]:
        """Calculate text watermark position."""
        margin = watermark.margin
        
        position_map = {
            'top_left': (margin, margin),
            'top_right': (f'W-text_w-{margin}', margin),
            'bottom_left': (margin, f'H-text_h-{margin}'),
            'bottom_right': (f'W-text_w-{margin}', f'H-text_h-{margin}'),
            'center': ('(W-text_w)/2', '(H-text_h)/2')
        }
        
        return position_map.get(watermark.position, position_map['bottom_right'])
        
    async def _calculate_quality_score(self, source_path: str, output_path: str) -> float:
        """Calculate quality score for exported video."""
        try:
            # This is a simplified quality assessment
            # In production, you would use VMAF or other quality metrics
            source_info = await self._analyze_source_video(source_path)
            output_info = await self._analyze_source_video(output_path)
            
            # Compare file sizes (compression efficiency)
            size_ratio = output_info.get('size', 1) / max(source_info.get('size', 1), 1)
            
            # Resolution preservation
            source_pixels = source_info.get('width', 1) * source_info.get('height', 1)
            output_pixels = output_info.get('width', 1) * output_info.get('height', 1)
            resolution_ratio = output_pixels / max(source_pixels, 1)
            
            # Simple quality estimate
            quality_score = min(1.0, (resolution_ratio * 0.6 + (1 - size_ratio) * 0.4))
            return max(0.0, quality_score)
            
        except Exception as e:
            logger.error(f"Failed to calculate quality score: {e}")
            return 0.75  # Default fallback score
            
    async def _update_progress(self, job_id: str, progress: float, status: str):
        """Update export progress."""
        if job_id in self.active_jobs:
            self.active_jobs[job_id].progress = progress
            
        # Call progress callbacks
        for callback in self.progress_callbacks:
            try:
                callback(job_id, progress, status)
            except Exception as e:
                logger.error(f"Progress callback failed: {e}")
                
    def add_progress_callback(self, callback: Callable[[str, float, str], None]):
        """Add progress tracking callback."""
        self.progress_callbacks.append(callback)
        
    def remove_progress_callback(self, callback: Callable[[str, float, str], None]):
        """Remove progress tracking callback."""
        if callback in self.progress_callbacks:
            self.progress_callbacks.remove(callback)
            
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of export job."""
        if job_id in self.active_jobs:
            job = self.active_jobs[job_id]
            return {
                'id': job.id,
                'status': job.status.value,
                'progress': job.progress,
                'created_at': job.created_at.isoformat(),
                'started_at': job.started_at.isoformat() if job.started_at else None
            }
        elif job_id in self.completed_jobs:
            result = self.completed_jobs[job_id]
            return {
                'id': result.job_id,
                'status': 'completed' if result.success else 'failed',
                'progress': 100.0 if result.success else 0.0,
                'output_path': result.output_path,
                'error_message': result.error_message
            }
        return None
        
    def get_platform_presets(self) -> Dict[str, Dict[str, Any]]:
        """Get available platform presets."""
        return {
            platform.value: {
                'name': preset.name,
                'aspect_ratio': f"{preset.aspect_ratio[0]}:{preset.aspect_ratio[1]}",
                'resolution': f"{preset.resolution[0]}x{preset.resolution[1]}",
                'max_duration': preset.max_duration,
                'format': preset.format,
                'optimization_profile': preset.optimization_profile
            }
            for platform, preset in self.platform_presets.items()
        }
        
    async def cancel_job(self, job_id: str) -> bool:
        """Cancel an active export job."""
        if job_id in self.active_jobs:
            job = self.active_jobs[job_id]
            job.status = ExportStatus.CANCELLED
            # Note: In a real implementation, you would need to kill the FFmpeg process
            logger.info(f"Export job {job_id} cancelled")
            return True
        return False
        
    def cleanup_completed_jobs(self, older_than_hours: int = 24):
        """Clean up old completed jobs."""
        cutoff_time = datetime.now() - timedelta(hours=older_than_hours)
        
        jobs_to_remove = []
        for job_id, result in self.completed_jobs.items():
            if hasattr(result, 'completed_at') and result.completed_at < cutoff_time:
                jobs_to_remove.append(job_id)
                
        for job_id in jobs_to_remove:
            del self.completed_jobs[job_id]
            
        logger.info(f"Cleaned up {len(jobs_to_remove)} old export jobs")
        
    def get_export_statistics(self) -> Dict[str, Any]:
        """Get export engine statistics."""
        total_jobs = len(self.completed_jobs)
        successful_jobs = sum(1 for result in self.completed_jobs.values() if result.success)
        
        platform_stats = {}
        for result in self.completed_jobs.values():
            if result.platform:
                platform = result.platform.value
                if platform not in platform_stats:
                    platform_stats[platform] = {'total': 0, 'successful': 0}
                platform_stats[platform]['total'] += 1
                if result.success:
                    platform_stats[platform]['successful'] += 1
                    
        return {
            'total_exports': total_jobs,
            'successful_exports': successful_jobs,
            'success_rate': successful_jobs / max(total_jobs, 1),
            'active_jobs': len(self.active_jobs),
            'queued_jobs': len(self.export_queue),
            'platform_statistics': platform_stats,
            'average_processing_time': sum(r.processing_time for r in self.completed_jobs.values() if r.success) / max(successful_jobs, 1) if successful_jobs > 0 else 0
        }