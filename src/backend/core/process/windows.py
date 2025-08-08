"""
Windows-specific process management implementation.
"""

import os
import subprocess
import ctypes
import ctypes.wintypes
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, IO
import psutil

from .interface import ProcessInterface, ProcessInfo, ProcessPriority


# Windows constants
BELOW_NORMAL_PRIORITY_CLASS = 0x4000
NORMAL_PRIORITY_CLASS = 0x0020
ABOVE_NORMAL_PRIORITY_CLASS = 0x8000
HIGH_PRIORITY_CLASS = 0x0080
IDLE_PRIORITY_CLASS = 0x0040
REALTIME_PRIORITY_CLASS = 0x0100

# Job object constants
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
JOB_OBJECT_LIMIT_CPU = 0x0004
JOB_OBJECT_LIMIT_MEMORY = 0x0100


class WindowsProcessManager(ProcessInterface):
    """Windows implementation of process management."""
    
    # Windows priority class mapping
    PRIORITY_MAP = {
        ProcessPriority.IDLE: IDLE_PRIORITY_CLASS,
        ProcessPriority.BELOW_NORMAL: BELOW_NORMAL_PRIORITY_CLASS,
        ProcessPriority.NORMAL: NORMAL_PRIORITY_CLASS,
        ProcessPriority.ABOVE_NORMAL: ABOVE_NORMAL_PRIORITY_CLASS,
        ProcessPriority.HIGH: HIGH_PRIORITY_CLASS,
        ProcessPriority.REALTIME: REALTIME_PRIORITY_CLASS
    }
    
    def __init__(self):
        """Initialize Windows process manager."""
        super().__init__()
        self._job_objects: Dict[int, ctypes.wintypes.HANDLE] = {}
        self._kernel32 = ctypes.windll.kernel32
    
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
        """Launch a new process with Windows-specific handling."""
        # Prepare command
        if isinstance(command, str) and not shell:
            command = command.split()
        
        # Prepare environment
        process_env = os.environ.copy()
        if env:
            process_env.update(env)
        
        # Windows-specific creation flags
        creation_flags = kwargs.get('creationflags', 0)
        creation_flags |= self.PRIORITY_MAP.get(priority, NORMAL_PRIORITY_CLASS)
        kwargs['creationflags'] = creation_flags
        
        # Create new process group on Windows
        kwargs['start_new_session'] = True
        
        # Launch process
        process = subprocess.Popen(
            command,
            cwd=cwd,
            env=process_env,
            shell=shell,
            stdin=stdin,
            stdout=stdout,
            stderr=stderr,
            **kwargs
        )
        
        # Create job object for better control
        self._create_job_object(process)
        
        # Track process
        self._processes[process.pid] = process
        
        return process
    
    def _create_job_object(self, process: subprocess.Popen) -> None:
        """Create a Windows job object for process management."""
        try:
            # Create job object
            job_handle = self._kernel32.CreateJobObjectW(None, None)
            if job_handle:
                # Assign process to job
                process_handle = self._kernel32.OpenProcess(
                    0x1F0FFF,  # PROCESS_ALL_ACCESS
                    False,
                    process.pid
                )
                
                if process_handle:
                    self._kernel32.AssignProcessToJobObject(job_handle, process_handle)
                    self._kernel32.CloseHandle(process_handle)
                    self._job_objects[process.pid] = job_handle
        except:
            pass
    
    def set_process_priority(self, process: Union[subprocess.Popen, int], 
                           priority: ProcessPriority) -> None:
        """Set process priority using Windows priority classes."""
        pid = self._get_pid(process)
        priority_class = self.PRIORITY_MAP.get(priority, NORMAL_PRIORITY_CLASS)
        
        try:
            process_handle = self._kernel32.OpenProcess(0x0200, False, pid)
            if process_handle:
                self._kernel32.SetPriorityClass(process_handle, priority_class)
                self._kernel32.CloseHandle(process_handle)
        except:
            pass
    
    def get_process_info(self, process: Union[subprocess.Popen, int]) -> Optional[ProcessInfo]:
        """Get detailed process information."""
        ps_process = self._get_psutil_process(process)
        if ps_process:
            return ProcessInfo.from_psutil(ps_process)
        return None
    
    def terminate_process(self, process: Union[subprocess.Popen, int], 
                        force: bool = False) -> bool:
        """Terminate a process gracefully or forcefully."""
        pid = self._get_pid(process)
        
        try:
            if pid in self._job_objects:
                # Terminate via job object
                job_handle = self._job_objects[pid]
                self._kernel32.TerminateJobObject(job_handle, 0)
                self._kernel32.CloseHandle(job_handle)
                del self._job_objects[pid]
            else:
                # Direct termination
                ps_process = self._get_psutil_process(process)
                if ps_process:
                    if force:
                        ps_process.kill()
                    else:
                        ps_process.terminate()
            
            # Remove from tracking
            if pid in self._processes:
                del self._processes[pid]
            
            return True
        except:
            return False
    
    def wait_for_process(self, process: Union[subprocess.Popen, int], 
                       timeout: Optional[float] = None) -> Optional[int]:
        """Wait for process to complete."""
        if isinstance(process, subprocess.Popen):
            try:
                return process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                return None
        else:
            # For PID, use psutil
            ps_process = self._get_psutil_process(process)
            if ps_process:
                try:
                    return ps_process.wait(timeout=timeout)
                except psutil.TimeoutExpired:
                    return None
        return None
    
    def list_child_processes(self, parent_pid: Optional[int] = None) -> List[ProcessInfo]:
        """List child processes."""
        if parent_pid is None:
            parent_pid = os.getpid()
        
        return self.get_process_children(parent_pid, recursive=True)
    
    def set_resource_limits(self, process: Union[subprocess.Popen, int],
                          cpu_percent: Optional[int] = None,
                          memory_mb: Optional[int] = None) -> None:
        """Set resource limits using Windows job objects."""
        pid = self._get_pid(process)
        
        if pid not in self._job_objects:
            return
        
        job_handle = self._job_objects[pid]
        
        # Set CPU limit
        if cpu_percent is not None:
            # Windows uses CPU rate control (percentage * 100)
            cpu_rate = min(cpu_percent * 100, 10000)  # Max 100%
            
            # This would require JOBOBJECT_CPU_RATE_CONTROL_INFORMATION structure
            # Simplified for demonstration
        
        # Set memory limit
        if memory_mb is not None:
            memory_bytes = memory_mb * 1024 * 1024
            
            # This would require JOBOBJECT_EXTENDED_LIMIT_INFORMATION structure
            # Simplified for demonstration
    
    def create_process_group(self) -> int:
        """Create a new process group (job object on Windows)."""
        # On Windows, we use job objects instead of process groups
        job_handle = self._kernel32.CreateJobObjectW(None, None)
        if job_handle:
            # Return handle as group ID
            return job_handle
        return 0
    
    def kill_process_group(self, group_id: int) -> None:
        """Kill all processes in a job object."""
        try:
            # Terminate job object
            self._kernel32.TerminateJobObject(group_id, 0)
            self._kernel32.CloseHandle(group_id)
        except:
            pass
    
    def send_signal(self, process: Union[subprocess.Popen, int], 
                   signal_type: Any) -> bool:
        """Windows doesn't support POSIX signals - use terminate instead."""
        # On Windows, we can only terminate or send CTRL events
        return self.terminate_process(process, force=False)
    
    def get_open_files(self, process: Union[subprocess.Popen, int]) -> List[str]:
        """Get list of files opened by process."""
        ps_process = self._get_psutil_process(process)
        if ps_process:
            try:
                return [f.path for f in ps_process.open_files()]
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return []
    
    def get_connections(self, process: Union[subprocess.Popen, int]) -> List[Dict[str, Any]]:
        """Get network connections of process."""
        ps_process = self._get_psutil_process(process)
        if ps_process:
            try:
                connections = []
                for conn in ps_process.connections():
                    connections.append({
                        'fd': conn.fd,
                        'family': conn.family,
                        'type': conn.type,
                        'local_addr': conn.laddr,
                        'remote_addr': conn.raddr,
                        'status': conn.status
                    })
                return connections
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return []