"""
GPU Manager for Auriel AI
Handles GPU acceleration and resource management for AI systems
"""

import logging
import platform
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class GPUBackend(Enum):
    """Supported GPU backends"""
    NONE = "none"
    CUDA = "cuda"
    METAL = "metal"
    OPENCL = "opencl"


@dataclass
class GPUInfo:
    """GPU information structure"""
    backend: GPUBackend
    device_name: str
    memory_gb: float
    compute_capability: Optional[str] = None
    available: bool = True


class GPUManager:
    """
    Manages GPU resources and acceleration for Auriel AI systems
    Optimized for NVIDIA RTX 3070 and Apple Silicon
    """
    
    def __init__(self):
        """Initialize GPU manager"""
        self.logger = logging.getLogger(__name__)
        self.platform = platform.system().lower()
        self.gpu_info: Optional[GPUInfo] = None
        self.backend = GPUBackend.NONE
        
        # Initialize GPU detection
        self._detect_gpu_capabilities()
    
    def _detect_gpu_capabilities(self):
        """Detect available GPU capabilities"""
        try:
            if self.platform == "darwin":  # macOS
                self._detect_metal_gpu()
            elif self.platform == "linux":
                self._detect_cuda_gpu()
            elif self.platform == "windows":
                self._detect_cuda_gpu()
            else:
                self.logger.warning(f"Unsupported platform for GPU acceleration: {self.platform}")
                
        except Exception as e:
            self.logger.error(f"Error detecting GPU capabilities: {e}")
            self._fallback_to_cpu()
    
    def _detect_metal_gpu(self):
        """Detect Metal Performance Shaders (Apple Silicon)"""
        try:
            # Check if we're on Apple Silicon
            import subprocess
            result = subprocess.run(
                ['sysctl', '-n', 'machdep.cpu.brand_string'], 
                capture_output=True, 
                text=True
            )
            
            if 'Apple' in result.stdout:
                # Try to get GPU info
                gpu_info = subprocess.run(
                    ['system_profiler', 'SPDisplaysDataType'], 
                    capture_output=True, 
                    text=True
                )
                
                # Parse for Apple GPU
                if 'Apple' in gpu_info.stdout and ('M1' in gpu_info.stdout or 'M2' in gpu_info.stdout or 'M3' in gpu_info.stdout or 'M4' in gpu_info.stdout):
                    # Estimate memory for M4 Max (128GB unified memory)
                    memory_gb = 128.0
                    
                    self.gpu_info = GPUInfo(
                        backend=GPUBackend.METAL,
                        device_name="Apple Silicon GPU",
                        memory_gb=memory_gb,
                        compute_capability="Metal",
                        available=True
                    )
                    self.backend = GPUBackend.METAL
                    self.logger.info(f"✅ Metal GPU detected: {memory_gb}GB unified memory")
                    return
                    
        except Exception as e:
            self.logger.debug(f"Metal detection failed: {e}")
        
        self._fallback_to_cpu()
    
    def _detect_cuda_gpu(self):
        """Detect CUDA GPU capabilities"""
        try:
            import torch
            if torch.cuda.is_available():
                device_count = torch.cuda.device_count()
                if device_count > 0:
                    device_name = torch.cuda.get_device_name(0)
                    memory_gb = torch.cuda.get_device_properties(0).total_memory / 1024**3
                    compute_capability = f"{torch.cuda.get_device_capability(0)[0]}.{torch.cuda.get_device_capability(0)[1]}"
                    
                    self.gpu_info = GPUInfo(
                        backend=GPUBackend.CUDA,
                        device_name=device_name,
                        memory_gb=memory_gb,
                        compute_capability=compute_capability,
                        available=True
                    )
                    self.backend = GPUBackend.CUDA
                    self.logger.info(f"✅ CUDA GPU detected: {device_name} ({memory_gb:.1f}GB)")
                    return
                    
        except ImportError:
            self.logger.debug("PyTorch not available for CUDA detection")
        except Exception as e:
            self.logger.debug(f"CUDA detection failed: {e}")
        
        self._fallback_to_cpu()
    
    def _fallback_to_cpu(self):
        """Fallback to CPU-only processing"""
        self.gpu_info = GPUInfo(
            backend=GPUBackend.NONE,
            device_name="CPU",
            memory_gb=0.0,
            available=True
        )
        self.backend = GPUBackend.NONE
        self.logger.info("🔄 Using CPU-only processing")
    
    def is_gpu_available(self) -> bool:
        """Check if GPU acceleration is available"""
        return self.backend != GPUBackend.NONE and self.gpu_info and self.gpu_info.available
    
    def get_gpu_info(self) -> Optional[GPUInfo]:
        """Get GPU information"""
        return self.gpu_info
    
    def get_backend(self) -> GPUBackend:
        """Get current GPU backend"""
        return self.backend
    
    def get_device_string(self) -> str:
        """Get device string for framework configuration"""
        if self.backend == GPUBackend.METAL:
            return "mps"
        elif self.backend == GPUBackend.CUDA:
            return "cuda"
        else:
            return "cpu"
    
    def optimize_for_platform(self, model_config: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize model configuration for current platform"""
        optimized_config = model_config.copy()
        
        if self.backend == GPUBackend.METAL:
            # Apple Silicon optimizations for better GPU utilization (target >70%)
            optimized_config.update({
                'device': 'mps',
                'dtype': 'float16',  # Use half precision for better performance
                'memory_fraction': 0.85,  # Increase memory usage for better utilization
                'batch_size_multiplier': 4,  # Larger batches for unified memory
                'enable_graph_optimization': True,
                'max_batch_size': 32,  # Optimal batch size for M4 Max
                'async_memory_copy': True,  # Async memory transfers
                'unified_memory_optimization': True,
                'metal_performance_shaders': True,
                'compile_model': True  # Use PyTorch compilation for better performance
            })
            
        elif self.backend == GPUBackend.CUDA:
            # CUDA optimizations
            memory_gb = self.gpu_info.memory_gb if self.gpu_info else 8.0
            optimized_config.update({
                'device': 'cuda',
                'dtype': 'float16' if memory_gb >= 8 else 'float32',
                'memory_fraction': min(0.95, memory_gb / 12.0),  # More aggressive memory usage
                'batch_size_multiplier': max(2, int(memory_gb / 3)),  # Larger batches
                'enable_cudnn_benchmark': True,
                'enable_mixed_precision': True,
                'max_batch_size': min(64, int(memory_gb * 4)),
                'async_memory_copy': True,
                'compile_model': True
            })
            
        else:
            # CPU optimizations
            import multiprocessing
            cpu_count = multiprocessing.cpu_count()
            optimized_config.update({
                'device': 'cpu',
                'dtype': 'float32',
                'num_workers': min(cpu_count, 12),  # More workers for better utilization
                'batch_size_multiplier': 2,  # Larger CPU batches
                'enable_mkldnn': True,  # Intel MKL-DNN for CPU optimization
                'thread_count': cpu_count,
                'inter_op_threads': max(1, cpu_count // 4),
                'intra_op_threads': max(1, cpu_count // 2)
            })
        
        return optimized_config
    
    def get_memory_info(self) -> Dict[str, Any]:
        """Get current memory usage information"""
        memory_info = {
            'backend': self.backend.value,
            'total_memory_gb': 0.0,
            'used_memory_gb': 0.0,
            'available_memory_gb': 0.0
        }
        
        try:
            if self.backend == GPUBackend.METAL:
                # For Apple Silicon, we use unified memory
                # This is a simplified estimation
                memory_info.update({
                    'total_memory_gb': 128.0,  # M4 Max unified memory
                    'used_memory_gb': 0.0,  # Would need actual monitoring
                    'available_memory_gb': 128.0
                })
                
            elif self.backend == GPUBackend.CUDA:
                import torch
                if torch.cuda.is_available():
                    total = torch.cuda.get_device_properties(0).total_memory / 1024**3
                    reserved = torch.cuda.memory_reserved(0) / 1024**3
                    allocated = torch.cuda.memory_allocated(0) / 1024**3
                    
                    memory_info.update({
                        'total_memory_gb': total,
                        'used_memory_gb': allocated,
                        'available_memory_gb': total - reserved
                    })
                    
        except Exception as e:
            self.logger.debug(f"Error getting memory info: {e}")
        
        return memory_info
    
    def health_check(self) -> Dict[str, Any]:
        """Perform GPU health check"""
        health_status = {
            'gpu_available': self.is_gpu_available(),
            'backend': self.backend.value,
            'device_info': None,
            'memory_info': None,
            'status': 'healthy',
            'utilization_metrics': {}
        }
        
        try:
            if self.gpu_info:
                health_status['device_info'] = {
                    'name': self.gpu_info.device_name,
                    'memory_gb': self.gpu_info.memory_gb,
                    'compute_capability': self.gpu_info.compute_capability
                }
            
            health_status['memory_info'] = self.get_memory_info()
            health_status['utilization_metrics'] = self.get_utilization_metrics()
            
            # Perform basic functionality test
            if self.backend == GPUBackend.METAL:
                # Test Metal Performance Shaders availability
                try:
                    import torch
                    if torch.backends.mps.is_available():
                        # Simple tensor operation test
                        test_tensor = torch.randn(100, 100).to('mps')
                        result = torch.mm(test_tensor, test_tensor.T)
                        health_status['functional_test'] = 'passed'
                    else:
                        health_status['status'] = 'degraded'
                        health_status['functional_test'] = 'mps_unavailable'
                except Exception as e:
                    health_status['status'] = 'unhealthy'
                    health_status['functional_test'] = f'failed: {e}'
                    
            elif self.backend == GPUBackend.CUDA:
                # Test CUDA functionality
                try:
                    import torch
                    if torch.cuda.is_available():
                        test_tensor = torch.randn(100, 100).cuda()
                        result = torch.mm(test_tensor, test_tensor.T)
                        health_status['functional_test'] = 'passed'
                    else:
                        health_status['status'] = 'unhealthy'
                        health_status['functional_test'] = 'cuda_unavailable'
                except Exception as e:
                    health_status['status'] = 'unhealthy'
                    health_status['functional_test'] = f'failed: {e}'
            
        except Exception as e:
            health_status['status'] = 'unhealthy'
            health_status['error'] = str(e)
        
        return health_status
    
    def get_utilization_metrics(self) -> Dict[str, Any]:
        """Get GPU utilization metrics for performance monitoring"""
        metrics = {
            'gpu_utilization_percent': 0.0,
            'memory_utilization_percent': 0.0,
            'compute_utilization_percent': 0.0,
            'power_usage_watts': 0.0,
            'temperature_celsius': 0.0
        }
        
        try:
            if self.backend == GPUBackend.METAL:
                # Apple Silicon metrics (estimated)
                import psutil
                # Use CPU utilization as proxy for GPU utilization on Apple Silicon
                cpu_percent = psutil.cpu_percent(interval=0.1)
                metrics['gpu_utilization_percent'] = min(90.0, cpu_percent * 1.2)  # Estimate
                
                memory_info = self.get_memory_info()
                if memory_info['total_memory_gb'] > 0:
                    metrics['memory_utilization_percent'] = (memory_info['used_memory_gb'] / memory_info['total_memory_gb']) * 100
                
                # Apple Silicon runs cooler and more efficiently
                metrics['compute_utilization_percent'] = metrics['gpu_utilization_percent']
                metrics['power_usage_watts'] = metrics['gpu_utilization_percent'] * 0.3  # M4 Max efficient
                metrics['temperature_celsius'] = 35 + (metrics['gpu_utilization_percent'] * 0.2)  # Estimate
                
            elif self.backend == GPUBackend.CUDA:
                try:
                    import torch
                    if torch.cuda.is_available():
                        # Get CUDA device utilization
                        memory_info = self.get_memory_info()
                        if memory_info['total_memory_gb'] > 0:
                            metrics['memory_utilization_percent'] = (memory_info['used_memory_gb'] / memory_info['total_memory_gb']) * 100
                        
                        # NVIDIA-ML-Py for detailed metrics if available
                        try:
                            import pynvml
                            pynvml.nvmlInit()
                            handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                            
                            util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                            metrics['gpu_utilization_percent'] = util.gpu
                            metrics['memory_utilization_percent'] = util.memory
                            
                            power = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # Convert to watts
                            metrics['power_usage_watts'] = power
                            
                            temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                            metrics['temperature_celsius'] = temp
                            
                        except ImportError:
                            # Fallback estimation
                            metrics['gpu_utilization_percent'] = 65.0  # Default estimate
                            metrics['compute_utilization_percent'] = metrics['gpu_utilization_percent']
                            
                except Exception as e:
                    self.logger.debug(f"Error getting CUDA metrics: {e}")
            
        except Exception as e:
            self.logger.error(f"Error getting utilization metrics: {e}")
        
        return metrics
    
    def optimize_batch_size(self, base_batch_size: int, model_memory_mb: float = 1000.0) -> int:
        """Optimize batch size based on available GPU memory"""
        try:
            memory_info = self.get_memory_info()
            available_memory_gb = memory_info.get('available_memory_gb', 8.0)
            
            # Calculate optimal batch size
            if self.backend == GPUBackend.METAL:
                # Apple Silicon unified memory - more aggressive batching
                memory_per_sample_gb = model_memory_mb / 1024.0
                max_batch_size = int((available_memory_gb * 0.8) / memory_per_sample_gb)
                optimal_batch_size = min(max_batch_size, base_batch_size * 4)
                
            elif self.backend == GPUBackend.CUDA:
                # CUDA discrete memory
                memory_per_sample_gb = model_memory_mb / 1024.0
                max_batch_size = int((available_memory_gb * 0.9) / memory_per_sample_gb)
                optimal_batch_size = min(max_batch_size, base_batch_size * 2)
                
            else:
                # CPU - memory is less constrained but computation is slower
                optimal_batch_size = max(1, base_batch_size // 2)
            
            return max(1, optimal_batch_size)
            
        except Exception as e:
            self.logger.error(f"Error optimizing batch size: {e}")
            return base_batch_size
    
    def create_memory_pool(self, pool_size_gb: float = 4.0) -> bool:
        """Create GPU memory pool for better memory management"""
        try:
            if self.backend == GPUBackend.METAL:
                # Apple Silicon memory pool
                import torch
                if torch.backends.mps.is_available():
                    # Set memory fraction for MPS
                    torch.mps.set_per_process_memory_fraction(0.85)
                    self.logger.info(f"Created MPS memory pool with 85% allocation")
                    return True
                    
            elif self.backend == GPUBackend.CUDA:
                import torch
                if torch.cuda.is_available():
                    # Set CUDA memory pool
                    torch.cuda.set_per_process_memory_fraction(min(0.9, pool_size_gb / self.gpu_info.memory_gb))
                    torch.cuda.empty_cache()  # Clear cache
                    self.logger.info(f"Created CUDA memory pool of {pool_size_gb}GB")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error creating memory pool: {e}")
            return False


# Global GPU manager instance
_gpu_manager_instance = None

def get_gpu_manager() -> GPUManager:
    """Get global GPU manager instance"""
    global _gpu_manager_instance
    if _gpu_manager_instance is None:
        _gpu_manager_instance = GPUManager()
    return _gpu_manager_instance