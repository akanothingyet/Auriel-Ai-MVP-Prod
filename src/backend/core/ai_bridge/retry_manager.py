"""
Retry Logic with Exponential Backoff for AI Operations - Checkpoint 12.3.3
==========================================================================

Implements configurable retry policies for different AI operations with exponential backoff,
jitter, retry limits, and permanent failure detection. Integrates with error handling
and monitoring systems for comprehensive resilience.
"""

import asyncio
import logging
import time
import random
from typing import Dict, Any, Optional, Callable, Awaitable, TypeVar, List, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import functools
import math

from .error_handler import global_error_handler, ErrorContext, ErrorCategory

logger = logging.getLogger(__name__)

T = TypeVar('T')


class RetryStrategy(Enum):
    """Retry strategy types."""
    FIXED_DELAY = "fixed_delay"           # Fixed delay between retries
    LINEAR_BACKOFF = "linear_backoff"     # Linear increase in delay
    EXPONENTIAL_BACKOFF = "exponential_backoff"  # Exponential increase with jitter
    FIBONACCI_BACKOFF = "fibonacci_backoff"       # Fibonacci sequence delays
    CUSTOM = "custom"                     # Custom retry logic


class RetryDecision(Enum):
    """Retry decision outcomes."""
    RETRY = "retry"                       # Retry the operation
    FAIL_PERMANENTLY = "fail_permanently" # Stop retrying, permanent failure
    ESCALATE = "escalate"                 # Escalate to higher level handling


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    max_attempts: int = 3
    strategy: RetryStrategy = RetryStrategy.EXPONENTIAL_BACKOFF
    base_delay_ms: int = 1000
    max_delay_ms: int = 30000
    multiplier: float = 2.0
    jitter: bool = True
    jitter_range: float = 0.1  # ±10% jitter
    timeout_per_attempt_ms: Optional[int] = None
    permanent_failure_codes: List[str] = field(default_factory=lambda: [
        "AI_VAL_001",  # Invalid input format
        "AI_VAL_002",  # Input size exceeds limits
        "AI_SYS_002"   # Configuration error
    ])
    retryable_error_categories: List[ErrorCategory] = field(default_factory=lambda: [
        ErrorCategory.NETWORK,
        ErrorCategory.TIMEOUT,
        ErrorCategory.RESOURCE,
        ErrorCategory.SYSTEM
    ])
    circuit_breaker_integration: bool = True
    backoff_ceiling: bool = True  # Cap exponential growth


@dataclass
class RetryAttempt:
    """Information about a retry attempt."""
    attempt_number: int
    delay_ms: int
    start_time: datetime
    end_time: Optional[datetime] = None
    error: Optional[Exception] = None
    error_code: Optional[str] = None
    success: bool = False
    duration_ms: Optional[int] = None


@dataclass
class RetryMetrics:
    """Metrics for retry operations."""
    operation_name: str
    total_operations: int = 0
    total_attempts: int = 0
    successful_first_attempts: int = 0
    successful_after_retry: int = 0
    permanent_failures: int = 0
    retry_exhausted_failures: int = 0
    average_attempts_per_operation: float = 0.0
    max_attempts_used: int = 0
    total_retry_delay_ms: int = 0
    last_reset: datetime = field(default_factory=datetime.now)
    
    def update_metrics(self, attempts: List[RetryAttempt]):
        """Update metrics based on retry attempts."""
        self.total_operations += 1
        self.total_attempts += len(attempts)
        
        if len(attempts) == 1 and attempts[0].success:
            self.successful_first_attempts += 1
        elif len(attempts) > 1 and attempts[-1].success:
            self.successful_after_retry += 1
        elif len(attempts) > 0 and not attempts[-1].success:
            self.retry_exhausted_failures += 1
        
        self.max_attempts_used = max(self.max_attempts_used, len(attempts))
        
        # Calculate total retry delay (excluding first attempt)
        for attempt in attempts[1:]:
            self.total_retry_delay_ms += attempt.delay_ms
        
        # Update running average
        if self.total_operations > 0:
            self.average_attempts_per_operation = self.total_attempts / self.total_operations
    
    @property
    def success_rate(self) -> float:
        """Calculate overall success rate."""
        if self.total_operations == 0:
            return 0.0
        successful = self.successful_first_attempts + self.successful_after_retry
        return successful / self.total_operations
    
    @property
    def first_attempt_success_rate(self) -> float:
        """Calculate first attempt success rate."""
        if self.total_operations == 0:
            return 0.0
        return self.successful_first_attempts / self.total_operations
    
    @property
    def retry_success_rate(self) -> float:
        """Calculate retry success rate (when first attempt fails)."""
        retry_operations = self.total_operations - self.successful_first_attempts
        if retry_operations == 0:
            return 0.0
        return self.successful_after_retry / retry_operations


class RetryDecisionEngine:
    """Engine for making retry decisions based on error types and context."""
    
    def __init__(self):
        self.decision_rules: List[Callable[[Exception, str, ErrorContext, int], RetryDecision]] = []
        self._register_default_rules()
    
    def register_rule(self, rule: Callable[[Exception, str, ErrorContext, int], RetryDecision]):
        """Register a custom retry decision rule."""
        self.decision_rules.append(rule)
        logger.debug("Registered custom retry decision rule")
    
    def should_retry(self, 
                    error: Exception, 
                    error_code: str, 
                    context: ErrorContext, 
                    attempt_count: int,
                    config: RetryConfig) -> RetryDecision:
        """Determine if operation should be retried."""
        
        # Check max attempts first
        if attempt_count >= config.max_attempts:
            return RetryDecision.FAIL_PERMANENTLY
        
        # Check for permanent failure error codes
        if error_code in config.permanent_failure_codes:
            logger.info(f"Permanent failure detected for error code: {error_code}")
            return RetryDecision.FAIL_PERMANENTLY
        
        # Apply custom rules
        for rule in self.decision_rules:
            try:
                decision = rule(error, error_code, context, attempt_count)
                if decision != RetryDecision.RETRY:
                    return decision
            except Exception as e:
                logger.warning(f"Error in retry decision rule: {e}")
        
        # Default decision based on error category
        error_info = global_error_handler.get_error_info(error_code)
        if error_info:
            category = ErrorCategory(error_info['category'])
            if category in config.retryable_error_categories:
                return RetryDecision.RETRY
            else:
                return RetryDecision.FAIL_PERMANENTLY
        
        # Unknown error - be conservative and retry
        return RetryDecision.RETRY
    
    def _register_default_rules(self):
        """Register default retry decision rules."""
        
        def timeout_rule(error: Exception, error_code: str, context: ErrorContext, attempt_count: int) -> RetryDecision:
            """Handle timeout errors with progressive limits."""
            if error_code == "AI_INF_002" or isinstance(error, asyncio.TimeoutError):
                # For timeouts, be more aggressive with retries but cap at reasonable limits
                if attempt_count < 5:  # Allow more retries for timeouts
                    return RetryDecision.RETRY
                return RetryDecision.FAIL_PERMANENTLY
            return RetryDecision.RETRY
        
        def resource_rule(error: Exception, error_code: str, context: ErrorContext, attempt_count: int) -> RetryDecision:
            """Handle resource exhaustion with backoff."""
            if error_code in ["AI_RES_001", "AI_RES_002", "AI_RES_003"]:
                # Resource issues might resolve themselves, retry with longer delays
                return RetryDecision.RETRY
            return RetryDecision.RETRY
        
        def network_rule(error: Exception, error_code: str, context: ErrorContext, attempt_count: int) -> RetryDecision:
            """Handle network errors."""
            if error_code in ["AI_NET_001", "AI_NET_002"]:
                # Network issues are typically transient
                return RetryDecision.RETRY
            return RetryDecision.RETRY
        
        def model_loading_rule(error: Exception, error_code: str, context: ErrorContext, attempt_count: int) -> RetryDecision:
            """Handle model loading errors."""
            if error_code == "AI_MDL_001":  # Model not found
                return RetryDecision.FAIL_PERMANENTLY
            elif error_code == "AI_MDL_002":  # Model initialization failed
                return RetryDecision.RETRY
            elif error_code == "AI_MDL_003":  # Version incompatible
                return RetryDecision.FAIL_PERMANENTLY
            return RetryDecision.RETRY
        
        self.decision_rules.extend([
            timeout_rule,
            resource_rule,
            network_rule,
            model_loading_rule
        ])


class RetryDelayCalculator:
    """Calculates retry delays based on different strategies."""
    
    @staticmethod
    def calculate_delay(strategy: RetryStrategy, 
                       attempt_number: int, 
                       config: RetryConfig) -> int:
        """Calculate delay for retry attempt."""
        
        if strategy == RetryStrategy.FIXED_DELAY:
            delay = config.base_delay_ms
        
        elif strategy == RetryStrategy.LINEAR_BACKOFF:
            delay = config.base_delay_ms * attempt_number
        
        elif strategy == RetryStrategy.EXPONENTIAL_BACKOFF:
            delay = config.base_delay_ms * (config.multiplier ** (attempt_number - 1))
            if config.backoff_ceiling:
                delay = min(delay, config.max_delay_ms)
        
        elif strategy == RetryStrategy.FIBONACCI_BACKOFF:
            fib_value = RetryDelayCalculator._fibonacci(attempt_number)
            delay = config.base_delay_ms * fib_value
        
        else:
            # Default to exponential backoff
            delay = config.base_delay_ms * (config.multiplier ** (attempt_number - 1))
        
        # Apply jitter if enabled
        if config.jitter:
            jitter_amount = delay * config.jitter_range
            jitter = random.uniform(-jitter_amount, jitter_amount)
            delay = max(0, delay + jitter)
        
        # Ensure delay doesn't exceed maximum
        return min(int(delay), config.max_delay_ms)
    
    @staticmethod
    def _fibonacci(n: int) -> int:
        """Calculate nth Fibonacci number."""
        if n <= 1:
            return 1
        elif n == 2:
            return 1
        else:
            a, b = 1, 1
            for _ in range(2, n):
                a, b = b, a + b
            return b


class RetryManager:
    """Manages retry logic with exponential backoff for AI operations."""
    
    def __init__(self):
        self.operation_configs: Dict[str, RetryConfig] = {}
        self.decision_engine = RetryDecisionEngine()
        self.metrics: Dict[str, RetryMetrics] = {}
        self.active_retries: Dict[str, List[RetryAttempt]] = {}
        self.default_config = RetryConfig()
        
        # Initialize common AI operation configurations
        self._configure_ai_operations()
        
        logger.info("RetryManager initialized with AI operation configurations")
    
    def configure_operation(self, operation_name: str, config: RetryConfig):
        """Configure retry policy for a specific operation."""
        self.operation_configs[operation_name] = config
        logger.info(f"Configured retry policy for operation '{operation_name}': "
                   f"max_attempts={config.max_attempts}, strategy={config.strategy.value}")
    
    def register_decision_rule(self, rule: Callable[[Exception, str, ErrorContext, int], RetryDecision]):
        """Register custom retry decision rule."""
        self.decision_engine.register_rule(rule)
    
    async def execute_with_retry(self,
                                operation_name: str,
                                operation: Callable[[], Awaitable[T]],
                                context: ErrorContext,
                                config: Optional[RetryConfig] = None) -> T:
        """Execute operation with retry logic and exponential backoff."""
        
        # Get configuration
        retry_config = config or self.operation_configs.get(operation_name, self.default_config)
        
        # Initialize metrics if not exists
        if operation_name not in self.metrics:
            self.metrics[operation_name] = RetryMetrics(operation_name=operation_name)
        
        # Track attempts for this execution
        attempts: List[RetryAttempt] = []
        request_id = context.request_id
        
        for attempt_number in range(1, retry_config.max_attempts + 1):
            attempt_start = datetime.now()
            
            # Calculate delay for this attempt (0 for first attempt)
            delay_ms = 0 if attempt_number == 1 else RetryDelayCalculator.calculate_delay(
                retry_config.strategy, attempt_number - 1, retry_config
            )
            
            # Create attempt record
            attempt = RetryAttempt(
                attempt_number=attempt_number,
                delay_ms=delay_ms,
                start_time=attempt_start
            )
            attempts.append(attempt)
            
            # Wait for retry delay (except first attempt)
            if delay_ms > 0:
                logger.info(f"Retrying operation '{operation_name}' attempt {attempt_number} "
                           f"after {delay_ms}ms delay (request: {request_id})")
                await asyncio.sleep(delay_ms / 1000.0)
            
            try:
                # Execute operation with timeout if configured
                if retry_config.timeout_per_attempt_ms:
                    result = await asyncio.wait_for(
                        operation(),
                        timeout=retry_config.timeout_per_attempt_ms / 1000.0
                    )
                else:
                    result = await operation()
                
                # Success!
                attempt.end_time = datetime.now()
                attempt.success = True
                attempt.duration_ms = int((attempt.end_time - attempt.start_time).total_seconds() * 1000)
                
                logger.info(f"Operation '{operation_name}' succeeded on attempt {attempt_number} "
                           f"(duration: {attempt.duration_ms}ms, request: {request_id})")
                
                # Update metrics
                self.metrics[operation_name].update_metrics(attempts)
                
                return result
                
            except Exception as e:
                attempt.end_time = datetime.now()
                attempt.error = e
                attempt.success = False
                attempt.duration_ms = int((attempt.end_time - attempt.start_time).total_seconds() * 1000)
                
                # Classify error
                error_code = global_error_handler.classifier.classify_error(e, context)
                attempt.error_code = error_code
                
                logger.warning(f"Operation '{operation_name}' failed on attempt {attempt_number} "
                              f"with error {error_code}: {str(e)} (request: {request_id})")
                
                # Decide whether to retry
                decision = self.decision_engine.should_retry(
                    e, error_code, context, attempt_number, retry_config
                )
                
                if decision == RetryDecision.FAIL_PERMANENTLY:
                    logger.error(f"Permanent failure detected for operation '{operation_name}' "
                                f"on attempt {attempt_number}. Not retrying. (request: {request_id})")
                    self.metrics[operation_name].permanent_failures += 1
                    self.metrics[operation_name].update_metrics(attempts)
                    raise
                
                elif decision == RetryDecision.ESCALATE:
                    logger.error(f"Escalating failure for operation '{operation_name}' "
                                f"on attempt {attempt_number} (request: {request_id})")
                    self.metrics[operation_name].update_metrics(attempts)
                    raise
                
                elif attempt_number >= retry_config.max_attempts:
                    logger.error(f"Max retry attempts ({retry_config.max_attempts}) exceeded "
                                f"for operation '{operation_name}' (request: {request_id})")
                    self.metrics[operation_name].update_metrics(attempts)
                    raise
                
                # Continue to next retry attempt
                logger.debug(f"Will retry operation '{operation_name}' "
                            f"(attempt {attempt_number + 1}/{retry_config.max_attempts})")
        
        # This should never be reached, but just in case
        raise Exception(f"Unexpected end of retry loop for operation '{operation_name}'")
    
    def _configure_ai_operations(self):
        """Configure retry policies for common AI operations."""
        
        # Viral prediction - moderate retries
        self.configure_operation("predict_viral_score", RetryConfig(
            max_attempts=3,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            base_delay_ms=1000,
            max_delay_ms=10000,
            timeout_per_attempt_ms=15000
        ))
        
        # Pattern recognition - more retries due to complexity
        self.configure_operation("recognize_patterns", RetryConfig(
            max_attempts=4,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            base_delay_ms=2000,
            max_delay_ms=20000,
            timeout_per_attempt_ms=30000
        ))
        
        # Content moderation - fast retries
        self.configure_operation("moderate_content", RetryConfig(
            max_attempts=3,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            base_delay_ms=500,
            max_delay_ms=5000,
            timeout_per_attempt_ms=10000
        ))
        
        # Video processing - fewer retries, longer delays
        self.configure_operation("process_video", RetryConfig(
            max_attempts=2,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            base_delay_ms=5000,
            max_delay_ms=60000,
            timeout_per_attempt_ms=300000
        ))
        
        # Face emotion detection
        self.configure_operation("detect_face_emotion", RetryConfig(
            max_attempts=3,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            base_delay_ms=1000,
            max_delay_ms=8000,
            timeout_per_attempt_ms=20000
        ))
        
        # Audio intelligence
        self.configure_operation("analyze_audio", RetryConfig(
            max_attempts=3,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            base_delay_ms=1500,
            max_delay_ms=12000,
            timeout_per_attempt_ms=25000
        ))
        
        # Batch processing operations
        self.configure_operation("batch_process", RetryConfig(
            max_attempts=2,
            strategy=RetryStrategy.LINEAR_BACKOFF,
            base_delay_ms=10000,
            max_delay_ms=30000,
            timeout_per_attempt_ms=600000  # 10 minutes
        ))
        
        # Real-time learning
        self.configure_operation("real_time_learning", RetryConfig(
            max_attempts=3,
            strategy=RetryStrategy.FIBONACCI_BACKOFF,
            base_delay_ms=2000,
            max_delay_ms=15000,
            timeout_per_attempt_ms=45000
        ))
        
        # Clip selection
        self.configure_operation("select_clips", RetryConfig(
            max_attempts=3,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            base_delay_ms=1000,
            max_delay_ms=10000,
            timeout_per_attempt_ms=30000
        ))
        
        # Transcription services
        self.configure_operation("transcribe_audio", RetryConfig(
            max_attempts=4,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            base_delay_ms=2000,
            max_delay_ms=20000,
            timeout_per_attempt_ms=60000
        ))
    
    def get_metrics(self) -> Dict[str, Dict[str, Any]]:
        """Get comprehensive retry metrics for all operations."""
        result = {}
        
        for operation_name, metrics in self.metrics.items():
            result[operation_name] = {
                "total_operations": metrics.total_operations,
                "total_attempts": metrics.total_attempts,
                "successful_first_attempts": metrics.successful_first_attempts,
                "successful_after_retry": metrics.successful_after_retry,
                "permanent_failures": metrics.permanent_failures,
                "retry_exhausted_failures": metrics.retry_exhausted_failures,
                "average_attempts_per_operation": metrics.average_attempts_per_operation,
                "max_attempts_used": metrics.max_attempts_used,
                "total_retry_delay_ms": metrics.total_retry_delay_ms,
                "success_rate": metrics.success_rate,
                "first_attempt_success_rate": metrics.first_attempt_success_rate,
                "retry_success_rate": metrics.retry_success_rate,
                "last_reset": metrics.last_reset.isoformat()
            }
        
        return result
    
    def get_operation_metrics(self, operation_name: str) -> Optional[Dict[str, Any]]:
        """Get metrics for a specific operation."""
        if operation_name not in self.metrics:
            return None
        
        metrics = self.metrics[operation_name]
        return {
            "operation_name": operation_name,
            "configuration": self.operation_configs.get(operation_name, self.default_config).__dict__,
            "metrics": {
                "total_operations": metrics.total_operations,
                "total_attempts": metrics.total_attempts,
                "successful_first_attempts": metrics.successful_first_attempts,
                "successful_after_retry": metrics.successful_after_retry,
                "permanent_failures": metrics.permanent_failures,
                "retry_exhausted_failures": metrics.retry_exhausted_failures,
                "average_attempts_per_operation": metrics.average_attempts_per_operation,
                "max_attempts_used": metrics.max_attempts_used,
                "total_retry_delay_ms": metrics.total_retry_delay_ms,
                "success_rate": metrics.success_rate,
                "first_attempt_success_rate": metrics.first_attempt_success_rate,
                "retry_success_rate": metrics.retry_success_rate,
                "last_reset": metrics.last_reset.isoformat()
            }
        }
    
    def reset_metrics(self, operation_name: Optional[str] = None):
        """Reset metrics for specific operation or all operations."""
        if operation_name:
            if operation_name in self.metrics:
                self.metrics[operation_name] = RetryMetrics(operation_name=operation_name)
                logger.info(f"Reset retry metrics for operation '{operation_name}'")
        else:
            self.metrics.clear()
            logger.info("Reset all retry metrics")
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get system health assessment based on retry patterns."""
        total_operations = sum(m.total_operations for m in self.metrics.values())
        total_failures = sum(m.permanent_failures + m.retry_exhausted_failures for m in self.metrics.values())
        total_retries = sum(m.total_attempts - m.total_operations for m in self.metrics.values())
        
        if total_operations == 0:
            return {
                "health_score": 100,
                "status": "healthy",
                "total_operations": 0,
                "retry_rate": 0.0,
                "failure_rate": 0.0
            }
        
        overall_success_rate = 1.0 - (total_failures / total_operations)
        retry_rate = total_retries / total_operations
        
        # Calculate health score
        health_score = int(overall_success_rate * 100)
        
        # Adjust for excessive retries
        if retry_rate > 0.5:  # More than 50% of operations require retries
            health_score = max(0, health_score - 20)
        elif retry_rate > 0.3:  # More than 30% require retries
            health_score = max(0, health_score - 10)
        
        status = "healthy" if health_score > 80 else "degraded" if health_score > 50 else "unhealthy"
        
        return {
            "health_score": health_score,
            "status": status,
            "total_operations": total_operations,
            "retry_rate": retry_rate,
            "failure_rate": total_failures / total_operations,
            "average_success_rate": overall_success_rate,
            "operations_with_issues": [
                op_name for op_name, metrics in self.metrics.items()
                if metrics.success_rate < 0.8 and metrics.total_operations > 5
            ]
        }


# Decorator for easy retry functionality
def with_retry(operation_name: str, config: Optional[RetryConfig] = None):
    """Decorator to add retry logic to async functions."""
    def decorator(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            # Create error context
            context = ErrorContext(
                operation_name=operation_name,
                request_id=kwargs.get('request_id', f"req_{int(datetime.now().timestamp())}"),
                **{k: v for k, v in kwargs.items() if k.startswith('context_')}
            )
            
            # Use global retry manager
            return await global_retry_manager.execute_with_retry(
                operation_name=operation_name,
                operation=lambda: func(*args, **kwargs),
                context=context,
                config=config
            )
        return wrapper
    return decorator


# Global retry manager instance
global_retry_manager = RetryManager()