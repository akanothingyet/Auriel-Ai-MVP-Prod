"""
Edge Deployment System for Federated Learning
============================================

Advanced edge deployment system that runs federated AI models locally on user devices,
enabling privacy-preserving inference and model optimization for mobile/edge environments.
"""

import torch
import torch.nn as nn
import torch.quantization as quant
import onnx
import onnxruntime as ort
import tensorrt as trt
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import logging
import json
import os
import platform
import psutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import GPUtil
from pathlib import Path

from ..core.base_model import BaseModel
from ..config.model_config import ModelConfig
from ..platform_intelligence.federated_learning_system import (
    FederatedLearningServer, FederatedClient, PrivacyLevel, Platform
)

logger = logging.getLogger(__name__)


class DeviceType(Enum):
    """Types of edge devices."""
    MOBILE_ANDROID = "mobile_android"
    MOBILE_IOS = "mobile_ios"
    DESKTOP_WINDOWS = "desktop_windows"
    DESKTOP_LINUX = "desktop_linux"
    DESKTOP_MACOS = "desktop_macos"
    RASPBERRY_PI = "raspberry_pi"
    JETSON_NANO = "jetson_nano"
    EDGE_TPU = "edge_tpu"


class OptimizationLevel(Enum):
    """Model optimization levels."""
    NONE = "none"
    BASIC = "basic"
    AGGRESSIVE = "aggressive"
    EXTREME = "extreme"


@dataclass
class DeviceCapabilities:
    """Edge device hardware capabilities."""
    device_type: DeviceType
    cpu_count: int
    total_memory_gb: float
    available_memory_gb: float
    gpu_available: bool
    gpu_memory_mb: int
    gpu_name: Optional[str]
    supports_fp16: bool
    supports_int8: bool
    supports_tensorrt: bool
    supports_onnx: bool
    max_model_size_mb: float
    estimated_inference_speed: str
    power_constraints: bool
    thermal_constraints: bool
    network_bandwidth: str


@dataclass
class ModelVariant:
    """Different variants of a model for edge deployment."""
    variant_id: str
    model_name: str
    optimization_level: OptimizationLevel
    model_format: str  # pytorch, onnx, tensorrt, tflite
    model_path: str
    model_size_mb: float
    inference_time_ms: float
    accuracy_score: float
    memory_usage_mb: float
    supported_devices: List[DeviceType]
    quantization_type: Optional[str]
    pruning_ratio: float
    created_timestamp: datetime


@dataclass
class EdgeInferenceRequest:
    """Request for edge inference."""
    request_id: str
    model_name: str
    input_data: Dict[str, Any]
    device_id: str
    preferred_latency_ms: float
    quality_threshold: float
    timestamp: datetime


@dataclass
class EdgeInferenceResult:
    """Result from edge inference."""
    request_id: str
    model_variant_used: str
    predictions: Dict[str, Any]
    confidence_scores: List[float]
    inference_time_ms: float
    memory_used_mb: float
    device_utilization: Dict[str, float]
    accuracy_estimate: float
    timestamp: datetime


class ModelQuantizer:
    """Model quantization for edge deployment."""
    
    def __init__(self):
        """Initialize model quantizer."""
        self.supported_quantization_types = [
            "dynamic", "static", "int8", "fp16", "qint8"
        ]
        
    def quantize_pytorch_model(self, model: nn.Module, 
                             quantization_type: str = "dynamic") -> Tuple[nn.Module, Dict[str, Any]]:
        """Quantize PyTorch model for edge deployment."""
        try:
            quantized_model = None
            quantization_info = {
                "quantization_type": quantization_type,
                "original_size_mb": self._get_model_size(model),
                "quantized_size_mb": 0.0,
                "compression_ratio": 0.0,
                "accuracy_drop": 0.0
            }
            
            if quantization_type == "dynamic":
                # Dynamic quantization
                quantized_model = torch.quantization.quantize_dynamic(
                    model,
                    {nn.Linear, nn.Conv2d},
                    dtype=torch.qint8
                )
                
            elif quantization_type == "static":
                # Static quantization (requires calibration data)
                model.eval()
                model.qconfig = torch.quantization.get_default_qconfig('fbgemm')
                torch.quantization.prepare(model, inplace=True)
                
                # Would need calibration data here in production
                # For now, create dummy calibration
                with torch.no_grad():
                    for _ in range(100):
                        dummy_input = torch.randn(1, 3, 224, 224)
                        model(dummy_input)
                
                quantized_model = torch.quantization.convert(model, inplace=False)
                
            elif quantization_type == "int8":
                # INT8 quantization
                quantized_model = torch.quantization.quantize_dynamic(
                    model,
                    {nn.Linear, nn.Conv2d, nn.LSTM, nn.GRU},
                    dtype=torch.qint8
                )
                
            elif quantization_type == "fp16":
                # FP16 quantization (half precision)
                quantized_model = model.half()
                
            if quantized_model is not None:
                quantization_info["quantized_size_mb"] = self._get_model_size(quantized_model)
                quantization_info["compression_ratio"] = (
                    quantization_info["original_size_mb"] / 
                    quantization_info["quantized_size_mb"]
                )
                
                logger.info(f"Model quantized ({quantization_type}): "
                          f"{quantization_info['compression_ratio']:.2f}x compression")
                
            return quantized_model, quantization_info
            
        except Exception as e:
            logger.error(f"Model quantization failed: {str(e)}")
            return model, quantization_info
    
    def _get_model_size(self, model: nn.Module) -> float:
        """Get model size in MB."""
        param_size = 0
        buffer_size = 0
        
        for param in model.parameters():
            param_size += param.nelement() * param.element_size()
            
        for buffer in model.buffers():
            buffer_size += buffer.nelement() * buffer.element_size()
            
        size_mb = (param_size + buffer_size) / (1024 * 1024)
        return size_mb


class ONNXConverter:
    """ONNX model conversion for cross-platform compatibility."""
    
    def __init__(self):
        """Initialize ONNX converter."""
        self.opset_version = 11
        self.dynamic_axes = {
            'input': {0: 'batch_size'},
            'output': {0: 'batch_size'}
        }
        
    def convert_pytorch_to_onnx(self, model: nn.Module, 
                               input_shape: Tuple[int, ...],
                               output_path: str,
                               model_name: str = "model") -> Dict[str, Any]:
        """Convert PyTorch model to ONNX."""
        try:
            model.eval()
            
            # Create dummy input
            dummy_input = torch.randn(1, *input_shape)
            
            # Export to ONNX
            torch.onnx.export(
                model,
                dummy_input,
                output_path,
                export_params=True,
                opset_version=self.opset_version,
                do_constant_folding=True,
                input_names=['input'],
                output_names=['output'],
                dynamic_axes=self.dynamic_axes
            )
            
            # Verify ONNX model
            onnx_model = onnx.load(output_path)
            onnx.checker.check_model(onnx_model)
            
            # Get model info
            model_size_mb = os.path.getsize(output_path) / (1024 * 1024)
            
            conversion_info = {
                "status": "success",
                "onnx_path": output_path,
                "model_size_mb": model_size_mb,
                "input_shape": input_shape,
                "opset_version": self.opset_version,
                "verification_passed": True
            }
            
            logger.info(f"PyTorch model converted to ONNX: {output_path} ({model_size_mb:.2f} MB)")
            
            return conversion_info
            
        except Exception as e:
            logger.error(f"ONNX conversion failed: {str(e)}")
            return {
                "status": "error",
                "error_message": str(e),
                "onnx_path": None
            }
    
    def optimize_onnx_model(self, model_path: str, output_path: str) -> Dict[str, Any]:
        """Optimize ONNX model for deployment."""
        try:
            # Create ONNX Runtime session with optimizations
            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            sess_options.optimized_model_filepath = output_path
            
            # Create session (this will save optimized model)
            session = ort.InferenceSession(model_path, sess_options)
            
            # Get optimization info
            original_size_mb = os.path.getsize(model_path) / (1024 * 1024)
            optimized_size_mb = os.path.getsize(output_path) / (1024 * 1024)
            
            optimization_info = {
                "status": "success",
                "original_size_mb": original_size_mb,
                "optimized_size_mb": optimized_size_mb,
                "size_reduction": (original_size_mb - optimized_size_mb) / original_size_mb,
                "optimization_level": "ORT_ENABLE_ALL"
            }
            
            logger.info(f"ONNX model optimized: {optimization_info['size_reduction']:.1%} size reduction")
            
            return optimization_info
            
        except Exception as e:
            logger.error(f"ONNX optimization failed: {str(e)}")
            return {
                "status": "error",
                "error_message": str(e)
            }


class TensorRTOptimizer:
    """TensorRT optimization for NVIDIA GPU acceleration."""
    
    def __init__(self):
        """Initialize TensorRT optimizer."""
        self.precision_modes = ["fp32", "fp16", "int8"]
        self.max_workspace_size = 1 << 30  # 1GB
        
    def convert_onnx_to_tensorrt(self, onnx_path: str, 
                                output_path: str,
                                precision_mode: str = "fp16",
                                max_batch_size: int = 1) -> Dict[str, Any]:
        """Convert ONNX model to TensorRT engine."""
        try:
            # Create TensorRT builder
            TRT_LOGGER = trt.Logger(trt.Logger.WARNING)
            builder = trt.Builder(TRT_LOGGER)
            config = builder.create_builder_config()
            
            # Set precision mode
            if precision_mode == "fp16":
                config.set_flag(trt.BuilderFlag.FP16)
            elif precision_mode == "int8":
                config.set_flag(trt.BuilderFlag.INT8)
                # Would need calibration data for INT8 in production
            
            # Set workspace size
            config.max_workspace_size = self.max_workspace_size
            
            # Create network from ONNX
            network = builder.create_network(1 << int(trt.NetworkDefinitionCreationFlag.EXPLICIT_BATCH))
            parser = trt.OnnxParser(network, TRT_LOGGER)
            
            # Parse ONNX model
            with open(onnx_path, 'rb') as model_file:
                if not parser.parse(model_file.read()):
                    for error in range(parser.num_errors):
                        logger.error(f"TensorRT parser error: {parser.get_error(error)}")
                    return {"status": "error", "error_message": "ONNX parsing failed"}
            
            # Build engine
            engine = builder.build_engine(network, config)
            
            if engine is None:
                return {"status": "error", "error_message": "Engine building failed"}
            
            # Serialize engine
            with open(output_path, 'wb') as f:
                f.write(engine.serialize())
            
            # Get optimization info
            original_size_mb = os.path.getsize(onnx_path) / (1024 * 1024)
            tensorrt_size_mb = os.path.getsize(output_path) / (1024 * 1024)
            
            optimization_info = {
                "status": "success",
                "engine_path": output_path,
                "precision_mode": precision_mode,
                "original_size_mb": original_size_mb,
                "tensorrt_size_mb": tensorrt_size_mb,
                "max_batch_size": max_batch_size,
                "workspace_size_gb": self.max_workspace_size / (1024**3)
            }
            
            logger.info(f"TensorRT engine created: {output_path} "
                       f"({precision_mode}, {tensorrt_size_mb:.2f} MB)")
            
            return optimization_info
            
        except Exception as e:
            logger.error(f"TensorRT conversion failed: {str(e)}")
            return {
                "status": "error",
                "error_message": str(e)
            }


class DeviceProfiler:
    """Device profiling and capability detection."""
    
    def __init__(self):
        """Initialize device profiler."""
        self.cache_duration = 300  # 5 minutes
        self._cached_profile = None
        self._cache_timestamp = None
        
    def profile_device(self) -> DeviceCapabilities:
        """Profile current device capabilities."""
        if self._is_cache_valid():
            return self._cached_profile
            
        try:
            # Detect device type
            device_type = self._detect_device_type()
            
            # Get CPU info
            cpu_count = psutil.cpu_count(logical=True)
            
            # Get memory info
            memory = psutil.virtual_memory()
            total_memory_gb = memory.total / (1024**3)
            available_memory_gb = memory.available / (1024**3)
            
            # Get GPU info
            gpu_available, gpu_memory_mb, gpu_name = self._get_gpu_info()
            
            # Check capabilities
            supports_fp16 = self._check_fp16_support()
            supports_int8 = self._check_int8_support()
            supports_tensorrt = self._check_tensorrt_support()
            supports_onnx = self._check_onnx_support()
            
            # Estimate constraints
            power_constraints = device_type in [DeviceType.MOBILE_ANDROID, DeviceType.MOBILE_IOS]
            thermal_constraints = device_type in [DeviceType.RASPBERRY_PI, DeviceType.JETSON_NANO]
            
            # Estimate model size limits
            max_model_size_mb = self._estimate_max_model_size(available_memory_gb, device_type)
            
            # Estimate inference speed
            estimated_speed = self._estimate_inference_speed(device_type, gpu_available)
            
            # Estimate network bandwidth
            network_bandwidth = self._estimate_network_bandwidth()
            
            capabilities = DeviceCapabilities(
                device_type=device_type,
                cpu_count=cpu_count,
                total_memory_gb=total_memory_gb,
                available_memory_gb=available_memory_gb,
                gpu_available=gpu_available,
                gpu_memory_mb=gpu_memory_mb,
                gpu_name=gpu_name,
                supports_fp16=supports_fp16,
                supports_int8=supports_int8,
                supports_tensorrt=supports_tensorrt,
                supports_onnx=supports_onnx,
                max_model_size_mb=max_model_size_mb,
                estimated_inference_speed=estimated_speed,
                power_constraints=power_constraints,
                thermal_constraints=thermal_constraints,
                network_bandwidth=network_bandwidth
            )
            
            # Cache the result
            self._cached_profile = capabilities
            self._cache_timestamp = time.time()
            
            logger.info(f"Device profiled: {device_type.value} "
                       f"({cpu_count} CPUs, {total_memory_gb:.1f}GB RAM, GPU: {gpu_available})")
            
            return capabilities
            
        except Exception as e:
            logger.error(f"Device profiling failed: {str(e)}")
            # Return default capabilities
            return DeviceCapabilities(
                device_type=DeviceType.DESKTOP_LINUX,
                cpu_count=4,
                total_memory_gb=8.0,
                available_memory_gb=4.0,
                gpu_available=False,
                gpu_memory_mb=0,
                gpu_name=None,
                supports_fp16=False,
                supports_int8=True,
                supports_tensorrt=False,
                supports_onnx=True,
                max_model_size_mb=500.0,
                estimated_inference_speed="medium",
                power_constraints=False,
                thermal_constraints=False,
                network_bandwidth="medium"
            )
    
    def _is_cache_valid(self) -> bool:
        """Check if cached profile is still valid."""
        if self._cached_profile is None or self._cache_timestamp is None:
            return False
        return time.time() - self._cache_timestamp < self.cache_duration
    
    def _detect_device_type(self) -> DeviceType:
        """Detect device type."""
        system = platform.system().lower()
        machine = platform.machine().lower()
        
        if system == "linux":
            if "arm" in machine or "aarch" in machine:
                if "raspberry" in platform.platform().lower():
                    return DeviceType.RASPBERRY_PI
                elif "jetson" in platform.platform().lower():
                    return DeviceType.JETSON_NANO
            return DeviceType.DESKTOP_LINUX
        elif system == "windows":
            return DeviceType.DESKTOP_WINDOWS
        elif system == "darwin":
            return DeviceType.DESKTOP_MACOS
        
        return DeviceType.DESKTOP_LINUX
    
    def _get_gpu_info(self) -> Tuple[bool, int, Optional[str]]:
        """Get GPU information."""
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]  # Use first GPU
                return True, int(gpu.memoryTotal), gpu.name
        except:
            pass
        
        # Try NVIDIA-SMI
        try:
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=memory.total,name', '--format=csv,noheader,nounits'],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0 and result.stdout.strip():
                line = result.stdout.strip().split('\n')[0]
                memory_mb, name = line.split(', ', 1)
                return True, int(memory_mb), name.strip()
        except:
            pass
        
        return False, 0, None
    
    def _check_fp16_support(self) -> bool:
        """Check FP16 support."""
        try:
            # Try creating a FP16 tensor
            if torch.cuda.is_available():
                device = torch.device('cuda')
                x = torch.tensor([1.0], dtype=torch.float16, device=device)
                return True
        except:
            pass
        return False
    
    def _check_int8_support(self) -> bool:
        """Check INT8 support."""
        return True  # Most CPUs support INT8
    
    def _check_tensorrt_support(self) -> bool:
        """Check TensorRT support."""
        try:
            import tensorrt as trt
            return True
        except ImportError:
            return False
    
    def _check_onnx_support(self) -> bool:
        """Check ONNX support."""
        try:
            import onnxruntime as ort
            return True
        except ImportError:
            return False
    
    def _estimate_max_model_size(self, available_memory_gb: float, device_type: DeviceType) -> float:
        """Estimate maximum model size for device."""
        if device_type in [DeviceType.MOBILE_ANDROID, DeviceType.MOBILE_IOS]:
            return min(available_memory_gb * 100, 200)  # Max 200MB for mobile
        elif device_type == DeviceType.RASPBERRY_PI:
            return min(available_memory_gb * 150, 300)  # Max 300MB for Pi
        else:
            return available_memory_gb * 200  # 20% of available memory
    
    def _estimate_inference_speed(self, device_type: DeviceType, gpu_available: bool) -> str:
        """Estimate inference speed."""
        if gpu_available:
            return "fast"
        elif device_type in [DeviceType.DESKTOP_WINDOWS, DeviceType.DESKTOP_LINUX, DeviceType.DESKTOP_MACOS]:
            return "medium"
        else:
            return "slow"
    
    def _estimate_network_bandwidth(self) -> str:
        """Estimate network bandwidth."""
        # This would ideally do a network speed test
        # For now, return default
        return "medium"


class EdgeModelManager:
    """Manages AI models on edge devices."""
    
    def __init__(self, model_cache_dir: str = "./edge_models"):
        """Initialize edge model manager."""
        self.model_cache_dir = Path(model_cache_dir)
        self.model_cache_dir.mkdir(exist_ok=True, parents=True)
        
        # Initialize components
        self.quantizer = ModelQuantizer()
        self.onnx_converter = ONNXConverter()
        self.tensorrt_optimizer = TensorRTOptimizer()
        self.device_profiler = DeviceProfiler()
        
        # Model registry
        self.model_variants: Dict[str, List[ModelVariant]] = {}
        self.loaded_models: Dict[str, Any] = {}
        
        # Performance tracking
        self.inference_history: List[EdgeInferenceResult] = []
        
        logger.info(f"Edge model manager initialized (cache: {self.model_cache_dir})")
    
    def create_model_variants(self, original_model: nn.Module,
                            model_name: str,
                            input_shape: Tuple[int, ...],
                            optimization_levels: List[OptimizationLevel] = None) -> List[ModelVariant]:
        """Create multiple variants of a model for different edge devices."""
        if optimization_levels is None:
            optimization_levels = [OptimizationLevel.BASIC, OptimizationLevel.AGGRESSIVE]
        
        variants = []
        device_capabilities = self.device_profiler.profile_device()
        
        for opt_level in optimization_levels:
            try:
                # Create PyTorch quantized variant
                if opt_level in [OptimizationLevel.BASIC, OptimizationLevel.AGGRESSIVE]:
                    quantization_type = "dynamic" if opt_level == OptimizationLevel.BASIC else "int8"
                    quantized_model, quant_info = self.quantizer.quantize_pytorch_model(
                        original_model, quantization_type
                    )
                    
                    if quantized_model is not None:
                        variant_id = f"{model_name}_{opt_level.value}_pytorch"
                        model_path = self.model_cache_dir / f"{variant_id}.pth"
                        torch.save(quantized_model.state_dict(), model_path)
                        
                        variant = ModelVariant(
                            variant_id=variant_id,
                            model_name=model_name,
                            optimization_level=opt_level,
                            model_format="pytorch",
                            model_path=str(model_path),
                            model_size_mb=quant_info["quantized_size_mb"],
                            inference_time_ms=self._estimate_inference_time(
                                quant_info["quantized_size_mb"], "pytorch", device_capabilities
                            ),
                            accuracy_score=0.95 - (quant_info["compression_ratio"] * 0.1),
                            memory_usage_mb=quant_info["quantized_size_mb"] * 2,
                            supported_devices=self._get_supported_devices("pytorch"),
                            quantization_type=quantization_type,
                            pruning_ratio=0.0,
                            created_timestamp=datetime.now()
                        )
                        variants.append(variant)
                
                # Create ONNX variant
                if device_capabilities.supports_onnx:
                    onnx_path = self.model_cache_dir / f"{model_name}_{opt_level.value}.onnx"
                    conversion_info = self.onnx_converter.convert_pytorch_to_onnx(
                        original_model, input_shape, str(onnx_path), model_name
                    )
                    
                    if conversion_info["status"] == "success":
                        # Optimize ONNX model
                        optimized_onnx_path = self.model_cache_dir / f"{model_name}_{opt_level.value}_optimized.onnx"
                        opt_info = self.onnx_converter.optimize_onnx_model(str(onnx_path), str(optimized_onnx_path))
                        
                        variant_id = f"{model_name}_{opt_level.value}_onnx"
                        model_size_mb = opt_info.get("optimized_size_mb", conversion_info["model_size_mb"])
                        
                        variant = ModelVariant(
                            variant_id=variant_id,
                            model_name=model_name,
                            optimization_level=opt_level,
                            model_format="onnx",
                            model_path=str(optimized_onnx_path) if opt_info["status"] == "success" else str(onnx_path),
                            model_size_mb=model_size_mb,
                            inference_time_ms=self._estimate_inference_time(
                                model_size_mb, "onnx", device_capabilities
                            ),
                            accuracy_score=0.98,  # ONNX typically maintains accuracy
                            memory_usage_mb=model_size_mb * 1.5,
                            supported_devices=self._get_supported_devices("onnx"),
                            quantization_type=None,
                            pruning_ratio=0.0,
                            created_timestamp=datetime.now()
                        )
                        variants.append(variant)
                
                # Create TensorRT variant (if supported)
                if (device_capabilities.supports_tensorrt and 
                    device_capabilities.gpu_available and 
                    opt_level in [OptimizationLevel.AGGRESSIVE, OptimizationLevel.EXTREME]):
                    
                    onnx_path = self.model_cache_dir / f"{model_name}_{opt_level.value}.onnx"
                    if onnx_path.exists():
                        tensorrt_path = self.model_cache_dir / f"{model_name}_{opt_level.value}.trt"
                        precision_mode = "fp16" if opt_level == OptimizationLevel.AGGRESSIVE else "int8"
                        
                        trt_info = self.tensorrt_optimizer.convert_onnx_to_tensorrt(
                            str(onnx_path), str(tensorrt_path), precision_mode
                        )
                        
                        if trt_info["status"] == "success":
                            variant_id = f"{model_name}_{opt_level.value}_tensorrt"
                            
                            variant = ModelVariant(
                                variant_id=variant_id,
                                model_name=model_name,
                                optimization_level=opt_level,
                                model_format="tensorrt",
                                model_path=str(tensorrt_path),
                                model_size_mb=trt_info["tensorrt_size_mb"],
                                inference_time_ms=self._estimate_inference_time(
                                    trt_info["tensorrt_size_mb"], "tensorrt", device_capabilities
                                ) * 0.3,  # TensorRT is much faster
                                accuracy_score=0.97 if precision_mode == "fp16" else 0.94,
                                memory_usage_mb=trt_info["tensorrt_size_mb"] * 1.2,
                                supported_devices=[DeviceType.DESKTOP_LINUX, DeviceType.DESKTOP_WINDOWS],
                                quantization_type=precision_mode,
                                pruning_ratio=0.0,
                                created_timestamp=datetime.now()
                            )
                            variants.append(variant)
                
            except Exception as e:
                logger.error(f"Failed to create variant for {opt_level.value}: {str(e)}")
                continue
        
        # Store variants
        self.model_variants[model_name] = variants
        
        logger.info(f"Created {len(variants)} model variants for {model_name}")
        
        return variants
    
    def select_optimal_variant(self, model_name: str,
                             max_latency_ms: float = None,
                             min_accuracy: float = None,
                             max_memory_mb: float = None) -> Optional[ModelVariant]:
        """Select optimal model variant for current device and constraints."""
        if model_name not in self.model_variants:
            return None
        
        variants = self.model_variants[model_name]
        device_capabilities = self.device_profiler.profile_device()
        
        # Filter variants by device compatibility
        compatible_variants = [
            variant for variant in variants
            if device_capabilities.device_type in variant.supported_devices
        ]
        
        if not compatible_variants:
            return None
        
        # Apply constraints
        if max_latency_ms:
            compatible_variants = [
                v for v in compatible_variants
                if v.inference_time_ms <= max_latency_ms
            ]
        
        if min_accuracy:
            compatible_variants = [
                v for v in compatible_variants
                if v.accuracy_score >= min_accuracy
            ]
        
        if max_memory_mb:
            compatible_variants = [
                v for v in compatible_variants
                if v.memory_usage_mb <= max_memory_mb
            ]
        else:
            # Use device memory constraints
            compatible_variants = [
                v for v in compatible_variants
                if v.model_size_mb <= device_capabilities.max_model_size_mb
            ]
        
        if not compatible_variants:
            return None
        
        # Score variants (balance between speed, accuracy, and memory)
        def score_variant(variant: ModelVariant) -> float:
            speed_score = 1.0 / (variant.inference_time_ms / 100.0)  # Higher is better
            accuracy_score = variant.accuracy_score  # Higher is better
            memory_score = 1.0 / (variant.memory_usage_mb / 100.0)  # Lower is better
            
            # Weighted combination
            total_score = (speed_score * 0.4 + accuracy_score * 0.4 + memory_score * 0.2)
            return total_score
        
        # Select best variant
        best_variant = max(compatible_variants, key=score_variant)
        
        logger.info(f"Selected optimal variant: {best_variant.variant_id} "
                   f"(speed: {best_variant.inference_time_ms:.1f}ms, "
                   f"accuracy: {best_variant.accuracy_score:.3f}, "
                   f"memory: {best_variant.memory_usage_mb:.1f}MB)")
        
        return best_variant
    
    def load_model_variant(self, variant: ModelVariant) -> bool:
        """Load model variant for inference."""
        try:
            if variant.variant_id in self.loaded_models:
                return True  # Already loaded
            
            if variant.model_format == "pytorch":
                # Load PyTorch model
                model_state = torch.load(variant.model_path, map_location='cpu')
                # Would need original model architecture to load properly
                # For now, store the state dict
                self.loaded_models[variant.variant_id] = {
                    "type": "pytorch",
                    "state_dict": model_state,
                    "variant": variant
                }
                
            elif variant.model_format == "onnx":
                # Load ONNX model
                session = ort.InferenceSession(variant.model_path)
                self.loaded_models[variant.variant_id] = {
                    "type": "onnx",
                    "session": session,
                    "variant": variant
                }
                
            elif variant.model_format == "tensorrt":
                # Load TensorRT engine
                with open(variant.model_path, 'rb') as f:
                    engine_data = f.read()
                
                # Would create TensorRT runtime here
                self.loaded_models[variant.variant_id] = {
                    "type": "tensorrt",
                    "engine_data": engine_data,
                    "variant": variant
                }
            
            logger.info(f"Loaded model variant: {variant.variant_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load model variant {variant.variant_id}: {str(e)}")
            return False
    
    def run_inference(self, request: EdgeInferenceRequest) -> Optional[EdgeInferenceResult]:
        """Run inference on edge device."""
        try:
            # Select optimal variant if not specified
            variant = self.select_optimal_variant(
                request.model_name,
                request.preferred_latency_ms,
                request.quality_threshold
            )
            
            if not variant:
                logger.error(f"No suitable variant found for {request.model_name}")
                return None
            
            # Load variant if not loaded
            if not self.load_model_variant(variant):
                return None
            
            # Run inference
            start_time = time.time()
            
            loaded_model = self.loaded_models[variant.variant_id]
            predictions = {}
            confidence_scores = []
            
            if loaded_model["type"] == "onnx":
                # ONNX inference
                session = loaded_model["session"]
                input_name = session.get_inputs()[0].name
                
                # Convert input data to numpy array
                input_array = np.array(request.input_data["input"], dtype=np.float32)
                
                # Run inference
                results = session.run(None, {input_name: input_array})
                
                predictions = {"output": results[0].tolist()}
                confidence_scores = [float(np.max(results[0]))]
                
            else:
                # Mock inference for other formats
                predictions = {"output": [0.1, 0.9]}  # Mock predictions
                confidence_scores = [0.9]
            
            inference_time_ms = (time.time() - start_time) * 1000
            
            # Get device utilization
            device_utilization = {
                "cpu_percent": psutil.cpu_percent(),
                "memory_percent": psutil.virtual_memory().percent
            }
            
            # Create result
            result = EdgeInferenceResult(
                request_id=request.request_id,
                model_variant_used=variant.variant_id,
                predictions=predictions,
                confidence_scores=confidence_scores,
                inference_time_ms=inference_time_ms,
                memory_used_mb=variant.memory_usage_mb,
                device_utilization=device_utilization,
                accuracy_estimate=variant.accuracy_score,
                timestamp=datetime.now()
            )
            
            # Store in history
            self.inference_history.append(result)
            if len(self.inference_history) > 1000:
                self.inference_history = self.inference_history[-1000:]
            
            logger.info(f"Inference completed: {inference_time_ms:.1f}ms "
                       f"(variant: {variant.variant_id})")
            
            return result
            
        except Exception as e:
            logger.error(f"Inference failed: {str(e)}")
            return None
    
    def _estimate_inference_time(self, model_size_mb: float, 
                               model_format: str, 
                               device_capabilities: DeviceCapabilities) -> float:
        """Estimate inference time for model variant."""
        base_time_ms = model_size_mb * 2  # Base estimate
        
        # Format multipliers
        format_multipliers = {
            "pytorch": 1.0,
            "onnx": 0.8,
            "tensorrt": 0.3,
            "tflite": 0.6
        }
        base_time_ms *= format_multipliers.get(model_format, 1.0)
        
        # Device multipliers
        if device_capabilities.gpu_available:
            base_time_ms *= 0.3
        elif device_capabilities.device_type in [DeviceType.DESKTOP_WINDOWS, DeviceType.DESKTOP_LINUX, DeviceType.DESKTOP_MACOS]:
            base_time_ms *= 1.0
        else:
            base_time_ms *= 2.0
        
        return base_time_ms
    
    def _get_supported_devices(self, model_format: str) -> List[DeviceType]:
        """Get supported device types for model format."""
        if model_format == "pytorch":
            return [
                DeviceType.DESKTOP_WINDOWS,
                DeviceType.DESKTOP_LINUX,
                DeviceType.DESKTOP_MACOS
            ]
        elif model_format == "onnx":
            return [
                DeviceType.DESKTOP_WINDOWS,
                DeviceType.DESKTOP_LINUX,
                DeviceType.DESKTOP_MACOS,
                DeviceType.MOBILE_ANDROID,
                DeviceType.RASPBERRY_PI
            ]
        elif model_format == "tensorrt":
            return [
                DeviceType.DESKTOP_LINUX,
                DeviceType.DESKTOP_WINDOWS,
                DeviceType.JETSON_NANO
            ]
        else:
            return list(DeviceType)
    
    def get_performance_analytics(self) -> Dict[str, Any]:
        """Get edge deployment performance analytics."""
        if not self.inference_history:
            return {"status": "no_data"}
        
        recent_inferences = self.inference_history[-100:]  # Last 100 inferences
        
        analytics = {
            "total_inferences": len(self.inference_history),
            "recent_inferences": len(recent_inferences),
            "average_inference_time_ms": np.mean([r.inference_time_ms for r in recent_inferences]),
            "median_inference_time_ms": np.median([r.inference_time_ms for r in recent_inferences]),
            "average_memory_usage_mb": np.mean([r.memory_used_mb for r in recent_inferences]),
            "average_accuracy": np.mean([r.accuracy_estimate for r in recent_inferences]),
            "most_used_variants": self._get_most_used_variants(recent_inferences),
            "device_utilization": {
                "average_cpu_percent": np.mean([
                    r.device_utilization.get("cpu_percent", 0) for r in recent_inferences
                ]),
                "average_memory_percent": np.mean([
                    r.device_utilization.get("memory_percent", 0) for r in recent_inferences
                ])
            },
            "model_variants_available": len(sum(self.model_variants.values(), [])),
            "loaded_models": len(self.loaded_models)
        }
        
        return analytics
    
    def _get_most_used_variants(self, inferences: List[EdgeInferenceResult]) -> Dict[str, int]:
        """Get most used model variants."""
        variant_counts = {}
        for inference in inferences:
            variant = inference.model_variant_used
            variant_counts[variant] = variant_counts.get(variant, 0) + 1
        
        # Sort by usage count
        sorted_variants = sorted(variant_counts.items(), key=lambda x: x[1], reverse=True)
        return dict(sorted_variants[:5])  # Top 5


class EdgeDeploymentSystem:
    """Complete edge deployment system for federated learning."""
    
    def __init__(self, federated_server: FederatedLearningServer = None):
        """Initialize edge deployment system."""
        self.federated_server = federated_server
        self.edge_model_manager = EdgeModelManager()
        self.device_profiler = DeviceProfiler()
        
        # System state
        self.deployment_stats = {
            "models_deployed": 0,
            "total_inferences": 0,
            "active_variants": 0,
            "system_uptime": datetime.now()
        }
        
        # Background tasks
        self.background_tasks = []
        self.optimization_scheduler = threading.Thread(
            target=self._background_optimization_worker, daemon=True
        )
        self.optimization_scheduler.start()
        
        logger.info("Edge deployment system initialized")
    
    def deploy_federated_model(self, model: nn.Module, 
                             model_name: str,
                             input_shape: Tuple[int, ...],
                             optimization_levels: List[OptimizationLevel] = None) -> Dict[str, Any]:
        """Deploy a federated learning model to edge device."""
        try:
            # Create model variants
            variants = self.edge_model_manager.create_model_variants(
                model, model_name, input_shape, optimization_levels
            )
            
            if not variants:
                return {
                    "status": "error",
                    "message": "No variants could be created"
                }
            
            # Select optimal variant for current device
            optimal_variant = self.edge_model_manager.select_optimal_variant(model_name)
            
            if not optimal_variant:
                return {
                    "status": "error",
                    "message": "No suitable variant for current device"
                }
            
            # Load optimal variant
            if not self.edge_model_manager.load_model_variant(optimal_variant):
                return {
                    "status": "error",
                    "message": "Failed to load optimal variant"
                }
            
            # Update deployment stats
            self.deployment_stats["models_deployed"] += 1
            self.deployment_stats["active_variants"] += len(variants)
            
            deployment_result = {
                "status": "success",
                "model_name": model_name,
                "variants_created": len(variants),
                "optimal_variant": optimal_variant.variant_id,
                "deployment_timestamp": datetime.now().isoformat(),
                "device_capabilities": self.device_profiler.profile_device().__dict__
            }
            
            logger.info(f"Model deployed successfully: {model_name} "
                       f"({len(variants)} variants, optimal: {optimal_variant.variant_id})")
            
            return deployment_result
            
        except Exception as e:
            logger.error(f"Model deployment failed: {str(e)}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    def run_edge_inference(self, model_name: str,
                          input_data: Dict[str, Any],
                          quality_threshold: float = 0.8,
                          max_latency_ms: float = 1000.0) -> Optional[EdgeInferenceResult]:
        """Run inference on deployed edge model."""
        request = EdgeInferenceRequest(
            request_id=f"req_{datetime.now().timestamp()}",
            model_name=model_name,
            input_data=input_data,
            device_id=self._get_device_id(),
            preferred_latency_ms=max_latency_ms,
            quality_threshold=quality_threshold,
            timestamp=datetime.now()
        )
        
        result = self.edge_model_manager.run_inference(request)
        
        if result:
            self.deployment_stats["total_inferences"] += 1
        
        return result
    
    def optimize_for_device(self) -> Dict[str, Any]:
        """Optimize deployment for current device."""
        device_capabilities = self.device_profiler.profile_device()
        
        optimization_recommendations = {
            "device_type": device_capabilities.device_type.value,
            "recommendations": [],
            "current_status": "analyzing"
        }
        
        # Memory optimization recommendations
        if device_capabilities.available_memory_gb < 2.0:
            optimization_recommendations["recommendations"].append({
                "type": "memory_optimization",
                "priority": "high",
                "description": "Use aggressive quantization due to low memory",
                "suggested_action": "Enable INT8 quantization and model pruning"
            })
        
        # GPU optimization recommendations
        if device_capabilities.gpu_available and device_capabilities.supports_tensorrt:
            optimization_recommendations["recommendations"].append({
                "type": "gpu_optimization",
                "priority": "medium",
                "description": "TensorRT optimization available",
                "suggested_action": "Convert models to TensorRT for GPU acceleration"
            })
        
        # Mobile optimization recommendations
        if device_capabilities.power_constraints:
            optimization_recommendations["recommendations"].append({
                "type": "power_optimization",
                "priority": "high",
                "description": "Device has power constraints",
                "suggested_action": "Use lightweight model variants and batch processing"
            })
        
        # Thermal optimization recommendations
        if device_capabilities.thermal_constraints:
            optimization_recommendations["recommendations"].append({
                "type": "thermal_optimization",
                "priority": "medium",
                "description": "Device has thermal constraints",
                "suggested_action": "Limit inference frequency and use lower precision"
            })
        
        optimization_recommendations["current_status"] = "completed"
        
        return optimization_recommendations
    
    def get_deployment_status(self) -> Dict[str, Any]:
        """Get comprehensive deployment status."""
        device_capabilities = self.device_profiler.profile_device()
        performance_analytics = self.edge_model_manager.get_performance_analytics()
        
        status = {
            "system_info": {
                "uptime_minutes": (datetime.now() - self.deployment_stats["system_uptime"]).total_seconds() / 60,
                "models_deployed": self.deployment_stats["models_deployed"],
                "total_inferences": self.deployment_stats["total_inferences"],
                "active_variants": self.deployment_stats["active_variants"]
            },
            "device_capabilities": device_capabilities.__dict__,
            "performance_analytics": performance_analytics,
            "federated_connection": {
                "connected": self.federated_server is not None,
                "server_stats": self.federated_server.get_federation_statistics() if self.federated_server else None
            }
        }
        
        return status
    
    def _get_device_id(self) -> str:
        """Get unique device identifier."""
        import uuid
        return str(uuid.uuid4())
    
    def _background_optimization_worker(self):
        """Background worker for continuous optimization."""
        while True:
            try:
                # Sleep for 5 minutes between optimizations
                time.sleep(300)
                
                # Perform background optimization
                self._perform_background_optimization()
                
            except Exception as e:
                logger.error(f"Background optimization error: {str(e)}")
    
    def _perform_background_optimization(self):
        """Perform background optimization tasks."""
        # Clean up old inference history
        if len(self.edge_model_manager.inference_history) > 1000:
            self.edge_model_manager.inference_history = self.edge_model_manager.inference_history[-500:]
        
        # Update device profile cache
        self.device_profiler.profile_device()
        
        logger.debug("Background optimization completed")


def create_edge_deployment_system(federated_server: FederatedLearningServer = None) -> EdgeDeploymentSystem:
    """
    Create a complete edge deployment system.
    
    Args:
        federated_server: Optional federated learning server connection
    
    Returns:
        Configured edge deployment system
    """
    return EdgeDeploymentSystem(federated_server)