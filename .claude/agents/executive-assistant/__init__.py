"""
Executive Assistant Package
This file makes the executive-assistant directory a proper Python package
"""

# Make all modules available when importing the package
from .executive_assistant import (
    ExecutiveAssistant,
    Task,
    Priority,
    TaskStatus,
    WorkflowPattern,
    AgentCapabilities,
    WorkflowEngine
)

from .task_orchestrator import (
    TaskOrchestrator,
    BusinessValue,
    PRPTask
)

from .workflow_patterns import (
    WorkflowFactory,
    WorkflowContext,
    WorkflowPattern as BaseWorkflowPattern,
    SequentialPattern,
    ParallelPattern,
    RetryPattern
)

from .terminal_worker import (
    TerminalWorker,
    AgentAwareWorker,
    ExecutionMetrics
)

__all__ = [
    'ExecutiveAssistant',
    'Task',
    'Priority', 
    'TaskStatus',
    'WorkflowPattern',
    'AgentCapabilities',
    'WorkflowEngine',
    'TaskOrchestrator',
    'BusinessValue',
    'PRPTask',
    'WorkflowFactory',
    'WorkflowContext',
    'BaseWorkflowPattern',
    'SequentialPattern',
    'ParallelPattern',
    'RetryPattern',
    'TerminalWorker',
    'AgentAwareWorker',
    'ExecutionMetrics'
]

__version__ = '1.0.0'