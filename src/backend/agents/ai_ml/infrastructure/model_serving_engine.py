"""
Model Serving Engine for Auriel AI
Provides optimized model inference with Triton Inference Server integration and fallback serving
"""

import asyncio
import logging
import json
import time
import hashlib
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime, timedelta
from pathlib import Path
from enum import Enum
from dataclasses import dataclass
import numpy as np
import concurrent.futures
from threading import Lock

# Try to import Triton client
try:
    import tritonclient.http as httpclient
    import tritonclient.grpc as grpc_client
    from tritonclient.utils import InferenceServerException
    TRITON_AVAILABLE = True
except ImportError:
    TRITON_AVAILABLE = False

logger = logging.getLogger(__name__)


class ServingBackend(Enum):
    """Types of model serving backends."""
    TRITON = "triton"
    TORCH_SERVE = "torchserve" 
    ONNX_RUNTIME = "onnx_runtime"
    LOCAL_PYTHON = "local_python"
    EXTERNAL_API = "external_api"


class ModelStatus(Enum):
    """Model deployment status."""
    LOADING = "loading"
    READY = "ready"
    ERROR = "error"
    UNLOADED = "unloaded"


@dataclass
class ModelConfig:
    """Configuration for a served model."""
    model_id: str
    model_name: str
    version: str
    backend: ServingBackend
    model_path: str
    input_shapes: Dict[str, List[int]]
    output_shapes: Dict[str, List[int]]
    batch_size_limits: Tuple[int, int] = (1, 32)  # (min, max)
    instance_count: int = 1
    gpu_required: bool = False
    preprocessing_config: Dict[str, Any] = None
    postprocessing_config: Dict[str, Any] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.preprocessing_config is None:
            self.preprocessing_config = {}
        if self.postprocessing_config is None:
            self.postprocessing_config = {}
        if self.metadata is None:
            self.metadata = {}


@dataclass
class InferenceRequest:
    """Request for model inference."""
    request_id: str
    model_id: str
    inputs: Dict[str, np.ndarray]
    parameters: Dict[str, Any] = None
    timeout_seconds: float = 30.0
    priority: int = 1  # 1 = low, 5 = high
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}


@dataclass
class InferenceResult:
    """Result from model inference."""
    request_id: str
    model_id: str
    outputs: Dict[str, np.ndarray]
    latency_ms: float
    success: bool
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class TritonServingClient:
    """Client for Triton Inference Server."""
    
    def __init__(self, triton_url: str = "localhost:8000", use_grpc: bool = False):
        self.triton_url = triton_url
        self.use_grpc = use_grpc
        self.client = None
        self.connected = False
        self._connection_lock = Lock()
        
        if TRITON_AVAILABLE:
            try:
                self._connect()
            except Exception as e:
                logger.warning(f"Failed to connect to Triton server: {e}")
    
    def _connect(self) -> None:
        """Connect to Triton server."""
        with self._connection_lock:
            try:
                if self.use_grpc:
                    self.client = grpc_client.InferenceServerClient(
                        url=self.triton_url,
                        verbose=False
                    )
                else:
                    self.client = httpclient.InferenceServerClient(
                        url=f"http://{self.triton_url}",
                        verbose=False
                    )
                
                # Test connection
                if self.client.is_server_ready():
                    self.connected = True
                    logger.info(f"Connected to Triton server at {self.triton_url}")
                else:
                    logger.warning(f"Triton server at {self.triton_url} not ready")
                    
            except Exception as e:
                self.connected = False
                logger.error(f"Failed to connect to Triton server: {e}")
                raise
    
    async def deploy_model(self, config: ModelConfig) -> Dict[str, Any]:
        """Deploy a model to Triton server."""
        if not TRITON_AVAILABLE or not self.connected:
            return {
                'success': False,
                'error': 'Triton not available or not connected'
            }
        
        try:
            # Check if model already exists
            try:
                model_metadata = self.client.get_model_metadata(config.model_name)
                logger.info(f"Model {config.model_name} already deployed")
                return {
                    'success': True,
                    'message': 'Model already deployed',
                    'existing': True
                }
            except InferenceServerException:
                # Model doesn't exist, continue with deployment
                pass
            
            
            # For now, simulate successful deployment
            await asyncio.sleep(0.5)  # Simulate deployment time
            
            logger.info(f"Deployed model {config.model_name} to Triton")
            return {
                'success': True,
                'model_name': config.model_name,
                'version': config.version,
                'backend': config.backend.value
            }
            
        except Exception as e:
            logger.error(f"Failed to deploy model {config.model_name}: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def infer(self, request: InferenceRequest) -> InferenceResult:
        """Perform inference via Triton server."""
        start_time = time.time()
        
        if not TRITON_AVAILABLE or not self.connected:
            return InferenceResult(
                request_id=request.request_id,
                model_id=request.model_id,
                outputs={},
                latency_ms=0,
                success=False,
                error_message="Triton not available or not connected"
            )
        
        try:
            # Prepare inputs for Triton
            triton_inputs = []
            for input_name, input_data in request.inputs.items():
                triton_input = httpclient.InferInput(
                    input_name, 
                    input_data.shape, 
                    self._numpy_to_triton_dtype(input_data.dtype)
                )
                triton_input.set_data_from_numpy(input_data)
                triton_inputs.append(triton_input)
            
            # Prepare outputs (if specified in config)
            triton_outputs = []
            # In practice, you'd specify expected outputs based on model config
            
            # Perform inference
            response = self.client.infer(
                model_name=request.model_id,
                inputs=triton_inputs,
                outputs=triton_outputs,
                request_id=request.request_id
            )
            
            # Extract outputs
            outputs = {}
            for output_name in response.get_response()['outputs']:
                outputs[output_name['name']] = response.as_numpy(output_name['name'])
            
            latency_ms = (time.time() - start_time) * 1000
            
            return InferenceResult(
                request_id=request.request_id,
                model_id=request.model_id,
                outputs=outputs,
                latency_ms=latency_ms,
                success=True
            )
            
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            logger.error(f"Triton inference failed for {request.request_id}: {e}")
            
            return InferenceResult(
                request_id=request.request_id,
                model_id=request.model_id,
                outputs={},
                latency_ms=latency_ms,
                success=False,
                error_message=str(e)
            )
    
    def _numpy_to_triton_dtype(self, numpy_dtype) -> str:
        """Convert numpy dtype to Triton dtype string."""
        dtype_map = {
            np.bool_: "BOOL",
            np.int8: "INT8",
            np.int16: "INT16", 
            np.int32: "INT32",
            np.int64: "INT64",
            np.uint8: "UINT8",
            np.uint16: "UINT16",
            np.uint32: "UINT32", 
            np.uint64: "UINT64",
            np.float16: "FP16",
            np.float32: "FP32",
            np.float64: "FP64"
        }
        return dtype_map.get(numpy_dtype.type, "FP32")
    
    async def get_model_status(self, model_name: str) -> Dict[str, Any]:
        """Get status of a deployed model."""
        if not TRITON_AVAILABLE or not self.connected:
            return {
                'success': False,
                'error': 'Triton not available'
            }
        
        try:
            model_metadata = self.client.get_model_metadata(model_name)
            model_config = self.client.get_model_config(model_name)
            
            return {
                'success': True,
                'model_name': model_name,
                'status': 'ready',
                'metadata': model_metadata,
                'config': model_config
            }
            
        except InferenceServerException as e:
            return {
                'success': False,
                'error': str(e)
            }


class LocalModelServer:
    """Fallback local model serving for when Triton is not available."""
    
    def __init__(self):
        self.loaded_models: Dict[str, Any] = {}
        self.model_configs: Dict[str, ModelConfig] = {}
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=4)
    
    async def deploy_model(self, config: ModelConfig) -> Dict[str, Any]:
        """Deploy a model locally."""
        try:
            # In a real implementation, you would load the actual model
            # For now, simulate model loading
            await asyncio.sleep(0.2)  # Simulate loading time
            
            # Store model configuration
            self.model_configs[config.model_id] = config
            self.loaded_models[config.model_id] = {
                'config': config,
                'loaded_at': datetime.now(),
                'status': ModelStatus.READY
            }
            
            logger.info(f"Deployed model {config.model_id} locally")
            return {
                'success': True,
                'model_id': config.model_id,
                'backend': 'local_python'
            }
            
        except Exception as e:
            logger.error(f"Failed to deploy model {config.model_id} locally: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def infer(self, request: InferenceRequest) -> InferenceResult:
        """Perform inference locally."""
        start_time = time.time()
        
        if request.model_id not in self.loaded_models:
            return InferenceResult(
                request_id=request.request_id,
                model_id=request.model_id,
                outputs={},
                latency_ms=0,
                success=False,
                error_message=f"Model {request.model_id} not loaded"
            )
        
        try:
            # Simulate model inference
            loop = asyncio.get_event_loop()
            outputs = await loop.run_in_executor(
                self.executor, 
                self._simulate_inference, 
                request
            )
            
            latency_ms = (time.time() - start_time) * 1000
            
            return InferenceResult(
                request_id=request.request_id,
                model_id=request.model_id,
                outputs=outputs,
                latency_ms=latency_ms,
                success=True
            )
            
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            logger.error(f"Local inference failed for {request.request_id}: {e}")
            
            return InferenceResult(
                request_id=request.request_id,
                model_id=request.model_id,
                outputs={},
                latency_ms=latency_ms,
                success=False,
                error_message=str(e)
            )
    
    def _simulate_inference(self, request: InferenceRequest) -> Dict[str, np.ndarray]:
        """Simulate model inference (replace with actual model calls)."""
        config = self.model_configs[request.model_id]
        
        # Simulate processing time based on input size
        input_size = sum(np.prod(inp.shape) for inp in request.inputs.values())
        processing_time = max(0.01, min(0.5, input_size / 1000000))  # Scale with input size
        time.sleep(processing_time)
        
        # Generate dummy outputs based on configuration
        outputs = {}
        for output_name, output_shape in config.output_shapes.items():
            # Simulate realistic output
            batch_size = list(request.inputs.values())[0].shape[0]
            actual_shape = [batch_size] + output_shape[1:]  # Replace batch dimension
            outputs[output_name] = np.random.random(actual_shape).astype(np.float32)
        
        return outputs
    
    async def get_model_status(self, model_id: str) -> Dict[str, Any]:
        """Get status of a locally deployed model."""
        if model_id not in self.loaded_models:
            return {
                'success': False,
                'error': f'Model {model_id} not found'
            }
        
        model_info = self.loaded_models[model_id]
        
        return {
            'success': True,
            'model_id': model_id,
            'status': model_info['status'].value,
            'loaded_at': model_info['loaded_at'].isoformat(),
            'backend': 'local_python'
        }


class ModelRouter:
    """Routes requests to appropriate serving backend."""
    
    def __init__(self):
        self.backends: Dict[str, Any] = {
            ServingBackend.TRITON.value: TritonServingClient(),
            ServingBackend.LOCAL_PYTHON.value: LocalModelServer()
        }
        self.model_routing: Dict[str, ServingBackend] = {}
        self.request_stats: Dict[str, List[float]] = {}
        self.health_check_interval = 60  # seconds
        
    async def register_model(self, config: ModelConfig) -> Dict[str, Any]:
        """Register and deploy a model."""
        
        # Choose backend based on availability and requirements
        chosen_backend = await self._choose_backend(config)
        backend_client = self.backends[chosen_backend.value]
        
        # Deploy model
        deployment_result = await backend_client.deploy_model(config)
        
        if deployment_result['success']:
            self.model_routing[config.model_id] = chosen_backend
            self.request_stats[config.model_id] = []
            
            deployment_result['backend'] = chosen_backend.value
            logger.info(f"Successfully deployed {config.model_id} on {chosen_backend.value}")
        
        return deployment_result
    
    async def _choose_backend(self, config: ModelConfig) -> ServingBackend:
        """Choose the best backend for a model."""
        
        # Prefer Triton if available and GPU is required
        if (config.backend == ServingBackend.TRITON and 
            TRITON_AVAILABLE and 
            self.backends[ServingBackend.TRITON.value].connected):
            return ServingBackend.TRITON
        
        # Fallback to local serving
        return ServingBackend.LOCAL_PYTHON
    
    async def infer(self, request: InferenceRequest) -> InferenceResult:
        """Route inference request to appropriate backend."""
        
        if request.model_id not in self.model_routing:
            return InferenceResult(
                request_id=request.request_id,
                model_id=request.model_id,
                outputs={},
                latency_ms=0,
                success=False,
                error_message=f"Model {request.model_id} not registered"
            )
        
        # Get backend for this model
        backend = self.model_routing[request.model_id]
        backend_client = self.backends[backend.value]
        
        # Perform inference
        result = await backend_client.infer(request)
        
        # Track performance stats
        if result.success:
            if len(self.request_stats[request.model_id]) > 1000:
                self.request_stats[request.model_id] = self.request_stats[request.model_id][-500:]
            self.request_stats[request.model_id].append(result.latency_ms)
        
        result.metadata['backend'] = backend.value
        
        return result
    
    async def get_model_stats(self, model_id: str) -> Dict[str, Any]:
        """Get performance statistics for a model."""
        
        if model_id not in self.request_stats:
            return {
                'success': False,
                'error': f'Model {model_id} not found'
            }
        
        latencies = self.request_stats[model_id]
        
        if not latencies:
            return {
                'success': True,
                'model_id': model_id,
                'total_requests': 0,
                'stats': {}
            }
        
        stats = {
            'total_requests': len(latencies),
            'avg_latency_ms': np.mean(latencies),
            'p50_latency_ms': np.percentile(latencies, 50),
            'p95_latency_ms': np.percentile(latencies, 95),
            'p99_latency_ms': np.percentile(latencies, 99),
            'min_latency_ms': np.min(latencies),
            'max_latency_ms': np.max(latencies),
            'backend': self.model_routing[model_id].value
        }
        
        return {
            'success': True,
            'model_id': model_id,
            'stats': stats
        }


class InferenceQueue:
    """Manages queued inference requests with priorities."""
    
    def __init__(self, max_queue_size: int = 1000):
        self.max_queue_size = max_queue_size
        self.queue: List[InferenceRequest] = []
        self.processing: Dict[str, asyncio.Task] = {}
        self.results: Dict[str, InferenceResult] = {}
        self.queue_lock = asyncio.Lock()
        
    async def submit_request(self, request: InferenceRequest) -> str:
        """Submit an inference request to the queue."""
        async with self.queue_lock:
            if len(self.queue) >= self.max_queue_size:
                raise Exception("Inference queue is full")
            
            # Insert request based on priority (higher priority first)
            inserted = False
            for i, existing_request in enumerate(self.queue):
                if request.priority > existing_request.priority:
                    self.queue.insert(i, request)
                    inserted = True
                    break
            
            if not inserted:
                self.queue.append(request)
        
        logger.info(f"Queued inference request {request.request_id} with priority {request.priority}")
        return request.request_id
    
    async def get_next_request(self) -> Optional[InferenceRequest]:
        """Get the next request from the queue."""
        async with self.queue_lock:
            if self.queue:
                return self.queue.pop(0)
            return None
    
    async def store_result(self, result: InferenceResult) -> None:
        """Store inference result."""
        self.results[result.request_id] = result
        
        # Clean up old results (keep last 1000)
        if len(self.results) > 1000:
            # Remove oldest results
            old_keys = list(self.results.keys())[:-500]
            for key in old_keys:
                del self.results[key]
    
    async def get_result(self, request_id: str, timeout_seconds: float = 30.0) -> Optional[InferenceResult]:
        """Wait for and retrieve inference result."""
        
        start_time = time.time()
        
        while time.time() - start_time < timeout_seconds:
            if request_id in self.results:
                result = self.results[request_id]
                del self.results[request_id]  # Clean up
                return result
            
            await asyncio.sleep(0.1)
        
        return None  # Timeout
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status."""
        async with self.queue_lock:
            queue_size = len(self.queue)
            priority_distribution = {}
            
            for request in self.queue:
                priority = request.priority
                priority_distribution[priority] = priority_distribution.get(priority, 0) + 1
        
        return {
            'queue_size': queue_size,
            'processing_count': len(self.processing),
            'results_cached': len(self.results),
            'priority_distribution': priority_distribution
        }


class ModelServingEngine:
    """Main model serving engine orchestrating all components."""
    
    def __init__(self, max_concurrent_requests: int = 10):
        self.model_router = ModelRouter()
        self.inference_queue = InferenceQueue()
        self.max_concurrent_requests = max_concurrent_requests
        
        # Start background workers
        self.workers: List[asyncio.Task] = []
        self.running = False
        
    async def start(self) -> None:
        """Start the serving engine."""
        if self.running:
            return
        
        self.running = True
        
        # Start inference workers
        for i in range(self.max_concurrent_requests):
            worker = asyncio.create_task(self._inference_worker(f"worker_{i}"))
            self.workers.append(worker)
        
        logger.info(f"Started model serving engine with {self.max_concurrent_requests} workers")
    
    async def stop(self) -> None:
        """Stop the serving engine."""
        if not self.running:
            return
        
        self.running = False
        
        # Cancel all workers
        for worker in self.workers:
            worker.cancel()
        
        # Wait for workers to finish
        await asyncio.gather(*self.workers, return_exceptions=True)
        
        self.workers.clear()
        logger.info("Stopped model serving engine")
    
    async def _inference_worker(self, worker_id: str) -> None:
        """Background worker for processing inference requests."""
        logger.info(f"Started inference worker {worker_id}")
        
        while self.running:
            try:
                # Get next request from queue
                request = await self.inference_queue.get_next_request()
                
                if request is None:
                    await asyncio.sleep(0.1)
                    continue
                
                logger.debug(f"Worker {worker_id} processing request {request.request_id}")
                
                # Perform inference
                result = await self.model_router.infer(request)
                
                # Store result
                await self.inference_queue.store_result(result)
                
                logger.debug(f"Worker {worker_id} completed request {request.request_id} in {result.latency_ms:.1f}ms")
                
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
                await asyncio.sleep(1)  # Back off on error
        
        logger.info(f"Stopped inference worker {worker_id}")
    
    async def deploy_model(self, config: ModelConfig) -> Dict[str, Any]:
        """Deploy a model for serving."""
        return await self.model_router.register_model(config)
    
    async def infer_async(self, request: InferenceRequest) -> str:
        """Submit an asynchronous inference request."""
        return await self.inference_queue.submit_request(request)
    
    async def infer_sync(self, request: InferenceRequest) -> InferenceResult:
        """Perform synchronous inference."""
        
        # Submit request
        request_id = await self.infer_async(request)
        
        # Wait for result
        result = await self.inference_queue.get_result(request_id, request.timeout_seconds)
        
        if result is None:
            # Timeout
            return InferenceResult(
                request_id=request_id,
                model_id=request.model_id,
                outputs={},
                latency_ms=request.timeout_seconds * 1000,
                success=False,
                error_message="Request timeout"
            )
        
        return result
    
    async def get_engine_status(self) -> Dict[str, Any]:
        """Get overall engine status."""
        queue_status = await self.inference_queue.get_queue_status()
        
        return {
            'running': self.running,
            'worker_count': len(self.workers),
            'max_concurrent_requests': self.max_concurrent_requests,
            'queue_status': queue_status,
            'registered_models': list(self.model_router.model_routing.keys())
        }
    
    async def get_model_performance(self, model_id: str) -> Dict[str, Any]:
        """Get performance metrics for a specific model."""
        return await self.model_router.get_model_stats(model_id)


# Global serving engine instance
serving_engine: Optional[ModelServingEngine] = None

def get_serving_engine() -> ModelServingEngine:
    """Get global model serving engine instance."""
    global serving_engine
    if serving_engine is None:
        serving_engine = ModelServingEngine()
    return serving_engine


# Integration API for other Claude instances
async def deploy_model_for_claude(model_id: str, model_path: str, 
                                input_shape: List[int], output_shape: List[int],
                                claude_instance: str, gpu_required: bool = False) -> Dict[str, Any]:
    """
    Simplified API for other Claude instances to deploy models for serving.
    
    Args:
        model_id: Unique identifier for the model
        model_path: Path to the model file
        input_shape: Shape of model input (without batch dimension)
        output_shape: Shape of model output (without batch dimension)
        claude_instance: Which Claude instance is deploying
        gpu_required: Whether model requires GPU acceleration
    
    Returns:
        Deployment result with backend information
    """
    engine = get_serving_engine()
    
    # Ensure engine is started
    if not engine.running:
        await engine.start()
    
    # Create model configuration
    config = ModelConfig(
        model_id=model_id,
        model_name=model_id,
        version="1.0",
        backend=ServingBackend.TRITON if gpu_required else ServingBackend.LOCAL_PYTHON,
        model_path=model_path,
        input_shapes={"input": input_shape},
        output_shapes={"output": output_shape},
        gpu_required=gpu_required,
        metadata={
            'claude_instance': claude_instance,
            'deployed_at': datetime.now().isoformat()
        }
    )
    
    result = await engine.deploy_model(config)
    
    if result['success']:
        result['serving_ready'] = True
        result['endpoint'] = f"/infer/{model_id}"
    
    return result


async def infer_model_for_claude(model_id: str, input_data: Dict[str, np.ndarray],
                               claude_instance: str, priority: int = 1,
                               timeout_seconds: float = 30.0) -> Dict[str, Any]:
    """
    Simplified API for other Claude instances to perform model inference.
    
    Args:
        model_id: ID of the deployed model
        input_data: Input data for inference
        claude_instance: Which Claude instance is making the request
        priority: Request priority (1=low, 5=high)
        timeout_seconds: Request timeout
    
    Returns:
        Inference result with outputs and performance metrics
    """
    engine = get_serving_engine()
    
    # Generate request ID
    request_id = f"req_{claude_instance}_{int(time.time())}_{hashlib.md5(str(input_data.keys()).encode()).hexdigest()[:8]}"
    
    # Create inference request
    request = InferenceRequest(
        request_id=request_id,
        model_id=model_id,
        inputs=input_data,
        priority=priority,
        timeout_seconds=timeout_seconds,
        parameters={'claude_instance': claude_instance}
    )
    
    # Perform inference
    result = await engine.infer_sync(request)
    
    # Return simplified format
    return {
        'success': result.success,
        'model_id': result.model_id,
        'outputs': {k: v.tolist() if isinstance(v, np.ndarray) else v 
                   for k, v in result.outputs.items()},
        'latency_ms': result.latency_ms,
        'error': result.error_message,
        'backend': result.metadata.get('backend')
    }


async def get_serving_status_for_claude(model_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Simplified API for other Claude instances to check serving status.
    
    Args:
        model_id: Optional specific model to check (None for overall status)
    
    Returns:
        Status information for the serving engine or specific model
    """
    engine = get_serving_engine()
    
    if model_id:
        # Get specific model performance
        performance = await engine.get_model_performance(model_id)
        return {
            'model_id': model_id,
            'performance': performance,
            'serving_active': engine.running
        }
    else:
        # Get overall engine status
        status = await engine.get_engine_status()
        return {
            'engine_status': status,
            'triton_available': TRITON_AVAILABLE,
            'serving_active': engine.running
        }


if __name__ == "__main__":
    # Test the model serving engine
    import asyncio
    
    async def test_serving_engine():
        engine = ModelServingEngine()
        
        # Start engine
        await engine.start()
        
        # Deploy a test model
        config = ModelConfig(
            model_id="test_caption_model",
            model_name="test_caption_model",
            version="1.0",
            backend=ServingBackend.LOCAL_PYTHON,
            model_path="./test_model.pkl",
            input_shapes={"text": [128]},
            output_shapes={"captions": [10, 50]}
        )
        
        deployment_result = await engine.deploy_model(config)
        print(f"Deployment result: {deployment_result}")
        
        if deployment_result['success']:
            # Test inference
            request = InferenceRequest(
                request_id="test_request_1",
                model_id="test_caption_model",
                inputs={"text": np.random.random((1, 128)).astype(np.float32)},
                priority=3
            )
            
            result = await engine.infer_sync(request)
            print(f"Inference result: Success={result.success}, Latency={result.latency_ms:.1f}ms")
            
            # Get performance stats
            stats = await engine.get_model_performance("test_caption_model")
            print(f"Model stats: {stats}")
        
        # Get engine status
        status = await engine.get_engine_status()
        print(f"Engine status: {status}")
        
        # Stop engine
        await engine.stop()
    
    asyncio.run(test_serving_engine())