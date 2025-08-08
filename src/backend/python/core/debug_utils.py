"""Debug utilities for Auriel AI development."""

import functools
import inspect
import logging
import time
import traceback
from pathlib import Path
from typing import Any, Callable

logger = logging.getLogger(__name__)


def timer(func: Callable) -> Callable:
    """Decorator to time function execution.

    Usage:
        @timer
        def slow_function():
            time.sleep(1)
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.perf_counter()
        result = func(*args, **kwargs)
        end_time = time.perf_counter()
        duration = end_time - start_time
        logger.debug(f"{func.__name__} took {duration:.4f} seconds")
        return result

    return wrapper


def trace_calls(func: Callable) -> Callable:
    """Decorator to trace function calls with arguments.

    Usage:
        @trace_calls
        def my_function(x, y):
            return x + y
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        args_repr = [repr(a) for a in args]
        kwargs_repr = [f"{k}={v!r}" for k, v in kwargs.items()]
        signature = ", ".join(args_repr + kwargs_repr)

        logger.debug(f"Calling {func.__name__}({signature})")
        try:
            result = func(*args, **kwargs)
            logger.debug(f"{func.__name__} returned {result!r}")
            return result
        except Exception as e:
            logger.error(f"{func.__name__} raised {e.__class__.__name__}: {e}")
            raise

    return wrapper


def breakpoint_on_exception(func: Callable) -> Callable:
    """Decorator to enter debugger on exception.

    Usage:
        @breakpoint_on_exception
        def buggy_function():
            raise ValueError("Something went wrong")
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception:
            import pdb

            traceback.print_exc()
            pdb.post_mortem()
            raise

    return wrapper


class DebugContext:
    """Context manager for debugging with automatic variable inspection."""

    def __init__(self, name: str = "", inspect_locals: bool = True):
        """Initialize debug context.

        Args:
            name: Context name for identification
            inspect_locals: Whether to inspect local variables
        """
        self.name = name
        self.inspect_locals = inspect_locals
        self.start_time = None

    def __enter__(self):
        """Enter debug context."""
        self.start_time = time.perf_counter()
        frame = inspect.currentframe().f_back

        logger.debug(f"Entering debug context: {self.name}")

        if self.inspect_locals:
            local_vars = frame.f_locals
            logger.debug(f"Local variables: {local_vars}")

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit debug context."""
        duration = time.perf_counter() - self.start_time

        if exc_type is not None:
            logger.error(f"Exception in {self.name}: {exc_type.__name__}: {exc_val}")
            logger.error(f"Traceback: {''.join(traceback.format_tb(exc_tb))}")
        else:
            logger.debug(f"Exiting debug context: {self.name} (took {duration:.4f}s)")

        return False  # Don't suppress exceptions


def debug_print(*args, **kwargs):
    """Enhanced print for debugging with file/line info."""
    frame = inspect.currentframe().f_back
    filename = Path(frame.f_code.co_filename).name
    line_num = frame.f_lineno
    func_name = frame.f_code.co_name

    prefix = f"[DEBUG {filename}:{line_num} in {func_name}]"
    print(prefix, *args, **kwargs)


def memory_usage():
    """Get current memory usage in MB."""
    try:
        import psutil

        process = psutil.Process()
        return process.memory_info().rss / 1024 / 1024
    except ImportError:
        return -1


def log_memory_usage(func: Callable) -> Callable:
    """Decorator to log memory usage before and after function.

    Usage:
        @log_memory_usage
        def memory_intensive_function():
            data = [0] * 10000000
            return data
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        before = memory_usage()
        result = func(*args, **kwargs)
        after = memory_usage()

        if before > 0 and after > 0:
            diff = after - before
            logger.debug(
                f"{func.__name__} memory usage: {diff:+.2f} MB " f"(before: {before:.2f} MB, after: {after:.2f} MB)"
            )

        return result

    return wrapper


def set_trace_on_condition(condition: Callable[[], bool]):
    """Set a conditional breakpoint.

    Usage:
        set_trace_on_condition(lambda: some_variable > 100)
    """
    if condition():
        import pdb

        pdb.set_trace()


class VariableWatcher:
    """Watch variable changes during execution."""

    def __init__(self):
        self.watched_vars = {}

    def watch(self, name: str, value: Any):
        """Add a variable to watch list."""
        if name in self.watched_vars:
            old_value = self.watched_vars[name]
            if old_value != value:
                logger.debug(f"Variable '{name}' changed: {old_value!r} -> {value!r}")
        else:
            logger.debug(f"Watching variable '{name}': {value!r}")

        self.watched_vars[name] = value

    def clear(self):
        """Clear all watched variables."""
        self.watched_vars.clear()


# Global variable watcher instance
watcher = VariableWatcher()


def assert_with_debug(condition: bool, message: str = ""):
    """Assert with automatic debugger entry on failure."""
    if not condition:
        import pdb

        logger.error(f"Assertion failed: {message}")
        pdb.set_trace()
        raise AssertionError(message)


# Example usage for remote debugging
def enable_remote_debugging(port: int = 5678):
    """Enable remote debugging with debugpy.

    Usage:
        enable_remote_debugging()
        # Then attach VS Code debugger to port 5678
    """
    try:
        import debugpy

        debugpy.listen(port)
        logger.info(f"Remote debugging enabled on port {port}")
        logger.info("Waiting for debugger to attach...")
        debugpy.wait_for_client()
        logger.info("Debugger attached!")
    except ImportError:
        logger.error("debugpy not installed. Run: pip install debugpy")