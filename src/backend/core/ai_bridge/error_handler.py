"""
Comprehensive Error Handling for AI Model Failures - Checkpoint 12.3.1
=======================================================================

Implements standardized error codes, classification, recovery strategies,
and comprehensive error logging and debugging for all AI operations.
"""

import asyncio
import logging
import traceback
import sys
from typing import Dict, Any, Optional, List, Callable, Union, Type
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import json
import inspect
from contextlib import contextmanager
import functools

logger = logging.getLogger(__name__)


class ErrorSeverity(Enum):
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Error categories for classification."""
    VALIDATION = "validation"           # Input validation errors
    MODEL_LOADING = "model_loading"     # Model loading/initialization errors
    INFERENCE = "inference"             # AI inference errors
    RESOURCE = "resource"               # Resource exhaustion errors
    NETWORK = "network"                 # Network/communication errors
    TIMEOUT = "timeout"                 # Timeout errors
    PERMISSION = "permission"           # Permission/authentication errors
    DATA_FORMAT = "data_format"         # Data format/parsing errors
    SYSTEM = "system"                   # System-level errors
    UNKNOWN = "unknown"                 # Unclassified errors


class RecoveryStrategy(Enum):
    """Error recovery strategies."""
    RETRY = "retry"                     # Retry the operation
    FALLBACK = "fallback"              # Use fallback mechanism
    DEGRADE = "degrade"                # Degrade service quality
    FAIL_FAST = "fail_fast"            # Fail immediately
    IGNORE = "ignore"                  # Ignore and continue
    ESCALATE = "escalate"              # Escalate to higher level


@dataclass
class ErrorCode:
    """Standardized error code definition."""
    code: str
    message: str
    category: ErrorCategory
    severity: ErrorSeverity
    recovery_strategy: RecoveryStrategy
    description: str
    user_message: str
    troubleshooting_steps: List[str] = field(default_factory=list)
    related_codes: List[str] = field(default_factory=list)


@dataclass
class ErrorContext:
    """Context information for errors."""
    operation_name: str
    request_id: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    model_name: Optional[str] = None
    input_data_size: Optional[int] = None
    memory_usage_mb: Optional[float] = None
    processing_time_ms: Optional[int] = None
    system_load: Optional[float] = None
    additional_context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ErrorEvent:
    """Comprehensive error event record."""
    error_id: str
    error_code: str
    error_message: str
    category: ErrorCategory
    severity: ErrorSeverity
    context: ErrorContext
    timestamp: datetime
    stack_trace: Optional[str] = None
    recovery_attempted: Optional[RecoveryStrategy] = None
    recovery_successful: bool = False
    resolution_time_ms: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class AIErrorRegistry:
    """Registry of standardized AI error codes."""
    
    def __init__(self):
        self.error_codes: Dict[str, ErrorCode] = {}
        self._register_standard_error_codes()
    
    def register_error_code(self, error_code: ErrorCode):
        """Register a new error code."""
        self.error_codes[error_code.code] = error_code
        logger.debug(f"Registered error code: {error_code.code}")
    
    def get_error_code(self, code: str) -> Optional[ErrorCode]:
        """Get error code definition."""
        return self.error_codes.get(code)
    
    def _register_standard_error_codes(self):
        """Register standard AI error codes."""
        
        # Validation Errors (AI_VAL_*)
        self.register_error_code(ErrorCode(
            code="AI_VAL_001",
            message="Invalid input data format",
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.FAIL_FAST,
            description="Input data does not match expected format for AI model",
            user_message="Please check your input data format and try again",
            troubleshooting_steps=[
                "Verify input data matches expected schema",
                "Check data types and structure",
                "Ensure required fields are present"
            ]
        ))
        
        self.register_error_code(ErrorCode(
            code="AI_VAL_002",
            message="Input data size exceeds limits",
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.DEGRADE,
            description="Input data size exceeds maximum allowed size for processing",
            user_message="Input data is too large. Please reduce size or split into smaller chunks",
            troubleshooting_steps=[
                "Check file size limits",
                "Consider chunking large inputs",
                "Compress data if possible"
            ]
        ))
        
        # Model Loading Errors (AI_MDL_*)
        self.register_error_code(ErrorCode(
            code="AI_MDL_001",
            message="Model not found",
            category=ErrorCategory.MODEL_LOADING,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.FALLBACK,
            description="Requested AI model is not available or not loaded",
            user_message="The AI model is temporarily unavailable. Please try again later",
            troubleshooting_steps=[
                "Check if model exists in registry",
                "Verify model loading configuration",
                "Check available disk space"
            ]
        ))
        
        self.register_error_code(ErrorCode(
            code="AI_MDL_002",
            message="Model initialization failed",
            category=ErrorCategory.MODEL_LOADING,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.RETRY,
            description="AI model failed to initialize properly",
            user_message="AI service is experiencing initialization issues. Please try again",
            troubleshooting_steps=[
                "Check model file integrity",
                "Verify system resources",
                "Review model dependencies"
            ]
        ))
        
        self.register_error_code(ErrorCode(
            code="AI_MDL_003",
            message="Model version incompatible",
            category=ErrorCategory.MODEL_LOADING,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.FALLBACK,
            description="Model version is incompatible with current system",
            user_message="AI model version incompatibility detected. Using fallback model",
            troubleshooting_steps=[
                "Check model version requirements",
                "Update system if needed",
                "Use compatible model version"
            ]
        ))
        
        # Inference Errors (AI_INF_*)
        self.register_error_code(ErrorCode(
            code="AI_INF_001",
            message="Inference processing failed",
            category=ErrorCategory.INFERENCE,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.RETRY,
            description="AI model inference failed during processing",
            user_message="AI processing failed. Please try again",
            troubleshooting_steps=[
                "Check input data quality",
                "Verify model is properly loaded",
                "Check system resources"
            ]
        ))
        
        self.register_error_code(ErrorCode(
            code="AI_INF_002",
            message="Inference timeout",
            category=ErrorCategory.TIMEOUT,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.DEGRADE,
            description="AI model inference exceeded timeout limit",
            user_message="Processing is taking longer than expected. Using cached results",
            troubleshooting_steps=[
                "Check system load",
                "Consider reducing input size",
                "Use faster model variant"
            ]
        ))
        
        self.register_error_code(ErrorCode(
            code="AI_INF_003",
            message="Invalid model output",
            category=ErrorCategory.INFERENCE,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.RETRY,
            description="AI model produced invalid or corrupted output",
            user_message="AI processing produced unexpected results. Retrying",
            troubleshooting_steps=[
                "Check model integrity",
                "Verify input data quality",
                "Review model configuration"
            ]
        ))
        
        # Resource Errors (AI_RES_*)
        self.register_error_code(ErrorCode(
            code="AI_RES_001",
            message="Insufficient memory",
            category=ErrorCategory.RESOURCE,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.DEGRADE,
            description="Insufficient memory available for AI processing",
            user_message="System is low on memory. Using reduced processing mode",
            troubleshooting_steps=[
                "Free up system memory",
                "Reduce batch size",
                "Use memory-efficient models"
            ]
        ))
        
        self.register_error_code(ErrorCode(
            code="AI_RES_002",
            message="GPU unavailable",
            category=ErrorCategory.RESOURCE,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.FALLBACK,
            description="GPU resources not available for processing",
            user_message="GPU acceleration unavailable. Using CPU processing",
            troubleshooting_steps=[
                "Check GPU availability",
                "Verify GPU drivers",
                "Consider CPU fallback"
            ]
        ))
        
        self.register_error_code(ErrorCode(
            code="AI_RES_003",
            message="Resource quota exceeded",
            category=ErrorCategory.RESOURCE,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.RETRY,
            description="Resource usage quota has been exceeded",
            user_message="Usage limit reached. Please try again later",
            troubleshooting_steps=[
                "Check usage quotas",
                "Wait for quota reset",
                "Consider upgrading limits"
            ]
        ))
        
        # Network Errors (AI_NET_*)
        self.register_error_code(ErrorCode(
            code="AI_NET_001",
            message="Service unavailable",
            category=ErrorCategory.NETWORK,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.FALLBACK,
            description="AI service is temporarily unavailable",
            user_message="AI service is temporarily unavailable. Using fallback processing",
            troubleshooting_steps=[
                "Check service status",
                "Verify network connectivity",
                "Use backup services"
            ]
        ))
        
        self.register_error_code(ErrorCode(
            code="AI_NET_002",
            message="Connection timeout",
            category=ErrorCategory.NETWORK,
            severity=ErrorSeverity.MEDIUM,
            recovery_strategy=RecoveryStrategy.RETRY,
            description="Connection to AI service timed out",
            user_message="Connection timeout. Retrying request",
            troubleshooting_steps=[
                "Check network connectivity",
                "Verify service endpoints",
                "Increase timeout values"
            ]
        ))
        
        # System Errors (AI_SYS_*)
        self.register_error_code(ErrorCode(
            code="AI_SYS_001",
            message="System overload",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.DEGRADE,
            description="System is experiencing high load and cannot process request",
            user_message="System is busy. Please try again later",
            troubleshooting_steps=[
                "Check system load",
                "Wait and retry",
                "Use priority queuing"
            ]
        ))
        
        self.register_error_code(ErrorCode(
            code="AI_SYS_002",
            message="Configuration error",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverity.HIGH,
            recovery_strategy=RecoveryStrategy.ESCALATE,
            description="System configuration error detected",
            user_message="System configuration issue. Please contact support",
            troubleshooting_steps=[
                "Check configuration files",
                "Verify environment variables",
                "Contact system administrator"
            ]
        ))


class ErrorClassifier:
    """Classifies and analyzes errors for appropriate handling."""
    
    def __init__(self, registry: AIErrorRegistry):
        self.registry = registry
        self.classification_rules: List[Callable[[Exception, ErrorContext], Optional[str]]] = []
        self._register_classification_rules()
    
    def classify_error(self, error: Exception, context: ErrorContext) -> str:
        """Classify an error and return appropriate error code."""
        
        # Try custom classification rules first
        for rule in self.classification_rules:
            try:
                error_code = rule(error, context)
                if error_code:
                    return error_code
            except Exception as e:
                logger.warning(f"Error in classification rule: {e}")
        
        # Fallback to generic classification
        return self._generic_classification(error, context)
    
    def _register_classification_rules(self):
        """Register error classification rules."""
        
        def timeout_rule(error: Exception, context: ErrorContext) -> Optional[str]:
            if isinstance(error, asyncio.TimeoutError) or "timeout" in str(error).lower():
                return "AI_INF_002"
            return None
        
        def memory_rule(error: Exception, context: ErrorContext) -> Optional[str]:
            if isinstance(error, MemoryError) or "memory" in str(error).lower():
                return "AI_RES_001"
            return None
        
        def validation_rule(error: Exception, context: ErrorContext) -> Optional[str]:
            if isinstance(error, (ValueError, TypeError)):
                return "AI_VAL_001"
            return None
        
        def file_not_found_rule(error: Exception, context: ErrorContext) -> Optional[str]:
            if isinstance(error, FileNotFoundError):
                return "AI_MDL_001"
            return None
        
        def connection_rule(error: Exception, context: ErrorContext) -> Optional[str]:
            if isinstance(error, ConnectionError) or "connection" in str(error).lower():
                return "AI_NET_001"
            return None
        
        self.classification_rules.extend([
            timeout_rule,
            memory_rule,
            validation_rule,
            file_not_found_rule,
            connection_rule
        ])
    
    def _generic_classification(self, error: Exception, context: ErrorContext) -> str:
        """Generic error classification based on error type."""
        error_type = type(error).__name__
        
        classification_map = {
            'ValueError': 'AI_VAL_001',
            'TypeError': 'AI_VAL_001',
            'FileNotFoundError': 'AI_MDL_001',
            'MemoryError': 'AI_RES_001',
            'TimeoutError': 'AI_INF_002',
            'ConnectionError': 'AI_NET_001',
            'PermissionError': 'AI_SYS_002'
        }
        
        return classification_map.get(error_type, 'AI_SYS_001')


class ErrorRecoveryManager:
    """Manages error recovery strategies."""
    
    def __init__(self, registry: AIErrorRegistry):
        self.registry = registry
        self.recovery_handlers: Dict[RecoveryStrategy, Callable] = {}
        self.max_retry_attempts = 3
        self.retry_delays = [1, 2, 4]  # Exponential backoff
        
        self._register_recovery_handlers()
    
    def register_recovery_handler(self, strategy: RecoveryStrategy, handler: Callable):
        """Register custom recovery handler."""
        self.recovery_handlers[strategy] = handler
        logger.debug(f"Registered recovery handler for strategy: {strategy.value}")
    
    async def attempt_recovery(self, 
                             error_code: str, 
                             original_error: Exception,
                             context: ErrorContext,
                             operation: Callable) -> Any:
        """Attempt error recovery based on error code."""
        error_def = self.registry.get_error_code(error_code)
        if not error_def:
            logger.error(f"Unknown error code: {error_code}")
            raise original_error
        
        strategy = error_def.recovery_strategy
        
        logger.info(f"Attempting recovery with strategy: {strategy.value} for error: {error_code}")
        
        if strategy == RecoveryStrategy.RETRY:
            return await self._retry_recovery(operation, context)
        elif strategy == RecoveryStrategy.FALLBACK:
            return await self._fallback_recovery(operation, context)
        elif strategy == RecoveryStrategy.DEGRADE:
            return await self._degrade_recovery(operation, context)
        elif strategy == RecoveryStrategy.FAIL_FAST:
            raise original_error
        elif strategy == RecoveryStrategy.IGNORE:
            return None
        elif strategy == RecoveryStrategy.ESCALATE:
            await self._escalate_error(error_code, original_error, context)
            raise original_error
        else:
            if strategy in self.recovery_handlers:
                return await self.recovery_handlers[strategy](operation, context, original_error)
            else:
                raise original_error
    
    async def _retry_recovery(self, operation: Callable, context: ErrorContext) -> Any:
        """Retry operation with exponential backoff."""
        for attempt in range(self.max_retry_attempts):
            try:
                if attempt > 0:
                    delay = self.retry_delays[min(attempt - 1, len(self.retry_delays) - 1)]
                    logger.info(f"Retrying operation after {delay}s delay (attempt {attempt + 1})")
                    await asyncio.sleep(delay)
                
                return await operation()
                
            except Exception as e:
                if attempt == self.max_retry_attempts - 1:
                    logger.error(f"Retry recovery failed after {self.max_retry_attempts} attempts")
                    raise
                logger.warning(f"Retry attempt {attempt + 1} failed: {e}")
        
        raise Exception("Max retry attempts exceeded")
    
    async def _fallback_recovery(self, operation: Callable, context: ErrorContext) -> Any:
        """Attempt fallback recovery."""
        # Import here to avoid circular imports
        from .fallback_manager import global_fallback_manager
        
        return await global_fallback_manager.execute_with_fallback(
            operation_name=context.operation_name,
            primary_operation=operation,
            **context.additional_context
        )
    
    async def _degrade_recovery(self, operation: Callable, context: ErrorContext) -> Any:
        """Return degraded response."""
        logger.info(f"Returning degraded response for operation: {context.operation_name}")
        
        return {
            'status': 'degraded',
            'message': 'Service operating in degraded mode due to error',
            'operation': context.operation_name,
            'timestamp': datetime.utcnow().isoformat(),
            'degraded': True
        }
    
    async def _escalate_error(self, error_code: str, error: Exception, context: ErrorContext):
        """Escalate error to monitoring/alerting system."""
        logger.critical(f"Escalating error {error_code} for operation {context.operation_name}")
        # Here you would integrate with monitoring/alerting systems
        
    def _register_recovery_handlers(self):
        """Register default recovery handlers."""
        # Custom recovery handlers can be registered here
        pass


class ErrorLogger:
    """Comprehensive error logging and debugging."""
    
    def __init__(self):
        self.error_events: List[ErrorEvent] = []
        self.max_events = 1000
        self.debug_mode = False
    
    def log_error_event(self, event: ErrorEvent):
        """Log an error event."""
        # Add to internal storage
        self.error_events.append(event)
        
        # Keep only recent events
        if len(self.error_events) > self.max_events:
            self.error_events = self.error_events[-self.max_events:]
        
        # Log to standard logger
        self._log_to_standard_logger(event)
        
        # Log to structured format if debug mode
        if self.debug_mode:
            self._log_structured_event(event)
    
    def _log_to_standard_logger(self, event: ErrorEvent):
        """Log to standard Python logger."""
        log_level = {
            ErrorSeverity.LOW: logging.INFO,
            ErrorSeverity.MEDIUM: logging.WARNING,
            ErrorSeverity.HIGH: logging.ERROR,
            ErrorSeverity.CRITICAL: logging.CRITICAL
        }.get(event.severity, logging.ERROR)
        
        message = (
            f"AI Error [{event.error_code}]: {event.error_message} "
            f"(Operation: {event.context.operation_name}, "
            f"Request: {event.context.request_id})"
        )
        
        logger.log(log_level, message)
        
        if event.stack_trace and log_level >= logging.ERROR:
            logger.error(f"Stack trace for {event.error_code}:\n{event.stack_trace}")
    
    def _log_structured_event(self, event: ErrorEvent):
        """Log structured error event for debugging."""
        structured_log = {
            'error_id': event.error_id,
            'error_code': event.error_code,
            'category': event.category.value,
            'severity': event.severity.value,
            'timestamp': event.timestamp.isoformat(),
            'context': {
                'operation': event.context.operation_name,
                'request_id': event.context.request_id,
                'model_name': event.context.model_name,
                'memory_usage_mb': event.context.memory_usage_mb,
                'processing_time_ms': event.context.processing_time_ms
            },
            'recovery': {
                'attempted': event.recovery_attempted.value if event.recovery_attempted else None,
                'successful': event.recovery_successful,
                'resolution_time_ms': event.resolution_time_ms
            }
        }
        
        logger.debug(f"Structured error event: {json.dumps(structured_log, indent=2)}")
    
    def get_error_statistics(self, time_window_hours: int = 24) -> Dict[str, Any]:
        """Get error statistics for a time window."""
        cutoff_time = datetime.now() - timedelta(hours=time_window_hours)
        recent_events = [e for e in self.error_events if e.timestamp >= cutoff_time]
        
        if not recent_events:
            return {'total_errors': 0, 'time_window_hours': time_window_hours}
        
        # Count by category
        category_counts = {}
        for event in recent_events:
            category = event.category.value
            category_counts[category] = category_counts.get(category, 0) + 1
        
        # Count by severity
        severity_counts = {}
        for event in recent_events:
            severity = event.severity.value
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        # Count by error code
        error_code_counts = {}
        for event in recent_events:
            code = event.error_code
            error_code_counts[code] = error_code_counts.get(code, 0) + 1
        
        # Recovery success rate
        recovery_attempts = [e for e in recent_events if e.recovery_attempted]
        recovery_success_rate = 0.0
        if recovery_attempts:
            successful_recoveries = [e for e in recovery_attempts if e.recovery_successful]
            recovery_success_rate = len(successful_recoveries) / len(recovery_attempts)
        
        return {
            'total_errors': len(recent_events),
            'time_window_hours': time_window_hours,
            'category_counts': category_counts,
            'severity_counts': severity_counts,
            'error_code_counts': error_code_counts,
            'recovery_success_rate': recovery_success_rate,
            'most_common_errors': sorted(error_code_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        }


class AIErrorHandler:
    """Main error handler for AI operations."""
    
    def __init__(self):
        self.registry = AIErrorRegistry()
        self.classifier = ErrorClassifier(self.registry)
        self.recovery_manager = ErrorRecoveryManager(self.registry)
        self.logger = ErrorLogger()
        
        logger.info("AI Error Handler initialized")
    
    @contextmanager
    def handle_errors(self, context: ErrorContext):
        """Context manager for comprehensive error handling."""
        start_time = datetime.now()
        error_event = None
        
        try:
            yield
        except Exception as e:
            # Classify error
            error_code = self.classifier.classify_error(e, context)
            
            # Create error event
            error_event = ErrorEvent(
                error_id=f"err_{int(start_time.timestamp())}_{hash(str(e))}",
                error_code=error_code,
                error_message=str(e),
                category=self.registry.get_error_code(error_code).category if self.registry.get_error_code(error_code) else ErrorCategory.UNKNOWN,
                severity=self.registry.get_error_code(error_code).severity if self.registry.get_error_code(error_code) else ErrorSeverity.HIGH,
                context=context,
                timestamp=start_time,
                stack_trace=traceback.format_exc()
            )
            
            # Log error event
            self.logger.log_error_event(error_event)
            
            # Re-raise the error for handling at higher level
            raise
        finally:
            if error_event:
                error_event.resolution_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
    
    async def handle_and_recover(self, 
                                operation: Callable,
                                context: ErrorContext) -> Any:
        """Handle error and attempt recovery."""
        start_time = datetime.now()
        
        try:
            return await operation()
        except Exception as e:
            # Classify error
            error_code = self.classifier.classify_error(e, context)
            
            # Create error event
            error_event = ErrorEvent(
                error_id=f"err_{int(start_time.timestamp())}_{hash(str(e))}",
                error_code=error_code,
                error_message=str(e),
                category=self.registry.get_error_code(error_code).category if self.registry.get_error_code(error_code) else ErrorCategory.UNKNOWN,
                severity=self.registry.get_error_code(error_code).severity if self.registry.get_error_code(error_code) else ErrorSeverity.HIGH,
                context=context,
                timestamp=start_time,
                stack_trace=traceback.format_exc()
            )
            
            # Log initial error
            self.logger.log_error_event(error_event)
            
            # Attempt recovery
            try:
                result = await self.recovery_manager.attempt_recovery(
                    error_code, e, context, operation
                )
                
                # Mark recovery as successful
                error_event.recovery_attempted = self.registry.get_error_code(error_code).recovery_strategy if self.registry.get_error_code(error_code) else RecoveryStrategy.FAIL_FAST
                error_event.recovery_successful = True
                error_event.resolution_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
                
                # Update error event
                self.logger.log_error_event(error_event)
                
                return result
                
            except Exception as recovery_error:
                # Recovery failed
                error_event.recovery_attempted = self.registry.get_error_code(error_code).recovery_strategy if self.registry.get_error_code(error_code) else RecoveryStrategy.FAIL_FAST
                error_event.recovery_successful = False
                error_event.resolution_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
                
                # Update error event
                self.logger.log_error_event(error_event)
                
                raise recovery_error
    
    def get_error_info(self, error_code: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive error information."""
        error_def = self.registry.get_error_code(error_code)
        if not error_def:
            return None
        
        return {
            'code': error_def.code,
            'message': error_def.message,
            'category': error_def.category.value,
            'severity': error_def.severity.value,
            'recovery_strategy': error_def.recovery_strategy.value,
            'description': error_def.description,
            'user_message': error_def.user_message,
            'troubleshooting_steps': error_def.troubleshooting_steps,
            'related_codes': error_def.related_codes
        }
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get system health based on error patterns."""
        stats = self.logger.get_error_statistics()
        
        # Calculate health score (0-100)
        health_score = 100
        
        if stats['total_errors'] > 0:
            # Reduce score based on error severity
            severity_weights = {
                'low': 1,
                'medium': 3,
                'high': 7,
                'critical': 15
            }
            
            total_weight = sum(
                count * severity_weights.get(severity, 5)
                for severity, count in stats.get('severity_counts', {}).items()
            )
            
            # Reduce health score
            health_score = max(0, 100 - min(total_weight, 100))
        
        return {
            'health_score': health_score,
            'status': 'healthy' if health_score > 80 else 'degraded' if health_score > 50 else 'unhealthy',
            'error_statistics': stats,
            'recovery_success_rate': stats.get('recovery_success_rate', 0.0),
            'timestamp': datetime.utcnow().isoformat()
        }


# Global error handler instance
global_error_handler = AIErrorHandler()


# Decorator for automatic error handling
def handle_ai_errors(operation_name: str, **context_kwargs):
    """Decorator to add comprehensive error handling to AI operations."""
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Create error context
            context = ErrorContext(
                operation_name=operation_name,
                request_id=kwargs.get('request_id', f"req_{int(datetime.now().timestamp())}"),
                **context_kwargs
            )
            
            # Handle errors and attempt recovery
            return await global_error_handler.handle_and_recover(
                lambda: func(*args, **kwargs),
                context
            )
        
        return wrapper
    return decorator