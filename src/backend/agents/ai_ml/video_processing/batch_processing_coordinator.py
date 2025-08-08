"""
Batch Video Processing Coordinator
==================================

Manages batch processing of multiple videos with intelligent queue management,
resource allocation, and priority scheduling for optimal throughput.

Features:
- Intelligent batch job scheduling
- Resource-aware parallel processing
- Priority-based queue management
- Automatic retry and error recovery
- Performance optimization and monitoring
- Real-time batch progress tracking
"""

Designed for scale with enterprise-level batch processing capabilities.
"""

import asyncio
import logging
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import queue

# Internal imports
from .video_processing_pipeline import VideoProcessingPipeline, PipelineStage, ProcessingJob, ProcessingPriority
from .platform_export_engine import PlatformExportEngine, ExportQuality
from .gpu_video_accelerator import GPUVideoAccelerator
from ..orchestration.ai_orchestration_engine import AIOrchestrationEngine

logger = logging.getLogger(__name__)


class BatchStatus(Enum):
    """Batch processing status."""
    CREATED = "created"
    QUEUED = "queued"
    PROCESSING = "processing"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BatchPriority(Enum):
    """Batch processing priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class BatchVideo:
    """Individual video in a batch."""
    video_id: str
    video_path: str
    target_platforms: List[str]
    start_time: float = 0.0
    duration: Optional[float] = None
    processing_options: Dict[str, Any] = field(default_factory=dict)
    
    # Status tracking
    status: str = "pending"
    processing_job_id: Optional[str] = None
    export_job_ids: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    completed_at: Optional[datetime] = None


@dataclass
class BatchJob:
    """Batch processing job configuration."""
    batch_id: str
    user_id: str
    batch_name: str
    description: str
    
    # Videos in batch
    videos: List[BatchVideo]
    
    # Processing configuration
    priority: BatchPriority
    export_quality: ExportQuality
    ai_optimization_enabled: bool
    parallel_processing: bool
    
    # Status tracking
    status: BatchStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # Progress tracking
    total_videos: int = 0
    completed_videos: int = 0
    failed_videos: int = 0
    overall_progress: float = 0.0
    
    # Results
    successful_exports: List[str] = field(default_factory=list)
    failed_exports: List[str] = field(default_factory=list)
    export_summary: Dict[str, Any] = field(default_factory=dict)
    
    # Performance metrics
    estimated_completion_time: Optional[datetime] = None
    actual_processing_time: Optional[float] = None
    resource_usage: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ResourceAllocation:
    """Resource allocation for batch processing."""
    cpu_threads: int
    gpu_slots: int
    memory_limit_gb: float
    max_concurrent_videos: int
    max_concurrent_exports_per_video: int
    priority_weight: float


class BatchProcessingCoordinator:
    """
    Advanced batch processing coordinator for video processing.
    
    Features:
    - Intelligent job scheduling with priority queues
    - Resource-aware processing allocation
    - Real-time progress tracking and notifications
    - Failure recovery and retry mechanisms
    - Performance optimization and load balancing
    - Integration with all video processing systems
    """
    
    def __init__(self, 
                 video_pipeline: Optional[VideoProcessingPipeline] = None,
                 export_engine: Optional[PlatformExportEngine] = None,
                 max_concurrent_batches: int = 3):
        """Initialize batch processing coordinator."""
        
        # Initialize processing components
        self.video_pipeline = video_pipeline or VideoProcessingPipeline()
        self.export_engine = export_engine or PlatformExportEngine()
        self.gpu_accelerator = GPUVideoAccelerator()
        self.ai_orchestrator = AIOrchestrationEngine()
        
        # Batch management
        self.active_batches: Dict[str, BatchJob] = {}
        self.batch_queue: Dict[BatchPriority, List[str]] = {
            priority: [] for priority in BatchPriority
        }
        self.max_concurrent_batches = max_concurrent_batches
        
        # Resource management
        self.resource_allocations = self._initialize_resource_allocations()
        self.current_resource_usage = {
            'cpu_threads_used': 0,
            'gpu_slots_used': 0,
            'memory_used_gb': 0.0,
            'active_video_jobs': 0,
            'active_export_jobs': 0
        }
        
        # Performance tracking
        self.performance_metrics = {
            'total_batches_processed': 0,
            'successful_batches': 0,
            'failed_batches': 0,
            'total_videos_processed': 0,
            'average_batch_processing_time': 0.0,
            'throughput_videos_per_hour': 0.0,
            'resource_efficiency': 0.0,
            'batch_statistics': {}
        }
        
        # Event system for progress tracking
        self.progress_callbacks: Dict[str, List[Callable]] = {}
        self.batch_event_handlers: Dict[str, Callable] = {}
        
        # Processing executor
        self.processing_executor = ThreadPoolExecutor(max_workers=max_concurrent_batches)
        self.coordination_thread = None
        self.coordination_active = False
        
        # Start coordination thread
        self._start_coordination()
        
        logger.info(f"Batch Processing Coordinator initialized")
        logger.info(f"Max concurrent batches: {max_concurrent_batches}")
        logger.info(f"GPU acceleration: {'Available' if self.gpu_accelerator.get_acceleration_status()['hardware_acceleration_available'] else 'CPU only'}")
    
    def _initialize_resource_allocations(self) -> Dict[BatchPriority, ResourceAllocation]:
        """Initialize resource allocation strategies by priority."""
        
        # Get system capabilities
        gpu_status = self.gpu_accelerator.get_acceleration_status()
        gpu_available = gpu_status['hardware_acceleration_available']
        gpu_count = gpu_status['gpu_count']
        
        # Base resource allocation
        base_cpu_threads = min(8, max(2, self.processing_executor._max_workers * 2))
        base_gpu_slots = max(1, gpu_count) if gpu_available else 0
        base_memory_gb = 4.0
        
        return {
            BatchPriority.LOW: ResourceAllocation(
                cpu_threads=max(1, base_cpu_threads // 4),
                gpu_slots=max(0, base_gpu_slots // 4),
                memory_limit_gb=base_memory_gb * 0.5,
                max_concurrent_videos=1,
                max_concurrent_exports_per_video=1,
                priority_weight=0.25
            ),
            BatchPriority.NORMAL: ResourceAllocation(
                cpu_threads=base_cpu_threads // 2,
                gpu_slots=max(0, base_gpu_slots // 2),
                memory_limit_gb=base_memory_gb * 0.75,
                max_concurrent_videos=2,
                max_concurrent_exports_per_video=2,
                priority_weight=0.5
            ),
            BatchPriority.HIGH: ResourceAllocation(
                cpu_threads=base_cpu_threads * 3 // 4,
                gpu_slots=max(0, base_gpu_slots * 3 // 4),
                memory_limit_gb=base_memory_gb * 1.0,
                max_concurrent_videos=3,
                max_concurrent_exports_per_video=3,
                priority_weight=0.75
            ),
            BatchPriority.URGENT: ResourceAllocation(
                cpu_threads=base_cpu_threads,
                gpu_slots=base_gpu_slots,
                memory_limit_gb=base_memory_gb * 1.5,
                max_concurrent_videos=4,
                max_concurrent_exports_per_video=4,
                priority_weight=1.0
            )
        }
    
    def _start_coordination(self):
        """Start the batch coordination thread."""
        self.coordination_active = True
        self.coordination_thread = threading.Thread(
            target=self._coordination_loop,
            daemon=True,
            name="BatchCoordinator"
        )
        self.coordination_thread.start()
        logger.info("Batch coordination thread started")
    
    def _coordination_loop(self):
        """Main coordination loop for batch processing."""
        while self.coordination_active:
            try:
                # Process batch queue
                self._process_batch_queue()
                
                # Update progress for active batches
                self._update_batch_progress()
                
                # Monitor resource usage
                self._monitor_resource_usage()
                
                # Clean up completed batches
                self._cleanup_completed_batches()
                
                # Sleep before next cycle
                time.sleep(1.0)
                
            except Exception as e:
                logger.error(f"Error in coordination loop: {e}")
                time.sleep(5.0)  # Longer sleep on error
    
    async def create_batch(self,
                          user_id: str,
                          batch_name: str,
                          video_configs: List[Dict[str, Any]],
                          priority: BatchPriority = BatchPriority.NORMAL,
                          export_quality: ExportQuality = ExportQuality.STANDARD,
                          ai_optimization: bool = True,
                          parallel_processing: bool = True,
                          description: str = "") -> str:
        """
        Create a new batch processing job.
        
        Args:
            user_id: ID of the user creating the batch
            batch_name: Name for the batch
            video_configs: List of video configuration dictionaries
            priority: Processing priority level
            export_quality: Export quality setting
            ai_optimization: Enable AI optimization
            parallel_processing: Enable parallel processing
            description: Optional batch description
            
        Returns:
            Batch ID for tracking
        """
        batch_id = f"batch_{uuid.uuid4().hex[:12]}"
        
        # Create batch videos
        videos = []
        for i, config in enumerate(video_configs):
            video = BatchVideo(
                video_id=config.get('video_id', f"{batch_id}_video_{i}"),
                video_path=config['video_path'],
                target_platforms=config.get('target_platforms', ['tiktok']),
                start_time=config.get('start_time', 0.0),
                duration=config.get('duration'),
                processing_options=config.get('processing_options', {})
            )
            videos.append(video)
        
        # Validate all video files exist
        missing_files = [v.video_path for v in videos if not Path(v.video_path).exists()]
        if missing_files:
            raise FileNotFoundError(f"Video files not found: {missing_files}")
        
        # Create batch job
        batch = BatchJob(
            batch_id=batch_id,
            user_id=user_id,
            batch_name=batch_name,
            description=description,
            videos=videos,
            priority=priority,
            export_quality=export_quality,
            ai_optimization_enabled=ai_optimization,
            parallel_processing=parallel_processing,
            status=BatchStatus.CREATED,
            created_at=datetime.now(),
            total_videos=len(videos)
        )
        
        # Add to active batches and queue
        self.active_batches[batch_id] = batch
        self.batch_queue[priority].append(batch_id)
        
        # Estimate completion time
        batch.estimated_completion_time = self._estimate_batch_completion_time(batch)
        
        logger.info(f"📦 Batch {batch_id} created with {len(videos)} videos")
        logger.info(f"Priority: {priority.value}, Quality: {export_quality.value}")
        logger.info(f"Estimated completion: {batch.estimated_completion_time}")
        
        return batch_id
    
    def _estimate_batch_completion_time(self, batch: BatchJob) -> datetime:
        """Estimate batch completion time based on videos and system load."""
        
        # Get resource allocation for this batch priority
        allocation = self.resource_allocations[batch.priority]
        
        # Estimate processing time per video
        total_estimated_time = 0.0
        
        for video in batch.videos:
            # Get video duration (estimate if not provided)
            duration = video.duration or 60.0  # Default estimate
            
            # Base processing time estimate
            video_processing_time = duration * 2.0  # 2x real-time base estimate
            
            # Adjust for GPU acceleration
            if self.gpu_accelerator.get_acceleration_status()['hardware_acceleration_available']:
                video_processing_time *= 0.4  # GPU speedup
            
            # Adjust for AI optimization
            if batch.ai_optimization_enabled:
                video_processing_time *= 1.3  # AI processing overhead
            
            # Adjust for export count
            export_time_per_platform = duration * 0.5  # Export time estimate
            total_export_time = len(video.target_platforms) * export_time_per_platform
            
            video_total_time = video_processing_time + total_export_time
            total_estimated_time += video_total_time
        
        # Adjust for parallel processing
        if batch.parallel_processing:
            parallelism_factor = min(allocation.max_concurrent_videos, len(batch.videos))
            total_estimated_time /= parallelism_factor
        
        # Add system load factor
        active_batches = len([b for b in self.active_batches.values() 
                            if b.status == BatchStatus.PROCESSING])
        load_factor = 1.0 + (active_batches * 0.2)  # 20% slowdown per active batch
        total_estimated_time *= load_factor
        
        # Add buffer time (20%)
        total_estimated_time *= 1.2
        
        return datetime.now() + timedelta(seconds=total_estimated_time)
    
    def _process_batch_queue(self):
        """Process batches from priority queues."""
        active_processing = len([b for b in self.active_batches.values() 
                               if b.status == BatchStatus.PROCESSING])
        
        if active_processing >= self.max_concurrent_batches:
            return  # At capacity
        
        # Process by priority (URGENT first, then HIGH, NORMAL, LOW)
        for priority in [BatchPriority.URGENT, BatchPriority.HIGH, 
                        BatchPriority.NORMAL, BatchPriority.LOW]:
            
            queue_list = self.batch_queue[priority]
            
            while queue_list and active_processing < self.max_concurrent_batches:
                batch_id = queue_list.pop(0)
                
                if batch_id in self.active_batches:
                    batch = self.active_batches[batch_id]
                    
                    if batch.status == BatchStatus.CREATED:
                        # Check resource availability
                        if self._can_allocate_resources(batch):
                            # Start processing batch
                            self._start_batch_processing(batch_id)
                            active_processing += 1
                        else:
                            # Re-queue if resources not available
                            queue_list.append(batch_id)
                            break
    
    def _can_allocate_resources(self, batch: BatchJob) -> bool:
        """Check if resources are available for batch processing."""
        allocation = self.resource_allocations[batch.priority]
        current = self.current_resource_usage
        
        # Check CPU threads
        if current['cpu_threads_used'] + allocation.cpu_threads > self.processing_executor._max_workers * 2:
            return False
        
        # Check GPU slots
        gpu_status = self.gpu_accelerator.get_acceleration_status()
        max_gpu_slots = gpu_status['gpu_count'] if gpu_status['hardware_acceleration_available'] else 0
        if current['gpu_slots_used'] + allocation.gpu_slots > max_gpu_slots:
            return False
        
        # Check memory (simplified check)
        if current['memory_used_gb'] + allocation.memory_limit_gb > 16.0:  # Assume 16GB limit
            return False
        
        return True
    
    def _start_batch_processing(self, batch_id: str):
        """Start processing a batch."""
        if batch_id not in self.active_batches:
            return
        
        batch = self.active_batches[batch_id]
        batch.status = BatchStatus.PROCESSING
        batch.started_at = datetime.now()
        
        # Allocate resources
        allocation = self.resource_allocations[batch.priority]
        self.current_resource_usage['cpu_threads_used'] += allocation.cpu_threads
        self.current_resource_usage['gpu_slots_used'] += allocation.gpu_slots
        self.current_resource_usage['memory_used_gb'] += allocation.memory_limit_gb
        
        # Submit batch processing to executor
        future = self.processing_executor.submit(self._process_batch, batch_id)
        
        logger.info(f"🚀 Started processing batch {batch_id} ({batch.batch_name})")
        logger.info(f"Videos: {batch.total_videos}, Priority: {batch.priority.value}")
        
        # Notify callbacks
        self._notify_batch_progress(batch_id, "started", 0.0)
    
    def _process_batch(self, batch_id: str):
        """Process all videos in a batch."""
        if batch_id not in self.active_batches:
            return
        
        batch = self.active_batches[batch_id]
        start_time = time.time()
        
        try:
            allocation = self.resource_allocations[batch.priority]
            
            # Process videos
            if batch.parallel_processing:
                self._process_batch_parallel(batch, allocation)
            else:
                self._process_batch_sequential(batch)
            
            # Calculate final statistics
            processing_time = time.time() - start_time
            batch.actual_processing_time = processing_time
            
            # Update batch status
            if batch.failed_videos == 0:
                batch.status = BatchStatus.COMPLETED
                batch.overall_progress = 100.0
            elif batch.completed_videos > 0:
                batch.status = BatchStatus.COMPLETED  # Partial success
                batch.overall_progress = 100.0
            else:
                batch.status = BatchStatus.FAILED
                batch.overall_progress = 0.0
            
            batch.completed_at = datetime.now()
            
            # Update performance metrics
            self._update_performance_metrics(batch, processing_time, batch.status == BatchStatus.COMPLETED)
            
            logger.info(f"✅ Batch {batch_id} processing completed in {processing_time:.2f}s")
            logger.info(f"Results: {batch.completed_videos} success, {batch.failed_videos} failed")
            
            # Notify completion
            self._notify_batch_progress(batch_id, "completed", 100.0)
            
        except Exception as e:
            logger.error(f"❌ Batch {batch_id} processing failed: {e}")
            batch.status = BatchStatus.FAILED
            batch.completed_at = datetime.now()
            batch.actual_processing_time = time.time() - start_time
            
            # Update performance metrics
            self._update_performance_metrics(batch, batch.actual_processing_time, False)
            
            # Notify failure
            self._notify_batch_progress(batch_id, "failed", batch.overall_progress)
        
        finally:
            # Release resources
            allocation = self.resource_allocations[batch.priority]
            self.current_resource_usage['cpu_threads_used'] -= allocation.cpu_threads
            self.current_resource_usage['gpu_slots_used'] -= allocation.gpu_slots
            self.current_resource_usage['memory_used_gb'] -= allocation.memory_limit_gb
    
    def _process_batch_parallel(self, batch: BatchJob, allocation: ResourceAllocation):
        """Process batch videos in parallel."""
        max_concurrent = min(allocation.max_concurrent_videos, len(batch.videos))
        
        # Create semaphore to limit concurrent processing
        semaphore = threading.Semaphore(max_concurrent)
        
        # Process videos with thread pool
        with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            # Submit all video processing tasks
            future_to_video = {}
            
            for video in batch.videos:
                future = executor.submit(self._process_batch_video, batch, video, semaphore)
                future_to_video[future] = video
            
            # Wait for completion and handle results
            for future in as_completed(future_to_video):
                video = future_to_video[future]
                
                try:
                    success = future.result()
                    if success:
                        batch.completed_videos += 1
                        video.status = "completed"
                        video.completed_at = datetime.now()
                    else:
                        batch.failed_videos += 1
                        video.status = "failed"
                        video.completed_at = datetime.now()
                        
                except Exception as e:
                    logger.error(f"Error processing video {video.video_id}: {e}")
                    batch.failed_videos += 1
                    video.status = "failed"
                    video.error_message = str(e)
                    video.completed_at = datetime.now()
                
                # Update progress
                total_processed = batch.completed_videos + batch.failed_videos
                batch.overall_progress = (total_processed / batch.total_videos) * 100.0
                
                # Notify progress
                self._notify_batch_progress(batch.batch_id, "processing", batch.overall_progress)
    
    def _process_batch_sequential(self, batch: BatchJob):
        """Process batch videos sequentially."""
        for i, video in enumerate(batch.videos):
            try:
                success = self._process_batch_video(batch, video, None)
                
                if success:
                    batch.completed_videos += 1
                    video.status = "completed"
                else:
                    batch.failed_videos += 1
                    video.status = "failed"
                
                video.completed_at = datetime.now()
                
            except Exception as e:
                logger.error(f"Error processing video {video.video_id}: {e}")
                batch.failed_videos += 1
                video.status = "failed"
                video.error_message = str(e)
                video.completed_at = datetime.now()
            
            # Update progress
            batch.overall_progress = ((i + 1) / batch.total_videos) * 100.0
            
            # Notify progress
            self._notify_batch_progress(batch.batch_id, "processing", batch.overall_progress)
    
    def _process_batch_video(self, batch: BatchJob, video: BatchVideo, semaphore: Optional[threading.Semaphore]) -> bool:
        """Process a single video in the batch."""
        if semaphore:
            semaphore.acquire()
        
        try:
            video.status = "processing"
            
            # Submit video to processing pipeline
            job_id = asyncio.run(self.video_pipeline.submit_video_for_processing(
                user_id=batch.user_id,
                video_path=video.video_path,
                target_platforms=video.target_platforms,
                processing_options=video.processing_options,
                priority=ProcessingPriority.HIGH if batch.priority == BatchPriority.URGENT else ProcessingPriority.MEDIUM
            ))
            
            video.processing_job_id = job_id
            
            # Wait for processing to complete
            success = self._wait_for_video_processing(job_id)
            
            if success:
                # Create exports for each platform
                export_success = self._create_video_exports(batch, video, job_id)
                return export_success
            else:
                return False
                
        except Exception as e:
            logger.error(f"Error in batch video processing: {e}")
            video.error_message = str(e)
            return False
            
        finally:
            if semaphore:
                semaphore.release()
    
    def _wait_for_video_processing(self, job_id: str, timeout: float = 1800.0) -> bool:
        """Wait for video processing to complete."""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            status = self.video_pipeline.get_job_status(job_id)
            
            if not status:
                logger.error(f"Job {job_id} not found")
                return False
            
            if status['stage'] == PipelineStage.COMPLETED.value:
                return True
            elif status['stage'] == PipelineStage.FAILED.value:
                logger.error(f"Job {job_id} failed: {status.get('error_message', 'Unknown error')}")
                return False
            
            time.sleep(2.0)  # Check every 2 seconds
        
        logger.error(f"Job {job_id} timed out after {timeout}s")
        return False
    
    def _create_video_exports(self, batch: BatchJob, video: BatchVideo, processing_job_id: str) -> bool:
        """Create platform exports for a processed video."""
        try:
            # Get processing results
            processing_status = self.video_pipeline.get_job_status(processing_job_id)
            
            if not processing_status or processing_status['stage'] != PipelineStage.COMPLETED.value:
                return False
            
            # Get clip information from processing results
            # This would normally come from the processing pipeline results
            clip_info = {
                'start_time': video.start_time,
                'duration': video.duration or 30.0  # Default duration
            }
            
            # Create exports for each platform
            export_jobs = []
            
            for platform in video.target_platforms:
                try:
                    export_job_id = asyncio.run(self.export_engine.create_platform_export(
                        source_video_path=video.video_path,
                        platform=platform,
                        start_time=clip_info['start_time'],
                        duration=clip_info['duration'],
                        quality=batch.export_quality,
                        ai_optimizations={}  # Could be populated from processing results
                    ))
                    
                    export_jobs.append(export_job_id)
                    video.export_job_ids.append(export_job_id)
                    
                except Exception as e:
                    logger.error(f"Failed to create export for {platform}: {e}")
                    batch.failed_exports.append(f"{video.video_id}_{platform}")
            
            # Wait for all exports to complete
            all_exports_success = True
            for export_job_id in export_jobs:
                if not self._wait_for_export_completion(export_job_id):
                    all_exports_success = False
            
            if all_exports_success:
                batch.successful_exports.extend([f"{video.video_id}_{p}" for p in video.target_platforms])
            
            return all_exports_success
            
        except Exception as e:
            logger.error(f"Error creating exports for video {video.video_id}: {e}")
            return False
    
    def _wait_for_export_completion(self, export_job_id: str, timeout: float = 600.0) -> bool:
        """Wait for export to complete."""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            status = self.export_engine.get_export_status(export_job_id)
            
            if not status:
                logger.error(f"Export job {export_job_id} not found")
                return False
            
            if status['status'] == 'completed':
                return True
            elif status['status'] == 'failed':
                logger.error(f"Export job {export_job_id} failed: {status.get('error_message', 'Unknown error')}")
                return False
            
            time.sleep(1.0)  # Check every second for exports (faster than video processing)
        
        logger.error(f"Export job {export_job_id} timed out after {timeout}s")
        return False
    
    def _update_batch_progress(self):
        """Update progress for all active batches."""
        for batch_id, batch in self.active_batches.items():
            if batch.status == BatchStatus.PROCESSING:
                # Progress is updated during processing
                # This could include more sophisticated progress calculation
                pass
    
    def _monitor_resource_usage(self):
        """Monitor current resource usage."""
        # Update GPU utilization
        gpu_stats = self.gpu_accelerator.monitor_gpu_usage()
        self.current_resource_usage['gpu_utilization'] = gpu_stats.get('gpu_utilization', 0.0)
        
        # Count active jobs
        active_video_jobs = len([b for b in self.active_batches.values() 
                               if b.status == BatchStatus.PROCESSING])
        
        active_export_jobs = sum(len(v.export_job_ids) for b in self.active_batches.values() 
                               for v in b.videos if v.status == "processing")
        
        self.current_resource_usage['active_video_jobs'] = active_video_jobs
        self.current_resource_usage['active_export_jobs'] = active_export_jobs
    
    def _cleanup_completed_batches(self):
        """Clean up old completed batches."""
        # Keep completed batches for 24 hours, then clean up
        cutoff_time = datetime.now() - timedelta(hours=24)
        
        to_cleanup = []
        for batch_id, batch in self.active_batches.items():
            if (batch.status in [BatchStatus.COMPLETED, BatchStatus.FAILED, BatchStatus.CANCELLED] and
                batch.completed_at and batch.completed_at < cutoff_time):
                to_cleanup.append(batch_id)
        
        for batch_id in to_cleanup:
            del self.active_batches[batch_id]
            logger.info(f"🧹 Cleaned up old batch {batch_id}")
    
    def _update_performance_metrics(self, batch: BatchJob, processing_time: float, success: bool):
        """Update performance metrics."""
        self.performance_metrics['total_batches_processed'] += 1
        self.performance_metrics['total_videos_processed'] += batch.total_videos
        
        if success:
            self.performance_metrics['successful_batches'] += 1
        else:
            self.performance_metrics['failed_batches'] += 1
        
        # Update average batch processing time
        total_batches = self.performance_metrics['total_batches_processed']
        current_avg = self.performance_metrics['average_batch_processing_time']
        self.performance_metrics['average_batch_processing_time'] = (
            (current_avg * (total_batches - 1) + processing_time) / total_batches
        )
        
        # Calculate throughput
        total_time_hours = sum(b.actual_processing_time or 0 for b in self.active_batches.values()) / 3600.0
        if total_time_hours > 0:
            self.performance_metrics['throughput_videos_per_hour'] = (
                self.performance_metrics['total_videos_processed'] / total_time_hours
            )
    
    def _notify_batch_progress(self, batch_id: str, event_type: str, progress: float):
        """Notify progress callbacks."""
        if batch_id in self.progress_callbacks:
            for callback in self.progress_callbacks[batch_id]:
                try:
                    callback(batch_id, event_type, progress)
                except Exception as e:
                    logger.error(f"Error in progress callback: {e}")
    
    def register_progress_callback(self, batch_id: str, callback: Callable):
        """Register a progress callback for a batch."""
        if batch_id not in self.progress_callbacks:
            self.progress_callbacks[batch_id] = []
        self.progress_callbacks[batch_id].append(callback)
    
    def get_batch_status(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed status of a batch."""
        if batch_id not in self.active_batches:
            return None
        
        batch = self.active_batches[batch_id]
        
        return {
            'batch_id': batch_id,
            'batch_name': batch.batch_name,
            'user_id': batch.user_id,
            'status': batch.status.value,
            'priority': batch.priority.value,
            'created_at': batch.created_at.isoformat(),
            'started_at': batch.started_at.isoformat() if batch.started_at else None,
            'completed_at': batch.completed_at.isoformat() if batch.completed_at else None,
            'estimated_completion': batch.estimated_completion_time.isoformat() if batch.estimated_completion_time else None,
            'progress': {
                'overall_progress': batch.overall_progress,
                'total_videos': batch.total_videos,
                'completed_videos': batch.completed_videos,
                'failed_videos': batch.failed_videos,
                'successful_exports': len(batch.successful_exports),
                'failed_exports': len(batch.failed_exports)
            },
            'videos': [
                {
                    'video_id': v.video_id,
                    'status': v.status,
                    'target_platforms': v.target_platforms,
                    'processing_job_id': v.processing_job_id,
                    'export_job_ids': v.export_job_ids,
                    'error_message': v.error_message,
                    'completed_at': v.completed_at.isoformat() if v.completed_at else None
                }
                for v in batch.videos
            ],
            'performance': {
                'actual_processing_time': batch.actual_processing_time,
                'resource_usage': batch.resource_usage
            }
        }
    
    def get_all_batch_statuses(self) -> List[Dict[str, Any]]:
        """Get status of all active batches."""
        return [self.get_batch_status(batch_id) for batch_id in self.active_batches.keys()]
    
    def cancel_batch(self, batch_id: str) -> bool:
        """Cancel a batch."""
        if batch_id not in self.active_batches:
            return False
        
        batch = self.active_batches[batch_id]
        
        if batch.status in [BatchStatus.COMPLETED, BatchStatus.FAILED]:
            return False  # Cannot cancel completed batches
        
        batch.status = BatchStatus.CANCELLED
        batch.completed_at = datetime.now()
        
        # Cancel individual video processing jobs
        for video in batch.videos:
            if video.processing_job_id:
                self.video_pipeline.cancel_job(video.processing_job_id)
            
            for export_job_id in video.export_job_ids:
                self.export_engine.cancel_export(export_job_id)
        
        # Remove from queue if still queued
        for priority_queue in self.batch_queue.values():
            if batch_id in priority_queue:
                priority_queue.remove(batch_id)
        
        logger.info(f"🚫 Batch {batch_id} cancelled")
        return True
    
    def pause_batch(self, batch_id: str) -> bool:
        """Pause a batch (not fully implemented - would require more complex job control)."""
        if batch_id not in self.active_batches:
            return False
        
        batch = self.active_batches[batch_id]
        
        if batch.status == BatchStatus.PROCESSING:
            batch.status = BatchStatus.PAUSED
            logger.info(f"⏸️ Batch {batch_id} paused")
            return True
        
        return False
    
    def resume_batch(self, batch_id: str) -> bool:
        """Resume a paused batch."""
        if batch_id not in self.active_batches:
            return False
        
        batch = self.active_batches[batch_id]
        
        if batch.status == BatchStatus.PAUSED:
            batch.status = BatchStatus.QUEUED
            # Re-add to appropriate priority queue
            self.batch_queue[batch.priority].append(batch_id)
            logger.info(f"▶️ Batch {batch_id} resumed")
            return True
        
        return False
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get comprehensive performance metrics."""
        return {
            'batch_statistics': self.performance_metrics,
            'resource_utilization': self.current_resource_usage,
            'queue_status': {
                priority.value: len(queue) for priority, queue in self.batch_queue.items()
            },
            'active_batches': len([b for b in self.active_batches.values() 
                                 if b.status == BatchStatus.PROCESSING]),
            'system_capabilities': {
                'max_concurrent_batches': self.max_concurrent_batches,
                'gpu_acceleration_available': self.gpu_accelerator.get_acceleration_status()['hardware_acceleration_available'],
                'resource_allocations': {
                    priority.value: {
                        'cpu_threads': alloc.cpu_threads,
                        'gpu_slots': alloc.gpu_slots,
                        'max_concurrent_videos': alloc.max_concurrent_videos
                    }
                    for priority, alloc in self.resource_allocations.items()
                }
            }
        }
    
    def cleanup(self):
        """Cleanup coordinator resources."""
        logger.info("Cleaning up Batch Processing Coordinator...")
        
        # Stop coordination thread
        self.coordination_active = False
        if self.coordination_thread and self.coordination_thread.is_alive():
            self.coordination_thread.join(timeout=5.0)
        
        # Shutdown executor
        self.processing_executor.shutdown(wait=True)
        
        logger.info("Batch Processing Coordinator cleanup completed")


# Global coordinator instance
_coordinator_instance = None

def get_batch_processing_coordinator() -> BatchProcessingCoordinator:
    """Get the global batch processing coordinator instance."""
    global _coordinator_instance
    if _coordinator_instance is None:
        _coordinator_instance = BatchProcessingCoordinator()
    return _coordinator_instance