"""
Retraining Scheduler
====================

Manages scheduling and execution of model retraining tasks.
"""

from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
import heapq
import threading
import json
from pathlib import Path
from collections import defaultdict
import uuid

import logging

logger = logging.getLogger(__name__)


class RetrainingScheduler:
    """Schedules and manages model retraining tasks."""
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize retraining scheduler.
        
        Args:
            config_path: Path to scheduler configuration
        """
        self.config_path = config_path or Path("config/scheduler.json")
        self.config = self._load_config()
        
        # Task queue (priority queue)
        self.task_queue = []
        self.task_registry = {}
        
        # Recurring tasks
        self.recurring_tasks = {}
        
        # Task history
        self.task_history = defaultdict(list)
        
        # Thread safety
        self.lock = threading.Lock()
        
        # Task priorities
        self.priority_weights = {
            'urgent': 0,
            'high': 1,
            'normal': 2,
            'low': 3
        }
        
        # Load persisted tasks
        self._load_tasks()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load scheduler configuration."""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                return json.load(f)
        
        # Default configuration
        return {
            'max_concurrent_tasks': 3,
            'task_timeout_hours': 24,
            'retry_attempts': 3,
            'retry_delay_minutes': 30,
            'blackout_windows': [
                {'start': '02:00', 'end': '04:00', 'days': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']}
            ],
            'resource_limits': {
                'max_gpu_usage': 0.8,
                'max_memory_usage': 0.7
            }
        }
    
    def schedule_task(self, task: Dict[str, Any]) -> str:
        """
        Schedule a new task.
        
        Args:
            task: Task configuration
            
        Returns:
            Task ID
        """
        with self.lock:
            # Generate task ID if not provided
            if 'task_id' not in task:
                task['task_id'] = f"task_{uuid.uuid4().hex[:8]}"
            
            task_id = task['task_id']
            
            # Set defaults
            task.setdefault('priority', 'normal')
            task.setdefault('scheduled_time', datetime.now())
            task.setdefault('status', 'scheduled')
            task.setdefault('attempts', 0)
            task.setdefault('created_at', datetime.now())
            
            # Calculate priority score
            priority_score = self._calculate_priority_score(task)
            
            # Add to queue
            heapq.heappush(self.task_queue, (priority_score, task_id))
            self.task_registry[task_id] = task
            
            # Log scheduling
            logger.info(
                f"Scheduled task {task_id}: {task.get('task_type', 'unknown')} "
                f"for {task.get('model_name', 'unknown')} with {task['priority']} priority"
            )
            
            # Persist tasks
            self._save_tasks()
            
            return task_id
    
    def schedule_recurring_task(self, config: Dict[str, Any]) -> str:
        """
        Schedule a recurring task.
        
        Args:
            config: Recurring task configuration
            
        Returns:
            Recurring task ID
        """
        recurring_id = f"recurring_{uuid.uuid4().hex[:8]}"
        
        config['recurring_id'] = recurring_id
        config['last_run'] = None
        config['next_run'] = datetime.now()
        
        self.recurring_tasks[recurring_id] = config
        
        # Schedule first instance
        task = {
            'task_type': config['task_type'],
            'model_name': config['model_name'],
            'priority': config.get('priority', 'normal'),
            'scheduled_time': config['next_run'],
            'recurring_id': recurring_id
        }
        
        self.schedule_task(task)
        
        logger.info(
            f"Scheduled recurring task {recurring_id}: "
            f"{config['task_type']} every {config['interval_hours']} hours"
        )
        
        return recurring_id
    
    def get_due_tasks(self) -> List[Dict[str, Any]]:
        """Get tasks that are due for execution."""
        with self.lock:
            due_tasks = []
            current_time = datetime.now()
            
            # Check blackout windows
            if self._in_blackout_window(current_time):
                return []
            
            # Get tasks due for execution
            while self.task_queue:
                priority_score, task_id = self.task_queue[0]
                
                if task_id not in self.task_registry:
                    # Task was cancelled
                    heapq.heappop(self.task_queue)
                    continue
                
                task = self.task_registry[task_id]
                
                if task['scheduled_time'] <= current_time:
                    # Check resource availability
                    if self._check_resource_availability():
                        heapq.heappop(self.task_queue)
                        task['status'] = 'queued'
                        due_tasks.append(task)
                        
                        # Handle recurring tasks
                        if 'recurring_id' in task:
                            self._schedule_next_recurrence(task['recurring_id'])
                    else:
                        # Resources not available, stop checking
                        break
                else:
                    # No more due tasks
                    break
            
            return due_tasks
    
    def _calculate_priority_score(self, task: Dict[str, Any]) -> float:
        """Calculate priority score for task scheduling."""
        # Base priority
        priority = self.priority_weights.get(task['priority'], 2)
        
        # Time component (earlier = higher priority)
        time_delta = (task['scheduled_time'] - datetime.now()).total_seconds()
        time_score = max(0, time_delta) / 3600  # Hours until scheduled
        
        # Combine scores
        return priority * 1000 + time_score
    
    def _in_blackout_window(self, check_time: datetime) -> bool:
        """Check if current time is in a blackout window."""
        current_time = check_time.time()
        current_day = check_time.strftime('%a')
        
        for window in self.config.get('blackout_windows', []):
            if current_day in window['days']:
                start_time = datetime.strptime(window['start'], '%H:%M').time()
                end_time = datetime.strptime(window['end'], '%H:%M').time()
                
                if start_time <= current_time <= end_time:
                    return True
        
        return False
    
    def _check_resource_availability(self) -> bool:
        """Check if resources are available for task execution."""
        # This is a simplified check
        # In practice, would check actual GPU/memory usage
        
        # Count running tasks
        running_count = sum(
            1 for task in self.task_registry.values()
            if task['status'] == 'running'
        )
        
        return running_count < self.config['max_concurrent_tasks']
    
    def _schedule_next_recurrence(self, recurring_id: str):
        """Schedule next instance of recurring task."""
        if recurring_id not in self.recurring_tasks:
            return
        
        config = self.recurring_tasks[recurring_id]
        
        # Update last run time
        config['last_run'] = datetime.now()
        
        # Calculate next run time
        interval_hours = config['interval_hours']
        config['next_run'] = datetime.now() + timedelta(hours=interval_hours)
        
        # Schedule next task
        task = {
            'task_type': config['task_type'],
            'model_name': config['model_name'],
            'priority': config.get('priority', 'normal'),
            'scheduled_time': config['next_run'],
            'recurring_id': recurring_id
        }
        
        self.schedule_task(task)
    
    def update_task_status(self, 
                          task_id: str,
                          status: str,
                          metadata: Optional[Dict[str, Any]] = None):
        """
        Update task status.
        
        Args:
            task_id: Task identifier
            status: New status
            metadata: Additional metadata
        """
        with self.lock:
            if task_id not in self.task_registry:
                logger.warning(f"Task {task_id} not found")
                return
            
            task = self.task_registry[task_id]
            task['status'] = status
            task[f'{status}_at'] = datetime.now()
            
            if metadata:
                task.setdefault('metadata', {}).update(metadata)
            
            # Handle completion
            if status in ['completed', 'failed']:
                # Add to history
                self.task_history[task.get('model_name', 'unknown')].append({
                    'task_id': task_id,
                    'task_type': task.get('task_type'),
                    'status': status,
                    'completed_at': datetime.now(),
                    'duration': (datetime.now() - task['created_at']).total_seconds()
                })
                
                # Handle failure
                if status == 'failed':
                    self._handle_task_failure(task)
            
            # Persist state
            self._save_tasks()
    
    def _handle_task_failure(self, task: Dict[str, Any]):
        """Handle failed task with retry logic."""
        task['attempts'] = task.get('attempts', 0) + 1
        
        if task['attempts'] < self.config['retry_attempts']:
            # Schedule retry
            retry_delay = timedelta(minutes=self.config['retry_delay_minutes'])
            
            retry_task = task.copy()
            retry_task['task_id'] = f"{task['task_id']}_retry{task['attempts']}"
            retry_task['scheduled_time'] = datetime.now() + retry_delay
            retry_task['status'] = 'scheduled'
            retry_task['parent_task_id'] = task['task_id']
            
            self.schedule_task(retry_task)
            
            logger.info(
                f"Scheduled retry for task {task['task_id']} "
                f"(attempt {task['attempts'] + 1}/{self.config['retry_attempts']})"
            )
        else:
            logger.error(
                f"Task {task['task_id']} failed after "
                f"{self.config['retry_attempts']} attempts"
            )
    
    def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a scheduled task.
        
        Args:
            task_id: Task identifier
            
        Returns:
            Success status
        """
        with self.lock:
            if task_id in self.task_registry:
                task = self.task_registry[task_id]
                
                if task['status'] in ['scheduled', 'queued']:
                    task['status'] = 'cancelled'
                    task['cancelled_at'] = datetime.now()
                    
                    # Remove from registry
                    del self.task_registry[task_id]
                    
                    logger.info(f"Cancelled task {task_id}")
                    return True
                else:
                    logger.warning(
                        f"Cannot cancel task {task_id} with status {task['status']}"
                    )
            
            return False
    
    def get_scheduled_tasks(self, 
                           model_name: Optional[str] = None,
                           status: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get scheduled tasks with optional filtering.
        
        Args:
            model_name: Filter by model name
            status: Filter by status
            
        Returns:
            List of scheduled tasks
        """
        with self.lock:
            tasks = list(self.task_registry.values())
            
            # Apply filters
            if model_name:
                tasks = [t for t in tasks if t.get('model_name') == model_name]
            
            if status:
                tasks = [t for t in tasks if t.get('status') == status]
            
            # Sort by scheduled time
            tasks.sort(key=lambda t: t['scheduled_time'])
            
            return tasks
    
    def get_task_history(self, 
                        model_name: Optional[str] = None,
                        days: int = 7) -> List[Dict[str, Any]]:
        """
        Get task execution history.
        
        Args:
            model_name: Filter by model name
            days: Number of days to look back
            
        Returns:
            Task history
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        
        history = []
        
        if model_name:
            if model_name in self.task_history:
                history = self.task_history[model_name]
        else:
            # Combine all history
            for model_history in self.task_history.values():
                history.extend(model_history)
        
        # Filter by date
        history = [
            h for h in history
            if h.get('completed_at', datetime.min) >= cutoff_date
        ]
        
        # Sort by completion time
        history.sort(key=lambda h: h.get('completed_at', datetime.min), reverse=True)
        
        return history
    
    def get_scheduler_stats(self) -> Dict[str, Any]:
        """Get scheduler statistics."""
        with self.lock:
            total_tasks = len(self.task_registry)
            
            # Status distribution
            status_dist = defaultdict(int)
            for task in self.task_registry.values():
                status_dist[task['status']] += 1
            
            # Model distribution
            model_dist = defaultdict(int)
            for task in self.task_registry.values():
                model_dist[task.get('model_name', 'unknown')] += 1
            
            # Calculate average wait time
            wait_times = []
            for task in self.task_registry.values():
                if task['status'] == 'scheduled':
                    wait_time = (task['scheduled_time'] - datetime.now()).total_seconds()
                    if wait_time > 0:
                        wait_times.append(wait_time)
            
            avg_wait_time = sum(wait_times) / len(wait_times) if wait_times else 0
            
            # History stats
            total_completed = sum(len(h) for h in self.task_history.values())
            
            recent_history = []
            for model_history in self.task_history.values():
                recent_history.extend([
                    h for h in model_history
                    if h.get('completed_at', datetime.min) >= datetime.now() - timedelta(days=1)
                ])
            
            success_rate = len([h for h in recent_history if h['status'] == 'completed']) / len(recent_history) if recent_history else 0
            
            return {
                'total_scheduled': total_tasks,
                'status_distribution': dict(status_dist),
                'model_distribution': dict(model_dist),
                'average_wait_time_seconds': avg_wait_time,
                'recurring_tasks': len(self.recurring_tasks),
                'total_completed': total_completed,
                'success_rate_24h': success_rate,
                'queue_size': len(self.task_queue)
            }
    
    def _save_tasks(self):
        """Persist tasks to disk."""
        save_path = self.config_path.parent / "scheduler_state.json"
        
        state = {
            'task_registry': {
                task_id: self._serialize_task(task)
                for task_id, task in self.task_registry.items()
            },
            'recurring_tasks': {
                recurring_id: self._serialize_task(config)
                for recurring_id, config in self.recurring_tasks.items()
            },
            'task_history': {
                model_name: [self._serialize_task(h) for h in history[-100:]]  # Keep last 100
                for model_name, history in self.task_history.items()
            }
        }
        
        try:
            with open(save_path, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save scheduler state: {e}")
    
    def _load_tasks(self):
        """Load persisted tasks from disk."""
        load_path = self.config_path.parent / "scheduler_state.json"
        
        if not load_path.exists():
            return
        
        try:
            with open(load_path, 'r') as f:
                state = json.load(f)
            
            # Load task registry
            for task_id, task_data in state.get('task_registry', {}).items():
                task = self._deserialize_task(task_data)
                if task['status'] not in ['completed', 'failed', 'cancelled']:
                    self.task_registry[task_id] = task
                    priority_score = self._calculate_priority_score(task)
                    heapq.heappush(self.task_queue, (priority_score, task_id))
            
            # Load recurring tasks
            for recurring_id, config_data in state.get('recurring_tasks', {}).items():
                self.recurring_tasks[recurring_id] = self._deserialize_task(config_data)
            
            # Load history
            for model_name, history in state.get('task_history', {}).items():
                self.task_history[model_name] = [
                    self._deserialize_task(h) for h in history
                ]
            
            logger.info(f"Loaded {len(self.task_registry)} tasks from disk")
            
        except Exception as e:
            logger.error(f"Failed to load scheduler state: {e}")
    
    def _serialize_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize task for storage."""
        serialized = task.copy()
        
        # Convert datetime objects to strings
        for key, value in serialized.items():
            if isinstance(value, datetime):
                serialized[key] = value.isoformat()
        
        return serialized
    
    def _deserialize_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Deserialize task from storage."""
        deserialized = task_data.copy()
        
        # Convert datetime strings back to objects
        datetime_fields = [
            'scheduled_time', 'created_at', 'completed_at', 
            'failed_at', 'cancelled_at', 'last_run', 'next_run'
        ]
        
        for field in datetime_fields:
            if field in deserialized and isinstance(deserialized[field], str):
                try:
                    deserialized[field] = datetime.fromisoformat(deserialized[field])
                except ValueError:
                    pass
        
        return deserialized