"""
Training and Inference Pipelines
================================

Pipelines for model training and inference operations.
"""

import os
import time
from pathlib import Path
from typing import Dict, Any, Optional, List, Callable, Union, Tuple
from dataclasses import dataclass
from datetime import datetime

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from tqdm import tqdm
import numpy as np

from .base_model import BaseModel
from .gpu_manager import GPUManager
try:
    from backend.python.core.logging import get_logger
    logger = get_logger(__name__)
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


@dataclass
class TrainingConfig:
    """Configuration for training pipeline."""
    epochs: int = 10
    batch_size: int = 32
    validation_split: float = 0.2
    early_stopping_patience: int = 5
    checkpoint_dir: Path = Path("checkpoints")
    save_best_only: bool = True
    gradient_clip_val: Optional[float] = 1.0
    mixed_precision: bool = False
    accumulation_steps: int = 1
    log_interval: int = 10
    validation_interval: int = 1


class TrainingPipeline:
    """Manages the training process for models."""
    
    def __init__(self, model: BaseModel, config: TrainingConfig, 
                 gpu_manager: Optional[GPUManager] = None):
        """
        Initialize training pipeline.
        
        Args:
            model: Model to train
            config: Training configuration
            gpu_manager: Optional GPU manager
        """
        self.model = model
        self.config = config
        self.gpu_manager = gpu_manager or model.gpu_manager
        
        # Setup optimizers and schedulers
        optimizers, schedulers = model.configure_optimizers()
        self.optimizers = optimizers
        self.schedulers = schedulers
        
        # Training state
        self.current_epoch = 0
        self.global_step = 0
        self.best_metric = float('inf')
        self.patience_counter = 0
        
        # Setup mixed precision if enabled
        self.scaler = None
        if config.mixed_precision and self.gpu_manager.supports_mixed_precision:
            self.scaler = torch.cuda.amp.GradScaler()
            logger.info("Mixed precision training enabled")
        
        # Create checkpoint directory
        self.config.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    
    def train(self, train_loader: DataLoader, 
              val_loader: Optional[DataLoader] = None) -> Dict[str, List[float]]:
        """
        Train the model.
        
        Args:
            train_loader: Training data loader
            val_loader: Optional validation data loader
            
        Returns:
            Dictionary of training metrics
        """
        logger.info(f"Starting training for {self.config.epochs} epochs")
        
        training_history = {
            'train_loss': [],
            'val_loss': [],
            'learning_rate': []
        }
        
        for epoch in range(self.config.epochs):
            self.current_epoch = epoch
            self.model.on_epoch_start(epoch)
            
            # Training phase
            train_metrics = self._train_epoch(train_loader)
            training_history['train_loss'].append(train_metrics['loss'])
            
            # Validation phase
            if val_loader and epoch % self.config.validation_interval == 0:
                val_metrics = self._validate_epoch(val_loader)
                training_history['val_loss'].append(val_metrics['loss'])
                
                # Learning rate scheduling
                for scheduler in self.schedulers:
                    if isinstance(scheduler, torch.optim.lr_scheduler.ReduceLROnPlateau):
                        scheduler.step(val_metrics['loss'])
                    else:
                        scheduler.step()
                
                # Early stopping check
                if self._check_early_stopping(val_metrics['loss']):
                    logger.info(f"Early stopping triggered at epoch {epoch}")
                    break
                
                # Save checkpoint
                if self._should_save_checkpoint(val_metrics['loss']):
                    self._save_checkpoint(epoch, val_metrics)
            
            # Log learning rate
            current_lr = self.optimizers[0].param_groups[0]['lr']
            training_history['learning_rate'].append(current_lr)
            
            # Call epoch end hook
            metrics = {'train_loss': train_metrics['loss']}
            if val_loader:
                metrics['val_loss'] = val_metrics['loss']
            self.model.on_epoch_end(epoch, metrics)
        
        logger.info("Training completed")
        return training_history
    
    def _train_epoch(self, train_loader: DataLoader) -> Dict[str, float]:
        """Train for one epoch."""
        self.model.train()
        
        epoch_loss = 0.0
        num_batches = 0
        
        pbar = tqdm(train_loader, desc=f"Epoch {self.current_epoch}")
        
        for batch_idx, batch in enumerate(pbar):
            # Move batch to device
            batch = self._move_batch_to_device(batch)
            
            # Forward pass with mixed precision
            if self.scaler:
                with torch.cuda.amp.autocast():
                    metrics = self.model.train_step(batch)
            else:
                metrics = self.model.train_step(batch)
            
            loss = metrics['loss']
            
            # Backward pass
            if self.scaler:
                self.scaler.scale(loss).backward()
            else:
                loss.backward()
            
            # Gradient accumulation
            if (batch_idx + 1) % self.config.accumulation_steps == 0:
                # Gradient clipping
                if self.config.gradient_clip_val:
                    if self.scaler:
                        self.scaler.unscale_(self.optimizers[0])
                    torch.nn.utils.clip_grad_norm_(
                        self.model.parameters(), 
                        self.config.gradient_clip_val
                    )
                
                # Optimizer step
                if self.scaler:
                    self.scaler.step(self.optimizers[0])
                    self.scaler.update()
                else:
                    self.optimizers[0].step()
                
                self.optimizers[0].zero_grad()
            
            # Update metrics
            epoch_loss += loss.item()
            num_batches += 1
            self.global_step += 1
            
            # Update progress bar
            pbar.set_postfix({'loss': epoch_loss / num_batches})
            
            # Log metrics
            if self.global_step % self.config.log_interval == 0:
                logger.debug(f"Step {self.global_step}: loss={loss.item():.4f}")
        
        return {'loss': epoch_loss / num_batches}
    
    def _validate_epoch(self, val_loader: DataLoader) -> Dict[str, float]:
        """Validate for one epoch."""
        self.model.eval()
        
        epoch_loss = 0.0
        num_batches = 0
        
        with torch.no_grad():
            for batch in tqdm(val_loader, desc="Validation"):
                batch = self._move_batch_to_device(batch)
                
                metrics = self.model.validation_step(batch)
                
                epoch_loss += metrics['loss']
                num_batches += 1
        
        avg_loss = epoch_loss / num_batches
        logger.info(f"Validation loss: {avg_loss:.4f}")
        
        return {'loss': avg_loss}
    
    def _move_batch_to_device(self, batch: Union[torch.Tensor, Dict[str, torch.Tensor]]) -> Union[torch.Tensor, Dict[str, torch.Tensor]]:
        """Move batch to the appropriate device."""
        if isinstance(batch, torch.Tensor):
            return batch.to(self.model.device)
        elif isinstance(batch, dict):
            return {k: v.to(self.model.device) if isinstance(v, torch.Tensor) else v 
                   for k, v in batch.items()}
        else:
            return batch
    
    def _check_early_stopping(self, val_loss: float) -> bool:
        """Check if early stopping should be triggered."""
        if val_loss < self.best_metric:
            self.best_metric = val_loss
            self.patience_counter = 0
        else:
            self.patience_counter += 1
        
        return self.patience_counter >= self.config.early_stopping_patience
    
    def _should_save_checkpoint(self, val_loss: float) -> bool:
        """Check if checkpoint should be saved."""
        if self.config.save_best_only:
            return val_loss < self.best_metric
        return True
    
    def _save_checkpoint(self, epoch: int, metrics: Dict[str, float]):
        """Save model checkpoint."""
        checkpoint_path = self.config.checkpoint_dir / f"checkpoint_epoch_{epoch}.pt"
        self.model.save(checkpoint_path)
        
        # Save best model separately
        if metrics['loss'] < self.best_metric:
            best_path = self.config.checkpoint_dir / "best_model.pt"
            self.model.save(best_path)
            logger.info(f"Saved best model with val_loss={metrics['loss']:.4f}")


class InferencePipeline:
    """Manages the inference process for models."""
    
    def __init__(self, model: BaseModel, gpu_manager: Optional[GPUManager] = None):
        """
        Initialize inference pipeline.
        
        Args:
            model: Model for inference
            gpu_manager: Optional GPU manager
        """
        self.model = model
        self.gpu_manager = gpu_manager or model.gpu_manager
        
        # Set model to eval mode
        self.model.eval()
    
    def predict(self, data_loader: DataLoader, 
                return_features: bool = False) -> Dict[str, np.ndarray]:
        """
        Run inference on a dataset.
        
        Args:
            data_loader: Data loader for inference
            return_features: Whether to return intermediate features
            
        Returns:
            Dictionary of predictions and optionally features
        """
        predictions = []
        features = [] if return_features else None
        
        with torch.no_grad():
            for batch in tqdm(data_loader, desc="Inference"):
                # Move to device
                if isinstance(batch, torch.Tensor):
                    batch = batch.to(self.model.device)
                elif isinstance(batch, dict):
                    batch = {k: v.to(self.model.device) if isinstance(v, torch.Tensor) else v 
                           for k, v in batch.items()}
                
                # Forward pass
                outputs = self.model(batch)
                
                # Collect predictions
                if isinstance(outputs, torch.Tensor):
                    predictions.append(outputs.cpu().numpy())
                elif isinstance(outputs, dict):
                    predictions.append(outputs['predictions'].cpu().numpy())
                    if return_features and 'features' in outputs:
                        features.append(outputs['features'].cpu().numpy())
        
        # Concatenate results
        results = {
            'predictions': np.concatenate(predictions, axis=0)
        }
        
        if return_features and features:
            results['features'] = np.concatenate(features, axis=0)
        
        return results
    
    def predict_single(self, input_data: Any, 
                      preprocess: bool = True,
                      postprocess: bool = True) -> Any:
        """
        Run inference on a single input.
        
        Args:
            input_data: Input data
            preprocess: Whether to preprocess input
            postprocess: Whether to postprocess output
            
        Returns:
            Model prediction
        """
        # Preprocess if needed
        if preprocess:
            input_tensor = self.model.preprocess(input_data)
        else:
            input_tensor = input_data
        
        # Ensure correct shape (add batch dimension if needed)
        if input_tensor.dim() == 3:  # Assuming [C, H, W] for images
            input_tensor = input_tensor.unsqueeze(0)
        
        # Run inference
        prediction = self.model.predict(input_tensor)
        
        # Postprocess if needed
        if postprocess:
            prediction = self.model.postprocess(torch.from_numpy(prediction))
        
        return prediction
    
    def benchmark(self, input_shape: Tuple[int, ...], 
                  num_iterations: int = 100,
                  warmup_iterations: int = 10) -> Dict[str, float]:
        """
        Benchmark model inference speed.
        
        Args:
            input_shape: Shape of input tensor
            num_iterations: Number of iterations to benchmark
            warmup_iterations: Number of warmup iterations
            
        Returns:
            Dictionary of benchmark metrics
        """
        # Create dummy input
        dummy_input = torch.randn(1, *input_shape).to(self.model.device)
        
        # Warmup
        for _ in range(warmup_iterations):
            _ = self.model(dummy_input)
        
        # Synchronize GPU
        if self.model.device.type == 'cuda':
            torch.cuda.synchronize()
        
        # Benchmark
        start_time = time.time()
        
        for _ in range(num_iterations):
            _ = self.model(dummy_input)
        
        # Synchronize GPU
        if self.model.device.type == 'cuda':
            torch.cuda.synchronize()
        
        end_time = time.time()
        
        # Calculate metrics
        total_time = end_time - start_time
        avg_time = total_time / num_iterations
        throughput = num_iterations / total_time
        
        return {
            'total_time': total_time,
            'avg_time_per_batch': avg_time,
            'throughput': throughput,
            'input_shape': input_shape,
            'num_iterations': num_iterations
        }