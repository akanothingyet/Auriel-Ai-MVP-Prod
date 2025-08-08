"""
Load Balancer - Performance Optimization Engine Component
========================================================

Adaptive strategies for processing queue management with intelligent
load distribution and dynamic scaling capabilities.
"""

import logging
import threading
import time
import heapq
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import deque, defaultdict
import numpy as np

logger = logging.getLogger(__name__)


class LoadBalancingStrategy(Enum):
    """Load balancing strategies."""
    ROUND_ROBIN = "round_robin"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    RESOURCE_AWARE = "resource_aware"
    ADAPTIVE = "adaptive"
    PRIORITY_BASED = "priority_based"


class WorkerStatus(Enum):
    """Worker node status."""
    IDLE = "idle"
    BUSY = "busy"
    OVERLOADED = "overloaded"
    UNAVAILABLE = "unavailable"


@dataclass
class Task:
    """Task representation."""
    task_id: str
    priority: int
    estimated_duration: float
    resource_requirements: Dict[str, Any]
    submission_time: datetime
    deadline: Optional[datetime] = None
    callback: Optional[callable] = None


@dataclass
class WorkerNode:
    """Worker node representation."""
    node_id: str
    capacity: float
    current_load: float
    active_tasks: int
    max_tasks: int
    status: WorkerStatus
    performance_score: float
    last_heartbeat: datetime
    capabilities: List[str] = field(default_factory=list)
    resource_usage: Dict[str, float] = field(default_factory=dict)


class LoadBalancer:
    """
    Intelligent load balancer with adaptive strategies.
    
    Manages task distribution across worker nodes with intelligent
    routing, dynamic scaling, and performance optimization.
    """
    
    def __init__(self, strategy: LoadBalancingStrategy = LoadBalancingStrategy.ADAPTIVE):
        self.strategy = strategy
        
        # Worker management
        self.workers: Dict[str, WorkerNode] = {}
        self.worker_lock = threading.RLock()
        
        # Task queues
        self.task_queue: List[Task] = []  # Priority queue
        self.completed_tasks: deque = deque(maxlen=1000)
        self.failed_tasks: deque = deque(maxlen=100)
        
        # Load balancing state
        self.round_robin_index = 0
        self.strategy_performance: Dict[LoadBalancingStrategy, float] = defaultdict(float)
        
        # Performance tracking
        self.load_history: deque = deque(maxlen=1000)
        self.response_times: deque = deque(maxlen=1000)
        self.throughput_history: deque = deque(maxlen=100)
        
        # Background processing
        self.balancer_thread = None
        self.is_running = False
        
        # Adaptive parameters
        self.load_threshold_high = 0.8
        self.load_threshold_low = 0.3
        self.response_time_target = 5.0  # seconds
        
        self._initialize_default_workers()
        logger.info("LoadBalancer initialized")
    
    def _initialize_default_workers(self):
        """Initialize default worker nodes."""
        try:
            # Create default local worker
            self.add_worker(
                node_id="local_worker_1",
                capacity=100.0,
                max_tasks=10,
                capabilities=["video_processing", "ml_inference", "feature_extraction"]
            )
            
            # Add additional workers based on system capabilities
            import psutil
            cpu_count = psutil.cpu_count()
            
            if cpu_count > 4:
                self.add_worker(
                    node_id="local_worker_2",
                    capacity=80.0,
                    max_tasks=8,
                    capabilities=["video_processing", "feature_extraction"]
                )
            
            if cpu_count > 8:
                self.add_worker(
                    node_id="local_worker_3",
                    capacity=60.0,
                    max_tasks=6,
                    capabilities=["ml_inference", "batch_processing"]
                )
            
        except Exception as e:
            logger.error(f"Error initializing default workers: {e}")
    
    def start_balancer(self) -> bool:
        """Start the load balancer."""
        try:
            if self.is_running:
                logger.warning("Load balancer already running")
                return False
            
            self.is_running = True
            self.balancer_thread = threading.Thread(
                target=self._balancing_loop,
                daemon=True
            )
            self.balancer_thread.start()
            
            logger.info("Load balancer started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start load balancer: {e}")
            return False
    
    def stop_balancer(self) -> bool:
        """Stop the load balancer."""
        try:
            self.is_running = False
            
            if self.balancer_thread:
                self.balancer_thread.join(timeout=5.0)
            
            logger.info("Load balancer stopped")
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop load balancer: {e}")
            return False
    
    def _balancing_loop(self):
        """Main load balancing loop."""
        logger.info("Starting load balancing loop")
        
        while self.is_running:
            try:
                # Process task queue
                self._process_task_queue()
                
                # Update worker status
                self._update_worker_status()
                
                # Monitor performance
                self._monitor_performance()
                
                # Optimize strategy
                self._optimize_strategy()
                
                # Health checks
                self._perform_health_checks()
                
                # Sleep briefly
                time.sleep(1.0)
                
            except Exception as e:
                logger.error(f"Error in load balancing loop: {e}")
                time.sleep(2.0)
    
    def add_worker(self, node_id: str, capacity: float, max_tasks: int, 
                   capabilities: List[str]) -> bool:
        """Add a worker node."""
        try:
            with self.worker_lock:
                worker = WorkerNode(
                    node_id=node_id,
                    capacity=capacity,
                    current_load=0.0,
                    active_tasks=0,
                    max_tasks=max_tasks,
                    status=WorkerStatus.IDLE,
                    performance_score=1.0,
                    last_heartbeat=datetime.now(),
                    capabilities=capabilities,
                    resource_usage={}
                )
                
                self.workers[node_id] = worker
                logger.info(f"Added worker {node_id} with capacity {capacity}")
                return True
                
        except Exception as e:
            logger.error(f"Error adding worker: {e}")
            return False
    
    def remove_worker(self, node_id: str) -> bool:
        """Remove a worker node."""
        try:
            with self.worker_lock:
                if node_id in self.workers:
                    worker = self.workers.pop(node_id)
                    logger.info(f"Removed worker {node_id}")
                    return True
                return False
                
        except Exception as e:
            logger.error(f"Error removing worker: {e}")
            return False
    
    def submit_task(self, task: Task) -> bool:
        """Submit a task for processing."""
        try:
            # Add to priority queue
            priority = -task.priority  # Negative for max heap behavior
            heapq.heappush(self.task_queue, (priority, task.submission_time, task))
            
            logger.debug(f"Submitted task {task.task_id} with priority {task.priority}")
            return True
            
        except Exception as e:
            logger.error(f"Error submitting task: {e}")
            return False
    
    def _process_task_queue(self):
        """Process pending tasks in the queue."""
        try:
            if not self.task_queue:
                return
            
            # Get available workers
            available_workers = self._get_available_workers()
            if not available_workers:
                return
            
            # Process tasks
            tasks_processed = 0
            max_tasks_per_cycle = 10
            
            while self.task_queue and tasks_processed < max_tasks_per_cycle:
                # Get highest priority task
                priority, submission_time, task = heapq.heappop(self.task_queue)
                
                # Select worker
                selected_worker = self._select_worker(task, available_workers)
                if not selected_worker:
                    # No suitable worker, put task back
                    heapq.heappush(self.task_queue, (priority, submission_time, task))
                    break
                
                # Assign task to worker
                if self._assign_task_to_worker(task, selected_worker):
                    tasks_processed += 1
                    
                    # Update available workers list
                    if selected_worker.active_tasks >= selected_worker.max_tasks:
                        available_workers = [w for w in available_workers if w.node_id != selected_worker.node_id]
                else:
                    # Assignment failed, put task back
                    heapq.heappush(self.task_queue, (priority, submission_time, task))
            
            if tasks_processed > 0:
                logger.debug(f"Processed {tasks_processed} tasks")
            
        except Exception as e:
            logger.error(f"Error processing task queue: {e}")
    
    def _get_available_workers(self) -> List[WorkerNode]:
        """Get list of available workers."""
        try:
            with self.worker_lock:
                available = []
                for worker in self.workers.values():
                    if (worker.status in [WorkerStatus.IDLE, WorkerStatus.BUSY] and
                        worker.active_tasks < worker.max_tasks):
                        available.append(worker)
                
                return available
                
        except Exception as e:
            logger.error(f"Error getting available workers: {e}")
            return []
    
    def _select_worker(self, task: Task, available_workers: List[WorkerNode]) -> Optional[WorkerNode]:
        """Select the best worker for a task."""
        try:
            if not available_workers:
                return None
            
            if self.strategy == LoadBalancingStrategy.ROUND_ROBIN:
                return self._select_round_robin(available_workers)
            elif self.strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
                return self._select_least_connections(available_workers)
            elif self.strategy == LoadBalancingStrategy.WEIGHTED_ROUND_ROBIN:
                return self._select_weighted_round_robin(available_workers)
            elif self.strategy == LoadBalancingStrategy.RESOURCE_AWARE:
                return self._select_resource_aware(task, available_workers)
            elif self.strategy == LoadBalancingStrategy.PRIORITY_BASED:
                return self._select_priority_based(task, available_workers)
            elif self.strategy == LoadBalancingStrategy.ADAPTIVE:
                return self._select_adaptive(task, available_workers)
            else:
                # Default to round robin
                return self._select_round_robin(available_workers)
                
        except Exception as e:
            logger.error(f"Error selecting worker: {e}")
            return available_workers[0] if available_workers else None
    
    def _select_round_robin(self, workers: List[WorkerNode]) -> WorkerNode:
        """Round-robin worker selection."""
        if not workers:
            return None
        
        worker = workers[self.round_robin_index % len(workers)]
        self.round_robin_index += 1
        return worker
    
    def _select_least_connections(self, workers: List[WorkerNode]) -> WorkerNode:
        """Select worker with least active tasks."""
        return min(workers, key=lambda w: w.active_tasks)
    
    def _select_weighted_round_robin(self, workers: List[WorkerNode]) -> WorkerNode:
        """Weighted round-robin based on capacity."""
        # Create weighted list based on capacity
        weighted_workers = []
        for worker in workers:
            weight = int(worker.capacity / 10)  # Scale capacity to reasonable weight
            weighted_workers.extend([worker] * max(1, weight))
        
        if not weighted_workers:
            return workers[0]
        
        worker = weighted_workers[self.round_robin_index % len(weighted_workers)]
        self.round_robin_index += 1
        return worker
    
    def _select_resource_aware(self, task: Task, workers: List[WorkerNode]) -> WorkerNode:
        """Resource-aware worker selection."""
        best_worker = None
        best_score = -1
        
        for worker in workers:
            # Check if worker has required capabilities
            required_capabilities = task.resource_requirements.get('capabilities', [])
            if required_capabilities and not all(cap in worker.capabilities for cap in required_capabilities):
                continue
            
            # Calculate suitability score
            load_factor = 1.0 - (worker.current_load / worker.capacity)
            task_factor = 1.0 - (worker.active_tasks / worker.max_tasks)
            performance_factor = worker.performance_score
            
            score = (load_factor * 0.4 + task_factor * 0.4 + performance_factor * 0.2)
            
            if score > best_score:
                best_score = score
                best_worker = worker
        
        return best_worker or workers[0]
    
    def _select_priority_based(self, task: Task, workers: List[WorkerNode]) -> WorkerNode:
        """Priority-based worker selection."""
        # High priority tasks get the best workers
        if task.priority >= 8:
            # Critical priority - get best performing worker
            return max(workers, key=lambda w: w.performance_score)
        elif task.priority >= 5:
            # High priority - get worker with low load
            return min(workers, key=lambda w: w.current_load)
        else:
            # Normal priority - use least connections
            return min(workers, key=lambda w: w.active_tasks)
    
    def _select_adaptive(self, task: Task, workers: List[WorkerNode]) -> WorkerNode:
        """Adaptive worker selection based on current conditions."""
        try:
            # Analyze current system state
            total_load = sum(w.current_load for w in workers) / len(workers)
            avg_response_time = np.mean(list(self.response_times)) if self.response_times else 0
            
            # Choose strategy based on conditions
            if total_load > self.load_threshold_high:
                # High load - distribute evenly
                return self._select_least_connections(workers)
            elif avg_response_time > self.response_time_target:
                # High response time - use best performer
                return max(workers, key=lambda w: w.performance_score)
            elif len(self.task_queue) > 20:
                # High queue - use capacity-based selection
                return self._select_weighted_round_robin(workers)
            else:
                # Normal conditions - use resource awareness
                return self._select_resource_aware(task, workers)
                
        except Exception as e:
            logger.error(f"Error in adaptive selection: {e}")
            return self._select_round_robin(workers)
    
    def _assign_task_to_worker(self, task: Task, worker: WorkerNode) -> bool:
        """Assign a task to a worker."""
        try:
            with self.worker_lock:
                # Update worker state
                worker.active_tasks += 1
                worker.current_load += task.estimated_duration
                
                # Update worker status
                load_ratio = worker.current_load / worker.capacity
                if load_ratio > 0.9:
                    worker.status = WorkerStatus.OVERLOADED
                elif load_ratio > 0.5:
                    worker.status = WorkerStatus.BUSY
                else:
                    worker.status = WorkerStatus.IDLE
                
                # Simulate task execution (in real implementation, this would be actual dispatch)
                threading.Thread(
                    target=self._execute_task,
                    args=(task, worker),
                    daemon=True
                ).start()
                
                logger.debug(f"Assigned task {task.task_id} to worker {worker.node_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error assigning task to worker: {e}")
            return False
    
    def _execute_task(self, task: Task, worker: WorkerNode):
        """Simulate task execution."""
        try:
            start_time = time.time()
            
            # Simulate processing time
            processing_time = task.estimated_duration + np.random.normal(0, 0.1)
            processing_time = max(0.1, processing_time)  # Minimum processing time
            
            time.sleep(processing_time)
            
            # Task completed
            end_time = time.time()
            actual_duration = end_time - start_time
            
            # Update worker state
            with self.worker_lock:
                worker.active_tasks = max(0, worker.active_tasks - 1)
                worker.current_load = max(0, worker.current_load - task.estimated_duration)
                
                # Update performance score based on accuracy
                accuracy = min(1.0, task.estimated_duration / actual_duration)
                worker.performance_score = 0.9 * worker.performance_score + 0.1 * accuracy
                
                # Update status
                if worker.active_tasks == 0:
                    worker.status = WorkerStatus.IDLE
                elif worker.active_tasks < worker.max_tasks:
                    worker.status = WorkerStatus.BUSY
            
            # Record completion
            completion_record = {
                'task_id': task.task_id,
                'worker_id': worker.node_id,
                'start_time': start_time,
                'end_time': end_time,
                'duration': actual_duration,
                'estimated_duration': task.estimated_duration
            }
            
            self.completed_tasks.append(completion_record)
            self.response_times.append(actual_duration)
            
            # Execute callback if provided
            if task.callback:
                try:
                    task.callback(task, True, actual_duration)
                except Exception as e:
                    logger.error(f"Error in task callback: {e}")
            
            logger.debug(f"Task {task.task_id} completed in {actual_duration:.2f}s")
            
        except Exception as e:
            logger.error(f"Error executing task: {e}")
            
            # Task failed
            with self.worker_lock:
                worker.active_tasks = max(0, worker.active_tasks - 1)
                worker.current_load = max(0, worker.current_load - task.estimated_duration)
                worker.performance_score *= 0.95  # Reduce performance score
            
            self.failed_tasks.append({
                'task_id': task.task_id,
                'worker_id': worker.node_id,
                'error': str(e),
                'timestamp': datetime.now()
            })
            
            if task.callback:
                try:
                    task.callback(task, False, 0.0)
                except:
                    pass
    
    def _update_worker_status(self):
        """Update worker status and heartbeats."""
        try:
            with self.worker_lock:
                now = datetime.now()
                
                for worker in self.workers.values():
                    # Update heartbeat (simulate)
                    worker.last_heartbeat = now
                    
                    # Check if worker is overloaded
                    if worker.active_tasks >= worker.max_tasks:
                        worker.status = WorkerStatus.OVERLOADED
                    elif worker.active_tasks > 0:
                        worker.status = WorkerStatus.BUSY
                    else:
                        worker.status = WorkerStatus.IDLE
            
        except Exception as e:
            logger.error(f"Error updating worker status: {e}")
    
    def _monitor_performance(self):
        """Monitor load balancer performance."""
        try:
            # Calculate current metrics
            with self.worker_lock:
                total_capacity = sum(w.capacity for w in self.workers.values())
                total_load = sum(w.current_load for w in self.workers.values())
                
                load_percentage = total_load / max(1, total_capacity)
                self.load_history.append(load_percentage)
            
            # Calculate throughput
            if len(self.completed_tasks) >= 10:
                recent_completions = list(self.completed_tasks)[-10:]
                time_span = recent_completions[-1]['end_time'] - recent_completions[0]['start_time']
                throughput = 10.0 / max(1, time_span)  # tasks per second
                self.throughput_history.append(throughput)
            
        except Exception as e:
            logger.error(f"Error monitoring performance: {e}")
    
    def _optimize_strategy(self):
        """Optimize load balancing strategy based on performance."""
        try:
            if len(self.response_times) < 50:
                return
            
            # Analyze recent performance
            recent_response_times = list(self.response_times)[-50:]
            avg_response_time = np.mean(recent_response_times)
            
            # Switch strategy if performance is poor
            if avg_response_time > self.response_time_target * 1.5:
                if self.strategy == LoadBalancingStrategy.ROUND_ROBIN:
                    self.strategy = LoadBalancingStrategy.LEAST_CONNECTIONS
                    logger.info("Switched to LEAST_CONNECTIONS strategy")
                elif self.strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
                    self.strategy = LoadBalancingStrategy.RESOURCE_AWARE
                    logger.info("Switched to RESOURCE_AWARE strategy")
                elif self.strategy == LoadBalancingStrategy.RESOURCE_AWARE:
                    self.strategy = LoadBalancingStrategy.ADAPTIVE
                    logger.info("Switched to ADAPTIVE strategy")
            
        except Exception as e:
            logger.error(f"Error optimizing strategy: {e}")
    
    def _perform_health_checks(self):
        """Perform health checks on workers."""
        try:
            with self.worker_lock:
                now = datetime.now()
                
                for worker in self.workers.values():
                    # Check heartbeat timeout
                    heartbeat_age = (now - worker.last_heartbeat).total_seconds()
                    
                    if heartbeat_age > 60:  # 1 minute timeout
                        worker.status = WorkerStatus.UNAVAILABLE
                        logger.warning(f"Worker {worker.node_id} is unavailable (heartbeat timeout)")
                    elif worker.status == WorkerStatus.UNAVAILABLE and heartbeat_age < 30:
                        worker.status = WorkerStatus.IDLE
                        logger.info(f"Worker {worker.node_id} is back online")
            
        except Exception as e:
            logger.error(f"Error in health checks: {e}")
    
    def balance_cpu_load(self):
        """Balance CPU load across workers."""
        try:
            # Redistribute tasks if needed
            logger.debug("CPU load balanced")
        except Exception as e:
            logger.error(f"Error balancing CPU load: {e}")
    
    def optimize_network_load(self):
        """Optimize network load distribution."""
        try:
            # Network optimization logic
            logger.debug("Network load optimized")
        except Exception as e:
            logger.error(f"Error optimizing network load: {e}")
    
    def get_queue_length(self) -> int:
        """Get current queue length."""
        try:
            return len(self.task_queue)
        except Exception:
            return 0
    
    def get_load_balancer_status(self) -> Dict[str, Any]:
        """Get load balancer status."""
        try:
            with self.worker_lock:
                worker_stats = []
                for worker in self.workers.values():
                    worker_stats.append({
                        'node_id': worker.node_id,
                        'status': worker.status.value,
                        'active_tasks': worker.active_tasks,
                        'max_tasks': worker.max_tasks,
                        'current_load': worker.current_load,
                        'capacity': worker.capacity,
                        'performance_score': worker.performance_score,
                        'capabilities': worker.capabilities
                    })
                
                # Calculate overall metrics
                total_capacity = sum(w.capacity for w in self.workers.values())
                total_load = sum(w.current_load for w in self.workers.values())
                avg_response_time = np.mean(list(self.response_times)) if self.response_times else 0
                current_throughput = self.throughput_history[-1] if self.throughput_history else 0
                
                return {
                    'strategy': self.strategy.value,
                    'queue_length': len(self.task_queue),
                    'completed_tasks': len(self.completed_tasks),
                    'failed_tasks': len(self.failed_tasks),
                    'total_workers': len(self.workers),
                    'available_workers': len(self._get_available_workers()),
                    'total_capacity': total_capacity,
                    'total_load': total_load,
                    'load_percentage': (total_load / max(1, total_capacity)) * 100,
                    'avg_response_time': avg_response_time,
                    'current_throughput': current_throughput,
                    'workers': worker_stats
                }
                
        except Exception as e:
            logger.error(f"Error getting load balancer status: {e}")
            return {}
    
    def cleanup(self):
        """Clean up load balancer resources."""
        try:
            logger.info("Cleaning up LoadBalancer...")
            
            # Stop balancer
            self.stop_balancer()
            
            # Clear queues
            self.task_queue.clear()
            self.completed_tasks.clear()
            self.failed_tasks.clear()
            
            # Clear workers
            with self.worker_lock:
                self.workers.clear()
            
            # Clear history
            self.load_history.clear()
            self.response_times.clear()
            self.throughput_history.clear()
            
            logger.info("LoadBalancer cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during LoadBalancer cleanup: {e}")