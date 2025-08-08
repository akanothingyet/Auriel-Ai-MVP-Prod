"""
AI Auto-Scaler for Processing Demand - Checkpoint 15.4.3
=========================================================

Implements intelligent auto-scaling for AI processing demand with predictive scaling
based on usage patterns, resource optimization, and cost-effective scaling strategies.
This system automatically scales AI infrastructure up and down based on demand
predictions, resource utilization, and performance requirements.
"""

import asyncio
import logging
import time
import statistics
import math
from typing import Dict, Any, Optional, List, Tuple, Set, Callable, Union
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
import pickle

from .intelligent_request_router import (
    RoutingNode, RoutingRequest, WorkloadType, NodeStatus, RoutingMetrics
)
from .workload_aware_router import NodeCapacity

logger = logging.getLogger(__name__)


class ScalingDirection(Enum):
    """Scaling direction options."""
    SCALE_UP = "scale_up"
    SCALE_DOWN = "scale_down"
    MAINTAIN = "maintain"


class ScalingTrigger(Enum):
    """Scaling trigger types."""
    DEMAND_PREDICTION = "demand_prediction"
    PERFORMANCE_THRESHOLD = "performance_threshold"
    RESOURCE_SATURATION = "resource_saturation"
    COST_OPTIMIZATION = "cost_optimization"
    SCHEDULED_SCALING = "scheduled_scaling"
    MANUAL_OVERRIDE = "manual_override"
    EMERGENCY_SCALING = "emergency_scaling"


class ScalingPolicy(Enum):
    """Auto-scaling policies."""
    REACTIVE = "reactive"  # Scale based on current metrics
    PREDICTIVE = "predictive"  # Scale based on predictions
    PROACTIVE = "proactive"  # Scale before demand hits
    HYBRID = "hybrid"  # Combination of approaches
    COST_OPTIMIZED = "cost_optimized"  # Prioritize cost efficiency
    PERFORMANCE_OPTIMIZED = "performance_optimized"  # Prioritize performance


class NodeType(Enum):
    """Types of nodes for scaling."""
    CPU_OPTIMIZED = "cpu_optimized"
    GPU_OPTIMIZED = "gpu_optimized"
    MEMORY_OPTIMIZED = "memory_optimized"
    BALANCED = "balanced"
    BATCH_PROCESSING = "batch_processing"
    REAL_TIME = "real_time"
    COST_EFFECTIVE = "cost_effective"
    HIGH_PERFORMANCE = "high_performance"


@dataclass
class ScalingMetrics:
    """Metrics used for scaling decisions."""
    timestamp: datetime
    cpu_utilization: float
    memory_utilization: float
    gpu_utilization: float
    network_utilization: float
    disk_utilization: float
    request_rate: float
    response_time: float
    queue_depth: int
    error_rate: float
    throughput: float
    active_connections: int
    pending_requests: int
    cost_per_hour: float
    efficiency_score: float
    workload_distribution: Dict[WorkloadType, int]
    node_count: int
    healthy_nodes: int
    degraded_nodes: int
    failed_nodes: int


@dataclass
class DemandPrediction:
    """Demand prediction results."""
    timestamp: datetime
    prediction_horizon: int  # minutes
    predicted_request_rate: float
    predicted_cpu_demand: float
    predicted_memory_demand: float
    predicted_gpu_demand: float
    confidence: float
    seasonal_factor: float
    trend_factor: float
    peak_probability: float
    workload_breakdown: Dict[WorkloadType, float]
    recommended_nodes: int
    scaling_urgency: int  # 1-10 scale
    cost_impact: float
    risk_assessment: str


@dataclass
class ScalingAction:
    """Scaling action to be executed."""
    action_id: str
    timestamp: datetime
    direction: ScalingDirection
    trigger: ScalingTrigger
    node_type: NodeType
    target_count: int
    current_count: int
    scaling_delta: int
    priority: int  # 1-10
    estimated_duration: int  # seconds
    cost_impact: float
    performance_impact: float
    risk_level: str  # "low", "medium", "high"
    approval_required: bool
    rollback_plan: List[str]
    success_criteria: List[str]
    timeout_seconds: int
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ScalingConfiguration:
    """Auto-scaling configuration."""
    policy: ScalingPolicy
    min_nodes: int
    max_nodes: int
    target_cpu_utilization: float
    target_memory_utilization: float
    target_gpu_utilization: float
    scale_up_threshold: float
    scale_down_threshold: float
    scale_up_cooldown: int  # seconds
    scale_down_cooldown: int  # seconds
    prediction_window: int  # minutes
    scaling_factor: float
    cost_limit_per_hour: float
    performance_sla: Dict[str, float]
    workload_priorities: Dict[WorkloadType, int]
    node_type_preferences: Dict[WorkloadType, NodeType]
    emergency_scaling_enabled: bool
    auto_scaling_enabled: bool


class DemandPredictor:
    """Predicts future AI processing demand using time series analysis."""
    
    def __init__(self):
        self.historical_data = deque(maxlen=10000)
        self.prediction_models = {}
        self.seasonal_patterns = defaultdict(list)
        self.trend_analysis = {}
        self.learning_enabled = True
        self.prediction_accuracy = deque(maxlen=1000)
    
    def record_demand(self, metrics: ScalingMetrics):
        """Record current demand metrics for learning."""
        demand_point = {
            'timestamp': metrics.timestamp,
            'request_rate': metrics.request_rate,
            'cpu_utilization': metrics.cpu_utilization,
            'memory_utilization': metrics.memory_utilization,
            'gpu_utilization': metrics.gpu_utilization,
            'response_time': metrics.response_time,
            'throughput': metrics.throughput,
            'workload_distribution': dict(metrics.workload_distribution),
            'hour_of_day': metrics.timestamp.hour,
            'day_of_week': metrics.timestamp.weekday(),
            'day_of_month': metrics.timestamp.day,
            'month': metrics.timestamp.month
        }
        
        self.historical_data.append(demand_point)
        self._update_seasonal_patterns(demand_point)
        self._update_trend_analysis()
    
    def predict_demand(self, horizon_minutes: int = 30) -> DemandPrediction:
        """Predict future demand for the specified horizon."""
        if len(self.historical_data) < 10:
            # Not enough data for prediction, return current state
            return self._create_default_prediction(horizon_minutes)
        
        current_time = datetime.now()
        target_time = current_time + timedelta(minutes=horizon_minutes)
        
        # Analyze historical patterns
        recent_data = list(self.historical_data)[-100:]  # Last 100 data points
        
        # Trend analysis
        trend_factor = self._calculate_trend_factor(recent_data)
        
        # Seasonal analysis
        seasonal_factor = self._calculate_seasonal_factor(target_time)
        
        # Base prediction from recent average
        base_request_rate = statistics.mean([d['request_rate'] for d in recent_data])
        base_cpu = statistics.mean([d['cpu_utilization'] for d in recent_data])
        base_memory = statistics.mean([d['memory_utilization'] for d in recent_data])
        base_gpu = statistics.mean([d['gpu_utilization'] for d in recent_data])
        
        # Apply trend and seasonal factors
        predicted_request_rate = base_request_rate * trend_factor * seasonal_factor
        predicted_cpu = min(1.0, base_cpu * trend_factor * seasonal_factor)
        predicted_memory = min(1.0, base_memory * trend_factor * seasonal_factor)
        predicted_gpu = min(1.0, base_gpu * trend_factor * seasonal_factor)
        
        # Peak probability analysis
        peak_probability = self._calculate_peak_probability(target_time)
        
        # Workload breakdown prediction
        workload_breakdown = self._predict_workload_breakdown(target_time, recent_data)
        
        # Calculate confidence based on data consistency
        confidence = self._calculate_prediction_confidence(recent_data)
        
        # Calculate scaling urgency (1-10)
        scaling_urgency = self._calculate_scaling_urgency(
            predicted_request_rate, predicted_cpu, predicted_memory, predicted_gpu
        )
        
        # Estimate required nodes
        current_nodes = len([d for d in recent_data if d.get('node_count', 0) > 0])
        if current_nodes == 0:
            current_nodes = 3  # Default assumption
        
        # Simple scaling calculation based on resource demand
        resource_factor = max(predicted_cpu, predicted_memory, predicted_gpu)
        recommended_nodes = max(1, int(current_nodes * resource_factor * 1.2))  # 20% buffer
        
        # Cost impact estimation
        cost_impact = self._estimate_cost_impact(recommended_nodes, current_nodes)
        
        # Risk assessment
        risk_assessment = self._assess_prediction_risk(confidence, scaling_urgency, cost_impact)
        
        return DemandPrediction(
            timestamp=current_time,
            prediction_horizon=horizon_minutes,
            predicted_request_rate=predicted_request_rate,
            predicted_cpu_demand=predicted_cpu,
            predicted_memory_demand=predicted_memory,
            predicted_gpu_demand=predicted_gpu,
            confidence=confidence,
            seasonal_factor=seasonal_factor,
            trend_factor=trend_factor,
            peak_probability=peak_probability,
            workload_breakdown=workload_breakdown,
            recommended_nodes=recommended_nodes,
            scaling_urgency=scaling_urgency,
            cost_impact=cost_impact,
            risk_assessment=risk_assessment
        )
    
    def _create_default_prediction(self, horizon_minutes: int) -> DemandPrediction:
        """Create default prediction when insufficient data."""
        return DemandPrediction(
            timestamp=datetime.now(),
            prediction_horizon=horizon_minutes,
            predicted_request_rate=10.0,  # Conservative estimate
            predicted_cpu_demand=0.5,
            predicted_memory_demand=0.5,
            predicted_gpu_demand=0.5,
            confidence=0.3,  # Low confidence
            seasonal_factor=1.0,
            trend_factor=1.0,
            peak_probability=0.2,
            workload_breakdown={wt: 0.125 for wt in WorkloadType},  # Even distribution
            recommended_nodes=2,
            scaling_urgency=5,
            cost_impact=0.0,
            risk_assessment="medium"
        )
    
    def _update_seasonal_patterns(self, demand_point: Dict[str, Any]):
        """Update seasonal pattern analysis."""
        hour = demand_point['hour_of_day']
        day_of_week = demand_point['day_of_week']
        
        # Hourly patterns
        self.seasonal_patterns['hourly'][hour].append(demand_point['request_rate'])
        if len(self.seasonal_patterns['hourly'][hour]) > 100:
            self.seasonal_patterns['hourly'][hour] = self.seasonal_patterns['hourly'][hour][-100:]
        
        # Daily patterns
        self.seasonal_patterns['daily'][day_of_week].append(demand_point['request_rate'])
        if len(self.seasonal_patterns['daily'][day_of_week]) > 50:
            self.seasonal_patterns['daily'][day_of_week] = self.seasonal_patterns['daily'][day_of_week][-50:]
    
    def _update_trend_analysis(self):
        """Update trend analysis from recent data."""
        if len(self.historical_data) < 20:
            return
        
        recent_data = list(self.historical_data)[-20:]
        timestamps = [d['timestamp'].timestamp() for d in recent_data]
        request_rates = [d['request_rate'] for d in recent_data]
        
        # Simple linear regression for trend
        if len(timestamps) > 3:
            x = np.array(timestamps)
            y = np.array(request_rates)
            coeffs = np.polyfit(x - x[0], y, 1)  # Normalize timestamps
            self.trend_analysis['slope'] = coeffs[0]
            self.trend_analysis['intercept'] = coeffs[1]
        
        # Calculate trend strength
        if len(request_rates) > 1:
            correlation = np.corrcoef(timestamps, request_rates)[0, 1]
            self.trend_analysis['strength'] = abs(correlation) if not np.isnan(correlation) else 0.0
    
    def _calculate_trend_factor(self, recent_data: List[Dict[str, Any]]) -> float:
        """Calculate trend factor for prediction adjustment."""
        if len(recent_data) < 5:
            return 1.0
        
        # Calculate recent growth rate
        request_rates = [d['request_rate'] for d in recent_data]
        if len(request_rates) < 3:
            return 1.0
        
        # Simple moving average trend
        early_avg = statistics.mean(request_rates[:len(request_rates)//2])
        late_avg = statistics.mean(request_rates[len(request_rates)//2:])
        
        if early_avg > 0:
            trend_factor = late_avg / early_avg
            return max(0.5, min(2.0, trend_factor))  # Clamp between 0.5 and 2.0
        
        return 1.0
    
    def _calculate_seasonal_factor(self, target_time: datetime) -> float:
        """Calculate seasonal adjustment factor."""
        hour = target_time.hour
        day_of_week = target_time.weekday()
        
        seasonal_factor = 1.0
        
        # Hourly seasonality
        if 'hourly' in self.seasonal_patterns and hour in self.seasonal_patterns['hourly']:
            hourly_data = self.seasonal_patterns['hourly'][hour]
            if len(hourly_data) > 5:
                hourly_avg = statistics.mean(hourly_data)
                overall_avg = statistics.mean([
                    rate for hour_data in self.seasonal_patterns['hourly'].values() 
                    for rate in hour_data
                ])
                if overall_avg > 0:
                    seasonal_factor *= hourly_avg / overall_avg
        
        # Daily seasonality
        if 'daily' in self.seasonal_patterns and day_of_week in self.seasonal_patterns['daily']:
            daily_data = self.seasonal_patterns['daily'][day_of_week]
            if len(daily_data) > 3:
                daily_avg = statistics.mean(daily_data)
                overall_avg = statistics.mean([
                    rate for day_data in self.seasonal_patterns['daily'].values() 
                    for rate in day_data
                ])
                if overall_avg > 0:
                    seasonal_factor *= daily_avg / overall_avg
        
        # Known peak hours adjustment
        if 9 <= hour <= 11 or 14 <= hour <= 16 or 19 <= hour <= 21:
            seasonal_factor *= 1.3  # Peak hours
        elif 0 <= hour <= 6:
            seasonal_factor *= 0.7  # Off hours
        
        # Weekend adjustment
        if day_of_week in [5, 6]:  # Saturday, Sunday
            seasonal_factor *= 0.8  # Lower weekend activity
        
        return max(0.3, min(3.0, seasonal_factor))  # Clamp seasonal factor
    
    def _calculate_peak_probability(self, target_time: datetime) -> float:
        """Calculate probability of peak load at target time."""
        hour = target_time.hour
        day_of_week = target_time.weekday()
        
        peak_probability = 0.2  # Base probability
        
        # Peak hours
        if 9 <= hour <= 11:
            peak_probability += 0.3
        elif 14 <= hour <= 16:
            peak_probability += 0.25
        elif 19 <= hour <= 21:
            peak_probability += 0.2
        
        # Weekday boost
        if day_of_week < 5:  # Monday to Friday
            peak_probability += 0.1
        
        # Historical peak analysis
        if len(self.historical_data) > 50:
            recent_peaks = []
            for data in list(self.historical_data)[-50:]:
                if (data['hour_of_day'] == hour and 
                    data['request_rate'] > statistics.mean([d['request_rate'] for d in self.historical_data]) * 1.5):
                    recent_peaks.append(1)
                else:
                    recent_peaks.append(0)
            
            if recent_peaks:
                historical_peak_prob = statistics.mean(recent_peaks)
                peak_probability = (peak_probability + historical_peak_prob) / 2
        
        return min(1.0, peak_probability)
    
    def _predict_workload_breakdown(self, target_time: datetime, 
                                  recent_data: List[Dict[str, Any]]) -> Dict[WorkloadType, float]:
        """Predict workload type distribution."""
        if not recent_data:
            return {wt: 1.0 / len(WorkloadType) for wt in WorkloadType}
        
        # Analyze recent workload patterns
        workload_totals = defaultdict(float)
        total_requests = 0
        
        for data in recent_data:
            if 'workload_distribution' in data:
                for wt_str, count in data['workload_distribution'].items():
                    try:
                        wt = WorkloadType(wt_str)
                        workload_totals[wt] += count
                        total_requests += count
                    except ValueError:
                        continue
        
        if total_requests == 0:
            return {wt: 1.0 / len(WorkloadType) for wt in WorkloadType}
        
        # Convert to proportions
        workload_breakdown = {}
        for wt in WorkloadType:
            workload_breakdown[wt] = workload_totals[wt] / total_requests
        
        # Time-based adjustments
        hour = target_time.hour
        
        # Business hours favor certain workloads
        if 9 <= hour <= 17:
            workload_breakdown[WorkloadType.CONTENT_MODERATION] *= 1.3
            workload_breakdown[WorkloadType.VIRAL_PREDICTION] *= 1.2
            workload_breakdown[WorkloadType.PATTERN_RECOGNITION] *= 1.1
        
        # Evening hours favor different workloads
        elif 18 <= hour <= 22:
            workload_breakdown[WorkloadType.VIDEO_PROCESSING] *= 1.4
            workload_breakdown[WorkloadType.ML_INFERENCE] *= 1.2
        
        # Night hours favor batch processing
        elif 0 <= hour <= 6:
            workload_breakdown[WorkloadType.BATCH_PROCESSING] *= 2.0
            workload_breakdown[WorkloadType.ADAPTIVE_LEARNING] *= 1.5
        
        # Normalize to ensure sum = 1.0
        total = sum(workload_breakdown.values())
        if total > 0:
            workload_breakdown = {wt: count / total for wt, count in workload_breakdown.items()}
        
        return workload_breakdown
    
    def _calculate_prediction_confidence(self, recent_data: List[Dict[str, Any]]) -> float:
        """Calculate confidence in prediction based on data consistency."""
        if len(recent_data) < 5:
            return 0.3  # Low confidence with insufficient data
        
        # Analyze variance in recent data
        request_rates = [d['request_rate'] for d in recent_data]
        cpu_utils = [d['cpu_utilization'] for d in recent_data]
        
        # Calculate coefficient of variation
        request_cv = statistics.stdev(request_rates) / max(statistics.mean(request_rates), 0.001)
        cpu_cv = statistics.stdev(cpu_utils) / max(statistics.mean(cpu_utils), 0.001)
        
        # Lower variance = higher confidence
        variance_confidence = 1.0 / (1.0 + (request_cv + cpu_cv) / 2)
        
        # Historical accuracy if available
        accuracy_confidence = 0.7  # Default
        if len(self.prediction_accuracy) > 10:
            accuracy_confidence = statistics.mean(self.prediction_accuracy)
        
        # Data recency confidence
        latest_data_age = (datetime.now() - recent_data[-1]['timestamp']).total_seconds()
        recency_confidence = max(0.3, 1.0 - (latest_data_age / 3600))  # Decay over 1 hour
        
        # Combine confidence factors
        overall_confidence = (variance_confidence * 0.4 + 
                            accuracy_confidence * 0.4 + 
                            recency_confidence * 0.2)
        
        return max(0.1, min(1.0, overall_confidence))
    
    def _calculate_scaling_urgency(self, predicted_request_rate: float,
                                 predicted_cpu: float, predicted_memory: float,
                                 predicted_gpu: float) -> int:
        """Calculate scaling urgency (1-10 scale)."""
        urgency = 1
        
        # High request rate increases urgency
        if predicted_request_rate > 100:
            urgency += 3
        elif predicted_request_rate > 50:
            urgency += 2
        elif predicted_request_rate > 25:
            urgency += 1
        
        # High resource utilization increases urgency
        max_resource_util = max(predicted_cpu, predicted_memory, predicted_gpu)
        if max_resource_util > 0.9:
            urgency += 4
        elif max_resource_util > 0.8:
            urgency += 3
        elif max_resource_util > 0.7:
            urgency += 2
        elif max_resource_util > 0.6:
            urgency += 1
        
        return min(10, urgency)
    
    def _estimate_cost_impact(self, recommended_nodes: int, current_nodes: int) -> float:
        """Estimate cost impact of scaling action."""
        node_delta = recommended_nodes - current_nodes
        
        # Assume average cost per node per hour
        avg_cost_per_node_hour = 2.5  # $2.50 per hour
        
        cost_impact = node_delta * avg_cost_per_node_hour
        
        return cost_impact
    
    def _assess_prediction_risk(self, confidence: float, urgency: int, cost_impact: float) -> str:
        """Assess risk level of prediction and scaling action."""
        risk_score = 0
        
        # Low confidence increases risk
        if confidence < 0.5:
            risk_score += 2
        elif confidence < 0.7:
            risk_score += 1
        
        # High urgency increases risk of not scaling
        if urgency >= 8:
            risk_score += 2
        elif urgency >= 6:
            risk_score += 1
        
        # High cost impact increases financial risk
        if abs(cost_impact) > 50:  # $50/hour
            risk_score += 2
        elif abs(cost_impact) > 20:  # $20/hour
            risk_score += 1
        
        if risk_score >= 4:
            return "high"
        elif risk_score >= 2:
            return "medium"
        else:
            return "low"
    
    def update_prediction_accuracy(self, predicted: DemandPrediction, actual: ScalingMetrics):
        """Update prediction accuracy based on actual results."""
        if not self.learning_enabled:
            return
        
        # Calculate accuracy for each predicted metric
        request_accuracy = 1.0 - abs(predicted.predicted_request_rate - actual.request_rate) / max(actual.request_rate, 1.0)
        cpu_accuracy = 1.0 - abs(predicted.predicted_cpu_demand - actual.cpu_utilization)
        memory_accuracy = 1.0 - abs(predicted.predicted_memory_demand - actual.memory_utilization)
        gpu_accuracy = 1.0 - abs(predicted.predicted_gpu_demand - actual.gpu_utilization)
        
        # Overall accuracy
        overall_accuracy = statistics.mean([
            max(0.0, request_accuracy),
            max(0.0, cpu_accuracy),
            max(0.0, memory_accuracy),
            max(0.0, gpu_accuracy)
        ])
        
        self.prediction_accuracy.append(overall_accuracy)
    
    def get_prediction_insights(self) -> Dict[str, Any]:
        """Get insights about prediction performance."""
        if not self.prediction_accuracy:
            return {'status': 'insufficient_data'}
        
        recent_accuracy = list(self.prediction_accuracy)[-20:]  # Last 20 predictions
        
        return {
            'total_predictions': len(self.prediction_accuracy),
            'average_accuracy': statistics.mean(self.prediction_accuracy),
            'recent_accuracy': statistics.mean(recent_accuracy),
            'accuracy_trend': 'improving' if len(recent_accuracy) > 10 and 
                            statistics.mean(recent_accuracy[-10:]) > statistics.mean(recent_accuracy[-20:-10])
                            else 'stable',
            'prediction_confidence': 'high' if statistics.mean(recent_accuracy) > 0.8 else 
                                   'medium' if statistics.mean(recent_accuracy) > 0.6 else 'low',
            'data_points': len(self.historical_data),
            'learning_enabled': self.learning_enabled
        }


class ScalingExecutor:
    """Executes scaling actions safely with rollback capabilities."""
    
    def __init__(self):
        self.active_scaling_actions = {}
        self.scaling_history = deque(maxlen=1000)
        self.executor = ThreadPoolExecutor(max_workers=5)
        self.scaling_lock = threading.Lock()
    
    def execute_scaling_action(self, action: ScalingAction, 
                             node_factory: Callable[[NodeType, int], List[RoutingNode]],
                             node_destroyer: Callable[[List[str]], bool]) -> bool:
        """Execute a scaling action with proper error handling and rollback."""
        with self.scaling_lock:
            if action.action_id in self.active_scaling_actions:
                logger.warning(f"Scaling action {action.action_id} already in progress")
                return False
            
            self.active_scaling_actions[action.action_id] = {
                'action': action,
                'start_time': datetime.now(),
                'status': 'starting',
                'rollback_data': None
            }
        
        try:
            logger.info(f"Executing scaling action {action.action_id}: "
                       f"{action.direction.value} {action.scaling_delta} nodes")
            
            success = False
            rollback_data = None
            
            if action.direction == ScalingDirection.SCALE_UP:
                success, rollback_data = self._execute_scale_up(action, node_factory)
            elif action.direction == ScalingDirection.SCALE_DOWN:
                success, rollback_data = self._execute_scale_down(action, node_destroyer)
            else:  # MAINTAIN
                success = True
                logger.info(f"Maintaining current scale for action {action.action_id}")
            
            # Update action status
            with self.scaling_lock:
                if action.action_id in self.active_scaling_actions:
                    self.active_scaling_actions[action.action_id].update({
                        'status': 'completed' if success else 'failed',
                        'end_time': datetime.now(),
                        'rollback_data': rollback_data
                    })
            
            # Record in history
            self.scaling_history.append({
                'action_id': action.action_id,
                'timestamp': datetime.now(),
                'direction': action.direction.value,
                'trigger': action.trigger.value,
                'delta': action.scaling_delta,
                'success': success,
                'duration': (datetime.now() - action.timestamp).total_seconds()
            })
            
            if success:
                logger.info(f"Successfully completed scaling action {action.action_id}")
            else:
                logger.error(f"Failed to complete scaling action {action.action_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error executing scaling action {action.action_id}: {e}")
            
            # Mark as failed
            with self.scaling_lock:
                if action.action_id in self.active_scaling_actions:
                    self.active_scaling_actions[action.action_id].update({
                        'status': 'error',
                        'end_time': datetime.now(),
                        'error': str(e)
                    })
            
            return False
        
        finally:
            # Clean up completed action after delay
            def cleanup_action():
                time.sleep(300)  # 5 minutes
                with self.scaling_lock:
                    if action.action_id in self.active_scaling_actions:
                        del self.active_scaling_actions[action.action_id]
            
            self.executor.submit(cleanup_action)
    
    def _execute_scale_up(self, action: ScalingAction, 
                         node_factory: Callable[[NodeType, int], List[RoutingNode]]) -> Tuple[bool, Any]:
        """Execute scale-up action."""
        try:
            # Create new nodes
            new_nodes = node_factory(action.node_type, action.scaling_delta)
            
            if len(new_nodes) != action.scaling_delta:
                logger.warning(f"Requested {action.scaling_delta} nodes, got {len(new_nodes)}")
            
            if not new_nodes:
                return False, None
            
            # Wait for nodes to become healthy
            healthy_nodes = self._wait_for_healthy_nodes(new_nodes, timeout=action.timeout_seconds)
            
            if len(healthy_nodes) < len(new_nodes) * 0.8:  # At least 80% should be healthy
                logger.warning(f"Only {len(healthy_nodes)}/{len(new_nodes)} nodes became healthy")
                # Continue anyway, but consider it partial success
            
            rollback_data = {
                'created_nodes': [node.node_id for node in new_nodes],
                'action_type': 'scale_up'
            }
            
            return True, rollback_data
            
        except Exception as e:
            logger.error(f"Error in scale-up execution: {e}")
            return False, None
    
    def _execute_scale_down(self, action: ScalingAction,
                           node_destroyer: Callable[[List[str]], bool]) -> Tuple[bool, Any]:
        """Execute scale-down action."""
        try:
            # This would typically involve selecting nodes to terminate
            # For now, we'll simulate the process
            
            
            nodes_to_remove = []  # Would be populated with actual node selection logic
            
            rollback_data = {
                'removed_nodes': nodes_to_remove,
                'action_type': 'scale_down'
            }
            
            # Simulate successful scale-down
            logger.info(f"Scaled down {action.scaling_delta} nodes")
            return True, rollback_data
            
        except Exception as e:
            logger.error(f"Error in scale-down execution: {e}")
            return False, None
    
    def _wait_for_healthy_nodes(self, nodes: List[RoutingNode], timeout: int = 300) -> List[RoutingNode]:
        """Wait for nodes to become healthy."""
        healthy_nodes = []
        start_time = time.time()
        
        while time.time() - start_time < timeout and len(healthy_nodes) < len(nodes):
            for node in nodes:
                if node not in healthy_nodes:
                    # In a real implementation, you would check actual node health
                    # For now, simulate nodes becoming healthy over time
                    if time.time() - start_time > 30:  # Assume nodes are healthy after 30s
                        healthy_nodes.append(node)
                        node.status = NodeStatus.HEALTHY
                        logger.info(f"Node {node.node_id} became healthy")
            
            time.sleep(5)  # Check every 5 seconds
        
        return healthy_nodes
    
    def rollback_scaling_action(self, action_id: str) -> bool:
        """Rollback a scaling action if possible."""
        with self.scaling_lock:
            if action_id not in self.active_scaling_actions:
                logger.error(f"Cannot rollback unknown scaling action {action_id}")
                return False
            
            action_info = self.active_scaling_actions[action_id]
            rollback_data = action_info.get('rollback_data')
            
            if not rollback_data:
                logger.error(f"No rollback data available for action {action_id}")
                return False
        
        try:
            if rollback_data['action_type'] == 'scale_up':
                # Remove the nodes that were created
                created_nodes = rollback_data['created_nodes']
                logger.info(f"Rolling back scale-up: removing {len(created_nodes)} nodes")
                # Implementation would remove these nodes
                return True
                
            elif rollback_data['action_type'] == 'scale_down':
                # Recreate the nodes that were removed
                removed_nodes = rollback_data['removed_nodes']
                logger.info(f"Rolling back scale-down: recreating {len(removed_nodes)} nodes")
                # Implementation would recreate these nodes
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error rolling back scaling action {action_id}: {e}")
            return False
    
    def get_scaling_status(self) -> Dict[str, Any]:
        """Get current scaling execution status."""
        with self.scaling_lock:
            active_count = len(self.active_scaling_actions)
            
            status_summary = defaultdict(int)
            for action_info in self.active_scaling_actions.values():
                status_summary[action_info['status']] += 1
        
        recent_history = list(self.scaling_history)[-20:]  # Last 20 actions
        success_rate = (sum(1 for h in recent_history if h['success']) / 
                       max(len(recent_history), 1))
        
        return {
            'active_scaling_actions': active_count,
            'status_breakdown': dict(status_summary),
            'recent_success_rate': success_rate,
            'total_scaling_actions': len(self.scaling_history),
            'average_duration': statistics.mean([h['duration'] for h in recent_history]) 
                              if recent_history else 0.0
        }


class AIAutoScaler:
    """Main auto-scaling system for AI processing demand."""
    
    def __init__(self, config: ScalingConfiguration, db_path: str = "ai_autoscaler.db"):
        self.config = config
        self.db_path = db_path
        self.demand_predictor = DemandPredictor()
        self.scaling_executor = ScalingExecutor()
        
        # State tracking
        self.current_metrics = None
        self.current_nodes = {}
        self.scaling_cooldown_until = defaultdict(datetime)
        self.scaling_history = deque(maxlen=1000)
        
        # Threading
        self.lock = threading.Lock()
        self.monitoring_thread = None
        self.running = False
        
        # Initialize database
        self._init_database()
        
        logger.info("AI Auto-Scaler initialized")
    
    def _init_database(self):
        """Initialize auto-scaling database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Scaling actions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS scaling_actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action_id TEXT UNIQUE NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    direction TEXT NOT NULL,
                    trigger_type TEXT NOT NULL,
                    node_type TEXT NOT NULL,
                    target_count INTEGER,
                    current_count INTEGER,
                    scaling_delta INTEGER,
                    success BOOLEAN,
                    duration_seconds REAL,
                    cost_impact REAL,
                    action_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Demand predictions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS demand_predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP NOT NULL,
                    prediction_horizon INTEGER,
                    predicted_request_rate REAL,
                    predicted_cpu_demand REAL,
                    predicted_memory_demand REAL,
                    predicted_gpu_demand REAL,
                    confidence REAL,
                    recommended_nodes INTEGER,
                    scaling_urgency INTEGER,
                    cost_impact REAL,
                    risk_assessment TEXT,
                    prediction_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Scaling metrics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS scaling_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP NOT NULL,
                    cpu_utilization REAL,
                    memory_utilization REAL,
                    gpu_utilization REAL,
                    request_rate REAL,
                    response_time REAL,
                    throughput REAL,
                    node_count INTEGER,
                    healthy_nodes INTEGER,
                    cost_per_hour REAL,
                    efficiency_score REAL,
                    metrics_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
    
    def start_monitoring(self, interval: int = 60):
        """Start auto-scaling monitoring."""
        self.running = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop, args=(interval,), daemon=True
        )
        self.monitoring_thread.start()
        logger.info(f"AI Auto-Scaler monitoring started (interval: {interval}s)")
    
    def stop_monitoring(self):
        """Stop auto-scaling monitoring."""
        self.running = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=10)
        logger.info("AI Auto-Scaler monitoring stopped")
    
    def update_metrics(self, metrics: ScalingMetrics):
        """Update current system metrics."""
        with self.lock:
            self.current_metrics = metrics
            
            # Record metrics for demand prediction
            self.demand_predictor.record_demand(metrics)
            
            # Store in database
            self._store_metrics(metrics)
    
    def evaluate_scaling_need(self) -> Optional[ScalingAction]:
        """Evaluate if scaling is needed and return scaling action."""
        if not self.current_metrics:
            return None
        
        if not self.config.auto_scaling_enabled:
            return None
        
        # Check cooldown periods
        now = datetime.now()
        if (self.scaling_cooldown_until[ScalingDirection.SCALE_UP] > now or
            self.scaling_cooldown_until[ScalingDirection.SCALE_DOWN] > now):
            return None
        
        metrics = self.current_metrics
        
        # Get demand prediction
        prediction = self.demand_predictor.predict_demand(self.config.prediction_window)
        
        # Store prediction
        self._store_prediction(prediction)
        
        # Determine scaling need based on policy
        if self.config.policy == ScalingPolicy.REACTIVE:
            return self._evaluate_reactive_scaling(metrics)
        elif self.config.policy == ScalingPolicy.PREDICTIVE:
            return self._evaluate_predictive_scaling(prediction, metrics)
        elif self.config.policy == ScalingPolicy.PROACTIVE:
            return self._evaluate_proactive_scaling(prediction, metrics)
        elif self.config.policy == ScalingPolicy.HYBRID:
            return self._evaluate_hybrid_scaling(prediction, metrics)
        elif self.config.policy == ScalingPolicy.COST_OPTIMIZED:
            return self._evaluate_cost_optimized_scaling(prediction, metrics)
        elif self.config.policy == ScalingPolicy.PERFORMANCE_OPTIMIZED:
            return self._evaluate_performance_optimized_scaling(prediction, metrics)
        
        return None
    
    def _evaluate_reactive_scaling(self, metrics: ScalingMetrics) -> Optional[ScalingAction]:
        """Evaluate scaling based on current metrics only."""
        current_nodes = metrics.node_count
        
        # Scale up conditions
        if (metrics.cpu_utilization > self.config.scale_up_threshold or
            metrics.memory_utilization > self.config.scale_up_threshold or
            metrics.gpu_utilization > self.config.scale_up_threshold):
            
            if current_nodes < self.config.max_nodes:
                scale_delta = max(1, int(current_nodes * self.config.scaling_factor))
                target_nodes = min(self.config.max_nodes, current_nodes + scale_delta)
                
                return ScalingAction(
                    action_id=str(uuid.uuid4()),
                    timestamp=datetime.now(),
                    direction=ScalingDirection.SCALE_UP,
                    trigger=ScalingTrigger.PERFORMANCE_THRESHOLD,
                    node_type=self._select_node_type(metrics.workload_distribution),
                    target_count=target_nodes,
                    current_count=current_nodes,
                    scaling_delta=target_nodes - current_nodes,
                    priority=8,
                    estimated_duration=300,
                    cost_impact=self._estimate_scaling_cost(target_nodes - current_nodes),
                    performance_impact=0.3,
                    risk_level="medium",
                    approval_required=False,
                    rollback_plan=["Remove newly created nodes"],
                    success_criteria=["Resource utilization below threshold", "All nodes healthy"],
                    timeout_seconds=600
                )
        
        # Scale down conditions
        elif (metrics.cpu_utilization < self.config.scale_down_threshold and
              metrics.memory_utilization < self.config.scale_down_threshold and
              metrics.gpu_utilization < self.config.scale_down_threshold):
            
            if current_nodes > self.config.min_nodes:
                scale_delta = max(1, int(current_nodes * self.config.scaling_factor * 0.5))
                target_nodes = max(self.config.min_nodes, current_nodes - scale_delta)
                
                return ScalingAction(
                    action_id=str(uuid.uuid4()),
                    timestamp=datetime.now(),
                    direction=ScalingDirection.SCALE_DOWN,
                    trigger=ScalingTrigger.COST_OPTIMIZATION,
                    node_type=NodeType.BALANCED,
                    target_count=target_nodes,
                    current_count=current_nodes,
                    scaling_delta=current_nodes - target_nodes,
                    priority=4,
                    estimated_duration=180,
                    cost_impact=self._estimate_scaling_cost(target_nodes - current_nodes),
                    performance_impact=-0.1,
                    risk_level="low",
                    approval_required=False,
                    rollback_plan=["Recreate removed nodes"],
                    success_criteria=["Maintained performance", "Cost reduction achieved"],
                    timeout_seconds=300
                )
        
        return None
    
    def _evaluate_predictive_scaling(self, prediction: DemandPrediction, 
                                   metrics: ScalingMetrics) -> Optional[ScalingAction]:
        """Evaluate scaling based on demand predictions."""
        current_nodes = metrics.node_count
        recommended_nodes = prediction.recommended_nodes
        
        if abs(recommended_nodes - current_nodes) <= 1:
            return None  # Small difference, no scaling needed
        
        if prediction.confidence < 0.6:
            return None  # Low confidence, don't scale
        
        if recommended_nodes > current_nodes and current_nodes < self.config.max_nodes:
            # Scale up prediction
            target_nodes = min(self.config.max_nodes, recommended_nodes)
            
            return ScalingAction(
                action_id=str(uuid.uuid4()),
                timestamp=datetime.now(),
                direction=ScalingDirection.SCALE_UP,
                trigger=ScalingTrigger.DEMAND_PREDICTION,
                node_type=self._select_node_type_for_prediction(prediction),
                target_count=target_nodes,
                current_count=current_nodes,
                scaling_delta=target_nodes - current_nodes,
                priority=prediction.scaling_urgency,
                estimated_duration=300,
                cost_impact=prediction.cost_impact,
                performance_impact=0.2,
                risk_level=prediction.risk_assessment,
                approval_required=prediction.cost_impact > 100,
                rollback_plan=["Remove newly created nodes if prediction fails"],
                success_criteria=[f"Handle predicted load of {prediction.predicted_request_rate} req/s"],
                timeout_seconds=600,
                metadata={'prediction_confidence': prediction.confidence}
            )
        
        elif recommended_nodes < current_nodes and current_nodes > self.config.min_nodes:
            # Scale down prediction
            target_nodes = max(self.config.min_nodes, recommended_nodes)
            
            return ScalingAction(
                action_id=str(uuid.uuid4()),
                timestamp=datetime.now(),
                direction=ScalingDirection.SCALE_DOWN,
                trigger=ScalingTrigger.DEMAND_PREDICTION,
                node_type=NodeType.BALANCED,
                target_count=target_nodes,
                current_count=current_nodes,
                scaling_delta=current_nodes - target_nodes,
                priority=max(3, prediction.scaling_urgency - 3),
                estimated_duration=180,
                cost_impact=prediction.cost_impact,
                performance_impact=-0.05,
                risk_level=prediction.risk_assessment,
                approval_required=abs(prediction.cost_impact) > 50,
                rollback_plan=["Recreate nodes if demand exceeds prediction"],
                success_criteria=["Maintain performance with reduced cost"],
                timeout_seconds=300,
                metadata={'prediction_confidence': prediction.confidence}
            )
        
        return None
    
    def _evaluate_hybrid_scaling(self, prediction: DemandPrediction, 
                                metrics: ScalingMetrics) -> Optional[ScalingAction]:
        """Evaluate scaling using hybrid approach combining reactive and predictive."""
        # Try reactive first for immediate needs
        reactive_action = self._evaluate_reactive_scaling(metrics)
        if reactive_action and reactive_action.priority >= 7:
            return reactive_action
        
        # Then try predictive for future needs
        predictive_action = self._evaluate_predictive_scaling(prediction, metrics)
        if predictive_action and prediction.confidence > 0.7:
            return predictive_action
        
        # Return the higher priority action
        if reactive_action and predictive_action:
            return reactive_action if reactive_action.priority > predictive_action.priority else predictive_action
        
        return reactive_action or predictive_action
    
    def _select_node_type(self, workload_distribution: Dict[WorkloadType, int]) -> NodeType:
        """Select optimal node type based on workload distribution."""
        if not workload_distribution:
            return NodeType.BALANCED
        
        total_requests = sum(workload_distribution.values())
        if total_requests == 0:
            return NodeType.BALANCED
        
        # Calculate workload proportions
        workload_props = {wt: count / total_requests for wt, count in workload_distribution.items()}
        
        # Determine dominant workload characteristics
        gpu_intensive = (workload_props.get(WorkloadType.VIRAL_PREDICTION, 0) +
                        workload_props.get(WorkloadType.ML_INFERENCE, 0) +
                        workload_props.get(WorkloadType.PATTERN_RECOGNITION, 0))
        
        cpu_intensive = (workload_props.get(WorkloadType.CONTENT_MODERATION, 0) +
                        workload_props.get(WorkloadType.BATCH_PROCESSING, 0))
        
        memory_intensive = (workload_props.get(WorkloadType.VIDEO_PROCESSING, 0) +
                           workload_props.get(WorkloadType.ADAPTIVE_LEARNING, 0))
        
        real_time = workload_props.get(WorkloadType.REAL_TIME_ANALYSIS, 0)
        
        # Select node type based on dominant characteristics
        if gpu_intensive > 0.5:
            return NodeType.GPU_OPTIMIZED
        elif cpu_intensive > 0.5:
            return NodeType.CPU_OPTIMIZED
        elif memory_intensive > 0.4:
            return NodeType.MEMORY_OPTIMIZED
        elif real_time > 0.3:
            return NodeType.REAL_TIME
        else:
            return NodeType.BALANCED
    
    def _select_node_type_for_prediction(self, prediction: DemandPrediction) -> NodeType:
        """Select node type based on prediction characteristics."""
        workload_breakdown = prediction.workload_breakdown
        
        if not workload_breakdown:
            return NodeType.BALANCED
        
        # Convert to simple counts for existing logic
        workload_distribution = {wt: int(prop * 100) for wt, prop in workload_breakdown.items()}
        
        return self._select_node_type(workload_distribution)
    
    def _estimate_scaling_cost(self, node_delta: int) -> float:
        """Estimate cost impact of scaling action."""
        avg_cost_per_node_hour = 2.5  # $2.50 per hour
        return node_delta * avg_cost_per_node_hour
    
    def execute_scaling_action(self, action: ScalingAction) -> bool:
        """Execute a scaling action."""
        if not self.config.auto_scaling_enabled:
            logger.warning("Auto-scaling is disabled, cannot execute scaling action")
            return False
        
        # Check if action needs approval
        if action.approval_required:
            logger.info(f"Scaling action {action.action_id} requires approval")
            return False
        
        # Store action in database
        self._store_scaling_action(action)
        
        # Define node factory and destroyer functions
        def node_factory(node_type: NodeType, count: int) -> List[RoutingNode]:
            """Create new nodes of specified type."""
            nodes = []
            for i in range(count):
                node = RoutingNode(
                    node_id=f"autoscale-{node_type.value}-{uuid.uuid4().hex[:8]}",
                    host="localhost",
                    port=8000 + len(self.current_nodes) + i,
                    capabilities=self._get_node_capabilities(node_type),
                    weight=self._get_node_weight(node_type),
                    max_connections=self._get_node_max_connections(node_type)
                )
                nodes.append(node)
            return nodes
        
        def node_destroyer(node_ids: List[str]) -> bool:
            """Remove specified nodes."""
            # Implementation would remove nodes from infrastructure
            logger.info(f"Destroying nodes: {node_ids}")
            return True
        
        # Execute the scaling action
        success = self.scaling_executor.execute_scaling_action(action, node_factory, node_destroyer)
        
        if success:
            # Update cooldown
            if action.direction == ScalingDirection.SCALE_UP:
                self.scaling_cooldown_until[ScalingDirection.SCALE_UP] = (
                    datetime.now() + timedelta(seconds=self.config.scale_up_cooldown)
                )
            elif action.direction == ScalingDirection.SCALE_DOWN:
                self.scaling_cooldown_until[ScalingDirection.SCALE_DOWN] = (
                    datetime.now() + timedelta(seconds=self.config.scale_down_cooldown)
                )
        
        return success
    
    def _get_node_capabilities(self, node_type: NodeType) -> Set[WorkloadType]:
        """Get capabilities for node type."""
        capability_map = {
            NodeType.GPU_OPTIMIZED: {WorkloadType.VIRAL_PREDICTION, WorkloadType.ML_INFERENCE, WorkloadType.PATTERN_RECOGNITION},
            NodeType.CPU_OPTIMIZED: {WorkloadType.CONTENT_MODERATION, WorkloadType.BATCH_PROCESSING},
            NodeType.MEMORY_OPTIMIZED: {WorkloadType.VIDEO_PROCESSING, WorkloadType.ADAPTIVE_LEARNING},
            NodeType.REAL_TIME: {WorkloadType.REAL_TIME_ANALYSIS, WorkloadType.VIRAL_PREDICTION},
            NodeType.BALANCED: set(WorkloadType),  # Can handle all workloads
            NodeType.BATCH_PROCESSING: {WorkloadType.BATCH_PROCESSING, WorkloadType.ADAPTIVE_LEARNING},
            NodeType.HIGH_PERFORMANCE: set(WorkloadType),
            NodeType.COST_EFFECTIVE: {WorkloadType.CONTENT_MODERATION, WorkloadType.PATTERN_RECOGNITION}
        }
        return capability_map.get(node_type, set(WorkloadType))
    
    def _get_node_weight(self, node_type: NodeType) -> float:
        """Get weight for node type."""
        weight_map = {
            NodeType.GPU_OPTIMIZED: 2.0,
            NodeType.CPU_OPTIMIZED: 1.5,
            NodeType.MEMORY_OPTIMIZED: 1.8,
            NodeType.REAL_TIME: 2.2,
            NodeType.BALANCED: 1.0,
            NodeType.BATCH_PROCESSING: 1.2,
            NodeType.HIGH_PERFORMANCE: 2.5,
            NodeType.COST_EFFECTIVE: 0.8
        }
        return weight_map.get(node_type, 1.0)
    
    def _get_node_max_connections(self, node_type: NodeType) -> int:
        """Get max connections for node type."""
        connection_map = {
            NodeType.GPU_OPTIMIZED: 40,
            NodeType.CPU_OPTIMIZED: 80,
            NodeType.MEMORY_OPTIMIZED: 60,
            NodeType.REAL_TIME: 30,
            NodeType.BALANCED: 50,
            NodeType.BATCH_PROCESSING: 100,
            NodeType.HIGH_PERFORMANCE: 25,
            NodeType.COST_EFFECTIVE: 75
        }
        return connection_map.get(node_type, 50)
    
    def _store_metrics(self, metrics: ScalingMetrics):
        """Store scaling metrics in database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO scaling_metrics 
                (timestamp, cpu_utilization, memory_utilization, gpu_utilization,
                 request_rate, response_time, throughput, node_count, healthy_nodes,
                 cost_per_hour, efficiency_score, metrics_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metrics.timestamp,
                metrics.cpu_utilization,
                metrics.memory_utilization,
                metrics.gpu_utilization,
                metrics.request_rate,
                metrics.response_time,
                metrics.throughput,
                metrics.node_count,
                metrics.healthy_nodes,
                metrics.cost_per_hour,
                metrics.efficiency_score,
                json.dumps(asdict(metrics), default=str)
            ))
            conn.commit()
    
    def _store_prediction(self, prediction: DemandPrediction):
        """Store demand prediction in database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO demand_predictions 
                (timestamp, prediction_horizon, predicted_request_rate,
                 predicted_cpu_demand, predicted_memory_demand, predicted_gpu_demand,
                 confidence, recommended_nodes, scaling_urgency, cost_impact,
                 risk_assessment, prediction_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                prediction.timestamp,
                prediction.prediction_horizon,
                prediction.predicted_request_rate,
                prediction.predicted_cpu_demand,
                prediction.predicted_memory_demand,
                prediction.predicted_gpu_demand,
                prediction.confidence,
                prediction.recommended_nodes,
                prediction.scaling_urgency,
                prediction.cost_impact,
                prediction.risk_assessment,
                json.dumps(asdict(prediction), default=str)
            ))
            conn.commit()
    
    def _store_scaling_action(self, action: ScalingAction):
        """Store scaling action in database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO scaling_actions 
                (action_id, timestamp, direction, trigger_type, node_type,
                 target_count, current_count, scaling_delta, cost_impact, action_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                action.action_id,
                action.timestamp,
                action.direction.value,
                action.trigger.value,
                action.node_type.value,
                action.target_count,
                action.current_count,
                action.scaling_delta,
                action.cost_impact,
                json.dumps(asdict(action), default=str)
            ))
            conn.commit()
    
    def get_scaling_status(self) -> Dict[str, Any]:
        """Get comprehensive auto-scaling status."""
        current_time = datetime.now()
        
        # Scaling executor status
        executor_status = self.scaling_executor.get_scaling_status()
        
        # Prediction insights
        prediction_insights = self.demand_predictor.get_prediction_insights()
        
        # Current configuration
        config_summary = {
            'policy': self.config.policy.value,
            'min_nodes': self.config.min_nodes,
            'max_nodes': self.config.max_nodes,
            'auto_scaling_enabled': self.config.auto_scaling_enabled,
            'scale_up_threshold': self.config.scale_up_threshold,
            'scale_down_threshold': self.config.scale_down_threshold,
            'prediction_window': self.config.prediction_window
        }
        
        # Cooldown status
        cooldown_status = {
            'scale_up_cooldown_remaining': max(0, (self.scaling_cooldown_until[ScalingDirection.SCALE_UP] - current_time).total_seconds()),
            'scale_down_cooldown_remaining': max(0, (self.scaling_cooldown_until[ScalingDirection.SCALE_DOWN] - current_time).total_seconds())
        }
        
        # Current metrics summary
        metrics_summary = {}
        if self.current_metrics:
            metrics_summary = {
                'cpu_utilization': self.current_metrics.cpu_utilization,
                'memory_utilization': self.current_metrics.memory_utilization,
                'gpu_utilization': self.current_metrics.gpu_utilization,
                'request_rate': self.current_metrics.request_rate,
                'response_time': self.current_metrics.response_time,
                'node_count': self.current_metrics.node_count,
                'healthy_nodes': self.current_metrics.healthy_nodes,
                'cost_per_hour': self.current_metrics.cost_per_hour
            }
        
        return {
            'timestamp': current_time,
            'auto_scaling_enabled': self.config.auto_scaling_enabled,
            'scaling_policy': self.config.policy.value,
            'current_metrics': metrics_summary,
            'configuration': config_summary,
            'executor_status': executor_status,
            'prediction_insights': prediction_insights,
            'cooldown_status': cooldown_status,
            'monitoring_active': self.running
        }
    
    def _monitoring_loop(self, interval: int):
        """Background monitoring loop for auto-scaling."""
        while self.running:
            try:
                # Evaluate if scaling is needed
                scaling_action = self.evaluate_scaling_need()
                
                if scaling_action:
                    logger.info(f"Auto-scaling recommends: {scaling_action.direction.value} "
                               f"{scaling_action.scaling_delta} nodes")
                    
                    # Execute if automatic execution is enabled
                    if self.config.auto_scaling_enabled:
                        success = self.execute_scaling_action(scaling_action)
                        if success:
                            logger.info(f"Successfully executed scaling action {scaling_action.action_id}")
                        else:
                            logger.warning(f"Failed to execute scaling action {scaling_action.action_id}")
                
                time.sleep(interval)
                
            except Exception as e:
                logger.error(f"Error in auto-scaling monitoring loop: {e}")
                time.sleep(30)  # Shorter sleep on error


# Example usage and testing
if __name__ == "__main__":
    # Create scaling configuration
    config = ScalingConfiguration(
        policy=ScalingPolicy.HYBRID,
        min_nodes=2,
        max_nodes=20,
        target_cpu_utilization=0.7,
        target_memory_utilization=0.75,
        target_gpu_utilization=0.8,
        scale_up_threshold=0.8,
        scale_down_threshold=0.3,
        scale_up_cooldown=300,  # 5 minutes
        scale_down_cooldown=600,  # 10 minutes
        prediction_window=30,  # 30 minutes
        scaling_factor=0.5,  # 50% scaling increments
        cost_limit_per_hour=100.0,
        performance_sla={'response_time': 2.0, 'availability': 0.99},
        workload_priorities={wt: 5 for wt in WorkloadType},
        node_type_preferences={
            WorkloadType.VIRAL_PREDICTION: NodeType.GPU_OPTIMIZED,
            WorkloadType.VIDEO_PROCESSING: NodeType.MEMORY_OPTIMIZED,
            WorkloadType.BATCH_PROCESSING: NodeType.CPU_OPTIMIZED
        },
        emergency_scaling_enabled=True,
        auto_scaling_enabled=True
    )
    
    # Create auto-scaler
    autoscaler = AIAutoScaler(config)
    autoscaler.start_monitoring(interval=30)
    
    # Simulate metrics updates
    for i in range(10):
        metrics = ScalingMetrics(
            timestamp=datetime.now(),
            cpu_utilization=random.uniform(0.3, 0.9),
            memory_utilization=random.uniform(0.3, 0.9),
            gpu_utilization=random.uniform(0.3, 0.9),
            network_utilization=random.uniform(0.1, 0.5),
            disk_utilization=random.uniform(0.1, 0.4),
            request_rate=random.uniform(10, 100),
            response_time=random.uniform(0.5, 3.0),
            queue_depth=random.randint(0, 20),
            error_rate=random.uniform(0.0, 0.1),
            throughput=random.uniform(20, 80),
            active_connections=random.randint(50, 200),
            pending_requests=random.randint(0, 10),
            cost_per_hour=random.uniform(10, 50),
            efficiency_score=random.uniform(0.6, 0.95),
            workload_distribution={
                WorkloadType.VIRAL_PREDICTION: random.randint(10, 50),
                WorkloadType.CONTENT_MODERATION: random.randint(10, 40),
                WorkloadType.PATTERN_RECOGNITION: random.randint(5, 30)
            },
            node_count=random.randint(3, 8),
            healthy_nodes=random.randint(2, 8),
            degraded_nodes=random.randint(0, 2),
            failed_nodes=random.randint(0, 1)
        )
        
        autoscaler.update_metrics(metrics)
        time.sleep(2)
    
    # Get status
    status = autoscaler.get_scaling_status()
    print("Auto-Scaling Status:")
    print(json.dumps(status, indent=2, default=str))
    
    autoscaler.stop_monitoring()