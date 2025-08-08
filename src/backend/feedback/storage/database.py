"""
Database connection and session management for feedback system.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from contextlib import contextmanager
from typing import Generator
import logging

from .schema import Base

logger = logging.getLogger(__name__)


class FeedbackDatabase:
    """Manages database connections for the feedback system."""
    
    def __init__(self, database_url: str = None):
        """Initialize database connection.
        
        Args:
            database_url: SQLAlchemy database URL. If None, uses default SQLite.
        """
        if database_url is None:
            # Default to SQLite for development
            db_path = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'data', 'feedback.db')
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            database_url = f'sqlite:///{db_path}'
        
        self.database_url = database_url
        
        # Create engine with connection pooling
        self.engine = create_engine(
            database_url,
            poolclass=QueuePool,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,  # Verify connections before using
            echo=False  # Set to True for SQL debugging
        )
        
        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
        
        # Create tables if they don't exist
        self.create_tables()
    
    def create_tables(self):
        """Create all tables in the database."""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating database tables: {e}")
            raise
    
    def drop_tables(self):
        """Drop all tables (use with caution!)."""
        try:
            Base.metadata.drop_all(bind=self.engine)
            logger.warning("All database tables dropped")
        except Exception as e:
            logger.error(f"Error dropping database tables: {e}")
            raise
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Get a database session with automatic cleanup.
        
        Yields:
            Database session
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def close(self):
        """Close database connection."""
        self.engine.dispose()


# Global database instance
_db_instance = None


def get_database(database_url: str = None) -> FeedbackDatabase:
    """Get or create database instance.
    
    Args:
        database_url: SQLAlchemy database URL
        
    Returns:
        FeedbackDatabase instance
    """
    global _db_instance
    if _db_instance is None:
        _db_instance = FeedbackDatabase(database_url)
    return _db_instance


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Get a database session.
    
    Yields:
        Database session
    """
    db = get_database()
    with db.get_session() as session:
        yield session