"""
FFmpeg Integration for Scene Detection
======================================

Integration with FFmpeg for automatic video splitting based on detected scenes.
Provides high-quality video segmentation with optimal encoding settings.

Features:
- Automatic video splitting at scene boundaries
- High-quality encoding with optimal settings
- Support for multiple output formats
- Batch processing capabilities
- Progress tracking and error handling
- Hardware acceleration support
"""

import asyncio
import logging
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
import json
import shlex

from .scene_detection_engine import SceneDetectionResult, SceneBoundary, OptimalCut

logger = logging.getLogger(__name__)


@dataclass
class SplitSegment:
    """Represents a video segment for splitting."""
    start_time: float
    end_time: float
    output_filename: str
    segment_type: str  # 'scene', 'hook', 'cut'
    metadata: Dict[str, Any]


@dataclass
class FFmpegOptions:
    """FFmpeg encoding options."""
    video_codec: str = "libx264"
    audio_codec: str = "aac"
    video_bitrate: str = "2M"
    audio_bitrate: str = "128k"
    output_format: str = "mp4"
    crf: int = 23  # Constant Rate Factor for quality
    preset: str = "medium"  # encoding speed preset
    hardware_acceleration: bool = True
    additional_flags: List[str] = None
    
    def __post_init__(self):
        if self.additional_flags is None:
            self.additional_flags = []


@dataclass
class SplitRequest:
    """Request for video splitting."""
    video_path: str
    scene_result: SceneDetectionResult
    output_directory: str
    split_type: str = "scenes"  # 'scenes', 'hooks', 'cuts'
    naming_pattern: str = "{basename}_segment_{index:03d}"
    ffmpeg_options: FFmpegOptions = None
    preserve_quality: bool = True
    parallel_processing: bool = True


@dataclass
class SplitResult:
    """Result of video splitting operation."""
    success: bool
    segments_created: int
    output_files: List[str]
    failed_segments: Dict[str, str]
    total_processing_time: float
    average_segment_time: float
    metadata: Dict[str, Any]


class FFmpegSplitter:
    """High-performance video splitter using FFmpeg."""
    
    def __init__(self):
        """Initialize FFmpeg splitter."""
        self.ffmpeg_path = self._detect_ffmpeg()
        self.hardware_acceleration = self._detect_hardware_acceleration()
        
        logger.info(f"FFmpeg splitter initialized - Path: {self.ffmpeg_path}")
        if self.hardware_acceleration:
            logger.info(f"Hardware acceleration available: {', '.join(self.hardware_acceleration)}")
    
    def _detect_ffmpeg(self) -> str:
        """Detect FFmpeg installation path."""
        try:
            result = subprocess.run(['ffmpeg', '-version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                return 'ffmpeg'
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # Try common installation paths
        common_paths = [
            '/usr/bin/ffmpeg',
            '/usr/local/bin/ffmpeg',
            '/opt/homebrew/bin/ffmpeg',
            'C:\\Program Files\\ffmpeg\\bin\\ffmpeg.exe',
            'C:\\ffmpeg\\bin\\ffmpeg.exe'
        ]
        
        for path in common_paths:
            if Path(path).exists():
                return path
        
        raise RuntimeError("FFmpeg not found. Please install FFmpeg and ensure it's in your PATH.")
    
    def _detect_hardware_acceleration(self) -> List[str]:
        """Detect available hardware acceleration options."""
        acceleration_options = []
        
        try:
            result = subprocess.run([self.ffmpeg_path, '-hwaccels'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                lines = result.stdout.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and not line.startswith('Hardware') and line != 'none':
                        acceleration_options.append(line)
        except (subprocess.TimeoutExpired, subprocess.SubprocessError):
            logger.warning("Could not detect hardware acceleration options")
        
        return acceleration_options
    
    async def split_video(self, split_request: SplitRequest) -> SplitResult:
        """
        Split video based on scene detection results.
        
        Args:
            split_request: Video splitting request
            
        Returns:
            SplitResult with splitting results
        """
        start_time = time.time()
        
        try:
            logger.info(f"Starting video splitting: {split_request.video_path}")
            logger.info(f"Split type: {split_request.split_type}")
            
            # Validate input
            video_path = Path(split_request.video_path)
            if not video_path.exists():
                raise FileNotFoundError(f"Video file not found: {video_path}")
            
            # Create output directory
            output_dir = Path(split_request.output_directory)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate split segments
            segments = self._generate_segments(split_request)
            logger.info(f"Generated {len(segments)} segments for splitting")
            
            # Set FFmpeg options
            if split_request.ffmpeg_options is None:
                split_request.ffmpeg_options = FFmpegOptions()
            
            # Split video segments
            if split_request.parallel_processing:
                results = await self._split_segments_parallel(segments, split_request)
            else:
                results = await self._split_segments_sequential(segments, split_request)
            
            # Aggregate results
            successful_files = []
            failed_segments = {}
            
            for segment, success, output_file, error in results:
                if success:
                    successful_files.append(output_file)
                else:
                    failed_segments[segment.output_filename] = error
            
            processing_time = time.time() - start_time
            average_time = processing_time / len(segments) if segments else 0
            
            result = SplitResult(
                success=len(failed_segments) == 0,
                segments_created=len(successful_files),
                output_files=successful_files,
                failed_segments=failed_segments,
                total_processing_time=processing_time,
                average_segment_time=average_time,
                metadata={
                    'input_video': str(video_path),
                    'split_type': split_request.split_type,
                    'total_segments': len(segments),
                    'success_rate': len(successful_files) / len(segments) if segments else 0
                }
            )
            
            logger.info(f"Video splitting completed in {processing_time:.2f}s")
            logger.info(f"Success rate: {len(successful_files)}/{len(segments)} segments")
            
            return result
            
        except Exception as e:
            logger.error(f"Video splitting failed: {e}")
            raise
    
    def _generate_segments(self, split_request: SplitRequest) -> List[SplitSegment]:
        """Generate segments based on scene detection results."""
        segments = []
        basename = Path(split_request.video_path).stem
        
        if split_request.split_type == "scenes":
            for i, boundary in enumerate(split_request.scene_result.scene_boundaries):
                output_filename = split_request.naming_pattern.format(
                    basename=basename,
                    index=i,
                    type="scene"
                ) + f".{split_request.ffmpeg_options.output_format}"
                
                segment = SplitSegment(
                    start_time=boundary.start_time,
                    end_time=boundary.end_time,
                    output_filename=output_filename,
                    segment_type="scene",
                    metadata={
                        'scene_confidence': boundary.confidence,
                        'content_score': boundary.content_score,
                        'motion_intensity': boundary.motion_intensity
                    }
                )
                segments.append(segment)
        
        elif split_request.split_type == "hooks":
            for i, hook in enumerate(split_request.scene_result.viral_hooks):
                output_filename = split_request.naming_pattern.format(
                    basename=basename,
                    index=i,
                    type="hook"
                ) + f".{split_request.ffmpeg_options.output_format}"
                
                segment = SplitSegment(
                    start_time=hook.start_time,
                    end_time=hook.end_time,
                    output_filename=output_filename,
                    segment_type="hook",
                    metadata={
                        'hook_type': hook.hook_type,
                        'engagement_score': hook.engagement_score,
                        'viral_potential': hook.shareable_score
                    }
                )
                segments.append(segment)
        
        elif split_request.split_type == "cuts":
            # Create segments between optimal cuts
            cuts = sorted(split_request.scene_result.optimal_cuts, key=lambda x: x.timestamp)
            for i in range(len(cuts) - 1):
                start_cut = cuts[i]
                end_cut = cuts[i + 1]
                
                output_filename = split_request.naming_pattern.format(
                    basename=basename,
                    index=i,
                    type="cut"
                ) + f".{split_request.ffmpeg_options.output_format}"
                
                segment = SplitSegment(
                    start_time=start_cut.timestamp,
                    end_time=end_cut.timestamp,
                    output_filename=output_filename,
                    segment_type="cut",
                    metadata={
                        'cut_quality': start_cut.cut_quality,
                        'viral_potential': start_cut.viral_potential
                    }
                )
                segments.append(segment)
        
        return segments
    
    async def _split_segments_parallel(self, segments: List[SplitSegment], 
                                     split_request: SplitRequest) -> List[tuple]:
        """Split segments in parallel."""
        max_workers = min(len(segments), 4)  # Limit concurrent FFmpeg processes
        semaphore = asyncio.Semaphore(max_workers)
        
        async def split_single_segment(segment: SplitSegment) -> tuple:
            async with semaphore:
                return await self._split_single_segment(segment, split_request)
        
        results = await asyncio.gather(*[split_single_segment(seg) for seg in segments])
        return results
    
    async def _split_segments_sequential(self, segments: List[SplitSegment], 
                                       split_request: SplitRequest) -> List[tuple]:
        """Split segments sequentially."""
        results = []
        for segment in segments:
            result = await self._split_single_segment(segment, split_request)
            results.append(result)
        return results
    
    async def _split_single_segment(self, segment: SplitSegment, 
                                  split_request: SplitRequest) -> tuple:
        """Split a single video segment."""
        try:
            output_path = Path(split_request.output_directory) / segment.output_filename
            
            # Build FFmpeg command
            command = self._build_ffmpeg_command(
                split_request.video_path,
                str(output_path),
                segment.start_time,
                segment.end_time,
                split_request.ffmpeg_options
            )
            
            logger.debug(f"Executing FFmpeg command: {' '.join(command)}")
            
            # Execute FFmpeg
            process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                logger.debug(f"Successfully created segment: {output_path}")
                return (segment, True, str(output_path), None)
            else:
                error_msg = stderr.decode('utf-8') if stderr else "Unknown FFmpeg error"
                logger.error(f"FFmpeg failed for segment {segment.output_filename}: {error_msg}")
                return (segment, False, None, error_msg)
        
        except Exception as e:
            logger.error(f"Error splitting segment {segment.output_filename}: {e}")
            return (segment, False, None, str(e))
    
    def _build_ffmpeg_command(self, input_path: str, output_path: str, 
                            start_time: float, end_time: float, 
                            options: FFmpegOptions) -> List[str]:
        """Build FFmpeg command for segment splitting."""
        command = [self.ffmpeg_path]
        
        # Hardware acceleration
        if options.hardware_acceleration and self.hardware_acceleration:
            # Try to use available hardware acceleration
            if 'nvenc' in self.hardware_acceleration:
                command.extend(['-hwaccel', 'cuda'])
            elif 'videotoolbox' in self.hardware_acceleration:
                command.extend(['-hwaccel', 'videotoolbox'])
            elif 'vaapi' in self.hardware_acceleration:
                command.extend(['-hwaccel', 'vaapi'])
        
        # Input file
        command.extend(['-i', input_path])
        
        # Time range
        command.extend(['-ss', str(start_time)])
        command.extend(['-t', str(end_time - start_time)])
        
        # Video codec and quality
        command.extend(['-c:v', options.video_codec])
        if options.video_codec == 'libx264':
            command.extend(['-crf', str(options.crf)])
            command.extend(['-preset', options.preset])
        command.extend(['-b:v', options.video_bitrate])
        
        # Audio codec
        command.extend(['-c:a', options.audio_codec])
        command.extend(['-b:a', options.audio_bitrate])
        
        # Additional flags
        command.extend(options.additional_flags)
        
        # Output file
        command.extend(['-y', output_path])  # -y to overwrite existing files
        
        return command
    
    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """Get video information using FFprobe."""
        try:
            command = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', video_path
            ]
            
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                return json.loads(result.stdout)
            else:
                logger.error(f"FFprobe failed: {result.stderr}")
                return {}
        
        except Exception as e:
            logger.error(f"Error getting video info: {e}")
            return {}


# Convenience functions

async def split_video_by_scenes(video_path: str, scene_result: SceneDetectionResult,
                               output_directory: str, **kwargs) -> SplitResult:
    """
    Convenience function to split video by detected scenes.
    
    Args:
        video_path: Path to input video
        scene_result: Scene detection results
        output_directory: Directory for output segments
        **kwargs: Additional options for splitting
        
    Returns:
        SplitResult with splitting results
    """
    splitter = FFmpegSplitter()
    
    request = SplitRequest(
        video_path=video_path,
        scene_result=scene_result,
        output_directory=output_directory,
        split_type="scenes",
        **kwargs
    )
    
    return await splitter.split_video(request)


async def split_video_by_hooks(video_path: str, scene_result: SceneDetectionResult,
                              output_directory: str, **kwargs) -> SplitResult:
    """
    Convenience function to split video by viral hooks.
    
    Args:
        video_path: Path to input video
        scene_result: Scene detection results  
        output_directory: Directory for output segments
        **kwargs: Additional options for splitting
        
    Returns:
        SplitResult with splitting results
    """
    splitter = FFmpegSplitter()
    
    request = SplitRequest(
        video_path=video_path,
        scene_result=scene_result,
        output_directory=output_directory,
        split_type="hooks",
        **kwargs
    )
    
    return await splitter.split_video(request)


async def create_highlight_reel(video_path: str, scene_result: SceneDetectionResult,
                               output_path: str, max_duration: float = 60.0) -> str:
    """
    Create a highlight reel from the best viral hooks.
    
    Args:
        video_path: Path to input video
        scene_result: Scene detection results
        output_path: Path for output highlight reel
        max_duration: Maximum duration for highlight reel
        
    Returns:
        Path to created highlight reel
    """
    # Select best hooks based on engagement score
    best_hooks = sorted(scene_result.viral_hooks, 
                       key=lambda h: h.engagement_score, reverse=True)
    
    # Select hooks that fit within max_duration
    selected_hooks = []
    total_duration = 0.0
    
    for hook in best_hooks:
        if total_duration + hook.duration <= max_duration:
            selected_hooks.append(hook)
            total_duration += hook.duration
    
    if not selected_hooks:
        raise ValueError("No suitable hooks found for highlight reel")
    
    # Create temporary file list for concatenation
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        temp_list_file = f.name
        
        for i, hook in enumerate(selected_hooks):
            temp_segment = f"temp_segment_{i}.mp4"
            f.write(f"file '{temp_segment}'\n")
    
    try:
        splitter = FFmpegSplitter()
        
        # First, extract all hook segments
        temp_files = []
        for i, hook in enumerate(selected_hooks):
            temp_file = f"temp_segment_{i}.mp4"
            
            command = [
                splitter.ffmpeg_path, '-i', video_path,
                '-ss', str(hook.start_time),
                '-t', str(hook.duration),
                '-c', 'copy', '-y', temp_file
            ]
            
            process = await asyncio.create_subprocess_exec(*command)
            await process.wait()
            temp_files.append(temp_file)
        
        # Concatenate segments
        concat_command = [
            splitter.ffmpeg_path, '-f', 'concat', '-safe', '0',
            '-i', temp_list_file, '-c', 'copy', '-y', output_path
        ]
        
        process = await asyncio.create_subprocess_exec(*concat_command)
        await process.wait()
        
        # Cleanup temp files
        for temp_file in temp_files:
            Path(temp_file).unlink(missing_ok=True)
        Path(temp_list_file).unlink(missing_ok=True)
        
        logger.info(f"Highlight reel created: {output_path}")
        return output_path
    
    except Exception as e:
        # Cleanup on error
        for temp_file in temp_files:
            Path(temp_file).unlink(missing_ok=True)
        Path(temp_list_file).unlink(missing_ok=True)
        raise e