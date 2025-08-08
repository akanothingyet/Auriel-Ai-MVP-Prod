"""
Resource Monitor - Performance Optimization Engine Component
===========================================================

Real-time tracking of CPU, GPU, memory, disk I/O, and network usage
with cross-platform compatibility and intelligent monitoring.
"""

import time
import threading
import platform
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import deque
import psutil

logger = logging.getLogger(__name__)

try:
    import GPUtil
    GPU_AVAILABLE = True
except ImportError:
    GPU_AVAILABLE = False
    logger.warning("GPUtil not available, GPU monitoring disabled")

try:
    import pynvml
    NVIDIA_ML_AVAILABLE = True
except ImportError:
    NVIDIA_ML_AVAILABLE = False
    logger.warning("pynvml not available, NVIDIA GPU monitoring limited")


@dataclass
class ResourceSnapshot:
    """Snapshot of system resource usage."""
    timestamp: datetime
    cpu_percent: float
    cpu_count: int
    memory_percent: float
    memory_used: float
    memory_total: float
    disk_io_read: float
    disk_io_write: float
    network_io_sent: float
    network_io_recv: float
    gpu_percent: float
    gpu_memory_used: float
    gpu_memory_total: float
    gpu_temperature: float
    process_count: int
    active_tasks: int
    error_count: int


class ResourceMonitor:
    """
    Real-time system resource monitoring with cross-platform support.
    
    Tracks CPU, GPU, memory, disk I/O, and network usage with intelligent
    monitoring and adaptive sampling rates.
    """
    
    def __init__(self, sampling_interval: float = 1.0):
        self.sampling_interval = sampling_interval
        self.platform = platform.system().lower()
        
        # Monitoring state
        self.is_monitoring = False
        self.monitoring_thread = None
        self.snapshots = deque(maxlen=3600)  # Keep 1 hour of data
        
        # Resource tracking
        self.task_start_times = {}
        self.task_durations = deque(maxlen=100)
        self.error_counts = deque(maxlen=100)
        
        # Initialize platform-specific monitoring
        self._initialize_platform_monitoring()
        
        logger.info(f"ResourceMonitor initialized for {self.platform}")
    
    def _initialize_platform_monitoring(self):
        """Initialize platform-specific monitoring."""
        try:
            if self.platform == 'windows':
                self._initialize_windows_monitoring()
            elif self.platform == 'darwin':
                self._initialize_macos_monitoring()
            elif self.platform == 'linux':
                self._initialize_linux_monitoring()
            else:
                logger.warning(f"Unknown platform: {self.platform}")
        except Exception as e:
            logger.error(f"Error initializing platform monitoring: {e}")
    
    def _initialize_windows_monitoring(self):
        """Initialize Windows-specific monitoring."""
        try:
            # Windows performance counters
            self.use_wmi = False
            try:
                import wmi
                self.wmi_connection = wmi.WMI()
                self.use_wmi = True
                logger.info("WMI monitoring enabled for Windows")
            except ImportError:
                logger.warning("WMI not available, using psutil only")
        except Exception as e:
            logger.error(f"Error initializing Windows monitoring: {e}")
    
    def _initialize_macos_monitoring(self):
        """Initialize macOS-specific monitoring."""
        try:
            # macOS system monitoring
            self.use_metal = False
            try:
                # Check for Metal performance monitoring
                import subprocess
                result = subprocess.run(['system_profiler', 'SPDisplaysDataType'], 
                                      capture_output=True, text=True)
                if 'Metal' in result.stdout:
                    self.use_metal = True
                    logger.info("Metal GPU monitoring available")
            except Exception:
                logger.warning("Metal monitoring not available")
        except Exception as e:
            logger.error(f"Error initializing macOS monitoring: {e}")
    
    def _initialize_linux_monitoring(self):
        """Initialize Linux-specific monitoring."""
        try:
            # Linux system monitoring
            self.use_nvidia_smi = False
            try:
                import subprocess
                result = subprocess.run(['nvidia-smi', '--query-gpu=name', '--format=csv'], 
                                      capture_output=True, text=True)
                if result.returncode == 0:
                    self.use_nvidia_smi = True
                    logger.info("nvidia-smi monitoring enabled")
            except Exception:
                logger.warning("nvidia-smi not available")
        except Exception as e:
            logger.error(f"Error initializing Linux monitoring: {e}")
    
    def start_monitoring(self) -> bool:
        """Start resource monitoring."""
        try:
            if self.is_monitoring:
                logger.warning("Resource monitoring already running")
                return False
            
            self.is_monitoring = True
            self.monitoring_thread = threading.Thread(
                target=self._monitoring_loop,
                daemon=True
            )
            self.monitoring_thread.start()
            
            logger.info("Resource monitoring started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start resource monitoring: {e}")
            return False
    
    def stop_monitoring(self) -> bool:
        """Stop resource monitoring."""
        try:
            self.is_monitoring = False
            
            if self.monitoring_thread:
                self.monitoring_thread.join(timeout=5.0)
            
            logger.info("Resource monitoring stopped")
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop resource monitoring: {e}")
            return False
    
    def _monitoring_loop(self):
        """Main monitoring loop."""
        logger.info("Starting resource monitoring loop")
        
        while self.is_monitoring:
            try:
                # Collect resource snapshot
                snapshot = self._collect_snapshot()
                if snapshot:
                    self.snapshots.append(snapshot)
                
                # Sleep until next collection
                time.sleep(self.sampling_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(1.0)  # Brief pause before retrying
    
    def _collect_snapshot(self) -> Optional[ResourceSnapshot]:
        """Collect current resource usage snapshot."""
        try:
            timestamp = datetime.now()
            
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=None)
            cpu_count = psutil.cpu_count()
            
            # Memory metrics
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            memory_used = memory.used / (1024 ** 3)  # GB
            memory_total = memory.total / (1024 ** 3)  # GB
            
            # Disk I/O metrics
            disk_io = psutil.disk_io_counters()
            disk_io_read = disk_io.read_bytes / (1024 ** 2) if disk_io else 0.0  # MB
            disk_io_write = disk_io.write_bytes / (1024 ** 2) if disk_io else 0.0  # MB
            
            # Network I/O metrics
            network_io = psutil.net_io_counters()
            network_io_sent = network_io.bytes_sent / (1024 ** 2) if network_io else 0.0  # MB
            network_io_recv = network_io.bytes_recv / (1024 ** 2) if network_io else 0.0  # MB
            
            # GPU metrics
            gpu_percent, gpu_memory_used, gpu_memory_total, gpu_temperature = self._get_gpu_metrics()
            
            # Process metrics
            process_count = len(psutil.pids())
            active_tasks = len(self.task_start_times)
            error_count = sum(self.error_counts) if self.error_counts else 0
            
            snapshot = ResourceSnapshot(
                timestamp=timestamp,
                cpu_percent=cpu_percent,
                cpu_count=cpu_count,
                memory_percent=memory_percent,
                memory_used=memory_used,
                memory_total=memory_total,
                disk_io_read=disk_io_read,
                disk_io_write=disk_io_write,
                network_io_sent=network_io_sent,
                network_io_recv=network_io_recv,
                gpu_percent=gpu_percent,
                gpu_memory_used=gpu_memory_used,
                gpu_memory_total=gpu_memory_total,
                gpu_temperature=gpu_temperature,
                process_count=process_count,
                active_tasks=active_tasks,
                error_count=error_count
            )
            
            return snapshot
            
        except Exception as e:
            logger.error(f"Error collecting resource snapshot: {e}")
            return None
    
    def _get_gpu_metrics(self) -> tuple:
        """Get GPU metrics across platforms."""
        try:
            gpu_percent = 0.0
            gpu_memory_used = 0.0
            gpu_memory_total = 0.0
            gpu_temperature = 0.0
            
            # Try different GPU monitoring methods
            if GPU_AVAILABLE:
                try:
                    gpus = GPUtil.getGPUs()
                    if gpus:
                        gpu = gpus[0]  # Use first GPU
                        gpu_percent = gpu.load * 100
                        gpu_memory_used = gpu.memoryUsed / 1024  # GB
                        gpu_memory_total = gpu.memoryTotal / 1024  # GB
                        gpu_temperature = gpu.temperature
                except Exception:
                    pass
            
            # Platform-specific GPU monitoring
            if self.platform == 'windows' and hasattr(self, 'use_wmi') and self.use_wmi:
                gpu_percent, gpu_memory_used, gpu_memory_total, gpu_temperature = self._get_windows_gpu_metrics()
            elif self.platform == 'darwin' and hasattr(self, 'use_metal') and self.use_metal:
                gpu_percent, gpu_memory_used, gpu_memory_total, gpu_temperature = self._get_macos_gpu_metrics()
            elif self.platform == 'linux' and hasattr(self, 'use_nvidia_smi') and self.use_nvidia_smi:
                gpu_percent, gpu_memory_used, gpu_memory_total, gpu_temperature = self._get_linux_gpu_metrics()
            
            return gpu_percent, gpu_memory_used, gpu_memory_total, gpu_temperature
            
        except Exception as e:
            logger.error(f"Error getting GPU metrics: {e}")
            return 0.0, 0.0, 0.0, 0.0
    
    def _get_windows_gpu_metrics(self) -> tuple:
        """Get GPU metrics on Windows."""
        try:
            # Windows GPU monitoring via WMI
            gpu_percent = 0.0
            gpu_memory_used = 0.0
            gpu_memory_total = 0.0
            gpu_temperature = 0.0
            
            if hasattr(self, 'wmi_connection'):
                # Query GPU performance
                for gpu in self.wmi_connection.Win32_VideoController():
                    if gpu.AdapterRAM:
                        gpu_memory_total = gpu.AdapterRAM / (1024 ** 3)  # GB
                        break
            
            return gpu_percent, gpu_memory_used, gpu_memory_total, gpu_temperature
            
        except Exception as e:
            logger.error(f"Error getting Windows GPU metrics: {e}")
            return 0.0, 0.0, 0.0, 0.0
    
    def _get_macos_gpu_metrics(self) -> tuple:
        """Get GPU metrics on macOS."""
        try:
            # macOS GPU monitoring
            gpu_percent = 0.0
            gpu_memory_used = 0.0
            gpu_memory_total = 0.0
            gpu_temperature = 0.0
            
            # Use system_profiler for GPU info
            import subprocess
            result = subprocess.run(['system_profiler', 'SPDisplaysDataType'], 
                                  capture_output=True, text=True)
            
            # Parse GPU information
            if 'VRAM' in result.stdout:
                lines = result.stdout.split('\n')
                for line in lines:
                    if 'VRAM' in line:
                        # Extract VRAM size
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if part.isdigit():
                                gpu_memory_total = float(part) / 1024  # GB
                                break
            
            return gpu_percent, gpu_memory_used, gpu_memory_total, gpu_temperature
            
        except Exception as e:
            logger.error(f"Error getting macOS GPU metrics: {e}")
            return 0.0, 0.0, 0.0, 0.0
    
    def _get_linux_gpu_metrics(self) -> tuple:
        """Get GPU metrics on Linux."""
        try:
            # Linux GPU monitoring via nvidia-smi
            gpu_percent = 0.0
            gpu_memory_used = 0.0
            gpu_memory_total = 0.0
            gpu_temperature = 0.0
            
            import subprocess
            
            # Get GPU utilization
            result = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu', '--format=csv,noheader,nounits'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                gpu_percent = float(result.stdout.strip())
            
            # Get GPU memory
            result = subprocess.run(['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                memory_info = result.stdout.strip().split(', ')
                gpu_memory_used = float(memory_info[0]) / 1024  # GB
                gpu_memory_total = float(memory_info[1]) / 1024  # GB
            
            # Get GPU temperature
            result = subprocess.run(['nvidia-smi', '--query-gpu=temperature.gpu', '--format=csv,noheader,nounits'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                gpu_temperature = float(result.stdout.strip())
            
            return gpu_percent, gpu_memory_used, gpu_memory_total, gpu_temperature
            
        except Exception as e:
            logger.error(f"Error getting Linux GPU metrics: {e}")
            return 0.0, 0.0, 0.0, 0.0
    
    def get_cpu_usage(self) -> float:
        """Get current CPU usage percentage."""
        try:
            if self.snapshots:
                return self.snapshots[-1].cpu_percent
            return psutil.cpu_percent(interval=0.1)
        except Exception as e:
            logger.error(f"Error getting CPU usage: {e}")
            return 0.0
    
    def get_gpu_usage(self) -> float:
        """Get current GPU usage percentage."""
        try:
            if self.snapshots:
                return self.snapshots[-1].gpu_percent
            gpu_percent, _, _, _ = self._get_gpu_metrics()
            return gpu_percent
        except Exception as e:
            logger.error(f"Error getting GPU usage: {e}")
            return 0.0
    
    def get_memory_usage(self) -> float:
        """Get current memory usage percentage."""
        try:
            if self.snapshots:
                return self.snapshots[-1].memory_percent
            return psutil.virtual_memory().percent
        except Exception as e:
            logger.error(f"Error getting memory usage: {e}")
            return 0.0
    
    def get_disk_io(self) -> float:
        """Get current disk I/O rate (MB/s)."""
        try:
            if len(self.snapshots) >= 2:
                current = self.snapshots[-1]
                previous = self.snapshots[-2]
                time_diff = (current.timestamp - previous.timestamp).total_seconds()
                
                if time_diff > 0:
                    read_rate = (current.disk_io_read - previous.disk_io_read) / time_diff
                    write_rate = (current.disk_io_write - previous.disk_io_write) / time_diff
                    return read_rate + write_rate
            
            return 0.0
        except Exception as e:
            logger.error(f"Error getting disk I/O: {e}")
            return 0.0
    
    def get_network_io(self) -> float:
        """Get current network I/O rate (MB/s)."""
        try:
            if len(self.snapshots) >= 2:
                current = self.snapshots[-1]
                previous = self.snapshots[-2]
                time_diff = (current.timestamp - previous.timestamp).total_seconds()
                
                if time_diff > 0:
                    sent_rate = (current.network_io_sent - previous.network_io_sent) / time_diff
                    recv_rate = (current.network_io_recv - previous.network_io_recv) / time_diff
                    return sent_rate + recv_rate
            
            return 0.0
        except Exception as e:
            logger.error(f"Error getting network I/O: {e}")
            return 0.0
    
    def get_average_processing_time(self) -> float:
        """Get average processing time for recent tasks."""
        try:
            if self.task_durations:
                return sum(self.task_durations) / len(self.task_durations)
            return 0.0
        except Exception as e:
            logger.error(f"Error getting average processing time: {e}")
            return 0.0
    
    def get_active_tasks(self) -> int:
        """Get number of active tasks."""
        try:
            return len(self.task_start_times)
        except Exception as e:
            logger.error(f"Error getting active tasks: {e}")
            return 0
    
    def get_error_rate(self) -> float:
        """Get current error rate."""
        try:
            if self.error_counts:
                total_errors = sum(self.error_counts)
                return total_errors / len(self.error_counts)
            return 0.0
        except Exception as e:
            logger.error(f"Error getting error rate: {e}")
            return 0.0
    
    def get_throughput(self) -> float:
        """Get current throughput (tasks per second)."""
        try:
            if len(self.task_durations) >= 10:
                # Calculate throughput based on recent task completions
                recent_durations = list(self.task_durations)[-10:]
                avg_duration = sum(recent_durations) / len(recent_durations)
                return 1.0 / avg_duration if avg_duration > 0 else 0.0
            return 0.0
        except Exception as e:
            logger.error(f"Error getting throughput: {e}")
            return 0.0
    
    def track_task_start(self, task_id: str):
        """Track the start of a task."""
        try:
            self.task_start_times[task_id] = time.time()
        except Exception as e:
            logger.error(f"Error tracking task start: {e}")
    
    def track_task_end(self, task_id: str, success: bool = True):
        """Track the end of a task."""
        try:
            if task_id in self.task_start_times:
                start_time = self.task_start_times.pop(task_id)
                duration = time.time() - start_time
                self.task_durations.append(duration)
                
                if not success:
                    self.error_counts.append(1)
                else:
                    self.error_counts.append(0)
        except Exception as e:
            logger.error(f"Error tracking task end: {e}")
    
    def get_resource_history(self, minutes: int = 60) -> List[Dict[str, Any]]:
        """Get resource usage history."""
        try:
            cutoff_time = datetime.now() - timedelta(minutes=minutes)
            
            history = []
            for snapshot in self.snapshots:
                if snapshot.timestamp >= cutoff_time:
                    history.append({
                        'timestamp': snapshot.timestamp.isoformat(),
                        'cpu_percent': snapshot.cpu_percent,
                        'memory_percent': snapshot.memory_percent,
                        'gpu_percent': snapshot.gpu_percent,
                        'disk_io_read': snapshot.disk_io_read,
                        'disk_io_write': snapshot.disk_io_write,
                        'network_io_sent': snapshot.network_io_sent,
                        'network_io_recv': snapshot.network_io_recv,
                        'active_tasks': snapshot.active_tasks,
                        'error_count': snapshot.error_count
                    })
            
            return history
            
        except Exception as e:
            logger.error(f"Error getting resource history: {e}")
            return []
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get system information."""
        try:
            return {
                'platform': self.platform,
                'cpu_count': psutil.cpu_count(),
                'cpu_count_logical': psutil.cpu_count(logical=True),
                'memory_total': psutil.virtual_memory().total / (1024 ** 3),  # GB
                'disk_total': sum(partition.total for partition in psutil.disk_partitions()) / (1024 ** 3),  # GB
                'gpu_available': GPU_AVAILABLE,
                'nvidia_ml_available': NVIDIA_ML_AVAILABLE,
                'monitoring_active': self.is_monitoring,
                'sampling_interval': self.sampling_interval
            }
        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            return {}
    
    def cleanup(self):
        """Clean up resources."""
        try:
            logger.info("Cleaning up ResourceMonitor...")
            
            # Stop monitoring
            self.stop_monitoring()
            
            # Clear data
            self.snapshots.clear()
            self.task_start_times.clear()
            self.task_durations.clear()
            self.error_counts.clear()
            
            logger.info("ResourceMonitor cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during ResourceMonitor cleanup: {e}")