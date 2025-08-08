"""
Intelligence system for Auriel AI.
Provides learning capabilities, pattern recognition, and continuous improvement.
"""

from .database import (
    DatabaseManager,
    get_db_session,
    init_database,
    close_database,
    DatabaseMonitor,
    BackupManager,
    MigrationRunner
)

__all__ = [
    'DatabaseManager',
    'get_db_session',
    'init_database',
    'close_database',
    'DatabaseMonitor',
    'BackupManager',
    'MigrationRunner'
]