"""
Intelligent Load Balancer for AI Systems
========================================

Advanced load balancing system for distributing batch video processing across
all 52 AI intelligence systems with adaptive strategies and performance optimization.
"""

import asyncio
import logging
import time
import random
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, asdict
from enum import Enum
from collections import defaultdict, deque
import threading
from datetime import datetime, timedelta
import json
import statistics

from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AISystemType


logger = logging.getLogger(__name__)


class LoadBalancingStrategy(Enum):
    """Load balancing strategies for AI systems."""
    ROUND_ROBIN = "round_robin"          # Simple round-robin distribution
    WEIGHTED_ROUND_ROBIN = "weighted"    # Weighted based on capacity
    LEAST_CONNECTIONS = "least_conn"     # Route to least loaded system
    RESPONSE_TIME = "response_time"      # Route to fastest responding system
    ADAPTIVE = "adaptive"               # Dynamically adapt based on performance
    RESOURCE_AWARE = "resource_aware"    # Consider resource availability
    PRIORITY_BASED = "priority_based"    # Priority-based routing


class AISystemStatus(Enum):
    """AI system operational status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    OVERLOADED = "overloaded"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"


@dataclass
class AISystemMetrics:
    """Performance metrics for an AI system."""
    system_type: AISystemType
    active_jobs: int = 0
    completed_jobs: int = 0
    failed_jobs: int = 0
    total_processing_time: float = 0.0
    average_response_time: float = 0.0
    last_response_time: float = 0.0
    error_rate: float = 0.0
    capacity_utilization: float = 0.0
    health_score: float = 1.0
    status: AISystemStatus = AISystemStatus.HEALTHY
    last_updated: datetime = None
    
    # Resource usage metrics
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    gpu_usage: float = 0.0
    
    # Queue metrics
    queue_length: int = 0
    queue_wait_time: float = 0.0
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        total = self.completed_jobs + self.failed_jobs
        return self.completed_jobs / total if total > 0 else 1.0
    
    @property
    def throughput(self) -> float:
        """Calculate jobs per minute."""
        if self.total_processing_time > 0:
            return (self.completed_jobs * 60) / self.total_processing_time
        return 0.0
    
    def update_metrics(self, processing_time: float, success: bool, resource_usage: Dict[str, float]):
        """Update metrics with new job data."""
        if success:
            self.completed_jobs += 1
        else:
            self.failed_jobs += 1
        
        self.total_processing_time += processing_time
        self.last_response_time = processing_time
        
        # Update average response time with exponential smoothing
        alpha = 0.1  # Smoothing factor
        if self.average_response_time == 0:
            self.average_response_time = processing_time
        else:
            self.average_response_time = (alpha * processing_time + 
                                        (1 - alpha) * self.average_response_time)
        
        # Update error rate
        total_jobs = self.completed_jobs + self.failed_jobs
        self.error_rate = self.failed_jobs / total_jobs if total_jobs > 0 else 0.0
        
        # Update resource usage
        self.cpu_usage = resource_usage.get('cpu', 0.0)
        self.memory_usage = resource_usage.get('memory', 0.0)
        self.gpu_usage = resource_usage.get('gpu', 0.0)
        
        # Calculate capacity utilization
        self.capacity_utilization = max(self.cpu_usage, self.memory_usage, self.gpu_usage)
        
        # Update health score
        self._calculate_health_score()
        
        self.last_updated = datetime.now()
    
    def _calculate_health_score(self):
        """Calculate overall health score based on multiple factors."""
        # Success rate component (0-1)
        success_component = self.success_rate
        
        # Response time component (lower is better)
        # Normalize to 0-1 where 1 is excellent (fast response)
        max_acceptable_time = 60.0  # 60 seconds
        time_component = max(0, 1 - (self.average_response_time / max_acceptable_time))
        
        # Resource utilization component (0-1, optimal around 0.7)
        if self.capacity_utilization <= 0.7:
            resource_component = self.capacity_utilization / 0.7
        else:
            resource_component = max(0, 2 - (self.capacity_utilization / 0.7))
        
        # Queue length component (lower is better)
        max_queue_length = 10
        queue_component = max(0, 1 - (self.queue_length / max_queue_length))
        
        # Weighted combination
        self.health_score = (
            success_component * 0.3 +
            time_component * 0.3 +
            resource_component * 0.25 +
            queue_component * 0.15
        )
        
        # Update status based on health score
        if self.health_score >= 0.8:
            self.status = AISystemStatus.HEALTHY
        elif self.health_score >= 0.6:
            self.status = AISystemStatus.DEGRADED
        else:
            self.status = AISystemStatus.OVERLOADED


@dataclass
class LoadBalancingJob:
    """Job for load balancing assignment."""
    job_id: str
    video_id: str
    required_systems: List[AISystemType]
    priority: int = 1
    estimated_processing_time: float = 0.0
    resource_requirements: Dict[str, float] = None
    deadline: Optional[datetime] = None
    retry_count: int = 0
    
    def __post_init__(self):
        if self.resource_requirements is None:
            self.resource_requirements = {}


class IntelligentLoadBalancer:
    """
    Advanced load balancer for AI systems with intelligent routing and adaptation.
    
    Features:
    - Multiple load balancing strategies with automatic selection
    - Real-time performance monitoring and health tracking
    - Adaptive routing based on system performance
    - Resource-aware job placement
    - Priority-based scheduling
    - Automatic failover and recovery
    - Performance prediction and optimization
    """
    
    def __init__(self, strategy: LoadBalancingStrategy = LoadBalancingStrategy.ADAPTIVE):
        self.strategy = strategy
        
        # AI system metrics and tracking
        self.system_metrics: Dict[AISystemType, AISystemMetrics] = {}
        self.system_queues: Dict[AISystemType, deque] = {}
        self.system_weights: Dict[AISystemType, float] = {}
        
        # Load balancing state
        self.round_robin_counter = 0
        self.active_assignments: Dict[str, AISystemType] = {}  # job_id -> system
        
        # Performance monitoring
        self.performance_history = deque(maxlen=1000)
        self.strategy_performance = defaultdict(lambda: {'jobs': 0, 'avg_time': 0.0, 'success_rate': 1.0})
        
        # Strategy adaptation
        self.strategy_evaluation_interval = 300  # 5 minutes
        self.last_strategy_evaluation = time.time()
        self.strategy_candidates = list(LoadBalancingStrategy)
        
        # Background monitoring
        self.monitoring_active = False
        self.monitor_thread = None
        
        # System configuration
        self.ai_system_capacities = self._initialize_system_capacities()
        self.system_categories = self._categorize_ai_systems()
        
        # Initialize metrics for all AI systems
        self._initialize_system_metrics()
        
        # Start monitoring
        self._start_monitoring()
        
        logger.info(f"Intelligent Load Balancer initialized with strategy: {strategy.value}")
    
    def _initialize_system_capacities(self) -> Dict[AISystemType, Dict[str, Any]]:
        """Initialize capacity profiles for each AI system."""
        capacities = {}
        
        # High-capacity systems (can handle more concurrent jobs)
        high_capacity_systems = [
            AISystemType.VISUAL_LEARNING, AISystemType.PATTERN_RECOGNITION,
            AISystemType.QUALITY_PREDICTION, AISystemType.PLATFORM_INTELLIGENCE
        ]
        
        for system in high_capacity_systems:
            capacities[system] = {
                'max_concurrent_jobs': 8,
                'processing_capacity': 1.0,
                'resource_efficiency': 0.8,
                'estimated_time_per_job': 30.0
            }
        
        # Medium-capacity systems
        medium_capacity_systems = [
            AISystemType.CLIP_SELECTION, AISystemType.FACE_EMOTION,
            AISystemType.VIRAL_INTELLIGENCE, AISystemType.INTAKE
        ]
        
        for system in medium_capacity_systems:
            capacities[system] = {
                'max_concurrent_jobs': 5,
                'processing_capacity': 0.8,
                'resource_efficiency': 0.7,
                'estimated_time_per_job': 45.0
            }
        
        # Specialized systems (limited concurrency but high accuracy)
        specialized_systems = [
            AISystemType.TRANSCRIPTION, AISystemType.AUDIO_INTELLIGENCE
        ]
        
        for system in specialized_systems:
            capacities[system] = {
                'max_concurrent_jobs': 3,
                'processing_capacity': 0.6,
                'resource_efficiency': 0.9,
                'estimated_time_per_job': 60.0
            }
        
        return capacities
    
    def _categorize_ai_systems(self) -> Dict[str, List[AISystemType]]:
        """Categorize AI systems by their processing characteristics."""
        return {
            'gpu_intensive': [
                AISystemType.VISUAL_LEARNING, AISystemType.FACE_EMOTION,
                AISystemType.CLIP_SELECTION, AISystemType.PATTERN_RECOGNITION
            ],
            'cpu_intensive': [
                AISystemType.TRANSCRIPTION, AISystemType.AUDIO_INTELLIGENCE,
                AISystemType.PLATFORM_INTELLIGENCE
            ],
            'balanced': [
                AISystemType.QUALITY_PREDICTION, AISystemType.VIRAL_INTELLIGENCE,
                AISystemType.INTAKE
            ]
        }
    
    def _initialize_system_metrics(self):
        """Initialize metrics for all AI systems."""
        for system_type in AISystemType:
            self.system_metrics[system_type] = AISystemMetrics(system_type=system_type)
            self.system_queues[system_type] = deque()
            
            # Initialize weights based on capacity
            capacity = self.ai_system_capacities.get(system_type, {})
            self.system_weights[system_type] = capacity.get('processing_capacity', 1.0)
    
    def _start_monitoring(self):
        """Start background monitoring thread."""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
            self.monitor_thread.start()
            logger.info("Load balancer monitoring started")
    
    def _monitoring_loop(self):
        """Background monitoring loop."""
        while self.monitoring_active:
            try:
                self._update_system_health()
                self._evaluate_strategy_performance()
                self._adjust_system_weights()
                self._cleanup_stale_metrics()
                time.sleep(30)  # Monitor every 30 seconds
            except Exception as e:
                logger.error(f"Load balancer monitoring error: {e}")
                time.sleep(30)
    
    def _update_system_health(self):
        """Update health status for all AI systems."""
        for system_type, metrics in self.system_metrics.items():
            # Check if system has been updated recently
            if metrics.last_updated and datetime.now() - metrics.last_updated > timedelta(minutes=5):
                metrics.status = AISystemStatus.OFFLINE
                metrics.health_score = 0.0
            
            # Update queue metrics
            metrics.queue_length = len(self.system_queues[system_type])
            
            # Calculate average queue wait time
            if metrics.queue_length > 0:
                estimated_wait = metrics.queue_length * metrics.average_response_time
                metrics.queue_wait_time = estimated_wait
    
    def _evaluate_strategy_performance(self):
        """Evaluate and potentially adapt the load balancing strategy."""
        current_time = time.time()
        
        if current_time - self.last_strategy_evaluation < self.strategy_evaluation_interval:
            return
        
        # Only adapt if using adaptive strategy
        if self.strategy != LoadBalancingStrategy.ADAPTIVE:
            return
        
        # Analyze recent performance
        recent_jobs = [job for job in self.performance_history 
                      if current_time - job['timestamp'] < self.strategy_evaluation_interval]
        
        if len(recent_jobs) < 10:  # Not enough data
            return
        
        # Calculate current performance metrics
        avg_response_time = statistics.mean([job['response_time'] for job in recent_jobs])
        success_rate = sum(job['success'] for job in recent_jobs) / len(recent_jobs)
        load_distribution = self._calculate_load_distribution()
        
        # Evaluate different strategies
        strategy_scores = {}
        
        # Round robin: Good for even distribution
        distribution_variance = statistics.variance(load_distribution.values()) if len(load_distribution) > 1 else 0
        rr_score = 1.0 - min(distribution_variance / 10.0, 1.0)  # Lower variance is better
        strategy_scores[LoadBalancingStrategy.ROUND_ROBIN] = rr_score
        
        # Least connections: Good for responsive systems
        lc_score = success_rate * (1.0 - min(avg_response_time / 60.0, 1.0))
        strategy_scores[LoadBalancingStrategy.LEAST_CONNECTIONS] = lc_score
        
        # Response time: Good for performance
        rt_score = 1.0 - min(avg_response_time / 120.0, 1.0)  # 2 minutes max
        strategy_scores[LoadBalancingStrategy.RESPONSE_TIME] = rt_score
        
        # Resource aware: Good for mixed workloads
        resource_efficiency = self._calculate_resource_efficiency()
        ra_score = resource_efficiency * success_rate
        strategy_scores[LoadBalancingStrategy.RESOURCE_AWARE] = ra_score
        
        # Select best strategy
        best_strategy = max(strategy_scores.items(), key=lambda x: x[1])[0]
        
        if best_strategy != self.strategy:
            logger.info(f"Adapting load balancing strategy from {self.strategy.value} to {best_strategy.value}")
            self.strategy = best_strategy
        
        self.last_strategy_evaluation = current_time
    
    def _calculate_load_distribution(self) -> Dict[AISystemType, float]:
        """Calculate current load distribution across systems."""
        distribution = {}
        total_load = sum(metrics.active_jobs for metrics in self.system_metrics.values())
        
        for system_type, metrics in self.system_metrics.items():
            if total_load > 0:
                distribution[system_type] = metrics.active_jobs / total_load
            else:
                distribution[system_type] = 0.0
        
        return distribution
    
    def _calculate_resource_efficiency(self) -> float:
        """Calculate overall resource efficiency."""
        efficiencies = []
        
        for system_type, metrics in self.system_metrics.items():
            if metrics.status == AISystemStatus.HEALTHY:
                # Efficiency is high when utilization is in the sweet spot (50-80%)
                utilization = metrics.capacity_utilization
                if 0.5 <= utilization <= 0.8:
                    efficiency = 1.0
                elif utilization < 0.5:
                    efficiency = utilization / 0.5
                else:
                    efficiency = max(0, 2.0 - (utilization / 0.8))
                
                efficiencies.append(efficiency)
        
        return statistics.mean(efficiencies) if efficiencies else 0.5
    
    def _adjust_system_weights(self):
        """Dynamically adjust system weights based on performance."""
        for system_type, metrics in self.system_metrics.items():
            base_weight = self.ai_system_capacities.get(system_type, {}).get('processing_capacity', 1.0)
            
            # Adjust weight based on health score
            health_multiplier = max(0.1, metrics.health_score)
            
            # Adjust based on current load
            load_multiplier = 1.0
            if metrics.capacity_utilization > 0.8:
                load_multiplier = 0.5  # Reduce weight for overloaded systems
            elif metrics.capacity_utilization < 0.3:
                load_multiplier = 1.2  # Increase weight for underutilized systems
            
            # Adjust based on error rate
            error_multiplier = max(0.1, 1.0 - metrics.error_rate)
            
            # Calculate final weight
            self.system_weights[system_type] = (
                base_weight * health_multiplier * load_multiplier * error_multiplier
            )
    
    def _cleanup_stale_metrics(self):
        """Clean up old performance history."""
        current_time = time.time()
        
        # Remove old performance history
        while (self.performance_history and 
               current_time - self.performance_history[0]['timestamp'] > 7200):  # 2 hours
            self.performance_history.popleft()
    
    async def assign_job(self, job: LoadBalancingJob) -> Optional[AISystemType]:
        """Assign a job to the optimal AI system based on current strategy."""
        start_time = time.time()
        
        try:
            # Filter available systems for this job
            available_systems = self._get_available_systems(job.required_systems)
            
            if not available_systems:
                logger.warning(f"No available systems for job {job.job_id}")
                return None
            
            # Select system based on strategy
            selected_system = None
            
            if self.strategy == LoadBalancingStrategy.ROUND_ROBIN:
                selected_system = self._round_robin_selection(available_systems)
            
            elif self.strategy == LoadBalancingStrategy.WEIGHTED_ROUND_ROBIN:
                selected_system = self._weighted_round_robin_selection(available_systems)
            
            elif self.strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
                selected_system = self._least_connections_selection(available_systems)
            
            elif self.strategy == LoadBalancingStrategy.RESPONSE_TIME:
                selected_system = self._response_time_selection(available_systems)
            
            elif self.strategy == LoadBalancingStrategy.RESOURCE_AWARE:
                selected_system = self._resource_aware_selection(available_systems, job)
            
            elif self.strategy == LoadBalancingStrategy.PRIORITY_BASED:
                selected_system = self._priority_based_selection(available_systems, job)
            
            elif self.strategy == LoadBalancingStrategy.ADAPTIVE:
                # Use the best strategy for current conditions
                selected_system = self._adaptive_selection(available_systems, job)
            
            if selected_system:
                # Record assignment
                self.active_assignments[job.job_id] = selected_system
                self.system_metrics[selected_system].active_jobs += 1
                self.system_queues[selected_system].append(job)
                
                logger.debug(f"Assigned job {job.job_id} to {selected_system.value}")
                
                return selected_system
            
            return None
            
        except Exception as e:
            logger.error(f"Error assigning job {job.job_id}: {e}")
            return None
    
    def _get_available_systems(self, required_systems: List[AISystemType]) -> List[AISystemType]:
        """Get list of available systems from the required systems."""
        available = []
        
        for system_type in required_systems:
            metrics = self.system_metrics[system_type]
            capacity = self.ai_system_capacities.get(system_type, {})
            max_jobs = capacity.get('max_concurrent_jobs', 5)
            
            # Check if system is available
            if (metrics.status in [AISystemStatus.HEALTHY, AISystemStatus.DEGRADED] and
                metrics.active_jobs < max_jobs):
                available.append(system_type)
        
        return available
    
    def _round_robin_selection(self, available_systems: List[AISystemType]) -> AISystemType:
        """Simple round-robin selection."""
        if not available_systems:
            return None
        
        selected_index = self.round_robin_counter % len(available_systems)
        self.round_robin_counter += 1
        
        return available_systems[selected_index]
    
    def _weighted_round_robin_selection(self, available_systems: List[AISystemType]) -> AISystemType:
        """Weighted round-robin based on system weights."""
        if not available_systems:
            return None
        
        # Calculate cumulative weights
        weights = [self.system_weights[system] for system in available_systems]
        total_weight = sum(weights)
        
        if total_weight == 0:
            return self._round_robin_selection(available_systems)
        
        # Select based on weight
        rand_val = random.uniform(0, total_weight)
        cumulative = 0
        
        for i, weight in enumerate(weights):
            cumulative += weight
            if rand_val <= cumulative:
                return available_systems[i]
        
        return available_systems[-1]  # Fallback
    
    def _least_connections_selection(self, available_systems: List[AISystemType]) -> AISystemType:
        """Select system with least active connections."""
        if not available_systems:
            return None
        
        return min(available_systems, key=lambda s: self.system_metrics[s].active_jobs)
    
    def _response_time_selection(self, available_systems: List[AISystemType]) -> AISystemType:
        """Select system with best response time."""
        if not available_systems:
            return None
        
        # Filter systems with good response times
        responsive_systems = [
            system for system in available_systems
            if self.system_metrics[system].average_response_time > 0
        ]
        
        if not responsive_systems:
            return self._least_connections_selection(available_systems)
        
        return min(responsive_systems, 
                  key=lambda s: self.system_metrics[s].average_response_time)
    
    def _resource_aware_selection(self, available_systems: List[AISystemType], 
                                 job: LoadBalancingJob) -> AISystemType:
        """Select system based on resource requirements and availability."""
        if not available_systems:
            return None
        
        # Score systems based on resource fit
        system_scores = {}
        
        for system in available_systems:
            metrics = self.system_metrics[system]
            
            # Base score from health and utilization
            utilization_score = 1.0 - metrics.capacity_utilization
            health_score = metrics.health_score
            queue_score = 1.0 - min(metrics.queue_length / 10.0, 1.0)
            
            # Resource compatibility score
            resource_score = 1.0
            system_category = self._get_system_category(system)
            
            # Prefer systems that match job requirements
            if job.resource_requirements:
                gpu_req = job.resource_requirements.get('gpu', 0)
                cpu_req = job.resource_requirements.get('cpu', 0)
                
                if gpu_req > 0.5 and system_category == 'gpu_intensive':
                    resource_score *= 1.2
                elif cpu_req > 0.5 and system_category == 'cpu_intensive':
                    resource_score *= 1.2
                elif system_category == 'balanced':
                    resource_score *= 1.1
            
            # Combine scores
            total_score = (utilization_score * 0.3 + health_score * 0.3 + 
                          queue_score * 0.2 + resource_score * 0.2)
            
            system_scores[system] = total_score
        
        return max(system_scores.items(), key=lambda x: x[1])[0]
    
    def _priority_based_selection(self, available_systems: List[AISystemType], 
                                 job: LoadBalancingJob) -> AISystemType:
        """Select system based on job priority."""
        if not available_systems:
            return None
        
        # High priority jobs get the best available system
        if job.priority >= 3:
            return max(available_systems, key=lambda s: self.system_metrics[s].health_score)
        
        # Medium priority jobs use resource-aware selection
        elif job.priority == 2:
            return self._resource_aware_selection(available_systems, job)
        
        # Low priority jobs use least connections
        else:
            return self._least_connections_selection(available_systems)
    
    def _adaptive_selection(self, available_systems: List[AISystemType], 
                           job: LoadBalancingJob) -> AISystemType:
        """Adaptive selection based on current system state."""
        if not available_systems:
            return None
        
        # Analyze current conditions
        avg_utilization = statistics.mean([
            self.system_metrics[s].capacity_utilization for s in available_systems
        ])
        
        avg_queue_length = statistics.mean([
            self.system_metrics[s].queue_length for s in available_systems
        ])
        
        # Choose strategy based on conditions
        if avg_utilization > 0.8:
            # High utilization - use least connections
            return self._least_connections_selection(available_systems)
        
        elif avg_queue_length > 5:
            # High queue lengths - use response time
            return self._response_time_selection(available_systems)
        
        elif job.priority >= 3:
            # High priority - use priority-based
            return self._priority_based_selection(available_systems, job)
        
        else:
            # Normal conditions - use resource-aware
            return self._resource_aware_selection(available_systems, job)
    
    def _get_system_category(self, system: AISystemType) -> str:
        """Get the processing category for a system."""
        for category, systems in self.system_categories.items():
            if system in systems:
                return category
        return 'balanced'
    
    async def complete_job(self, job_id: str, processing_time: float, success: bool, 
                          resource_usage: Dict[str, float] = None) -> bool:
        """Mark a job as completed and update metrics."""
        try:
            if job_id not in self.active_assignments:
                logger.warning(f"Job {job_id} not found in active assignments")
                return False
            
            system_type = self.active_assignments.pop(job_id)
            metrics = self.system_metrics[system_type]
            
            # Update system metrics
            metrics.active_jobs = max(0, metrics.active_jobs - 1)
            metrics.update_metrics(processing_time, success, resource_usage or {})
            
            # Remove from queue
            queue = self.system_queues[system_type]
            queue_copy = list(queue)
            queue.clear()
            for job in queue_copy:
                if job.job_id != job_id:
                    queue.append(job)
            
            # Record performance history
            self.performance_history.append({
                'timestamp': time.time(),
                'job_id': job_id,
                'system_type': system_type.value,
                'processing_time': processing_time,
                'response_time': processing_time,  # Simplified
                'success': success,
                'strategy': self.strategy.value
            })
            
            logger.debug(f"Completed job {job_id} on {system_type.value} in {processing_time:.2f}s")
            return True
            
        except Exception as e:
            logger.error(f"Error completing job {job_id}: {e}")
            return False
    
    def get_system_recommendations(self, job: LoadBalancingJob) -> List[Tuple[AISystemType, float]]:
        """Get ranked recommendations for job assignment."""
        available_systems = self._get_available_systems(job.required_systems)
        recommendations = []
        
        for system in available_systems:
            metrics = self.system_metrics[system]
            
            # Calculate recommendation score
            health_component = metrics.health_score * 0.4
            utilization_component = (1.0 - metrics.capacity_utilization) * 0.3
            queue_component = max(0, 1.0 - (metrics.queue_length / 10.0)) * 0.2
            response_component = max(0, 1.0 - (metrics.average_response_time / 60.0)) * 0.1
            
            score = health_component + utilization_component + queue_component + response_component
            recommendations.append((system, score))
        
        # Sort by score (highest first)
        recommendations.sort(key=lambda x: x[1], reverse=True)
        
        return recommendations
    
    def get_load_balancing_statistics(self) -> Dict[str, Any]:
        """Get comprehensive load balancing statistics."""
        current_time = time.time()
        
        # System metrics
        system_stats = {}
        for system_type, metrics in self.system_metrics.items():
            system_stats[system_type.value] = {
                'active_jobs': metrics.active_jobs,
                'completed_jobs': metrics.completed_jobs,
                'failed_jobs': metrics.failed_jobs,
                'success_rate': metrics.success_rate,
                'average_response_time': metrics.average_response_time,
                'health_score': metrics.health_score,
                'status': metrics.status.value,
                'capacity_utilization': metrics.capacity_utilization,
                'queue_length': metrics.queue_length,
                'throughput': metrics.throughput
            }
        
        # Overall statistics
        total_active = sum(m.active_jobs for m in self.system_metrics.values())
        total_completed = sum(m.completed_jobs for m in self.system_metrics.values())
        total_failed = sum(m.failed_jobs for m in self.system_metrics.values())
        
        overall_success_rate = total_completed / (total_completed + total_failed) if (total_completed + total_failed) > 0 else 1.0
        
        # Recent performance
        recent_jobs = [job for job in self.performance_history 
                      if current_time - job['timestamp'] < 300]  # Last 5 minutes
        
        avg_recent_response = statistics.mean([job['response_time'] for job in recent_jobs]) if recent_jobs else 0.0
        
        return {
            'current_strategy': self.strategy.value,
            'system_statistics': system_stats,
            'overall_statistics': {
                'total_active_jobs': total_active,
                'total_completed_jobs': total_completed,
                'total_failed_jobs': total_failed,
                'overall_success_rate': overall_success_rate,
                'average_recent_response_time': avg_recent_response,
                'healthy_systems': len([m for m in self.system_metrics.values() 
                                      if m.status == AISystemStatus.HEALTHY]),
                'total_systems': len(self.system_metrics)
            },
            'performance_history_size': len(self.performance_history),
            'active_assignments': len(self.active_assignments)
        }
    
    def stop_monitoring(self):
        """Stop background monitoring."""
        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=10)
        logger.info("Load balancer monitoring stopped")
    
    def cleanup(self):
        """Cleanup load balancer resources."""
        logger.info("Cleaning up Intelligent Load Balancer...")
        
        # Stop monitoring
        self.stop_monitoring()
        
        # Clear active assignments
        self.active_assignments.clear()
        
        # Clear queues
        for queue in self.system_queues.values():
            queue.clear()
        
        # Reset metrics
        for metrics in self.system_metrics.values():
            metrics.active_jobs = 0
        
        logger.info("Intelligent Load Balancer cleanup completed")


# Singleton instance for global access
_intelligent_load_balancer_instance = None

def get_intelligent_load_balancer(strategy: LoadBalancingStrategy = LoadBalancingStrategy.ADAPTIVE) -> IntelligentLoadBalancer:
    """Get or create the global intelligent load balancer instance."""
    global _intelligent_load_balancer_instance
    if _intelligent_load_balancer_instance is None:
        _intelligent_load_balancer_instance = IntelligentLoadBalancer(strategy)
    return _intelligent_load_balancer_instance