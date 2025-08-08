"""
Unified process management interface.
"""

import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, IO
import psutil


class ProcessPriority(Enum):
    """Cross-platform process priority levels."""
    IDLE = "idle"
    BELOW_NORMAL = "below_normal"
    NORMAL = "normal"
    ABOVE_NORMAL = "above_normal"
    HIGH = "high"
    REALTIME = "realtime"


@dataclass
class ProcessInfo:
    """Information about a running process."""
    pid: int
    name: str
    command: List[str]
    status: str
    cpu_percent: float
    memory_percent: float
    memory_mb: float
    create_time: float
    
    @classmethod
    def from_psutil(cls, process: psutil.Process) -> 'ProcessInfo':
        """Create ProcessInfo from psutil Process."""
        try:
            with process.oneshot():
                info = process.info
                memory_info = process.memory_info()
                
                return cls(
                    pid=process.pid,
                    name=process.name(),
                    command=process.cmdline(),
                    status=process.status(),
                    cpu_percent=process.cpu_percent(),
                    memory_percent=process.memory_percent(),
                    memory_mb=memory_info.rss / 1024 / 1024,
                    create_time=process.create_time()
                )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None


class ProcessInterface(ABC):
    """Abstract base class for process management."""
    
    def __init__(self):
        """Initialize process interface."""
        self._processes: Dict[int, subprocess.Popen] = {}
    
    def _validate_command(self, command: Union[str, List[str]], shell: bool) -> None:
        """Validate command for security."""
        if shell:
            # Warn about shell=True usage
            import logging
            logging.getLogger(__name__).warning("Using shell=True - ensure command is trusted")
        
        # Check for dangerous patterns in commands
        dangerous_patterns = ['&&', '||', ';', '`', '$(' , '${', '|']
        cmd_str = command if isinstance(command, str) else ' '.join(command)
        
        if not shell and any(pattern in cmd_str for pattern in dangerous_patterns):
            raise ValueError(f"Potentially dangerous command pattern detected: {cmd_str}")
    
    @abstractmethod
    def launch_process(
        self,
        command: Union[str, List[str]],
        cwd: Optional[Path] = None,
        env: Optional[Dict[str, str]] = None,
        shell: bool = False,
        stdin: Optional[IO] = None,
        stdout: Optional[IO] = None,
        stderr: Optional[IO] = None,
        priority: ProcessPriority = ProcessPriority.NORMAL,
        **kwargs
    ) -> subprocess.Popen:
        """Launch a new process with platform-specific handling."""
        pass
    
    @abstractmethod
    def set_process_priority(self, process: Union[subprocess.Popen, int], 
                           priority: ProcessPriority) -> None:
        """Set process priority."""
        pass
    
    @abstractmethod
    def get_process_info(self, process: Union[subprocess.Popen, int]) -> Optional[ProcessInfo]:
        """Get detailed process information."""
        pass
    
    @abstractmethod
    def terminate_process(self, process: Union[subprocess.Popen, int], 
                        force: bool = False) -> bool:
        """Terminate a process gracefully or forcefully."""
        pass
    
    @abstractmethod
    def wait_for_process(self, process: Union[subprocess.Popen, int], 
                       timeout: Optional[float] = None) -> Optional[int]:
        """Wait for process to complete."""
        pass
    
    @abstractmethod
    def list_child_processes(self, parent_pid: Optional[int] = None) -> List[ProcessInfo]:
        """List child processes of current process or specified parent."""
        pass
    
    @abstractmethod
    def set_resource_limits(self, process: Union[subprocess.Popen, int],
                          cpu_percent: Optional[int] = None,
                          memory_mb: Optional[int] = None) -> None:
        """Set resource limits for a process."""
        pass
    
    @abstractmethod
    def create_process_group(self) -> Any:
        """Create a new process group."""
        pass
    
    @abstractmethod
    def kill_process_group(self, group_id: Any) -> None:
        """Kill all processes in a process group."""
        pass
    
    # Common helper methods
    def _get_pid(self, process: Union[subprocess.Popen, int]) -> int:
        """Get PID from process object or integer."""
        if isinstance(process, subprocess.Popen):
            return process.pid
        return process
    
    def _get_psutil_process(self, process: Union[subprocess.Popen, int]) -> Optional[psutil.Process]:
        """Get psutil Process object."""
        try:
            pid = self._get_pid(process)
            return psutil.Process(pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None
    
    def is_process_running(self, process: Union[subprocess.Popen, int]) -> bool:
        """Check if a process is still running."""
        ps_process = self._get_psutil_process(process)
        return ps_process is not None and ps_process.is_running()
    
    def get_process_children(self, process: Union[subprocess.Popen, int], 
                           recursive: bool = True) -> List[ProcessInfo]:
        """Get child processes."""
        ps_process = self._get_psutil_process(process)
        if not ps_process:
            return []
        
        children = []
        try:
            for child in ps_process.children(recursive=recursive):
                info = ProcessInfo.from_psutil(child)
                if info:
                    children.append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        
        return children
    
    def monitor_process(self, process: Union[subprocess.Popen, int], 
                      interval: float = 1.0) -> Dict[str, Any]:
        """Monitor process resource usage."""
        ps_process = self._get_psutil_process(process)
        if not ps_process:
            return {}
        
        try:
            # Get initial CPU percentage
            ps_process.cpu_percent(interval=0)
            
            # Wait for interval
            import time
            time.sleep(interval)
            
            # Get measurements
            with ps_process.oneshot():
                return {
                    'cpu_percent': ps_process.cpu_percent(),
                    'memory_percent': ps_process.memory_percent(),
                    'memory_mb': ps_process.memory_info().rss / 1024 / 1024,
                    'num_threads': ps_process.num_threads(),
                    'io_counters': ps_process.io_counters()._asdict() if hasattr(ps_process, 'io_counters') else None
                }
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return {}
    
    def cleanup_zombies(self) -> int:
        """Clean up zombie processes."""
        count = 0
        for pid, process in list(self._processes.items()):
            if process.poll() is not None:
                # Process has terminated
                del self._processes[pid]
                count += 1
        return count