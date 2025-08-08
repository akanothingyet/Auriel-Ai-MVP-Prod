"""
AI Bridge Package - Checkpoint 12.1
==================================

Bridge service that connects Supabase Edge Functions to Python AI models.
"""

from .protocol import (
    AIBridgeProtocol,
    AIRequestMessage,
    AIResponseMessage,
    StatusUpdateMessage,
    ErrorMessage,
    MessageType,
    AIOperationType,
    Priority,
    ProcessingMode
)

from .bridge_service import AIBridgeService
from .job_queue import AsyncJobQueue
from .model_manager import ModelManager

# Resilience components - Checkpoint 12.3
from .retry_manager import (
    global_retry_manager,
    RetryManager,
    RetryConfig,
    RetryStrategy,
    with_retry
)

from .circuit_breaker import (
    global_circuit_manager,
    CircuitBreakerManager,
    AdvancedCircuitBreaker,
    CircuitBreakerConfig,
    CircuitState,
    with_circuit_breaker,
    CircuitBreakerOpenException
)

from .performance_monitor import (
    global_performance_monitor,
    PerformanceMonitor,
    AlertSeverity,
    MetricType,
    PerformanceAlert
)

from .error_handler import (
    global_error_handler,
    AIErrorHandler,
    ErrorContext,
    ErrorCategory,
    ErrorSeverity,
    handle_ai_errors
)

from .resilience_orchestrator import (
    global_resilience_orchestrator,
    ResilienceOrchestrator,
    ResilienceConfig,
    with_resilience
)

__all__ = [
    # Core bridge components
    'AIBridgeProtocol',
    'AIRequestMessage', 
    'AIResponseMessage',
    'StatusUpdateMessage',
    'ErrorMessage',
    'MessageType',
    'AIOperationType',
    'Priority',
    'ProcessingMode',
    'AIBridgeService',
    'AsyncJobQueue',
    'ModelManager',
    
    # Resilience components
    'global_retry_manager',
    'RetryManager',
    'RetryConfig',
    'RetryStrategy',
    'with_retry',
    'global_circuit_manager',
    'CircuitBreakerManager',
    'AdvancedCircuitBreaker',
    'CircuitBreakerConfig',
    'CircuitState',
    'with_circuit_breaker',
    'CircuitBreakerOpenException',
    'global_performance_monitor',
    'PerformanceMonitor',
    'AlertSeverity',
    'MetricType',
    'PerformanceAlert',
    'global_error_handler',
    'AIErrorHandler',
    'ErrorContext',
    'ErrorCategory',
    'ErrorSeverity',
    'handle_ai_errors',
    'global_resilience_orchestrator',
    'ResilienceOrchestrator',
    'ResilienceConfig',
    'with_resilience'
]