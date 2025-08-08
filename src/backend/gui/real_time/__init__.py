"""
Real-time GUI components for performance monitoring and control.
"""

from .websocket_server import RealTimeWebSocketServer
from .dashboard_api import RealTimeDashboardAPI

__all__ = ['RealTimeWebSocketServer', 'RealTimeDashboardAPI']