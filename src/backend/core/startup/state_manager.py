"""
Learning State Management and Restoration

Manages and restores learning system state including:
- Model training progress
- Learning history
- Performance metrics
- Training queues
- Optimization states
"""

import os
import json
import time
import logging
from typing import Dict, Optional, Any, List, Tuple
from pathlib import Path
from datetime import datetime
import shutil
from dataclasses import dataclass, asdict
import threading
import hashlib

import torch
import numpy as np

from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.secure_file_handler import SecureFileHandler
from ...filesystem.paths import SafePath

logger = logging.getLogger(__name__)


@dataclass
class ModelState:
    """State information for a single model"""
    model_name: str
    version: str
    epoch: int
    best_loss: float
    best_accuracy: float
    training_history: List[Dict[str, float]]
    last_checkpoint: str
    last_updated: datetime
    optimizer_state: Optional[Dict] = None
    scheduler_state: Optional[Dict] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        data = asdict(self)
        data['last_updated'] = self.last_updated.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ModelState':
        """Create from dictionary"""
        data['last_updated'] = datetime.fromisoformat(data['last_updated'])
        return cls(**data)


@dataclass
class LearningState:
    """Overall learning system state"""
    session_id: str
    start_time: datetime
    models: Dict[str, ModelState]
    global_metrics: Dict[str, float]
    pattern_cache_stats: Dict[str, Any]
    training_queue: List[Dict[str, Any]]
    active_experiments: List[Dict[str, Any]]
    system_config: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'session_id': self.session_id,
            'start_time': self.start_time.isoformat(),
            'models': {name: state.to_dict() for name, state in self.models.items()},
            'global_metrics': self.global_metrics,
            'pattern_cache_stats': self.pattern_cache_stats,
            'training_queue': self.training_queue,
            'active_experiments': self.active_experiments,
            'system_config': self.system_config
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LearningState':
        """Create from dictionary"""
        data['start_time'] = datetime.fromisoformat(data['start_time'])
        data['models'] = {
            name: ModelState.from_dict(state) 
            for name, state in data['models'].items()
        }
        return cls(**data)


class StateManager:
    """Manages learning system state with persistence"""
    
    def __init__(self, state_dir: str = "state/learning"):
        # Use SafePath to prevent directory traversal
        safe_path = SafePath(state_dir)
        self.state_dir = Path(safe_path.path)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        
        self.current_state: Optional[LearningState] = None
        self.checkpoint_dir = self.state_dir / "checkpoints"
        self.checkpoint_dir.mkdir(exist_ok=True)
        
        self._save_lock = threading.Lock()
        self._autosave_interval = 300  # 5 minutes
        self._autosave_thread = None
        self._stop_autosave = threading.Event()
        
        # Security: maximum state file size (100MB)
        self.max_state_size = 100 * 1024 * 1024
    
    def initialize_state(self, session_id: Optional[str] = None) -> LearningState:
        """Initialize a new learning state"""
        if session_id is None:
            session_id = f"session_{int(time.time())}"
        else:
            # Validate session ID to prevent injection
            if not InputValidator.validate_string(session_id, max_length=100):
                raise ValueError(f"Invalid session ID: {session_id}")
            
            # Ensure session ID is safe for filenames
            safe_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")
            if not all(c in safe_chars for c in session_id):
                raise ValueError("Session ID contains invalid characters")
        
        self.current_state = LearningState(
            session_id=session_id,
            start_time=datetime.now(),
            models={},
            global_metrics={
                'total_training_time': 0.0,
                'total_patterns_learned': 0,
                'average_accuracy': 0.0,
                'total_videos_processed': 0
            },
            pattern_cache_stats={},
            training_queue=[],
            active_experiments=[],
            system_config={}
        )
        
        logger.info(f"Initialized new learning state: {session_id}")
        return self.current_state
    
    def save_state(self, state: Optional[LearningState] = None) -> str:
        """Save current state to disk securely"""
        with self._save_lock:
            if state is None:
                state = self.current_state
            
            if state is None:
                raise ValueError("No state to save")
            
            # Validate session ID is safe for filename
            safe_path = SafePath(self.state_dir)
            state_file = safe_path.join(f"{state.session_id}_state.json").path
            
            # Use secure file handler
            secure_handler = SecureFileHandler()
            
            # Convert state to JSON
            state_data = state.to_dict()
            state_json = json.dumps(state_data, indent=2)
            
            # Check size limit
            if len(state_json.encode()) > self.max_state_size:
                raise ValueError(f"State file too large: {len(state_json.encode())} bytes")
            
            # Write atomically using secure temp file
            with secure_handler.secure_temp_file(mode='w', suffix='.json') as temp_file:
                temp_file.write(state_json)
                temp_file.flush()
                
                # Move atomically to final location
                secure_handler.secure_move(temp_file.name, state_file)
            
            # Update latest symlink (if supported)
            try:
                latest_link = self.state_dir / "latest_state.json"
                if latest_link.exists():
                    latest_link.unlink()
                latest_link.symlink_to(Path(state_file).name)
            except (OSError, NotImplementedError):
                # Symlinks might not be supported on some systems
                pass
            
            logger.info(f"Saved state to {state_file}")
            return str(state_file)
    
    def load_state(self, session_id: Optional[str] = None) -> Optional[LearningState]:
        """Load state from disk with security validation"""
        try:
            if session_id is None:
                # Load latest state
                state_file = self.state_dir / "latest_state.json"
            else:
                # Validate session ID
                if not InputValidator.validate_string(session_id, max_length=100):
                    raise ValueError(f"Invalid session ID: {session_id}")
                
                # Use SafePath to prevent directory traversal
                safe_path = SafePath(self.state_dir)
                state_file = Path(safe_path.join(f"{session_id}_state.json").path)
            
            if not state_file.exists():
                logger.warning(f"State file not found: {state_file}")
                return None
            
            # Check file size before loading
            file_size = os.path.getsize(state_file)
            if file_size > self.max_state_size:
                raise ValueError(f"State file too large: {file_size} bytes")
            
            # Load and validate JSON
            with open(state_file, 'r') as f:
                data = json.load(f)
            
            # Basic structure validation
            if not isinstance(data, dict):
                raise ValueError("Invalid state file format")
            
            required_keys = ['session_id', 'start_time', 'models', 'global_metrics']
            for key in required_keys:
                if key not in data:
                    raise ValueError(f"Missing required key in state: {key}")
            
            self.current_state = LearningState.from_dict(data)
            logger.info(f"Loaded state from {state_file}")
            
            return self.current_state
            
        except Exception as e:
            logger.error(f"Failed to load state: {e}")
            return None
    
    def save_model_checkpoint(self, model_name: str, model: torch.nn.Module,
                            optimizer: Optional[torch.optim.Optimizer] = None,
                            epoch: int = 0, loss: float = 0.0,
                            accuracy: float = 0.0) -> str:
        """Save model checkpoint securely"""
        # Validate model name
        if not InputValidator.validate_string(model_name, max_length=100):
            raise ValueError(f"Invalid model name: {model_name}")
        
        # Ensure model name is safe for filenames
        safe_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")
        if not all(c in safe_chars for c in model_name):
            raise ValueError("Model name contains invalid characters")
        
        # Use SafePath for checkpoint path
        safe_path = SafePath(self.checkpoint_dir)
        checkpoint_path = safe_path.join(f"{model_name}_epoch_{epoch}.pth").path
        
        checkpoint = {
            'model_state_dict': model.state_dict(),
            'epoch': epoch,
            'loss': loss,
            'accuracy': accuracy,
            'timestamp': datetime.now().isoformat(),
            'checksum': None  # Will be calculated after saving
        }
        
        if optimizer is not None:
            checkpoint['optimizer_state_dict'] = optimizer.state_dict()
        
        # Use secure file handler for atomic write
        secure_handler = SecureFileHandler()
        with secure_handler.secure_temp_file(mode='wb', suffix='.pth') as temp_file:
            torch.save(checkpoint, temp_file, _use_new_zipfile_serialization=True)
            temp_file.flush()
            
            # Calculate checksum for integrity
            temp_file.seek(0)
            checksum = hashlib.sha256(temp_file.read()).hexdigest()
            
            # Move to final location
            secure_handler.secure_move(temp_file.name, checkpoint_path)
        
        # Update model state
        if self.current_state:
            if model_name not in self.current_state.models:
                self.current_state.models[model_name] = ModelState(
                    model_name=model_name,
                    version="1.0",
                    epoch=epoch,
                    best_loss=loss,
                    best_accuracy=accuracy,
                    training_history=[],
                    last_checkpoint=str(checkpoint_path),
                    last_updated=datetime.now()
                )
            else:
                state = self.current_state.models[model_name]
                state.epoch = epoch
                state.last_checkpoint = str(checkpoint_path)
                state.last_updated = datetime.now()
                
                if loss < state.best_loss:
                    state.best_loss = loss
                if accuracy > state.best_accuracy:
                    state.best_accuracy = accuracy
                
                state.training_history.append({
                    'epoch': epoch,
                    'loss': loss,
                    'accuracy': accuracy,
                    'timestamp': datetime.now().isoformat()
                })
        
        logger.info(f"Saved checkpoint for {model_name} at epoch {epoch}")
        return str(checkpoint_path)
    
    def load_model_checkpoint(self, model_name: str, model: torch.nn.Module,
                            optimizer: Optional[torch.optim.Optimizer] = None,
                            latest: bool = True) -> Optional[Dict[str, Any]]:
        """Load model checkpoint with security validation"""
        try:
            # Validate model name
            if not InputValidator.validate_string(model_name, max_length=100):
                raise ValueError(f"Invalid model name: {model_name}")
            
            if latest and self.current_state and model_name in self.current_state.models:
                checkpoint_path = self.current_state.models[model_name].last_checkpoint
            else:
                # Find latest checkpoint with validation
                pattern = f"{model_name}_epoch_*.pth"
                checkpoints = []
                for p in self.checkpoint_dir.glob(pattern):
                    # Validate each path
                    safe_path = SafePath(p)
                    if safe_path.is_safe():
                        checkpoints.append(p)
                
                if not checkpoints:
                    logger.warning(f"No checkpoints found for {model_name}")
                    return None
                
                checkpoint_path = max(checkpoints, key=lambda p: p.stat().st_mtime)
            
            # Validate checkpoint path
            if not InputValidator.validate_path(str(checkpoint_path)):
                raise ValueError(f"Invalid checkpoint path: {checkpoint_path}")
            
            # Check file size before loading
            file_size = os.path.getsize(checkpoint_path)
            max_checkpoint_size = 5 * 1024 * 1024 * 1024  # 5GB max
            if file_size > max_checkpoint_size:
                raise ValueError(f"Checkpoint file too large: {file_size} bytes")
            
            # Load with weights_only=True for security (PyTorch 2.0+)
            try:
                checkpoint = torch.load(checkpoint_path, map_location='cpu', weights_only=True)
            except TypeError:
                # Fallback for older PyTorch versions
                logger.warning("Using legacy torch.load without weights_only - security risk")
                checkpoint = torch.load(checkpoint_path, map_location='cpu')
            
            # Verify checkpoint structure
            if not isinstance(checkpoint, dict) or 'model_state_dict' not in checkpoint:
                raise ValueError("Invalid checkpoint format")
            
            # Load model state
            model.load_state_dict(checkpoint['model_state_dict'])
            
            # Load optimizer state if provided
            if optimizer is not None and 'optimizer_state_dict' in checkpoint:
                optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
            
            logger.info(f"Loaded checkpoint for {model_name} from {checkpoint_path}")
            return checkpoint
            
        except Exception as e:
            logger.error(f"Failed to load checkpoint for {model_name}: {e}")
            return None
    
    def update_global_metrics(self, metrics: Dict[str, float]):
        """Update global learning metrics"""
        if self.current_state:
            self.current_state.global_metrics.update(metrics)
    
    def add_to_training_queue(self, task: Dict[str, Any]):
        """Add task to training queue with validation"""
        if self.current_state:
            # Validate task structure
            if not isinstance(task, dict):
                raise ValueError("Task must be a dictionary")
            
            # Ensure task has required fields
            if 'id' not in task:
                task['id'] = f"task_{int(time.time())}_{len(self.current_state.training_queue)}"
            
            # Validate task ID
            if not InputValidator.validate_string(str(task['id']), max_length=200):
                raise ValueError(f"Invalid task ID: {task['id']}")
            
            # Limit queue size to prevent resource exhaustion
            max_queue_size = 10000
            if len(self.current_state.training_queue) >= max_queue_size:
                raise ValueError(f"Training queue full: {max_queue_size} tasks")
            
            task['added_at'] = datetime.now().isoformat()
            task['status'] = 'pending'
            self.current_state.training_queue.append(task)
    
    def get_next_training_task(self) -> Optional[Dict[str, Any]]:
        """Get next task from training queue"""
        if self.current_state and self.current_state.training_queue:
            for task in self.current_state.training_queue:
                if task['status'] == 'pending':
                    task['status'] = 'in_progress'
                    task['started_at'] = datetime.now().isoformat()
                    return task
        return None
    
    def complete_training_task(self, task_id: str, results: Dict[str, Any]):
        """Mark training task as complete"""
        if self.current_state:
            for task in self.current_state.training_queue:
                if task.get('id') == task_id:
                    task['status'] = 'completed'
                    task['completed_at'] = datetime.now().isoformat()
                    task['results'] = results
                    break
    
    def start_autosave(self):
        """Start automatic state saving"""
        if self._autosave_thread is None or not self._autosave_thread.is_alive():
            self._stop_autosave.clear()
            self._autosave_thread = threading.Thread(target=self._autosave_worker)
            self._autosave_thread.daemon = True
            self._autosave_thread.start()
            logger.info("Started autosave thread")
    
    def stop_autosave(self):
        """Stop automatic state saving"""
        self._stop_autosave.set()
        if self._autosave_thread:
            self._autosave_thread.join()
        logger.info("Stopped autosave thread")
    
    def _autosave_worker(self):
        """Worker thread for automatic saving"""
        while not self._stop_autosave.is_set():
            time.sleep(self._autosave_interval)
            if self.current_state:
                try:
                    self.save_state()
                except Exception as e:
                    logger.error(f"Autosave failed: {e}")
    
    def get_state_summary(self) -> Dict[str, Any]:
        """Get summary of current state"""
        if not self.current_state:
            return {}
        
        return {
            'session_id': self.current_state.session_id,
            'uptime_hours': (datetime.now() - self.current_state.start_time).total_seconds() / 3600,
            'models_count': len(self.current_state.models),
            'total_training_time': self.current_state.global_metrics.get('total_training_time', 0),
            'average_accuracy': self.current_state.global_metrics.get('average_accuracy', 0),
            'queue_size': len(self.current_state.training_queue),
            'pending_tasks': sum(1 for t in self.current_state.training_queue if t['status'] == 'pending'),
            'active_experiments': len(self.current_state.active_experiments)
        }


class LearningStateRestorer:
    """Restores learning system to previous state"""
    
    def __init__(self, state_manager: StateManager):
        self.state_manager = state_manager
        self.restoration_stats = {
            'models_restored': 0,
            'checkpoints_loaded': 0,
            'patterns_restored': 0,
            'time_taken': 0.0
        }
    
    def restore_system(self, session_id: Optional[str] = None) -> bool:
        """Restore entire learning system"""
        start_time = time.time()
        
        try:
            # Load state
            state = self.state_manager.load_state(session_id)
            if not state:
                logger.warning("No previous state found to restore")
                return False
            
            logger.info(f"Restoring learning system from session: {state.session_id}")
            
            # Restore models
            self._restore_models(state)
            
            # Restore training queue
            self._restore_training_queue(state)
            
            # Restore experiments
            self._restore_experiments(state)
            
            # Restore system config
            self._restore_config(state)
            
            self.restoration_stats['time_taken'] = time.time() - start_time
            
            logger.info(f"System restoration completed: {self.restoration_stats}")
            
            # Start autosave
            self.state_manager.start_autosave()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to restore system: {e}")
            return False
    
    def _restore_models(self, state: LearningState):
        """Restore model states"""
        for model_name, model_state in state.models.items():
            try:
                logger.info(f"Restoring model: {model_name}")
                # In real implementation, this would recreate and load the model
                # For now, we just track the restoration
                self.restoration_stats['models_restored'] += 1
                
                if os.path.exists(model_state.last_checkpoint):
                    self.restoration_stats['checkpoints_loaded'] += 1
                    
            except Exception as e:
                logger.error(f"Failed to restore model {model_name}: {e}")
    
    def _restore_training_queue(self, state: LearningState):
        """Restore pending training tasks"""
        pending_tasks = [t for t in state.training_queue if t['status'] == 'pending']
        logger.info(f"Restoring {len(pending_tasks)} pending training tasks")
        
        # Reset in-progress tasks to pending
        for task in state.training_queue:
            if task['status'] == 'in_progress':
                task['status'] = 'pending'
                task.pop('started_at', None)
    
    def _restore_experiments(self, state: LearningState):
        """Restore active experiments"""
        logger.info(f"Restoring {len(state.active_experiments)} experiments")
        # In real implementation, this would restart experiments
    
    def _restore_config(self, state: LearningState):
        """Restore system configuration"""
        logger.info("Restoring system configuration")
        # In real implementation, this would apply saved configuration
    
    def get_restoration_stats(self) -> Dict[str, Any]:
        """Get restoration statistics"""
        return self.restoration_stats.copy()