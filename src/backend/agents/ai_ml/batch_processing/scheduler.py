"""
Smart Scheduler - Intelligent scheduling for batch video processing
"""

import logging
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import heapq
import numpy as np
from enum import Enum

logger = logging.getLogger(__name__)

class SchedulingStrategy(Enum):
    """Scheduling strategies for different scenarios"""
    SUCCESS_FIRST = "success_first"  # Prioritize high success potential
    RESOURCE_OPTIMAL = "resource_optimal"  # Optimize resource usage
    DEADLINE_DRIVEN = "deadline_driven"  # Meet time constraints
    PATTERN_GROUPED = "pattern_grouped"  # Group similar patterns
    BALANCED = "balanced"  # Balance all factors

@dataclass
class SchedulingMetrics:
    """Metrics for scheduling decisions"""
    predicted_success: float
    resource_requirements: Dict[str, float]
    estimated_duration: float
    pattern_similarity: float
    deadline_urgency: float
    group_benefit: float  # Benefit from processing with similar videos
    

class SmartScheduler:
    """
    Intelligent scheduler that prioritizes videos based on multiple factors
    including success prediction, resource availability, and pattern grouping
    """
    
    def __init__(
        self,
        strategy: SchedulingStrategy = SchedulingStrategy.BALANCED,
        lookahead_window: int = 10,
        enable_preemption: bool = True
    ):
        self.strategy = strategy
        self.lookahead_window = lookahead_window
        self.enable_preemption = enable_preemption
        
        # Scheduling history for learning
        self.scheduling_history: List[Dict[str, Any]] = []
        self.performance_metrics: Dict[str, float] = {}
        
        # Priority weights for different strategies
        self.strategy_weights = {
            SchedulingStrategy.SUCCESS_FIRST: {
                'success': 0.6,
                'resource': 0.1,
                'deadline': 0.1,
                'pattern': 0.2
            },
            SchedulingStrategy.RESOURCE_OPTIMAL: {
                'success': 0.2,
                'resource': 0.5,
                'deadline': 0.1,
                'pattern': 0.2
            },
            SchedulingStrategy.DEADLINE_DRIVEN: {
                'success': 0.2,
                'resource': 0.1,
                'deadline': 0.6,
                'pattern': 0.1
            },
            SchedulingStrategy.PATTERN_GROUPED: {
                'success': 0.2,
                'resource': 0.1,
                'deadline': 0.1,
                'pattern': 0.6
            },
            SchedulingStrategy.BALANCED: {
                'success': 0.25,
                'resource': 0.25,
                'deadline': 0.25,
                'pattern': 0.25
            }
        }
        
        logger.info(f"Initialized Smart Scheduler with {strategy.value} strategy")
        
    def get_next_batch(
        self,
        queue: List[Any],  # List of BatchJob objects
        available_resources: Dict[str, float],
        current_time: Optional[datetime] = None
    ) -> Optional[Any]:
        """
        Select the next batch to process based on intelligent scheduling
        
        Args:
            queue: List of pending batch jobs
            available_resources: Currently available resources
            current_time: Current timestamp for deadline calculations
            
        Returns:
            Selected batch job or None if no suitable job
        """
        if not queue:
            return None
            
        current_time = current_time or datetime.now()
        
        # Calculate scheduling metrics for each job
        job_metrics = []
        for job in queue:
            metrics = self._calculate_scheduling_metrics(
                job,
                available_resources,
                current_time,
                queue
            )
            
            # Check if job can be scheduled with available resources
            if self._can_schedule_job(job, metrics, available_resources):
                priority_score = self._calculate_priority_score(
                    job,
                    metrics
                )
                job_metrics.append((priority_score, job, metrics))
                
        if not job_metrics:
            logger.warning("No jobs can be scheduled with available resources")
            return None
            
        # Sort by priority score (higher is better)
        job_metrics.sort(key=lambda x: x[0], reverse=True)
        
        # Consider lookahead for better global optimization
        if self.lookahead_window > 1 and len(job_metrics) > 1:
            best_job = self._optimize_with_lookahead(
                job_metrics[:self.lookahead_window],
                available_resources,
                current_time
            )
        else:
            best_job = job_metrics[0][1]
            
        # Record scheduling decision for learning
        self._record_scheduling_decision(
            best_job,
            job_metrics[0][2],
            available_resources
        )
        
        logger.info(f"Selected batch job {best_job.id} with priority {job_metrics[0][0]:.3f}")
        return best_job
        
    def _calculate_scheduling_metrics(
        self,
        job: Any,
        available_resources: Dict[str, float],
        current_time: datetime,
        queue: List[Any]
    ) -> SchedulingMetrics:
        """Calculate comprehensive metrics for scheduling decision"""
        # Predicted success (from job priority)
        predicted_success = job.priority
        
        # Resource requirements estimation
        resource_requirements = self._estimate_resource_requirements(job)
        
        # Estimated processing duration
        estimated_duration = self._estimate_processing_duration(
            job,
            available_resources
        )
        
        # Pattern similarity with other jobs in queue
        pattern_similarity = self._calculate_pattern_similarity(job, queue)
        
        # Deadline urgency (if job has deadline)
        deadline_urgency = self._calculate_deadline_urgency(
            job,
            current_time,
            estimated_duration
        )
        
        # Group processing benefit
        group_benefit = self._calculate_group_benefit(job, queue)
        
        return SchedulingMetrics(
            predicted_success=predicted_success,
            resource_requirements=resource_requirements,
            estimated_duration=estimated_duration,
            pattern_similarity=pattern_similarity,
            deadline_urgency=deadline_urgency,
            group_benefit=group_benefit
        )
        
    def _estimate_resource_requirements(self, job: Any) -> Dict[str, float]:
        """Estimate resource requirements for a job"""
        video_count = len(job.videos)
        
        # Base requirements
        requirements = {
            'cpu': 0.25 * video_count,  # 25% CPU per video
            'memory': 2.0 * video_count,  # 2GB per video
            'gpu': 0.3 * video_count if job.optimization_profile != 'speed' else 0.1 * video_count
        }
        
        # Adjust based on optimization profile
        if job.optimization_profile == 'quality':
            requirements['cpu'] *= 1.5
            requirements['memory'] *= 1.5
            requirements['gpu'] *= 2.0
        elif job.optimization_profile == 'speed':
            requirements['cpu'] *= 0.7
            requirements['memory'] *= 0.8
            
        return requirements
        
    def _estimate_processing_duration(
        self,
        job: Any,
        available_resources: Dict[str, float]
    ) -> float:
        """Estimate processing duration in seconds"""
        base_duration_per_video = 120  # 2 minutes base
        
        # Adjust based on optimization profile
        if job.optimization_profile == 'quality':
            base_duration_per_video *= 2.0
        elif job.optimization_profile == 'speed':
            base_duration_per_video *= 0.5
            
        # Adjust based on available GPU
        if available_resources.get('gpu', 0) > 0.5:
            base_duration_per_video *= 0.4  # 60% faster with good GPU
            
        # Account for parallelization
        parallel_factor = min(4, available_resources.get('cpu', 1))
        total_duration = (len(job.videos) * base_duration_per_video) / parallel_factor
        
        return total_duration
        
    def _calculate_pattern_similarity(
        self,
        job: Any,
        queue: List[Any]
    ) -> float:
        """Calculate pattern similarity with other jobs in queue"""
        if not queue or len(queue) == 1:
            return 0.0
            
        # Simple similarity based on platform and group_id
        similarities = []
        for other_job in queue:
            if other_job.id == job.id:
                continue
                
            similarity = 0.0
            
            # Same platform target
            if job.platform_target == other_job.platform_target:
                similarity += 0.3
                
            # Same series/group
            if job.group_id and job.group_id == other_job.group_id:
                similarity += 0.5
                
            # Similar priority (likely similar content)
            priority_diff = abs(job.priority - other_job.priority)
            similarity += 0.2 * (1 - priority_diff)
            
            similarities.append(similarity)
            
        return np.mean(similarities) if similarities else 0.0
        
    def _calculate_deadline_urgency(
        self,
        job: Any,
        current_time: datetime,
        estimated_duration: float
    ) -> float:
        """Calculate urgency based on deadline (if exists)"""
        # For now, return based on how long job has been waiting
        wait_time = (current_time - job.created_at).total_seconds()
        
        # Normalize to 0-1 (1 hour = 0.5 urgency)
        urgency = min(1.0, wait_time / 7200)
        
        return urgency
        
    def _calculate_group_benefit(
        self,
        job: Any,
        queue: List[Any]
    ) -> float:
        """Calculate benefit from processing with similar jobs"""
        if not job.group_id:
            return 0.0
            
        # Count jobs in same group
        group_count = sum(
            1 for j in queue 
            if j.group_id == job.group_id and j.id != job.id
        )
        
        # Normalize (max benefit at 4+ videos in group)
        benefit = min(1.0, group_count / 4.0)
        
        return benefit
        
    def _can_schedule_job(
        self,
        job: Any,
        metrics: SchedulingMetrics,
        available_resources: Dict[str, float]
    ) -> bool:
        """Check if job can be scheduled with available resources"""
        for resource, required in metrics.resource_requirements.items():
            if available_resources.get(resource, 0) < required:
                return False
        return True
        
    def _calculate_priority_score(
        self,
        job: Any,
        metrics: SchedulingMetrics
    ) -> float:
        """Calculate overall priority score based on strategy"""
        weights = self.strategy_weights[self.strategy]
        
        score = (
            weights['success'] * metrics.predicted_success +
            weights['resource'] * (1 - self._resource_fit_score(metrics)) +
            weights['deadline'] * metrics.deadline_urgency +
            weights['pattern'] * (metrics.pattern_similarity + metrics.group_benefit) / 2
        )
        
        # Apply learning adjustments
        score *= self._get_learning_adjustment(job)
        
        return score
        
    def _resource_fit_score(self, metrics: SchedulingMetrics) -> float:
        """Calculate how well job fits available resources (0-1, lower is better)"""
        # Simple sum of resource requirements (normalized)
        total_requirements = sum(metrics.resource_requirements.values())
        return min(1.0, total_requirements / 10.0)  # Normalize to 0-1
        
    def _optimize_with_lookahead(
        self,
        top_jobs: List[Tuple[float, Any, SchedulingMetrics]],
        available_resources: Dict[str, float],
        current_time: datetime
    ) -> Any:
        """Use lookahead to optimize scheduling decision"""
        best_sequence_score = -float('inf')
        best_job = top_jobs[0][1]
        
        for i, (score, job, metrics) in enumerate(top_jobs):
            # Simulate scheduling this job
            remaining_resources = self._subtract_resources(
                available_resources,
                metrics.resource_requirements
            )
            
            # Calculate expected benefit from subsequent scheduling
            future_benefit = self._estimate_future_benefit(
                job,
                [j for _, j, _ in top_jobs[i+1:]],
                remaining_resources,
                current_time
            )
            
            sequence_score = score + 0.3 * future_benefit  # Weight future benefit
            
            if sequence_score > best_sequence_score:
                best_sequence_score = sequence_score
                best_job = job
                
        return best_job
        
    def _subtract_resources(
        self,
        available: Dict[str, float],
        required: Dict[str, float]
    ) -> Dict[str, float]:
        """Subtract required resources from available"""
        remaining = available.copy()
        for resource, amount in required.items():
            remaining[resource] = max(0, remaining.get(resource, 0) - amount)
        return remaining
        
    def _estimate_future_benefit(
        self,
        scheduled_job: Any,
        remaining_jobs: List[Any],
        remaining_resources: Dict[str, float],
        current_time: datetime
    ) -> float:
        """Estimate benefit from future scheduling decisions"""
        if not remaining_jobs:
            return 0.0
            
        # Simple heuristic: benefit from scheduling similar jobs together
        benefit = 0.0
        for job in remaining_jobs[:3]:  # Look at next 3 jobs
            if job.group_id and job.group_id == scheduled_job.group_id:
                benefit += 0.5
            if job.platform_target == scheduled_job.platform_target:
                benefit += 0.3
                
        return benefit
        
    def _get_learning_adjustment(self, job: Any) -> float:
        """Get adjustment factor based on historical performance"""
        # Look for similar jobs in history
        similar_performance = []
        
        for historical in self.scheduling_history[-100:]:  # Last 100 decisions
            if historical['platform'] == job.platform_target:
                similar_performance.append(historical['performance'])
                
        if not similar_performance:
            return 1.0
            
        # Adjust based on average historical performance
        avg_performance = np.mean(similar_performance)
        return 0.8 + 0.4 * avg_performance  # Range: 0.8 - 1.2
        
    def _record_scheduling_decision(
        self,
        job: Any,
        metrics: SchedulingMetrics,
        resources: Dict[str, float]
    ):
        """Record scheduling decision for learning"""
        decision = {
            'timestamp': datetime.now(),
            'job_id': job.id,
            'platform': job.platform_target,
            'metrics': metrics,
            'resources': resources.copy(),
            'strategy': self.strategy.value,
            'performance': None  # To be updated later
        }
        
        self.scheduling_history.append(decision)
        
        # Trim history if too large
        if len(self.scheduling_history) > 1000:
            self.scheduling_history = self.scheduling_history[-500:]
            
    def update_job_performance(
        self,
        job_id: str,
        performance_score: float
    ):
        """Update historical performance for a completed job"""
        for decision in reversed(self.scheduling_history):
            if decision['job_id'] == job_id:
                decision['performance'] = performance_score
                self._update_performance_metrics(decision)
                break
                
    def _update_performance_metrics(self, decision: Dict[str, Any]):
        """Update overall performance metrics"""
        strategy = decision['strategy']
        if strategy not in self.performance_metrics:
            self.performance_metrics[strategy] = []
            
        if decision['performance'] is not None:
            self.performance_metrics[strategy].append(decision['performance'])
            
            # Keep only recent metrics
            if len(self.performance_metrics[strategy]) > 100:
                self.performance_metrics[strategy] = self.performance_metrics[strategy][-50:]
                
    def get_scheduling_stats(self) -> Dict[str, Any]:
        """Get scheduling statistics"""
        stats = {
            'total_scheduled': len(self.scheduling_history),
            'strategy_performance': {},
            'average_wait_time': self._calculate_average_wait_time(),
            'resource_utilization': self._calculate_resource_utilization()
        }
        
        # Calculate average performance by strategy
        for strategy, scores in self.performance_metrics.items():
            if scores:
                stats['strategy_performance'][strategy] = {
                    'average': np.mean(scores),
                    'std': np.std(scores),
                    'count': len(scores)
                }
                
        return stats
        
    def _calculate_average_wait_time(self) -> float:
        """Calculate average wait time for scheduled jobs"""
        wait_times = []
        for decision in self.scheduling_history[-100:]:
            if 'wait_time' in decision:
                wait_times.append(decision['wait_time'])
                
        return np.mean(wait_times) if wait_times else 0.0
        
    def _calculate_resource_utilization(self) -> Dict[str, float]:
        """Calculate average resource utilization"""
        utilizations = {'cpu': [], 'memory': [], 'gpu': []}
        
        for decision in self.scheduling_history[-100:]:
            metrics = decision.get('metrics')
            if metrics and hasattr(metrics, 'resource_requirements'):
                for resource, amount in metrics.resource_requirements.items():
                    if resource in utilizations:
                        utilizations[resource].append(amount)
                        
        return {
            resource: np.mean(values) if values else 0.0
            for resource, values in utilizations.items()
        }
        
    def optimize_strategy(self):
        """Optimize scheduling strategy based on performance"""
        if len(self.performance_metrics) < 2:
            return
            
        # Find best performing strategy
        best_strategy = self.strategy
        best_performance = 0.0
        
        for strategy_name, scores in self.performance_metrics.items():
            if scores and len(scores) >= 10:
                avg_performance = np.mean(scores)
                if avg_performance > best_performance:
                    best_performance = avg_performance
                    best_strategy = SchedulingStrategy(strategy_name)
                    
        if best_strategy != self.strategy:
            logger.info(f"Switching scheduling strategy from {self.strategy.value} to {best_strategy.value}")
            self.strategy = best_strategy