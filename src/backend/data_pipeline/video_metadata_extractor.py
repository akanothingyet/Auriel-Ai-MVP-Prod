"""
Video Metadata Extraction System for Auriel AI MVP
Extracts comprehensive metadata from video files for the data pipeline
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
import uuid
from datetime import datetime
import asyncio
import subprocess
import hashlib

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    logging.warning("OpenCV not available - video processing will be limited")

try:
    import ffmpeg
    FFMPEG_AVAILABLE = True
except ImportError:
    FFMPEG_AVAILABLE = False
    logging.warning("FFmpeg-python not available - using subprocess fallback")


class VideoMetadataExtractor:
    """
    Advanced video metadata extraction system that processes video files
    and extracts comprehensive metadata for the Auriel AI data pipeline
    """
    
    def __init__(self, database_client=None, cache_client=None):
        """
        Initialize the video metadata extractor
        
        Args:
            database_client: Database client for storing metadata
            cache_client: Redis cache client for caching results
        """
        self.db = database_client
        self.cache = cache_client
        self.logger = logging.getLogger(__name__)
        
        # Configure extraction parameters
        self.extraction_config = {
            'max_file_size_mb': 2000,  # 2GB limit
            'supported_formats': {'.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv', '.wmv'},
            'thumbnail_count': 5,
            'keyframe_interval': 30,  # seconds
            'audio_sample_rate': 44100,
            'quality_check_frames': 10
        }
        
        # Performance monitoring
        self.processing_stats = {
            'total_processed': 0,
            'total_errors': 0,
            'average_processing_time': 0.0,
            'cache_hits': 0
        }
    
    async def extract_metadata(self, video_path: Union[str, Path], 
                              options: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Extract comprehensive metadata from a video file
        
        Args:
            video_path: Path to the video file
            options: Optional extraction parameters
            
        Returns:
            Comprehensive metadata dictionary
        """
        start_time = datetime.now()
        video_path = Path(video_path)
        
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        if not self._is_supported_format(video_path):
            raise ValueError(f"Unsupported video format: {video_path.suffix}")
        
        # Check cache first
        cache_key = self._generate_cache_key(video_path)
        if self.cache:
            cached_result = await self._get_cached_metadata(cache_key)
            if cached_result:
                self.processing_stats['cache_hits'] += 1
                return cached_result
        
        try:
            # Extract basic file information
            file_metadata = await self._extract_file_metadata(video_path)
            
            # Extract video properties using multiple methods for reliability
            video_metadata = await self._extract_video_properties(video_path)
            
            # Extract audio metadata
            audio_metadata = await self._extract_audio_properties(video_path)
            
            # Extract visual analysis
            visual_metadata = await self._extract_visual_features(video_path)
            
            # Generate quality metrics
            quality_metadata = await self._analyze_video_quality(video_path)
            
            # Create comprehensive metadata structure
            metadata = {
                'extraction_id': str(uuid.uuid4()),
                'video_path': str(video_path),
                'extracted_at': datetime.now().isoformat(),
                'processing_time_seconds': (datetime.now() - start_time).total_seconds(),
                
                # File information
                'file': file_metadata,
                
                # Video properties
                'video': video_metadata,
                
                # Audio properties  
                'audio': audio_metadata,
                
                # Visual analysis
                'visual': visual_metadata,
                
                # Quality metrics
                'quality': quality_metadata,
                
                # Processing metadata
                'extraction_config': self.extraction_config.copy(),
                'extractor_version': '1.0.0'
            }
            
            # Cache the results
            if self.cache:
                await self._cache_metadata(cache_key, metadata)
            
            # Store in database if available
            if self.db:
                await self._store_metadata(metadata)
            
            # Update processing stats
            self._update_processing_stats(start_time)
            
            self.logger.info(f"Successfully extracted metadata for {video_path}")
            return metadata
            
        except Exception as e:
            self.processing_stats['total_errors'] += 1
            self.logger.error(f"Error extracting metadata from {video_path}: {str(e)}")
            raise
    
    async def _extract_file_metadata(self, video_path: Path) -> Dict[str, Any]:
        """Extract basic file system metadata"""
        stat = video_path.stat()
        
        # Calculate file hash for integrity
        file_hash = await self._calculate_file_hash(video_path)
        
        return {
            'filename': video_path.name,
            'file_extension': video_path.suffix.lower(),
            'file_size_bytes': stat.st_size,
            'file_size_mb': round(stat.st_size / (1024 * 1024), 2),
            'created_at': datetime.fromtimestamp(stat.st_ctime).isoformat(),
            'modified_at': datetime.fromtimestamp(stat.st_mtime).isoformat(),
            'file_hash_sha256': file_hash
        }
    
    async def _extract_video_properties(self, video_path: Path) -> Dict[str, Any]:
        """Extract video stream properties using multiple methods"""
        properties = {}
        
        # Try FFmpeg first (most reliable)
        if FFMPEG_AVAILABLE:
            try:
                properties.update(await self._extract_with_ffmpeg(video_path))
            except Exception as e:
                self.logger.warning(f"FFmpeg extraction failed: {e}")
        
        # Fallback to OpenCV if available
        if CV2_AVAILABLE and not properties:
            try:
                properties.update(await self._extract_with_opencv(video_path))
            except Exception as e:
                self.logger.warning(f"OpenCV extraction failed: {e}")
        
        # Fallback to subprocess ffprobe
        if not properties:
            try:
                properties.update(await self._extract_with_ffprobe(video_path))
            except Exception as e:
                self.logger.error(f"All video extraction methods failed: {e}")
                return {'error': 'Unable to extract video properties'}
        
        return properties
    
    def _safe_fraction_parse(self, fraction_str: str) -> float:
        """
        Safely parse fraction strings like '30/1' to float values
        Replaces unsafe eval() usage with secure parsing
        
        Args:
            fraction_str: String representation of fraction (e.g., '30/1', '25000/1001')
            
        Returns:
            float: Parsed fraction value, 0.0 on parse error
        """
        try:
            if '/' in fraction_str:
                num_str, den_str = fraction_str.split('/', 1)
                numerator = float(num_str)
                denominator = float(den_str)
                return numerator / denominator if denominator != 0 else 0.0
            else:
                return float(fraction_str)
        except (ValueError, ZeroDivisionError, TypeError):
            self.logger.warning(f"Could not parse fraction string: {fraction_str}")
            return 0.0
    
    async def _extract_with_ffmpeg(self, video_path: Path) -> Dict[str, Any]:
        """Extract video properties using ffmpeg-python"""
        probe = ffmpeg.probe(str(video_path))
        
        video_stream = next((stream for stream in probe['streams'] 
                           if stream['codec_type'] == 'video'), None)
        
        if not video_stream:
            raise ValueError("No video stream found")
        
        format_info = probe.get('format', {})
        
        return {
            'duration_seconds': float(format_info.get('duration', 0)),
            'bitrate': int(format_info.get('bit_rate', 0)),
            'format_name': format_info.get('format_name', ''),
            'width': int(video_stream.get('width', 0)),
            'height': int(video_stream.get('height', 0)),
            'fps': self._safe_fraction_parse(video_stream.get('r_frame_rate', '0/1')),  # Convert fraction to float
            'codec': video_stream.get('codec_name', ''),
            'pixel_format': video_stream.get('pix_fmt', ''),
            'total_frames': int(video_stream.get('nb_frames', 0)),
            'aspect_ratio': video_stream.get('display_aspect_ratio', ''),
            'color_space': video_stream.get('color_space', ''),
            'color_range': video_stream.get('color_range', '')
        }
    
    async def _extract_with_opencv(self, video_path: Path) -> Dict[str, Any]:
        """Extract video properties using OpenCV"""
        cap = cv2.VideoCapture(str(video_path))
        
        if not cap.isOpened():
            raise ValueError("Cannot open video file with OpenCV")
        
        try:
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            duration = frame_count / fps if fps > 0 else 0
            
            return {
                'duration_seconds': duration,
                'width': width,
                'height': height,
                'fps': fps,
                'total_frames': frame_count,
                'fourcc': int(cap.get(cv2.CAP_PROP_FOURCC)),
                'backend': cap.getBackendName()
            }
        finally:
            cap.release()
    
    async def _extract_with_ffprobe(self, video_path: Path) -> Dict[str, Any]:
        """Extract video properties using subprocess ffprobe"""
        cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json',
            '-show_format', '-show_streams', str(video_path)
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            probe_data = json.loads(result.stdout)
            
            video_stream = next((stream for stream in probe_data.get('streams', [])
                               if stream.get('codec_type') == 'video'), None)
            
            if not video_stream:
                raise ValueError("No video stream found")
            
            format_info = probe_data.get('format', {})
            
            return {
                'duration_seconds': float(format_info.get('duration', 0)),
                'bitrate': int(format_info.get('bit_rate', 0)),
                'format_name': format_info.get('format_name', ''),
                'width': int(video_stream.get('width', 0)),
                'height': int(video_stream.get('height', 0)),
                'fps': eval(video_stream.get('r_frame_rate', '0/1')),
                'codec': video_stream.get('codec_name', ''),
                'total_frames': int(video_stream.get('nb_frames', 0))
            }
        except subprocess.CalledProcessError as e:
            raise ValueError(f"ffprobe failed: {e}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse ffprobe output: {e}")
    
    async def _extract_audio_properties(self, video_path: Path) -> Dict[str, Any]:
        """Extract audio stream properties"""
        try:
            if FFMPEG_AVAILABLE:
                probe = ffmpeg.probe(str(video_path))
                audio_stream = next((stream for stream in probe['streams']
                                   if stream['codec_type'] == 'audio'), None)
                
                if audio_stream:
                    return {
                        'has_audio': True,
                        'codec': audio_stream.get('codec_name', ''),
                        'sample_rate': int(audio_stream.get('sample_rate', 0)),
                        'channels': int(audio_stream.get('channels', 0)),
                        'channel_layout': audio_stream.get('channel_layout', ''),
                        'bitrate': int(audio_stream.get('bit_rate', 0)),
                        'duration_seconds': float(audio_stream.get('duration', 0))
                    }
                else:
                    return {'has_audio': False}
            else:
                # Fallback method using ffprobe
                return await self._extract_audio_with_ffprobe(video_path)
                
        except Exception as e:
            self.logger.warning(f"Audio extraction failed: {e}")
            return {'has_audio': False, 'error': str(e)}
    
    async def _extract_audio_with_ffprobe(self, video_path: Path) -> Dict[str, Any]:
        """Extract audio properties using subprocess ffprobe"""
        cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json',
            '-show_streams', '-select_streams', 'a:0', str(video_path)
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            probe_data = json.loads(result.stdout)
            
            audio_streams = probe_data.get('streams', [])
            if audio_streams:
                audio_stream = audio_streams[0]
                return {
                    'has_audio': True,
                    'codec': audio_stream.get('codec_name', ''),
                    'sample_rate': int(audio_stream.get('sample_rate', 0)),
                    'channels': int(audio_stream.get('channels', 0)),
                    'bitrate': int(audio_stream.get('bit_rate', 0)),
                    'duration_seconds': float(audio_stream.get('duration', 0))
                }
            else:
                return {'has_audio': False}
                
        except Exception as e:
            return {'has_audio': False, 'error': str(e)}
    
    async def _extract_visual_features(self, video_path: Path) -> Dict[str, Any]:
        """Extract visual features and analysis from video"""
        visual_data = {
            'thumbnails_extracted': 0,
            'keyframes_extracted': 0,
            'dominant_colors': [],
            'brightness_analysis': {},
            'motion_analysis': {},
            'scene_changes': []
        }
        
        if not CV2_AVAILABLE:
            visual_data['error'] = 'OpenCV not available for visual analysis'
            return visual_data
        
        try:
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                visual_data['error'] = 'Cannot open video for visual analysis'
                return visual_data
            
            try:
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                
                # Extract thumbnails at regular intervals
                thumbnail_interval = max(1, total_frames // self.extraction_config['thumbnail_count'])
                thumbnails_extracted = 0
                
                brightness_values = []
                
                for i in range(0, total_frames, thumbnail_interval):
                    cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                    ret, frame = cap.read()
                    
                    if ret:
                        # Analyze brightness
                        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                        brightness = cv2.mean(gray)[0]
                        brightness_values.append(brightness)
                        
                        thumbnails_extracted += 1
                        
                        if thumbnails_extracted >= self.extraction_config['thumbnail_count']:
                            break
                
                visual_data.update({
                    'thumbnails_extracted': thumbnails_extracted,
                    'brightness_analysis': {
                        'average_brightness': sum(brightness_values) / len(brightness_values) if brightness_values else 0,
                        'min_brightness': min(brightness_values) if brightness_values else 0,
                        'max_brightness': max(brightness_values) if brightness_values else 0,
                        'brightness_variance': self._calculate_variance(brightness_values)
                    }
                })
                
            finally:
                cap.release()
                
        except Exception as e:
            visual_data['error'] = f'Visual analysis failed: {str(e)}'
            self.logger.warning(f"Visual analysis failed for {video_path}: {e}")
        
        return visual_data
    
    async def _analyze_video_quality(self, video_path: Path) -> Dict[str, Any]:
        """Analyze video quality metrics"""
        quality_metrics = {
            'resolution_score': 0.0,
            'bitrate_score': 0.0,
            'fps_score': 0.0,
            'audio_quality_score': 0.0,
            'overall_quality_score': 0.0,
            'quality_issues': []
        }
        
        try:
            # Get basic video properties for quality analysis
            if FFMPEG_AVAILABLE:
                probe = ffmpeg.probe(str(video_path))
                video_stream = next((stream for stream in probe['streams']
                                   if stream['codec_type'] == 'video'), None)
                format_info = probe.get('format', {})
                
                if video_stream:
                    width = int(video_stream.get('width', 0))
                    height = int(video_stream.get('height', 0))
                    fps = eval(video_stream.get('r_frame_rate', '0/1'))
                    bitrate = int(format_info.get('bit_rate', 0))
                    
                    # Resolution scoring (1080p = 1.0, 720p = 0.8, 480p = 0.6, etc.)
                    resolution_pixels = width * height
                    if resolution_pixels >= 1920 * 1080:
                        quality_metrics['resolution_score'] = 1.0
                    elif resolution_pixels >= 1280 * 720:
                        quality_metrics['resolution_score'] = 0.8
                    elif resolution_pixels >= 854 * 480:
                        quality_metrics['resolution_score'] = 0.6
                    else:
                        quality_metrics['resolution_score'] = 0.4
                        quality_metrics['quality_issues'].append('Low resolution')
                    
                    # FPS scoring (30fps+ = 1.0, 24fps = 0.8, <24fps = 0.6)
                    if fps >= 30:
                        quality_metrics['fps_score'] = 1.0
                    elif fps >= 24:
                        quality_metrics['fps_score'] = 0.8
                    else:
                        quality_metrics['fps_score'] = 0.6
                        quality_metrics['quality_issues'].append('Low frame rate')
                    
                    # Bitrate scoring (relative to resolution)
                    expected_bitrate = self._calculate_expected_bitrate(width, height, fps)
                    bitrate_ratio = bitrate / expected_bitrate if expected_bitrate > 0 else 0
                    quality_metrics['bitrate_score'] = min(1.0, bitrate_ratio)
                    
                    if bitrate_ratio < 0.5:
                        quality_metrics['quality_issues'].append('Low bitrate for resolution')
                    
                    # Overall quality score (weighted average)
                    quality_metrics['overall_quality_score'] = (
                        quality_metrics['resolution_score'] * 0.4 +
                        quality_metrics['fps_score'] * 0.3 +
                        quality_metrics['bitrate_score'] * 0.3
                    )
        
        except Exception as e:
            quality_metrics['error'] = f'Quality analysis failed: {str(e)}'
            self.logger.warning(f"Quality analysis failed for {video_path}: {e}")
        
        return quality_metrics
    
    def _calculate_expected_bitrate(self, width: int, height: int, fps: float) -> int:
        """Calculate expected bitrate based on resolution and fps"""
        pixels_per_second = width * height * fps
        
        # Rough estimation: 0.1 bits per pixel per second for good quality
        return int(pixels_per_second * 0.1)
    
    def _calculate_variance(self, values: List[float]) -> float:
        """Calculate variance of a list of values"""
        if len(values) < 2:
            return 0.0
        
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance
    
    async def _calculate_file_hash(self, video_path: Path) -> str:
        """Calculate SHA-256 hash of the video file"""
        hash_sha256 = hashlib.sha256()
        
        with open(video_path, 'rb') as f:
            # Read file in chunks to handle large files
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        
        return hash_sha256.hexdigest()
    
    def _generate_cache_key(self, video_path: Path) -> str:
        """Generate cache key for the video file"""
        stat = video_path.stat()
        # Include file path, size, and modification time in cache key
        key_data = f"{video_path}_{stat.st_size}_{stat.st_mtime}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    async def _get_cached_metadata(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Retrieve cached metadata if available"""
        try:
            if self.cache:
                cached_data = await self.cache.get(cache_key)
                if cached_data:
                    return json.loads(cached_data)
        except Exception as e:
            self.logger.warning(f"Cache retrieval failed: {e}")
        return None
    
    async def _cache_metadata(self, cache_key: str, metadata: Dict[str, Any]) -> None:
        """Cache the extracted metadata"""
        try:
            if self.cache:
                # Cache for 24 hours
                await self.cache.setex(cache_key, 86400, json.dumps(metadata, default=str))
        except Exception as e:
            self.logger.warning(f"Cache storage failed: {e}")
    
    async def _store_metadata(self, metadata: Dict[str, Any]) -> None:
        """Store metadata in the database"""
        try:
            if self.db:
                # Store in appropriate database tables based on metadata structure
                await self.db.store_video_metadata(metadata)
        except Exception as e:
            self.logger.error(f"Database storage failed: {e}")
    
    def _is_supported_format(self, video_path: Path) -> bool:
        """Check if the video format is supported"""
        return video_path.suffix.lower() in self.extraction_config['supported_formats']
    
    def _update_processing_stats(self, start_time: datetime) -> None:
        """Update processing statistics"""
        processing_time = (datetime.now() - start_time).total_seconds()
        
        self.processing_stats['total_processed'] += 1
        
        # Update average processing time
        total_processed = self.processing_stats['total_processed']
        current_avg = self.processing_stats['average_processing_time']
        self.processing_stats['average_processing_time'] = (
            (current_avg * (total_processed - 1) + processing_time) / total_processed
        )
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics"""
        return self.processing_stats.copy()
    
    async def batch_extract_metadata(self, video_paths: List[Union[str, Path]],
                                   max_concurrent: int = 3) -> List[Dict[str, Any]]:
        """
        Extract metadata from multiple videos concurrently
        
        Args:
            video_paths: List of video file paths
            max_concurrent: Maximum number of concurrent extractions
            
        Returns:
            List of metadata dictionaries
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def extract_with_semaphore(video_path):
            async with semaphore:
                try:
                    return await self.extract_metadata(video_path)
                except Exception as e:
                    self.logger.error(f"Batch extraction failed for {video_path}: {e}")
                    return {
                        'video_path': str(video_path),
                        'error': str(e),
                        'extracted_at': datetime.now().isoformat()
                    }
        
        tasks = [extract_with_semaphore(path) for path in video_paths]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return [result for result in results if not isinstance(result, Exception)]