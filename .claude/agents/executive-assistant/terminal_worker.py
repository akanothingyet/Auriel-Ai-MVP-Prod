#!/usr/bin/env python3
"""
Terminal Worker - Enhanced execution engine for Executive Assistant
Executes commands in terminals with performance tracking and agent context
"""

import os
import sys
import time
import json
import subprocess
import logging
import shlex
import re
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from dataclasses import dataclass, asdict

# Check for psutil and provide graceful fallback
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    # Silent fallback - don't print warnings in production

class CommandValidator:
    """Validates and sanitizes commands for secure execution"""
    
    # Allowed commands for the system
    ALLOWED_COMMANDS = {
        'python', 'python3', 'pip', 'pip3', 'node', 'npm', 'yarn', 'pnpm',
        'git', 'docker', 'docker-compose', 'kubectl', 'make', 'cmake',
        'gcc', 'g++', 'clang', 'cargo', 'rustc', 'go', 'java', 'javac',
        'mvn', 'gradle', 'dotnet', 'ruby', 'gem', 'bundle', 'rails',
        'php', 'composer', 'perl', 'lua', 'julia', 'r', 'rscript',
        'bash', 'sh', 'zsh', 'fish', 'ls', 'cd', 'pwd', 'echo', 'cat',
        'grep', 'sed', 'awk', 'find', 'which', 'whereis', 'ps', 'kill',
        'cp', 'mv', 'rm', 'mkdir', 'rmdir', 'touch', 'chmod', 'chown',
        'tar', 'zip', 'unzip', 'gzip', 'gunzip', 'curl', 'wget', 'ssh',
        'scp', 'rsync', 'df', 'du', 'free', 'top', 'htop', 'nvidia-smi',
        'pytest', 'jest', 'mocha', 'rspec', 'phpunit', 'unittest',
        'auriel', 'supabase', 'directus', 'redis-cli', 'psql', 'mysql',
        'mongosh', 'sqlite3', 'flask', 'django', 'fastapi', 'uvicorn',
        'gunicorn', 'nginx', 'apache2', 'systemctl', 'service', 'pm2'
    }
    
    # Dangerous patterns that should never appear in commands
    DANGEROUS_PATTERNS = [
        r';\s*rm\s+-rf',  # rm -rf after semicolon
        r'&&\s*rm\s+-rf',  # rm -rf after &&
        r'\|\s*rm\s+-rf',  # rm -rf after pipe
        r'>\s*/dev/s?d[a-z]',  # writing to disk devices
        r'dd\s+.*of=/dev/',  # dd to devices
        r'mkfs\.',  # filesystem formatting
        r':(){ :|:& };:',  # fork bomb
        r'>\s*~/.bashrc',  # overwriting shell configs
        r'>\s*~/.zshrc',
        r'>\s*/etc/',  # writing to system configs
        r'curl.*\|\s*bash',  # curl pipe to bash
        r'wget.*\|\s*bash',  # wget pipe to bash
        r'nc\s+-l',  # netcat listeners
        r'/etc/passwd',  # accessing password files
        r'/etc/shadow',
        r'base64\s+-d.*\|\s*bash',  # base64 decode to bash
        r'eval\s*\(',  # eval usage
        r'exec\s*\(',  # exec usage
        r'`.*`',  # backtick command substitution
        r'\$\(.*\)',  # command substitution
        r'sudo\s+',  # sudo commands
        r'su\s+-',  # switch user
    ]
    
    @classmethod
    def validate_command(cls, command: str) -> Tuple[bool, str, Optional[List[str]]]:
        """
        Validate command for security issues
        
        Returns:
            Tuple of (is_valid, error_message, parsed_args)
        """
        if not command or not command.strip():
            return False, "Empty command", None
        
        # Check length limits
        if len(command) > 10000:
            return False, "Command too long (max 10000 characters)", None
        
        # Check for dangerous patterns
        for pattern in cls.DANGEROUS_PATTERNS:
            if re.search(pattern, command, re.IGNORECASE):
                return False, f"Dangerous pattern detected: {pattern}", None
        
        # Try to parse the command
        try:
            # Use shlex to safely parse the command
            args = shlex.split(command)
            if not args:
                return False, "No command to execute", None
            
            # Extract the base command
            base_command = os.path.basename(args[0])
            
            # Check if command is in allowed list
            if base_command not in cls.ALLOWED_COMMANDS:
                # Check if it's a path to an allowed command
                if '/' in args[0]:
                    # Allow absolute paths to project scripts (handle spaces in path)
                    project_prefixes = [
                        '/Users/hudsonmolthan/Documents/GitHub/Auriel AI',
                        '/Users/hudsonmolthan/Documents/GitHub/Auriel%20AI'
                    ]
                    if any(args[0].startswith(prefix) for prefix in project_prefixes):
                        return True, "", args
                    else:
                        return False, f"Command '{base_command}' not in allowed list", None
                else:
                    return False, f"Command '{base_command}' not in allowed list", None
            
            # Additional validation for specific commands
            if base_command == 'rm':
                # Prevent recursive force deletion of important directories
                if '-rf' in args or '-fr' in args:
                    for arg in args:
                        if arg in ['/', '/*', '~', '~/*', '.', '..', '../*', './*']:
                            return False, "Dangerous rm -rf pattern detected", None
            
            return True, "", args
            
        except ValueError as e:
            # shlex.split raises ValueError for unclosed quotes
            return False, f"Invalid command syntax: {str(e)}", None
        except Exception as e:
            return False, f"Command parsing error: {str(e)}", None
    
    @classmethod
    def sanitize_path(cls, path: str) -> str:
        """Sanitize file paths to prevent directory traversal"""
        # Normalize the path first
        sanitized = os.path.normpath(path)
        
        # Check for directory traversal attempts
        if sanitized.startswith('..') or '/../' in sanitized:
            raise ValueError("Directory traversal attempt detected")
        
        # Check if absolute path contains traversal after normalization
        if os.path.isabs(sanitized):
            # For absolute paths, ensure they don't traverse outside allowed directories
            path_parts = sanitized.split(os.sep)
            if '..' in path_parts:
                raise ValueError("Directory traversal attempt detected")
        
        return sanitized

@dataclass
class ExecutionMetrics:
    """Metrics for task execution"""
    command: str
    agent: Optional[str]
    start_time: float
    end_time: Optional[float] = None
    cpu_percent: Optional[float] = None
    memory_mb: Optional[float] = None
    exit_code: Optional[int] = None
    output_size: int = 0
    error_size: int = 0
    
    def duration(self) -> float:
        """Calculate execution duration"""
        if self.end_time:
            return self.end_time - self.start_time
        return 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['duration'] = self.duration()
        return data

class TerminalWorker:
    """Enhanced worker with agent awareness and performance tracking"""
    
    def __init__(self, terminal_id: str, workspace: str):
        self.terminal_id = terminal_id
        self.workspace = Path(workspace)
        self.base_path = Path("/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp")
        
        # Use persistent storage instead of /tmp
        self.worker_dir = self.base_path / ".claude" / "agents" / "executive-assistant" / "workers"
        self.worker_dir.mkdir(exist_ok=True, parents=True)
        
        # File paths for executive assistant
        self.input_file = self.worker_dir / f"input-{terminal_id}.cmd"
        self.signal_file = self.worker_dir / f"signal-{terminal_id}.sig"
        self.status_log = self.worker_dir / f"status-{terminal_id.lower()}.log"
        self.metrics_file = self.worker_dir / f"metrics-{terminal_id}.json"
        
        # Performance tracking
        self.execution_history: List[ExecutionMetrics] = []
        self.current_agent: Optional[str] = None
        
        # Setup logging
        log_format = '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.FileHandler(self.status_log),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(f"Terminal-{terminal_id}")
        
        # Process monitoring if psutil available
        if PSUTIL_AVAILABLE:
            self.process = psutil.Process()
        else:
            self.process = None
    
    def start(self):
        """Start the enhanced terminal worker"""
        self.logger.info(f"Executive Assistant Terminal {self.terminal_id} started")
        self.logger.info(f"Workspace: {self.workspace}")
        self._write_status("READY", {"terminal": self.terminal_id, "workspace": str(self.workspace)})
        
        while True:
            try:
                # Check for signal to execute command
                if self.signal_file.exists():
                    self._process_command()
                    self.signal_file.unlink()  # Remove signal
                
                # Periodic metrics save
                if len(self.execution_history) > 0 and len(self.execution_history) % 10 == 0:
                    self._save_metrics()
                
                time.sleep(0.1)  # Reduced poll interval for better responsiveness
                
            except KeyboardInterrupt:
                self.logger.info("Worker shutdown requested")
                self._save_metrics()
                break
            except Exception as e:
                self.logger.error(f"Worker error: {e}", exc_info=True)
                self._write_status("ERROR", {"error": str(e), "type": type(e).__name__})
    
    def _process_command(self):
        """Process command with enhanced context"""
        try:
            if not self.input_file.exists():
                self.logger.warning("Signal received but no command file found")
                return
            
            # Read command with context
            with open(self.input_file, 'r') as f:
                command_data = f.read()
            
            self.input_file.unlink()  # Remove command file
            
            # Parse command (can be JSON for enhanced context)
            try:
                cmd_context = json.loads(command_data)
                command = cmd_context.get("command", "")
                self.current_agent = cmd_context.get("agent")
                task_id = cmd_context.get("task_id")
            except json.JSONDecodeError:
                # Fallback to plain command
                command = command_data.strip()
                self.current_agent = None
                task_id = None
            
            if not command:
                return
            
            self.logger.info(f"Executing: {command}")
            if self.current_agent:
                self.logger.info(f"Agent: {self.current_agent}")
            
            self._write_status("RUNNING", {
                "command": command,
                "agent": self.current_agent,
                "task_id": task_id
            })
            
            # Execute with metrics
            metrics = self._execute_with_metrics(command)
            
            # Report results
            if metrics.exit_code == 0:
                self._write_status("COMPLETE", {
                    "command": command,
                    "duration": metrics.duration(),
                    "agent": self.current_agent
                })
                self.logger.info(f"Command completed in {metrics.duration():.2f}s")
            else:
                self._write_status("ERROR", {
                    "command": command,
                    "exit_code": metrics.exit_code,
                    "duration": metrics.duration()
                })
                self.logger.error(f"Command failed with code {metrics.exit_code}")
                
        except Exception as e:
            self.logger.error(f"Error processing command: {e}", exc_info=True)
            self._write_status("ERROR", {"error": str(e), "type": type(e).__name__})
    
    def _execute_with_metrics(self, command: str) -> ExecutionMetrics:
        """Execute command with performance metrics collection"""
        metrics = ExecutionMetrics(
            command=command,
            agent=self.current_agent,
            start_time=time.time()
        )
        
        # Validate command first
        is_valid, error_msg, parsed_args = CommandValidator.validate_command(command)
        if not is_valid:
            self.logger.error(f"Command validation failed: {error_msg}")
            metrics.end_time = time.time()
            metrics.exit_code = -3
            self._write_status("SECURITY_ERROR", {
                "command": command,
                "error": error_msg,
                "agent": self.current_agent
            })
            self.execution_history.append(metrics)
            return metrics
        
        # Get initial resource usage if psutil available
        if PSUTIL_AVAILABLE and self.process:
            initial_cpu = self.process.cpu_percent(interval=0.1)
            initial_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        else:
            initial_cpu = 0
            initial_memory = 0
        
        try:
            # Execute command with appropriate timeout
            timeout = getattr(self, 'agent_timeout', 600)  # Use agent-specific timeout if available
            
            # Use parsed args for secure execution (no shell=True)
            result = subprocess.run(
                parsed_args,
                shell=False,  # CRITICAL: shell=False for security
                cwd=self.workspace,
                capture_output=True,
                text=True,
                timeout=timeout,
                env={**os.environ, 'PYTHONIOENCODING': 'utf-8'}  # Ensure proper encoding
            )
            
            # Collect metrics
            metrics.end_time = time.time()
            metrics.exit_code = result.returncode
            metrics.output_size = len(result.stdout)
            metrics.error_size = len(result.stderr)
            
            # Resource usage if psutil available
            if PSUTIL_AVAILABLE and self.process:
                final_cpu = self.process.cpu_percent(interval=0.1)
                final_memory = self.process.memory_info().rss / 1024 / 1024
                
                metrics.cpu_percent = max(final_cpu - initial_cpu, 0)
                metrics.memory_mb = max(final_memory - initial_memory, 0)
            
            # Log output if there are errors
            if result.returncode != 0 and result.stderr:
                self.logger.error(f"Command stderr: {result.stderr[:500]}...")
            
        except subprocess.TimeoutExpired:
            metrics.end_time = time.time()
            metrics.exit_code = -1
            self.logger.error(f"Command timed out after {metrics.duration():.2f}s")
        except FileNotFoundError:
            metrics.end_time = time.time()
            metrics.exit_code = -4
            self.logger.error(f"Command not found: {parsed_args[0]}")
        except Exception as e:
            metrics.end_time = time.time()
            metrics.exit_code = -2
            self.logger.error(f"Command execution error: {e}")
        
        # Store in history
        self.execution_history.append(metrics)
        
        return metrics
    
    def _write_status(self, status: str, context: Optional[Dict[str, Any]] = None):
        """Write enhanced status with context"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "status": status,
            "terminal": self.terminal_id
        }
        
        if context:
            entry.update(context)
        
        # Write as JSON for better parsing
        with open(self.status_log, 'a') as f:
            f.write(json.dumps(entry) + '\n')
    
    def _save_metrics(self):
        """Save execution metrics for analysis"""
        try:
            metrics_data = {
                "terminal_id": self.terminal_id,
                "workspace": str(self.workspace),
                "executions": [m.to_dict() for m in self.execution_history],
                "summary": self._calculate_summary()
            }
            
            with open(self.metrics_file, 'w') as f:
                json.dump(metrics_data, f, indent=2)
            
            self.logger.info(f"Saved {len(self.execution_history)} execution metrics")
        except Exception as e:
            self.logger.error(f"Failed to save metrics: {e}")
    
    def _calculate_summary(self) -> Dict[str, Any]:
        """Calculate summary statistics"""
        if not self.execution_history:
            return {}
        
        total_duration = sum(m.duration() for m in self.execution_history)
        success_count = sum(1 for m in self.execution_history if m.exit_code == 0)
        
        # Group by agent
        agent_stats = {}
        for metric in self.execution_history:
            if metric.agent:
                if metric.agent not in agent_stats:
                    agent_stats[metric.agent] = {
                        "count": 0,
                        "success": 0,
                        "total_duration": 0.0
                    }
                
                agent_stats[metric.agent]["count"] += 1
                agent_stats[metric.agent]["total_duration"] += metric.duration()
                if metric.exit_code == 0:
                    agent_stats[metric.agent]["success"] += 1
        
        return {
            "total_executions": len(self.execution_history),
            "success_rate": success_count / len(self.execution_history) if self.execution_history else 0,
            "total_duration": total_duration,
            "average_duration": total_duration / len(self.execution_history) if self.execution_history else 0,
            "agent_statistics": agent_stats
        }

# Enhanced terminal worker with agent-specific optimizations
class AgentAwareWorker(TerminalWorker):
    """Terminal worker with agent-specific optimizations"""
    
    def __init__(self, terminal_id: str, workspace: str):
        super().__init__(terminal_id, workspace)
        
        # Agent-specific configurations
        self.agent_configs = {
            "ai-ml-engineer": {
                "gpu_required": True,
                "memory_limit_mb": 8192,
                "timeout": 1200  # 20 minutes for AI tasks
            },
            "video-processor": {
                "gpu_required": True,
                "memory_limit_mb": 4096,
                "timeout": 900
            },
            "test-qa-specialist": {
                "parallel_tests": True,
                "timeout": 600
            },
            "frontend-specialist": {
                "node_required": True,
                "timeout": 300
            },
            "database-architect": {
                "connection_pool": True,
                "timeout": 600
            },
            "devops-engineer": {
                "docker_required": True,
                "timeout": 900
            }
        }
    
    def _execute_with_metrics(self, command: str) -> ExecutionMetrics:
        """Execute with agent-specific optimizations"""
        # Get agent configuration
        agent_config = self.agent_configs.get(self.current_agent, {})
        
        # Check requirements
        if agent_config.get("gpu_required") and not self._check_gpu_available():
            self.logger.warning("GPU required but not available")
        
        # Get custom timeout for this agent
        self.agent_timeout = agent_config.get("timeout", 600)
        
        # Execute normally - the timeout will be used in the parent class method
        return super()._execute_with_metrics(command)
    
    def _check_gpu_available(self) -> bool:
        """Check if GPU is available"""
        try:
            # Simple check for NVIDIA GPU - using list of args (no shell=True)
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=gpu_name", "--format=csv,noheader"],
                capture_output=True,
                text=True,
                timeout=5,
                shell=False  # Explicit for clarity
            )
            return result.returncode == 0
        except:
            return False

def main():
    """Main entry point for terminal worker"""
    if len(sys.argv) != 3:
        print("Usage: terminal_worker.py <terminal_id> <workspace>")
        sys.exit(1)
    
    terminal_id = sys.argv[1]
    workspace = sys.argv[2]
    
    # Use agent-aware worker for better performance
    worker = AgentAwareWorker(terminal_id, workspace)
    worker.start()

if __name__ == "__main__":
    main()