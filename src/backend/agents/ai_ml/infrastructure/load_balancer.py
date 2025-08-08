#!/usr/bin/env python3

"""
Auriel AI - Load Balancing System
Enterprise Cloud Infrastructure (Checkpoint 8.3)

Intelligent load balancing system that distributes AI processing tasks
across multiple nodes for optimal performance and resource utilization.
"""

import asyncio
import logging
import json
import threading
import time
import random
import hashlib
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from collections import defaultdict, deque
import aiohttp
import socket

class LoadBalancingStrategy(Enum):
    """Load balancing strategy options"""
    ROUND_ROBIN = "round_robin"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    LEAST_CONNECTIONS = "least_connections"
    LEAST_RESPONSE_TIME = "least_response_time"
    RESOURCE_AWARE = "resource_aware"
    CONSISTENT_HASH = "consistent_hash"
    INTELLIGENT_AI = "intelligent_ai"

class NodeStatus(Enum):
    """Node status enumeration"""
    HEALTHY = "healthy"
    DEGRADED = "degraded" 
    UNHEALTHY = "unhealthy"
    OFFLINE = "offline"

class ServiceType(Enum):
    """Service type enumeration"""
    CLIP_SELECTION = "clip_selection"
    AUDIO_ANALYSIS = "audio_analysis"
    SCENE_DETECTION = "scene_detection"
    TRANSCRIPTION = "transcription"
    THUMBNAIL_GENERATION = "thumbnail_generation"
    TREND_ANALYSIS = "trend_analysis"

@dataclass
class NodeMetrics:
    """Node performance metrics"""
    timestamp: datetime
    cpu_utilization: float
    memory_utilization: float
    gpu_utilization: float
    disk_io: float
    network_io: float
    active_connections: int
    response_time_avg: float
    error_rate: float
    throughput: float
    queue_length: int
    temperature: float = 0.0

@dataclass 
class ProcessingNode:
    """Processing node configuration"""
    node_id: str
    host: str
    port: int
    services: List[ServiceType]
    weight: float = 1.0
    max_connections: int = 100
    health_check_url: str = "/health"
    priority: int = 1
    region: str = "default"
    gpu_enabled: bool = False
    capabilities: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.capabilities is None:
            self.capabilities = {}

@dataclass
class Request:
    """Processing request"""
    request_id: str
    service_type: ServiceType
    payload: Dict[str, Any]
    priority: int = 1
    timeout: float = 30.0
    retry_count: int = 0
    max_retries: int = 3
    created_at: datetime = None
    assigned_node: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()

@dataclass
class LoadBalancingConfig:
    """Load balancer configuration"""
    strategy: LoadBalancingStrategy
    health_check_interval: int = 30  # seconds
    failure_threshold: int = 3
    recovery_threshold: int = 2
    timeout: float = 5.0
    enable_sticky_sessions: bool = False
    max_queue_size: int = 1000
    circuit_breaker_enabled: bool = True
    auto_scaling_enabled: bool = True

class CircuitBreaker:
    """Circuit breaker pattern implementation"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half_open
    
    def call_succeeded(self):
        """Record successful call"""
        self.failure_count = 0
        self.state = "closed"
    
    def call_failed(self):
        """Record failed call"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"
    
    def can_attempt(self) -> bool:
        """Check if calls are allowed"""
        if self.state == "closed":
            return True
        elif self.state == "open":
            if (datetime.now() - self.last_failure_time).seconds >= self.recovery_timeout:
                self.state = "half_open"
                return True
            return False
        else:  # half_open
            return True

class IntelligentLoadBalancer:
    """
    Advanced load balancer for Auriel AI infrastructure.
    
    Features:
    - Multiple load balancing algorithms
    - Real-time health monitoring
    - Circuit breaker pattern
    - Intelligent request routing
    - Auto-scaling integration
    - Performance optimization
    """
    
    def __init__(self, config: LoadBalancingConfig):
        self.logger = self._setup_logging()
        self.config = config
        
        # Node management
        self.nodes: Dict[str, ProcessingNode] = {}
        self.node_metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.node_status: Dict[str, NodeStatus] = {}
        self.node_failures: Dict[str, int] = defaultdict(int)
        self.node_recoveries: Dict[str, int] = defaultdict(int)
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        
        # Request management
        self.pending_requests: deque = deque()
        self.active_requests: Dict[str, Request] = {}
        self.completed_requests: deque = deque(maxlen=10000)
        self.failed_requests: deque = deque(maxlen=1000)
        
        # Load balancing state
        self.round_robin_index = 0
        self.consistent_hash_ring: Dict[int, str] = {}
        self.sticky_sessions: Dict[str, str] = {}  # session_id -> node_id
        
        # Monitoring
        self.monitoring_active = False
        self.health_check_active = False
        self.monitor_thread: Optional[threading.Thread] = None
        self.health_check_thread: Optional[threading.Thread] = None
        
        # Performance tracking
        self.performance_history: deque = deque(maxlen=1000)
        self.routing_decisions: deque = deque(maxlen=1000)
        
        self.logger.info("Intelligent Load Balancer initialized")

    def _setup_logging(self) -> logging.Logger:
        """Setup comprehensive logging"""
        logger = logging.getLogger(f"auriel.load.balancer")
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    def add_node(self, node: ProcessingNode):
        """Add processing node to the pool"""
        self.nodes[node.node_id] = node
        self.node_status[node.node_id] = NodeStatus.HEALTHY
        self.circuit_breakers[node.node_id] = CircuitBreaker()
        
        # Update consistent hash ring
        self._update_hash_ring()
        
        self.logger.info(f"Added node: {node.node_id} at {node.host}:{node.port}")

    def remove_node(self, node_id: str):
        """Remove processing node from the pool"""
        if node_id in self.nodes:
            del self.nodes[node_id]
            del self.node_status[node_id]
            del self.circuit_breakers[node_id]
            
            # Clean up metrics
            if node_id in self.node_metrics:
                del self.node_metrics[node_id]
            
            # Update hash ring
            self._update_hash_ring()
            
            self.logger.info(f"Removed node: {node_id}")

    def _update_hash_ring(self):
        """Update consistent hash ring for consistent hashing"""
        self.consistent_hash_ring.clear()
        
        for node_id in self.nodes:
            # Add multiple points for better distribution
            for i in range(100):
                key = f"{node_id}:{i}"
                hash_value = int(hashlib.md5(key.encode()).hexdigest(), 16)
                self.consistent_hash_ring[hash_value] = node_id

    def start_monitoring(self):
        """Start node monitoring"""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitor_thread = threading.Thread(target=self._monitor_nodes)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
            self.logger.info("Node monitoring started")

    def start_health_checks(self):
        """Start health checking"""
        if not self.health_check_active:
            self.health_check_active = True
            self.health_check_thread = threading.Thread(target=self._health_check_loop)
            self.health_check_thread.daemon = True
            self.health_check_thread.start()
            self.logger.info("Health checking started")

    async def submit_request(self, service_type: ServiceType, payload: Dict[str, Any],
                           priority: int = 1, timeout: float = 30.0) -> str:
        """Submit processing request"""
        
        if len(self.pending_requests) >= self.config.max_queue_size:
            raise RuntimeError("Request queue is full")
        
        # Create request
        request_id = f"req_{int(time.time())}_{random.randint(1000, 9999)}"
        request = Request(
            request_id=request_id,
            service_type=service_type,
            payload=payload,
            priority=priority,
            timeout=timeout
        )
        
        # Add to pending queue (priority queue simulation)
        self.pending_requests.append(request)
        self.pending_requests = deque(sorted(self.pending_requests, key=lambda r: r.priority))
        
        # Process request
        await self._process_request(request)
        
        return request_id

    async def _process_request(self, request: Request):
        """Process a single request"""
        try:
            # Select node
            selected_node = await self._select_node(request)
            
            if not selected_node:
                self._handle_request_failure(request, "No healthy nodes available")
                return
            
            # Assign request to node
            request.assigned_node = selected_node
            request.started_at = datetime.now()
            self.active_requests[request.request_id] = request
            
            # Execute request
            result = await self._execute_request(request, selected_node)
            
            # Mark as completed
            request.completed_at = datetime.now()
            self.completed_requests.append(request)
            
            if request.request_id in self.active_requests:
                del self.active_requests[request.request_id]
            
            # Update node metrics
            self._record_successful_request(selected_node, request)
            
            self.logger.debug(f"Request {request.request_id} completed on {selected_node}")
            
        except Exception as e:
            self._handle_request_failure(request, str(e))

    async def _select_node(self, request: Request) -> Optional[str]:
        """Select best node for request using configured strategy"""
        
        # Filter nodes that can handle the service type
        available_nodes = [
            node_id for node_id, node in self.nodes.items()
            if (request.service_type in node.services and 
                self.node_status[node_id] in [NodeStatus.HEALTHY, NodeStatus.DEGRADED] and
                self.circuit_breakers[node_id].can_attempt())
        ]
        
        if not available_nodes:
            return None
        
        # Apply load balancing strategy
        if self.config.strategy == LoadBalancingStrategy.ROUND_ROBIN:
            return self._round_robin_selection(available_nodes)
        
        elif self.config.strategy == LoadBalancingStrategy.WEIGHTED_ROUND_ROBIN:
            return self._weighted_round_robin_selection(available_nodes)
        
        elif self.config.strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
            return self._least_connections_selection(available_nodes)
        
        elif self.config.strategy == LoadBalancingStrategy.LEAST_RESPONSE_TIME:
            return self._least_response_time_selection(available_nodes)
        
        elif self.config.strategy == LoadBalancingStrategy.RESOURCE_AWARE:
            return self._resource_aware_selection(available_nodes, request)
        
        elif self.config.strategy == LoadBalancingStrategy.CONSISTENT_HASH:
            return self._consistent_hash_selection(request)
        
        elif self.config.strategy == LoadBalancingStrategy.INTELLIGENT_AI:
            return self._intelligent_ai_selection(available_nodes, request)
        
        else:
            # Default to round robin
            return self._round_robin_selection(available_nodes)

    def _round_robin_selection(self, available_nodes: List[str]) -> str:
        """Simple round robin selection"""
        if not available_nodes:
            return None
        
        selected = available_nodes[self.round_robin_index % len(available_nodes)]
        self.round_robin_index += 1
        return selected

    def _weighted_round_robin_selection(self, available_nodes: List[str]) -> str:
        """Weighted round robin selection"""
        if not available_nodes:
            return None
        
        # Calculate weights
        total_weight = sum(self.nodes[node_id].weight for node_id in available_nodes)
        if total_weight == 0:
            return available_nodes[0]
        
        # Select based on weight
        target = random.uniform(0, total_weight)
        current = 0
        
        for node_id in available_nodes:
            current += self.nodes[node_id].weight
            if current >= target:
                return node_id
        
        return available_nodes[-1]

    def _least_connections_selection(self, available_nodes: List[str]) -> str:
        """Select node with least active connections"""
        if not available_nodes:
            return None
        
        connection_counts = {}
        for node_id in available_nodes:
            count = sum(1 for req in self.active_requests.values() 
                       if req.assigned_node == node_id)
            connection_counts[node_id] = count
        
        return min(connection_counts.items(), key=lambda x: x[1])[0]

    def _least_response_time_selection(self, available_nodes: List[str]) -> str:
        """Select node with lowest average response time"""
        if not available_nodes:
            return None
        
        response_times = {}
        for node_id in available_nodes:
            metrics = list(self.node_metrics[node_id])
            if metrics:
                avg_response_time = statistics.mean(m.response_time_avg for m in metrics[-10:])
                response_times[node_id] = avg_response_time
            else:
                response_times[node_id] = 0  # New node, give it a chance
        
        return min(response_times.items(), key=lambda x: x[1])[0]

    def _resource_aware_selection(self, available_nodes: List[str], request: Request) -> str:
        """Select node based on current resource utilization"""
        if not available_nodes:
            return None
        
        scores = {}
        for node_id in available_nodes:
            node = self.nodes[node_id]
            metrics = list(self.node_metrics[node_id])
            
            if not metrics:
                scores[node_id] = 1.0  # New node, give it high score
                continue
            
            latest_metrics = metrics[-1]
            
            # Calculate composite score (lower is better)
            cpu_score = latest_metrics.cpu_utilization / 100.0
            memory_score = latest_metrics.memory_utilization / 100.0
            
            # GPU-aware scoring
            if request.service_type in [ServiceType.CLIP_SELECTION, ServiceType.SCENE_DETECTION]:
                gpu_score = latest_metrics.gpu_utilization / 100.0 if node.gpu_enabled else 1.0
                composite_score = (cpu_score * 0.3 + memory_score * 0.3 + gpu_score * 0.4)
            else:
                composite_score = (cpu_score * 0.5 + memory_score * 0.5)
            
            # Add queue length penalty
            queue_penalty = latest_metrics.queue_length * 0.1
            composite_score += queue_penalty
            
            scores[node_id] = composite_score
        
        # Select node with lowest score
        return min(scores.items(), key=lambda x: x[1])[0]

    def _consistent_hash_selection(self, request: Request) -> Optional[str]:
        """Select node using consistent hashing"""
        if not self.consistent_hash_ring:
            return None
        
        # Create hash key from request
        hash_key = f"{request.service_type.value}:{hash(str(request.payload))}"
        hash_value = int(hashlib.md5(hash_key.encode()).hexdigest(), 16)
        
        # Find next node in the ring
        sorted_hashes = sorted(self.consistent_hash_ring.keys())
        
        for ring_hash in sorted_hashes:
            if ring_hash >= hash_value:
                return self.consistent_hash_ring[ring_hash]
        
        # Wrap around to first node
        return self.consistent_hash_ring[sorted_hashes[0]] if sorted_hashes else None

    def _intelligent_ai_selection(self, available_nodes: List[str], request: Request) -> str:
        """AI-powered intelligent node selection"""
        if not available_nodes:
            return None
        
        # This is a simplified AI selection - in production this would use ML models
        scores = {}
        
        for node_id in available_nodes:
            node = self.nodes[node_id]
            metrics = list(self.node_metrics[node_id])
            
            score = 0.0
            
            # Historical performance weight
            if metrics:
                recent_metrics = metrics[-5:]
                avg_response_time = statistics.mean(m.response_time_avg for m in recent_metrics)
                avg_throughput = statistics.mean(m.throughput for m in recent_metrics)
                avg_error_rate = statistics.mean(m.error_rate for m in recent_metrics)
                
                # Lower response time and error rate = higher score
                # Higher throughput = higher score
                score += (1.0 / (avg_response_time + 0.1)) * 10
                score += avg_throughput * 0.1
                score -= avg_error_rate * 5
            
            # Service type affinity
            service_preferences = {
                ServiceType.CLIP_SELECTION: {"gpu_weight": 2.0, "cpu_weight": 1.0},
                ServiceType.SCENE_DETECTION: {"gpu_weight": 2.0, "cpu_weight": 1.0},
                ServiceType.AUDIO_ANALYSIS: {"gpu_weight": 0.5, "cpu_weight": 2.0},
                ServiceType.TRANSCRIPTION: {"gpu_weight": 0.3, "cpu_weight": 2.0},
                ServiceType.THUMBNAIL_GENERATION: {"gpu_weight": 1.5, "cpu_weight": 1.0},
                ServiceType.TREND_ANALYSIS: {"gpu_weight": 0.2, "cpu_weight": 1.8}
            }
            
            prefs = service_preferences.get(request.service_type, {"gpu_weight": 1.0, "cpu_weight": 1.0})
            if node.gpu_enabled:
                score += prefs["gpu_weight"] * 5
            else:
                score += prefs["cpu_weight"] * 3
            
            # Priority and capacity consideration
            score += node.weight * 2
            score -= len([r for r in self.active_requests.values() if r.assigned_node == node_id])
            
            scores[node_id] = score
        
        # Select highest scoring node
        return max(scores.items(), key=lambda x: x[1])[0]

    async def _execute_request(self, request: Request, node_id: str) -> Any:
        """Execute request on selected node"""
        node = self.nodes[node_id]
        
        # Build request URL
        url = f"http://{node.host}:{node.port}/{request.service_type.value}"
        
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=request.timeout)) as session:
                async with session.post(url, json=request.payload) as response:
                    if response.status == 200:
                        result = await response.json()
                        self.circuit_breakers[node_id].call_succeeded()
                        return result
                    else:
                        error_msg = await response.text()
                        raise RuntimeError(f"HTTP {response.status}: {error_msg}")
        
        except Exception as e:
            self.circuit_breakers[node_id].call_failed()
            self._record_node_failure(node_id)
            raise e

    def _handle_request_failure(self, request: Request, error_message: str):
        """Handle failed request"""
        request.completed_at = datetime.now()
        self.failed_requests.append(request)
        
        if request.request_id in self.active_requests:
            del self.active_requests[request.request_id]
        
        self.logger.error(f"Request {request.request_id} failed: {error_message}")
        
        # Retry logic
        if request.retry_count < request.max_retries:
            request.retry_count += 1
            self.pending_requests.appendleft(request)  # High priority for retry
            self.logger.info(f"Retrying request {request.request_id} (attempt {request.retry_count})")

    def _record_successful_request(self, node_id: str, request: Request):
        """Record successful request metrics"""
        if request.started_at and request.completed_at:
            response_time = (request.completed_at - request.started_at).total_seconds()
            
            # Update routing decision history
            decision = {
                "timestamp": datetime.now(),
                "request_id": request.request_id,
                "service_type": request.service_type.value,
                "selected_node": node_id,
                "response_time": response_time,
                "strategy": self.config.strategy.value
            }
            self.routing_decisions.append(decision)

    def _record_node_failure(self, node_id: str):
        """Record node failure"""
        self.node_failures[node_id] += 1
        
        # Check if node should be marked as unhealthy
        if self.node_failures[node_id] >= self.config.failure_threshold:
            self.node_status[node_id] = NodeStatus.UNHEALTHY
            self.logger.warning(f"Node {node_id} marked as unhealthy")

    def _monitor_nodes(self):
        """Node monitoring loop"""
        while self.monitoring_active:
            try:
                for node_id in self.nodes:
                    metrics = self._collect_node_metrics(node_id)
                    if metrics:
                        self.node_metrics[node_id].append(metrics)
                
                # Update performance history
                self._update_performance_history()
                
                time.sleep(30)  # Monitor every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Node monitoring error: {e}")
                time.sleep(60)

    def _health_check_loop(self):
        """Health check loop"""
        while self.health_check_active:
            try:
                asyncio.run(self._perform_health_checks())
                time.sleep(self.config.health_check_interval)
                
            except Exception as e:
                self.logger.error(f"Health check error: {e}")
                time.sleep(self.config.health_check_interval)

    async def _perform_health_checks(self):
        """Perform health checks on all nodes"""
        tasks = []
        for node_id in self.nodes:
            task = asyncio.create_task(self._health_check_node(node_id))
            tasks.append(task)
        
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _health_check_node(self, node_id: str):
        """Health check individual node"""
        node = self.nodes[node_id]
        url = f"http://{node.host}:{node.port}{node.health_check_url}"
        
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.config.timeout)) as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        self._record_node_recovery(node_id)
                    else:
                        self._record_node_failure(node_id)
        
        except Exception:
            self._record_node_failure(node_id)

    def _record_node_recovery(self, node_id: str):
        """Record node recovery"""
        self.node_recoveries[node_id] += 1
        
        # Check if node should be marked as healthy
        if (self.node_status[node_id] == NodeStatus.UNHEALTHY and 
            self.node_recoveries[node_id] >= self.config.recovery_threshold):
            self.node_status[node_id] = NodeStatus.HEALTHY
            self.node_failures[node_id] = 0  # Reset failure count
            self.logger.info(f"Node {node_id} recovered and marked as healthy")

    def _collect_node_metrics(self, node_id: str) -> Optional[NodeMetrics]:
        """Collect metrics from a node (mock implementation)"""
        # In production, this would collect real metrics from nodes
        import random
        
        base_cpu = random.uniform(20, 80)
        base_memory = random.uniform(30, 70)
        base_gpu = random.uniform(0, 90) if self.nodes[node_id].gpu_enabled else 0
        
        return NodeMetrics(
            timestamp=datetime.now(),
            cpu_utilization=base_cpu,
            memory_utilization=base_memory,
            gpu_utilization=base_gpu,
            disk_io=random.uniform(10, 100),
            network_io=random.uniform(50, 200),
            active_connections=len([r for r in self.active_requests.values() 
                                  if r.assigned_node == node_id]),
            response_time_avg=random.uniform(5, 25),
            error_rate=random.uniform(0.1, 2.0),
            throughput=random.uniform(10, 50),
            queue_length=random.randint(0, 20),
            temperature=random.uniform(35, 75)
        )

    def _update_performance_history(self):
        """Update system performance history"""
        snapshot = {
            "timestamp": datetime.now(),
            "total_nodes": len(self.nodes),
            "healthy_nodes": sum(1 for status in self.node_status.values() 
                               if status == NodeStatus.HEALTHY),
            "active_requests": len(self.active_requests),
            "pending_requests": len(self.pending_requests),
            "completed_requests": len(self.completed_requests),
            "failed_requests": len(self.failed_requests),
            "average_response_time": self._calculate_average_response_time(),
            "system_throughput": self._calculate_system_throughput()
        }
        
        self.performance_history.append(snapshot)

    def _calculate_average_response_time(self) -> float:
        """Calculate system average response time"""
        recent_decisions = list(self.routing_decisions)[-100:]  # Last 100 requests
        if not recent_decisions:
            return 0.0
        
        return statistics.mean(d["response_time"] for d in recent_decisions)

    def _calculate_system_throughput(self) -> float:
        """Calculate system throughput (requests per second)"""
        if len(self.completed_requests) < 2:
            return 0.0
        
        recent_requests = list(self.completed_requests)[-50:]  # Last 50 requests
        if len(recent_requests) < 2:
            return 0.0
        
        time_span = (recent_requests[-1].completed_at - recent_requests[0].completed_at).total_seconds()
        if time_span <= 0:
            return 0.0
        
        return len(recent_requests) / time_span

    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive load balancer status"""
        return {
            "configuration": asdict(self.config),
            "nodes": {
                node_id: {
                    "node": asdict(node),
                    "status": self.node_status[node_id].value,
                    "failures": self.node_failures[node_id],
                    "recoveries": self.node_recoveries[node_id],
                    "circuit_breaker": self.circuit_breakers[node_id].state,
                    "active_requests": len([r for r in self.active_requests.values() 
                                          if r.assigned_node == node_id])
                }
                for node_id, node in self.nodes.items()
            },
            "queues": {
                "pending": len(self.pending_requests),
                "active": len(self.active_requests),
                "completed": len(self.completed_requests),
                "failed": len(self.failed_requests)
            },
            "performance": self.performance_history[-1] if self.performance_history else None,
            "timestamp": datetime.now().isoformat()
        }

    def get_performance_report(self) -> Dict[str, Any]:
        """Generate performance report"""
        if not self.performance_history:
            return {"message": "No performance data available"}
        
        recent_history = list(self.performance_history)[-100:]  # Last 100 snapshots
        
        return {
            "average_response_time": statistics.mean(h["average_response_time"] for h in recent_history),
            "peak_throughput": max(h["system_throughput"] for h in recent_history),
            "average_throughput": statistics.mean(h["system_throughput"] for h in recent_history),
            "total_requests_processed": sum(h["completed_requests"] for h in recent_history[-1:]),
            "success_rate": self._calculate_success_rate(),
            "node_utilization": self._calculate_node_utilization(),
            "strategy_performance": self._analyze_strategy_performance(),
            "timestamp": datetime.now().isoformat()
        }

    def _calculate_success_rate(self) -> float:
        """Calculate overall success rate"""
        total_completed = len(self.completed_requests)
        total_failed = len(self.failed_requests)
        total_requests = total_completed + total_failed
        
        if total_requests == 0:
            return 0.0
        
        return (total_completed / total_requests) * 100

    def _calculate_node_utilization(self) -> Dict[str, float]:
        """Calculate utilization per node"""
        utilization = {}
        
        for node_id in self.nodes:
            metrics = list(self.node_metrics[node_id])
            if metrics:
                recent_metrics = metrics[-10:]
                avg_cpu = statistics.mean(m.cpu_utilization for m in recent_metrics)
                utilization[node_id] = avg_cpu
            else:
                utilization[node_id] = 0.0
        
        return utilization

    def _analyze_strategy_performance(self) -> Dict[str, Any]:
        """Analyze performance of current strategy"""
        recent_decisions = list(self.routing_decisions)[-100:]
        
        if not recent_decisions:
            return {"message": "No routing decisions recorded"}
        
        response_times = [d["response_time"] for d in recent_decisions]
        
        return {
            "strategy": self.config.strategy.value,
            "average_response_time": statistics.mean(response_times),
            "median_response_time": statistics.median(response_times),
            "min_response_time": min(response_times),
            "max_response_time": max(response_times),
            "decision_count": len(recent_decisions)
        }

    def stop_monitoring(self):
        """Stop monitoring threads"""
        self.monitoring_active = False
        self.health_check_active = False
        
        if self.monitor_thread:
            self.monitor_thread.join(timeout=10)
        if self.health_check_thread:
            self.health_check_thread.join(timeout=10)

    def shutdown(self):
        """Shutdown load balancer"""
        self.stop_monitoring()
        self.logger.info("Load balancer shut down")

# Example usage and testing
async def main():
    """Example usage of Intelligent Load Balancer"""
    config = LoadBalancingConfig(
        strategy=LoadBalancingStrategy.INTELLIGENT_AI,
        health_check_interval=30,
        failure_threshold=3,
        recovery_threshold=2
    )
    
    balancer = IntelligentLoadBalancer(config)
    
    # Add some test nodes
    nodes = [
        ProcessingNode(
            node_id="node-1",
            host="192.168.1.10",
            port=8001,
            services=[ServiceType.CLIP_SELECTION, ServiceType.SCENE_DETECTION],
            weight=2.0,
            gpu_enabled=True
        ),
        ProcessingNode(
            node_id="node-2", 
            host="192.168.1.11",
            port=8002,
            services=[ServiceType.AUDIO_ANALYSIS, ServiceType.TRANSCRIPTION],
            weight=1.5,
            gpu_enabled=False
        ),
        ProcessingNode(
            node_id="node-3",
            host="192.168.1.12", 
            port=8003,
            services=[ServiceType.THUMBNAIL_GENERATION, ServiceType.TREND_ANALYSIS],
            weight=1.0,
            gpu_enabled=True
        )
    ]
    
    for node in nodes:
        balancer.add_node(node)
    
    # Start monitoring
    balancer.start_monitoring()
    balancer.start_health_checks()
    
    print("Load Balancer Status:")
    status = balancer.get_status()
    print(json.dumps(status, indent=2, default=str))
    
    # Simulate some requests
    print("\nSubmitting test requests...")
    try:
        for i in range(5):
            service_type = [ServiceType.CLIP_SELECTION, ServiceType.AUDIO_ANALYSIS, 
                          ServiceType.SCENE_DETECTION, ServiceType.TRANSCRIPTION,
                          ServiceType.THUMBNAIL_GENERATION][i % 5]
            
            request_id = await balancer.submit_request(
                service_type, 
                {"test_data": f"request_{i}"},
                priority=random.randint(1, 3)
            )
            print(f"Submitted request: {request_id}")
    
    except Exception as e:
        print(f"Request submission failed: {e}")
    
    # Wait and check performance
    await asyncio.sleep(10)
    
    print("\nPerformance Report:")
    report = balancer.get_performance_report()
    print(json.dumps(report, indent=2))
    
    # Shutdown
    balancer.shutdown()

if __name__ == "__main__":
    asyncio.run(main())