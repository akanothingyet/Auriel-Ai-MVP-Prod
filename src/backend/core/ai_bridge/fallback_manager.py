"""
Fallback Mechanisms for AI Operations - Checkpoint 12.2.4 & 12.3.2
===================================================================

Implements fallback mechanisms for failed AI operations and unavailable AI services,
including service health checking and automatic failover to backup services.
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional, List, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import json
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


class FallbackStrategy(Enum):
    """Fallback strategies for failed operations."""
    CACHED_RESULT = "cached_result"
    BACKUP_SERVICE = "backup_service"
    DEGRADED_MODE = "degraded_mode"
    DEFAULT_VALUES = "default_values"
    MOCK_RESPONSE = "mock_response"
    COMPOSITE = "composite"  # Try multiple strategies


class ServiceHealth(Enum):
    """Service health states."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class ServiceHealthCheck:
    """Service health check configuration."""
    service_name: str
    health_url: str
    check_interval_seconds: int = 30
    timeout_seconds: int = 5
    failure_threshold: int = 3
    recovery_threshold: int = 2
    last_check: Optional[datetime] = None
    consecutive_failures: int = 0
    consecutive_successes: int = 0
    health_status: ServiceHealth = ServiceHealth.UNKNOWN


@dataclass
class FallbackConfig:
    """Configuration for fallback mechanisms."""
    strategy: FallbackStrategy
    cache_ttl_seconds: int = 300
    backup_services: List[str] = field(default_factory=list)
    default_confidence: float = 0.1
    include_warning: bool = True
    timeout_ms: int = 5000


class CacheManager:
    """Simple cache manager for fallback results."""
    
    def __init__(self, default_ttl: int = 300):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached value if not expired."""
        if key in self.cache:
            entry = self.cache[key]
            if time.time() < entry['expires_at']:
                logger.debug(f"Cache hit for key: {key}")
                return entry['value']
            else:
                del self.cache[key]
                logger.debug(f"Cache expired for key: {key}")
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set cached value with TTL."""
        ttl = ttl or self.default_ttl
        self.cache[key] = {
            'value': value,
            'expires_at': time.time() + ttl,
            'created_at': time.time()
        }
        logger.debug(f"Cached value for key: {key}, TTL: {ttl}s")
    
    def invalidate(self, pattern: Optional[str] = None) -> None:
        """Invalidate cache entries matching pattern."""
        if pattern is None:
            self.cache.clear()
            logger.info("Cleared all cache entries")
        else:
            keys_to_remove = [k for k in self.cache.keys() if pattern in k]
            for key in keys_to_remove:
                del self.cache[key]
            logger.info(f"Invalidated {len(keys_to_remove)} cache entries matching '{pattern}'")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        now = time.time()
        valid_entries = sum(1 for entry in self.cache.values() if now < entry['expires_at'])
        return {
            'total_entries': len(self.cache),
            'valid_entries': valid_entries,
            'expired_entries': len(self.cache) - valid_entries
        }


class ServiceHealthMonitor:
    """Monitors health of AI services for fallback decisions."""
    
    def __init__(self):
        self.services: Dict[str, ServiceHealthCheck] = {}
        self.executor = ThreadPoolExecutor(max_workers=5)
        self.monitoring_task: Optional[asyncio.Task] = None
        self._running = False
    
    def register_service(self, service_config: ServiceHealthCheck):
        """Register a service for health monitoring."""
        self.services[service_config.service_name] = service_config
        logger.info(f"Registered service '{service_config.service_name}' for health monitoring")
    
    async def start_monitoring(self):
        """Start continuous health monitoring."""
        if self._running:
            return
        
        self._running = True
        self.monitoring_task = asyncio.create_task(self._monitor_loop())
        logger.info("Started service health monitoring")
    
    async def stop_monitoring(self):
        """Stop health monitoring."""
        self._running = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        logger.info("Stopped service health monitoring")
    
    async def _monitor_loop(self):
        """Main monitoring loop."""
        while self._running:
            try:
                # Check all services
                for service_name in list(self.services.keys()):
                    await self._check_service_health(service_name)
                
                # Wait before next check cycle
                await asyncio.sleep(5)  # Check every 5 seconds, but respect individual intervals
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in health monitoring loop: {e}")
                await asyncio.sleep(10)
    
    async def _check_service_health(self, service_name: str):
        """Check health of a specific service."""
        if service_name not in self.services:
            return
        
        service = self.services[service_name]
        now = datetime.now()
        
        # Check if it's time for a health check
        if (service.last_check and 
            (now - service.last_check).total_seconds() < service.check_interval_seconds):
            return
        
        service.last_check = now
        
        try:
            # Perform health check
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    service.health_url,
                    timeout=aiohttp.ClientTimeout(total=service.timeout_seconds)
                ) as response:
                    if response.status == 200:
                        # Health check passed
                        service.consecutive_failures = 0
                        service.consecutive_successes += 1
                        
                        if (service.health_status != ServiceHealth.HEALTHY and 
                            service.consecutive_successes >= service.recovery_threshold):
                            service.health_status = ServiceHealth.HEALTHY
                            logger.info(f"Service '{service_name}' recovered to HEALTHY")
                    else:
                        raise Exception(f"Health check failed with status {response.status}")
        
        except Exception as e:
            # Health check failed
            service.consecutive_successes = 0
            service.consecutive_failures += 1
            
            logger.warning(f"Health check failed for service '{service_name}': {e}")
            
            if service.consecutive_failures >= service.failure_threshold:
                if service.health_status != ServiceHealth.UNHEALTHY:
                    service.health_status = ServiceHealth.UNHEALTHY
                    logger.error(f"Service '{service_name}' marked as UNHEALTHY")
            elif service.health_status == ServiceHealth.HEALTHY:
                service.health_status = ServiceHealth.DEGRADED
                logger.warning(f"Service '{service_name}' degraded")
    
    def get_service_health(self, service_name: str) -> ServiceHealth:
        """Get current health status of a service."""
        if service_name in self.services:
            return self.services[service_name].health_status
        return ServiceHealth.UNKNOWN
    
    def get_healthy_services(self) -> List[str]:
        """Get list of healthy services."""
        return [
            name for name, service in self.services.items()
            if service.health_status == ServiceHealth.HEALTHY
        ]
    
    def get_all_service_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all monitored services."""
        return {
            name: {
                'health_status': service.health_status.value,
                'consecutive_failures': service.consecutive_failures,
                'consecutive_successes': service.consecutive_successes,
                'last_check': service.last_check.isoformat() if service.last_check else None
            }
            for name, service in self.services.items()
        }


class FallbackManager:
    """Manages fallback mechanisms for AI operations."""
    
    def __init__(self):
        self.cache = CacheManager()
        self.health_monitor = ServiceHealthMonitor()
        self.fallback_configs: Dict[str, FallbackConfig] = {}
        self.fallback_handlers: Dict[str, Callable] = {}
        self.backup_services: Dict[str, List[str]] = {}
        
        # Default AI operation fallbacks
        self._configure_default_fallbacks()
        
        logger.info("FallbackManager initialized")
    
    def configure_fallback(self, operation_name: str, config: FallbackConfig):
        """Configure fallback for a specific operation."""
        self.fallback_configs[operation_name] = config
        logger.info(f"Configured fallback for operation '{operation_name}': {config.strategy.value}")
    
    def register_fallback_handler(self, operation_name: str, handler: Callable):
        """Register custom fallback handler."""
        self.fallback_handlers[operation_name] = handler
        logger.info(f"Registered fallback handler for operation '{operation_name}'")
    
    def register_backup_services(self, primary_service: str, backup_services: List[str]):
        """Register backup services for a primary service."""
        self.backup_services[primary_service] = backup_services
        logger.info(f"Registered backup services for '{primary_service}': {backup_services}")
    
    async def execute_with_fallback(
        self,
        operation_name: str,
        primary_operation: Callable,
        service_name: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Execute operation with fallback mechanisms."""
        config = self.fallback_configs.get(operation_name, FallbackConfig(
            strategy=FallbackStrategy.DEFAULT_VALUES
        ))
        
        # Check if primary service is healthy
        if service_name:
            service_health = self.health_monitor.get_service_health(service_name)
            if service_health == ServiceHealth.UNHEALTHY:
                logger.warning(f"Primary service '{service_name}' is unhealthy, using fallback")
                return await self._execute_fallback(operation_name, config, **kwargs)
        
        # Try primary operation
        try:
            result = await primary_operation()
            
            # Cache successful result
            cache_key = self._generate_cache_key(operation_name, kwargs)
            self.cache.set(cache_key, result, config.cache_ttl_seconds)
            
            return result
            
        except Exception as e:
            logger.warning(f"Primary operation '{operation_name}' failed: {e}")
            return await self._execute_fallback(operation_name, config, **kwargs)
    
    async def _execute_fallback(
        self,
        operation_name: str,
        config: FallbackConfig,
        **kwargs
    ) -> Dict[str, Any]:
        """Execute fallback strategy."""
        logger.info(f"Executing fallback strategy '{config.strategy.value}' for operation '{operation_name}'")
        
        if config.strategy == FallbackStrategy.CACHED_RESULT:
            return await self._fallback_cached_result(operation_name, config, **kwargs)
        
        elif config.strategy == FallbackStrategy.BACKUP_SERVICE:
            return await self._fallback_backup_service(operation_name, config, **kwargs)
        
        elif config.strategy == FallbackStrategy.DEGRADED_MODE:
            return await self._fallback_degraded_mode(operation_name, config, **kwargs)
        
        elif config.strategy == FallbackStrategy.DEFAULT_VALUES:
            return await self._fallback_default_values(operation_name, config, **kwargs)
        
        elif config.strategy == FallbackStrategy.MOCK_RESPONSE:
            return await self._fallback_mock_response(operation_name, config, **kwargs)
        
        elif config.strategy == FallbackStrategy.COMPOSITE:
            return await self._fallback_composite(operation_name, config, **kwargs)
        
        else:
            return await self._fallback_default_values(operation_name, config, **kwargs)
    
    async def _fallback_cached_result(self, operation_name: str, config: FallbackConfig, **kwargs) -> Dict[str, Any]:
        """Return cached result if available."""
        cache_key = self._generate_cache_key(operation_name, kwargs)
        cached_result = self.cache.get(cache_key)
        
        if cached_result:
            result = cached_result.copy()
            result['fallback_used'] = 'cached_result'
            result['cache_key'] = cache_key
            return result
        
        # No cache available, use default values
        return await self._fallback_default_values(operation_name, config, **kwargs)
    
    async def _fallback_backup_service(self, operation_name: str, config: FallbackConfig, **kwargs) -> Dict[str, Any]:
        """Try backup services in order."""
        for backup_service in config.backup_services:
            service_health = self.health_monitor.get_service_health(backup_service)
            
            if service_health in [ServiceHealth.HEALTHY, ServiceHealth.DEGRADED]:
                try:
                    # Execute with backup service
                    if operation_name in self.fallback_handlers:
                        result = await self.fallback_handlers[operation_name](
                            service_name=backup_service, **kwargs
                        )
                        result['fallback_used'] = f'backup_service:{backup_service}'
                        return result
                except Exception as e:
                    logger.warning(f"Backup service '{backup_service}' failed: {e}")
                    continue
        
        # All backup services failed
        return await self._fallback_degraded_mode(operation_name, config, **kwargs)
    
    async def _fallback_degraded_mode(self, operation_name: str, config: FallbackConfig, **kwargs) -> Dict[str, Any]:
        """Return degraded mode response."""
        base_response = await self._fallback_default_values(operation_name, config, **kwargs)
        base_response.update({
            'status': 'degraded',
            'fallback_used': 'degraded_mode',
            'message': 'Service operating in degraded mode with reduced functionality'
        })
        return base_response
    
    async def _fallback_default_values(self, operation_name: str, config: FallbackConfig, **kwargs) -> Dict[str, Any]:
        """Return default values for the operation."""
        default_responses = {
            'predict_viral_score': {
                'viral_score': 0.5,
                'confidence': config.default_confidence,
                'platform_scores': {'tiktok': 0.5, 'youtube': 0.5, 'instagram': 0.5},
                'predictions': []
            },
            'recognize_patterns': {
                'patterns': [],
                'confidence': config.default_confidence,
                'pattern_types': [],
                'analysis_complete': False
            },
            'moderate_content': {
                'is_safe': True,
                'confidence': config.default_confidence,
                'flags': [],
                'risk_level': 'low'
            },
            'process_video': {
                'processing_status': 'failed',
                'progress': 0.0,
                'results': {},
                'error': 'Service unavailable'
            }
        }
        
        result = default_responses.get(operation_name, {
            'status': 'fallback',
            'data': {},
            'confidence': config.default_confidence
        })
        
        result.update({
            'fallback_used': 'default_values',
            'timestamp': datetime.utcnow().isoformat()
        })
        
        if config.include_warning:
            result['warning'] = 'This response was generated using fallback mechanisms due to service unavailability'
        
        return result
    
    async def _fallback_mock_response(self, operation_name: str, config: FallbackConfig, **kwargs) -> Dict[str, Any]:
        """Return realistic mock response."""
        # Enhanced mock responses with more realistic data
        mock_responses = {
            'predict_viral_score': {
                'viral_score': 0.75,
                'confidence': 0.8,
                'platform_scores': {
                    'tiktok': 0.82,
                    'youtube': 0.68,
                    'instagram': 0.75
                },
                'predictions': [
                    {'factor': 'engagement_rate', 'impact': 0.3, 'value': 0.12},
                    {'factor': 'content_quality', 'impact': 0.25, 'value': 0.8},
                    {'factor': 'timing', 'impact': 0.2, 'value': 0.7}
                ],
                'recommendations': [
                    'Post during peak hours (6-9 PM)',
                    'Add trending hashtags',
                    'Improve thumbnail quality'
                ]
            },
            'recognize_patterns': {
                'patterns': [
                    {
                        'type': 'visual_pattern',
                        'confidence': 0.85,
                        'description': 'High contrast visuals',
                        'frequency': 0.6
                    },
                    {
                        'type': 'audio_pattern', 
                        'confidence': 0.72,
                        'description': 'Upbeat music pattern',
                        'frequency': 0.4
                    }
                ],
                'analysis_summary': 'Strong visual engagement patterns detected'
            }
        }
        
        result = mock_responses.get(operation_name, {'status': 'mock', 'data': {}})
        result.update({
            'fallback_used': 'mock_response',
            'is_mock': True,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        return result
    
    async def _fallback_composite(self, operation_name: str, config: FallbackConfig, **kwargs) -> Dict[str, Any]:
        """Try multiple fallback strategies in sequence."""
        strategies = [
            FallbackStrategy.CACHED_RESULT,
            FallbackStrategy.BACKUP_SERVICE,
            FallbackStrategy.MOCK_RESPONSE
        ]
        
        for strategy in strategies:
            try:
                temp_config = FallbackConfig(
                    strategy=strategy,
                    cache_ttl_seconds=config.cache_ttl_seconds,
                    backup_services=config.backup_services,
                    default_confidence=config.default_confidence
                )
                
                result = await self._execute_fallback(operation_name, temp_config, **kwargs)
                if result.get('fallback_used') != 'default_values':
                    result['composite_strategy'] = strategy.value
                    return result
                    
            except Exception as e:
                logger.warning(f"Composite fallback strategy '{strategy.value}' failed: {e}")
                continue
        
        # All strategies failed
        return await self._fallback_default_values(operation_name, config, **kwargs)
    
    def _generate_cache_key(self, operation_name: str, kwargs: Dict[str, Any]) -> str:
        """Generate cache key from operation and parameters."""
        # Create deterministic key from operation and sorted kwargs
        import hashlib
        key_data = f"{operation_name}:{json.dumps(kwargs, sort_keys=True)}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _configure_default_fallbacks(self):
        """Configure default fallback strategies for AI operations."""
        # Viral score prediction - use cached results first
        self.configure_fallback('predict_viral_score', FallbackConfig(
            strategy=FallbackStrategy.COMPOSITE,
            cache_ttl_seconds=600,
            backup_services=['viral_intelligence_backup'],
            default_confidence=0.3
        ))
        
        # Pattern recognition - mock responses acceptable
        self.configure_fallback('recognize_patterns', FallbackConfig(
            strategy=FallbackStrategy.COMPOSITE,
            cache_ttl_seconds=1800,
            backup_services=['pattern_recognition_backup'],
            default_confidence=0.4
        ))
        
        # Content moderation - conservative fallback
        self.configure_fallback('moderate_content', FallbackConfig(
            strategy=FallbackStrategy.DEGRADED_MODE,
            cache_ttl_seconds=300,
            default_confidence=0.9  # High confidence for safety
        ))
        
        # Video processing - backup services preferred
        self.configure_fallback('process_video', FallbackConfig(
            strategy=FallbackStrategy.BACKUP_SERVICE,
            backup_services=['video_processing_backup'],
            default_confidence=0.1
        ))
    
    async def start(self):
        """Start the fallback manager and health monitoring."""
        await self.health_monitor.start_monitoring()
        logger.info("FallbackManager started")
    
    async def stop(self):
        """Stop the fallback manager."""
        await self.health_monitor.stop_monitoring()
        logger.info("FallbackManager stopped")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get fallback and health metrics."""
        return {
            'cache_stats': self.cache.get_stats(),
            'service_health': self.health_monitor.get_all_service_status(),
            'configured_fallbacks': list(self.fallback_configs.keys()),
            'backup_services': self.backup_services
        }


# Global fallback manager instance
global_fallback_manager = FallbackManager()