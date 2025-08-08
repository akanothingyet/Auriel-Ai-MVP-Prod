"""
Model Configuration Classes
==========================

Configuration classes for different model types and training scenarios.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path
from enum import Enum


class ModelType(Enum):
    """Supported model types."""
    VISUAL_FEATURE_EXTRACTOR = "visual_feature_extractor"
    AUDIO_FEATURE_EXTRACTOR = "audio_feature_extractor"
    TEMPORAL_PATTERN_EXTRACTOR = "temporal_pattern_extractor"
    PATTERN_RECOGNIZER = "pattern_recognizer"
    ENGAGEMENT_PREDICTOR = "engagement_predictor"
    SUCCESS_ANALYZER = "success_analyzer"
    CUSTOM = "custom"


class OptimizerType(Enum):
    """Supported optimizer types."""
    ADAM = "adam"
    ADAMW = "adamw"
    SGD = "sgd"
    RMSPROP = "rmsprop"


class SchedulerType(Enum):
    """Supported scheduler types."""
    STEP_LR = "step_lr"
    EXPONENTIAL_LR = "exponential_lr"
    COSINE_ANNEALING = "cosine_annealing"
    REDUCE_ON_PLATEAU = "reduce_on_plateau"
    CYCLIC_LR = "cyclic_lr"


@dataclass
class ModelConfig:
    """Base configuration for ML models."""
    
    # Model identification
    name: str
    version: str = "0.1.0"
    model_type: ModelType = ModelType.CUSTOM
    description: str = ""
    
    # Model architecture
    input_shape: Tuple[int, ...] = (3, 224, 224)  # Default for images
    output_dim: int = 1000
    hidden_dims: List[int] = field(default_factory=lambda: [512, 256, 128])
    dropout_rate: float = 0.1
    activation: str = "relu"
    
    # Pre-trained model settings
    use_pretrained: bool = True
    pretrained_model: str = "resnet50"
    freeze_backbone: bool = False
    fine_tune_layers: int = 0
    
    # Feature extraction
    feature_dim: int = 512
    normalize_features: bool = True
    
    # Model-specific parameters
    custom_params: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary."""
        config_dict = {
            'name': self.name,
            'version': self.version,
            'model_type': self.model_type.value,
            'description': self.description,
            'input_shape': self.input_shape,
            'output_dim': self.output_dim,
            'hidden_dims': self.hidden_dims,
            'dropout_rate': self.dropout_rate,
            'activation': self.activation,
            'use_pretrained': self.use_pretrained,
            'pretrained_model': self.pretrained_model,
            'freeze_backbone': self.freeze_backbone,
            'fine_tune_layers': self.fine_tune_layers,
            'feature_dim': self.feature_dim,
            'normalize_features': self.normalize_features,
            'custom_params': self.custom_params
        }
        return config_dict
    
    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> 'ModelConfig':
        """Create config from dictionary."""
        # Handle model_type enum
        if 'model_type' in config_dict:
            config_dict['model_type'] = ModelType(config_dict['model_type'])
        
        # Extract known fields
        known_fields = {
            'name', 'version', 'model_type', 'description',
            'input_shape', 'output_dim', 'hidden_dims', 'dropout_rate',
            'activation', 'use_pretrained', 'pretrained_model',
            'freeze_backbone', 'fine_tune_layers', 'feature_dim',
            'normalize_features', 'custom_params'
        }
        
        # Separate known and unknown fields
        known_config = {k: v for k, v in config_dict.items() if k in known_fields}
        
        return cls(**known_config)


@dataclass
class TrainingConfig:
    """Configuration for model training."""
    
    # Basic training parameters
    epochs: int = 100
    batch_size: int = 32
    learning_rate: float = 1e-3
    weight_decay: float = 1e-4
    
    # Optimizer settings
    optimizer: OptimizerType = OptimizerType.ADAM
    optimizer_params: Dict[str, Any] = field(default_factory=dict)
    
    # Scheduler settings
    scheduler: Optional[SchedulerType] = SchedulerType.REDUCE_ON_PLATEAU
    scheduler_params: Dict[str, Any] = field(default_factory=lambda: {
        'factor': 0.5,
        'patience': 5,
        'min_lr': 1e-6
    })
    
    # Training strategy
    gradient_clip_val: Optional[float] = 1.0
    accumulation_steps: int = 1
    mixed_precision: bool = False
    
    # Validation and checkpointing
    validation_split: float = 0.2
    validation_interval: int = 1
    checkpoint_dir: Path = Path("checkpoints")
    save_best_only: bool = True
    save_interval: int = 1
    
    # Early stopping
    early_stopping: bool = True
    early_stopping_patience: int = 10
    early_stopping_min_delta: float = 1e-4
    
    # Logging
    log_interval: int = 10
    tensorboard: bool = True
    wandb: bool = False
    
    # Data augmentation
    augmentation: bool = True
    augmentation_params: Dict[str, Any] = field(default_factory=dict)
    
    # Multi-GPU training
    distributed: bool = False
    num_gpus: int = 1
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary."""
        config_dict = {
            'epochs': self.epochs,
            'batch_size': self.batch_size,
            'learning_rate': self.learning_rate,
            'weight_decay': self.weight_decay,
            'optimizer': self.optimizer.value,
            'optimizer_params': self.optimizer_params,
            'scheduler': self.scheduler.value if self.scheduler else None,
            'scheduler_params': self.scheduler_params,
            'gradient_clip_val': self.gradient_clip_val,
            'accumulation_steps': self.accumulation_steps,
            'mixed_precision': self.mixed_precision,
            'validation_split': self.validation_split,
            'validation_interval': self.validation_interval,
            'checkpoint_dir': str(self.checkpoint_dir),
            'save_best_only': self.save_best_only,
            'save_interval': self.save_interval,
            'early_stopping': self.early_stopping,
            'early_stopping_patience': self.early_stopping_patience,
            'early_stopping_min_delta': self.early_stopping_min_delta,
            'log_interval': self.log_interval,
            'tensorboard': self.tensorboard,
            'wandb': self.wandb,
            'augmentation': self.augmentation,
            'augmentation_params': self.augmentation_params,
            'distributed': self.distributed,
            'num_gpus': self.num_gpus
        }
        return config_dict


@dataclass
class InferenceConfig:
    """Configuration for model inference."""
    
    # Batch processing
    batch_size: int = 32
    num_workers: int = 4
    
    # Preprocessing
    preprocess: bool = True
    preprocessing_params: Dict[str, Any] = field(default_factory=dict)
    
    # Postprocessing
    postprocess: bool = True
    postprocessing_params: Dict[str, Any] = field(default_factory=dict)
    
    # Performance optimization
    use_fp16: bool = False
    use_tensorrt: bool = False
    optimize_for_latency: bool = False
    
    # Output settings
    return_features: bool = False
    return_confidence: bool = True
    top_k: int = 5
    threshold: float = 0.5
    
    # Caching
    enable_cache: bool = True
    cache_size: int = 1000
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary."""
        return {
            'batch_size': self.batch_size,
            'num_workers': self.num_workers,
            'preprocess': self.preprocess,
            'preprocessing_params': self.preprocessing_params,
            'postprocess': self.postprocess,
            'postprocessing_params': self.postprocessing_params,
            'use_fp16': self.use_fp16,
            'use_tensorrt': self.use_tensorrt,
            'optimize_for_latency': self.optimize_for_latency,
            'return_features': self.return_features,
            'return_confidence': self.return_confidence,
            'top_k': self.top_k,
            'threshold': self.threshold,
            'enable_cache': self.enable_cache,
            'cache_size': self.cache_size
        }


# Pre-defined configurations for common model types

def get_visual_feature_config() -> ModelConfig:
    """Get default config for visual feature extractor."""
    return ModelConfig(
        name="VisualFeatureExtractor",
        model_type=ModelType.VISUAL_FEATURE_EXTRACTOR,
        description="Extracts visual features from video frames",
        input_shape=(3, 224, 224),
        output_dim=512,
        pretrained_model="resnet50",
        freeze_backbone=True,
        feature_dim=512,
        custom_params={
            'pool_type': 'avg',
            'include_top': False
        }
    )


def get_audio_feature_config() -> ModelConfig:
    """Get default config for audio feature extractor."""
    return ModelConfig(
        name="AudioFeatureExtractor",
        model_type=ModelType.AUDIO_FEATURE_EXTRACTOR,
        description="Extracts audio features from audio streams",
        input_shape=(1, 16000),  # 1 second at 16kHz
        output_dim=256,
        hidden_dims=[512, 256],
        feature_dim=256,
        custom_params={
            'sample_rate': 16000,
            'n_mels': 128,
            'n_fft': 2048,
            'hop_length': 512
        }
    )


def get_pattern_recognizer_config() -> ModelConfig:
    """Get default config for pattern recognizer."""
    return ModelConfig(
        name="PatternRecognizer",
        model_type=ModelType.PATTERN_RECOGNIZER,
        description="Recognizes patterns in extracted features",
        input_shape=(768,),  # Combined feature vector
        output_dim=100,  # Number of pattern classes
        hidden_dims=[512, 256, 128],
        dropout_rate=0.2,
        feature_dim=128,
        custom_params={
            'pattern_embedding_dim': 64,
            'similarity_metric': 'cosine',
            'min_pattern_confidence': 0.7
        }
    )