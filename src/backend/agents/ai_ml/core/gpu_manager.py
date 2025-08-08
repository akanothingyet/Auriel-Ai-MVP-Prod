"""
GPU Manager for ML Training
===========================

Handles GPU detection, allocation, and memory management for PyTorch training.
"""

import os
import logging
from typing import Optional, List, Dict, Tuple
import torch
import torch.cuda as cuda
from dataclasses import dataclass

try:
    from ....core.gpu.interface import GPUInterface
except ImportError:
    GPUInterface = None

try:
    from backend.python.core.logging import get_logger
    logger = get_logger(__name__)
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


@dataclass
class GPUInfo:
    """Information about a GPU device."""
    device_id: int
    name: str
    total_memory: int  # in bytes
    allocated_memory: int
    cached_memory: int
    compute_capability: Tuple[int, int]
    is_available: bool


class GPUManager:
    """Manages GPU resources for ML training and inference."""
    
    def __init__(self, gpu_interface: Optional[GPUInterface] = None):
        """
        Initialize GPU Manager.
        
        Args:
            gpu_interface: Optional GPU interface from core system
        """
        self.gpu_interface = gpu_interface
        self._device = None
        self._multi_gpu = False
        self._gpu_count = 0
        
        # Initialize GPU settings
        self._initialize_gpu()
    
    def _initialize_gpu(self):
        """Initialize GPU settings and detect available devices."""
        try:
            if torch.cuda.is_available():
                self._gpu_count = torch.cuda.device_count()
                logger.info(f"Found {self._gpu_count} GPU(s) available")
                
                # Only set CUDA device if GPUs are actually available
                if self._gpu_count > 0:
                    self._device = torch.device("cuda:0")
                    
                    # Log GPU information
                    for i in range(self._gpu_count):
                        gpu_info = self.get_gpu_info(i)
                        logger.info(
                            f"GPU {i}: {gpu_info.name} - "
                            f"Memory: {gpu_info.total_memory / 1e9:.2f} GB"
                        )
                    
                    # Enable multi-GPU if available
                    if self._gpu_count > 1:
                        self._multi_gpu = True
                        logger.info("Multi-GPU training enabled")
                else:
                    # CUDA is available but no devices found
                    self._device = torch.device("cpu")
                    logger.warning("CUDA is available but no GPU devices found, using CPU")
                    
            elif torch.backends.mps.is_available():
                # Apple Silicon GPU
                self._device = torch.device("mps")
                logger.info("Using Apple Metal Performance Shaders (MPS)")
            else:
                self._device = torch.device("cpu")
                logger.warning("No GPU available, using CPU")
                
        except Exception as e:
            logger.error(f"Error initializing GPU: {e}")
            self._device = torch.device("cpu")
            self._gpu_count = 0
    
    def get_device(self, device_id: Optional[int] = None) -> torch.device:
        """
        Get PyTorch device for training/inference.
        
        Args:
            device_id: Optional specific GPU ID
            
        Returns:
            torch.device object
        """
        if device_id is not None and torch.cuda.is_available():
            if device_id < self._gpu_count:
                return torch.device(f"cuda:{device_id}")
            else:
                logger.warning(
                    f"GPU {device_id} not available, using default device"
                )
        
        return self._device
    
    def get_gpu_info(self, device_id: int = 0) -> GPUInfo:
        """
        Get information about a specific GPU.
        
        Args:
            device_id: GPU device ID
            
        Returns:
            GPUInfo object
        """
        if not torch.cuda.is_available() or device_id >= self._gpu_count:
            return GPUInfo(
                device_id=device_id,
                name="CPU",
                total_memory=0,
                allocated_memory=0,
                cached_memory=0,
                compute_capability=(0, 0),
                is_available=False
            )
        
        # Get GPU properties
        props = torch.cuda.get_device_properties(device_id)
        
        # Get memory info
        mem_info = torch.cuda.mem_get_info(device_id)
        free_memory, total_memory = mem_info
        allocated = torch.cuda.memory_allocated(device_id)
        cached = torch.cuda.memory_reserved(device_id)
        
        return GPUInfo(
            device_id=device_id,
            name=props.name,
            total_memory=total_memory,
            allocated_memory=allocated,
            cached_memory=cached,
            compute_capability=(props.major, props.minor),
            is_available=True
        )
    
    def allocate_memory(self, model: torch.nn.Module, 
                       batch_size: int = 32) -> Dict[str, any]:
        """
        Allocate GPU memory for model training.
        
        Args:
            model: PyTorch model
            batch_size: Training batch size
            
        Returns:
            Dictionary with allocation info
        """
        device = self.get_device()
        
        # Move model to device
        model = model.to(device)
        
        # Estimate memory requirements
        param_size = sum(p.numel() * p.element_size() for p in model.parameters())
        buffer_size = sum(b.numel() * b.element_size() for b in model.buffers())
        
        # Estimate gradient memory (same as parameters)
        grad_size = param_size
        
        # Estimate activation memory (rough estimate)
        activation_size = param_size * batch_size * 2  # Conservative estimate
        
        total_required = param_size + buffer_size + grad_size + activation_size
        
        logger.info(f"Model memory requirements:")
        logger.info(f"  Parameters: {param_size / 1e6:.2f} MB")
        logger.info(f"  Buffers: {buffer_size / 1e6:.2f} MB")
        logger.info(f"  Gradients: {grad_size / 1e6:.2f} MB")
        logger.info(f"  Activations (est.): {activation_size / 1e6:.2f} MB")
        logger.info(f"  Total (est.): {total_required / 1e6:.2f} MB")
        
        # Check if enough memory is available
        if device.type == "cuda":
            gpu_info = self.get_gpu_info(device.index or 0)
            available = gpu_info.total_memory - gpu_info.allocated_memory
            
            if total_required > available:
                logger.warning(
                    f"Estimated memory ({total_required / 1e6:.2f} MB) exceeds "
                    f"available GPU memory ({available / 1e6:.2f} MB). "
                    "Consider reducing batch size."
                )
        
        return {
            "device": device,
            "param_memory": param_size,
            "buffer_memory": buffer_size,
            "grad_memory": grad_size,
            "activation_memory": activation_size,
            "total_memory": total_required,
            "multi_gpu": self._multi_gpu
        }
    
    def clear_cache(self):
        """Clear GPU memory cache."""
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            logger.info("GPU cache cleared")
    
    def enable_mixed_precision(self) -> bool:
        """
        Enable mixed precision training if supported.
        
        Returns:
            True if mixed precision is enabled
        """
        if torch.cuda.is_available():
            # Check compute capability
            gpu_info = self.get_gpu_info(0)
            major, minor = gpu_info.compute_capability
            
            # Mixed precision requires compute capability >= 7.0
            if major >= 7:
                logger.info("Mixed precision training enabled")
                return True
            else:
                logger.warning(
                    f"GPU compute capability {major}.{minor} "
                    "does not support mixed precision"
                )
        
        return False
    
    def setup_distributed(self, rank: int, world_size: int):
        """
        Setup distributed training.
        
        Args:
            rank: Process rank
            world_size: Total number of processes
        """
        if not torch.cuda.is_available() or self._gpu_count < world_size:
            raise RuntimeError(
                f"Distributed training requires {world_size} GPUs, "
                f"but only {self._gpu_count} available"
            )
        
        # Set device for this process
        torch.cuda.set_device(rank)
        
        # Initialize process group
        os.environ['MASTER_ADDR'] = 'localhost'
        os.environ['MASTER_PORT'] = '12355'
        
        torch.distributed.init_process_group(
            backend='nccl',
            rank=rank,
            world_size=world_size
        )
        
        logger.info(f"Initialized distributed training for rank {rank}")
    
    def get_memory_summary(self, device_id: int = 0) -> str:
        """
        Get a summary of GPU memory usage.
        
        Args:
            device_id: GPU device ID
            
        Returns:
            Memory summary string
        """
        if not torch.cuda.is_available():
            return "No GPU available"
        
        gpu_info = self.get_gpu_info(device_id)
        
        summary = f"GPU {device_id} ({gpu_info.name}) Memory Usage:\n"
        summary += f"  Total: {gpu_info.total_memory / 1e9:.2f} GB\n"
        summary += f"  Allocated: {gpu_info.allocated_memory / 1e9:.2f} GB\n"
        summary += f"  Cached: {gpu_info.cached_memory / 1e9:.2f} GB\n"
        summary += f"  Free: {(gpu_info.total_memory - gpu_info.allocated_memory) / 1e9:.2f} GB"
        
        return summary
    
    @property
    def is_available(self) -> bool:
        """Check if GPU is available."""
        return self._device.type != "cpu"
    
    @property
    def device_count(self) -> int:
        """Get number of available GPUs."""
        return self._gpu_count
    
    @property
    def supports_mixed_precision(self) -> bool:
        """Check if mixed precision is supported."""
        if torch.cuda.is_available() and self._gpu_count > 0:
            gpu_info = self.get_gpu_info(0)
            return gpu_info.compute_capability[0] >= 7
        return False