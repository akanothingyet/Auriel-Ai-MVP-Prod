"""
Apache Airflow Workflow Orchestration (Checkpoint 6.3)
Phase 6 Infrastructure - Claude #4

Workflow orchestration system for managing complex data pipelines,
model training, and automated tasks across all Auriel AI systems.
"""

import asyncio
import json
import logging
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
from dataclasses import dataclass, asdict
from enum import Enum
import uuid
from collections import defaultdict, deque
import sqlite3

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """Task execution status"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success" 
    FAILED = "failed"
    SKIPPED = "skipped"
    RETRY = "retry"


class DAGStatus(Enum):
    """DAG execution status"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskInstance:
    """Individual task execution instance"""
    task_id: str
    dag_id: str
    execution_date: datetime
    task_instance_id: str
    status: TaskStatus
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    duration: Optional[float] = None
    logs: str = ""
    retry_number: int = 0
    max_retries: int = 3
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class DAGRun:
    """DAG execution instance"""
    dag_id: str
    run_id: str
    execution_date: datetime
    status: DAGStatus
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    tasks: Dict[str, TaskInstance] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.tasks is None:
            self.tasks = {}
        if self.metadata is None:
            self.metadata = {}


class Task:
    """Base task definition"""
    
    def __init__(self, task_id: str, dag_id: str, task_func: Callable = None,
                 depends_on: List[str] = None, max_retries: int = 3,
                 retry_delay: timedelta = timedelta(minutes=5)):
        self.task_id = task_id
        self.dag_id = dag_id
        self.task_func = task_func
        self.depends_on = depends_on or []
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.metadata = {}
        
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute the task"""
        if self.task_func:
            return await self.task_func(context)
        else:
            raise NotImplementedError("Task function not implemented")
            
    def set_upstream(self, task: 'Task'):
        """Set upstream dependency"""
        if task.task_id not in self.depends_on:
            self.depends_on.append(task.task_id)
            
    def set_downstream(self, task: 'Task'):
        """Set downstream dependency"""
        task.set_upstream(self)


class PythonOperator(Task):
    """Execute Python function"""
    
    def __init__(self, task_id: str, dag_id: str, python_callable: Callable,
                 op_args: List = None, op_kwargs: Dict = None, **kwargs):
        super().__init__(task_id, dag_id, **kwargs)
        self.python_callable = python_callable
        self.op_args = op_args or []
        self.op_kwargs = op_kwargs or {}
        
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute Python callable"""
        try:
            # Merge context with op_kwargs
            merged_kwargs = {**self.op_kwargs, **context}
            
            # Execute function
            if asyncio.iscoroutinefunction(self.python_callable):
                result = await self.python_callable(*self.op_args, **merged_kwargs)
            else:
                result = self.python_callable(*self.op_args, **merged_kwargs)
                
            return result
            
        except Exception as e:
            logger.error(f"Error in Python operator {self.task_id}: {e}")
            raise


class BashOperator(Task):
    """Execute bash commands"""
    
    def __init__(self, task_id: str, dag_id: str, bash_command: str,
                 working_directory: str = None, **kwargs):
        super().__init__(task_id, dag_id, **kwargs)
        self.bash_command = bash_command
        self.working_directory = working_directory
        
    async def execute(self, context: Dict[str, Any]) -> str:
        """Execute bash command"""
        import subprocess
        
        try:
            process = await asyncio.create_subprocess_shell(
                self.bash_command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.working_directory
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown error"
                raise Exception(f"Bash command failed: {error_msg}")
                
            return stdout.decode()
            
        except Exception as e:
            logger.error(f"Error in Bash operator {self.task_id}: {e}")
            raise


class ModelTrainingOperator(Task):
    """Specialized operator for model training workflows"""
    
    def __init__(self, task_id: str, dag_id: str, model_config: Dict,
                 training_data_path: str, output_model_path: str, **kwargs):
        super().__init__(task_id, dag_id, **kwargs)
        self.model_config = model_config
        self.training_data_path = training_data_path
        self.output_model_path = output_model_path
        
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute model training"""
        try:
            logger.info(f"Starting model training: {self.model_config.get('model_type', 'unknown')}")
            
            # Simulate model training (in real implementation, would use actual ML frameworks)
            training_start = time.time()
            
            # Mock training process
            await asyncio.sleep(2)  # Simulate training time
            
            training_duration = time.time() - training_start
            
            # Mock training results
            training_results = {
                'model_path': self.output_model_path,
                'training_duration': training_duration,
                'accuracy': 0.85 + (0.1 * hash(self.task_id) % 100 / 100),  # Mock accuracy
                'loss': 0.3 - (0.1 * hash(self.task_id) % 100 / 100),  # Mock loss
                'epochs': self.model_config.get('epochs', 10),
                'model_size_mb': 50.0
            }
            
            logger.info(f"Model training completed: {training_results}")
            return training_results
            
        except Exception as e:
            logger.error(f"Error in model training {self.task_id}: {e}")
            raise


class DataProcessingOperator(Task):
    """Specialized operator for data processing workflows"""
    
    def __init__(self, task_id: str, dag_id: str, input_data_path: str,
                 output_data_path: str, processing_config: Dict, **kwargs):
        super().__init__(task_id, dag_id, **kwargs)
        self.input_data_path = input_data_path
        self.output_data_path = output_data_path
        self.processing_config = processing_config
        
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute data processing"""
        try:
            logger.info(f"Starting data processing: {self.processing_config.get('operation', 'unknown')}")
            
            processing_start = time.time()
            
            # Mock data processing
            await asyncio.sleep(1)  # Simulate processing time
            
            processing_duration = time.time() - processing_start
            
            # Mock processing results
            processing_results = {
                'input_path': self.input_data_path,
                'output_path': self.output_data_path,
                'processing_duration': processing_duration,
                'records_processed': 10000 + (hash(self.task_id) % 50000),
                'records_filtered': 1000 + (hash(self.task_id) % 5000),
                'output_size_mb': 100.0 + (hash(self.task_id) % 500)
            }
            
            logger.info(f"Data processing completed: {processing_results}")
            return processing_results
            
        except Exception as e:
            logger.error(f"Error in data processing {self.task_id}: {e}")
            raise


class DAG:
    """Directed Acyclic Graph definition"""
    
    def __init__(self, dag_id: str, description: str = "", 
                 schedule_interval: Optional[Union[str, timedelta]] = None,
                 start_date: datetime = None, max_active_runs: int = 1,
                 default_args: Dict = None):
        self.dag_id = dag_id
        self.description = description
        self.schedule_interval = schedule_interval
        self.start_date = start_date or datetime.now()
        self.max_active_runs = max_active_runs
        self.default_args = default_args or {}
        self.tasks = {}
        self.task_dependencies = defaultdict(list)
        
    def add_task(self, task: Task):
        """Add task to DAG"""
        task.dag_id = self.dag_id
        self.tasks[task.task_id] = task
        
        # Build dependency graph
        for dep in task.depends_on:
            self.task_dependencies[dep].append(task.task_id)
            
    def get_task_order(self) -> List[str]:
        """Get topologically sorted task order"""
        # Simple topological sort
        in_degree = defaultdict(int)
        for task_id in self.tasks:
            in_degree[task_id] = len(self.tasks[task_id].depends_on)
            
        queue = deque([task_id for task_id in self.tasks if in_degree[task_id] == 0])
        result = []
        
        while queue:
            task_id = queue.popleft()
            result.append(task_id)
            
            for dependent in self.task_dependencies[task_id]:
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)
                    
        if len(result) != len(self.tasks):
            raise ValueError(f"Circular dependency detected in DAG {self.dag_id}")
            
        return result
        
    def validate(self) -> bool:
        """Validate DAG structure"""
        try:
            # Check for circular dependencies
            self.get_task_order()
            
            # Check that all dependencies exist
            for task in self.tasks.values():
                for dep in task.depends_on:
                    if dep not in self.tasks:
                        raise ValueError(f"Task {task.task_id} depends on non-existent task {dep}")
                        
            return True
            
        except Exception as e:
            logger.error(f"DAG validation failed for {self.dag_id}: {e}")
            return False


class Scheduler:
    """DAG scheduler"""
    
    def __init__(self):
        self.dags = {}
        self.dag_runs = {}
        self.running = False
        self.scheduler_interval = 30  # seconds
        
    def register_dag(self, dag: DAG):
        """Register DAG with scheduler"""
        if not dag.validate():
            raise ValueError(f"Invalid DAG: {dag.dag_id}")
            
        self.dags[dag.dag_id] = dag
        logger.info(f"Registered DAG: {dag.dag_id}")
        
    def start(self):
        """Start the scheduler"""
        self.running = True
        threading.Thread(target=self._scheduler_loop, daemon=True).start()
        logger.info("Scheduler started")
        
    def stop(self):
        """Stop the scheduler"""
        self.running = False
        logger.info("Scheduler stopped")
        
    def _scheduler_loop(self):
        """Main scheduler loop"""
        while self.running:
            try:
                self._schedule_dag_runs()
                time.sleep(self.scheduler_interval)
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                time.sleep(5)
                
    def _schedule_dag_runs(self):
        """Schedule DAG runs based on schedule intervals"""
        current_time = datetime.now()
        
        for dag in self.dags.values():
            if dag.schedule_interval is None:
                continue
                
            # Simple scheduling logic (would be more sophisticated in real Airflow)
            should_run = False
            
            if isinstance(dag.schedule_interval, timedelta):
                # Check if enough time has passed since last run
                last_run = self._get_last_dag_run(dag.dag_id)
                if last_run is None:
                    should_run = True
                elif current_time - last_run.execution_date >= dag.schedule_interval:
                    should_run = True
                    
            elif isinstance(dag.schedule_interval, str):
                # Handle cron-like expressions (simplified)
                if dag.schedule_interval == '@daily':
                    should_run = self._should_run_daily(dag.dag_id, current_time)
                elif dag.schedule_interval == '@hourly':
                    should_run = self._should_run_hourly(dag.dag_id, current_time)
                    
            if should_run:
                self._create_dag_run(dag.dag_id, current_time)
                
    def _should_run_daily(self, dag_id: str, current_time: datetime) -> bool:
        """Check if DAG should run daily"""
        last_run = self._get_last_dag_run(dag_id)
        if last_run is None:
            return True
            
        return current_time.date() > last_run.execution_date.date()
        
    def _should_run_hourly(self, dag_id: str, current_time: datetime) -> bool:
        """Check if DAG should run hourly"""
        last_run = self._get_last_dag_run(dag_id)
        if last_run is None:
            return True
            
        return current_time.hour != last_run.execution_date.hour
        
    def _get_last_dag_run(self, dag_id: str) -> Optional[DAGRun]:
        """Get last DAG run"""
        dag_runs = [run for run in self.dag_runs.values() if run.dag_id == dag_id]
        if not dag_runs:
            return None
            
        return max(dag_runs, key=lambda x: x.execution_date)
        
    def _create_dag_run(self, dag_id: str, execution_date: datetime):
        """Create a new DAG run"""
        run_id = f"{dag_id}_{execution_date.strftime('%Y%m%d_%H%M%S')}"
        
        # Check max active runs
        active_runs = sum(1 for run in self.dag_runs.values() 
                         if run.dag_id == dag_id and run.status == DAGStatus.RUNNING)
        
        if active_runs >= self.dags[dag_id].max_active_runs:
            logger.info(f"Max active runs reached for DAG {dag_id}")
            return
            
        dag_run = DAGRun(
            dag_id=dag_id,
            run_id=run_id,
            execution_date=execution_date,
            status=DAGStatus.PENDING
        )
        
        self.dag_runs[run_id] = dag_run
        logger.info(f"Created DAG run: {run_id}")
        
    def trigger_dag(self, dag_id: str, execution_date: datetime = None) -> str:
        """Manually trigger DAG run"""
        if dag_id not in self.dags:
            raise ValueError(f"DAG {dag_id} not found")
            
        execution_date = execution_date or datetime.now()
        run_id = f"{dag_id}_{execution_date.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        
        dag_run = DAGRun(
            dag_id=dag_id,
            run_id=run_id,
            execution_date=execution_date,
            status=DAGStatus.PENDING
        )
        
        self.dag_runs[run_id] = dag_run
        logger.info(f"Manually triggered DAG run: {run_id}")
        return run_id


class Executor:
    """Execute DAG runs and tasks"""
    
    def __init__(self, max_concurrent_tasks: int = 10):
        self.max_concurrent_tasks = max_concurrent_tasks
        self.running_tasks = {}
        self.task_queue = asyncio.Queue()
        self.running = False
        
    async def start(self):
        """Start the executor"""
        self.running = True
        # Start worker tasks
        for i in range(self.max_concurrent_tasks):
            asyncio.create_task(self._worker_task())
        logger.info("Executor started")
        
    async def stop(self):
        """Stop the executor"""
        self.running = False
        logger.info("Executor stopped")
        
    async def _worker_task(self):
        """Worker task to execute queued tasks"""
        while self.running:
            try:
                # Get task from queue
                task_instance = await asyncio.wait_for(self.task_queue.get(), timeout=1.0)
                
                # Execute task
                await self._execute_task_instance(task_instance)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error in worker task: {e}")
                
    async def _execute_task_instance(self, task_instance: TaskInstance):
        """Execute a single task instance"""
        try:
            task_instance.status = TaskStatus.RUNNING
            task_instance.start_date = datetime.now()
            
            logger.info(f"Executing task: {task_instance.task_id}")
            
            # Get task definition (would be retrieved from DAG registry)
            # For now, simulate task execution
            await asyncio.sleep(1)  # Simulate work
            
            task_instance.status = TaskStatus.SUCCESS
            task_instance.end_date = datetime.now()
            task_instance.duration = (task_instance.end_date - task_instance.start_date).total_seconds()
            
            logger.info(f"Task completed: {task_instance.task_id}")
            
        except Exception as e:
            task_instance.status = TaskStatus.FAILED
            task_instance.end_date = datetime.now()
            task_instance.logs += f"Error: {str(e)}\n"
            
            logger.error(f"Task failed: {task_instance.task_id} - {e}")
            
            # Handle retries
            if task_instance.retry_number < task_instance.max_retries:
                task_instance.retry_number += 1
                task_instance.status = TaskStatus.RETRY
                logger.info(f"Retrying task: {task_instance.task_id} (attempt {task_instance.retry_number})")
                # Re-queue for retry (would implement proper delay)
                await self.task_queue.put(task_instance)
                
    def queue_task(self, task_instance: TaskInstance):
        """Queue task for execution"""
        asyncio.create_task(self.task_queue.put(task_instance))


class AirflowOrchestrator:
    """
    Main Airflow-like orchestration system for Auriel AI.
    Manages complex workflows, data pipelines, and automated tasks.
    """
    
    def __init__(self, max_concurrent_tasks: int = 10):
        self.scheduler = Scheduler()
        self.executor = Executor(max_concurrent_tasks)
        self.dags = {}
        self.running = False
        
    async def initialize(self):
        """Initialize the orchestrator"""
        try:
            # Start executor
            await self.executor.start()
            
            # Start scheduler
            self.scheduler.start()
            
            # Register default DAGs
            await self._register_default_dags()
            
            self.running = True
            logger.info("Airflow Orchestrator initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Airflow orchestrator: {e}")
            raise
            
    async def _register_default_dags(self):
        """Register default DAGs for common workflows"""
        
        # Model training pipeline
        training_dag = self._create_model_training_dag()
        self.register_dag(training_dag)
        
        # Data processing pipeline
        data_dag = self._create_data_processing_dag()
        self.register_dag(data_dag)
        
        # System maintenance pipeline
        maintenance_dag = self._create_system_maintenance_dag()
        self.register_dag(maintenance_dag)
        
    def _create_model_training_dag(self) -> DAG:
        """Create model training DAG"""
        dag = DAG(
            dag_id="model_training_pipeline",
            description="Automated model training and deployment pipeline",
            schedule_interval="@daily",
            start_date=datetime.now()
        )
        
        # Data preparation task
        data_prep = DataProcessingOperator(
            task_id="prepare_training_data",
            dag_id=dag.dag_id,
            input_data_path="/data/raw/",
            output_data_path="/data/processed/",
            processing_config={"operation": "clean_and_transform"}
        )
        
        # Model training task
        train_model = ModelTrainingOperator(
            task_id="train_model",
            dag_id=dag.dag_id,
            model_config={"model_type": "transformer", "epochs": 10},
            training_data_path="/data/processed/",
            output_model_path="/models/latest/",
            depends_on=["prepare_training_data"]
        )
        
        # Model validation task
        validate_model = PythonOperator(
            task_id="validate_model",
            dag_id=dag.dag_id,
            python_callable=self._validate_model_task,
            depends_on=["train_model"]
        )
        
        # Model deployment task
        deploy_model = PythonOperator(
            task_id="deploy_model",
            dag_id=dag.dag_id,
            python_callable=self._deploy_model_task,
            depends_on=["validate_model"]
        )
        
        dag.add_task(data_prep)
        dag.add_task(train_model)
        dag.add_task(validate_model)
        dag.add_task(deploy_model)
        
        return dag
        
    def _create_data_processing_dag(self) -> DAG:
        """Create data processing DAG"""
        dag = DAG(
            dag_id="data_processing_pipeline",
            description="Daily data processing and analytics pipeline",
            schedule_interval="@daily",
            start_date=datetime.now()
        )
        
        # Extract data
        extract_data = PythonOperator(
            task_id="extract_data",
            dag_id=dag.dag_id,
            python_callable=self._extract_data_task
        )
        
        # Transform data
        transform_data = DataProcessingOperator(
            task_id="transform_data",
            dag_id=dag.dag_id,
            input_data_path="/data/extracted/",
            output_data_path="/data/transformed/",
            processing_config={"operation": "aggregate_and_clean"},
            depends_on=["extract_data"]
        )
        
        # Load data
        load_data = PythonOperator(
            task_id="load_data",
            dag_id=dag.dag_id,
            python_callable=self._load_data_task,
            depends_on=["transform_data"]
        )
        
        dag.add_task(extract_data)
        dag.add_task(transform_data)
        dag.add_task(load_data)
        
        return dag
        
    def _create_system_maintenance_dag(self) -> DAG:
        """Create system maintenance DAG"""
        dag = DAG(
            dag_id="system_maintenance",
            description="System cleanup and maintenance tasks",
            schedule_interval="@daily",
            start_date=datetime.now()
        )
        
        # Cleanup old logs
        cleanup_logs = BashOperator(
            task_id="cleanup_old_logs",
            dag_id=dag.dag_id,
            bash_command="find /logs -name '*.log' -mtime +7 -delete"
        )
        
        # Database maintenance
        db_maintenance = PythonOperator(
            task_id="database_maintenance",
            dag_id=dag.dag_id,
            python_callable=self._database_maintenance_task
        )
        
        # System health check
        health_check = PythonOperator(
            task_id="system_health_check",
            dag_id=dag.dag_id,
            python_callable=self._health_check_task,
            depends_on=["cleanup_old_logs", "database_maintenance"]
        )
        
        dag.add_task(cleanup_logs)
        dag.add_task(db_maintenance)
        dag.add_task(health_check)
        
        return dag
        
    # Task implementations
    async def _validate_model_task(self, **context) -> bool:
        """Validate trained model"""
        logger.info("Validating model performance...")
        # Mock validation
        await asyncio.sleep(1)
        accuracy = 0.85  # Mock accuracy
        if accuracy > 0.8:
            logger.info(f"Model validation passed with accuracy: {accuracy}")
            return True
        else:
            raise Exception(f"Model validation failed with accuracy: {accuracy}")
            
    async def _deploy_model_task(self, **context) -> str:
        """Deploy validated model"""
        logger.info("Deploying model to production...")
        # Mock deployment
        await asyncio.sleep(2)
        deployment_id = f"deployment_{uuid.uuid4().hex[:8]}"
        logger.info(f"Model deployed successfully: {deployment_id}")
        return deployment_id
        
    async def _extract_data_task(self, **context) -> Dict[str, Any]:
        """Extract data from various sources"""
        logger.info("Extracting data from sources...")
        # Mock extraction
        await asyncio.sleep(1)
        return {
            "records_extracted": 50000,
            "sources": ["api", "database", "files"],
            "extraction_time": time.time()
        }
        
    async def _load_data_task(self, **context) -> Dict[str, Any]:
        """Load processed data to destination"""
        logger.info("Loading data to destination...")
        # Mock loading
        await asyncio.sleep(1)
        return {
            "records_loaded": 45000,
            "destination": "data_warehouse",
            "load_time": time.time()
        }
        
    async def _database_maintenance_task(self, **context) -> Dict[str, Any]:
        """Perform database maintenance"""
        logger.info("Performing database maintenance...")
        # Mock maintenance
        await asyncio.sleep(1)
        return {
            "tables_optimized": 10,
            "space_freed_mb": 500,
            "indexes_rebuilt": 5
        }
        
    async def _health_check_task(self, **context) -> Dict[str, Any]:
        """Perform system health check"""
        logger.info("Performing system health check...")
        # Mock health check
        await asyncio.sleep(1)
        return {
            "cpu_usage": 45.2,
            "memory_usage": 67.8,
            "disk_usage": 32.1,
            "services_running": 15,
            "health_score": 0.95
        }
        
    def register_dag(self, dag: DAG):
        """Register DAG with orchestrator"""
        self.dags[dag.dag_id] = dag
        self.scheduler.register_dag(dag)
        
    def trigger_dag_run(self, dag_id: str, execution_date: datetime = None) -> str:
        """Trigger DAG run manually"""
        return self.scheduler.trigger_dag(dag_id, execution_date)
        
    def get_dag_runs(self, dag_id: str = None, limit: int = 10) -> List[DAGRun]:
        """Get DAG runs"""
        runs = list(self.scheduler.dag_runs.values())
        
        if dag_id:
            runs = [run for run in runs if run.dag_id == dag_id]
            
        # Sort by execution date (most recent first)
        runs.sort(key=lambda x: x.execution_date, reverse=True)
        
        return runs[:limit]
        
    def get_task_instances(self, dag_id: str, run_id: str = None) -> List[TaskInstance]:
        """Get task instances"""
        if run_id:
            dag_run = self.scheduler.dag_runs.get(run_id)
            if dag_run and dag_run.dag_id == dag_id:
                return list(dag_run.tasks.values())
            return []
        else:
            # Get all task instances for DAG
            task_instances = []
            for run in self.scheduler.dag_runs.values():
                if run.dag_id == dag_id:
                    task_instances.extend(run.tasks.values())
            return task_instances
            
    def get_dag_status(self, dag_id: str) -> Dict[str, Any]:
        """Get DAG status and statistics"""
        if dag_id not in self.dags:
            return {}
            
        dag = self.dags[dag_id]
        runs = [run for run in self.scheduler.dag_runs.values() if run.dag_id == dag_id]
        
        recent_runs = sorted(runs, key=lambda x: x.execution_date, reverse=True)[:10]
        
        return {
            "dag_id": dag_id,
            "description": dag.description,
            "schedule_interval": str(dag.schedule_interval),
            "is_active": True,  # Would check if paused
            "total_runs": len(runs),
            "recent_runs": [
                {
                    "run_id": run.run_id,
                    "execution_date": run.execution_date.isoformat(),
                    "status": run.status.value,
                    "duration": (run.end_date - run.start_date).total_seconds() if run.end_date and run.start_date else None
                }
                for run in recent_runs
            ],
            "success_rate": len([r for r in runs if r.status == DAGStatus.SUCCESS]) / len(runs) if runs else 0,
            "average_duration": sum((r.end_date - r.start_date).total_seconds() for r in runs if r.end_date and r.start_date) / len(runs) if runs else 0
        }
        
    async def cleanup(self):
        """Cleanup orchestrator"""
        self.running = False
        self.scheduler.stop()
        await self.executor.stop()
        logger.info("Airflow Orchestrator cleaned up")


# Integration APIs for other Claude instances
class WorkflowAPI:
    """Simplified workflow API for other Claude instances"""
    
    def __init__(self, orchestrator: AirflowOrchestrator):
        self.orchestrator = orchestrator
        
    def create_model_training_workflow_for_claude(self, claude_instance: str, 
                                                model_config: Dict, 
                                                schedule: str = None) -> str:
        """Create model training workflow for Claude instance"""
        dag_id = f"{claude_instance}_model_training"
        
        dag = DAG(
            dag_id=dag_id,
            description=f"Model training workflow for {claude_instance}",
            schedule_interval=schedule,
            start_date=datetime.now()
        )
        
        # Customize tasks for specific Claude instance
        train_task = ModelTrainingOperator(
            task_id="train_model",
            dag_id=dag_id,
            model_config=model_config,
            training_data_path=f"/data/{claude_instance}/",
            output_model_path=f"/models/{claude_instance}/"
        )
        
        dag.add_task(train_task)
        self.orchestrator.register_dag(dag)
        
        return dag_id
        
    def create_data_pipeline_for_claude(self, claude_instance: str,
                                      processing_steps: List[Dict],
                                      schedule: str = "@daily") -> str:
        """Create data processing pipeline for Claude instance"""
        dag_id = f"{claude_instance}_data_pipeline"
        
        dag = DAG(
            dag_id=dag_id,
            description=f"Data pipeline for {claude_instance}",
            schedule_interval=schedule,
            start_date=datetime.now()
        )
        
        previous_task = None
        for i, step in enumerate(processing_steps):
            task = DataProcessingOperator(
                task_id=f"process_step_{i+1}",
                dag_id=dag_id,
                input_data_path=step.get("input_path", f"/data/{claude_instance}/input/"),
                output_data_path=step.get("output_path", f"/data/{claude_instance}/output/"),
                processing_config=step.get("config", {}),
                depends_on=[previous_task.task_id] if previous_task else []
            )
            dag.add_task(task)
            previous_task = task
            
        self.orchestrator.register_dag(dag)
        return dag_id
        
    def trigger_workflow_for_claude(self, claude_instance: str, workflow_type: str) -> str:
        """Trigger workflow for Claude instance"""
        dag_id = f"{claude_instance}_{workflow_type}"
        return self.orchestrator.trigger_dag_run(dag_id)
        
    def get_workflow_status_for_claude(self, claude_instance: str, workflow_type: str) -> Dict:
        """Get workflow status for Claude instance"""
        dag_id = f"{claude_instance}_{workflow_type}"
        return self.orchestrator.get_dag_status(dag_id)


# Global orchestrator instance
_orchestrator = None
_workflow_api = None

async def get_airflow_orchestrator() -> AirflowOrchestrator:
    """Get global orchestrator instance"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AirflowOrchestrator()
        await _orchestrator.initialize()
    return _orchestrator

async def get_workflow_api() -> WorkflowAPI:
    """Get workflow API for Claude instances"""
    global _workflow_api
    if _workflow_api is None:
        orchestrator = await get_airflow_orchestrator()
        _workflow_api = WorkflowAPI(orchestrator)
    return _workflow_api