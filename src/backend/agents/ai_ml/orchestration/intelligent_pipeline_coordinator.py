"""
Intelligent Pipeline Coordinator for Auriel AI
=============================================

Manages the complete AI pipeline flow from video intake to export,
ensuring optimal performance and <5 minute processing time.

Key Responsibilities:
- Pipeline orchestration and flow control
- Error handling and recovery
- Performance optimization
- Real-time monitoring and adaptation
- Inter-system data coordination
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import json
from pathlib import Path
import redis
from datetime import datetime, timedelta

from .ai_pipeline_config import get_pipeline_configuration, PipelineStage
from .optimized_pipeline_executor import (
    OptimizedPipelineExecutor, 
    PipelineExecutionContext,
    get_pipeline_executor
)

logger = logging.getLogger(__name__)


class PipelineStatus(Enum):
    """Pipeline processing status."""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class PipelineJob:
    """Complete pipeline job definition."""
    job_id: str
    user_id: str
    video_path: str
    platform_targets: List[str]
    status: PipelineStatus = PipelineStatus.QUEUED
    
    # Processing options
    max_clips: int = 5
    target_duration: float = 30.0
    quality_threshold: float = 0.7
    viral_optimization: bool = True
    
    # Timing
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # Results
    results: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    
    # Callbacks
    progress_callback: Optional[Callable] = None
    completion_callback: Optional[Callable] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert job to dictionary."""
        return {
            'job_id': self.job_id,
            'user_id': self.user_id,
            'video_path': self.video_path,
            'platform_targets': self.platform_targets,
            'status': self.status.value,
            'max_clips': self.max_clips,
            'target_duration': self.target_duration,
            'quality_threshold': self.quality_threshold,
            'viral_optimization': self.viral_optimization,
            'created_at': self.created_at.isoformat(),
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'processing_time': (
                (self.completed_at - self.started_at).total_seconds() 
                if self.completed_at and self.started_at else None
            ),
            'error': self.error
        }


class IntelligentPipelineCoordinator:
    """
    Master coordinator for the AI video processing pipeline.
    Ensures efficient processing with <5 minute target time.
    """
    
    def __init__(self,
                 redis_client: Optional[redis.Redis] = None,
                 max_concurrent_jobs: int = 4,
                 enable_caching: bool = True):
        """
        Initialize the pipeline coordinator.
        
        Args:
            redis_client: Redis client for job queue and caching
            max_concurrent_jobs: Maximum concurrent processing jobs
            enable_caching: Enable result caching
        """
        self.redis_client = redis_client
        self.max_concurrent_jobs = max_concurrent_jobs
        self.enable_caching = enable_caching
        
        # Pipeline components
        self.pipeline_config = get_pipeline_configuration()
        self.pipeline_executor = get_pipeline_executor()
        
        # Job management
        self.active_jobs: Dict[str, PipelineJob] = {}
        self.job_queue: asyncio.Queue = asyncio.Queue()
        self.completed_jobs: Dict[str, PipelineJob] = {}
        
        # Performance tracking
        self.performance_stats = {
            'total_jobs': 0,
            'successful_jobs': 0,
            'failed_jobs': 0,
            'average_processing_time': 0.0,
            'jobs_under_5_min': 0,
            'cache_hits': 0,
            'cache_misses': 0
        }
        
        # Start background workers
        self.workers = []
        for i in range(max_concurrent_jobs):
            worker = asyncio.create_task(self._job_worker(i))
            self.workers.append(worker)
        
        # Start monitoring
        self.monitor_task = asyncio.create_task(self._monitor_pipeline())
        
        logger.info("🚀 Intelligent Pipeline Coordinator initialized")
        logger.info(f"⚡ Max concurrent jobs: {max_concurrent_jobs}")
        logger.info(f"💾 Caching: {'enabled' if enable_caching else 'disabled'}")
    
    async def submit_video(self,
                          video_path: str,
                          user_id: str,
                          platform_targets: List[str],
                          **kwargs) -> str:
        """
        Submit a video for AI processing.
        
        Args:
            video_path: Path to the video file
            user_id: User identifier
            platform_targets: Target platforms for optimization
            **kwargs: Additional processing options
            
        Returns:
            Job ID for tracking
        """
        # Generate job ID
        job_id = f"job_{user_id}_{int(time.time() * 1000)}"
        
        # Create job
        job = PipelineJob(
            job_id=job_id,
            user_id=user_id,
            video_path=video_path,
            platform_targets=platform_targets,
            max_clips=kwargs.get('max_clips', 5),
            target_duration=kwargs.get('target_duration', 30.0),
            quality_threshold=kwargs.get('quality_threshold', 0.7),
            viral_optimization=kwargs.get('viral_optimization', True),
            progress_callback=kwargs.get('progress_callback'),
            completion_callback=kwargs.get('completion_callback')
        )
        
        # Check cache if enabled
        if self.enable_caching:
            cached_result = await self._check_cache(job)
            if cached_result:
                logger.info(f"✨ Cache hit for job {job_id}")
                job.status = PipelineStatus.COMPLETED
                job.results = cached_result
                job.completed_at = datetime.now()
                self.completed_jobs[job_id] = job
                self.performance_stats['cache_hits'] += 1
                
                # Call completion callback
                if job.completion_callback:
                    await job.completion_callback(job)
                
                return job_id
        
        self.performance_stats['cache_misses'] += 1
        
        # Add to queue
        await self.job_queue.put(job)
        
        # Store in Redis if available
        if self.redis_client:
            self.redis_client.hset(
                'auriel:pipeline:jobs',
                job_id,
                json.dumps(job.to_dict())
            )
        
        logger.info(f"📤 Video submitted for processing: {job_id}")
        logger.info(f"🎯 Platforms: {platform_targets}")
        logger.info(f"📊 Queue size: {self.job_queue.qsize()}")
        
        return job_id
    
    async def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a processing job."""
        # Check active jobs
        if job_id in self.active_jobs:
            job = self.active_jobs[job_id]
            return {
                **job.to_dict(),
                'stage': 'processing',
                'progress': self._estimate_progress(job)
            }
        
        # Check completed jobs
        if job_id in self.completed_jobs:
            job = self.completed_jobs[job_id]
            return {
                **job.to_dict(),
                'stage': 'completed',
                'has_results': job.results is not None
            }
        
        # Check Redis if available
        if self.redis_client:
            job_data = self.redis_client.hget('auriel:pipeline:jobs', job_id)
            if job_data:
                return json.loads(job_data)
        
        # Check if still in queue
        queue_position = await self._get_queue_position(job_id)
        if queue_position is not None:
            return {
                'job_id': job_id,
                'status': PipelineStatus.QUEUED.value,
                'queue_position': queue_position,
                'estimated_start': self._estimate_start_time(queue_position)
            }
        
        return None
    
    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a processing job."""
        # Check if in queue
        # Note: This is simplified - in production would need proper queue management
        
        # Check active jobs
        if job_id in self.active_jobs:
            job = self.active_jobs[job_id]
            job.status = PipelineStatus.CANCELLED
            logger.info(f"🚫 Job cancelled: {job_id}")
            return True
        
        return False
    
    async def _job_worker(self, worker_id: int):
        """Background worker for processing jobs."""
        logger.info(f"👷 Worker {worker_id} started")
        
        while True:
            try:
                # Get job from queue
                job = await self.job_queue.get()
                
                # Process job
                await self._process_job(job, worker_id)
                
            except asyncio.CancelledError:
                logger.info(f"Worker {worker_id} shutting down")
                break
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
                await asyncio.sleep(1)
    
    async def _process_job(self, job: PipelineJob, worker_id: int):
        """Process a single job through the pipeline."""
        logger.info(f"👷 Worker {worker_id} processing job: {job.job_id}")
        
        # Update job status
        job.status = PipelineStatus.PROCESSING
        job.started_at = datetime.now()
        self.active_jobs[job.job_id] = job
        
        # Update stats
        self.performance_stats['total_jobs'] += 1
        
        try:
            # Create execution context
            context = PipelineExecutionContext(
                job_id=job.job_id,
                video_path=job.video_path,
                user_id=job.user_id,
                platform_targets=job.platform_targets,
                processing_options={
                    'max_clips': job.max_clips,
                    'target_duration': job.target_duration,
                    'quality_threshold': job.quality_threshold,
                    'viral_optimization': job.viral_optimization
                }
            )
            
            # Execute pipeline with progress tracking
            progress_handler = self._create_progress_handler(job)
            
            # Execute pipeline
            results = await self.pipeline_executor.execute_pipeline(context)
            
            # Update job with results
            job.status = PipelineStatus.COMPLETED if results['success'] else PipelineStatus.FAILED
            job.completed_at = datetime.now()
            job.results = results
            
            processing_time = (job.completed_at - job.started_at).total_seconds()
            
            if results['success']:
                self.performance_stats['successful_jobs'] += 1
                if processing_time < 300:  # Under 5 minutes
                    self.performance_stats['jobs_under_5_min'] += 1
                
                # Cache results
                if self.enable_caching:
                    await self._cache_results(job, results)
                
                logger.info(f"✅ Job completed: {job.job_id} ({processing_time:.1f}s)")
            else:
                self.performance_stats['failed_jobs'] += 1
                job.error = results.get('error', 'Unknown error')
                logger.error(f"❌ Job failed: {job.job_id} - {job.error}")
            
            # Update average processing time
            self._update_average_processing_time(processing_time)
            
            # Move to completed
            del self.active_jobs[job.job_id]
            self.completed_jobs[job.job_id] = job
            
            # Update Redis
            if self.redis_client:
                self.redis_client.hset(
                    'auriel:pipeline:jobs',
                    job.job_id,
                    json.dumps(job.to_dict())
                )
            
            # Call completion callback
            if job.completion_callback:
                await job.completion_callback(job)
                
        except Exception as e:
            logger.error(f"❌ Job processing error: {job.job_id} - {e}")
            
            job.status = PipelineStatus.FAILED
            job.completed_at = datetime.now()
            job.error = str(e)
            
            self.performance_stats['failed_jobs'] += 1
            
            # Move to completed
            if job.job_id in self.active_jobs:
                del self.active_jobs[job.job_id]
            self.completed_jobs[job.job_id] = job
            
            # Call completion callback
            if job.completion_callback:
                await job.completion_callback(job)
    
    def _create_progress_handler(self, job: PipelineJob) -> Callable:
        """Create progress handler for a job."""
        async def handle_progress(progress_data: Dict[str, Any]):
            # Update job progress
            if job.progress_callback:
                await job.progress_callback({
                    'job_id': job.job_id,
                    'stage': progress_data.get('stage', 'processing'),
                    'progress': progress_data.get('progress', 0.0),
                    'message': progress_data.get('message', ''),
                    'estimated_completion': progress_data.get('estimated_completion')
                })
            
            # Update Redis if available
            if self.redis_client:
                self.redis_client.hset(
                    'auriel:pipeline:progress',
                    job.job_id,
                    json.dumps({
                        'progress': progress_data.get('progress', 0.0),
                        'stage': progress_data.get('stage', 'processing'),
                        'updated_at': datetime.now().isoformat()
                    })
                )
        
        return handle_progress
    
    def _estimate_progress(self, job: PipelineJob) -> float:
        """Estimate job progress based on elapsed time."""
        if not job.started_at:
            return 0.0
        
        elapsed = (datetime.now() - job.started_at).total_seconds()
        avg_time = self.performance_stats['average_processing_time'] or 180.0
        
        return min(0.95, elapsed / avg_time)
    
    async def _get_queue_position(self, job_id: str) -> Optional[int]:
        """Get position of job in queue."""
        # This is simplified - in production would need proper queue inspection
        return None
    
    def _estimate_start_time(self, queue_position: int) -> str:
        """Estimate when a queued job will start."""
        avg_time = self.performance_stats['average_processing_time'] or 180.0
        estimated_wait = queue_position * avg_time / self.max_concurrent_jobs
        
        start_time = datetime.now() + timedelta(seconds=estimated_wait)
        return start_time.isoformat()
    
    async def _check_cache(self, job: PipelineJob) -> Optional[Dict[str, Any]]:
        """Check cache for existing results."""
        if not self.redis_client:
            return None
        
        # Generate cache key based on video and parameters
        cache_key = self._generate_cache_key(job)
        
        try:
            cached_data = self.redis_client.get(f"auriel:cache:{cache_key}")
            if cached_data:
                return json.loads(cached_data)
        except Exception as e:
            logger.error(f"Cache check error: {e}")
        
        return None
    
    async def _cache_results(self, job: PipelineJob, results: Dict[str, Any]):
        """Cache processing results."""
        if not self.redis_client:
            return
        
        cache_key = self._generate_cache_key(job)
        
        try:
            # Cache for 24 hours
            self.redis_client.setex(
                f"auriel:cache:{cache_key}",
                86400,
                json.dumps(results)
            )
        except Exception as e:
            logger.error(f"Cache write error: {e}")
    
    def _generate_cache_key(self, job: PipelineJob) -> str:
        """Generate cache key for job."""
        import hashlib
        
        key_parts = [
            job.video_path,
            str(job.max_clips),
            str(job.target_duration),
            str(job.quality_threshold),
            str(job.viral_optimization),
            ','.join(sorted(job.platform_targets))
        ]
        
        key_string = '|'.join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _update_average_processing_time(self, processing_time: float):
        """Update average processing time metric."""
        total = self.performance_stats['successful_jobs']
        if total == 0:
            self.performance_stats['average_processing_time'] = processing_time
        else:
            current_avg = self.performance_stats['average_processing_time']
            self.performance_stats['average_processing_time'] = (
                (current_avg * (total - 1) + processing_time) / total
            )
    
    async def _monitor_pipeline(self):
        """Monitor pipeline health and performance."""
        while True:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                # Log performance stats
                stats = self.get_performance_stats()
                logger.info(f"📊 Pipeline Stats: {json.dumps(stats, indent=2)}")
                
                # Check for stuck jobs
                for job_id, job in list(self.active_jobs.items()):
                    if job.started_at:
                        elapsed = (datetime.now() - job.started_at).total_seconds()
                        if elapsed > 600:  # 10 minutes timeout
                            logger.warning(f"⚠️ Job {job_id} exceeded timeout")
                            job.status = PipelineStatus.FAILED
                            job.error = "Processing timeout"
                            job.completed_at = datetime.now()
                            
                            del self.active_jobs[job_id]
                            self.completed_jobs[job_id] = job
                
                # Clean old completed jobs (keep last 100)
                if len(self.completed_jobs) > 100:
                    oldest_jobs = sorted(
                        self.completed_jobs.items(),
                        key=lambda x: x[1].completed_at or datetime.min
                    )[:len(self.completed_jobs) - 100]
                    
                    for job_id, _ in oldest_jobs:
                        del self.completed_jobs[job_id]
                
            except Exception as e:
                logger.error(f"Monitor error: {e}")
                await asyncio.sleep(60)
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get current performance statistics."""
        total_jobs = self.performance_stats['total_jobs']
        successful_jobs = self.performance_stats['successful_jobs']
        
        return {
            'total_jobs_processed': total_jobs,
            'successful_jobs': successful_jobs,
            'failed_jobs': self.performance_stats['failed_jobs'],
            'success_rate': successful_jobs / max(1, total_jobs),
            'average_processing_time': self.performance_stats['average_processing_time'],
            'jobs_under_5_min_rate': (
                self.performance_stats['jobs_under_5_min'] / max(1, successful_jobs)
            ),
            'cache_hit_rate': (
                self.performance_stats['cache_hits'] / 
                max(1, self.performance_stats['cache_hits'] + self.performance_stats['cache_misses'])
            ),
            'active_jobs': len(self.active_jobs),
            'queue_size': self.job_queue.qsize(),
            'workers': len(self.workers)
        }
    
    def get_pipeline_health(self) -> Dict[str, Any]:
        """Get pipeline health status."""
        stats = self.get_performance_stats()
        
        # Determine health status
        if stats['success_rate'] < 0.5:
            health = 'critical'
        elif stats['success_rate'] < 0.8:
            health = 'degraded'
        elif stats['jobs_under_5_min_rate'] < 0.8:
            health = 'slow'
        else:
            health = 'healthy'
        
        return {
            'status': health,
            'metrics': stats,
            'recommendations': self._get_health_recommendations(stats)
        }
    
    def _get_health_recommendations(self, stats: Dict[str, Any]) -> List[str]:
        """Generate health recommendations based on stats."""
        recommendations = []
        
        if stats['success_rate'] < 0.8:
            recommendations.append("Investigate failing systems and add error recovery")
        
        if stats['jobs_under_5_min_rate'] < 0.8:
            recommendations.append("Optimize slow stages or increase resources")
        
        if stats['queue_size'] > 10:
            recommendations.append("Consider scaling up workers to reduce queue")
        
        if stats['cache_hit_rate'] < 0.3:
            recommendations.append("Review cache key generation for better hit rate")
        
        return recommendations
    
    async def shutdown(self):
        """Gracefully shutdown the coordinator."""
        logger.info("Shutting down pipeline coordinator...")
        
        # Cancel workers
        for worker in self.workers:
            worker.cancel()
        
        # Cancel monitor
        if self.monitor_task:
            self.monitor_task.cancel()
        
        # Wait for workers to finish
        await asyncio.gather(*self.workers, return_exceptions=True)
        
        logger.info("Pipeline coordinator shutdown complete")


# Singleton instance
_coordinator = None

def get_pipeline_coordinator(redis_client=None) -> IntelligentPipelineCoordinator:
    """Get the singleton pipeline coordinator."""
    global _coordinator
    if _coordinator is None:
        _coordinator = IntelligentPipelineCoordinator(redis_client=redis_client)
    return _coordinator