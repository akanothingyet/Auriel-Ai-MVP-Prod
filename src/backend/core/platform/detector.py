"""
Platform detection utility for Auriel AI.
Detects the current operating system and provides platform-specific information.
"""

import platform
import sys
from enum import Enum
from typing import Dict, Optional, Tuple


class Platform(Enum):
    """Supported platforms enumeration."""
    MACOS = "macos"
    WINDOWS = "windows"
    LINUX = "linux"
    UNKNOWN = "unknown"


class PlatformDetector:
    """Detects and provides information about the current platform."""
    
    _instance = None
    _platform_info = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._platform_info is None:
            self._detect_platform()
    
    def _detect_platform(self) -> None:
        """Detect the current platform and gather system information."""
        system = platform.system().lower()
        
        if system == "darwin":
            current_platform = Platform.MACOS
        elif system == "windows":
            current_platform = Platform.WINDOWS
        elif system == "linux":
            current_platform = Platform.LINUX
        else:
            current_platform = Platform.UNKNOWN
        
        self._platform_info = {
            "platform": current_platform,
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": sys.version,
            "python_version_tuple": sys.version_info[:3],
            "architecture": platform.architecture(),
            "node": platform.node()
        }
    
    @property
    def current_platform(self) -> Platform:
        """Get the current platform enum."""
        return self._platform_info["platform"]
    
    @property
    def is_macos(self) -> bool:
        """Check if the current platform is macOS."""
        return self.current_platform == Platform.MACOS
    
    @property
    def is_windows(self) -> bool:
        """Check if the current platform is Windows."""
        return self.current_platform == Platform.WINDOWS
    
    @property
    def is_linux(self) -> bool:
        """Check if the current platform is Linux."""
        return self.current_platform == Platform.LINUX
    
    @property
    def is_64bit(self) -> bool:
        """Check if the system is 64-bit."""
        return sys.maxsize > 2**32
    
    @property
    def is_arm(self) -> bool:
        """Check if the system is ARM-based (e.g., Apple Silicon)."""
        machine = self._platform_info["machine"].lower()
        return "arm" in machine or "aarch" in machine
    
    @property
    def is_apple_silicon(self) -> bool:
        """Check if the system is Apple Silicon (M1/M2/M3)."""
        return self.is_macos and self.is_arm
    
    def get_platform_info(self) -> Dict:
        """Get all platform information."""
        return self._platform_info.copy()
    
    def get_python_version(self) -> Tuple[int, int, int]:
        """Get Python version as a tuple."""
        return self._platform_info["python_version_tuple"]
    
    def meets_python_requirement(self, min_version: Tuple[int, int, int]) -> bool:
        """Check if the current Python version meets the minimum requirement."""
        current = self.get_python_version()
        return current >= min_version
    
    def get_platform_string(self) -> str:
        """Get a human-readable platform string."""
        platform_strings = {
            Platform.MACOS: f"macOS {self._platform_info['release']}",
            Platform.WINDOWS: f"Windows {self._platform_info['release']}",
            Platform.LINUX: f"Linux {self._platform_info['release']}",
            Platform.UNKNOWN: "Unknown Platform"
        }
        
        base_string = platform_strings.get(self.current_platform, "Unknown")
        
        if self.is_apple_silicon:
            base_string += " (Apple Silicon)"
        elif self.is_arm:
            base_string += " (ARM)"
        
        return base_string