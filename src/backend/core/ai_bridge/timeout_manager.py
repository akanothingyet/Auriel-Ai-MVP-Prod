"""
Timeout Handling and Graceful Degradation Manager - Checkpoint 12.2.4
======================================================================

Implements configurable timeout handling for AI operations with graceful degradation
when AI services are overloaded, including circuit breaker patterns.
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional, Callable, Awaitable, TypeVar, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import threading
from concurrent.futures import TimeoutError
import functools

logger = logging.getLogger(__name__)

T = TypeVar('T')


class TimeoutStrategy(Enum):
    """Timeout handling strategies."""
    FAIL_FAST = "fail_fast"           # Immediate timeout failure
    GRACEFUL_DEGRADATION = "graceful"  # Return partial/cached results
    CIRCUIT_BREAKER = "circuit_breaker"  # Circuit breaker pattern
    RETRY_WITH_BACKOFF = "retry_backoff"  # Exponential backoff retry


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"       # Normal operation
    OPEN = "open"          # Circuit is open, failing fast
    HALF_OPEN = "half_open"  # Testing if service is back


@dataclass
class TimeoutConfig:
    """Configuration for timeout handling."""
    operation_timeout_ms: int = 30000
    connection_timeout_ms: int = 5000
    read_timeout_ms: int = 25000
    strategy: TimeoutStrategy = TimeoutStrategy.GRACEFUL_DEGRADATION
    max_retries: int = 3
    base_delay_ms: int = 1000
    max_delay_ms: int = 30000
    jitter: bool = True
    fallback_enabled: bool = True


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker."""
    failure_threshold: int = 5
    success_threshold: int = 3
    timeout_duration_ms: int = 60000
    half_open_max_calls: int = 3
    reset_timeout_ms: int = 300000  # 5 minutes


@dataclass
class TimeoutMetrics:
    """Metrics for timeout operations."""
    total_operations: int = 0
    timeouts: int = 0
    successes: int = 0
    circuit_breaks: int = 0
    graceful_degradations: int = 0
    last_reset: datetime = field(default_factory=datetime.now)
    
    @property
    def timeout_rate(self) -> float:
        """Calculate timeout rate."""
        if self.total_operations == 0:
            return 0.0
        return self.timeouts / self.total_operations
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.total_operations == 0:
            return 0.0
        return self.successes / self.total_operations


class CircuitBreaker:
    """Circuit breaker implementation for AI service protection."""
    
    def __init__(self, name: str, config: CircuitBreakerConfig):
        self.name = name
        self.config = config
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.half_open_calls = 0
        self._lock = threading.Lock()
        
        logger.info(f"Circuit breaker '{name}' initialized with config: {config}")
    
    def is_call_allowed(self) -> bool:
        """Check if a call is allowed through the circuit breaker."""
        with self._lock:
            if self.state == CircuitState.CLOSED:
                return True
            
            elif self.state == CircuitState.OPEN:
                # Check if we should transition to half-open
                if (self.last_failure_time and 
                    time.time() * 1000 - self.last_failure_time > self.config.timeout_duration_ms):
                    self.state = CircuitState.HALF_OPEN
                    self.half_open_calls = 0
                    logger.info(f"Circuit breaker '{self.name}' transitioning to HALF_OPEN")
                    return True
                return False
            
            elif self.state == CircuitState.HALF_OPEN:
                return self.half_open_calls < self.config.half_open_max_calls
            
            return False
    
    def record_success(self):
        """Record a successful operation."""
        with self._lock:
            if self.state == CircuitState.HALF_OPEN:
                self.success_count += 1
                if self.success_count >= self.config.success_threshold:
                    self.state = CircuitState.CLOSED
                    self.failure_count = 0
                    self.success_count = 0
                    logger.info(f"Circuit breaker '{self.name}' transitioned to CLOSED")
            
            elif self.state == CircuitState.CLOSED:
                self.failure_count = 0  # Reset failure count on success
    
    def record_failure(self):
        """Record a failed operation."""
        with self._lock:
            self.failure_count += 1
            self.last_failure_time = time.time() * 1000
            
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.OPEN
                logger.warning(f"Circuit breaker '{self.name}' transitioned to OPEN from HALF_OPEN")
            
            elif (self.state == CircuitState.CLOSED and 
                  self.failure_count >= self.config.failure_threshold):
                self.state = CircuitState.OPEN
                logger.warning(f"Circuit breaker '{self.name}' transitioned to OPEN after {self.failure_count} failures")
    
    def get_state(self) -> Dict[str, Any]:
        """Get current circuit breaker state."""
        with self._lock:
            return {
                "name": self.name,
                "state": self.state.value,
                "failure_count": self.failure_count,
                "success_count": self.success_count,
                "last_failure_time": self.last_failure_time,
                "is_call_allowed": self.is_call_allowed()
            }


class TimeoutManager:
    """Manages timeout handling and graceful degradation for AI operations."""
    
    def __init__(self, default_config: Optional[TimeoutConfig] = None):
        self.default_config = default_config or TimeoutConfig()
        self.operation_configs: Dict[str, TimeoutConfig] = {}
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.metrics: Dict[str, TimeoutMetrics] = {}
        self.fallback_handlers: Dict[str, Callable] = {}
        self._lock = threading.Lock()
        
        logger.info("TimeoutManager initialized")
    
    def configure_operation(self, operation_name: str, config: TimeoutConfig):
        """Configure timeout settings for a specific operation."""
        self.operation_configs[operation_name] = config
        logger.info(f"Configured timeout for operation '{operation_name}': {config}")
    
    def add_circuit_breaker(self, service_name: str, config: CircuitBreakerConfig):
        """Add a circuit breaker for a service."""
        self.circuit_breakers[service_name] = CircuitBreaker(service_name, config)
        logger.info(f"Added circuit breaker for service '{service_name}'")
    
    def register_fallback(self, operation_name: str, fallback_handler: Callable):
        """Register a fallback handler for an operation."""
        self.fallback_handlers[operation_name] = fallback_handler
        logger.info(f"Registered fallback handler for operation '{operation_name}'")
    
    async def execute_with_timeout(
        self,
        operation_name: str,
        operation: Callable[[], Awaitable[T]],
        service_name: Optional[str] = None,
        **kwargs
    ) -> T:
        """Execute an operation with timeout handling and graceful degradation."""
        config = self.operation_configs.get(operation_name, self.default_config)
        start_time = time.time()
        
        # Initialize metrics if not exists
        if operation_name not in self.metrics:
            self.metrics[operation_name] = TimeoutMetrics()
        
        metrics = self.metrics[operation_name]
        metrics.total_operations += 1
        
        # Check circuit breaker if service specified
        if service_name and service_name in self.circuit_breakers:
            circuit_breaker = self.circuit_breakers[service_name]
            if not circuit_breaker.is_call_allowed():
                metrics.circuit_breaks += 1
                logger.warning(f"Circuit breaker '{service_name}' is OPEN, attempting fallback")
                return await self._handle_circuit_breaker_open(operation_name, **kwargs)
        
        # Execute operation with timeout strategy
        try:
            if config.strategy == TimeoutStrategy.FAIL_FAST:
                result = await self._execute_fail_fast(operation, config)
            elif config.strategy == TimeoutStrategy.GRACEFUL_DEGRADATION:
                result = await self._execute_graceful_degradation(operation_name, operation, config, **kwargs)
            elif config.strategy == TimeoutStrategy.CIRCUIT_BREAKER:
                result = await self._execute_with_circuit_breaker(operation_name, operation, config, service_name, **kwargs)
            elif config.strategy == TimeoutStrategy.RETRY_WITH_BACKOFF:
                result = await self._execute_with_retry(operation, config)
            else:
                result = await self._execute_fail_fast(operation, config)
            
            # Record success
            metrics.successes += 1
            if service_name and service_name in self.circuit_breakers:
                self.circuit_breakers[service_name].record_success()
            
            processing_time = int((time.time() - start_time) * 1000)
            logger.debug(f"Operation '{operation_name}' completed successfully in {processing_time}ms")
            
            return result
            
        except asyncio.TimeoutError:
            metrics.timeouts += 1
            if service_name and service_name in self.circuit_breakers:
                self.circuit_breakers[service_name].record_failure()
            
            processing_time = int((time.time() - start_time) * 1000)
            logger.warning(f"Operation '{operation_name}' timed out after {processing_time}ms")
            
            # Attempt graceful degradation
            if config.fallback_enabled:
                return await self._handle_timeout_fallback(operation_name, **kwargs)
            else:
                raise
        
        except Exception as e:
            if service_name and service_name in self.circuit_breakers:
                self.circuit_breakers[service_name].record_failure()
            
            logger.error(f"Operation '{operation_name}' failed: {e}")
            raise
    
    async def _execute_fail_fast(self, operation: Callable[[], Awaitable[T]], config: TimeoutConfig) -> T:
        """Execute operation with fail-fast timeout."""
        return await asyncio.wait_for(
            operation(),
            timeout=config.operation_timeout_ms / 1000.0
        )
    
    async def _execute_graceful_degradation(
        self,
        operation_name: str,
        operation: Callable[[], Awaitable[T]],
        config: TimeoutConfig,
        **kwargs
    ) -> T:
        """Execute operation with graceful degradation on timeout."""
        try:
            return await asyncio.wait_for(
                operation(),
                timeout=config.operation_timeout_ms / 1000.0
            )
        except asyncio.TimeoutError:
            # Attempt graceful degradation
            self.metrics[operation_name].graceful_degradations += 1
            return await self._handle_timeout_fallback(operation_name, **kwargs)
    
    async def _execute_with_circuit_breaker(
        self,
        operation_name: str,
        operation: Callable[[], Awaitable[T]],
        config: TimeoutConfig,
        service_name: Optional[str],
        **kwargs
    ) -> T:
        """Execute operation with circuit breaker protection."""
        if service_name and service_name in self.circuit_breakers:
            circuit_breaker = self.circuit_breakers[service_name]
            circuit_breaker.half_open_calls += 1
        
        return await self._execute_graceful_degradation(operation_name, operation, config, **kwargs)
    
    async def _execute_with_retry(self, operation: Callable[[], Awaitable[T]], config: TimeoutConfig) -> T:
        """Execute operation with exponential backoff retry."""
        last_exception = None
        delay = config.base_delay_ms
        
        for attempt in range(config.max_retries + 1):
            try:
                return await asyncio.wait_for(
                    operation(),
                    timeout=config.operation_timeout_ms / 1000.0
                )
            except (asyncio.TimeoutError, Exception) as e:
                last_exception = e
                
                if attempt < config.max_retries:
                    # Calculate delay with optional jitter
                    actual_delay = delay
                    if config.jitter:
                        import random
                        actual_delay = delay * (0.5 + 0.5 * random.random())
                    
                    logger.warning(f"Attempt {attempt + 1} failed, retrying in {actual_delay}ms")
                    await asyncio.sleep(actual_delay / 1000.0)
                    
                    # Exponential backoff
                    delay = min(delay * 2, config.max_delay_ms)
        
        # All retries exhausted
        raise last_exception
    
    async def _handle_timeout_fallback(self, operation_name: str, **kwargs) -> Any:
        """Handle timeout with fallback mechanism."""
        if operation_name in self.fallback_handlers:
            try:
                logger.info(f"Executing fallback for operation '{operation_name}'")
                return await self.fallback_handlers[operation_name](**kwargs)
            except Exception as e:
                logger.error(f"Fallback handler failed for operation '{operation_name}': {e}")
                raise
        else:
            # Default fallback - return degraded response
            logger.warning(f"No fallback handler for operation '{operation_name}', returning degraded response")
            return {
                "status": "degraded",
                "message": "Operation timed out, partial results may be available",
                "operation": operation_name,
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _handle_circuit_breaker_open(self, operation_name: str, **kwargs) -> Any:
        """Handle circuit breaker open state."""
        if operation_name in self.fallback_handlers:
            logger.info(f"Circuit breaker open, executing fallback for operation '{operation_name}'")
            return await self.fallback_handlers[operation_name](**kwargs)
        else:
            # Return service unavailable response
            logger.warning(f"Circuit breaker open for operation '{operation_name}', no fallback available")
            return {
                "status": "service_unavailable",
                "message": "Service is temporarily unavailable due to circuit breaker",
                "operation": operation_name,
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def get_metrics(self) -> Dict[str, Dict[str, Any]]:
        """Get timeout and circuit breaker metrics."""
        result = {
            "operations": {},
            "circuit_breakers": {}
        }
        
        # Operation metrics
        for operation_name, metrics in self.metrics.items():
            result["operations"][operation_name] = {
                "total_operations": metrics.total_operations,
                "timeouts": metrics.timeouts,
                "successes": metrics.successes,
                "circuit_breaks": metrics.circuit_breaks,
                "graceful_degradations": metrics.graceful_degradations,
                "timeout_rate": metrics.timeout_rate,
                "success_rate": metrics.success_rate,
                "last_reset": metrics.last_reset.isoformat()
            }
        
        # Circuit breaker metrics
        for service_name, circuit_breaker in self.circuit_breakers.items():
            result["circuit_breakers"][service_name] = circuit_breaker.get_state()
        
        return result
    
    def reset_metrics(self, operation_name: Optional[str] = None):
        """Reset metrics for specific operation or all operations."""
        if operation_name:
            if operation_name in self.metrics:
                self.metrics[operation_name] = TimeoutMetrics()
                logger.info(f"Reset metrics for operation '{operation_name}'")
        else:
            self.metrics.clear()
            logger.info("Reset all operation metrics")
    
    def configure_ai_operations(self):
        """Configure timeout settings for common AI operations."""
        # Viral prediction - medium timeout
        self.configure_operation("predict_viral_score", TimeoutConfig(
            operation_timeout_ms=15000,
            strategy=TimeoutStrategy.GRACEFUL_DEGRADATION,
            fallback_enabled=True
        ))
        
        # Pattern recognition - longer timeout
        self.configure_operation("recognize_patterns", TimeoutConfig(
            operation_timeout_ms=30000,
            strategy=TimeoutStrategy.GRACEFUL_DEGRADATION,
            fallback_enabled=True
        ))
        
        # Content moderation - fast timeout
        self.configure_operation("moderate_content", TimeoutConfig(
            operation_timeout_ms=10000,
            strategy=TimeoutStrategy.FAIL_FAST,
            fallback_enabled=True
        ))
        
        # Video processing - long timeout with circuit breaker
        self.configure_operation("process_video", TimeoutConfig(
            operation_timeout_ms=300000,  # 5 minutes
            strategy=TimeoutStrategy.CIRCUIT_BREAKER,
            fallback_enabled=True
        ))
        
        # Add circuit breakers for AI services
        self.add_circuit_breaker("ai_orchestration", CircuitBreakerConfig(
            failure_threshold=3,
            timeout_duration_ms=30000,
            reset_timeout_ms=180000
        ))
        
        self.add_circuit_breaker("viral_intelligence", CircuitBreakerConfig(
            failure_threshold=5,
            timeout_duration_ms=60000
        ))
        
        self.add_circuit_breaker("pattern_recognition", CircuitBreakerConfig(
            failure_threshold=4,
            timeout_duration_ms=45000
        ))
        
        logger.info("Configured timeout settings for AI operations")


# Decorator for easy timeout handling
def with_timeout(
    operation_name: str,
    service_name: Optional[str] = None,
    timeout_manager: Optional[TimeoutManager] = None
):
    """Decorator to add timeout handling to async functions."""
    def decorator(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            if timeout_manager is None:
                # Use global timeout manager or create default
                manager = TimeoutManager()
            else:
                manager = timeout_manager
            
            return await manager.execute_with_timeout(
                operation_name=operation_name,
                operation=lambda: func(*args, **kwargs),
                service_name=service_name,
                **kwargs
            )
        return wrapper
    return decorator


# Global timeout manager instance
global_timeout_manager = TimeoutManager()
global_timeout_manager.configure_ai_operations()