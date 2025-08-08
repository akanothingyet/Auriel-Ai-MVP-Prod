"""
Configuration Management System

Manages all startup and runtime configurations including:
- Learning parameters
- Model selection options
- Performance thresholds
- Feedback weightings
- Platform preferences
"""

import os
import json
import logging
from typing import Dict, Optional, Any, List, Union
from pathlib import Path
from dataclasses import dataclass, asdict, field
from datetime import datetime
import yaml
from copy import deepcopy

from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.secure_file_handler import SecureFileHandler
from backend.python.core.security.rate_limiter import RateLimiter
from ...filesystem.paths import SafePath

logger = logging.getLogger(__name__)


@dataclass
class LearningConfig:
    """Learning system configuration"""
    # Model parameters
    batch_size: int = 32
    learning_rate: float = 0.001
    weight_decay: float = 0.0001
    epochs: int = 10
    early_stopping_patience: int = 3
    gradient_clip_norm: float = 1.0
    
    # Training settings
    validation_split: float = 0.2
    test_split: float = 0.1
    shuffle_data: bool = True
    random_seed: int = 42
    num_workers: int = 4
    
    # Optimization
    optimizer: str = "adam"
    scheduler: str = "cosine"
    warmup_epochs: int = 1
    
    # Device settings
    use_gpu: bool = True
    gpu_memory_fraction: float = 0.8
    mixed_precision: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ModelSelectionConfig:
    """Model selection and management configuration"""
    # Available models
    enabled_models: List[str] = field(default_factory=lambda: [
        "clip_detector",
        "pattern_recognizer",
        "emotion_analyzer",
        "quality_predictor"
    ])
    
    # Model versions
    model_versions: Dict[str, str] = field(default_factory=lambda: {
        "clip_detector": "2.0",
        "pattern_recognizer": "1.5",
        "emotion_analyzer": "1.2",
        "quality_predictor": "1.0"
    })
    
    # Model paths
    model_directory: str = "models/"
    checkpoint_directory: str = "checkpoints/"
    
    # Loading settings
    lazy_loading: bool = True
    preload_models: List[str] = field(default_factory=lambda: ["clip_detector"])
    cache_size_gb: float = 4.0
    
    # Update settings
    auto_update: bool = True
    update_check_interval_hours: int = 24
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PerformanceThresholds:
    """Performance monitoring thresholds"""
    # Quality thresholds
    min_clip_quality_score: float = 0.7
    min_pattern_confidence: float = 0.8
    min_emotion_detection_confidence: float = 0.75
    
    # Processing thresholds
    max_processing_time_per_minute: float = 30.0  # seconds
    max_memory_usage_gb: float = 8.0
    max_gpu_memory_usage_percent: float = 90.0
    
    # Learning thresholds
    min_training_accuracy: float = 0.85
    max_training_loss: float = 0.5
    min_pattern_success_rate: float = 0.7
    
    # System thresholds
    max_queue_size: int = 1000
    max_concurrent_processes: int = 4
    health_check_interval_seconds: int = 60
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FeedbackWeightings:
    """Weightings for different feedback sources"""
    # Performance metrics weights
    view_count_weight: float = 0.3
    engagement_rate_weight: float = 0.4
    completion_rate_weight: float = 0.2
    share_rate_weight: float = 0.1
    
    # Platform weights
    platform_weights: Dict[str, float] = field(default_factory=lambda: {
        "tiktok": 1.2,
        "youtube": 1.0,
        "instagram": 1.1,
        "twitter": 0.9
    })
    
    # Time decay
    time_decay_factor: float = 0.95  # Per week
    min_feedback_age_days: int = 1
    max_feedback_age_days: int = 90
    
    # Confidence thresholds
    min_feedback_samples: int = 10
    outlier_threshold_std: float = 3.0
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PlatformPreferences:
    """Platform-specific preferences and settings"""
    # Default platform
    default_platform: str = "tiktok"
    
    # Platform settings
    platform_configs: Dict[str, Dict[str, Any]] = field(default_factory=lambda: {
        "tiktok": {
            "max_duration": 60,
            "preferred_aspect_ratio": "9:16",
            "preferred_fps": 30,
            "max_file_size_mb": 287,
            "trending_hashtag_count": 5
        },
        "youtube": {
            "max_duration": 3600,
            "preferred_aspect_ratio": "16:9",
            "preferred_fps": 60,
            "max_file_size_mb": 128000,
            "optimal_duration_range": [8, 12]
        },
        "instagram": {
            "max_duration": 90,
            "preferred_aspect_ratio": "9:16",
            "preferred_fps": 30,
            "max_file_size_mb": 100,
            "reel_duration": 60
        },
        "twitter": {
            "max_duration": 140,
            "preferred_aspect_ratio": "16:9",
            "preferred_fps": 30,
            "max_file_size_mb": 512,
            "auto_caption": True
        }
    })
    
    # Export settings
    auto_optimize_for_platform: bool = True
    maintain_quality_threshold: float = 0.9
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class StartupConfig:
    """Main startup configuration"""
    # Component configs
    learning: LearningConfig = field(default_factory=LearningConfig)
    model_selection: ModelSelectionConfig = field(default_factory=ModelSelectionConfig)
    performance: PerformanceThresholds = field(default_factory=PerformanceThresholds)
    feedback: FeedbackWeightings = field(default_factory=FeedbackWeightings)
    platforms: PlatformPreferences = field(default_factory=PlatformPreferences)
    
    # System settings
    debug_mode: bool = False
    log_level: str = "INFO"
    config_version: str = "1.0"
    
    # Startup behavior
    auto_restore_state: bool = True
    warm_pattern_cache: bool = True
    preload_models: bool = True
    start_health_monitoring: bool = True
    enable_autosave: bool = True
    autosave_interval_minutes: int = 5
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'learning': self.learning.to_dict(),
            'model_selection': self.model_selection.to_dict(),
            'performance': self.performance.to_dict(),
            'feedback': self.feedback.to_dict(),
            'platforms': self.platforms.to_dict(),
            'debug_mode': self.debug_mode,
            'log_level': self.log_level,
            'config_version': self.config_version,
            'auto_restore_state': self.auto_restore_state,
            'warm_pattern_cache': self.warm_pattern_cache,
            'preload_models': self.preload_models,
            'start_health_monitoring': self.start_health_monitoring,
            'enable_autosave': self.enable_autosave,
            'autosave_interval_minutes': self.autosave_interval_minutes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'StartupConfig':
        """Create from dictionary"""
        config = cls()
        
        if 'learning' in data:
            config.learning = LearningConfig(**data['learning'])
        if 'model_selection' in data:
            config.model_selection = ModelSelectionConfig(**data['model_selection'])
        if 'performance' in data:
            config.performance = PerformanceThresholds(**data['performance'])
        if 'feedback' in data:
            config.feedback = FeedbackWeightings(**data['feedback'])
        if 'platforms' in data:
            config.platforms = PlatformPreferences(**data['platforms'])
        
        # Set other fields
        for key in ['debug_mode', 'log_level', 'config_version', 'auto_restore_state',
                    'warm_pattern_cache', 'preload_models', 'start_health_monitoring',
                    'enable_autosave', 'autosave_interval_minutes']:
            if key in data:
                setattr(config, key, data[key])
        
        return config


class ConfigurationManager:
    """Manages application configuration with validation and persistence"""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.config_file = self.config_dir / "startup_config.json"
        self.config_backup = self.config_dir / "startup_config.backup.json"
        self.config_history_dir = self.config_dir / "history"
        self.config_history_dir.mkdir(exist_ok=True)
        
        self.current_config: Optional[StartupConfig] = None
        self.config_overrides: Dict[str, Any] = {}
    
    def load_config(self, config_path: Optional[str] = None) -> StartupConfig:
        """Load configuration from file with security validation"""
        if config_path:
            # Validate user-provided path
            if not InputValidator.validate_path(config_path):
                raise ValueError(f"Invalid configuration path: {config_path}")
            
            # Use SafePath to prevent directory traversal
            safe_path = SafePath(config_path)
            if not safe_path.is_safe():
                raise ValueError(f"Unsafe configuration path: {config_path}")
            
            config_file = Path(config_path)
        else:
            config_file = self.config_file
        
        if config_file.exists():
            try:
                # Validate file size before loading
                file_size = os.path.getsize(config_file)
                max_size = 10 * 1024 * 1024  # 10MB max for config
                if file_size > max_size:
                    raise ValueError(f"Configuration file too large: {file_size} bytes")
                
                # Load and validate JSON
                with open(config_file, 'r') as f:
                    data = json.load(f)
                
                # Validate top-level structure
                if not isinstance(data, dict):
                    raise ValueError("Configuration must be a JSON object")
                
                # Limit nesting depth to prevent DoS
                if self._get_dict_depth(data) > 10:
                    raise ValueError("Configuration nesting too deep")
                
                self.current_config = StartupConfig.from_dict(data)
                logger.info(f"Loaded configuration from {config_file}")
                
            except (json.JSONDecodeError, ValueError) as e:
                logger.error(f"Failed to load config: {e}")
                logger.info("Using default configuration")
                self.current_config = StartupConfig()
        else:
            logger.info("No config file found, using defaults")
            self.current_config = StartupConfig()
            self.save_config()
        
        # Apply overrides
        self._apply_overrides()
        
        return self.current_config
    
    def _get_dict_depth(self, d: dict, level: int = 0) -> int:
        """Get maximum depth of nested dictionary"""
        if not isinstance(d, dict) or not d:
            return level
        return max(self._get_dict_depth(v, level + 1) 
                  for v in d.values() if isinstance(v, dict))
    
    def save_config(self, config: Optional[StartupConfig] = None) -> str:
        """Save configuration to file"""
        if config is None:
            config = self.current_config
        
        if config is None:
            raise ValueError("No configuration to save")
        
        # Backup existing config
        if self.config_file.exists():
            import shutil
            shutil.copy2(self.config_file, self.config_backup)
        
        # Save new config
        with open(self.config_file, 'w') as f:
            json.dump(config.to_dict(), f, indent=2)
        
        # Save to history
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        history_file = self.config_history_dir / f"config_{timestamp}.json"
        with open(history_file, 'w') as f:
            json.dump(config.to_dict(), f, indent=2)
        
        logger.info(f"Saved configuration to {self.config_file}")
        return str(self.config_file)
    
    def update_config(self, updates: Dict[str, Any]) -> StartupConfig:
        """Update configuration with validation"""
        if not self.current_config:
            self.load_config()
        
        # Validate updates dictionary
        if not isinstance(updates, dict):
            raise ValueError("Updates must be a dictionary")
        
        # Deep copy current config
        new_config = deepcopy(self.current_config)
        
        # Apply updates with validation
        for key, value in updates.items():
            # Validate key format
            if not InputValidator.validate_string(key, max_length=100):
                raise ValueError(f"Invalid configuration key: {key}")
            
            if '.' in key:
                # Handle nested keys like "learning.batch_size"
                parts = key.split('.')
                
                # Validate each part
                for part in parts:
                    if not part.isidentifier():
                        raise ValueError(f"Invalid configuration key part: {part}")
                
                # Limit nesting depth
                if len(parts) > 5:
                    raise ValueError("Configuration key nesting too deep")
                
                # Safe traversal with validation
                target = new_config
                for part in parts[:-1]:
                    if not hasattr(target, part):
                        raise ValueError(f"Configuration path not found: {'.'.join(parts)}")
                    target = getattr(target, part)
                
                # Validate final attribute exists
                if not hasattr(target, parts[-1]):
                    raise ValueError(f"Configuration attribute not found: {parts[-1]}")
                
                setattr(target, parts[-1], value)
            else:
                # Validate attribute exists
                if not hasattr(new_config, key):
                    raise ValueError(f"Unknown configuration key: {key}")
                setattr(new_config, key, value)
        
        # Validate config
        if self._validate_config(new_config):
            self.current_config = new_config
            self.save_config()
        else:
            raise ValueError("Configuration validation failed")
        
        return self.current_config
    
    def set_override(self, key: str, value: Any):
        """Set temporary configuration override"""
        self.config_overrides[key] = value
        self._apply_overrides()
    
    def clear_overrides(self):
        """Clear all configuration overrides"""
        self.config_overrides.clear()
        if self.current_config:
            self.load_config()
    
    def _apply_overrides(self):
        """Apply temporary overrides to current config"""
        if not self.current_config:
            return
        
        for key, value in self.config_overrides.items():
            if '.' in key:
                parts = key.split('.')
                target = self.current_config
                for part in parts[:-1]:
                    target = getattr(target, part)
                setattr(target, parts[-1], value)
            else:
                if hasattr(self.current_config, key):
                    setattr(self.current_config, key, value)
    
    def _validate_config(self, config: StartupConfig) -> bool:
        """Validate configuration values"""
        try:
            # Learning validation
            assert 0 < config.learning.batch_size <= 1024
            assert 0 < config.learning.learning_rate <= 1
            assert 0 <= config.learning.validation_split < 1
            assert 0 <= config.learning.test_split < 1
            assert config.learning.validation_split + config.learning.test_split < 1
            
            # Performance validation
            assert config.performance.min_clip_quality_score >= 0
            assert config.performance.max_memory_usage_gb > 0
            assert 0 <= config.performance.max_gpu_memory_usage_percent <= 100
            
            # Model validation
            assert config.model_selection.cache_size_gb > 0
            assert len(config.model_selection.enabled_models) > 0
            
            return True
            
        except AssertionError as e:
            logger.error(f"Configuration validation failed: {e}")
            return False
    
    def get_config_summary(self) -> Dict[str, Any]:
        """Get configuration summary"""
        if not self.current_config:
            return {}
        
        return {
            'version': self.current_config.config_version,
            'debug_mode': self.current_config.debug_mode,
            'enabled_models': len(self.current_config.model_selection.enabled_models),
            'learning_rate': self.current_config.learning.learning_rate,
            'batch_size': self.current_config.learning.batch_size,
            'gpu_enabled': self.current_config.learning.use_gpu,
            'platforms_configured': len(self.current_config.platforms.platform_configs),
            'has_overrides': len(self.config_overrides) > 0
        }
    
    def export_config(self, format: str = 'json', output_path: Optional[str] = None) -> str:
        """Export configuration in different formats"""
        if not self.current_config:
            raise ValueError("No configuration to export")
        
        # Validate format
        if format not in ['json', 'yaml']:
            raise ValueError(f"Unsupported format: {format}")
        
        data = self.current_config.to_dict()
        
        if format == 'yaml':
            # Use safe_dump to prevent code execution
            content = yaml.safe_dump(data, default_flow_style=False)
            ext = '.yaml'
        else:
            content = json.dumps(data, indent=2)
            ext = '.json'
        
        if output_path:
            # Validate output path
            if not InputValidator.validate_path(output_path):
                raise ValueError(f"Invalid output path: {output_path}")
            
            safe_path = SafePath(output_path)
            if not safe_path.is_safe():
                raise ValueError(f"Unsafe output path: {output_path}")
            
            output_file = Path(output_path)
        else:
            output_file = self.config_dir / f"startup_config_export{ext}"
        
        # Use secure file handler
        secure_handler = SecureFileHandler()
        with secure_handler.secure_temp_file(mode='w', suffix=ext) as temp_file:
            temp_file.write(content)
            temp_file.flush()
            
            # Move atomically to final location
            secure_handler.secure_move(temp_file.name, str(output_file))
        
        return str(output_file)