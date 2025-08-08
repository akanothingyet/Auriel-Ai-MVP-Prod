"""
GPU Video Acceleration Manager for Auriel AI
============================================

Provides GPU-accelerated video processing with intelligent CPU fallback.
Integrates with FFmpeg hardware acceleration, CUDA, and OpenCL where available.
"""

import logging
import time
import subprocess
import platform
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import json
import os

logger = logging.getLogger(__name__)


class AccelerationType(Enum):
    """Available hardware acceleration types."""
    NONE = "none"
    CUDA = "cuda" 
    NVENC = "nvenc"
    OPENCL = "opencl"
    VAAPI = "vaapi"  # Linux Intel/AMD
    VIDEOTOOLBOX = "videotoolbox"  # macOS
    QSV = "qsv"  # Intel Quick Sync


class GPUVendor(Enum):
    """GPU hardware vendors."""
    UNKNOWN = "unknown"
    NVIDIA = "nvidia"
    AMD = "amd"
    INTEL = "intel"
    APPLE = "apple"


@dataclass
class GPUInfo:
    """GPU hardware information."""
    vendor: GPUVendor
    name: str
    memory_mb: int
    compute_capability: Optional[str] = None
    driver_version: Optional[str] = None
    cuda_version: Optional[str] = None
    opencl_support: bool = False
    video_encode_support: bool = False
    video_decode_support: bool = False


@dataclass
class AccelerationCapabilities:
    """Hardware acceleration capabilities."""
    available_types: List[AccelerationType]
    preferred_type: AccelerationType
    video_codecs_supported: List[str]
    max_concurrent_encodes: int
    performance_multiplier: float  # Estimated speedup vs CPU


class GPUVideoAccelerator:
    """
    GPU acceleration manager for video processing.
    
    Provides:
    - Hardware detection and capability assessment
    - GPU-accelerated video encoding/decoding
    - Intelligent CPU fallback when GPU unavailable
    - Performance monitoring and optimization
    - Cross-platform compatibility (Windows, macOS, Linux)
    """
    
    def __init__(self):
        """Initialize GPU video accelerator."""
        self.platform = platform.system().lower()
        self.gpu_info: List[GPUInfo] = []
        self.capabilities: Optional[AccelerationCapabilities] = None
        self.ffmpeg_path = self._find_ffmpeg()
        
        # Performance tracking
        self.performance_metrics = {
            'gpu_utilization': 0.0,
            'memory_usage': 0.0,
            'encode_times': [],
            'decode_times': [],
            'gpu_vs_cpu_speedup': 1.0,
            'successful_gpu_operations': 0,
            'failed_gpu_operations': 0
        }
        
        # Initialize hardware detection
        self._detect_hardware()
        self._assess_capabilities()
        
        logger.info(f"GPU Video Accelerator initialized on {self.platform}")
        logger.info(f"Detected {len(self.gpu_info)} GPU(s)")
        if self.capabilities:
            logger.info(f"Preferred acceleration: {self.capabilities.preferred_type.value}")
    
    def _find_ffmpeg(self) -> Optional[str]:
        """Find FFmpeg executable path."""
        try:
            result = subprocess.run(['which', 'ffmpeg'], capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.strip()
        except:
            pass
        
        # Try common paths
        common_paths = [
            '/usr/bin/ffmpeg',
            '/usr/local/bin/ffmpeg',
            '/opt/homebrew/bin/ffmpeg',
            'C:\\Program Files\\ffmpeg\\bin\\ffmpeg.exe',
            'C:\\ffmpeg\\bin\\ffmpeg.exe'
        ]
        
        for path in common_paths:
            if os.path.exists(path):
                return path
        
        logger.warning("FFmpeg not found in common paths")
        return None
    
    def _detect_hardware(self):
        """Detect available GPU hardware."""
        self.gpu_info = []
        
        # NVIDIA GPU detection
        self._detect_nvidia_gpus()
        
        # AMD GPU detection
        self._detect_amd_gpus()
        
        # Intel GPU detection
        self._detect_intel_gpus()
        
        # Apple Silicon detection (macOS)
        if self.platform == 'darwin':
            self._detect_apple_silicon()
    
    def _detect_nvidia_gpus(self):
        """Detect NVIDIA GPUs using nvidia-smi."""
        try:
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv,noheader,nounits'],
                capture_output=True, text=True, timeout=5
            )
            
            if result.returncode == 0:
                for line in result.stdout.strip().split('\n'):
                    if line.strip():
                        parts = line.split(', ')
                        if len(parts) >= 3:
                            name = parts[0].strip()
                            memory_mb = int(parts[1].strip())
                            driver_version = parts[2].strip()
                            
                            # Check CUDA support
                            cuda_version = self._get_cuda_version()
                            
                            gpu = GPUInfo(
                                vendor=GPUVendor.NVIDIA,
                                name=name,
                                memory_mb=memory_mb,
                                driver_version=driver_version,
                                cuda_version=cuda_version,
                                video_encode_support=True,
                                video_decode_support=True
                            )
                            
                            self.gpu_info.append(gpu)
                            logger.info(f"Detected NVIDIA GPU: {name} ({memory_mb}MB)")
        
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            logger.debug(f"NVIDIA GPU detection failed: {e}")
    
    def _detect_amd_gpus(self):
        """Detect AMD GPUs."""
        try:
            if self.platform == 'linux':
                # Try rocm-smi for AMD GPUs on Linux
                result = subprocess.run(['rocm-smi', '--showproduct', '--showmeminfo'], 
                                      capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    # Parse AMD GPU info
                    gpu = GPUInfo(
                        vendor=GPUVendor.AMD,
                        name="AMD GPU",
                        memory_mb=4096,  # Placeholder
                        opencl_support=True,
                        video_encode_support=True,
                        video_decode_support=True
                    )
                    self.gpu_info.append(gpu)
                    logger.info("Detected AMD GPU")
            
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            logger.debug(f"AMD GPU detection failed: {e}")
    
    def _detect_intel_gpus(self):
        """Detect Intel integrated GPUs."""
        try:
            if self.platform in ['linux', 'windows']:
                # Intel GPUs often support Quick Sync Video
                gpu = GPUInfo(
                    vendor=GPUVendor.INTEL,
                    name="Intel Integrated Graphics",
                    memory_mb=2048,  # Shared system memory
                    video_encode_support=True,
                    video_decode_support=True
                )
                # Only add if we can verify Intel GPU exists
                # This is a simplified detection - real implementation would check hardware
                
        except Exception as e:
            logger.debug(f"Intel GPU detection failed: {e}")
    
    def _detect_apple_silicon(self):
        """Detect Apple Silicon GPUs (M1, M2, etc.)."""
        try:
            result = subprocess.run(['system_profiler', 'SPHardwareDataType'], 
                                  capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0 and ('Apple M1' in result.stdout or 'Apple M2' in result.stdout):
                gpu = GPUInfo(
                    vendor=GPUVendor.APPLE,
                    name="Apple Silicon GPU",
                    memory_mb=8192,  # Unified memory
                    video_encode_support=True,
                    video_decode_support=True
                )
                self.gpu_info.append(gpu)
                logger.info("Detected Apple Silicon GPU")
                
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            logger.debug(f"Apple Silicon detection failed: {e}")
    
    def _get_cuda_version(self) -> Optional[str]:
        """Get CUDA version if available."""
        try:
            result = subprocess.run(['nvcc', '--version'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'release' in line.lower():
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if part.lower() == 'release' and i + 1 < len(parts):
                                return parts[i + 1].rstrip(',')
        except:
            pass
        return None
    
    def _assess_capabilities(self):
        """Assess hardware acceleration capabilities."""
        if not self.gpu_info:
            logger.info("No GPU detected - using CPU-only processing")
            self.capabilities = AccelerationCapabilities(
                available_types=[AccelerationType.NONE],
                preferred_type=AccelerationType.NONE,
                video_codecs_supported=['h264', 'h265', 'vp9'],
                max_concurrent_encodes=1,
                performance_multiplier=1.0
            )
            return
        
        available_types = [AccelerationType.NONE]  # CPU always available
        video_codecs = ['h264']  # Basic support
        max_concurrent = 1
        performance_multiplier = 1.0
        preferred_type = AccelerationType.NONE
        
        # Check each GPU for capabilities
        for gpu in self.gpu_info:
            if gpu.vendor == GPUVendor.NVIDIA:
                if gpu.cuda_version:
                    available_types.extend([AccelerationType.CUDA, AccelerationType.NVENC])
                    preferred_type = AccelerationType.NVENC
                    performance_multiplier = 3.0  # Typical NVENC speedup
                    max_concurrent = 2
                    video_codecs.extend(['h265', 'av1'])
                    
            elif gpu.vendor == GPUVendor.INTEL:
                available_types.append(AccelerationType.QSV)
                if preferred_type == AccelerationType.NONE:
                    preferred_type = AccelerationType.QSV
                    performance_multiplier = 2.0
                video_codecs.append('h265')
                
            elif gpu.vendor == GPUVendor.APPLE:
                available_types.append(AccelerationType.VIDEOTOOLBOX)
                if preferred_type == AccelerationType.NONE:
                    preferred_type = AccelerationType.VIDEOTOOLBOX
                    performance_multiplier = 2.5
                video_codecs.extend(['h265', 'prores'])
                
            elif gpu.vendor == GPUVendor.AMD:
                if self.platform == 'linux':
                    available_types.append(AccelerationType.VAAPI)
                    if preferred_type == AccelerationType.NONE:
                        preferred_type = AccelerationType.VAAPI
                        performance_multiplier = 2.0
                
                if gpu.opencl_support:
                    available_types.append(AccelerationType.OPENCL)
        
        # Remove duplicates
        available_types = list(set(available_types))
        video_codecs = list(set(video_codecs))
        
        self.capabilities = AccelerationCapabilities(
            available_types=available_types,
            preferred_type=preferred_type,
            video_codecs_supported=video_codecs,
            max_concurrent_encodes=max_concurrent,
            performance_multiplier=performance_multiplier
        )
        
        logger.info(f"Hardware acceleration assessment complete:")
        logger.info(f"  Available types: {[t.value for t in available_types]}")
        logger.info(f"  Preferred: {preferred_type.value}")
        logger.info(f"  Performance multiplier: {performance_multiplier}x")
    
    def get_optimal_encoding_settings(self, 
                                    video_codec: str = 'h264',
                                    resolution: Tuple[int, int] = (1920, 1080),
                                    fps: float = 30.0,
                                    bitrate: Optional[str] = None) -> Dict[str, Any]:
        """
        Get optimal encoding settings for current hardware.
        
        Args:
            video_codec: Target video codec
            resolution: Target resolution (width, height)
            fps: Target frame rate
            bitrate: Target bitrate (optional)
            
        Returns:
            Dictionary of optimal encoding settings
        """
        if not self.capabilities:
            return self._get_cpu_encoding_settings(video_codec, resolution, fps, bitrate)
        
        settings = {
            'video_codec': video_codec,
            'resolution': resolution,
            'fps': fps,
            'acceleration_type': self.capabilities.preferred_type.value,
            'use_gpu': self.capabilities.preferred_type != AccelerationType.NONE
        }
        
        # Set codec-specific GPU settings
        if self.capabilities.preferred_type == AccelerationType.NVENC:
            settings.update(self._get_nvenc_settings(video_codec, resolution, fps, bitrate))
        elif self.capabilities.preferred_type == AccelerationType.QSV:
            settings.update(self._get_qsv_settings(video_codec, resolution, fps, bitrate))
        elif self.capabilities.preferred_type == AccelerationType.VIDEOTOOLBOX:
            settings.update(self._get_videotoolbox_settings(video_codec, resolution, fps, bitrate))
        elif self.capabilities.preferred_type == AccelerationType.VAAPI:
            settings.update(self._get_vaapi_settings(video_codec, resolution, fps, bitrate))
        else:
            settings.update(self._get_cpu_encoding_settings(video_codec, resolution, fps, bitrate))
        
        return settings
    
    def _get_nvenc_settings(self, codec: str, resolution: Tuple[int, int], fps: float, bitrate: Optional[str]) -> Dict[str, Any]:
        """Get NVIDIA NVENC encoding settings."""
        settings = {
            'encoder': f'{codec}_nvenc',
            'preset': 'p4',  # Balanced preset for NVENC
            'profile': 'high',
            'level': '4.1',
            'rc': 'vbr',  # Variable bitrate
            'cq': 23,  # Constant quality
            'gpu': 0,  # First GPU
            'surfaces': 32,  # Encoding surfaces
        }
        
        if bitrate:
            settings.update({
                'b:v': bitrate,
                'maxrate': bitrate,
                'bufsize': f"{int(bitrate.rstrip('kM')) * 2}{'k' if 'k' in bitrate else 'M'}"
            })
        
        # Resolution-specific optimizations
        width, height = resolution
        if width * height <= 1280 * 720:  # 720p or lower
            settings['preset'] = 'p6'  # Higher quality for lower resolution
        elif width * height >= 3840 * 2160:  # 4K or higher
            settings['preset'] = 'p1'  # Faster preset for 4K
        
        return settings
    
    def _get_qsv_settings(self, codec: str, resolution: Tuple[int, int], fps: float, bitrate: Optional[str]) -> Dict[str, Any]:
        """Get Intel Quick Sync Video encoding settings."""
        settings = {
            'encoder': f'{codec}_qsv',
            'preset': 'medium',
            'profile': 'high',
            'level': '4.1',
            'global_quality': 23,
            'look_ahead': 1,
            'look_ahead_depth': 40,
        }
        
        if bitrate:
            settings.update({
                'b:v': bitrate,
                'maxrate': bitrate,
                'bufsize': f"{int(bitrate.rstrip('kM')) * 2}{'k' if 'k' in bitrate else 'M'}"
            })
        
        return settings
    
    def _get_videotoolbox_settings(self, codec: str, resolution: Tuple[int, int], fps: float, bitrate: Optional[str]) -> Dict[str, Any]:
        """Get Apple VideoToolbox encoding settings."""
        settings = {
            'encoder': f'{codec}_videotoolbox',
            'profile:v': 'high',
            'level': '4.1',
            'allow_sw': 1,  # Allow software fallback
            'realtime': 0,  # Prioritize quality over realtime
        }
        
        if bitrate:
            settings.update({
                'b:v': bitrate,
                'maxrate': bitrate,
                'bufsize': f"{int(bitrate.rstrip('kM')) * 2}{'k' if 'k' in bitrate else 'M'}"
            })
        else:
            settings['q:v'] = 23  # Use quality-based encoding
        
        return settings
    
    def _get_vaapi_settings(self, codec: str, resolution: Tuple[int, int], fps: float, bitrate: Optional[str]) -> Dict[str, Any]:
        """Get VAAPI encoding settings for Linux."""
        settings = {
            'encoder': f'{codec}_vaapi',
            'profile': 'high',
            'level': '4.1',
            'quality': 23,
        }
        
        if bitrate:
            settings.update({
                'b:v': bitrate,
                'maxrate': bitrate,
                'bufsize': f"{int(bitrate.rstrip('kM')) * 2}{'k' if 'k' in bitrate else 'M'}"
            })
        
        return settings
    
    def _get_cpu_encoding_settings(self, codec: str, resolution: Tuple[int, int], fps: float, bitrate: Optional[str]) -> Dict[str, Any]:
        """Get CPU encoding settings as fallback."""
        settings = {
            'encoder': f'lib{codec}' if codec != 'h264' else 'libx264',
            'preset': 'medium',
            'profile': 'high',
            'level': '4.1',
            'crf': 23,
        }
        
        if bitrate:
            settings.update({
                'b:v': bitrate,
                'maxrate': bitrate,
                'bufsize': f"{int(bitrate.rstrip('kM')) * 2}{'k' if 'k' in bitrate else 'M'}"
            })
        
        # CPU-specific optimizations
        width, height = resolution
        if width * height >= 1920 * 1080:  # 1080p or higher
            settings['preset'] = 'fast'  # Faster preset for high resolution on CPU
        
        return settings
    
    def estimate_encoding_time(self, 
                             video_duration: float,
                             resolution: Tuple[int, int],
                             codec: str = 'h264') -> float:
        """
        Estimate encoding time for a video.
        
        Args:
            video_duration: Duration of video in seconds
            resolution: Video resolution (width, height)
            codec: Video codec
            
        Returns:
            Estimated encoding time in seconds
        """
        if not self.capabilities:
            base_time = video_duration * 2.0  # CPU fallback estimate
        else:
            base_time = video_duration / self.capabilities.performance_multiplier
        
        # Adjust for resolution
        width, height = resolution
        pixels = width * height
        
        if pixels >= 3840 * 2160:  # 4K
            base_time *= 3.0
        elif pixels >= 1920 * 1080:  # 1080p
            base_time *= 1.5
        elif pixels >= 1280 * 720:  # 720p
            base_time *= 1.0
        else:  # Lower resolution
            base_time *= 0.7
        
        # Adjust for codec complexity
        if codec in ['h265', 'hevc']:
            base_time *= 1.8
        elif codec == 'av1':
            base_time *= 3.0
        elif codec == 'vp9':
            base_time *= 2.2
        
        return max(base_time, 1.0)  # Minimum 1 second
    
    def monitor_gpu_usage(self) -> Dict[str, float]:
        """Monitor current GPU usage."""
        usage_stats = {
            'gpu_utilization': 0.0,
            'memory_used_mb': 0.0,
            'memory_total_mb': 0.0,
            'temperature_c': 0.0,
            'power_usage_w': 0.0
        }
        
        # NVIDIA GPU monitoring
        if any(gpu.vendor == GPUVendor.NVIDIA for gpu in self.gpu_info):
            try:
                result = subprocess.run([
                    'nvidia-smi', 
                    '--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw',
                    '--format=csv,noheader,nounits'
                ], capture_output=True, text=True, timeout=3)
                
                if result.returncode == 0:
                    line = result.stdout.strip().split('\n')[0]
                    parts = line.split(', ')
                    if len(parts) >= 5:
                        usage_stats.update({
                            'gpu_utilization': float(parts[0]),
                            'memory_used_mb': float(parts[1]),
                            'memory_total_mb': float(parts[2]),
                            'temperature_c': float(parts[3]),
                            'power_usage_w': float(parts[4])
                        })
            except:
                pass
        
        # Update performance metrics
        self.performance_metrics['gpu_utilization'] = usage_stats['gpu_utilization']
        self.performance_metrics['memory_usage'] = (
            usage_stats['memory_used_mb'] / usage_stats['memory_total_mb'] * 100 
            if usage_stats['memory_total_mb'] > 0 else 0
        )
        
        return usage_stats
    
    def benchmark_encoding_performance(self, test_duration: float = 10.0) -> Dict[str, float]:
        """
        Benchmark encoding performance for GPU vs CPU.
        
        Args:
            test_duration: Duration of test video in seconds
            
        Returns:
            Performance comparison metrics
        """
        logger.info("Starting encoding performance benchmark...")
        
        # Create test video (solid color)
        test_video_path = "/tmp/test_video.mp4"
        
        try:
            # Generate test video
            subprocess.run([
                'ffmpeg', '-f', 'lavfi', '-i', f'color=size=1920x1080:duration={test_duration}:rate=30:color=blue',
                '-c:v', 'libx264', '-preset', 'ultrafast', '-y', test_video_path
            ], capture_output=True, timeout=30)
            
            benchmark_results = {}
            
            # Benchmark GPU encoding (if available)
            if self.capabilities and self.capabilities.preferred_type != AccelerationType.NONE:
                gpu_settings = self.get_optimal_encoding_settings()
                gpu_start = time.time()
                
                try:
                    subprocess.run([
                        'ffmpeg', '-i', test_video_path, '-c:v', gpu_settings['encoder'],
                        '-y', '/tmp/test_gpu_output.mp4'
                    ], capture_output=True, timeout=60)
                    
                    gpu_time = time.time() - gpu_start
                    benchmark_results['gpu_encoding_time'] = gpu_time
                    
                    # Clean up
                    if os.path.exists('/tmp/test_gpu_output.mp4'):
                        os.remove('/tmp/test_gpu_output.mp4')
                        
                except:
                    benchmark_results['gpu_encoding_time'] = float('inf')
            
            # Benchmark CPU encoding
            cpu_start = time.time()
            
            try:
                subprocess.run([
                    'ffmpeg', '-i', test_video_path, '-c:v', 'libx264', '-preset', 'medium',
                    '-y', '/tmp/test_cpu_output.mp4'
                ], capture_output=True, timeout=120)
                
                cpu_time = time.time() - cpu_start
                benchmark_results['cpu_encoding_time'] = cpu_time
                
                # Clean up
                if os.path.exists('/tmp/test_cpu_output.mp4'):
                    os.remove('/tmp/test_cpu_output.mp4')
                    
            except:
                benchmark_results['cpu_encoding_time'] = float('inf')
            
            # Calculate speedup
            if 'gpu_encoding_time' in benchmark_results and 'cpu_encoding_time' in benchmark_results:
                if benchmark_results['gpu_encoding_time'] > 0:
                    speedup = benchmark_results['cpu_encoding_time'] / benchmark_results['gpu_encoding_time']
                    benchmark_results['gpu_speedup'] = speedup
                    self.performance_metrics['gpu_vs_cpu_speedup'] = speedup
                    
                    logger.info(f"Benchmark complete: GPU is {speedup:.1f}x faster than CPU")
            
            return benchmark_results
            
        except Exception as e:
            logger.error(f"Benchmark failed: {e}")
            return {'error': str(e)}
            
        finally:
            # Clean up test files
            for path in [test_video_path, '/tmp/test_gpu_output.mp4', '/tmp/test_cpu_output.mp4']:
                if os.path.exists(path):
                    try:
                        os.remove(path)
                    except:
                        pass
    
    def get_acceleration_status(self) -> Dict[str, Any]:
        """Get comprehensive status of hardware acceleration."""
        status = {
            'hardware_acceleration_available': len(self.gpu_info) > 0,
            'gpu_count': len(self.gpu_info),
            'gpus': [],
            'capabilities': None,
            'performance_metrics': self.performance_metrics,
            'platform': self.platform,
            'ffmpeg_available': self.ffmpeg_path is not None
        }
        
        # Add GPU information
        for gpu in self.gpu_info:
            status['gpus'].append({
                'vendor': gpu.vendor.value,
                'name': gpu.name,
                'memory_mb': gpu.memory_mb,
                'driver_version': gpu.driver_version,
                'cuda_version': gpu.cuda_version,
                'video_encode_support': gpu.video_encode_support,
                'video_decode_support': gpu.video_decode_support
            })
        
        # Add capabilities
        if self.capabilities:
            status['capabilities'] = {
                'available_types': [t.value for t in self.capabilities.available_types],
                'preferred_type': self.capabilities.preferred_type.value,
                'video_codecs_supported': self.capabilities.video_codecs_supported,
                'max_concurrent_encodes': self.capabilities.max_concurrent_encodes,
                'performance_multiplier': self.capabilities.performance_multiplier
            }
        
        return status
    
    def update_performance_metrics(self, operation_type: str, execution_time: float, success: bool):
        """Update performance metrics after an operation."""
        if operation_type == 'encode':
            self.performance_metrics['encode_times'].append(execution_time)
            # Keep only last 100 measurements
            if len(self.performance_metrics['encode_times']) > 100:
                self.performance_metrics['encode_times'].pop(0)
        
        elif operation_type == 'decode':
            self.performance_metrics['decode_times'].append(execution_time)
            if len(self.performance_metrics['decode_times']) > 100:
                self.performance_metrics['decode_times'].pop(0)
        
        if success:
            self.performance_metrics['successful_gpu_operations'] += 1
        else:
            self.performance_metrics['failed_gpu_operations'] += 1


# Global accelerator instance
_accelerator_instance = None

def get_gpu_video_accelerator() -> GPUVideoAccelerator:
    """Get the global GPU video accelerator instance."""
    global _accelerator_instance
    if _accelerator_instance is None:
        _accelerator_instance = GPUVideoAccelerator()
    return _accelerator_instance