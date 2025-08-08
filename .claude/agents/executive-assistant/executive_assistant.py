#!/usr/bin/env python3
"""
Executive Assistant - Advanced Multi-Agent Orchestration System
Combines workflow orchestration with autonomous terminal coordination
"""

import asyncio
import json
import logging
import os
import sys
import time
from abc import ABC, abstractmethod
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Any
import heapq
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

# Import from shared models to avoid circular imports
from models import Task, Priority, TaskStatus, WorkflowPattern, TaskResult
from agent_capabilities import AgentCapabilities

# Configuration from environment with validation
def get_base_path() -> Path:
    """Get base path from environment or default"""
    base_path_str = os.environ.get(
        "AURIEL_BASE_PATH",
        os.path.expanduser("~/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp")
    )
    return Path(base_path_str)

BASE_PATH = get_base_path()
# Use persistent storage instead of /tmp
LOG_DIR = BASE_PATH / ".claude" / "agents" / "executive-assistant" / "logs"
LOG_DIR.mkdir(exist_ok=True, parents=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / "executive.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("ExecutiveAssistant")


class ExecutionHistory:
    """Manages execution history with size limit to prevent memory leaks"""
    
    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self.history = deque(maxlen=max_size)
        self._lock = threading.Lock()
    
    def add(self, task_result: TaskResult):
        """Add a task result to history"""
        with self._lock:
            self.history.append(task_result)
    
    def get_recent(self, count: int = 100) -> List[TaskResult]:
        """Get recent task results"""
        with self._lock:
            return list(self.history)[-count:]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get execution statistics"""
        with self._lock:
            if not self.history:
                return {
                    "total_tasks": 0,
                    "success_rate": 0.0,
                    "avg_duration": 0.0
                }
            
            total = len(self.history)
            successful = sum(1 for r in self.history if r.status == "completed")
            durations = [r.duration for r in self.history if r.duration > 0]
            
            return {
                "total_tasks": total,
                "success_rate": successful / total if total > 0 else 0.0,
                "avg_duration": sum(durations) / len(durations) if durations else 0.0,
                "failed_tasks": total - successful
            }


class WorkflowEngine:
    """Handles workflow patterns and execution strategies with retry logic"""
    
    def __init__(self):
        self.patterns = {
            WorkflowPattern.SEQUENTIAL: self._sequential_execution,
            WorkflowPattern.PARALLEL: self._parallel_execution,
            WorkflowPattern.HUB_SPOKE: self._hub_spoke_execution,
            WorkflowPattern.DYNAMIC: self._dynamic_execution
        }
        self.executor = ThreadPoolExecutor(max_workers=5)
    
    def execute_workflow(self, tasks: List[Task], pattern: WorkflowPattern) -> Dict[str, Any]:
        """Execute tasks using specified workflow pattern"""
        execution_func = self.patterns.get(pattern, self._sequential_execution)
        return execution_func(tasks)
    
    def _sequential_execution(self, tasks: List[Task]) -> Dict[str, Any]:
        """Execute tasks one after another"""
        results = {}
        for task in tasks:
            task.status = TaskStatus.RUNNING
            result = self._execute_with_retry(task)
            results[task.id] = result
        return results
    
    def _parallel_execution(self, tasks: List[Task]) -> Dict[str, Any]:
        """Execute independent tasks in parallel"""
        futures = []
        results = {}
        
        for task in tasks:
            if not task.dependencies:  # Only parallelize independent tasks
                future = self.executor.submit(self._execute_single_task_with_retry, task)
                futures.append((task.id, future))
        
        for task_id, future in futures:
            try:
                result = future.result(timeout=300)
                results[task_id] = result
            except Exception as e:
                results[task_id] = {"status": "failed", "error": str(e)}
        
        return results
    
    def _hub_spoke_execution(self, tasks: List[Task]) -> Dict[str, Any]:
        """Central coordination with distributed execution"""
        # Group tasks by terminal
        terminal_tasks = {}
        for task in tasks:
            terminal = AgentCapabilities.get_terminal_for_agent(task.agent)
            if terminal not in terminal_tasks:
                terminal_tasks[terminal] = []
            terminal_tasks[terminal].append(task)
        
        # Execute per terminal
        results = {}
        for terminal, terminal_task_list in terminal_tasks.items():
            results.update(self._parallel_execution(terminal_task_list))
        
        return results
    
    def _dynamic_execution(self, tasks: List[Task]) -> Dict[str, Any]:
        """Adaptive execution based on system state"""
        # Implement dynamic routing based on current load
        # For now, fall back to hub-spoke
        return self._hub_spoke_execution(tasks)
    
    def _execute_single_task_with_retry(self, task: Task) -> Dict[str, Any]:
        """Execute a single task with retry logic"""
        while task.retry_count < task.max_retries:
            try:
                return self._execute_single_task(task)
            except Exception as e:
                task.retry_count += 1
                if task.retry_count >= task.max_retries:
                    logger.error(f"Task {task.id} failed after {task.max_retries} retries: {e}")
                    raise
                wait_time = 2 ** task.retry_count  # Exponential backoff
                logger.warning(f"Retry {task.retry_count} for task {task.id} after {wait_time}s: {e}")
                time.sleep(wait_time)
        
        return {"status": "failed", "error": "Max retries exceeded"}
    
    def _execute_single_task(self, task: Task) -> Dict[str, Any]:
        """Execute a single task"""
        start_time = time.time()
        task.status = TaskStatus.RUNNING
        
        try:
            # Simulate task execution
            time.sleep(0.05 + task.complexity * 0.1)
            
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now()
            
            return {
                "status": "completed",
                "duration": time.time() - start_time,
                "agent": task.agent
            }
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error = str(e)
            raise
    
    def _execute_with_retry(self, task: Task) -> Dict[str, Any]:
        """Wrapper for retry logic"""
        return self._execute_single_task_with_retry(task)

class ExecutiveAssistant:
    """Main orchestration system combining workflow and terminal management"""
    
    # Reduced limits for stability
    MAX_TERMINALS = 10  # Reduced from 15
    MAX_TASKS_PER_TERMINAL = 3
    TERMINAL_IDLE_TIMEOUT = 300  # 5 minutes
    
    def __init__(self, dynamic_terminals: bool = True, max_history_size: int = 1000):
        self.base_path = BASE_PATH
        self._task_queue = []  # Using heapq for priority queue (internal)
        self._task_queue_lock = threading.Lock()  # Thread safety for queue
        self.active_tasks: Dict[str, Task] = {}
        self.completed_tasks: Dict[str, Task] = {}
        self.blocked_tasks: Dict[str, Task] = {}
        
        self.workflow_engine = WorkflowEngine()
        self.capabilities = AgentCapabilities()
        self.dynamic_terminals = dynamic_terminals
        
        # Initialize execution history with size limit
        self.execution_history = ExecutionHistory(max_size=max_history_size)
        
        # Initialize with basic terminals, will expand based on workload
        self.terminals = {}
        self.terminal_count = 0
        self._initialize_dynamic_terminals()
        
        self.metrics = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "avg_completion_time": 0,
            "agent_utilization": {},
            "terminal_efficiency": {}
        }
        
        self._stop_flag = threading.Event()
        self._lock = threading.Lock()
    
    def _initialize_dynamic_terminals(self):
        """Initialize terminals dynamically based on workload analysis"""
        # Start with core terminals that are always needed
        core_terminals = {
            "T1": {
                "name": "Infrastructure & DevOps",
                "workspace": str(self.base_path),
                "agents": ["devops-engineer", "database-architect", "performance-optimizer", "backend-specialist"],
                "status": "ready",
                "load": 0,
                "priority": "core"
            },
            "T2": {
                "name": "AI Systems",
                "workspace": str(self.base_path),
                "agents": ["ai-ml-engineer", "video-processor", "memory-manager", "video-ai-specialist"],
                "status": "ready",
                "load": 0,
                "priority": "core"
            },
            "T3": {
                "name": "Testing & QA",
                "workspace": str(self.base_path),
                "agents": ["test-qa-specialist", "code-reviewer", "security-officer", "debugging-specialist"],
                "status": "ready",
                "load": 0,
                "priority": "core"
            }
        }
        
        # Add core terminals
        for tid, config in core_terminals.items():
            self.terminals[tid] = config
            self.terminal_count = max(self.terminal_count, int(tid[1:]))
    
    def _analyze_workload_requirements(self, tasks: List[Task]) -> Dict[str, int]:
        """Analyze tasks to determine optimal terminal allocation"""
        agent_demand = {}
        
        # Count agent requirements
        for task in tasks:
            if task.agent:
                agent_demand[task.agent] = agent_demand.get(task.agent, 0) + 1
        
        # Determine terminal needs based on agent demand
        terminal_needs = {
            "frontend": sum(1 for agent, count in agent_demand.items() 
                          if agent in ["frontend-specialist", "ui-ux-design-expert", "tailwind-css-expert"]),
            "backend": sum(1 for agent, count in agent_demand.items() 
                         if agent in ["backend-specialist", "fullstack-developer"]),
            "database": sum(1 for agent, count in agent_demand.items() 
                          if agent in ["directus-specialist", "supabase-specialist"]),
            "documentation": sum(1 for agent, count in agent_demand.items() 
                               if agent in ["documentation-expert", "context-manager"]),
            "integration": sum(1 for agent, count in agent_demand.items() 
                             if agent in ["integration-specialist", "edge-functions-dev"])
        }
        
        return terminal_needs
    
    def _spawn_terminal(self, focus: str, agents: List[str]) -> str:
        """Dynamically spawn a new terminal for specific workload"""
        if self.terminal_count >= self.MAX_TERMINALS:
            logger.warning(f"Cannot spawn new terminal: limit of {self.MAX_TERMINALS} reached")
            return None
            
        self.terminal_count += 1
        terminal_id = f"T{self.terminal_count}"
        
        # Determine workspace based on focus
        workspace = str(self.base_path)
        if focus in ["frontend", "ui"]:
            ui_path = self.base_path / "auriel-ai-dashboard-v0-ui-dev"
            if ui_path.exists():
                workspace = str(ui_path)
            else:
                logger.warning(f"UI workspace not found at {ui_path}, using base path")
        
        self.terminals[terminal_id] = {
            "name": f"Dynamic {focus.title()} Terminal",
            "workspace": workspace,
            "agents": agents,
            "status": "ready",
            "load": 0,
            "priority": "dynamic",
            "spawned_at": datetime.now(),
            "last_activity": datetime.now()
        }
        
        logger.info(f"Spawned new terminal {terminal_id} for {focus} workload")
        return terminal_id
    
    def optimize_terminal_allocation(self, tasks: List[Task]):
        """Optimize terminal allocation based on current workload"""
        if not self.dynamic_terminals:
            return
        
        # Analyze workload
        needs = self._analyze_workload_requirements(tasks)
        
        # Check if we need frontend terminals
        if needs["frontend"] > 2 and self.terminal_count < self.MAX_TERMINALS:
            self._spawn_terminal("frontend", ["frontend-specialist", "ui-ux-design-expert"])
        
        # Check if we need backend terminals
        if needs["backend"] > 2 and self.terminal_count < self.MAX_TERMINALS:
            self._spawn_terminal("backend", ["backend-specialist", "fullstack-developer"])
        
        # Check if we need database terminals
        if needs["database"] > 1 and self.terminal_count < self.MAX_TERMINALS:
            self._spawn_terminal("database", ["directus-specialist", "supabase-specialist"])
        
        # Check if we need documentation terminals
        if needs["documentation"] > 0 and self.terminal_count < self.MAX_TERMINALS:
            self._spawn_terminal("documentation", ["documentation-expert", "context-manager"])
        
        # Check for underutilized terminals to potentially shut down
        self._optimize_terminal_usage()
    
    def _optimize_terminal_usage(self):
        """Optimize terminal usage by shutting down idle terminals"""
        current_time = datetime.now()
        
        for tid, terminal in list(self.terminals.items()):
            # Don't shut down core terminals
            if terminal.get("priority") == "core":
                continue
            
            # Check if terminal has been idle
            if terminal["load"] == 0 and "last_activity" in terminal:
                idle_time = (current_time - terminal["last_activity"]).total_seconds()
                if idle_time > self.TERMINAL_IDLE_TIMEOUT:
                    logger.info(f"Shutting down idle terminal {tid}")
                    del self.terminals[tid]
    
    def decompose_task(self, description: str, requirements: List[str]) -> List[Task]:
        """Decompose complex task into atomic units"""
        # Input validation
        if not description or not isinstance(description, str):
            raise ValueError("Task description must be a non-empty string")
        
        if not isinstance(requirements, list):
            raise ValueError("Requirements must be a list")
        
        # Sanitize input
        description = description.strip()[:1000]  # Limit description length
        requirements = [str(req).strip()[:100] for req in requirements if req][:20]  # Limit requirements
        
        # Analyze task complexity
        complexity = self._assess_complexity(description, requirements)
        
        # If simple, return single task
        if complexity < 0.3:
            agent = AgentCapabilities.find_best_agent(requirements)
            return [Task(
                id=f"task_{int(time.time()*1000)}",
                description=description,
                agent=agent,
                requirements=requirements,
                complexity=complexity
            )]
        
        # For complex tasks, decompose
        subtasks = []
        task_components = self._identify_components(description, requirements)
        
        for i, component in enumerate(task_components):
            agent = AgentCapabilities.find_best_agent(component["requirements"])
            subtasks.append(Task(
                id=f"task_{int(time.time()*1000)}_{i}",
                description=component["description"],
                agent=agent,
                requirements=component["requirements"],
                complexity=component["complexity"],
                dependencies=component.get("dependencies", set())
            ))
        
        return subtasks
    
    def route_task(self, task: Task) -> str:
        """Route task to optimal agent and terminal"""
        # Input validation
        if not isinstance(task, Task):
            raise ValueError("Invalid task object")
        
        if not task.id or not task.description:
            raise ValueError("Task must have id and description")
        
        # Find best agent if not specified
        if not task.agent:
            task.agent = AgentCapabilities.find_best_agent(task.requirements)
        
        # Find optimal terminal dynamically
        task.terminal = self._find_optimal_terminal(task.agent)
        
        # If no suitable terminal exists and we can spawn more
        if not task.terminal and self.dynamic_terminals and self.terminal_count < self.MAX_TERMINALS:
            # Determine focus area for the agent
            focus = self._determine_agent_focus(task.agent)
            task.terminal = self._spawn_terminal(focus, [task.agent])
        
        # Add to queue
        with self._lock:
            with self._task_queue_lock:
                heapq.heappush(self._task_queue, task)
        
        logger.info(f"Routed task {task.id} to {task.agent} on {task.terminal}")
        return task.id
    
    def _find_optimal_terminal(self, agent: str) -> Optional[str]:
        """Find the best terminal for an agent based on current load"""
        suitable_terminals = []
        
        for tid, terminal in self.terminals.items():
            if agent in terminal["agents"] and terminal["status"] == "ready":
                # Check if terminal is not overloaded
                if terminal["load"] < self.MAX_TASKS_PER_TERMINAL:
                    suitable_terminals.append((terminal["load"], tid))
        
        if suitable_terminals:
            # Return terminal with lowest load
            suitable_terminals.sort()
            return suitable_terminals[0][1]
        
        return None
    
    def _determine_agent_focus(self, agent: str) -> str:
        """Determine the focus area for an agent"""
        focus_map = {
            "frontend-specialist": "frontend",
            "ui-ux-design-expert": "frontend",
            "tailwind-css-expert": "frontend",
            "backend-specialist": "backend",
            "fullstack-developer": "backend",
            "directus-specialist": "database",
            "supabase-specialist": "database",
            "documentation-expert": "documentation",
            "integration-specialist": "integration"
        }
        return focus_map.get(agent, "general")
    
    def process_queue(self):
        """Process tasks from the priority queue"""
        while not self._stop_flag.is_set():
            task = None
            
            # Get task from queue with lock
            with self._lock:
                if self._task_queue:
                    # Get highest priority task
                    with self._task_queue_lock:
                        task = heapq.heappop(self._task_queue)
            
            # Process task outside of lock to avoid blocking
            if task:
                # Check dependencies
                if self._check_dependencies(task):
                    self._execute_task(task)
                else:
                    # Re-queue if dependencies not met
                    task.status = TaskStatus.BLOCKED
                    self.blocked_tasks[task.id] = task
            else:
                # Sleep outside of lock when queue is empty
                time.sleep(0.1)
    
    def _check_dependencies(self, task: Task) -> bool:
        """Check if task dependencies are satisfied"""
        for dep_id in task.dependencies:
            if dep_id not in self.completed_tasks:
                return False
            if self.completed_tasks[dep_id].status != TaskStatus.COMPLETED:
                return False
        return True
    
    def _execute_task(self, task: Task):
        """Execute a task using appropriate workflow pattern"""
        task.started_at = datetime.now()
        task.status = TaskStatus.RUNNING
        self.active_tasks[task.id] = task
        
        # Update terminal activity
        if task.terminal and task.terminal in self.terminals:
            self.terminals[task.terminal]["last_activity"] = datetime.now()
        
        # Determine workflow pattern
        pattern = self._determine_pattern([task])
        
        # Execute using workflow engine
        results = self.workflow_engine.execute_workflow([task], pattern)
        
        # Update task status
        result = results.get(task.id, {})
        if result.get("status") == "completed":
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now()
            self.completed_tasks[task.id] = task
            self._update_metrics(task)
            
            # Add to execution history
            duration = (task.completed_at - task.started_at).total_seconds() if task.started_at else 0
            task_result = TaskResult(
                task_id=task.id,
                status="completed",
                duration=duration,
                agent=task.agent,
                output=result
            )
            self.execution_history.add(task_result)
        else:
            task.status = TaskStatus.FAILED
            task.error = result.get("error", "Unknown error")
            self.metrics["tasks_failed"] += 1
            
            # Add failure to execution history
            task_result = TaskResult(
                task_id=task.id,
                status="failed",
                duration=0,
                agent=task.agent,
                error=task.error
            )
            self.execution_history.add(task_result)
        
        # Remove from active tasks
        self.active_tasks.pop(task.id, None)
        
        # Check blocked tasks
        self._check_blocked_tasks()
    
    def _determine_pattern(self, tasks: List[Task]) -> WorkflowPattern:
        """Determine optimal workflow pattern for tasks"""
        if len(tasks) == 1:
            return WorkflowPattern.SEQUENTIAL
        
        # Check for dependencies
        has_dependencies = any(task.dependencies for task in tasks)
        if has_dependencies:
            return WorkflowPattern.HUB_SPOKE
        
        # Check if tasks can be parallelized
        unique_terminals = len(set(task.terminal for task in tasks))
        if unique_terminals > 1:
            return WorkflowPattern.PARALLEL
        
        return WorkflowPattern.DYNAMIC
    
    def _check_blocked_tasks(self):
        """Check if any blocked tasks can now proceed"""
        unblocked = []
        for task_id, task in self.blocked_tasks.items():
            if self._check_dependencies(task):
                unblocked.append(task_id)
                task.status = TaskStatus.QUEUED
                with self._lock:
                    with self._task_queue_lock:
                        heapq.heappush(self._task_queue, task)
        
        for task_id in unblocked:
            self.blocked_tasks.pop(task_id, None)
    
    def _assess_complexity(self, description: str, requirements: List[str]) -> float:
        """Assess task complexity (0-1 scale)"""
        # Simple heuristic based on description length and requirements
        desc_complexity = min(len(description) / 500, 0.5)
        req_complexity = min(len(requirements) / 10, 0.5)
        return desc_complexity + req_complexity
    
    def _identify_components(self, description: str, requirements: List[str]) -> List[Dict]:
        """Identify components of a complex task"""
        # Simplified component identification
        components = []
        
        # Check for deployment-related patterns
        if any(r in requirements for r in ["deployment", "deploy", "infrastructure"]):
            components.append({
                "description": f"Infrastructure setup for: {description}",
                "requirements": ["docker", "infrastructure", "devops"],
                "complexity": 0.4
            })
            components.append({
                "description": f"Service deployment for: {description}",
                "requirements": ["deployment", "ci_cd", "orchestration"],
                "complexity": 0.3
            })
        
        # Check for monitoring patterns
        if any(r in requirements for r in ["monitoring", "observability", "metrics"]):
            components.append({
                "description": f"Monitoring setup for: {description}",
                "requirements": ["monitoring", "prometheus", "grafana"],
                "complexity": 0.3
            })
        
        # Check for common patterns
        if any(r in requirements for r in ["frontend", "backend", "database"]):
            if "frontend" in requirements:
                components.append({
                    "description": f"Frontend: {description}",
                    "requirements": ["react", "ui_components"],
                    "complexity": 0.3
                })
            if "backend" in requirements:
                components.append({
                    "description": f"Backend: {description}",
                    "requirements": ["api", "database"],
                    "complexity": 0.4,
                    "dependencies": set()
                })
            if "testing" in requirements:
                components.append({
                    "description": f"Testing: {description}",
                    "requirements": ["testing", "integration"],
                    "complexity": 0.3,
                    "dependencies": {c["description"] for c in components[:2]}
                })
        else:
            # Default to single component
            components.append({
                "description": description,
                "requirements": requirements,
                "complexity": 0.5
            })
        
        return components
    
    def _update_metrics(self, task: Task):
        """Update performance metrics"""
        self.metrics["tasks_completed"] += 1
        
        # Update completion time
        if task.started_at and task.completed_at:
            duration = (task.completed_at - task.started_at).total_seconds()
            current_avg = self.metrics["avg_completion_time"]
            total_tasks = self.metrics["tasks_completed"]
            self.metrics["avg_completion_time"] = (
                (current_avg * (total_tasks - 1) + duration) / total_tasks
            )
        
        # Update agent utilization
        if task.agent:
            if task.agent not in self.metrics["agent_utilization"]:
                self.metrics["agent_utilization"][task.agent] = 0
            self.metrics["agent_utilization"][task.agent] += 1
    
    def get_status(self) -> Dict[str, Any]:
        """Get current system status"""
        return {
            "queued_tasks": len(self._task_queue),
            "active_tasks": len(self.active_tasks),
            "completed_tasks": len(self.completed_tasks),
            "blocked_tasks": len(self.blocked_tasks),
            "terminals": {
                tid: {"status": t["status"], "load": t["load"]} 
                for tid, t in self.terminals.items()
            },
            "metrics": self.metrics,
            "execution_history": self.execution_history.get_stats()
        }
    
    def save_state(self):
        """Save current state for recovery"""
        state = {
            "timestamp": datetime.now().isoformat(),
            "status": self.get_status(),
            "queued_tasks": [
                {"id": t.id, "description": t.description, "priority": t.priority.name}
                for t in self._task_queue
            ],
            "completed_count": len(self.completed_tasks)
        }
        
        state_file = LOG_DIR / "executive_state.json"
        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)
    
    def _monitor_system_health(self):
        """Monitor and optimize system health"""
        # Check terminal loads
        for terminal_id, terminal in self.terminals.items():
            active_count = sum(
                1 for task in self.active_tasks.values() 
                if task.terminal == terminal_id
            )
            terminal["load"] = active_count
            
            # Mark as busy if overloaded
            if active_count >= self.MAX_TASKS_PER_TERMINAL:
                terminal["status"] = "busy"
            else:
                terminal["status"] = "ready"
    
    def start(self):
        """Start the executive assistant"""
        logger.info("Starting Executive Assistant")
        
        # Start queue processor in thread
        processor_thread = threading.Thread(target=self.process_queue, daemon=True)
        processor_thread.start()
        
        # Main loop for monitoring and optimization
        while not self._stop_flag.is_set():
            try:
                # Save state periodically
                self.save_state()
                
                # Check system health
                self._monitor_system_health()
                
                time.sleep(5)
            except KeyboardInterrupt:
                logger.info("Shutdown requested")
                self.stop()
                break
    
    def stop(self):
        """Stop the executive assistant"""
        logger.info("Stopping Executive Assistant")
        self._stop_flag.set()
        self.save_state()
        self.workflow_engine.executor.shutdown(wait=True)
    
    def get_queue_size(self) -> int:
        """Get current task queue size"""
        with self._task_queue_lock:
            return len(self._task_queue)
    
    # Provide Queue-like interface for compatibility
    @property
    def task_queue(self):
        """Access to task queue with additional methods"""
        class QueueWrapper:
            def __init__(self, queue, lock):
                self._queue = queue
                self._lock = lock
            
            def qsize(self):
                with self._lock:
                    return len(self._queue)
            
            def __len__(self):
                return len(self._queue)
            
            def __iter__(self):
                return iter(self._queue)
            
            def __getitem__(self, key):
                return self._queue[key]
        
        return QueueWrapper(self._task_queue, self._task_queue_lock)
    
    @task_queue.setter
    def task_queue(self, value):
        """Set task queue"""
        self._task_queue = value

# CLI Interface
def main():
    """Main entry point"""
    assistant = ExecutiveAssistant()
    
    # Example: Add some initial tasks
    sample_tasks = [
        {
            "description": "Fix Directus health check",
            "requirements": ["docker", "directus", "health_check"]
        },
        {
            "description": "Implement missing AI systems",
            "requirements": ["ai_systems", "models", "training"]
        },
        {
            "description": "Run integration tests",
            "requirements": ["testing", "integration", "quality_assurance"]
        }
    ]
    
    for task_data in sample_tasks:
        tasks = assistant.decompose_task(
            task_data["description"], 
            task_data["requirements"]
        )
        for task in tasks:
            assistant.route_task(task)
    
    # Start the assistant
    assistant.start()

if __name__ == "__main__":
    main()