"""
Intelligent Priority Queue Management System
===========================================

Advanced priority queue system for video processing jobs with:
- AI-powered priority scoring and dynamic reordering
- Resource-aware scheduling and load balancing
- Real-time job dependency management
- Performance-based queue optimization
- User tier and subscription-based prioritization
- Intelligent resource allocation and forecasting

Features:
- Multi-tier priority system with dynamic scoring
- Resource utilization optimization
- Job batching and dependency resolution
- Real-time queue analytics and monitoring
- Predictive scheduling and capacity planning
"""

import asyncio
import heapq
import logging
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import uuid
import numpy as np
from collections import defaultdict, deque
import json

logger = logging.getLogger(__name__)


class JobPriority(Enum):
    """Base job priority levels."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4
    CRITICAL = 5


class UserTier(Enum):
    """User subscription tiers."""
    FREE = "free"
    BASIC = "basic"
    PRO = "pro"
    ENTERPRISE = "enterprise"
    VIP = "vip"


class JobType(Enum):
    """Types of video processing jobs."""
    UPLOAD_PROCESSING = "upload_processing"
    CLIP_GENERATION = "clip_generation"
    VIRAL_EXPORT = "viral_export"
    BATCH_EXPORT = "batch_export"
    ANALYSIS_ONLY = "analysis_only"
    THUMBNAIL_GENERATION = "thumbnail_generation"
    QUALITY_ENHANCEMENT = "quality_enhancement"


class JobStatus(Enum):
    """Job processing status."""
    QUEUED = "queued"
    PROCESSING = "processing"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    WAITING_DEPENDENCY = "waiting_dependency"


class ResourceType(Enum):
    """Types of system resources."""
    CPU = "cpu"
    MEMORY = "memory"
    GPU = "gpu"
    STORAGE = "storage"
    NETWORK = "network"


@dataclass
class ResourceRequirement:
    """Resource requirements for a job."""
    cpu_cores: float = 1.0
    memory_gb: float = 2.0
    gpu_memory_gb: float = 0.0
    storage_gb: float = 1.0
    network_mbps: float = 10.0
    estimated_duration: float = 120.0  # seconds


@dataclass
class JobDependency:
    """Job dependency information."""
    depends_on: List[str]  # Job IDs
    dependency_type: str  # "completion", "output", "resource"
    timeout_seconds: Optional[float] = None


@dataclass
class ProcessingJob:
    """Complete job definition with priorities and requirements."""
    job_id: str
    user_id: str
    user_tier: UserTier
    job_type: JobType
    priority: JobPriority
    
    # Job data
    job_data: Dict[str, Any]
    
    # Requirements and constraints
    resource_requirements: ResourceRequirement
    dependencies: Optional[JobDependency] = None
    deadline: Optional[datetime] = None
    
    # Scoring and prioritization
    ai_priority_score: float = 0.0
    user_priority_boost: float = 0.0
    time_sensitivity_score: float = 0.0
    resource_efficiency_score: float = 0.0
    business_value_score: float = 0.0
    
    # Status tracking
    status: JobStatus = JobStatus.QUEUED
    submitted_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None
    
    # Performance tracking
    processing_time: float = 0.0
    resource_utilization: Dict[str, float] = field(default_factory=dict)
    retry_count: int = 0
    error_message: Optional[str] = None
    
    # Queue management
    queue_position: int = 0
    priority_score: float = 0.0
    last_score_update: datetime = field(default_factory=datetime.now)


@dataclass
class ResourcePool:
    """Available system resources."""
    cpu_cores_total: float
    cpu_cores_available: float
    memory_gb_total: float
    memory_gb_available: float
    gpu_memory_gb_total: float
    gpu_memory_gb_available: float
    storage_gb_total: float
    storage_gb_available: float
    network_mbps_total: float
    network_mbps_available: float
    
    # Usage tracking
    current_utilization: Dict[str, float] = field(default_factory=dict)
    peak_utilization: Dict[str, float] = field(default_factory=dict)
    average_utilization: Dict[str, float] = field(default_factory=dict)


@dataclass
class QueueMetrics:
    """Queue performance metrics."""
    total_jobs_processed: int = 0
    average_wait_time: float = 0.0
    average_processing_time: float = 0.0
    throughput_jobs_per_hour: float = 0.0
    resource_utilization_efficiency: float = 0.0
    user_satisfaction_score: float = 0.0
    queue_length_average: float = 0.0
    priority_inversion_incidents: int = 0


class AIJobScorer:
    """AI-powered job scoring and prioritization."""
    
    def __init__(self):
        """Initialize the AI job scorer."""
        self.scoring_weights = {
            'user_tier_weight': 0.25,
            'job_priority_weight': 0.20,
            'time_sensitivity_weight': 0.15,
            'resource_efficiency_weight': 0.15,
            'business_value_weight': 0.15,
            'queue_balance_weight': 0.10
        }
        
        self.user_tier_multipliers = {
            UserTier.FREE: 1.0,
            UserTier.BASIC: 1.2,
            UserTier.PRO: 1.5,
            UserTier.ENTERPRISE: 2.0,
            UserTier.VIP: 3.0
        }
        
        self.job_type_business_values = {
            JobType.UPLOAD_PROCESSING: 0.8,
            JobType.CLIP_GENERATION: 0.9,
            JobType.VIRAL_EXPORT: 1.0,
            JobType.BATCH_EXPORT: 0.7,
            JobType.ANALYSIS_ONLY: 0.5,
            JobType.THUMBNAIL_GENERATION: 0.6,
            JobType.QUALITY_ENHANCEMENT: 0.8
        }
        
        self.performance_history = deque(maxlen=1000)
        
    def calculate_ai_priority_score(
        self,
        job: ProcessingJob,
        current_queue_state: Dict[str, Any],
        resource_availability: ResourcePool
    ) -> float:
        """Calculate AI-powered priority score for a job."""
        try:
            # Base priority score from enum
            base_priority = job.priority.value / 5.0  # Normalize to 0-1
            
            # User tier score
            user_tier_score = self.user_tier_multipliers[job.user_tier] / 3.0  # Normalize
            
            # Time sensitivity score
            time_sensitivity = self._calculate_time_sensitivity(job)
            
            # Resource efficiency score
            resource_efficiency = self._calculate_resource_efficiency(job, resource_availability)
            
            # Business value score
            business_value = self.job_type_business_values.get(job.job_type, 0.5)
            
            # Queue balance score (prevents starvation)
            queue_balance = self._calculate_queue_balance_score(job, current_queue_state)
            
            # Weighted combination
            weights = self.scoring_weights
            ai_score = (
                base_priority * weights['job_priority_weight'] +
                user_tier_score * weights['user_tier_weight'] +
                time_sensitivity * weights['time_sensitivity_weight'] +
                resource_efficiency * weights['resource_efficiency_weight'] +
                business_value * weights['business_value_weight'] +
                queue_balance * weights['queue_balance_weight']
            )
            
            # Apply dynamic adjustments
            ai_score = self._apply_dynamic_adjustments(ai_score, job, current_queue_state)
            
            # Store individual scores for analysis
            job.time_sensitivity_score = time_sensitivity
            job.resource_efficiency_score = resource_efficiency
            job.business_value_score = business_value
            
            return max(0.0, min(1.0, ai_score))
            
        except Exception as e:
            logger.error(f"Error calculating AI priority score for job {job.job_id}: {e}")
            return 0.5  # Default score
    
    def _calculate_time_sensitivity(self, job: ProcessingJob) -> float:
        """Calculate time sensitivity score based on deadlines and age."""
        current_time = datetime.now()
        
        # Age-based urgency (jobs get more urgent over time)
        job_age = (current_time - job.submitted_at).total_seconds()
        age_urgency = min(job_age / 3600, 1.0)  # Max urgency after 1 hour
        
        # Deadline-based urgency
        deadline_urgency = 0.0
        if job.deadline:
            time_to_deadline = (job.deadline - current_time).total_seconds()
            if time_to_deadline <= 0:
                deadline_urgency = 1.0  # Past deadline
            elif time_to_deadline <= 3600:  # Within 1 hour
                deadline_urgency = 1.0 - (time_to_deadline / 3600)
            else:
                deadline_urgency = 0.1  # Low urgency for distant deadlines
        
        return max(age_urgency, deadline_urgency)
    
    def _calculate_resource_efficiency(self, job: ProcessingJob, resources: ResourcePool) -> float:
        """Calculate resource efficiency score."""
        try:
            requirements = job.resource_requirements
            
            # Calculate resource utilization ratios
            cpu_ratio = requirements.cpu_cores / max(resources.cpu_cores_available, 0.1)
            memory_ratio = requirements.memory_gb / max(resources.memory_gb_available, 0.1)
            gpu_ratio = requirements.gpu_memory_gb / max(resources.gpu_memory_gb_available, 0.1) if requirements.gpu_memory_gb > 0 else 0
            
            # Prefer jobs that use resources efficiently
            utilization_ratios = [cpu_ratio, memory_ratio]
            if gpu_ratio > 0:
                utilization_ratios.append(gpu_ratio)
            
            # Jobs that use 20-80% of available resources are most efficient
            efficiency_scores = []
            for ratio in utilization_ratios:
                if 0.2 <= ratio <= 0.8:
                    efficiency_scores.append(1.0)
                elif ratio < 0.2:
                    efficiency_scores.append(ratio / 0.2)  # Under-utilization penalty
                else:
                    efficiency_scores.append(max(0.1, 2.0 - ratio))  # Over-utilization penalty
            
            return np.mean(efficiency_scores) if efficiency_scores else 0.5
            
        except Exception as e:
            logger.warning(f"Error calculating resource efficiency: {e}")
            return 0.5
    
    def _calculate_queue_balance_score(self, job: ProcessingJob, queue_state: Dict[str, Any]) -> float:
        """Calculate queue balance score to prevent starvation."""
        # Count jobs by user tier and type
        tier_counts = queue_state.get('tier_counts', {})
        type_counts = queue_state.get('type_counts', {})
        
        # Boost score for underrepresented tiers/types
        tier_representation = tier_counts.get(job.user_tier.value, 0)
        type_representation = type_counts.get(job.job_type.value, 0)
        
        # Lower representation = higher boost
        max_representation = max(tier_counts.values()) if tier_counts else 1
        tier_boost = 1.0 - (tier_representation / max_representation) if max_representation > 0 else 0.5
        
        max_type_representation = max(type_counts.values()) if type_counts else 1
        type_boost = 1.0 - (type_representation / max_type_representation) if max_type_representation > 0 else 0.5
        
        return (tier_boost + type_boost) / 2.0
    
    def _apply_dynamic_adjustments(
        self,
        base_score: float,
        job: ProcessingJob,
        queue_state: Dict[str, Any]
    ) -> float:
        """Apply dynamic adjustments based on system state."""
        adjusted_score = base_score
        
        # System load adjustment
        system_load = queue_state.get('system_load', 0.5)
        if system_load > 0.8:
            # High load: prioritize efficient jobs
            adjusted_score *= (1.0 + job.resource_efficiency_score * 0.2)
        elif system_load < 0.3:
            # Low load: allow lower priority jobs
            adjusted_score *= 1.1
        
        # User satisfaction adjustment
        user_satisfaction = queue_state.get('user_satisfaction', {}).get(job.user_id, 0.8)
        if user_satisfaction < 0.5:
            adjusted_score *= 1.2  # Boost dissatisfied users
        
        # Performance history adjustment
        if self.performance_history:
            recent_performance = np.mean([p['success_rate'] for p in list(self.performance_history)[-10:]])
            if recent_performance < 0.8:
                # Recent failures: prioritize simpler jobs
                if job.resource_requirements.estimated_duration < 60:
                    adjusted_score *= 1.1
        
        return adjusted_score


class ResourceManager:
    """Manages system resources and allocation."""
    
    def __init__(self, initial_resources: ResourcePool):
        """Initialize resource manager."""
        self.resources = initial_resources
        self.allocated_resources: Dict[str, ResourceRequirement] = {}
        self.resource_history = deque(maxlen=1000)
        self.lock = threading.Lock()
        
        # Performance tracking
        self.allocation_efficiency = 0.85
        self.resource_waste = 0.0
        
    def can_allocate_resources(self, job: ProcessingJob) -> bool:
        """Check if resources can be allocated for a job."""
        with self.lock:
            req = job.resource_requirements
            
            return (
                self.resources.cpu_cores_available >= req.cpu_cores and
                self.resources.memory_gb_available >= req.memory_gb and
                self.resources.gpu_memory_gb_available >= req.gpu_memory_gb and
                self.resources.storage_gb_available >= req.storage_gb and
                self.resources.network_mbps_available >= req.network_mbps
            )
    
    def allocate_resources(self, job: ProcessingJob) -> bool:
        """Allocate resources for a job."""
        with self.lock:
            if not self.can_allocate_resources(job):
                return False
            
            req = job.resource_requirements
            
            # Update available resources
            self.resources.cpu_cores_available -= req.cpu_cores
            self.resources.memory_gb_available -= req.memory_gb
            self.resources.gpu_memory_gb_available -= req.gpu_memory_gb
            self.resources.storage_gb_available -= req.storage_gb
            self.resources.network_mbps_available -= req.network_mbps
            
            # Track allocation
            self.allocated_resources[job.job_id] = req
            
            # Update utilization metrics
            self._update_utilization_metrics()
            
            logger.debug(f"Allocated resources for job {job.job_id}")
            return True
    
    def deallocate_resources(self, job: ProcessingJob):
        """Deallocate resources after job completion."""
        with self.lock:
            if job.job_id not in self.allocated_resources:
                return
            
            req = self.allocated_resources[job.job_id]
            
            # Restore available resources
            self.resources.cpu_cores_available += req.cpu_cores
            self.resources.memory_gb_available += req.memory_gb
            self.resources.gpu_memory_gb_available += req.gpu_memory_gb
            self.resources.storage_gb_available += req.storage_gb
            self.resources.network_mbps_available += req.network_mbps
            
            # Remove from allocation tracking
            del self.allocated_resources[job.job_id]
            
            # Update utilization metrics
            self._update_utilization_metrics()
            
            logger.debug(f"Deallocated resources for job {job.job_id}")
    
    def _update_utilization_metrics(self):
        """Update resource utilization metrics."""
        total_cpu = self.resources.cpu_cores_total
        total_memory = self.resources.memory_gb_total
        total_gpu = self.resources.gpu_memory_gb_total
        
        self.resources.current_utilization = {
            'cpu': (total_cpu - self.resources.cpu_cores_available) / total_cpu if total_cpu > 0 else 0,
            'memory': (total_memory - self.resources.memory_gb_available) / total_memory if total_memory > 0 else 0,
            'gpu': (total_gpu - self.resources.gpu_memory_gb_available) / total_gpu if total_gpu > 0 else 0
        }
    
    def get_resource_forecast(self, time_horizon_hours: float = 1.0) -> Dict[str, float]:
        """Forecast resource availability."""
        if not self.resource_history:
            return {'cpu': 0.5, 'memory': 0.5, 'gpu': 0.5}
        
        # Simple trend analysis
        recent_utilization = [r['utilization'] for r in list(self.resource_history)[-10:]]
        if len(recent_utilization) < 2:
            return {'cpu': 0.5, 'memory': 0.5, 'gpu': 0.5}
        
        # Linear trend projection
        cpu_trend = np.polyfit(range(len(recent_utilization)), [u['cpu'] for u in recent_utilization], 1)[0]
        memory_trend = np.polyfit(range(len(recent_utilization)), [u['memory'] for u in recent_utilization], 1)[0]
        gpu_trend = np.polyfit(range(len(recent_utilization)), [u['gpu'] for u in recent_utilization], 1)[0]
        
        current_util = self.resources.current_utilization
        
        # Project future availability
        forecast = {
            'cpu': max(0.0, min(1.0, 1.0 - (current_util['cpu'] + cpu_trend * time_horizon_hours))),
            'memory': max(0.0, min(1.0, 1.0 - (current_util['memory'] + memory_trend * time_horizon_hours))),
            'gpu': max(0.0, min(1.0, 1.0 - (current_util['gpu'] + gpu_trend * time_horizon_hours)))
        }
        
        return forecast


class IntelligentPriorityQueue:
    """
    Intelligent priority queue with AI-powered job scheduling.
    
    Features:
    - AI-powered priority scoring
    - Resource-aware scheduling
    - Dynamic reordering and optimization
    - User tier and deadline management
    - Performance monitoring and analytics
    """
    
    def __init__(self, initial_resources: ResourcePool):
        """Initialize the intelligent priority queue."""
        self.queue: List[Tuple[float, int, ProcessingJob]] = []
        self.queue_index = 0
        self.jobs_by_id: Dict[str, ProcessingJob] = {}
        self.lock = threading.Lock()
        
        # Components
        self.ai_scorer = AIJobScorer()
        self.resource_manager = ResourceManager(initial_resources)
        
        # Metrics and monitoring
        self.metrics = QueueMetrics()
        self.performance_history = deque(maxlen=1000)
        
        # Background processing
        self.processing_active = True
        self.reorder_interval = 30.0  # seconds
        self.last_reorder = time.time()
        
        # Analytics and tracking
        self.job_statistics = defaultdict(lambda: defaultdict(int))
        self.user_satisfaction = defaultdict(float)
        
        # Start background tasks
        self.background_thread = threading.Thread(target=self._background_processing, daemon=True)
        self.background_thread.start()
        
        logger.info("Intelligent Priority Queue initialized")
        logger.info(f"Resource capacity: CPU={initial_resources.cpu_cores_total}, "
                   f"Memory={initial_resources.memory_gb_total}GB, "
                   f"GPU={initial_resources.gpu_memory_gb_total}GB")
    
    def submit_job(self, job: ProcessingJob) -> bool:
        """Submit a job to the priority queue."""
        try:
            with self.lock:
                # Calculate initial priority score
                queue_state = self._get_queue_state()
                job.ai_priority_score = self.ai_scorer.calculate_ai_priority_score(
                    job, queue_state, self.resource_manager.resources
                )
                
                # Calculate final priority score
                job.priority_score = self._calculate_final_priority_score(job)
                
                # Add to queue (using negative score for max-heap behavior)
                heapq.heappush(self.queue, (-job.priority_score, self.queue_index, job))
                self.queue_index += 1
                
                # Track job
                self.jobs_by_id[job.job_id] = job
                
                # Update statistics
                self.job_statistics[job.job_type.value]['submitted'] += 1
                self.job_statistics[job.user_tier.value]['submitted'] += 1
                
                logger.info(f"📥 Job {job.job_id} submitted with priority score {job.priority_score:.3f}")
                logger.info(f"Queue length: {len(self.queue)}, Job type: {job.job_type.value}")
                
                return True
                
        except Exception as e:
            logger.error(f"Failed to submit job {job.job_id}: {e}")
            return False
    
    def get_next_job(self) -> Optional[ProcessingJob]:
        """Get the next highest priority job that can be processed."""
        with self.lock:
            available_jobs = []
            
            # Find jobs that can be allocated resources
            for neg_score, index, job in self.queue:
                if (job.status == JobStatus.QUEUED and 
                    self._check_dependencies(job) and
                    self.resource_manager.can_allocate_resources(job)):
                    available_jobs.append((neg_score, index, job))
            
            if not available_jobs:
                return None
            
            # Get highest priority available job
            available_jobs.sort(key=lambda x: x[0])  # Sort by negative score (lowest first = highest priority)
            neg_score, index, job = available_jobs[0]
            
            # Remove from queue
            self.queue = [(s, i, j) for s, i, j in self.queue if j.job_id != job.job_id]
            heapq.heapify(self.queue)
            
            # Allocate resources
            if self.resource_manager.allocate_resources(job):
                job.status = JobStatus.PROCESSING
                job.started_at = datetime.now()
                job.estimated_completion = datetime.now() + timedelta(
                    seconds=job.resource_requirements.estimated_duration
                )
                
                logger.info(f"🚀 Job {job.job_id} started processing (priority: {-neg_score:.3f})")
                return job
            else:
                # Resource allocation failed, put back in queue
                heapq.heappush(self.queue, (neg_score, index, job))
                logger.warning(f"Resource allocation failed for job {job.job_id}")
                return None
    
    def complete_job(self, job: ProcessingJob, success: bool = True, error_message: Optional[str] = None):
        """Mark a job as completed and deallocate resources."""
        try:
            with self.lock:
                job.completed_at = datetime.now()
                job.status = JobStatus.COMPLETED if success else JobStatus.FAILED
                job.error_message = error_message
                
                if job.started_at:
                    job.processing_time = (job.completed_at - job.started_at).total_seconds()
                
                # Deallocate resources
                self.resource_manager.deallocate_resources(job)
                
                # Update metrics
                self._update_metrics(job, success)
                
                # Update user satisfaction
                self._update_user_satisfaction(job, success)
                
                logger.info(f"✅ Job {job.job_id} completed ({'success' if success else 'failed'}) "
                           f"in {job.processing_time:.1f}s")
                
        except Exception as e:
            logger.error(f"Error completing job {job.job_id}: {e}")
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a queued or processing job."""
        try:
            with self.lock:
                if job_id not in self.jobs_by_id:
                    return False
                
                job = self.jobs_by_id[job_id]
                
                if job.status == JobStatus.PROCESSING:
                    # Deallocate resources
                    self.resource_manager.deallocate_resources(job)
                elif job.status == JobStatus.QUEUED:
                    # Remove from queue
                    self.queue = [(s, i, j) for s, i, j in self.queue if j.job_id != job_id]
                    heapq.heapify(self.queue)
                
                job.status = JobStatus.CANCELLED
                job.completed_at = datetime.now()
                
                logger.info(f"🚫 Job {job_id} cancelled")
                return True
                
        except Exception as e:
            logger.error(f"Error cancelling job {job_id}: {e}")
            return False
    
    def _calculate_final_priority_score(self, job: ProcessingJob) -> float:
        """Calculate final priority score combining AI score with other factors."""
        base_score = job.ai_priority_score
        
        # Apply user priority boost
        if job.user_priority_boost > 0:
            base_score += job.user_priority_boost
        
        # Apply deadline urgency
        if job.deadline:
            time_to_deadline = (job.deadline - datetime.now()).total_seconds()
            if time_to_deadline <= 0:
                base_score += 0.5  # Past deadline
            elif time_to_deadline <= 3600:  # Within 1 hour
                urgency_boost = 0.3 * (1.0 - time_to_deadline / 3600)
                base_score += urgency_boost
        
        # Apply retry penalty
        if job.retry_count > 0:
            base_score *= (0.9 ** job.retry_count)  # Exponential decay
        
        return max(0.0, min(2.0, base_score))  # Cap at 2.0
    
    def _check_dependencies(self, job: ProcessingJob) -> bool:
        """Check if job dependencies are satisfied."""
        if not job.dependencies:
            return True
        
        for dep_job_id in job.dependencies.depends_on:
            if dep_job_id in self.jobs_by_id:
                dep_job = self.jobs_by_id[dep_job_id]
                if dep_job.status != JobStatus.COMPLETED:
                    return False
        
        return True
    
    def _get_queue_state(self) -> Dict[str, Any]:
        """Get current queue state for AI scoring."""
        tier_counts = defaultdict(int)
        type_counts = defaultdict(int)
        
        for _, _, job in self.queue:
            tier_counts[job.user_tier.value] += 1
            type_counts[job.job_type.value] += 1
        
        return {
            'queue_length': len(self.queue),
            'tier_counts': dict(tier_counts),
            'type_counts': dict(type_counts),
            'system_load': self.resource_manager.resources.current_utilization.get('cpu', 0.5),
            'user_satisfaction': dict(self.user_satisfaction)
        }
    
    def _update_metrics(self, job: ProcessingJob, success: bool):
        """Update queue performance metrics."""
        if job.started_at and job.submitted_at:
            wait_time = (job.started_at - job.submitted_at).total_seconds()
            
            # Update averages
            total_processed = self.metrics.total_jobs_processed
            self.metrics.average_wait_time = (
                (self.metrics.average_wait_time * total_processed + wait_time) / (total_processed + 1)
            )
            
            if job.processing_time > 0:
                self.metrics.average_processing_time = (
                    (self.metrics.average_processing_time * total_processed + job.processing_time) / (total_processed + 1)
                )
        
        self.metrics.total_jobs_processed += 1
        
        # Update throughput (jobs per hour)
        if self.metrics.total_jobs_processed > 1:
            total_time_hours = (datetime.now() - job.submitted_at).total_seconds() / 3600
            self.metrics.throughput_jobs_per_hour = self.metrics.total_jobs_processed / total_time_hours
        
        # Update statistics
        result_key = 'completed' if success else 'failed'
        self.job_statistics[job.job_type.value][result_key] += 1
        self.job_statistics[job.user_tier.value][result_key] += 1
    
    def _update_user_satisfaction(self, job: ProcessingJob, success: bool):
        """Update user satisfaction scores."""
        current_satisfaction = self.user_satisfaction.get(job.user_id, 0.8)
        
        if success:
            # Success improves satisfaction
            satisfaction_boost = 0.1
            if job.processing_time < job.resource_requirements.estimated_duration:
                satisfaction_boost += 0.05  # Faster than expected
        else:
            # Failure decreases satisfaction
            satisfaction_boost = -0.2
        
        # Exponential moving average
        alpha = 0.1
        new_satisfaction = current_satisfaction * (1 - alpha) + (current_satisfaction + satisfaction_boost) * alpha
        self.user_satisfaction[job.user_id] = max(0.0, min(1.0, new_satisfaction))
    
    def _background_processing(self):
        """Background processing for queue optimization."""
        while self.processing_active:
            try:
                current_time = time.time()
                
                # Periodic queue reordering
                if current_time - self.last_reorder > self.reorder_interval:
                    self._reorder_queue()
                    self.last_reorder = current_time
                
                # Update resource metrics
                self.resource_manager._update_utilization_metrics()
                
                # Cleanup completed jobs older than 1 hour
                self._cleanup_old_jobs()
                
                time.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"Background processing error: {e}")
                time.sleep(30)
    
    def _reorder_queue(self):
        """Reorder queue based on updated priorities."""
        try:
            with self.lock:
                if not self.queue:
                    return
                
                logger.debug("🔄 Reordering priority queue...")
                
                # Extract jobs and recalculate scores
                updated_jobs = []
                queue_state = self._get_queue_state()
                
                for neg_score, index, job in self.queue:
                    if job.status == JobStatus.QUEUED:
                        # Recalculate AI priority score
                        job.ai_priority_score = self.ai_scorer.calculate_ai_priority_score(
                            job, queue_state, self.resource_manager.resources
                        )
                        
                        # Recalculate final priority score
                        new_priority_score = self._calculate_final_priority_score(job)
                        job.priority_score = new_priority_score
                        job.last_score_update = datetime.now()
                        
                        updated_jobs.append((-new_priority_score, index, job))
                
                # Rebuild queue
                self.queue = updated_jobs
                heapq.heapify(self.queue)
                
                logger.debug(f"Queue reordered: {len(self.queue)} jobs")
                
        except Exception as e:
            logger.error(f"Error reordering queue: {e}")
    
    def _cleanup_old_jobs(self):
        """Clean up completed jobs older than 1 hour."""
        try:
            cutoff_time = datetime.now() - timedelta(hours=1)
            old_job_ids = []
            
            for job_id, job in self.jobs_by_id.items():
                if (job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED] and
                    job.completed_at and job.completed_at < cutoff_time):
                    old_job_ids.append(job_id)
            
            for job_id in old_job_ids:
                del self.jobs_by_id[job_id]
            
            if old_job_ids:
                logger.debug(f"Cleaned up {len(old_job_ids)} old jobs")
                
        except Exception as e:
            logger.error(f"Error cleaning up old jobs: {e}")
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get comprehensive queue status."""
        with self.lock:
            queued_jobs = len([j for _, _, j in self.queue if j.status == JobStatus.QUEUED])
            processing_jobs = len([j for j in self.jobs_by_id.values() if j.status == JobStatus.PROCESSING])
            
            # Calculate average priority scores
            priority_scores = [j.priority_score for _, _, j in self.queue]
            avg_priority = np.mean(priority_scores) if priority_scores else 0.0
            
            return {
                'queue_length': queued_jobs,
                'processing_jobs': processing_jobs,
                'total_jobs_tracked': len(self.jobs_by_id),
                'average_priority_score': avg_priority,
                'resource_utilization': self.resource_manager.resources.current_utilization,
                'resource_availability': {
                    'cpu_cores': self.resource_manager.resources.cpu_cores_available,
                    'memory_gb': self.resource_manager.resources.memory_gb_available,
                    'gpu_memory_gb': self.resource_manager.resources.gpu_memory_gb_available
                },
                'metrics': {
                    'total_processed': self.metrics.total_jobs_processed,
                    'average_wait_time': self.metrics.average_wait_time,
                    'average_processing_time': self.metrics.average_processing_time,
                    'throughput_per_hour': self.metrics.throughput_jobs_per_hour
                },
                'job_statistics': dict(self.job_statistics),
                'user_satisfaction_avg': np.mean(list(self.user_satisfaction.values())) if self.user_satisfaction else 0.8
            }
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific job."""
        if job_id not in self.jobs_by_id:
            return None
        
        job = self.jobs_by_id[job_id]
        
        # Find queue position for queued jobs
        queue_position = None
        if job.status == JobStatus.QUEUED:
            for i, (_, _, queued_job) in enumerate(sorted(self.queue, key=lambda x: x[0])):
                if queued_job.job_id == job_id:
                    queue_position = i + 1
                    break
        
        return {
            'job_id': job.job_id,
            'user_id': job.user_id,
            'user_tier': job.user_tier.value,
            'job_type': job.job_type.value,
            'status': job.status.value,
            'priority_score': job.priority_score,
            'ai_priority_score': job.ai_priority_score,
            'queue_position': queue_position,
            'submitted_at': job.submitted_at.isoformat(),
            'started_at': job.started_at.isoformat() if job.started_at else None,
            'completed_at': job.completed_at.isoformat() if job.completed_at else None,
            'estimated_completion': job.estimated_completion.isoformat() if job.estimated_completion else None,
            'processing_time': job.processing_time,
            'retry_count': job.retry_count,
            'error_message': job.error_message,
            'resource_requirements': {
                'cpu_cores': job.resource_requirements.cpu_cores,
                'memory_gb': job.resource_requirements.memory_gb,
                'gpu_memory_gb': job.resource_requirements.gpu_memory_gb,
                'estimated_duration': job.resource_requirements.estimated_duration
            }
        }
    
    def shutdown(self):
        """Shutdown the priority queue system."""
        logger.info("🔄 Shutting down Intelligent Priority Queue...")
        
        self.processing_active = False
        
        # Wait for background thread
        if self.background_thread.is_alive():
            self.background_thread.join(timeout=30)
        
        # Cancel all queued jobs
        with self.lock:
            for _, _, job in self.queue:
                if job.status == JobStatus.QUEUED:
                    job.status = JobStatus.CANCELLED
                    job.completed_at = datetime.now()
        
        logger.info("✅ Intelligent Priority Queue shutdown complete")


# Global instance
_priority_queue_instance = None

def get_intelligent_priority_queue(initial_resources: Optional[ResourcePool] = None) -> IntelligentPriorityQueue:
    """Get the global intelligent priority queue instance."""
    global _priority_queue_instance
    if _priority_queue_instance is None:
        if initial_resources is None:
            # Default resource configuration
            initial_resources = ResourcePool(
                cpu_cores_total=8.0,
                cpu_cores_available=8.0,
                memory_gb_total=32.0,
                memory_gb_available=32.0,
                gpu_memory_gb_total=12.0,
                gpu_memory_gb_available=12.0,
                storage_gb_total=1000.0,
                storage_gb_available=1000.0,
                network_mbps_total=1000.0,
                network_mbps_available=1000.0
            )
        _priority_queue_instance = IntelligentPriorityQueue(initial_resources)
    return _priority_queue_instance