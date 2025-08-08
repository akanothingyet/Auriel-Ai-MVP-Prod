"""
MLOps Infrastructure Manager for Auriel AI
Provides model versioning, experiment tracking, and automated workflows
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import json
import hashlib
from datetime import datetime, timedelta
import numpy as np

try:
    import mlflow
    import mlflow.pytorch
    import mlflow.sklearn
    MLFLOW_AVAILABLE = True
except ImportError:
    MLFLOW_AVAILABLE = False

logger = logging.getLogger(__name__)


class ModelVersion:
    """Represents a versioned model with metadata and performance metrics."""
    
    def __init__(self, model_id: str, version: str, model_path: str, 
                 metrics: Dict[str, float], metadata: Dict[str, Any] = None):
        self.model_id = model_id
        self.version = version
        self.model_path = model_path
        self.metrics = metrics
        self.metadata = metadata or {}
        self.created_at = datetime.now()
        self.deployment_status = "pending"
        self.performance_history: List[Dict] = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage/serialization."""
        return {
            'model_id': self.model_id,
            'version': self.version,
            'model_path': self.model_path,
            'metrics': self.metrics,
            'metadata': self.metadata,
            'created_at': self.created_at.isoformat(),
            'deployment_status': self.deployment_status,
            'performance_history': self.performance_history
        }


class ExperimentTracker:
    """Handles experiment tracking and comparison."""
    
    def __init__(self, experiment_name: str = "auriel_ai_experiments"):
        self.experiment_name = experiment_name
        self.current_run_id: Optional[str] = None
        self.experiments: Dict[str, Dict] = {}
        
        if MLFLOW_AVAILABLE:
            try:
                mlflow.set_experiment(experiment_name)
                logger.info(f"MLflow experiment '{experiment_name}' initialized")
            except Exception as e:
                logger.warning(f"MLflow initialization failed: {e}")
                MLFLOW_AVAILABLE = False
    
    async def start_experiment(self, experiment_config: Dict[str, Any]) -> str:
        """Start a new experiment run."""
        experiment_id = f"exp_{int(time.time())}_{hashlib.md5(str(experiment_config).encode()).hexdigest()[:8]}"
        
        self.experiments[experiment_id] = {
            'id': experiment_id,
            'config': experiment_config,
            'start_time': datetime.now(),
            'metrics': {},
            'artifacts': [],
            'status': 'running'
        }
        
        if MLFLOW_AVAILABLE:
            try:
                mlflow.start_run(run_name=experiment_id)
                self.current_run_id = mlflow.active_run().info.run_id
                
                # Log experiment parameters
                for key, value in experiment_config.items():
                    if isinstance(value, (str, int, float, bool)):
                        mlflow.log_param(key, value)
                
            except Exception as e:
                logger.error(f"MLflow experiment start failed: {e}")
        
        logger.info(f"Started experiment {experiment_id}")
        return experiment_id
    
    async def log_metric(self, experiment_id: str, metric_name: str, 
                        value: float, step: int = None) -> None:
        """Log a metric for the experiment."""
        if experiment_id not in self.experiments:
            logger.error(f"Experiment {experiment_id} not found")
            return
        
        if metric_name not in self.experiments[experiment_id]['metrics']:
            self.experiments[experiment_id]['metrics'][metric_name] = []
        
        metric_entry = {
            'value': value,
            'timestamp': datetime.now().isoformat(),
            'step': step
        }
        self.experiments[experiment_id]['metrics'][metric_name].append(metric_entry)
        
        if MLFLOW_AVAILABLE and self.current_run_id:
            try:
                mlflow.log_metric(metric_name, value, step=step)
            except Exception as e:
                logger.error(f"MLflow metric logging failed: {e}")
    
    async def log_artifacts(self, experiment_id: str, artifacts: Dict[str, Any]) -> None:
        """Log artifacts (models, plots, etc.) for the experiment."""
        if experiment_id not in self.experiments:
            logger.error(f"Experiment {experiment_id} not found")
            return
        
        self.experiments[experiment_id]['artifacts'].extend(list(artifacts.keys()))
        
        if MLFLOW_AVAILABLE and self.current_run_id:
            try:
                for artifact_name, artifact_path in artifacts.items():
                    if Path(artifact_path).exists():
                        mlflow.log_artifact(artifact_path, artifact_name)
            except Exception as e:
                logger.error(f"MLflow artifact logging failed: {e}")
    
    async def end_experiment(self, experiment_id: str, final_metrics: Dict[str, float] = None) -> Dict[str, Any]:
        """End experiment and return summary."""
        if experiment_id not in self.experiments:
            logger.error(f"Experiment {experiment_id} not found")
            return {}
        
        experiment = self.experiments[experiment_id]
        experiment['end_time'] = datetime.now()
        experiment['duration'] = (experiment['end_time'] - experiment['start_time']).total_seconds()
        experiment['status'] = 'completed'
        
        if final_metrics:
            for metric_name, value in final_metrics.items():
                await self.log_metric(experiment_id, metric_name, value)
        
        if MLFLOW_AVAILABLE and self.current_run_id:
            try:
                mlflow.end_run()
                self.current_run_id = None
            except Exception as e:
                logger.error(f"MLflow run end failed: {e}")
        
        summary = {
            'experiment_id': experiment_id,
            'duration_seconds': experiment['duration'],
            'total_metrics': len(experiment['metrics']),
            'final_metrics': final_metrics or {},
            'artifacts_count': len(experiment['artifacts'])
        }
        
        logger.info(f"Experiment {experiment_id} completed: {summary}")
        return summary


class ModelRegistry:
    """Manages model versions and deployment states."""
    
    def __init__(self, registry_path: str = "./models/registry"):
        self.registry_path = Path(registry_path)
        self.registry_path.mkdir(parents=True, exist_ok=True)
        self.models: Dict[str, List[ModelVersion]] = {}
        self.active_models: Dict[str, ModelVersion] = {}
        
        # Load existing registry
        self._load_registry()
    
    def _load_registry(self) -> None:
        """Load existing model registry from disk."""
        registry_file = self.registry_path / "registry.json"
        
        if registry_file.exists():
            try:
                with open(registry_file, 'r') as f:
                    registry_data = json.load(f)
                
                for model_id, versions_data in registry_data.get('models', {}).items():
                    self.models[model_id] = []
                    for version_data in versions_data:
                        version = ModelVersion(
                            model_id=version_data['model_id'],
                            version=version_data['version'],
                            model_path=version_data['model_path'],
                            metrics=version_data['metrics'],
                            metadata=version_data.get('metadata', {})
                        )
                        version.created_at = datetime.fromisoformat(version_data['created_at'])
                        version.deployment_status = version_data.get('deployment_status', 'pending')
                        version.performance_history = version_data.get('performance_history', [])
                        self.models[model_id].append(version)
                
                # Load active models
                for model_id, version_data in registry_data.get('active_models', {}).items():
                    for version in self.models.get(model_id, []):
                        if version.version == version_data['version']:
                            self.active_models[model_id] = version
                            break
                
                logger.info(f"Loaded {len(self.models)} model families from registry")
                
            except Exception as e:
                logger.error(f"Failed to load model registry: {e}")
    
    def _save_registry(self) -> None:
        """Save model registry to disk."""
        registry_data = {
            'models': {
                model_id: [version.to_dict() for version in versions]
                for model_id, versions in self.models.items()
            },
            'active_models': {
                model_id: version.to_dict()
                for model_id, version in self.active_models.items()
            },
            'last_updated': datetime.now().isoformat()
        }
        
        registry_file = self.registry_path / "registry.json"
        try:
            with open(registry_file, 'w') as f:
                json.dump(registry_data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save model registry: {e}")
    
    async def register_model(self, model_id: str, model_path: str, 
                           metrics: Dict[str, float], metadata: Dict[str, Any] = None) -> ModelVersion:
        """Register a new model version."""
        if model_id not in self.models:
            self.models[model_id] = []
        
        # Generate version number
        version = f"v{len(self.models[model_id]) + 1}.0"
        
        model_version = ModelVersion(
            model_id=model_id,
            version=version,
            model_path=model_path,
            metrics=metrics,
            metadata=metadata
        )
        
        self.models[model_id].append(model_version)
        
        # Save to MLflow if available
        if MLFLOW_AVAILABLE:
            try:
                mlflow.set_experiment("model_registry")
                with mlflow.start_run(run_name=f"{model_id}_{version}"):
                    # Log metrics
                    for metric_name, value in metrics.items():
                        mlflow.log_metric(metric_name, value)
                    
                    # Log model if it's a supported format
                    if Path(model_path).suffix == '.pkl':
                        mlflow.sklearn.log_model(
                            sk_model=model_path,
                            artifact_path="model",
                            registered_model_name=model_id
                        )
                    
                    # Log metadata
                    for key, value in (metadata or {}).items():
                        if isinstance(value, (str, int, float, bool)):
                            mlflow.log_param(key, value)
                            
            except Exception as e:
                logger.error(f"MLflow model registration failed: {e}")
        
        self._save_registry()
        logger.info(f"Registered {model_id} {version} with metrics: {metrics}")
        return model_version
    
    async def get_model_versions(self, model_id: str) -> List[ModelVersion]:
        """Get all versions of a model."""
        return self.models.get(model_id, [])
    
    async def get_best_model(self, model_id: str, metric_name: str, 
                           higher_is_better: bool = True) -> Optional[ModelVersion]:
        """Get the best performing model version based on a metric."""
        versions = self.models.get(model_id, [])
        if not versions:
            return None
        
        versions_with_metric = [v for v in versions if metric_name in v.metrics]
        if not versions_with_metric:
            return None
        
        best_version = max(versions_with_metric, 
                          key=lambda v: v.metrics[metric_name] if higher_is_better 
                          else -v.metrics[metric_name])
        
        return best_version
    
    async def promote_model(self, model_id: str, version: str) -> bool:
        """Promote a model version to active/production."""
        for model_version in self.models.get(model_id, []):
            if model_version.version == version:
                # Set previous active model to staging if exists
                if model_id in self.active_models:
                    self.active_models[model_id].deployment_status = "staging"
                
                # Promote new model to active
                model_version.deployment_status = "active"
                self.active_models[model_id] = model_version
                
                self._save_registry()
                logger.info(f"Promoted {model_id} {version} to active")
                return True
        
        logger.error(f"Model version {model_id} {version} not found")
        return False
    
    async def get_active_model(self, model_id: str) -> Optional[ModelVersion]:
        """Get the currently active model version."""
        return self.active_models.get(model_id)


class PerformanceMonitor:
    """Monitors model performance and detects drift."""
    
    def __init__(self, alert_threshold: float = 0.1):
        self.alert_threshold = alert_threshold
        self.performance_history: Dict[str, List[Dict]] = {}
        self.baseline_metrics: Dict[str, Dict[str, float]] = {}
    
    async def record_performance(self, model_id: str, metrics: Dict[str, float], 
                               timestamp: datetime = None) -> None:
        """Record model performance metrics."""
        if timestamp is None:
            timestamp = datetime.now()
        
        if model_id not in self.performance_history:
            self.performance_history[model_id] = []
        
        performance_record = {
            'timestamp': timestamp.isoformat(),
            'metrics': metrics
        }
        
        self.performance_history[model_id].append(performance_record)
        
        # Keep only last 1000 records per model
        if len(self.performance_history[model_id]) > 1000:
            self.performance_history[model_id] = self.performance_history[model_id][-1000:]
    
    async def set_baseline(self, model_id: str, baseline_metrics: Dict[str, float]) -> None:
        """Set baseline performance metrics for drift detection."""
        self.baseline_metrics[model_id] = baseline_metrics
        logger.info(f"Set baseline for {model_id}: {baseline_metrics}")
    
    async def detect_drift(self, model_id: str, window_hours: int = 24) -> Dict[str, Any]:
        """Detect performance drift in the specified time window."""
        if model_id not in self.performance_history:
            return {'drift_detected': False, 'reason': 'No performance history'}
        
        if model_id not in self.baseline_metrics:
            return {'drift_detected': False, 'reason': 'No baseline set'}
        
        # Get recent performance data
        cutoff_time = datetime.now() - timedelta(hours=window_hours)
        recent_records = [
            record for record in self.performance_history[model_id]
            if datetime.fromisoformat(record['timestamp']) > cutoff_time
        ]
        
        if len(recent_records) < 10:  # Need minimum data points
            return {'drift_detected': False, 'reason': 'Insufficient recent data'}
        
        # Calculate average recent performance
        recent_metrics = {}
        for metric_name in self.baseline_metrics[model_id]:
            values = [
                record['metrics'].get(metric_name, 0)
                for record in recent_records
                if metric_name in record['metrics']
            ]
            if values:
                recent_metrics[metric_name] = np.mean(values)
        
        # Check for drift
        drift_results = {}
        drift_detected = False
        
        for metric_name, baseline_value in self.baseline_metrics[model_id].items():
            if metric_name in recent_metrics:
                recent_value = recent_metrics[metric_name]
                drift_ratio = abs(recent_value - baseline_value) / max(abs(baseline_value), 1e-6)
                
                metric_drift = drift_ratio > self.alert_threshold
                drift_results[metric_name] = {
                    'baseline': baseline_value,
                    'recent': recent_value,
                    'drift_ratio': drift_ratio,
                    'drift_detected': metric_drift
                }
                
                if metric_drift:
                    drift_detected = True
        
        result = {
            'drift_detected': drift_detected,
            'model_id': model_id,
            'window_hours': window_hours,
            'metrics': drift_results,
            'timestamp': datetime.now().isoformat()
        }
        
        if drift_detected:
            logger.warning(f"Performance drift detected for {model_id}: {drift_results}")
        
        return result
    
    async def get_performance_trend(self, model_id: str, metric_name: str, 
                                  hours: int = 168) -> List[Tuple[datetime, float]]:
        """Get performance trend for a specific metric over time."""
        if model_id not in self.performance_history:
            return []
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        trend_data = []
        
        for record in self.performance_history[model_id]:
            timestamp = datetime.fromisoformat(record['timestamp'])
            if timestamp > cutoff_time and metric_name in record['metrics']:
                trend_data.append((timestamp, record['metrics'][metric_name]))
        
        return sorted(trend_data, key=lambda x: x[0])


class MLOpsManager:
    """Main MLOps infrastructure manager orchestrating all components."""
    
    def __init__(self, registry_path: str = "./models/registry",
                 experiment_name: str = "auriel_ai_experiments"):
        self.experiment_tracker = ExperimentTracker(experiment_name)
        self.model_registry = ModelRegistry(registry_path)
        self.performance_monitor = PerformanceMonitor()
        
        # Configuration
        self.config = {
            'auto_promote_threshold': 0.05,  # Auto-promote if 5% better
            'drift_check_interval': 3600,    # Check drift every hour
            'max_model_versions': 10,        # Keep max 10 versions per model
            'retraining_threshold': 0.15     # Retrain if 15% performance drop
        }
        
        logger.info("MLOps Manager initialized")
    
    async def train_and_evaluate_model(self, model_id: str, training_config: Dict[str, Any],
                                     model_trainer_func, evaluation_func) -> Dict[str, Any]:
        """Complete model training and evaluation workflow."""
        # Start experiment
        experiment_id = await self.experiment_tracker.start_experiment({
            'model_id': model_id,
            'training_config': training_config,
            'training_timestamp': datetime.now().isoformat()
        })
        
        try:
            # Train model
            model_path, training_metrics = await model_trainer_func(training_config)
            
            # Log training metrics
            for metric_name, value in training_metrics.items():
                await self.experiment_tracker.log_metric(experiment_id, f"training_{metric_name}", value)
            
            # Evaluate model
            evaluation_metrics = await evaluation_func(model_path)
            
            # Log evaluation metrics
            for metric_name, value in evaluation_metrics.items():
                await self.experiment_tracker.log_metric(experiment_id, f"eval_{metric_name}", value)
            
            # Register model
            all_metrics = {**training_metrics, **evaluation_metrics}
            model_version = await self.model_registry.register_model(
                model_id=model_id,
                model_path=model_path,
                metrics=all_metrics,
                metadata={
                    'experiment_id': experiment_id,
                    'training_config': training_config
                }
            )
            
            # Auto-promotion logic
            await self._check_auto_promotion(model_id, model_version)
            
            # End experiment
            experiment_summary = await self.experiment_tracker.end_experiment(experiment_id, all_metrics)
            
            return {
                'success': True,
                'model_version': model_version.to_dict(),
                'experiment_summary': experiment_summary,
                'auto_promoted': model_version.deployment_status == 'active'
            }
            
        except Exception as e:
            logger.error(f"Model training failed: {e}")
            await self.experiment_tracker.end_experiment(experiment_id, {'error': str(e)})
            return {
                'success': False,
                'error': str(e),
                'experiment_id': experiment_id
            }
    
    async def _check_auto_promotion(self, model_id: str, new_version: ModelVersion) -> None:
        """Check if new model should be auto-promoted."""
        current_active = await self.model_registry.get_active_model(model_id)
        
        if not current_active:
            # No active model, promote this one
            await self.model_registry.promote_model(model_id, new_version.version)
            logger.info(f"Auto-promoted {model_id} {new_version.version} (first model)")
            return
        
        # Compare key metrics for auto-promotion
        key_metrics = ['accuracy', 'f1_score', 'auc_score', 'precision', 'recall']
        improvements = []
        
        for metric in key_metrics:
            if metric in new_version.metrics and metric in current_active.metrics:
                current_value = current_active.metrics[metric]
                new_value = new_version.metrics[metric]
                improvement = (new_value - current_value) / max(abs(current_value), 1e-6)
                
                if improvement > self.config['auto_promote_threshold']:
                    improvements.append((metric, improvement))
        
        # Auto-promote if significant improvement
        if improvements:
            await self.model_registry.promote_model(model_id, new_version.version)
            logger.info(f"Auto-promoted {model_id} {new_version.version} due to improvements: {improvements}")
    
    async def monitor_model_performance(self, model_id: str, metrics: Dict[str, float]) -> Dict[str, Any]:
        """Monitor model performance and check for drift."""
        # Record performance
        await self.performance_monitor.record_performance(model_id, metrics)
        
        # Check for drift
        drift_result = await self.performance_monitor.detect_drift(model_id)
        
        # Trigger retraining if severe drift detected
        if drift_result['drift_detected']:
            severe_drift = any(
                metric_data['drift_ratio'] > self.config['retraining_threshold']
                for metric_data in drift_result['metrics'].values()
            )
            
            if severe_drift:
                logger.warning(f"Severe drift detected for {model_id}, triggering retraining")
                drift_result['retraining_triggered'] = True
                # Here you would trigger your retraining pipeline
            else:
                drift_result['retraining_triggered'] = False
        
        return drift_result
    
    async def get_model_status(self, model_id: str) -> Dict[str, Any]:
        """Get comprehensive model status."""
        versions = await self.model_registry.get_model_versions(model_id)
        active_model = await self.model_registry.get_active_model(model_id)
        best_model = await self.model_registry.get_best_model(model_id, 'accuracy', higher_is_better=True)
        
        # Get recent performance
        recent_drift = await self.performance_monitor.detect_drift(model_id, window_hours=24)
        
        return {
            'model_id': model_id,
            'total_versions': len(versions),
            'active_version': active_model.version if active_model else None,
            'best_version': best_model.version if best_model else None,
            'recent_performance': recent_drift,
            'versions': [v.to_dict() for v in versions[-5:]]  # Last 5 versions
        }
    
    async def cleanup_old_models(self) -> Dict[str, int]:
        """Clean up old model versions to save space."""
        cleaned_count = 0
        total_models = 0
        
        for model_id, versions in self.model_registry.models.items():
            total_models += len(versions)
            
            if len(versions) > self.config['max_model_versions']:
                # Keep the most recent versions and the active one
                active_model = await self.model_registry.get_active_model(model_id)
                
                # Sort by creation date, keep newest
                versions.sort(key=lambda v: v.created_at, reverse=True)
                versions_to_keep = versions[:self.config['max_model_versions']]
                
                # Always keep active model
                if active_model and active_model not in versions_to_keep:
                    versions_to_keep.append(active_model)
                
                versions_to_remove = [v for v in versions if v not in versions_to_keep]
                
                # Remove old versions
                for version in versions_to_remove:
                    try:
                        model_path = Path(version.model_path)
                        if model_path.exists():
                            model_path.unlink()
                        cleaned_count += 1
                    except Exception as e:
                        logger.error(f"Failed to clean up {version.model_path}: {e}")
                
                # Update registry
                self.model_registry.models[model_id] = versions_to_keep
        
        self.model_registry._save_registry()
        
        return {
            'models_cleaned': cleaned_count,
            'total_models': total_models,
            'disk_space_freed': f"Estimated cleanup of {cleaned_count} model files"
        }


# Global MLOps manager instance
mlops_manager: Optional[MLOpsManager] = None

def get_mlops_manager() -> MLOpsManager:
    """Get global MLOps manager instance."""
    global mlops_manager
    if mlops_manager is None:
        mlops_manager = MLOpsManager()
    return mlops_manager


# Integration API for other Claude instances
async def register_model_for_claude(model_id: str, model_data: Any, 
                                  performance_metrics: Dict[str, float],
                                  claude_instance: str) -> Dict[str, Any]:
    """
    Simplified API for other Claude instances to register models.
    
    Args:
        model_id: Unique identifier for the model
        model_data: Model file path or serialized model
        performance_metrics: Performance metrics (accuracy, f1_score, etc.)
        claude_instance: Which Claude instance is registering (e.g., "claude_1_phase3")
    
    Returns:
        Registration result with version info and status
    """
    manager = get_mlops_manager()
    
    # Create model path
    model_path = f"./models/{claude_instance}/{model_id}_{int(time.time())}.pkl"
    Path(model_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Save model (simple serialization for now)
    try:
        import pickle
        with open(model_path, 'wb') as f:
            pickle.dump(model_data, f)
    except Exception as e:
        logger.error(f"Failed to save model: {e}")
        return {'success': False, 'error': str(e)}
    
    # Register with MLOps
    model_version = await manager.model_registry.register_model(
        model_id=model_id,
        model_path=model_path,
        metrics=performance_metrics,
        metadata={'claude_instance': claude_instance}
    )
    
    return {
        'success': True,
        'model_id': model_id,
        'version': model_version.version,
        'status': model_version.deployment_status,
        'metrics': performance_metrics
    }


async def track_model_performance_for_claude(model_id: str, metrics: Dict[str, float]) -> Dict[str, Any]:
    """
    Simplified API for other Claude instances to track model performance.
    
    Args:
        model_id: Model identifier
        metrics: Current performance metrics
    
    Returns:
        Performance monitoring result with drift detection
    """
    manager = get_mlops_manager()
    return await manager.monitor_model_performance(model_id, metrics)


if __name__ == "__main__":
    # Test the MLOps system
    import asyncio
    
    async def test_mlops():
        manager = MLOpsManager()
        
        # Test model registration
        test_model_version = await manager.model_registry.register_model(
            model_id="test_model",
            model_path="./test_model.pkl",
            metrics={"accuracy": 0.85, "f1_score": 0.82}
        )
        
        print(f"Registered model: {test_model_version.to_dict()}")
        
        # Test performance monitoring
        await manager.performance_monitor.set_baseline("test_model", {"accuracy": 0.85})
        await manager.performance_monitor.record_performance("test_model", {"accuracy": 0.83})
        
        drift_result = await manager.performance_monitor.detect_drift("test_model")
        print(f"Drift detection: {drift_result}")
        
        # Test model status
        status = await manager.get_model_status("test_model")
        print(f"Model status: {status}")
    
    asyncio.run(test_mlops())