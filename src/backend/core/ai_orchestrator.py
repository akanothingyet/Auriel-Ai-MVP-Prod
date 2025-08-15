"""
AI Orchestrator - Coordinated management of all 52 AI systems
==============================================================

This module provides centralized orchestration, coordination, and workflow
management for all AI systems in the Auriel ecosystem. It handles system
coordination, load balancing, and processing pipeline management.
"""

import asyncio
import logging
import time
import uuid
from pathlib import Path
from typing import Dict, List, Any, Optional, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import json

from .ai_system_registry import AISystemRegistry, get_registry, SystemInfo, SystemType, SystemPriority
from .ai_system_manager import AISystemManager

# Configure logging
logger = logging.getLogger(__name__)

class ProcessingStatus(Enum):
    """Status of processing requests"""
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ProcessingPriority(Enum):
    """Priority levels for processing requests"""
    URGENT = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4
    BATCH = 5

@dataclass
class ProcessingRequest:
    """Request for AI processing"""
    request_id: str
    system_ids: List[str]  # Systems to use for processing
    input_data: Any
    processing_type: str
    priority: ProcessingPriority = ProcessingPriority.NORMAL
    created_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Processing state
    status: ProcessingStatus = ProcessingStatus.QUEUED
    assigned_systems: List[str] = field(default_factory=list)
    results: Dict[str, Any] = field(default_factory=dict)
    errors: Dict[str, str] = field(default_factory=dict)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            'request_id': self.request_id,
            'system_ids': self.system_ids,
            'processing_type': self.processing_type,
            'priority': self.priority.value,
            'created_at': self.created_at.isoformat(),
            'metadata': self.metadata,
            'status': self.status.value,
            'assigned_systems': self.assigned_systems,
            'results': self.results,
            'errors': self.errors,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'duration': self._get_duration()
        }
    
    def _get_duration(self) -> Optional[float]:
        """Get processing duration in seconds"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None

@dataclass
class VideoProcessingPipeline:
    """Represents a video processing pipeline workflow"""
    pipeline_id: str
    name: str
    systems: List[str]  # System IDs in processing order
    parallel_systems: List[List[str]] = field(default_factory=list)  # Systems that can run in parallel
    required_systems: List[str] = field(default_factory=list)  # Systems that must succeed
    optional_systems: List[str] = field(default_factory=list)  # Systems that can fail
    timeout: int = 600  # Total pipeline timeout in seconds
    
class AIOrchestrator:
    """
    Central orchestrator for all AI systems in Auriel
    
    Features:
    - Coordinated processing across multiple AI systems
    - Load balancing and resource management
    - Pipeline management for complex workflows
    - Real-time processing status and monitoring
    - Fallback and error recovery mechanisms
    """
    
    def __init__(self, 
                 registry: Optional[AISystemRegistry] = None,
                 max_concurrent_requests: int = 10,
                 enable_monitoring: bool = True):
        """
        Initialize the AI Orchestrator
        
        Args:
            registry: AI system registry (uses global if None)
            max_concurrent_requests: Maximum concurrent processing requests
            enable_monitoring: Whether to enable monitoring and metrics
        """
        self.registry = registry or get_registry()
        self.system_manager = AISystemManager(self.registry)
        self.max_concurrent_requests = max_concurrent_requests
        self.enable_monitoring = enable_monitoring
        
        # Processing state
        self.active_requests: Dict[str, ProcessingRequest] = {}
        self.request_queue: List[ProcessingRequest] = []
        self.completed_requests: List[ProcessingRequest] = []
        self.request_semaphore = asyncio.Semaphore(max_concurrent_requests)
        
        # Predefined pipelines
        self.pipelines: Dict[str, VideoProcessingPipeline] = {}
        self._initialize_default_pipelines()
        
        # Processing workers
        self.worker_tasks: List[asyncio.Task] = []
        self.shutdown_event = asyncio.Event()
        
        # Metrics and monitoring
        self.metrics = {
            'total_requests': 0,
            'completed_requests': 0,
            'failed_requests': 0,
            'average_processing_time': 0.0,
            'system_utilization': {},
            'pipeline_success_rates': {}
        }
        
        # Start background workers
        asyncio.create_task(self._start_workers())
        
        logger.info(f"AI Orchestrator initialized with {max_concurrent_requests} max concurrent requests")
    
    def _initialize_default_pipelines(self):
        """Initialize default video processing pipelines"""
        
        # Standard video processing pipeline
        self.pipelines['standard_video'] = VideoProcessingPipeline(
            pipeline_id='standard_video',
            name='Standard Video Processing',
            systems=['01', '02', '03', '04'],  # Scene Detection, Object Detection, Audio Processing, Subtitle Generation
            parallel_systems=[['01', '02'], ['03', '04']],  # Scene and Object detection can run parallel, Audio and Subtitles in parallel
            required_systems=[],  # No required systems - fault tolerant
            optional_systems=['01', '02', '03', '04']  # All systems are optional
        )
        
        # Fast processing pipeline (minimal systems)
        self.pipelines['fast_video'] = VideoProcessingPipeline(
            pipeline_id='fast_video',
            name='Fast Video Processing',
            systems=['01', '04'],  # Scene Detection and Subtitle Generation only
            required_systems=[],  # No required systems - fault tolerant
            optional_systems=['01', '04'],
            timeout=300
        )
        
        # Comprehensive analysis pipeline (all systems)
        self.pipelines['comprehensive_analysis'] = VideoProcessingPipeline(
            pipeline_id='comprehensive_analysis',
            name='Comprehensive Video Analysis',
            systems=[f"{i:02d}" for i in range(1, 53)],  # All 52 systems
            parallel_systems=[
                ['01', '02', '03'],  # Video analysis systems
                ['04', '05', '06'],  # Audio systems
                ['07', '08', '09']   # Text processing systems
            ],
            required_systems=[],  # No required systems - fault tolerant
            optional_systems=[f"{i:02d}" for i in range(1, 53)],  # All systems optional
            timeout=1800  # 30 minutes for comprehensive analysis
        )
        
        logger.info(f"Initialized {len(self.pipelines)} default processing pipelines")
    
    async def submit_request(self, 
                           system_ids: Union[str, List[str]], 
                           input_data: Any,
                           processing_type: str = "general",
                           priority: ProcessingPriority = ProcessingPriority.NORMAL,
                           metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Submit a processing request to the orchestrator
        
        Args:
            system_ids: System ID(s) to use for processing
            input_data: Data to process
            processing_type: Type of processing
            priority: Request priority
            metadata: Additional metadata
            
        Returns:
            str: Request ID for tracking
        """
        if isinstance(system_ids, str):
            system_ids = [system_ids]
        
        request_id = str(uuid.uuid4())
        
        request = ProcessingRequest(
            request_id=request_id,
            system_ids=system_ids,
            input_data=input_data,
            processing_type=processing_type,
            priority=priority,
            metadata=metadata or {}
        )
        
        # Add to queue
        self.request_queue.append(request)
        self.metrics['total_requests'] += 1
        
        # Sort queue by priority
        self.request_queue.sort(key=lambda r: r.priority.value)
        
        logger.info(f"Submitted processing request {request_id} for systems: {system_ids}")
        return request_id
    
    async def submit_pipeline_request(self, 
                                    pipeline_id: str,
                                    input_data: Any,
                                    priority: ProcessingPriority = ProcessingPriority.NORMAL,
                                    metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Submit a request using a predefined pipeline
        
        Args:
            pipeline_id: ID of the pipeline to use
            input_data: Data to process
            priority: Request priority
            metadata: Additional metadata
            
        Returns:
            str: Request ID for tracking
        """
        if pipeline_id not in self.pipelines:
            raise ValueError(f"Pipeline {pipeline_id} not found")
        
        pipeline = self.pipelines[pipeline_id]
        
        return await self.submit_request(
            system_ids=pipeline.systems,
            input_data=input_data,
            processing_type=f"pipeline_{pipeline_id}",
            priority=priority,
            metadata={
                **(metadata or {}),
                'pipeline_id': pipeline_id,
                'pipeline_name': pipeline.name
            }
        )
    
    async def process_video(self, 
                          video_path: str,
                          pipeline: str = "standard_video",
                          priority: ProcessingPriority = ProcessingPriority.NORMAL) -> str:
        """
        Convenience method for video processing
        
        Args:
            video_path: Path to video file
            pipeline: Pipeline to use for processing
            priority: Processing priority
            
        Returns:
            str: Request ID for tracking
        """
        return await self.submit_pipeline_request(
            pipeline_id=pipeline,
            input_data={'video_path': video_path},
            priority=priority,
            metadata={
                'content_type': 'video',
                'source_file': video_path
            }
        )
    
    async def process_video_with_progress(self, 
                                        video_path: str, 
                                        user_id: str = "default", 
                                        progress_callback=None) -> Dict[str, Any]:
        """
        Process video with progress callback and return comprehensive results
        
        Args:
            video_path: Path to video file
            user_id: User ID for tracking
            progress_callback: Async callback for progress updates
            
        Returns:
            Dict containing processing results and metadata
        """
        logger.info(f"Starting video processing with progress tracking: {video_path}")
        start_time = time.time()
        
        # Initialize results structure
        results = {
            'success': False,
            'video_path': video_path,
            'user_id': user_id,
            'systems_processed': 0,
            'clips_generated': 0,
            'processing_time': 0,
            'results': {},
            'errors': {},
            'created_at': datetime.now().isoformat()
        }
        
        try:
            # Use comprehensive analysis pipeline for full processing
            request_id = await self.submit_pipeline_request(
                pipeline_id='comprehensive_analysis',
                input_data={'video_path': video_path, 'user_id': user_id},
                priority=ProcessingPriority.HIGH,
                metadata={
                    'content_type': 'video',
                    'source_file': video_path,
                    'with_progress': True,
                    'progress_callback': progress_callback
                }
            )
            
            # Monitor processing progress
            total_systems = len(self.pipelines['comprehensive_analysis'].systems)
            systems_completed = 0
            
            # Poll for completion with progress updates
            while True:
                request_status = await self.get_request_status(request_id)
                
                if not request_status:
                    break
                
                # Update progress if callback provided
                if progress_callback and systems_completed < len(request_status.get('assigned_systems', [])):
                    systems_completed = len(request_status.get('assigned_systems', []))
                    progress_percentage = (systems_completed / total_systems) * 100
                    
                    try:
                        await progress_callback(
                            f"Processing with {systems_completed}/{total_systems} systems",
                            progress_percentage,
                            systems_completed,
                            0  # clips_generated - will be updated later
                        )
                    except Exception as callback_error:
                        logger.warning(f"Progress callback error: {callback_error}")
                
                # Check if processing is complete
                if request_status['status'] in ['completed', 'failed', 'cancelled']:
                    break
                
                # Wait before checking again
                await asyncio.sleep(1.0)
            
            # Get final results
            final_status = await self.get_request_status(request_id)
            
            if final_status and final_status['status'] == 'completed':
                results['success'] = True
                results['systems_processed'] = len(final_status.get('assigned_systems', []))
                results['results'] = final_status.get('results', {})
                results['processing_time'] = final_status.get('duration', 0)
                
                # Generate actual video clips from AI analysis results
                try:
                    from .clip_generator import ClipGenerator
                    clip_generator = ClipGenerator()
                    
                    generated_clips = await clip_generator.generate_clips_from_analysis(
                        video_path, 
                        results['results']
                    )
                    
                    results['clips_generated'] = len(generated_clips)
                    results['clips'] = generated_clips
                    results['clips_summary'] = clip_generator.get_clips_summary(generated_clips)
                    
                    logger.info(f"Generated {len(generated_clips)} video clips from AI analysis")
                    
                except Exception as clip_error:
                    logger.error(f"Clip generation failed: {clip_error}")
                    results['clips_generated'] = 0
                    results['clips'] = []
                    results['clip_generation_error'] = str(clip_error)
                
                logger.info(f"Video processing completed successfully: {results['systems_processed']} systems")
                
            else:
                # Processing failed or was cancelled
                results['success'] = False
                if final_status:
                    results['errors'] = final_status.get('errors', {})
                    results['systems_processed'] = len(final_status.get('assigned_systems', []))
                
                logger.error(f"Video processing failed or cancelled: {results['errors']}")
            
            # Final progress callback
            if progress_callback:
                try:
                    await progress_callback(
                        "Processing Complete" if results['success'] else "Processing Failed",
                        100.0,
                        results['systems_processed'],
                        results['clips_generated']
                    )
                except Exception as callback_error:
                    logger.warning(f"Final progress callback error: {callback_error}")
            
        except Exception as e:
            results['success'] = False
            results['errors']['orchestrator'] = str(e)
            results['processing_time'] = time.time() - start_time
            
            logger.error(f"Video processing error: {e}")
            
            # Error progress callback
            if progress_callback:
                try:
                    await progress_callback(
                        f"Processing Error: {str(e)}",
                        0.0,
                        0,
                        0
                    )
                except Exception as callback_error:
                    logger.warning(f"Error progress callback failed: {callback_error}")
        
        # Update final processing time
        if results['processing_time'] == 0:
            results['processing_time'] = time.time() - start_time
        
        logger.info(f"Video processing completed in {results['processing_time']:.2f}s")
        return results
    
    async def get_request_status(self, request_id: str) -> Optional[Dict[str, Any]]:
        """
        Get status of a processing request
        
        Args:
            request_id: Request ID to check
            
        Returns:
            Dict with request status or None if not found
        """
        # Check active requests
        if request_id in self.active_requests:
            return self.active_requests[request_id].to_dict()
        
        # Check queue
        for request in self.request_queue:
            if request.request_id == request_id:
                return request.to_dict()
        
        # Check completed requests
        for request in self.completed_requests:
            if request.request_id == request_id:
                return request.to_dict()
        
        return None
    
    async def cancel_request(self, request_id: str) -> bool:
        """
        Cancel a processing request
        
        Args:
            request_id: Request ID to cancel
            
        Returns:
            bool: True if cancelled successfully
        """
        # Remove from queue if not started
        for i, request in enumerate(self.request_queue):
            if request.request_id == request_id:
                request.status = ProcessingStatus.CANCELLED
                self.request_queue.pop(i)
                self.completed_requests.append(request)
                logger.info(f"Cancelled queued request {request_id}")
                return True
        
        # Mark active request for cancellation
        if request_id in self.active_requests:
            request = self.active_requests[request_id]
            request.status = ProcessingStatus.CANCELLED
            logger.info(f"Marked active request {request_id} for cancellation")
            return True
        
        return False
    
    async def _start_workers(self):
        """Start background processing workers"""
        # Start main processing worker
        worker_task = asyncio.create_task(self._processing_worker())
        self.worker_tasks.append(worker_task)
        
        # Start monitoring worker if enabled
        if self.enable_monitoring:
            monitor_task = asyncio.create_task(self._monitoring_worker())
            self.worker_tasks.append(monitor_task)
        
        logger.info(f"Started {len(self.worker_tasks)} background workers")
    
    async def _processing_worker(self):
        """Main processing worker that handles the request queue"""
        while not self.shutdown_event.is_set():
            try:
                # Get next request from queue
                if not self.request_queue:
                    await asyncio.sleep(0.1)
                    continue
                
                # Check if we can process more requests
                if len(self.active_requests) >= self.max_concurrent_requests:
                    await asyncio.sleep(0.1)
                    continue
                
                # Get highest priority request
                request = self.request_queue.pop(0)
                
                # Move to active requests
                self.active_requests[request.request_id] = request
                request.status = ProcessingStatus.RUNNING
                request.started_at = datetime.now()
                
                # Start processing task
                task = asyncio.create_task(self._process_request(request))
                
                logger.info(f"Started processing request {request.request_id}")
                
            except Exception as e:
                logger.error(f"Error in processing worker: {e}")
                await asyncio.sleep(1)
    
    async def _process_request(self, request: ProcessingRequest):
        """Process a single request"""
        try:
            async with self.request_semaphore:
                # Determine if this is a pipeline request
                pipeline_id = request.metadata.get('pipeline_id')
                
                if pipeline_id and pipeline_id in self.pipelines:
                    results = await self._process_pipeline(request, self.pipelines[pipeline_id])
                else:
                    results = await self._process_systems(request)
                
                # Update request with results
                request.results = results
                request.status = ProcessingStatus.COMPLETED
                request.completed_at = datetime.now()
                
                # Update metrics
                self.metrics['completed_requests'] += 1
                duration = request._get_duration()
                if duration:
                    # Update average processing time
                    current_avg = self.metrics['average_processing_time']
                    total_completed = self.metrics['completed_requests']
                    self.metrics['average_processing_time'] = (
                        (current_avg * (total_completed - 1) + duration) / total_completed
                    )
                
                logger.info(f"Completed processing request {request.request_id} in {duration:.2f}s")
                
        except Exception as e:
            request.status = ProcessingStatus.FAILED
            request.errors['orchestrator'] = str(e)
            request.completed_at = datetime.now()
            self.metrics['failed_requests'] += 1
            
            logger.error(f"Failed to process request {request.request_id}: {e}")
        
        finally:
            # Move from active to completed
            if request.request_id in self.active_requests:
                del self.active_requests[request.request_id]
            self.completed_requests.append(request)
            
            # Limit completed request history
            if len(self.completed_requests) > 1000:
                self.completed_requests = self.completed_requests[-500:]
    
    async def _process_systems(self, request: ProcessingRequest) -> Dict[str, Any]:
        """Process request through specified systems"""
        results = {}
        
        for system_id in request.system_ids:
            try:
                system_instance = self.registry.get_system_instance(system_id)
                
                if not system_instance:
                    # Try to load the system
                    if await self.registry.load_system(system_id):
                        system_instance = self.registry.get_system_instance(system_id)
                    else:
                        request.errors[system_id] = "Failed to load system"
                        continue
                
                # Check if system is cancelled
                if request.status == ProcessingStatus.CANCELLED:
                    break
                
                # Process through system
                if hasattr(system_instance, 'process_with_monitoring'):
                    result = await system_instance.process_with_monitoring(request.input_data)
                elif hasattr(system_instance, 'process'):
                    result = await system_instance.process(request.input_data)
                else:
                    request.errors[system_id] = "System does not support processing"
                    continue
                
                results[system_id] = result.to_dict() if hasattr(result, 'to_dict') else result
                request.assigned_systems.append(system_id)
                
                # Update system utilization metrics
                self.metrics['system_utilization'][system_id] = (
                    self.metrics['system_utilization'].get(system_id, 0) + 1
                )
                
            except Exception as e:
                request.errors[system_id] = str(e)
                logger.error(f"Error processing with system {system_id}: {e}")
        
        return results
    
    async def _process_pipeline(self, request: ProcessingRequest, pipeline: VideoProcessingPipeline) -> Dict[str, Any]:
        """Process request through a pipeline"""
        results = {}
        pipeline_start_time = time.time()
        
        try:
            # Process parallel groups first
            for parallel_group in pipeline.parallel_systems:
                # Create tasks for parallel processing
                tasks = []
                for system_id in parallel_group:
                    if system_id in request.system_ids:  # Only process requested systems
                        task = self._process_single_system(system_id, request.input_data)
                        tasks.append((system_id, task))
                
                # Wait for all tasks in group to complete
                if tasks:
                    group_results = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)
                    
                    for (system_id, _), result in zip(tasks, group_results):
                        if isinstance(result, Exception):
                            request.errors[system_id] = str(result)
                        else:
                            results[system_id] = result
                            request.assigned_systems.append(system_id)
            
            # Process remaining systems sequentially
            remaining_systems = [s for s in request.system_ids if s not in request.assigned_systems]
            
            for system_id in remaining_systems:
                # Check timeout
                if time.time() - pipeline_start_time > pipeline.timeout:
                    request.errors['pipeline'] = "Pipeline timeout exceeded"
                    break
                
                # Check if system is cancelled
                if request.status == ProcessingStatus.CANCELLED:
                    break
                
                try:
                    result = await self._process_single_system(system_id, request.input_data)
                    results[system_id] = result
                    request.assigned_systems.append(system_id)
                except Exception as e:
                    request.errors[system_id] = str(e)
                    
                    # Log required system failures but don't block pipeline
                    if system_id in pipeline.required_systems:
                        logger.warning(f"Required system {system_id} failed but pipeline will continue: {e}")
                    else:
                        logger.warning(f"Optional system {system_id} failed: {e}")
            
            # Update pipeline success metrics
            pipeline_success = len(request.errors) == 0
            pipeline_rates = self.metrics['pipeline_success_rates']
            pipeline_id = pipeline.pipeline_id
            
            if pipeline_id not in pipeline_rates:
                pipeline_rates[pipeline_id] = {'total': 0, 'successful': 0}
            
            pipeline_rates[pipeline_id]['total'] += 1
            if pipeline_success:
                pipeline_rates[pipeline_id]['successful'] += 1
            
        except Exception as e:
            request.errors['pipeline'] = str(e)
            logger.error(f"Pipeline {pipeline.pipeline_id} failed: {e}")
        
        return results
    
    async def _process_single_system(self, system_id: str, input_data: Any) -> Any:
        """Process input through a single system"""
        system_instance = self.registry.get_system_instance(system_id)
        
        if not system_instance:
            # Try to load the system
            if await self.registry.load_system(system_id):
                system_instance = self.registry.get_system_instance(system_id)
            else:
                raise Exception(f"Failed to load system {system_id}")
        
        # Process through system
        if hasattr(system_instance, 'process_with_monitoring'):
            result = await system_instance.process_with_monitoring(input_data)
        elif hasattr(system_instance, 'process'):
            result = await system_instance.process(input_data)
        else:
            raise Exception(f"System {system_id} does not support processing")
        
        return result.to_dict() if hasattr(result, 'to_dict') else result
    
    async def _monitoring_worker(self):
        """Background worker for monitoring and metrics collection"""
        while not self.shutdown_event.is_set():
            try:
                # Run health checks on all systems
                await self.registry.health_check_all()
                
                # Clean up old completed requests
                cutoff_time = datetime.now() - timedelta(hours=24)
                self.completed_requests = [
                    r for r in self.completed_requests 
                    if r.completed_at and r.completed_at > cutoff_time
                ]
                
                # Log current status
                active_count = len(self.active_requests)
                queue_count = len(self.request_queue)
                
                if active_count > 0 or queue_count > 0:
                    logger.info(f"Orchestrator status: {active_count} active, {queue_count} queued")
                
                # Wait before next monitoring cycle
                await asyncio.sleep(60)  # Monitor every minute
                
            except Exception as e:
                logger.error(f"Error in monitoring worker: {e}")
                await asyncio.sleep(10)
    
    def get_orchestrator_status(self) -> Dict[str, Any]:
        """Get comprehensive orchestrator status"""
        return {
            'active_requests': len(self.active_requests),
            'queued_requests': len(self.request_queue),
            'completed_requests': len(self.completed_requests),
            'max_concurrent_requests': self.max_concurrent_requests,
            'available_pipelines': list(self.pipelines.keys()),
            'registry_status': self.registry.get_registry_status(),
            'metrics': self.metrics,
            'worker_tasks': len(self.worker_tasks)
        }
    
    def get_all_systems(self) -> Dict[str, Any]:
        """Get all available systems (server compatibility method)"""
        registry_status = self.registry.get_registry_status()
        systems = {}
        
        # Get systems from registry
        for system_id in registry_status.get('available_systems', []):
            system_info = self.registry.get_system_info(system_id)
            if system_info:
                systems[system_id] = {
                    'id': system_id,
                    'name': system_info.name,
                    'type': system_info.system_type.value if hasattr(system_info.system_type, 'value') else str(system_info.system_type),
                    'status': system_info.status.value if hasattr(system_info.status, 'value') else str(system_info.status),
                    'description': getattr(system_info, 'description', ''),
                    'loaded': system_id in registry_status.get('loaded_systems_list', [])
                }
        
        return systems
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get system status summary (server compatibility method)"""
        registry_status = self.registry.get_registry_status()
        systems = {}
        
        for system_id in registry_status.get('available_systems', []):
            system_info = self.registry.get_system_info(system_id)
            if system_info:
                systems[system_id] = {
                    'status': system_info.status.value if hasattr(system_info.status, 'value') else str(system_info.status),
                    'loaded': system_id in registry_status.get('loaded_systems_list', [])
                }
        
        return systems
    
    def get_system_health(self, system_id: str) -> Dict[str, Any]:
        """Get health information for a specific system"""
        system_info = self.registry.get_system_info(system_id)
        
        if not system_info:
            raise ValueError(f"System {system_id} not found")
        
        return {
            'system_id': system_id,
            'name': system_info.name,
            'status': system_info.status.value if hasattr(system_info.status, 'value') else str(system_info.status),
            'healthy': system_info.status.value == 'ready' if hasattr(system_info.status, 'value') else False,
            'last_check': datetime.now().isoformat()
        }
    
    async def process_with_system(self, system_id: str, data: Any) -> Dict[str, Any]:
        """Process data with a specific system"""
        request_id = await self.submit_request(
            system_ids=[system_id],
            input_data=data,
            processing_type='single_system',
            priority=ProcessingPriority.HIGH
        )
        
        # Wait for completion
        while True:
            status = await self.get_request_status(request_id)
            if not status or status['status'] in ['completed', 'failed', 'cancelled']:
                break
            await asyncio.sleep(0.1)
        
        if status and status['status'] == 'completed':
            return status.get('results', {})
        else:
            errors = status.get('errors', {}) if status else {}
            raise Exception(f"Processing failed: {errors}")
    
    def get_all_clips(self) -> List[Dict[str, Any]]:
        """Get all generated clips (placeholder for server compatibility)"""
        # This is a placeholder - in a real implementation, this would
        # retrieve clips from storage or database
        logger.info("get_all_clips called - returning empty list (needs implementation)")
        return []
    
    def get_clip_by_id(self, clip_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific clip by ID (placeholder for server compatibility)"""
        # This is a placeholder - in a real implementation, this would
        # retrieve clip data from storage or database
        logger.info(f"get_clip_by_id called for {clip_id} - returning None (needs implementation)")
        return None
    
    async def shutdown(self):
        """Gracefully shutdown the orchestrator"""
        logger.info("Shutting down AI Orchestrator...")
        
        # Signal shutdown to workers
        self.shutdown_event.set()
        
        # Wait for workers to complete
        if self.worker_tasks:
            await asyncio.gather(*self.worker_tasks, return_exceptions=True)
        
        # Cancel any remaining active requests
        for request in self.active_requests.values():
            request.status = ProcessingStatus.CANCELLED
            request.completed_at = datetime.now()
        
        logger.info("AI Orchestrator shutdown complete")


# Global orchestrator instance
_orchestrator_instance: Optional[AIOrchestrator] = None

def get_orchestrator() -> AIOrchestrator:
    """Get the global orchestrator instance"""
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = AIOrchestrator()
    return _orchestrator_instance

def initialize_orchestrator(**kwargs) -> AIOrchestrator:
    """Initialize the global orchestrator with custom options"""
    global _orchestrator_instance
    _orchestrator_instance = AIOrchestrator(**kwargs)
    return _orchestrator_instance