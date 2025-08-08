"""
Health Check System

Monitors and reports on system component health including:
- Model availability
- Database connectivity
- GPU status
- Memory usage
- Process health
- Pattern cache status
"""

import os
import time
import psutil
import logging
import threading
from typing import Dict, Optional, List, Any, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json
import traceback

import torch
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from ..gpu.gpu_manager import GPUManager
from ...database.connection import DatabaseConnection
from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.secure_file_handler import SecureFileHandler
from ...filesystem.paths import SafePath

logger = logging.getLogger(__name__)


class HealthStatus(Enum):
    """Health status levels"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class ComponentHealth:
    """Health information for a system component"""
    component_name: str
    status: HealthStatus
    last_check: datetime
    details: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'component_name': self.component_name,
            'status': self.status.value,
            'last_check': self.last_check.isoformat(),
            'details': self.details,
            'error': self.error
        }


@dataclass
class SystemHealth:
    """Overall system health status"""
    status: HealthStatus
    timestamp: datetime
    components: Dict[str, ComponentHealth]
    metrics: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'status': self.status.value,
            'timestamp': self.timestamp.isoformat(),
            'components': {k: v.to_dict() for k, v in self.components.items()},
            'metrics': self.metrics
        }
    
    def get_unhealthy_components(self) -> List[str]:
        """Get list of unhealthy components"""
        return [
            name for name, health in self.components.items()
            if health.status in [HealthStatus.UNHEALTHY, HealthStatus.DEGRADED]
        ]


class HealthChecker:
    """Performs health checks on system components"""
    
    def __init__(self, check_interval: int = 60):
        self.check_interval = check_interval
        self.components: Dict[str, Callable[[], ComponentHealth]] = {}
        self.last_check: Optional[datetime] = None
        self.current_health: Optional[SystemHealth] = None
        self.health_history: List[SystemHealth] = []
        self.max_history_size = 100
        
        # Component dependencies
        self.gpu_manager = GPUManager()
        self.db_connection: Optional[DatabaseConnection] = None
        
        # Register default health checks
        self._register_default_checks()
        
        # Health check thread
        self._check_thread = None
        self._stop_event = threading.Event()
        self._health_callbacks: List[Callable[[SystemHealth], None]] = []
    
    def _register_default_checks(self):
        """Register default component health checks"""
        self.register_component("system_resources", self._check_system_resources)
        self.register_component("gpu_status", self._check_gpu_status)
        self.register_component("database", self._check_database)
        self.register_component("models", self._check_models)
        self.register_component("disk_space", self._check_disk_space)
        self.register_component("memory", self._check_memory)
        self.register_component("pattern_cache", self._check_pattern_cache)
    
    def register_component(self, name: str, check_func: Callable[[], ComponentHealth]):
        """Register a component health check"""
        self.components[name] = check_func
        logger.info(f"Registered health check for component: {name}")
    
    def add_health_callback(self, callback: Callable[[SystemHealth], None]):
        """Add callback for health status changes"""
        self._health_callbacks.append(callback)
    
    def start_monitoring(self):
        """Start continuous health monitoring"""
        if self._check_thread and self._check_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._check_thread = threading.Thread(target=self._monitor_loop)
        self._check_thread.daemon = True
        self._check_thread.start()
        logger.info("Started health monitoring")
    
    def stop_monitoring(self):
        """Stop health monitoring"""
        self._stop_event.set()
        if self._check_thread:
            self._check_thread.join()
        logger.info("Stopped health monitoring")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while not self._stop_event.is_set():
            try:
                health = self.check_health()
                
                # Notify callbacks if health changed
                if self._has_health_changed(health):
                    for callback in self._health_callbacks:
                        try:
                            callback(health)
                        except Exception as e:
                            logger.error(f"Health callback error: {e}")
                
            except Exception as e:
                logger.error(f"Error in health monitor loop: {e}")
            
            self._stop_event.wait(self.check_interval)
    
    def check_health(self) -> SystemHealth:
        """Perform all health checks"""
        component_health = {}
        
        # Check each component
        for name, check_func in self.components.items():
            try:
                health = check_func()
                component_health[name] = health
            except Exception as e:
                logger.error(f"Health check failed for {name}: {e}")
                component_health[name] = ComponentHealth(
                    component_name=name,
                    status=HealthStatus.UNKNOWN,
                    last_check=datetime.now(),
                    error=str(e)
                )
        
        # Determine overall status
        overall_status = self._determine_overall_status(component_health)
        
        # Calculate system metrics
        metrics = self._calculate_system_metrics()
        
        # Create health report
        health = SystemHealth(
            status=overall_status,
            timestamp=datetime.now(),
            components=component_health,
            metrics=metrics
        )
        
        # Update state
        self.last_check = datetime.now()
        self.current_health = health
        
        # Add to history
        self.health_history.append(health)
        if len(self.health_history) > self.max_history_size:
            self.health_history.pop(0)
        
        return health
    
    def _determine_overall_status(self, components: Dict[str, ComponentHealth]) -> HealthStatus:
        """Determine overall system health from component statuses"""
        statuses = [c.status for c in components.values()]
        
        if any(s == HealthStatus.UNHEALTHY for s in statuses):
            return HealthStatus.UNHEALTHY
        elif any(s == HealthStatus.DEGRADED for s in statuses):
            return HealthStatus.DEGRADED
        elif any(s == HealthStatus.UNKNOWN for s in statuses):
            return HealthStatus.UNKNOWN
        else:
            return HealthStatus.HEALTHY
    
    def _calculate_system_metrics(self) -> Dict[str, Any]:
        """Calculate overall system metrics"""
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        metrics = {
            'cpu_percent': cpu_percent,
            'memory_percent': memory.percent,
            'memory_available_gb': memory.available / (1024**3),
            'disk_percent': disk.percent,
            'disk_free_gb': disk.free / (1024**3),
            'process_count': len(psutil.pids()),
            'uptime_hours': self._get_system_uptime()
        }
        
        return metrics
    
    def _get_system_uptime(self) -> float:
        """Get system uptime in hours"""
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time
        return uptime.total_seconds() / 3600
    
    def _has_health_changed(self, new_health: SystemHealth) -> bool:
        """Check if health status has changed"""
        if not self.current_health:
            return True
        
        # Check overall status change
        if new_health.status != self.current_health.status:
            return True
        
        # Check component status changes
        for name, health in new_health.components.items():
            if name not in self.current_health.components:
                return True
            if health.status != self.current_health.components[name].status:
                return True
        
        return False
    
    # Component health check implementations
    
    def _check_system_resources(self) -> ComponentHealth:
        """Check overall system resource health"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            status = HealthStatus.HEALTHY
            if cpu_percent > 90:
                status = HealthStatus.DEGRADED
            elif cpu_percent > 95:
                status = HealthStatus.UNHEALTHY
            
            if memory.percent > 85:
                status = HealthStatus.DEGRADED
            elif memory.percent > 95:
                status = HealthStatus.UNHEALTHY
            
            return ComponentHealth(
                component_name="system_resources",
                status=status,
                last_check=datetime.now(),
                details={
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory.percent,
                    'memory_available_gb': memory.available / (1024**3)
                }
            )
        except Exception as e:
            return ComponentHealth(
                component_name="system_resources",
                status=HealthStatus.UNKNOWN,
                last_check=datetime.now(),
                error=str(e)
            )
    
    def _check_gpu_status(self) -> ComponentHealth:
        """Check GPU availability and health"""
        try:
            if not torch.cuda.is_available():
                return ComponentHealth(
                    component_name="gpu_status",
                    status=HealthStatus.DEGRADED,
                    last_check=datetime.now(),
                    details={'available': False, 'reason': 'CUDA not available'}
                )
            
            gpu_info = self.gpu_manager.get_gpu_info()
            if not gpu_info:
                return ComponentHealth(
                    component_name="gpu_status",
                    status=HealthStatus.DEGRADED,
                    last_check=datetime.now(),
                    details={'available': False, 'reason': 'No GPU info available'}
                )
            
            # Check GPU memory usage
            status = HealthStatus.HEALTHY
            max_memory_usage = 0
            
            for gpu in gpu_info:
                memory_percent = (gpu['memory_used'] / gpu['memory_total']) * 100
                max_memory_usage = max(max_memory_usage, memory_percent)
                
                if memory_percent > 85:
                    status = HealthStatus.DEGRADED
                elif memory_percent > 95:
                    status = HealthStatus.UNHEALTHY
            
            return ComponentHealth(
                component_name="gpu_status",
                status=status,
                last_check=datetime.now(),
                details={
                    'gpu_count': len(gpu_info),
                    'max_memory_usage_percent': max_memory_usage,
                    'gpus': gpu_info
                }
            )
        except Exception as e:
            return ComponentHealth(
                component_name="gpu_status",
                status=HealthStatus.UNKNOWN,
                last_check=datetime.now(),
                error=str(e)
            )
    
    def _check_database(self) -> ComponentHealth:
        """Check database connectivity and health securely"""
        try:
            if not self.db_connection:
                self.db_connection = DatabaseConnection()
            
            # Test connection with safe query
            start_time = time.time()
            with self.db_connection.get_session() as session:
                # Use parameterized query for safety
                result = session.execute(
                    text("SELECT :value AS test_value").params(value=1)
                )
                result.scalar()
            
            query_time = time.time() - start_time
            
            status = HealthStatus.HEALTHY
            if query_time > 1.0:
                status = HealthStatus.DEGRADED
            elif query_time > 5.0:
                status = HealthStatus.UNHEALTHY
            
            return ComponentHealth(
                component_name="database",
                status=status,
                last_check=datetime.now(),
                details={
                    'connected': True,
                    'query_time_seconds': round(query_time, 3)
                }
            )
        except SQLAlchemyError as e:
            # Don't expose full database errors
            logger.error(f"Database health check failed: {e}")
            return ComponentHealth(
                component_name="database",
                status=HealthStatus.UNHEALTHY,
                last_check=datetime.now(),
                error="Database connection failed"
            )
        except Exception as e:
            logger.error(f"Unexpected database health check error: {e}")
            return ComponentHealth(
                component_name="database",
                status=HealthStatus.UNHEALTHY,
                last_check=datetime.now(),
                error="Health check failed"
            )
    
    def _check_models(self) -> ComponentHealth:
        """Check ML model availability securely"""
        try:
            # Use SafePath to prevent directory traversal
            safe_path = SafePath("models")
            model_dir = safe_path.path
            
            if not os.path.exists(model_dir):
                return ComponentHealth(
                    component_name="models",
                    status=HealthStatus.DEGRADED,
                    last_check=datetime.now(),
                    details={'model_directory_exists': False}
                )
            
            # Safely list model files
            model_files = []
            try:
                for f in os.listdir(model_dir):
                    if f.endswith('.pth') and InputValidator.validate_filename(f):
                        model_files.append(f)
            except OSError as e:
                logger.error(f"Error listing model files: {e}")
            
            status = HealthStatus.HEALTHY
            if len(model_files) == 0:
                status = HealthStatus.DEGRADED
            
            return ComponentHealth(
                component_name="models",
                status=status,
                last_check=datetime.now(),
                details={
                    'model_count': len(model_files),
                    'model_files': model_files[:10]  # Limit to first 10 files
                }
            )
        except Exception as e:
            logger.error(f"Model check error: {e}")
            return ComponentHealth(
                component_name="models",
                status=HealthStatus.UNKNOWN,
                last_check=datetime.now(),
                error="Model check failed"
            )
    
    def _check_disk_space(self) -> ComponentHealth:
        """Check disk space availability"""
        try:
            disk = psutil.disk_usage('/')
            
            status = HealthStatus.HEALTHY
            if disk.percent > 80:
                status = HealthStatus.DEGRADED
            elif disk.percent > 95:
                status = HealthStatus.UNHEALTHY
            
            return ComponentHealth(
                component_name="disk_space",
                status=status,
                last_check=datetime.now(),
                details={
                    'disk_percent': disk.percent,
                    'disk_free_gb': disk.free / (1024**3),
                    'disk_total_gb': disk.total / (1024**3)
                }
            )
        except Exception as e:
            return ComponentHealth(
                component_name="disk_space",
                status=HealthStatus.UNKNOWN,
                last_check=datetime.now(),
                error=str(e)
            )
    
    def _check_memory(self) -> ComponentHealth:
        """Check memory health in detail"""
        try:
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            status = HealthStatus.HEALTHY
            if memory.percent > 85 or swap.percent > 50:
                status = HealthStatus.DEGRADED
            elif memory.percent > 95 or swap.percent > 80:
                status = HealthStatus.UNHEALTHY
            
            return ComponentHealth(
                component_name="memory",
                status=status,
                last_check=datetime.now(),
                details={
                    'memory_percent': memory.percent,
                    'memory_available_gb': memory.available / (1024**3),
                    'memory_total_gb': memory.total / (1024**3),
                    'swap_percent': swap.percent,
                    'swap_used_gb': swap.used / (1024**3)
                }
            )
        except Exception as e:
            return ComponentHealth(
                component_name="memory",
                status=HealthStatus.UNKNOWN,
                last_check=datetime.now(),
                error=str(e)
            )
    
    def _check_pattern_cache(self) -> ComponentHealth:
        """Check pattern cache health securely"""
        try:
            # Use SafePath to prevent directory traversal
            safe_path = SafePath("cache/patterns")
            cache_dir = safe_path.path
            
            if not os.path.exists(cache_dir):
                return ComponentHealth(
                    component_name="pattern_cache",
                    status=HealthStatus.DEGRADED,
                    last_check=datetime.now(),
                    details={'cache_directory_exists': False}
                )
            
            # Check for JSON cache file (not pickle for security)
            cache_file = os.path.join(cache_dir, "pattern_cache.json")
            cache_exists = os.path.exists(cache_file)
            cache_size = 0
            
            if cache_exists:
                try:
                    cache_size = os.path.getsize(cache_file)
                    # Validate cache size is reasonable
                    max_cache_size = 100 * 1024 * 1024  # 100MB
                    if cache_size > max_cache_size:
                        logger.warning(f"Pattern cache unusually large: {cache_size} bytes")
                except OSError:
                    pass
            
            status = HealthStatus.HEALTHY
            if not cache_exists:
                status = HealthStatus.DEGRADED
            elif cache_size == 0:
                status = HealthStatus.DEGRADED
            
            return ComponentHealth(
                component_name="pattern_cache",
                status=status,
                last_check=datetime.now(),
                details={
                    'cache_exists': cache_exists,
                    'cache_size_mb': round(cache_size / (1024**2), 2)
                }
            )
        except Exception as e:
            logger.error(f"Pattern cache check error: {e}")
            return ComponentHealth(
                component_name="pattern_cache",
                status=HealthStatus.UNKNOWN,
                last_check=datetime.now(),
                error="Cache check failed"
            )
    
    def get_health_report(self) -> Optional[SystemHealth]:
        """Get current health report"""
        return self.current_health
    
    def get_health_history(self, hours: int = 24) -> List[SystemHealth]:
        """Get health history for specified hours"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        return [h for h in self.health_history if h.timestamp > cutoff_time]
    
    def export_health_report(self, filepath: str):
        """Export health report to file securely"""
        # Validate filepath
        if not InputValidator.validate_path(filepath):
            raise ValueError(f"Invalid filepath: {filepath}")
        
        # Use SafePath to prevent directory traversal
        safe_path = SafePath(filepath)
        if not safe_path.is_safe():
            raise ValueError(f"Unsafe filepath: {filepath}")
        
        if not self.current_health:
            self.check_health()
        
        report = {
            'current_health': self.current_health.to_dict() if self.current_health else None,
            'history_summary': {
                'checks_performed': len(self.health_history),
                'healthy_percentage': self._calculate_health_percentage(HealthStatus.HEALTHY),
                'degraded_percentage': self._calculate_health_percentage(HealthStatus.DEGRADED),
                'unhealthy_percentage': self._calculate_health_percentage(HealthStatus.UNHEALTHY)
            },
            'generated_at': datetime.now().isoformat()
        }
        
        # Use secure file handler
        secure_handler = SecureFileHandler()
        with secure_handler.secure_temp_file(mode='w', suffix='.json') as temp_file:
            json.dump(report, temp_file, indent=2)
            temp_file.flush()
            
            # Move atomically to final location
            secure_handler.secure_move(temp_file.name, filepath)
    
    def _calculate_health_percentage(self, status: HealthStatus) -> float:
        """Calculate percentage of time in given health status"""
        if not self.health_history:
            return 0.0
        
        count = sum(1 for h in self.health_history if h.status == status)
        return (count / len(self.health_history)) * 100