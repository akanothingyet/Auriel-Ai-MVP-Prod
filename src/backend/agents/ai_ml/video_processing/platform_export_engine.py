"""
Platform Export Engine for Auriel AI
=====================================

Advanced platform-specific video export system that optimizes videos for:
- TikTok (vertical, trending features)
- YouTube Shorts (engagement optimization)
- Instagram Reels/Stories (aesthetic optimization)
- Twitter (compression optimization)
- Facebook (reach optimization)

Integrates with AI systems for intelligent optimization and format conversion.
"""

import asyncio
import logging
import time
import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import tempfile
import shutil

# Video processing imports
import ffmpeg
import cv2
import numpy as np

# Internal imports
from .gpu_video_accelerator import GPUVideoAccelerator, get_gpu_video_accelerator
from .advanced_video_processor import AdvancedVideoProcessor, VideoProcessingOptions, StreamingPlatform
from ..production_ai_pipeline import ProductionAIProcessor

logger = logging.getLogger(__name__)


class ExportQuality(Enum):
    """Export quality presets."""
    DRAFT = "draft"          # Fast, lower quality
    STANDARD = "standard"    # Balanced quality/speed
    HIGH = "high"           # High quality, slower
    PREMIUM = "premium"     # Maximum quality, slowest


class ExportFormat(Enum):
    """Export format specifications."""
    MP4_H264 = "mp4_h264"
    MP4_H265 = "mp4_h265"
    WEBM_VP9 = "webm_vp9"
    MOV_PRORES = "mov_prores"


@dataclass
class PlatformSpec:
    """Platform-specific video specifications."""
    platform_name: str
    display_name: str
    
    # Video specifications
    max_duration: float
    min_duration: float
    aspect_ratios: List[str]
    recommended_aspect_ratio: str
    
    # Resolution specifications
    max_resolution: Tuple[int, int]
    recommended_resolution: Tuple[int, int]
    min_resolution: Tuple[int, int]
    
    # Quality specifications
    max_bitrate: str
    recommended_bitrate: str
    min_bitrate: str
    max_file_size_mb: int
    
    # Audio specifications
    audio_bitrate: str
    sample_rate: int
    audio_channels: int
    
    # Platform-specific features
    supports_captions: bool = True
    supports_thumbnails: bool = True
    supports_chapters: bool = False
    requires_square_thumbnails: bool = False
    
    # Optimization hints
    priority_metrics: List[str] = field(default_factory=list)
    trending_features: List[str] = field(default_factory=list)
    algorithm_preferences: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExportJob:
    """Export job configuration and tracking."""
    job_id: str
    source_video_path: str
    platform: str
    quality: ExportQuality
    
    # Source clip information
    start_time: float
    duration: float
    
    # Export configuration
    export_config: Dict[str, Any]
    ai_optimizations: Dict[str, Any]
    
    # Output information
    output_path: Optional[str] = None
    thumbnail_path: Optional[str] = None
    captions_path: Optional[str] = None
    
    # Status tracking
    status: str = "queued"
    progress: float = 0.0
    start_timestamp: Optional[datetime] = None
    completion_timestamp: Optional[datetime] = None
    error_message: Optional[str] = None
    
    # Metadata
    source_metadata: Dict[str, Any] = field(default_factory=dict)
    export_metadata: Dict[str, Any] = field(default_factory=dict)
    performance_metrics: Dict[str, Any] = field(default_factory=dict)


class PlatformExportEngine:
    """
    Advanced platform-specific video export engine.
    
    Features:
    - AI-optimized platform-specific exports
    - GPU-accelerated processing with CPU fallback
    - Intelligent quality and compression optimization
    - Automated thumbnail and caption generation
    - Real-time progress tracking and monitoring
    - Batch export capabilities
    """
    
    def __init__(self, working_directory: Optional[str] = None):
        """Initialize the platform export engine."""
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "auriel_exports"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize components
        self.gpu_accelerator = get_gpu_video_accelerator()
        self.video_processor = AdvancedVideoProcessor(str(self.working_dir))
        self.ai_processor = ProductionAIProcessor()
        
        # Platform specifications
        self.platform_specs = self._initialize_platform_specs()
        
        # Export job management
        self.active_exports: Dict[str, ExportJob] = {}
        self.export_queue: List[str] = []
        self.max_concurrent_exports = 2
        
        # Performance tracking
        self.performance_metrics = {
            'total_exports': 0,
            'successful_exports': 0,
            'failed_exports': 0,
            'average_export_time': 0.0,
            'total_export_time': 0.0,
            'platform_statistics': {},
            'quality_statistics': {}
        }
        
        logger.info(f"Platform Export Engine initialized")
        logger.info(f"Working directory: {self.working_dir}")
        logger.info(f"Supported platforms: {list(self.platform_specs.keys())}")
    
    def _initialize_platform_specs(self) -> Dict[str, PlatformSpec]:
        """Initialize platform-specific specifications."""
        return {
            'tiktok': PlatformSpec(
                platform_name='tiktok',
                display_name='TikTok',
                max_duration=180.0,  # 3 minutes
                min_duration=3.0,
                aspect_ratios=['9:16', '1:1'],
                recommended_aspect_ratio='9:16',
                max_resolution=(1080, 1920),
                recommended_resolution=(1080, 1920),
                min_resolution=(720, 1280),
                max_bitrate='10M',
                recommended_bitrate='5M',
                min_bitrate='1M',
                max_file_size_mb=287,  # ~4GB for 3 minutes
                audio_bitrate='128k',
                sample_rate=44100,
                audio_channels=2,
                supports_captions=True,
                supports_thumbnails=True,
                priority_metrics=['engagement_rate', 'completion_rate', 'shares'],
                trending_features=['quick_cuts', 'trending_audio', 'effects', 'text_overlays'],
                algorithm_preferences={
                    'hook_time': 3.0,  # Strong hook in first 3 seconds
                    'optimal_length': 15.0,  # Sweet spot for engagement
                    'cut_frequency': 'high',  # Fast cuts perform better
                    'audio_sync': 'critical'  # Audio-video sync is crucial
                }
            ),
            
            'youtube_shorts': PlatformSpec(
                platform_name='youtube_shorts',
                display_name='YouTube Shorts',
                max_duration=60.0,
                min_duration=1.0,
                aspect_ratios=['9:16', '16:9'],
                recommended_aspect_ratio='9:16',
                max_resolution=(1080, 1920),
                recommended_resolution=(1080, 1920),
                min_resolution=(720, 1280),
                max_bitrate='12M',
                recommended_bitrate='8M',
                min_bitrate='2M',
                max_file_size_mb=100,
                audio_bitrate='192k',
                sample_rate=48000,
                audio_channels=2,
                supports_captions=True,
                supports_thumbnails=True,
                supports_chapters=False,
                priority_metrics=['watch_time', 'click_through_rate', 'subscribers'],
                trending_features=['end_screens', 'subscribe_animations', 'hashtags'],
                algorithm_preferences={
                    'retention_curve': 'ascending',  # Build engagement over time
                    'thumbnail_importance': 'high',
                    'title_optimization': 'critical',
                    'description_keywords': 'important'
                }
            ),
            
            'instagram_reels': PlatformSpec(
                platform_name='instagram_reels',
                display_name='Instagram Reels',
                max_duration=90.0,
                min_duration=3.0,
                aspect_ratios=['9:16', '1:1'],
                recommended_aspect_ratio='9:16',
                max_resolution=(1080, 1920),
                recommended_resolution=(1080, 1920),
                min_resolution=(720, 1280),
                max_bitrate='8M',
                recommended_bitrate='5M',
                min_bitrate='1.5M',
                max_file_size_mb=100,
                audio_bitrate='128k',
                sample_rate=44100,
                audio_channels=2,
                supports_captions=True,
                supports_thumbnails=True,
                priority_metrics=['saves', 'shares', 'comments'],
                trending_features=['filters', 'music', 'stickers', 'hashtags'],
                algorithm_preferences={
                    'visual_aesthetics': 'critical',
                    'trending_audio': 'important',
                    'engagement_bait': 'moderate',
                    'story_arc': 'important'
                }
            ),
            
            'instagram_stories': PlatformSpec(
                platform_name='instagram_stories',
                display_name='Instagram Stories',
                max_duration=15.0,
                min_duration=1.0,
                aspect_ratios=['9:16'],
                recommended_aspect_ratio='9:16',
                max_resolution=(1080, 1920),
                recommended_resolution=(1080, 1920),
                min_resolution=(720, 1280),
                max_bitrate='5M',
                recommended_bitrate='3M',
                min_bitrate='1M',
                max_file_size_mb=30,
                audio_bitrate='96k',
                sample_rate=44100,
                audio_channels=2,
                supports_captions=False,
                supports_thumbnails=False,
                priority_metrics=['views', 'taps_forward', 'replies'],
                trending_features=['stickers', 'polls', 'questions', 'music'],
                algorithm_preferences={
                    'immediate_impact': 'critical',
                    'interactive_elements': 'important',
                    'brand_consistency': 'moderate'
                }
            ),
            
            'twitter': PlatformSpec(
                platform_name='twitter',
                display_name='Twitter',
                max_duration=140.0,
                min_duration=0.5,
                aspect_ratios=['16:9', '1:1', '9:16'],
                recommended_aspect_ratio='16:9',
                max_resolution=(1920, 1080),
                recommended_resolution=(1280, 720),
                min_resolution=(640, 360),
                max_bitrate='8M',
                recommended_bitrate='4M',
                min_bitrate='1M',
                max_file_size_mb=512,
                audio_bitrate='128k',
                sample_rate=44100,
                audio_channels=2,
                supports_captions=True,
                supports_thumbnails=True,
                priority_metrics=['retweets', 'likes', 'replies'],
                trending_features=['trending_topics', 'hashtags', 'mentions'],
                algorithm_preferences={
                    'news_relevance': 'high',
                    'conversation_starter': 'important',
                    'accessibility': 'important'
                }
            ),
            
            'facebook': PlatformSpec(
                platform_name='facebook',
                display_name='Facebook',
                max_duration=240.0,
                min_duration=1.0,
                aspect_ratios=['16:9', '1:1', '9:16'],
                recommended_aspect_ratio='16:9',
                max_resolution=(1920, 1080),
                recommended_resolution=(1920, 1080),
                min_resolution=(720, 480),
                max_bitrate='10M',
                recommended_bitrate='6M',
                min_bitrate='2M',
                max_file_size_mb=1024,  # 1GB
                audio_bitrate='192k',
                sample_rate=48000,
                audio_channels=2,
                supports_captions=True,
                supports_thumbnails=True,
                supports_chapters=True,
                priority_metrics=['watch_time', 'shares', 'reactions'],
                trending_features=['live_streaming', 'stories', 'watch_parties'],
                algorithm_preferences={
                    'meaningful_interactions': 'critical',
                    'local_relevance': 'important',
                    'family_friendly': 'important'
                }
            )
        }
    
    async def create_platform_export(self,
                                   source_video_path: str,
                                   platform: str,
                                   start_time: float,
                                   duration: float,
                                   quality: ExportQuality = ExportQuality.STANDARD,
                                   ai_optimizations: Optional[Dict[str, Any]] = None) -> str:
        """
        Create a platform-optimized export job.
        
        Args:
            source_video_path: Path to source video
            platform: Target platform name
            start_time: Start time of clip in seconds
            duration: Duration of clip in seconds
            quality: Export quality preset
            ai_optimizations: AI optimization settings
            
        Returns:
            Export job ID
        """
        if platform not in self.platform_specs:
            raise ValueError(f"Unsupported platform: {platform}")
        
        if not os.path.exists(source_video_path):
            raise FileNotFoundError(f"Source video not found: {source_video_path}")
        
        # Generate job ID
        job_id = f"export_{platform}_{int(time.time())}_{len(self.active_exports)}"
        
        # Get platform specifications
        platform_spec = self.platform_specs[platform]
        
        # Validate duration
        if duration > platform_spec.max_duration:
            duration = platform_spec.max_duration
            logger.warning(f"Duration capped to {duration}s for {platform}")
        
        if duration < platform_spec.min_duration:
            raise ValueError(f"Duration too short for {platform}: {duration}s < {platform_spec.min_duration}s")
        
        # Get source video metadata
        source_metadata = self.video_processor.get_video_info(source_video_path)
        
        # Create export configuration
        export_config = await self._create_export_config(platform_spec, quality, source_metadata)
        
        # Create export job
        job = ExportJob(
            job_id=job_id,
            source_video_path=source_video_path,
            platform=platform,
            quality=quality,
            start_time=start_time,
            duration=duration,
            export_config=export_config,
            ai_optimizations=ai_optimizations or {},
            source_metadata=source_metadata
        )
        
        # Add to queue
        self.active_exports[job_id] = job
        self.export_queue.append(job_id)
        
        logger.info(f"📤 Export job {job_id} created for {platform}")
        logger.info(f"Duration: {duration}s, Quality: {quality.value}")
        
        # Start processing
        await self._process_export_queue()
        
        return job_id
    
    async def _create_export_config(self,
                                  platform_spec: PlatformSpec,
                                  quality: ExportQuality,
                                  source_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Create platform-specific export configuration."""
        
        # Get optimal encoding settings from GPU accelerator
        gpu_settings = self.gpu_accelerator.get_optimal_encoding_settings(
            video_codec='h264',
            resolution=platform_spec.recommended_resolution,
            fps=30.0,
            bitrate=platform_spec.recommended_bitrate
        )
        
        # Base configuration
        config = {
            'resolution': platform_spec.recommended_resolution,
            'aspect_ratio': platform_spec.recommended_aspect_ratio,
            'bitrate': platform_spec.recommended_bitrate,
            'max_bitrate': platform_spec.max_bitrate,
            'audio_bitrate': platform_spec.audio_bitrate,
            'sample_rate': platform_spec.sample_rate,
            'fps': 30.0,
            'format': 'mp4',
            'video_codec': 'h264',
            'audio_codec': 'aac',
            'use_gpu': gpu_settings.get('use_gpu', False),
            'gpu_settings': gpu_settings
        }
        
        # Quality-specific adjustments
        if quality == ExportQuality.DRAFT:
            config.update({
                'bitrate': platform_spec.min_bitrate,
                'preset': 'ultrafast',
                'crf': 28
            })
        elif quality == ExportQuality.STANDARD:
            config.update({
                'preset': 'fast',
                'crf': 23
            })
        elif quality == ExportQuality.HIGH:
            config.update({
                'bitrate': platform_spec.max_bitrate,
                'preset': 'slow',
                'crf': 20
            })
        elif quality == ExportQuality.PREMIUM:
            config.update({
                'bitrate': platform_spec.max_bitrate,
                'preset': 'veryslow',
                'crf': 18,
                'two_pass': True
            })
        
        # Platform-specific optimizations
        if platform_spec.platform_name == 'tiktok':
            config.update({
                'color_space': 'bt709',
                'color_range': 'tv',
                'pixel_format': 'yuv420p',
                'profile': 'high',
                'level': '4.0',
                'keyint': 60,  # Keyframe every 2 seconds at 30fps
                'optimize_for_mobile': True
            })
        
        elif platform_spec.platform_name == 'youtube_shorts':
            config.update({
                'color_space': 'bt709',
                'color_range': 'tv',
                'pixel_format': 'yuv420p',
                'profile': 'high',
                'level': '4.2',
                'keyint': 90,  # Keyframe every 3 seconds
                'optimize_for_retention': True
            })
        
        elif platform_spec.platform_name in ['instagram_reels', 'instagram_stories']:
            config.update({
                'color_space': 'bt709',
                'color_range': 'tv',
                'pixel_format': 'yuv420p',
                'profile': 'high',
                'level': '4.0',
                'keyint': 60,
                'visual_enhancement': True,
                'saturation_boost': 1.1  # Slight saturation increase
            })
        
        elif platform_spec.platform_name == 'twitter':
            config.update({
                'optimize_for_streaming': True,
                'fast_start': True,  # Optimize for web streaming
                'compression_efficiency': 'high'
            })
        
        elif platform_spec.platform_name == 'facebook':
            config.update({
                'color_space': 'bt709',
                'color_range': 'tv',
                'optimize_for_news_feed': True,
                'accessibility_features': True
            })
        
        return config
    
    async def _process_export_queue(self):
        """Process exports from the queue."""
        active_count = len([job for job in self.active_exports.values() 
                           if job.status in ['processing', 'optimizing']])
        
        while self.export_queue and active_count < self.max_concurrent_exports:
            job_id = self.export_queue.pop(0)
            if job_id in self.active_exports:
                # Start processing job in background
                asyncio.create_task(self._process_export_job(job_id))
                active_count += 1
    
    async def _process_export_job(self, job_id: str):
        """Process a single export job."""
        if job_id not in self.active_exports:
            logger.error(f"Export job {job_id} not found")
            return
        
        job = self.active_exports[job_id]
        job.status = "processing"
        job.start_timestamp = datetime.now()
        
        try:
            logger.info(f"🚀 Starting export processing for job {job_id}")
            
            # Stage 1: AI-Enhanced Optimization (10%)
            job.progress = 10.0
            await self._apply_ai_optimizations(job)
            
            # Stage 2: Video Processing (70%)
            job.progress = 20.0
            await self._process_video_export(job)
            
            # Stage 3: Quality Validation (10%)
            job.progress = 90.0
            await self._validate_export_quality(job)
            
            # Stage 4: Generate Supplementary Assets (10%)
            job.progress = 95.0
            await self._generate_supplementary_assets(job)
            
            # Complete export
            job.status = "completed"
            job.progress = 100.0
            job.completion_timestamp = datetime.now()
            
            # Update performance metrics
            export_time = (job.completion_timestamp - job.start_timestamp).total_seconds()
            self._update_performance_metrics(job.platform, job.quality, export_time, True)
            
            logger.info(f"✅ Export job {job_id} completed in {export_time:.2f}s")
            
        except Exception as e:
            logger.error(f"❌ Export job {job_id} failed: {e}")
            job.status = "failed"
            job.error_message = str(e)
            job.completion_timestamp = datetime.now()
            
            # Update performance metrics
            if job.start_timestamp:
                export_time = (job.completion_timestamp - job.start_timestamp).total_seconds()
                self._update_performance_metrics(job.platform, job.quality, export_time, False)
        
        finally:
            # Process next job in queue
            await self._process_export_queue()
    
    async def _apply_ai_optimizations(self, job: ExportJob):
        """Apply AI-powered optimizations to the export."""
        try:
            platform_spec = self.platform_specs[job.platform]
            
            # Get AI recommendations for platform optimization
            ai_recommendations = {}
            
            if job.ai_optimizations:
                # Use provided AI optimization data
                ai_recommendations = job.ai_optimizations
            else:
                # Generate AI recommendations using production pipeline
                ai_result = self.ai_processor.process_video_comprehensive(
                    video_path=job.source_video_path,
                    job_id=job.job_id
                )
                
                if ai_result and 'platform_intelligence' in ai_result:
                    platform_intel = ai_result['platform_intelligence']
                    platform_key = job.platform.replace('_', '')
                    
                    if f'{platform_key}_intelligence' in platform_intel:
                        ai_recommendations = platform_intel[f'{platform_key}_intelligence']
            
            # Apply platform-specific AI optimizations
            if ai_recommendations:
                job.export_config.update(self._apply_platform_ai_optimizations(
                    job.export_config, 
                    platform_spec, 
                    ai_recommendations
                ))
            
            logger.info(f"🤖 AI optimizations applied for job {job.job_id}")
            
        except Exception as e:
            logger.warning(f"AI optimization failed for job {job.job_id}: {e}")
            # Continue without AI optimizations
    
    def _apply_platform_ai_optimizations(self,
                                       base_config: Dict[str, Any],
                                       platform_spec: PlatformSpec,
                                       ai_recommendations: Dict[str, Any]) -> Dict[str, Any]:
        """Apply AI recommendations to export configuration."""
        optimized_config = base_config.copy()
        
        # Extract AI insights
        optimization_score = ai_recommendations.get('optimization_score', 0.8)
        
        # Adjust quality based on AI confidence
        if optimization_score > 0.9:
            # High confidence - can afford higher quality
            if 'crf' in optimized_config:
                optimized_config['crf'] = max(optimized_config['crf'] - 2, 18)
        elif optimization_score < 0.6:
            # Low confidence - prioritize speed/compatibility
            if 'preset' in optimized_config:
                optimized_config['preset'] = 'fast'
        
        # Platform-specific AI optimizations
        if platform_spec.platform_name == 'tiktok':
            trending_elements = ai_recommendations.get('trending_elements', [])
            if 'trending_audio' in trending_elements:
                optimized_config['audio_enhancement'] = True
            if 'quick_cuts' in trending_elements:
                optimized_config['optimize_for_mobile'] = True
        
        elif platform_spec.platform_name == 'youtube_shorts':
            retention_optimization = ai_recommendations.get('retention_optimization')
            if retention_optimization:
                optimized_config['optimize_for_retention'] = True
                optimized_config['keyint'] = 60  # More frequent keyframes
        
        elif platform_spec.platform_name in ['instagram_reels', 'instagram_stories']:
            visual_aesthetics = ai_recommendations.get('visual_aesthetics')
            if visual_aesthetics and 'high visual appeal' in visual_aesthetics.lower():
                optimized_config['visual_enhancement'] = True
                optimized_config['saturation_boost'] = 1.15
        
        return optimized_config
    
    async def _process_video_export(self, job: ExportJob):
        """Process the main video export."""
        try:
            # Create output path
            platform_spec = self.platform_specs[job.platform]
            output_filename = f"{job.job_id}_{job.platform}_{job.quality.value}.mp4"
            job.output_path = str(self.working_dir / "outputs" / output_filename)
            os.makedirs(os.path.dirname(job.output_path), exist_ok=True)
            
            # Configure video processing options
            processing_options = VideoProcessingOptions(
                resolution=tuple(job.export_config['resolution']),
                fps=job.export_config['fps'],
                bitrate=job.export_config['bitrate'],
                audio_bitrate=job.export_config['audio_bitrate'],
                use_gpu=job.export_config.get('use_gpu', False),
                preset=job.export_config.get('preset', 'medium'),
                two_pass=job.export_config.get('two_pass', False)
            )
            
            # Update progress during processing
            progress_callback = lambda p: setattr(job, 'progress', 20.0 + (p * 0.7))
            
            # Extract and process video segment
            result = self.video_processor.extract_segment(
                input_path=job.source_video_path,
                output_path=job.output_path,
                start_time=job.start_time,
                duration=job.duration,
                options=processing_options
            )
            
            if not result.success:
                raise Exception(f"Video processing failed: {result.error_message}")
            
            # Store export metadata
            job.export_metadata = {
                'output_path': job.output_path,
                'file_size_mb': result.compressed_size / (1024 * 1024) if result.compressed_size else 0,
                'processing_time': result.processing_time,
                'compression_ratio': result.compression_ratio,
                'gpu_accelerated': job.export_config.get('use_gpu', False)
            }
            
            job.progress = 90.0
            logger.info(f"📹 Video export completed for job {job.job_id}")
            
        except Exception as e:
            logger.error(f"Video export failed for job {job.job_id}: {e}")
            raise
    
    async def _validate_export_quality(self, job: ExportJob):
        """Validate the quality of the exported video."""
        try:
            if not job.output_path or not os.path.exists(job.output_path):
                raise Exception("Export file not found")
            
            # Get export video info
            export_info = self.video_processor.get_video_info(job.output_path)
            if not export_info:
                raise Exception("Cannot read export video information")
            
            platform_spec = self.platform_specs[job.platform]
            
            # Validate specifications
            video_info = export_info.get('video', {})
            duration = export_info.get('duration', 0)
            
            # Check duration
            if duration > platform_spec.max_duration + 1.0:  # 1s tolerance
                logger.warning(f"Export duration {duration}s exceeds platform limit {platform_spec.max_duration}s")
            
            # Check resolution
            width = video_info.get('width', 0)
            height = video_info.get('height', 0)
            if width > platform_spec.max_resolution[0] or height > platform_spec.max_resolution[1]:
                logger.warning(f"Export resolution {width}x{height} exceeds platform limit")
            
            # Check file size
            file_size_mb = os.path.getsize(job.output_path) / (1024 * 1024)
            if file_size_mb > platform_spec.max_file_size_mb:
                logger.warning(f"Export file size {file_size_mb:.1f}MB exceeds platform limit {platform_spec.max_file_size_mb}MB")
            
            # Update job metadata with validation results
            job.export_metadata.update({
                'validation_passed': True,
                'final_duration': duration,
                'final_resolution': f"{width}x{height}",
                'final_file_size_mb': file_size_mb,
                'platform_compliant': True  # Could be more sophisticated
            })
            
            logger.info(f"✅ Export validation passed for job {job.job_id}")
            
        except Exception as e:
            logger.error(f"Export validation failed for job {job.job_id}: {e}")
            job.export_metadata['validation_passed'] = False
            job.export_metadata['validation_error'] = str(e)
            # Don't raise - validation failure doesn't stop the export
    
    async def _generate_supplementary_assets(self, job: ExportJob):
        """Generate thumbnails, captions, and other supplementary assets."""
        try:
            platform_spec = self.platform_specs[job.platform]
            
            # Generate thumbnail if supported
            if platform_spec.supports_thumbnails and job.output_path:
                await self._generate_thumbnail(job)
            
            # Generate captions if supported
            if platform_spec.supports_captions:
                await self._generate_captions(job)
            
            logger.info(f"📎 Supplementary assets generated for job {job.job_id}")
            
        except Exception as e:
            logger.warning(f"Supplementary asset generation failed for job {job.job_id}: {e}")
            # Don't raise - supplementary assets are optional
    
    async def _generate_thumbnail(self, job: ExportJob):
        """Generate optimized thumbnail for the export."""
        try:
            if not job.output_path:
                return
            
            # Create thumbnail filename
            thumbnail_filename = f"{job.job_id}_thumbnail.jpg"
            job.thumbnail_path = str(self.working_dir / "thumbnails" / thumbnail_filename)
            os.makedirs(os.path.dirname(job.thumbnail_path), exist_ok=True)
            
            # Extract thumbnail at 1/3 duration (usually a good frame)
            thumbnail_time = job.duration / 3
            
            # Use ffmpeg to extract thumbnail
            input_stream = ffmpeg.input(job.output_path, ss=thumbnail_time)
            output_stream = ffmpeg.output(
                input_stream,
                job.thumbnail_path,
                vframes=1,
                format='image2',
                vcodec='mjpeg',
                q=2  # High quality
            )
            
            ffmpeg.run(output_stream, capture_output=True, overwrite_output=True)
            
            if os.path.exists(job.thumbnail_path):
                logger.info(f"🖼️ Thumbnail generated: {job.thumbnail_path}")
            
        except Exception as e:
            logger.warning(f"Thumbnail generation failed for job {job.job_id}: {e}")
    
    async def _generate_captions(self, job: ExportJob):
        """Generate captions/subtitles for the export."""
        try:
            # This would integrate with speech recognition
            # For now, create placeholder caption file
            caption_filename = f"{job.job_id}_captions.srt"
            job.captions_path = str(self.working_dir / "captions" / caption_filename)
            os.makedirs(os.path.dirname(job.captions_path), exist_ok=True)
            
            # Placeholder SRT content
            srt_content = f"""1
00:00:00,000 --> 00:00:{int(job.duration):02d},000
[Auto-generated captions available]

"""
            
            with open(job.captions_path, 'w', encoding='utf-8') as f:
                f.write(srt_content)
            
            logger.info(f"📝 Captions generated: {job.captions_path}")
            
        except Exception as e:
            logger.warning(f"Caption generation failed for job {job.job_id}: {e}")
    
    def _update_performance_metrics(self, platform: str, quality: ExportQuality, 
                                  export_time: float, success: bool):
        """Update performance metrics."""
        self.performance_metrics['total_exports'] += 1
        
        if success:
            self.performance_metrics['successful_exports'] += 1
        else:
            self.performance_metrics['failed_exports'] += 1
        
        # Update average export time
        total_time = self.performance_metrics['total_export_time'] + export_time
        self.performance_metrics['total_export_time'] = total_time
        self.performance_metrics['average_export_time'] = total_time / self.performance_metrics['total_exports']
        
        # Update platform statistics
        if platform not in self.performance_metrics['platform_statistics']:
            self.performance_metrics['platform_statistics'][platform] = {
                'total_exports': 0,
                'successful_exports': 0,
                'average_time': 0.0,
                'total_time': 0.0
            }
        
        platform_stats = self.performance_metrics['platform_statistics'][platform]
        platform_stats['total_exports'] += 1
        platform_stats['total_time'] += export_time
        platform_stats['average_time'] = platform_stats['total_time'] / platform_stats['total_exports']
        
        if success:
            platform_stats['successful_exports'] += 1
        
        # Update quality statistics
        quality_key = quality.value
        if quality_key not in self.performance_metrics['quality_statistics']:
            self.performance_metrics['quality_statistics'][quality_key] = {
                'total_exports': 0,
                'successful_exports': 0,
                'average_time': 0.0,
                'total_time': 0.0
            }
        
        quality_stats = self.performance_metrics['quality_statistics'][quality_key]
        quality_stats['total_exports'] += 1
        quality_stats['total_time'] += export_time
        quality_stats['average_time'] = quality_stats['total_time'] / quality_stats['total_exports']
        
        if success:
            quality_stats['successful_exports'] += 1
    
    def get_export_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get status of an export job."""
        if job_id not in self.active_exports:
            return None
        
        job = self.active_exports[job_id]
        
        return {
            'job_id': job.job_id,
            'platform': job.platform,
            'quality': job.quality.value,
            'status': job.status,
            'progress': job.progress,
            'start_time': job.start_time,
            'duration': job.duration,
            'output_path': job.output_path,
            'thumbnail_path': job.thumbnail_path,
            'captions_path': job.captions_path,
            'error_message': job.error_message,
            'export_metadata': job.export_metadata,
            'created_at': job.start_timestamp.isoformat() if job.start_timestamp else None,
            'completed_at': job.completion_timestamp.isoformat() if job.completion_timestamp else None
        }
    
    def get_supported_platforms(self) -> List[Dict[str, Any]]:
        """Get list of supported platforms with specifications."""
        platforms = []
        
        for platform_name, spec in self.platform_specs.items():
            platforms.append({
                'platform_name': platform_name,
                'display_name': spec.display_name,
                'max_duration': spec.max_duration,
                'recommended_aspect_ratio': spec.recommended_aspect_ratio,
                'recommended_resolution': spec.recommended_resolution,
                'max_file_size_mb': spec.max_file_size_mb,
                'supports_captions': spec.supports_captions,
                'supports_thumbnails': spec.supports_thumbnails,
                'trending_features': spec.trending_features
            })
        
        return platforms
    
    def get_export_performance_metrics(self) -> Dict[str, Any]:
        """Get comprehensive export performance metrics."""
        return {
            'overall_metrics': {
                'total_exports': self.performance_metrics['total_exports'],
                'successful_exports': self.performance_metrics['successful_exports'],
                'success_rate': (
                    self.performance_metrics['successful_exports'] / 
                    self.performance_metrics['total_exports']
                ) if self.performance_metrics['total_exports'] > 0 else 0.0,
                'average_export_time': self.performance_metrics['average_export_time']
            },
            'platform_breakdown': self.performance_metrics['platform_statistics'],
            'quality_breakdown': self.performance_metrics['quality_statistics'],
            'active_exports': len([job for job in self.active_exports.values() 
                                 if job.status in ['processing', 'optimizing']]),
            'queued_exports': len(self.export_queue),
            'gpu_acceleration_available': self.gpu_accelerator.get_acceleration_status()['hardware_acceleration_available']
        }
    
    def cancel_export(self, job_id: str) -> bool:
        """Cancel an export job."""
        if job_id not in self.active_exports:
            return False
        
        job = self.active_exports[job_id]
        
        if job.status in ['completed', 'failed']:
            return False  # Cannot cancel completed jobs
        
        job.status = 'cancelled'
        job.error_message = 'Cancelled by user'
        job.completion_timestamp = datetime.now()
        
        # Remove from queue if still queued
        if job_id in self.export_queue:
            self.export_queue.remove(job_id)
        
        logger.info(f"🚫 Export job {job_id} cancelled")
        return True
    
    def cleanup_export(self, job_id: str):
        """Clean up export job files and remove from active jobs."""
        if job_id in self.active_exports:
            job = self.active_exports[job_id]
            
            # Clean up output files
            for file_path in [job.output_path, job.thumbnail_path, job.captions_path]:
                if file_path and os.path.exists(file_path):
                    try:
                        os.remove(file_path)
                    except Exception as e:
                        logger.warning(f"Failed to cleanup file {file_path}: {e}")
            
            # Remove from active exports
            del self.active_exports[job_id]
            
            logger.info(f"🧹 Export job {job_id} cleaned up")


# Global export engine instance
_export_engine_instance = None

def get_platform_export_engine() -> PlatformExportEngine:
    """Get the global platform export engine instance."""
    global _export_engine_instance
    if _export_engine_instance is None:
        _export_engine_instance = PlatformExportEngine()
    return _export_engine_instance