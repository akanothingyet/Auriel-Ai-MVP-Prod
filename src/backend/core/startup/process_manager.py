"""
Process Management System

Manages and monitors all system processes including:
- Learning processes
- Resource allocation
- Background training
- Queue management
- Process health monitoring
"""

import os
import time
import psutil
import logging
import threading
import multiprocessing as mp
from typing import Dict, Optional, List, Any, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from queue import Queue, Empty
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import signal
import sys
import resource
import hashlib

from ..gpu.gpu_manager import GPUManager
from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


@dataclass
class ProcessInfo:
    """Information about a managed process"""
    process_id: str
    process_type: str
    pid: Optional[int]
    status: str  # 'pending', 'running', 'completed', 'failed', 'terminated'
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    cpu_percent: float = 0.0
    memory_mb: float = 0.0
    gpu_memory_mb: float = 0.0
    error: Optional[str] = None
    result: Optional[Any] = None
    
    def update_resource_usage(self):
        """Update resource usage statistics"""
        if self.pid and psutil.pid_exists(self.pid):
            try:
                process = psutil.Process(self.pid)
                self.cpu_percent = process.cpu_percent(interval=0.1)
                self.memory_mb = process.memory_info().rss / 1024 / 1024
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass


@dataclass
class ResourceAllocation:
    """Resource allocation for a process"""
    cpu_cores: Optional[int] = None
    memory_limit_mb: Optional[int] = None
    gpu_devices: List[int] = field(default_factory=list)
    gpu_memory_mb: Optional[int] = None
    priority: int = 5  # 1-10, higher is more important
    timeout_seconds: Optional[int] = None
    
    def __post_init__(self):
        # Validate resource limits
        if self.cpu_cores is not None:
            if self.cpu_cores < 1 or self.cpu_cores > psutil.cpu_count():
                raise ValueError(f"Invalid cpu_cores: {self.cpu_cores}")
        
        if self.memory_limit_mb is not None:
            total_memory_mb = psutil.virtual_memory().total / 1024 / 1024
            if self.memory_limit_mb < 1 or self.memory_limit_mb > total_memory_mb:
                raise ValueError(f"Invalid memory_limit_mb: {self.memory_limit_mb}")
        
        if self.priority < 1 or self.priority > 10:
            raise ValueError(f"Invalid priority: {self.priority}")
        
        if self.timeout_seconds is not None and self.timeout_seconds < 1:
            raise ValueError(f"Invalid timeout_seconds: {self.timeout_seconds}")


class ProcessManager:
    """Manages system processes with resource allocation"""
    
    def __init__(self, max_workers: int = 4, enable_gpu: bool = True):
        # Validate max_workers
        if max_workers < 1 or max_workers > 100:
            raise ValueError(f"Invalid max_workers: {max_workers}")
        
        self.max_workers = max_workers
        self.enable_gpu = enable_gpu
        self.processes: Dict[str, ProcessInfo] = {}
        self.resource_allocations: Dict[str, ResourceAllocation] = {}
        
        # Executors
        self.thread_executor = ThreadPoolExecutor(max_workers=max_workers)
        self.process_executor = ProcessPoolExecutor(max_workers=max_workers)
        
        # GPU management
        self.gpu_manager = GPUManager() if enable_gpu else None
        self.gpu_locks = {}
        
        # Process monitoring
        self.monitor_thread = None
        self.stop_monitoring = threading.Event()
        self._lock = threading.Lock()
        
        # Resource limits
        self.total_memory_mb = psutil.virtual_memory().total / 1024 / 1024
        self.cpu_count = psutil.cpu_count()
        
        # Security: Rate limiter for process creation
        self.rate_limiter = RateLimiter(max_calls=100, time_window=60)
        
        # Security: Maximum processes limit
        self.max_processes = 50
    
    def start_process(self, process_id: str, process_type: str,
                     target: Callable, args: Tuple = (),
                     kwargs: Dict = None, 
                     allocation: Optional[ResourceAllocation] = None,
                     use_multiprocessing: bool = False) -> str:
        """Start a new managed process with security checks"""
        if kwargs is None:
            kwargs = {}
        
        # Validate process ID
        if not InputValidator.validate_string(process_id, max_length=200):
            raise ValueError(f"Invalid process ID: {process_id}")
        
        # Validate process type
        if not InputValidator.validate_string(process_type, max_length=100):
            raise ValueError(f"Invalid process type: {process_type}")
        
        # Check rate limit
        client_id = f"process_manager_{os.getpid()}"
        if not self.rate_limiter.check_rate_limit(client_id, "start_process"):
            raise RuntimeError("Process creation rate limit exceeded")
        
        with self._lock:
            # Check maximum processes limit
            if len(self.processes) >= self.max_processes:
                raise RuntimeError(f"Maximum process limit reached: {self.max_processes}")
            
            if process_id in self.processes:
                raise ValueError(f"Process {process_id} already exists")
            
            # Validate target is callable
            if not callable(target):
                raise ValueError("Target must be callable")
            
            # Create process info
            process_info = ProcessInfo(
                process_id=process_id,
                process_type=process_type,
                pid=None,
                status='pending',
                start_time=None,
                end_time=None
            )
            self.processes[process_id] = process_info
            
            # Set resource allocation
            if allocation:
                self.resource_allocations[process_id] = allocation
                self._allocate_resources(process_id, allocation)
            
            # Apply timeout if specified
            if allocation and allocation.timeout_seconds:
                def timeout_wrapper(*args, **kwargs):
                    import signal
                    def timeout_handler(signum, frame):
                        raise TimeoutError(f"Process {process_id} timed out")
                    
                    signal.signal(signal.SIGALRM, timeout_handler)
                    signal.alarm(allocation.timeout_seconds)
                    try:
                        result = target(*args, **kwargs)
                        signal.alarm(0)
                        return result
                    except Exception:
                        signal.alarm(0)
                        raise
                
                wrapped_target = timeout_wrapper
            else:
                wrapped_target = target
            
            # Start process
            if use_multiprocessing:
                future = self.process_executor.submit(
                    self._run_process, process_id, wrapped_target, args, kwargs
                )
            else:
                future = self.thread_executor.submit(
                    self._run_process, process_id, wrapped_target, args, kwargs
                )
            
            # Store future for tracking
            process_info.future = future
            
            logger.info(f"Started process {process_id} ({process_type})")
            
            return process_id
    
    def _run_process(self, process_id: str, target: Callable,
                    args: Tuple, kwargs: Dict) -> Any:
        """Run process with monitoring"""
        process_info = self.processes[process_id]
        
        try:
            # Update status
            process_info.status = 'running'
            process_info.start_time = datetime.now()
            process_info.pid = os.getpid()
            
            # Apply resource limits if specified
            allocation = self.resource_allocations.get(process_id)
            if allocation:
                self._apply_resource_limits(allocation)
            
            # Run target function
            result = target(*args, **kwargs)
            
            # Update completion
            process_info.status = 'completed'
            process_info.result = result
            
            return result
            
        except Exception as e:
            logger.error(f"Process {process_id} failed: {e}")
            process_info.status = 'failed'
            process_info.error = str(e)
            raise
            
        finally:
            process_info.end_time = datetime.now()
            
            # Release resources
            if process_id in self.resource_allocations:
                self._release_resources(process_id)
    
    def terminate_process(self, process_id: str, timeout: int = 5) -> bool:
        """Terminate a running process"""
        with self._lock:
            if process_id not in self.processes:
                return False
            
            process_info = self.processes[process_id]
            
            if process_info.status != 'running':
                return False
            
            try:
                # Cancel future if exists
                if hasattr(process_info, 'future'):
                    process_info.future.cancel()
                
                # Terminate process if PID exists
                if process_info.pid and psutil.pid_exists(process_info.pid):
                    process = psutil.Process(process_info.pid)
                    process.terminate()
                    process.wait(timeout=timeout)
                
                process_info.status = 'terminated'
                process_info.end_time = datetime.now()
                
                logger.info(f"Terminated process {process_id}")
                return True
                
            except Exception as e:
                logger.error(f"Failed to terminate process {process_id}: {e}")
                return False
    
    def get_process_status(self, process_id: str) -> Optional[ProcessInfo]:
        """Get process status information"""
        return self.processes.get(process_id)
    
    def get_all_processes(self) -> Dict[str, ProcessInfo]:
        """Get all process information"""
        return self.processes.copy()
    
    def _allocate_resources(self, process_id: str, allocation: ResourceAllocation):
        """Allocate resources for a process"""
        # GPU allocation
        if allocation.gpu_devices and self.gpu_manager:
            for gpu_id in allocation.gpu_devices:
                if gpu_id not in self.gpu_locks:
                    self.gpu_locks[gpu_id] = threading.Lock()
                self.gpu_locks[gpu_id].acquire()
                logger.info(f"Allocated GPU {gpu_id} to process {process_id}")
    
    def _release_resources(self, process_id: str):
        """Release allocated resources"""
        allocation = self.resource_allocations.get(process_id)
        if not allocation:
            return
        
        # Release GPU locks
        if allocation.gpu_devices:
            for gpu_id in allocation.gpu_devices:
                if gpu_id in self.gpu_locks:
                    try:
                        self.gpu_locks[gpu_id].release()
                        logger.info(f"Released GPU {gpu_id} from process {process_id}")
                    except:
                        pass
        
        # Remove allocation
        del self.resource_allocations[process_id]
    
    def _apply_resource_limits(self, allocation: ResourceAllocation):
        """Apply resource limits to current process with security checks"""
        try:
            # Set CPU affinity if specified
            if allocation.cpu_cores is not None:
                p = psutil.Process()
                available_cpus = list(range(self.cpu_count))
                # Ensure we don't exceed available CPUs
                selected_cpus = available_cpus[:min(allocation.cpu_cores, len(available_cpus))]
                try:
                    p.cpu_affinity(selected_cpus)
                except (AttributeError, OSError):
                    # CPU affinity not supported on this platform
                    pass
            
            # Set memory limit (platform specific)
            if allocation.memory_limit_mb is not None and sys.platform == 'linux':
                memory_bytes = allocation.memory_limit_mb * 1024 * 1024
                # Ensure memory limit doesn't exceed system memory
                max_memory = int(self.total_memory_mb * 0.8 * 1024 * 1024)  # 80% of total
                memory_bytes = min(memory_bytes, max_memory)
                
                try:
                    resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
                except ValueError:
                    # Invalid resource limit
                    logger.warning(f"Invalid memory limit: {memory_bytes}")
            
            # Set process priority (safely)
            p = psutil.Process()
            try:
                if allocation.priority >= 8:
                    # High priority - but limit how high
                    nice_value = -5 if sys.platform != 'win32' else psutil.HIGH_PRIORITY_CLASS
                elif allocation.priority <= 3:
                    # Low priority
                    nice_value = 10 if sys.platform != 'win32' else psutil.BELOW_NORMAL_PRIORITY_CLASS
                else:
                    # Normal priority
                    nice_value = 0 if sys.platform != 'win32' else psutil.NORMAL_PRIORITY_CLASS
                
                p.nice(nice_value)
            except (psutil.AccessDenied, OSError):
                # Can't change priority - continue anyway
                pass
                
        except Exception as e:
            logger.warning(f"Failed to apply resource limits: {e}")
    
    def start_monitoring(self, interval: int = 5):
        """Start process monitoring"""
        if self.monitor_thread and self.monitor_thread.is_alive():
            return
        
        self.stop_monitoring.clear()
        self.monitor_thread = threading.Thread(
            target=self._monitor_processes,
            args=(interval,)
        )
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        logger.info("Started process monitoring")
    
    def stop_monitoring(self):
        """Stop process monitoring"""
        self.stop_monitoring.set()
        if self.monitor_thread:
            self.monitor_thread.join()
        logger.info("Stopped process monitoring")
    
    def _monitor_processes(self, interval: int):
        """Monitor running processes"""
        while not self.stop_monitoring.is_set():
            with self._lock:
                for process_id, process_info in self.processes.items():
                    if process_info.status == 'running':
                        process_info.update_resource_usage()
            
            time.sleep(interval)
    
    def get_resource_usage(self) -> Dict[str, Any]:
        """Get current resource usage"""
        total_cpu = sum(p.cpu_percent for p in self.processes.values())
        total_memory = sum(p.memory_mb for p in self.processes.values())
        
        gpu_usage = {}
        if self.gpu_manager:
            gpu_info = self.gpu_manager.get_gpu_info()
            for gpu in gpu_info:
                gpu_usage[f"gpu_{gpu['index']}"] = {
                    'memory_used': gpu['memory_used'],
                    'memory_total': gpu['memory_total'],
                    'utilization': gpu['utilization']
                }
        
        return {
            'processes_count': len(self.processes),
            'running_count': sum(1 for p in self.processes.values() if p.status == 'running'),
            'total_cpu_percent': total_cpu,
            'total_memory_mb': total_memory,
            'system_cpu_percent': psutil.cpu_percent(),
            'system_memory_percent': psutil.virtual_memory().percent,
            'gpu_usage': gpu_usage
        }
    
    def cleanup(self):
        """Clean up resources"""
        # Terminate all running processes
        for process_id in list(self.processes.keys()):
            if self.processes[process_id].status == 'running':
                self.terminate_process(process_id)
        
        # Stop monitoring
        self.stop_monitoring.set()
        
        # Shutdown executors
        self.thread_executor.shutdown(wait=True)
        self.process_executor.shutdown(wait=True)


class ProcessMonitor:
    """Advanced process monitoring with alerts"""
    
    def __init__(self, process_manager: ProcessManager):
        self.process_manager = process_manager
        self.alerts: List[Dict[str, Any]] = []
        self.alert_handlers: List[Callable] = []
        self.monitoring_config = {
            'cpu_threshold': 90.0,
            'memory_threshold': 85.0,
            'gpu_memory_threshold': 90.0,
            'process_timeout_seconds': 3600,
            'check_interval': 10
        }
        self._monitor_thread = None
        self._stop_event = threading.Event()
    
    def add_alert_handler(self, handler: Callable):
        """Add alert handler function"""
        self.alert_handlers.append(handler)
    
    def start(self):
        """Start monitoring"""
        if self._monitor_thread and self._monitor_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._monitor_thread = threading.Thread(target=self._monitor_loop)
        self._monitor_thread.daemon = True
        self._monitor_thread.start()
        logger.info("Started process monitor")
    
    def stop(self):
        """Stop monitoring"""
        self._stop_event.set()
        if self._monitor_thread:
            self._monitor_thread.join()
        logger.info("Stopped process monitor")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while not self._stop_event.is_set():
            try:
                self._check_processes()
                self._check_resources()
                self._check_timeouts()
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}")
            
            time.sleep(self.monitoring_config['check_interval'])
    
    def _check_processes(self):
        """Check process health"""
        processes = self.process_manager.get_all_processes()
        
        for process_id, process_info in processes.items():
            if process_info.status == 'running':
                # Check if process is still alive
                if process_info.pid and not psutil.pid_exists(process_info.pid):
                    self._create_alert('process_died', {
                        'process_id': process_id,
                        'process_type': process_info.process_type,
                        'message': 'Process died unexpectedly'
                    })
    
    def _check_resources(self):
        """Check resource usage"""
        usage = self.process_manager.get_resource_usage()
        
        # Check CPU
        if usage['system_cpu_percent'] > self.monitoring_config['cpu_threshold']:
            self._create_alert('high_cpu', {
                'cpu_percent': usage['system_cpu_percent'],
                'threshold': self.monitoring_config['cpu_threshold']
            })
        
        # Check memory
        if usage['system_memory_percent'] > self.monitoring_config['memory_threshold']:
            self._create_alert('high_memory', {
                'memory_percent': usage['system_memory_percent'],
                'threshold': self.monitoring_config['memory_threshold']
            })
        
        # Check GPU memory
        for gpu_id, gpu_info in usage.get('gpu_usage', {}).items():
            memory_percent = (gpu_info['memory_used'] / gpu_info['memory_total']) * 100
            if memory_percent > self.monitoring_config['gpu_memory_threshold']:
                self._create_alert('high_gpu_memory', {
                    'gpu_id': gpu_id,
                    'memory_percent': memory_percent,
                    'threshold': self.monitoring_config['gpu_memory_threshold']
                })
    
    def _check_timeouts(self):
        """Check for timed out processes"""
        processes = self.process_manager.get_all_processes()
        current_time = datetime.now()
        
        for process_id, process_info in processes.items():
            if process_info.status == 'running' and process_info.start_time:
                runtime = (current_time - process_info.start_time).total_seconds()
                if runtime > self.monitoring_config['process_timeout_seconds']:
                    self._create_alert('process_timeout', {
                        'process_id': process_id,
                        'process_type': process_info.process_type,
                        'runtime_seconds': runtime,
                        'timeout_seconds': self.monitoring_config['process_timeout_seconds']
                    })
    
    def _create_alert(self, alert_type: str, data: Dict[str, Any]):
        """Create and dispatch alert"""
        alert = {
            'type': alert_type,
            'timestamp': datetime.now(),
            'data': data
        }
        
        self.alerts.append(alert)
        
        # Dispatch to handlers
        for handler in self.alert_handlers:
            try:
                handler(alert)
            except Exception as e:
                logger.error(f"Alert handler error: {e}")
    
    def get_alerts(self, since: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Get alerts since specified time"""
        if since:
            return [a for a in self.alerts if a['timestamp'] > since]
        return self.alerts.copy()
    
    def clear_alerts(self):
        """Clear alert history"""
        self.alerts.clear()