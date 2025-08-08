"""
Continuous Learner
==================

Orchestrates the continuous learning process for all AI models.
"""

from typing import Dict, List, Any, Optional, Tuple, Union
import asyncio
import threading
from datetime import datetime, timedelta
from pathlib import Path
import json
import numpy as np
from collections import defaultdict
import queue

from ..core.base_model import BaseModel
from ..core.pipelines import TrainingPipeline
from ..features.feature_store import FeatureStore
from ..patterns.pattern_database import PatternDatabase
from .performance_monitor import PerformanceMonitor
from .model_version_manager import ModelVersionManager
from .retraining_scheduler import RetrainingScheduler
import logging

logger = logging.getLogger(__name__)


class ContinuousLearner:
    """Manages continuous learning for all AI/ML models."""
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize continuous learner.
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path or Path("config/continuous_learning.json")
        self.config = self._load_config()
        
        # Components
        self.feature_store = FeatureStore()
        self.pattern_database = PatternDatabase()
        self.performance_monitor = PerformanceMonitor()
        self.version_manager = ModelVersionManager()
        self.scheduler = RetrainingScheduler()
        
        # Model registry
        self.models = {}
        self.training_pipelines = {}
        
        # Learning state
        self.learning_state = {
            'is_active': False,
            'current_tasks': {},
            'completed_tasks': [],
            'failed_tasks': []
        }
        
        # Data collection
        self.data_buffer = {
            'features': queue.Queue(maxsize=10000),
            'patterns': queue.Queue(maxsize=5000),
            'feedback': queue.Queue(maxsize=1000)
        }
        
        # Metrics
        self.learning_metrics = defaultdict(list)
        
        # Threading
        self.executor_thread = None
        self.stop_event = threading.Event()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file."""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                return json.load(f)
        
        # Default configuration
        return {
            'batch_size': 32,
            'buffer_threshold': 1000,
            'retrain_interval_hours': 24,
            'min_data_for_retrain': 5000,
            'performance_threshold': 0.1,  # 10% degradation triggers retrain
            'model_configs': {
                'pattern_recognizer': {
                    'enabled': True,
                    'priority': 'high',
                    'batch_size': 64
                },
                'feature_extractors': {
                    'enabled': True,
                    'priority': 'medium',
                    'batch_size': 32
                },
                'engagement_predictor': {
                    'enabled': True,
                    'priority': 'high',
                    'batch_size': 128
                }
            },
            'data_retention_days': 30,
            'max_versions_per_model': 5
        }
    
    def register_model(self, 
                      model_name: str,
                      model: BaseModel,
                      training_pipeline: Optional[TrainingPipeline] = None):
        """
        Register a model for continuous learning.
        
        Args:
            model_name: Unique model identifier
            model: Model instance
            training_pipeline: Optional custom training pipeline
        """
        self.models[model_name] = model
        
        if training_pipeline:
            self.training_pipelines[model_name] = training_pipeline
        else:
            # Create default pipeline
            self.training_pipelines[model_name] = TrainingPipeline(
                model=model,
                config=model.config.training_config
            )
        
        # Initialize version manager for model
        self.version_manager.initialize_model(model_name, model)
        
        # Set up performance monitoring
        self.performance_monitor.register_model(model_name)
        
        logger.info(f"Registered model '{model_name}' for continuous learning")
    
    def start(self):
        """Start continuous learning process."""
        if self.learning_state['is_active']:
            logger.warning("Continuous learning already active")
            return
        
        self.learning_state['is_active'] = True
        self.stop_event.clear()
        
        # Start executor thread
        self.executor_thread = threading.Thread(
            target=self._learning_loop,
            name="ContinuousLearner"
        )
        self.executor_thread.start()
        
        # Schedule initial tasks
        self._schedule_initial_tasks()
        
        logger.info("Started continuous learning")
    
    def stop(self):
        """Stop continuous learning process."""
        if not self.learning_state['is_active']:
            return
        
        self.learning_state['is_active'] = False
        self.stop_event.set()
        
        if self.executor_thread:
            self.executor_thread.join(timeout=30)
        
        logger.info("Stopped continuous learning")
    
    def _learning_loop(self):
        """Main learning loop running in separate thread."""
        while not self.stop_event.is_set():
            try:
                # Process data buffer
                self._process_data_buffer()
                
                # Check scheduled tasks
                scheduled_tasks = self.scheduler.get_due_tasks()
                for task in scheduled_tasks:
                    self._execute_task(task)
                
                # Monitor performance
                self._check_model_performance()
                
                # Clean up old data
                self._cleanup_old_data()
                
                # Sleep briefly
                self.stop_event.wait(timeout=60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in learning loop: {e}")
    
    def _process_data_buffer(self):
        """Process accumulated data in buffers."""
        # Process features
        feature_batch = []
        while not self.data_buffer['features'].empty() and len(feature_batch) < self.config['batch_size']:
            try:
                feature_batch.append(self.data_buffer['features'].get_nowait())
            except queue.Empty:
                break
        
        if feature_batch:
            self._process_feature_batch(feature_batch)
        
        # Process patterns
        pattern_batch = []
        while not self.data_buffer['patterns'].empty() and len(pattern_batch) < self.config['batch_size']:
            try:
                pattern_batch.append(self.data_buffer['patterns'].get_nowait())
            except queue.Empty:
                break
        
        if pattern_batch:
            self._process_pattern_batch(pattern_batch)
        
        # Process feedback
        feedback_batch = []
        while not self.data_buffer['feedback'].empty():
            try:
                feedback_batch.append(self.data_buffer['feedback'].get_nowait())
            except queue.Empty:
                break
        
        if feedback_batch:
            self._process_feedback_batch(feedback_batch)
    
    def _process_feature_batch(self, batch: List[Dict[str, Any]]):
        """Process batch of features."""
        for item in batch:
            try:
                # Store in feature store
                self.feature_store.add_feature(
                    content_id=item['content_id'],
                    feature_vector=item['features'],
                    metadata=item.get('metadata', {})
                )
                
                # Update learning metrics
                self.learning_metrics['features_processed'].append({
                    'timestamp': datetime.now(),
                    'count': 1
                })
                
            except Exception as e:
                logger.error(f"Failed to process feature: {e}")
    
    def _process_pattern_batch(self, batch: List[Dict[str, Any]]):
        """Process batch of patterns."""
        for item in batch:
            try:
                # Store in pattern database
                self.pattern_database.add_pattern(
                    pattern_id=item['pattern_id'],
                    pattern_embedding=item['embedding'],
                    pattern_type=item['type'],
                    metrics=item['metrics'],
                    metadata=item.get('metadata', {})
                )
                
                # Update metrics
                self.learning_metrics['patterns_stored'].append({
                    'timestamp': datetime.now(),
                    'type': item['type']
                })
                
            except Exception as e:
                logger.error(f"Failed to process pattern: {e}")
    
    def _process_feedback_batch(self, batch: List[Dict[str, Any]]):
        """Process batch of user feedback."""
        for feedback in batch:
            try:
                # Update model performance metrics
                model_name = feedback.get('model_name')
                if model_name and model_name in self.models:
                    self.performance_monitor.record_feedback(
                        model_name=model_name,
                        prediction=feedback.get('prediction'),
                        actual=feedback.get('actual'),
                        metadata=feedback.get('metadata', {})
                    )
                
                # Store for retraining
                self.learning_metrics['feedback_received'].append({
                    'timestamp': datetime.now(),
                    'model': model_name,
                    'type': feedback.get('feedback_type', 'unknown')
                })
                
            except Exception as e:
                logger.error(f"Failed to process feedback: {e}")
    
    def _check_model_performance(self):
        """Check model performance and trigger retraining if needed."""
        for model_name in self.models:
            try:
                # Get performance metrics
                metrics = self.performance_monitor.get_model_metrics(model_name)
                
                if not metrics:
                    continue
                
                # Check for performance degradation
                current_score = metrics.get('current_score', 1.0)
                baseline_score = metrics.get('baseline_score', 1.0)
                
                degradation = (baseline_score - current_score) / baseline_score
                
                if degradation > self.config['performance_threshold']:
                    logger.warning(
                        f"Performance degradation detected for {model_name}: "
                        f"{degradation:.2%}"
                    )
                    
                    # Schedule retraining
                    self._schedule_retraining(model_name, priority='high')
                
            except Exception as e:
                logger.error(f"Failed to check performance for {model_name}: {e}")
    
    def _schedule_retraining(self, 
                           model_name: str,
                           priority: str = 'normal',
                           delay_hours: int = 0):
        """Schedule model retraining."""
        task = {
            'task_id': f"retrain_{model_name}_{datetime.now().timestamp()}",
            'model_name': model_name,
            'task_type': 'retrain',
            'priority': priority,
            'scheduled_time': datetime.now() + timedelta(hours=delay_hours),
            'status': 'scheduled'
        }
        
        self.scheduler.schedule_task(task)
        
        logger.info(f"Scheduled retraining for {model_name} with {priority} priority")
    
    def _execute_task(self, task: Dict[str, Any]):
        """Execute a scheduled task."""
        task_id = task['task_id']
        task_type = task['task_type']
        
        # Update task status
        task['status'] = 'running'
        self.learning_state['current_tasks'][task_id] = task
        
        try:
            if task_type == 'retrain':
                self._execute_retraining(task)
            elif task_type == 'evaluate':
                self._execute_evaluation(task)
            elif task_type == 'deploy':
                self._execute_deployment(task)
            else:
                logger.warning(f"Unknown task type: {task_type}")
            
            # Mark as completed
            task['status'] = 'completed'
            task['completed_at'] = datetime.now()
            self.learning_state['completed_tasks'].append(task)
            
        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}")
            task['status'] = 'failed'
            task['error'] = str(e)
            self.learning_state['failed_tasks'].append(task)
        
        finally:
            # Remove from current tasks
            self.learning_state['current_tasks'].pop(task_id, None)
    
    def _execute_retraining(self, task: Dict[str, Any]):
        """Execute model retraining task."""
        model_name = task['model_name']
        
        if model_name not in self.models:
            raise ValueError(f"Model {model_name} not registered")
        
        logger.info(f"Starting retraining for {model_name}")
        
        # Get training data
        training_data = self._prepare_training_data(model_name)
        
        if len(training_data) < self.config['min_data_for_retrain']:
            logger.warning(
                f"Insufficient data for retraining {model_name}: "
                f"{len(training_data)} samples"
            )
            return
        
        # Get current model
        current_model = self.models[model_name]
        
        # Create new version
        new_version = self.version_manager.create_version(
            model_name,
            current_model
        )
        
        # Get training pipeline
        pipeline = self.training_pipelines[model_name]
        
        # Train new version
        try:
            # Prepare data loader
            from torch.utils.data import DataLoader, TensorDataset
            import torch
            
            # Convert to tensors (simplified)
            X = torch.tensor([d['features'] for d in training_data], dtype=torch.float32)
            y = torch.tensor([d['labels'] for d in training_data], dtype=torch.float32)
            
            dataset = TensorDataset(X, y)
            dataloader = DataLoader(
                dataset,
                batch_size=self.config['batch_size'],
                shuffle=True
            )
            
            # Train
            metrics = pipeline.train(
                train_loader=dataloader,
                val_loader=None,  # Should prepare validation data
                epochs=10
            )
            
            # Evaluate new version
            evaluation_score = self._evaluate_model(new_version, training_data)
            
            # Compare with current version
            current_score = self.performance_monitor.get_model_metrics(model_name).get('current_score', 0)
            
            if evaluation_score > current_score * 0.95:  # Allow small degradation
                # Deploy new version
                self.version_manager.deploy_version(model_name, new_version['version'])
                self.models[model_name] = new_version['model']
                
                logger.info(
                    f"Deployed new version of {model_name}: "
                    f"v{new_version['version']} (score: {evaluation_score:.4f})"
                )
            else:
                logger.warning(
                    f"New version of {model_name} did not improve performance: "
                    f"{evaluation_score:.4f} vs {current_score:.4f}"
                )
                
                # Rollback
                self.version_manager.rollback_version(model_name, new_version['version'])
            
        except Exception as e:
            logger.error(f"Training failed for {model_name}: {e}")
            # Rollback on error
            self.version_manager.rollback_version(model_name, new_version['version'])
            raise
    
    def _prepare_training_data(self, model_name: str) -> List[Dict[str, Any]]:
        """Prepare training data for model."""
        # This is a simplified version
        # In practice, would fetch from feature store and pattern database
        
        training_data = []
        
        # Get recent features
        recent_features = self.feature_store.get_recent_features(days=7)
        
        for feature_data in recent_features:
            # Transform based on model type
            if 'pattern' in model_name:
                # Pattern recognition data
                training_data.append({
                    'features': feature_data['features'],
                    'labels': feature_data.get('pattern_labels', np.zeros(10))
                })
            elif 'engagement' in model_name:
                # Engagement prediction data
                training_data.append({
                    'features': feature_data['features'],
                    'labels': feature_data.get('engagement_metrics', np.zeros(5))
                })
            else:
                # Generic format
                training_data.append({
                    'features': feature_data['features'],
                    'labels': feature_data.get('labels', np.zeros(1))
                })
        
        return training_data
    
    def _evaluate_model(self, 
                       model_version: Dict[str, Any],
                       test_data: List[Dict[str, Any]]) -> float:
        """Evaluate model performance."""
        model = model_version['model']
        model.eval()
        
        # Simple evaluation (should be more comprehensive)
        import torch
        
        total_score = 0.0
        count = 0
        
        with torch.no_grad():
            for data in test_data[:100]:  # Evaluate on subset
                features = torch.tensor(data['features'], dtype=torch.float32).unsqueeze(0)
                labels = torch.tensor(data['labels'], dtype=torch.float32)
                
                # Get prediction
                outputs = model(features)
                
                # Calculate score (simplified)
                if isinstance(outputs, dict):
                    pred = outputs.get('predictions', outputs.get('output', None))
                else:
                    pred = outputs
                
                if pred is not None:
                    # MSE as simple metric
                    score = 1.0 - torch.nn.functional.mse_loss(pred.squeeze(), labels).item()
                    total_score += max(0, score)
                    count += 1
        
        return total_score / max(1, count)
    
    def _cleanup_old_data(self):
        """Clean up old data based on retention policy."""
        retention_days = self.config['data_retention_days']
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        # Clean feature store
        self.feature_store.cleanup_old_features(cutoff_date)
        
        # Clean learning metrics
        for metric_type, metric_list in self.learning_metrics.items():
            self.learning_metrics[metric_type] = [
                m for m in metric_list
                if m.get('timestamp', datetime.now()) > cutoff_date
            ]
    
    def _schedule_initial_tasks(self):
        """Schedule initial learning tasks."""
        for model_name, model_config in self.config['model_configs'].items():
            if model_config.get('enabled', True):
                # Schedule periodic retraining
                self.scheduler.schedule_recurring_task({
                    'model_name': model_name,
                    'task_type': 'retrain',
                    'priority': model_config.get('priority', 'normal'),
                    'interval_hours': self.config['retrain_interval_hours']
                })
                
                # Schedule evaluation
                self.scheduler.schedule_recurring_task({
                    'model_name': model_name,
                    'task_type': 'evaluate',
                    'priority': 'low',
                    'interval_hours': 6  # Evaluate every 6 hours
                })
    
    def add_training_data(self, 
                         data_type: str,
                         data: Dict[str, Any]) -> bool:
        """
        Add data to training buffer.
        
        Args:
            data_type: Type of data ('features', 'patterns', 'feedback')
            data: Data to add
            
        Returns:
            Success status
        """
        if data_type not in self.data_buffer:
            logger.error(f"Unknown data type: {data_type}")
            return False
        
        try:
            self.data_buffer[data_type].put_nowait(data)
            return True
        except queue.Full:
            logger.warning(f"Data buffer full for {data_type}")
            return False
    
    def get_learning_status(self) -> Dict[str, Any]:
        """Get current learning status."""
        return {
            'is_active': self.learning_state['is_active'],
            'current_tasks': list(self.learning_state['current_tasks'].values()),
            'completed_tasks_count': len(self.learning_state['completed_tasks']),
            'failed_tasks_count': len(self.learning_state['failed_tasks']),
            'buffer_sizes': {
                name: buffer.qsize()
                for name, buffer in self.data_buffer.items()
            },
            'metrics_summary': {
                metric_type: len(metric_list)
                for metric_type, metric_list in self.learning_metrics.items()
            },
            'registered_models': list(self.models.keys()),
            'scheduled_tasks': self.scheduler.get_scheduled_tasks()
        }
    
    def get_model_history(self, model_name: str) -> List[Dict[str, Any]]:
        """Get training history for a model."""
        return self.version_manager.get_version_history(model_name)
    
    def trigger_immediate_retrain(self, 
                                 model_name: str,
                                 reason: str = "Manual trigger") -> str:
        """Trigger immediate retraining for a model."""
        if model_name not in self.models:
            raise ValueError(f"Model {model_name} not registered")
        
        task_id = f"immediate_retrain_{model_name}_{datetime.now().timestamp()}"
        
        task = {
            'task_id': task_id,
            'model_name': model_name,
            'task_type': 'retrain',
            'priority': 'urgent',
            'scheduled_time': datetime.now(),
            'status': 'scheduled',
            'reason': reason
        }
        
        # Execute immediately in thread pool
        threading.Thread(
            target=self._execute_task,
            args=(task,),
            name=f"ImmediateRetrain-{model_name}"
        ).start()
        
        logger.info(f"Triggered immediate retraining for {model_name}: {reason}")
        
        return task_id