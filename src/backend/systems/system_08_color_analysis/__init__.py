"""
System 08: Color Analysis Engine
===============================

Production-ready color analysis system for Auriel AI that extracts dominant colors,
analyzes color psychology/mood, detects color transitions, and provides engagement 
scoring based on color theory.

Author: Auriel AI Systems Team
Version: 1.0.0
System ID: 08
"""

from .main_engine import ColorAnalysisEngine

__all__ = ['ColorAnalysisEngine']

# System metadata
SYSTEM_ID = "08"
SYSTEM_NAME = "Color Analysis Engine"
VERSION = "1.0.0"
SYSTEM_TYPE = "video_analysis"

# Auto-registration with Auriel AI system registry
def register_system():
    """Register this system with the Auriel AI system registry"""
    from ..registry import SystemRegistry
    
    SystemRegistry.register_system(
        system_id=SYSTEM_ID,
        system_name=SYSTEM_NAME,
        version=VERSION,
        system_type=SYSTEM_TYPE,
        engine_class=ColorAnalysisEngine,
        capabilities=[
            'color_extraction',
            'color_psychology', 
            'mood_analysis',
            'color_transitions',
            'engagement_scoring',
            'color_timeline'
        ]
    )

# Auto-register when imported
try:
    register_system()
except:
    pass  # Registry may not be available during development