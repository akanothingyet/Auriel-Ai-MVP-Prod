"""
Batch Viral Export System
=========================

Advanced batch processing system for viral clip exports with:
- Intelligent queue management with priority scheduling
- Real-time progress tracking and notifications
- Resource optimization and load balancing
- Failure recovery and retry mechanisms
- Team collaboration and approval workflows
- Performance analytics and reporting

This system handles high-volume viral clip generation while maintaining
quality and demonstrating AI intelligence in every export.
"""

import asyncio
import logging
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import uuid
import heapq
from collections import defaultdict, deque
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

# Internal imports
from .viral_clip_export_system import (
    ViralClipExportSystem, ViralExportJob, ViralOptimizationConfig,
    ExportViralityLevel, ViralOptimizationType, get_viral_clip_export_system
)
from .platform_export_engine import ExportQuality

logger = logging.getLogger(__name__)


class BatchPriority(Enum):
    """Priority levels for batch exports."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4
    CRITICAL = 5


class BatchStatus(Enum):
    """Status states for batch exports."""
    QUEUED = "queued"
    PROCESSING = "processing"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PARTIALLY_COMPLETED = "partially_completed"


class JobStatus(Enum):
    """Status states for individual jobs in batch."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"


@dataclass
class BatchExportConfig:
    """Configuration for batch export processing."""
    batch_name: str
    priority: BatchPriority
    max_concurrent_jobs: int = 3
    retry_failed_jobs: bool = True
    max_retries: int = 2
    retry_delay: float = 60.0  # seconds
    
    # Resource management
    max_memory_usage_gb: float = 8.0
    max_cpu_usage_percent: float = 80.0
    gpu_acceleration: bool = True
    
    # Notification settings
    send_progress_updates: bool = True
    progress_update_interval: float = 30.0  # seconds
    notify_on_completion: bool = True
    notify_on_failure: bool = True
    
    # Team collaboration
    require_approval: bool = False
    approval_threshold: float = 0.85
    team_members: List[str] = field(default_factory=list)
    
    # Quality control
    quality_check_enabled: bool = True
    min_viral_score: float = 0.6
    auto_reject_low_quality: bool = False


@dataclass
class BatchExportJob:
    """Individual job within a batch export."""
    job_id: str
    source_video_path: str
    platforms: List[str]
    start_time: float
    duration: float
    viral_config: ViralOptimizationConfig
    quality: ExportQuality
    
    # Job metadata
    user_id: Optional[str] = None
    priority_weight: float = 1.0
    estimated_processing_time: float = 120.0  # seconds
    
    # Status tracking
    status: JobStatus = JobStatus.PENDING
    progress: float = 0.0
    start_timestamp: Optional[datetime] = None
    completion_timestamp: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    
    # Results
    viral_export_id: Optional[str] = None
    export_results: Dict[str, Any] = field(default_factory=dict)
    quality_metrics: Dict[str, float] = field(default_factory=dict)


@dataclass
class BatchExportRequest:
    """Batch export request with all jobs and configuration."""
    batch_id: str
    config: BatchExportConfig
    jobs: List[BatchExportJob]
    
    # Batch metadata
    created_by: str
    created_at: datetime
    team_id: Optional[str] = None
    
    # Status tracking
    status: BatchStatus = BatchStatus.QUEUED
    progress: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # Statistics
    total_jobs: int = 0
    completed_jobs: int = 0
    failed_jobs: int = 0
    cancelled_jobs: int = 0
    
    # Resource usage
    current_memory_usage: float = 0.0
    current_cpu_usage: float = 0.0
    peak_resource_usage: Dict[str, float] = field(default_factory=dict)
    
    def __post_init__(self):
        self.total_jobs = len(self.jobs)


@dataclass
class BatchProgressUpdate:
    """Progress update for batch export."""
    batch_id: str
    timestamp: datetime
    overall_progress: float
    completed_jobs: int
    failed_jobs: int
    current_job: Optional[str]
    estimated_completion: Optional[datetime]
    resource_usage: Dict[str, float]
    job_updates: List[Dict[str, Any]]


class ResourceMonitor:
    """Monitor system resources during batch processing."""
    
    def __init__(self):
        self.monitoring = False
        self.memory_usage_history = deque(maxlen=100)
        self.cpu_usage_history = deque(maxlen=100)
        self.gpu_usage_history = deque(maxlen=100)
    
    def start_monitoring(self):
        """Start resource monitoring."""
        self.monitoring = True
        threading.Thread(target=self._monitor_resources, daemon=True).start()
    
    def stop_monitoring(self):
        """Stop resource monitoring."""
        self.monitoring = False
    
    def _monitor_resources(self):
        """Monitor system resources in background thread."""
        import psutil
        
        while self.monitoring:
            try:
                # Memory usage
                memory = psutil.virtual_memory()
                memory_usage = memory.used / (1024**3)  # GB
                self.memory_usage_history.append(memory_usage)
                
                # CPU usage
                cpu_usage = psutil.cpu_percent(interval=1)
                self.cpu_usage_history.append(cpu_usage)
                
                # GPU usage (mock - would use nvidia-ml-py for real GPU monitoring)
                gpu_usage = min(cpu_usage * 1.2, 100.0)  # Mock GPU usage
                self.gpu_usage_history.append(gpu_usage)
                
                time.sleep(5)  # Update every 5 seconds
                
            except Exception as e:
                logger.warning(f"Resource monitoring error: {e}")
                time.sleep(10)
    
    def get_current_usage(self) -> Dict[str, float]:
        """Get current resource usage."""
        if not self.memory_usage_history:
            return {'memory_gb': 0.0, 'cpu_percent': 0.0, 'gpu_percent': 0.0}
        
        return {
            'memory_gb': self.memory_usage_history[-1],
            'cpu_percent': self.cpu_usage_history[-1],
            'gpu_percent': self.gpu_usage_history[-1]
        }
    
    def check_resource_limits(self, limits: Dict[str, float]) -> Dict[str, bool]:
        """Check if resource usage exceeds limits."""
        current = self.get_current_usage()
        
        return {
            'memory_ok': current['memory_gb'] < limits.get('max_memory_gb', 16.0),
            'cpu_ok': current['cpu_percent'] < limits.get('max_cpu_percent', 90.0),
            'gpu_ok': current['gpu_percent'] < limits.get('max_gpu_percent', 90.0)
        }


class BatchExportQueue:
    """Priority queue for batch export requests."""
    
    def __init__(self):
        self._queue = []
        self._index = 0
        self._lock = threading.Lock()
    
    def add_batch(self, batch_request: BatchExportRequest):
        """Add batch to priority queue."""
        with self._lock:
            # Priority queue uses negative priority for max-heap behavior
            priority = -batch_request.config.priority.value
            heapq.heappush(self._queue, (priority, self._index, batch_request))
            self._index += 1
            
            logger.info(f"📦 Added batch {batch_request.batch_id} to queue "
                       f"(priority: {batch_request.config.priority.name})")
    
    def get_next_batch(self) -> Optional[BatchExportRequest]:
        """Get next batch from queue."""
        with self._lock:
            if self._queue:
                _, _, batch_request = heapq.heappop(self._queue)
                return batch_request
            return None
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get status of the batch queue."""
        with self._lock:
            queue_info = []
            for priority, index, batch_request in self._queue:
                queue_info.append({
                    'batch_id': batch_request.batch_id,
                    'priority': batch_request.config.priority.name,
                    'job_count': len(batch_request.jobs),
                    'created_at': batch_request.created_at.isoformat()
                })
            
            return {
                'queue_length': len(self._queue),
                'batches': queue_info
            }
    
    def remove_batch(self, batch_id: str) -> bool:
        """Remove batch from queue."""
        with self._lock:
            for i, (priority, index, batch_request) in enumerate(self._queue):
                if batch_request.batch_id == batch_id:
                    del self._queue[i]
                    heapq.heapify(self._queue)  # Restore heap property
                    logger.info(f"🗑️ Removed batch {batch_id} from queue")
                    return True
            return False


class BatchViralExportSystem:
    """
    Advanced batch processing system for viral clip exports.
    
    Features:
    - Priority-based batch queue management
    - Resource-aware job scheduling
    - Real-time progress tracking
    - Failure recovery and retry mechanisms
    - Team collaboration workflows
    - Performance analytics
    """
    
    def __init__(self, max_concurrent_batches: int = 2):
        """Initialize the batch viral export system."""
        self.max_concurrent_batches = max_concurrent_batches
        self.viral_export_system = get_viral_clip_export_system()
        
        # Queue and processing management
        self.batch_queue = BatchExportQueue()
        self.active_batches: Dict[str, BatchExportRequest] = {}
        self.completed_batches: Dict[str, BatchExportRequest] = {}
        self.batch_history: List[BatchExportRequest] = []
        
        # Resource monitoring
        self.resource_monitor = ResourceMonitor()
        self.resource_monitor.start_monitoring()
        
        # Progress tracking
        self.progress_callbacks: Dict[str, List[Callable]] = defaultdict(list)
        self.notification_handlers: List[Callable] = []
        
        # Thread pool for concurrent processing
        self.executor = ThreadPoolExecutor(max_workers=max_concurrent_batches * 2)
        
        # Processing control
        self.processing_active = True
        self.processing_thread = threading.Thread(target=self._process_batches, daemon=True)
        self.processing_thread.start()
        
        # Statistics
        self.batch_statistics = {
            'total_batches_processed': 0,
            'total_jobs_processed': 0,
            'total_processing_time': 0.0,
            'average_batch_time': 0.0,
            'success_rate': 1.0,
            'resource_utilization': {},
            'platform_distribution': defaultdict(int)
        }
        
        logger.info("Batch Viral Export System initialized")
        logger.info(f"Max concurrent batches: {max_concurrent_batches}")
    
    async def submit_batch_export(self,
                                batch_name: str,
                                jobs_config: List[Dict[str, Any]],
                                batch_config: Optional[BatchExportConfig] = None,
                                created_by: str = "system",
                                team_id: Optional[str] = None) -> str:
        """
        Submit a batch of viral exports for processing.
        
        Args:
            batch_name: Name for the batch
            jobs_config: List of job configurations
            batch_config: Batch processing configuration
            created_by: User submitting the batch
            team_id: Team ID for collaboration
            
        Returns:
            Batch ID for tracking
        """
        batch_id = f"batch_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        if batch_config is None:
            batch_config = BatchExportConfig(
                batch_name=batch_name,
                priority=BatchPriority.NORMAL
            )
        
        logger.info(f"📋 Submitting batch export: {batch_name}")
        logger.info(f"Jobs: {len(jobs_config)}, Priority: {batch_config.priority.name}")
        
        try:
            # Create batch export jobs
            batch_jobs = []
            for i, job_config in enumerate(jobs_config):
                job = BatchExportJob(
                    job_id=f"{batch_id}_job_{i+1}",
                    source_video_path=job_config['source_video_path'],
                    platforms=job_config['platforms'],
                    start_time=job_config['start_time'],
                    duration=job_config['duration'],
                    viral_config=job_config.get('viral_config', self._get_default_viral_config()),
                    quality=job_config.get('quality', ExportQuality.STANDARD),
                    user_id=job_config.get('user_id'),
                    priority_weight=job_config.get('priority_weight', 1.0),
                    estimated_processing_time=self._estimate_processing_time(job_config)
                )
                batch_jobs.append(job)
            
            # Create batch request
            batch_request = BatchExportRequest(
                batch_id=batch_id,
                config=batch_config,
                jobs=batch_jobs,
                created_by=created_by,
                created_at=datetime.now(),
                team_id=team_id
            )
            
            # Add to queue
            self.batch_queue.add_batch(batch_request)
            
            # Send notification
            await self._send_notification({
                'type': 'batch_submitted',
                'batch_id': batch_id,
                'batch_name': batch_name,
                'job_count': len(batch_jobs),
                'created_by': created_by
            })
            
            return batch_id
            
        except Exception as e:
            logger.error(f"Failed to submit batch export: {e}")
            raise
    
    def _get_default_viral_config(self) -> ViralOptimizationConfig:
        """Get default viral optimization configuration."""
        return ViralOptimizationConfig(
            virality_level=ExportViralityLevel.ENHANCED,
            enabled_optimizations=[
                ViralOptimizationType.MOMENT_HIGHLIGHT,
                ViralOptimizationType.TREND_ALIGNMENT,
                ViralOptimizationType.PLATFORM_OPTIMIZATION
            ],
            auto_generate_captions=True,
            trending_hashtag_overlay=True
        )
    
    def _estimate_processing_time(self, job_config: Dict[str, Any]) -> float:
        """Estimate processing time for a job."""
        base_time = 60.0  # Base 60 seconds
        
        # Duration factor
        duration = job_config.get('duration', 30.0)
        duration_factor = min(duration / 30.0, 3.0)  # Cap at 3x
        
        # Platform factor
        platform_count = len(job_config.get('platforms', ['instagram']))
        platform_factor = 1.0 + (platform_count - 1) * 0.3
        
        # Quality factor
        quality = job_config.get('quality', ExportQuality.STANDARD)
        quality_factors = {
            ExportQuality.DRAFT: 0.5,
            ExportQuality.STANDARD: 1.0,
            ExportQuality.HIGH: 1.5,
            ExportQuality.PREMIUM: 2.0
        }
        quality_factor = quality_factors.get(quality, 1.0)
        
        return base_time * duration_factor * platform_factor * quality_factor
    
    def _process_batches(self):
        """Main batch processing loop."""
        while self.processing_active:
            try:
                # Check if we can process more batches
                if len(self.active_batches) >= self.max_concurrent_batches:
                    time.sleep(5)
                    continue
                
                # Get next batch from queue
                batch_request = self.batch_queue.get_next_batch()
                if not batch_request:
                    time.sleep(10)
                    continue
                
                # Check resource availability
                resource_limits = {
                    'max_memory_gb': batch_request.config.max_memory_usage_gb,
                    'max_cpu_percent': batch_request.config.max_cpu_usage_percent
                }
                
                resource_status = self.resource_monitor.check_resource_limits(resource_limits)
                if not all(resource_status.values()):
                    # Wait for resources to free up
                    logger.warning(f"Insufficient resources for batch {batch_request.batch_id}, waiting...")
                    time.sleep(30)
                    # Put batch back in queue
                    self.batch_queue.add_batch(batch_request)
                    continue
                
                # Start processing batch
                self.active_batches[batch_request.batch_id] = batch_request
                batch_request.status = BatchStatus.PROCESSING
                batch_request.started_at = datetime.now()
                
                # Submit batch processing to executor
                future = self.executor.submit(self._process_single_batch, batch_request)
                
                logger.info(f"🚀 Started processing batch {batch_request.batch_id}")
                
            except Exception as e:
                logger.error(f"Error in batch processing loop: {e}")
                time.sleep(10)
    
    def _process_single_batch(self, batch_request: BatchExportRequest):
        """Process a single batch of exports."""
        batch_id = batch_request.batch_id
        
        try:
            logger.info(f"📦 Processing batch {batch_id} with {len(batch_request.jobs)} jobs")
            
            # Process jobs with concurrency control
            completed_jobs = 0
            failed_jobs = 0
            
            # Use ThreadPoolExecutor for job-level concurrency
            max_concurrent = min(batch_request.config.max_concurrent_jobs, len(batch_request.jobs))
            
            with ThreadPoolExecutor(max_workers=max_concurrent) as job_executor:
                # Submit all jobs
                future_to_job = {}
                for job in batch_request.jobs:
                    if batch_request.status == BatchStatus.CANCELLED:
                        break
                    
                    future = job_executor.submit(self._process_single_job, batch_request, job)
                    future_to_job[future] = job
                
                # Process completed jobs
                for future in as_completed(future_to_job):
                    job = future_to_job[future]
                    
                    try:
                        success = future.result()
                        if success:
                            completed_jobs += 1
                            job.status = JobStatus.COMPLETED
                        else:
                            failed_jobs += 1
                            job.status = JobStatus.FAILED
                    
                    except Exception as e:
                        logger.error(f"Job {job.job_id} failed: {e}")
                        failed_jobs += 1
                        job.status = JobStatus.FAILED
                        job.error_message = str(e)
                    
                    # Update batch progress
                    batch_request.completed_jobs = completed_jobs
                    batch_request.failed_jobs = failed_jobs
                    batch_request.progress = (completed_jobs + failed_jobs) / len(batch_request.jobs)
                    
                    # Send progress update
                    asyncio.run(self._send_progress_update(batch_request))
                    
                    # Check for early termination conditions
                    if batch_request.status == BatchStatus.CANCELLED:
                        break
            
            # Determine final batch status
            if batch_request.status == BatchStatus.CANCELLED:
                final_status = BatchStatus.CANCELLED
            elif failed_jobs == 0:
                final_status = BatchStatus.COMPLETED
            elif completed_jobs == 0:
                final_status = BatchStatus.FAILED
            else:
                final_status = BatchStatus.PARTIALLY_COMPLETED
            
            # Complete batch processing
            self._complete_batch_processing(batch_request, final_status)
            
        except Exception as e:
            logger.error(f"Batch {batch_id} processing failed: {e}")
            self._complete_batch_processing(batch_request, BatchStatus.FAILED)
    
    def _process_single_job(self, batch_request: BatchExportRequest, job: BatchExportJob) -> bool:
        """Process a single job within a batch."""
        job.status = JobStatus.PROCESSING
        job.start_timestamp = datetime.now()
        
        try:
            logger.info(f"🎬 Processing job {job.job_id}")
            
            # Create viral export
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                viral_export_id = loop.run_until_complete(
                    self.viral_export_system.create_viral_export(
                        source_video_path=job.source_video_path,
                        platforms=job.platforms,
                        start_time=job.start_time,
                        duration=job.duration,
                        viral_config=job.viral_config,
                        quality=job.quality,
                        user_id=job.user_id
                    )
                )
                
                job.viral_export_id = viral_export_id
                job.completion_timestamp = datetime.now()
                
                # Get export results
                export_status = self.viral_export_system.get_viral_export_status(viral_export_id)
                if export_status:
                    job.export_results = export_status
                    job.quality_metrics = {
                        'viral_score': export_status['viral_analysis']['overall_viral_score'],
                        'confidence_score': export_status['viral_analysis']['confidence_score']
                    }
                
                # Quality check
                if batch_request.config.quality_check_enabled:
                    viral_score = job.quality_metrics.get('viral_score', 0.0)
                    if viral_score < batch_request.config.min_viral_score:
                        if batch_request.config.auto_reject_low_quality:
                            raise ValueError(f"Quality check failed: viral score {viral_score:.2f} below threshold {batch_request.config.min_viral_score}")
                        else:
                            logger.warning(f"Job {job.job_id} has low viral score: {viral_score:.2f}")
                
                logger.info(f"✅ Job {job.job_id} completed successfully")
                return True
                
            finally:
                loop.close()
            
        except Exception as e:
            logger.error(f"Job {job.job_id} failed: {e}")
            job.error_message = str(e)
            job.completion_timestamp = datetime.now()
            
            # Retry logic
            if (batch_request.config.retry_failed_jobs and 
                job.retry_count < batch_request.config.max_retries):
                
                job.retry_count += 1
                job.status = JobStatus.RETRYING
                
                logger.info(f"🔄 Retrying job {job.job_id} (attempt {job.retry_count})")
                
                # Wait before retry
                time.sleep(batch_request.config.retry_delay)
                
                # Retry the job
                return self._process_single_job(batch_request, job)
            
            return False
    
    def _complete_batch_processing(self, batch_request: BatchExportRequest, final_status: BatchStatus):
        """Complete batch processing and update statistics."""
        batch_id = batch_request.batch_id
        
        batch_request.status = final_status
        batch_request.completed_at = datetime.now()
        
        # Calculate processing time
        if batch_request.started_at:
            processing_time = (batch_request.completed_at - batch_request.started_at).total_seconds()
        else:
            processing_time = 0.0
        
        # Update statistics
        self.batch_statistics['total_batches_processed'] += 1
        self.batch_statistics['total_jobs_processed'] += len(batch_request.jobs)
        self.batch_statistics['total_processing_time'] += processing_time
        
        # Update average batch time
        total_batches = self.batch_statistics['total_batches_processed']
        total_time = self.batch_statistics['total_processing_time']
        self.batch_statistics['average_batch_time'] = total_time / total_batches
        
        # Update success rate
        successful_jobs = batch_request.completed_jobs
        total_jobs = self.batch_statistics['total_jobs_processed']
        self.batch_statistics['success_rate'] = successful_jobs / total_jobs if total_jobs > 0 else 1.0
        
        # Update platform distribution
        for job in batch_request.jobs:
            for platform in job.platforms:
                self.batch_statistics['platform_distribution'][platform] += 1
        
        # Move batch to completed
        if batch_id in self.active_batches:
            del self.active_batches[batch_id]
        
        self.completed_batches[batch_id] = batch_request
        self.batch_history.append(batch_request)
        
        # Send completion notification
        asyncio.run(self._send_completion_notification(batch_request))
        
        logger.info(f"🏁 Batch {batch_id} completed with status: {final_status.value}")
        logger.info(f"Completed: {batch_request.completed_jobs}, Failed: {batch_request.failed_jobs}")
        logger.info(f"Processing time: {processing_time:.1f}s")
    
    async def _send_progress_update(self, batch_request: BatchExportRequest):
        """Send progress update for batch."""
        if not batch_request.config.send_progress_updates:
            return
        
        # Get current resource usage
        resource_usage = self.resource_monitor.get_current_usage()
        
        # Calculate estimated completion
        if batch_request.progress > 0:
            elapsed = (datetime.now() - batch_request.started_at).total_seconds()
            estimated_total = elapsed / batch_request.progress
            estimated_completion = batch_request.started_at + timedelta(seconds=estimated_total)
        else:
            estimated_completion = None
        
        # Create progress update
        progress_update = BatchProgressUpdate(
            batch_id=batch_request.batch_id,
            timestamp=datetime.now(),
            overall_progress=batch_request.progress,
            completed_jobs=batch_request.completed_jobs,
            failed_jobs=batch_request.failed_jobs,
            current_job=None,  # Would track current job
            estimated_completion=estimated_completion,
            resource_usage=resource_usage,
            job_updates=[]  # Would include individual job updates
        )
        
        # Send to progress callbacks
        callbacks = self.progress_callbacks.get(batch_request.batch_id, [])
        for callback in callbacks:
            try:
                await callback(progress_update)
            except Exception as e:
                logger.error(f"Progress callback failed: {e}")
    
    async def _send_notification(self, notification_data: Dict[str, Any]):
        """Send notification to registered handlers."""
        for handler in self.notification_handlers:
            try:
                await handler(notification_data)
            except Exception as e:
                logger.error(f"Notification handler failed: {e}")
    
    async def _send_completion_notification(self, batch_request: BatchExportRequest):
        """Send batch completion notification."""
        if not batch_request.config.notify_on_completion:
            return
        
        notification_data = {
            'type': 'batch_completed',
            'batch_id': batch_request.batch_id,
            'batch_name': batch_request.config.batch_name,
            'status': batch_request.status.value,
            'completed_jobs': batch_request.completed_jobs,
            'failed_jobs': batch_request.failed_jobs,
            'total_jobs': len(batch_request.jobs),
            'processing_time': (batch_request.completed_at - batch_request.started_at).total_seconds() if batch_request.started_at else 0,
            'created_by': batch_request.created_by,
            'team_members': batch_request.config.team_members
        }
        
        await self._send_notification(notification_data)
    
    def get_batch_status(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive status of a batch export."""
        # Check active batches
        if batch_id in self.active_batches:
            batch = self.active_batches[batch_id]
        # Check completed batches
        elif batch_id in self.completed_batches:
            batch = self.completed_batches[batch_id]
        else:
            return None
        
        # Calculate job statistics
        job_stats = {
            'pending': len([j for j in batch.jobs if j.status == JobStatus.PENDING]),
            'processing': len([j for j in batch.jobs if j.status == JobStatus.PROCESSING]),
            'completed': len([j for j in batch.jobs if j.status == JobStatus.COMPLETED]),
            'failed': len([j for j in batch.jobs if j.status == JobStatus.FAILED]),
            'retrying': len([j for j in batch.jobs if j.status == JobStatus.RETRYING]),
            'cancelled': len([j for j in batch.jobs if j.status == JobStatus.CANCELLED])
        }
        
        # Get job details
        job_details = []
        for job in batch.jobs:
            job_detail = {
                'job_id': job.job_id,
                'status': job.status.value,
                'progress': job.progress,
                'platforms': job.platforms,
                'duration': job.duration,
                'viral_export_id': job.viral_export_id,
                'quality_metrics': job.quality_metrics,
                'error_message': job.error_message,
                'retry_count': job.retry_count
            }
            job_details.append(job_detail)
        
        return {
            'batch_id': batch_id,
            'config': {
                'batch_name': batch.config.batch_name,
                'priority': batch.config.priority.name,
                'max_concurrent_jobs': batch.config.max_concurrent_jobs
            },
            'status': batch.status.value,
            'progress': batch.progress,
            'created_by': batch.created_by,
            'team_id': batch.team_id,
            'created_at': batch.created_at.isoformat(),
            'started_at': batch.started_at.isoformat() if batch.started_at else None,
            'completed_at': batch.completed_at.isoformat() if batch.completed_at else None,
            'job_statistics': job_stats,
            'resource_usage': {
                'current_memory': batch.current_memory_usage,
                'current_cpu': batch.current_cpu_usage,
                'peak_usage': batch.peak_resource_usage
            },
            'jobs': job_details
        }
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        queue_status = self.batch_queue.get_queue_status()
        resource_usage = self.resource_monitor.get_current_usage()
        
        return {
            'system_active': self.processing_active,
            'concurrent_batch_limit': self.max_concurrent_batches,
            'active_batches': len(self.active_batches),
            'queue_status': queue_status,
            'resource_usage': resource_usage,
            'statistics': self.batch_statistics,
            'completed_batches_count': len(self.completed_batches),
            'total_batches_in_history': len(self.batch_history)
        }
    
    def cancel_batch(self, batch_id: str) -> bool:
        """Cancel a batch export."""
        if batch_id in self.active_batches:
            batch = self.active_batches[batch_id]
            batch.status = BatchStatus.CANCELLED
            
            # Cancel individual jobs
            for job in batch.jobs:
                if job.status in [JobStatus.PENDING, JobStatus.PROCESSING]:
                    job.status = JobStatus.CANCELLED
            
            logger.info(f"🚫 Cancelled batch {batch_id}")
            return True
        
        # Try to remove from queue
        return self.batch_queue.remove_batch(batch_id)
    
    def pause_batch(self, batch_id: str) -> bool:
        """Pause a batch export."""
        if batch_id in self.active_batches:
            batch = self.active_batches[batch_id]
            batch.status = BatchStatus.PAUSED
            logger.info(f"⏸️ Paused batch {batch_id}")
            return True
        return False
    
    def resume_batch(self, batch_id: str) -> bool:
        """Resume a paused batch export."""
        if batch_id in self.active_batches:
            batch = self.active_batches[batch_id]
            if batch.status == BatchStatus.PAUSED:
                batch.status = BatchStatus.PROCESSING
                logger.info(f"▶️ Resumed batch {batch_id}")
                return True
        return False
    
    def add_progress_callback(self, batch_id: str, callback: Callable):
        """Add progress callback for specific batch."""
        self.progress_callbacks[batch_id].append(callback)
    
    def add_notification_handler(self, handler: Callable):
        """Add global notification handler."""
        self.notification_handlers.append(handler)
    
    def shutdown(self):
        """Shutdown the batch export system."""
        logger.info("🔄 Shutting down Batch Viral Export System...")
        
        self.processing_active = False
        self.resource_monitor.stop_monitoring()
        
        # Wait for processing thread to finish
        if self.processing_thread.is_alive():
            self.processing_thread.join(timeout=30)
        
        # Shutdown executor
        self.executor.shutdown(wait=True)
        
        logger.info("✅ Batch Viral Export System shutdown complete")


# Global batch export system instance
_batch_export_system_instance = None

def get_batch_viral_export_system() -> BatchViralExportSystem:
    """Get the global batch viral export system instance."""
    global _batch_export_system_instance
    if _batch_export_system_instance is None:
        _batch_export_system_instance = BatchViralExportSystem()
    return _batch_export_system_instance