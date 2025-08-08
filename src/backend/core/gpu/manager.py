"""
GPU Manager that automatically selects the best available backend.
"""

import logging
from typing import Optional, Type
from .interface import GPUInterface, GPUBackend
from .cpu import CPUBackend
from ..platform.detector import PlatformDetector
from ..platform.capabilities import PlatformCapabilities
from ..platform.config import PlatformConfig


logger = logging.getLogger(__name__)


class GPUManager:
    """Manages GPU backend selection and initialization."""
    
    def __init__(self, prefer_gpu: bool = True, device_id: Optional[int] = None):
        """Initialize GPU manager."""
        self.detector = PlatformDetector()
        self.capabilities = PlatformCapabilities()
        self.config = PlatformConfig()
        self.prefer_gpu = prefer_gpu
        self.device_id = device_id
        self._backend: Optional[GPUInterface] = None
        self._backend_type: Optional[GPUBackend] = None
    
    def get_backend(self) -> GPUInterface:
        """Get the appropriate GPU backend for the current platform."""
        if self._backend is not None:
            return self._backend
        
        # Determine which backend to use
        backend_class = self._select_backend_class()
        
        # Create and initialize backend
        try:
            self._backend = backend_class(self.device_id)
            self._backend.initialize()
            
            # Verify it's working
            devices = self._backend.get_devices()
            if not devices and self._backend_type != GPUBackend.CPU:
                raise RuntimeError("No GPU devices found")
            
            logger.info(f"Initialized {self._backend_type.value} backend with {len(devices)} device(s)")
            
        except Exception as e:
            logger.warning(f"Failed to initialize {self._backend_type.value} backend: {e}")
            
            # Fall back to CPU
            if self._backend_type != GPUBackend.CPU:
                logger.info("Falling back to CPU backend")
                self._backend_type = GPUBackend.CPU
                self._backend = CPUBackend(0)
                self._backend.initialize()
        
        return self._backend
    
    def _select_backend_class(self) -> Type[GPUInterface]:
        """Select the appropriate backend class based on platform and availability."""
        # Check if user wants CPU only
        if not self.prefer_gpu:
            self._backend_type = GPUBackend.CPU
            return CPUBackend
        
        # Check platform capabilities
        gpu_backend_name = self.capabilities.get_gpu_backend()
        
        if gpu_backend_name == "metal" and self.detector.is_macos:
            # Try Metal on macOS
            try:
                from .metal import MetalBackend
                self._backend_type = GPUBackend.METAL
                return MetalBackend
            except ImportError:
                logger.warning("Metal backend not available")
        
        elif gpu_backend_name == "cuda":
            # Try CUDA on Windows/Linux
            try:
                from .cuda import CUDABackend
                self._backend_type = GPUBackend.CUDA
                return CUDABackend
            except ImportError:
                logger.warning("CUDA backend not available")
        
        elif gpu_backend_name == "directx" and self.detector.is_windows:
            # Try DirectX on Windows (not implemented yet)
            logger.info("DirectX backend not yet implemented")
        
        # Default to CPU
        self._backend_type = GPUBackend.CPU
        return CPUBackend
    
    def shutdown(self) -> None:
        """Shutdown the current backend."""
        if self._backend:
            self._backend.shutdown()
            self._backend = None
            self._backend_type = None
    
    def get_backend_type(self) -> Optional[GPUBackend]:
        """Get the type of the current backend."""
        return self._backend_type
    
    def is_gpu_available(self) -> bool:
        """Check if GPU acceleration is available."""
        backend = self.get_backend()
        return backend.is_available() and self._backend_type != GPUBackend.CPU
    
    def auto_select_device(self) -> int:
        """Automatically select the best GPU device."""
        backend = self.get_backend()
        devices = backend.get_devices()
        
        if not devices:
            return 0
        
        # Select device with most available memory
        best_device = 0
        max_memory = 0
        
        for device in devices:
            if device.memory_available > max_memory:
                max_memory = device.memory_available
                best_device = device.device_id
        
        backend.select_device(best_device)
        return best_device
    
    def get_info(self) -> dict:
        """Get information about the current GPU setup."""
        backend = self.get_backend()
        devices = backend.get_devices()
        
        info = {
            'backend': self._backend_type.value if self._backend_type else 'none',
            'initialized': backend._initialized,
            'device_count': len(devices),
            'devices': []
        }
        
        for device in devices:
            info['devices'].append({
                'id': device.device_id,
                'name': device.name,
                'memory_total': device.memory_total,
                'memory_available': device.memory_available,
                'memory_usage_percent': device.memory_usage_percent,
                'compute_capability': device.compute_capability
            })
        
        return info
    
    def __enter__(self):
        """Context manager entry."""
        self.get_backend()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.shutdown()