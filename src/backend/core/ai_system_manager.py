"""
AI System Manager - Management and monitoring of AI systems
===========================================================

This module provides system management capabilities including health monitoring,
performance tracking, resource management, and system lifecycle operations.
"""

import asyncio
import logging
import time
import psutil
import GPUtil
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import json

from .ai_system_registry import AISystemRegistry, SystemInfo, SystemStatus

# Configure logging
logger = logging.getLogger(__name__)

class ResourceType(Enum):
    """Types of system resources to monitor"""
    CPU = "cpu"
    MEMORY = "memory"
    GPU = "gpu"
    DISK = "disk"
    NETWORK = "network"

@dataclass
class ResourceUsage:
    """Resource usage information"""
    resource_type: ResourceType
    current_usage: float  # Percentage or absolute value
    max_usage: float
    available: float
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'resource_type': self.resource_type.value,
            'current_usage': self.current_usage,
            'max_usage': self.max_usage,
            'available': self.available,
            'timestamp': self.timestamp.isoformat()
        }

@dataclass
class SystemMetrics:
    """Comprehensive metrics for an AI system"""
    system_id: str
    
    # Performance metrics
    requests_processed: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    average_response_time: float = 0.0
    last_request_time: Optional[datetime] = None
    
    # Resource usage
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    gpu_usage: float = 0.0
    
    # Health metrics
    uptime: float = 0.0
    last_health_check: Optional[datetime] = None
    consecutive_failures: int = 0
    
    # Error tracking
    error_rate: float = 0.0
    last_error: Optional[str] = None
    error_history: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'system_id': self.system_id,
            'requests_processed': self.requests_processed,
            'successful_requests': self.successful_requests,
            'failed_requests': self.failed_requests,
            'average_response_time': self.average_response_time,
            'last_request_time': self.last_request_time.isoformat() if self.last_request_time else None,
            'cpu_usage': self.cpu_usage,
            'memory_usage': self.memory_usage,
            'gpu_usage': self.gpu_usage,
            'uptime': self.uptime,
            'last_health_check': self.last_health_check.isoformat() if self.last_health_check else None,
            'consecutive_failures': self.consecutive_failures,
            'error_rate': self.error_rate,
            'last_error': self.last_error,
            'error_count': len(self.error_history)
        }

class AISystemManager:
    """
    Manager for AI system lifecycle, monitoring, and resource management
    
    Features:
    - System health monitoring and alerting
    - Resource usage tracking and optimization
    - Performance metrics collection
    - Automatic recovery and fallback handling
    - Load balancing and scaling recommendations
    """
    
    def __init__(self, 
                 registry: AISystemRegistry,
                 monitoring_interval: int = 60,
                 enable_auto_recovery: bool = True):
        """
        Initialize the AI System Manager
        
        Args:
            registry: AI system registry to manage
            monitoring_interval: Monitoring interval in seconds
            enable_auto_recovery: Whether to enable automatic recovery
        """
        self.registry = registry
        self.monitoring_interval = monitoring_interval
        self.enable_auto_recovery = enable_auto_recovery
        
        # System metrics
        self.system_metrics: Dict[str, SystemMetrics] = {}
        
        # Resource monitoring
        self.resource_history: Dict[ResourceType, List[ResourceUsage]] = {
            rt: [] for rt in ResourceType
        }
        
        # Alerting
        self.alert_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
        self.alert_history: List[Dict[str, Any]] = []
        
        # Recovery settings
        self.recovery_config = {
            'max_consecutive_failures': 3,
            'recovery_cooldown': 300,  # 5 minutes
            'health_check_timeout': 30,
            'restart_threshold': 0.8,  # Restart if error rate > 80%
        }
        
        # Background tasks
        self.monitoring_task: Optional[asyncio.Task] = None
        self.recovery_task: Optional[asyncio.Task] = None
        self.shutdown_event = asyncio.Event()
        
        # Initialize metrics for all systems
        for system_id in self.registry.systems.keys():
            self.system_metrics[system_id] = SystemMetrics(system_id=system_id)
        
        logger.info(f"AI System Manager initialized for {len(self.registry.systems)} systems")
        
        # Start background monitoring
        asyncio.create_task(self._start_monitoring())
    
    async def _start_monitoring(self):
        """Start background monitoring tasks"""
        try:
            # Start system monitoring
            self.monitoring_task = asyncio.create_task(self._monitoring_loop())
            
            # Start recovery monitoring if enabled
            if self.enable_auto_recovery:
                self.recovery_task = asyncio.create_task(self._recovery_loop())
            
            logger.info("AI System Manager monitoring started")
            
        except Exception as e:
            logger.error(f"Failed to start monitoring: {e}")
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        while not self.shutdown_event.is_set():
            try:
                # Update system metrics
                await self._update_system_metrics()
                
                # Update resource usage
                await self._update_resource_usage()
                
                # Check for alerts
                await self._check_alerts()
                
                # Clean up old data
                await self._cleanup_old_data()
                
                # Wait for next monitoring cycle
                await asyncio.sleep(self.monitoring_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(10)
    
    async def _recovery_loop(self):
        """Recovery monitoring loop"""
        while not self.shutdown_event.is_set():
            try:
                # Check for systems needing recovery
                for system_id, metrics in self.system_metrics.items():
                    if await self._should_recover_system(system_id, metrics):
                        await self._recover_system(system_id)
                
                # Wait before next recovery check
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in recovery loop: {e}")
                await asyncio.sleep(30)
    
    async def _update_system_metrics(self):
        """Update metrics for all systems"""
        for system_id, system_info in self.registry.systems.items():
            if system_id not in self.system_metrics:
                self.system_metrics[system_id] = SystemMetrics(system_id=system_id)
            
            metrics = self.system_metrics[system_id]
            
            # Update uptime
            if system_info.load_time:
                metrics.uptime = time.time() - system_info.load_time
            
            # Update health status
            if system_info.is_loaded:
                try:
                    instance = self.registry.get_system_instance(system_id)
                    if instance and hasattr(instance, 'health_check'):
                        is_healthy = await asyncio.wait_for(
                            instance.health_check(),
                            timeout=self.recovery_config['health_check_timeout']
                        )
                        
                        if is_healthy:
                            metrics.consecutive_failures = 0
                            system_info.is_healthy = True
                        else:
                            metrics.consecutive_failures += 1
                            system_info.is_healthy = False
                        
                        metrics.last_health_check = datetime.now()
                        system_info.last_health_check = metrics.last_health_check
                        
                except asyncio.TimeoutError:
                    logger.warning(f"Health check timeout for system {system_id}")
                    metrics.consecutive_failures += 1
                    system_info.is_healthy = False
                except Exception as e:
                    logger.error(f"Health check error for system {system_id}: {e}")
                    metrics.consecutive_failures += 1
                    metrics.last_error = str(e)
                    metrics.error_history.append({
                        'timestamp': datetime.now().isoformat(),
                        'error': str(e),
                        'type': 'health_check_error'
                    })
                    system_info.is_healthy = False
            
            # Calculate error rate
            if metrics.requests_processed > 0:
                metrics.error_rate = metrics.failed_requests / metrics.requests_processed
    
    async def _update_resource_usage(self):
        """Update system resource usage"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            self._add_resource_usage(ResourceType.CPU, cpu_percent, 100.0, 100.0 - cpu_percent)
            
            # Memory usage
            memory = psutil.virtual_memory()
            self._add_resource_usage(
                ResourceType.MEMORY, 
                memory.percent, 
                memory.total / (1024**3),  # GB
                memory.available / (1024**3)  # GB
            )
            
            # GPU usage (if available)
            try:
                gpus = GPUtil.getGPUs()
                if gpus:
                    gpu = gpus[0]  # Use first GPU
                    self._add_resource_usage(
                        ResourceType.GPU,
                        gpu.load * 100,
                        gpu.memoryTotal,
                        gpu.memoryFree
                    )
            except Exception:
                pass  # GPU monitoring not available
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            self._add_resource_usage(
                ResourceType.DISK,
                disk_percent,
                disk.total / (1024**3),  # GB
                disk.free / (1024**3)    # GB
            )
            
        except Exception as e:
            logger.error(f"Error updating resource usage: {e}")
    
    def _add_resource_usage(self, resource_type: ResourceType, current: float, maximum: float, available: float):
        """Add resource usage measurement"""
        usage = ResourceUsage(
            resource_type=resource_type,
            current_usage=current,
            max_usage=maximum,
            available=available
        )
        
        self.resource_history[resource_type].append(usage)
        
        # Limit history size
        if len(self.resource_history[resource_type]) > 1440:  # 24 hours of minute data
            self.resource_history[resource_type] = self.resource_history[resource_type][-720:]  # Keep last 12 hours
    
    async def _check_alerts(self):
        """Check for alert conditions"""
        alerts = []
        
        # Check system health
        for system_id, metrics in self.system_metrics.items():
            # High error rate alert
            if metrics.error_rate > 0.5 and metrics.requests_processed > 10:
                alerts.append({
                    'type': 'high_error_rate',
                    'system_id': system_id,
                    'error_rate': metrics.error_rate,
                    'severity': 'warning'
                })
            
            # Consecutive failures alert
            if metrics.consecutive_failures >= self.recovery_config['max_consecutive_failures']:
                alerts.append({
                    'type': 'consecutive_failures',
                    'system_id': system_id,
                    'failure_count': metrics.consecutive_failures,
                    'severity': 'critical'
                })
            
            # System offline alert
            system_info = self.registry.get_system(system_id)
            if system_info and system_info.is_loaded and not system_info.is_healthy:
                alerts.append({
                    'type': 'system_unhealthy',
                    'system_id': system_id,
                    'last_health_check': system_info.last_health_check,
                    'severity': 'error'
                })
        
        # Check resource usage
        for resource_type, history in self.resource_history.items():
            if history:
                latest = history[-1]
                
                # High resource usage alert
                if latest.current_usage > 90:
                    alerts.append({
                        'type': 'high_resource_usage',
                        'resource_type': resource_type.value,
                        'usage_percent': latest.current_usage,
                        'severity': 'warning'
                    })
                
                # Critical resource usage alert
                if latest.current_usage > 95:
                    alerts.append({
                        'type': 'critical_resource_usage',
                        'resource_type': resource_type.value,
                        'usage_percent': latest.current_usage,
                        'severity': 'critical'
                    })
        
        # Process alerts
        for alert in alerts:
            await self._handle_alert(alert)
    
    async def _handle_alert(self, alert: Dict[str, Any]):
        """Handle an alert"""
        alert['timestamp'] = datetime.now().isoformat()
        alert['id'] = f"{alert['type']}_{alert.get('system_id', 'system')}_{int(time.time())}"
        
        # Add to alert history
        self.alert_history.append(alert)
        
        # Limit alert history
        if len(self.alert_history) > 1000:
            self.alert_history = self.alert_history[-500:]
        
        # Call alert callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert['type'], alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
        
        # Log alert
        level = logging.CRITICAL if alert['severity'] == 'critical' else \
                logging.ERROR if alert['severity'] == 'error' else logging.WARNING
        
        logger.log(level, f"ALERT: {alert['type']} - {alert}")
    
    async def _should_recover_system(self, system_id: str, metrics: SystemMetrics) -> bool:
        """Check if a system should be recovered"""
        if not self.enable_auto_recovery:
            return False
        
        system_info = self.registry.get_system(system_id)
        if not system_info:
            return False
        
        # Check if system is loaded but unhealthy
        if system_info.is_loaded and not system_info.is_healthy:
            # Check consecutive failures
            if metrics.consecutive_failures >= self.recovery_config['max_consecutive_failures']:
                return True
            
            # Check error rate
            if (metrics.error_rate > self.recovery_config['restart_threshold'] and 
                metrics.requests_processed > 10):
                return True
        
        return False
    
    async def _recover_system(self, system_id: str):
        """Attempt to recover a failed system"""
        logger.info(f"Attempting to recover system: {system_id}")
        
        try:
            system_info = self.registry.get_system(system_id)
            if not system_info:
                return
            
            # Mark system as offline
            system_info.is_healthy = False
            
            # Get instance and try to shutdown gracefully
            instance = self.registry.get_system_instance(system_id)
            if instance and hasattr(instance, 'shutdown'):
                try:
                    await asyncio.wait_for(instance.shutdown(), timeout=30)
                except asyncio.TimeoutError:
                    logger.warning(f"Shutdown timeout for system {system_id}")
            
            # Remove from loaded systems
            if system_id in self.registry.loaded_systems:
                del self.registry.loaded_systems[system_id]
            
            # Reset system info
            system_info.is_loaded = False
            system_info.instance = None
            
            # Wait for cooldown
            await asyncio.sleep(10)
            
            # Attempt to reload
            success = await self.registry.load_system(system_id)
            
            if success:
                logger.info(f"Successfully recovered system: {system_id}")
                
                # Reset metrics
                metrics = self.system_metrics[system_id]
                metrics.consecutive_failures = 0
                metrics.last_error = None
                
                # Send recovery alert
                await self._handle_alert({
                    'type': 'system_recovered',
                    'system_id': system_id,
                    'severity': 'info'
                })
            else:
                logger.error(f"Failed to recover system: {system_id}")
                
        except Exception as e:
            logger.error(f"Error during system recovery for {system_id}: {e}")
    
    async def _cleanup_old_data(self):
        """Clean up old monitoring data"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        
        # Clean up resource history
        for resource_type in self.resource_history:
            self.resource_history[resource_type] = [
                usage for usage in self.resource_history[resource_type]
                if usage.timestamp > cutoff_time
            ]
        
        # Clean up alert history
        self.alert_history = [
            alert for alert in self.alert_history
            if datetime.fromisoformat(alert['timestamp']) > cutoff_time
        ]
        
        # Clean up error history in metrics
        for metrics in self.system_metrics.values():
            metrics.error_history = [
                error for error in metrics.error_history
                if datetime.fromisoformat(error['timestamp']) > cutoff_time
            ]
    
    def add_alert_callback(self, callback: Callable[[str, Dict[str, Any]], None]):
        """Add alert callback function"""
        self.alert_callbacks.append(callback)
    
    def remove_alert_callback(self, callback: Callable[[str, Dict[str, Any]], None]):
        """Remove alert callback function"""
        if callback in self.alert_callbacks:
            self.alert_callbacks.remove(callback)
    
    def get_system_metrics(self, system_id: str) -> Optional[SystemMetrics]:
        """Get metrics for a specific system"""
        return self.system_metrics.get(system_id)
    
    def get_all_metrics(self) -> Dict[str, SystemMetrics]:
        """Get metrics for all systems"""
        return self.system_metrics.copy()
    
    def get_resource_usage(self, resource_type: ResourceType, hours: int = 1) -> List[ResourceUsage]:
        """Get resource usage history"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        if resource_type in self.resource_history:
            return [
                usage for usage in self.resource_history[resource_type]
                if usage.timestamp > cutoff_time
            ]
        
        return []
    
    def get_alerts(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get recent alerts"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        return [
            alert for alert in self.alert_history
            if datetime.fromisoformat(alert['timestamp']) > cutoff_time
        ]
    
    def get_manager_status(self) -> Dict[str, Any]:
        """Get comprehensive manager status"""
        return {
            'monitoring_active': not self.shutdown_event.is_set(),
            'systems_monitored': len(self.system_metrics),
            'healthy_systems': len([m for m in self.system_metrics.values() if m.consecutive_failures == 0]),
            'total_alerts': len(self.alert_history),
            'auto_recovery_enabled': self.enable_auto_recovery,
            'monitoring_interval': self.monitoring_interval,
            'resource_usage': {
                rt.value: self.resource_history[rt][-1].current_usage 
                if self.resource_history[rt] else 0
                for rt in ResourceType
            }
        }
    
    async def update_system_metrics_from_request(self, system_id: str, success: bool, response_time: float):
        """Update system metrics from a processing request"""
        if system_id in self.system_metrics:
            metrics = self.system_metrics[system_id]
            
            # Update request counts
            metrics.requests_processed += 1
            if success:
                metrics.successful_requests += 1
            else:
                metrics.failed_requests += 1
            
            # Update average response time
            current_avg = metrics.average_response_time
            total_requests = metrics.requests_processed
            metrics.average_response_time = (
                (current_avg * (total_requests - 1) + response_time) / total_requests
            )
            
            # Update last request time
            metrics.last_request_time = datetime.now()
    
    async def shutdown(self):
        """Shutdown the system manager"""
        logger.info("Shutting down AI System Manager...")
        
        # Signal shutdown
        self.shutdown_event.set()
        
        # Cancel monitoring tasks
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        if self.recovery_task:
            self.recovery_task.cancel()
            try:
                await self.recovery_task
            except asyncio.CancelledError:
                pass
        
        logger.info("AI System Manager shutdown complete")