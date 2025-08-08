"""GPU optimization utilities for macOS Metal Performance Shaders."""

import logging
import platform
import subprocess
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class MetalOptimizer:
    """Handles Metal Performance Shaders optimization for M4 Max."""

    def __init__(self):
        """Initialize Metal optimizer."""
        self.is_apple_silicon = self._detect_apple_silicon()
        self.gpu_info = self._get_gpu_info() if self.is_apple_silicon else None

    def _detect_apple_silicon(self) -> bool:
        """Detect if running on Apple Silicon."""
        if platform.system() != "Darwin":
            return False

        try:
            result = subprocess.run(["sysctl", "-n", "hw.optional.arm64"], capture_output=True, text=True)
            return result.stdout.strip() == "1"
        except Exception as e:
            logger.error(f"Error detecting Apple Silicon: {e}")
            return False

    def _get_gpu_info(self) -> Optional[Dict[str, Any]]:
        """Get GPU information on macOS."""
        try:
            # Get chip info
            chip_result = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True)
            chip_name = chip_result.stdout.strip()

            # Get GPU cores (approximate for M4 Max)
            # M4 Max typically has 40 GPU cores
            gpu_cores = 40 if "M4 Max" in chip_name else 32

            # Get unified memory
            mem_result = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True)
            total_memory_bytes = int(mem_result.stdout.strip())
            total_memory_gb = total_memory_bytes / (1024**3)

            return {
                "chip": chip_name,
                "gpu_cores": gpu_cores,
                "unified_memory_gb": total_memory_gb,
                "supports_metal": True,
                "metal_version": self._get_metal_version(),
            }
        except Exception as e:
            logger.error(f"Error getting GPU info: {e}")
            return None

    def _get_metal_version(self) -> str:
        """Get Metal version support."""
        # M4 Max supports Metal 3
        return "Metal 3"

    def optimize_for_video_processing(self) -> Dict[str, Any]:
        """Return optimization settings for video processing."""
        if not self.is_apple_silicon:
            return {"use_metal": False, "use_gpu": False, "optimization_level": "cpu"}

        return {
            "use_metal": True,
            "use_gpu": True,
            "optimization_level": "metal_performance_shaders",
            "settings": {
                "preferred_device": "gpu",
                "batch_size": 32,  # M4 Max can handle larger batches
                "precision": "mixed",  # Use mixed precision for performance
                "memory_growth": True,
                "gpu_memory_fraction": 0.8,  # Use 80% of unified memory
                "enable_mlcompute": True,  # Apple's ML Compute framework
                "enable_ane": True,  # Apple Neural Engine
            },
        }

    def get_tensorflow_metal_config(self) -> Dict[str, Any]:
        """Get TensorFlow Metal configuration."""
        if not self.is_apple_silicon:
            return {}

        return {
            "device": "GPU:0",
            "memory_growth": True,
            "precision_policy": "mixed_float16",
            "jit_compile": True,  # XLA compilation
        }

    def get_pytorch_metal_config(self) -> Dict[str, Any]:
        """Get PyTorch Metal configuration."""
        if not self.is_apple_silicon:
            return {"device": "cpu"}

        return {
            "device": "mps",  # Metal Performance Shaders
            "dtype": "float16",  # Use half precision
            "enable_flash_attention": True,
            "enable_mem_efficient_attention": True,
        }

    def benchmark_performance(self) -> Dict[str, float]:
        """Run basic performance benchmarks."""
        benchmarks = {}

        if self.is_apple_silicon:
            try:
                import time

                import numpy as np

                # Matrix multiplication benchmark
                size = 4096
                a = np.random.rand(size, size).astype(np.float32)
                b = np.random.rand(size, size).astype(np.float32)

                start = time.time()
                _ = np.dot(a, b)
                benchmarks["matrix_multiply_4k"] = time.time() - start

                logger.info(f"Matrix multiplication (4k x 4k): {benchmarks['matrix_multiply_4k']:.3f}s")

            except Exception as e:
                logger.error(f"Benchmark error: {e}")

        return benchmarks


# Global optimizer instance
metal_optimizer = MetalOptimizer()


def get_optimal_device():
    """Get the optimal device for computation."""
    if metal_optimizer.is_apple_silicon:
        return "mps"  # Metal Performance Shaders
    elif platform.system() == "Linux":
        # Check for CUDA
        try:
            subprocess.run(["nvidia-smi"], capture_output=True, check=True)
            return "cuda"
        except (subprocess.CalledProcessError, FileNotFoundError):
            return "cpu"
    else:
        return "cpu"