"""
Core Video Processor - Frame extraction, scaling, conversion with GPU acceleration
"""

import os
import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union, Generator
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import logging
from enum import Enum

from backend.core.platform import Platform
from backend.core.gpu import GPUManager
from backend.core.filesystem import SafePath

logger = logging.getLogger(__name__)

class VideoFormat(Enum):
    """Supported video formats"""
    MP4 = "mp4"
    AVI = "avi"
    MOV = "mov"
    MKV = "mkv"
    WEBM = "webm"

class CompressionPreset(Enum):
    """Video compression presets"""
    ULTRAFAST = "ultrafast"
    FAST = "fast"
    MEDIUM = "medium"
    SLOW = "slow"
    VERYSLOW = "veryslow"

@dataclass
class ProcessingOptions:
    """Video processing options"""
    target_resolution: Optional[Tuple[int, int]] = None
    target_fps: Optional[float] = None
    target_format: Optional[VideoFormat] = None
    compression_preset: CompressionPreset = CompressionPreset.MEDIUM
    use_gpu: bool = True
    extract_keyframes_only: bool = False
    frame_skip: int = 1  # Process every Nth frame
    quality: int = 95  # 0-100 for JPEG quality
    bitrate: Optional[str] = None  # e.g., "5M" for 5 Mbps

class VideoProcessor:
    """Core video processing engine with GPU acceleration"""
    
    def __init__(self, working_directory: str = None):
        self.platform = Platform()
        self.gpu_manager = GPUManager()
        self.safe_path = SafePath()
        
        if working_directory:
            self.working_dir = self.safe_path.validate(working_directory)
        else:
            self.working_dir = self.safe_path.get_temp_dir() / "auriel_video_core"
            
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize GPU if available
        self.gpu_available = self.gpu_manager.initialize()
        if self.gpu_available:
            logger.info(f"GPU acceleration available: {self.gpu_manager.get_device_info()}")
        else:
            logger.warning("GPU acceleration not available, using CPU")
            
        # Thread pool for parallel processing
        self.thread_pool = ThreadPoolExecutor(max_workers=4)
        self.process_pool = ProcessPoolExecutor(max_workers=2)
        
    def extract_frames(self, video_path: Union[str, Path], 
                      options: ProcessingOptions = None) -> Generator[np.ndarray, None, None]:
        """Extract frames from video with optimization"""
        if options is None:
            options = ProcessingOptions()
            
        path = self.safe_path.validate(video_path)
        
        # Open video capture
        cap = cv2.VideoCapture(str(path))
        if not cap.isOpened():
            logger.error(f"Failed to open video: {path}")
            return
            
        try:
            # Get video properties
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            logger.info(f"Processing video: {total_frames} frames @ {fps}fps, {width}x{height}")
            
            frame_count = 0
            
            if options.extract_keyframes_only:
                # Extract keyframes using scene detection
                yield from self._extract_keyframes(cap, options)
            else:
                # Extract all frames with optional skipping
                while True:
                    ret, frame = cap.read()
                    if not ret:
                        break
                        
                    # Skip frames if specified
                    if frame_count % options.frame_skip == 0:
                        # Apply GPU processing if available
                        if options.use_gpu and self.gpu_available:
                            frame = self._process_frame_gpu(frame, options)
                        else:
                            frame = self._process_frame_cpu(frame, options)
                            
                        yield frame
                        
                    frame_count += 1
                    
        finally:
            cap.release()
            
    def _extract_keyframes(self, cap: cv2.VideoCapture, 
                          options: ProcessingOptions) -> Generator[np.ndarray, None, None]:
        """Extract keyframes using scene detection"""
        prev_frame = None
        frame_count = 0
        threshold = 30.0  # Scene change threshold
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            if prev_frame is not None:
                # Calculate frame difference
                diff = cv2.absdiff(frame, prev_frame)
                mean_diff = np.mean(diff)
                
                # Detect scene change
                if mean_diff > threshold:
                    # Process and yield keyframe
                    if options.use_gpu and self.gpu_available:
                        frame = self._process_frame_gpu(frame, options)
                    else:
                        frame = self._process_frame_cpu(frame, options)
                        
                    yield frame
                    
            prev_frame = frame.copy()
            frame_count += 1
            
    def _process_frame_gpu(self, frame: np.ndarray, 
                          options: ProcessingOptions) -> np.ndarray:
        """Process frame using GPU acceleration"""
        try:
            # Upload frame to GPU
            gpu_frame = self.gpu_manager.upload_array(frame)
            
            # Apply scaling if needed
            if options.target_resolution:
                gpu_frame = self.gpu_manager.resize_image(
                    gpu_frame, 
                    options.target_resolution[0],
                    options.target_resolution[1]
                )
                
            # Download processed frame
            return self.gpu_manager.download_array(gpu_frame)
            
        except Exception as e:
            logger.warning(f"GPU processing failed, falling back to CPU: {e}")
            return self._process_frame_cpu(frame, options)
            
    def _process_frame_cpu(self, frame: np.ndarray, 
                          options: ProcessingOptions) -> np.ndarray:
        """Process frame using CPU"""
        # Apply scaling if needed
        if options.target_resolution:
            frame = cv2.resize(frame, options.target_resolution, 
                             interpolation=cv2.INTER_LANCZOS4)
                             
        return frame
        
    def scale_video(self, input_path: Union[str, Path], 
                   output_path: Union[str, Path],
                   target_resolution: Tuple[int, int],
                   maintain_aspect_ratio: bool = True) -> bool:
        """Scale video to target resolution"""
        input_path = self.safe_path.validate(input_path)
        output_path = self.safe_path.validate(output_path)
        
        try:
            # Build ffmpeg command
            scale_filter = f"scale={target_resolution[0]}:{target_resolution[1]}"
            if maintain_aspect_ratio:
                scale_filter += ":force_original_aspect_ratio=decrease,pad={target_resolution[0]}:{target_resolution[1]}:(ow-iw)/2:(oh-ih)/2"
                
            cmd = [
                'ffmpeg',
                '-i', str(input_path),
                '-vf', scale_filter,
                '-c:a', 'copy',  # Copy audio without re-encoding
                '-y',
                str(output_path)
            ]
            
            # Add GPU acceleration if available
            if self.gpu_available and self.platform.get_os() != "darwin":
                # Use hardware acceleration (not available on macOS for encoding)
                cmd.insert(1, '-hwaccel')
                cmd.insert(2, 'auto')
                
            import subprocess
            result = subprocess.run(cmd, capture_output=True)
            
            if result.returncode == 0:
                logger.info(f"Video scaled successfully: {output_path}")
                return True
            else:
                logger.error(f"Video scaling failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error scaling video: {e}")
            return False
            
    def convert_format(self, input_path: Union[str, Path], 
                      output_path: Union[str, Path],
                      target_format: VideoFormat,
                      options: ProcessingOptions = None) -> bool:
        """Convert video to different format"""
        if options is None:
            options = ProcessingOptions()
            
        input_path = self.safe_path.validate(input_path)
        output_path = self.safe_path.validate(output_path)
        
        # Ensure output has correct extension
        output_path = output_path.with_suffix(f".{target_format.value}")
        
        try:
            # Build ffmpeg command
            cmd = [
                'ffmpeg',
                '-i', str(input_path),
                '-preset', options.compression_preset.value,
            ]
            
            # Add bitrate if specified
            if options.bitrate:
                cmd.extend(['-b:v', options.bitrate])
                
            # Format-specific options
            if target_format == VideoFormat.MP4:
                cmd.extend(['-c:v', 'libx264', '-c:a', 'aac'])
            elif target_format == VideoFormat.WEBM:
                cmd.extend(['-c:v', 'libvpx-vp9', '-c:a', 'libopus'])
            elif target_format == VideoFormat.AVI:
                cmd.extend(['-c:v', 'mpeg4', '-c:a', 'mp3'])
                
            cmd.extend(['-y', str(output_path)])
            
            import subprocess
            result = subprocess.run(cmd, capture_output=True)
            
            if result.returncode == 0:
                logger.info(f"Video converted successfully: {output_path}")
                return True
            else:
                logger.error(f"Video conversion failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error converting video: {e}")
            return False
            
    def compress_video(self, input_path: Union[str, Path], 
                      output_path: Union[str, Path],
                      target_size_mb: Optional[int] = None,
                      quality_preset: CompressionPreset = CompressionPreset.MEDIUM) -> bool:
        """Compress video with smart encoding"""
        input_path = self.safe_path.validate(input_path)
        output_path = self.safe_path.validate(output_path)
        
        try:
            # Calculate target bitrate if size specified
            if target_size_mb:
                # Get video duration
                import subprocess
                probe_cmd = ['ffprobe', '-v', 'error', '-show_entries', 
                           'format=duration', '-of', 'default=nw=1:nk=1', str(input_path)]
                result = subprocess.run(probe_cmd, capture_output=True, text=True)
                duration = float(result.stdout.strip())
                
                # Calculate bitrate (in kbps) to achieve target size
                target_bitrate = int((target_size_mb * 8 * 1024) / duration)
                bitrate_str = f"{target_bitrate}k"
            else:
                bitrate_str = None
                
            # Build compression command
            cmd = [
                'ffmpeg',
                '-i', str(input_path),
                '-c:v', 'libx264',
                '-preset', quality_preset.value,
                '-crf', '23',  # Constant Rate Factor (lower = better quality)
                '-c:a', 'aac',
                '-b:a', '128k',
            ]
            
            if bitrate_str:
                cmd.extend(['-b:v', bitrate_str])
                
            cmd.extend(['-y', str(output_path)])
            
            # Add two-pass encoding for better compression
            if quality_preset in [CompressionPreset.SLOW, CompressionPreset.VERYSLOW]:
                # First pass
                pass1_cmd = cmd.copy()
                pass1_cmd.extend(['-pass', '1', '-f', 'null', '/dev/null'])
                subprocess.run(pass1_cmd, capture_output=True)
                
                # Second pass
                cmd.extend(['-pass', '2'])
                
            result = subprocess.run(cmd, capture_output=True)
            
            if result.returncode == 0:
                # Check final size
                final_size = output_path.stat().st_size / (1024 * 1024)
                logger.info(f"Video compressed successfully: {final_size:.2f}MB")
                return True
            else:
                logger.error(f"Video compression failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error compressing video: {e}")
            return False
            
    def extract_segment(self, input_path: Union[str, Path], 
                       output_path: Union[str, Path],
                       start_time: float, 
                       duration: float) -> bool:
        """Extract a segment from video"""
        input_path = self.safe_path.validate(input_path)
        output_path = self.safe_path.validate(output_path)
        
        try:
            cmd = [
                'ffmpeg',
                '-ss', str(start_time),
                '-i', str(input_path),
                '-t', str(duration),
                '-c', 'copy',  # Copy without re-encoding for speed
                '-y',
                str(output_path)
            ]
            
            import subprocess
            result = subprocess.run(cmd, capture_output=True)
            
            if result.returncode == 0:
                logger.info(f"Segment extracted successfully: {output_path}")
                return True
            else:
                logger.error(f"Segment extraction failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error extracting segment: {e}")
            return False
            
    def merge_videos(self, video_paths: List[Union[str, Path]], 
                    output_path: Union[str, Path]) -> bool:
        """Merge multiple videos into one"""
        output_path = self.safe_path.validate(output_path)
        
        # Create concat file
        concat_file = self.working_dir / "concat_list.txt"
        
        try:
            # Write file list
            with open(concat_file, 'w') as f:
                for video_path in video_paths:
                    path = self.safe_path.validate(video_path)
                    f.write(f"file '{path}'\n")
                    
            # Merge videos
            cmd = [
                'ffmpeg',
                '-f', 'concat',
                '-safe', '0',
                '-i', str(concat_file),
                '-c', 'copy',
                '-y',
                str(output_path)
            ]
            
            import subprocess
            result = subprocess.run(cmd, capture_output=True)
            
            if result.returncode == 0:
                logger.info(f"Videos merged successfully: {output_path}")
                return True
            else:
                logger.error(f"Video merge failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error merging videos: {e}")
            return False
        finally:
            # Cleanup
            if concat_file.exists():
                concat_file.unlink()
                
    def get_video_info(self, video_path: Union[str, Path]) -> Dict[str, any]:
        """Get detailed video information"""
        path = self.safe_path.validate(video_path)
        
        cap = cv2.VideoCapture(str(path))
        if not cap.isOpened():
            return {}
            
        info = {
            'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            'fps': cap.get(cv2.CAP_PROP_FPS),
            'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fourcc': int(cap.get(cv2.CAP_PROP_FOURCC)),
            'duration': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) / cap.get(cv2.CAP_PROP_FPS)
        }
        
        cap.release()
        return info