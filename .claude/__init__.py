"""
Claude AI Agent System - World-Class Team
This is the main package for the Claude AI agent ecosystem
"""

# Version and metadata
__version__ = "1.0.0"
__author__ = "Auriel AI"
__description__ = "World-class AI agent team for Auriel AI development"

# Make the agents module available
from . import agents

# Core functionality - executive assistant removed
__all__ = ['agents']

# Package info
def get_info():
    """Get information about the Claude agent system"""
    return {
        "version": __version__,
        "author": __author__,
        "description": __description__,
        "agents_count": 37,
        "capabilities": [
            "Multi-agent orchestration",
            "Task decomposition",
            "Parallel execution",
            "Intelligent routing",
            "Performance optimization"
        ]
    }