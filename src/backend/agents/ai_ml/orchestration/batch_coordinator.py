"""
Batch Coordinator for AI Orchestration Engine
==============================================

Manages concurrent processing of multiple videos through all AI systems
with intelligent resource allocation and failure isolation.
"""

import asyncio
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import json
import uuid

from .ai_orchestration_engine import ProcessingRequest, ProcessingResult, AISystemType, ProcessingPriority


logger = logging.getLogger(__name__)


class BatchProcessingMode(Enum):
    """Batch processing modes."""
    SEQUENTIAL = "sequential"
    CONCURRENT = "concurrent"
    ADAPTIVE = "adaptive"


@dataclass
class BatchVideo:
    """Individual video in a batch."""
    video_id: str
    video_path: str
    processing_order: int
    priority: ProcessingPriority
    status: str = "queued"
    progress: float = 0.0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None
    processing_result: Optional[ProcessingResult] = None
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class BatchJob:
    """Batch processing job configuration."""
    batch_id: str
    batch_name: str
    videos: List[BatchVideo]
    processing_mode: BatchProcessingMode
    concurrent_limit: int
    systems_required: List[AISystemType]
    user_preferences: Dict[str, Any]
    processing_config: Dict[str, Any]
    
    # Status tracking
    status: str = "queued"
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # Progress tracking
    total_videos: int = field(init=False)
    completed_videos: int = 0
    failed_videos: int = 0
    processing_videos: int = 0
    overall_progress: float = 0.0
    
    def __post_init__(self):
        self.total_videos = len(self.videos)


class BatchCoordinator:
    """
    Coordinates batch processing of multiple videos through AI systems.
    
    Features:
    - Concurrent processing with configurable limits
    - Individual video failure isolation
    - Resource-aware allocation
    - Progress tracking and reporting
    - Automatic retry logic
    """
    
    def __init__(self, orchestration_engine, max_concurrent_batches=2):
        self.orchestration_engine = orchestration_engine
        self.max_concurrent_batches = max_concurrent_batches
        
        # Batch tracking
        self.active_batches: Dict[str, BatchJob] = {}
        self.batch_queue: List[BatchJob] = []
        self.processing_lock = asyncio.Lock()
        
        # Resource management
        self.resource_allocator = None  # Will be set from resource_allocator.py
        self.concurrent_video_limit = 5  # Global limit across all batches
        self.currently_processing_videos = 0
        
        # Progress reporting
        self.progress_callbacks: Dict[str, callable] = {}
        
        # Performance metrics
        self.batch_metrics: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Batch Coordinator initialized")
    
    async def create_batch_job(
        self,
        batch_name: str,
        video_data: List[Dict[str, Any]],
        processing_config: Dict[str, Any],
        user_preferences: Dict[str, Any] = None
    ) -> str:
        """
        Create a new batch processing job.
        
        Args:
            batch_name: Name for the batch job
            video_data: List of video information dictionaries
            processing_config: Processing configuration
            user_preferences: User preferences and settings
            
        Returns:
            Batch job ID
        """
        try:
            batch_id = str(uuid.uuid4())
            
            # Create batch videos
            videos = []
            for i, video_info in enumerate(video_data):
                batch_video = BatchVideo(
                    video_id=video_info.get('id', f'video_{i}'),
                    video_path=video_info.get('file_path', video_info.get('video_path')),
                    processing_order=i + 1,
                    priority=ProcessingPriority(processing_config.get('priority', 'MEDIUM'))
                )
                videos.append(batch_video)
            
            # Determine processing mode
            processing_mode = BatchProcessingMode.CONCURRENT
            if processing_config.get('sequential_processing'):
                processing_mode = BatchProcessingMode.SEQUENTIAL
            elif processing_config.get('adaptive_processing'):
                processing_mode = BatchProcessingMode.ADAPTIVE
            
            # Determine required systems
            systems_required = self._determine_required_systems(processing_config)
            
            # Create batch job
            batch_job = BatchJob(
                batch_id=batch_id,
                batch_name=batch_name,
                videos=videos,
                processing_mode=processing_mode,
                concurrent_limit=processing_config.get('concurrent_limit', 3),
                systems_required=systems_required,
                user_preferences=user_preferences or {},
                processing_config=processing_config
            )
            
            # Add to queue
            self.batch_queue.append(batch_job)
            
            logger.info(f"Created batch job {batch_id} with {len(videos)} videos")
            return batch_id
            
        except Exception as e:
            logger.error(f"Failed to create batch job: {e}")
            raise
    
    async def start_batch_processing(self, batch_id: str) -> bool:
        """
        Start processing a batch job.
        
        Args:
            batch_id: ID of the batch to process
            
        Returns:
            True if started successfully, False otherwise
        """
        try:
            # Find batch job
            batch_job = None
            for i, batch in enumerate(self.batch_queue):
                if batch.batch_id == batch_id:
                    batch_job = self.batch_queue.pop(i)
                    break
            
            if not batch_job:
                logger.error(f"Batch job {batch_id} not found in queue")
                return False
            
            # Check if we can start this batch
            if len(self.active_batches) >= self.max_concurrent_batches:
                logger.warning(f"Maximum concurrent batches reached, queueing batch {batch_id}")
                self.batch_queue.insert(0, batch_job)  # Put back at front
                return False
            
            # Start processing
            batch_job.status = "processing"
            batch_job.started_at = datetime.now()
            self.active_batches[batch_id] = batch_job
            
            # Initialize metrics tracking
            self.batch_metrics[batch_id] = {
                'start_time': time.time(),
                'videos_processed': 0,
                'total_processing_time': 0.0,
                'system_utilization': {},
                'error_count': 0
            }
            
            # Start processing task
            asyncio.create_task(self._process_batch(batch_job))
            
            logger.info(f"Started batch processing for {batch_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start batch processing for {batch_id}: {e}")
            return False
    
    async def _process_batch(self, batch_job: BatchJob):
        """Process all videos in a batch job."""
        try:
            logger.info(f"Processing batch {batch_job.batch_id} with {batch_job.total_videos} videos")
            
            if batch_job.processing_mode == BatchProcessingMode.SEQUENTIAL:
                await self._process_sequential(batch_job)
            elif batch_job.processing_mode == BatchProcessingMode.CONCURRENT:
                await self._process_concurrent(batch_job)
            else:  # ADAPTIVE
                await self._process_adaptive(batch_job)
                
        except Exception as e:
            logger.error(f"Batch processing failed for {batch_job.batch_id}: {e}")
            batch_job.status = "failed"
        finally:
            await self._complete_batch(batch_job)
    
    async def _process_sequential(self, batch_job: BatchJob):
        """Process videos sequentially."""
        for video in batch_job.videos:
            if batch_job.status == "cancelled":
                break
                
            await self._process_single_video(batch_job, video)
            await self._update_batch_progress(batch_job)
    
    async def _process_concurrent(self, batch_job: BatchJob):
        """Process videos concurrently with limit."""
        semaphore = asyncio.Semaphore(batch_job.concurrent_limit)
        
        async def process_with_semaphore(video):
            async with semaphore:
                await self._process_single_video(batch_job, video)
                await self._update_batch_progress(batch_job)
        
        # Create tasks for all videos
        tasks = [process_with_semaphore(video) for video in batch_job.videos]
        
        # Wait for all to complete
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _process_adaptive(self, batch_job: BatchJob):
        """Process videos with adaptive concurrency based on system load."""
        # Start with conservative concurrency
        current_limit = min(2, batch_job.concurrent_limit)
        semaphore = asyncio.Semaphore(current_limit)
        
        # Monitor system performance and adjust
        async def adaptive_processor(video):
            async with semaphore:
                start_time = time.time()
                await self._process_single_video(batch_job, video)
                processing_time = time.time() - start_time
                
                # Adjust concurrency based on performance
                if processing_time < 30:  # Fast processing
                    if current_limit < batch_job.concurrent_limit:
                        current_limit = min(current_limit + 1, batch_job.concurrent_limit)
                        semaphore = asyncio.Semaphore(current_limit)
                elif processing_time > 120:  # Slow processing
                    if current_limit > 1:
                        current_limit = max(current_limit - 1, 1)
                        semaphore = asyncio.Semaphore(current_limit)
                
                await self._update_batch_progress(batch_job)
        
        # Create tasks
        tasks = [adaptive_processor(video) for video in batch_job.videos]
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _process_single_video(self, batch_job: BatchJob, video: BatchVideo):
        """Process a single video with retry logic and failure isolation."""
        try:
            # Check global concurrent limit
            async with self.processing_lock:
                if self.currently_processing_videos >= self.concurrent_video_limit:
                    # Wait for a slot to become available
                    while self.currently_processing_videos >= self.concurrent_video_limit:
                        await asyncio.sleep(1)
                
                self.currently_processing_videos += 1
                batch_job.processing_videos += 1
            
            video.status = "processing"
            video.start_time = datetime.now()
            
            # Create processing request
            request = ProcessingRequest(
                request_id=f"{batch_job.batch_id}_{video.video_id}",
                video_path=video.video_path,
                platform_target=batch_job.processing_config.get('platform_target', 'youtube'),
                priority=video.priority,
                systems_required=batch_job.systems_required,
                user_preferences=batch_job.user_preferences,
                processing_config=batch_job.processing_config,
                timestamp=datetime.now()
            )
            
            # Process through AI systems
            result = await self.orchestration_engine.process_video(request)
            
            if result.success:
                video.status = "completed"
                video.processing_result = result
                batch_job.completed_videos += 1
                
                # Update metrics
                self.batch_metrics[batch_job.batch_id]['videos_processed'] += 1
                self.batch_metrics[batch_job.batch_id]['total_processing_time'] += result.processing_time
                
            else:
                await self._handle_video_failure(batch_job, video, result.error_messages)
                
        except Exception as e:
            await self._handle_video_failure(batch_job, video, [str(e)])
        finally:
            video.end_time = datetime.now()
            
            # Release global concurrent slot
            async with self.processing_lock:
                self.currently_processing_videos -= 1
                batch_job.processing_videos -= 1
    
    async def _handle_video_failure(self, batch_job: BatchJob, video: BatchVideo, error_messages: List[str]):
        """Handle individual video processing failure with retry logic."""
        video.retry_count += 1
        video.error_message = "; ".join(error_messages)
        
        # Update batch metrics
        self.batch_metrics[batch_job.batch_id]['error_count'] += 1
        
        if video.retry_count <= video.max_retries:
            logger.warning(f"Video {video.video_id} failed, retrying ({video.retry_count}/{video.max_retries})")
            
            # Exponential backoff
            delay = min(300, 2 ** video.retry_count)  # Max 5 minutes
            await asyncio.sleep(delay)
            
            # Reset status for retry
            video.status = "queued"
            
            # Retry processing
            await self._process_single_video(batch_job, video)
        else:
            logger.error(f"Video {video.video_id} failed permanently after {video.max_retries} retries")
            video.status = "failed"
            batch_job.failed_videos += 1
    
    async def _update_batch_progress(self, batch_job: BatchJob):
        """Update batch progress and notify callbacks."""
        # Calculate progress
        completed = batch_job.completed_videos + batch_job.failed_videos
        batch_job.overall_progress = (completed / batch_job.total_videos) * 100
        
        # Log progress
        logger.info(f"Batch {batch_job.batch_id} progress: {completed}/{batch_job.total_videos} "
                   f"videos ({batch_job.overall_progress:.1f}%)")
        
        # Call progress callbacks
        if batch_job.batch_id in self.progress_callbacks:
            try:
                callback = self.progress_callbacks[batch_job.batch_id]
                await callback(batch_job)
            except Exception as e:
                logger.error(f"Progress callback failed for batch {batch_job.batch_id}: {e}")
    
    async def _complete_batch(self, batch_job: BatchJob):
        """Complete batch processing and cleanup."""
        try:
            batch_job.completed_at = datetime.now()
            
            # Determine final status
            if batch_job.failed_videos == 0:
                batch_job.status = "completed"
            elif batch_job.completed_videos > 0:
                batch_job.status = "partial_success"
            else:
                batch_job.status = "failed"
            
            # Final progress update
            await self._update_batch_progress(batch_job)
            
            # Generate completion report
            report = self._generate_batch_report(batch_job)
            
            logger.info(f"Batch {batch_job.batch_id} completed: {batch_job.status}")
            logger.info(f"Report: {report}")
            
            # Remove from active batches
            self.active_batches.pop(batch_job.batch_id, None)
            
            # Start next batch if any in queue
            if self.batch_queue:
                next_batch = self.batch_queue[0]
                await self.start_batch_processing(next_batch.batch_id)
                
        except Exception as e:
            logger.error(f"Failed to complete batch {batch_job.batch_id}: {e}")
    
    def _determine_required_systems(self, processing_config: Dict[str, Any]) -> List[AISystemType]:
        """Determine required AI systems based on processing configuration."""
        systems = set()
        
        # Always include core systems
        systems.add(AISystemType.INTAKE)
        systems.add(AISystemType.QUALITY_PREDICTION)
        systems.add(AISystemType.VIRAL_INTELLIGENCE)
        
        # Add systems based on configuration
        if processing_config.get('auto_clip', True):
            systems.add(AISystemType.CLIP_SELECTION)
        
        if processing_config.get('face_detection', True):
            systems.add(AISystemType.FACE_EMOTION)
        
        if processing_config.get('transcription', True):
            systems.add(AISystemType.TRANSCRIPTION)
        
        if processing_config.get('pattern_analysis', True):
            systems.add(AISystemType.PATTERN_RECOGNITION)
        
        if processing_config.get('audio_intelligence', True):
            systems.add(AISystemType.AUDIO_INTELLIGENCE)
        
        if processing_config.get('platform_optimization', True):
            systems.add(AISystemType.PLATFORM_INTELLIGENCE)
        
        if processing_config.get('visual_learning', True):
            systems.add(AISystemType.VISUAL_LEARNING)
        
        return list(systems)
    
    def _generate_batch_report(self, batch_job: BatchJob) -> Dict[str, Any]:
        """Generate comprehensive batch processing report."""
        total_time = (batch_job.completed_at - batch_job.started_at).total_seconds()
        metrics = self.batch_metrics.get(batch_job.batch_id, {})
        
        return {
            'batch_id': batch_job.batch_id,
            'batch_name': batch_job.batch_name,
            'status': batch_job.status,
            'total_videos': batch_job.total_videos,
            'completed_videos': batch_job.completed_videos,
            'failed_videos': batch_job.failed_videos,
            'success_rate': (batch_job.completed_videos / batch_job.total_videos) * 100,
            'total_processing_time': total_time,
            'average_time_per_video': total_time / batch_job.total_videos,
            'concurrent_limit': batch_job.concurrent_limit,
            'processing_mode': batch_job.processing_mode.value,
            'systems_used': [system.value for system in batch_job.systems_required],
            'error_count': metrics.get('error_count', 0),
            'performance_metrics': metrics
        }
    
    def get_batch_status(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a batch job."""
        batch_job = self.active_batches.get(batch_id)
        if not batch_job:
            return None
        
        return {
            'batch_id': batch_id,
            'batch_name': batch_job.batch_name,
            'status': batch_job.status,
            'total_videos': batch_job.total_videos,
            'completed_videos': batch_job.completed_videos,
            'failed_videos': batch_job.failed_videos,
            'processing_videos': batch_job.processing_videos,
            'overall_progress': batch_job.overall_progress,
            'created_at': batch_job.created_at.isoformat(),
            'started_at': batch_job.started_at.isoformat() if batch_job.started_at else None,
            'estimated_completion': self._estimate_completion_time(batch_job),
            'video_statuses': [
                {
                    'video_id': video.video_id,
                    'status': video.status,
                    'progress': video.progress,
                    'retry_count': video.retry_count,
                    'error_message': video.error_message
                }
                for video in batch_job.videos
            ]
        }
    
    def _estimate_completion_time(self, batch_job: BatchJob) -> Optional[str]:
        """Estimate when batch will complete."""
        if batch_job.completed_videos == 0:
            return None
        
        elapsed = (datetime.now() - batch_job.started_at).total_seconds()
        avg_time_per_video = elapsed / batch_job.completed_videos
        remaining_videos = batch_job.total_videos - batch_job.completed_videos - batch_job.failed_videos
        
        # Account for concurrent processing
        estimated_seconds = (remaining_videos * avg_time_per_video) / batch_job.concurrent_limit
        
        completion_time = datetime.now().timestamp() + estimated_seconds
        return datetime.fromtimestamp(completion_time).isoformat()
    
    def register_progress_callback(self, batch_id: str, callback: callable):
        """Register a callback for batch progress updates."""
        self.progress_callbacks[batch_id] = callback
    
    def cancel_batch(self, batch_id: str) -> bool:
        """Cancel a batch job."""
        batch_job = self.active_batches.get(batch_id)
        if batch_job:
            batch_job.status = "cancelled"
            logger.info(f"Cancelled batch {batch_id}")
            return True
        return False
    
    def get_all_batch_statuses(self) -> List[Dict[str, Any]]:
        """Get status of all active batches."""
        return [self.get_batch_status(batch_id) for batch_id in self.active_batches.keys()]
    
    def cleanup(self):
        """Cleanup resources."""
        logger.info("Cleaning up Batch Coordinator...")
        self.active_batches.clear()
        self.batch_queue.clear()
        self.progress_callbacks.clear()
        self.batch_metrics.clear()
        logger.info("Batch Coordinator cleanup completed")