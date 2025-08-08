"""
Cross-platform process manager that selects the appropriate backend.
"""

import signal
import logging
from typing import Optional, Type, Union, Dict, Any, Callable
from concurrent.futures import ThreadPoolExecutor, Future
import threading
import time

from .interface import ProcessInterface, ProcessPriority
from ..platform.detector import PlatformDetector


logger = logging.getLogger(__name__)


class ProcessManager:
    """Manages process operations across platforms."""
    
    def __init__(self):
        """Initialize process manager."""
        self.detector = PlatformDetector()
        self._backend: Optional[ProcessInterface] = None
        self._signal_handlers: Dict[signal.Signals, Callable] = {}
        self._background_executor = ThreadPoolExecutor(max_workers=4)
        self._scheduler_thread: Optional[threading.Thread] = None
        self._scheduled_tasks: Dict[str, Dict[str, Any]] = {}
        self._running = False
    
    def get_backend(self) -> ProcessInterface:
        """Get the appropriate process backend for the current platform."""
        if self._backend is not None:
            return self._backend
        
        # Select backend based on platform
        backend_class = self._select_backend_class()
        
        # Create and initialize backend
        self._backend = backend_class()
        logger.info(f"Initialized {backend_class.__name__} process backend")
        
        return self._backend
    
    def _select_backend_class(self) -> Type[ProcessInterface]:
        """Select the appropriate backend class based on platform."""
        if self.detector.is_macos:
            from .macos import MacOSProcessManager
            return MacOSProcessManager
        elif self.detector.is_windows:
            from .windows import WindowsProcessManager
            return WindowsProcessManager
        else:
            from .linux import LinuxProcessManager
            return LinuxProcessManager
    
    def setup_signal_handlers(self) -> None:
        """Set up cross-platform signal handling."""
        # Common signals across platforms
        common_signals = [signal.SIGINT, signal.SIGTERM]
        
        # Platform-specific signals
        if not self.detector.is_windows:
            common_signals.extend([signal.SIGHUP, signal.SIGUSR1, signal.SIGUSR2])
        
        for sig in common_signals:
            try:
                signal.signal(sig, self._handle_signal)
            except:
                logger.warning(f"Could not set handler for signal {sig}")
    
    def _handle_signal(self, signum: int, frame: Any) -> None:
        """Handle incoming signals."""
        sig = signal.Signals(signum)
        
        # Call registered handler if exists
        if sig in self._signal_handlers:
            self._signal_handlers[sig](signum, frame)
        else:
            # Default handling
            if sig in [signal.SIGINT, signal.SIGTERM]:
                logger.info(f"Received {sig.name}, initiating shutdown...")
                self.shutdown()
    
    def register_signal_handler(self, sig: signal.Signals, handler: Callable) -> None:
        """Register a custom signal handler."""
        self._signal_handlers[sig] = handler
    
    def start_background_scheduler(self) -> None:
        """Start the background task scheduler."""
        if self._scheduler_thread is None or not self._scheduler_thread.is_alive():
            self._running = True
            self._scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
            self._scheduler_thread.start()
            logger.info("Background task scheduler started")
    
    def _scheduler_loop(self) -> None:
        """Main loop for background task scheduling."""
        while self._running:
            current_time = time.time()
            
            # Check scheduled tasks
            for task_id, task in list(self._scheduled_tasks.items()):
                if task['next_run'] <= current_time:
                    # Execute task
                    future = self._background_executor.submit(task['func'], *task['args'], **task['kwargs'])
                    
                    # Schedule next run if periodic
                    if task['interval']:
                        task['next_run'] = current_time + task['interval']
                    else:
                        # One-time task, remove it
                        del self._scheduled_tasks[task_id]
            
            # Sleep for a short interval
            time.sleep(1)
    
    def schedule_task(self, task_id: str, func: Callable, interval: Optional[float] = None,
                     delay: float = 0, args: tuple = (), kwargs: dict = None) -> None:
        """Schedule a task to run in the background."""
        if kwargs is None:
            kwargs = {}
        
        self._scheduled_tasks[task_id] = {
            'func': func,
            'args': args,
            'kwargs': kwargs,
            'interval': interval,
            'next_run': time.time() + delay
        }
        
        # Ensure scheduler is running
        self.start_background_scheduler()
    
    def cancel_task(self, task_id: str) -> bool:
        """Cancel a scheduled task."""
        if task_id in self._scheduled_tasks:
            del self._scheduled_tasks[task_id]
            return True
        return False
    
    def run_in_background(self, func: Callable, *args, **kwargs) -> Future:
        """Run a function in the background thread pool."""
        return self._background_executor.submit(func, *args, **kwargs)
    
    def monitor_processes(self, interval: float = 5.0) -> None:
        """Monitor all managed processes."""
        def monitor():
            backend = self.get_backend()
            
            # Clean up zombies
            zombie_count = backend.cleanup_zombies()
            if zombie_count > 0:
                logger.info(f"Cleaned up {zombie_count} zombie processes")
            
            # Log process stats
            for pid, process in list(backend._processes.items()):
                info = backend.get_process_info(process)
                if info:
                    logger.debug(f"Process {pid}: CPU={info.cpu_percent}%, "
                               f"Memory={info.memory_mb:.1f}MB")
        
        # Schedule periodic monitoring
        self.schedule_task('process_monitor', monitor, interval=interval)
    
    def set_default_priority(self, priority: ProcessPriority) -> None:
        """Set default priority for new processes."""
        # This would be stored and used by the backend
        pass
    
    def shutdown(self) -> None:
        """Shutdown the process manager."""
        self._running = False
        
        # Terminate all managed processes
        if self._backend:
            for pid in list(self._backend._processes.keys()):
                self._backend.terminate_process(pid)
        
        # Shutdown executor
        self._background_executor.shutdown(wait=True)
        
        logger.info("Process manager shutdown complete")
    
    def __enter__(self):
        """Context manager entry."""
        self.get_backend()
        self.setup_signal_handlers()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.shutdown()