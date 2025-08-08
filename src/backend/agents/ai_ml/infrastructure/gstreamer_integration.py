#!/usr/bin/env python3

"""
Auriel AI - GStreamer Integration System
Enterprise Cloud Infrastructure (Checkpoint 8.3)

Professional multimedia processing integration with GStreamer for high-performance
video and audio processing in production environments.
"""

import asyncio
import logging
import json
import threading
import time
import subprocess
import os
import tempfile
import shutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import gi

# GStreamer imports (requires GStreamer development libraries)
try:
    gi.require_version('Gst', '1.0')
    gi.require_version('GstVideo', '1.0')
    gi.require_version('GstAudio', '1.0')
    from gi.repository import Gst, GObject, GstVideo, GstAudio
    GST_AVAILABLE = True
except ImportError:
    GST_AVAILABLE = False
    print("Warning: GStreamer Python bindings not available. Using fallback implementations.")

class MediaType(Enum):
    """Media type enumeration"""
    VIDEO = "video"
    AUDIO = "audio"
    IMAGE = "image"
    SUBTITLE = "subtitle"

class ProcessingQuality(Enum):
    """Processing quality levels"""
    DRAFT = "draft"
    GOOD = "good"
    HIGH = "high"
    ULTRA = "ultra"

class CodecType(Enum):
    """Codec type enumeration"""
    H264 = "h264"
    H265 = "h265"
    VP9 = "vp9"
    AV1 = "av1"
    AAC = "aac"
    MP3 = "mp3"
    OPUS = "opus"
    FLAC = "flac"

@dataclass
class MediaInfo:
    """Media file information"""
    file_path: str
    media_type: MediaType
    duration: float
    width: Optional[int] = None
    height: Optional[int] = None
    fps: Optional[float] = None
    bitrate: Optional[int] = None
    codec: Optional[str] = None
    audio_channels: Optional[int] = None
    sample_rate: Optional[int] = None
    size_bytes: int = 0
    format: Optional[str] = None

@dataclass
class ProcessingProfile:
    """Media processing profile configuration"""
    name: str
    quality: ProcessingQuality
    video_codec: Optional[CodecType] = None
    audio_codec: Optional[CodecType] = None
    width: Optional[int] = None
    height: Optional[int] = None
    fps: Optional[float] = None
    video_bitrate: Optional[int] = None
    audio_bitrate: Optional[int] = None
    preset: str = "medium"
    threads: int = 0  # 0 = auto
    gpu_acceleration: bool = True

@dataclass
class ProcessingTask:
    """Media processing task"""
    task_id: str
    input_path: str
    output_path: str
    profile: ProcessingProfile
    progress_callback: Optional[Callable] = None
    created_at: datetime = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    progress: float = 0.0
    status: str = "pending"
    error_message: Optional[str] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()

class GStreamerIntegration:
    """
    Professional GStreamer integration for Auriel AI multimedia processing.
    
    Features:
    - High-performance video/audio transcoding
    - GPU-accelerated processing
    - Real-time streaming capabilities
    - Professional codec support
    - Batch processing optimization
    - Quality control and validation
    """
    
    def __init__(self, enable_gpu: bool = True, temp_dir: Optional[str] = None):
        self.logger = self._setup_logging()
        
        # Configuration
        self.enable_gpu = enable_gpu
        self.temp_dir = temp_dir or tempfile.gettempdir()
        
        # GStreamer initialization
        self.gst_initialized = False
        if GST_AVAILABLE:
            try:
                Gst.init(None)
                self.gst_initialized = True
                self.logger.info("GStreamer initialized successfully")
            except Exception as e:
                self.logger.error(f"Failed to initialize GStreamer: {e}")
        
        # Processing management
        self.active_tasks: Dict[str, ProcessingTask] = {}
        self.task_pipelines: Dict[str, Any] = {}
        self.completed_tasks: Dict[str, ProcessingTask] = {}
        self.failed_tasks: Dict[str, ProcessingTask] = {}
        
        # Pre-defined processing profiles
        self.processing_profiles = self._create_default_profiles()
        
        # GPU detection
        self.gpu_encoders = self._detect_gpu_encoders()
        
        self.logger.info("GStreamer Integration initialized")

    def _setup_logging(self) -> logging.Logger:
        """Setup comprehensive logging"""
        logger = logging.getLogger(f"auriel.gstreamer.integration")
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    def _create_default_profiles(self) -> Dict[str, ProcessingProfile]:
        """Create default processing profiles"""
        profiles = {}
        
        # Social Media Profiles
        profiles["tiktok"] = ProcessingProfile(
            name="TikTok Optimized",
            quality=ProcessingQuality.GOOD,
            video_codec=CodecType.H264,
            audio_codec=CodecType.AAC,
            width=720,
            height=1280,  # 9:16 aspect ratio
            fps=30.0,
            video_bitrate=3000,
            audio_bitrate=128,
            preset="fast"
        )
        
        profiles["instagram"] = ProcessingProfile(
            name="Instagram Optimized", 
            quality=ProcessingQuality.GOOD,
            video_codec=CodecType.H264,
            audio_codec=CodecType.AAC,
            width=1080,
            height=1080,  # 1:1 aspect ratio
            fps=30.0,
            video_bitrate=5000,
            audio_bitrate=128,
            preset="fast"
        )
        
        profiles["youtube"] = ProcessingProfile(
            name="YouTube Optimized",
            quality=ProcessingQuality.HIGH,
            video_codec=CodecType.H264,
            audio_codec=CodecType.AAC,
            width=1920,
            height=1080,  # 16:9 aspect ratio
            fps=30.0,
            video_bitrate=8000,
            audio_bitrate=192,
            preset="medium"
        )
        
        profiles["youtube_4k"] = ProcessingProfile(
            name="YouTube 4K",
            quality=ProcessingQuality.ULTRA,
            video_codec=CodecType.H264,
            audio_codec=CodecType.AAC,
            width=3840,
            height=2160,
            fps=60.0,
            video_bitrate=35000,
            audio_bitrate=192,
            preset="slower"
        )
        
        # Processing profiles
        profiles["fast_preview"] = ProcessingProfile(
            name="Fast Preview",
            quality=ProcessingQuality.DRAFT,
            video_codec=CodecType.H264,
            audio_codec=CodecType.AAC,
            width=640,
            height=360,
            fps=15.0,
            video_bitrate=1000,
            audio_bitrate=96,
            preset="ultrafast"
        )
        
        profiles["high_quality"] = ProcessingProfile(
            name="High Quality Master",
            quality=ProcessingQuality.ULTRA,
            video_codec=CodecType.H265,
            audio_codec=CodecType.FLAC,
            fps=60.0,
            video_bitrate=50000,
            audio_bitrate=1411,  # CD quality
            preset="veryslow"
        )
        
        return profiles

    def _detect_gpu_encoders(self) -> Dict[str, bool]:
        """Detect available GPU encoders"""
        encoders = {
            "nvenc": False,  # NVIDIA
            "vaapi": False,  # Intel/AMD
            "videotoolbox": False,  # Apple
            "qsv": False     # Intel Quick Sync
        }
        
        if not self.gst_initialized:
            return encoders
        
        try:
            # Check for NVIDIA NVENC
            nvenc_element = Gst.ElementFactory.find("nvh264enc")
            if nvenc_element:
                encoders["nvenc"] = True
                self.logger.info("NVIDIA NVENC encoder detected")
            
            # Check for Intel VAAPI
            vaapi_element = Gst.ElementFactory.find("vaapih264enc")
            if vaapi_element:
                encoders["vaapi"] = True
                self.logger.info("Intel/AMD VAAPI encoder detected")
            
            # Check for Intel Quick Sync
            qsv_element = Gst.ElementFactory.find("mfxh264enc")
            if qsv_element:
                encoders["qsv"] = True
                self.logger.info("Intel Quick Sync encoder detected")
                
        except Exception as e:
            self.logger.warning(f"GPU encoder detection failed: {e}")
        
        return encoders

    async def analyze_media(self, file_path: str) -> Optional[MediaInfo]:
        """Analyze media file properties"""
        if not os.path.exists(file_path):
            self.logger.error(f"Media file not found: {file_path}")
            return None
        
        if self.gst_initialized:
            return await self._analyze_with_gstreamer(file_path)
        else:
            return await self._analyze_with_ffprobe(file_path)

    async def _analyze_with_gstreamer(self, file_path: str) -> Optional[MediaInfo]:
        """Analyze media using GStreamer"""
        try:
            # Create a discoverer
            discoverer = GstPbutils.Discoverer.new(5 * Gst.SECOND)
            uri = Gst.filename_to_uri(file_path)
            
            info = discoverer.discover_uri(uri)
            
            # Extract basic information
            duration = info.get_duration() / Gst.SECOND if info.get_duration() != Gst.CLOCK_TIME_NONE else 0
            
            # Determine media type
            media_type = MediaType.VIDEO  # Default assumption
            width, height, fps = None, None, None
            audio_channels, sample_rate = None, None
            
            # Analyze video streams
            video_streams = info.get_video_streams()
            if video_streams:
                video_info = video_streams[0]
                width = video_info.get_width()
                height = video_info.get_height()
                fps_n, fps_d = video_info.get_framerate_num(), video_info.get_framerate_denom()
                if fps_d > 0:
                    fps = fps_n / fps_d
            
            # Analyze audio streams
            audio_streams = info.get_audio_streams()
            if audio_streams:
                audio_info = audio_streams[0]
                audio_channels = audio_info.get_channels()
                sample_rate = audio_info.get_sample_rate()
                
                if not video_streams:  # Audio-only file
                    media_type = MediaType.AUDIO
            
            # Get file size
            size_bytes = os.path.getsize(file_path)
            
            return MediaInfo(
                file_path=file_path,
                media_type=media_type,
                duration=duration,
                width=width,
                height=height,
                fps=fps,
                audio_channels=audio_channels,
                sample_rate=sample_rate,
                size_bytes=size_bytes
            )
            
        except Exception as e:
            self.logger.error(f"GStreamer media analysis failed: {e}")
            return None

    async def _analyze_with_ffprobe(self, file_path: str) -> Optional[MediaInfo]:
        """Analyze media using ffprobe as fallback"""
        try:
            cmd = [
                "ffprobe",
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                file_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                self.logger.error(f"ffprobe failed: {result.stderr}")
                return None
            
            data = json.loads(result.stdout)
            
            # Extract information
            format_info = data.get("format", {})
            duration = float(format_info.get("duration", 0))
            size_bytes = int(format_info.get("size", 0))
            
            # Analyze streams
            streams = data.get("streams", [])
            video_stream = next((s for s in streams if s["codec_type"] == "video"), None)
            audio_stream = next((s for s in streams if s["codec_type"] == "audio"), None)
            
            media_type = MediaType.VIDEO if video_stream else MediaType.AUDIO
            
            # Video properties
            width = int(video_stream["width"]) if video_stream else None
            height = int(video_stream["height"]) if video_stream else None
            fps = None
            if video_stream and "r_frame_rate" in video_stream:
                fps_str = video_stream["r_frame_rate"]
                if "/" in fps_str:
                    num, den = fps_str.split("/")
                    fps = float(num) / float(den) if float(den) > 0 else None
            
            # Audio properties
            audio_channels = int(audio_stream["channels"]) if audio_stream else None
            sample_rate = int(audio_stream["sample_rate"]) if audio_stream else None
            
            return MediaInfo(
                file_path=file_path,
                media_type=media_type,
                duration=duration,
                width=width,
                height=height,
                fps=fps,
                audio_channels=audio_channels,
                sample_rate=sample_rate,
                size_bytes=size_bytes
            )
            
        except Exception as e:
            self.logger.error(f"ffprobe media analysis failed: {e}")
            return None

    async def process_media(self, input_path: str, output_path: str, 
                          profile_name: str, progress_callback: Optional[Callable] = None) -> str:
        """Process media file with specified profile"""
        
        if profile_name not in self.processing_profiles:
            raise ValueError(f"Unknown processing profile: {profile_name}")
        
        profile = self.processing_profiles[profile_name]
        
        # Create processing task
        task_id = f"task_{int(time.time())}_{len(self.active_tasks)}"
        task = ProcessingTask(
            task_id=task_id,
            input_path=input_path,
            output_path=output_path,
            profile=profile,
            progress_callback=progress_callback
        )
        
        self.active_tasks[task_id] = task
        
        try:
            # Start processing
            task.started_at = datetime.now()
            task.status = "processing"
            
            if self.gst_initialized:
                await self._process_with_gstreamer(task)
            else:
                await self._process_with_ffmpeg(task)
            
            # Mark as completed
            task.completed_at = datetime.now()
            task.status = "completed"
            task.progress = 100.0
            
            self.completed_tasks[task_id] = task
            del self.active_tasks[task_id]
            
            self.logger.info(f"Media processing completed: {task_id}")
            return task_id
            
        except Exception as e:
            # Mark as failed
            task.status = "failed"
            task.error_message = str(e)
            self.failed_tasks[task_id] = task
            
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]
            
            self.logger.error(f"Media processing failed: {task_id} - {e}")
            raise

    async def _process_with_gstreamer(self, task: ProcessingTask):
        """Process media using GStreamer pipeline"""
        profile = task.profile
        
        # Build GStreamer pipeline
        pipeline_desc = self._build_gstreamer_pipeline(task)
        
        self.logger.info(f"GStreamer pipeline: {pipeline_desc}")
        
        # Create pipeline
        pipeline = Gst.parse_launch(pipeline_desc)
        
        # Set up message handling
        bus = pipeline.get_bus()
        bus.add_signal_watch()
        
        # Progress tracking
        def on_message(bus, message):
            if message.type == Gst.MessageType.PROGRESS:
                if task.progress_callback:
                    # Extract progress information
                    structure = message.get_structure()
                    percent = structure.get_int("percent-double")[1] if structure.has_field("percent-double") else 0
                    task.progress = percent
                    task.progress_callback(task.task_id, percent)
            
            elif message.type == Gst.MessageType.ERROR:
                err, debug = message.parse_error()
                raise RuntimeError(f"GStreamer error: {err.message}")
            
            elif message.type == Gst.MessageType.EOS:
                pipeline.set_state(Gst.State.NULL)
        
        bus.connect("message", on_message)
        
        # Start pipeline
        pipeline.set_state(Gst.State.PLAYING)
        
        # Wait for completion
        while True:
            await asyncio.sleep(0.1)
            state = pipeline.get_state(Gst.CLOCK_TIME_NONE)[1]
            if state == Gst.State.NULL:
                break

    def _build_gstreamer_pipeline(self, task: ProcessingTask) -> str:
        """Build GStreamer pipeline string"""
        profile = task.profile
        
        # Input
        pipeline_parts = [f'filesrc location="{task.input_path}"']
        pipeline_parts.append("! decodebin")
        
        # Video processing
        if profile.video_codec:
            video_parts = []
            
            # Video conversion
            video_parts.append("videoconvert")
            
            # Scaling if needed
            if profile.width and profile.height:
                video_parts.append(f"videoscale ! video/x-raw,width={profile.width},height={profile.height}")
            
            # Frame rate if needed
            if profile.fps:
                video_parts.append(f"videorate ! video/x-raw,framerate={int(profile.fps)}/1")
            
            # Encoder selection
            if self.enable_gpu and self.gpu_encoders.get("nvenc") and profile.video_codec == CodecType.H264:
                encoder = "nvh264enc"
                if profile.video_bitrate:
                    encoder += f" bitrate={profile.video_bitrate}"
                if profile.preset:
                    encoder += f" preset={profile.preset}"
            else:
                # Software encoder
                if profile.video_codec == CodecType.H264:
                    encoder = "x264enc"
                    if profile.video_bitrate:
                        encoder += f" bitrate={profile.video_bitrate}"
                    if profile.preset:
                        encoder += f" preset={profile.preset}"
                    encoder += f" threads={profile.threads}"
                elif profile.video_codec == CodecType.H265:
                    encoder = "x265enc"
                    if profile.video_bitrate:
                        encoder += f" bitrate={profile.video_bitrate}"
                else:
                    encoder = "x264enc"  # Default fallback
            
            video_parts.append(encoder)
            
            # Add video branch to pipeline
            pipeline_parts.append("! tee name=t")
            pipeline_parts.append(f"t. ! queue ! {' ! '.join(video_parts)} ! h264parse ! mp4mux name=mux")
        
        # Audio processing
        if profile.audio_codec:
            audio_parts = []
            
            # Audio conversion
            audio_parts.append("audioconvert")
            audio_parts.append("audioresample")
            
            # Audio encoder
            if profile.audio_codec == CodecType.AAC:
                encoder = "avenc_aac"
                if profile.audio_bitrate:
                    encoder += f" bitrate={profile.audio_bitrate * 1000}"  # Convert to bits
            elif profile.audio_codec == CodecType.MP3:
                encoder = "lamemp3enc"
                if profile.audio_bitrate:
                    encoder += f" bitrate={profile.audio_bitrate}"
            else:
                encoder = "avenc_aac"  # Default
            
            audio_parts.append(encoder)
            
            # Add audio branch
            if profile.video_codec:
                pipeline_parts.append(f"t. ! queue ! {' ! '.join(audio_parts)} ! aacparse ! mux.")
            else:
                # Audio-only processing
                pipeline_parts = [f'filesrc location="{task.input_path}"']
                pipeline_parts.append("! decodebin")
                pipeline_parts.append(f"! {' ! '.join(audio_parts)}")
        
        # Output
        pipeline_parts.append(f'! filesink location="{task.output_path}"')
        
        return " ".join(pipeline_parts)

    async def _process_with_ffmpeg(self, task: ProcessingTask):
        """Process media using ffmpeg as fallback"""
        profile = task.profile
        
        cmd = ["ffmpeg", "-y", "-i", task.input_path]
        
        # Video encoding options
        if profile.video_codec:
            if profile.video_codec == CodecType.H264:
                if self.enable_gpu and shutil.which("nvidia-smi"):
                    cmd.extend(["-c:v", "h264_nvenc"])
                else:
                    cmd.extend(["-c:v", "libx264"])
                
                if profile.preset:
                    cmd.extend(["-preset", profile.preset])
                
                if profile.video_bitrate:
                    cmd.extend(["-b:v", f"{profile.video_bitrate}k"])
            
            elif profile.video_codec == CodecType.H265:
                cmd.extend(["-c:v", "libx265"])
                if profile.preset:
                    cmd.extend(["-preset", profile.preset])
                if profile.video_bitrate:
                    cmd.extend(["-b:v", f"{profile.video_bitrate}k"])
            
            # Resolution
            if profile.width and profile.height:
                cmd.extend(["-s", f"{profile.width}x{profile.height}"])
            
            # Frame rate
            if profile.fps:
                cmd.extend(["-r", str(profile.fps)])
            
            # Threading
            if profile.threads > 0:
                cmd.extend(["-threads", str(profile.threads)])
        
        # Audio encoding options
        if profile.audio_codec:
            if profile.audio_codec == CodecType.AAC:
                cmd.extend(["-c:a", "aac"])
            elif profile.audio_codec == CodecType.MP3:
                cmd.extend(["-c:a", "libmp3lame"])
            elif profile.audio_codec == CodecType.FLAC:
                cmd.extend(["-c:a", "flac"])
            
            if profile.audio_bitrate:
                cmd.extend(["-b:a", f"{profile.audio_bitrate}k"])
        
        # Output
        cmd.append(task.output_path)
        
        self.logger.info(f"ffmpeg command: {' '.join(cmd)}")
        
        # Execute with progress tracking
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True
        )
        
        # Simple progress simulation (ffmpeg progress parsing is complex)
        start_time = time.time()
        while process.poll() is None:
            elapsed = time.time() - start_time
            # Rough progress estimate (this could be improved with actual ffmpeg progress parsing)
            estimated_total = 60  # Assume 60 second processing time
            progress = min(95, (elapsed / estimated_total) * 100)
            
            task.progress = progress
            if task.progress_callback:
                task.progress_callback(task.task_id, progress)
            
            await asyncio.sleep(1)
        
        # Check result
        stdout, stderr = process.communicate()
        if process.returncode != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr}")

    def get_processing_status(self) -> Dict[str, Any]:
        """Get comprehensive processing status"""
        return {
            "gstreamer_available": self.gst_initialized,
            "gpu_encoders": self.gpu_encoders,
            "profiles": {name: asdict(profile) for name, profile in self.processing_profiles.items()},
            "tasks": {
                "active": len(self.active_tasks),
                "completed": len(self.completed_tasks),
                "failed": len(self.failed_tasks)
            },
            "active_tasks": {
                task_id: {
                    "status": task.status,
                    "progress": task.progress,
                    "profile": task.profile.name,
                    "started_at": task.started_at.isoformat() if task.started_at else None
                }
                for task_id, task in self.active_tasks.items()
            },
            "timestamp": datetime.now().isoformat()
        }

    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get status of specific processing task"""
        # Check active tasks
        if task_id in self.active_tasks:
            task = self.active_tasks[task_id]
            return {"status": "active", "task": asdict(task)}
        
        # Check completed tasks
        if task_id in self.completed_tasks:
            task = self.completed_tasks[task_id]
            return {"status": "completed", "task": asdict(task)}
        
        # Check failed tasks
        if task_id in self.failed_tasks:
            task = self.failed_tasks[task_id]
            return {"status": "failed", "task": asdict(task)}
        
        return None

    def add_custom_profile(self, name: str, profile: ProcessingProfile):
        """Add custom processing profile"""
        self.processing_profiles[name] = profile
        self.logger.info(f"Added custom processing profile: {name}")

    async def batch_process(self, files: List[Tuple[str, str]], profile_name: str) -> List[str]:
        """Batch process multiple files"""
        tasks = []
        
        for input_path, output_path in files:
            task_id = await self.process_media(input_path, output_path, profile_name)
            tasks.append(task_id)
        
        # Wait for all tasks to complete
        while any(task_id in self.active_tasks for task_id in tasks):
            await asyncio.sleep(1)
        
        return tasks

    async def cleanup_temp_files(self):
        """Clean up temporary files"""
        try:
            temp_pattern = os.path.join(self.temp_dir, "auriel_gst_*")
            for temp_file in glob.glob(temp_pattern):
                if os.path.isfile(temp_file):
                    os.remove(temp_file)
                    self.logger.debug(f"Cleaned up temp file: {temp_file}")
        except Exception as e:
            self.logger.warning(f"Temp cleanup failed: {e}")

# Example usage and testing
async def main():
    """Example usage of GStreamer Integration"""
    integration = GStreamerIntegration(enable_gpu=True)
    
    print("GStreamer Integration Status:")
    status = integration.get_processing_status()
    print(json.dumps(status, indent=2, default=str))
    
    # Example media analysis (if file exists)
    test_file = "/path/to/test/video.mp4"
    if os.path.exists(test_file):
        print(f"\nAnalyzing: {test_file}")
        media_info = await integration.analyze_media(test_file)
        if media_info:
            print(json.dumps(asdict(media_info), indent=2))
        
        # Example processing
        output_file = "/tmp/processed_video.mp4"
        
        def progress_callback(task_id, progress):
            print(f"Task {task_id}: {progress:.1f}% complete")
        
        print(f"\nProcessing to TikTok format...")
        try:
            task_id = await integration.process_media(
                test_file, 
                output_file, 
                "tiktok", 
                progress_callback
            )
            print(f"Processing completed: {task_id}")
        except Exception as e:
            print(f"Processing failed: {e}")
    
    # Cleanup
    await integration.cleanup_temp_files()

if __name__ == "__main__":
    asyncio.run(main())