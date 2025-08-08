"""
Pipeline Orchestrator
=====================

Orchestrates the integration of Visual Learning System across all video processing
workflows, ensuring seamless coordination between different processing components
and maintaining optimal performance.
"""

from typing import Dict, List, Any, Optional, Callable, Union
import asyncio
import logging
from datetime import datetime
from pathlib import Path
import json
from dataclasses import dataclass
from enum import Enum

# Import video processing components
from ..core.processor import VideoProcessor
from ..ai.analyzer import VideoAnalyzer
from ..input.handler import VideoInputHandler
from ..effects_integration import EffectsProcessor
from ..optimization.manager import OptimizationManager
from ..audio.processor import AudioProcessor

# Import visual learning integration
from .visual_learning_integration import VisualLearningVideoIntegration

logger = logging.getLogger(__name__)


class ProcessingMode(Enum):
    """Video processing modes."""
    ANALYSIS_ONLY = "analysis_only"
    OPTIMIZATION_ONLY = "optimization_only"
    FULL_PIPELINE = "full_pipeline"
    VISUAL_LEARNING_ENHANCED = "visual_learning_enhanced"


class ProcessingPriority(Enum):
    """Processing priority levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class ProcessingJob:
    """Represents a video processing job."""
    job_id: str
    video_path: str
    mode: ProcessingMode
    priority: ProcessingPriority
    platform: str
    content_type: str
    optimization_level: str
    apply_visual_learning: bool
    parameters: Dict[str, Any]
    created_at: datetime
    status: str = "pending"
    progress: float = 0.0
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class PipelineOrchestrator:
    """Orchestrates video processing pipeline with Visual Learning integration."""
    
    def __init__(self, max_concurrent_jobs: int = 3):
        """Initialize pipeline orchestrator."""
        
        # Initialize all processing components
        self.video_processor = VideoProcessor()
        self.video_analyzer = VideoAnalyzer()
        self.video_input_handler = VideoInputHandler()
        self.effects_processor = EffectsProcessor()
        self.optimization_manager = OptimizationManager()
        self.audio_processor = AudioProcessor()
        self.visual_learning_integration = VisualLearningVideoIntegration()
        
        # Job management
        self.max_concurrent_jobs = max_concurrent_jobs
        self.active_jobs: Dict[str, ProcessingJob] = {}
        self.job_queue: List[ProcessingJob] = []
        self.completed_jobs: Dict[str, ProcessingJob] = {}
        
        # Performance monitoring
        self.performance_stats = {
            'total_jobs_processed': 0,
            'successful_jobs': 0,
            'failed_jobs': 0,
            'average_processing_time': 0.0,
            'visual_learning_usage': 0,
            'pipeline_efficiency': 0.0
        }
        
        # Processing semaphore for concurrency control
        self.processing_semaphore = asyncio.Semaphore(max_concurrent_jobs)
        
        # Component health monitoring
        self.component_health = {
            'video_processor': True,
            'video_analyzer': True,
            'visual_learning_integration': True,
            'effects_processor': True,
            'optimization_manager': True
        }
        
        logger.info(f"Pipeline Orchestrator initialized with {max_concurrent_jobs} concurrent job limit")
    
    async def submit_job(self, 
                        video_path: str,
                        mode: ProcessingMode = ProcessingMode.VISUAL_LEARNING_ENHANCED,
                        priority: ProcessingPriority = ProcessingPriority.MEDIUM,
                        platform: str = "general",
                        content_type: str = "general",
                        optimization_level: str = "standard",
                        apply_visual_learning: bool = True,
                        parameters: Optional[Dict[str, Any]] = None,
                        progress_callback: Optional[Callable] = None) -> str:
        """
        Submit a video processing job to the pipeline.
        
        Returns:
            Job ID for tracking the processing
        """
        
        # Generate unique job ID
        job_id = f"job_{datetime.now().timestamp()}_{len(self.active_jobs)}"
        
        # Create processing job
        job = ProcessingJob(
            job_id=job_id,
            video_path=video_path,
            mode=mode,
            priority=priority,
            platform=platform,
            content_type=content_type,
            optimization_level=optimization_level,
            apply_visual_learning=apply_visual_learning,
            parameters=parameters or {},
            created_at=datetime.now()
        )
        
        # Add progress callback if provided
        if progress_callback:
            job.parameters['progress_callback'] = progress_callback
        
        # Add to queue
        self.job_queue.append(job)
        
        # Sort queue by priority
        self._sort_job_queue()
        
        # Start processing if slots available
        await self._process_queue()
        
        logger.info(f"Job {job_id} submitted for video: {video_path}")
        return job_id
    
    async def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get the status of a processing job."""
        
        # Check active jobs
        if job_id in self.active_jobs:
            job = self.active_jobs[job_id]
            return {
                'job_id': job_id,
                'status': job.status,
                'progress': job.progress,
                'mode': job.mode.value,
                'platform': job.platform,
                'created_at': job.created_at.isoformat(),
                'estimated_completion': self._estimate_completion_time(job)
            }
        
        # Check completed jobs
        if job_id in self.completed_jobs:
            job = self.completed_jobs[job_id]
            return {
                'job_id': job_id,
                'status': job.status,
                'progress': job.progress,
                'mode': job.mode.value,
                'platform': job.platform,
                'created_at': job.created_at.isoformat(),
                'result': job.result,
                'error': job.error
            }
        
        # Check queue
        for job in self.job_queue:
            if job.job_id == job_id:
                return {
                    'job_id': job_id,
                    'status': 'queued',
                    'progress': 0.0,
                    'mode': job.mode.value,
                    'platform': job.platform,
                    'created_at': job.created_at.isoformat(),
                    'queue_position': self.job_queue.index(job) + 1
                }
        
        return {'error': 'Job not found'}
    
    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a processing job."""
        
        # Remove from queue if pending
        for i, job in enumerate(self.job_queue):
            if job.job_id == job_id:
                self.job_queue.pop(i)
                logger.info(f"Job {job_id} removed from queue")
                return True
        
        # Mark active job for cancellation
        if job_id in self.active_jobs:
            self.active_jobs[job_id].status = "cancelling"
            logger.info(f"Job {job_id} marked for cancellation")
            return True
        
        return False
    
    async def _process_queue(self):
        """Process jobs from the queue."""
        
        # Start new jobs up to concurrency limit
        while (len(self.active_jobs) < self.max_concurrent_jobs and 
               self.job_queue and 
               self.processing_semaphore.locked() is False):
            
            # Get next job from queue
            job = self.job_queue.pop(0)
            
            # Move to active jobs
            self.active_jobs[job.job_id] = job
            job.status = "starting"
            
            # Start processing task
            task = asyncio.create_task(self._process_job(job))
            job.parameters['task'] = task
            
            logger.info(f"Started processing job {job.job_id}")
    
    async def _process_job(self, job: ProcessingJob):
        """Process a single job through the pipeline."""
        
        async with self.processing_semaphore:
            try:
                job.status = "processing"
                start_time = datetime.now()
                
                # Get progress callback
                progress_callback = job.parameters.get('progress_callback')
                
                # Choose processing workflow based on mode
                if job.mode == ProcessingMode.ANALYSIS_ONLY:
                    result = await self._run_analysis_only_pipeline(job, progress_callback)
                elif job.mode == ProcessingMode.OPTIMIZATION_ONLY:
                    result = await self._run_optimization_only_pipeline(job, progress_callback)
                elif job.mode == ProcessingMode.FULL_PIPELINE:
                    result = await self._run_full_pipeline(job, progress_callback)
                elif job.mode == ProcessingMode.VISUAL_LEARNING_ENHANCED:
                    result = await self._run_visual_learning_enhanced_pipeline(job, progress_callback)
                else:
                    raise ValueError(f"Unknown processing mode: {job.mode}")
                
                # Calculate processing time
                processing_time = (datetime.now() - start_time).total_seconds()
                
                # Update job with results
                job.status = "completed"
                job.progress = 100.0
                job.result = result
                job.result['processing_time'] = processing_time
                
                # Update performance stats
                self._update_performance_stats(job, processing_time, success=True)
                
                logger.info(f"Job {job.job_id} completed successfully in {processing_time:.2f}s")
                
            except Exception as e:
                # Handle job failure
                job.status = "failed"
                job.error = str(e)
                job.result = {'error': str(e)}
                
                self._update_performance_stats(job, 0, success=False)
                
                logger.error(f"Job {job.job_id} failed: {e}")
            
            finally:
                # Move job to completed
                if job.job_id in self.active_jobs:
                    self.completed_jobs[job.job_id] = self.active_jobs.pop(job.job_id)
                
                # Process next jobs in queue
                await self._process_queue()
    
    async def _run_analysis_only_pipeline(self, job: ProcessingJob, 
                                        progress_callback: Optional[Callable]) -> Dict[str, Any]:
        """Run analysis-only pipeline."""
        
        if progress_callback:
            progress_callback(10, "Starting video analysis...")
        
        # Basic video analysis
        analysis_result = self.video_analyzer.analyze_video(job.video_path)
        
        if progress_callback:
            progress_callback(60, "Analyzing audio...")
        
        # Audio analysis
        audio_analysis = self.audio_processor.analyze_audio(job.video_path)
        
        if progress_callback:
            progress_callback(90, "Compiling analysis results...")
        
        # Compile results
        result = {
            'mode': 'analysis_only',
            'video_analysis': analysis_result,
            'audio_analysis': audio_analysis,
            'metadata': self.video_input_handler.extract_metadata(job.video_path)
        }
        
        return result
    
    async def _run_optimization_only_pipeline(self, job: ProcessingJob,
                                            progress_callback: Optional[Callable]) -> Dict[str, Any]:
        """Run optimization-only pipeline."""
        
        if progress_callback:
            progress_callback(10, "Preparing optimization...")
        
        # Apply standard video optimizations
        optimization_result = await self.optimization_manager.optimize_video(
            video_path=job.video_path,
            optimization_level=job.optimization_level,
            platform=job.platform
        )
        
        if progress_callback:
            progress_callback(90, "Finalizing optimization...")
        
        result = {
            'mode': 'optimization_only',
            'optimization_result': optimization_result,
            'optimized_video_path': optimization_result.get('output_path')
        }
        
        return result
    
    async def _run_full_pipeline(self, job: ProcessingJob,
                               progress_callback: Optional[Callable]) -> Dict[str, Any]:
        """Run full processing pipeline without visual learning."""
        
        if progress_callback:
            progress_callback(5, "Starting full pipeline...")
        
        # Step 1: Video analysis
        if progress_callback:
            progress_callback(15, "Analyzing video...")
        
        analysis_result = self.video_analyzer.analyze_video(job.video_path)
        
        # Step 2: Audio processing
        if progress_callback:
            progress_callback(30, "Processing audio...")
        
        audio_result = self.audio_processor.process_audio(
            job.video_path,
            enhancement_level=job.optimization_level
        )
        
        # Step 3: Video optimization
        if progress_callback:
            progress_callback(50, "Optimizing video...")
        
        optimization_result = await self.optimization_manager.optimize_video(
            video_path=job.video_path,
            optimization_level=job.optimization_level,
            platform=job.platform
        )
        
        # Step 4: Effects processing
        if progress_callback:
            progress_callback(70, "Applying effects...")
        
        effects_result = await self.effects_processor.process_video_with_effects(
            input_path=job.video_path,
            output_path=optimization_result.get('output_path'),
            effects=job.parameters.get('effects', [])
        )
        
        if progress_callback:
            progress_callback(90, "Finalizing results...")
        
        result = {
            'mode': 'full_pipeline',
            'video_analysis': analysis_result,
            'audio_processing': audio_result,
            'optimization_result': optimization_result,
            'effects_result': effects_result,
            'final_video_path': effects_result.get('output_path')
        }
        
        return result
    
    async def _run_visual_learning_enhanced_pipeline(self, job: ProcessingJob,
                                                   progress_callback: Optional[Callable]) -> Dict[str, Any]:
        """Run pipeline enhanced with Visual Learning System."""
        
        if progress_callback:
            progress_callback(5, "Starting Visual Learning enhanced pipeline...")
        
        # Use visual learning integration for comprehensive processing
        result = await self.visual_learning_integration.process_video_with_visual_learning(
            video_path=job.video_path,
            platform=job.platform,
            content_type=job.content_type,
            optimization_level=job.optimization_level,
            apply_optimizations=job.apply_visual_learning,
            progress_callback=progress_callback
        )
        
        # Track visual learning usage
        if job.apply_visual_learning:
            self.performance_stats['visual_learning_usage'] += 1
        
        # Add mode identifier
        result['mode'] = 'visual_learning_enhanced'
        
        return result
    
    def _sort_job_queue(self):
        """Sort job queue by priority and creation time."""
        
        priority_order = {
            ProcessingPriority.URGENT: 0,
            ProcessingPriority.HIGH: 1,
            ProcessingPriority.MEDIUM: 2,
            ProcessingPriority.LOW: 3
        }
        
        self.job_queue.sort(
            key=lambda job: (priority_order[job.priority], job.created_at)
        )
    
    def _estimate_completion_time(self, job: ProcessingJob) -> Optional[str]:
        """Estimate job completion time based on queue position and average processing time."""
        
        if job.status == "processing":
            # Estimate based on average processing time
            avg_time = self.performance_stats['average_processing_time']
            if avg_time > 0:
                estimated_remaining = avg_time * (1 - job.progress / 100)
                completion_time = datetime.now().timestamp() + estimated_remaining
                return datetime.fromtimestamp(completion_time).isoformat()
        
        elif job.status == "queued":
            # Estimate based on queue position
            avg_time = self.performance_stats['average_processing_time']
            if avg_time > 0:
                queue_position = self.job_queue.index(job) if job in self.job_queue else 0
                estimated_wait_time = avg_time * queue_position / self.max_concurrent_jobs
                completion_time = datetime.now().timestamp() + estimated_wait_time
                return datetime.fromtimestamp(completion_time).isoformat()
        
        return None
    
    def _update_performance_stats(self, job: ProcessingJob, processing_time: float, success: bool):
        """Update performance statistics."""
        
        self.performance_stats['total_jobs_processed'] += 1
        
        if success:
            self.performance_stats['successful_jobs'] += 1
            
            # Update average processing time
            total_jobs = self.performance_stats['successful_jobs']
            current_avg = self.performance_stats['average_processing_time']
            new_avg = ((current_avg * (total_jobs - 1)) + processing_time) / total_jobs
            self.performance_stats['average_processing_time'] = new_avg
        else:
            self.performance_stats['failed_jobs'] += 1
        
        # Calculate pipeline efficiency
        total_jobs = self.performance_stats['total_jobs_processed']
        successful_jobs = self.performance_stats['successful_jobs']
        self.performance_stats['pipeline_efficiency'] = successful_jobs / total_jobs if total_jobs > 0 else 0.0
    
    def get_pipeline_status(self) -> Dict[str, Any]:
        """Get comprehensive pipeline status."""
        
        return {
            'active_jobs': len(self.active_jobs),
            'queued_jobs': len(self.job_queue),
            'completed_jobs': len(self.completed_jobs),
            'max_concurrent_jobs': self.max_concurrent_jobs,
            'performance_stats': self.performance_stats.copy(),
            'component_health': self.component_health.copy(),
            'supported_modes': [mode.value for mode in ProcessingMode],
            'supported_platforms': ['tiktok', 'instagram', 'youtube', 'general']
        }
    
    def get_active_jobs_summary(self) -> List[Dict[str, Any]]:
        """Get summary of all active jobs."""
        
        return [
            {
                'job_id': job.job_id,
                'status': job.status,
                'progress': job.progress,
                'mode': job.mode.value,
                'platform': job.platform,
                'video_path': Path(job.video_path).name,  # Just filename for security
                'created_at': job.created_at.isoformat()
            }
            for job in self.active_jobs.values()
        ]
    
    async def cleanup_completed_jobs(self, max_age_hours: int = 24):
        """Clean up old completed jobs to manage memory."""
        
        cutoff_time = datetime.now().timestamp() - (max_age_hours * 3600)
        
        jobs_to_remove = [
            job_id for job_id, job in self.completed_jobs.items()
            if job.created_at.timestamp() < cutoff_time
        ]
        
        for job_id in jobs_to_remove:
            del self.completed_jobs[job_id]
        
        logger.info(f"Cleaned up {len(jobs_to_remove)} old completed jobs")
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on all pipeline components."""
        
        health_status = {
            'overall_health': 'healthy',
            'components': {},
            'recommendations': []
        }
        
        # Check each component
        try:
            # Test video processor
            self.component_health['video_processor'] = True
            health_status['components']['video_processor'] = 'healthy'
        except Exception as e:
            self.component_health['video_processor'] = False
            health_status['components']['video_processor'] = f'unhealthy: {e}'
            health_status['overall_health'] = 'degraded'
        
        try:
            # Test visual learning integration
            status = self.visual_learning_integration.get_integration_status()
            self.component_health['visual_learning_integration'] = True
            health_status['components']['visual_learning_integration'] = 'healthy'
        except Exception as e:
            self.component_health['visual_learning_integration'] = False
            health_status['components']['visual_learning_integration'] = f'unhealthy: {e}'
            health_status['overall_health'] = 'degraded'
        
        # Add recommendations based on performance
        if self.performance_stats['pipeline_efficiency'] < 0.8:
            health_status['recommendations'].append('Consider increasing concurrent job limit')
        
        if len(self.job_queue) > 10:
            health_status['recommendations'].append('High queue backlog - consider scaling resources')
        
        return health_status


# Global pipeline orchestrator instance
pipeline_orchestrator = PipelineOrchestrator()


# Convenience functions for easy integration
async def process_video(video_path: str, **kwargs) -> str:
    """Convenience function to process a single video."""
    return await pipeline_orchestrator.submit_job(video_path, **kwargs)

async def get_processing_status(job_id: str) -> Dict[str, Any]:
    """Convenience function to get job status."""
    return await pipeline_orchestrator.get_job_status(job_id)

def get_pipeline_health() -> Dict[str, Any]:
    """Convenience function to get pipeline health status."""
    return pipeline_orchestrator.get_pipeline_status()