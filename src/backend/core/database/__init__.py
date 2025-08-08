"""
Database Module
===============

Core database functionality for the Auriel AI system.
"""

from .connection import DatabaseConnection
from .models import BaseModel, JobModel, ResultModel
from .operations import DatabaseOperations
from .migrations import DatabaseMigrations

# Alias for backward compatibility
DatabaseManager = DatabaseConnection

__all__ = [
    'DatabaseConnection',
    'DatabaseManager',
    'BaseModel',
    'JobModel', 
    'ResultModel',
    'DatabaseOperations',
    'DatabaseMigrations'
]