"""
Conditional imports manager for platform-specific modules.
Handles dynamic loading of platform-specific implementations.
"""

import importlib
import sys
from typing import Any, Dict, Optional
from .detector import PlatformDetector, Platform


class ImportManager:
    """Manages conditional imports based on platform."""
    
    # Platform-specific module mappings
    PLATFORM_MODULES = {
        "gpu": {
            Platform.MACOS: "src.core.gpu.metal",
            Platform.WINDOWS: "src.core.gpu.cuda",
            Platform.LINUX: "src.core.gpu.cuda"
        },
        "credentials": {
            Platform.MACOS: "src.core.credentials.keychain",
            Platform.WINDOWS: "src.core.credentials.credential_manager",
            Platform.LINUX: "src.core.credentials.file_storage"
        },
        "process": {
            Platform.MACOS: "src.core.process.macos",
            Platform.WINDOWS: "src.core.process.windows",
            Platform.LINUX: "src.core.process.linux"
        }
    }
    
    # Optional dependencies that may not be available
    OPTIONAL_MODULES = {
        "pytorch": "torch",
        "tensorflow": "tensorflow",
        "metal_performance_shaders": "metalcompute",
        "cuda": "pycuda",
        "directx": "pydirectx",
        "keyring": "keyring",
        "cryptography": "cryptography"
    }
    
    def __init__(self):
        """Initialize import manager."""
        self.detector = PlatformDetector()
        self._loaded_modules: Dict[str, Any] = {}
        self._available_modules: Dict[str, bool] = {}
        self._check_optional_modules()
    
    def _check_optional_modules(self) -> None:
        """Check which optional modules are available."""
        for name, module_name in self.OPTIONAL_MODULES.items():
            try:
                importlib.import_module(module_name)
                self._available_modules[name] = True
            except (ImportError, AttributeError) as e:
                # Handle both ImportError and AttributeError (like ml_dtypes compatibility issues)
                self._available_modules[name] = False
                if "float8_e3m4" in str(e):
                    # Specific handling for ml_dtypes compatibility issue
                    print(f"Warning: TensorFlow/JAX ml_dtypes compatibility issue detected: {e}")
                    # Try to continue without the problematic module
    
    def import_platform_module(self, module_type: str, fallback: Optional[Any] = None) -> Any:
        """Import a platform-specific module."""
        # Check if already loaded
        cache_key = f"{module_type}_{self.detector.current_platform.value}"
        if cache_key in self._loaded_modules:
            return self._loaded_modules[cache_key]
        
        # Get module mapping
        if module_type not in self.PLATFORM_MODULES:
            raise ValueError(f"Unknown module type: {module_type}")
        
        platform_mapping = self.PLATFORM_MODULES[module_type]
        current_platform = self.detector.current_platform
        
        # Try to import platform-specific module
        module_name = platform_mapping.get(current_platform)
        if module_name:
            try:
                module = importlib.import_module(module_name)
                self._loaded_modules[cache_key] = module
                return module
            except ImportError as e:
                if fallback is None:
                    raise ImportError(f"Failed to import {module_name}: {e}")
        
        # Use fallback if provided
        if fallback is not None:
            self._loaded_modules[cache_key] = fallback
            return fallback
        
        raise ImportError(f"No module available for {module_type} on {current_platform.value}")
    
    def import_optional(self, module_name: str, feature_name: Optional[str] = None) -> Any:
        """Import an optional module with graceful fallback."""
        if module_name in self.OPTIONAL_MODULES:
            actual_name = self.OPTIONAL_MODULES[module_name]
            if self._available_modules.get(module_name, False):
                return importlib.import_module(actual_name)
            else:
                feature = feature_name or module_name
                raise ImportError(
                    f"{feature} support requires '{actual_name}' package. "
                    f"Install with: pip install {actual_name}"
                )
        else:
            # Try direct import
            try:
                return importlib.import_module(module_name)
            except ImportError as e:
                raise ImportError(f"Optional module '{module_name}' not available: {e}")
    
    def is_available(self, module_name: str) -> bool:
        """Check if an optional module is available."""
        if module_name in self._available_modules:
            return self._available_modules[module_name]
        
        # Check if it's importable
        try:
            importlib.import_module(module_name)
            self._available_modules[module_name] = True
            return True
        except ImportError:
            self._available_modules[module_name] = False
            return False
    
    def get_implementation(self, interface_class: type, module_type: str) -> type:
        """Get platform-specific implementation of an interface."""
        module = self.import_platform_module(module_type)
        
        # Find the implementation class in the module
        for name in dir(module):
            obj = getattr(module, name)
            if isinstance(obj, type) and issubclass(obj, interface_class) and obj != interface_class:
                return obj
        
        raise ImportError(f"No implementation of {interface_class.__name__} found in {module.__name__}")
    
    def lazy_import(self, module_name: str) -> 'LazyModule':
        """Create a lazy import that loads the module on first access."""
        return LazyModule(module_name, self)


class LazyModule:
    """Lazy module loader that imports on first attribute access."""
    
    def __init__(self, module_name: str, import_manager: ImportManager):
        self._module_name = module_name
        self._import_manager = import_manager
        self._module = None
    
    def __getattr__(self, name: str) -> Any:
        if self._module is None:
            self._module = self._import_manager.import_optional(self._module_name)
        return getattr(self._module, name)


# Global import manager instance
import_manager = ImportManager()