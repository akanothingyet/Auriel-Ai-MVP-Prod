"""
Video Input Handler - Multi-format support with validation
"""

import os
import json
import hashlib
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import logging

from backend.core.filesystem import SafePath
from backend.core.platform import Platform
from backend.video_processing.security.secure_subprocess import SecureSubprocess

logger = logging.getLogger(__name__)

@dataclass
class VideoMetadata:
    """Video metadata container"""
    file_path: str
    file_size: int
    duration: float
    resolution: tuple
    fps: float
    codec: str
    bitrate: int
    audio_tracks: int
    creation_date: datetime
    format: str
    has_audio: bool
    thumbnail_path: Optional[str] = None
    checksum: Optional[str] = None

class VideoInputHandler:
    """Handles video input, validation, and metadata extraction"""
    
    SUPPORTED_FORMATS = {
        '.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', 
        '.webm', '.m4v', '.mpg', '.mpeg', '.3gp', '.f4v'
    }
    
    MAX_FILE_SIZE = 50 * 1024 * 1024 * 1024  # 50GB
    
    def __init__(self, working_directory: str = None):
        self.platform = Platform()
        self.safe_path = SafePath()
        self.secure_subprocess = SecureSubprocess()
        
        if working_directory:
            self.working_dir = self.safe_path.validate(working_directory)
        else:
            self.working_dir = self.safe_path.get_temp_dir() / "auriel_video_processing"
            
        self.working_dir.mkdir(parents=True, exist_ok=True)
        self.queue = asyncio.Queue()
        self.processing_pool = ThreadPoolExecutor(max_workers=4)
        
    def is_supported_format(self, file_path: Union[str, Path]) -> bool:
        """Check if file format is supported"""
        path = Path(file_path)
        return path.suffix.lower() in self.SUPPORTED_FORMATS
        
    def validate_video(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """Validate video file"""
        path = self.safe_path.validate(file_path)
        
        validation_result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Check file exists
        if not path.exists():
            validation_result['valid'] = False
            validation_result['errors'].append("File does not exist")
            return validation_result
            
        # Check format
        if not self.is_supported_format(path):
            validation_result['valid'] = False
            validation_result['errors'].append(f"Unsupported format: {path.suffix}")
            
        # Check file size
        file_size = path.stat().st_size
        if file_size > self.MAX_FILE_SIZE:
            validation_result['valid'] = False
            validation_result['errors'].append(f"File too large: {file_size / (1024**3):.2f}GB")
        elif file_size == 0:
            validation_result['valid'] = False
            validation_result['errors'].append("File is empty")
            
        # Check read permissions
        if not os.access(path, os.R_OK):
            validation_result['valid'] = False
            validation_result['errors'].append("File is not readable")
            
        # Add warnings for large files
        if file_size > 10 * 1024 * 1024 * 1024:  # 10GB
            validation_result['warnings'].append("Large file may take extended processing time")
            
        return validation_result
    
    def _parse_frame_rate(self, fps_str: str) -> float:
        """Safely parse frame rate string (e.g., '30/1' or '30000/1001')"""
        try:
            if '/' in fps_str:
                numerator, denominator = fps_str.split('/')
                numerator = float(numerator)
                denominator = float(denominator)
                if denominator == 0:
                    return 0.0
                return numerator / denominator
            else:
                return float(fps_str)
        except (ValueError, ZeroDivisionError):
            logger.warning(f"Could not parse frame rate: {fps_str}")
            return 0.0
        
    def extract_metadata(self, file_path: Union[str, Path]) -> Optional[VideoMetadata]:
        """Extract metadata from video file using ffprobe"""
        path = self.safe_path.validate(file_path)
        
        try:
            # Use ffprobe to get video information
            probe_cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                str(path)
            ]
            
            result = self.secure_subprocess.run_command(
                probe_cmd,
                timeout=30,
                capture_output=True
            )
            
            if result.returncode != 0:
                logger.error(f"ffprobe failed for {path}: {result.stderr}")
                return None
                
            data = json.loads(result.stdout)
            
            # Extract video stream info
            video_stream = next((s for s in data.get('streams', []) 
                               if s.get('codec_type') == 'video'), None)
            
            if not video_stream:
                logger.error(f"No video stream found in {path}")
                return None
                
            # Extract audio stream info
            audio_streams = [s for s in data.get('streams', []) 
                           if s.get('codec_type') == 'audio']
            
            # Parse format info
            format_info = data.get('format', {})
            
            # Calculate file hash for integrity
            file_hash = self._calculate_file_hash(path)
            
            metadata = VideoMetadata(
                file_path=str(path),
                file_size=int(format_info.get('size', 0)),
                duration=float(format_info.get('duration', 0)),
                resolution=(
                    int(video_stream.get('width', 0)),
                    int(video_stream.get('height', 0))
                ),
                fps=self._parse_frame_rate(video_stream.get('r_frame_rate', '0/1')),
                codec=video_stream.get('codec_name', 'unknown'),
                bitrate=int(format_info.get('bit_rate', 0)),
                audio_tracks=len(audio_streams),
                creation_date=datetime.fromtimestamp(path.stat().st_mtime),
                format=format_info.get('format_name', 'unknown'),
                has_audio=len(audio_streams) > 0,
                checksum=file_hash
            )
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting metadata from {path}: {e}")
            return None
            
    def generate_thumbnail(self, file_path: Union[str, Path], 
                         timestamp: float = None) -> Optional[str]:
        """Generate thumbnail from video"""
        path = self.safe_path.validate(file_path)
        
        # Use middle of video if no timestamp specified
        if timestamp is None:
            metadata = self.extract_metadata(path)
            if metadata:
                timestamp = metadata.duration / 2
            else:
                timestamp = 1.0
                
        # Generate thumbnail path
        thumbnail_path = self.working_dir / f"{path.stem}_thumb.jpg"
        
        try:
            # Use ffmpeg to extract frame
            thumb_cmd = [
                'ffmpeg',
                '-ss', str(timestamp),
                '-i', str(path),
                '-vframes', '1',
                '-vf', 'scale=320:-1',
                '-y',
                str(thumbnail_path)
            ]
            
            result = self.secure_subprocess.run_command(
                thumb_cmd,
                timeout=30,
                capture_output=True
            )
            
            if result.returncode == 0 and thumbnail_path.exists():
                return str(thumbnail_path)
            else:
                logger.error(f"Thumbnail generation failed: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"Error generating thumbnail: {e}")
            return None
            
    def sanitize_video(self, file_path: Union[str, Path]) -> Optional[str]:
        """Sanitize video file (remove potentially harmful metadata)"""
        path = self.safe_path.validate(file_path)
        
        # Create sanitized output path
        sanitized_path = self.working_dir / f"{path.stem}_sanitized{path.suffix}"
        
        try:
            # Use ffmpeg to copy video/audio streams without metadata
            sanitize_cmd = [
                'ffmpeg',
                '-i', str(path),
                '-map_metadata', '-1',
                '-c', 'copy',
                '-y',
                str(sanitized_path)
            ]
            
            result = self.secure_subprocess.run_command(
                sanitize_cmd,
                timeout=120,  # Longer timeout for video processing
                capture_output=True
            )
            
            if result.returncode == 0:
                return str(sanitized_path)
            else:
                logger.error(f"Video sanitization failed: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"Error sanitizing video: {e}")
            return None
            
    async def add_to_queue(self, file_path: Union[str, Path], 
                          priority: int = 5) -> bool:
        """Add video to processing queue"""
        path = self.safe_path.validate(file_path)
        
        # Validate before adding to queue
        validation = self.validate_video(path)
        if not validation['valid']:
            logger.error(f"Invalid video: {validation['errors']}")
            return False
            
        # Extract metadata
        metadata = self.extract_metadata(path)
        if not metadata:
            logger.error(f"Could not extract metadata from {path}")
            return False
            
        # Generate thumbnail
        metadata.thumbnail_path = self.generate_thumbnail(path)
        
        # Add to queue with metadata
        await self.queue.put({
            'priority': priority,
            'path': str(path),
            'metadata': metadata,
            'added_at': datetime.now()
        })
        
        logger.info(f"Added {path.name} to processing queue")
        return True
        
    async def get_next_video(self) -> Optional[Dict[str, Any]]:
        """Get next video from queue"""
        if self.queue.empty():
            return None
            
        return await self.queue.get()
        
    def _calculate_file_hash(self, file_path: Path, 
                           chunk_size: int = 8192) -> str:
        """Calculate SHA-256 hash of file"""
        sha256_hash = hashlib.sha256()
        
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(chunk_size), b""):
                sha256_hash.update(chunk)
                
        return sha256_hash.hexdigest()
        
    def batch_process_directory(self, directory: Union[str, Path], 
                              recursive: bool = True) -> List[VideoMetadata]:
        """Process all videos in a directory"""
        dir_path = self.safe_path.validate(directory)
        
        if not dir_path.is_dir():
            logger.error(f"{directory} is not a directory")
            return []
            
        # Find all video files
        pattern = "**/*" if recursive else "*"
        video_files = []
        
        for ext in self.SUPPORTED_FORMATS:
            video_files.extend(dir_path.glob(f"{pattern}{ext}"))
            video_files.extend(dir_path.glob(f"{pattern}{ext.upper()}"))
            
        # Process each video
        metadata_list = []
        for video_file in video_files:
            validation = self.validate_video(video_file)
            if validation['valid']:
                metadata = self.extract_metadata(video_file)
                if metadata:
                    metadata_list.append(metadata)
                    
        return metadata_list
        
    def cleanup_working_directory(self, older_than_hours: int = 24):
        """Clean up old files from working directory"""
        import time
        cutoff_time = time.time() - (older_than_hours * 3600)
        
        for file_path in self.working_dir.iterdir():
            if file_path.stat().st_mtime < cutoff_time:
                try:
                    if file_path.is_file():
                        file_path.unlink()
                    elif file_path.is_dir():
                        import shutil
                        shutil.rmtree(file_path)
                except Exception as e:
                    logger.error(f"Error deleting {file_path}: {e}")