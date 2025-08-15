"""
Base AI Engine - Foundation for all Auriel AI systems

This module provides the foundational BaseAIEngine class that all AI systems inherit from,
ensuring consistent behavior, error handling, monitoring, and standardized interfaces
across all 48 AI systems in the Auriel ecosystem.

Key Features:
- Standardized initialization pattern
- Error handling and fallback processing
- Metrics collection and monitoring
- Health check capabilities
- Configuration management
- Prometheus metrics integration
"""

import asyncio
import logging
import time
import traceback
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from datetime import datetime

import prometheus_client
from prometheus_client import Counter, Histogram, Gauge

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SystemStatus(Enum):
    """Enumeration for system status states"""
    INITIALIZING = "initializing"
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"

@dataclass
class ProcessingResult:
    """Standardized result container for all AI processing operations"""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    processing_time: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary format"""
        return {
            'success': self.success,
            'data': self.data,
            'error': self.error,
            'processing_time': self.processing_time,
            'metadata': self.metadata or {},
            'confidence_score': self.confidence_score
        }

class MockModel:
    """Mock model class for testing and fallback scenarios"""
    
    def __init__(self, model_name: str = "mock_model"):
        self.model_name = model_name
        self.is_loaded = True
        logger.info(f"MockModel '{model_name}' initialized for testing/fallback")
    
    async def predict(self, input_data: Any) -> Dict[str, Any]:
        """Mock prediction method"""
        await asyncio.sleep(0.1)  # Simulate processing time
        return {
            'prediction': f"Mock result for {type(input_data).__name__}",
            'confidence': 0.5,
            'model_used': self.model_name
        }
    
    def is_ready(self) -> bool:
        """Check if mock model is ready"""
        return self.is_loaded

class BaseAIEngine(ABC):
    """
    Abstract base class for all AI engines in the Auriel system.
    
    Provides standardized initialization, error handling, monitoring,
    and health checking capabilities that all AI systems inherit.
    """
    
    def __init__(self, 
                 engine_name: str,
                 config: Optional[Dict[str, Any]] = None,
                 enable_metrics: bool = True):
        """
        Initialize the base AI engine
        
        Args:
            engine_name: Unique name for this AI engine
            config: Configuration dictionary
            enable_metrics: Whether to enable Prometheus metrics
        """
        self.engine_name = engine_name
        self.config = config or {}
        self.enable_metrics = enable_metrics
        self.status = SystemStatus.INITIALIZING
        self.last_health_check = None
        self.initialization_time = time.time()
        
        # Setup logger for this engine
        self.logger = logging.getLogger(f"{__name__}.{engine_name}")
        
        # Initialize metrics if enabled
        if self.enable_metrics:
            self._setup_metrics()
        
        # Model and processing state
        self.model = None
        self.fallback_model = None
        self.is_initialized = False
        
        logger.info(f"BaseAIEngine '{engine_name}' initializing...")
    
    def _setup_metrics(self):
        """Setup Prometheus metrics for monitoring"""
        try:
            # Counter for total requests
            self.requests_total = Counter(
                'auriel_ai_requests_total',
                'Total number of AI processing requests',
                ['engine_name', 'status']
            )
            
            # Histogram for processing time
            self.processing_duration = Histogram(
                'auriel_ai_processing_duration_seconds',
                'Time spent processing AI requests',
                ['engine_name'],
                buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0]
            )
            
            # Gauge for system health
            self.health_status = Gauge(
                'auriel_ai_health_status',
                'Current health status of AI engine (1=healthy, 0=unhealthy)',
                ['engine_name']
            )
            
            # Counter for errors
            self.errors_total = Counter(
                'auriel_ai_errors_total',
                'Total number of errors in AI processing',
                ['engine_name', 'error_type']
            )
            
            logger.info(f"Prometheus metrics initialized for '{self.engine_name}'")
            
        except Exception as e:
            logger.warning(f"Failed to setup metrics for '{self.engine_name}': {e}")
            self.enable_metrics = False
    
    async def initialize(self) -> bool:
        """
        Initialize the AI engine and load models
        
        Returns:
            bool: True if initialization successful, False otherwise
        """
        try:
            logger.info(f"Initializing AI engine: {self.engine_name}")
            start_time = time.time()
            
            # Load primary model
            model_loaded = await self._load_model()
            
            if not model_loaded:
                logger.warning(f"Failed to load primary model for '{self.engine_name}', using fallback")
                self.model = MockModel(f"{self.engine_name}_fallback")
                self.fallback_model = self.model
            
            # Run initialization health check
            # Handle both async and sync health_check methods
            health_result = self.health_check()
            if asyncio.iscoroutine(health_result):
                health_ok = await health_result
            else:
                health_ok = health_result
            
            if health_ok:
                self.status = SystemStatus.HEALTHY
                self.is_initialized = True
                
                initialization_duration = time.time() - start_time
                logger.info(f"AI engine '{self.engine_name}' initialized successfully in {initialization_duration:.2f}s")
                
                if self.enable_metrics:
                    self.health_status.labels(engine_name=self.engine_name).set(1)
                
                return True
            else:
                self.status = SystemStatus.UNHEALTHY
                logger.error(f"Health check failed for AI engine '{self.engine_name}'")
                return False
                
        except Exception as e:
            self.status = SystemStatus.UNHEALTHY
            logger.error(f"Failed to initialize AI engine '{self.engine_name}': {e}")
            logger.error(traceback.format_exc())
            
            if self.enable_metrics:
                self.errors_total.labels(
                    engine_name=self.engine_name,
                    error_type="initialization_error"
                ).inc()
            
            return False
    
    @abstractmethod
    async def _load_model(self) -> bool:
        """
        Load the AI model(s) for this engine
        
        Returns:
            bool: True if model loaded successfully, False otherwise
        """
        pass
    
    @abstractmethod
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input data through the AI system
        
        Args:
            input_data: The input data to process
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult: Standardized processing result
        """
        pass
    
    async def process_with_monitoring(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input with comprehensive monitoring and error handling
        
        Args:
            input_data: The input data to process
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult: Standardized processing result with monitoring
        """
        start_time = time.time()
        
        try:
            # Check if engine is ready
            if not self.is_ready():
                error_msg = f"AI engine '{self.engine_name}' is not ready for processing"
                logger.error(error_msg)
                
                if self.enable_metrics:
                    self.requests_total.labels(
                        engine_name=self.engine_name,
                        status="not_ready"
                    ).inc()
                
                return ProcessingResult(
                    success=False,
                    error=error_msg,
                    processing_time=time.time() - start_time
                )
            
            # Process the input
            result = await self.process(input_data, **kwargs)
            result.processing_time = time.time() - start_time
            
            # Update metrics
            if self.enable_metrics:
                status = "success" if result.success else "failure"
                self.requests_total.labels(
                    engine_name=self.engine_name,
                    status=status
                ).inc()
                
                self.processing_duration.labels(
                    engine_name=self.engine_name
                ).observe(result.processing_time)
                
                if not result.success:
                    self.errors_total.labels(
                        engine_name=self.engine_name,
                        error_type="processing_error"
                    ).inc()
            
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"Unexpected error in '{self.engine_name}': {str(e)}"
            logger.error(error_msg)
            logger.error(traceback.format_exc())
            
            # Update error metrics
            if self.enable_metrics:
                self.requests_total.labels(
                    engine_name=self.engine_name,
                    status="error"
                ).inc()
                
                self.errors_total.labels(
                    engine_name=self.engine_name,
                    error_type="unexpected_error"
                ).inc()
            
            return ProcessingResult(
                success=False,
                error=error_msg,
                processing_time=processing_time
            )
    
    async def health_check(self) -> bool:
        """
        Perform health check on the AI engine
        
        Returns:
            bool: True if healthy, False otherwise
        """
        try:
            self.last_health_check = datetime.now()
            
            # Check if model is loaded and ready
            if not self.model or not hasattr(self.model, 'is_ready'):
                logger.warning(f"Model not properly loaded for '{self.engine_name}'")
                return False
            
            # Check model readiness
            if hasattr(self.model, 'is_ready') and callable(self.model.is_ready):
                model_ready = self.model.is_ready()
            else:
                # Assume ready if no is_ready method
                model_ready = True
            
            if not model_ready:
                logger.warning(f"Model not ready for '{self.engine_name}'")
                return False
            
            # Run engine-specific health checks
            engine_health = await self._engine_health_check()
            
            # Update status and metrics
            is_healthy = model_ready and engine_health
            
            if is_healthy:
                if self.status == SystemStatus.UNHEALTHY:
                    logger.info(f"AI engine '{self.engine_name}' recovered to healthy status")
                self.status = SystemStatus.HEALTHY
            else:
                if self.status == SystemStatus.HEALTHY:
                    logger.warning(f"AI engine '{self.engine_name}' degraded from healthy status")
                self.status = SystemStatus.UNHEALTHY
            
            if self.enable_metrics:
                self.health_status.labels(engine_name=self.engine_name).set(1 if is_healthy else 0)
            
            return is_healthy
            
        except Exception as e:
            logger.error(f"Health check failed for '{self.engine_name}': {e}")
            self.status = SystemStatus.UNHEALTHY
            
            if self.enable_metrics:
                self.health_status.labels(engine_name=self.engine_name).set(0)
                self.errors_total.labels(
                    engine_name=self.engine_name,
                    error_type="health_check_error"
                ).inc()
            
            return False
    
    async def _engine_health_check(self) -> bool:
        """
        Engine-specific health check implementation
        Override in subclasses for custom health checks
        
        Returns:
            bool: True if engine-specific checks pass
        """
        return True
    
    def is_ready(self) -> bool:
        """
        Check if the AI engine is ready for processing
        
        Returns:
            bool: True if ready, False otherwise
        """
        return (self.is_initialized and 
                self.status in [SystemStatus.HEALTHY, SystemStatus.DEGRADED] and
                self.model is not None)
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get comprehensive status information
        
        Returns:
            Dict containing status information
        """
        return {
            'engine_name': self.engine_name,
            'status': self.status.value,
            'is_ready': self.is_ready(),
            'is_initialized': self.is_initialized,
            'last_health_check': self.last_health_check.isoformat() if self.last_health_check else None,
            'initialization_time': self.initialization_time,
            'uptime': time.time() - self.initialization_time,
            'model_loaded': self.model is not None,
            'fallback_active': isinstance(self.model, MockModel),
            'metrics_enabled': self.enable_metrics
        }
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value
        
        Args:
            key: Configuration key
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        return self.config.get(key, default)
    
    def update_config(self, updates: Dict[str, Any]) -> None:
        """
        Update configuration
        
        Args:
            updates: Dictionary of configuration updates
        """
        self.config.update(updates)
        logger.info(f"Configuration updated for '{self.engine_name}': {list(updates.keys())}")
    
    async def shutdown(self) -> None:
        """Gracefully shutdown the AI engine"""
        try:
            logger.info(f"Shutting down AI engine: {self.engine_name}")
            self.status = SystemStatus.OFFLINE
            
            # Clean up resources
            await self._cleanup_resources()
            
            # Update metrics
            if self.enable_metrics:
                self.health_status.labels(engine_name=self.engine_name).set(0)
            
            logger.info(f"AI engine '{self.engine_name}' shut down successfully")
            
        except Exception as e:
            logger.error(f"Error during shutdown of '{self.engine_name}': {e}")
    
    async def _cleanup_resources(self) -> None:
        """
        Clean up engine-specific resources
        Override in subclasses for custom cleanup
        """
        pass
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name='{self.engine_name}', status='{self.status.value}')>"