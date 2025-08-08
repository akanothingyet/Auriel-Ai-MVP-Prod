"""
Priority-Based Video Processing Queue Manager
===========================================

Manages video processing requests with priority-based scheduling,
resource allocation, and intelligent load balancing.

Key Features:
- 5-tier priority system (Critical > High > Medium > Low > Background)
- Dynamic priority adjustment based on user tier and content type
- Resource-aware scheduling with GPU/CPU allocation
- Retry logic with exponential backoff
- Real-time metrics and monitoring
- Load balancing across processing nodes
"""

import asyncio
import logging
import time
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any, Callable, Set
import json
import heapq
from concurrent.futures import ThreadPoolExecutor
import aioredis

from .chunked_upload_handler import UploadSession
from ..orchestration.ai_orchestration_engine import AIOrchestrationEngine, ProcessingRequest, ProcessingPriority, AISystemType

logger = logging.getLogger(__name__)


class JobStatus(Enum):
    """Job processing statuses."""
    QUEUED = "queued"
    SCHEDULED = "scheduled"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRY_PENDING = "retry_pending"


class UserTier(Enum):
    """User subscription tiers affecting priority."""
    FREE = "free"
    PREMIUM = "premium"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class ContentType(Enum):
    """Content types with different processing priorities."""
    STANDARD = "standard"
    URGENT = "urgent"
    TRENDING = "trending"
    LIVE_EVENT = "live_event"
    BATCH_PROCESSING = "batch_processing"


@dataclass
class ProcessingJob:
    """Video processing job with priority and resource requirements."""
    job_id: str
    user_id: str
    upload_session_id: str
    video_path: str
    target_platforms: List[str]
    
    # Priority settings
    base_priority: ProcessingPriority
    dynamic_priority: float  # Calculated priority score
    user_tier: UserTier
    content_type: ContentType
    
    # Processing configuration
    ai_systems_required: List[AISystemType]
    processing_config: Dict[str, Any]
    estimated_processing_time: float  # seconds
    resource_requirements: Dict[str, Any]
    
    # Status tracking
    status: JobStatus = JobStatus.QUEUED
    created_at: datetime = field(default_factory=datetime.now)
    scheduled_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # Retry logic
    retry_count: int = 0
    max_retries: int = 3
    retry_delay: float = 60.0  # seconds
    next_retry_at: Optional[datetime] = None
    
    # Results and errors
    processing_result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    processing_node: Optional[str] = None
    
    # Performance metrics
    actual_processing_time: Optional[float] = None
    queue_wait_time: Optional[float] = None
    resource_utilization: Dict[str, float] = field(default_factory=dict)
    
    def __lt__(self, other):
        """Priority comparison for heap queue."""
        return self.dynamic_priority > other.dynamic_priority  # Higher priority first


@dataclass
class ProcessingNode:
    """Information about processing nodes."""
    node_id: str
    endpoint: str
    max_concurrent_jobs: int
    current_jobs: int = 0
    
    # Resource capacity
    cpu_cores: int = 8
    gpu_memory_gb: float = 16.0
    ram_gb: float = 32.0
    
    # Current utilization
    cpu_utilization: float = 0.0
    gpu_utilization: float = 0.0
    ram_utilization: float = 0.0
    
    # Performance metrics
    avg_processing_time: float = 0.0
    success_rate: float = 1.0
    last_heartbeat: datetime = field(default_factory=datetime.now)
    
    is_healthy: bool = True
    specializations: List[str] = field(default_factory=list)  # e.g., ['gpu_intensive', 'audio_processing']


class PriorityQueueManager:
    """
    Manages video processing queue with intelligent priority-based scheduling.
    
    Features:
    - Priority-based job scheduling with dynamic adjustment
    - Resource-aware load balancing
    - Retry logic with exponential backoff
    - Real-time monitoring and metrics
    - Multi-node processing coordination
    """
    
    def __init__(
        self,
        redis_url: str = "redis://localhost:7002",
        redis_password: str = "AurielRedis2024",
        ai_orchestrator: Optional[AIOrchestrationEngine] = None,
        max_concurrent_jobs: int = 10,
        processing_timeout: int = 1800  # 30 minutes
    ):
        """Initialize the priority queue manager."""
        self.redis_url = redis_url
        self.redis_password = redis_password
        self.ai_orchestrator = ai_orchestrator or AIOrchestrationEngine()
        self.max_concurrent_jobs = max_concurrent_jobs
        self.processing_timeout = processing_timeout
        
        # Job queues by priority
        self.priority_queues: Dict[ProcessingPriority, List[ProcessingJob]] = {
            ProcessingPriority.CRITICAL: [],
            ProcessingPriority.HIGH: [],
            ProcessingPriority.MEDIUM: [],
            ProcessingPriority.LOW: []
        }
        
        # Job tracking
        self.active_jobs: Dict[str, ProcessingJob] = {}
        self.job_history: Dict[str, ProcessingJob] = {}
        self.retry_queue: List[ProcessingJob] = []
        
        # Processing nodes
        self.processing_nodes: Dict[str, ProcessingNode] = {}
        self.node_assignments: Dict[str, str] = {}  # job_id -> node_id
        
        # Redis connection
        self.redis = None
        
        # Performance tracking
        self.metrics = {
            'total_jobs': 0,
            'completed_jobs': 0,
            'failed_jobs': 0,
            'avg_queue_time': 0.0,
            'avg_processing_time': 0.0,
            'throughput_per_hour': 0.0,
            'priority_distribution': defaultdict(int),
            'node_utilization': {},
            'success_rate': 0.0
        }
        
        # Event callbacks
        self.job_callbacks: Dict[str, List[Callable]] = defaultdict(list)
        
        # Background tasks
        self.scheduler_task = None
        self.metrics_task = None
        self.heartbeat_task = None
        
        logger.info(f"Priority Queue Manager initialized")
        logger.info(f"Max concurrent jobs: {self.max_concurrent_jobs}")
        logger.info(f"Processing timeout: {self.processing_timeout}s")
    
    async def initialize(self):
        """Initialize Redis connection and background tasks."""
        try:
            # Connect to Redis
            self.redis = aioredis.from_url(
                self.redis_url,
                password=self.redis_password,
                decode_responses=True
            )
            await self.redis.ping()
            logger.info("✅ Connected to Redis for queue management")
            
            # Load existing jobs from Redis
            await self._load_persisted_jobs()
            
            # Initialize default processing node (local)
            await self._initialize_default_processing_node()
            
            # Start background tasks
            await self._start_background_tasks()
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Priority Queue Manager: {e}")
            raise
    
    async def _load_persisted_jobs(self):
        """Load persisted jobs from Redis."""
        try:
            job_keys = await self.redis.keys("queue_job:*")
            
            for key in job_keys:
                job_data = await self.redis.hgetall(key)
                if job_data:
                    job = self._deserialize_job(job_data)
                    
                    if job.status == JobStatus.PROCESSING:
                        # Reset processing jobs to queued on startup
                        job.status = JobStatus.QUEUED
                        job.processing_node = None
                    
                    if job.status in [JobStatus.QUEUED, JobStatus.RETRY_PENDING]:
                        await self._add_job_to_queue(job)
                    elif job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
                        self.job_history[job.job_id] = job
            
            logger.info(f"Loaded {len(self.active_jobs)} active jobs from Redis")
            
        except Exception as e:
            logger.error(f"Failed to load persisted jobs: {e}")
    
    async def _initialize_default_processing_node(self):
        """Initialize the default local processing node."""
        node = ProcessingNode(
            node_id="local_node_1",
            endpoint="http://localhost:8001",
            max_concurrent_jobs=self.max_concurrent_jobs,
            specializations=["standard_processing", "ai_analysis"]
        )
        
        self.processing_nodes[node.node_id] = node
        logger.info(f"Initialized default processing node: {node.node_id}")
    
    async def _start_background_tasks(self):
        """Start background processing tasks."""
        self.scheduler_task = asyncio.create_task(self._scheduler_loop())
        self.metrics_task = asyncio.create_task(self._metrics_loop())
        self.heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        
        logger.info("Background tasks started")
    
    async def submit_job(
        self,
        user_id: str,
        upload_session_id: str,
        video_path: str,
        target_platforms: List[str],
        user_tier: UserTier = UserTier.FREE,
        content_type: ContentType = ContentType.STANDARD,
        processing_config: Optional[Dict[str, Any]] = None,
        priority_override: Optional[ProcessingPriority] = None
    ) -> str:
        """
        Submit a new video processing job to the queue.
        
        Args:
            user_id: ID of the user submitting the job
            upload_session_id: Upload session ID from chunked upload
            video_path: Path to the video file
            target_platforms: List of target platforms
            user_tier: User subscription tier
            content_type: Type of content being processed
            processing_config: Additional processing configuration
            priority_override: Override automatic priority assignment
            
        Returns:
            Job ID for tracking the job
        """
        try:
            job_id = f"job_{uuid.uuid4().hex[:16]}"
            
            # Determine base priority
            base_priority = priority_override or self._calculate_base_priority(user_tier, content_type)
            
            # Determine required AI systems
            ai_systems = self._determine_required_ai_systems(target_platforms, processing_config)
            
            # Estimate processing requirements
            resource_requirements = self._estimate_resource_requirements(ai_systems, video_path)
            estimated_time = self._estimate_processing_time(resource_requirements, len(ai_systems))
            
            # Create job
            job = ProcessingJob(
                job_id=job_id,
                user_id=user_id,
                upload_session_id=upload_session_id,
                video_path=video_path,
                target_platforms=target_platforms,
                base_priority=base_priority,
                dynamic_priority=self._calculate_dynamic_priority(base_priority, user_tier, content_type),
                user_tier=user_tier,
                content_type=content_type,
                ai_systems_required=ai_systems,
                processing_config=processing_config or {},
                estimated_processing_time=estimated_time,
                resource_requirements=resource_requirements
            )
            
            # Add to queue
            await self._add_job_to_queue(job)
            
            # Persist to Redis
            await self._persist_job(job)
            
            # Update metrics
            self.metrics['total_jobs'] += 1
            self.metrics['priority_distribution'][base_priority.value] += 1
            
            logger.info(f"🎬 Job {job_id} submitted to queue")
            logger.info(f"Priority: {base_priority.value} (score: {job.dynamic_priority:.2f})")
            logger.info(f"Target platforms: {target_platforms}")
            logger.info(f"Estimated processing time: {estimated_time:.1f}s")
            
            # Trigger job submitted callbacks
            await self._trigger_callbacks('job_submitted', job)
            
            return job_id
            
        except Exception as e:
            logger.error(f"Failed to submit job: {e}")
            raise
    
    def _calculate_base_priority(self, user_tier: UserTier, content_type: ContentType) -> ProcessingPriority:
        """Calculate base priority based on user tier and content type."""
        # Content type priority boost
        content_priority_map = {
            ContentType.LIVE_EVENT: ProcessingPriority.CRITICAL,
            ContentType.TRENDING: ProcessingPriority.HIGH,
            ContentType.URGENT: ProcessingPriority.HIGH,
            ContentType.STANDARD: ProcessingPriority.MEDIUM,
            ContentType.BATCH_PROCESSING: ProcessingPriority.LOW
        }
        
        content_priority = content_priority_map.get(content_type, ProcessingPriority.MEDIUM)
        
        # User tier adjustment
        tier_boost = {
            UserTier.ENTERPRISE: 2,
            UserTier.PROFESSIONAL: 1,
            UserTier.PREMIUM: 0,
            UserTier.FREE: -1
        }
        
        boost = tier_boost.get(user_tier, 0)
        priority_levels = [ProcessingPriority.LOW, ProcessingPriority.MEDIUM, ProcessingPriority.HIGH, ProcessingPriority.CRITICAL]
        current_index = priority_levels.index(content_priority)
        
        # Apply boost within bounds
        new_index = max(0, min(len(priority_levels) - 1, current_index + boost))
        
        return priority_levels[new_index]
    
    def _calculate_dynamic_priority(
        self,
        base_priority: ProcessingPriority,
        user_tier: UserTier,
        content_type: ContentType,
        wait_time: float = 0.0
    ) -> float:
        """Calculate dynamic priority score for queue ordering."""
        # Base priority scores
        priority_scores = {
            ProcessingPriority.CRITICAL: 1000.0,
            ProcessingPriority.HIGH: 500.0,
            ProcessingPriority.MEDIUM: 100.0,
            ProcessingPriority.LOW: 10.0
        }
        
        base_score = priority_scores[base_priority]
        
        # User tier multiplier
        tier_multipliers = {
            UserTier.ENTERPRISE: 2.0,
            UserTier.PROFESSIONAL: 1.5,
            UserTier.PREMIUM: 1.2,
            UserTier.FREE: 1.0
        }
        
        tier_multiplier = tier_multipliers.get(user_tier, 1.0)
        
        # Content type boost
        content_boosts = {
            ContentType.LIVE_EVENT: 200.0,
            ContentType.TRENDING: 100.0,
            ContentType.URGENT: 50.0,
            ContentType.STANDARD: 0.0,
            ContentType.BATCH_PROCESSING: -50.0
        }
        
        content_boost = content_boosts.get(content_type, 0.0)
        
        # Wait time bonus (aging)
        wait_bonus = min(wait_time / 3600.0 * 10.0, 100.0)  # Up to 100 points for 10+ hours wait
        
        # Calculate final score
        final_score = (base_score * tier_multiplier) + content_boost + wait_bonus
        
        return final_score
    
    def _determine_required_ai_systems(
        self,
        target_platforms: List[str],
        processing_config: Optional[Dict[str, Any]]
    ) -> List[AISystemType]:
        """Determine which AI systems are required for the job."""
        required_systems = [
            AISystemType.INTAKE,
            AISystemType.CLIP_SELECTION,
            AISystemType.VIRAL_INTELLIGENCE,
            AISystemType.PLATFORM_INTELLIGENCE
        ]
        
        # Add systems based on configuration
        if processing_config:
            if processing_config.get('face_analysis', True):
                required_systems.append(AISystemType.FACE_EMOTION)
            
            if processing_config.get('transcription', True):
                required_systems.append(AISystemType.TRANSCRIPTION)
            
            if processing_config.get('audio_analysis', True):
                required_systems.append(AISystemType.AUDIO_INTELLIGENCE)
            
            if processing_config.get('quality_enhancement', False):
                required_systems.extend([
                    AISystemType.QUALITY_PREDICTION,
                    AISystemType.VMAF_INTEGRATION
                ])
            
            if processing_config.get('advanced_analytics', False):
                required_systems.extend([
                    AISystemType.SCENE_DETECTION,
                    AISystemType.PATTERN_RECOGNITION,
                    AISystemType.VISUAL_LEARNING
                ])
        
        # Platform-specific systems
        if 'tiktok' in target_platforms or 'youtube_shorts' in target_platforms:
            required_systems.append(AISystemType.TREND_FORECASTING)
        
        return list(set(required_systems))  # Remove duplicates
    
    def _estimate_resource_requirements(
        self,
        ai_systems: List[AISystemType],
        video_path: str
    ) -> Dict[str, Any]:
        """Estimate resource requirements for the job."""
        # Base requirements
        base_cpu_cores = 2
        base_ram_gb = 4.0
        base_gpu_memory_gb = 2.0
        
        # System-specific requirements
        system_requirements = {
            AISystemType.FACE_EMOTION: {'cpu': 1, 'ram': 2.0, 'gpu': 1.0},
            AISystemType.TRANSCRIPTION: {'cpu': 2, 'ram': 3.0, 'gpu': 0.5},
            AISystemType.SCENE_DETECTION: {'cpu': 2, 'ram': 4.0, 'gpu': 2.0},
            AISystemType.QUALITY_PREDICTION: {'cpu': 1, 'ram': 2.0, 'gpu': 1.5},
            AISystemType.VIRAL_INTELLIGENCE: {'cpu': 2, 'ram': 3.0, 'gpu': 1.0},
            AISystemType.AUDIO_INTELLIGENCE: {'cpu': 2, 'ram': 2.0, 'gpu': 0.5},
            AISystemType.VISUAL_LEARNING: {'cpu': 2, 'ram': 4.0, 'gpu': 2.0}
        }
        
        # Sum requirements
        total_cpu = base_cpu_cores
        total_ram = base_ram_gb
        total_gpu = base_gpu_memory_gb
        
        for system in ai_systems:
            if system in system_requirements:
                reqs = system_requirements[system]
                total_cpu += reqs['cpu']
                total_ram += reqs['ram']
                total_gpu += reqs['gpu']
        
        # Video file size factor (rough estimate)
        try:
            import os
            file_size_gb = os.path.getsize(video_path) / (1024**3) if os.path.exists(video_path) else 1.0
            size_factor = min(file_size_gb / 2.0, 2.0)  # Cap factor at 2x
            
            total_ram *= (1.0 + size_factor * 0.5)
            total_gpu *= (1.0 + size_factor * 0.3)
        except:
            pass
        
        return {
            'cpu_cores': int(total_cpu),
            'ram_gb': total_ram,
            'gpu_memory_gb': total_gpu,
            'storage_gb': 5.0,  # Temporary storage for processing
            'network_bandwidth_mbps': 100  # For downloading/uploading
        }
    
    def _estimate_processing_time(
        self,
        resource_requirements: Dict[str, Any],
        num_ai_systems: int
    ) -> float:
        """Estimate processing time in seconds."""
        # Base time per system
        base_time_per_system = 30.0  # 30 seconds per AI system
        
        # Resource complexity factor
        complexity_factor = (
            resource_requirements.get('cpu_cores', 2) / 4.0 +
            resource_requirements.get('ram_gb', 4.0) / 8.0 +
            resource_requirements.get('gpu_memory_gb', 2.0) / 4.0
        ) / 3.0
        
        # Parallelization factor (some systems can run in parallel)
        parallelization_factor = max(0.6, 1.0 - (num_ai_systems - 5) * 0.05)
        
        estimated_time = (
            base_time_per_system * 
            num_ai_systems * 
            complexity_factor * 
            parallelization_factor
        )
        
        return max(60.0, estimated_time)  # Minimum 1 minute
    
    async def _add_job_to_queue(self, job: ProcessingJob):
        """Add job to the appropriate priority queue."""
        heapq.heappush(self.priority_queues[job.base_priority], job)
        self.active_jobs[job.job_id] = job
        
        logger.debug(f"Added job {job.job_id} to {job.base_priority.value} priority queue")
    
    async def _scheduler_loop(self):
        """Main scheduler loop for processing jobs."""
        logger.info("Scheduler loop started")
        
        while True:
            try:
                await self._process_scheduler_iteration()
                await asyncio.sleep(5.0)  # Check every 5 seconds
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                await asyncio.sleep(10.0)
    
    async def _process_scheduler_iteration(self):
        """Process one iteration of the scheduler."""
        # Check for retry jobs
        await self._process_retry_queue()
        
        # Check for available processing slots
        available_nodes = self._get_available_processing_nodes()
        
        if not available_nodes:
            return
        
        # Process jobs by priority
        for priority in [ProcessingPriority.CRITICAL, ProcessingPriority.HIGH, ProcessingPriority.MEDIUM, ProcessingPriority.LOW]:
            if not self.priority_queues[priority]:
                continue
            
            while self.priority_queues[priority] and available_nodes:
                job = heapq.heappop(self.priority_queues[priority])
                
                # Recalculate dynamic priority with current wait time
                wait_time = (datetime.now() - job.created_at).total_seconds()
                job.dynamic_priority = self._calculate_dynamic_priority(
                    job.base_priority, job.user_tier, job.content_type, wait_time
                )
                
                # Find best node for this job
                best_node = self._select_best_node(job, available_nodes)
                if best_node:
                    await self._assign_job_to_node(job, best_node)
                    available_nodes.remove(best_node.node_id)
                else:
                    # Put job back in queue if no suitable node
                    heapq.heappush(self.priority_queues[priority], job)
                    break
    
    def _get_available_processing_nodes(self) -> List[str]:
        """Get list of available processing node IDs."""
        available = []
        
        for node_id, node in self.processing_nodes.items():
            if (node.is_healthy and 
                node.current_jobs < node.max_concurrent_jobs and
                (datetime.now() - node.last_heartbeat).total_seconds() < 300):  # 5 minutes
                available.append(node_id)
        
        return available
    
    def _select_best_node(self, job: ProcessingJob, available_nodes: List[str]) -> Optional[ProcessingNode]:
        """Select the best processing node for a job."""
        if not available_nodes:
            return None
        
        best_node = None
        best_score = -1.0
        
        for node_id in available_nodes:
            node = self.processing_nodes[node_id]
            score = self._calculate_node_suitability_score(job, node)
            
            if score > best_score:
                best_score = score
                best_node = node
        
        return best_node
    
    def _calculate_node_suitability_score(self, job: ProcessingJob, node: ProcessingNode) -> float:
        """Calculate how suitable a node is for a job."""
        score = 0.0
        
        # Resource availability
        cpu_available = (node.cpu_cores - node.cpu_utilization * node.cpu_cores) / job.resource_requirements.get('cpu_cores', 2)
        ram_available = (node.ram_gb - node.ram_utilization * node.ram_gb) / job.resource_requirements.get('ram_gb', 4.0)
        gpu_available = (node.gpu_memory_gb - node.gpu_utilization * node.gpu_memory_gb) / job.resource_requirements.get('gpu_memory_gb', 2.0)
        
        resource_score = min(cpu_available, ram_available, gpu_available)
        score += resource_score * 40.0
        
        # Performance metrics
        performance_score = (node.success_rate * 30.0) + ((100.0 - node.avg_processing_time) * 0.1)
        score += performance_score
        
        # Load balancing
        load_factor = 1.0 - (node.current_jobs / node.max_concurrent_jobs)
        score += load_factor * 20.0
        
        # Specialization match
        if job.ai_systems_required:
            specialization_match = 0.0
            for system in job.ai_systems_required:
                if system.value in node.specializations:
                    specialization_match += 1.0
            specialization_score = (specialization_match / len(job.ai_systems_required)) * 10.0
            score += specialization_score
        
        return max(0.0, score)
    
    async def _assign_job_to_node(self, job: ProcessingJob, node: ProcessingNode):
        """Assign a job to a processing node."""
        try:
            # Update job status
            job.status = JobStatus.SCHEDULED
            job.scheduled_at = datetime.now()
            job.processing_node = node.node_id
            job.queue_wait_time = (job.scheduled_at - job.created_at).total_seconds()
            
            # Update node assignment
            self.node_assignments[job.job_id] = node.node_id
            node.current_jobs += 1
            
            # Start processing
            asyncio.create_task(self._execute_job(job, node))
            
            # Persist updates
            await self._persist_job(job)
            
            logger.info(f"📋 Job {job.job_id} assigned to node {node.node_id}")
            logger.info(f"Queue wait time: {job.queue_wait_time:.1f}s")
            
            # Trigger callbacks
            await self._trigger_callbacks('job_scheduled', job)
            
        except Exception as e:
            logger.error(f"Failed to assign job {job.job_id} to node {node.node_id}: {e}")
            # Put job back in queue
            await self._add_job_to_queue(job)
    
    async def _execute_job(self, job: ProcessingJob, node: ProcessingNode):
        """Execute a job on a processing node."""
        try:
            # Update job status
            job.status = JobStatus.PROCESSING
            job.started_at = datetime.now()
            await self._persist_job(job)
            
            logger.info(f"🚀 Starting job {job.job_id} on node {node.node_id}")
            
            # Trigger callbacks
            await self._trigger_callbacks('job_started', job)
            
            # Create processing request
            processing_request = ProcessingRequest(
                request_id=job.job_id,
                video_path=job.video_path,
                platform_target=job.target_platforms[0] if job.target_platforms else 'standard',
                priority=job.base_priority,
                systems_required=job.ai_systems_required,
                user_preferences={'user_id': job.user_id, 'user_tier': job.user_tier.value},
                processing_config=job.processing_config,
                timestamp=datetime.now()
            )
            
            # Execute processing with timeout
            processing_result = await asyncio.wait_for(
                self.ai_orchestrator.process_video(processing_request),
                timeout=self.processing_timeout
            )
            
            # Update job with results
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.now()
            job.actual_processing_time = (job.completed_at - job.started_at).total_seconds()
            job.processing_result = {
                'success': processing_result.success,
                'system_results': processing_result.system_results,
                'overall_viral_score': processing_result.overall_viral_score,
                'platform_scores': processing_result.platform_scores,
                'optimization_recommendations': processing_result.optimization_recommendations,
                'processing_time': processing_result.processing_time
            }
            
            # Update metrics
            self.metrics['completed_jobs'] += 1
            await self._update_performance_metrics(job, True)
            
            logger.info(f"✅ Job {job.job_id} completed successfully")
            logger.info(f"Processing time: {job.actual_processing_time:.1f}s")
            
            # Trigger callbacks
            await self._trigger_callbacks('job_completed', job)
            
        except asyncio.TimeoutError:
            logger.error(f"❌ Job {job.job_id} timed out after {self.processing_timeout}s")
            await self._handle_job_failure(job, "Processing timeout", True)
            
        except Exception as e:
            logger.error(f"❌ Job {job.job_id} failed: {e}")
            await self._handle_job_failure(job, str(e), True)
        
        finally:
            # Clean up node assignment
            if job.job_id in self.node_assignments:
                node.current_jobs = max(0, node.current_jobs - 1)
                del self.node_assignments[job.job_id]
            
            # Move to history
            self.job_history[job.job_id] = job
            if job.job_id in self.active_jobs:
                del self.active_jobs[job.job_id]
            
            # Persist final state
            await self._persist_job(job)
    
    async def _handle_job_failure(self, job: ProcessingJob, error_message: str, should_retry: bool = True):
        """Handle job failure with retry logic."""
        job.error_message = error_message
        job.retry_count += 1
        
        if should_retry and job.retry_count <= job.max_retries:
            # Schedule retry with exponential backoff
            delay = job.retry_delay * (2 ** (job.retry_count - 1))
            job.next_retry_at = datetime.now() + timedelta(seconds=delay)
            job.status = JobStatus.RETRY_PENDING
            
            self.retry_queue.append(job)
            
            logger.info(f"🔄 Job {job.job_id} scheduled for retry #{job.retry_count} in {delay:.1f}s")
            
            # Trigger callbacks
            await self._trigger_callbacks('job_retry_scheduled', job)
        else:
            # Mark as permanently failed
            job.status = JobStatus.FAILED
            job.completed_at = datetime.now()
            
            # Update metrics
            self.metrics['failed_jobs'] += 1
            await self._update_performance_metrics(job, False)
            
            logger.error(f"❌ Job {job.job_id} permanently failed after {job.retry_count} retries")
            
            # Trigger callbacks
            await self._trigger_callbacks('job_failed', job)
    
    async def _process_retry_queue(self):
        """Process jobs in the retry queue."""
        current_time = datetime.now()
        jobs_to_retry = []
        
        # Find jobs ready for retry
        for job in self.retry_queue[:]:
            if job.next_retry_at and current_time >= job.next_retry_at:
                jobs_to_retry.append(job)
                self.retry_queue.remove(job)
        
        # Re-queue jobs for retry
        for job in jobs_to_retry:
            job.status = JobStatus.QUEUED
            job.next_retry_at = None
            await self._add_job_to_queue(job)
            
            logger.info(f"🔄 Job {job.job_id} re-queued for retry")
    
    async def _persist_job(self, job: ProcessingJob):
        """Persist job state to Redis."""
        try:
            job_data = self._serialize_job(job)
            await self.redis.hset(f"queue_job:{job.job_id}", mapping=job_data)
            await self.redis.expire(f"queue_job:{job.job_id}", 86400 * 7)  # 7 days
        except Exception as e:
            logger.error(f"Failed to persist job {job.job_id}: {e}")
    
    def _serialize_job(self, job: ProcessingJob) -> Dict[str, str]:
        """Serialize job to Redis-compatible format."""
        return {
            'job_data': json.dumps({
                'job_id': job.job_id,
                'user_id': job.user_id,
                'upload_session_id': job.upload_session_id,
                'video_path': job.video_path,
                'target_platforms': job.target_platforms,
                'base_priority': job.base_priority.value,
                'dynamic_priority': job.dynamic_priority,
                'user_tier': job.user_tier.value,
                'content_type': job.content_type.value,
                'ai_systems_required': [s.value for s in job.ai_systems_required],
                'processing_config': job.processing_config,
                'estimated_processing_time': job.estimated_processing_time,
                'resource_requirements': job.resource_requirements,
                'status': job.status.value,
                'created_at': job.created_at.isoformat(),
                'scheduled_at': job.scheduled_at.isoformat() if job.scheduled_at else None,
                'started_at': job.started_at.isoformat() if job.started_at else None,
                'completed_at': job.completed_at.isoformat() if job.completed_at else None,
                'retry_count': job.retry_count,
                'max_retries': job.max_retries,
                'retry_delay': job.retry_delay,
                'next_retry_at': job.next_retry_at.isoformat() if job.next_retry_at else None,
                'processing_result': job.processing_result,
                'error_message': job.error_message,
                'processing_node': job.processing_node,
                'actual_processing_time': job.actual_processing_time,
                'queue_wait_time': job.queue_wait_time,
                'resource_utilization': job.resource_utilization
            })
        }
    
    def _deserialize_job(self, job_data: Dict[str, str]) -> ProcessingJob:
        """Deserialize job from Redis format."""
        data = json.loads(job_data['job_data'])
        
        job = ProcessingJob(
            job_id=data['job_id'],
            user_id=data['user_id'],
            upload_session_id=data['upload_session_id'],
            video_path=data['video_path'],
            target_platforms=data['target_platforms'],
            base_priority=ProcessingPriority(data['base_priority']),
            dynamic_priority=data['dynamic_priority'],
            user_tier=UserTier(data['user_tier']),
            content_type=ContentType(data['content_type']),
            ai_systems_required=[AISystemType(s) for s in data['ai_systems_required']],
            processing_config=data['processing_config'],
            estimated_processing_time=data['estimated_processing_time'],
            resource_requirements=data['resource_requirements'],
            status=JobStatus(data['status']),
            retry_count=data['retry_count'],
            max_retries=data['max_retries'],
            retry_delay=data['retry_delay'],
            processing_result=data.get('processing_result'),
            error_message=data.get('error_message'),
            processing_node=data.get('processing_node'),
            actual_processing_time=data.get('actual_processing_time'),
            queue_wait_time=data.get('queue_wait_time'),
            resource_utilization=data.get('resource_utilization', {})
        )
        
        # Parse datetime fields
        job.created_at = datetime.fromisoformat(data['created_at'])
        if data.get('scheduled_at'):
            job.scheduled_at = datetime.fromisoformat(data['scheduled_at'])
        if data.get('started_at'):
            job.started_at = datetime.fromisoformat(data['started_at'])
        if data.get('completed_at'):
            job.completed_at = datetime.fromisoformat(data['completed_at'])
        if data.get('next_retry_at'):
            job.next_retry_at = datetime.fromisoformat(data['next_retry_at'])
        
        return job
    
    async def _update_performance_metrics(self, job: ProcessingJob, success: bool):
        """Update performance metrics after job completion."""
        # Update success rate
        total_completed = self.metrics['completed_jobs'] + self.metrics['failed_jobs']
        if total_completed > 0:
            self.metrics['success_rate'] = self.metrics['completed_jobs'] / total_completed
        
        # Update average times
        if job.queue_wait_time:
            current_avg_queue = self.metrics['avg_queue_time']
            self.metrics['avg_queue_time'] = (current_avg_queue * (total_completed - 1) + job.queue_wait_time) / total_completed
        
        if job.actual_processing_time:
            current_avg_processing = self.metrics['avg_processing_time']
            self.metrics['avg_processing_time'] = (current_avg_processing * (total_completed - 1) + job.actual_processing_time) / total_completed
        
        # Update throughput (jobs per hour)
        if total_completed > 0:
            # Simple throughput calculation based on recent activity
            self.metrics['throughput_per_hour'] = min(total_completed * 3600 / max(1, (datetime.now() - job.created_at).total_seconds()), 1000)
    
    async def _metrics_loop(self):
        """Background loop for metrics collection and reporting."""
        while True:
            try:
                await self._collect_metrics()
                await asyncio.sleep(60.0)  # Collect metrics every minute
            except Exception as e:
                logger.error(f"Error in metrics loop: {e}")
                await asyncio.sleep(60.0)
    
    async def _collect_metrics(self):
        """Collect and update system metrics."""
        # Update node utilization metrics
        for node_id, node in self.processing_nodes.items():
            utilization = (node.current_jobs / node.max_concurrent_jobs) * 100
            self.metrics['node_utilization'][node_id] = utilization
        
        # Persist metrics to Redis
        try:
            await self.redis.hset("queue_metrics", mapping={
                'total_jobs': self.metrics['total_jobs'],
                'completed_jobs': self.metrics['completed_jobs'],
                'failed_jobs': self.metrics['failed_jobs'],
                'success_rate': self.metrics['success_rate'],
                'avg_queue_time': self.metrics['avg_queue_time'],
                'avg_processing_time': self.metrics['avg_processing_time'],
                'throughput_per_hour': self.metrics['throughput_per_hour'],
                'timestamp': datetime.now().isoformat()
            })
        except Exception as e:
            logger.error(f"Failed to persist metrics: {e}")
    
    async def _heartbeat_loop(self):
        """Background loop for node health checks."""
        while True:
            try:
                await self._check_node_health()
                await asyncio.sleep(30.0)  # Check every 30 seconds
            except Exception as e:
                logger.error(f"Error in heartbeat loop: {e}")
                await asyncio.sleep(30.0)
    
    async def _check_node_health(self):
        """Check health of all processing nodes."""
        current_time = datetime.now()
        
        for node_id, node in self.processing_nodes.items():
            # Update heartbeat for local node
            if node_id == "local_node_1":
                node.last_heartbeat = current_time
                node.is_healthy = True
                continue
            
            # Check if node has responded recently
            time_since_heartbeat = (current_time - node.last_heartbeat).total_seconds()
            
            if time_since_heartbeat > 300:  # 5 minutes
                if node.is_healthy:
                    logger.warning(f"Node {node_id} appears unhealthy (no heartbeat for {time_since_heartbeat:.0f}s)")
                    node.is_healthy = False
                    
                    # Reassign jobs from unhealthy node
                    await self._reassign_jobs_from_node(node_id)
    
    async def _reassign_jobs_from_node(self, node_id: str):
        """Reassign jobs from an unhealthy node."""
        jobs_to_reassign = []
        
        for job_id, assigned_node_id in self.node_assignments.items():
            if assigned_node_id == node_id:
                if job_id in self.active_jobs:
                    jobs_to_reassign.append(job_id)
        
        for job_id in jobs_to_reassign:
            job = self.active_jobs[job_id]
            job.status = JobStatus.QUEUED
            job.processing_node = None
            job.retry_count += 1
            
            # Re-add to queue
            await self._add_job_to_queue(job)
            
            # Clean up assignment
            del self.node_assignments[job_id]
            
            logger.info(f"🔄 Reassigned job {job_id} from unhealthy node {node_id}")
    
    async def _trigger_callbacks(self, event_type: str, job: ProcessingJob):
        """Trigger registered callbacks for job events."""
        callbacks = self.job_callbacks.get(event_type, [])
        
        for callback in callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(job)
                else:
                    callback(job)
            except Exception as e:
                logger.error(f"Error in callback for {event_type}: {e}")
    
    def register_callback(self, event_type: str, callback: Callable):
        """Register a callback for job events."""
        self.job_callbacks[event_type].append(callback)
        logger.debug(f"Registered callback for {event_type}")
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a job."""
        job = self.active_jobs.get(job_id) or self.job_history.get(job_id)
        
        if not job:
            return None
        
        return {
            'job_id': job.job_id,
            'user_id': job.user_id,
            'status': job.status.value,
            'priority': job.base_priority.value,
            'dynamic_priority': job.dynamic_priority,
            'user_tier': job.user_tier.value,
            'content_type': job.content_type.value,
            'target_platforms': job.target_platforms,
            'created_at': job.created_at.isoformat(),
            'scheduled_at': job.scheduled_at.isoformat() if job.scheduled_at else None,
            'started_at': job.started_at.isoformat() if job.started_at else None,
            'completed_at': job.completed_at.isoformat() if job.completed_at else None,
            'queue_wait_time': job.queue_wait_time,
            'actual_processing_time': job.actual_processing_time,
            'estimated_processing_time': job.estimated_processing_time,
            'processing_node': job.processing_node,
            'retry_count': job.retry_count,
            'error_message': job.error_message,
            'processing_result': job.processing_result
        }
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get overall queue status and metrics."""
        queue_lengths = {
            priority.value: len(queue) 
            for priority, queue in self.priority_queues.items()
        }
        
        return {
            'queue_lengths': queue_lengths,
            'total_queued': sum(queue_lengths.values()),
            'active_jobs': len(self.active_jobs),
            'retry_queue_length': len(self.retry_queue),
            'processing_nodes': {
                node_id: {
                    'current_jobs': node.current_jobs,
                    'max_concurrent_jobs': node.max_concurrent_jobs,
                    'is_healthy': node.is_healthy,
                    'utilization': (node.current_jobs / node.max_concurrent_jobs) * 100
                }
                for node_id, node in self.processing_nodes.items()
            },
            'metrics': self.metrics,
            'last_updated': datetime.now().isoformat()
        }
    
    async def cancel_job(self, job_id: str, user_id: str) -> bool:
        """Cancel a job if it belongs to the user."""
        job = self.active_jobs.get(job_id)
        
        if not job:
            return False
        
        if job.user_id != user_id:
            raise PermissionError("Not authorized to cancel this job")
        
        if job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
            return False
        
        # Cancel the job
        job.status = JobStatus.CANCELLED
        job.completed_at = datetime.now()
        job.error_message = "Cancelled by user"
        
        # Remove from queues
        for priority_queue in self.priority_queues.values():
            if job in priority_queue:
                priority_queue.remove(job)
                break
        
        if job in self.retry_queue:
            self.retry_queue.remove(job)
        
        # Clean up node assignment
        if job.job_id in self.node_assignments:
            node_id = self.node_assignments[job.job_id]
            if node_id in self.processing_nodes:
                self.processing_nodes[node_id].current_jobs = max(0, self.processing_nodes[node_id].current_jobs - 1)
            del self.node_assignments[job.job_id]
        
        # Move to history
        self.job_history[job_id] = job
        del self.active_jobs[job_id]
        
        # Persist changes
        await self._persist_job(job)
        
        logger.info(f"🚫 Job {job_id} cancelled by user {user_id}")
        
        # Trigger callbacks
        await self._trigger_callbacks('job_cancelled', job)
        
        return True
    
    async def cleanup(self):
        """Cleanup resources and background tasks."""
        logger.info("Cleaning up Priority Queue Manager...")
        
        # Cancel background tasks
        for task in [self.scheduler_task, self.metrics_task, self.heartbeat_task]:
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        
        # Close Redis connection
        if self.redis:
            await self.redis.close()
        
        logger.info("Priority Queue Manager cleanup completed")


# Global queue manager instance
_queue_manager_instance = None

def get_priority_queue_manager() -> PriorityQueueManager:
    """Get the global priority queue manager instance."""
    global _queue_manager_instance
    if _queue_manager_instance is None:
        _queue_manager_instance = PriorityQueueManager()
    return _queue_manager_instance