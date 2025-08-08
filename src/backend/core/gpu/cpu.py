"""
CPU fallback backend for systems without GPU acceleration.
Provides software-based processing when GPU is unavailable.
"""

import multiprocessing
import numpy as np
import psutil
import time
from typing import Any, Dict, List, Optional
from .interface import GPUInterface, GPUBackend, GPUDevice, VideoEncoder, VideoDecoder


class CPUVideoEncoder(VideoEncoder):
    """CPU-based video encoder using FFmpeg."""
    
    def __init__(self, width: int, height: int, fps: float, codec: str):
        self.width = width
        self.height = height
        self.fps = fps
        self.codec = codec
        # This would initialize FFmpeg subprocess
    
    def encode_frame(self, frame: np.ndarray) -> bytes:
        """Encode frame using software encoder."""
        # This would pipe frame to FFmpeg
        return b""
    
    def finish(self) -> bytes:
        """Finish encoding."""
        return b""


class CPUVideoDecoder(VideoDecoder):
    """CPU-based video decoder using FFmpeg."""
    
    def decode_frame(self, data: bytes) -> Optional[np.ndarray]:
        """Decode frame using software decoder."""
        return None
    
    def seek(self, timestamp: float) -> None:
        """Seek to timestamp."""
        pass


class CPUBackend(GPUInterface):
    """CPU fallback backend for systems without GPU."""
    
    def __init__(self, device_id: Optional[int] = None):
        """Initialize CPU backend."""
        super().__init__(device_id)
        self._cpu_count = multiprocessing.cpu_count()
        self._process = psutil.Process()
        self._buffers = {}
        self._profiling_start = None
        self._profiling_data = {}
    
    def initialize(self) -> None:
        """Initialize CPU backend."""
        # CPU is always available
        self._initialized = True
        
        # Set up thread pool for parallel processing
        try:
            import concurrent.futures
            self._thread_pool = concurrent.futures.ThreadPoolExecutor(
                max_workers=self._cpu_count
            )
        except:
            self._thread_pool = None
    
    def shutdown(self) -> None:
        """Shutdown CPU backend."""
        if hasattr(self, '_thread_pool') and self._thread_pool:
            self._thread_pool.shutdown()
        
        self._buffers.clear()
        self._initialized = False
    
    def get_devices(self) -> List[GPUDevice]:
        """Get CPU as a pseudo-GPU device."""
        # Get CPU info
        cpu_info = {
            'name': psutil.cpu_freq().current if hasattr(psutil.cpu_freq(), 'current') else 'Unknown CPU',
            'cores': self._cpu_count,
            'threads': psutil.cpu_count(logical=True)
        }
        
        # Get memory info
        memory = psutil.virtual_memory()
        
        device = GPUDevice(
            device_id=0,
            name=f"CPU ({cpu_info['cores']} cores, {cpu_info['threads']} threads)",
            backend=GPUBackend.CPU,
            memory_total=memory.total,
            memory_available=memory.available,
            compute_capability="CPU",
            is_integrated=True
        )
        
        return [device]
    
    def select_device(self, device_id: int) -> None:
        """Select CPU device (only one available)."""
        if device_id != 0:
            raise ValueError(f"Invalid device ID: {device_id}")
        self.device_id = device_id
    
    def get_current_device(self) -> Optional[GPUDevice]:
        """Get current CPU device info."""
        devices = self.get_devices()
        return devices[0] if devices else None
    
    def allocate_buffer(self, size: int, dtype: np.dtype = np.float32) -> Any:
        """Allocate memory buffer."""
        # Just use numpy arrays for CPU
        buffer = np.zeros(size // dtype.itemsize, dtype=dtype)
        buffer_id = id(buffer)
        self._buffers[buffer_id] = buffer
        return buffer
    
    def free_buffer(self, buffer: Any) -> None:
        """Free memory buffer."""
        buffer_id = id(buffer)
        if buffer_id in self._buffers:
            del self._buffers[buffer_id]
    
    def copy_to_device(self, data: np.ndarray) -> Any:
        """Copy data (no-op for CPU)."""
        return data.copy()
    
    def copy_from_device(self, gpu_buffer: Any) -> np.ndarray:
        """Copy data (no-op for CPU)."""
        if isinstance(gpu_buffer, np.ndarray):
            return gpu_buffer.copy()
        return np.array(gpu_buffer)
    
    def synchronize(self) -> None:
        """Synchronize operations (no-op for CPU)."""
        pass
    
    def create_video_encoder(self, width: int, height: int, fps: float,
                           codec: str = 'h264', **kwargs) -> VideoEncoder:
        """Create software video encoder."""
        return CPUVideoEncoder(width, height, fps, codec)
    
    def create_video_decoder(self, **kwargs) -> VideoDecoder:
        """Create software video decoder."""
        return CPUVideoDecoder()
    
    def apply_video_filter(self, input_buffer: Any, filter_type: str,
                          **params) -> Any:
        """Apply video filter using CPU."""
        if not isinstance(input_buffer, np.ndarray):
            input_buffer = np.array(input_buffer)
        
        # Simple filter implementations
        if filter_type == 'blur':
            # Use OpenCV if available, otherwise simple implementation
            try:
                import cv2
                kernel_size = params.get('kernel_size', 5)
                return cv2.GaussianBlur(input_buffer, (kernel_size, kernel_size), 0)
            except ImportError:
                # Simple box blur
                from scipy.ndimage import uniform_filter
                return uniform_filter(input_buffer, size=params.get('kernel_size', 5))
        
        elif filter_type == 'sharpen':
            # Simple sharpening kernel
            kernel = np.array([[-1, -1, -1],
                              [-1,  9, -1],
                              [-1, -1, -1]])
            # Would apply convolution here
            return input_buffer
        
        return input_buffer
    
    def load_model(self, model_path: str, framework: str = 'pytorch') -> Any:
        """Load model for CPU inference."""
        if framework == 'pytorch':
            try:
                import torch
                model = torch.load(model_path, map_location='cpu')
                model.eval()
                return model
            except:
                return None
        elif framework == 'tensorflow':
            try:
                import tensorflow as tf
                model = tf.keras.models.load_model(model_path)
                return model
            except:
                return None
        elif framework == 'onnx':
            try:
                import onnxruntime as ort
                session = ort.InferenceSession(model_path)
                return session
            except:
                return None
        return None
    
    def run_inference(self, model: Any, input_data: Any) -> Any:
        """Run model inference on CPU."""
        if hasattr(model, 'forward'):
            # PyTorch model
            import torch
            with torch.no_grad():
                if not isinstance(input_data, torch.Tensor):
                    input_data = torch.from_numpy(input_data)
                output = model(input_data)
                return output.numpy()
        elif hasattr(model, 'predict'):
            # TensorFlow/Keras model
            return model.predict(input_data)
        elif hasattr(model, 'run'):
            # ONNX Runtime
            input_name = model.get_inputs()[0].name
            output = model.run(None, {input_name: input_data})
            return output[0]
        return None
    
    def get_memory_info(self) -> Dict[str, int]:
        """Get system memory usage."""
        memory = psutil.virtual_memory()
        
        # Calculate memory used by our buffers
        buffer_memory = sum(
            buf.nbytes if hasattr(buf, 'nbytes') else 0
            for buf in self._buffers.values()
        )
        
        return {
            'total': memory.total,
            'used': memory.used,
            'available': memory.available,
            'buffer_memory': buffer_memory
        }
    
    def get_utilization(self) -> Dict[str, float]:
        """Get CPU utilization."""
        # Get current process CPU usage
        process_cpu = self._process.cpu_percent(interval=0.1)
        
        # Get system CPU usage
        system_cpu = psutil.cpu_percent(interval=0.1, percpu=False)
        
        # Get memory usage
        memory = psutil.virtual_memory()
        
        # Get temperature if available
        temperature = 0.0
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                # Get CPU temperature
                for name, entries in temps.items():
                    if 'cpu' in name.lower():
                        temperature = entries[0].current
                        break
        except:
            pass
        
        return {
            'gpu': system_cpu,  # Report CPU usage as "GPU" usage
            'memory': memory.percent,
            'temperature': temperature,
            'process_cpu': process_cpu
        }
    
    def start_profiling(self) -> None:
        """Start CPU profiling."""
        self._profiling_start = time.time()
        self._profiling_data = {
            'start_cpu_percent': psutil.cpu_percent(interval=None),
            'start_memory': psutil.virtual_memory().used,
            'operations': []
        }
    
    def stop_profiling(self) -> Dict[str, Any]:
        """Stop profiling and return results."""
        if self._profiling_start is None:
            return {}
        
        total_time = time.time() - self._profiling_start
        end_cpu_percent = psutil.cpu_percent(interval=None)
        end_memory = psutil.virtual_memory().used
        
        results = {
            'total_time': total_time,
            'avg_cpu_percent': (self._profiling_data['start_cpu_percent'] + end_cpu_percent) / 2,
            'memory_delta': end_memory - self._profiling_data['start_memory'],
            'operations': self._profiling_data.get('operations', [])
        }
        
        self._profiling_start = None
        self._profiling_data = {}
        
        return results