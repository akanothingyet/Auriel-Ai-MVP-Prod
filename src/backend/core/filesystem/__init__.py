"""
Cross-platform filesystem abstraction for Auriel AI.
Provides unified file operations across different operating systems.
"""

from .paths import PathManager, SafePath
from .operations import FileOperations
from .permissions import PermissionManager

__all__ = ['PathManager', 'SafePath', 'FileOperations', 'PermissionManager']