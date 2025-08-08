"""
Unified GPU acceleration interface for Auriel AI.
Provides cross-platform GPU acceleration with automatic fallback.
"""

from .interface import GPUInterface, GPUBackend, GPUDevice
from .manager import GPUManager

__all__ = ['GPUInterface', 'GPUBackend', 'GPUDevice', 'GPUManager']