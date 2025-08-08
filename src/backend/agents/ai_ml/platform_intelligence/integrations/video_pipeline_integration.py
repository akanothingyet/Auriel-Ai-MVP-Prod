"""
Video Processing Pipeline Integration
====================================

Integration with video processing pipeline including batch platform analysis,
export optimization, and quality assurance for platform intelligence system.
"""

import asyncio
import json
import logging
import os
import sys
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import shutil
import tempfile

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from intelligent_platform_profiles import IntelligentPlatformProfiles, Platform
from adaptive_optimization_engine import OptimizationStrategy, OptimizationType
from trend_prediction_system import TrendForecast
from security_manager import PlatformIntelligenceSecurityManager
from ..config.model_config import ModelConfig

logger = logging.getLogger(__name__)


class VideoProcessingStatus(Enum):
    """Video processing status."""
    PENDING = "pending"
    ANALYZING = "analyzing"
    OPTIMIZING = "optimizing"
    EXPORTING = "exporting"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ExportFormat(Enum):
    """Export format specifications."""
    MP4_1080P = "mp4_1080p"
    MP4_720P = "mp4_720p"
    MP4_480P = "mp4_480p"
    WEBM_1080P = "webm_1080p"
    WEBM_720P = "webm_720p"
    MOV_1080P = "mov_1080p"
    AVI_1080P = "avi_1080p"


class QualityMetric(Enum):
    """Quality assurance metrics."""
    RESOLUTION = "resolution"
    BITRATE = "bitrate"
    FRAME_RATE = "frame_rate"
    AUDIO_QUALITY = "audio_quality"
    DURATION = "duration"
    FILE_SIZE = "file_size"
    COMPRESSION_RATIO = "compression_ratio"
    VISUAL_QUALITY = "visual_quality"
    AUDIO_SYNC = "audio_sync"
    METADATA_INTEGRITY = "metadata_integrity"


@dataclass
class VideoMetadata:
    """Video metadata structure."""
    filename: str
    file_path: str
    file_size: int
    duration: float
    resolution: Tuple[int, int]
    frame_rate: float
    bitrate: int
    audio_channels: int
    audio_sample_rate: int
    codec: str
    format: str
    creation_time: datetime
    modification_time: datetime
    checksum: str


@dataclass
class PlatformExportSpec:
    """Platform-specific export specifications."""
    platform: Platform
    format: ExportFormat
    max_duration: Optional[float]
    max_file_size: Optional[int]
    resolution: Tuple[int, int]
    frame_rate: float
    bitrate: int
    audio_bitrate: int
    codec: str
    container: str
    aspect_ratio: str
    quality_settings: Dict[str, Any]


@dataclass
class ProcessingJob:
    """Video processing job."""
    job_id: str
    input_file: str
    output_directory: str
    platforms: List[Platform]
    content_metadata: Dict[str, Any]
    export_specs: List[PlatformExportSpec]
    status: VideoProcessingStatus
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    progress: float
    error_message: Optional[str]
    intelligence_analysis: Optional[Dict[str, Any]]
    optimization_results: Optional[Dict[str, Any]]
    export_results: Optional[Dict[str, Any]]
    quality_metrics: Optional[Dict[str, Any]]


@dataclass
class QualityAssessment:
    """Quality assessment results."""
    overall_score: float
    metric_scores: Dict[QualityMetric, float]
    issues_found: List[str]
    recommendations: List[str]
    platform_compliance: Dict[Platform, bool]
    quality_level: str  # 'excellent', 'good', 'acceptable', 'poor'


class VideoMetadataExtractor:
    """Extract metadata from video files."""
    
    def __init__(self):
        self.supported_formats = ['.mp4', '.mov', '.avi', '.mkv', '.webm', '.flv', '.wmv']
    
    def extract_metadata(self, file_path: str) -> VideoMetadata:
        """Extract metadata from video file."""
        try:
            # For demo purposes, we'll create mock metadata
            # In production, use ffprobe or similar tool
            file_path_obj = Path(file_path)
            
            if not file_path_obj.exists():
                raise FileNotFoundError(f"Video file not found: {file_path}")
            
            # Get file stats
            stat = file_path_obj.stat()
            file_size = stat.st_size
            creation_time = datetime.fromtimestamp(stat.st_ctime)
            modification_time = datetime.fromtimestamp(stat.st_mtime)
            
            # Calculate checksum
            checksum = self._calculate_checksum(file_path)
            
            # Mock video properties (in production, use ffprobe)
            metadata = VideoMetadata(
                filename=file_path_obj.name,
                file_path=file_path,
                file_size=file_size,
                duration=120.0,  # 2 minutes
                resolution=(1920, 1080),
                frame_rate=30.0,
                bitrate=5000000,  # 5 Mbps
                audio_channels=2,
                audio_sample_rate=44100,
                codec='h264',
                format='mp4',
                creation_time=creation_time,
                modification_time=modification_time,
                checksum=checksum
            )
            
            return metadata
            
        except Exception as e:
            logger.error(f"Failed to extract metadata from {file_path}: {str(e)}")
            raise
    
    def _calculate_checksum(self, file_path: str) -> str:
        """Calculate MD5 checksum of file."""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()


class PlatformExportOptimizer:
    """Optimize video exports for different platforms."""
    
    def __init__(self, intelligence_system: IntelligentPlatformProfiles):
        self.intelligence_system = intelligence_system
        self.platform_specs = self._initialize_platform_specs()
    
    def _initialize_platform_specs(self) -> Dict[Platform, PlatformExportSpec]:
        """Initialize platform-specific export specifications."""
        specs = {}
        
        # TikTok specifications
        specs[Platform.TIKTOK] = PlatformExportSpec(
            platform=Platform.TIKTOK,
            format=ExportFormat.MP4_1080P,
            max_duration=60.0,  # 60 seconds
            max_file_size=100 * 1024 * 1024,  # 100MB
            resolution=(1080, 1920),  # 9:16 aspect ratio
            frame_rate=30.0,
            bitrate=3000000,  # 3 Mbps
            audio_bitrate=128000,  # 128 kbps
            codec='h264',
            container='mp4',
            aspect_ratio='9:16',
            quality_settings={
                'preset': 'medium',
                'crf': 23,
                'profile': 'high',
                'level': '4.0'
            }
        )
        
        # YouTube specifications
        specs[Platform.YOUTUBE] = PlatformExportSpec(
            platform=Platform.YOUTUBE,
            format=ExportFormat.MP4_1080P,
            max_duration=None,  # No limit
            max_file_size=128 * 1024 * 1024 * 1024,  # 128GB
            resolution=(1920, 1080),  # 16:9 aspect ratio
            frame_rate=30.0,
            bitrate=8000000,  # 8 Mbps
            audio_bitrate=192000,  # 192 kbps
            codec='h264',
            container='mp4',
            aspect_ratio='16:9',
            quality_settings={
                'preset': 'slow',
                'crf': 18,
                'profile': 'high',
                'level': '4.2'
            }
        )
        
        # Instagram specifications
        specs[Platform.INSTAGRAM] = PlatformExportSpec(
            platform=Platform.INSTAGRAM,
            format=ExportFormat.MP4_1080P,
            max_duration=60.0,  # 60 seconds for feed posts
            max_file_size=100 * 1024 * 1024,  # 100MB
            resolution=(1080, 1080),  # 1:1 aspect ratio
            frame_rate=30.0,
            bitrate=3500000,  # 3.5 Mbps
            audio_bitrate=128000,  # 128 kbps
            codec='h264',
            container='mp4',
            aspect_ratio='1:1',
            quality_settings={
                'preset': 'medium',
                'crf': 23,
                'profile': 'high',
                'level': '4.0'
            }
        )
        
        # Twitter specifications
        specs[Platform.TWITTER] = PlatformExportSpec(
            platform=Platform.TWITTER,
            format=ExportFormat.MP4_720P,
            max_duration=140.0,  # 140 seconds
            max_file_size=512 * 1024 * 1024,  # 512MB
            resolution=(1280, 720),  # 16:9 aspect ratio
            frame_rate=30.0,
            bitrate=2000000,  # 2 Mbps
            audio_bitrate=128000,  # 128 kbps
            codec='h264',
            container='mp4',
            aspect_ratio='16:9',
            quality_settings={
                'preset': 'medium',
                'crf': 25,
                'profile': 'main',
                'level': '3.1'
            }
        )
        
        # LinkedIn specifications
        specs[Platform.LINKEDIN] = PlatformExportSpec(
            platform=Platform.LINKEDIN,
            format=ExportFormat.MP4_1080P,
            max_duration=600.0,  # 10 minutes
            max_file_size=5 * 1024 * 1024 * 1024,  # 5GB
            resolution=(1920, 1080),  # 16:9 aspect ratio
            frame_rate=30.0,
            bitrate=5000000,  # 5 Mbps
            audio_bitrate=192000,  # 192 kbps
            codec='h264',
            container='mp4',
            aspect_ratio='16:9',
            quality_settings={
                'preset': 'slow',
                'crf': 20,
                'profile': 'high',
                'level': '4.1'
            }
        )
        
        return specs
    
    def optimize_for_platform(self, platform: Platform, video_metadata: VideoMetadata,
                             content_analysis: Dict[str, Any]) -> PlatformExportSpec:
        """Optimize export specifications for specific platform."""
        base_spec = self.platform_specs[platform].copy()
        
        try:
            # Get platform-specific recommendations
            recommendations = self.intelligence_system.get_optimization_recommendations(
                platform, {
                    'video_metadata': asdict(video_metadata),
                    'content_analysis': content_analysis
                }
            )
            
            # Apply optimizations based on recommendations
            for rec in recommendations:
                if rec.recommendation_type == 'duration':
                    # Adjust duration based on recommendation
                    if 'optimal_duration' in rec.implementation_steps:
                        optimal_duration = float(rec.implementation_steps[0].split(':')[1])
                        base_spec.max_duration = min(base_spec.max_duration or float('inf'), optimal_duration)
                
                elif rec.recommendation_type == 'quality':
                    # Adjust quality settings
                    if rec.confidence > 0.8:
                        base_spec.quality_settings['crf'] = max(18, base_spec.quality_settings['crf'] - 2)
                
                elif rec.recommendation_type == 'bitrate':
                    # Adjust bitrate
                    if 'increase_bitrate' in rec.description.lower():
                        base_spec.bitrate = int(base_spec.bitrate * 1.2)
                    elif 'decrease_bitrate' in rec.description.lower():
                        base_spec.bitrate = int(base_spec.bitrate * 0.8)
            
            return base_spec
            
        except Exception as e:
            logger.error(f"Failed to optimize for platform {platform.value}: {str(e)}")
            return base_spec
    
    def batch_optimize(self, platforms: List[Platform], video_metadata: VideoMetadata,
                      content_analysis: Dict[str, Any]) -> Dict[Platform, PlatformExportSpec]:
        """Batch optimize for multiple platforms."""
        optimized_specs = {}
        
        for platform in platforms:
            try:
                spec = self.optimize_for_platform(platform, video_metadata, content_analysis)
                optimized_specs[platform] = spec
            except Exception as e:
                logger.error(f"Failed to optimize for {platform.value}: {str(e)}")
                # Use default spec as fallback
                optimized_specs[platform] = self.platform_specs[platform]
        
        return optimized_specs


class VideoQualityAssurance:
    """Quality assurance for video processing."""
    
    def __init__(self):
        self.quality_thresholds = {
            QualityMetric.RESOLUTION: 0.8,
            QualityMetric.BITRATE: 0.7,
            QualityMetric.FRAME_RATE: 0.9,
            QualityMetric.AUDIO_QUALITY: 0.8,
            QualityMetric.DURATION: 0.95,
            QualityMetric.FILE_SIZE: 0.8,
            QualityMetric.COMPRESSION_RATIO: 0.7,
            QualityMetric.VISUAL_QUALITY: 0.8,
            QualityMetric.AUDIO_SYNC: 0.9,
            QualityMetric.METADATA_INTEGRITY: 0.95
        }
    
    def assess_quality(self, video_metadata: VideoMetadata, 
                      export_spec: PlatformExportSpec,
                      output_file: str) -> QualityAssessment:
        """Assess video quality against specifications."""
        try:
            # Extract metadata from output file
            output_metadata = VideoMetadataExtractor().extract_metadata(output_file)
            
            # Calculate quality metrics
            metric_scores = {}
            issues_found = []
            recommendations = []
            
            # Resolution quality
            expected_res = export_spec.resolution
            actual_res = output_metadata.resolution
            res_score = min(actual_res[0] / expected_res[0], actual_res[1] / expected_res[1])
            metric_scores[QualityMetric.RESOLUTION] = res_score
            
            if res_score < self.quality_thresholds[QualityMetric.RESOLUTION]:
                issues_found.append(f"Resolution lower than expected: {actual_res} vs {expected_res}")
                recommendations.append("Check encoding settings and ensure proper resolution scaling")
            
            # Bitrate quality
            expected_bitrate = export_spec.bitrate
            actual_bitrate = output_metadata.bitrate
            bitrate_score = min(actual_bitrate / expected_bitrate, 1.0)
            metric_scores[QualityMetric.BITRATE] = bitrate_score
            
            if bitrate_score < self.quality_thresholds[QualityMetric.BITRATE]:
                issues_found.append(f"Bitrate lower than expected: {actual_bitrate} vs {expected_bitrate}")
                recommendations.append("Increase bitrate settings for better quality")
            
            # Frame rate quality
            expected_fps = export_spec.frame_rate
            actual_fps = output_metadata.frame_rate
            fps_score = min(actual_fps / expected_fps, 1.0)
            metric_scores[QualityMetric.FRAME_RATE] = fps_score
            
            if fps_score < self.quality_thresholds[QualityMetric.FRAME_RATE]:
                issues_found.append(f"Frame rate lower than expected: {actual_fps} vs {expected_fps}")
                recommendations.append("Check frame rate conversion settings")
            
            # Duration quality
            if export_spec.max_duration:
                duration_score = 1.0 if output_metadata.duration <= export_spec.max_duration else 0.5
                metric_scores[QualityMetric.DURATION] = duration_score
                
                if duration_score < self.quality_thresholds[QualityMetric.DURATION]:
                    issues_found.append(f"Duration exceeds platform limit: {output_metadata.duration}s vs {export_spec.max_duration}s")
                    recommendations.append("Trim video to meet platform duration requirements")
            else:
                metric_scores[QualityMetric.DURATION] = 1.0
            
            # File size quality
            if export_spec.max_file_size:
                size_score = 1.0 if output_metadata.file_size <= export_spec.max_file_size else 0.3
                metric_scores[QualityMetric.FILE_SIZE] = size_score
                
                if size_score < self.quality_thresholds[QualityMetric.FILE_SIZE]:
                    issues_found.append(f"File size exceeds platform limit: {output_metadata.file_size} vs {export_spec.max_file_size}")
                    recommendations.append("Reduce bitrate or resolution to meet file size requirements")
            else:
                metric_scores[QualityMetric.FILE_SIZE] = 1.0
            
            # Audio quality (mock assessment)
            audio_score = 0.85  # Mock score
            metric_scores[QualityMetric.AUDIO_QUALITY] = audio_score
            
            # Compression ratio
            compression_ratio = video_metadata.file_size / output_metadata.file_size
            compression_score = min(1.0, compression_ratio / 2.0)  # Reasonable compression
            metric_scores[QualityMetric.COMPRESSION_RATIO] = compression_score
            
            # Visual quality (mock assessment)
            visual_score = 0.82  # Mock score
            metric_scores[QualityMetric.VISUAL_QUALITY] = visual_score
            
            # Audio sync (mock assessment)
            audio_sync_score = 0.95  # Mock score
            metric_scores[QualityMetric.AUDIO_SYNC] = audio_sync_score
            
            # Metadata integrity
            metadata_score = 1.0 if output_metadata.codec == export_spec.codec else 0.8
            metric_scores[QualityMetric.METADATA_INTEGRITY] = metadata_score
            
            # Calculate overall score
            overall_score = sum(metric_scores.values()) / len(metric_scores)
            
            # Determine quality level
            if overall_score >= 0.9:
                quality_level = "excellent"
            elif overall_score >= 0.8:
                quality_level = "good"
            elif overall_score >= 0.7:
                quality_level = "acceptable"
            else:
                quality_level = "poor"
            
            # Platform compliance
            platform_compliance = {
                export_spec.platform: len(issues_found) == 0
            }
            
            return QualityAssessment(
                overall_score=overall_score,
                metric_scores=metric_scores,
                issues_found=issues_found,
                recommendations=recommendations,
                platform_compliance=platform_compliance,
                quality_level=quality_level
            )
            
        except Exception as e:
            logger.error(f"Quality assessment failed: {str(e)}")
            return QualityAssessment(
                overall_score=0.0,
                metric_scores={},
                issues_found=[f"Quality assessment failed: {str(e)}"],
                recommendations=["Retry quality assessment with valid video file"],
                platform_compliance={export_spec.platform: False},
                quality_level="poor"
            )


class VideoProcessingPipeline:
    """Main video processing pipeline integration."""
    
    def __init__(self, intelligence_system: IntelligentPlatformProfiles,
                 security_manager: PlatformIntelligenceSecurityManager):
        self.intelligence_system = intelligence_system
        self.security_manager = security_manager
        self.metadata_extractor = VideoMetadataExtractor()
        self.export_optimizer = PlatformExportOptimizer(intelligence_system)
        self.quality_assurance = VideoQualityAssurance()
        
        # Processing state
        self.active_jobs: Dict[str, ProcessingJob] = {}
        self.completed_jobs: Dict[str, ProcessingJob] = {}
        self.job_history = []
        
        # Thread pool for parallel processing
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Processing statistics
        self.stats = {
            'total_jobs': 0,
            'successful_jobs': 0,
            'failed_jobs': 0,
            'total_processing_time': 0.0,
            'average_processing_time': 0.0,
            'platform_distribution': {},
            'quality_distribution': {}
        }
    
    def submit_processing_job(self, input_file: str, output_directory: str,
                            platforms: List[Platform], content_metadata: Dict[str, Any] = None) -> str:
        """Submit a video processing job."""
        job_id = str(uuid.uuid4())
        
        try:
            # Validate input file
            if not os.path.exists(input_file):
                raise FileNotFoundError(f"Input file not found: {input_file}")
            
            # Create output directory
            os.makedirs(output_directory, exist_ok=True)
            
            # Extract video metadata
            video_metadata = self.metadata_extractor.extract_metadata(input_file)
            
            # Create processing job
            job = ProcessingJob(
                job_id=job_id,
                input_file=input_file,
                output_directory=output_directory,
                platforms=platforms,
                content_metadata=content_metadata or {},
                export_specs=[],
                status=VideoProcessingStatus.PENDING,
                created_at=datetime.now(),
                started_at=None,
                completed_at=None,
                progress=0.0,
                error_message=None,
                intelligence_analysis=None,
                optimization_results=None,
                export_results=None,
                quality_metrics=None
            )
            
            # Store job
            self.active_jobs[job_id] = job
            self.job_history.append(job)
            self.stats['total_jobs'] += 1
            
            # Submit for processing
            self.executor.submit(self._process_job, job_id)
            
            logger.info(f"Submitted processing job {job_id} for {len(platforms)} platforms")
            return job_id
            
        except Exception as e:
            logger.error(f"Failed to submit processing job: {str(e)}")
            raise
    
    def _process_job(self, job_id: str):
        """Process a video job."""
        job = self.active_jobs[job_id]
        start_time = time.time()
        
        try:
            job.status = VideoProcessingStatus.ANALYZING
            job.started_at = datetime.now()
            job.progress = 0.1
            
            # Step 1: Platform Intelligence Analysis
            logger.info(f"Starting intelligence analysis for job {job_id}")
            
            # Extract video metadata
            video_metadata = self.metadata_extractor.extract_metadata(job.input_file)
            
            # Prepare content data for analysis
            content_data = {
                'video_metadata': asdict(video_metadata),
                'content_metadata': job.content_metadata,
                'type': 'video'
            }
            
            # Perform batch analysis across platforms
            analysis_result = self.intelligence_system.batch_analyze_platforms(
                content_data, job.platforms
            )
            
            job.intelligence_analysis = analysis_result
            job.progress = 0.3
            
            # Step 2: Export Optimization
            logger.info(f"Starting export optimization for job {job_id}")
            job.status = VideoProcessingStatus.OPTIMIZING
            
            # Optimize export specs for each platform
            optimized_specs = self.export_optimizer.batch_optimize(
                job.platforms, video_metadata, analysis_result
            )
            
            job.export_specs = list(optimized_specs.values())
            job.optimization_results = {
                platform.value: asdict(spec) for platform, spec in optimized_specs.items()
            }
            job.progress = 0.5
            
            # Step 3: Video Export
            logger.info(f"Starting video export for job {job_id}")
            job.status = VideoProcessingStatus.EXPORTING
            
            export_results = {}
            quality_metrics = {}
            
            for platform, spec in optimized_specs.items():
                try:
                    # Generate output filename
                    output_filename = f"{Path(job.input_file).stem}_{platform.value}.{spec.container}"
                    output_path = os.path.join(job.output_directory, output_filename)
                    
                    # Mock video export (in production, use ffmpeg)
                    self._export_video(job.input_file, output_path, spec)
                    
                    # Quality assurance
                    quality_assessment = self.quality_assurance.assess_quality(
                        video_metadata, spec, output_path
                    )
                    
                    export_results[platform.value] = {
                        'output_file': output_path,
                        'file_size': os.path.getsize(output_path),
                        'export_time': time.time() - start_time,
                        'success': True
                    }
                    
                    quality_metrics[platform.value] = asdict(quality_assessment)
                    
                    # Update platform distribution stats
                    self.stats['platform_distribution'][platform.value] = \
                        self.stats['platform_distribution'].get(platform.value, 0) + 1
                    
                    # Update quality distribution stats
                    self.stats['quality_distribution'][quality_assessment.quality_level] = \
                        self.stats['quality_distribution'].get(quality_assessment.quality_level, 0) + 1
                    
                except Exception as e:
                    logger.error(f"Export failed for platform {platform.value}: {str(e)}")
                    export_results[platform.value] = {
                        'output_file': None,
                        'file_size': 0,
                        'export_time': 0,
                        'success': False,
                        'error': str(e)
                    }
                    quality_metrics[platform.value] = None
            
            job.export_results = export_results
            job.quality_metrics = quality_metrics
            job.progress = 0.9
            
            # Step 4: Final Quality Check
            logger.info(f"Performing final quality check for job {job_id}")
            
            successful_exports = sum(1 for result in export_results.values() if result['success'])
            
            if successful_exports == 0:
                job.status = VideoProcessingStatus.FAILED
                job.error_message = "All platform exports failed"
                self.stats['failed_jobs'] += 1
            else:
                job.status = VideoProcessingStatus.COMPLETED
                self.stats['successful_jobs'] += 1
            
            job.progress = 1.0
            job.completed_at = datetime.now()
            
            # Calculate processing time
            processing_time = time.time() - start_time
            self.stats['total_processing_time'] += processing_time
            self.stats['average_processing_time'] = \
                self.stats['total_processing_time'] / self.stats['total_jobs']
            
            logger.info(f"Job {job_id} completed with status {job.status.value}")
            
        except Exception as e:
            logger.error(f"Job {job_id} failed: {str(e)}")
            job.status = VideoProcessingStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now()
            job.progress = 0.0
            self.stats['failed_jobs'] += 1
        
        finally:
            # Move job to completed jobs
            if job_id in self.active_jobs:
                self.completed_jobs[job_id] = self.active_jobs.pop(job_id)
    
    def _export_video(self, input_file: str, output_file: str, spec: PlatformExportSpec):
        """Export video with specified parameters."""
        try:
            # Mock video export process
            # In production, this would use ffmpeg with the specifications
            
            # For demonstration, we'll copy the file and simulate processing
            shutil.copy2(input_file, output_file)
            
            # Simulate processing time
            time.sleep(2)
            
            logger.info(f"Video exported: {output_file}")
            
        except Exception as e:
            logger.error(f"Video export failed: {str(e)}")
            raise
    
    def get_job_status(self, job_id: str) -> Optional[ProcessingJob]:
        """Get job status."""
        if job_id in self.active_jobs:
            return self.active_jobs[job_id]
        elif job_id in self.completed_jobs:
            return self.completed_jobs[job_id]
        else:
            return None
    
    def get_job_progress(self, job_id: str) -> float:
        """Get job progress."""
        job = self.get_job_status(job_id)
        return job.progress if job else 0.0
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a processing job."""
        if job_id in self.active_jobs:
            job = self.active_jobs[job_id]
            job.status = VideoProcessingStatus.CANCELLED
            job.completed_at = datetime.now()
            self.completed_jobs[job_id] = self.active_jobs.pop(job_id)
            logger.info(f"Job {job_id} cancelled")
            return True
        return False
    
    def get_processing_statistics(self) -> Dict[str, Any]:
        """Get processing statistics."""
        return {
            'stats': self.stats,
            'active_jobs': len(self.active_jobs),
            'completed_jobs': len(self.completed_jobs),
            'total_jobs_processed': len(self.job_history),
            'average_processing_time': self.stats['average_processing_time'],
            'success_rate': (
                self.stats['successful_jobs'] / max(self.stats['total_jobs'], 1) * 100
            ),
            'platform_distribution': self.stats['platform_distribution'],
            'quality_distribution': self.stats['quality_distribution']
        }
    
    def batch_process_directory(self, input_directory: str, output_directory: str,
                               platforms: List[Platform], file_pattern: str = "*.mp4") -> List[str]:
        """Batch process all videos in a directory."""
        job_ids = []
        
        try:
            input_path = Path(input_directory)
            
            if not input_path.exists():
                raise FileNotFoundError(f"Input directory not found: {input_directory}")
            
            # Find all video files
            video_files = list(input_path.glob(file_pattern))
            
            if not video_files:
                logger.warning(f"No video files found in {input_directory}")
                return job_ids
            
            # Submit jobs for each video file
            for video_file in video_files:
                try:
                    job_id = self.submit_processing_job(
                        str(video_file),
                        output_directory,
                        platforms,
                        {'batch_processing': True, 'source_directory': input_directory}
                    )
                    job_ids.append(job_id)
                    
                except Exception as e:
                    logger.error(f"Failed to submit job for {video_file}: {str(e)}")
            
            logger.info(f"Submitted {len(job_ids)} batch processing jobs")
            return job_ids
            
        except Exception as e:
            logger.error(f"Batch processing failed: {str(e)}")
            raise
    
    def wait_for_jobs(self, job_ids: List[str], timeout: float = 3600) -> Dict[str, ProcessingJob]:
        """Wait for multiple jobs to complete."""
        start_time = time.time()
        results = {}
        
        while time.time() - start_time < timeout:
            all_completed = True
            
            for job_id in job_ids:
                job = self.get_job_status(job_id)
                if job:
                    if job.status in [VideoProcessingStatus.COMPLETED, 
                                    VideoProcessingStatus.FAILED, 
                                    VideoProcessingStatus.CANCELLED]:
                        results[job_id] = job
                    else:
                        all_completed = False
                else:
                    results[job_id] = None
            
            if all_completed:
                break
            
            time.sleep(1)
        
        return results
    
    def export_processing_report(self, job_ids: List[str], output_file: str):
        """Export processing report for job batch."""
        try:
            report_data = {
                'report_timestamp': datetime.now().isoformat(),
                'job_ids': job_ids,
                'processing_statistics': self.get_processing_statistics(),
                'jobs': {}
            }
            
            # Get job details
            for job_id in job_ids:
                job = self.get_job_status(job_id)
                if job:
                    report_data['jobs'][job_id] = {
                        'status': job.status.value,
                        'platforms': [p.value for p in job.platforms],
                        'created_at': job.created_at.isoformat(),
                        'completed_at': job.completed_at.isoformat() if job.completed_at else None,
                        'progress': job.progress,
                        'error_message': job.error_message,
                        'export_results': job.export_results,
                        'quality_metrics': job.quality_metrics
                    }
            
            # Write report
            with open(output_file, 'w') as f:
                json.dump(report_data, f, indent=2, default=str)
            
            logger.info(f"Processing report exported to {output_file}")
            
        except Exception as e:
            logger.error(f"Failed to export processing report: {str(e)}")
            raise
    
    def cleanup_completed_jobs(self, older_than_hours: int = 24):
        """Clean up completed jobs older than specified hours."""
        cutoff_time = datetime.now() - timedelta(hours=older_than_hours)
        
        jobs_to_remove = []
        for job_id, job in self.completed_jobs.items():
            if job.completed_at and job.completed_at < cutoff_time:
                jobs_to_remove.append(job_id)
        
        for job_id in jobs_to_remove:
            del self.completed_jobs[job_id]
        
        logger.info(f"Cleaned up {len(jobs_to_remove)} completed jobs")
    
    def get_platform_recommendations(self, video_file: str) -> Dict[Platform, List[str]]:
        """Get platform-specific recommendations for a video."""
        try:
            # Extract metadata
            video_metadata = self.metadata_extractor.extract_metadata(video_file)
            
            # Analyze for each platform
            recommendations = {}
            
            for platform in Platform:
                try:
                    # Get platform profile
                    platform_profile = self.intelligence_system.get_platform_profile(platform)
                    
                    # Generate recommendations
                    platform_recs = self.intelligence_system.get_optimization_recommendations(
                        platform, {'video_metadata': asdict(video_metadata)}
                    )
                    
                    recommendations[platform] = [
                        f"{rec.title}: {rec.description}" for rec in platform_recs
                    ]
                    
                except Exception as e:
                    logger.error(f"Failed to get recommendations for {platform.value}: {str(e)}")
                    recommendations[platform] = [f"Error: {str(e)}"]
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Failed to get platform recommendations: {str(e)}")
            raise


def main():
    """Main function for testing video pipeline integration."""
    try:
        # Initialize components
        config = ModelConfig()
        intelligence_system = IntelligentPlatformProfiles(config)
        security_manager = PlatformIntelligenceSecurityManager(config)
        
        # Create video processing pipeline
        pipeline = VideoProcessingPipeline(intelligence_system, security_manager)
        
        # Test pipeline with sample job
        logger.info("Testing video processing pipeline...")
        
        # Create temporary test file
        test_file = "/tmp/test_video.mp4"
        test_output = "/tmp/output"
        
        # Mock creating test file
        with open(test_file, 'w') as f:
            f.write("Mock video content")
        
        # Submit test job
        job_id = pipeline.submit_processing_job(
            test_file,
            test_output,
            [Platform.TIKTOK, Platform.YOUTUBE],
            {'test': True}
        )
        
        logger.info(f"Test job submitted: {job_id}")
        
        # Wait for completion
        time.sleep(5)
        
        # Get job status
        job = pipeline.get_job_status(job_id)
        if job:
            logger.info(f"Job status: {job.status.value}, Progress: {job.progress}")
        
        # Get statistics
        stats = pipeline.get_processing_statistics()
        logger.info(f"Processing statistics: {stats}")
        
    except Exception as e:
        logger.error(f"Test failed: {str(e)}")


if __name__ == "__main__":
    main()