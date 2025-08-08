"""
Intelligent Request Router for AI Workloads - Checkpoint 15.4.2
================================================================

Implements smart load balancing for AI operations with workload-aware request routing,
capacity-based optimization, and comprehensive routing performance monitoring.
This system intelligently distributes AI requests across available resources to
optimize performance, reduce latency, and ensure optimal resource utilization.
"""

import asyncio
import logging
import time
import random
import statistics
from typing import Dict, Any, Optional, List, Tuple, Set, Callable, Union
from dataclasses import dataclass, field, asdict
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict, deque
import threading
import json
import sqlite3
import uuid
import psutil
import numpy as np
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


class RoutingStrategy(Enum):
    """Request routing strategies."""
    ROUND_ROBIN = "round_robin"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    LEAST_RESPONSE_TIME = "least_response_time"
    RESOURCE_AWARE = "resource_aware"
    WORKLOAD_AWARE = "workload_aware"
    MACHINE_LEARNING = "machine_learning"
    HYBRID = "hybrid"


class WorkloadType(Enum):
    """Types of AI workloads."""
    VIRAL_PREDICTION = "viral_prediction"
    CONTENT_MODERATION = "content_moderation"
    PATTERN_RECOGNITION = "pattern_recognition"
    VIDEO_PROCESSING = "video_processing"
    ML_INFERENCE = "ml_inference"
    BATCH_PROCESSING = "batch_processing"
    ADAPTIVE_LEARNING = "adaptive_learning"
    REAL_TIME_ANALYSIS = "real_time_analysis"


class NodeStatus(Enum):
    """Status of routing nodes."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    OVERLOADED = "overloaded"
    MAINTENANCE = "maintenance"
    OFFLINE = "offline"


class LoadBalancingAlgorithm(Enum):
    """Load balancing algorithms."""
    ROUND_ROBIN = "round_robin"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    LEAST_CONNECTIONS = "least_connections"
    LEAST_RESPONSE_TIME = "least_response_time"
    IP_HASH = "ip_hash"
    CONSISTENT_HASH = "consistent_hash"
    RANDOM = "random"
    CAPACITY_WEIGHTED = "capacity_weighted"


@dataclass
class RoutingNode:
    """Represents a processing node for AI operations."""
    node_id: str
    host: str
    port: int
    capabilities: Set[WorkloadType]
    weight: float = 1.0
    max_connections: int = 100
    current_connections: int = 0
    average_response_time: float = 0.0
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    gpu_usage: float = 0.0
    disk_usage: float = 0.0
    network_usage: float = 0.0
    status: NodeStatus = NodeStatus.HEALTHY
    last_health_check: datetime = field(default_factory=datetime.now)
    success_rate: float = 1.0
    error_count: int = 0
    total_requests: int = 0
    queue_depth: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RoutingRequest:
    """Represents a routing request."""
    request_id: str
    workload_type: WorkloadType
    priority: int = 5  # 1-10 scale
    estimated_duration: float = 1.0  # seconds
    resource_requirements: Dict[str, float] = field(default_factory=dict)
    client_id: str = ""
    client_ip: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RoutingDecision:
    """Represents a routing decision."""
    request_id: str
    selected_node: str
    decision_time: datetime
    confidence_score: float
    routing_strategy: RoutingStrategy
    factors_considered: Dict[str, float]
    alternative_nodes: List[str]
    predicted_response_time: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RoutingMetrics:
    """Routing performance metrics."""
    timestamp: datetime
    total_requests: int
    successful_routes: int
    failed_routes: int
    average_routing_time: float
    average_response_time: float
    throughput: float  # requests per second
    node_utilization: Dict[str, float]
    strategy_effectiveness: Dict[RoutingStrategy, float]
    workload_distribution: Dict[WorkloadType, int]
    error_rate: float
    p95_response_time: float
    p99_response_time: float


class RoutingDatabase:
    """Database for routing metrics and decisions."""
    
    def __init__(self, db_path: str = "ai_routing.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize routing database tables."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Routing decisions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS routing_decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id TEXT NOT NULL,
                    selected_node TEXT NOT NULL,
                    decision_time TIMESTAMP NOT NULL,
                    confidence_score REAL NOT NULL,
                    routing_strategy TEXT NOT NULL,
                    factors_considered TEXT,
                    alternative_nodes TEXT,
                    predicted_response_time REAL,
                    actual_response_time REAL,
                    success BOOLEAN,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Node metrics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS node_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    node_id TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    cpu_usage REAL,
                    memory_usage REAL,
                    gpu_usage REAL,
                    disk_usage REAL,
                    network_usage REAL,
                    response_time REAL,
                    success_rate REAL,
                    queue_depth INTEGER,
                    connections INTEGER,
                    status TEXT,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Routing metrics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS routing_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP NOT NULL,
                    total_requests INTEGER,
                    successful_routes INTEGER,
                    failed_routes INTEGER,
                    average_routing_time REAL,
                    average_response_time REAL,
                    throughput REAL,
                    error_rate REAL,
                    p95_response_time REAL,
                    p99_response_time REAL,
                    node_utilization TEXT,
                    strategy_effectiveness TEXT,
                    workload_distribution TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Workload patterns table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS workload_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    workload_type TEXT NOT NULL,
                    hour_of_day INTEGER,
                    day_of_week INTEGER,
                    average_requests REAL,
                    peak_requests REAL,
                    average_duration REAL,
                    resource_requirements TEXT,
                    seasonal_factor REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
    
    def record_routing_decision(self, decision: RoutingDecision, 
                              actual_response_time: Optional[float] = None,
                              success: Optional[bool] = None):
        """Record a routing decision."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO routing_decisions 
                (request_id, selected_node, decision_time, confidence_score,
                 routing_strategy, factors_considered, alternative_nodes,
                 predicted_response_time, actual_response_time, success, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                decision.request_id,
                decision.selected_node,
                decision.decision_time,
                decision.confidence_score,
                decision.routing_strategy.value,
                json.dumps(decision.factors_considered),
                json.dumps(decision.alternative_nodes),
                decision.predicted_response_time,
                actual_response_time,
                success,
                json.dumps(decision.metadata)
            ))
            conn.commit()
    
    def record_node_metrics(self, node: RoutingNode):
        """Record node performance metrics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO node_metrics 
                (node_id, timestamp, cpu_usage, memory_usage, gpu_usage,
                 disk_usage, network_usage, response_time, success_rate,
                 queue_depth, connections, status, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                node.node_id,
                datetime.now(),
                node.cpu_usage,
                node.memory_usage,
                node.gpu_usage,
                node.disk_usage,
                node.network_usage,
                node.average_response_time,
                node.success_rate,
                node.queue_depth,
                node.current_connections,
                node.status.value,
                json.dumps(node.metadata)
            ))
            conn.commit()
    
    def record_routing_metrics(self, metrics: RoutingMetrics):
        """Record overall routing metrics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO routing_metrics 
                (timestamp, total_requests, successful_routes, failed_routes,
                 average_routing_time, average_response_time, throughput,
                 error_rate, p95_response_time, p99_response_time,
                 node_utilization, strategy_effectiveness, workload_distribution)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metrics.timestamp,
                metrics.total_requests,
                metrics.successful_routes,
                metrics.failed_routes,
                metrics.average_routing_time,
                metrics.average_response_time,
                metrics.throughput,
                metrics.error_rate,
                metrics.p95_response_time,
                metrics.p99_response_time,
                json.dumps(metrics.node_utilization),
                json.dumps({k.value: v for k, v in metrics.strategy_effectiveness.items()}),
                json.dumps({k.value: v for k, v in metrics.workload_distribution.items()})
            ))
            conn.commit()
    
    def get_routing_history(self, limit: int = 1000) -> List[Dict[str, Any]]:
        """Get routing decision history."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM routing_decisions 
                ORDER BY created_at DESC LIMIT ?
            """, (limit,))
            
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    def get_node_performance_history(self, node_id: str, 
                                   hours: int = 24) -> List[Dict[str, Any]]:
        """Get node performance history."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM node_metrics 
                WHERE node_id = ? AND timestamp > datetime('now', '-{} hours')
                ORDER BY timestamp DESC
            """.format(hours), (node_id,))
            
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]


class LoadBalancer:
    """Advanced load balancing algorithms."""
    
    def __init__(self):
        self.round_robin_index = 0
        self.connection_counts = defaultdict(int)
        self.response_time_history = defaultdict(lambda: deque(maxlen=100))
    
    def round_robin(self, nodes: List[RoutingNode]) -> Optional[RoutingNode]:
        """Simple round-robin load balancing."""
        if not nodes:
            return None
        
        healthy_nodes = [n for n in nodes if n.status == NodeStatus.HEALTHY]
        if not healthy_nodes:
            return None
        
        node = healthy_nodes[self.round_robin_index % len(healthy_nodes)]
        self.round_robin_index += 1
        return node
    
    def weighted_round_robin(self, nodes: List[RoutingNode]) -> Optional[RoutingNode]:
        """Weighted round-robin based on node weights."""
        if not nodes:
            return None
        
        healthy_nodes = [n for n in nodes if n.status == NodeStatus.HEALTHY]
        if not healthy_nodes:
            return None
        
        weights = [n.weight for n in healthy_nodes]
        total_weight = sum(weights)
        
        if total_weight == 0:
            return self.round_robin(healthy_nodes)
        
        # Weighted random selection
        r = random.uniform(0, total_weight)
        cumulative = 0
        
        for node, weight in zip(healthy_nodes, weights):
            cumulative += weight
            if r <= cumulative:
                return node
        
        return healthy_nodes[-1]  # Fallback
    
    def least_connections(self, nodes: List[RoutingNode]) -> Optional[RoutingNode]:
        """Least connections load balancing."""
        if not nodes:
            return None
        
        healthy_nodes = [n for n in nodes if n.status == NodeStatus.HEALTHY]
        if not healthy_nodes:
            return None
        
        return min(healthy_nodes, key=lambda n: n.current_connections)
    
    def least_response_time(self, nodes: List[RoutingNode]) -> Optional[RoutingNode]:
        """Least response time load balancing."""
        if not nodes:
            return None
        
        healthy_nodes = [n for n in nodes if n.status == NodeStatus.HEALTHY]
        if not healthy_nodes:
            return None
        
        return min(healthy_nodes, key=lambda n: n.average_response_time)
    
    def capacity_weighted(self, nodes: List[RoutingNode], 
                         request: RoutingRequest) -> Optional[RoutingNode]:
        """Capacity-weighted load balancing."""
        if not nodes:
            return None
        
        healthy_nodes = [n for n in nodes if n.status == NodeStatus.HEALTHY]
        if not healthy_nodes:
            return None
        
        def capacity_score(node: RoutingNode) -> float:
            """Calculate capacity score for node."""
            # Resource utilization factor (lower is better)
            resource_factor = 1.0 - (
                node.cpu_usage * 0.3 +
                node.memory_usage * 0.3 +
                node.gpu_usage * 0.2 +
                node.disk_usage * 0.1 +
                node.network_usage * 0.1
            )
            
            # Connection load factor (lower is better)
            connection_factor = 1.0 - (node.current_connections / max(node.max_connections, 1))
            
            # Response time factor (lower is better)
            response_factor = 1.0 / max(node.average_response_time, 0.001)
            
            # Success rate factor
            success_factor = node.success_rate
            
            # Queue depth factor (lower is better)
            queue_factor = 1.0 / max(node.queue_depth + 1, 1)
            
            # Weight factor
            weight_factor = node.weight
            
            return (resource_factor * 0.25 + 
                   connection_factor * 0.2 + 
                   response_factor * 0.2 + 
                   success_factor * 0.15 + 
                   queue_factor * 0.1 + 
                   weight_factor * 0.1)
        
        return max(healthy_nodes, key=capacity_score)
    
    def workload_aware(self, nodes: List[RoutingNode], 
                      request: RoutingRequest) -> Optional[RoutingNode]:
        """Workload-aware routing based on capabilities and current load."""
        if not nodes:
            return None
        
        # Filter nodes that can handle this workload type
        capable_nodes = [
            n for n in nodes 
            if (n.status == NodeStatus.HEALTHY and 
                request.workload_type in n.capabilities)
        ]
        
        if not capable_nodes:
            # Fallback to any healthy node
            capable_nodes = [n for n in nodes if n.status == NodeStatus.HEALTHY]
        
        if not capable_nodes:
            return None
        
        def workload_score(node: RoutingNode) -> float:
            """Calculate workload suitability score."""
            # Capability match bonus
            capability_bonus = 1.2 if request.workload_type in node.capabilities else 1.0
            
            # Resource availability
            resource_availability = 1.0 - (
                node.cpu_usage * 0.3 +
                node.memory_usage * 0.3 +
                node.gpu_usage * 0.4  # GPU more important for AI workloads
            )
            
            # Queue depth consideration
            queue_penalty = 1.0 / max(node.queue_depth + 1, 1)
            
            # Historical performance for this workload type
            performance_bonus = node.success_rate
            
            return capability_bonus * resource_availability * queue_penalty * performance_bonus
        
        return max(capable_nodes, key=workload_score)


class RoutingOptimizer:
    """ML-based routing optimization."""
    
    def __init__(self):
        self.feature_history = deque(maxlen=10000)
        self.performance_history = deque(maxlen=10000)
        self.learning_enabled = True
    
    def extract_features(self, nodes: List[RoutingNode], 
                        request: RoutingRequest) -> Dict[str, float]:
        """Extract features for ML prediction."""
        if not nodes:
            return {}
        
        # Node features
        avg_cpu = statistics.mean(n.cpu_usage for n in nodes)
        avg_memory = statistics.mean(n.memory_usage for n in nodes)
        avg_gpu = statistics.mean(n.gpu_usage for n in nodes)
        avg_response_time = statistics.mean(n.average_response_time for n in nodes)
        total_connections = sum(n.current_connections for n in nodes)
        healthy_nodes = len([n for n in nodes if n.status == NodeStatus.HEALTHY])
        
        # Request features
        hour_of_day = request.timestamp.hour
        day_of_week = request.timestamp.weekday()
        workload_complexity = request.estimated_duration
        priority = request.priority
        
        return {
            'avg_cpu_usage': avg_cpu,
            'avg_memory_usage': avg_memory,
            'avg_gpu_usage': avg_gpu,
            'avg_response_time': avg_response_time,
            'total_connections': total_connections,
            'healthy_nodes': healthy_nodes,
            'hour_of_day': hour_of_day,
            'day_of_week': day_of_week,
            'workload_complexity': workload_complexity,
            'priority': priority,
            'workload_type_viral': 1.0 if request.workload_type == WorkloadType.VIRAL_PREDICTION else 0.0,
            'workload_type_moderation': 1.0 if request.workload_type == WorkloadType.CONTENT_MODERATION else 0.0,
            'workload_type_pattern': 1.0 if request.workload_type == WorkloadType.PATTERN_RECOGNITION else 0.0,
            'workload_type_video': 1.0 if request.workload_type == WorkloadType.VIDEO_PROCESSING else 0.0,
        }
    
    def predict_best_node(self, nodes: List[RoutingNode], 
                         request: RoutingRequest) -> Tuple[Optional[RoutingNode], float]:
        """Predict best node using simple heuristics (placeholder for ML)."""
        if not nodes:
            return None, 0.0
        
        features = self.extract_features(nodes, request)
        
        # Simple scoring function (to be replaced with ML model)
        def score_node(node: RoutingNode) -> float:
            score = 0.0
            
            # Resource utilization (lower is better)
            resource_score = 1.0 - (node.cpu_usage + node.memory_usage + node.gpu_usage) / 3.0
            score += resource_score * 0.3
            
            # Response time (lower is better)
            response_score = 1.0 / max(node.average_response_time, 0.001)
            score += min(response_score, 10.0) * 0.2
            
            # Success rate (higher is better)
            score += node.success_rate * 0.2
            
            # Queue depth (lower is better)
            queue_score = 1.0 / max(node.queue_depth + 1, 1)
            score += queue_score * 0.15
            
            # Connection load (lower is better)
            connection_score = 1.0 - (node.current_connections / max(node.max_connections, 1))
            score += connection_score * 0.15
            
            return score
        
        healthy_nodes = [n for n in nodes if n.status == NodeStatus.HEALTHY]
        if not healthy_nodes:
            return None, 0.0
        
        best_node = max(healthy_nodes, key=score_node)
        confidence = score_node(best_node) / max(sum(score_node(n) for n in healthy_nodes), 0.001)
        
        return best_node, min(confidence, 1.0)
    
    def record_performance(self, features: Dict[str, float], 
                          selected_node: str, performance: float):
        """Record performance for learning."""
        if self.learning_enabled:
            self.feature_history.append(features)
            self.performance_history.append(performance)
    
    def get_routing_insights(self) -> Dict[str, Any]:
        """Get insights from routing history."""
        if len(self.performance_history) < 10:
            return {}
        
        return {
            'average_performance': statistics.mean(self.performance_history),
            'performance_std': statistics.stdev(self.performance_history),
            'total_samples': len(self.performance_history),
            'recent_trend': 'improving' if len(self.performance_history) > 20 and 
                          statistics.mean(list(self.performance_history)[-10:]) > 
                          statistics.mean(list(self.performance_history)[-20:-10]) else 'stable'
        }


class IntelligentRequestRouter:
    """Main intelligent request routing system."""
    
    def __init__(self, db_path: str = "ai_routing.db"):
        self.db = RoutingDatabase(db_path)
        self.load_balancer = LoadBalancer()
        self.optimizer = RoutingOptimizer()
        self.nodes: Dict[str, RoutingNode] = {}
        self.routing_strategy = RoutingStrategy.HYBRID
        self.routing_history = deque(maxlen=10000)
        self.performance_metrics = deque(maxlen=1000)
        self.lock = threading.Lock()
        
        # Performance tracking
        self.total_requests = 0
        self.successful_routes = 0
        self.failed_routes = 0
        self.routing_times = deque(maxlen=1000)
        self.response_times = deque(maxlen=1000)
        
        # Health monitoring
        self.health_check_interval = 30  # seconds
        self.health_check_thread = None
        self.running = False
    
    def start(self):
        """Start the routing system."""
        self.running = True
        self.health_check_thread = threading.Thread(target=self._health_check_loop, daemon=True)
        self.health_check_thread.start()
        logger.info("Intelligent request router started")
    
    def stop(self):
        """Stop the routing system."""
        self.running = False
        if self.health_check_thread:
            self.health_check_thread.join(timeout=5)
        logger.info("Intelligent request router stopped")
    
    def register_node(self, node: RoutingNode):
        """Register a new routing node."""
        with self.lock:
            self.nodes[node.node_id] = node
            logger.info(f"Registered routing node: {node.node_id}")
    
    def unregister_node(self, node_id: str):
        """Unregister a routing node."""
        with self.lock:
            if node_id in self.nodes:
                del self.nodes[node_id]
                logger.info(f"Unregistered routing node: {node_id}")
    
    def update_node_metrics(self, node_id: str, metrics: Dict[str, Any]):
        """Update node performance metrics."""
        with self.lock:
            if node_id in self.nodes:
                node = self.nodes[node_id]
                
                # Update metrics
                if 'cpu_usage' in metrics:
                    node.cpu_usage = metrics['cpu_usage']
                if 'memory_usage' in metrics:
                    node.memory_usage = metrics['memory_usage']
                if 'gpu_usage' in metrics:
                    node.gpu_usage = metrics['gpu_usage']
                if 'response_time' in metrics:
                    node.average_response_time = metrics['response_time']
                if 'success_rate' in metrics:
                    node.success_rate = metrics['success_rate']
                if 'connections' in metrics:
                    node.current_connections = metrics['connections']
                if 'queue_depth' in metrics:
                    node.queue_depth = metrics['queue_depth']
                
                # Update status based on metrics
                node.status = self._determine_node_status(node)
                node.last_health_check = datetime.now()
                
                # Record metrics
                self.db.record_node_metrics(node)
    
    def route_request(self, request: RoutingRequest) -> Optional[RoutingDecision]:
        """Route a request to the best available node."""
        start_time = time.time()
        
        with self.lock:
            available_nodes = list(self.nodes.values())
        
        if not available_nodes:
            self.failed_routes += 1
            return None
        
        # Select routing strategy
        strategy = self._select_strategy(request, available_nodes)
        
        # Route the request
        selected_node = None
        confidence = 0.0
        factors = {}
        
        try:
            if strategy == RoutingStrategy.ROUND_ROBIN:
                selected_node = self.load_balancer.round_robin(available_nodes)
                confidence = 0.7
                factors = {'algorithm': 'round_robin'}
                
            elif strategy == RoutingStrategy.WEIGHTED_ROUND_ROBIN:
                selected_node = self.load_balancer.weighted_round_robin(available_nodes)
                confidence = 0.75
                factors = {'algorithm': 'weighted_round_robin'}
                
            elif strategy == RoutingStrategy.LEAST_CONNECTIONS:
                selected_node = self.load_balancer.least_connections(available_nodes)
                confidence = 0.8
                factors = {'algorithm': 'least_connections'}
                
            elif strategy == RoutingStrategy.LEAST_RESPONSE_TIME:
                selected_node = self.load_balancer.least_response_time(available_nodes)
                confidence = 0.8
                factors = {'algorithm': 'least_response_time'}
                
            elif strategy == RoutingStrategy.RESOURCE_AWARE:
                selected_node = self.load_balancer.capacity_weighted(available_nodes, request)
                confidence = 0.85
                factors = {'algorithm': 'resource_aware'}
                
            elif strategy == RoutingStrategy.WORKLOAD_AWARE:
                selected_node = self.load_balancer.workload_aware(available_nodes, request)
                confidence = 0.9
                factors = {'algorithm': 'workload_aware'}
                
            elif strategy == RoutingStrategy.MACHINE_LEARNING:
                selected_node, confidence = self.optimizer.predict_best_node(available_nodes, request)
                factors = {'algorithm': 'machine_learning', 'ml_confidence': confidence}
                
            else:  # HYBRID
                # Use multiple strategies and pick the best
                candidates = []
                
                # Try workload-aware first
                wa_node = self.load_balancer.workload_aware(available_nodes, request)
                if wa_node:
                    candidates.append((wa_node, 0.9, 'workload_aware'))
                
                # Try capacity-weighted
                cw_node = self.load_balancer.capacity_weighted(available_nodes, request)
                if cw_node:
                    candidates.append((cw_node, 0.85, 'capacity_weighted'))
                
                # Try ML prediction
                ml_node, ml_conf = self.optimizer.predict_best_node(available_nodes, request)
                if ml_node:
                    candidates.append((ml_node, ml_conf, 'machine_learning'))
                
                # Select best candidate
                if candidates:
                    selected_node, confidence, best_algorithm = max(candidates, key=lambda x: x[1])
                    factors = {'algorithm': 'hybrid', 'best_strategy': best_algorithm}
                else:
                    # Fallback to round robin
                    selected_node = self.load_balancer.round_robin(available_nodes)
                    confidence = 0.7
                    factors = {'algorithm': 'hybrid_fallback'}
            
            routing_time = time.time() - start_time
            self.routing_times.append(routing_time)
            
            if selected_node:
                # Create routing decision
                decision = RoutingDecision(
                    request_id=request.request_id,
                    selected_node=selected_node.node_id,
                    decision_time=datetime.now(),
                    confidence_score=confidence,
                    routing_strategy=strategy,
                    factors_considered=factors,
                    alternative_nodes=[n.node_id for n in available_nodes 
                                    if n.node_id != selected_node.node_id][:3],
                    predicted_response_time=selected_node.average_response_time,
                    metadata={'routing_time': routing_time}
                )
                
                # Update node connection count
                with self.lock:
                    if selected_node.node_id in self.nodes:
                        self.nodes[selected_node.node_id].current_connections += 1
                
                # Record decision
                self.db.record_routing_decision(decision)
                self.routing_history.append(decision)
                self.successful_routes += 1
                
                logger.debug(f"Routed request {request.request_id} to node {selected_node.node_id} "
                           f"using {strategy.value} strategy (confidence: {confidence:.2f})")
                
                return decision
            
            else:
                self.failed_routes += 1
                logger.warning(f"Failed to route request {request.request_id}: no suitable node found")
                return None
                
        except Exception as e:
            self.failed_routes += 1
            logger.error(f"Error routing request {request.request_id}: {e}")
            return None
        
        finally:
            self.total_requests += 1
    
    def complete_request(self, request_id: str, node_id: str, 
                        response_time: float, success: bool):
        """Mark a request as completed and update metrics."""
        with self.lock:
            # Update node metrics
            if node_id in self.nodes:
                node = self.nodes[node_id]
                node.current_connections = max(0, node.current_connections - 1)
                
                # Update response time (exponential moving average)
                alpha = 0.1
                node.average_response_time = (
                    alpha * response_time + 
                    (1 - alpha) * node.average_response_time
                )
                
                # Update success rate
                node.total_requests += 1
                if not success:
                    node.error_count += 1
                node.success_rate = 1.0 - (node.error_count / max(node.total_requests, 1))
        
        # Record response time
        self.response_times.append(response_time)
        
        # Update routing decision in database
        try:
            # Find the routing decision
            for decision in reversed(self.routing_history):
                if decision.request_id == request_id:
                    self.db.record_routing_decision(decision, response_time, success)
                    
                    # Record performance for ML learning
                    if hasattr(self, 'last_features'):
                        performance_score = 1.0 / max(response_time, 0.001) if success else 0.0
                        self.optimizer.record_performance(
                            self.last_features, node_id, performance_score
                        )
                    break
        except Exception as e:
            logger.error(f"Error updating routing decision: {e}")
    
    def get_routing_status(self) -> Dict[str, Any]:
        """Get current routing system status."""
        with self.lock:
            nodes_status = {
                node_id: {
                    'status': node.status.value,
                    'connections': node.current_connections,
                    'cpu_usage': node.cpu_usage,
                    'memory_usage': node.memory_usage,
                    'gpu_usage': node.gpu_usage,
                    'response_time': node.average_response_time,
                    'success_rate': node.success_rate,
                    'queue_depth': node.queue_depth
                }
                for node_id, node in self.nodes.items()
            }
        
        # Calculate performance metrics
        total_requests = max(self.total_requests, 1)
        success_rate = self.successful_routes / total_requests
        error_rate = self.failed_routes / total_requests
        
        avg_routing_time = statistics.mean(self.routing_times) if self.routing_times else 0.0
        avg_response_time = statistics.mean(self.response_times) if self.response_times else 0.0
        
        # Calculate percentiles
        p95_response = np.percentile(list(self.response_times), 95) if self.response_times else 0.0
        p99_response = np.percentile(list(self.response_times), 99) if self.response_times else 0.0
        
        # Calculate throughput (requests per second)
        current_time = time.time()
        recent_requests = [
            decision for decision in self.routing_history
            if (current_time - decision.decision_time.timestamp()) < 60
        ]
        throughput = len(recent_requests) / 60.0
        
        return {
            'total_nodes': len(self.nodes),
            'healthy_nodes': len([n for n in self.nodes.values() if n.status == NodeStatus.HEALTHY]),
            'total_requests': self.total_requests,
            'successful_routes': self.successful_routes,
            'failed_routes': self.failed_routes,
            'success_rate': success_rate,
            'error_rate': error_rate,
            'average_routing_time': avg_routing_time,
            'average_response_time': avg_response_time,
            'p95_response_time': p95_response,
            'p99_response_time': p99_response,
            'throughput': throughput,
            'routing_strategy': self.routing_strategy.value,
            'nodes': nodes_status,
            'optimization_insights': self.optimizer.get_routing_insights()
        }
    
    def get_routing_metrics(self) -> RoutingMetrics:
        """Get comprehensive routing metrics."""
        status = self.get_routing_status()
        
        return RoutingMetrics(
            timestamp=datetime.now(),
            total_requests=status['total_requests'],
            successful_routes=status['successful_routes'],
            failed_routes=status['failed_routes'],
            average_routing_time=status['average_routing_time'],
            average_response_time=status['average_response_time'],
            throughput=status['throughput'],
            node_utilization={
                node_id: data['cpu_usage'] for node_id, data in status['nodes'].items()
            },
            strategy_effectiveness={self.routing_strategy: status['success_rate']},
            workload_distribution={},  # To be implemented based on request tracking
            error_rate=status['error_rate'],
            p95_response_time=status['p95_response_time'],
            p99_response_time=status['p99_response_time']
        )
    
    def _select_strategy(self, request: RoutingRequest, 
                        nodes: List[RoutingNode]) -> RoutingStrategy:
        """Select the best routing strategy for a request."""
        # For high-priority requests, use workload-aware routing
        if request.priority >= 8:
            return RoutingStrategy.WORKLOAD_AWARE
        
        # For specific workload types, use specialized strategies
        if request.workload_type in [WorkloadType.VIDEO_PROCESSING, WorkloadType.ML_INFERENCE]:
            return RoutingStrategy.RESOURCE_AWARE
        
        # For batch processing, use capacity-based routing
        if request.workload_type == WorkloadType.BATCH_PROCESSING:
            return RoutingStrategy.LEAST_CONNECTIONS
        
        # Default to hybrid strategy
        return RoutingStrategy.HYBRID
    
    def _determine_node_status(self, node: RoutingNode) -> NodeStatus:
        """Determine node status based on metrics."""
        # Check if node is overloaded
        if (node.cpu_usage > 0.9 or 
            node.memory_usage > 0.9 or 
            node.current_connections >= node.max_connections * 0.95):
            return NodeStatus.OVERLOADED
        
        # Check if node is degraded
        if (node.cpu_usage > 0.7 or 
            node.memory_usage > 0.8 or 
            node.success_rate < 0.9 or
            node.average_response_time > 5.0):
            return NodeStatus.DEGRADED
        
        # Check if node is offline (no recent health check)
        if (datetime.now() - node.last_health_check).total_seconds() > 300:
            return NodeStatus.OFFLINE
        
        return NodeStatus.HEALTHY
    
    def _health_check_loop(self):
        """Background health check loop."""
        while self.running:
            try:
                # Update node statuses
                with self.lock:
                    for node in self.nodes.values():
                        old_status = node.status
                        node.status = self._determine_node_status(node)
                        
                        if old_status != node.status:
                            logger.info(f"Node {node.node_id} status changed: "
                                      f"{old_status.value} -> {node.status.value}")
                
                # Record periodic metrics
                if self.total_requests > 0:
                    metrics = self.get_routing_metrics()
                    self.db.record_routing_metrics(metrics)
                
                time.sleep(self.health_check_interval)
                
            except Exception as e:
                logger.error(f"Error in health check loop: {e}")
                time.sleep(5)


# Example usage and testing
if __name__ == "__main__":
    # Create router
    router = IntelligentRequestRouter()
    router.start()
    
    # Register some test nodes
    nodes = [
        RoutingNode(
            node_id="node-1",
            host="localhost",
            port=8001,
            capabilities={WorkloadType.VIRAL_PREDICTION, WorkloadType.PATTERN_RECOGNITION},
            weight=1.5,
            max_connections=50
        ),
        RoutingNode(
            node_id="node-2", 
            host="localhost",
            port=8002,
            capabilities={WorkloadType.CONTENT_MODERATION, WorkloadType.VIDEO_PROCESSING},
            weight=1.0,
            max_connections=100
        ),
        RoutingNode(
            node_id="node-3",
            host="localhost", 
            port=8003,
            capabilities={WorkloadType.ML_INFERENCE, WorkloadType.BATCH_PROCESSING},
            weight=2.0,
            max_connections=75
        )
    ]
    
    for node in nodes:
        router.register_node(node)
    
    # Simulate some requests
    for i in range(10):
        request = RoutingRequest(
            request_id=f"req-{i}",
            workload_type=random.choice(list(WorkloadType)),
            priority=random.randint(1, 10),
            estimated_duration=random.uniform(0.5, 3.0)
        )
        
        decision = router.route_request(request)
        if decision:
            print(f"Request {request.request_id} routed to {decision.selected_node} "
                  f"(confidence: {decision.confidence_score:.2f})")
            
            # Simulate request completion
            response_time = random.uniform(0.1, 2.0)
            success = random.random() > 0.1  # 90% success rate
            router.complete_request(request.request_id, decision.selected_node, 
                                  response_time, success)
    
    # Print status
    status = router.get_routing_status()
    print("\nRouting Status:")
    print(json.dumps(status, indent=2, default=str))
    
    router.stop()