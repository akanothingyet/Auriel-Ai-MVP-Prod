"""
GPU Configuration for Auriel AI Systems
======================================

Centralized GPU configuration for optimal performance on RTX 3070 and other NVIDIA GPUs.
"""

import os
import logging
import torch
from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class DeviceType(Enum):
    """Supported device types."""
    CPU = "cpu"
    CUDA = "cuda"
    MPS = "mps"  # Apple Metal Performance Shaders

@dataclass
class GPUConfig:
    """GPU configuration settings."""
    device: str = "cuda"
    dtype: str = "float16"
    batch_size: int = 32
    memory_fraction: float = 0.85
    mixed_precision: bool = True
    compile_model: bool = True
    channels_last: bool = True
    pin_memory: bool = True
    non_blocking: bool = True
    num_workers: int = 4
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'device': self.device,
            'dtype': self.dtype,
            'batch_size': self.batch_size,
            'memory_fraction': self.memory_fraction,
            'mixed_precision': self.mixed_precision,
            'compile_model': self.compile_model,
            'channels_last': self.channels_last,
            'pin_memory': self.pin_memory,
            'non_blocking': self.non_blocking,
            'num_workers': self.num_workers
        }

class GPUConfigManager:
    """Manages GPU configuration for AI systems."""
    
    def __init__(self):
        self._config = None
        self._device_type = None
        self._gpu_info = {}
        self._initialize_gpu_config()
    
    def _initialize_gpu_config(self):
        """Initialize GPU configuration based on available hardware."""
        try:
            # Detect available GPU
            if torch.cuda.is_available():
                self._device_type = DeviceType.CUDA
                self._setup_cuda_config()
            elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                self._device_type = DeviceType.MPS
                self._setup_mps_config()
            else:
                self._device_type = DeviceType.CPU
                self._setup_cpu_config()
                
            logger.info(f"GPU configuration initialized for {self._device_type.value}")
            
        except Exception as e:
            logger.error(f"GPU configuration initialization failed: {e}")
            self._device_type = DeviceType.CPU
            self._setup_cpu_config()
    
    def _setup_cuda_config(self):
        """Setup CUDA GPU configuration optimized for RTX 3070."""
        try:
            device_name = torch.cuda.get_device_name(0)
            memory_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
            
            self._gpu_info = {
                'device_name': device_name,
                'memory_gb': memory_gb,
                'device_count': torch.cuda.device_count(),
                'cuda_version': torch.version.cuda
            }
            
            # RTX 3070 optimized settings
            if 'RTX 3070' in device_name or memory_gb <= 8.5:
                self._config = GPUConfig(
                    device="cuda",
                    dtype="float16",  # Mixed precision for 8GB VRAM
                    batch_size=24,   # Optimized for RTX 3070
                    memory_fraction=0.85,
                    mixed_precision=True,
                    compile_model=True,
                    channels_last=True,
                    pin_memory=True,
                    non_blocking=True,
                    num_workers=4
                )
            else:
                # Higher-end GPU settings
                self._config = GPUConfig(
                    device="cuda",
                    dtype="float16",
                    batch_size=32,
                    memory_fraction=0.90,
                    mixed_precision=True,
                    compile_model=True,
                    channels_last=True,
                    pin_memory=True,
                    non_blocking=True,
                    num_workers=6
                )
            
            # Set CUDA memory allocation
            torch.cuda.set_per_process_memory_fraction(self._config.memory_fraction)
            
            # Environment variables for optimal CUDA performance
            os.environ['CUDA_LAUNCH_BLOCKING'] = '0'
            os.environ['TORCH_CUDA_ARCH_LIST'] = '8.6'  # RTX 3070 compute capability
            
            logger.info(f"CUDA configuration set for {device_name} ({memory_gb:.1f}GB)")
            
        except Exception as e:
            logger.error(f"CUDA configuration setup failed: {e}")
            self._setup_cpu_config()
    
    def _setup_mps_config(self):
        """Setup Apple Metal Performance Shaders configuration."""
        try:
            self._gpu_info = {
                'device_name': 'Apple Silicon GPU',
                'backend': 'Metal Performance Shaders',
                'unified_memory': True
            }
            
            self._config = GPUConfig(
                device="mps",
                dtype="float16",
                batch_size=32,   # Apple Silicon can handle larger batches
                memory_fraction=0.80,  # Conservative for unified memory
                mixed_precision=True,
                compile_model=True,
                channels_last=False,  # Not as optimized on Metal
                pin_memory=False,     # Not applicable for MPS
                non_blocking=True,
                num_workers=4
            )
            
            logger.info("MPS configuration set for Apple Silicon")
            
        except Exception as e:
            logger.error(f"MPS configuration setup failed: {e}")
            self._setup_cpu_config()
    
    def _setup_cpu_config(self):
        """Setup CPU-only configuration."""
        import multiprocessing
        
        cpu_count = multiprocessing.cpu_count()
        
        self._gpu_info = {
            'device_name': 'CPU',
            'cpu_count': cpu_count,
            'backend': 'CPU with MKLDNN'
        }
        
        self._config = GPUConfig(
            device="cpu",
            dtype="float32",  # CPU typically uses float32
            batch_size=16,    # Smaller batches for CPU
            memory_fraction=0.50,
            mixed_precision=False,
            compile_model=False,
            channels_last=False,
            pin_memory=False,
            non_blocking=False,
            num_workers=min(cpu_count, 8)
        )
        
        # Enable Intel MKL-DNN for CPU optimization
        torch.set_num_threads(cpu_count)
        
        logger.info(f"CPU configuration set with {cpu_count} cores")
    
    def get_config(self) -> GPUConfig:
        """Get current GPU configuration."""
        return self._config
    
    def get_device(self) -> str:
        """Get current device string."""
        return self._config.device if self._config else "cpu"
    
    def get_dtype(self) -> torch.dtype:
        """Get current dtype as torch dtype."""
        if self._config.dtype == "float16":
            return torch.float16
        elif self._config.dtype == "bfloat16":
            return torch.bfloat16
        else:
            return torch.float32
    
    def get_gpu_info(self) -> Dict[str, Any]:
        """Get GPU information."""
        return self._gpu_info
    
    def is_gpu_available(self) -> bool:
        """Check if GPU is available."""
        return self._device_type in [DeviceType.CUDA, DeviceType.MPS]
    
    def optimize_model_for_device(self, model: torch.nn.Module) -> torch.nn.Module:
        """Optimize model for current device."""
        try:
            # Move model to device
            model = model.to(self.get_device(), dtype=self.get_dtype())
            
            # Apply optimizations
            if self._config.channels_last and self.is_gpu_available():
                model = model.to(memory_format=torch.channels_last)
            
            # Compile model for better performance (PyTorch 2.0+)
            if self._config.compile_model and hasattr(torch, 'compile'):
                try:
                    model = torch.compile(model, mode='default')
                    logger.info("Model compiled with torch.compile for optimization")
                except Exception as e:
                    logger.warning(f"Model compilation failed: {e}")
            
            return model
            
        except Exception as e:
            logger.error(f"Model optimization failed: {e}")
            return model
    
    def create_dataloader_config(self) -> Dict[str, Any]:
        """Create DataLoader configuration."""
        return {
            'batch_size': self._config.batch_size,
            'num_workers': self._config.num_workers,
            'pin_memory': self._config.pin_memory,
            'drop_last': True,
            'persistent_workers': self._config.num_workers > 0
        }
    
    def get_mixed_precision_scaler(self):
        """Get mixed precision scaler if enabled."""
        if self._config.mixed_precision and self.is_gpu_available():
            return torch.cuda.amp.GradScaler()
        return None
    
    def apply_memory_optimizations(self):
        """Apply memory optimization techniques."""
        try:
            if self._device_type == DeviceType.CUDA:
                # Clear cache
                torch.cuda.empty_cache()
                
                # Set memory management options
                torch.backends.cudnn.benchmark = True
                torch.backends.cudnn.deterministic = False
                
                # Enable memory-efficient attention
                try:
                    torch.backends.cuda.enable_math_sdp(True)
                    torch.backends.cuda.enable_flash_sdp(True)
                    torch.backends.cuda.enable_mem_efficient_sdp(True)
                except:
                    pass
                
                logger.info("CUDA memory optimizations applied")
                
            elif self._device_type == DeviceType.MPS:
                # MPS optimizations
                torch.backends.mps.enable_matmul_fallback(True)
                logger.info("MPS optimizations applied")
                
        except Exception as e:
            logger.warning(f"Memory optimization failed: {e}")
    
    def get_benchmark_info(self) -> Dict[str, Any]:
        """Get GPU benchmark information."""
        info = {
            'device_type': self._device_type.value,
            'config': self._config.to_dict(),
            'gpu_info': self._gpu_info
        }
        
        if self._device_type == DeviceType.CUDA:
            try:
                # Add CUDA-specific benchmark info
                info['cuda_capability'] = torch.cuda.get_device_capability(0)
                info['memory_allocated'] = torch.cuda.memory_allocated() / (1024**2)  # MB
                info['memory_reserved'] = torch.cuda.memory_reserved() / (1024**2)    # MB
            except Exception as e:
                logger.warning(f"Could not get CUDA benchmark info: {e}")
        
        return info

# Global GPU configuration manager instance
_gpu_config_manager = None

def get_gpu_config_manager() -> GPUConfigManager:
    """Get global GPU configuration manager."""
    global _gpu_config_manager
    if _gpu_config_manager is None:
        _gpu_config_manager = GPUConfigManager()
    return _gpu_config_manager

def get_gpu_config() -> GPUConfig:
    """Get current GPU configuration."""
    return get_gpu_config_manager().get_config()

def get_device() -> str:
    """Get current device string."""
    return get_gpu_config_manager().get_device()

def get_dtype() -> torch.dtype:
    """Get current dtype."""
    return get_gpu_config_manager().get_dtype()

def is_gpu_available() -> bool:
    """Check if GPU is available."""
    return get_gpu_config_manager().is_gpu_available()

def create_optimized_model(model: torch.nn.Module) -> torch.nn.Module:
    """Create optimized model for current device."""
    return get_gpu_config_manager().optimize_model_for_device(model)

def get_dataloader_config() -> Dict[str, Any]:
    """Get DataLoader configuration."""
    return get_gpu_config_manager().create_dataloader_config()

# Configuration presets for different AI systems
AI_SYSTEM_CONFIGS = {
    'face_detection': {
        'batch_size_multiplier': 1.2,
        'memory_usage': 'medium',
        'priority': 'high'
    },
    'object_detection': {
        'batch_size_multiplier': 0.8,
        'memory_usage': 'high',
        'priority': 'high'
    },
    'video_processing': {
        'batch_size_multiplier': 0.6,
        'memory_usage': 'very_high',
        'priority': 'high'
    },
    'text_processing': {
        'batch_size_multiplier': 2.0,
        'memory_usage': 'low',
        'priority': 'medium'
    },
    'audio_processing': {
        'batch_size_multiplier': 1.0,
        'memory_usage': 'medium',
        'priority': 'medium'
    }
}

def get_ai_system_config(system_name: str) -> Dict[str, Any]:
    """Get configuration for specific AI system."""
    base_config = get_gpu_config().to_dict()
    system_config = AI_SYSTEM_CONFIGS.get(system_name, {})
    
    # Apply system-specific adjustments
    if 'batch_size_multiplier' in system_config:
        base_config['batch_size'] = int(base_config['batch_size'] * system_config['batch_size_multiplier'])
    
    return base_config