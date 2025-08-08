"""
Model Interfaces
================

Abstract interfaces for ML models in the Auriel AI system.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Tuple, Optional, Union
import torch
import numpy as np
from pathlib import Path
from dataclasses import dataclass
# FeatureVector import handled at runtime to avoid circular import


@dataclass
class ModelOutput:
    """Standard output format for ML models."""
    predictions: Dict[str, Any]
    confidence: float
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        """Validate output after initialization."""
        if not isinstance(self.predictions, dict):
            raise ValueError("predictions must be a dictionary")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0")


class ModelInterface(ABC):
    """Abstract interface for all ML models."""
    
    @abstractmethod
    def forward(self, inputs: Union[torch.Tensor, Dict[str, torch.Tensor]]) -> torch.Tensor:
        """
        Forward pass of the model.
        
        Args:
            inputs: Input tensor or dictionary of tensors
            
        Returns:
            Output tensor
        """
        pass
    
    @abstractmethod
    def save(self, path: Path) -> None:
        """
        Save model to disk.
        
        Args:
            path: Path to save the model
        """
        pass
    
    @abstractmethod
    def load(self, path: Path) -> None:
        """
        Load model from disk.
        
        Args:
            path: Path to load the model from
        """
        pass
    
    @abstractmethod
    def get_config(self) -> Dict[str, Any]:
        """
        Get model configuration.
        
        Returns:
            Dictionary containing model configuration
        """
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Model name."""
        pass
    
    @property
    @abstractmethod
    def version(self) -> str:
        """Model version."""
        pass


class TrainingInterface(ABC):
    """Interface for model training."""
    
    @abstractmethod
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """
        Perform a single training step.
        
        Args:
            batch: Dictionary containing batch data
            
        Returns:
            Dictionary of metrics (loss, accuracy, etc.)
        """
        pass
    
    @abstractmethod
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """
        Perform a single validation step.
        
        Args:
            batch: Dictionary containing batch data
            
        Returns:
            Dictionary of metrics
        """
        pass
    
    @abstractmethod
    def configure_optimizers(self) -> Tuple[List[torch.optim.Optimizer], 
                                          List[torch.optim.lr_scheduler._LRScheduler]]:
        """
        Configure optimizers and schedulers.
        
        Returns:
            Tuple of (optimizers, schedulers)
        """
        pass
    
    @abstractmethod
    def on_epoch_start(self, epoch: int) -> None:
        """Called at the start of each epoch."""
        pass
    
    @abstractmethod
    def on_epoch_end(self, epoch: int, metrics: Dict[str, float]) -> None:
        """Called at the end of each epoch."""
        pass


class InferenceInterface(ABC):
    """Interface for model inference."""
    
    @abstractmethod
    def predict(self, inputs: Union[torch.Tensor, np.ndarray]) -> np.ndarray:
        """
        Make predictions on inputs.
        
        Args:
            inputs: Input data
            
        Returns:
            Predictions as numpy array
        """
        pass
    
    @abstractmethod
    def predict_batch(self, inputs: List[Union[torch.Tensor, np.ndarray]]) -> List[np.ndarray]:
        """
        Make predictions on a batch of inputs.
        
        Args:
            inputs: List of input data
            
        Returns:
            List of predictions
        """
        pass
    
    @abstractmethod
    def preprocess(self, raw_input: Any) -> torch.Tensor:
        """
        Preprocess raw input for the model.
        
        Args:
            raw_input: Raw input data
            
        Returns:
            Preprocessed tensor
        """
        pass
    
    @abstractmethod
    def postprocess(self, output: torch.Tensor) -> Any:
        """
        Postprocess model output.
        
        Args:
            output: Model output tensor
            
        Returns:
            Postprocessed output
        """
        pass


class FeatureExtractorInterface(ABC):
    """Interface for feature extraction models."""
    
    @abstractmethod
    def extract_features(self, inputs: torch.Tensor) -> torch.Tensor:
        """
        Extract features from inputs.
        
        Args:
            inputs: Input tensor
            
        Returns:
            Feature tensor
        """
        pass
    
    @property
    @abstractmethod
    def feature_dim(self) -> int:
        """Dimension of extracted features."""
        pass
    
    @property
    @abstractmethod
    def input_shape(self) -> Tuple[int, ...]:
        """Expected input shape."""
        pass


class PatternRecognizerInterface(ABC):
    """Interface for pattern recognition models."""
    
    @abstractmethod
    def identify_patterns(self, features: torch.Tensor) -> Dict[str, Any]:
        """
        Identify patterns in features.
        
        Args:
            features: Feature tensor
            
        Returns:
            Dictionary of identified patterns
        """
        pass
    
    @abstractmethod
    def match_pattern(self, features: torch.Tensor, 
                     pattern_db: Any) -> List[Tuple[str, float]]:
        """
        Match features against pattern database.
        
        Args:
            features: Feature tensor
            pattern_db: Pattern database
            
        Returns:
            List of (pattern_id, similarity_score) tuples
        """
        pass


class ContinuousLearnerInterface(ABC):
    """Interface for continuous learning models."""
    
    @abstractmethod
    def update_with_feedback(self, data: Dict[str, Any], 
                           feedback: Dict[str, float]) -> None:
        """
        Update model with new feedback.
        
        Args:
            data: Input data
            feedback: Performance feedback
        """
        pass
    
    @abstractmethod
    def should_retrain(self) -> bool:
        """
        Check if model should be retrained.
        
        Returns:
            True if retraining is needed
        """
        pass
    
    @abstractmethod
    def retrain(self, new_data: Optional[Any] = None) -> Dict[str, float]:
        """
        Retrain the model.
        
        Args:
            new_data: Optional new training data
            
        Returns:
            Dictionary of training metrics
        """
        pass