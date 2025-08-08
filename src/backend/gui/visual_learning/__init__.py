"""
Visual Learning GUI
==================

Cross-platform GUI interface for the Visual Learning System.
Provides desktop and mobile-compatible interfaces for visual analysis,
optimization, and real-time feedback.
"""

from .visual_learning_gui import VisualLearningGUI
from .mobile_interface import MobileVisualInterface
from .desktop_interface import DesktopVisualInterface

__all__ = [
    'VisualLearningGUI',
    'MobileVisualInterface', 
    'DesktopVisualInterface'
]