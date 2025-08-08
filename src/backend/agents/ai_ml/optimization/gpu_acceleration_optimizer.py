"""
GPU Acceleration Optimizer
==========================

Optimizes GPU acceleration for performance-critical AI systems, particularly
the 5 priority AI systems for viral video optimization.
"""

import torch
import torch.nn as nn
import logging
import time
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import numpy as np
from collections import defaultdict

try:
    from ..core.gpu_manager import GPUManager
except ImportError:
    # Fallback GPU manager
    class GPUManager:
        def get_device(self):
            return torch.device("cuda" if torch.cuda.is_available() else "cpu")

logger = logging.getLogger(__name__)


class OptimizationLevel(Enum):
    """GPU optimization levels."""
    BASIC = "basic"
    AGGRESSIVE = "aggressive"
    MAXIMUM = "maximum"
    AUTO = "auto"


class ModelPrecision(Enum):
    """Model precision options for GPU acceleration."""
    FP32 = "fp32"
    FP16 = "fp16"
    INT8 = "int8"
    MIXED = "mixed"


@dataclass
class GPUOptimizationConfig:
    """Configuration for GPU optimization."""
    optimization_level: OptimizationLevel = OptimizationLevel.AUTO
    precision: ModelPrecision = ModelPrecision.FP16
    batch_size: int = 4
    enable_amp: bool = True  # Automatic Mixed Precision
    enable_compile: bool = True  # torch.compile
    enable_tensorrt: bool = False
    memory_fraction: float = 0.8
    allow_growth: bool = True
    enable_cudnn_benchmark: bool = True


class TensorOptimizer:
    """Optimizes tensor operations for GPU acceleration."""
    
    def __init__(self, device: torch.device):
        self.device = device
        self.precision_cache = {}
    
    def optimize_tensor(self, tensor: torch.Tensor, precision: ModelPrecision) -> torch.Tensor:
        """Optimize tensor for GPU processing."""
        try:
            # Move to device if not already there
            if tensor.device != self.device:
                tensor = tensor.to(self.device, non_blocking=True)
            
            # Apply precision optimization
            if precision == ModelPrecision.FP16:
                tensor = tensor.half()
            elif precision == ModelPrecision.FP32:
                tensor = tensor.float()
            elif precision == ModelPrecision.INT8:
                # Quantize to int8 (simplified)
                tensor = torch.quantize_per_tensor(
                    tensor.float(), scale=0.1, zero_point=0, dtype=torch.qint8
                )
            
            return tensor
            
        except Exception as e:
            logger.warning(f"Tensor optimization failed: {e}")
            return tensor.to(self.device)
    
    def optimize_batch(self, batch_tensors: List[torch.Tensor], 
                      precision: ModelPrecision) -> List[torch.Tensor]:
        """Optimize a batch of tensors."""
        return [self.optimize_tensor(tensor, precision) for tensor in batch_tensors]


class ModelCompiler:
    """Compiles models for optimized GPU execution."""
    
    def __init__(self, device: torch.device):
        self.device = device
        self.compiled_models = {}
    
    def compile_model(self, model: nn.Module, 
                     optimization_level: OptimizationLevel = OptimizationLevel.AUTO) -> nn.Module:
        """Compile model for optimal GPU performance."""
        try:
            model_id = id(model)
            
            if model_id in self.compiled_models:
                return self.compiled_models[model_id]
            
            # Move model to device
            model = model.to(self.device)
            
            # Enable cudnn benchmark for consistent input sizes
            torch.backends.cudnn.benchmark = True
            torch.backends.cudnn.deterministic = False
            
            # Apply torch.compile if available (PyTorch 2.0+)
            if hasattr(torch, 'compile') and optimization_level != OptimizationLevel.BASIC:
                if optimization_level == OptimizationLevel.MAXIMUM:
                    mode = "max-autotune"
                elif optimization_level == OptimizationLevel.AGGRESSIVE:
                    mode = "reduce-overhead"
                else:
                    mode = "default"
                
                try:
                    compiled_model = torch.compile(model, mode=mode)
                    self.compiled_models[model_id] = compiled_model
                    logger.info(f"Model compiled with mode: {mode}")
                    return compiled_model
                except Exception as e:
                    logger.warning(f"torch.compile failed: {e}")
            
            # Fallback optimizations
            model.eval()  # Set to eval mode for inference
            
            # Enable memory efficient attention if available
            if hasattr(torch.nn.functional, 'scaled_dot_product_attention'):
                # Modern PyTorch with efficient attention
                pass
            
            self.compiled_models[model_id] = model
            return model
            
        except Exception as e:
            logger.error(f"Model compilation failed: {e}")
            return model.to(self.device)


class BatchProcessor:
    """Optimizes batch processing for GPU efficiency."""
    
    def __init__(self, device: torch.device, max_batch_size: int = 8):
        self.device = device
        self.max_batch_size = max_batch_size
        self.optimal_batch_sizes = {}
    
    def find_optimal_batch_size(self, model: nn.Module, 
                               sample_input: torch.Tensor) -> int:
        """Find optimal batch size for a model."""
        model_id = id(model)
        
        if model_id in self.optimal_batch_sizes:
            return self.optimal_batch_sizes[model_id]
        
        try:
            # Start with small batch size and increase
            optimal_size = 1
            
            for batch_size in [1, 2, 4, 8, 16, 32]:
                if batch_size > self.max_batch_size:
                    break
                
                try:
                    # Create batch
                    batch_input = sample_input.repeat(batch_size, *([1] * (sample_input.dim() - 1)))
                    batch_input = batch_input.to(self.device)
                    
                    # Test memory usage
                    torch.cuda.empty_cache()
                    start_memory = torch.cuda.memory_allocated() if torch.cuda.is_available() else 0
                    
                    with torch.no_grad():
                        _ = model(batch_input)
                    
                    end_memory = torch.cuda.memory_allocated() if torch.cuda.is_available() else 0
                    memory_used = end_memory - start_memory
                    
                    # Check if we have enough memory for larger batches
                    available_memory = torch.cuda.get_device_properties(0).total_memory - end_memory \
                        if torch.cuda.is_available() else float('inf')
                    
                    if available_memory > memory_used * 2:  # Need 2x memory for safety
                        optimal_size = batch_size
                    else:
                        break
                        
                except RuntimeError as e:
                    if "out of memory" in str(e):
                        break
                    else:
                        raise
            
            self.optimal_batch_sizes[model_id] = optimal_size
            logger.info(f"Optimal batch size found: {optimal_size}")
            return optimal_size
            
        except Exception as e:
            logger.warning(f"Failed to find optimal batch size: {e}")
            return 1
    
    def process_in_batches(self, model: nn.Module, 
                          inputs: List[torch.Tensor],
                          batch_size: Optional[int] = None) -> List[torch.Tensor]:
        """Process inputs in optimized batches."""
        if not inputs:
            return []
        
        if batch_size is None:
            batch_size = self.find_optimal_batch_size(model, inputs[0])
        
        results = []
        
        for i in range(0, len(inputs), batch_size):
            batch = inputs[i:i + batch_size]
            
            # Stack batch
            batch_tensor = torch.stack(batch).to(self.device)
            
            # Process batch
            with torch.no_grad():
                batch_output = model(batch_tensor)
            
            # Split results
            if isinstance(batch_output, torch.Tensor):
                batch_results = torch.unbind(batch_output, dim=0)
            else:
                batch_results = batch_output
            
            results.extend(batch_results)
        
        return results


class MemoryOptimizer:
    """Optimizes GPU memory usage."""
    
    def __init__(self, device: torch.device):
        self.device = device
        self.memory_pool = []
    
    def optimize_memory_usage(self):
        """Optimize GPU memory usage."""
        if not torch.cuda.is_available():
            return
        
        try:
            # Clear cache
            torch.cuda.empty_cache()
            
            # Set memory fraction
            if hasattr(torch.cuda, 'set_per_process_memory_fraction'):
                torch.cuda.set_per_process_memory_fraction(0.8)
            
            # Enable memory efficient settings
            torch.backends.cudnn.benchmark = True
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
            
            logger.info("GPU memory optimization applied")
            
        except Exception as e:
            logger.warning(f"Memory optimization failed: {e}")
    
    def get_memory_stats(self) -> Dict[str, float]:
        """Get current GPU memory statistics."""
        if not torch.cuda.is_available():
            return {}
        
        try:
            allocated = torch.cuda.memory_allocated() / 1024**3  # GB
            reserved = torch.cuda.memory_reserved() / 1024**3   # GB
            total = torch.cuda.get_device_properties(0).total_memory / 1024**3  # GB
            
            return {
                'allocated_gb': allocated,
                'reserved_gb': reserved,
                'total_gb': total,
                'free_gb': total - reserved,
                'utilization_percent': (reserved / total) * 100
            }
            
        except Exception as e:
            logger.warning(f"Failed to get memory stats: {e}")
            return {}


class GPUAccelerationOptimizer:
    """Main GPU acceleration optimizer for AI systems."""
    
    def __init__(self, config: Optional[GPUOptimizationConfig] = None):
        self.config = config or GPUOptimizationConfig()
        self.gpu_manager = GPUManager()
        self.device = self.gpu_manager.get_device()
        
        # Initialize optimizers
        self.tensor_optimizer = TensorOptimizer(self.device)
        self.model_compiler = ModelCompiler(self.device)
        self.batch_processor = BatchProcessor(self.device, self.config.batch_size)
        self.memory_optimizer = MemoryOptimizer(self.device)
        
        # Performance tracking
        self.performance_stats = defaultdict(list)
        
        # Initialize GPU optimizations
        self._initialize_gpu_optimizations()
        
        logger.info(f"GPU Acceleration Optimizer initialized on device: {self.device}")
    
    def _initialize_gpu_optimizations(self):
        """Initialize global GPU optimizations."""
        try:
            # Optimize memory usage
            self.memory_optimizer.optimize_memory_usage()
            
            # Set optimal GPU settings
            if torch.cuda.is_available():
                # Enable TensorFloat-32 for faster training on Ampere GPUs
                torch.backends.cuda.matmul.allow_tf32 = True
                torch.backends.cudnn.allow_tf32 = True
                
                # Enable cuDNN benchmark mode
                if self.config.enable_cudnn_benchmark:
                    torch.backends.cudnn.benchmark = True
                
                logger.info("GPU optimizations initialized")
            
        except Exception as e:
            logger.warning(f"GPU optimization initialization failed: {e}")
    
    def optimize_model(self, model: nn.Module, 
                      model_name: str = "unnamed") -> nn.Module:
        """Optimize a model for GPU acceleration."""
        try:
            logger.info(f"Optimizing model: {model_name}")
            
            # Compile model
            optimized_model = self.model_compiler.compile_model(
                model, self.config.optimization_level
            )
            
            # Apply precision optimization
            if self.config.precision == ModelPrecision.FP16:
                optimized_model = optimized_model.half()
            elif self.config.precision == ModelPrecision.FP32:
                optimized_model = optimized_model.float()
            
            # Enable AMP if requested
            if self.config.enable_amp and torch.cuda.is_available():
                # AMP will be handled at the forward pass level
                pass
            
            logger.info(f"Model {model_name} optimized successfully")
            return optimized_model
            
        except Exception as e:
            logger.error(f"Failed to optimize model {model_name}: {e}")
            return model.to(self.device)
    
    def optimize_inference(self, model: nn.Module, 
                          inputs: Union[torch.Tensor, List[torch.Tensor]],
                          model_name: str = "unnamed") -> Any:
        """Optimize inference with GPU acceleration."""
        start_time = time.time()
        
        try:
            # Ensure inputs are on device
            if isinstance(inputs, torch.Tensor):
                inputs = self.tensor_optimizer.optimize_tensor(inputs, self.config.precision)
                
                # Single tensor inference
                with torch.no_grad():
                    if self.config.enable_amp and torch.cuda.is_available():
                        with torch.cuda.amp.autocast():
                            output = model(inputs)
                    else:
                        output = model(inputs)
                
            elif isinstance(inputs, list):
                inputs = self.tensor_optimizer.optimize_batch(inputs, self.config.precision)
                
                # Batch processing
                output = self.batch_processor.process_in_batches(
                    model, inputs, self.config.batch_size
                )
            else:
                raise ValueError(f"Unsupported input type: {type(inputs)}")
            
            # Record performance
            inference_time = time.time() - start_time
            self.performance_stats[model_name].append(inference_time)
            
            return output
            
        except Exception as e:
            logger.error(f"Optimized inference failed for {model_name}: {e}")
            # Fallback to standard inference
            with torch.no_grad():
                return model(inputs)
    
    def optimize_priority_ai_systems(self) -> Dict[str, Any]:
        """Optimize the 5 priority AI systems for GPU acceleration."""
        optimization_results = {}
        
        try:
            # Highlight Detection Intelligence
            try:
                from ..highlight_detection.highlight_detection_engine import HighlightDetectionEngine
                
                # Create engine for optimization testing
                engine = HighlightDetectionEngine()
                if hasattr(engine, 'visual_detector'):
                    engine.visual_detector = self.optimize_model(
                        engine.visual_detector, "highlight_detection"
                    )
                    optimization_results['highlight_detection'] = {'status': 'optimized'}
                
            except Exception as e:
                optimization_results['highlight_detection'] = {'status': 'failed', 'error': str(e)}
            
            # Subtitle Intelligence
            try:
                from ..subtitle_intelligence.subtitle_intelligence_engine import SubtitleIntelligenceEngine
                
                engine = SubtitleIntelligenceEngine()
                if hasattr(engine, 'viral_analyzer'):
                    engine.viral_analyzer = self.optimize_model(
                        engine.viral_analyzer, "subtitle_intelligence"
                    )
                    optimization_results['subtitle_intelligence'] = {'status': 'optimized'}
                
            except Exception as e:
                optimization_results['subtitle_intelligence'] = {'status': 'failed', 'error': str(e)}
            
            # Hook Intelligence
            try:
                from ..hook_intelligence.hook_intelligence_engine import HookIntelligenceEngine
                
                engine = HookIntelligenceEngine()
                if hasattr(engine, 'hook_detector'):
                    engine.hook_detector = self.optimize_model(
                        engine.hook_detector, "hook_intelligence"
                    )
                    optimization_results['hook_intelligence'] = {'status': 'optimized'}
                
            except Exception as e:
                optimization_results['hook_intelligence'] = {'status': 'failed', 'error': str(e)}
            
            # Transition Intelligence
            try:
                from ..transition_intelligence.transition_intelligence_engine import TransitionIntelligenceEngine
                
                engine = TransitionIntelligenceEngine()
                if hasattr(engine, 'motion_network'):
                    engine.motion_network = self.optimize_model(
                        engine.motion_network, "transition_intelligence"
                    )
                    optimization_results['transition_intelligence'] = {'status': 'optimized'}
                
            except Exception as e:
                optimization_results['transition_intelligence'] = {'status': 'failed', 'error': str(e)}
            
            # Monetization Intelligence
            try:
                from ..monetization_intelligence.monetization_intelligence_engine import MonetizationIntelligenceEngine
                
                engine = MonetizationIntelligenceEngine()
                if hasattr(engine, 'revenue_predictor'):
                    engine.revenue_predictor = self.optimize_model(
                        engine.revenue_predictor, "monetization_intelligence"
                    )
                    optimization_results['monetization_intelligence'] = {'status': 'optimized'}
                
            except Exception as e:
                optimization_results['monetization_intelligence'] = {'status': 'failed', 'error': str(e)}
            
            # Log results
            optimized_count = sum(1 for result in optimization_results.values() 
                                if result.get('status') == 'optimized')
            total_count = len(optimization_results)
            
            logger.info(f"Priority AI systems optimization: {optimized_count}/{total_count} systems optimized")
            
            return optimization_results
            
        except Exception as e:
            logger.error(f"Priority AI systems optimization failed: {e}")
            return {'error': str(e)}
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Generate performance optimization report."""
        report = {
            'device': str(self.device),
            'gpu_available': torch.cuda.is_available(),
            'optimization_config': {
                'level': self.config.optimization_level.value,
                'precision': self.config.precision.value,
                'batch_size': self.config.batch_size,
                'amp_enabled': self.config.enable_amp,
                'compile_enabled': self.config.enable_compile
            },
            'memory_stats': self.memory_optimizer.get_memory_stats(),
            'performance_stats': {}
        }
        
        # Calculate performance statistics
        for model_name, times in self.performance_stats.items():
            if times:
                report['performance_stats'][model_name] = {
                    'avg_inference_time': np.mean(times),
                    'min_inference_time': np.min(times),
                    'max_inference_time': np.max(times),
                    'total_inferences': len(times)
                }
        
        return report
    
    def benchmark_system(self, iterations: int = 100) -> Dict[str, float]:
        """Benchmark GPU acceleration performance."""
        logger.info(f"Running GPU acceleration benchmark ({iterations} iterations)")
        
        benchmark_results = {}
        
        try:
            # Create test tensors
            test_sizes = [
                (1, 3, 224, 224),    # Single image
                (4, 3, 224, 224),    # Small batch
                (8, 3, 224, 224),    # Medium batch
                (16, 3, 224, 224),   # Large batch
            ]
            
            for size in test_sizes:
                size_name = f"batch_{size[0]}"
                
                # Create test model
                test_model = nn.Sequential(
                    nn.Conv2d(3, 64, kernel_size=3, padding=1),
                    nn.ReLU(),
                    nn.AdaptiveAvgPool2d((1, 1)),
                    nn.Flatten(),
                    nn.Linear(64, 10)
                ).to(self.device)
                
                # Optimize model
                optimized_model = self.optimize_model(test_model, f"benchmark_{size_name}")
                
                # Benchmark
                times = []
                for _ in range(iterations):
                    test_input = torch.randn(size).to(self.device)
                    
                    start_time = time.time()
                    with torch.no_grad():
                        _ = optimized_model(test_input)
                    end_time = time.time()
                    
                    times.append(end_time - start_time)
                
                benchmark_results[size_name] = {
                    'avg_time': np.mean(times),
                    'throughput': size[0] / np.mean(times)  # samples per second
                }
            
            logger.info("GPU acceleration benchmark completed")
            return benchmark_results
            
        except Exception as e:
            logger.error(f"Benchmark failed: {e}")
            return {'error': str(e)}


# Factory function
def create_gpu_optimizer(config: Optional[GPUOptimizationConfig] = None) -> GPUAccelerationOptimizer:
    """Create and return a configured GPU acceleration optimizer."""
    return GPUAccelerationOptimizer(config)


# Export main classes
__all__ = [
    'GPUAccelerationOptimizer',
    'GPUOptimizationConfig',
    'OptimizationLevel',
    'ModelPrecision',
    'create_gpu_optimizer'
]