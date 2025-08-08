"""
Configuration Manager
====================

Manages loading, saving, and validation of model configurations.
"""

import os
import json
import yaml
from pathlib import Path
from typing import Dict, Any, Optional, Union, Type, List
from datetime import datetime

from .model_config import ModelConfig, TrainingConfig, InferenceConfig
import logging

logger = logging.getLogger(__name__)


class ConfigManager:
    """Manages ML model configurations."""
    
    def __init__(self, config_dir: Optional[Path] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_dir: Directory to store configurations
        """
        self.config_dir = config_dir or Path("configs/ml")
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # Configuration cache
        self._config_cache = {}
    
    def save_config(self, config: Union[ModelConfig, TrainingConfig, InferenceConfig],
                   name: str, format: str = "yaml") -> Path:
        """
        Save configuration to file.
        
        Args:
            config: Configuration object
            name: Configuration name
            format: File format ('yaml' or 'json')
            
        Returns:
            Path to saved configuration
        """
        # Determine config type
        if isinstance(config, ModelConfig):
            subdir = "models"
        elif isinstance(config, TrainingConfig):
            subdir = "training"
        elif isinstance(config, InferenceConfig):
            subdir = "inference"
        else:
            raise ValueError(f"Unknown config type: {type(config)}")
        
        # Create subdirectory
        save_dir = self.config_dir / subdir
        save_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{name}_{timestamp}.{format}"
        save_path = save_dir / filename
        
        # Convert to dictionary
        config_dict = config.to_dict()
        
        # Add metadata
        config_dict['_metadata'] = {
            'config_type': type(config).__name__,
            'saved_at': datetime.now().isoformat(),
            'version': getattr(config, 'version', '0.1.0')
        }
        
        # Save based on format
        if format == "yaml":
            with open(save_path, 'w') as f:
                yaml.dump(config_dict, f, default_flow_style=False)
        elif format == "json":
            with open(save_path, 'w') as f:
                json.dump(config_dict, f, indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        logger.info(f"Configuration saved to {save_path}")
        
        # Update cache
        self._config_cache[name] = config
        
        # Create symlink to latest
        latest_path = save_dir / f"{name}_latest.{format}"
        if latest_path.exists():
            latest_path.unlink()
        latest_path.symlink_to(save_path.name)
        
        return save_path
    
    def load_config(self, name: str, 
                   config_type: Type[Union[ModelConfig, TrainingConfig, InferenceConfig]],
                   version: str = "latest") -> Union[ModelConfig, TrainingConfig, InferenceConfig]:
        """
        Load configuration from file.
        
        Args:
            name: Configuration name
            config_type: Expected configuration type
            version: Version to load ('latest' or specific timestamp)
            
        Returns:
            Configuration object
        """
        # Check cache first
        if name in self._config_cache and version == "latest":
            cached_config = self._config_cache[name]
            if isinstance(cached_config, config_type):
                return cached_config
        
        # Determine subdirectory
        if config_type == ModelConfig:
            subdir = "models"
        elif config_type == TrainingConfig:
            subdir = "training"
        elif config_type == InferenceConfig:
            subdir = "inference"
        else:
            raise ValueError(f"Unknown config type: {config_type}")
        
        # Find config file
        config_dir = self.config_dir / subdir
        
        if version == "latest":
            # Try symlink first
            for ext in ['yaml', 'json']:
                latest_path = config_dir / f"{name}_latest.{ext}"
                if latest_path.exists():
                    config_path = latest_path
                    break
            else:
                # Find most recent file
                pattern = f"{name}_*.yaml"
                files = list(config_dir.glob(pattern))
                if not files:
                    pattern = f"{name}_*.json"
                    files = list(config_dir.glob(pattern))
                
                if not files:
                    raise FileNotFoundError(f"No configuration found for {name}")
                
                config_path = max(files, key=lambda p: p.stat().st_mtime)
        else:
            # Specific version
            config_path = config_dir / f"{name}_{version}"
            if not config_path.exists():
                # Try with extensions
                for ext in ['.yaml', '.json']:
                    if (config_path.parent / f"{config_path.name}{ext}").exists():
                        config_path = config_path.parent / f"{config_path.name}{ext}"
                        break
                else:
                    raise FileNotFoundError(f"Configuration not found: {config_path}")
        
        # Load configuration
        if config_path.suffix == '.yaml':
            with open(config_path, 'r') as f:
                config_dict = yaml.safe_load(f)
        elif config_path.suffix == '.json':
            with open(config_path, 'r') as f:
                config_dict = json.load(f)
        else:
            raise ValueError(f"Unsupported file format: {config_path.suffix}")
        
        # Remove metadata
        config_dict.pop('_metadata', None)
        
        # Create configuration object
        if config_type == ModelConfig:
            config = ModelConfig.from_dict(config_dict)
        elif config_type == TrainingConfig:
            # Handle enums
            if 'optimizer' in config_dict:
                from .model_config import OptimizerType
                config_dict['optimizer'] = OptimizerType(config_dict['optimizer'])
            if 'scheduler' in config_dict and config_dict['scheduler']:
                from .model_config import SchedulerType
                config_dict['scheduler'] = SchedulerType(config_dict['scheduler'])
            
            # Handle Path
            if 'checkpoint_dir' in config_dict:
                config_dict['checkpoint_dir'] = Path(config_dict['checkpoint_dir'])
            
            config = TrainingConfig(**config_dict)
        elif config_type == InferenceConfig:
            config = InferenceConfig(**config_dict)
        
        # Update cache
        self._config_cache[name] = config
        
        logger.info(f"Configuration loaded from {config_path}")
        return config
    
    def list_configs(self, config_type: Optional[Type] = None) -> Dict[str, List[str]]:
        """
        List available configurations.
        
        Args:
            config_type: Optional specific config type to list
            
        Returns:
            Dictionary mapping config names to available versions
        """
        configs = {}
        
        # Determine which subdirectories to search
        if config_type == ModelConfig:
            subdirs = ["models"]
        elif config_type == TrainingConfig:
            subdirs = ["training"]
        elif config_type == InferenceConfig:
            subdirs = ["inference"]
        else:
            subdirs = ["models", "training", "inference"]
        
        for subdir in subdirs:
            config_dir = self.config_dir / subdir
            if not config_dir.exists():
                continue
            
            # Find all config files
            for path in config_dir.glob("*_*.yaml"):
                if "_latest" in path.name:
                    continue
                
                # Extract name and version
                parts = path.stem.split('_')
                if len(parts) >= 2:
                    name = '_'.join(parts[:-2])  # Handle names with underscores
                    version = '_'.join(parts[-2:])  # Date and time
                    
                    if name not in configs:
                        configs[name] = []
                    configs[name].append(version)
            
            # Also check JSON files
            for path in config_dir.glob("*_*.json"):
                if "_latest" in path.name:
                    continue
                
                parts = path.stem.split('_')
                if len(parts) >= 2:
                    name = '_'.join(parts[:-2])
                    version = '_'.join(parts[-2:])
                    
                    if name not in configs:
                        configs[name] = []
                    if version not in configs[name]:
                        configs[name].append(version)
        
        # Sort versions
        for name in configs:
            configs[name].sort(reverse=True)
        
        return configs
    
    def delete_config(self, name: str, version: str = "all") -> int:
        """
        Delete configuration(s).
        
        Args:
            name: Configuration name
            version: Version to delete ('all' or specific version)
            
        Returns:
            Number of configurations deleted
        """
        deleted = 0
        
        for subdir in ["models", "training", "inference"]:
            config_dir = self.config_dir / subdir
            if not config_dir.exists():
                continue
            
            if version == "all":
                # Delete all versions
                for path in config_dir.glob(f"{name}_*"):
                    path.unlink()
                    deleted += 1
            else:
                # Delete specific version
                for ext in ['.yaml', '.json']:
                    path = config_dir / f"{name}_{version}{ext}"
                    if path.exists():
                        path.unlink()
                        deleted += 1
        
        # Clear from cache
        if name in self._config_cache:
            del self._config_cache[name]
        
        logger.info(f"Deleted {deleted} configuration(s) for {name}")
        return deleted
    
    def validate_config(self, config: Union[ModelConfig, TrainingConfig, InferenceConfig]) -> bool:
        """
        Validate configuration.
        
        Args:
            config: Configuration to validate
            
        Returns:
            True if valid, raises exception otherwise
        """
        if isinstance(config, ModelConfig):
            # Validate model config
            if not config.name:
                raise ValueError("Model name is required")
            if config.input_shape is None or len(config.input_shape) == 0:
                raise ValueError("Input shape must be specified")
            if config.output_dim <= 0:
                raise ValueError("Output dimension must be positive")
            if not 0 <= config.dropout_rate <= 1:
                raise ValueError("Dropout rate must be between 0 and 1")
                
        elif isinstance(config, TrainingConfig):
            # Validate training config
            if config.epochs <= 0:
                raise ValueError("Epochs must be positive")
            if config.batch_size <= 0:
                raise ValueError("Batch size must be positive")
            if config.learning_rate <= 0:
                raise ValueError("Learning rate must be positive")
            if not 0 <= config.validation_split < 1:
                raise ValueError("Validation split must be between 0 and 1")
                
        elif isinstance(config, InferenceConfig):
            # Validate inference config
            if config.batch_size <= 0:
                raise ValueError("Batch size must be positive")
            if config.top_k <= 0:
                raise ValueError("Top-k must be positive")
            if not 0 <= config.threshold <= 1:
                raise ValueError("Threshold must be between 0 and 1")
        
        return True
    
    def merge_configs(self, base_config: Dict[str, Any], 
                     override_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge two configurations, with override taking precedence.
        
        Args:
            base_config: Base configuration
            override_config: Override configuration
            
        Returns:
            Merged configuration
        """
        merged = base_config.copy()
        
        for key, value in override_config.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                # Recursively merge dictionaries
                merged[key] = self.merge_configs(merged[key], value)
            else:
                merged[key] = value
        
        return merged