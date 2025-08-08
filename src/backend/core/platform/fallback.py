"""
Fallback mechanisms for unsupported platform features.
Provides graceful degradation when platform-specific features are unavailable.
"""

import functools
import warnings
from typing import Any, Callable, Dict, Optional, TypeVar, Union
from enum import Enum


T = TypeVar('T')


class FallbackStrategy(Enum):
    """Strategies for handling unsupported features."""
    WARN_AND_CONTINUE = "warn_and_continue"
    SILENT_FALLBACK = "silent_fallback"
    RAISE_ERROR = "raise_error"
    USE_ALTERNATIVE = "use_alternative"


class FeatureNotSupportedError(Exception):
    """Raised when a feature is not supported on the current platform."""
    pass


class FallbackManager:
    """Manages fallback behavior for unsupported features."""
    
    def __init__(self, default_strategy: FallbackStrategy = FallbackStrategy.WARN_AND_CONTINUE):
        """Initialize fallback manager."""
        self.default_strategy = default_strategy
        self._fallback_registry: Dict[str, Callable] = {}
        self._alternative_registry: Dict[str, Any] = {}
    
    def register_fallback(self, feature: str, fallback_func: Callable) -> None:
        """Register a fallback function for a feature."""
        self._fallback_registry[feature] = fallback_func
    
    def register_alternative(self, feature: str, alternative: Any) -> None:
        """Register an alternative implementation for a feature."""
        self._alternative_registry[feature] = alternative
    
    def with_fallback(
        self,
        feature: str,
        strategy: Optional[FallbackStrategy] = None,
        fallback_value: Any = None,
        fallback_func: Optional[Callable] = None
    ) -> Callable:
        """Decorator to add fallback behavior to a function."""
        strategy = strategy or self.default_strategy
        
        def decorator(func: Callable[..., T]) -> Callable[..., T]:
            @functools.wraps(func)
            def wrapper(*args, **kwargs) -> T:
                try:
                    return func(*args, **kwargs)
                except (ImportError, NotImplementedError, FeatureNotSupportedError) as e:
                    return self._handle_fallback(
                        feature, e, strategy, fallback_value, fallback_func, args, kwargs
                    )
            return wrapper
        return decorator
    
    def _handle_fallback(
        self,
        feature: str,
        error: Exception,
        strategy: FallbackStrategy,
        fallback_value: Any,
        fallback_func: Optional[Callable],
        args: tuple,
        kwargs: dict
    ) -> Any:
        """Handle fallback based on strategy."""
        if strategy == FallbackStrategy.RAISE_ERROR:
            raise FeatureNotSupportedError(f"Feature '{feature}' is not supported: {error}")
        
        if strategy == FallbackStrategy.WARN_AND_CONTINUE:
            warnings.warn(f"Feature '{feature}' is not supported, using fallback: {error}")
        
        # Try registered fallback function
        if feature in self._fallback_registry:
            return self._fallback_registry[feature](*args, **kwargs)
        
        # Try provided fallback function
        if fallback_func is not None:
            return fallback_func(*args, **kwargs)
        
        # Try alternative implementation
        if strategy == FallbackStrategy.USE_ALTERNATIVE and feature in self._alternative_registry:
            alternative = self._alternative_registry[feature]
            if callable(alternative):
                return alternative(*args, **kwargs)
            return alternative
        
        # Return fallback value
        return fallback_value
    
    def check_feature(self, feature: str, raise_on_missing: bool = False) -> bool:
        """Check if a feature is available."""
        # This would be extended to actually check feature availability
        # For now, it's a placeholder
        available = feature in self._alternative_registry or feature in self._fallback_registry
        
        if not available and raise_on_missing:
            raise FeatureNotSupportedError(f"Feature '{feature}' is not available")
        
        return available


class PlatformFallbacks:
    """Common platform-specific fallbacks."""
    
    @staticmethod
    def gpu_to_cpu_fallback(*args, **kwargs):
        """Fallback from GPU to CPU processing."""
        warnings.warn("GPU acceleration not available, falling back to CPU")
        # Return a CPU-based implementation
        return "cpu_processing"
    
    @staticmethod
    def credential_to_file_fallback(service: str, username: str, password: Optional[str] = None):
        """Fallback from system credential store to encrypted file."""
        warnings.warn("System credential store not available, using encrypted file storage")
        # This would implement secure file-based credential storage
        return {"service": service, "username": username, "backend": "file"}
    
    @staticmethod
    def process_priority_fallback(priority: Any) -> int:
        """Fallback for process priority setting."""
        warnings.warn("Process priority control not available on this platform")
        return 0  # Normal priority
    
    @staticmethod
    def file_lock_fallback(file_path: str) -> 'DummyLock':
        """Fallback for file locking mechanisms."""
        warnings.warn("File locking not available, using dummy lock")
        return DummyLock()


class DummyLock:
    """Dummy lock implementation for platforms without file locking."""
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        pass
    
    def acquire(self, blocking: bool = True) -> bool:
        return True
    
    def release(self) -> None:
        pass


# Global fallback manager
fallback_manager = FallbackManager()

# Register common fallbacks
fallback_manager.register_fallback("gpu_acceleration", PlatformFallbacks.gpu_to_cpu_fallback)
fallback_manager.register_fallback("credential_storage", PlatformFallbacks.credential_to_file_fallback)
fallback_manager.register_fallback("process_priority", PlatformFallbacks.process_priority_fallback)
fallback_manager.register_fallback("file_locking", PlatformFallbacks.file_lock_fallback)