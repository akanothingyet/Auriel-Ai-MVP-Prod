"""
Async Job Queue System - Checkpoint 12.1.3
==========================================

Redis-based job queue system for heavy AI processing with worker processes,
status tracking, progress reporting, and resource allocation.
"""

import asyncio
import logging
import json
import time
import uuid
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import pickle
import traceback

import redis.asyncio as redis
from redis.exceptions import RedisError

from .protocol import (
    AIRequestMessage, AIResponseMessage, StatusUpdateMessage, 
    Priority, AIOperationType
)

logger = logging.getLogger(__name__)


class JobStatus(Enum):
    """Job status enumeration."""
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed" 
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


@dataclass
class JobInfo:
    """Job information structure."""
    job_id: str
    request_id: str
    operation: AIOperationType
    priority: Priority
    data: Dict[str, Any]
    status: JobStatus = JobStatus.PENDING
    progress: float = 0.0
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    worker_id: Optional[str] = None
    created_at: str = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    estimated_duration: Optional[int] = None  # seconds
    timeout_seconds: int = 300  # 5 minutes default
    retry_count: int = 0
    max_retries: int = 3
    callback_url: Optional[str] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = asdict(self)
        result['operation'] = self.operation.value if self.operation else None
        result['priority'] = self.priority.value if self.priority else None
        result['status'] = self.status.value
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'JobInfo':
        """Create from dictionary."""
        if 'operation' in data and data['operation']:
            data['operation'] = AIOperationType(data['operation'])
        if 'priority' in data and data['priority']:
            data['priority'] = Priority(data['priority'])
        if 'status' in data:
            data['status'] = JobStatus(data['status'])
        return cls(**data)


class WorkerPool:
    """Pool of worker processes for job execution."""
    
    def __init__(self, pool_size: int = 5):
        self.pool_size = pool_size
        self.workers: List[asyncio.Task] = []
        self.worker_stats: Dict[str, Dict[str, Any]] = {}
        self.running = False
    
    async def start(self, queue: 'AsyncJobQueue'):
        """Start all worker processes."""
        self.running = True
        self.workers = []
        
        for i in range(self.pool_size):
            worker_id = f"worker_{i}"
            worker_task = asyncio.create_task(
                self._worker_process(worker_id, queue)
            )
            self.workers.append(worker_task)
            
            # Initialize worker stats
            self.worker_stats[worker_id] = {
                "jobs_processed": 0,
                "total_processing_time": 0,
                "last_job_at": None,
                "current_job": None,
                "status": "idle"
            }
        
        logger.info(f"Started {self.pool_size} worker processes")
    
    async def stop(self):
        """Stop all worker processes."""
        self.running = False
        
        # Cancel all worker tasks
        for worker in self.workers:
            worker.cancel()
        
        # Wait for workers to finish
        if self.workers:
            await asyncio.gather(*self.workers, return_exceptions=True)
        
        logger.info("All worker processes stopped")
    
    async def _worker_process(self, worker_id: str, queue: 'AsyncJobQueue'):
        """Main worker process loop."""
        logger.info(f"Worker {worker_id} started")
        
        while self.running:
            try:
                # Get next job from queue
                job = await queue.dequeue_job(worker_id)
                
                if job is None:
                    # No jobs available, wait briefly
                    await asyncio.sleep(1)
                    continue
                
                # Update worker status
                self.worker_stats[worker_id]["current_job"] = job.job_id
                self.worker_stats[worker_id]["status"] = "processing"
                
                # Process the job
                start_time = time.time()
                await self._process_job(job, queue, worker_id)
                processing_time = time.time() - start_time
                
                # Update worker stats
                stats = self.worker_stats[worker_id]
                stats["jobs_processed"] += 1
                stats["total_processing_time"] += processing_time
                stats["last_job_at"] = datetime.utcnow().isoformat()
                stats["current_job"] = None
                stats["status"] = "idle"
                
            except asyncio.CancelledError:
                logger.info(f"Worker {worker_id} cancelled")
                break
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}", exc_info=True)
                await asyncio.sleep(5)  # Wait before retrying
    
    async def _process_job(self, job: JobInfo, queue: 'AsyncJobQueue', worker_id: str):
        """Process a single job."""
        try:
            logger.info(f"Worker {worker_id} processing job {job.job_id}")
            
            # Update job status to processing
            job.status = JobStatus.PROCESSING
            job.worker_id = worker_id
            job.started_at = datetime.utcnow().isoformat()
            await queue.update_job_status(job)
            
            # Import model manager
            from .model_manager import ModelManager
            model_manager = ModelManager()
            
            # Progress callback for status updates
            async def progress_callback(progress: float, step: str = None):
                job.progress = progress
                update_msg = StatusUpdateMessage(
                    request_id=job.request_id,
                    status="processing",
                    progress=progress,
                    current_step=step
                )
                await queue.publish_status_update(update_msg)
                await queue.update_job_status(job)
            
            # Execute the AI operation
            if job.operation == AIOperationType.PREDICT_VIRAL_SCORE:
                result = await model_manager.predict_viral_score_async(
                    job.data, progress_callback
                )
            elif job.operation == AIOperationType.RECOGNIZE_PATTERNS:
                result = await model_manager.recognize_patterns_async(
                    job.data, progress_callback
                )
            elif job.operation == AIOperationType.MODERATE_CONTENT:
                result = await model_manager.moderate_content_async(
                    job.data, progress_callback
                )
            elif job.operation == AIOperationType.PROCESS_VIDEO:
                result = await model_manager.process_video_async(
                    job.data, progress_callback
                )
            else:
                raise ValueError(f"Unsupported operation: {job.operation}")
            
            # Job completed successfully
            job.status = JobStatus.COMPLETED
            job.result = result
            job.progress = 1.0
            job.completed_at = datetime.utcnow().isoformat()
            await queue.update_job_status(job)
            
            # Send completion notification
            completion_msg = StatusUpdateMessage(
                request_id=job.request_id,
                status="completed",
                progress=1.0,
                metadata={"result": result}
            )
            await queue.publish_status_update(completion_msg)
            
            logger.info(f"Job {job.job_id} completed successfully")
            
        except asyncio.TimeoutError:
            logger.error(f"Job {job.job_id} timed out")
            job.status = JobStatus.TIMEOUT
            job.error = "Job execution timed out"
            await queue.update_job_status(job)
            
        except Exception as e:
            logger.error(f"Job {job.job_id} failed: {e}", exc_info=True)
            job.status = JobStatus.FAILED
            job.error = str(e)
            job.retry_count += 1
            
            # Check if we should retry
            if job.retry_count < job.max_retries:
                logger.info(f"Retrying job {job.job_id} (attempt {job.retry_count + 1})")
                job.status = JobStatus.QUEUED
                await queue.enqueue_job_object(job)
            else:
                logger.error(f"Job {job.job_id} failed permanently after {job.retry_count} retries")
                await queue.update_job_status(job)
    
    def get_worker_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all workers."""
        return self.worker_stats.copy()


class AsyncJobQueue:
    """Redis-based async job queue with worker management."""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.worker_pool = WorkerPool()
        
        # Redis keys
        self.queue_key = "ai_bridge:job_queue"
        self.priority_queue_key = "ai_bridge:priority_queue"
        self.job_data_key = "ai_bridge:job_data"
        self.job_status_key = "ai_bridge:job_status"
        self.status_updates_key = "ai_bridge:status_updates"
        
        # Priority queue mappings
        self.priority_queues = {
            Priority.CRITICAL: f"{self.priority_queue_key}:critical",
            Priority.HIGH: f"{self.priority_queue_key}:high", 
            Priority.MEDIUM: f"{self.priority_queue_key}:medium",
            Priority.LOW: f"{self.priority_queue_key}:low"
        }
    
    async def initialize(self):
        """Initialize the job queue."""
        try:
            # Test Redis connection
            await self.redis.ping()
            logger.info("Job queue initialized with Redis connection")
        except RedisError as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    async def enqueue_job(self, request: AIRequestMessage) -> str:
        """Enqueue a new job and return job ID."""
        job_id = str(uuid.uuid4())
        
        job = JobInfo(
            job_id=job_id,
            request_id=request.request_id,
            operation=request.operation,
            priority=request.priority,
            data=request.data,
            status=JobStatus.QUEUED,
            timeout_seconds=request.timeout_seconds or 300,
            callback_url=request.callback_url
        )
        
        await self.enqueue_job_object(job)
        return job_id
    
    async def enqueue_job_object(self, job: JobInfo):
        """Enqueue a job object."""
        try:
            # Store job data
            job_data = json.dumps(job.to_dict())
            await self.redis.hset(self.job_data_key, job.job_id, job_data)
            
            # Add to appropriate priority queue
            priority_queue = self.priority_queues[job.priority]
            await self.redis.lpush(priority_queue, job.job_id)
            
            logger.info(f"Job {job.job_id} enqueued with priority {job.priority.value}")
            
        except RedisError as e:
            logger.error(f"Failed to enqueue job {job.job_id}: {e}")
            raise
    
    async def dequeue_job(self, worker_id: str) -> Optional[JobInfo]:
        """Dequeue the next job based on priority."""
        try:
            # Check queues in priority order
            for priority in [Priority.CRITICAL, Priority.HIGH, Priority.MEDIUM, Priority.LOW]:
                priority_queue = self.priority_queues[priority]
                
                # Try to pop from this priority queue
                job_id = await self.redis.rpop(priority_queue)
                if job_id:
                    job_id = job_id.decode('utf-8')
                    
                    # Get job data
                    job_data = await self.redis.hget(self.job_data_key, job_id)
                    if job_data:
                        job_dict = json.loads(job_data)
                        job = JobInfo.from_dict(job_dict)
                        return job
                    else:
                        logger.warning(f"Job data not found for job {job_id}")
            
            return None  # No jobs available
            
        except RedisError as e:
            logger.error(f"Failed to dequeue job: {e}")
            raise
    
    async def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific job."""
        try:
            job_data = await self.redis.hget(self.job_data_key, job_id)
            if job_data:
                job_dict = json.loads(job_data)
                return job_dict
            return None
            
        except RedisError as e:
            logger.error(f"Failed to get job status for {job_id}: {e}")
            raise
    
    async def update_job_status(self, job: JobInfo):
        """Update job status in Redis."""
        try:
            job_data = json.dumps(job.to_dict())
            await self.redis.hset(self.job_data_key, job.job_id, job_data)
            
        except RedisError as e:
            logger.error(f"Failed to update job status for {job.job_id}: {e}")
            raise
    
    async def publish_status_update(self, update: StatusUpdateMessage):
        """Publish status update to subscribers."""
        try:
            update_data = json.dumps(update.to_dict())
            await self.redis.publish(self.status_updates_key, update_data)
            
        except RedisError as e:
            logger.error(f"Failed to publish status update: {e}")
    
    async def subscribe_to_updates(self, callback: Callable[[StatusUpdateMessage], None]):
        """Subscribe to status updates."""
        try:
            pubsub = self.redis.pubsub()
            await pubsub.subscribe(self.status_updates_key)
            
            async for message in pubsub.listen():
                if message['type'] == 'message':
                    update_data = json.loads(message['data'])
                    update = StatusUpdateMessage(**update_data)
                    await callback(update)
                    
        except RedisError as e:
            logger.error(f"Failed to subscribe to updates: {e}")
    
    async def get_queue_size(self) -> int:
        """Get total number of queued jobs."""
        total = 0
        for priority_queue in self.priority_queues.values():
            size = await self.redis.llen(priority_queue)
            total += size
        return total
    
    async def get_queue_stats(self) -> Dict[str, Any]:
        """Get comprehensive queue statistics."""
        stats = {
            "total_queued": await self.get_queue_size(),
            "priority_breakdown": {},
            "worker_stats": self.worker_pool.get_worker_stats()
        }
        
        # Get breakdown by priority
        for priority, queue_key in self.priority_queues.items():
            size = await self.redis.llen(queue_key)
            stats["priority_breakdown"][priority.value] = size
        
        return stats
    
    async def start_workers(self):
        """Start worker pool."""
        await self.worker_pool.start(self)
    
    async def stop_workers(self):
        """Stop worker pool."""
        await self.worker_pool.stop()
    
    async def health_check(self) -> bool:
        """Check if job queue is healthy."""
        try:
            await self.redis.ping()
            return True
        except Exception:
            return False
    
    async def cleanup_completed_jobs(self, max_age_hours: int = 24):
        """Clean up old completed jobs."""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
            
            # Get all job IDs
            all_jobs = await self.redis.hgetall(self.job_data_key)
            
            cleaned_count = 0
            for job_id, job_data in all_jobs.items():
                job_dict = json.loads(job_data)
                job = JobInfo.from_dict(job_dict)
                
                # Check if job is old and completed/failed
                if job.completed_at and job.status in [JobStatus.COMPLETED, JobStatus.FAILED]:
                    completed_time = datetime.fromisoformat(job.completed_at)
                    if completed_time < cutoff_time:
                        await self.redis.hdel(self.job_data_key, job_id)
                        cleaned_count += 1
            
            logger.info(f"Cleaned up {cleaned_count} old jobs")
            
        except Exception as e:
            logger.error(f"Failed to cleanup jobs: {e}")


# Utility functions for job management
async def create_job_queue(redis_url: str = "redis://localhost:6379") -> AsyncJobQueue:
    """Create and initialize an async job queue."""
    redis_client = redis.from_url(redis_url)
    queue = AsyncJobQueue(redis_client)
    await queue.initialize()
    return queue