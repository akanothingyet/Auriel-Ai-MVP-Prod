#!/usr/bin/env python3
"""
Shared data models for Executive Assistant system
Centralized to avoid circular imports
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Set, Any


class Priority(Enum):
    """Task priority levels"""
    CRITICAL = 0
    HIGH = 1
    MEDIUM = 2
    LOW = 3
    BACKGROUND = 4


class TaskStatus(Enum):
    """Task execution status"""
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


class WorkflowPattern(Enum):
    """Workflow execution patterns"""
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    HUB_SPOKE = "hub_spoke"
    DYNAMIC = "dynamic"


class BusinessValue(Enum):
    """Business value categories for prioritization"""
    REVENUE_GENERATING = 1
    USER_EXPERIENCE = 2
    TECHNICAL_FOUNDATION = 3
    OPERATIONAL_EFFICIENCY = 4
    COMPLIANCE_SECURITY = 5


@dataclass
class Task:
    """Enhanced task representation with agent routing"""
    id: str
    description: str
    agent: Optional[str] = None
    terminal: Optional[str] = None
    command: Optional[str] = None
    priority: Priority = Priority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING
    dependencies: Set[str] = field(default_factory=set)
    requirements: List[str] = field(default_factory=list)
    complexity: float = 0.5
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    
    def __lt__(self, other):
        """Enable priority queue sorting"""
        return self.priority.value < other.priority.value


@dataclass
class TaskResult:
    """Result of task execution"""
    task_id: str
    status: str
    duration: float
    agent: Optional[str] = None
    error: Optional[str] = None
    output: Optional[Any] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PRPTask:
    """Potentially Releasable Product task with business context"""
    task: Task
    business_value: BusinessValue
    estimated_hours: float
    blockers: Set[str] = field(default_factory=set)
    value_score: float = 0.0
    
    def calculate_value_score(self) -> float:
        """Calculate weighted value score for prioritization"""
        # Business value weight
        value_weight = {
            BusinessValue.REVENUE_GENERATING: 1.0,
            BusinessValue.USER_EXPERIENCE: 0.8,
            BusinessValue.COMPLIANCE_SECURITY: 0.7,
            BusinessValue.TECHNICAL_FOUNDATION: 0.6,
            BusinessValue.OPERATIONAL_EFFICIENCY: 0.5
        }
        
        # Priority weight
        priority_weight = {
            Priority.CRITICAL: 1.0,
            Priority.HIGH: 0.8,
            Priority.MEDIUM: 0.5,
            Priority.LOW: 0.3,
            Priority.BACKGROUND: 0.1
        }
        
        # Calculate score (higher is better)
        bv_score = value_weight.get(self.business_value, 0.5)
        p_score = priority_weight.get(self.task.priority, 0.5)
        
        # Penalize for blockers and long duration
        blocker_penalty = 1.0 - (len(self.blockers) * 0.1)
        duration_penalty = 1.0 / (1.0 + self.estimated_hours / 40)  # Prefer smaller tasks
        
        self.value_score = bv_score * p_score * blocker_penalty * duration_penalty
        return self.value_score