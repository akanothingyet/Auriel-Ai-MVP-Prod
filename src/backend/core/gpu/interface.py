"""
Unified GPU interface defining the contract for all GPU backends.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np


class GPUBackend(Enum):
    """Available GPU backends."""
    METAL = "metal"
    CUDA = "cuda"
    DIRECTX = "directx"
    OPENCL = "opencl"
    CPU = "cpu"  # Fallback


@dataclass
class GPUDevice:
    """Represents a GPU device."""
    device_id: int
    name: str
    backend: GPUBackend
    memory_total: int  # in bytes
    memory_available: int  # in bytes
    compute_capability: Optional[str] = None
    is_integrated: bool = False
    
    @property
    def memory_used(self) -> int:
        """Calculate used memory."""
        return self.memory_total - self.memory_available
    
    @property
    def memory_usage_percent(self) -> float:
        """Calculate memory usage percentage."""
        if self.memory_total == 0:
            return 0.0
        return (self.memory_used / self.memory_total) * 100


class GPUInterface(ABC):
    """Abstract base class for GPU acceleration backends."""
    
    def __init__(self, device_id: Optional[int] = None):
        """Initialize GPU interface with optional device selection."""
        self.device_id = device_id
        self._initialized = False
    
    @abstractmethod
    def initialize(self) -> None:
        """Initialize the GPU backend."""
        pass
    
    @abstractmethod
    def shutdown(self) -> None:
        """Shutdown the GPU backend and release resources."""
        pass
    
    @abstractmethod
    def get_devices(self) -> List[GPUDevice]:
        """Get list of available GPU devices."""
        pass
    
    @abstractmethod
    def select_device(self, device_id: int) -> None:
        """Select a specific GPU device."""
        pass
    
    @abstractmethod
    def get_current_device(self) -> Optional[GPUDevice]:
        """Get information about the currently selected device."""
        pass
    
    @abstractmethod
    def allocate_buffer(self, size: int, dtype: np.dtype = np.float32) -> Any:
        """Allocate a buffer on the GPU."""
        pass
    
    @abstractmethod
    def free_buffer(self, buffer: Any) -> None:
        """Free a GPU buffer."""
        pass
    
    @abstractmethod
    def copy_to_device(self, data: np.ndarray) -> Any:
        """Copy numpy array to GPU."""
        pass
    
    @abstractmethod
    def copy_from_device(self, gpu_buffer: Any) -> np.ndarray:
        """Copy GPU buffer back to numpy array."""
        pass
    
    @abstractmethod
    def synchronize(self) -> None:
        """Synchronize GPU operations."""
        pass
    
    # Video processing specific methods
    @abstractmethod
    def create_video_encoder(self, width: int, height: int, fps: float, 
                           codec: str = 'h264', **kwargs) -> 'VideoEncoder':
        """Create a hardware-accelerated video encoder."""
        pass
    
    @abstractmethod
    def create_video_decoder(self, **kwargs) -> 'VideoDecoder':
        """Create a hardware-accelerated video decoder."""
        pass
    
    @abstractmethod
    def apply_video_filter(self, input_buffer: Any, filter_type: str, 
                          **params) -> Any:
        """Apply a GPU-accelerated video filter."""
        pass
    
    # Machine learning specific methods
    @abstractmethod
    def load_model(self, model_path: str, framework: str = 'pytorch') -> Any:
        """Load a machine learning model for GPU inference."""
        pass
    
    @abstractmethod
    def run_inference(self, model: Any, input_data: Any) -> Any:
        """Run model inference on GPU."""
        pass
    
    # Performance monitoring
    @abstractmethod
    def get_memory_info(self) -> Dict[str, int]:
        """Get current GPU memory usage information."""
        pass
    
    @abstractmethod
    def get_utilization(self) -> Dict[str, float]:
        """Get current GPU utilization metrics."""
        pass
    
    @abstractmethod
    def start_profiling(self) -> None:
        """Start performance profiling."""
        pass
    
    @abstractmethod
    def stop_profiling(self) -> Dict[str, Any]:
        """Stop profiling and return results."""
        pass
    
    # Utility methods
    def is_available(self) -> bool:
        """Check if GPU acceleration is available."""
        try:
            devices = self.get_devices()
            return len(devices) > 0
        except:
            return False
    
    def get_backend_name(self) -> str:
        """Get the name of this GPU backend."""
        return self.__class__.__name__.replace('Backend', '').lower()
    
    def __enter__(self):
        """Context manager entry."""
        if not self._initialized:
            self.initialize()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.shutdown()


class VideoEncoder(ABC):
    """Abstract base class for hardware video encoders."""
    
    @abstractmethod
    def encode_frame(self, frame: np.ndarray) -> bytes:
        """Encode a single frame."""
        pass
    
    @abstractmethod
    def finish(self) -> bytes:
        """Finish encoding and return any remaining data."""
        pass


class VideoDecoder(ABC):
    """Abstract base class for hardware video decoders."""
    
    @abstractmethod
    def decode_frame(self, data: bytes) -> Optional[np.ndarray]:
        """Decode frame data."""
        pass
    
    @abstractmethod
    def seek(self, timestamp: float) -> None:
        """Seek to specific timestamp."""
        pass