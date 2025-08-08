"""
Batch Scene Detection Processor
===============================

High-performance batch processing system for scene detection across multiple videos.
Supports parallel processing, queue management, and progress tracking.

Features:
- Parallel video processing
- Progress tracking and reporting
- Error handling and recovery
- Resource optimization
- Queue-based processing
- Results aggregation
"""

import asyncio
import logging
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable, Union
import json
from queue import Queue
import threading

from .scene_detection_engine import (
    SceneDetectionEngine, 
    SceneDetectionRequest, 
    SceneDetectionResult,
    create_scene_detection_engine
)

logger = logging.getLogger(__name__)


@dataclass
class BatchRequest:
    """Request for batch scene detection processing."""
    batch_id: str
    video_files: List[str]
    base_request: SceneDetectionRequest
    parallel_workers: int = 4
    progress_callback: Optional[Callable[[str, float], None]] = None
    error_callback: Optional[Callable[[str, Exception], None]] = None
    output_directory: Optional[str] = None


@dataclass
class BatchResult:
    """Result of batch scene detection processing."""
    batch_id: str
    total_videos: int
    successful_videos: int
    failed_videos: int
    results: List[SceneDetectionResult]
    errors: Dict[str, str]
    total_processing_time: float
    average_processing_time: float
    performance_summary: Dict[str, Any]


@dataclass
class ProcessingJob:
    """Individual processing job in the batch."""
    job_id: str
    video_path: str
    request: SceneDetectionRequest
    status: str = "pending"  # pending, processing, completed, failed
    result: Optional[SceneDetectionResult] = None
    error: Optional[str] = None
    processing_time: float = 0.0


class BatchProgressTracker:
    """Tracks progress across batch processing jobs."""
    
    def __init__(self, total_jobs: int):
        self.total_jobs = total_jobs
        self.completed_jobs = 0
        self.failed_jobs = 0
        self.processing_jobs = 0
        self.start_time = time.time()
        self.lock = threading.Lock()
    
    def update_job_status(self, status: str):
        """Update job status and progress."""
        with self.lock:
            if status == "completed":
                self.completed_jobs += 1
                self.processing_jobs -= 1
            elif status == "failed":
                self.failed_jobs += 1
                self.processing_jobs -= 1
            elif status == "processing":
                self.processing_jobs += 1
    
    def get_progress(self) -> Dict[str, Any]:
        """Get current progress statistics."""
        with self.lock:
            elapsed_time = time.time() - self.start_time
            completed = self.completed_jobs + self.failed_jobs
            progress_pct = (completed / self.total_jobs) * 100 if self.total_jobs > 0 else 0
            
            eta = 0
            if completed > 0 and progress_pct < 100:
                rate = completed / elapsed_time
                remaining_jobs = self.total_jobs - completed
                eta = remaining_jobs / rate
            
            return {
                'total_jobs': self.total_jobs,
                'completed': self.completed_jobs,
                'failed': self.failed_jobs,
                'processing': self.processing_jobs,
                'progress_percentage': progress_pct,
                'elapsed_time': elapsed_time,
                'estimated_remaining_time': eta,
                'processing_rate': completed / elapsed_time if elapsed_time > 0 else 0
            }


class SceneBatchProcessor:
    """High-performance batch processor for scene detection."""
    
    def __init__(self, max_workers: int = 4):
        """
        Initialize batch processor.
        
        Args:
            max_workers: Maximum number of parallel workers
        """
        self.max_workers = max_workers
        self.job_queue = Queue()
        self.results_queue = Queue()
        self.active_jobs: Dict[str, ProcessingJob] = {}
        self.is_processing = False
        
        logger.info(f"Batch processor initialized with {max_workers} workers")
    
    async def process_batch(self, batch_request: BatchRequest) -> BatchResult:
        """
        Process a batch of videos for scene detection.
        
        Args:
            batch_request: Batch processing request
            
        Returns:
            BatchResult with aggregated results
        """
        start_time = time.time()
        
        try:
            logger.info(f"Starting batch processing: {batch_request.batch_id}")
            logger.info(f"Processing {len(batch_request.video_files)} videos with {batch_request.parallel_workers} workers")
            
            # Create processing jobs
            jobs = self._create_processing_jobs(batch_request)
            
            # Initialize progress tracker
            progress_tracker = BatchProgressTracker(len(jobs))
            
            # Process jobs in parallel
            results = await self._process_jobs_parallel(jobs, batch_request, progress_tracker)
            
            # Aggregate results
            batch_result = self._aggregate_results(batch_request, results, start_time, progress_tracker)
            
            # Save batch results if output directory specified
            if batch_request.output_directory:
                await self._save_batch_results(batch_result, batch_request.output_directory)
            
            processing_time = time.time() - start_time
            logger.info(f"Batch processing completed in {processing_time:.2f}s")
            logger.info(f"Success rate: {batch_result.successful_videos}/{batch_result.total_videos}")
            
            return batch_result
            
        except Exception as e:
            logger.error(f"Batch processing failed: {e}")
            raise
    
    def _create_processing_jobs(self, batch_request: BatchRequest) -> List[ProcessingJob]:
        """Create individual processing jobs from batch request."""
        jobs = []
        
        for i, video_path in enumerate(batch_request.video_files):
            # Create individual request based on batch request
            request = SceneDetectionRequest(
                request_id=f"{batch_request.batch_id}_video_{i}",
                video_file_path=video_path,
                detection_threshold=batch_request.base_request.detection_threshold,
                content_aware=batch_request.base_request.content_aware,
                adaptive_threshold=batch_request.base_request.adaptive_threshold,
                min_scene_length=batch_request.base_request.min_scene_length,
                max_scene_length=batch_request.base_request.max_scene_length,
                viral_hook_detection=batch_request.base_request.viral_hook_detection,
                hook_length_range=batch_request.base_request.hook_length_range,
                export_format=batch_request.base_request.export_format,
                gpu_acceleration=batch_request.base_request.gpu_acceleration,
                batch_size=batch_request.base_request.batch_size,
                integration_options=batch_request.base_request.integration_options
            )
            
            job = ProcessingJob(
                job_id=f"{batch_request.batch_id}_job_{i}",
                video_path=video_path,
                request=request
            )
            jobs.append(job)
        
        return jobs
    
    async def _process_jobs_parallel(self, jobs: List[ProcessingJob], 
                                   batch_request: BatchRequest, 
                                   progress_tracker: BatchProgressTracker) -> List[ProcessingJob]:
        """Process jobs in parallel using asyncio."""
        # Create semaphore to limit concurrent processing
        semaphore = asyncio.Semaphore(batch_request.parallel_workers)
        
        async def process_single_job(job: ProcessingJob) -> ProcessingJob:
            async with semaphore:
                try:
                    # Update status
                    job.status = "processing"
                    progress_tracker.update_job_status("processing")
                    
                    # Notify progress callback
                    if batch_request.progress_callback:
                        progress = progress_tracker.get_progress()
                        batch_request.progress_callback(job.job_id, progress['progress_percentage'])
                    
                    # Create engine and process
                    engine = await create_scene_detection_engine()
                    start_time = time.time()
                    
                    result = await engine.detect_scenes_comprehensive(job.request)
                    
                    job.result = result
                    job.status = "completed"
                    job.processing_time = time.time() - start_time
                    progress_tracker.update_job_status("completed")
                    
                    logger.info(f"Job {job.job_id} completed in {job.processing_time:.2f}s")
                    
                except Exception as e:
                    job.status = "failed"
                    job.error = str(e)
                    progress_tracker.update_job_status("failed")
                    
                    logger.error(f"Job {job.job_id} failed: {e}")
                    
                    # Notify error callback
                    if batch_request.error_callback:
                        batch_request.error_callback(job.job_id, e)
                
                return job
        
        # Process all jobs concurrently
        processed_jobs = await asyncio.gather(*[process_single_job(job) for job in jobs])
        
        return processed_jobs
    
    def _aggregate_results(self, batch_request: BatchRequest, 
                          jobs: List[ProcessingJob], 
                          start_time: float,
                          progress_tracker: BatchProgressTracker) -> BatchResult:
        """Aggregate individual job results into batch result."""
        successful_results = []
        errors = {}
        total_processing_time = 0.0
        
        for job in jobs:
            if job.status == "completed" and job.result:
                successful_results.append(job.result)
                total_processing_time += job.processing_time
            elif job.status == "failed" and job.error:
                errors[job.video_path] = job.error
        
        batch_processing_time = time.time() - start_time
        average_processing_time = total_processing_time / len(successful_results) if successful_results else 0
        
        # Create performance summary
        performance_summary = {
            'batch_processing_time': batch_processing_time,
            'total_video_processing_time': total_processing_time,
            'parallel_efficiency': total_processing_time / (batch_processing_time * batch_request.parallel_workers) if batch_processing_time > 0 else 0,
            'average_scenes_per_video': sum(len(r.scene_boundaries) for r in successful_results) / len(successful_results) if successful_results else 0,
            'average_hooks_per_video': sum(len(r.viral_hooks) for r in successful_results) / len(successful_results) if successful_results else 0,
            'total_scenes_detected': sum(len(r.scene_boundaries) for r in successful_results),
            'total_hooks_detected': sum(len(r.viral_hooks) for r in successful_results),
            'progress_stats': progress_tracker.get_progress()
        }
        
        return BatchResult(
            batch_id=batch_request.batch_id,
            total_videos=len(batch_request.video_files),
            successful_videos=len(successful_results),
            failed_videos=len(errors),
            results=successful_results,
            errors=errors,
            total_processing_time=batch_processing_time,
            average_processing_time=average_processing_time,
            performance_summary=performance_summary
        )
    
    async def _save_batch_results(self, batch_result: BatchResult, output_directory: str):
        """Save batch results to output directory."""
        output_path = Path(output_directory)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Save batch summary
        summary_data = {
            'batch_id': batch_result.batch_id,
            'summary': {
                'total_videos': batch_result.total_videos,
                'successful_videos': batch_result.successful_videos,
                'failed_videos': batch_result.failed_videos,
                'total_processing_time': batch_result.total_processing_time,
                'average_processing_time': batch_result.average_processing_time
            },
            'performance': batch_result.performance_summary,
            'errors': batch_result.errors
        }
        
        summary_file = output_path / f"{batch_result.batch_id}_summary.json"
        with open(summary_file, 'w') as f:
            json.dump(summary_data, f, indent=2)
        
        # Save individual results
        for result in batch_result.results:
            result_file = output_path / f"{result.request_id}_result.json"
            result_data = {
                'request_id': result.request_id,
                'video_file': result.video_file_path,
                'scenes': len(result.scene_boundaries),
                'optimal_cuts': len(result.optimal_cuts),
                'viral_hooks': len(result.viral_hooks),
                'processing_time': result.processing_time,
                'performance_metrics': result.performance_metrics
            }
            
            with open(result_file, 'w') as f:
                json.dump(result_data, f, indent=2)
        
        logger.info(f"Batch results saved to {output_directory}")
    
    def get_processing_status(self) -> Dict[str, Any]:
        """Get current processing status."""
        return {
            'is_processing': self.is_processing,
            'active_jobs': len(self.active_jobs),
            'max_workers': self.max_workers,
            'queue_size': self.job_queue.qsize()
        }


# Convenience functions for batch processing

async def process_video_batch(video_files: List[str], 
                            batch_id: str = None,
                            detection_threshold: float = 0.3,
                            parallel_workers: int = 4,
                            output_directory: str = None,
                            progress_callback: Callable[[str, float], None] = None) -> BatchResult:
    """
    Convenience function to process a batch of videos.
    
    Args:
        video_files: List of video file paths
        batch_id: Optional batch identifier
        detection_threshold: Scene detection threshold
        parallel_workers: Number of parallel workers
        output_directory: Optional output directory for results
        progress_callback: Optional progress callback function
        
    Returns:
        BatchResult with processing results
    """
    if batch_id is None:
        batch_id = f"batch_{int(time.time())}"
    
    # Create base request
    base_request = SceneDetectionRequest(
        request_id="base",
        video_file_path="",  # Will be set per video
        detection_threshold=detection_threshold,
        content_aware=True,
        adaptive_threshold=True,
        viral_hook_detection=True,
        export_format="json"
    )
    
    # Create batch request
    batch_request = BatchRequest(
        batch_id=batch_id,
        video_files=video_files,
        base_request=base_request,
        parallel_workers=parallel_workers,
        progress_callback=progress_callback,
        output_directory=output_directory
    )
    
    # Process batch
    processor = SceneBatchProcessor(max_workers=parallel_workers)
    return await processor.process_batch(batch_request)


async def process_directory_batch(directory_path: str,
                                file_extensions: List[str] = None,
                                **kwargs) -> BatchResult:
    """
    Process all videos in a directory.
    
    Args:
        directory_path: Directory containing video files
        file_extensions: List of video file extensions to process
        **kwargs: Additional arguments passed to process_video_batch
        
    Returns:
        BatchResult with processing results
    """
    if file_extensions is None:
        file_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv']
    
    directory = Path(directory_path)
    if not directory.exists():
        raise FileNotFoundError(f"Directory not found: {directory_path}")
    
    # Find video files
    video_files = []
    for ext in file_extensions:
        video_files.extend(str(f) for f in directory.glob(f"*{ext}"))
        video_files.extend(str(f) for f in directory.glob(f"*{ext.upper()}"))
    
    if not video_files:
        raise ValueError(f"No video files found in {directory_path}")
    
    logger.info(f"Found {len(video_files)} video files in {directory_path}")
    
    return await process_video_batch(video_files, **kwargs)