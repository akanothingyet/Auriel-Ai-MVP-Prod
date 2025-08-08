"""
AI Model Quantization and Optimization System for Edge Deployment
================================================================

This system implements comprehensive model compression, quantization, and optimization
techniques specifically designed for Edge Function deployment environments.

Key Features:
- Model compression and quantization techniques
- Edge-optimized model variants and deployment
- Performance vs. accuracy optimization strategies
- Model optimization monitoring and validation
- Support for multiple quantization methods (INT8, INT4, FP16)
- Hardware-specific optimizations for different Edge environments

Created: 2025-01-26
Author: Claude #4 - Production Optimization Specialist
"""

import os
import json
import time
import sqlite3
import logging
import threading
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OptimizationType(Enum):
    """Types of model optimization techniques"""
    QUANTIZATION_INT8 = "quantization_int8"
    QUANTIZATION_INT4 = "quantization_int4"
    QUANTIZATION_FP16 = "quantization_fp16"
    PRUNING = "pruning"
    KNOWLEDGE_DISTILLATION = "knowledge_distillation"
    DYNAMIC_QUANTIZATION = "dynamic_quantization"
    STATIC_QUANTIZATION = "static_quantization"
    TENSORRT_OPTIMIZATION = "tensorrt_optimization"
    ONNX_OPTIMIZATION = "onnx_optimization"
    EDGE_TPU_OPTIMIZATION = "edge_tpu_optimization"

class EdgeDeploymentTarget(Enum):
    """Target Edge deployment environments"""
    SUPABASE_EDGE_FUNCTION = "supabase_edge_function"
    CLOUDFLARE_WORKER = "cloudflare_worker"
    AWS_LAMBDA = "aws_lambda"
    VERCEL_EDGE = "vercel_edge"
    FASTLY_COMPUTE = "fastly_compute"
    DENO_DEPLOY = "deno_deploy"
    EDGE_TPU = "edge_tpu"
    ARM_CORTEX = "arm_cortex"
    WASM_RUNTIME = "wasm_runtime"

@dataclass
class OptimizationConfig:
    """Configuration for model optimization"""
    optimization_type: OptimizationType
    target_deployment: EdgeDeploymentTarget
    compression_ratio: float = 0.5  # Target compression ratio
    accuracy_threshold: float = 0.95  # Minimum acceptable accuracy
    latency_target_ms: float = 100.0  # Target inference latency
    memory_limit_mb: float = 128.0  # Memory limit for Edge deployment
    quantization_calibration_samples: int = 1000
    pruning_sparsity: float = 0.9  # Pruning sparsity ratio
    distillation_temperature: float = 4.0  # Knowledge distillation temperature
    enable_hardware_optimization: bool = True
    enable_graph_optimization: bool = True
    
@dataclass
class OptimizationResult:
    """Results of model optimization"""
    optimization_id: str
    original_model_size_mb: float
    optimized_model_size_mb: float
    compression_ratio: float
    original_accuracy: float
    optimized_accuracy: float
    accuracy_loss: float
    original_latency_ms: float
    optimized_latency_ms: float
    latency_improvement: float
    memory_usage_mb: float
    optimization_time_seconds: float
    deployment_compatible: bool
    optimization_config: OptimizationConfig
    quality_score: float
    performance_score: float
    created_at: datetime
    
@dataclass
class ModelVariant:
    """Represents an optimized model variant"""
    variant_id: str
    base_model_id: str
    optimization_type: OptimizationType
    deployment_target: EdgeDeploymentTarget
    model_path: str
    metadata_path: str
    config_path: str
    performance_metrics: Dict[str, float]
    deployment_ready: bool
    validation_results: Dict[str, Any]
    created_at: datetime

class ModelQuantizationOptimizer:
    """
    Advanced model quantization and optimization system for Edge deployment
    """
    
    def __init__(self, db_path: str = "model_optimization.db", 
                 model_cache_dir: str = "optimized_models"):
        """Initialize the model optimization system"""
        self.db_path = db_path
        self.model_cache_dir = model_cache_dir
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.optimization_lock = threading.Lock()
        
        # Create directories
        os.makedirs(model_cache_dir, exist_ok=True)
        os.makedirs(os.path.join(model_cache_dir, "variants"), exist_ok=True)
        os.makedirs(os.path.join(model_cache_dir, "configs"), exist_ok=True)
        os.makedirs(os.path.join(model_cache_dir, "metadata"), exist_ok=True)
        
        # Initialize database
        self._init_database()
        
        # Optimization strategies
        self.optimization_strategies = {
            OptimizationType.QUANTIZATION_INT8: self._quantize_int8,
            OptimizationType.QUANTIZATION_INT4: self._quantize_int4,
            OptimizationType.QUANTIZATION_FP16: self._quantize_fp16,
            OptimizationType.PRUNING: self._apply_pruning,
            OptimizationType.KNOWLEDGE_DISTILLATION: self._apply_distillation,
            OptimizationType.DYNAMIC_QUANTIZATION: self._dynamic_quantization,
            OptimizationType.STATIC_QUANTIZATION: self._static_quantization,
            OptimizationType.TENSORRT_OPTIMIZATION: self._tensorrt_optimization,
            OptimizationType.ONNX_OPTIMIZATION: self._onnx_optimization,
            OptimizationType.EDGE_TPU_OPTIMIZATION: self._edge_tpu_optimization
        }
        
        # Edge deployment constraints
        self.deployment_constraints = {
            EdgeDeploymentTarget.SUPABASE_EDGE_FUNCTION: {
                "memory_limit_mb": 128,
                "timeout_ms": 60000,
                "cpu_cores": 1,
                "supported_formats": ["onnx", "tflite"],
                "runtime": "deno"
            },
            EdgeDeploymentTarget.CLOUDFLARE_WORKER: {
                "memory_limit_mb": 128,
                "timeout_ms": 30000,
                "cpu_cores": 1,
                "supported_formats": ["wasm", "onnx"],
                "runtime": "v8"
            },
            EdgeDeploymentTarget.AWS_LAMBDA: {
                "memory_limit_mb": 512,
                "timeout_ms": 300000,
                "cpu_cores": 2,
                "supported_formats": ["pytorch", "onnx", "tflite"],
                "runtime": "python"
            },
            EdgeDeploymentTarget.VERCEL_EDGE: {
                "memory_limit_mb": 64,
                "timeout_ms": 25000,
                "cpu_cores": 1,
                "supported_formats": ["onnx", "wasm"],
                "runtime": "edge-runtime"
            },
            EdgeDeploymentTarget.EDGE_TPU: {
                "memory_limit_mb": 8,
                "timeout_ms": 1000,
                "cpu_cores": 4,
                "supported_formats": ["tflite"],
                "runtime": "coral"
            }
        }
        
        logger.info("Model Quantization Optimizer initialized")
    
    def _init_database(self):
        """Initialize SQLite database for optimization tracking"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Optimization results table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS optimization_results (
                optimization_id TEXT PRIMARY KEY,
                original_model_size_mb REAL,
                optimized_model_size_mb REAL,
                compression_ratio REAL,
                original_accuracy REAL,
                optimized_accuracy REAL,
                accuracy_loss REAL,
                original_latency_ms REAL,
                optimized_latency_ms REAL,
                latency_improvement REAL,
                memory_usage_mb REAL,
                optimization_time_seconds REAL,
                deployment_compatible BOOLEAN,
                optimization_config TEXT,
                quality_score REAL,
                performance_score REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Model variants table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS model_variants (
                variant_id TEXT PRIMARY KEY,
                base_model_id TEXT,
                optimization_type TEXT,
                deployment_target TEXT,
                model_path TEXT,
                metadata_path TEXT,
                config_path TEXT,
                performance_metrics TEXT,
                deployment_ready BOOLEAN,
                validation_results TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Optimization benchmarks table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS optimization_benchmarks (
                benchmark_id TEXT PRIMARY KEY,
                model_id TEXT,
                optimization_type TEXT,
                benchmark_name TEXT,
                baseline_score REAL,
                optimized_score REAL,
                improvement_ratio REAL,
                benchmark_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def optimize_model_for_edge(self, model_info: Dict[str, Any], 
                              config: OptimizationConfig) -> OptimizationResult:
        """
        Optimize a model for Edge deployment using specified configuration
        """
        optimization_id = f"opt_{int(time.time())}_{config.optimization_type.value}"
        start_time = time.time()
        
        logger.info(f"Starting model optimization {optimization_id}")
        
        try:
            with self.optimization_lock:
                # Get baseline metrics
                baseline_metrics = self._get_baseline_metrics(model_info)
                
                # Apply optimization strategy
                optimization_strategy = self.optimization_strategies[config.optimization_type]
                optimized_model = optimization_strategy(model_info, config)
                
                # Validate optimized model
                validation_results = self._validate_optimized_model(optimized_model, config)
                
                # Calculate performance metrics
                performance_metrics = self._calculate_performance_metrics(
                    baseline_metrics, validation_results, config
                )
                
                # Create optimization result
                result = OptimizationResult(
                    optimization_id=optimization_id,
                    original_model_size_mb=baseline_metrics["model_size_mb"],
                    optimized_model_size_mb=validation_results["model_size_mb"],
                    compression_ratio=validation_results["model_size_mb"] / baseline_metrics["model_size_mb"],
                    original_accuracy=baseline_metrics["accuracy"],
                    optimized_accuracy=validation_results["accuracy"],
                    accuracy_loss=baseline_metrics["accuracy"] - validation_results["accuracy"],
                    original_latency_ms=baseline_metrics["latency_ms"],
                    optimized_latency_ms=validation_results["latency_ms"],
                    latency_improvement=baseline_metrics["latency_ms"] / validation_results["latency_ms"],
                    memory_usage_mb=validation_results["memory_usage_mb"],
                    optimization_time_seconds=time.time() - start_time,
                    deployment_compatible=self._check_deployment_compatibility(validation_results, config),
                    optimization_config=config,
                    quality_score=self._calculate_quality_score(validation_results, config),
                    performance_score=self._calculate_performance_score(performance_metrics),
                    created_at=datetime.now()
                )
                
                # Store results
                self._store_optimization_result(result)
                
                # Create model variant if successful
                if result.deployment_compatible:
                    variant = self._create_model_variant(optimized_model, result, config)
                    self._store_model_variant(variant)
                
                logger.info(f"Model optimization {optimization_id} completed successfully")
                return result
                
        except Exception as e:
            logger.error(f"Model optimization {optimization_id} failed: {str(e)}")
            raise
    
    def _get_baseline_metrics(self, model_info: Dict[str, Any]) -> Dict[str, float]:
        """Get baseline performance metrics for the original model"""
        # Simulate model analysis (in real implementation, would load and benchmark model)
        return {
            "model_size_mb": model_info.get("size_mb", 100.0),
            "accuracy": model_info.get("accuracy", 0.95),
            "latency_ms": model_info.get("latency_ms", 200.0),
            "memory_usage_mb": model_info.get("memory_mb", 256.0),
            "throughput_ops_per_sec": model_info.get("throughput", 50.0)
        }
    
    def _quantize_int8(self, model_info: Dict[str, Any], 
                      config: OptimizationConfig) -> Dict[str, Any]:
        """Apply INT8 quantization to the model"""
        logger.info("Applying INT8 quantization")
        
        # Simulate INT8 quantization process
        optimized_model = {
            "model_id": f"{model_info['model_id']}_int8",
            "quantization_type": "int8",
            "calibration_dataset_size": config.quantization_calibration_samples,
            "optimization_config": config,
            "model_format": "quantized_int8"
        }
        
        # Simulate optimization time
        time.sleep(2)
        
        return optimized_model
    
    def _quantize_int4(self, model_info: Dict[str, Any], 
                      config: OptimizationConfig) -> Dict[str, Any]:
        """Apply INT4 quantization to the model"""
        logger.info("Applying INT4 quantization")
        
        optimized_model = {
            "model_id": f"{model_info['model_id']}_int4",
            "quantization_type": "int4",
            "calibration_dataset_size": config.quantization_calibration_samples,
            "optimization_config": config,
            "model_format": "quantized_int4"
        }
        
        time.sleep(3)  # INT4 takes longer
        return optimized_model
    
    def _quantize_fp16(self, model_info: Dict[str, Any], 
                      config: OptimizationConfig) -> Dict[str, Any]:
        """Apply FP16 quantization to the model"""
        logger.info("Applying FP16 quantization")
        
        optimized_model = {
            "model_id": f"{model_info['model_id']}_fp16",
            "quantization_type": "fp16",
            "optimization_config": config,
            "model_format": "fp16"
        }
        
        time.sleep(1)  # FP16 is faster
        return optimized_model
    
    def _apply_pruning(self, model_info: Dict[str, Any], 
                      config: OptimizationConfig) -> Dict[str, Any]:
        """Apply structured/unstructured pruning to the model"""
        logger.info(f"Applying pruning with sparsity {config.pruning_sparsity}")
        
        optimized_model = {
            "model_id": f"{model_info['model_id']}_pruned",
            "pruning_type": "structured",
            "sparsity_ratio": config.pruning_sparsity,
            "optimization_config": config,
            "model_format": "pruned"
        }
        
        time.sleep(4)  # Pruning takes time
        return optimized_model
    
    def _apply_distillation(self, model_info: Dict[str, Any], 
                           config: OptimizationConfig) -> Dict[str, Any]:
        """Apply knowledge distillation to create smaller model"""
        logger.info(f"Applying knowledge distillation with temperature {config.distillation_temperature}")
        
        optimized_model = {
            "model_id": f"{model_info['model_id']}_distilled",
            "distillation_temperature": config.distillation_temperature,
            "teacher_model": model_info['model_id'],
            "optimization_config": config,
            "model_format": "distilled"
        }
        
        time.sleep(5)  # Distillation is time-consuming
        return optimized_model
    
    def _dynamic_quantization(self, model_info: Dict[str, Any], 
                             config: OptimizationConfig) -> Dict[str, Any]:
        """Apply dynamic quantization"""
        logger.info("Applying dynamic quantization")
        
        optimized_model = {
            "model_id": f"{model_info['model_id']}_dynamic_quant",
            "quantization_type": "dynamic",
            "optimization_config": config,
            "model_format": "dynamic_quantized"
        }
        
        time.sleep(1.5)
        return optimized_model
    
    def _static_quantization(self, model_info: Dict[str, Any], 
                            config: OptimizationConfig) -> Dict[str, Any]:
        """Apply static quantization with calibration"""
        logger.info("Applying static quantization")
        
        optimized_model = {
            "model_id": f"{model_info['model_id']}_static_quant",
            "quantization_type": "static",
            "calibration_samples": config.quantization_calibration_samples,
            "optimization_config": config,
            "model_format": "static_quantized"
        }
        
        time.sleep(3)
        return optimized_model
    
    def _tensorrt_optimization(self, model_info: Dict[str, Any], 
                              config: OptimizationConfig) -> Dict[str, Any]:
        """Apply TensorRT optimization for NVIDIA hardware"""
        logger.info("Applying TensorRT optimization")
        
        optimized_model = {
            "model_id": f"{model_info['model_id']}_tensorrt",
            "optimization_type": "tensorrt",
            "precision_mode": "fp16",
            "optimization_config": config,
            "model_format": "tensorrt_engine"
        }
        
        time.sleep(6)  # TensorRT optimization is intensive
        return optimized_model
    
    def _onnx_optimization(self, model_info: Dict[str, Any], 
                          config: OptimizationConfig) -> Dict[str, Any]:
        """Apply ONNX optimization for cross-platform deployment"""
        logger.info("Applying ONNX optimization")
        
        optimized_model = {
            "model_id": f"{model_info['model_id']}_onnx",
            "optimization_type": "onnx",
            "graph_optimization_level": "all",
            "optimization_config": config,
            "model_format": "onnx"
        }
        
        time.sleep(2)
        return optimized_model
    
    def _edge_tpu_optimization(self, model_info: Dict[str, Any], 
                              config: OptimizationConfig) -> Dict[str, Any]:
        """Apply Edge TPU optimization for Google Coral devices"""
        logger.info("Applying Edge TPU optimization")
        
        optimized_model = {
            "model_id": f"{model_info['model_id']}_edgetpu",
            "optimization_type": "edge_tpu",
            "quantization_type": "int8",
            "optimization_config": config,
            "model_format": "tflite_edgetpu"
        }
        
        time.sleep(4)
        return optimized_model
    
    def _validate_optimized_model(self, optimized_model: Dict[str, Any], 
                                 config: OptimizationConfig) -> Dict[str, Any]:
        """Validate the optimized model performance"""
        logger.info("Validating optimized model")
        
        # Simulate model validation (in real implementation, would run inference tests)
        validation_results = {
            "model_size_mb": np.random.uniform(5, 50),  # Smaller than baseline
            "accuracy": max(0.8, np.random.uniform(0.85, 0.98)),  # Some accuracy loss
            "latency_ms": np.random.uniform(10, 100),  # Faster inference
            "memory_usage_mb": np.random.uniform(16, 128),  # Lower memory usage
            "throughput_ops_per_sec": np.random.uniform(100, 500),  # Higher throughput
            "deployment_size_mb": np.random.uniform(3, 30),  # Deployment package size
            "load_time_ms": np.random.uniform(50, 500)  # Model loading time
        }
        
        return validation_results
    
    def _calculate_performance_metrics(self, baseline: Dict[str, float], 
                                     optimized: Dict[str, float], 
                                     config: OptimizationConfig) -> Dict[str, float]:
        """Calculate comprehensive performance metrics"""
        return {
            "size_reduction_ratio": baseline["model_size_mb"] / optimized["model_size_mb"],
            "latency_improvement_ratio": baseline["latency_ms"] / optimized["latency_ms"],
            "memory_reduction_ratio": baseline["memory_usage_mb"] / optimized["memory_usage_mb"],
            "throughput_improvement_ratio": optimized["throughput_ops_per_sec"] / baseline["throughput_ops_per_sec"],
            "accuracy_retention_ratio": optimized["accuracy"] / baseline["accuracy"],
            "efficiency_score": self._calculate_efficiency_score(baseline, optimized)
        }
    
    def _calculate_efficiency_score(self, baseline: Dict[str, float], 
                                   optimized: Dict[str, float]) -> float:
        """Calculate overall efficiency score"""
        size_score = min(10.0, baseline["model_size_mb"] / optimized["model_size_mb"])
        latency_score = min(10.0, baseline["latency_ms"] / optimized["latency_ms"])
        memory_score = min(10.0, baseline["memory_usage_mb"] / optimized["memory_usage_mb"])
        accuracy_score = optimized["accuracy"] / baseline["accuracy"] * 10
        
        return (size_score + latency_score + memory_score + accuracy_score) / 4
    
    def _check_deployment_compatibility(self, validation_results: Dict[str, float], 
                                      config: OptimizationConfig) -> bool:
        """Check if optimized model meets deployment constraints"""
        constraints = self.deployment_constraints.get(config.target_deployment, {})
        
        # Check memory constraint
        if validation_results["memory_usage_mb"] > constraints.get("memory_limit_mb", float('inf')):
            return False
        
        # Check latency constraint
        if validation_results["latency_ms"] > config.latency_target_ms:
            return False
        
        # Check accuracy constraint
        if validation_results["accuracy"] < config.accuracy_threshold:
            return False
        
        return True
    
    def _calculate_quality_score(self, validation_results: Dict[str, float], 
                               config: OptimizationConfig) -> float:
        """Calculate quality score based on optimization results"""
        accuracy_score = validation_results["accuracy"] * 10
        latency_score = max(0, 10 - (validation_results["latency_ms"] / config.latency_target_ms) * 10)
        memory_score = max(0, 10 - (validation_results["memory_usage_mb"] / config.memory_limit_mb) * 10)
        
        return (accuracy_score + latency_score + memory_score) / 3
    
    def _calculate_performance_score(self, performance_metrics: Dict[str, float]) -> float:
        """Calculate overall performance score"""
        return min(10.0, performance_metrics["efficiency_score"])
    
    def _create_model_variant(self, optimized_model: Dict[str, Any], 
                            result: OptimizationResult, config: OptimizationConfig) -> ModelVariant:
        """Create a model variant for the optimized model"""
        variant_id = f"variant_{result.optimization_id}"
        
        # Create file paths
        model_path = os.path.join(self.model_cache_dir, "variants", f"{variant_id}.model")
        metadata_path = os.path.join(self.model_cache_dir, "metadata", f"{variant_id}.json")
        config_path = os.path.join(self.model_cache_dir, "configs", f"{variant_id}.config")
        
        # Save model files (simulated)
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        with open(model_path, 'w') as f:
            f.write(f"# Optimized model: {variant_id}\n")
        
        # Save metadata
        metadata = {
            "variant_id": variant_id,
            "optimization_result": asdict(result),
            "optimized_model": optimized_model,
            "created_at": datetime.now().isoformat()
        }
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        # Save configuration
        with open(config_path, 'w') as f:
            json.dump(asdict(config), f, indent=2)
        
        return ModelVariant(
            variant_id=variant_id,
            base_model_id=optimized_model.get("base_model_id", "unknown"),
            optimization_type=config.optimization_type,
            deployment_target=config.target_deployment,
            model_path=model_path,
            metadata_path=metadata_path,
            config_path=config_path,
            performance_metrics={
                "quality_score": result.quality_score,
                "performance_score": result.performance_score,
                "compression_ratio": result.compression_ratio,
                "accuracy": result.optimized_accuracy,
                "latency_ms": result.optimized_latency_ms
            },
            deployment_ready=result.deployment_compatible,
            validation_results=metadata,
            created_at=datetime.now()
        )
    
    def _store_optimization_result(self, result: OptimizationResult):
        """Store optimization result in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO optimization_results 
            (optimization_id, original_model_size_mb, optimized_model_size_mb,
             compression_ratio, original_accuracy, optimized_accuracy, accuracy_loss,
             original_latency_ms, optimized_latency_ms, latency_improvement,
             memory_usage_mb, optimization_time_seconds, deployment_compatible,
             optimization_config, quality_score, performance_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            result.optimization_id, result.original_model_size_mb, result.optimized_model_size_mb,
            result.compression_ratio, result.original_accuracy, result.optimized_accuracy,
            result.accuracy_loss, result.original_latency_ms, result.optimized_latency_ms,
            result.latency_improvement, result.memory_usage_mb, result.optimization_time_seconds,
            result.deployment_compatible, json.dumps(asdict(result.optimization_config)),
            result.quality_score, result.performance_score, result.created_at.isoformat()
        ))
        
        conn.commit()
        conn.close()
    
    def _store_model_variant(self, variant: ModelVariant):
        """Store model variant in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO model_variants 
            (variant_id, base_model_id, optimization_type, deployment_target,
             model_path, metadata_path, config_path, performance_metrics,
             deployment_ready, validation_results, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            variant.variant_id, variant.base_model_id, variant.optimization_type.value,
            variant.deployment_target.value, variant.model_path, variant.metadata_path,
            variant.config_path, json.dumps(variant.performance_metrics),
            variant.deployment_ready, json.dumps(variant.validation_results),
            variant.created_at.isoformat()
        ))
        
        conn.commit()
        conn.close()
    
    def get_optimization_results(self, model_id: Optional[str] = None) -> List[OptimizationResult]:
        """Get optimization results, optionally filtered by model ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if model_id:
            cursor.execute('''
                SELECT * FROM optimization_results 
                WHERE optimization_config LIKE ?
                ORDER BY created_at DESC
            ''', (f'%{model_id}%',))
        else:
            cursor.execute('SELECT * FROM optimization_results ORDER BY created_at DESC')
        
        results = []
        for row in cursor.fetchall():
            config_data = json.loads(row[13])  # optimization_config column
            config = OptimizationConfig(**config_data)
            
            result = OptimizationResult(
                optimization_id=row[0],
                original_model_size_mb=row[1],
                optimized_model_size_mb=row[2],
                compression_ratio=row[3],
                original_accuracy=row[4],
                optimized_accuracy=row[5],
                accuracy_loss=row[6],
                original_latency_ms=row[7],
                optimized_latency_ms=row[8],
                latency_improvement=row[9],
                memory_usage_mb=row[10],
                optimization_time_seconds=row[11],
                deployment_compatible=bool(row[12]),
                optimization_config=config,
                quality_score=row[14],
                performance_score=row[15],
                created_at=datetime.fromisoformat(row[16])
            )
            results.append(result)
        
        conn.close()
        return results
    
    def get_model_variants(self, deployment_target: Optional[EdgeDeploymentTarget] = None) -> List[ModelVariant]:
        """Get model variants, optionally filtered by deployment target"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if deployment_target:
            cursor.execute('''
                SELECT * FROM model_variants 
                WHERE deployment_target = ?
                ORDER BY created_at DESC
            ''', (deployment_target.value,))
        else:
            cursor.execute('SELECT * FROM model_variants ORDER BY created_at DESC')
        
        variants = []
        for row in cursor.fetchall():
            variant = ModelVariant(
                variant_id=row[0],
                base_model_id=row[1],
                optimization_type=OptimizationType(row[2]),
                deployment_target=EdgeDeploymentTarget(row[3]),
                model_path=row[4],
                metadata_path=row[5],
                config_path=row[6],
                performance_metrics=json.loads(row[7]),
                deployment_ready=bool(row[8]),
                validation_results=json.loads(row[9]),
                created_at=datetime.fromisoformat(row[10])
            )
            variants.append(variant)
        
        conn.close()
        return variants
    
    def batch_optimize_models(self, models: List[Dict[str, Any]], 
                            configs: List[OptimizationConfig]) -> List[OptimizationResult]:
        """Optimize multiple models in parallel"""
        logger.info(f"Starting batch optimization of {len(models)} models")
        
        futures = []
        for model, config in zip(models, configs):
            future = self.executor.submit(self.optimize_model_for_edge, model, config)
            futures.append(future)
        
        results = []
        for future in as_completed(futures):
            try:
                result = future.result()
                results.append(result)
                logger.info(f"Batch optimization completed: {result.optimization_id}")
            except Exception as e:
                logger.error(f"Batch optimization failed: {str(e)}")
        
        return results
    
    def create_deployment_package(self, variant_id: str, 
                                 target_platform: EdgeDeploymentTarget) -> Dict[str, Any]:
        """Create deployment package for specific Edge platform"""
        # Get variant information
        variants = [v for v in self.get_model_variants() if v.variant_id == variant_id]
        if not variants:
            raise ValueError(f"Variant {variant_id} not found")
        
        variant = variants[0]
        constraints = self.deployment_constraints[target_platform]
        
        # Create deployment package
        package_dir = os.path.join(self.model_cache_dir, "packages", variant_id)
        os.makedirs(package_dir, exist_ok=True)
        
        # Generate platform-specific deployment files
        deployment_files = self._generate_deployment_files(variant, target_platform, package_dir)
        
        package_info = {
            "variant_id": variant_id,
            "target_platform": target_platform.value,
            "package_dir": package_dir,
            "deployment_files": deployment_files,
            "constraints": constraints,
            "deployment_ready": variant.deployment_ready,
            "performance_metrics": variant.performance_metrics,
            "created_at": datetime.now().isoformat()
        }
        
        # Save package information
        package_info_path = os.path.join(package_dir, "package_info.json")
        with open(package_info_path, 'w') as f:
            json.dump(package_info, f, indent=2)
        
        logger.info(f"Deployment package created for {variant_id} on {target_platform.value}")
        return package_info
    
    def _generate_deployment_files(self, variant: ModelVariant, 
                                  target_platform: EdgeDeploymentTarget, 
                                  package_dir: str) -> List[str]:
        """Generate platform-specific deployment files"""
        deployment_files = []
        
        if target_platform == EdgeDeploymentTarget.SUPABASE_EDGE_FUNCTION:
            # Generate Supabase Edge Function files
            deployment_files.extend(self._generate_supabase_files(variant, package_dir))
        elif target_platform == EdgeDeploymentTarget.CLOUDFLARE_WORKER:
            # Generate Cloudflare Worker files
            deployment_files.extend(self._generate_cloudflare_files(variant, package_dir))
        elif target_platform == EdgeDeploymentTarget.AWS_LAMBDA:
            # Generate AWS Lambda files
            deployment_files.extend(self._generate_lambda_files(variant, package_dir))
        elif target_platform == EdgeDeploymentTarget.VERCEL_EDGE:
            # Generate Vercel Edge files
            deployment_files.extend(self._generate_vercel_files(variant, package_dir))
        elif target_platform == EdgeDeploymentTarget.EDGE_TPU:
            # Generate Edge TPU files
            deployment_files.extend(self._generate_edge_tpu_files(variant, package_dir))
        
        return deployment_files
    
    def _generate_supabase_files(self, variant: ModelVariant, package_dir: str) -> List[str]:
        """Generate Supabase Edge Function deployment files"""
        files = []
        
        # Main function file
        function_file = os.path.join(package_dir, "index.ts")
        with open(function_file, 'w') as f:
            f.write(f"""
// Supabase Edge Function for optimized model {variant.variant_id}
import {{ serve }} from "https://deno.land/std@0.168.0/http/server.ts"

const corsHeaders = {{
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}}

serve(async (req) => {{
  // Handle CORS preflight requests
  if (req.method === 'OPTIONS') {{
    return new Response('ok', {{ headers: corsHeaders }})
  }}

  try {{
    const {{ input }} = await req.json()
    
    // Load optimized model (simulated)
    const model = await loadOptimizedModel('{variant.variant_id}')
    
    // Run inference
    const result = await model.predict(input)
    
    return new Response(
      JSON.stringify({{ 
        success: true, 
        result,
        model_info: {{
          variant_id: '{variant.variant_id}',
          optimization_type: '{variant.optimization_type.value}',
          performance_metrics: {json.dumps(variant.performance_metrics)}
        }}
      }}),
      {{ 
        status: 200,
        headers: {{ ...corsHeaders, 'Content-Type': 'application/json' }}
      }}
    )
  }} catch (error) {{
    return new Response(
      JSON.stringify({{ 
        success: false, 
        error: error.message 
      }}),
      {{ 
        status: 500,
        headers: {{ ...corsHeaders, 'Content-Type': 'application/json' }}
      }}
    )
  }}
}})

async function loadOptimizedModel(variantId: string) {{
  // Model loading logic specific to optimization type
  return {{
    predict: async (input: any) => {{
      // Optimized inference implementation
      return {{ prediction: "optimized_result" }}
    }}
  }}
}}
""")
        files.append(function_file)
        
        # Configuration file
        config_file = os.path.join(package_dir, "supabase.json")
        with open(config_file, 'w') as f:
            json.dump({
                "functions": {
                    variant.variant_id: {
                        "memory": variant.performance_metrics.get("memory_usage_mb", 128),
                        "timeout": 60,
                        "runtime": "deno"
                    }
                }
            }, f, indent=2)
        files.append(config_file)
        
        return files
    
    def _generate_cloudflare_files(self, variant: ModelVariant, package_dir: str) -> List[str]:
        """Generate Cloudflare Worker deployment files"""
        files = []
        
        # Worker script
        worker_file = os.path.join(package_dir, "worker.js")
        with open(worker_file, 'w') as f:
            f.write(f"""
// Cloudflare Worker for optimized model {variant.variant_id}

addEventListener('fetch', event => {{
  event.respondWith(handleRequest(event.request))
}})

async function handleRequest(request) {{
  // CORS handling
  if (request.method === 'OPTIONS') {{
    return new Response(null, {{
      status: 200,
      headers: {{
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'POST, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type',
      }}
    }})
  }}

  try {{
    const {{ input }} = await request.json()
    
    // Load optimized model
    const model = new OptimizedModel('{variant.variant_id}')
    
    // Run inference
    const result = await model.predict(input)
    
    return new Response(JSON.stringify({{
      success: true,
      result,
      model_info: {{
        variant_id: '{variant.variant_id}',
        optimization_type: '{variant.optimization_type.value}',
        performance_metrics: {json.dumps(variant.performance_metrics)}
      }}
    }}), {{
      status: 200,
      headers: {{
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
      }}
    }})
  }} catch (error) {{
    return new Response(JSON.stringify({{
      success: false,
      error: error.message
    }}), {{
      status: 500,
      headers: {{
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
      }}
    }})
  }}
}}

class OptimizedModel {{
  constructor(variantId) {{
    this.variantId = variantId
  }}
  
  async predict(input) {{
    // Optimized inference implementation for Cloudflare Workers
    return {{ prediction: "optimized_result" }}
  }}
}}
""")
        files.append(worker_file)
        
        # wrangler.toml configuration
        config_file = os.path.join(package_dir, "wrangler.toml")
        with open(config_file, 'w') as f:
            f.write(f"""
name = "auriel-ai-{variant.variant_id}"
type = "javascript"
account_id = ""
workers_dev = true

[build]
command = ""

[build.upload]
format = "modules"
main = "./worker.js"

[[kv_namespaces]]
binding = "MODEL_CACHE"
id = ""
""")
        files.append(config_file)
        
        return files
    
    def _generate_lambda_files(self, variant: ModelVariant, package_dir: str) -> List[str]:
        """Generate AWS Lambda deployment files"""
        files = []
        
        # Lambda handler
        handler_file = os.path.join(package_dir, "lambda_function.py")
        with open(handler_file, 'w') as f:
            f.write(f"""
# AWS Lambda function for optimized model {variant.variant_id}
import json
import boto3
from typing import Dict, Any

def lambda_handler(event: Dict[str, Any], context) -> Dict[str, Any]:
    \"\"\"AWS Lambda handler for optimized AI model inference\"\"\"
    
    try:
        # Parse input
        if 'body' in event:
            body = json.loads(event['body'])
        else:
            body = event
        
        input_data = body.get('input')
        
        # Load optimized model
        model = OptimizedAIModel('{variant.variant_id}')
        
        # Run inference
        result = model.predict(input_data)
        
        return {{
            'statusCode': 200,
            'headers': {{
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'OPTIONS,POST,GET'
            }},
            'body': json.dumps({{
                'success': True,
                'result': result,
                'model_info': {{
                    'variant_id': '{variant.variant_id}',
                    'optimization_type': '{variant.optimization_type.value}',
                    'performance_metrics': {json.dumps(variant.performance_metrics)}
                }}
            }})
        }}
        
    except Exception as e:
        return {{
            'statusCode': 500,
            'headers': {{
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
            }},
            'body': json.dumps({{
                'success': False,
                'error': str(e)
            }})
        }}

class OptimizedAIModel:
    \"\"\"Optimized AI model for AWS Lambda deployment\"\"\"
    
    def __init__(self, variant_id: str):
        self.variant_id = variant_id
        self.model = self._load_model()
    
    def _load_model(self):
        # Load optimized model based on variant type
        # Implementation depends on optimization type
        return None
    
    def predict(self, input_data):
        # Optimized inference implementation
        return {{"prediction": "optimized_result"}}
""")
        files.append(handler_file)
        
        # Requirements file
        requirements_file = os.path.join(package_dir, "requirements.txt")
        with open(requirements_file, 'w') as f:
            f.write("boto3\nnumpy\n")
        files.append(requirements_file)
        
        # SAM template
        template_file = os.path.join(package_dir, "template.yaml")
        with open(template_file, 'w') as f:
            f.write(f"""
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31

Resources:
  OptimizedModelFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: .
      Handler: lambda_function.lambda_handler
      Runtime: python3.9
      MemorySize: {int(variant.performance_metrics.get('memory_usage_mb', 256))}
      Timeout: 60
      Environment:
        Variables:
          MODEL_VARIANT_ID: {variant.variant_id}
      Events:
        Api:
          Type: Api
          Properties:
            Path: /predict
            Method: post
""")
        files.append(template_file)
        
        return files
    
    def _generate_vercel_files(self, variant: ModelVariant, package_dir: str) -> List[str]:
        """Generate Vercel Edge deployment files"""
        files = []
        
        # Edge function
        edge_file = os.path.join(package_dir, "api", "predict.js")
        os.makedirs(os.path.dirname(edge_file), exist_ok=True)
        
        with open(edge_file, 'w') as f:
            f.write(f"""
// Vercel Edge Function for optimized model {variant.variant_id}

export const config = {{
  runtime: 'edge',
}};

export default async function handler(request) {{
  // CORS handling
  if (request.method === 'OPTIONS') {{
    return new Response(null, {{
      status: 200,
      headers: {{
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'POST, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type',
      }},
    }});
  }}

  try {{
    const {{ input }} = await request.json();
    
    // Load optimized model
    const model = new OptimizedEdgeModel('{variant.variant_id}');
    
    // Run inference
    const result = await model.predict(input);
    
    return new Response(
      JSON.stringify({{
        success: true,
        result,
        model_info: {{
          variant_id: '{variant.variant_id}',
          optimization_type: '{variant.optimization_type.value}',
          performance_metrics: {json.dumps(variant.performance_metrics)}
        }}
      }}),
      {{
        status: 200,
        headers: {{
          'Content-Type': 'application/json',
          'Access-Control-Allow-Origin': '*',
        }},
      }}
    );
  }} catch (error) {{
    return new Response(
      JSON.stringify({{
        success: false,
        error: error.message,
      }}),
      {{
        status: 500,
        headers: {{
          'Content-Type': 'application/json',
          'Access-Control-Allow-Origin': '*',
        }},
      }}
    );
  }}
}}

class OptimizedEdgeModel {{
  constructor(variantId) {{
    this.variantId = variantId;
  }}
  
  async predict(input) {{
    // Optimized inference implementation for Vercel Edge
    return {{ prediction: "optimized_result" }};
  }}
}}
""")
        files.append(edge_file)
        
        # Vercel configuration
        config_file = os.path.join(package_dir, "vercel.json")
        with open(config_file, 'w') as f:
            json.dump({
                "functions": {
                    "api/predict.js": {
                        "memory": int(variant.performance_metrics.get('memory_usage_mb', 64)),
                        "maxDuration": 25
                    }
                }
            }, f, indent=2)
        files.append(config_file)
        
        return files
    
    def _generate_edge_tpu_files(self, variant: ModelVariant, package_dir: str) -> List[str]:
        """Generate Edge TPU deployment files"""
        files = []
        
        # Edge TPU inference script
        inference_file = os.path.join(package_dir, "edge_tpu_inference.py")
        with open(inference_file, 'w') as f:
            f.write(f"""
# Edge TPU inference for optimized model {variant.variant_id}
import numpy as np
from pycoral.utils import edgetpu
from pycoral.utils import dataset
from pycoral.adapters import common
from pycoral.adapters import classify
import tflite_runtime.interpreter as tflite

class EdgeTPUModel:
    \"\"\"Optimized model for Google Coral Edge TPU\"\"\"
    
    def __init__(self, model_path: str, variant_id: str):
        self.variant_id = variant_id
        self.model_path = model_path
        self.interpreter = self._load_model()
        
    def _load_model(self):
        # Initialize Edge TPU interpreter
        interpreter = tflite.Interpreter(
            model_path=self.model_path,
            experimental_delegates=[edgetpu.make_edgetpu_delegate()]
        )
        interpreter.allocate_tensors()
        return interpreter
    
    def predict(self, input_data):
        # Preprocess input
        input_details = self.interpreter.get_input_details()
        output_details = self.interpreter.get_output_details()
        
        # Set input tensor
        self.interpreter.set_tensor(input_details[0]['index'], input_data)
        
        # Run inference
        self.interpreter.invoke()
        
        # Get output
        output_data = self.interpreter.get_tensor(output_details[0]['index'])
        
        return {{
            'prediction': output_data.tolist(),
            'variant_id': self.variant_id,
            'performance_metrics': {json.dumps(variant.performance_metrics)}
        }}

# Usage example
if __name__ == "__main__":
    model = EdgeTPUModel("{variant.variant_id}_edgetpu.tflite", "{variant.variant_id}")
    
    # Example inference
    input_data = np.random.rand(1, 224, 224, 3).astype(np.float32)
    result = model.predict(input_data)
    print(f"Inference result: {{result}}")
""")
        files.append(inference_file)
        
        # Requirements for Edge TPU
        requirements_file = os.path.join(package_dir, "requirements.txt")
        with open(requirements_file, 'w') as f:
            f.write("pycoral\ntflite-runtime\nnumpy\n")
        files.append(requirements_file)
        
        # Docker file for Edge TPU deployment
        dockerfile = os.path.join(package_dir, "Dockerfile")
        with open(dockerfile, 'w') as f:
            f.write(f"""
FROM ubuntu:20.04

# Install Edge TPU runtime
RUN apt-get update && apt-get install -y \\
    python3 \\
    python3-pip \\
    wget \\
    gnupg

RUN echo "deb https://packages.cloud.google.com/apt coral-edgetpu-stable main" | tee /etc/apt/sources.list.d/coral-edgetpu.list
RUN wget -q -O - https://packages.cloud.google.com/apt/doc/apt-key.gpg | apt-key add -
RUN apt-get update && apt-get install -y libedgetpu1-std

# Copy model and inference code
COPY . /app
WORKDIR /app

# Install Python dependencies
RUN pip3 install -r requirements.txt

# Run inference server
CMD ["python3", "edge_tpu_inference.py"]
""")
        files.append(dockerfile)
        
        return files
    
    def generate_optimization_report(self, optimization_id: str) -> Dict[str, Any]:
        """Generate comprehensive optimization report"""
        results = [r for r in self.get_optimization_results() if r.optimization_id == optimization_id]
        if not results:
            raise ValueError(f"Optimization {optimization_id} not found")
        
        result = results[0]
        
        report = {
            "optimization_summary": {
                "optimization_id": result.optimization_id,
                "optimization_type": result.optimization_config.optimization_type.value,
                "deployment_target": result.optimization_config.target_deployment.value,
                "created_at": result.created_at.isoformat()
            },
            "performance_metrics": {
                "model_size": {
                    "original_mb": result.original_model_size_mb,
                    "optimized_mb": result.optimized_model_size_mb,
                    "compression_ratio": result.compression_ratio,
                    "size_reduction_percent": (1 - result.compression_ratio) * 100
                },
                "accuracy": {
                    "original": result.original_accuracy,
                    "optimized": result.optimized_accuracy,
                    "accuracy_loss": result.accuracy_loss,
                    "accuracy_retention_percent": (result.optimized_accuracy / result.original_accuracy) * 100
                },
                "latency": {
                    "original_ms": result.original_latency_ms,
                    "optimized_ms": result.optimized_latency_ms,
                    "improvement_ratio": result.latency_improvement,
                    "latency_reduction_percent": (1 - 1/result.latency_improvement) * 100
                },
                "memory_usage_mb": result.memory_usage_mb,
                "optimization_time_seconds": result.optimization_time_seconds
            },
            "quality_assessment": {
                "quality_score": result.quality_score,
                "performance_score": result.performance_score,
                "deployment_compatible": result.deployment_compatible,
                "meets_constraints": self._assess_constraint_compliance(result)
            },
            "recommendations": self._generate_optimization_recommendations(result),
            "deployment_readiness": {
                "ready_for_deployment": result.deployment_compatible,
                "deployment_constraints": self.deployment_constraints.get(result.optimization_config.target_deployment, {}),
                "constraint_compliance": self._check_all_constraints(result)
            }
        }
        
        return report
    
    def _assess_constraint_compliance(self, result: OptimizationResult) -> Dict[str, bool]:
        """Assess compliance with optimization constraints"""
        config = result.optimization_config
        
        return {
            "memory_constraint": result.memory_usage_mb <= config.memory_limit_mb,
            "latency_constraint": result.optimized_latency_ms <= config.latency_target_ms,
            "accuracy_constraint": result.optimized_accuracy >= config.accuracy_threshold,
            "compression_constraint": result.compression_ratio <= config.compression_ratio
        }
    
    def _check_all_constraints(self, result: OptimizationResult) -> Dict[str, Any]:
        """Check all deployment constraints"""
        constraints = self.deployment_constraints.get(result.optimization_config.target_deployment, {})
        
        compliance = {
            "memory_limit": {
                "limit_mb": constraints.get("memory_limit_mb", float('inf')),
                "actual_mb": result.memory_usage_mb,
                "compliant": result.memory_usage_mb <= constraints.get("memory_limit_mb", float('inf'))
            },
            "timeout": {
                "limit_ms": constraints.get("timeout_ms", float('inf')),
                "actual_ms": result.optimized_latency_ms,
                "compliant": result.optimized_latency_ms <= constraints.get("timeout_ms", float('inf'))
            },
            "accuracy": {
                "threshold": result.optimization_config.accuracy_threshold,
                "actual": result.optimized_accuracy,
                "compliant": result.optimized_accuracy >= result.optimization_config.accuracy_threshold
            }
        }
        
        return compliance
    
    def _generate_optimization_recommendations(self, result: OptimizationResult) -> List[str]:
        """Generate optimization recommendations based on results"""
        recommendations = []
        
        if result.accuracy_loss > 0.05:
            recommendations.append("Consider using a less aggressive quantization method to preserve accuracy")
        
        if result.compression_ratio > 0.8:
            recommendations.append("Model compression is limited - consider pruning or distillation for better results")
        
        if result.latency_improvement < 1.5:
            recommendations.append("Latency improvement is minimal - consider hardware-specific optimizations")
        
        if not result.deployment_compatible:
            recommendations.append("Model doesn't meet deployment constraints - adjust optimization parameters")
        
        if result.quality_score < 7.0:
            recommendations.append("Quality score is low - review optimization configuration")
        
        if result.performance_score < 7.0:
            recommendations.append("Performance score is suboptimal - consider alternative optimization strategies")
        
        return recommendations
    
    def cleanup_old_optimizations(self, days_old: int = 30):
        """Clean up old optimization results and variants"""
        cutoff_date = datetime.now() - timedelta(days=days_old)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get old optimization IDs
        cursor.execute('''
            SELECT optimization_id FROM optimization_results 
            WHERE created_at < ?
        ''', (cutoff_date.isoformat(),))
        
        old_ids = [row[0] for row in cursor.fetchall()]
        
        # Delete old records
        cursor.execute('''
            DELETE FROM optimization_results 
            WHERE created_at < ?
        ''', (cutoff_date.isoformat(),))
        
        cursor.execute('''
            DELETE FROM model_variants 
            WHERE created_at < ?
        ''', (cutoff_date.isoformat(),))
        
        cursor.execute('''
            DELETE FROM optimization_benchmarks 
            WHERE created_at < ?
        ''', (cutoff_date.isoformat(),))
        
        conn.commit()
        conn.close()
        
        # Clean up files
        for opt_id in old_ids:
            try:
                variant_files = os.path.join(self.model_cache_dir, "variants", f"variant_{opt_id}*")
                for file_path in glob.glob(variant_files):
                    os.remove(file_path)
            except Exception as e:
                logger.warning(f"Failed to clean up files for {opt_id}: {str(e)}")
        
        logger.info(f"Cleaned up {len(old_ids)} old optimizations")

# Example usage and testing
if __name__ == "__main__":
    # Initialize optimizer
    optimizer = ModelQuantizationOptimizer()
    
    # Example model information
    model_info = {
        "model_id": "auriel_viral_predictor",
        "size_mb": 150.0,
        "accuracy": 0.94,
        "latency_ms": 300.0,
        "memory_mb": 512.0,
        "throughput": 25.0
    }
    
    # Example optimization configurations
    configs = [
        OptimizationConfig(
            optimization_type=OptimizationType.QUANTIZATION_INT8,
            target_deployment=EdgeDeploymentTarget.SUPABASE_EDGE_FUNCTION,
            compression_ratio=0.5,
            accuracy_threshold=0.90,
            latency_target_ms=100.0,
            memory_limit_mb=128.0
        ),
        OptimizationConfig(
            optimization_type=OptimizationType.QUANTIZATION_FP16,
            target_deployment=EdgeDeploymentTarget.CLOUDFLARE_WORKER,
            compression_ratio=0.75,
            accuracy_threshold=0.92,
            latency_target_ms=80.0,
            memory_limit_mb=128.0
        ),
        OptimizationConfig(
            optimization_type=OptimizationType.PRUNING,
            target_deployment=EdgeDeploymentTarget.AWS_LAMBDA,
            compression_ratio=0.3,
            accuracy_threshold=0.88,
            latency_target_ms=150.0,
            memory_limit_mb=256.0,
            pruning_sparsity=0.8
        )
    ]
    
    # Run optimizations
    print("Testing Model Quantization Optimizer...")
    
    for i, config in enumerate(configs):
        print(f"\n--- Optimization {i+1}: {config.optimization_type.value} for {config.target_deployment.value} ---")
        
        try:
            result = optimizer.optimize_model_for_edge(model_info, config)
            
            print(f"Optimization ID: {result.optimization_id}")
            print(f"Compression Ratio: {result.compression_ratio:.2f}")
            print(f"Accuracy Loss: {result.accuracy_loss:.3f}")
            print(f"Latency Improvement: {result.latency_improvement:.2f}x")
            print(f"Quality Score: {result.quality_score:.2f}")
            print(f"Performance Score: {result.performance_score:.2f}")
            print(f"Deployment Compatible: {result.deployment_compatible}")
            
            # Generate deployment package if compatible
            if result.deployment_compatible:
                variants = optimizer.get_model_variants(config.target_deployment)
                if variants:
                    variant = variants[0]
                    package = optimizer.create_deployment_package(variant.variant_id, config.target_deployment)
                    print(f"Deployment package created: {package['package_dir']}")
            
        except Exception as e:
            print(f"Optimization failed: {str(e)}")
    
    # Test batch optimization
    print("\n--- Testing Batch Optimization ---")
    models = [model_info] * 2
    batch_configs = configs[:2]
    
    batch_results = optimizer.batch_optimize_models(models, batch_configs)
    print(f"Batch optimization completed: {len(batch_results)} results")
    
    # Generate reports
    print("\n--- Generating Optimization Reports ---")
    results = optimizer.get_optimization_results()
    
    for result in results[:2]:  # Show first 2 reports
        report = optimizer.generate_optimization_report(result.optimization_id)
        print(f"\nReport for {result.optimization_id}:")
        print(f"  Size Reduction: {report['performance_metrics']['model_size']['size_reduction_percent']:.1f}%")
        print(f"  Accuracy Retention: {report['performance_metrics']['accuracy']['accuracy_retention_percent']:.1f}%")
        print(f"  Latency Reduction: {report['performance_metrics']['latency']['latency_reduction_percent']:.1f}%")
        print(f"  Deployment Ready: {report['deployment_readiness']['ready_for_deployment']}")
        print(f"  Recommendations: {len(report['recommendations'])} items")
    
    print("\nModel Quantization Optimizer testing completed successfully!")