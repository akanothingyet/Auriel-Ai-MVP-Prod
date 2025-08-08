"""
Linux-specific process management implementation.
"""

import os
import signal
import subprocess
import resource
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, IO
import psutil

from .interface import ProcessInterface, ProcessInfo, ProcessPriority


class LinuxProcessManager(ProcessInterface):
    """Linux implementation of process management."""
    
    # Linux nice values mapping
    PRIORITY_MAP = {
        ProcessPriority.IDLE: 19,
        ProcessPriority.BELOW_NORMAL: 10,
        ProcessPriority.NORMAL: 0,
        ProcessPriority.ABOVE_NORMAL: -5,
        ProcessPriority.HIGH: -10,
        ProcessPriority.REALTIME: -20
    }
    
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
        """Launch a new process with Linux-specific handling."""
        # Prepare command
        if isinstance(command, str) and not shell:
            command = command.split()
        
        # Prepare environment
        process_env = os.environ.copy()
        if env:
            process_env.update(env)
        
        # Set up process group for better control
        kwargs['preexec_fn'] = os.setsid
        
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
        
        # Set priority
        self.set_process_priority(process, priority)
        
        # Set up cgroups if available (for resource limits)
        self._setup_cgroups(process)
        
        # Track process
        self._processes[process.pid] = process
        
        return process
    
    def _setup_cgroups(self, process: subprocess.Popen) -> None:
        """Set up cgroups for resource management if available."""
        # Check if cgroups v2 is available
        cgroup_path = Path("/sys/fs/cgroup")
        if not cgroup_path.exists():
            return
        
        # This is a simplified example - full implementation would
        # create and configure cgroup controllers
        pass
    
    def set_process_priority(self, process: Union[subprocess.Popen, int], 
                           priority: ProcessPriority) -> None:
        """Set process priority using nice values."""
        pid = self._get_pid(process)
        nice_value = self.PRIORITY_MAP.get(priority, 0)
        
        try:
            # Use setpriority system call
            os.setpriority(os.PRIO_PROCESS, pid, nice_value)
        except PermissionError:
            # Try with renice command
            try:
                subprocess.run(['renice', str(nice_value), '-p', str(pid)], 
                             capture_output=True, check=False)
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
            if force:
                os.kill(pid, signal.SIGKILL)
            else:
                os.kill(pid, signal.SIGTERM)
            
            # Remove from tracking
            if pid in self._processes:
                del self._processes[pid]
            
            return True
        except ProcessLookupError:
            return False
        except Exception:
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
        """Set resource limits using Linux resource controls."""
        pid = self._get_pid(process)
        
        # Set memory limit using resource limits
        if memory_mb is not None:
            try:
                memory_bytes = memory_mb * 1024 * 1024
                # Set both soft and hard limits
                resource.prlimit(pid, resource.RLIMIT_AS, (memory_bytes, memory_bytes))
            except:
                pass
        
        # CPU limiting through cgroups or cpulimit command
        if cpu_percent is not None:
            try:
                # Try using cpulimit if available
                subprocess.Popen(['cpulimit', '-p', str(pid), '-l', str(cpu_percent)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except:
                # Fall back to nice value adjustment
                if cpu_percent < 20:
                    self.set_process_priority(process, ProcessPriority.IDLE)
                elif cpu_percent < 50:
                    self.set_process_priority(process, ProcessPriority.BELOW_NORMAL)
    
    def create_process_group(self) -> int:
        """Create a new process group."""
        # Create new process group
        os.setpgid(0, 0)
        return os.getpgrp()
    
    def kill_process_group(self, group_id: int) -> None:
        """Kill all processes in a process group."""
        try:
            os.killpg(group_id, signal.SIGTERM)
            # Give processes time to terminate gracefully
            import time
            time.sleep(0.5)
            # Force kill any remaining
            os.killpg(group_id, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except Exception:
            pass
    
    def send_signal(self, process: Union[subprocess.Popen, int], 
                   signal_type: signal.Signals) -> bool:
        """Send a signal to a process."""
        pid = self._get_pid(process)
        
        try:
            os.kill(pid, signal_type)
            return True
        except ProcessLookupError:
            return False
        except Exception:
            return False
    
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
    
    def get_io_counters(self, process: Union[subprocess.Popen, int]) -> Optional[Dict[str, int]]:
        """Get I/O statistics for process."""
        ps_process = self._get_psutil_process(process)
        if ps_process:
            try:
                io = ps_process.io_counters()
                return {
                    'read_count': io.read_count,
                    'write_count': io.write_count,
                    'read_bytes': io.read_bytes,
                    'write_bytes': io.write_bytes
                }
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return None