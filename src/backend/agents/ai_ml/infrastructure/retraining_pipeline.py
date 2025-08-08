"""
Automated Model Retraining Pipeline for Auriel AI
Handles triggered retraining based on performance degradation and scheduled updates
"""

import asyncio
import logging
import json
import time
import hashlib
from typing import Dict, List, Optional, Any, Callable, Tuple
from datetime import datetime, timedelta
from pathlib import Path
from enum import Enum
from dataclasses import dataclass, asdict
import numpy as np

logger = logging.getLogger(__name__)


class TriggerType(Enum):
    """Types of retraining triggers."""
    PERFORMANCE_DEGRADATION = "performance_degradation"
    SCHEDULED = "scheduled"
    DATA_DRIFT = "data_drift"
    MANUAL = "manual"
    NEW_DATA_AVAILABLE = "new_data_available"


class RetrainingStatus(Enum):
    """Status of retraining job."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TriggerCondition:
    """Configuration for retraining triggers."""
    trigger_type: TriggerType
    metric_name: str
    threshold: float
    window_hours: int = 24
    min_samples: int = 100
    consecutive_violations: int = 3
    enabled: bool = True


@dataclass
class RetrainingConfig:
    """Configuration for model retraining."""
    model_id: str
    training_function: str  # Name of training function to call
    validation_function: str  # Name of validation function to call
    data_source_config: Dict[str, Any]
    hyperparameters: Dict[str, Any]
    resource_requirements: Dict[str, Any]
    success_criteria: Dict[str, float]  # Minimum metrics to consider retraining successful
    max_training_time_hours: int = 24
    auto_deploy_threshold: float = 0.05  # Auto-deploy if 5% improvement


@dataclass
class RetrainingJob:
    """Represents a retraining job."""
    job_id: str
    model_id: str
    trigger_type: TriggerType
    trigger_reason: str
    config: RetrainingConfig
    status: RetrainingStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result_metrics: Optional[Dict[str, float]] = None
    error_message: Optional[str] = None
    logs: List[str] = None
    
    def __post_init__(self):
        if self.logs is None:
            self.logs = []


class DataCollector:
    """Collects and prepares training data for retraining."""
    
    def __init__(self, data_storage_path: str = "./training_data"):
        self.storage_path = Path(data_storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
    async def collect_recent_data(self, model_id: str, hours_back: int = 168,
                                 min_samples: int = 1000) -> Dict[str, Any]:
        """Collect recent training data for model retraining."""
        
        # In a real implementation, this would connect to your data sources
        # For now, we'll simulate data collection
        
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        
        # Simulate data collection from various sources
        collected_data = {
            'training_samples': min_samples * 2,  # Simulate having enough data
            'data_quality_score': 0.85,
            'collection_timestamp': datetime.now().isoformat(),
            'data_sources': ['user_interactions', 'performance_logs', 'feedback_data'],
            'sample_distribution': {
                'positive_samples': int(min_samples * 0.6),
                'negative_samples': int(min_samples * 0.4)
            }
        }
        
        # Save collected data info
        data_file = self.storage_path / f"{model_id}_recent_data.json"
        
        try:
            with open(data_file, 'w') as f:
                json.dump(collected_data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save collected data info: {e}")
        
        logger.info(f"Collected {collected_data['training_samples']} samples for {model_id}")
        return collected_data
    
    async def prepare_training_dataset(self, model_id: str, 
                                     data_config: Dict[str, Any]) -> str:
        """Prepare training dataset from collected data."""
        
        # Simulate dataset preparation
        dataset_id = f"{model_id}_dataset_{int(time.time())}"
        dataset_path = self.storage_path / f"{dataset_id}.json"
        
        # Simulate data preparation steps
        preparation_steps = [
            "Data validation and cleaning",
            "Feature engineering and extraction", 
            "Data augmentation and balancing",
            "Train/validation/test split",
            "Format conversion and serialization"
        ]
        
        dataset_info = {
            'dataset_id': dataset_id,
            'model_id': model_id,
            'dataset_path': str(dataset_path),
            'preparation_steps': preparation_steps,
            'dataset_stats': {
                'total_samples': 5000,
                'features': 128,
                'train_samples': 3500,
                'val_samples': 750,
                'test_samples': 750
            },
            'created_at': datetime.now().isoformat()
        }
        
        # Save dataset info
        try:
            with open(dataset_path, 'w') as f:
                json.dump(dataset_info, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save dataset info: {e}")
            raise
        
        logger.info(f"Prepared dataset {dataset_id} for {model_id}")
        return str(dataset_path)


class ModelTrainer:
    """Handles actual model training execution."""
    
    def __init__(self):
        self.active_training_jobs: Dict[str, asyncio.Task] = {}
    
    async def train_model(self, job: RetrainingJob, dataset_path: str) -> Dict[str, Any]:
        """Execute model training for a retraining job."""
        
        job.logs.append(f"Starting training for {job.model_id}")
        job.status = RetrainingStatus.RUNNING
        job.started_at = datetime.now()
        
        try:
            # Simulate training process
            training_steps = [
                "Loading dataset and initializing model",
                "Setting up training environment",
                "Beginning training loop",
                "Epoch 1/10 - Loss: 0.45, Accuracy: 0.75",
                "Epoch 2/10 - Loss: 0.38, Accuracy: 0.78", 
                "Epoch 3/10 - Loss: 0.32, Accuracy: 0.81",
                "Epoch 4/10 - Loss: 0.28, Accuracy: 0.83",
                "Epoch 5/10 - Loss: 0.25, Accuracy: 0.85",
                "Early stopping triggered - validation loss not improving",
                "Training completed successfully"
            ]
            
            # Simulate training time
            for step in training_steps:
                job.logs.append(step)
                logger.info(f"Training {job.job_id}: {step}")
                await asyncio.sleep(0.1)  # Simulate processing time
            
            # Simulate training results
            training_results = {
                'final_loss': 0.25,
                'final_accuracy': 0.85,
                'training_time_seconds': 1800,  # 30 minutes
                'epochs_completed': 5,
                'early_stopping': True,
                'model_path': f"./models/{job.model_id}_retrained_{int(time.time())}.pkl"
            }
            
            job.result_metrics = {
                'accuracy': training_results['final_accuracy'],
                'loss': training_results['final_loss'], 
                'training_time': training_results['training_time_seconds'],
                'epochs': training_results['epochs_completed']
            }
            
            # Check success criteria
            success = self._check_success_criteria(job.result_metrics, job.config.success_criteria)
            
            if success:
                job.status = RetrainingStatus.COMPLETED
                job.logs.append("Training completed successfully - success criteria met")
            else:
                job.status = RetrainingStatus.FAILED
                job.logs.append("Training failed - success criteria not met")
                training_results['success'] = False
                training_results['failure_reason'] = "Success criteria not met"
            
            job.completed_at = datetime.now()
            training_results['success'] = success
            
            return training_results
            
        except Exception as e:
            job.status = RetrainingStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now()
            job.logs.append(f"Training failed with error: {str(e)}")
            logger.error(f"Training failed for job {job.job_id}: {e}")
            
            return {
                'success': False,
                'error': str(e),
                'training_time_seconds': 0
            }
    
    def _check_success_criteria(self, results: Dict[str, float], 
                               criteria: Dict[str, float]) -> bool:
        """Check if training results meet success criteria."""
        for metric, min_value in criteria.items():
            if metric not in results:
                logger.warning(f"Success criteria metric {metric} not found in results")
                continue
                
            if results[metric] < min_value:
                logger.info(f"Success criteria not met: {metric} = {results[metric]} < {min_value}")
                return False
        
        return True
    
    async def validate_model(self, job: RetrainingJob, model_path: str) -> Dict[str, float]:
        """Validate retrained model on holdout data."""
        
        job.logs.append("Starting model validation")
        
        try:
            # Simulate validation process
            await asyncio.sleep(0.5)  # Simulate validation time
            
            # Simulate validation metrics
            validation_metrics = {
                'val_accuracy': 0.83,
                'val_precision': 0.84,
                'val_recall': 0.81,
                'val_f1_score': 0.82,
                'val_auc': 0.87,
                'inference_latency_ms': 45.2,
                'memory_usage_mb': 128.5
            }
            
            job.logs.append(f"Validation completed: {validation_metrics}")
            logger.info(f"Model validation completed for {job.job_id}: {validation_metrics}")
            
            return validation_metrics
            
        except Exception as e:
            job.logs.append(f"Validation failed: {str(e)}")
            logger.error(f"Model validation failed for {job.job_id}: {e}")
            raise


class TriggerMonitor:
    """Monitors model performance and triggers retraining when needed."""
    
    def __init__(self, check_interval_minutes: int = 60):
        self.check_interval_minutes = check_interval_minutes
        self.trigger_conditions: Dict[str, List[TriggerCondition]] = {}
        self.violation_counters: Dict[str, Dict[str, int]] = {}
        
    def add_trigger_condition(self, model_id: str, condition: TriggerCondition) -> None:
        """Add a trigger condition for a model."""
        if model_id not in self.trigger_conditions:
            self.trigger_conditions[model_id] = []
            
        self.trigger_conditions[model_id].append(condition)
        
        # Initialize violation counter
        condition_key = f"{condition.trigger_type.value}_{condition.metric_name}"
        if model_id not in self.violation_counters:
            self.violation_counters[model_id] = {}
        self.violation_counters[model_id][condition_key] = 0
        
        logger.info(f"Added trigger condition for {model_id}: {condition}")
    
    async def check_triggers(self, model_id: str, 
                           performance_history: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Check if any trigger conditions are met."""
        
        triggered_conditions = []
        
        if model_id not in self.trigger_conditions:
            return triggered_conditions
        
        for condition in self.trigger_conditions[model_id]:
            if not condition.enabled:
                continue
                
            trigger_result = await self._evaluate_condition(
                model_id, condition, performance_history
            )
            
            if trigger_result['triggered']:
                triggered_conditions.append(trigger_result)
        
        return triggered_conditions
    
    async def _evaluate_condition(self, model_id: str, condition: TriggerCondition,
                                 performance_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Evaluate a single trigger condition."""
        
        condition_key = f"{condition.trigger_type.value}_{condition.metric_name}"
        
        # Filter recent performance data
        cutoff_time = datetime.now() - timedelta(hours=condition.window_hours)
        recent_data = [
            record for record in performance_history
            if datetime.fromisoformat(record['timestamp']) > cutoff_time
        ]
        
        if len(recent_data) < condition.min_samples:
            return {
                'triggered': False,
                'condition': condition,
                'reason': f'Insufficient data: {len(recent_data)} < {condition.min_samples}'
            }
        
        # Extract metric values
        metric_values = []
        for record in recent_data:
            if condition.metric_name in record.get('metrics', {}):
                metric_values.append(record['metrics'][condition.metric_name])
        
        if not metric_values:
            return {
                'triggered': False,
                'condition': condition,
                'reason': f'No data found for metric {condition.metric_name}'
            }
        
        # Evaluate based on trigger type
        if condition.trigger_type == TriggerType.PERFORMANCE_DEGRADATION:
            current_avg = np.mean(metric_values[-min(10, len(metric_values)):])  # Recent average
            
            # Check if performance is below threshold
            violation = current_avg < condition.threshold
            
            if violation:
                self.violation_counters[model_id][condition_key] += 1
            else:
                self.violation_counters[model_id][condition_key] = 0  # Reset counter
            
            # Trigger only after consecutive violations
            triggered = self.violation_counters[model_id][condition_key] >= condition.consecutive_violations
            
            return {
                'triggered': triggered,
                'condition': condition,
                'current_value': current_avg,
                'threshold': condition.threshold,
                'consecutive_violations': self.violation_counters[model_id][condition_key],
                'reason': f'Performance degradation: {condition.metric_name} = {current_avg:.3f} < {condition.threshold}'
            }
        
        elif condition.trigger_type == TriggerType.DATA_DRIFT:
            # Simple drift detection based on recent vs historical variance
            if len(metric_values) < 20:
                return {'triggered': False, 'condition': condition, 'reason': 'Insufficient data for drift detection'}
            
            recent_values = metric_values[-10:]
            historical_values = metric_values[:-10]
            
            recent_std = np.std(recent_values)
            historical_std = np.std(historical_values)
            
            # Detect significant change in variance
            drift_ratio = recent_std / max(historical_std, 1e-6)
            triggered = drift_ratio > condition.threshold or drift_ratio < (1 / condition.threshold)
            
            return {
                'triggered': triggered,
                'condition': condition,
                'drift_ratio': drift_ratio,
                'recent_std': recent_std,
                'historical_std': historical_std,
                'reason': f'Data drift detected: variance ratio = {drift_ratio:.3f}'
            }
        
        return {
            'triggered': False,
            'condition': condition,
            'reason': f'Unsupported trigger type: {condition.trigger_type}'
        }


class RetrainingPipeline:
    """Main retraining pipeline orchestrator."""
    
    def __init__(self, storage_path: str = "./retraining"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.data_collector = DataCollector()
        self.model_trainer = ModelTrainer()
        self.trigger_monitor = TriggerMonitor()
        
        # Job management
        self.active_jobs: Dict[str, RetrainingJob] = {}
        self.job_queue: List[str] = []
        self.max_concurrent_jobs = 3
        
        # Model configurations
        self.model_configs: Dict[str, RetrainingConfig] = {}
        
        # Load existing jobs and configs
        self._load_state()
    
    def _load_state(self) -> None:
        """Load existing jobs and configurations."""
        try:
            # Load job states
            jobs_file = self.storage_path / "active_jobs.json"
            if jobs_file.exists():
                with open(jobs_file, 'r') as f:
                    jobs_data = json.load(f)
                
                for job_id, job_data in jobs_data.items():
                    # Reconstruct job objects
                    config_data = job_data.pop('config')
                    config = RetrainingConfig(**config_data)
                    
                    job = RetrainingJob(
                        job_id=job_data['job_id'],
                        model_id=job_data['model_id'],
                        trigger_type=TriggerType(job_data['trigger_type']),
                        trigger_reason=job_data['trigger_reason'],
                        config=config,
                        status=RetrainingStatus(job_data['status']),
                        created_at=datetime.fromisoformat(job_data['created_at']),
                        started_at=datetime.fromisoformat(job_data['started_at']) if job_data.get('started_at') else None,
                        completed_at=datetime.fromisoformat(job_data['completed_at']) if job_data.get('completed_at') else None,
                        result_metrics=job_data.get('result_metrics'),
                        error_message=job_data.get('error_message'),
                        logs=job_data.get('logs', [])
                    )
                    
                    self.active_jobs[job_id] = job
            
            # Load model configurations
            configs_file = self.storage_path / "model_configs.json"
            if configs_file.exists():
                with open(configs_file, 'r') as f:
                    configs_data = json.load(f)
                
                for model_id, config_data in configs_data.items():
                    config = RetrainingConfig(**config_data)
                    self.model_configs[model_id] = config
            
            logger.info(f"Loaded {len(self.active_jobs)} jobs and {len(self.model_configs)} model configs")
            
        except Exception as e:
            logger.error(f"Failed to load pipeline state: {e}")
    
    def _save_state(self) -> None:
        """Save current jobs and configurations."""
        try:
            # Save jobs
            jobs_data = {}
            for job_id, job in self.active_jobs.items():
                job_dict = asdict(job)
                job_dict['trigger_type'] = job.trigger_type.value
                job_dict['status'] = job.status.value
                job_dict['created_at'] = job.created_at.isoformat()
                job_dict['started_at'] = job.started_at.isoformat() if job.started_at else None
                job_dict['completed_at'] = job.completed_at.isoformat() if job.completed_at else None
                
                jobs_data[job_id] = job_dict
            
            jobs_file = self.storage_path / "active_jobs.json"
            with open(jobs_file, 'w') as f:
                json.dump(jobs_data, f, indent=2, default=str)
            
            # Save model configurations  
            configs_data = {}
            for model_id, config in self.model_configs.items():
                configs_data[model_id] = asdict(config)
            
            configs_file = self.storage_path / "model_configs.json"
            with open(configs_file, 'w') as f:
                json.dump(configs_data, f, indent=2, default=str)
                
        except Exception as e:
            logger.error(f"Failed to save pipeline state: {e}")
    
    async def register_model_for_retraining(self, config: RetrainingConfig) -> Dict[str, Any]:
        """Register a model for automated retraining."""
        
        self.model_configs[config.model_id] = config
        
        # Set up default trigger conditions
        performance_trigger = TriggerCondition(
            trigger_type=TriggerType.PERFORMANCE_DEGRADATION,
            metric_name="accuracy",
            threshold=0.05,  # 5% degradation threshold
            window_hours=24,
            consecutive_violations=3
        )
        
        self.trigger_monitor.add_trigger_condition(config.model_id, performance_trigger)
        
        self._save_state()
        
        logger.info(f"Registered model {config.model_id} for retraining")
        
        return {
            'success': True,
            'model_id': config.model_id,
            'message': 'Model registered for automated retraining'
        }
    
    async def check_and_trigger_retraining(self, model_id: str, 
                                         performance_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Check triggers and initiate retraining if needed."""
        
        if model_id not in self.model_configs:
            return {
                'success': False,
                'error': f'Model {model_id} not registered for retraining'
            }
        
        # Check if there's already an active retraining job for this model
        active_jobs = [
            job for job in self.active_jobs.values()
            if job.model_id == model_id and job.status in [RetrainingStatus.PENDING, RetrainingStatus.RUNNING]
        ]
        
        if active_jobs:
            return {
                'success': False,
                'error': f'Retraining already in progress for {model_id}',
                'active_job_id': active_jobs[0].job_id
            }
        
        # Check trigger conditions
        triggered_conditions = await self.trigger_monitor.check_triggers(model_id, performance_history)
        
        if not triggered_conditions:
            return {
                'success': True,
                'retraining_triggered': False,
                'message': 'No trigger conditions met'
            }
        
        # Create retraining job
        job_id = f"retrain_{model_id}_{int(time.time())}_{hashlib.md5(str(triggered_conditions).encode()).hexdigest()[:8]}"
        
        primary_trigger = triggered_conditions[0]  # Use first triggered condition
        
        job = RetrainingJob(
            job_id=job_id,
            model_id=model_id,
            trigger_type=primary_trigger['condition'].trigger_type,
            trigger_reason=primary_trigger['reason'],
            config=self.model_configs[model_id],
            status=RetrainingStatus.PENDING,
            created_at=datetime.now()
        )
        
        self.active_jobs[job_id] = job
        self.job_queue.append(job_id)
        
        # Start job processing if capacity available
        await self._process_job_queue()
        
        self._save_state()
        
        return {
            'success': True,
            'retraining_triggered': True,
            'job_id': job_id,
            'trigger_conditions': triggered_conditions,
            'message': f'Retraining job created and queued'
        }
    
    async def _process_job_queue(self) -> None:
        """Process pending retraining jobs."""
        
        # Count currently running jobs
        running_jobs = sum(1 for job in self.active_jobs.values() 
                          if job.status == RetrainingStatus.RUNNING)
        
        # Start new jobs if capacity available
        while (running_jobs < self.max_concurrent_jobs and 
               self.job_queue and
               len([j for j in self.active_jobs.values() if j.status == RetrainingStatus.RUNNING]) < self.max_concurrent_jobs):
            
            job_id = self.job_queue.pop(0)
            if job_id in self.active_jobs:
                asyncio.create_task(self._execute_retraining_job(job_id))
                running_jobs += 1
    
    async def _execute_retraining_job(self, job_id: str) -> None:
        """Execute a single retraining job."""
        
        job = self.active_jobs[job_id]
        
        try:
            logger.info(f"Starting retraining job {job_id} for model {job.model_id}")
            
            # Step 1: Collect recent training data
            job.logs.append("Collecting recent training data")
            data_info = await self.data_collector.collect_recent_data(
                job.model_id, 
                hours_back=168,  # Last week
                min_samples=1000
            )
            
            # Step 2: Prepare training dataset
            job.logs.append("Preparing training dataset")
            dataset_path = await self.data_collector.prepare_training_dataset(
                job.model_id, 
                job.config.data_source_config
            )
            
            # Step 3: Train model
            job.logs.append("Starting model training")
            training_result = await self.model_trainer.train_model(job, dataset_path)
            
            if not training_result.get('success', False):
                logger.error(f"Training failed for job {job_id}")
                return
            
            # Step 4: Validate model
            job.logs.append("Validating retrained model")
            validation_metrics = await self.model_trainer.validate_model(
                job, training_result['model_path']
            )
            
            # Merge training and validation metrics
            all_metrics = {**job.result_metrics, **validation_metrics}
            job.result_metrics = all_metrics
            
            # Step 5: Check if model should be auto-deployed
            deployment_decision = await self._evaluate_deployment(job, all_metrics)
            job.logs.append(f"Deployment decision: {deployment_decision}")
            
            job.status = RetrainingStatus.COMPLETED
            job.completed_at = datetime.now()
            
            logger.info(f"Retraining job {job_id} completed successfully")
            
        except Exception as e:
            job.status = RetrainingStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now()
            job.logs.append(f"Job failed with error: {str(e)}")
            logger.error(f"Retraining job {job_id} failed: {e}")
        
        finally:
            self._save_state()
            # Continue processing queue
            await self._process_job_queue()
    
    async def _evaluate_deployment(self, job: RetrainingJob, 
                                  metrics: Dict[str, float]) -> Dict[str, Any]:
        """Evaluate whether retrained model should be deployed."""
        
        # Simple deployment logic based on improvement threshold
        auto_deploy_threshold = job.config.auto_deploy_threshold
        
        # For now, simulate comparison with current model
        baseline_accuracy = 0.80  # Would come from current production model
        new_accuracy = metrics.get('val_accuracy', 0.0)
        
        improvement = (new_accuracy - baseline_accuracy) / baseline_accuracy
        should_deploy = improvement >= auto_deploy_threshold
        
        return {
            'should_deploy': should_deploy,
            'improvement': improvement,
            'baseline_accuracy': baseline_accuracy,
            'new_accuracy': new_accuracy,
            'threshold': auto_deploy_threshold,
            'recommendation': 'auto_deploy' if should_deploy else 'manual_review'
        }
    
    async def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get status of a retraining job."""
        
        if job_id not in self.active_jobs:
            return {
                'success': False,
                'error': f'Job {job_id} not found'
            }
        
        job = self.active_jobs[job_id]
        
        # Calculate progress
        progress_percentage = 0
        if job.status == RetrainingStatus.PENDING:
            progress_percentage = 0
        elif job.status == RetrainingStatus.RUNNING:
            # Estimate progress based on logs
            progress_percentage = min(80, len(job.logs) * 10)
        elif job.status in [RetrainingStatus.COMPLETED, RetrainingStatus.FAILED]:
            progress_percentage = 100
        
        return {
            'success': True,
            'job_id': job_id,
            'status': job.status.value,
            'model_id': job.model_id,
            'trigger_type': job.trigger_type.value,
            'trigger_reason': job.trigger_reason,
            'progress_percentage': progress_percentage,
            'created_at': job.created_at.isoformat(),
            'started_at': job.started_at.isoformat() if job.started_at else None,
            'completed_at': job.completed_at.isoformat() if job.completed_at else None,
            'result_metrics': job.result_metrics,
            'error_message': job.error_message,
            'recent_logs': job.logs[-10:] if job.logs else []  # Last 10 log entries
        }
    
    async def list_retraining_jobs(self, model_id: Optional[str] = None) -> Dict[str, Any]:
        """List retraining jobs, optionally filtered by model."""
        
        jobs = list(self.active_jobs.values())
        
        if model_id:
            jobs = [job for job in jobs if job.model_id == model_id]
        
        # Sort by creation time (newest first)
        jobs.sort(key=lambda j: j.created_at, reverse=True)
        
        jobs_summary = []
        for job in jobs[:50]:  # Limit to 50 most recent
            jobs_summary.append({
                'job_id': job.job_id,
                'model_id': job.model_id,
                'status': job.status.value,
                'trigger_type': job.trigger_type.value,
                'created_at': job.created_at.isoformat(),
                'duration_seconds': (
                    (job.completed_at or datetime.now()) - job.created_at
                ).total_seconds() if job.started_at else 0,
                'success': job.status == RetrainingStatus.COMPLETED
            })
        
        status_counts = {}
        for job in jobs:
            status = job.status.value
            status_counts[status] = status_counts.get(status, 0) + 1
        
        return {
            'success': True,
            'total_jobs': len(jobs),
            'jobs': jobs_summary,
            'status_distribution': status_counts,
            'queue_length': len(self.job_queue)
        }


# Global retraining pipeline instance
retraining_pipeline: Optional[RetrainingPipeline] = None

def get_retraining_pipeline() -> RetrainingPipeline:
    """Get global retraining pipeline instance."""
    global retraining_pipeline
    if retraining_pipeline is None:
        retraining_pipeline = RetrainingPipeline()
    return retraining_pipeline


# Integration API for other Claude instances
async def setup_automated_retraining_for_claude(model_id: str, 
                                               claude_instance: str,
                                               performance_threshold: float = 0.05) -> Dict[str, Any]:
    """
    Simplified API for other Claude instances to set up automated retraining.
    
    Args:
        model_id: ID of the model to monitor
        claude_instance: Which Claude instance owns the model
        performance_threshold: Threshold for performance degradation (5% default)
    
    Returns:
        Setup result with configuration details
    """
    pipeline = get_retraining_pipeline()
    
    # Create retraining configuration
    config = RetrainingConfig(
        model_id=model_id,
        training_function="default_training",
        validation_function="default_validation", 
        data_source_config={'claude_instance': claude_instance},
        hyperparameters={'learning_rate': 0.001, 'batch_size': 32},
        resource_requirements={'gpu_memory_gb': 4, 'cpu_cores': 2},
        success_criteria={'accuracy': 0.75, 'f1_score': 0.70},
        auto_deploy_threshold=performance_threshold
    )
    
    result = await pipeline.register_model_for_retraining(config)
    
    if result['success']:
        # Set up performance degradation trigger
        trigger = TriggerCondition(
            trigger_type=TriggerType.PERFORMANCE_DEGRADATION,
            metric_name="accuracy",
            threshold=performance_threshold,
            window_hours=24,
            consecutive_violations=2
        )
        
        pipeline.trigger_monitor.add_trigger_condition(model_id, trigger)
        
        result['trigger_setup'] = True
        result['performance_threshold'] = performance_threshold
    
    return result


async def check_retraining_needed_for_claude(model_id: str, 
                                           recent_performance: List[Dict[str, float]],
                                           claude_instance: str) -> Dict[str, Any]:
    """
    Simplified API for other Claude instances to check if retraining is needed.
    
    Args:
        model_id: ID of the model to check
        recent_performance: List of recent performance metrics
        claude_instance: Which Claude instance is checking
    
    Returns:
        Check result with retraining recommendation
    """
    pipeline = get_retraining_pipeline()
    
    # Convert performance data to expected format
    performance_history = []
    for i, perf in enumerate(recent_performance):
        performance_history.append({
            'timestamp': (datetime.now() - timedelta(hours=i)).isoformat(),
            'metrics': perf
        })
    
    result = await pipeline.check_and_trigger_retraining(model_id, performance_history)
    
    # Add simplified recommendation
    if result['success']:
        result['recommendation'] = 'retraining_started' if result.get('retraining_triggered') else 'continue_monitoring'
    
    return result


if __name__ == "__main__":
    # Test the retraining pipeline
    import asyncio
    
    async def test_retraining_pipeline():
        pipeline = RetrainingPipeline()
        
        # Set up a test model for retraining
        config = RetrainingConfig(
            model_id="test_caption_generator",
            training_function="train_caption_model",
            validation_function="validate_caption_model",
            data_source_config={"data_type": "captions"},
            hyperparameters={"learning_rate": 0.001},
            resource_requirements={"gpu_memory_gb": 4},
            success_criteria={"accuracy": 0.80}
        )
        
        # Register model
        result = await pipeline.register_model_for_retraining(config)
        print(f"Model registration: {result}")
        
        # Simulate performance degradation
        performance_history = []
        for i in range(50):
            # Simulate declining performance
            accuracy = 0.85 - (i * 0.001)  # Gradual decline
            performance_history.append({
                'timestamp': (datetime.now() - timedelta(hours=i)).isoformat(),
                'metrics': {'accuracy': accuracy}
            })
        
        # Check if retraining is triggered
        trigger_result = await pipeline.check_and_trigger_retraining(
            config.model_id, performance_history
        )
        print(f"Trigger check: {trigger_result}")
        
        # Check job status if triggered
        if trigger_result.get('retraining_triggered'):
            job_id = trigger_result['job_id']
            
            # Wait a bit for job processing
            await asyncio.sleep(2)
            
            status = await pipeline.get_job_status(job_id)
            print(f"Job status: {status}")
        
        # List all jobs
        jobs_list = await pipeline.list_retraining_jobs()
        print(f"All jobs: {jobs_list}")
    
    asyncio.run(test_retraining_pipeline())