"""
Base Model Implementation
=========================

Base class for all ML models in the Auriel AI system.
"""

import os
import json
from abc import ABC
from pathlib import Path
from typing import Dict, Any, Optional, Union, List, Tuple
from datetime import datetime

import torch
import torch.nn as nn
import numpy as np

from .interfaces import ModelInterface, TrainingInterface, InferenceInterface
from .gpu_manager import GPUManager
from ..config.model_config import ModelConfig
import logging

logger = logging.getLogger(__name__)


class BaseIntelligentModel(nn.Module):
    """Base class for intelligent models with built-in learning capabilities."""
    
    def __init__(self, config: Union[Dict[str, Any], ModelConfig, None] = None, gpu_manager: Optional[GPUManager] = None, force_cpu: bool = False):
        """
        Initialize base intelligent model.
        
        Args:
            config: Model configuration dictionary or ModelConfig object (optional)
            gpu_manager: Optional GPU manager instance
            force_cpu: Force CPU usage even if GPUs are available
        """
        super().__init__()
        
        # Handle both dict and ModelConfig inputs, with None fallback
        if config is None:
            # Provide default configuration when None is passed
            self.config = self._get_default_config()
            self.model_config = None
        elif isinstance(config, ModelConfig):
            self.model_config = config
            self.config = config.to_dict()
        else:
            self.config = config
            self.model_config = None
            
        # Check for force CPU flag in config
        if self.config.get('force_cpu', False):
            force_cpu = True
            
        self._force_cpu = force_cpu
        
        if not force_cpu:
            self.gpu_manager = gpu_manager or GPUManager()
            # Initialize device - check if GPU is actually available
            if self.gpu_manager.device_count > 0:
                self.device = self.gpu_manager.get_device()
            else:
                # Fall back to CPU if no GPUs found
                self.device = torch.device('cpu')
                logger.info(f"Model '{self.config.get('name', 'BaseIntelligentModel')}' using CPU (no GPUs available)")
        else:
            self.gpu_manager = None
            self.device = torch.device('cpu')
            logger.info(f"Model '{self.config.get('name', 'BaseIntelligentModel')}' using CPU (forced)")
        
        # Model metadata
        self.model_name = self.config.get('name', 'unnamed_model')
        self.model_version = self.config.get('version', '1.0.0')
        self.model_id = f"{self.model_name}_{self.model_version}"
        
        # Learning state
        self.is_learning = False
        self.learning_rate = self.config.get('learning_rate', 0.001)
        self.adaptation_rate = self.config.get('adaptation_rate', 0.1)
        
        # Move to device
        self.to(self.device)
        
        # Initialize logger
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def adapt(self, feedback: Dict[str, Any]) -> None:
        """
        Adapt the model based on feedback.
        
        Args:
            feedback: Feedback dictionary with performance metrics
        """
        # Override in subclasses
        pass
    
    def learn_online(self, data: Dict[str, Any]) -> None:
        """
        Perform online learning with new data.
        
        Args:
            data: New data for learning
        """
        # Override in subclasses
        pass
    
    def get_learning_state(self) -> Dict[str, Any]:
        """Get current learning state."""
        return {
            'is_learning': self.is_learning,
            'learning_rate': self.learning_rate,
            'adaptation_rate': self.adaptation_rate,
            'model_id': self.model_id
        }
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration for the intelligent model."""
        return {
            'name': 'BaseIntelligentModel',
            'version': '1.0.0',
            'learning_rate': 0.001,
            'adaptation_rate': 0.1,
            'device': 'auto',
            'mixed_precision': False
        }


class BaseModel(nn.Module, ModelInterface, TrainingInterface, InferenceInterface):
    """Base class for all Auriel AI ML models."""
    
    def __init__(self, config: Union[Dict[str, Any], ModelConfig, None] = None, gpu_manager: Optional[GPUManager] = None, skip_gpu_init: bool = False, force_cpu: bool = False):
        """
        Initialize base model.
        
        Args:
            config: Model configuration dictionary or ModelConfig object (optional)
            gpu_manager: Optional GPU manager instance
            skip_gpu_init: Skip GPU initialization to prevent blocking during startup
            force_cpu: Force CPU usage even if GPUs are available
        """
        super().__init__()
        
        # Handle both dict and ModelConfig inputs, with None fallback
        if config is None:
            # Provide default configuration when None is passed
            self.config = self._get_default_config()
            self.model_config = None
        elif isinstance(config, ModelConfig):
            self.model_config = config
            self.config = config.to_dict()
        else:
            self.config = config
            self.model_config = None
            
        # Check for force CPU flag in config
        if self.config.get('force_cpu', False):
            force_cpu = True
            
        # Skip GPU initialization if requested (for startup performance) or forced CPU
        self._skip_gpu_init = skip_gpu_init or force_cpu
        self._force_cpu = force_cpu
        
        if not skip_gpu_init and not force_cpu:
            self.gpu_manager = gpu_manager or GPUManager()
            # Device setup - check if GPU is actually available
            if self.gpu_manager.device_count > 0:
                self.device = self.gpu_manager.get_device()
            else:
                # Fall back to CPU if no GPUs found
                self.device = torch.device('cpu')
                logger.info(f"Model '{self.config.get('name', 'BaseModel')}' using CPU (no GPUs available)")
        else:
            self.gpu_manager = None
            self.device = torch.device('cpu')  # Default to CPU during startup
        
        # Model metadata
        self._name = self.config.get('name', 'BaseModel')
        self._version = self.config.get('version', '0.1.0')
        self.created_at = datetime.now()
        
        # Training state
        self.current_epoch = 0
        self.global_step = 0
        self.best_metric = float('inf')
        self.training_history = []
        
        # Initialize logger
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Move model to device after initialization (skip if GPU init disabled)
        if not skip_gpu_init and not force_cpu:
            self.post_init()
        else:
            reason = "forced CPU" if force_cpu else "GPU init skipped for startup performance"
            logger.info(f"Model '{self.name}' v{self.version} initialized on CPU ({reason})")
    
    def post_init(self):
        """Post-initialization setup."""
        self.to(self.device)
        logger.info(f"Model '{self.name}' v{self.version} initialized on {self.device}")
    
    def enable_gpu_acceleration(self, gpu_manager: Optional[GPUManager] = None):
        """Enable GPU acceleration after startup (if it was skipped initially)."""
        if self._force_cpu:
            logger.warning(f"GPU acceleration cannot be enabled for '{self.name}' - forced CPU mode")
            return
            
        if self._skip_gpu_init:
            self.gpu_manager = gpu_manager or GPUManager()
            # Only enable GPU if devices are actually available
            if self.gpu_manager.device_count > 0:
                self.device = self.gpu_manager.get_device()
                self.to(self.device)
                self._skip_gpu_init = False
                logger.info(f"GPU acceleration enabled for '{self.name}' on {self.device}")
            else:
                logger.warning(f"Cannot enable GPU acceleration for '{self.name}' - no GPUs available")
        else:
            logger.debug(f"GPU acceleration already enabled for '{self.name}'")
    
    # ModelInterface implementation
    
    def forward(self, inputs: Union[torch.Tensor, Dict[str, torch.Tensor]]) -> torch.Tensor:
        """Forward pass - to be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement forward()")
    
    def save(self, path: Path) -> None:
        """
        Save model to disk.
        
        Args:
            path: Path to save the model
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # Prepare checkpoint
        checkpoint = {
            'model_state_dict': self.state_dict(),
            'config': self.config,
            'metadata': {
                'name': self.name,
                'version': self.version,
                'created_at': self.created_at.isoformat(),
                'saved_at': datetime.now().isoformat(),
                'current_epoch': self.current_epoch,
                'global_step': self.global_step,
                'best_metric': self.best_metric
            },
            'training_history': self.training_history
        }
        
        # Save checkpoint
        torch.save(checkpoint, path)
        
        # Save config separately as JSON for easy inspection
        config_path = path.parent / f"{path.stem}_config.json"
        with open(config_path, 'w') as f:
            json.dump(self.config, f, indent=2)
        
        logger.info(f"Model saved to {path}")
    
    def load(self, path: Path) -> None:
        """
        Load model from disk.
        
        Args:
            path: Path to load the model from
        """
        path = Path(path)
        
        if not path.exists():
            raise FileNotFoundError(f"Model checkpoint not found at {path}")
        
        # Load checkpoint
        checkpoint = torch.load(path, map_location=self.device)
        
        # Load state dict
        self.load_state_dict(checkpoint['model_state_dict'])
        
        # Load metadata
        metadata = checkpoint.get('metadata', {})
        self.current_epoch = metadata.get('current_epoch', 0)
        self.global_step = metadata.get('global_step', 0)
        self.best_metric = metadata.get('best_metric', float('inf'))
        
        # Load training history
        self.training_history = checkpoint.get('training_history', [])
        
        logger.info(f"Model loaded from {path}")
    
    def get_config(self) -> Dict[str, Any]:
        """Get model configuration."""
        return self.config.copy()
    
    @property
    def name(self) -> str:
        """Model name."""
        return self._name
    
    @property
    def version(self) -> str:
        """Model version."""
        return self._version
    
    # TrainingInterface implementation
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Perform a single training step - to be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement train_step()")
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Perform a single validation step - to be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement validation_step()")
    
    def configure_optimizers(self) -> Tuple[List[torch.optim.Optimizer], 
                                          List[torch.optim.lr_scheduler._LRScheduler]]:
        """
        Configure optimizers and schedulers.
        
        Returns:
            Tuple of (optimizers, schedulers)
        """
        # Default optimizer
        optimizer = torch.optim.Adam(
            self.parameters(),
            lr=self.config.get('learning_rate', 1e-3),
            weight_decay=self.config.get('weight_decay', 1e-4)
        )
        
        # Default scheduler (optional)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer,
            mode='min',
            factor=0.5,
            patience=5,
            verbose=True
        )
        
        return [optimizer], [scheduler]
    
    def on_epoch_start(self, epoch: int) -> None:
        """Called at the start of each epoch."""
        self.current_epoch = epoch
        logger.info(f"Starting epoch {epoch}")
    
    def on_epoch_end(self, epoch: int, metrics: Dict[str, float]) -> None:
        """Called at the end of each epoch."""
        # Update training history
        self.training_history.append({
            'epoch': epoch,
            'metrics': metrics,
            'timestamp': datetime.now().isoformat()
        })
        
        # Check if best model
        val_metric = metrics.get('val_loss', float('inf'))
        if val_metric < self.best_metric:
            self.best_metric = val_metric
            logger.info(f"New best model! Val loss: {val_metric:.4f}")
    
    # InferenceInterface implementation
    
    def predict(self, inputs: Union[torch.Tensor, np.ndarray]) -> np.ndarray:
        """
        Make predictions on inputs.
        
        Args:
            inputs: Input data
            
        Returns:
            Predictions as numpy array
        """
        self.eval()
        
        # Convert to tensor if needed
        if isinstance(inputs, np.ndarray):
            inputs = torch.from_numpy(inputs)
        
        # Move to device
        inputs = inputs.to(self.device)
        
        # Make prediction
        with torch.no_grad():
            outputs = self(inputs)
        
        # Convert to numpy
        return outputs.cpu().numpy()
    
    def predict_batch(self, inputs: List[Union[torch.Tensor, np.ndarray]]) -> List[np.ndarray]:
        """
        Make predictions on a batch of inputs.
        
        Args:
            inputs: List of input data
            
        Returns:
            List of predictions
        """
        predictions = []
        
        for inp in inputs:
            pred = self.predict(inp)
            predictions.append(pred)
        
        return predictions
    
    def preprocess(self, raw_input: Any) -> torch.Tensor:
        """Preprocess raw input - to be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement preprocess()")
    
    def postprocess(self, output: torch.Tensor) -> Any:
        """Postprocess model output - to be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement postprocess()")
    
    # Utility methods
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration for the model."""
        return {
            'name': 'BaseModel',
            'version': '1.0.0',
            'learning_rate': 0.001,
            'weight_decay': 1e-4,
            'batch_size': 32,
            'epochs': 100,
            'adaptation_rate': 0.1,
            'device': 'auto',
            'mixed_precision': False,
            'gradient_clip_val': 1.0,
            'force_cpu': False  # Set to True to force CPU usage
        }
    
    def count_parameters(self) -> int:
        """Count total number of parameters."""
        return sum(p.numel() for p in self.parameters())
    
    def count_trainable_parameters(self) -> int:
        """Count number of trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)
    
    def freeze(self):
        """Freeze all model parameters."""
        for param in self.parameters():
            param.requires_grad = False
    
    def unfreeze(self):
        """Unfreeze all model parameters."""
        for param in self.parameters():
            param.requires_grad = True
    
    def get_memory_usage(self) -> Dict[str, float]:
        """Get model memory usage."""
        param_size = sum(p.numel() * p.element_size() for p in self.parameters())
        buffer_size = sum(b.numel() * b.element_size() for b in self.buffers())
        
        return {
            'param_size_mb': param_size / 1e6,
            'buffer_size_mb': buffer_size / 1e6,
            'total_size_mb': (param_size + buffer_size) / 1e6
        }