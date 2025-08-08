"""
Platform detection and configuration module for Auriel AI.
Provides cross-platform abstractions and utilities.
"""

from .detector import PlatformDetector, Platform
from .config import PlatformConfig
from .capabilities import PlatformCapabilities

__all__ = ['PlatformDetector', 'Platform', 'PlatformConfig', 'PlatformCapabilities']