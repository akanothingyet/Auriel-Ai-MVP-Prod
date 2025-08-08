#!/usr/bin/env python3
"""
Priority Resource Planning (PRP) Queue Module
Manages task prioritization based on business value and resource allocation
"""

import heapq
import threading
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json
from pathlib import Path

# Import shared models
from models import Task, Priority, BusinessValue, PRPTask


class ResourceType(Enum):
    """Types of resources that can be allocated"""
    COMPUTE = "compute"
    MEMORY = "memory"
    NETWORK = "network"
    STORAGE = "storage"
    HUMAN = "human"
    GPU = "gpu"


@dataclass
class ResourceRequirement:
    """Resource requirements for a task"""
    resource_type: ResourceType
    amount: float
    unit: str
    priority: Priority = Priority.MEDIUM
    
    def to_dict(self) -> Dict:
        return {
            'type': self.resource_type.value,
            'amount': self.amount,
            'unit': self.unit,
            'priority': self.priority.value
        }


@dataclass
class PRPQueueItem:
    """Item in the PRP queue with priority calculation"""
    task: PRPTask
    calculated_priority: float = field(init=False)
    enqueued_at: float = field(default_factory=time.time)
    
    def __post_init__(self):
        """Calculate priority after initialization"""
        self.calculated_priority = self._calculate_priority()
    
    def _calculate_priority(self) -> float:
        """Calculate priority score based on multiple factors"""
        # Base priority from task priority
        priority_scores = {
            Priority.CRITICAL: 1000,
            Priority.HIGH: 100,
            Priority.MEDIUM: 10,
            Priority.LOW: 1
        }
        
        # Business value multipliers
        value_multipliers = {
            BusinessValue.CRITICAL: 10.0,
            BusinessValue.HIGH: 5.0,
            BusinessValue.MEDIUM: 2.0,
            BusinessValue.LOW: 1.0
        }
        
        base_score = priority_scores.get(self.task.priority, 10)
        value_mult = value_multipliers.get(self.task.business_value, 1.0)
        
        # Time decay factor (tasks get higher priority as they age)
        age_minutes = (time.time() - self.enqueued_at) / 60
        time_factor = 1 + (age_minutes * 0.1)  # 10% boost per minute
        
        # Resource efficiency factor
        resource_factor = 1.0
        if hasattr(self.task, 'estimated_hours') and self.task.estimated_hours > 0:
            # Prefer shorter tasks for better throughput
            resource_factor = 10.0 / max(self.task.estimated_hours, 0.1)
        
        # Calculate final priority (higher is better)
        final_priority = base_score * value_mult * time_factor * resource_factor
        
        return final_priority
    
    def __lt__(self, other):
        """For heap comparison - higher priority value means higher priority"""
        # Negate for max heap behavior
        return -self.calculated_priority < -other.calculated_priority


class PRPQueue:
    """Priority Resource Planning Queue with advanced scheduling"""
    
    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self._queue: List[PRPQueueItem] = []
        self._task_map: Dict[str, PRPQueueItem] = {}
        self._lock = threading.RLock()
        self._condition = threading.Condition(self._lock)
        
        # Resource tracking
        self.available_resources = {
            ResourceType.COMPUTE: 100.0,
            ResourceType.MEMORY: 100.0,
            ResourceType.NETWORK: 100.0,
            ResourceType.STORAGE: 100.0,
            ResourceType.HUMAN: 10.0,
            ResourceType.GPU: 4.0
        }
        
        self.allocated_resources: Dict[str, Dict[ResourceType, float]] = {}
        
        # Statistics
        self.stats = {
            'total_enqueued': 0,
            'total_processed': 0,
            'total_rejected': 0,
            'avg_wait_time': 0.0,
            'peak_queue_size': 0
        }
    
    def enqueue(self, task: PRPTask) -> bool:
        """Add a task to the queue"""
        with self._lock:
            if len(self._queue) >= self.max_size:
                self.stats['total_rejected'] += 1
                return False
            
            if task.id in self._task_map:
                # Update existing task
                self._update_task_priority(task.id)
                return True
            
            # Create queue item
            item = PRPQueueItem(task=task)
            heapq.heappush(self._queue, item)
            self._task_map[task.id] = item
            
            # Update statistics
            self.stats['total_enqueued'] += 1
            self.stats['peak_queue_size'] = max(
                self.stats['peak_queue_size'], 
                len(self._queue)
            )
            
            # Notify waiting consumers
            self._condition.notify()
            
            return True
    
    def dequeue(self, timeout: Optional[float] = None) -> Optional[PRPTask]:
        """Remove and return the highest priority task"""
        with self._condition:
            # Wait for a task if queue is empty
            if not self._queue and timeout is not None:
                self._condition.wait(timeout)
            
            if not self._queue:
                return None
            
            # Get highest priority item
            item = heapq.heappop(self._queue)
            del self._task_map[item.task.id]
            
            # Update wait time statistics
            wait_time = time.time() - item.enqueued_at
            self._update_avg_wait_time(wait_time)
            
            self.stats['total_processed'] += 1
            
            return item.task
    
    def peek(self) -> Optional[PRPTask]:
        """Look at the highest priority task without removing it"""
        with self._lock:
            if not self._queue:
                return None
            return self._queue[0].task
    
    def remove(self, task_id: str) -> bool:
        """Remove a specific task from the queue"""
        with self._lock:
            if task_id not in self._task_map:
                return False
            
            # Remove from heap (expensive operation)
            self._queue = [item for item in self._queue if item.task.id != task_id]
            heapq.heapify(self._queue)
            
            # Remove from map
            del self._task_map[task_id]
            
            return True
    
    def _update_task_priority(self, task_id: str):
        """Update priority of an existing task"""
        if task_id not in self._task_map:
            return
        
        # Recalculate priority
        item = self._task_map[task_id]
        item.calculated_priority = item._calculate_priority()
        
        # Reheapify
        heapq.heapify(self._queue)
    
    def _update_avg_wait_time(self, wait_time: float):
        """Update average wait time statistic"""
        processed = self.stats['total_processed']
        if processed == 0:
            self.stats['avg_wait_time'] = wait_time
        else:
            # Running average
            self.stats['avg_wait_time'] = (
                (self.stats['avg_wait_time'] * (processed - 1) + wait_time) / 
                processed
            )
    
    def allocate_resources(self, task_id: str, requirements: List[ResourceRequirement]) -> bool:
        """Allocate resources for a task"""
        with self._lock:
            # Check if resources are available
            for req in requirements:
                if self.available_resources.get(req.resource_type, 0) < req.amount:
                    return False
            
            # Allocate resources
            if task_id not in self.allocated_resources:
                self.allocated_resources[task_id] = {}
            
            for req in requirements:
                self.available_resources[req.resource_type] -= req.amount
                self.allocated_resources[task_id][req.resource_type] = req.amount
            
            return True
    
    def release_resources(self, task_id: str):
        """Release resources allocated to a task"""
        with self._lock:
            if task_id not in self.allocated_resources:
                return
            
            for resource_type, amount in self.allocated_resources[task_id].items():
                self.available_resources[resource_type] += amount
            
            del self.allocated_resources[task_id]
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status and statistics"""
        with self._lock:
            # Group tasks by priority
            priority_breakdown = {
                Priority.CRITICAL.value: 0,
                Priority.HIGH.value: 0,
                Priority.MEDIUM.value: 0,
                Priority.LOW.value: 0
            }
            
            value_breakdown = {
                BusinessValue.CRITICAL.value: 0,
                BusinessValue.HIGH.value: 0,
                BusinessValue.MEDIUM.value: 0,
                BusinessValue.LOW.value: 0
            }
            
            total_estimated_hours = 0.0
            
            for item in self._queue:
                priority_breakdown[item.task.priority.value] += 1
                value_breakdown[item.task.business_value.value] += 1
                if hasattr(item.task, 'estimated_hours'):
                    total_estimated_hours += item.task.estimated_hours
            
            return {
                'queue_size': len(self._queue),
                'priority_breakdown': priority_breakdown,
                'value_breakdown': value_breakdown,
                'total_estimated_hours': total_estimated_hours,
                'available_resources': {
                    k.value: v for k, v in self.available_resources.items()
                },
                'allocated_tasks': len(self.allocated_resources),
                'statistics': self.stats.copy(),
                'oldest_task_age': self._get_oldest_task_age()
            }
    
    def _get_oldest_task_age(self) -> float:
        """Get age of oldest task in queue (in minutes)"""
        if not self._queue:
            return 0.0
        
        oldest_time = min(item.enqueued_at for item in self._queue)
        return (time.time() - oldest_time) / 60
    
    def optimize_queue(self):
        """Reoptimize queue based on current conditions"""
        with self._lock:
            # Recalculate all priorities
            for item in self._queue:
                item.calculated_priority = item._calculate_priority()
            
            # Reheapify
            heapq.heapify(self._queue)
    
    def save_state(self, filepath: Path):
        """Save queue state to file"""
        with self._lock:
            state = {
                'queue': [
                    {
                        'task': item.task.__dict__,
                        'enqueued_at': item.enqueued_at,
                        'calculated_priority': item.calculated_priority
                    }
                    for item in self._queue
                ],
                'stats': self.stats,
                'resources': {
                    k.value: v for k, v in self.available_resources.items()
                },
                'allocated': {
                    task_id: {k.value: v for k, v in resources.items()}
                    for task_id, resources in self.allocated_resources.items()
                }
            }
            
            with open(filepath, 'w') as f:
                json.dump(state, f, indent=2, default=str)
    
    def load_state(self, filepath: Path):
        """Load queue state from file"""
        with self._lock:
            with open(filepath, 'r') as f:
                state = json.load(f)
            
            # Clear current state
            self._queue.clear()
            self._task_map.clear()
            
            # Restore queue items
            for item_data in state['queue']:
                # Reconstruct PRPTask
                task_dict = item_data['task']
                task = PRPTask(
                    id=task_dict['id'],
                    description=task_dict['description'],
                    priority=Priority(task_dict['priority']),
                    business_value=BusinessValue(task_dict['business_value']),
                    estimated_hours=task_dict.get('estimated_hours', 0),
                    dependencies=task_dict.get('dependencies', []),
                    assigned_agents=task_dict.get('assigned_agents', [])
                )
                
                # Create queue item
                item = PRPQueueItem(task=task)
                item.enqueued_at = item_data['enqueued_at']
                item.calculated_priority = item_data['calculated_priority']
                
                heapq.heappush(self._queue, item)
                self._task_map[task.id] = item
            
            # Restore statistics
            self.stats = state['stats']
            
            # Restore resources
            self.available_resources = {
                ResourceType(k): v for k, v in state['resources'].items()
            }
            
            self.allocated_resources = {
                task_id: {ResourceType(k): v for k, v in resources.items()}
                for task_id, resources in state['allocated'].items()
            }


# Global queue instance
_prp_queue_instance = None

def get_prp_queue() -> PRPQueue:
    """Get or create the global PRP queue instance"""
    global _prp_queue_instance
    if _prp_queue_instance is None:
        _prp_queue_instance = PRPQueue()
    return _prp_queue_instance


if __name__ == "__main__":
    # Test the PRP queue
    queue = get_prp_queue()
    
    # Add some test tasks
    test_tasks = [
        PRPTask(
            id="task_1",
            description="Critical security patch",
            priority=Priority.CRITICAL,
            business_value=BusinessValue.CRITICAL,
            estimated_hours=0.5
        ),
        PRPTask(
            id="task_2",
            description="Feature development",
            priority=Priority.MEDIUM,
            business_value=BusinessValue.HIGH,
            estimated_hours=8.0
        ),
        PRPTask(
            id="task_3",
            description="Bug fix",
            priority=Priority.HIGH,
            business_value=BusinessValue.MEDIUM,
            estimated_hours=2.0
        )
    ]
    
    for task in test_tasks:
        queue.enqueue(task)
    
    # Get status
    status = queue.get_queue_status()
    print(json.dumps(status, indent=2))
    
    # Process tasks
    while True:
        task = queue.dequeue(timeout=1.0)
        if task is None:
            break
        print(f"Processing: {task.description} (Priority: {task.priority.value})")