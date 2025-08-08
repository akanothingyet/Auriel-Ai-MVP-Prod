"""
Advanced Circuit Breaker Pattern for AI Service Protection - Checkpoint 12.3.4
===============================================================================

Implements a comprehensive circuit breaker system with failure threshold detection,
circuit opening/closing logic, half-open state testing, and monitoring/alerting
integration for AI service protection.
"""

import asyncio
import logging
import time
import threading
from typing import Dict, Any, Optional, Callable, Awaitable, TypeVar, List, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import functools
import json
from collections import deque

from .error_handler import global_error_handler, ErrorContext, ErrorCategory, ErrorSeverity

logger = logging.getLogger(__name__)

T = TypeVar('T')


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"           # Normal operation, calls pass through
    OPEN = "open"              # Circuit is open, failing fast
    HALF_OPEN = "half_open"    # Testing if service is recovered


class FailureType(Enum):
    """Types of failures tracked by circuit breaker."""
    TIMEOUT = "timeout"
    ERROR = "error"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    NETWORK_ERROR = "network_error"
    SERVICE_UNAVAILABLE = "service_unavailable"


@dataclass
class CircuitBreakerConfig:
    """Advanced configuration for circuit breaker."""
    # Failure thresholds
    failure_threshold: int = 5                    # Failures to open circuit
    success_threshold: int = 3                    # Successes to close from half-open
    failure_rate_threshold: float = 0.5           # Failure rate to open circuit (0.0-1.0)
    minimum_request_threshold: int = 10           # Minimum requests before rate calculation
    
    # Timing configuration
    timeout_duration_ms: int = 60000              # Time to keep circuit open
    half_open_max_calls: int = 3                  # Max calls in half-open state
    slow_call_threshold_ms: int = 10000           # Threshold for slow calls
    
    # Window configuration
    sliding_window_size: int = 100                # Size of sliding window for metrics
    sliding_window_type: str = "count"            # "count" or "time"
    window_duration_ms: int = 60000               # For time-based windows
    
    # Advanced features
    exponential_backoff: bool = True              # Use exponential backoff for open time
    max_backoff_time_ms: int = 300000            # Maximum backoff time (5 minutes)
    automatic_transition_enabled: bool = True     # Auto transition from open to half-open
    
    # Monitoring and alerting
    monitoring_enabled: bool = True
    alert_on_state_change: bool = True
    health_check_interval_ms: int = 30000
    
    # Failure type weights (for weighted failure calculation)
    failure_weights: Dict[FailureType, float] = field(default_factory=lambda: {
        FailureType.TIMEOUT: 1.0,
        FailureType.ERROR: 1.5,
        FailureType.RESOURCE_EXHAUSTION: 2.0,
        FailureType.NETWORK_ERROR: 1.0,
        FailureType.SERVICE_UNAVAILABLE: 2.5
    })


@dataclass
class CallMetrics:
    """Metrics for a single call."""
    timestamp: datetime
    duration_ms: int
    success: bool
    failure_type: Optional[FailureType] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None


@dataclass
class CircuitMetrics:
    """Comprehensive metrics for circuit breaker."""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    slow_calls: int = 0
    circuit_opens: int = 0
    circuit_closes: int = 0
    half_open_attempts: int = 0
    time_in_open_state_ms: int = 0
    time_in_half_open_state_ms: int = 0
    last_failure_time: Optional[datetime] = None
    last_success_time: Optional[datetime] = None
    current_failure_streak: int = 0
    max_failure_streak: int = 0
    average_response_time_ms: float = 0.0
    
    def update_call_metrics(self, call: CallMetrics):
        """Update metrics based on a call."""
        self.total_calls += 1
        
        if call.success:
            self.successful_calls += 1
            self.last_success_time = call.timestamp
            self.current_failure_streak = 0
        else:
            self.failed_calls += 1
            self.last_failure_time = call.timestamp
            self.current_failure_streak += 1
            self.max_failure_streak = max(self.max_failure_streak, self.current_failure_streak)
        
        if call.duration_ms > 0:
            # Update rolling average
            total_time = self.average_response_time_ms * (self.total_calls - 1) + call.duration_ms
            self.average_response_time_ms = total_time / self.total_calls
    
    @property
    def failure_rate(self) -> float:
        """Calculate current failure rate."""
        if self.total_calls == 0:
            return 0.0
        return self.failed_calls / self.total_calls
    
    @property
    def success_rate(self) -> float:
        """Calculate current success rate."""
        return 1.0 - self.failure_rate


class SlidingWindow:
    """Sliding window for tracking call metrics."""
    
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.calls: deque[CallMetrics] = deque(maxlen=config.sliding_window_size)
        self._lock = threading.Lock()
    
    def add_call(self, call: CallMetrics):
        """Add a call to the sliding window."""
        with self._lock:
            self.calls.append(call)
    
    def get_metrics_in_window(self) -> Dict[str, Any]:
        """Get metrics for calls in current window."""
        with self._lock:
            if not self.calls:
                return {
                    "total_calls": 0,
                    "successful_calls": 0,
                    "failed_calls": 0,
                    "failure_rate": 0.0,
                    "average_duration_ms": 0.0
                }
            
            # Filter by time window if time-based
            current_time = datetime.now()
            if self.config.sliding_window_type == "time":
                cutoff_time = current_time - timedelta(milliseconds=self.config.window_duration_ms)
                valid_calls = [call for call in self.calls if call.timestamp >= cutoff_time]
            else:
                valid_calls = list(self.calls)
            
            if not valid_calls:
                return {
                    "total_calls": 0,
                    "successful_calls": 0,
                    "failed_calls": 0,
                    "failure_rate": 0.0,
                    "average_duration_ms": 0.0
                }
            
            total_calls = len(valid_calls)
            successful_calls = sum(1 for call in valid_calls if call.success)
            failed_calls = total_calls - successful_calls
            failure_rate = failed_calls / total_calls if total_calls > 0 else 0.0
            average_duration = sum(call.duration_ms for call in valid_calls) / total_calls
            
            return {
                "total_calls": total_calls,
                "successful_calls": successful_calls,
                "failed_calls": failed_calls,
                "failure_rate": failure_rate,
                "average_duration_ms": average_duration,
                "window_start": valid_calls[0].timestamp.isoformat() if valid_calls else None,
                "window_end": valid_calls[-1].timestamp.isoformat() if valid_calls else None
            }


class StateTransitionHandler:
    """Handles circuit breaker state transitions."""
    
    def __init__(self, circuit_name: str, config: CircuitBreakerConfig):
        self.circuit_name = circuit_name
        self.config = config
        self.transition_callbacks: List[Callable[[CircuitState, CircuitState], None]] = []
    
    def register_transition_callback(self, callback: Callable[[CircuitState, CircuitState], None]):
        """Register callback for state transitions."""
        self.transition_callbacks.append(callback)
    
    def handle_transition(self, from_state: CircuitState, to_state: CircuitState, reason: str):
        """Handle state transition with logging and callbacks."""
        logger.info(f"Circuit breaker '{self.circuit_name}' transitioning from {from_state.value} "
                   f"to {to_state.value}: {reason}")
        
        # Execute callbacks
        for callback in self.transition_callbacks:
            try:
                callback(from_state, to_state)
            except Exception as e:
                logger.error(f"Error in state transition callback: {e}")
        
        # Send alerts if configured
        if self.config.alert_on_state_change:
            self._send_state_change_alert(from_state, to_state, reason)
    
    def _send_state_change_alert(self, from_state: CircuitState, to_state: CircuitState, reason: str):
        """Send alert for state change."""
        # This would integrate with your alerting system
        alert_data = {
            "circuit_name": self.circuit_name,
            "from_state": from_state.value,
            "to_state": to_state.value,
            "reason": reason,
            "timestamp": datetime.now().isoformat(),
            "severity": "warning" if to_state == CircuitState.OPEN else "info"
        }
        
        logger.warning(f"Circuit breaker alert: {json.dumps(alert_data)}")


class AdvancedCircuitBreaker:
    """Advanced circuit breaker implementation for AI service protection."""
    
    def __init__(self, name: str, config: CircuitBreakerConfig):
        self.name = name
        self.config = config
        self.state = CircuitState.CLOSED
        self.sliding_window = SlidingWindow(config)
        self.metrics = CircuitMetrics()
        self.state_handler = StateTransitionHandler(name, config)
        
        # State tracking
        self.state_change_time = datetime.now()
        self.half_open_call_count = 0
        self.open_backoff_multiplier = 1.0
        
        # Thread safety
        self._lock = threading.Lock()
        
        # Health check task
        self._health_check_task = None
        if config.monitoring_enabled:
            self._start_health_monitoring()
        
        logger.info(f"Advanced circuit breaker '{name}' initialized")
    
    def is_call_allowed(self) -> bool:
        """Check if a call is allowed through the circuit breaker."""
        with self._lock:
            current_time = datetime.now()
            
            if self.state == CircuitState.CLOSED:
                return True
            
            elif self.state == CircuitState.OPEN:
                # Check if we should transition to half-open
                time_in_open = (current_time - self.state_change_time).total_seconds() * 1000
                
                # Calculate backoff time
                backoff_time = self.config.timeout_duration_ms
                if self.config.exponential_backoff:
                    backoff_time = min(
                        backoff_time * self.open_backoff_multiplier,
                        self.config.max_backoff_time_ms
                    )
                
                if time_in_open >= backoff_time and self.config.automatic_transition_enabled:
                    self._transition_to_half_open("timeout_duration_reached")
                    return True
                
                return False
            
            elif self.state == CircuitState.HALF_OPEN:
                return self.half_open_call_count < self.config.half_open_max_calls
            
            return False
    
    async def call(self, operation: Callable[[], Awaitable[T]], context: ErrorContext) -> T:
        """Execute operation through circuit breaker."""
        if not self.is_call_allowed():
            raise CircuitBreakerOpenException(f"Circuit breaker '{self.name}' is OPEN")
        
        start_time = datetime.now()
        
        try:
            # Execute the operation
            result = await operation()
            
            # Record successful call
            end_time = datetime.now()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)
            
            call_metrics = CallMetrics(
                timestamp=start_time,
                duration_ms=duration_ms,
                success=True
            )
            
            self._record_call(call_metrics)
            self._handle_success()
            
            return result
            
        except Exception as e:
            # Record failed call
            end_time = datetime.now()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)
            
            failure_type = self._classify_failure(e, context)
            error_code = global_error_handler.classifier.classify_error(e, context)
            
            call_metrics = CallMetrics(
                timestamp=start_time,
                duration_ms=duration_ms,
                success=False,
                failure_type=failure_type,
                error_code=error_code,
                error_message=str(e)
            )
            
            self._record_call(call_metrics)
            self._handle_failure(failure_type)
            
            raise
    
    def _record_call(self, call: CallMetrics):
        """Record call metrics."""
        self.sliding_window.add_call(call)
        self.metrics.update_call_metrics(call)
        
        # Check for slow calls
        if call.duration_ms > self.config.slow_call_threshold_ms:
            self.metrics.slow_calls += 1
    
    def _handle_success(self):
        """Handle successful call."""
        with self._lock:
            if self.state == CircuitState.HALF_OPEN:
                self.half_open_call_count += 1
                
                # Check if we should close the circuit
                window_metrics = self.sliding_window.get_metrics_in_window()
                successful_calls_in_window = window_metrics["successful_calls"]
                
                if successful_calls_in_window >= self.config.success_threshold:
                    self._transition_to_closed("success_threshold_reached")
            
            # Reset backoff multiplier on success
            self.open_backoff_multiplier = 1.0
    
    def _handle_failure(self, failure_type: FailureType):
        """Handle failed call."""
        with self._lock:
            if self.state == CircuitState.HALF_OPEN:
                # Any failure in half-open state reopens the circuit
                self.open_backoff_multiplier *= 2.0  # Increase backoff
                self._transition_to_open("failure_in_half_open_state")
            
            elif self.state == CircuitState.CLOSED:
                # Check if we should open the circuit
                window_metrics = self.sliding_window.get_metrics_in_window()
                
                # Check failure count threshold
                if (self.metrics.current_failure_streak >= self.config.failure_threshold):
                    self._transition_to_open("failure_count_threshold_exceeded")
                    return
                
                # Check failure rate threshold (if we have enough requests)
                if (window_metrics["total_calls"] >= self.config.minimum_request_threshold and
                    window_metrics["failure_rate"] >= self.config.failure_rate_threshold):
                    self._transition_to_open("failure_rate_threshold_exceeded")
                    return
                
                # Check weighted failure threshold
                if self._calculate_weighted_failure_score() >= self.config.failure_threshold:
                    self._transition_to_open("weighted_failure_threshold_exceeded")
    
    def _calculate_weighted_failure_score(self) -> float:
        """Calculate weighted failure score based on failure types."""
        if not self.sliding_window.calls:
            return 0.0
        
        score = 0.0
        for call in self.sliding_window.calls:
            if not call.success and call.failure_type:
                weight = self.config.failure_weights.get(call.failure_type, 1.0)
                score += weight
        
        return score
    
    def _classify_failure(self, error: Exception, context: ErrorContext) -> FailureType:
        """Classify the type of failure."""
        error_code = global_error_handler.classifier.classify_error(error, context)
        
        # Map error codes to failure types
        error_type_mapping = {
            "AI_INF_002": FailureType.TIMEOUT,
            "AI_RES_001": FailureType.RESOURCE_EXHAUSTION,
            "AI_RES_002": FailureType.RESOURCE_EXHAUSTION,
            "AI_RES_003": FailureType.RESOURCE_EXHAUSTION,
            "AI_NET_001": FailureType.SERVICE_UNAVAILABLE,
            "AI_NET_002": FailureType.NETWORK_ERROR,
        }
        
        return error_type_mapping.get(error_code, FailureType.ERROR)
    
    def _transition_to_open(self, reason: str):
        """Transition circuit to OPEN state."""
        old_state = self.state
        self.state = CircuitState.OPEN
        self.state_change_time = datetime.now()
        self.metrics.circuit_opens += 1
        self.half_open_call_count = 0
        
        self.state_handler.handle_transition(old_state, CircuitState.OPEN, reason)
    
    def _transition_to_half_open(self, reason: str):
        """Transition circuit to HALF_OPEN state."""
        old_state = self.state
        self.state = CircuitState.HALF_OPEN
        self.state_change_time = datetime.now()
        self.metrics.half_open_attempts += 1
        self.half_open_call_count = 0
        
        self.state_handler.handle_transition(old_state, CircuitState.HALF_OPEN, reason)
    
    def _transition_to_closed(self, reason: str):
        """Transition circuit to CLOSED state."""
        old_state = self.state
        self.state = CircuitState.CLOSED
        self.state_change_time = datetime.now()
        self.metrics.circuit_closes += 1
        self.half_open_call_count = 0
        self.open_backoff_multiplier = 1.0
        
        self.state_handler.handle_transition(old_state, CircuitState.CLOSED, reason)
    
    def force_open(self, reason: str = "manual_override"):
        """Manually force circuit to OPEN state."""
        with self._lock:
            if self.state != CircuitState.OPEN:
                self._transition_to_open(reason)
    
    def force_close(self, reason: str = "manual_override"):
        """Manually force circuit to CLOSED state."""
        with self._lock:
            if self.state != CircuitState.CLOSED:
                self._transition_to_closed(reason)
    
    def reset(self):
        """Reset circuit breaker to initial state."""
        with self._lock:
            old_state = self.state
            self.state = CircuitState.CLOSED
            self.state_change_time = datetime.now()
            self.half_open_call_count = 0
            self.open_backoff_multiplier = 1.0
            self.metrics = CircuitMetrics()
            self.sliding_window = SlidingWindow(self.config)
            
            self.state_handler.handle_transition(old_state, CircuitState.CLOSED, "manual_reset")
    
    def get_state(self) -> Dict[str, Any]:
        """Get comprehensive circuit breaker state."""
        with self._lock:
            window_metrics = self.sliding_window.get_metrics_in_window()
            
            return {
                "name": self.name,
                "state": self.state.value,
                "state_change_time": self.state_change_time.isoformat(),
                "time_in_current_state_ms": int((datetime.now() - self.state_change_time).total_seconds() * 1000),
                "is_call_allowed": self.is_call_allowed(),
                "half_open_call_count": self.half_open_call_count,
                "backoff_multiplier": self.open_backoff_multiplier,
                "metrics": {
                    "total_calls": self.metrics.total_calls,
                    "successful_calls": self.metrics.successful_calls,
                    "failed_calls": self.metrics.failed_calls,
                    "slow_calls": self.metrics.slow_calls,
                    "circuit_opens": self.metrics.circuit_opens,
                    "circuit_closes": self.metrics.circuit_closes,
                    "half_open_attempts": self.metrics.half_open_attempts,
                    "current_failure_streak": self.metrics.current_failure_streak,
                    "max_failure_streak": self.metrics.max_failure_streak,
                    "average_response_time_ms": self.metrics.average_response_time_ms,
                    "failure_rate": self.metrics.failure_rate,
                    "success_rate": self.metrics.success_rate
                },
                "window_metrics": window_metrics,
                "configuration": {
                    "failure_threshold": self.config.failure_threshold,
                    "success_threshold": self.config.success_threshold,
                    "failure_rate_threshold": self.config.failure_rate_threshold,
                    "timeout_duration_ms": self.config.timeout_duration_ms,
                    "sliding_window_size": self.config.sliding_window_size
                }
            }
    
    def _start_health_monitoring(self):
        """Start background health monitoring."""
        async def health_monitor():
            while True:
                try:
                    await asyncio.sleep(self.config.health_check_interval_ms / 1000.0)
                    self._perform_health_check()
                except Exception as e:
                    logger.error(f"Error in health monitoring for circuit '{self.name}': {e}")
        
        self._health_check_task = asyncio.create_task(health_monitor())
    
    def _perform_health_check(self):
        """Perform periodic health check."""
        window_metrics = self.sliding_window.get_metrics_in_window()
        
        # Log health status
        logger.debug(f"Circuit breaker '{self.name}' health check - "
                    f"State: {self.state.value}, "
                    f"Failure rate: {window_metrics['failure_rate']:.2%}, "
                    f"Total calls: {window_metrics['total_calls']}")
        
        # Check for concerning patterns
        if (window_metrics["total_calls"] > 50 and 
            window_metrics["failure_rate"] > 0.3 and 
            self.state == CircuitState.CLOSED):
            logger.warning(f"Circuit breaker '{self.name}' showing high failure rate: "
                          f"{window_metrics['failure_rate']:.2%}")


class CircuitBreakerManager:
    """Manager for multiple circuit breakers."""
    
    def __init__(self):
        self.circuit_breakers: Dict[str, AdvancedCircuitBreaker] = {}
        self.default_config = CircuitBreakerConfig()
        
        # Initialize circuit breakers for AI services
        self._initialize_ai_service_circuit_breakers()
        
        logger.info("CircuitBreakerManager initialized")
    
    def create_circuit_breaker(self, name: str, config: Optional[CircuitBreakerConfig] = None) -> AdvancedCircuitBreaker:
        """Create a new circuit breaker."""
        circuit_config = config or self.default_config
        circuit_breaker = AdvancedCircuitBreaker(name, circuit_config)
        self.circuit_breakers[name] = circuit_breaker
        logger.info(f"Created circuit breaker '{name}'")
        return circuit_breaker
    
    def get_circuit_breaker(self, name: str) -> Optional[AdvancedCircuitBreaker]:
        """Get circuit breaker by name."""
        return self.circuit_breakers.get(name)
    
    def remove_circuit_breaker(self, name: str):
        """Remove circuit breaker."""
        if name in self.circuit_breakers:
            del self.circuit_breakers[name]
            logger.info(f"Removed circuit breaker '{name}'")
    
    def get_all_states(self) -> Dict[str, Dict[str, Any]]:
        """Get states of all circuit breakers."""
        return {name: cb.get_state() for name, cb in self.circuit_breakers.items()}
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health based on circuit breaker states."""
        if not self.circuit_breakers:
            return {"health_score": 100, "status": "healthy", "circuit_breakers": {}}
        
        total_circuits = len(self.circuit_breakers)
        open_circuits = sum(1 for cb in self.circuit_breakers.values() if cb.state == CircuitState.OPEN)
        half_open_circuits = sum(1 for cb in self.circuit_breakers.values() if cb.state == CircuitState.HALF_OPEN)
        
        # Calculate health score
        health_score = 100
        if open_circuits > 0:
            health_score -= (open_circuits / total_circuits) * 50
        if half_open_circuits > 0:
            health_score -= (half_open_circuits / total_circuits) * 20
        
        status = "healthy" if health_score > 80 else "degraded" if health_score > 50 else "critical"
        
        return {
            "health_score": int(health_score),
            "status": status,
            "total_circuits": total_circuits,
            "open_circuits": open_circuits,
            "half_open_circuits": half_open_circuits,
            "closed_circuits": total_circuits - open_circuits - half_open_circuits,
            "circuit_breakers": {name: cb.state.value for name, cb in self.circuit_breakers.items()}
        }
    
    def _initialize_ai_service_circuit_breakers(self):
        """Initialize circuit breakers for AI services."""
        
        # Viral Intelligence Service
        self.create_circuit_breaker("viral_intelligence", CircuitBreakerConfig(
            failure_threshold=5,
            success_threshold=3,
            failure_rate_threshold=0.4,
            timeout_duration_ms=30000,
            sliding_window_size=50
        ))
        
        # Pattern Recognition Service
        self.create_circuit_breaker("pattern_recognition", CircuitBreakerConfig(
            failure_threshold=4,
            success_threshold=2,
            failure_rate_threshold=0.3,
            timeout_duration_ms=45000,
            sliding_window_size=60
        ))
        
        # AI Orchestration Service
        self.create_circuit_breaker("ai_orchestration", CircuitBreakerConfig(
            failure_threshold=3,
            success_threshold=2,
            failure_rate_threshold=0.25,
            timeout_duration_ms=20000,
            sliding_window_size=40
        ))
        
        # Content Moderation Service
        self.create_circuit_breaker("content_moderation", CircuitBreakerConfig(
            failure_threshold=6,
            success_threshold=3,
            failure_rate_threshold=0.35,
            timeout_duration_ms=15000,
            sliding_window_size=80
        ))
        
        # Video Processing Service
        self.create_circuit_breaker("video_processing", CircuitBreakerConfig(
            failure_threshold=2,
            success_threshold=1,
            failure_rate_threshold=0.2,
            timeout_duration_ms=120000,  # 2 minutes
            sliding_window_size=20
        ))
        
        # Face Emotion Detection Service
        self.create_circuit_breaker("face_emotion_detection", CircuitBreakerConfig(
            failure_threshold=4,
            success_threshold=3,
            failure_rate_threshold=0.3,
            timeout_duration_ms=25000,
            sliding_window_size=50
        ))
        
        # Audio Intelligence Service
        self.create_circuit_breaker("audio_intelligence", CircuitBreakerConfig(
            failure_threshold=4,
            success_threshold=2,
            failure_rate_threshold=0.35,
            timeout_duration_ms=35000,
            sliding_window_size=40
        ))


class CircuitBreakerOpenException(Exception):
    """Exception raised when circuit breaker is open."""
    pass


# Decorator for circuit breaker protection
def with_circuit_breaker(service_name: str, config: Optional[CircuitBreakerConfig] = None):
    """Decorator to add circuit breaker protection to async functions."""
    def decorator(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            # Get or create circuit breaker
            circuit_breaker = global_circuit_manager.get_circuit_breaker(service_name)
            if not circuit_breaker:
                circuit_breaker = global_circuit_manager.create_circuit_breaker(service_name, config)
            
            # Create error context
            context = ErrorContext(
                operation_name=func.__name__,
                request_id=kwargs.get('request_id', f"req_{int(datetime.now().timestamp())}"),
                **{k: v for k, v in kwargs.items() if k.startswith('context_')}
            )
            
            # Execute through circuit breaker
            return await circuit_breaker.call(
                lambda: func(*args, **kwargs),
                context
            )
        return wrapper
    return decorator


# Global circuit breaker manager
global_circuit_manager = CircuitBreakerManager()