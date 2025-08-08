"""
Cross-platform process management for Auriel AI.
Provides unified interface for launching and managing processes.
"""

from .interface import ProcessInterface, ProcessInfo, ProcessPriority
from .manager import ProcessManager

__all__ = ['ProcessInterface', 'ProcessInfo', 'ProcessPriority', 'ProcessManager']