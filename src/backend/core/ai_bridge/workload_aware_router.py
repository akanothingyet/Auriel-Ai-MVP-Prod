"""
Workload-Aware Request Router - Checkpoint 15.4.2
==================================================

Implements advanced workload-aware request routing with capacity-based optimization.
This system understands different AI workload characteristics and routes requests
based on node capabilities, current load, resource requirements, and performance
history for optimal resource utilization.
"""

import asyncio
import logging
import time
import statistics
from typing import Dict, Any, Optional, List, Tuple, Set, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict, deque
import threading
import json
import sqlite3
import uuid
import numpy as np
from concurrent.futures import ThreadPoolExecutor

from .intelligent_request_router import (
    RoutingNode, RoutingRequest, RoutingDecision, WorkloadType, 
    NodeStatus, RoutingStrategy, IntelligentRequestRouter
)

logger = logging.getLogger(__name__)


@dataclass
class WorkloadProfile:
    """Profile of a specific workload type."""
    workload_type: WorkloadType
    average_duration: float
    cpu_intensity: float  # 0.0 - 1.0
    memory_intensity: float  # 0.0 - 1.0
    gpu_intensity: float  # 0.0 - 1.0
    io_intensity: float  # 0.0 - 1.0
    network_intensity: float  # 0.0 - 1.0
    parallel_capability: float  # How well it parallelizes (0.0 - 1.0)
    cache_friendliness: float  # How much it benefits from caching (0.0 - 1.0)
    peak_hours: List[int] = field(default_factory=list)  # Hours when this workload peaks
    seasonal_pattern: Dict[str, float] = field(default_factory=dict)
    resource_requirements: Dict[str, float] = field(default_factory=dict)
    typical_batch_size: int = 1
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NodeCapacity:
    """Detailed capacity information for a node."""
    node_id: str
    total_cpu_cores: int
    total_memory_gb: float
    total_gpu_memory_gb: float
    total_disk_gb: float
    network_bandwidth_mbps: float
    available_cpu: float  # 0.0 - 1.0
    available_memory: float  # 0.0 - 1.0
    available_gpu: float  # 0.0 - 1.0
    available_disk: float  # 0.0 - 1.0
    available_network: float  # 0.0 - 1.0
    specialized_capabilities: Set[str] = field(default_factory=set)
    performance_tier: str = "standard"  # "low", "standard", "high", "premium"
    cost_per_hour: float = 0.0
    reliability_score: float = 1.0
    last_updated: datetime = field(default_factory=datetime.now)


@dataclass
class WorkloadPrediction:
    """Prediction of workload requirements and performance."""
    workload_type: WorkloadType
    predicted_duration: float
    predicted_resource_usage: Dict[str, float]
    confidence: float
    best_nodes: List[str]
    alternative_nodes: List[str]
    estimated_cost: float
    predicted_performance: float
    risk_factors: List[str]
    optimization_suggestions: List[str]


class WorkloadAnalyzer:
    """Analyzes workload patterns and characteristics."""
    
    def __init__(self):
        self.workload_profiles = self._initialize_default_profiles()
        self.historical_data = defaultdict(lambda: deque(maxlen=10000))
        self.pattern_cache = {}
        self.learning_enabled = True
    
    def _initialize_default_profiles(self) -> Dict[WorkloadType, WorkloadProfile]:
        """Initialize default workload profiles based on AI workload characteristics."""
        profiles = {}
        
        # Viral Prediction - Fast inference, GPU-intensive
        profiles[WorkloadType.VIRAL_PREDICTION] = WorkloadProfile(
            workload_type=WorkloadType.VIRAL_PREDICTION,
            average_duration=1.2,
            cpu_intensity=0.3,
            memory_intensity=0.4,
            gpu_intensity=0.8,
            io_intensity=0.2,
            network_intensity=0.3,
            parallel_capability=0.9,
            cache_friendliness=0.7,
            peak_hours=[9, 10, 11, 14, 15, 16, 19, 20, 21],
            resource_requirements={'gpu_memory': 2.0, 'ram': 4.0}
        )
        
        # Content Moderation - CPU-intensive, real-time
        profiles[WorkloadType.CONTENT_MODERATION] = WorkloadProfile(
            workload_type=WorkloadType.CONTENT_MODERATION,
            average_duration=0.8,
            cpu_intensity=0.7,
            memory_intensity=0.5,
            gpu_intensity=0.6,
            io_intensity=0.3,
            network_intensity=0.4,
            parallel_capability=0.8,
            cache_friendliness=0.6,
            peak_hours=[8, 9, 10, 11, 12, 18, 19, 20, 21, 22],
            resource_requirements={'cpu_cores': 2, 'ram': 3.0}
        )
        
        # Pattern Recognition - Balanced workload
        profiles[WorkloadType.PATTERN_RECOGNITION] = WorkloadProfile(
            workload_type=WorkloadType.PATTERN_RECOGNITION,
            average_duration=2.1,
            cpu_intensity=0.6,
            memory_intensity=0.6,
            gpu_intensity=0.7,
            io_intensity=0.4,
            network_intensity=0.3,
            parallel_capability=0.7,
            cache_friendliness=0.8,
            peak_hours=[10, 11, 14, 15, 16, 17],
            resource_requirements={'gpu_memory': 3.0, 'ram': 6.0}
        )
        
        # Video Processing - Very resource-intensive
        profiles[WorkloadType.VIDEO_PROCESSING] = WorkloadProfile(
            workload_type=WorkloadType.VIDEO_PROCESSING,
            average_duration=8.5,
            cpu_intensity=0.8,
            memory_intensity=0.9,
            gpu_intensity=0.9,
            io_intensity=0.9,
            network_intensity=0.6,
            parallel_capability=0.6,
            cache_friendliness=0.4,
            peak_hours=[9, 10, 11, 14, 15, 16],
            resource_requirements={'gpu_memory': 8.0, 'ram': 16.0, 'disk': 10.0}
        )
        
        # ML Inference - GPU-intensive, variable duration
        profiles[WorkloadType.ML_INFERENCE] = WorkloadProfile(
            workload_type=WorkloadType.ML_INFERENCE,
            average_duration=1.8,
            cpu_intensity=0.4,
            memory_intensity=0.5,
            gpu_intensity=0.9,
            io_intensity=0.3,
            network_intensity=0.4,
            parallel_capability=0.8,
            cache_friendliness=0.9,
            peak_hours=[9, 10, 11, 13, 14, 15, 16, 17],
            resource_requirements={'gpu_memory': 4.0, 'ram': 8.0}
        )
        
        # Batch Processing - Long-running, resource-intensive
        profiles[WorkloadType.BATCH_PROCESSING] = WorkloadProfile(
            workload_type=WorkloadType.BATCH_PROCESSING,
            average_duration=45.0,
            cpu_intensity=0.9,
            memory_intensity=0.8,
            gpu_intensity=0.7,
            io_intensity=0.8,
            network_intensity=0.5,
            parallel_capability=0.9,
            cache_friendliness=0.3,
            peak_hours=[1, 2, 3, 4, 5, 6],  # Off-peak hours
            resource_requirements={'cpu_cores': 8, 'ram': 32.0, 'gpu_memory': 12.0},
            typical_batch_size=100
        )
        
        # Adaptive Learning - Medium intensity, learning patterns
        profiles[WorkloadType.ADAPTIVE_LEARNING] = WorkloadProfile(
            workload_type=WorkloadType.ADAPTIVE_LEARNING,
            average_duration=3.2,
            cpu_intensity=0.6,
            memory_intensity=0.7,
            gpu_intensity=0.8,
            io_intensity=0.5,
            network_intensity=0.4,
            parallel_capability=0.7,
            cache_friendliness=0.5,
            peak_hours=[10, 11, 14, 15, 16, 17, 18],
            resource_requirements={'gpu_memory': 6.0, 'ram': 12.0}
        )
        
        # Real-time Analysis - Low latency, high priority
        profiles[WorkloadType.REAL_TIME_ANALYSIS] = WorkloadProfile(
            workload_type=WorkloadType.REAL_TIME_ANALYSIS,
            average_duration=0.5,
            cpu_intensity=0.8,
            memory_intensity=0.6,
            gpu_intensity=0.9,
            io_intensity=0.2,
            network_intensity=0.8,
            parallel_capability=0.9,
            cache_friendliness=0.8,
            peak_hours=[8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21],
            resource_requirements={'gpu_memory': 1.5, 'ram': 2.0}
        )
        
        return profiles
    
    def analyze_workload(self, request: RoutingRequest) -> WorkloadPrediction:
        """Analyze workload and predict resource requirements."""
        profile = self.workload_profiles.get(request.workload_type)
        if not profile:
            # Create a default profile
            profile = WorkloadProfile(
                workload_type=request.workload_type,
                average_duration=2.0,
                cpu_intensity=0.5,
                memory_intensity=0.5,
                gpu_intensity=0.5,
                io_intensity=0.3,
                network_intensity=0.3,
                parallel_capability=0.7,
                cache_friendliness=0.5
            )
        
        # Adjust predictions based on request specifics
        duration_multiplier = 1.0
        if request.estimated_duration > 0:
            duration_multiplier = request.estimated_duration / profile.average_duration
        
        predicted_duration = profile.average_duration * duration_multiplier
        
        # Calculate resource usage prediction
        resource_usage = {
            'cpu': profile.cpu_intensity * duration_multiplier,
            'memory': profile.memory_intensity,
            'gpu': profile.gpu_intensity,
            'io': profile.io_intensity * duration_multiplier,
            'network': profile.network_intensity
        }
        
        # Time-based adjustments
        current_hour = request.timestamp.hour
        if current_hour in profile.peak_hours:
            duration_multiplier *= 1.2  # Slower during peak hours
            resource_usage['cpu'] *= 1.1
            resource_usage['memory'] *= 1.1
        
        # Priority adjustments
        if request.priority >= 8:
            # High priority requests get more resources
            for key in resource_usage:
                resource_usage[key] *= 1.15
        elif request.priority <= 3:
            # Low priority requests use fewer resources
            for key in resource_usage:
                resource_usage[key] *= 0.85
        
        return WorkloadPrediction(
            workload_type=request.workload_type,
            predicted_duration=predicted_duration,
            predicted_resource_usage=resource_usage,
            confidence=0.8,  # Base confidence
            best_nodes=[],  # To be filled by node analysis
            alternative_nodes=[],
            estimated_cost=0.0,
            predicted_performance=1.0,
            risk_factors=[],
            optimization_suggestions=[]
        )
    
    def update_workload_profile(self, workload_type: WorkloadType, 
                               actual_duration: float, actual_resources: Dict[str, float]):
        """Update workload profile based on actual performance."""
        if not self.learning_enabled:
            return
        
        profile = self.workload_profiles.get(workload_type)
        if not profile:
            return
        
        # Exponential moving average update
        alpha = 0.1
        profile.average_duration = (
            alpha * actual_duration + 
            (1 - alpha) * profile.average_duration
        )
        
        # Update resource intensities if available
        if 'cpu' in actual_resources:
            profile.cpu_intensity = (
                alpha * actual_resources['cpu'] + 
                (1 - alpha) * profile.cpu_intensity
            )
        
        if 'memory' in actual_resources:
            profile.memory_intensity = (
                alpha * actual_resources['memory'] + 
                (1 - alpha) * profile.memory_intensity
            )
        
        if 'gpu' in actual_resources:
            profile.gpu_intensity = (
                alpha * actual_resources['gpu'] + 
                (1 - alpha) * profile.gpu_intensity
            )
        
        # Store historical data
        self.historical_data[workload_type].append({
            'timestamp': datetime.now(),
            'duration': actual_duration,
            'resources': actual_resources
        })
    
    def get_workload_insights(self, workload_type: WorkloadType) -> Dict[str, Any]:
        """Get insights about a workload type."""
        profile = self.workload_profiles.get(workload_type)
        if not profile:
            return {}
        
        historical = list(self.historical_data[workload_type])
        
        insights = {
            'profile': asdict(profile),
            'historical_samples': len(historical),
            'average_duration': profile.average_duration,
            'resource_intensity': {
                'cpu': profile.cpu_intensity,
                'memory': profile.memory_intensity,
                'gpu': profile.gpu_intensity,
                'io': profile.io_intensity,
                'network': profile.network_intensity
            },
            'peak_hours': profile.peak_hours,
            'cache_friendliness': profile.cache_friendliness,
            'parallel_capability': profile.parallel_capability
        }
        
        if len(historical) > 10:
            recent_durations = [h['duration'] for h in historical[-50:]]
            insights['recent_average_duration'] = statistics.mean(recent_durations)
            insights['duration_std'] = statistics.stdev(recent_durations)
            insights['performance_trend'] = 'stable'  # Simple trend analysis
        
        return insights


class CapacityPlanner:
    """Plans capacity allocation and optimization."""
    
    def __init__(self):
        self.node_capacities: Dict[str, NodeCapacity] = {}
        self.allocation_history = deque(maxlen=10000)
        self.optimization_rules = self._initialize_optimization_rules()
    
    def _initialize_optimization_rules(self) -> Dict[str, Callable]:
        """Initialize capacity optimization rules."""
        return {
            'high_cpu_workload': lambda profile: profile.cpu_intensity > 0.7,
            'high_memory_workload': lambda profile: profile.memory_intensity > 0.7,
            'high_gpu_workload': lambda profile: profile.gpu_intensity > 0.7,
            'batch_workload': lambda profile: profile.workload_type == WorkloadType.BATCH_PROCESSING,
            'real_time_workload': lambda profile: profile.workload_type == WorkloadType.REAL_TIME_ANALYSIS,
            'cache_friendly': lambda profile: profile.cache_friendliness > 0.6,
            'parallel_friendly': lambda profile: profile.parallel_capability > 0.7
        }
    
    def register_node_capacity(self, capacity: NodeCapacity):
        """Register a node's capacity information."""
        self.node_capacities[capacity.node_id] = capacity
        logger.info(f"Registered capacity for node {capacity.node_id}")
    
    def update_node_availability(self, node_id: str, usage: Dict[str, float]):
        """Update node resource availability."""
        if node_id not in self.node_capacities:
            return
        
        capacity = self.node_capacities[node_id]
        
        # Update available resources (1.0 - usage)
        capacity.available_cpu = max(0.0, 1.0 - usage.get('cpu', 0.0))
        capacity.available_memory = max(0.0, 1.0 - usage.get('memory', 0.0))
        capacity.available_gpu = max(0.0, 1.0 - usage.get('gpu', 0.0))
        capacity.available_disk = max(0.0, 1.0 - usage.get('disk', 0.0))
        capacity.available_network = max(0.0, 1.0 - usage.get('network', 0.0))
        capacity.last_updated = datetime.now()
    
    def find_optimal_nodes(self, prediction: WorkloadPrediction, 
                          available_nodes: List[RoutingNode]) -> Tuple[List[str], List[str]]:
        """Find optimal nodes for a workload."""
        best_nodes = []
        alternative_nodes = []
        
        node_scores = []
        
        for node in available_nodes:
            if node.status != NodeStatus.HEALTHY:
                continue
            
            capacity = self.node_capacities.get(node.node_id)
            if not capacity:
                # Create default capacity
                capacity = NodeCapacity(
                    node_id=node.node_id,
                    total_cpu_cores=8,
                    total_memory_gb=32.0,
                    total_gpu_memory_gb=16.0,
                    total_disk_gb=500.0,
                    network_bandwidth_mbps=1000.0,
                    available_cpu=1.0 - node.cpu_usage,
                    available_memory=1.0 - node.memory_usage,
                    available_gpu=1.0 - node.gpu_usage,
                    available_disk=0.8,
                    available_network=0.9
                )
                self.node_capacities[node.node_id] = capacity
            
            score = self._calculate_node_score(node, capacity, prediction)
            node_scores.append((node.node_id, score))
        
        # Sort by score (descending)
        node_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Top 3 are best nodes
        best_nodes = [node_id for node_id, score in node_scores[:3] if score > 0.6]
        
        # Next 3 are alternatives
        alternative_nodes = [node_id for node_id, score in node_scores[3:6] if score > 0.4]
        
        return best_nodes, alternative_nodes
    
    def _calculate_node_score(self, node: RoutingNode, capacity: NodeCapacity, 
                            prediction: WorkloadPrediction) -> float:
        """Calculate suitability score for a node."""
        score = 0.0
        
        # Workload capability match
        if prediction.workload_type in node.capabilities:
            score += 0.2
        
        # Resource availability score
        resource_score = 0.0
        resources = prediction.predicted_resource_usage
        
        # CPU availability
        if resources.get('cpu', 0) <= capacity.available_cpu:
            resource_score += 0.25 * (capacity.available_cpu - resources.get('cpu', 0))
        else:
            resource_score -= 0.1  # Penalty for insufficient CPU
        
        # Memory availability
        if resources.get('memory', 0) <= capacity.available_memory:
            resource_score += 0.25 * (capacity.available_memory - resources.get('memory', 0))
        else:
            resource_score -= 0.15  # Penalty for insufficient memory
        
        # GPU availability
        if resources.get('gpu', 0) <= capacity.available_gpu:
            resource_score += 0.3 * (capacity.available_gpu - resources.get('gpu', 0))
        else:
            resource_score -= 0.2  # Penalty for insufficient GPU
        
        # I/O and network availability
        if resources.get('io', 0) <= capacity.available_disk:
            resource_score += 0.1 * (capacity.available_disk - resources.get('io', 0))
        
        if resources.get('network', 0) <= capacity.available_network:
            resource_score += 0.1 * (capacity.available_network - resources.get('network', 0))
        
        score += resource_score
        
        # Performance factors
        performance_score = (
            node.success_rate * 0.2 +
            (1.0 / max(node.average_response_time, 0.001)) * 0.05 +
            (1.0 / max(node.queue_depth + 1, 1)) * 0.1 +
            (1.0 - node.current_connections / max(node.max_connections, 1)) * 0.15
        )
        
        score += performance_score
        
        # Tier and reliability bonus
        tier_bonus = {
            'premium': 0.15,
            'high': 0.1,
            'standard': 0.05,
            'low': 0.0
        }.get(capacity.performance_tier, 0.0)
        
        score += tier_bonus + (capacity.reliability_score * 0.1)
        
        # Cost consideration (lower cost is better, but not primary factor)
        if capacity.cost_per_hour > 0:
            cost_factor = min(1.0 / capacity.cost_per_hour, 0.1)
            score += cost_factor * 0.05
        
        return max(0.0, min(1.0, score))
    
    def get_capacity_report(self) -> Dict[str, Any]:
        """Get capacity utilization report."""
        total_nodes = len(self.node_capacities)
        if total_nodes == 0:
            return {}
        
        # Aggregate capacity metrics
        total_cpu = sum(c.total_cpu_cores for c in self.node_capacities.values())
        total_memory = sum(c.total_memory_gb for c in self.node_capacities.values())
        total_gpu = sum(c.total_gpu_memory_gb for c in self.node_capacities.values())
        
        available_cpu = sum(c.available_cpu * c.total_cpu_cores for c in self.node_capacities.values())
        available_memory = sum(c.available_memory * c.total_memory_gb for c in self.node_capacities.values())
        available_gpu = sum(c.available_gpu * c.total_gpu_memory_gb for c in self.node_capacities.values())
        
        utilization_cpu = 1.0 - (available_cpu / max(total_cpu, 1))
        utilization_memory = 1.0 - (available_memory / max(total_memory, 1))
        utilization_gpu = 1.0 - (available_gpu / max(total_gpu, 1))
        
        # Node tier distribution
        tier_distribution = defaultdict(int)
        for capacity in self.node_capacities.values():
            tier_distribution[capacity.performance_tier] += 1
        
        return {
            'total_nodes': total_nodes,
            'resource_totals': {
                'cpu_cores': total_cpu,
                'memory_gb': total_memory,
                'gpu_memory_gb': total_gpu
            },
            'resource_utilization': {
                'cpu': utilization_cpu,
                'memory': utilization_memory,
                'gpu': utilization_gpu
            },
            'tier_distribution': dict(tier_distribution),
            'capacity_per_node': {
                node_id: {
                    'cpu_available': capacity.available_cpu,
                    'memory_available': capacity.available_memory,
                    'gpu_available': capacity.available_gpu,
                    'performance_tier': capacity.performance_tier,
                    'reliability_score': capacity.reliability_score
                }
                for node_id, capacity in self.node_capacities.items()
            }
        }


class WorkloadAwareRouter(IntelligentRequestRouter):
    """Workload-aware router with capacity-based optimization."""
    
    def __init__(self, db_path: str = "workload_aware_routing.db"):
        super().__init__(db_path)
        self.workload_analyzer = WorkloadAnalyzer()
        self.capacity_planner = CapacityPlanner()
        self.routing_strategy = RoutingStrategy.WORKLOAD_AWARE
        
        # Workload-specific metrics
        self.workload_performance = defaultdict(lambda: deque(maxlen=1000))
        self.capacity_predictions = {}
        
        logger.info("Workload-aware router initialized")
    
    def register_node_with_capacity(self, node: RoutingNode, capacity: NodeCapacity):
        """Register a node with detailed capacity information."""
        self.register_node(node)
        self.capacity_planner.register_node_capacity(capacity)
    
    def route_request_workload_aware(self, request: RoutingRequest) -> Optional[RoutingDecision]:
        """Route request using workload-aware analysis."""
        start_time = time.time()
        
        # Analyze workload
        workload_prediction = self.workload_analyzer.analyze_workload(request)
        
        with self.lock:
            available_nodes = list(self.nodes.values())
        
        if not available_nodes:
            self.failed_routes += 1
            return None
        
        # Find optimal nodes based on capacity analysis
        best_nodes, alternative_nodes = self.capacity_planner.find_optimal_nodes(
            workload_prediction, available_nodes
        )
        
        # Update prediction with node analysis
        workload_prediction.best_nodes = best_nodes
        workload_prediction.alternative_nodes = alternative_nodes
        
        # Select the best node
        selected_node = None
        confidence = 0.0
        
        if best_nodes:
            # Select from best nodes using additional criteria
            best_node_objects = [
                node for node in available_nodes 
                if node.node_id in best_nodes and node.status == NodeStatus.HEALTHY
            ]
            
            if best_node_objects:
                # Use workload-aware selection from best candidates
                selected_node = self.load_balancer.workload_aware(best_node_objects, request)
                confidence = 0.9
            
        if not selected_node and alternative_nodes:
            # Fallback to alternative nodes
            alt_node_objects = [
                node for node in available_nodes 
                if node.node_id in alternative_nodes and node.status == NodeStatus.HEALTHY
            ]
            
            if alt_node_objects:
                selected_node = self.load_balancer.capacity_weighted(alt_node_objects, request)
                confidence = 0.7
        
        if not selected_node:
            # Final fallback to any healthy node
            healthy_nodes = [n for n in available_nodes if n.status == NodeStatus.HEALTHY]
            if healthy_nodes:
                selected_node = self.load_balancer.round_robin(healthy_nodes)
                confidence = 0.5
        
        if not selected_node:
            self.failed_routes += 1
            return None
        
        routing_time = time.time() - start_time
        
        # Create enhanced routing decision
        decision = RoutingDecision(
            request_id=request.request_id,
            selected_node=selected_node.node_id,
            decision_time=datetime.now(),
            confidence_score=confidence,
            routing_strategy=RoutingStrategy.WORKLOAD_AWARE,
            factors_considered={
                'workload_analysis': True,
                'capacity_planning': True,
                'predicted_duration': workload_prediction.predicted_duration,
                'resource_requirements': workload_prediction.predicted_resource_usage,
                'best_nodes_count': len(best_nodes),
                'alternative_nodes_count': len(alternative_nodes)
            },
            alternative_nodes=alternative_nodes,
            predicted_response_time=workload_prediction.predicted_duration,
            metadata={
                'routing_time': routing_time,
                'workload_prediction': asdict(workload_prediction),
                'capacity_optimization': True
            }
        )
        
        # Update node connection count
        with self.lock:
            if selected_node.node_id in self.nodes:
                self.nodes[selected_node.node_id].current_connections += 1
        
        # Record decision
        self.db.record_routing_decision(decision)
        self.routing_history.append(decision)
        self.successful_routes += 1
        
        logger.debug(f"Workload-aware routing: {request.request_id} -> {selected_node.node_id} "
                   f"(confidence: {confidence:.2f}, predicted duration: {workload_prediction.predicted_duration:.2f}s)")
        
        return decision
    
    def complete_request_with_workload_update(self, request_id: str, node_id: str,
                                            response_time: float, success: bool,
                                            workload_type: WorkloadType,
                                            actual_resources: Optional[Dict[str, float]] = None):
        """Complete request and update workload learning."""
        # Standard completion
        self.complete_request(request_id, node_id, response_time, success)
        
        # Update workload profile learning
        if actual_resources:
            self.workload_analyzer.update_workload_profile(
                workload_type, response_time, actual_resources
            )
        
        # Update capacity utilization
        if actual_resources:
            self.capacity_planner.update_node_availability(node_id, actual_resources)
        
        # Record workload performance
        self.workload_performance[workload_type].append({
            'timestamp': datetime.now(),
            'response_time': response_time,
            'success': success,
            'node_id': node_id
        })
    
    def get_workload_status(self) -> Dict[str, Any]:
        """Get workload-aware routing status."""
        base_status = self.get_routing_status()
        
        # Add workload-specific metrics
        workload_metrics = {}
        for workload_type, performance_data in self.workload_performance.items():
            if performance_data:
                recent_data = list(performance_data)[-100:]  # Last 100 requests
                success_rate = sum(1 for d in recent_data if d['success']) / len(recent_data)
                avg_response_time = statistics.mean(d['response_time'] for d in recent_data)
                
                workload_metrics[workload_type.value] = {
                    'total_requests': len(performance_data),
                    'recent_success_rate': success_rate,
                    'average_response_time': avg_response_time,
                    'insights': self.workload_analyzer.get_workload_insights(workload_type)
                }
        
        # Add capacity metrics
        capacity_report = self.capacity_planner.get_capacity_report()
        
        # Enhanced status
        base_status.update({
            'workload_aware_routing': True,
            'workload_metrics': workload_metrics,
            'capacity_report': capacity_report,
            'total_workload_types': len(self.workload_performance),
            'learning_enabled': self.workload_analyzer.learning_enabled
        })
        
        return base_status
    
    def optimize_routing_strategy(self) -> Dict[str, Any]:
        """Optimize routing strategy based on performance history."""
        optimization_results = {
            'timestamp': datetime.now(),
            'optimizations_applied': [],
            'performance_improvements': {},
            'recommendations': []
        }
        
        # Analyze workload performance patterns
        for workload_type, performance_data in self.workload_performance.items():
            if len(performance_data) < 50:
                continue  # Need more data
            
            recent_data = list(performance_data)[-100:]
            
            # Calculate performance metrics
            success_rate = sum(1 for d in recent_data if d['success']) / len(recent_data)
            avg_response_time = statistics.mean(d['response_time'] for d in recent_data)
            
            # Node performance analysis
            node_performance = defaultdict(list)
            for data in recent_data:
                node_performance[data['node_id']].append(data['response_time'])
            
            # Identify best performing nodes for this workload
            best_nodes = []
            for node_id, response_times in node_performance.items():
                if len(response_times) >= 5:  # Minimum sample size
                    avg_time = statistics.mean(response_times)
                    if avg_time < avg_response_time * 0.8:  # 20% better than average
                        best_nodes.append(node_id)
            
            if best_nodes:
                optimization_results['recommendations'].append(
                    f"For {workload_type.value}, prefer nodes: {', '.join(best_nodes)}"
                )
        
        # Capacity optimization recommendations
        capacity_report = self.capacity_planner.get_capacity_report()
        if capacity_report:
            utilization = capacity_report['resource_utilization']
            
            if utilization.get('gpu', 0) > 0.8:
                optimization_results['recommendations'].append(
                    "GPU utilization high (>80%) - consider adding GPU-optimized nodes"
                )
            
            if utilization.get('memory', 0) > 0.85:
                optimization_results['recommendations'].append(
                    "Memory utilization high (>85%) - consider adding high-memory nodes"
                )
            
            if utilization.get('cpu', 0) > 0.9:
                optimization_results['recommendations'].append(
                    "CPU utilization very high (>90%) - consider adding CPU-optimized nodes"
                )
        
        return optimization_results


# Example usage and testing
if __name__ == "__main__":
    # Create workload-aware router
    router = WorkloadAwareRouter()
    router.start()
    
    # Create nodes with detailed capacity information
    nodes_with_capacity = [
        (
            RoutingNode(
                node_id="gpu-node-1",
                host="localhost",
                port=8001,
                capabilities={WorkloadType.VIRAL_PREDICTION, WorkloadType.ML_INFERENCE, WorkloadType.PATTERN_RECOGNITION},
                weight=2.0,
                max_connections=50
            ),
            NodeCapacity(
                node_id="gpu-node-1",
                total_cpu_cores=16,
                total_memory_gb=64.0,
                total_gpu_memory_gb=24.0,
                total_disk_gb=1000.0,
                network_bandwidth_mbps=10000.0,
                available_cpu=0.7,
                available_memory=0.6,
                available_gpu=0.8,
                available_disk=0.9,
                available_network=0.95,
                performance_tier="premium",
                cost_per_hour=5.0,
                reliability_score=0.99
            )
        ),
        (
            RoutingNode(
                node_id="cpu-node-1",
                host="localhost",
                port=8002,
                capabilities={WorkloadType.CONTENT_MODERATION, WorkloadType.BATCH_PROCESSING},
                weight=1.5,
                max_connections=100
            ),
            NodeCapacity(
                node_id="cpu-node-1",
                total_cpu_cores=32,
                total_memory_gb=128.0,
                total_gpu_memory_gb=8.0,
                total_disk_gb=2000.0,
                network_bandwidth_mbps=5000.0,
                available_cpu=0.8,
                available_memory=0.7,
                available_gpu=0.9,
                available_disk=0.8,
                available_network=0.9,
                performance_tier="high",
                cost_per_hour=3.0,
                reliability_score=0.98
            )
        ),
        (
            RoutingNode(
                node_id="balanced-node-1",
                host="localhost",
                port=8003,
                capabilities={WorkloadType.VIDEO_PROCESSING, WorkloadType.ADAPTIVE_LEARNING, WorkloadType.REAL_TIME_ANALYSIS},
                weight=1.8,
                max_connections=75
            ),
            NodeCapacity(
                node_id="balanced-node-1",
                total_cpu_cores=24,
                total_memory_gb=96.0,
                total_gpu_memory_gb=16.0,
                total_disk_gb=1500.0,
                network_bandwidth_mbps=8000.0,
                available_cpu=0.6,
                available_memory=0.5,
                available_gpu=0.7,
                available_disk=0.85,
                available_network=0.92,
                performance_tier="high",
                cost_per_hour=4.0,
                reliability_score=0.97
            )
        )
    ]
    
    # Register nodes with capacity
    for node, capacity in nodes_with_capacity:
        router.register_node_with_capacity(node, capacity)
    
    # Simulate workload-aware requests
    workload_types = [
        WorkloadType.VIRAL_PREDICTION,
        WorkloadType.CONTENT_MODERATION,
        WorkloadType.PATTERN_RECOGNITION,
        WorkloadType.VIDEO_PROCESSING,
        WorkloadType.ML_INFERENCE,
        WorkloadType.BATCH_PROCESSING
    ]
    
    print("Simulating workload-aware routing...")
    for i in range(20):
        workload_type = random.choice(workload_types)
        
        request = RoutingRequest(
            request_id=f"workload-req-{i}",
            workload_type=workload_type,
            priority=random.randint(1, 10),
            estimated_duration=random.uniform(0.5, 10.0),
            client_id=f"client-{random.randint(1, 5)}"
        )
        
        decision = router.route_request_workload_aware(request)
        if decision:
            print(f"Request {request.request_id} ({workload_type.value}) -> {decision.selected_node} "
                  f"(confidence: {decision.confidence_score:.2f})")
            
            # Simulate request completion with workload learning
            response_time = random.uniform(0.1, 5.0)
            success = random.random() > 0.05  # 95% success rate
            
            # Simulate resource usage
            actual_resources = {
                'cpu': random.uniform(0.1, 0.8),
                'memory': random.uniform(0.1, 0.7),
                'gpu': random.uniform(0.1, 0.9),
                'disk': random.uniform(0.05, 0.3),
                'network': random.uniform(0.1, 0.5)
            }
            
            router.complete_request_with_workload_update(
                request.request_id, decision.selected_node,
                response_time, success, workload_type, actual_resources
            )
    
    # Print workload-aware status
    status = router.get_workload_status()
    print("\nWorkload-Aware Routing Status:")
    print(json.dumps({
        'total_requests': status['total_requests'],
        'success_rate': status['success_rate'],
        'workload_metrics': status.get('workload_metrics', {}),
        'capacity_utilization': status.get('capacity_report', {}).get('resource_utilization', {}),
        'optimization_insights': status.get('optimization_insights', {})
    }, indent=2))
    
    # Get optimization recommendations
    optimization = router.optimize_routing_strategy()
    print("\nOptimization Recommendations:")
    for rec in optimization['recommendations']:
        print(f"- {rec}")
    
    router.stop()