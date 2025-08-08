"""
Resource Optimization and Cost-Effective Scaling - Checkpoint 15.4.3
======================================================================

Implements advanced resource optimization and cost-effective scaling strategies.
This system optimizes resource allocation, minimizes costs while maintaining
performance, and provides intelligent recommendations for scaling decisions.
"""

import logging
import time
import statistics
import math
from typing import Dict, Any, Optional, List, Tuple, Set
from dataclasses import dataclass, field, asdict
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict, deque
import json
import sqlite3
import uuid
import numpy as np

from .ai_auto_scaler import ScalingMetrics, ScalingAction, NodeType, ScalingDirection
from .workload_aware_router import NodeCapacity, WorkloadType

logger = logging.getLogger(__name__)


class OptimizationStrategy(Enum):
    """Resource optimization strategies."""
    COST_MINIMIZATION = "cost_minimization"
    PERFORMANCE_MAXIMIZATION = "performance_maximization"
    BALANCED_OPTIMIZATION = "balanced_optimization"
    EFFICIENCY_OPTIMIZATION = "efficiency_optimization"
    SUSTAINABILITY_OPTIMIZATION = "sustainability_optimization"
    BUDGET_CONSTRAINED = "budget_constrained"
    SLA_CONSTRAINED = "sla_constrained"


class ResourceType(Enum):
    """Types of resources to optimize."""
    CPU = "cpu"
    MEMORY = "memory"
    GPU = "gpu"
    STORAGE = "storage"
    NETWORK = "network"
    INSTANCES = "instances"


class CostModel(Enum):
    """Cost models for different pricing structures."""
    ON_DEMAND = "on_demand"
    RESERVED = "reserved"
    SPOT = "spot"
    HYBRID = "hybrid"
    USAGE_BASED = "usage_based"


@dataclass
class ResourceAllocation:
    """Represents resource allocation for a node."""
    node_id: str
    node_type: NodeType
    cpu_cores: int
    memory_gb: float
    gpu_count: int
    gpu_memory_gb: float
    storage_gb: float
    network_bandwidth_mbps: float
    cost_per_hour: float
    utilization_target: Dict[ResourceType, float]
    actual_utilization: Dict[ResourceType, float]
    efficiency_score: float
    workload_suitability: Dict[WorkloadType, float]
    geographic_region: str = "us-east-1"
    availability_zone: str = "a"
    instance_family: str = "general"


@dataclass
class OptimizationRecommendation:
    """Resource optimization recommendation."""
    recommendation_id: str
    timestamp: datetime
    strategy: OptimizationStrategy
    current_allocation: List[ResourceAllocation]
    recommended_allocation: List[ResourceAllocation]
    expected_cost_savings: float
    expected_performance_change: float
    confidence: float
    implementation_complexity: str  # "low", "medium", "high"
    risk_level: str  # "low", "medium", "high"
    estimated_migration_time: int  # minutes
    rollback_plan: List[str]
    prerequisites: List[str]
    success_metrics: List[str]
    business_impact: str
    technical_details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CostAnalysis:
    """Comprehensive cost analysis."""
    timestamp: datetime
    current_hourly_cost: float
    current_monthly_projection: float
    optimized_hourly_cost: float
    optimized_monthly_projection: float
    potential_savings_hourly: float
    potential_savings_monthly: float
    cost_breakdown: Dict[str, float]
    cost_trends: Dict[str, List[float]]
    efficiency_metrics: Dict[str, float]
    budget_utilization: float
    cost_per_request: float
    cost_per_workload: Dict[WorkloadType, float]
    roi_analysis: Dict[str, float]


@dataclass
class PerformanceMetrics:
    """Performance metrics for optimization."""
    timestamp: datetime
    response_time_p50: float
    response_time_p95: float
    response_time_p99: float
    throughput: float
    error_rate: float
    availability: float
    resource_utilization: Dict[ResourceType, float]
    workload_performance: Dict[WorkloadType, Dict[str, float]]
    sla_compliance: Dict[str, float]
    user_satisfaction_score: float


class ResourceOptimizer:
    """Optimizes resource allocation for cost and performance."""
    
    def __init__(self):
        self.pricing_data = self._initialize_pricing_data()
        self.optimization_history = deque(maxlen=1000)
        self.current_allocations = {}
        self.performance_baselines = {}
        self.cost_baselines = {}
        
    def _initialize_pricing_data(self) -> Dict[str, Dict[str, float]]:
        """Initialize pricing data for different instance types."""
        return {
            # CPU-optimized instances
            NodeType.CPU_OPTIMIZED.value: {
                "small": 0.05,    # $0.05/hour
                "medium": 0.12,   # $0.12/hour
                "large": 0.25,    # $0.25/hour
                "xlarge": 0.50,   # $0.50/hour
                "cpu_per_core": 0.02,
                "memory_per_gb": 0.005
            },
            # GPU-optimized instances
            NodeType.GPU_OPTIMIZED.value: {
                "small": 0.75,    # $0.75/hour
                "medium": 1.50,   # $1.50/hour
                "large": 3.00,    # $3.00/hour
                "xlarge": 6.00,   # $6.00/hour
                "gpu_per_unit": 0.40,
                "gpu_memory_per_gb": 0.08
            },
            # Memory-optimized instances
            NodeType.MEMORY_OPTIMIZED.value: {
                "small": 0.08,    # $0.08/hour
                "medium": 0.18,   # $0.18/hour
                "large": 0.35,    # $0.35/hour
                "xlarge": 0.70,   # $0.70/hour
                "memory_per_gb": 0.008
            },
            # Balanced instances
            NodeType.BALANCED.value: {
                "small": 0.06,    # $0.06/hour
                "medium": 0.15,   # $0.15/hour
                "large": 0.30,    # $0.30/hour
                "xlarge": 0.60,   # $0.60/hour
            },
            # Spot pricing (60-70% discount)
            "spot_discount": 0.35,  # 65% average discount
            
            # Reserved pricing (30-50% discount)
            "reserved_discount": 0.40,  # 60% of on-demand price
            
            # Network costs
            "network_per_gb": 0.09,  # $0.09 per GB
            "storage_per_gb": 0.10   # $0.10 per GB per month
        }
    
    def analyze_current_allocation(self, metrics: ScalingMetrics, 
                                 node_capacities: Dict[str, NodeCapacity]) -> CostAnalysis:
        """Analyze current resource allocation and costs."""
        current_time = datetime.now()
        
        # Calculate current costs
        total_hourly_cost = 0.0
        cost_breakdown = defaultdict(float)
        
        for node_id, capacity in node_capacities.items():
            node_cost = self._calculate_node_cost(capacity)
            total_hourly_cost += node_cost
            cost_breakdown[capacity.performance_tier] += node_cost
        
        # Calculate efficiency metrics
        efficiency_metrics = self._calculate_efficiency_metrics(metrics, node_capacities)
        
        # Calculate cost per request/workload
        cost_per_request = total_hourly_cost / max(metrics.request_rate * 3600, 1)  # Per hour
        
        cost_per_workload = {}
        total_workload = sum(metrics.workload_distribution.values())
        if total_workload > 0:
            for workload, count in metrics.workload_distribution.items():
                workload_proportion = count / total_workload
                cost_per_workload[workload] = total_hourly_cost * workload_proportion
        
        # ROI analysis
        roi_analysis = self._calculate_roi_analysis(total_hourly_cost, metrics)
        
        return CostAnalysis(
            timestamp=current_time,
            current_hourly_cost=total_hourly_cost,
            current_monthly_projection=total_hourly_cost * 24 * 30,
            optimized_hourly_cost=0.0,  # To be calculated
            optimized_monthly_projection=0.0,  # To be calculated
            potential_savings_hourly=0.0,  # To be calculated
            potential_savings_monthly=0.0,  # To be calculated
            cost_breakdown=dict(cost_breakdown),
            cost_trends={},  # Historical trends would go here
            efficiency_metrics=efficiency_metrics,
            budget_utilization=0.8,  # Assume 80% budget utilization
            cost_per_request=cost_per_request,
            cost_per_workload=cost_per_workload,
            roi_analysis=roi_analysis
        )
    
    def _calculate_node_cost(self, capacity: NodeCapacity) -> float:
        """Calculate hourly cost for a node based on its capacity."""
        node_type = capacity.performance_tier
        
        # Base cost based on performance tier
        base_costs = {
            "premium": 2.0,
            "high": 1.0,
            "standard": 0.5,
            "low": 0.25
        }
        
        base_cost = base_costs.get(node_type, 0.5)
        
        # Additional costs based on resources
        cpu_cost = capacity.total_cpu_cores * 0.02
        memory_cost = capacity.total_memory_gb * 0.005
        gpu_cost = capacity.total_gpu_memory_gb * 0.05
        storage_cost = capacity.total_disk_gb * 0.0001  # Monthly cost per hour
        
        total_cost = base_cost + cpu_cost + memory_cost + gpu_cost + storage_cost
        
        return total_cost
    
    def _calculate_efficiency_metrics(self, metrics: ScalingMetrics, 
                                    node_capacities: Dict[str, NodeCapacity]) -> Dict[str, float]:
        """Calculate resource efficiency metrics."""
        efficiency_metrics = {}
        
        # Overall resource utilization efficiency
        avg_cpu = metrics.cpu_utilization
        avg_memory = metrics.memory_utilization
        avg_gpu = metrics.gpu_utilization
        
        overall_utilization = (avg_cpu + avg_memory + avg_gpu) / 3
        efficiency_metrics['resource_utilization_efficiency'] = overall_utilization
        
        # Cost efficiency (throughput per dollar)
        total_cost = sum(self._calculate_node_cost(cap) for cap in node_capacities.values())
        if total_cost > 0:
            efficiency_metrics['throughput_per_dollar'] = metrics.throughput / total_cost
            efficiency_metrics['requests_per_dollar'] = metrics.request_rate / total_cost
        
        # Performance efficiency
        if metrics.response_time > 0:
            efficiency_metrics['performance_efficiency'] = 1.0 / metrics.response_time
        
        # Node efficiency
        if node_capacities:
            healthy_ratio = metrics.healthy_nodes / len(node_capacities)
            efficiency_metrics['node_health_efficiency'] = healthy_ratio
        
        return efficiency_metrics
    
    def _calculate_roi_analysis(self, hourly_cost: float, metrics: ScalingMetrics) -> Dict[str, float]:
        """Calculate return on investment analysis."""
        roi_analysis = {}
        
        # Assume revenue per request (would be provided by business metrics)
        revenue_per_request = 0.001  # $0.001 per request
        
        hourly_revenue = metrics.request_rate * 3600 * revenue_per_request
        hourly_profit = hourly_revenue - hourly_cost
        
        roi_analysis['hourly_revenue'] = hourly_revenue
        roi_analysis['hourly_profit'] = hourly_profit
        roi_analysis['profit_margin'] = hourly_profit / max(hourly_revenue, 0.001) * 100
        roi_analysis['roi_percentage'] = (hourly_profit / max(hourly_cost, 0.001)) * 100
        
        return roi_analysis
    
    def generate_optimization_recommendations(self, 
                                            current_metrics: ScalingMetrics,
                                            node_capacities: Dict[str, NodeCapacity],
                                            strategy: OptimizationStrategy = OptimizationStrategy.BALANCED_OPTIMIZATION) -> List[OptimizationRecommendation]:
        """Generate resource optimization recommendations."""
        recommendations = []
        
        # Analyze current state
        cost_analysis = self.analyze_current_allocation(current_metrics, node_capacities)
        
        # Generate recommendations based on strategy
        if strategy == OptimizationStrategy.COST_MINIMIZATION:
            recommendations.extend(self._generate_cost_minimization_recommendations(
                current_metrics, node_capacities, cost_analysis))
        
        elif strategy == OptimizationStrategy.PERFORMANCE_MAXIMIZATION:
            recommendations.extend(self._generate_performance_maximization_recommendations(
                current_metrics, node_capacities, cost_analysis))
        
        elif strategy == OptimizationStrategy.BALANCED_OPTIMIZATION:
            recommendations.extend(self._generate_balanced_optimization_recommendations(
                current_metrics, node_capacities, cost_analysis))
        
        elif strategy == OptimizationStrategy.EFFICIENCY_OPTIMIZATION:
            recommendations.extend(self._generate_efficiency_optimization_recommendations(
                current_metrics, node_capacities, cost_analysis))
        
        # Sort recommendations by expected savings and confidence
        recommendations.sort(key=lambda r: r.expected_cost_savings * r.confidence, reverse=True)
        
        return recommendations
    
    def _generate_cost_minimization_recommendations(self, 
                                                  metrics: ScalingMetrics,
                                                  node_capacities: Dict[str, NodeCapacity],
                                                  cost_analysis: CostAnalysis) -> List[OptimizationRecommendation]:
        """Generate recommendations focused on cost minimization."""
        recommendations = []
        
        # Recommendation 1: Right-size overprovisioned nodes
        if metrics.cpu_utilization < 0.3 or metrics.memory_utilization < 0.3:
            current_allocations = [self._capacity_to_allocation(node_id, cap) 
                                 for node_id, cap in node_capacities.items()]
            
            # Recommend smaller instances
            recommended_allocations = []
            for allocation in current_allocations:
                new_allocation = self._downsize_allocation(allocation)
                recommended_allocations.append(new_allocation)
            
            cost_savings = cost_analysis.current_hourly_cost * 0.25  # Assume 25% savings
            
            recommendations.append(OptimizationRecommendation(
                recommendation_id=str(uuid.uuid4()),
                timestamp=datetime.now(),
                strategy=OptimizationStrategy.COST_MINIMIZATION,
                current_allocation=current_allocations,
                recommended_allocation=recommended_allocations,
                expected_cost_savings=cost_savings,
                expected_performance_change=-0.05,  # Slight performance decrease
                confidence=0.8,
                implementation_complexity="medium",
                risk_level="low",
                estimated_migration_time=30,
                rollback_plan=["Scale back up if performance degrades"],
                prerequisites=["Ensure monitoring is in place"],
                success_metrics=["Cost reduction achieved", "Performance maintained within SLA"],
                business_impact="Reduced operational costs with minimal performance impact"
            ))
        
        # Recommendation 2: Use spot instances for batch workloads
        batch_workload_proportion = metrics.workload_distribution.get(WorkloadType.BATCH_PROCESSING, 0)
        total_workload = sum(metrics.workload_distribution.values())
        
        if batch_workload_proportion > 0 and total_workload > 0:
            batch_ratio = batch_workload_proportion / total_workload
            
            if batch_ratio > 0.3:  # Significant batch processing
                spot_savings = cost_analysis.current_hourly_cost * batch_ratio * 0.65  # 65% savings on spot
                
                recommendations.append(OptimizationRecommendation(
                    recommendation_id=str(uuid.uuid4()),
                    timestamp=datetime.now(),
                    strategy=OptimizationStrategy.COST_MINIMIZATION,
                    current_allocation=[],  # Would populate with current
                    recommended_allocation=[],  # Would populate with spot instances
                    expected_cost_savings=spot_savings,
                    expected_performance_change=0.0,  # No performance change for batch
                    confidence=0.9,
                    implementation_complexity="low",
                    risk_level="medium",  # Spot instances can be interrupted
                    estimated_migration_time=15,
                    rollback_plan=["Fall back to on-demand instances"],
                    prerequisites=["Implement spot instance handling"],
                    success_metrics=["Cost reduction achieved", "Batch processing continues normally"],
                    business_impact=f"Reduce batch processing costs by {spot_savings:.2f}/hour"
                ))
        
        return recommendations
    
    def _generate_performance_maximization_recommendations(self, 
                                                         metrics: ScalingMetrics,
                                                         node_capacities: Dict[str, NodeCapacity],
                                                         cost_analysis: CostAnalysis) -> List[OptimizationRecommendation]:
        """Generate recommendations focused on performance maximization."""
        recommendations = []
        
        # Recommendation 1: Upgrade to higher performance instances
        if metrics.response_time > 2.0 or metrics.cpu_utilization > 0.8:
            performance_improvement = 0.3  # 30% improvement expected
            cost_increase = cost_analysis.current_hourly_cost * 0.5  # 50% cost increase
            
            recommendations.append(OptimizationRecommendation(
                recommendation_id=str(uuid.uuid4()),
                timestamp=datetime.now(),
                strategy=OptimizationStrategy.PERFORMANCE_MAXIMIZATION,
                current_allocation=[],
                recommended_allocation=[],
                expected_cost_savings=-cost_increase,  # Negative = cost increase
                expected_performance_change=performance_improvement,
                confidence=0.85,
                implementation_complexity="medium",
                risk_level="low",
                estimated_migration_time=45,
                rollback_plan=["Scale back to original instance types"],
                prerequisites=["Validate performance requirements"],
                success_metrics=["Response time improved by 30%", "CPU utilization below 70%"],
                business_impact="Improved user experience and system responsiveness"
            ))
        
        # Recommendation 2: Add GPU acceleration for ML workloads
        ml_workloads = (metrics.workload_distribution.get(WorkloadType.ML_INFERENCE, 0) +
                       metrics.workload_distribution.get(WorkloadType.VIRAL_PREDICTION, 0) +
                       metrics.workload_distribution.get(WorkloadType.PATTERN_RECOGNITION, 0))
        
        if ml_workloads > 20:  # Significant ML workload
            gpu_cost_increase = len(node_capacities) * 0.5  # $0.50/hour per GPU
            performance_improvement = 0.5  # 50% improvement for ML tasks
            
            recommendations.append(OptimizationRecommendation(
                recommendation_id=str(uuid.uuid4()),
                timestamp=datetime.now(),
                strategy=OptimizationStrategy.PERFORMANCE_MAXIMIZATION,
                current_allocation=[],
                recommended_allocation=[],
                expected_cost_savings=-gpu_cost_increase,
                expected_performance_change=performance_improvement,
                confidence=0.75,
                implementation_complexity="high",
                risk_level="medium",
                estimated_migration_time=90,
                rollback_plan=["Remove GPU instances if not beneficial"],
                prerequisites=["Ensure ML workloads can utilize GPU"],
                success_metrics=["ML inference time reduced by 50%"],
                business_impact="Significantly faster AI processing capabilities"
            ))
        
        return recommendations
    
    def _generate_balanced_optimization_recommendations(self, 
                                                      metrics: ScalingMetrics,
                                                      node_capacities: Dict[str, NodeCapacity],
                                                      cost_analysis: CostAnalysis) -> List[OptimizationRecommendation]:
        """Generate balanced optimization recommendations."""
        recommendations = []
        
        # Recommendation 1: Optimize instance mix for workload characteristics
        workload_analysis = self._analyze_workload_characteristics(metrics)
        
        if workload_analysis['needs_optimization']:
            cost_savings = cost_analysis.current_hourly_cost * 0.15  # 15% savings
            performance_improvement = 0.1  # 10% improvement
            
            recommendations.append(OptimizationRecommendation(
                recommendation_id=str(uuid.uuid4()),
                timestamp=datetime.now(),
                strategy=OptimizationStrategy.BALANCED_OPTIMIZATION,
                current_allocation=[],
                recommended_allocation=[],
                expected_cost_savings=cost_savings,
                expected_performance_change=performance_improvement,
                confidence=0.7,
                implementation_complexity="medium",
                risk_level="low",
                estimated_migration_time=60,
                rollback_plan=["Revert to previous instance configuration"],
                prerequisites=["Analyze workload patterns"],
                success_metrics=["Cost reduced by 15%", "Performance improved by 10%"],
                business_impact="Optimal balance of cost and performance"
            ))
        
        # Recommendation 2: Implement auto-scaling with reserved instances base
        if len(node_capacities) > 2:
            base_capacity_cost = cost_analysis.current_hourly_cost * 0.7 * 0.6  # 70% base at 60% cost
            variable_capacity_savings = cost_analysis.current_hourly_cost * 0.3 * 0.2  # 20% savings on variable
            total_savings = (cost_analysis.current_hourly_cost * 0.7 * 0.4) + variable_capacity_savings
            
            recommendations.append(OptimizationRecommendation(
                recommendation_id=str(uuid.uuid4()),
                timestamp=datetime.now(),
                strategy=OptimizationStrategy.BALANCED_OPTIMIZATION,
                current_allocation=[],
                recommended_allocation=[],
                expected_cost_savings=total_savings,
                expected_performance_change=0.05,  # Slight improvement from better scaling
                confidence=0.8,
                implementation_complexity="high",
                risk_level="low",
                estimated_migration_time=120,
                rollback_plan=["Return to all on-demand instances"],
                prerequisites=["Implement sophisticated auto-scaling", "Purchase reserved instances"],
                success_metrics=["40% cost reduction on base capacity", "Improved scaling responsiveness"],
                business_impact="Significant cost savings with improved scalability"
            ))
        
        return recommendations
    
    def _generate_efficiency_optimization_recommendations(self, 
                                                        metrics: ScalingMetrics,
                                                        node_capacities: Dict[str, NodeCapacity],
                                                        cost_analysis: CostAnalysis) -> List[OptimizationRecommendation]:
        """Generate efficiency-focused optimization recommendations."""
        recommendations = []
        
        # Recommendation 1: Consolidate underutilized nodes
        avg_utilization = (metrics.cpu_utilization + metrics.memory_utilization + metrics.gpu_utilization) / 3
        
        if avg_utilization < 0.4 and len(node_capacities) > 3:
            consolidation_savings = cost_analysis.current_hourly_cost * 0.3  # 30% savings
            
            recommendations.append(OptimizationRecommendation(
                recommendation_id=str(uuid.uuid4()),
                timestamp=datetime.now(),
                strategy=OptimizationStrategy.EFFICIENCY_OPTIMIZATION,
                current_allocation=[],
                recommended_allocation=[],
                expected_cost_savings=consolidation_savings,
                expected_performance_change=0.0,  # No performance change
                confidence=0.85,
                implementation_complexity="medium",
                risk_level="low",
                estimated_migration_time=45,
                rollback_plan=["Scale back out if needed"],
                prerequisites=["Ensure workload can be consolidated"],
                success_metrics=["30% cost reduction", "Maintained performance"],
                business_impact="Improved resource efficiency and cost reduction"
            ))
        
        # Recommendation 2: Optimize for specific workload patterns
        efficiency_score = cost_analysis.efficiency_metrics.get('resource_utilization_efficiency', 0.5)
        
        if efficiency_score < 0.6:
            efficiency_improvement_savings = cost_analysis.current_hourly_cost * 0.2
            
            recommendations.append(OptimizationRecommendation(
                recommendation_id=str(uuid.uuid4()),
                timestamp=datetime.now(),
                strategy=OptimizationStrategy.EFFICIENCY_OPTIMIZATION,
                current_allocation=[],
                recommended_allocation=[],
                expected_cost_savings=efficiency_improvement_savings,
                expected_performance_change=0.15,  # 15% improvement
                confidence=0.7,
                implementation_complexity="medium",
                risk_level="low",
                estimated_migration_time=30,
                rollback_plan=["Revert optimization changes"],
                prerequisites=["Analyze workload efficiency patterns"],
                success_metrics=["Efficiency score above 80%", "20% cost reduction"],
                business_impact="Improved overall system efficiency"
            ))
        
        return recommendations
    
    def _capacity_to_allocation(self, node_id: str, capacity: NodeCapacity) -> ResourceAllocation:
        """Convert NodeCapacity to ResourceAllocation."""
        return ResourceAllocation(
            node_id=node_id,
            node_type=NodeType.BALANCED,  # Default
            cpu_cores=capacity.total_cpu_cores,
            memory_gb=capacity.total_memory_gb,
            gpu_count=1 if capacity.total_gpu_memory_gb > 0 else 0,
            gpu_memory_gb=capacity.total_gpu_memory_gb,
            storage_gb=capacity.total_disk_gb,
            network_bandwidth_mbps=capacity.network_bandwidth_mbps,
            cost_per_hour=self._calculate_node_cost(capacity),
            utilization_target={
                ResourceType.CPU: 0.7,
                ResourceType.MEMORY: 0.8,
                ResourceType.GPU: 0.8
            },
            actual_utilization={
                ResourceType.CPU: 1.0 - capacity.available_cpu,
                ResourceType.MEMORY: 1.0 - capacity.available_memory,
                ResourceType.GPU: 1.0 - capacity.available_gpu
            },
            efficiency_score=capacity.reliability_score,
            workload_suitability={wt: 0.5 for wt in WorkloadType}  # Default
        )
    
    def _downsize_allocation(self, allocation: ResourceAllocation) -> ResourceAllocation:
        """Create a downsized version of an allocation."""
        new_allocation = ResourceAllocation(
            node_id=allocation.node_id + "_downsized",
            node_type=allocation.node_type,
            cpu_cores=max(1, allocation.cpu_cores // 2),
            memory_gb=max(2.0, allocation.memory_gb * 0.75),
            gpu_count=allocation.gpu_count,
            gpu_memory_gb=allocation.gpu_memory_gb,
            storage_gb=allocation.storage_gb,
            network_bandwidth_mbps=allocation.network_bandwidth_mbps,
            cost_per_hour=allocation.cost_per_hour * 0.6,  # 40% cost reduction
            utilization_target=allocation.utilization_target,
            actual_utilization=allocation.actual_utilization,
            efficiency_score=allocation.efficiency_score,
            workload_suitability=allocation.workload_suitability
        )
        return new_allocation
    
    def _analyze_workload_characteristics(self, metrics: ScalingMetrics) -> Dict[str, Any]:
        """Analyze workload characteristics for optimization."""
        analysis = {
            'needs_optimization': False,
            'dominant_workload': None,
            'optimization_potential': 0.0
        }
        
        if not metrics.workload_distribution:
            return analysis
        
        total_workload = sum(metrics.workload_distribution.values())
        if total_workload == 0:
            return analysis
        
        # Find dominant workload
        dominant_workload = max(metrics.workload_distribution.items(), key=lambda x: x[1])
        dominant_ratio = dominant_workload[1] / total_workload
        
        analysis['dominant_workload'] = dominant_workload[0]
        
        # Check if optimization is needed
        if dominant_ratio > 0.6:  # One workload dominates
            analysis['needs_optimization'] = True
            analysis['optimization_potential'] = 0.2  # 20% potential improvement
        elif len(metrics.workload_distribution) > 5:  # Many different workloads
            analysis['needs_optimization'] = True
            analysis['optimization_potential'] = 0.15  # 15% potential improvement
        
        return analysis
    
    def estimate_scaling_cost(self, current_nodes: int, target_nodes: int, 
                            node_type: NodeType) -> float:
        """Estimate cost impact of scaling action."""
        node_delta = target_nodes - current_nodes
        
        # Get base cost for node type
        pricing = self.pricing_data.get(node_type.value, self.pricing_data[NodeType.BALANCED.value])
        cost_per_node = pricing.get("medium", 0.25)  # Default to medium instance
        
        return node_delta * cost_per_node
    
    def optimize_node_selection(self, workload_requirements: Dict[WorkloadType, float],
                              budget_constraint: float) -> List[ResourceAllocation]:
        """Optimize node selection based on workload requirements and budget."""
        optimized_allocations = []
        
        # Analyze workload requirements
        total_cpu_needed = sum(req * self._get_workload_cpu_factor(wt) 
                              for wt, req in workload_requirements.items())
        total_memory_needed = sum(req * self._get_workload_memory_factor(wt) 
                                 for wt, req in workload_requirements.items())
        total_gpu_needed = sum(req * self._get_workload_gpu_factor(wt) 
                              for wt, req in workload_requirements.items())
        
        # Select optimal node configuration within budget
        remaining_budget = budget_constraint
        node_count = 0
        
        # Prioritize workloads by intensity
        sorted_workloads = sorted(workload_requirements.items(), 
                                key=lambda x: x[1], reverse=True)
        
        for workload_type, requirement in sorted_workloads:
            if remaining_budget <= 0:
                break
            
            # Determine optimal node type for this workload
            optimal_node_type = self._get_optimal_node_type(workload_type)
            
            # Calculate node specifications
            node_specs = self._calculate_node_specs(workload_type, requirement)
            
            # Calculate cost
            node_cost = self._calculate_cost_from_specs(node_specs, optimal_node_type)
            
            if node_cost <= remaining_budget:
                allocation = ResourceAllocation(
                    node_id=f"optimized_{workload_type.value}_{node_count}",
                    node_type=optimal_node_type,
                    cpu_cores=node_specs['cpu_cores'],
                    memory_gb=node_specs['memory_gb'],
                    gpu_count=node_specs['gpu_count'],
                    gpu_memory_gb=node_specs['gpu_memory_gb'],
                    storage_gb=node_specs['storage_gb'],
                    network_bandwidth_mbps=node_specs['network_bandwidth'],
                    cost_per_hour=node_cost,
                    utilization_target={
                        ResourceType.CPU: 0.75,
                        ResourceType.MEMORY: 0.8,
                        ResourceType.GPU: 0.85
                    },
                    actual_utilization={
                        ResourceType.CPU: 0.0,  # New node
                        ResourceType.MEMORY: 0.0,
                        ResourceType.GPU: 0.0
                    },
                    efficiency_score=0.8,  # Predicted efficiency
                    workload_suitability={workload_type: 1.0}  # Optimized for this workload
                )
                
                optimized_allocations.append(allocation)
                remaining_budget -= node_cost
                node_count += 1
        
        return optimized_allocations
    
    def _get_workload_cpu_factor(self, workload_type: WorkloadType) -> float:
        """Get CPU intensity factor for workload type."""
        factors = {
            WorkloadType.VIRAL_PREDICTION: 0.3,
            WorkloadType.CONTENT_MODERATION: 0.7,
            WorkloadType.PATTERN_RECOGNITION: 0.6,
            WorkloadType.VIDEO_PROCESSING: 0.8,
            WorkloadType.ML_INFERENCE: 0.4,
            WorkloadType.BATCH_PROCESSING: 0.9,
            WorkloadType.ADAPTIVE_LEARNING: 0.6,
            WorkloadType.REAL_TIME_ANALYSIS: 0.8
        }
        return factors.get(workload_type, 0.5)
    
    def _get_workload_memory_factor(self, workload_type: WorkloadType) -> float:
        """Get memory intensity factor for workload type."""
        factors = {
            WorkloadType.VIRAL_PREDICTION: 0.4,
            WorkloadType.CONTENT_MODERATION: 0.5,
            WorkloadType.PATTERN_RECOGNITION: 0.6,
            WorkloadType.VIDEO_PROCESSING: 0.9,
            WorkloadType.ML_INFERENCE: 0.5,
            WorkloadType.BATCH_PROCESSING: 0.8,
            WorkloadType.ADAPTIVE_LEARNING: 0.7,
            WorkloadType.REAL_TIME_ANALYSIS: 0.6
        }
        return factors.get(workload_type, 0.5)
    
    def _get_workload_gpu_factor(self, workload_type: WorkloadType) -> float:
        """Get GPU intensity factor for workload type."""
        factors = {
            WorkloadType.VIRAL_PREDICTION: 0.8,
            WorkloadType.CONTENT_MODERATION: 0.6,
            WorkloadType.PATTERN_RECOGNITION: 0.7,
            WorkloadType.VIDEO_PROCESSING: 0.9,
            WorkloadType.ML_INFERENCE: 0.9,
            WorkloadType.BATCH_PROCESSING: 0.7,
            WorkloadType.ADAPTIVE_LEARNING: 0.8,
            WorkloadType.REAL_TIME_ANALYSIS: 0.9
        }
        return factors.get(workload_type, 0.5)
    
    def _get_optimal_node_type(self, workload_type: WorkloadType) -> NodeType:
        """Get optimal node type for workload."""
        optimal_types = {
            WorkloadType.VIRAL_PREDICTION: NodeType.GPU_OPTIMIZED,
            WorkloadType.CONTENT_MODERATION: NodeType.CPU_OPTIMIZED,
            WorkloadType.PATTERN_RECOGNITION: NodeType.BALANCED,
            WorkloadType.VIDEO_PROCESSING: NodeType.MEMORY_OPTIMIZED,
            WorkloadType.ML_INFERENCE: NodeType.GPU_OPTIMIZED,
            WorkloadType.BATCH_PROCESSING: NodeType.CPU_OPTIMIZED,
            WorkloadType.ADAPTIVE_LEARNING: NodeType.GPU_OPTIMIZED,
            WorkloadType.REAL_TIME_ANALYSIS: NodeType.HIGH_PERFORMANCE
        }
        return optimal_types.get(workload_type, NodeType.BALANCED)
    
    def _calculate_node_specs(self, workload_type: WorkloadType, requirement: float) -> Dict[str, Any]:
        """Calculate node specifications based on workload requirements."""
        base_specs = {
            'cpu_cores': 4,
            'memory_gb': 16.0,
            'gpu_count': 0,
            'gpu_memory_gb': 0.0,
            'storage_gb': 100.0,
            'network_bandwidth': 1000.0
        }
        
        # Scale based on requirement intensity
        scale_factor = max(0.5, min(2.0, requirement))  # Clamp between 0.5x and 2x
        
        if workload_type in [WorkloadType.VIRAL_PREDICTION, WorkloadType.ML_INFERENCE, WorkloadType.ADAPTIVE_LEARNING]:
            # GPU-intensive workloads
            base_specs['gpu_count'] = max(1, int(scale_factor))
            base_specs['gpu_memory_gb'] = 8.0 * scale_factor
        
        if workload_type in [WorkloadType.VIDEO_PROCESSING, WorkloadType.ADAPTIVE_LEARNING]:
            # Memory-intensive workloads
            base_specs['memory_gb'] = 32.0 * scale_factor
        
        if workload_type in [WorkloadType.BATCH_PROCESSING, WorkloadType.CONTENT_MODERATION]:
            # CPU-intensive workloads
            base_specs['cpu_cores'] = max(2, int(8 * scale_factor))
        
        return base_specs
    
    def _calculate_cost_from_specs(self, specs: Dict[str, Any], node_type: NodeType) -> float:
        """Calculate cost from node specifications."""
        pricing = self.pricing_data.get(node_type.value, self.pricing_data[NodeType.BALANCED.value])
        
        cost = 0.0
        
        # Base instance cost
        if specs['cpu_cores'] <= 2:
            cost += pricing.get("small", 0.1)
        elif specs['cpu_cores'] <= 4:
            cost += pricing.get("medium", 0.25)
        elif specs['cpu_cores'] <= 8:
            cost += pricing.get("large", 0.5)
        else:
            cost += pricing.get("xlarge", 1.0)
        
        # Additional resource costs
        if 'cpu_per_core' in pricing:
            cost += specs['cpu_cores'] * pricing['cpu_per_core']
        
        if 'memory_per_gb' in pricing:
            cost += specs['memory_gb'] * pricing['memory_per_gb']
        
        if specs['gpu_count'] > 0 and 'gpu_per_unit' in pricing:
            cost += specs['gpu_count'] * pricing['gpu_per_unit']
        
        if specs['gpu_memory_gb'] > 0 and 'gpu_memory_per_gb' in pricing:
            cost += specs['gpu_memory_gb'] * pricing['gpu_memory_per_gb']
        
        return cost
    
    def get_optimization_insights(self) -> Dict[str, Any]:
        """Get insights about resource optimization opportunities."""
        if not self.optimization_history:
            return {'status': 'no_optimization_history'}
        
        recent_optimizations = list(self.optimization_history)[-10:]
        
        total_savings = sum(opt.get('actual_savings', 0) for opt in recent_optimizations)
        avg_confidence = statistics.mean([opt.get('confidence', 0.5) for opt in recent_optimizations])
        
        successful_optimizations = sum(1 for opt in recent_optimizations if opt.get('success', False))
        success_rate = successful_optimizations / len(recent_optimizations)
        
        return {
            'total_optimizations': len(self.optimization_history),
            'recent_total_savings': total_savings,
            'average_confidence': avg_confidence,
            'success_rate': success_rate,
            'optimization_categories': self._analyze_optimization_categories(recent_optimizations),
            'recommendations': "Continue focusing on cost optimization with balanced performance"
        }
    
    def _analyze_optimization_categories(self, optimizations: List[Dict[str, Any]]) -> Dict[str, int]:
        """Analyze categories of optimizations performed."""
        categories = defaultdict(int)
        
        for opt in optimizations:
            strategy = opt.get('strategy', 'unknown')
            categories[strategy] += 1
        
        return dict(categories)


class CostOptimizedScaler:
    """Cost-optimized auto-scaler with resource optimization."""
    
    def __init__(self, resource_optimizer: ResourceOptimizer):
        self.resource_optimizer = resource_optimizer
        self.cost_targets = {}
        self.performance_thresholds = {}
        self.optimization_schedule = {}
        
    def set_cost_target(self, hourly_budget: float, monthly_budget: float):
        """Set cost targets for optimization."""
        self.cost_targets = {
            'hourly_budget': hourly_budget,
            'monthly_budget': monthly_budget,
            'cost_alert_threshold': hourly_budget * 0.9,  # Alert at 90%
            'cost_limit_threshold': hourly_budget * 1.1   # Hard limit at 110%
        }
    
    def set_performance_thresholds(self, response_time_sla: float, 
                                 availability_sla: float, throughput_target: float):
        """Set performance thresholds that must be maintained."""
        self.performance_thresholds = {
            'max_response_time': response_time_sla,
            'min_availability': availability_sla,
            'min_throughput': throughput_target,
            'max_error_rate': 0.01  # 1%
        }
    
    def evaluate_cost_optimized_scaling(self, current_metrics: ScalingMetrics,
                                      node_capacities: Dict[str, NodeCapacity]) -> Optional[ScalingAction]:
        """Evaluate scaling with cost optimization priorities."""
        # Analyze current costs
        cost_analysis = self.resource_optimizer.analyze_current_allocation(current_metrics, node_capacities)
        
        # Check if we're over budget
        if self.cost_targets and cost_analysis.current_hourly_cost > self.cost_targets['cost_limit_threshold']:
            return self._generate_emergency_cost_reduction(current_metrics, node_capacities, cost_analysis)
        
        # Check if performance is degraded
        performance_issues = self._check_performance_issues(current_metrics)
        
        if performance_issues:
            # Only scale up if we have budget headroom
            if (not self.cost_targets or 
                cost_analysis.current_hourly_cost < self.cost_targets['cost_alert_threshold']):
                return self._generate_performance_recovery_scaling(current_metrics, node_capacities)
            else:
                # Try optimization instead of scaling
                return self._generate_optimization_scaling(current_metrics, node_capacities)
        
        # Look for cost optimization opportunities
        if (current_metrics.cpu_utilization < 0.3 and 
            current_metrics.memory_utilization < 0.3 and
            len(node_capacities) > 2):
            return self._generate_cost_optimization_scaling(current_metrics, node_capacities, cost_analysis)
        
        return None
    
    def _check_performance_issues(self, metrics: ScalingMetrics) -> List[str]:
        """Check for performance issues that require attention."""
        issues = []
        
        if self.performance_thresholds:
            if metrics.response_time > self.performance_thresholds['max_response_time']:
                issues.append('high_response_time')
            
            if metrics.error_rate > self.performance_thresholds['max_error_rate']:
                issues.append('high_error_rate')
            
            if metrics.throughput < self.performance_thresholds['min_throughput']:
                issues.append('low_throughput')
        
        # General performance issues
        if metrics.cpu_utilization > 0.9:
            issues.append('cpu_saturation')
        
        if metrics.memory_utilization > 0.9:
            issues.append('memory_saturation')
        
        if metrics.gpu_utilization > 0.95:
            issues.append('gpu_saturation')
        
        return issues
    
    def _generate_emergency_cost_reduction(self, metrics: ScalingMetrics,
                                         node_capacities: Dict[str, NodeCapacity],
                                         cost_analysis: CostAnalysis) -> ScalingAction:
        """Generate emergency cost reduction scaling action."""
        # Calculate how much we need to reduce costs
        cost_reduction_needed = (cost_analysis.current_hourly_cost - 
                               self.cost_targets['hourly_budget'])
        
        # Estimate nodes to remove (assuming average cost per node)
        avg_cost_per_node = cost_analysis.current_hourly_cost / len(node_capacities)
        nodes_to_remove = max(1, int(cost_reduction_needed / avg_cost_per_node))
        
        return ScalingAction(
            action_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            direction=ScalingDirection.SCALE_DOWN,
            trigger=ScalingTrigger.COST_OPTIMIZATION,
            node_type=NodeType.COST_EFFECTIVE,
            target_count=len(node_capacities) - nodes_to_remove,
            current_count=len(node_capacities),
            scaling_delta=nodes_to_remove,
            priority=10,  # Emergency priority
            estimated_duration=120,
            cost_impact=-cost_reduction_needed,
            performance_impact=-0.1,  # Some performance impact expected
            risk_level="medium",
            approval_required=True,  # Emergency action needs approval
            rollback_plan=[f"Scale back up if performance degrades beyond SLA"],
            success_criteria=[f"Hourly cost below ${self.cost_targets['hourly_budget']:.2f}"],
            timeout_seconds=300
        )
    
    def _generate_performance_recovery_scaling(self, metrics: ScalingMetrics,
                                             node_capacities: Dict[str, NodeCapacity]) -> ScalingAction:
        """Generate scaling action to recover performance."""
        # Determine scaling needed based on bottleneck
        scale_up_factor = 1
        
        if metrics.cpu_utilization > 0.9:
            scale_up_factor = max(scale_up_factor, 2)
        
        if metrics.memory_utilization > 0.9:
            scale_up_factor = max(scale_up_factor, 2)
        
        if metrics.gpu_utilization > 0.95:
            scale_up_factor = max(scale_up_factor, 2)
        
        nodes_to_add = min(scale_up_factor, 3)  # Cap at 3 nodes
        
        return ScalingAction(
            action_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            direction=ScalingDirection.SCALE_UP,
            trigger=ScalingTrigger.PERFORMANCE_THRESHOLD,
            node_type=self._select_performance_optimized_node_type(metrics),
            target_count=len(node_capacities) + nodes_to_add,
            current_count=len(node_capacities),
            scaling_delta=nodes_to_add,
            priority=8,
            estimated_duration=300,
            cost_impact=self.resource_optimizer.estimate_scaling_cost(
                len(node_capacities), len(node_capacities) + nodes_to_add, NodeType.BALANCED),
            performance_impact=0.3,
            risk_level="low",
            approval_required=False,
            rollback_plan=["Remove added nodes if performance doesn't improve"],
            success_criteria=["Performance metrics within SLA"],
            timeout_seconds=600
        )
    
    def _generate_optimization_scaling(self, metrics: ScalingMetrics,
                                     node_capacities: Dict[str, NodeCapacity]) -> ScalingAction:
        """Generate optimization-based scaling action."""
        return ScalingAction(
            action_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            direction=ScalingDirection.MAINTAIN,
            trigger=ScalingTrigger.COST_OPTIMIZATION,
            node_type=NodeType.BALANCED,
            target_count=len(node_capacities),
            current_count=len(node_capacities),
            scaling_delta=0,
            priority=5,
            estimated_duration=60,
            cost_impact=0.0,
            performance_impact=0.0,
            risk_level="low",
            approval_required=False,
            rollback_plan=["No action needed"],
            success_criteria=["Optimization analysis completed"],
            timeout_seconds=300,
            metadata={'action': 'analyze_optimization_opportunities'}
        )
    
    def _generate_cost_optimization_scaling(self, metrics: ScalingMetrics,
                                          node_capacities: Dict[str, NodeCapacity],
                                          cost_analysis: CostAnalysis) -> ScalingAction:
        """Generate cost optimization scaling action."""
        # Conservative scale-down due to low utilization
        nodes_to_remove = max(1, len(node_capacities) // 4)  # Remove 25%
        
        return ScalingAction(
            action_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            direction=ScalingDirection.SCALE_DOWN,
            trigger=ScalingTrigger.COST_OPTIMIZATION,
            node_type=NodeType.COST_EFFECTIVE,
            target_count=len(node_capacities) - nodes_to_remove,
            current_count=len(node_capacities),
            scaling_delta=nodes_to_remove,
            priority=4,
            estimated_duration=180,
            cost_impact=-cost_analysis.current_hourly_cost * 0.25,  # 25% cost reduction
            performance_impact=-0.05,  # Minimal performance impact
            risk_level="low",
            approval_required=False,
            rollback_plan=["Scale back up if utilization increases"],
            success_criteria=["Cost reduced while maintaining performance"],
            timeout_seconds=300
        )
    
    def _select_performance_optimized_node_type(self, metrics: ScalingMetrics) -> NodeType:
        """Select node type optimized for current performance bottleneck."""
        if metrics.gpu_utilization > 0.9:
            return NodeType.GPU_OPTIMIZED
        elif metrics.memory_utilization > 0.9:
            return NodeType.MEMORY_OPTIMIZED
        elif metrics.cpu_utilization > 0.9:
            return NodeType.CPU_OPTIMIZED
        else:
            return NodeType.HIGH_PERFORMANCE


# Example usage
if __name__ == "__main__":
    import random
    
    # Create resource optimizer
    optimizer = ResourceOptimizer()
    
    # Create sample metrics
    metrics = ScalingMetrics(
        timestamp=datetime.now(),
        cpu_utilization=0.6,
        memory_utilization=0.5,
        gpu_utilization=0.7,
        network_utilization=0.3,
        disk_utilization=0.4,
        request_rate=50.0,
        response_time=1.5,
        queue_depth=5,
        error_rate=0.02,
        throughput=45.0,
        active_connections=100,
        pending_requests=3,
        cost_per_hour=25.0,
        efficiency_score=0.8,
        workload_distribution={
            WorkloadType.VIRAL_PREDICTION: 30,
            WorkloadType.CONTENT_MODERATION: 20,
            WorkloadType.ML_INFERENCE: 15
        },
        node_count=5,
        healthy_nodes=5,
        degraded_nodes=0,
        failed_nodes=0
    )
    
    # Create sample node capacities
    node_capacities = {}
    for i in range(5):
        node_capacities[f"node-{i}"] = NodeCapacity(
            node_id=f"node-{i}",
            total_cpu_cores=8,
            total_memory_gb=32.0,
            total_gpu_memory_gb=16.0,
            total_disk_gb=500.0,
            network_bandwidth_mbps=5000.0,
            available_cpu=random.uniform(0.3, 0.8),
            available_memory=random.uniform(0.2, 0.7),
            available_gpu=random.uniform(0.1, 0.6),
            available_disk=0.8,
            available_network=0.9,
            performance_tier="standard"
        )
    
    # Analyze current allocation
    cost_analysis = optimizer.analyze_current_allocation(metrics, node_capacities)
    print("Cost Analysis:")
    print(json.dumps(asdict(cost_analysis), indent=2, default=str))
    
    # Generate optimization recommendations
    recommendations = optimizer.generate_optimization_recommendations(
        metrics, node_capacities, OptimizationStrategy.BALANCED_OPTIMIZATION
    )
    
    print(f"\nGenerated {len(recommendations)} optimization recommendations:")
    for i, rec in enumerate(recommendations):
        print(f"\n{i+1}. {rec.business_impact}")
        print(f"   Expected savings: ${rec.expected_cost_savings:.2f}/hour")
        print(f"   Performance change: {rec.expected_performance_change:.1%}")
        print(f"   Confidence: {rec.confidence:.1%}")
        print(f"   Risk: {rec.risk_level}")
    
    # Test cost-optimized scaler
    cost_scaler = CostOptimizedScaler(optimizer)
    cost_scaler.set_cost_target(hourly_budget=20.0, monthly_budget=15000.0)
    cost_scaler.set_performance_thresholds(response_time_sla=2.0, availability_sla=0.99, throughput_target=40.0)
    
    scaling_action = cost_scaler.evaluate_cost_optimized_scaling(metrics, node_capacities)
    if scaling_action:
        print(f"\nCost-optimized scaling recommendation:")
        print(f"Direction: {scaling_action.direction.value}")
        print(f"Delta: {scaling_action.scaling_delta} nodes")
        print(f"Cost impact: ${scaling_action.cost_impact:.2f}/hour")
        print(f"Performance impact: {scaling_action.performance_impact:.1%}")
    else:
        print("\nNo cost-optimized scaling action recommended")
    
    # Get optimization insights
    insights = optimizer.get_optimization_insights()
    print("\nOptimization Insights:")
    print(json.dumps(insights, indent=2))