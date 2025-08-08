"""
Database Connection Management
==============================

Handles database connections for the Auriel AI system.
"""

import sqlite3
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from contextlib import contextmanager
import threading

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Manages database connections with thread safety."""
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize database connection."""
        self.db_path = db_path or ":memory:"  # Use in-memory database by default
        self.local = threading.local()
        self.connection_pool = {}
        self.lock = threading.Lock()
        
        # Initialize database
        self._initialize_database()
        
    def _initialize_database(self):
        """Initialize the database with required tables."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Create jobs table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS jobs (
                        id TEXT PRIMARY KEY,
                        status TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        priority TEXT DEFAULT 'medium',
                        platform_target TEXT,
                        ai_systems TEXT,
                        progress INTEGER DEFAULT 0,
                        current_stage TEXT,
                        video_path TEXT,
                        metadata TEXT
                    )
                """)
                
                # Create results table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS results (
                        id TEXT PRIMARY KEY,
                        job_id TEXT NOT NULL,
                        system_type TEXT NOT NULL,
                        result_data TEXT,
                        confidence REAL DEFAULT 0.0,
                        processing_time REAL DEFAULT 0.0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (job_id) REFERENCES jobs (id)
                    )
                """)
                
                # Create system_metrics table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS system_metrics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        system_type TEXT NOT NULL,
                        metric_name TEXT NOT NULL,
                        metric_value REAL NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create indexes
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_results_job_id ON results(job_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_results_system_type ON results(system_type)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_metrics_system_type ON system_metrics(system_type)")
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def get_connection(self) -> sqlite3.Connection:
        """Get a database connection for the current thread."""
        thread_id = threading.get_ident()
        
        if not hasattr(self.local, 'connection') or self.local.connection is None:
            self.local.connection = sqlite3.connect(
                self.db_path,
                check_same_thread=False,
                timeout=30.0
            )
            self.local.connection.row_factory = sqlite3.Row
            
        return self.local.connection
    
    @contextmanager
    def get_cursor(self):
        """Get a cursor with automatic connection management."""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            yield cursor
        finally:
            cursor.close()
    
    @contextmanager
    def transaction(self):
        """Context manager for database transactions."""
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
    
    def execute(self, query: str, params: Optional[Tuple] = None) -> sqlite3.Cursor:
        """Execute a single query."""
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return cursor
    
    def execute_many(self, query: str, params_list: List[Tuple]) -> None:
        """Execute a query with multiple parameter sets."""
        with self.get_cursor() as cursor:
            cursor.executemany(query, params_list)
    
    def fetch_one(self, query: str, params: Optional[Tuple] = None) -> Optional[sqlite3.Row]:
        """Execute query and fetch one result."""
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return cursor.fetchone()
    
    def fetch_all(self, query: str, params: Optional[Tuple] = None) -> List[sqlite3.Row]:
        """Execute query and fetch all results."""
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return cursor.fetchall()
    
    def close(self):
        """Close database connections."""
        if hasattr(self.local, 'connection') and self.local.connection:
            self.local.connection.close()
            self.local.connection = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Global database instance
_db_instance = None
_db_lock = threading.Lock()


def get_database() -> DatabaseConnection:
    """Get the global database instance."""
    global _db_instance
    
    if _db_instance is None:
        with _db_lock:
            if _db_instance is None:
                _db_instance = DatabaseConnection()
    
    return _db_instance


def initialize_database(db_path: Optional[str] = None):
    """Initialize the global database instance."""
    global _db_instance
    
    with _db_lock:
        if _db_instance is not None:
            _db_instance.close()
        _db_instance = DatabaseConnection(db_path)
    
    return _db_instance