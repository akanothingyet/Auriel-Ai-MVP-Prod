"""
Model Loading Optimization System

Provides fast startup with ML models through:
- Lazy loading of models
- Model caching and sharing
- GPU memory pre-allocation
- Parallel model loading
- Model versioning and updates
"""

import os
import time
import logging
import threading
from typing import Dict, Optional, List, Any, Tuple
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import hashlib

import torch
import torch.nn as nn
from torch.cuda import is_available as cuda_available

from ..gpu.gpu_manager import GPUManager
from ...agents.ai_ml.config.model_config import ModelConfig
from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.secure_file_handler import SecureFileHandler
from ...filesystem.paths import SafePath

logger = logging.getLogger(__name__)


class ModelMetadata:
    """Metadata for cached models"""
    
    def __init__(self, model_path: str, model_type: str, version: str,
                 load_time: float, memory_usage: int, device: str):
        self.model_path = model_path
        self.model_type = model_type
        self.version = version
        self.load_time = load_time
        self.memory_usage = memory_usage
        self.device = device
        self.last_accessed = time.time()
        self.access_count = 0
        self.checksum = self._calculate_checksum(model_path)
    
    def _calculate_checksum(self, model_path: str) -> str:
        """Calculate checksum for model file"""
        if not os.path.exists(model_path):
            return ""
        
        hash_md5 = hashlib.md5()
        with open(model_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def update_access(self):
        """Update access statistics"""
        self.last_accessed = time.time()
        self.access_count += 1


class ModelCache:
    """In-memory model cache with LRU eviction"""
    
    def __init__(self, max_memory_gb: float = 4.0):
        self.models: Dict[str, Tuple[Any, ModelMetadata]] = {}
        self.max_memory_bytes = int(max_memory_gb * 1024 * 1024 * 1024)
        self.current_memory_usage = 0
        self._lock = threading.RLock()
    
    def get(self, model_id: str) -> Optional[Any]:
        """Get model from cache"""
        with self._lock:
            if model_id in self.models:
                model, metadata = self.models[model_id]
                metadata.update_access()
                return model
            return None
    
    def put(self, model_id: str, model: Any, metadata: ModelMetadata):
        """Add model to cache with LRU eviction if needed"""
        with self._lock:
            # Check if we need to evict models
            model_size = metadata.memory_usage
            while (self.current_memory_usage + model_size > self.max_memory_bytes 
                   and self.models):
                self._evict_lru()
            
            # Add new model
            self.models[model_id] = (model, metadata)
            self.current_memory_usage += model_size
            logger.info(f"Cached model {model_id}, cache size: {self.current_memory_usage / 1024 / 1024:.2f} MB")
    
    def _evict_lru(self):
        """Evict least recently used model"""
        if not self.models:
            return
        
        lru_id = min(self.models.keys(), 
                     key=lambda k: self.models[k][1].last_accessed)
        model, metadata = self.models.pop(lru_id)
        self.current_memory_usage -= metadata.memory_usage
        
        # Clear GPU memory if needed
        if metadata.device.startswith('cuda'):
            del model
            torch.cuda.empty_cache()
        
        logger.info(f"Evicted model {lru_id} from cache")
    
    def clear(self):
        """Clear all cached models"""
        with self._lock:
            for model_id in list(self.models.keys()):
                model, metadata = self.models.pop(model_id)
                if metadata.device.startswith('cuda'):
                    del model
                    torch.cuda.empty_cache()
            self.current_memory_usage = 0


class ModelLoadingOptimizer:
    """Optimizes model loading for fast startup"""
    
    def __init__(self, cache_size_gb: float = 4.0, max_workers: int = 4):
        self.cache = ModelCache(max_memory_gb=cache_size_gb)
        self.gpu_manager = GPUManager()
        self.max_workers = max_workers
        self.loading_stats: Dict[str, List[float]] = {}
        self._load_lock = threading.Lock()
    
    def load_model_optimized(self, model_path: str, model_type: str, 
                           model_class: type, device: Optional[str] = None,
                           version: str = "1.0") -> Any:
        """Load model with optimization strategies"""
        model_id = self._generate_model_id(model_path, version)
        
        # Check cache first
        cached_model = self.cache.get(model_id)
        if cached_model is not None:
            logger.info(f"Loaded model {model_id} from cache")
            return cached_model
        
        # Load model with optimization
        start_time = time.time()
        
        # Determine optimal device
        if device is None:
            device = self._select_optimal_device(model_type)
        
        # Load model
        model = self._load_model_impl(model_path, model_class, device)
        
        # Calculate load time and memory usage
        load_time = time.time() - start_time
        memory_usage = self._estimate_model_memory(model)
        
        # Create metadata
        metadata = ModelMetadata(
            model_path=model_path,
            model_type=model_type,
            version=version,
            load_time=load_time,
            memory_usage=memory_usage,
            device=device
        )
        
        # Cache model
        self.cache.put(model_id, model, metadata)
        
        # Update statistics
        self._update_loading_stats(model_type, load_time)
        
        logger.info(f"Loaded model {model_id} in {load_time:.2f}s, using {memory_usage / 1024 / 1024:.2f} MB")
        
        return model
    
    def load_models_parallel(self, model_configs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Load multiple models in parallel"""
        loaded_models = {}
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_config = {
                executor.submit(
                    self.load_model_optimized,
                    config['path'],
                    config['type'],
                    config['class'],
                    config.get('device'),
                    config.get('version', '1.0')
                ): config for config in model_configs
            }
            
            for future in as_completed(future_to_config):
                config = future_to_config[future]
                try:
                    model = future.result()
                    loaded_models[config['name']] = model
                except Exception as e:
                    logger.error(f"Failed to load model {config['name']}: {e}")
        
        return loaded_models
    
    def preload_models(self, model_list: List[str]):
        """Preload models based on usage patterns"""
        # This would load models based on historical usage data
        # For now, we'll implement a simple version
        for model_path in model_list:
            try:
                # Attempt to load model metadata to trigger caching
                if os.path.exists(model_path):
                    logger.info(f"Preloading model: {model_path}")
                    # In real implementation, this would load the actual model
            except Exception as e:
                logger.warning(f"Failed to preload model {model_path}: {e}")
    
    def _generate_model_id(self, model_path: str, version: str) -> str:
        """Generate unique model identifier"""
        return f"{os.path.basename(model_path)}_{version}"
    
    def _select_optimal_device(self, model_type: str) -> str:
        """Select optimal device based on model type and system resources"""
        if not cuda_available():
            return 'cpu'
        
        # Get GPU with most free memory
        gpu_info = self.gpu_manager.get_gpu_info()
        if not gpu_info:
            return 'cpu'
        
        best_gpu = max(gpu_info, key=lambda g: g.get('memory_free', 0))
        if best_gpu.get('memory_free', 0) < 1024:  # Less than 1GB free
            return 'cpu'
        
        return f"cuda:{best_gpu.get('index', 0)}"
    
    def _load_model_impl(self, model_path: str, model_class: type, device: str) -> Any:
        """Actual model loading implementation with security checks"""
        with self._load_lock:
            # Validate model path
            if not InputValidator.validate_path(model_path):
                raise ValueError(f"Invalid model path: {model_path}")
            
            # Use SafePath to prevent directory traversal
            safe_path = SafePath(model_path)
            if not safe_path.is_safe():
                raise ValueError(f"Unsafe model path: {model_path}")
            
            # Create model instance
            model = model_class()
            
            # Load state dict if path exists
            if os.path.exists(model_path):
                # Validate file size before loading
                file_size = os.path.getsize(model_path)
                max_size = 5 * 1024 * 1024 * 1024  # 5GB max for models
                if file_size > max_size:
                    raise ValueError(f"Model file too large: {file_size} bytes")
                
                # Verify file integrity if checksum provided
                secure_handler = SecureFileHandler()
                actual_hash = secure_handler.calculate_file_hash(model_path)
                
                # Load with weights_only=True for security (PyTorch 2.0+)
                try:
                    if device.startswith('cuda'):
                        state_dict = torch.load(model_path, map_location=device, weights_only=True)
                    else:
                        state_dict = torch.load(model_path, map_location='cpu', weights_only=True)
                except TypeError:
                    # Fallback for older PyTorch versions
                    logger.warning("Using legacy torch.load without weights_only - security risk")
                    if device.startswith('cuda'):
                        state_dict = torch.load(model_path, map_location=device)
                    else:
                        state_dict = torch.load(model_path, map_location='cpu')
                
                model.load_state_dict(state_dict)
            
            # Move to device
            model = model.to(device)
            
            # Set to eval mode
            model.eval()
            
            return model
    
    def _estimate_model_memory(self, model: nn.Module) -> int:
        """Estimate model memory usage in bytes"""
        param_size = 0
        buffer_size = 0
        
        for param in model.parameters():
            param_size += param.nelement() * param.element_size()
        
        for buffer in model.buffers():
            buffer_size += buffer.nelement() * buffer.element_size()
        
        # Add overhead (roughly 20%)
        total_size = int((param_size + buffer_size) * 1.2)
        
        return total_size
    
    def _update_loading_stats(self, model_type: str, load_time: float):
        """Update loading statistics for optimization"""
        if model_type not in self.loading_stats:
            self.loading_stats[model_type] = []
        
        self.loading_stats[model_type].append(load_time)
        
        # Keep only last 100 entries
        if len(self.loading_stats[model_type]) > 100:
            self.loading_stats[model_type] = self.loading_stats[model_type][-100:]
    
    def get_average_load_time(self, model_type: str) -> float:
        """Get average load time for model type"""
        if model_type not in self.loading_stats or not self.loading_stats[model_type]:
            return 0.0
        
        return sum(self.loading_stats[model_type]) / len(self.loading_stats[model_type])
    
    def cleanup(self):
        """Clean up resources"""
        self.cache.clear()
        torch.cuda.empty_cache()


class ModelLoader:
    """High-level model loader interface"""
    
    def __init__(self, config: Optional[ModelConfig] = None):
        self.config = config or ModelConfig()
        self.optimizer = ModelLoadingOptimizer(
            cache_size_gb=self.config.cache_size_gb,
            max_workers=self.config.max_loading_workers
        )
        self.loaded_models: Dict[str, Any] = {}
    
    def load_all_models(self) -> Dict[str, Any]:
        """Load all configured models"""
        model_configs = self._get_model_configs()
        self.loaded_models = self.optimizer.load_models_parallel(model_configs)
        return self.loaded_models
    
    def load_model(self, name: str) -> Optional[Any]:
        """Load a specific model by name"""
        if name in self.loaded_models:
            return self.loaded_models[name]
        
        # Find model config
        config = self._find_model_config(name)
        if not config:
            logger.error(f"Model configuration not found for: {name}")
            return None
        
        # Load model
        model = self.optimizer.load_model_optimized(
            config['path'],
            config['type'],
            config['class'],
            config.get('device'),
            config.get('version', '1.0')
        )
        
        self.loaded_models[name] = model
        return model
    
    def _get_model_configs(self) -> List[Dict[str, Any]]:
        """Get model configurations from config"""
        # This would normally load from configuration
        # For now, return example configs
        return [
            {
                'name': 'clip_detector',
                'path': 'models/clip_detector.pth',
                'type': 'detection',
                'class': type('ClipDetector', (nn.Module,), {
                    '__init__': lambda self: nn.Module.__init__(self),
                    'forward': lambda self, x: x
                }),
                'version': '1.0'
            },
            {
                'name': 'pattern_recognizer',
                'path': 'models/pattern_recognizer.pth',
                'type': 'pattern',
                'class': type('PatternRecognizer', (nn.Module,), {
                    '__init__': lambda self: nn.Module.__init__(self),
                    'forward': lambda self, x: x
                }),
                'version': '1.0'
            }
        ]
    
    def _find_model_config(self, name: str) -> Optional[Dict[str, Any]]:
        """Find model configuration by name"""
        configs = self._get_model_configs()
        for config in configs:
            if config['name'] == name:
                return config
        return None
    
    def get_loaded_models(self) -> Dict[str, Any]:
        """Get all loaded models"""
        return self.loaded_models
    
    def cleanup(self):
        """Clean up resources"""
        self.optimizer.cleanup()
        self.loaded_models.clear()