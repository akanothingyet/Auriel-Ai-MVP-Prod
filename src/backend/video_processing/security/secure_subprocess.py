"""
Secure subprocess execution for video processing
"""

import subprocess
import shlex
import os
import signal
import threading
import psutil
from pathlib import Path
from typing import List, Dict, Any, Optional, Union, Tuple
import logging
from contextlib import contextmanager

# Import resource module only on Unix systems
try:
    import resource
except ImportError:
    # Windows doesn't have the resource module
    resource = None

from backend.core.security.input_validator import InputValidator
from backend.core.platform import Platform

logger = logging.getLogger(__name__)

class SecureSubprocess:
    """Secure wrapper for subprocess operations"""
    
    # Whitelist of allowed executables
    ALLOWED_EXECUTABLES = {
        'ffmpeg', 'ffprobe', 'ffplay',
        'python', 'python3',
        'whisper', 'openai-whisper'
    }
    
    # Dangerous command patterns
    DANGEROUS_PATTERNS = [
        ';', '&&', '||', '|', '`', '$(',
        '>', '<', '>>', '2>', '&>',
        'rm ', 'del ', 'format ', 'dd ',
        'curl ', 'wget ', 'nc ', 'netcat ',
        '../', '..\\', '~/', 'C:\\',
        'cmd.exe', 'powershell', 'bash', 'sh'
    ]
    
    def __init__(self, max_memory_mb: int = 2048, max_cpu_seconds: int = 300):
        self.platform = Platform()
        self.input_validator = InputValidator()
        self.max_memory_mb = max_memory_mb
        self.max_cpu_seconds = max_cpu_seconds
        
    def run_command(self, command: List[str], 
                   timeout: int = 60,
                   allowed_executables: Optional[List[str]] = None,
                   env: Optional[Dict[str, str]] = None,
                   cwd: Optional[Union[str, Path]] = None) -> subprocess.CompletedProcess:
        """Securely run a subprocess command"""
        
        if not command:
            raise ValueError("Empty command")
            
        # Validate executable
        executable = command[0]
        allowed = allowed_executables or self.ALLOWED_EXECUTABLES
        
        if not self._is_allowed_executable(executable, allowed):
            raise SecurityError(f"Executable not allowed: {executable}")
            
        # Validate all parameters
        for param in command:
            if self._contains_dangerous_pattern(param):
                raise SecurityError(f"Dangerous pattern detected in parameter: {param}")
                
        # Create secure environment
        secure_env = self._create_secure_environment(env)
        
        # Validate working directory
        if cwd:
            cwd = Path(cwd).resolve()
            if not cwd.exists() or not cwd.is_dir():
                raise ValueError(f"Invalid working directory: {cwd}")
                
        try:
            # Set resource limits
            with self._resource_limits():
                # Run with security restrictions
                process = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    env=secure_env,
                    cwd=cwd,
                    # Security flags
                    shell=False,  # Never use shell
                    check=False,  # Don't raise on non-zero exit
                    preexec_fn=self._set_process_limits if self.platform.get_os() != "windows" else None
                )
                
            # Monitor for suspicious behavior
            if self._is_suspicious_output(process):
                logger.warning(f"Suspicious subprocess output detected for command: {command[0]}")
                
            return process
            
        except subprocess.TimeoutExpired as e:
            logger.error(f"Command timeout: {command[0]}")
            # Kill the process group
            self._kill_process_group(e.args[1])
            raise
        except Exception as e:
            logger.error(f"Subprocess error: {e}")
            raise
            
    def _is_allowed_executable(self, executable: str, allowed: List[str]) -> bool:
        """Check if executable is allowed"""
        # Extract base name
        base_name = Path(executable).name.lower()
        
        # Check against whitelist
        return base_name in allowed or executable in allowed
        
    def _contains_dangerous_pattern(self, param: str) -> bool:
        """Check for dangerous patterns in parameters"""
        param_lower = param.lower()
        
        for pattern in self.DANGEROUS_PATTERNS:
            if pattern in param_lower:
                return True
                
        return False
        
    def _create_secure_environment(self, custom_env: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        """Create secure environment variables"""
        # Start with minimal environment
        secure_env = {
            'PATH': os.environ.get('PATH', ''),
            'HOME': os.environ.get('HOME', ''),
            'TEMP': os.environ.get('TEMP', '/tmp'),
            'TMP': os.environ.get('TMP', '/tmp'),
        }
        
        # Remove dangerous variables
        dangerous_vars = [
            'LD_PRELOAD', 'LD_LIBRARY_PATH', 'DYLD_INSERT_LIBRARIES',
            'PYTHONPATH', 'PERL5LIB', 'RUBYLIB', 'NODE_PATH'
        ]
        
        for var in dangerous_vars:
            secure_env.pop(var, None)
            
        # Add custom environment if provided
        if custom_env:
            # Validate custom environment
            for key, value in custom_env.items():
                if self._contains_dangerous_pattern(value):
                    logger.warning(f"Skipping dangerous environment variable: {key}")
                    continue
                secure_env[key] = value
                
        return secure_env
        
    @contextmanager
    def _resource_limits(self):
        """Context manager for resource limits"""
        if self.platform.get_os() == "windows" or resource is None:
            # Windows doesn't support resource limits in the same way
            yield
        else:
            # Save current limits
            old_cpu = resource.getrlimit(resource.RLIMIT_CPU)
            old_as = resource.getrlimit(resource.RLIMIT_AS)
            
            try:
                # Set new limits
                resource.setrlimit(resource.RLIMIT_CPU, (self.max_cpu_seconds, self.max_cpu_seconds))
                resource.setrlimit(resource.RLIMIT_AS, (self.max_memory_mb * 1024 * 1024, self.max_memory_mb * 1024 * 1024))
                yield
            finally:
                # Restore limits
                resource.setrlimit(resource.RLIMIT_CPU, old_cpu)
                resource.setrlimit(resource.RLIMIT_AS, old_as)
                
    def _set_process_limits(self):
        """Set process limits (Unix only)"""
        # Set nice value to lower priority
        try:
            os.nice(10)
        except AttributeError:
            # Windows doesn't have os.nice
            pass
        
        # Create new process group
        try:
            os.setpgrp()
        except AttributeError:
            # Windows doesn't have os.setpgrp
            pass
        
    def _kill_process_group(self, pid: int):
        """Kill process and all its children"""
        try:
            if self.platform.get_os() == "windows":
                # Windows: use taskkill
                subprocess.run(['taskkill', '/F', '/T', '/PID', str(pid)], 
                             capture_output=True, check=False)
            else:
                # Unix: kill process group
                try:
                    os.killpg(os.getpgid(pid), signal.SIGKILL)
                except AttributeError:
                    # Fallback if killpg is not available
                    os.kill(pid, signal.SIGKILL)
        except:
            pass
            
    def _is_suspicious_output(self, process: subprocess.CompletedProcess) -> bool:
        """Check if subprocess output contains suspicious patterns"""
        output = process.stdout + process.stderr
        
        suspicious_patterns = [
            'permission denied',
            'access denied', 
            'segmentation fault',
            'buffer overflow',
            'stack smashing',
            'command not found',
            'no such file or directory'
        ]
        
        output_lower = output.lower()
        return any(pattern in output_lower for pattern in suspicious_patterns)
        
    def validate_ffmpeg_filter(self, filter_string: str) -> bool:
        """Validate ffmpeg filter string for security"""
        # Disallow certain dangerous filters
        dangerous_filters = [
            'movie=', 'amovie=',  # Can read arbitrary files
            'nullsrc=', 'nullsink=',  # Can cause resource exhaustion
            'life=', 'mandelbrot=',  # CPU intensive
            'cellauto=', 'sierpinski='  # CPU intensive
        ]
        
        filter_lower = filter_string.lower()
        for dangerous in dangerous_filters:
            if dangerous in filter_lower:
                return False
                
        # Check for suspicious patterns
        if self._contains_dangerous_pattern(filter_string):
            return False
            
        return True
        
    def sanitize_ffmpeg_command(self, command: List[str]) -> List[str]:
        """Sanitize ffmpeg command for security"""
        sanitized = []
        
        # Map of parameter to validation function
        param_validators = {
            '-i': lambda x: not x.startswith('http') and not x.startswith('rtmp'),
            '-vf': self.validate_ffmpeg_filter,
            '-af': self.validate_ffmpeg_filter,
            '-filter_complex': self.validate_ffmpeg_filter
        }
        
        i = 0
        while i < len(command):
            param = command[i]
            
            # Check if this parameter has a validator
            if param in param_validators and i + 1 < len(command):
                value = command[i + 1]
                if param_validators[param](value):
                    sanitized.extend([param, shlex.quote(value)])
                else:
                    logger.warning(f"Rejected unsafe parameter: {param} {value}")
                i += 2
            else:
                # Quote file paths and values
                if i > 0 and (param.startswith('/') or param.startswith('./') or '.' in param):
                    sanitized.append(shlex.quote(param))
                else:
                    sanitized.append(param)
                i += 1
                
        return sanitized
        
class ProcessMonitor:
    """Monitor subprocess resource usage"""
    
    def __init__(self, pid: int, max_memory_mb: int = 2048, max_cpu_percent: float = 80.0):
        self.pid = pid
        self.max_memory_mb = max_memory_mb
        self.max_cpu_percent = max_cpu_percent
        self.monitoring = False
        self.monitor_thread = None
        
    def start_monitoring(self):
        """Start monitoring the process"""
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
    def stop_monitoring(self):
        """Stop monitoring"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1)
            
    def _monitor_loop(self):
        """Monitor process resources"""
        try:
            process = psutil.Process(self.pid)
            
            while self.monitoring:
                # Check memory usage
                memory_mb = process.memory_info().rss / (1024 * 1024)
                if memory_mb > self.max_memory_mb:
                    logger.warning(f"Process {self.pid} exceeds memory limit: {memory_mb}MB")
                    process.kill()
                    break
                    
                # Check CPU usage
                cpu_percent = process.cpu_percent(interval=1)
                if cpu_percent > self.max_cpu_percent:
                    logger.warning(f"Process {self.pid} exceeds CPU limit: {cpu_percent}%")
                    
                threading.Event().wait(1)  # Sleep for 1 second
                
        except psutil.NoSuchProcess:
            pass
        except Exception as e:
            logger.error(f"Process monitoring error: {e}")
            
class SecurityError(Exception):
    """Security-related error"""
    pass