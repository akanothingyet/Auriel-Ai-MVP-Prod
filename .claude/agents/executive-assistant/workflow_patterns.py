#!/usr/bin/env python3
"""
Workflow Patterns - Reusable patterns for multi-agent coordination
Provides common execution strategies for the Executive Assistant
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
import time

from executive_assistant import Task, TaskStatus

logger = logging.getLogger("WorkflowPatterns")

@dataclass
class WorkflowContext:
    """Context shared across workflow execution"""
    start_time: datetime
    end_time: Optional[datetime] = None
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    results: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.results is None:
            self.results = {}
    
    def mark_completed(self, task_id: str, result: Any):
        """Mark a task as completed"""
        self.completed_tasks += 1
        self.results[task_id] = result
    
    def mark_failed(self, task_id: str, error: str):
        """Mark a task as failed"""
        self.failed_tasks += 1
        self.results[task_id] = {"status": "failed", "error": error}
    
    def get_success_rate(self) -> float:
        """Calculate success rate"""
        if self.total_tasks == 0:
            return 0.0
        return self.completed_tasks / self.total_tasks

class WorkflowPattern(ABC):
    """Abstract base class for workflow patterns"""
    
    def __init__(self, max_workers: int = 5):
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
    
    @abstractmethod
    def execute(self, tasks: List[Task], context: WorkflowContext) -> Dict[str, Any]:
        """Execute the workflow pattern"""
        pass
    
    def _execute_task(self, task: Task) -> Dict[str, Any]:
        """Execute a single task (to be overridden by actual implementation)"""
        # Simulate task execution
        time.sleep(0.1)
        return {
            "status": "completed",
            "task_id": task.id,
            "agent": task.agent,
            "duration": 0.1
        }

class SequentialPattern(WorkflowPattern):
    """Execute tasks one after another in order"""
    
    def execute(self, tasks: List[Task], context: WorkflowContext) -> Dict[str, Any]:
        """Execute tasks sequentially"""
        context.total_tasks = len(tasks)
        
        for task in tasks:
            try:
                logger.info(f"Executing task {task.id} sequentially")
                result = self._execute_task(task)
                context.mark_completed(task.id, result)
            except Exception as e:
                logger.error(f"Task {task.id} failed: {e}")
                context.mark_failed(task.id, str(e))
                if not self.continue_on_failure:
                    break
        
        context.end_time = datetime.now()
        return context.results
    
    def __init__(self, continue_on_failure: bool = True, **kwargs):
        super().__init__(**kwargs)
        self.continue_on_failure = continue_on_failure

class ParallelPattern(WorkflowPattern):
    """Execute independent tasks in parallel"""
    
    def execute(self, tasks: List[Task], context: WorkflowContext) -> Dict[str, Any]:
        """Execute tasks in parallel"""
        context.total_tasks = len(tasks)
        futures = {}
        
        # Submit all tasks
        for task in tasks:
            if not task.dependencies:  # Only parallelize independent tasks
                future = self.executor.submit(self._execute_task, task)
                futures[future] = task
            else:
                # Handle dependent tasks sequentially
                try:
                    result = self._execute_task(task)
                    context.mark_completed(task.id, result)
                except Exception as e:
                    context.mark_failed(task.id, str(e))
        
        # Collect results
        for future in as_completed(futures):
            task = futures[future]
            try:
                result = future.result()
                context.mark_completed(task.id, result)
            except Exception as e:
                logger.error(f"Task {task.id} failed: {e}")
                context.mark_failed(task.id, str(e))
        
        context.end_time = datetime.now()
        return context.results

class PipelinePattern(WorkflowPattern):
    """Execute tasks in pipeline stages"""
    
    def __init__(self, stages: List[List[Task]], **kwargs):
        super().__init__(**kwargs)
        self.stages = stages
    
    def execute(self, tasks: List[Task], context: WorkflowContext) -> Dict[str, Any]:
        """Execute pipeline stages"""
        context.total_tasks = sum(len(stage) for stage in self.stages)
        
        for stage_num, stage_tasks in enumerate(self.stages):
            logger.info(f"Executing pipeline stage {stage_num + 1}")
            
            # Execute tasks in current stage in parallel
            stage_futures = {}
            for task in stage_tasks:
                future = self.executor.submit(self._execute_task, task)
                stage_futures[future] = task
            
            # Wait for all tasks in stage to complete
            stage_failed = False
            for future in as_completed(stage_futures):
                task = stage_futures[future]
                try:
                    result = future.result()
                    context.mark_completed(task.id, result)
                except Exception as e:
                    logger.error(f"Task {task.id} failed in stage {stage_num + 1}: {e}")
                    context.mark_failed(task.id, str(e))
                    stage_failed = True
            
            # Stop pipeline if stage failed
            if stage_failed and not getattr(self, 'continue_on_stage_failure', False):
                logger.warning(f"Pipeline stopped at stage {stage_num + 1} due to failures")
                break
        
        context.end_time = datetime.now()
        return context.results

class HubSpokePattern(WorkflowPattern):
    """Central hub coordinates execution across multiple spokes (terminals)"""
    
    def __init__(self, terminal_mapping: Dict[str, List[Task]], **kwargs):
        super().__init__(**kwargs)
        self.terminal_mapping = terminal_mapping
    
    def execute(self, tasks: List[Task], context: WorkflowContext) -> Dict[str, Any]:
        """Execute tasks using hub-spoke coordination"""
        context.total_tasks = sum(len(tasks) for tasks in self.terminal_mapping.values())
        
        # Execute tasks per terminal (spoke)
        spoke_futures = {}
        for terminal, terminal_tasks in self.terminal_mapping.items():
            future = self.executor.submit(self._execute_spoke, terminal, terminal_tasks, context)
            spoke_futures[future] = terminal
        
        # Collect results from all spokes
        for future in as_completed(spoke_futures):
            terminal = spoke_futures[future]
            try:
                future.result()
                logger.info(f"Spoke {terminal} completed successfully")
            except Exception as e:
                logger.error(f"Spoke {terminal} failed: {e}")
                # Mark all tasks in this spoke as failed
                for task in self.terminal_mapping[terminal]:
                    context.mark_failed(task.id, f"Spoke failure: {e}")
        
        context.end_time = datetime.now()
        return context.results
    
    def _execute_spoke(self, terminal: str, tasks: List[Task], context: WorkflowContext):
        """Execute tasks within a single spoke"""
        logger.info(f"Executing {len(tasks)} tasks on spoke {terminal}")
        
        for task in tasks:
            try:
                result = self._execute_task(task)
                context.mark_completed(task.id, result)
            except Exception as e:
                context.mark_failed(task.id, str(e))
                raise

class DynamicPattern(WorkflowPattern):
    """Dynamically adapt execution strategy based on runtime conditions"""
    
    def __init__(self, strategy_selector: Optional[Callable] = None, **kwargs):
        super().__init__(**kwargs)
        self.strategy_selector = strategy_selector or self._default_strategy_selector
        self.patterns = {
            "sequential": SequentialPattern(**kwargs),
            "parallel": ParallelPattern(**kwargs),
            "pipeline": PipelinePattern(stages=[], **kwargs),
            "hub_spoke": HubSpokePattern(terminal_mapping={}, **kwargs)
        }
    
    def execute(self, tasks: List[Task], context: WorkflowContext) -> Dict[str, Any]:
        """Execute tasks using dynamically selected pattern"""
        # Select strategy based on current conditions
        strategy = self.strategy_selector(tasks, context)
        pattern = self.patterns.get(strategy)
        
        if not pattern:
            logger.warning(f"Unknown strategy {strategy}, falling back to sequential")
            pattern = self.patterns["sequential"]
        
        logger.info(f"Using {strategy} pattern for {len(tasks)} tasks")
        return pattern.execute(tasks, context)
    
    def _default_strategy_selector(self, tasks: List[Task], context: WorkflowContext) -> str:
        """Default strategy selection logic"""
        # If tasks have dependencies, use sequential
        if any(task.dependencies for task in tasks):
            return "sequential"
        
        # If many independent tasks, use parallel
        if len(tasks) > 5:
            return "parallel"
        
        # Default to sequential for small task sets
        return "sequential"

class MapReducePattern(WorkflowPattern):
    """Map tasks to workers and reduce results"""
    
    def __init__(self, mapper: Callable, reducer: Callable, **kwargs):
        super().__init__(**kwargs)
        self.mapper = mapper
        self.reducer = reducer
    
    def execute(self, tasks: List[Task], context: WorkflowContext) -> Dict[str, Any]:
        """Execute map-reduce pattern"""
        context.total_tasks = len(tasks)
        
        # Map phase - execute tasks in parallel
        map_futures = {}
        for task in tasks:
            future = self.executor.submit(self.mapper, task)
            map_futures[future] = task
        
        # Collect map results
        map_results = []
        for future in as_completed(map_futures):
            task = map_futures[future]
            try:
                result = future.result()
                map_results.append(result)
                context.mark_completed(task.id, result)
            except Exception as e:
                logger.error(f"Map failed for task {task.id}: {e}")
                context.mark_failed(task.id, str(e))
        
        # Reduce phase
        try:
            final_result = self.reducer(map_results)
            context.results["_final_result"] = final_result
        except Exception as e:
            logger.error(f"Reduce phase failed: {e}")
            context.results["_reduce_error"] = str(e)
        
        context.end_time = datetime.now()
        return context.results

class RetryPattern(WorkflowPattern):
    """Execute tasks with retry logic"""
    
    def __init__(self, max_retries: int = 3, backoff_factor: float = 2.0, **kwargs):
        super().__init__(**kwargs)
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
    
    def execute(self, tasks: List[Task], context: WorkflowContext) -> Dict[str, Any]:
        """Execute tasks with retry logic"""
        context.total_tasks = len(tasks)
        
        for task in tasks:
            retry_count = 0
            success = False
            
            while retry_count <= self.max_retries and not success:
                try:
                    result = self._execute_task(task)
                    context.mark_completed(task.id, result)
                    success = True
                except Exception as e:
                    retry_count += 1
                    if retry_count > self.max_retries:
                        logger.error(f"Task {task.id} failed after {self.max_retries} retries")
                        context.mark_failed(task.id, str(e))
                    else:
                        wait_time = self.backoff_factor ** retry_count
                        logger.warning(f"Retrying task {task.id} after {wait_time}s (attempt {retry_count})")
                        time.sleep(wait_time)
        
        context.end_time = datetime.now()
        return context.results

# Factory for creating workflow patterns
class WorkflowFactory:
    """Factory for creating workflow patterns"""
    
    _patterns = {
        "sequential": SequentialPattern,
        "parallel": ParallelPattern,
        "pipeline": PipelinePattern,
        "hub_spoke": HubSpokePattern,
        "dynamic": DynamicPattern,
        "map_reduce": MapReducePattern,
        "retry": RetryPattern
    }
    
    @classmethod
    def create(cls, pattern_name: str, **kwargs) -> WorkflowPattern:
        """Create a workflow pattern by name"""
        pattern_class = cls._patterns.get(pattern_name)
        if not pattern_class:
            raise ValueError(f"Unknown pattern: {pattern_name}")
        
        return pattern_class(**kwargs)
    
    @classmethod
    def register(cls, name: str, pattern_class: type):
        """Register a custom pattern"""
        if not issubclass(pattern_class, WorkflowPattern):
            raise TypeError("Pattern class must inherit from WorkflowPattern")
        
        cls._patterns[name] = pattern_class

# Example usage
if __name__ == "__main__":
    # Example tasks
    tasks = [
        Task(id="task1", description="Process data", requirements=["data"]),
        Task(id="task2", description="Generate report", requirements=["report"]),
        Task(id="task3", description="Send notification", requirements=["notify"])
    ]
    
    # Create context
    context = WorkflowContext(start_time=datetime.now())
    
    # Execute using parallel pattern
    pattern = WorkflowFactory.create("parallel", max_workers=3)
    results = pattern.execute(tasks, context)
    
    print(f"Completed: {context.completed_tasks}/{context.total_tasks}")
    print(f"Success rate: {context.get_success_rate():.2%}")