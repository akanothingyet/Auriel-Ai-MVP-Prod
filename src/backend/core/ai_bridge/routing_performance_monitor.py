"""
Routing Performance Monitor and Optimization - Checkpoint 15.4.2
================================================================

Implements comprehensive routing performance monitoring and optimization system.
This system tracks routing performance metrics, identifies bottlenecks, provides
optimization recommendations, and maintains routing performance SLAs.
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
import matplotlib.pyplot as plt
import seaborn as sns
from concurrent.futures import ThreadPoolExecutor
import io
import base64

from .intelligent_request_router import (
    RoutingNode, RoutingRequest, RoutingDecision, WorkloadType, 
    NodeStatus, RoutingStrategy, RoutingMetrics
)

logger = logging.getLogger(__name__)


class PerformanceAlert(Enum):
    """Types of performance alerts."""
    HIGH_LATENCY = "high_latency"
    LOW_SUCCESS_RATE = "low_success_rate"
    CAPACITY_EXHAUSTION = "capacity_exhaustion"
    UNEVEN_DISTRIBUTION = "uneven_distribution"
    SLA_VIOLATION = "sla_violation"
    DEGRADED_NODE = "degraded_node"
    ROUTING_FAILURE = "routing_failure"
    OPTIMIZATION_NEEDED = "optimization_needed"


class OptimizationStrategy(Enum):
    """Routing optimization strategies."""
    LOAD_REBALANCING = "load_rebalancing"
    CAPACITY_SCALING = "capacity_scaling"
    STRATEGY_ADJUSTMENT = "strategy_adjustment"
    NODE_HEALTH_RECOVERY = "node_health_recovery"
    WORKLOAD_REDISTRIBUTION = "workload_redistribution"
    CACHE_OPTIMIZATION = "cache_optimization"
    PRIORITY_ADJUSTMENT = "priority_adjustment"


@dataclass
class PerformanceThreshold:
    """Performance threshold configuration."""
    metric_name: str
    warning_threshold: float
    critical_threshold: float
    measurement_window: int  # seconds
    evaluation_frequency: int  # seconds
    alert_type: PerformanceAlert
    optimization_strategy: OptimizationStrategy
    enabled: bool = True


@dataclass
class RoutingPerformanceReport:
    """Comprehensive routing performance report."""
    timestamp: datetime
    total_requests: int
    successful_routes: int
    failed_routes: int
    success_rate: float
    average_routing_time: float
    average_response_time: float
    p50_response_time: float
    p95_response_time: float
    p99_response_time: float
    throughput: float
    node_utilization: Dict[str, float]
    workload_distribution: Dict[str, int]
    strategy_effectiveness: Dict[str, float]
    sla_compliance: Dict[str, float]
    active_alerts: List[Dict[str, Any]]
    optimization_recommendations: List[str]
    performance_trends: Dict[str, str]
    cost_analysis: Dict[str, float]
    capacity_forecast: Dict[str, Any]


@dataclass
class OptimizationRecommendation:
    """Routing optimization recommendation."""
    recommendation_id: str
    timestamp: datetime
    optimization_type: OptimizationStrategy
    priority: int  # 1-10
    title: str
    description: str
    expected_improvement: float
    implementation_effort: str  # "low", "medium", "high"
    risk_level: str  # "low", "medium", "high"
    affected_nodes: List[str]
    affected_workloads: List[WorkloadType]
    implementation_steps: List[str]
    success_metrics: List[str]
    estimated_cost_impact: float
    approval_required: bool
    metadata: Dict[str, Any] = field(default_factory=dict)


class PerformanceAnalyzer:
    """Analyzes routing performance and identifies issues."""
    
    def __init__(self):
        self.performance_history = deque(maxlen=10000)
        self.alert_history = deque(maxlen=5000)
        self.thresholds = self._initialize_default_thresholds()
        self.trend_analysis_window = 3600  # 1 hour
        
    def _initialize_default_thresholds(self) -> Dict[str, PerformanceThreshold]:
        """Initialize default performance thresholds."""
        return {
            'routing_latency': PerformanceThreshold(
                metric_name='routing_latency',
                warning_threshold=100.0,  # ms
                critical_threshold=500.0,  # ms
                measurement_window=300,  # 5 minutes
                evaluation_frequency=60,  # 1 minute
                alert_type=PerformanceAlert.HIGH_LATENCY,
                optimization_strategy=OptimizationStrategy.STRATEGY_ADJUSTMENT
            ),
            'response_time': PerformanceThreshold(
                metric_name='response_time',
                warning_threshold=2000.0,  # ms
                critical_threshold=5000.0,  # ms
                measurement_window=300,
                evaluation_frequency=60,
                alert_type=PerformanceAlert.HIGH_LATENCY,
                optimization_strategy=OptimizationStrategy.LOAD_REBALANCING
            ),
            'success_rate': PerformanceThreshold(
                metric_name='success_rate',
                warning_threshold=0.95,  # 95%
                critical_threshold=0.90,  # 90%
                measurement_window=300,
                evaluation_frequency=60,
                alert_type=PerformanceAlert.LOW_SUCCESS_RATE,
                optimization_strategy=OptimizationStrategy.NODE_HEALTH_RECOVERY
            ),
            'throughput': PerformanceThreshold(
                metric_name='throughput',
                warning_threshold=50.0,  # requests/sec
                critical_threshold=20.0,  # requests/sec
                measurement_window=300,
                evaluation_frequency=60,
                alert_type=PerformanceAlert.CAPACITY_EXHAUSTION,
                optimization_strategy=OptimizationStrategy.CAPACITY_SCALING
            ),
            'node_utilization': PerformanceThreshold(
                metric_name='node_utilization',
                warning_threshold=0.8,  # 80%
                critical_threshold=0.95,  # 95%
                measurement_window=300,
                evaluation_frequency=60,
                alert_type=PerformanceAlert.CAPACITY_EXHAUSTION,
                optimization_strategy=OptimizationStrategy.LOAD_REBALANCING
            ),
            'sla_compliance': PerformanceThreshold(
                metric_name='sla_compliance',
                warning_threshold=0.98,  # 98%
                critical_threshold=0.95,  # 95%
                measurement_window=600,  # 10 minutes
                evaluation_frequency=120,  # 2 minutes
                alert_type=PerformanceAlert.SLA_VIOLATION,
                optimization_strategy=OptimizationStrategy.PRIORITY_ADJUSTMENT
            )
        }
    
    def analyze_performance(self, metrics: RoutingMetrics) -> List[Dict[str, Any]]:
        """Analyze performance metrics and generate alerts."""
        alerts = []
        
        # Store metrics for trend analysis
        self.performance_history.append({
            'timestamp': metrics.timestamp,
            'metrics': asdict(metrics)
        })
        
        # Evaluate each threshold
        for threshold_name, threshold in self.thresholds.items():
            if not threshold.enabled:
                continue
            
            alert = self._evaluate_threshold(threshold, metrics)
            if alert:
                alerts.append(alert)
                self.alert_history.append(alert)
        
        return alerts
    
    def _evaluate_threshold(self, threshold: PerformanceThreshold, 
                          metrics: RoutingMetrics) -> Optional[Dict[str, Any]]:
        """Evaluate a specific performance threshold."""
        current_value = None
        
        # Extract metric value
        if threshold.metric_name == 'routing_latency':
            current_value = metrics.average_routing_time * 1000  # Convert to ms
        elif threshold.metric_name == 'response_time':
            current_value = metrics.average_response_time * 1000  # Convert to ms
        elif threshold.metric_name == 'success_rate':
            total_requests = metrics.successful_routes + metrics.failed_routes
            current_value = metrics.successful_routes / max(total_requests, 1)
        elif threshold.metric_name == 'throughput':
            current_value = metrics.throughput
        elif threshold.metric_name == 'node_utilization':
            if metrics.node_utilization:
                current_value = max(metrics.node_utilization.values())
            else:
                current_value = 0.0
        elif threshold.metric_name == 'sla_compliance':
            # Calculate SLA compliance based on response time targets
            if metrics.p95_response_time <= 2.0:  # 2 second SLA
                current_value = 1.0
            elif metrics.p95_response_time <= 5.0:  # Degraded but acceptable
                current_value = 0.8
            else:
                current_value = 0.5
        
        if current_value is None:
            return None
        
        # Determine alert level
        alert_level = None
        if current_value <= threshold.critical_threshold:
            alert_level = "critical"
        elif current_value <= threshold.warning_threshold:
            alert_level = "warning"
        
        # For success_rate and sla_compliance, the logic is reversed (lower is worse)
        if threshold.metric_name in ['success_rate', 'sla_compliance']:
            if current_value <= threshold.critical_threshold:
                alert_level = "critical"
            elif current_value <= threshold.warning_threshold:
                alert_level = "warning"
        
        if alert_level:
            return {
                'alert_id': str(uuid.uuid4()),
                'timestamp': datetime.now(),
                'metric_name': threshold.metric_name,
                'alert_type': threshold.alert_type.value,
                'alert_level': alert_level,
                'current_value': current_value,
                'threshold_warning': threshold.warning_threshold,
                'threshold_critical': threshold.critical_threshold,
                'optimization_strategy': threshold.optimization_strategy.value,
                'message': f"{threshold.metric_name} {alert_level}: {current_value:.2f}"
            }
        
        return None
    
    def analyze_trends(self, window_hours: int = 1) -> Dict[str, str]:
        """Analyze performance trends over time."""
        trends = {}
        
        if len(self.performance_history) < 10:
            return trends
        
        # Get recent data
        cutoff_time = datetime.now() - timedelta(hours=window_hours)
        recent_data = [
            entry for entry in self.performance_history
            if entry['timestamp'] >= cutoff_time
        ]
        
        if len(recent_data) < 5:
            return trends
        
        # Analyze key metrics trends
        metrics_to_analyze = [
            'average_routing_time',
            'average_response_time',
            'throughput',
            'error_rate'
        ]
        
        for metric in metrics_to_analyze:
            values = []
            timestamps = []
            
            for entry in recent_data:
                if metric in entry['metrics']:
                    values.append(entry['metrics'][metric])
                    timestamps.append(entry['timestamp'].timestamp())
            
            if len(values) >= 5:
                trend = self._calculate_trend(values)
                trends[metric] = trend
        
        return trends
    
    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend direction for a series of values."""
        if len(values) < 3:
            return "insufficient_data"
        
        # Simple linear regression to determine trend
        x = np.arange(len(values))
        coeffs = np.polyfit(x, values, 1)
        slope = coeffs[0]
        
        # Calculate correlation coefficient to determine trend strength
        correlation = np.corrcoef(x, values)[0, 1]
        
        if abs(correlation) < 0.3:
            return "stable"
        elif slope > 0:
            if correlation > 0.7:
                return "strongly_increasing"
            else:
                return "increasing"
        else:
            if correlation < -0.7:
                return "strongly_decreasing"
            else:
                return "decreasing"
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance analysis summary."""
        if not self.performance_history:
            return {}
        
        recent_alerts = [
            alert for alert in self.alert_history
            if (datetime.now() - alert['timestamp']).total_seconds() < 3600
        ]
        
        # Count alerts by type and level
        alert_counts = defaultdict(int)
        for alert in recent_alerts:
            alert_counts[f"{alert['alert_level']}_{alert['alert_type']}"] += 1
        
        # Get trend analysis
        trends = self.analyze_trends()
        
        return {
            'total_performance_samples': len(self.performance_history),
            'recent_alerts_count': len(recent_alerts),
            'alert_breakdown': dict(alert_counts),
            'performance_trends': trends,
            'threshold_config': {
                name: {
                    'warning': threshold.warning_threshold,
                    'critical': threshold.critical_threshold,
                    'enabled': threshold.enabled
                }
                for name, threshold in self.thresholds.items()
            }
        }


class RoutingOptimizer:
    """Generates routing optimization recommendations."""
    
    def __init__(self):
        self.optimization_history = deque(maxlen=1000)
        self.implementation_success_rate = defaultdict(float)
        self.strategy_effectiveness = defaultdict(list)
    
    def generate_recommendations(self, alerts: List[Dict[str, Any]], 
                               metrics: RoutingMetrics,
                               node_status: Dict[str, Any]) -> List[OptimizationRecommendation]:
        """Generate optimization recommendations based on alerts and metrics."""
        recommendations = []
        
        # Group alerts by optimization strategy
        strategy_alerts = defaultdict(list)
        for alert in alerts:
            strategy = alert.get('optimization_strategy')
            if strategy:
                strategy_alerts[strategy].append(alert)
        
        # Generate recommendations for each strategy
        for strategy, strategy_alerts_list in strategy_alerts.items():
            rec = self._generate_strategy_recommendation(
                OptimizationStrategy(strategy), strategy_alerts_list, metrics, node_status
            )
            if rec:
                recommendations.append(rec)
        
        # Additional proactive recommendations
        proactive_recs = self._generate_proactive_recommendations(metrics, node_status)
        recommendations.extend(proactive_recs)
        
        # Sort by priority (highest first)
        recommendations.sort(key=lambda r: r.priority, reverse=True)
        
        return recommendations
    
    def _generate_strategy_recommendation(self, strategy: OptimizationStrategy,
                                        alerts: List[Dict[str, Any]],
                                        metrics: RoutingMetrics,
                                        node_status: Dict[str, Any]) -> Optional[OptimizationRecommendation]:
        """Generate recommendation for a specific optimization strategy."""
        if not alerts:
            return None
        
        rec_id = str(uuid.uuid4())
        timestamp = datetime.now()
        
        if strategy == OptimizationStrategy.LOAD_REBALANCING:
            return OptimizationRecommendation(
                recommendation_id=rec_id,
                timestamp=timestamp,
                optimization_type=strategy,
                priority=8,
                title="Load Rebalancing Required",
                description=f"Detected uneven load distribution across nodes. "
                           f"{len(alerts)} alerts indicate the need for load rebalancing.",
                expected_improvement=0.25,  # 25% improvement expected
                implementation_effort="medium",
                risk_level="low",
                affected_nodes=list(node_status.keys()),
                affected_workloads=[WorkloadType.VIRAL_PREDICTION, WorkloadType.PATTERN_RECOGNITION],
                implementation_steps=[
                    "1. Analyze current load distribution across nodes",
                    "2. Identify overloaded and underutilized nodes",
                    "3. Adjust routing weights and strategies",
                    "4. Monitor load distribution for 30 minutes",
                    "5. Fine-tune based on performance metrics"
                ],
                success_metrics=[
                    "Node utilization variance < 20%",
                    "Average response time improvement > 15%",
                    "No capacity exhaustion alerts for 1 hour"
                ],
                estimated_cost_impact=0.0,
                approval_required=False
            )
        
        elif strategy == OptimizationStrategy.CAPACITY_SCALING:
            return OptimizationRecommendation(
                recommendation_id=rec_id,
                timestamp=timestamp,
                optimization_type=strategy,
                priority=9,
                title="Capacity Scaling Needed",
                description=f"System capacity is approaching limits. "
                           f"Throughput has dropped to {metrics.throughput:.1f} req/sec.",
                expected_improvement=0.4,  # 40% improvement expected
                implementation_effort="high",
                risk_level="medium",
                affected_nodes=[],
                affected_workloads=list(WorkloadType),
                implementation_steps=[
                    "1. Analyze capacity utilization patterns",
                    "2. Identify peak usage hours and workload types",
                    "3. Plan additional node deployment",
                    "4. Deploy and configure new nodes",
                    "5. Update routing configuration",
                    "6. Monitor system performance and stability"
                ],
                success_metrics=[
                    "Throughput increase > 30%",
                    "P95 response time < 2 seconds",
                    "No capacity exhaustion alerts for 24 hours"
                ],
                estimated_cost_impact=1000.0,  # Additional infrastructure cost
                approval_required=True
            )
        
        elif strategy == OptimizationStrategy.STRATEGY_ADJUSTMENT:
            return OptimizationRecommendation(
                recommendation_id=rec_id,
                timestamp=timestamp,
                optimization_type=strategy,
                priority=6,
                title="Routing Strategy Optimization",
                description=f"Current routing strategy may not be optimal. "
                           f"High routing latency detected: {metrics.average_routing_time*1000:.1f}ms.",
                expected_improvement=0.2,  # 20% improvement expected
                implementation_effort="low",
                risk_level="low",
                affected_nodes=list(node_status.keys()),
                affected_workloads=[WorkloadType.VIRAL_PREDICTION, WorkloadType.ML_INFERENCE],
                implementation_steps=[
                    "1. Analyze current routing strategy effectiveness",
                    "2. Test alternative routing algorithms",
                    "3. Implement hybrid routing approach",
                    "4. A/B test new strategy with 20% traffic",
                    "5. Full rollout if metrics improve"
                ],
                success_metrics=[
                    "Routing latency < 50ms",
                    "Success rate > 98%",
                    "No routing failure alerts for 2 hours"
                ],
                estimated_cost_impact=0.0,
                approval_required=False
            )
        
        elif strategy == OptimizationStrategy.NODE_HEALTH_RECOVERY:
            unhealthy_nodes = [
                node_id for node_id, status in node_status.items()
                if status.get('status') != 'healthy'
            ]
            
            return OptimizationRecommendation(
                recommendation_id=rec_id,
                timestamp=timestamp,
                optimization_type=strategy,
                priority=10,
                title="Node Health Recovery Required",
                description=f"Detected {len(unhealthy_nodes)} unhealthy nodes affecting system reliability. "
                           f"Success rate has dropped to {metrics.successful_routes/(metrics.successful_routes + metrics.failed_routes)*100:.1f}%.",
                expected_improvement=0.3,  # 30% improvement expected
                implementation_effort="medium",
                risk_level="high",
                affected_nodes=unhealthy_nodes,
                affected_workloads=list(WorkloadType),
                implementation_steps=[
                    "1. Identify root cause of node health issues",
                    "2. Isolate unhealthy nodes from traffic",
                    "3. Perform health recovery procedures",
                    "4. Gradual traffic restoration with monitoring",
                    "5. Implement preventive measures"
                ],
                success_metrics=[
                    "All nodes healthy status",
                    "Success rate > 99%",
                    "No node health alerts for 4 hours"
                ],
                estimated_cost_impact=-100.0,  # Cost savings from fixing issues
                approval_required=False
            )
        
        return None
    
    def _generate_proactive_recommendations(self, metrics: RoutingMetrics,
                                          node_status: Dict[str, Any]) -> List[OptimizationRecommendation]:
        """Generate proactive optimization recommendations."""
        recommendations = []
        
        # Check for workload imbalance
        if metrics.workload_distribution:
            workload_values = list(metrics.workload_distribution.values())
            if len(workload_values) > 1:
                cv = statistics.stdev(workload_values) / max(statistics.mean(workload_values), 1)
                if cv > 0.5:  # High coefficient of variation indicates imbalance
                    recommendations.append(OptimizationRecommendation(
                        recommendation_id=str(uuid.uuid4()),
                        timestamp=datetime.now(),
                        optimization_type=OptimizationStrategy.WORKLOAD_REDISTRIBUTION,
                        priority=5,
                        title="Workload Distribution Optimization",
                        description="Workload distribution is uneven across different AI operations. "
                                   "Consider optimizing workload routing for better balance.",
                        expected_improvement=0.15,
                        implementation_effort="medium",
                        risk_level="low",
                        affected_nodes=list(node_status.keys()),
                        affected_workloads=list(WorkloadType),
                        implementation_steps=[
                            "1. Analyze workload distribution patterns",
                            "2. Identify workload types causing imbalance",
                            "3. Adjust workload-specific routing policies",
                            "4. Monitor distribution for 1 hour",
                            "5. Fine-tune routing weights"
                        ],
                        success_metrics=[
                            "Workload distribution CV < 0.3",
                            "Improved resource utilization",
                            "Stable performance across workload types"
                        ],
                        estimated_cost_impact=0.0,
                        approval_required=False
                    ))
        
        # Check for cache optimization opportunity
        if metrics.throughput > 0 and metrics.average_response_time > 1.0:
            recommendations.append(OptimizationRecommendation(
                recommendation_id=str(uuid.uuid4()),
                timestamp=datetime.now(),
                optimization_type=OptimizationStrategy.CACHE_OPTIMIZATION,
                priority=4,
                title="Cache Optimization Opportunity",
                description=f"Response times averaging {metrics.average_response_time:.2f}s suggest "
                           "cache optimization could provide significant improvements.",
                expected_improvement=0.3,
                implementation_effort="medium",
                risk_level="low",
                affected_nodes=list(node_status.keys()),
                affected_workloads=[WorkloadType.VIRAL_PREDICTION, WorkloadType.PATTERN_RECOGNITION],
                implementation_steps=[
                    "1. Analyze cache hit rates and patterns",
                    "2. Identify frequently requested content",
                    "3. Optimize cache warming strategies",
                    "4. Implement intelligent cache policies",
                    "5. Monitor cache performance improvements"
                ],
                success_metrics=[
                    "Cache hit rate > 80%",
                    "Average response time < 1 second",
                    "Reduced backend load"
                ],
                estimated_cost_impact=0.0,
                approval_required=False
            ))
        
        return recommendations
    
    def track_implementation(self, recommendation_id: str, success: bool, 
                           improvement_achieved: float):
        """Track the success of recommendation implementations."""
        self.optimization_history.append({
            'recommendation_id': recommendation_id,
            'timestamp': datetime.now(),
            'success': success,
            'improvement_achieved': improvement_achieved
        })
        
        # Update success rates for strategy types
        for entry in self.optimization_history:
            if entry['recommendation_id'] == recommendation_id:
                # This would need to be linked to the original recommendation
                # For now, we'll track general success
                break
    
    def get_optimization_insights(self) -> Dict[str, Any]:
        """Get insights about optimization effectiveness."""
        if not self.optimization_history:
            return {}
        
        recent_optimizations = [
            opt for opt in self.optimization_history
            if (datetime.now() - opt['timestamp']).total_seconds() < 86400  # 24 hours
        ]
        
        success_rate = sum(1 for opt in recent_optimizations if opt['success']) / max(len(recent_optimizations), 1)
        
        avg_improvement = statistics.mean([
            opt['improvement_achieved'] for opt in recent_optimizations
            if opt['success']
        ]) if recent_optimizations else 0.0
        
        return {
            'total_optimizations': len(self.optimization_history),
            'recent_optimizations': len(recent_optimizations),
            'success_rate': success_rate,
            'average_improvement': avg_improvement,
            'optimization_trends': "improving" if success_rate > 0.8 else "needs_attention"
        }


class RoutingPerformanceMonitor:
    """Main routing performance monitoring and optimization system."""
    
    def __init__(self, db_path: str = "routing_performance.db"):
        self.db_path = db_path
        self.analyzer = PerformanceAnalyzer()
        self.optimizer = RoutingOptimizer()
        self.performance_reports = deque(maxlen=1000)
        self.active_recommendations = {}
        self.monitoring_enabled = True
        self.lock = threading.Lock()
        
        # Initialize database
        self._init_database()
        
        # Monitoring thread
        self.monitoring_thread = None
        self.running = False
    
    def _init_database(self):
        """Initialize performance monitoring database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Performance reports table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS performance_reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP NOT NULL,
                    total_requests INTEGER,
                    success_rate REAL,
                    average_response_time REAL,
                    p95_response_time REAL,
                    throughput REAL,
                    sla_compliance REAL,
                    active_alerts INTEGER,
                    recommendations_count INTEGER,
                    report_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Optimization recommendations table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS optimization_recommendations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recommendation_id TEXT UNIQUE NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    optimization_type TEXT NOT NULL,
                    priority INTEGER,
                    title TEXT NOT NULL,
                    description TEXT,
                    expected_improvement REAL,
                    implementation_effort TEXT,
                    risk_level TEXT,
                    status TEXT DEFAULT 'pending',
                    implemented_at TIMESTAMP,
                    success BOOLEAN,
                    actual_improvement REAL,
                    recommendation_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
    
    def start_monitoring(self, interval: int = 60):
        """Start performance monitoring."""
        self.running = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop, args=(interval,), daemon=True
        )
        self.monitoring_thread.start()
        logger.info(f"Routing performance monitoring started (interval: {interval}s)")
    
    def stop_monitoring(self):
        """Stop performance monitoring."""
        self.running = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        logger.info("Routing performance monitoring stopped")
    
    def analyze_routing_performance(self, metrics: RoutingMetrics,
                                  node_status: Dict[str, Any]) -> RoutingPerformanceReport:
        """Analyze routing performance and generate report."""
        with self.lock:
            # Analyze performance and generate alerts
            alerts = self.analyzer.analyze_performance(metrics)
            
            # Generate optimization recommendations
            recommendations = self.optimizer.generate_recommendations(
                alerts, metrics, node_status
            )
            
            # Update active recommendations
            for rec in recommendations:
                self.active_recommendations[rec.recommendation_id] = rec
            
            # Calculate SLA compliance
            sla_compliance = self._calculate_sla_compliance(metrics)
            
            # Generate performance trends
            trends = self.analyzer.analyze_trends()
            
            # Calculate cost analysis
            cost_analysis = self._calculate_cost_analysis(metrics, node_status)
            
            # Generate capacity forecast
            capacity_forecast = self._generate_capacity_forecast(metrics)
            
            # Create comprehensive report
            report = RoutingPerformanceReport(
                timestamp=datetime.now(),
                total_requests=metrics.total_requests,
                successful_routes=metrics.successful_routes,
                failed_routes=metrics.failed_routes,
                success_rate=metrics.successful_routes / max(metrics.total_requests, 1),
                average_routing_time=metrics.average_routing_time,
                average_response_time=metrics.average_response_time,
                p50_response_time=metrics.average_response_time,  # Approximation
                p95_response_time=metrics.p95_response_time,
                p99_response_time=metrics.p99_response_time,
                throughput=metrics.throughput,
                node_utilization=metrics.node_utilization,
                workload_distribution={k.value if hasattr(k, 'value') else str(k): v 
                                     for k, v in metrics.workload_distribution.items()},
                strategy_effectiveness={k.value if hasattr(k, 'value') else str(k): v 
                                     for k, v in metrics.strategy_effectiveness.items()},
                sla_compliance=sla_compliance,
                active_alerts=[asdict(alert) if hasattr(alert, '__dict__') else alert for alert in alerts],
                optimization_recommendations=[rec.title for rec in recommendations],
                performance_trends=trends,
                cost_analysis=cost_analysis,
                capacity_forecast=capacity_forecast
            )
            
            # Store report
            self.performance_reports.append(report)
            self._store_performance_report(report)
            
            # Store recommendations
            for rec in recommendations:
                self._store_recommendation(rec)
            
            return report
    
    def _calculate_sla_compliance(self, metrics: RoutingMetrics) -> Dict[str, float]:
        """Calculate SLA compliance metrics."""
        sla_targets = {
            'response_time_2s': 2.0,
            'response_time_5s': 5.0,
            'availability': 0.99,
            'throughput_min': 10.0
        }
        
        compliance = {}
        
        # Response time SLAs
        if metrics.p95_response_time <= sla_targets['response_time_2s']:
            compliance['response_time_2s'] = 1.0
        elif metrics.p95_response_time <= sla_targets['response_time_5s']:
            compliance['response_time_2s'] = 0.8
        else:
            compliance['response_time_2s'] = 0.5
        
        # Availability SLA
        total_requests = metrics.successful_routes + metrics.failed_routes
        availability = metrics.successful_routes / max(total_requests, 1)
        compliance['availability'] = min(availability / sla_targets['availability'], 1.0)
        
        # Throughput SLA
        compliance['throughput'] = min(metrics.throughput / sla_targets['throughput_min'], 1.0)
        
        # Overall SLA compliance
        compliance['overall'] = statistics.mean(compliance.values())
        
        return compliance
    
    def _calculate_cost_analysis(self, metrics: RoutingMetrics,
                               node_status: Dict[str, Any]) -> Dict[str, float]:
        """Calculate cost analysis metrics."""
        # This would integrate with actual cost data
        # For now, provide estimated analysis
        
        estimated_hourly_cost = len(node_status) * 2.0  # $2/hour per node
        cost_per_request = estimated_hourly_cost / max(metrics.throughput * 3600, 1)
        
        return {
            'estimated_hourly_cost': estimated_hourly_cost,
            'cost_per_request': cost_per_request,
            'cost_efficiency_score': min(1.0 / max(cost_per_request, 0.001), 10.0),
            'optimization_potential': 0.2 if cost_per_request > 0.01 else 0.05
        }
    
    def _generate_capacity_forecast(self, metrics: RoutingMetrics) -> Dict[str, Any]:
        """Generate capacity forecast based on current trends."""
        # Simple linear projection
        current_throughput = metrics.throughput
        
        forecast = {
            'current_capacity_utilization': min(current_throughput / 100.0, 1.0),
            'projected_1h': current_throughput * 1.1,  # 10% growth
            'projected_24h': current_throughput * 1.2,  # 20% growth
            'capacity_exhaustion_risk': 'low' if current_throughput < 50 else 'medium',
            'recommended_scaling_time': '2-4 hours' if current_throughput > 80 else '1-2 weeks'
        }
        
        return forecast
    
    def _store_performance_report(self, report: RoutingPerformanceReport):
        """Store performance report in database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO performance_reports 
                (timestamp, total_requests, success_rate, average_response_time,
                 p95_response_time, throughput, sla_compliance, active_alerts,
                 recommendations_count, report_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                report.timestamp,
                report.total_requests,
                report.success_rate,
                report.average_response_time,
                report.p95_response_time,
                report.throughput,
                report.sla_compliance.get('overall', 0.0),
                len(report.active_alerts),
                len(report.optimization_recommendations),
                json.dumps(asdict(report), default=str)
            ))
            conn.commit()
    
    def _store_recommendation(self, recommendation: OptimizationRecommendation):
        """Store optimization recommendation in database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO optimization_recommendations 
                (recommendation_id, timestamp, optimization_type, priority,
                 title, description, expected_improvement, implementation_effort,
                 risk_level, recommendation_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                recommendation.recommendation_id,
                recommendation.timestamp,
                recommendation.optimization_type.value,
                recommendation.priority,
                recommendation.title,
                recommendation.description,
                recommendation.expected_improvement,
                recommendation.implementation_effort,
                recommendation.risk_level,
                json.dumps(asdict(recommendation), default=str)
            ))
            conn.commit()
    
    def implement_recommendation(self, recommendation_id: str) -> bool:
        """Mark a recommendation as implemented."""
        if recommendation_id not in self.active_recommendations:
            return False
        
        recommendation = self.active_recommendations[recommendation_id]
        
        # Update database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE optimization_recommendations 
                SET status = 'implemented', implemented_at = ?
                WHERE recommendation_id = ?
            """, (datetime.now(), recommendation_id))
            conn.commit()
        
        logger.info(f"Marked recommendation {recommendation_id} as implemented")
        return True
    
    def get_monitoring_dashboard(self) -> Dict[str, Any]:
        """Get comprehensive monitoring dashboard data."""
        if not self.performance_reports:
            return {}
        
        latest_report = self.performance_reports[-1]
        
        # Calculate recent trends
        recent_reports = list(self.performance_reports)[-10:]
        
        trends = {}
        if len(recent_reports) > 1:
            # Response time trend
            response_times = [r.average_response_time for r in recent_reports]
            trends['response_time'] = 'improving' if response_times[-1] < response_times[0] else 'degrading'
            
            # Throughput trend
            throughputs = [r.throughput for r in recent_reports]
            trends['throughput'] = 'increasing' if throughputs[-1] > throughputs[0] else 'decreasing'
            
            # Success rate trend
            success_rates = [r.success_rate for r in recent_reports]
            trends['success_rate'] = 'improving' if success_rates[-1] > success_rates[0] else 'degrading'
        
        # Active recommendations summary
        active_recs = list(self.active_recommendations.values())
        rec_summary = {
            'total': len(active_recs),
            'high_priority': len([r for r in active_recs if r.priority >= 8]),
            'medium_priority': len([r for r in active_recs if 5 <= r.priority < 8]),
            'low_priority': len([r for r in active_recs if r.priority < 5])
        }
        
        return {
            'timestamp': datetime.now(),
            'system_health': {
                'overall_status': 'healthy' if latest_report.success_rate > 0.95 else 'degraded',
                'success_rate': latest_report.success_rate,
                'average_response_time': latest_report.average_response_time,
                'p95_response_time': latest_report.p95_response_time,
                'throughput': latest_report.throughput,
                'sla_compliance': latest_report.sla_compliance.get('overall', 0.0)
            },
            'performance_trends': trends,
            'active_alerts': len(latest_report.active_alerts),
            'critical_alerts': len([a for a in latest_report.active_alerts 
                                  if a.get('alert_level') == 'critical']),
            'recommendations': rec_summary,
            'node_utilization': latest_report.node_utilization,
            'capacity_forecast': latest_report.capacity_forecast,
            'cost_analysis': latest_report.cost_analysis,
            'monitoring_status': {
                'enabled': self.monitoring_enabled,
                'running': self.running,
                'total_reports': len(self.performance_reports),
                'analyzer_insights': self.analyzer.get_performance_summary(),
                'optimizer_insights': self.optimizer.get_optimization_insights()
            }
        }
    
    def _monitoring_loop(self, interval: int):
        """Background monitoring loop."""
        while self.running:
            try:
                # This would be called with actual metrics from the router
                # For now, we'll just maintain the monitoring state
                time.sleep(interval)
            except Exception as e:
                logger.error(f"Error in performance monitoring loop: {e}")
                time.sleep(5)


# Example usage and testing
if __name__ == "__main__":
    # Create performance monitor
    monitor = RoutingPerformanceMonitor()
    monitor.start_monitoring(interval=30)
    
    # Simulate performance monitoring
    from .intelligent_request_router import RoutingMetrics
    
    # Create sample metrics
    sample_metrics = RoutingMetrics(
        timestamp=datetime.now(),
        total_requests=1000,
        successful_routes=950,
        failed_routes=50,
        average_routing_time=0.05,
        average_response_time=1.2,
        throughput=25.0,
        node_utilization={'node-1': 0.7, 'node-2': 0.6, 'node-3': 0.8},
        strategy_effectiveness={RoutingStrategy.WORKLOAD_AWARE: 0.9},
        workload_distribution={WorkloadType.VIRAL_PREDICTION: 400, WorkloadType.CONTENT_MODERATION: 300},
        error_rate=0.05,
        p95_response_time=2.1,
        p99_response_time=3.2
    )
    
    node_status = {
        'node-1': {'status': 'healthy', 'connections': 25},
        'node-2': {'status': 'healthy', 'connections': 30},
        'node-3': {'status': 'degraded', 'connections': 45}
    }
    
    # Analyze performance
    report = monitor.analyze_routing_performance(sample_metrics, node_status)
    
    print("Performance Analysis Report:")
    print(f"Success Rate: {report.success_rate:.2%}")
    print(f"Average Response Time: {report.average_response_time:.2f}s")
    print(f"P95 Response Time: {report.p95_response_time:.2f}s")
    print(f"Throughput: {report.throughput:.1f} req/s")
    print(f"SLA Compliance: {report.sla_compliance.get('overall', 0):.2%}")
    print(f"Active Alerts: {len(report.active_alerts)}")
    print(f"Optimization Recommendations: {len(report.optimization_recommendations)}")
    
    print("\nOptimization Recommendations:")
    for rec in report.optimization_recommendations:
        print(f"- {rec}")
    
    # Get dashboard data
    dashboard = monitor.get_monitoring_dashboard()
    print("\nMonitoring Dashboard:")
    print(json.dumps(dashboard, indent=2, default=str))
    
    monitor.stop_monitoring()