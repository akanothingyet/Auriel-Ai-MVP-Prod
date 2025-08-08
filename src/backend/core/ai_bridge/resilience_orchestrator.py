"""
Resilience Orchestrator - AI Bridge Resilience Integration
==========================================================

Integrates retry logic, circuit breaker, and performance monitoring
into a unified resilience system for AI operations.
"""

import asyncio
import logging
from typing import Dict, Any, Optional, Callable, Awaitable, TypeVar
from dataclasses import dataclass
from datetime import datetime

from .retry_manager import global_retry_manager, RetryConfig, with_retry
from .circuit_breaker import global_circuit_manager, CircuitBreakerConfig, with_circuit_breaker, CircuitBreakerOpenException
from .performance_monitor import global_performance_monitor, MetricType
from .error_handler import global_error_handler, ErrorContext

logger = logging.getLogger(__name__)

T = TypeVar('T')


@dataclass
class ResilienceConfig:
    """Unified resilience configuration."""
    enable_retry: bool = True
    enable_circuit_breaker: bool = True
    enable_monitoring: bool = True
    retry_config: Optional[RetryConfig] = None
    circuit_breaker_config: Optional[CircuitBreakerConfig] = None


class ResilienceOrchestrator:
    """Orchestrates all resilience components for AI operations."""
    
    def __init__(self):
        self.retry_manager = global_retry_manager
        self.circuit_manager = global_circuit_manager
        self.performance_monitor = global_performance_monitor
        self.error_handler = global_error_handler
        
        logger.info("ResilienceOrchestrator initialized")
    
    async def execute_with_resilience(self,
                                     operation_name: str,
                                     service_name: str,
                                     operation: Callable[[], Awaitable[T]],
                                     config: Optional[ResilienceConfig] = None) -> T:
        """Execute operation with full resilience protection."""
        
        resilience_config = config or ResilienceConfig()
        start_time = datetime.now()
        
        # Create error context
        context = ErrorContext(
            operation_name=operation_name,
            request_id=f"req_{int(start_time.timestamp())}",
            model_name=service_name
        )
        
        try:
            # Record start metrics
            if resilience_config.enable_monitoring:
                self.performance_monitor.record_metric(
                    service_name=service_name,
                    operation_name=operation_name,
                    metric_name="operation_started",
                    value=1.0
                )
            
            result = None
            
            if resilience_config.enable_circuit_breaker:
                # Execute with circuit breaker protection
                circuit_breaker = self.circuit_manager.get_circuit_breaker(service_name)
                if not circuit_breaker:
                    circuit_breaker = self.circuit_manager.create_circuit_breaker(
                        service_name, resilience_config.circuit_breaker_config
                    )
                
                if resilience_config.enable_retry:
                    # Execute with both circuit breaker and retry
                    result = await circuit_breaker.call(
                        lambda: self.retry_manager.execute_with_retry(
                            operation_name=operation_name,
                            operation=operation,
                            context=context,
                            config=resilience_config.retry_config
                        ),
                        context
                    )
                else:
                    # Execute with circuit breaker only
                    result = await circuit_breaker.call(operation, context)
            
            elif resilience_config.enable_retry:
                # Execute with retry only
                result = await self.retry_manager.execute_with_retry(
                    operation_name=operation_name,
                    operation=operation,
                    context=context,
                    config=resilience_config.retry_config
                )
            
            else:
                # Execute without resilience features
                result = await operation()
            
            # Record success metrics
            if resilience_config.enable_monitoring:
                end_time = datetime.now()
                duration_ms = int((end_time - start_time).total_seconds() * 1000)
                
                self.performance_monitor.record_metric(
                    service_name=service_name,
                    operation_name=operation_name,
                    metric_name="response_time_ms",
                    value=duration_ms
                )
                
                self.performance_monitor.record_metric(
                    service_name=service_name,
                    operation_name=operation_name,
                    metric_name="success_count",
                    value=1.0
                )
            
            return result
            
        except CircuitBreakerOpenException:
            # Circuit breaker is open
            if resilience_config.enable_monitoring:
                self.performance_monitor.record_metric(
                    service_name=service_name,
                    operation_name=operation_name,
                    metric_name="circuit_breaker_open",
                    value=1.0
                )
            
            logger.warning(f"Circuit breaker open for {service_name}:{operation_name}")
            raise
            
        except Exception as e:
            # Record failure metrics
            if resilience_config.enable_monitoring:
                end_time = datetime.now()
                duration_ms = int((end_time - start_time).total_seconds() * 1000)
                
                self.performance_monitor.record_metric(
                    service_name=service_name,
                    operation_name=operation_name,
                    metric_name="error_count",
                    value=1.0
                )
                
                self.performance_monitor.record_metric(
                    service_name=service_name,
                    operation_name=operation_name,
                    metric_name="response_time_ms",
                    value=duration_ms
                )
            
            logger.error(f"Operation {service_name}:{operation_name} failed: {e}")
            raise
    
    async def start_monitoring(self):
        """Start all monitoring systems."""
        await self.performance_monitor.start_monitoring()
        logger.info("Started resilience monitoring")
    
    def stop_monitoring(self):
        """Stop all monitoring systems."""
        self.performance_monitor.stop_monitoring()
        logger.info("Stopped resilience monitoring")
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get comprehensive system health."""
        return {
            "timestamp": datetime.now().isoformat(),
            "retry_manager": self.retry_manager.get_system_health(),
            "circuit_breakers": self.circuit_manager.get_system_health(),
            "performance_monitor": self.performance_monitor.get_dashboard_data(),
            "error_handler": self.error_handler.get_system_health()
        }
    
    def get_capacity_planning(self) -> Dict[str, Any]:
        """Get capacity planning data."""
        return self.performance_monitor.get_capacity_planning_data()


# Global resilience orchestrator
global_resilience_orchestrator = ResilienceOrchestrator()


# Unified decorator for complete resilience
def with_resilience(service_name: str, 
                   operation_name: Optional[str] = None,
                   config: Optional[ResilienceConfig] = None):
    """Decorator for complete AI operation resilience."""
    def decorator(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        async def wrapper(*args, **kwargs) -> T:
            op_name = operation_name or func.__name__
            return await global_resilience_orchestrator.execute_with_resilience(
                operation_name=op_name,
                service_name=service_name,
                operation=lambda: func(*args, **kwargs),
                config=config
            )
        return wrapper
    return decorator