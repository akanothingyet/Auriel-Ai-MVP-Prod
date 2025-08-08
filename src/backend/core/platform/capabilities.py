"""
Platform capability matrix for Auriel AI.
Defines what features are available on each platform.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Set
from .detector import PlatformDetector, Platform
from .imports import import_manager


@dataclass
class Capability:
    """Represents a platform capability."""
    name: str
    description: str
    required_modules: List[str] = None
    check_function: Optional[callable] = None
    fallback_available: bool = True
    
    def __post_init__(self):
        if self.required_modules is None:
            self.required_modules = []


class PlatformCapabilities:
    """Manages and checks platform capabilities."""
    
    # Define all capabilities
    CAPABILITIES = {
        "gpu_metal": Capability(
            name="GPU Metal Acceleration",
            description="Apple Metal GPU acceleration for video processing",
            required_modules=["metalcompute"],
            fallback_available=True
        ),
        "gpu_cuda": Capability(
            name="GPU CUDA Acceleration",
            description="NVIDIA CUDA GPU acceleration for video processing",
            required_modules=["pycuda", "torch"],
            fallback_available=True
        ),
        "gpu_directx": Capability(
            name="GPU DirectX Acceleration",
            description="DirectX GPU acceleration for Windows",
            required_modules=["pydirectx"],
            fallback_available=True
        ),
        "keychain": Capability(
            name="macOS Keychain",
            description="Secure credential storage using macOS Keychain",
            required_modules=["keyring"],
            fallback_available=True
        ),
        "credential_manager": Capability(
            name="Windows Credential Manager",
            description="Secure credential storage using Windows Credential Manager",
            required_modules=["keyring"],
            fallback_available=True
        ),
        "file_locking": Capability(
            name="File Locking",
            description="OS-level file locking for concurrent access control",
            required_modules=[],
            fallback_available=True
        ),
        "process_priority": Capability(
            name="Process Priority Control",
            description="Ability to set process priority/nice levels",
            required_modules=[],
            fallback_available=True
        ),
        "long_paths": Capability(
            name="Long Path Support",
            description="Support for paths longer than 260 characters",
            required_modules=[],
            fallback_available=False
        ),
        "symlinks": Capability(
            name="Symbolic Links",
            description="Support for creating and following symbolic links",
            required_modules=[],
            fallback_available=False
        ),
        "signals": Capability(
            name="POSIX Signals",
            description="Support for POSIX signal handling",
            required_modules=[],
            fallback_available=True
        ),
        "fork": Capability(
            name="Process Forking",
            description="Support for fork() system call",
            required_modules=[],
            fallback_available=False
        ),
        "mmap": Capability(
            name="Memory Mapping",
            description="Support for memory-mapped files",
            required_modules=[],
            fallback_available=True
        ),
        "extended_attributes": Capability(
            name="Extended File Attributes",
            description="Support for extended file attributes/metadata",
            required_modules=[],
            fallback_available=False
        )
    }
    
    # Platform capability matrix
    PLATFORM_MATRIX = {
        Platform.MACOS: {
            "gpu_metal": True,
            "gpu_cuda": False,
            "gpu_directx": False,
            "keychain": True,
            "credential_manager": False,
            "file_locking": True,
            "process_priority": True,
            "long_paths": True,
            "symlinks": True,
            "signals": True,
            "fork": True,
            "mmap": True,
            "extended_attributes": True
        },
        Platform.WINDOWS: {
            "gpu_metal": False,
            "gpu_cuda": True,
            "gpu_directx": True,
            "keychain": False,
            "credential_manager": True,
            "file_locking": True,
            "process_priority": True,
            "long_paths": True,  # Requires Windows 10 1607+ and registry/manifest changes
            "symlinks": True,    # Requires admin rights or developer mode
            "signals": False,
            "fork": False,
            "mmap": True,
            "extended_attributes": False
        },
        Platform.LINUX: {
            "gpu_metal": False,
            "gpu_cuda": True,
            "gpu_directx": False,
            "keychain": False,
            "credential_manager": False,
            "file_locking": True,
            "process_priority": True,
            "long_paths": True,
            "symlinks": True,
            "signals": True,
            "fork": True,
            "mmap": True,
            "extended_attributes": True
        }
    }
    
    def __init__(self):
        """Initialize platform capabilities checker."""
        self.detector = PlatformDetector()
        self._capability_cache: Dict[str, bool] = {}
    
    def has_capability(self, capability_name: str, check_runtime: bool = True) -> bool:
        """Check if the current platform has a specific capability."""
        # Check cache first
        if capability_name in self._capability_cache:
            return self._capability_cache[capability_name]
        
        # Check if capability exists
        if capability_name not in self.CAPABILITIES:
            return False
        
        capability = self.CAPABILITIES[capability_name]
        platform = self.detector.current_platform
        
        # Check platform matrix
        if platform not in self.PLATFORM_MATRIX:
            result = False
        else:
            result = self.PLATFORM_MATRIX[platform].get(capability_name, False)
        
        # Runtime checks if requested and capability is theoretically available
        if result and check_runtime:
            # Check required modules
            if capability.required_modules:
                for module in capability.required_modules:
                    if not import_manager.is_available(module):
                        result = False
                        break
            
            # Run custom check function if provided
            if result and capability.check_function:
                try:
                    result = capability.check_function()
                except:
                    result = False
        
        # Cache the result
        self._capability_cache[capability_name] = result
        return result
    
    def get_available_capabilities(self, check_runtime: bool = True) -> Set[str]:
        """Get all available capabilities for the current platform."""
        available = set()
        for capability_name in self.CAPABILITIES:
            if self.has_capability(capability_name, check_runtime):
                available.add(capability_name)
        return available
    
    def get_missing_capabilities(self, check_runtime: bool = True) -> Set[str]:
        """Get capabilities that are not available on the current platform."""
        all_caps = set(self.CAPABILITIES.keys())
        available = self.get_available_capabilities(check_runtime)
        return all_caps - available
    
    def get_capability_info(self, capability_name: str) -> Optional[Capability]:
        """Get detailed information about a capability."""
        return self.CAPABILITIES.get(capability_name)
    
    def can_fallback(self, capability_name: str) -> bool:
        """Check if a capability has a fallback option."""
        capability = self.CAPABILITIES.get(capability_name)
        return capability.fallback_available if capability else False
    
    def get_gpu_backend(self) -> Optional[str]:
        """Get the available GPU backend for the current platform."""
        if self.has_capability("gpu_metal"):
            return "metal"
        elif self.has_capability("gpu_cuda"):
            return "cuda"
        elif self.has_capability("gpu_directx"):
            return "directx"
        return None
    
    def get_credential_backend(self) -> Optional[str]:
        """Get the available credential storage backend."""
        if self.has_capability("keychain"):
            return "keychain"
        elif self.has_capability("credential_manager"):
            return "credential_manager"
        return "file"  # Default fallback
    
    def generate_report(self) -> str:
        """Generate a human-readable capability report."""
        platform = self.detector.get_platform_string()
        available = self.get_available_capabilities(check_runtime=True)
        missing = self.get_missing_capabilities(check_runtime=True)
        
        report = [
            f"Platform Capability Report",
            f"=" * 50,
            f"Platform: {platform}",
            f"Python: {'.'.join(map(str, self.detector.get_python_version()))}",
            "",
            "Available Capabilities:",
        ]
        
        for cap in sorted(available):
            info = self.CAPABILITIES[cap]
            report.append(f"  ✓ {info.name}: {info.description}")
        
        if missing:
            report.extend(["", "Missing Capabilities:"])
            for cap in sorted(missing):
                info = self.CAPABILITIES[cap]
                fallback = " (fallback available)" if info.fallback_available else ""
                report.append(f"  ✗ {info.name}: {info.description}{fallback}")
        
        return "\n".join(report)