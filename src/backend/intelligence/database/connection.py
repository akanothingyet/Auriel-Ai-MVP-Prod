"""
Database connection management with pooling and optimization.
Handles connections for PostgreSQL, MySQL, and SQLite with automatic fallback.
"""

import os
from contextlib import contextmanager
from typing import Optional, Dict, Any, Generator
from urllib.parse import quote_plus
import logging

from sqlalchemy import create_engine, event, Engine
from sqlalchemy.orm import sessionmaker, Session, scoped_session
from sqlalchemy.pool import QueuePool, NullPool, StaticPool
from sqlalchemy.exc import OperationalError, DatabaseError

from .schema import Base

logger = logging.getLogger(__name__)


class DatabaseConfig:
    """Database configuration management."""
    
    def __init__(self):
        self.database_url = os.getenv('INTELLIGENCE_DATABASE_URL', self._get_default_url())
        self.pool_size = int(os.getenv('DB_POOL_SIZE', '20'))
        self.max_overflow = int(os.getenv('DB_MAX_OVERFLOW', '40'))
        self.pool_timeout = int(os.getenv('DB_POOL_TIMEOUT', '30'))
        self.pool_recycle = int(os.getenv('DB_POOL_RECYCLE', '3600'))
        self.echo_sql = os.getenv('DB_ECHO_SQL', 'false').lower() == 'true'
        
    def _get_default_url(self) -> str:
        """Get default database URL based on environment."""
        env = os.getenv('ENVIRONMENT', 'development')
        
        if env == 'production':
            # Production: Try PostgreSQL first
            if all(os.getenv(key) for key in ['DB_HOST', 'DB_USER', 'DB_PASSWORD', 'DB_NAME']):
                host = os.getenv('DB_HOST')
                port = os.getenv('DB_PORT', '5432')
                user = os.getenv('DB_USER')
                password = quote_plus(os.getenv('DB_PASSWORD'))
                database = os.getenv('DB_NAME')
                return f"postgresql://{user}:{password}@{host}:{port}/{database}"
        
        # Development: Use SQLite
        db_path = os.path.join(os.getcwd(), 'data', 'intelligence.db')
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        return f"sqlite:///{db_path}"
    
    def get_engine_kwargs(self) -> Dict[str, Any]:
        """Get engine configuration based on database type."""
        if self.database_url.startswith('sqlite'):
            return {
                'connect_args': {'check_same_thread': False},
                'poolclass': StaticPool,
                'echo': self.echo_sql
            }
        elif self.database_url.startswith('postgresql'):
            return {
                'pool_size': self.pool_size,
                'max_overflow': self.max_overflow,
                'pool_timeout': self.pool_timeout,
                'pool_recycle': self.pool_recycle,
                'pool_pre_ping': True,
                'echo': self.echo_sql,
                'connect_args': {
                    'connect_timeout': 10,
                    'application_name': 'auriel_ai_intelligence'
                }
            }
        else:  # MySQL and others
            return {
                'pool_size': self.pool_size,
                'max_overflow': self.max_overflow,
                'pool_timeout': self.pool_timeout,
                'pool_recycle': self.pool_recycle,
                'pool_pre_ping': True,
                'echo': self.echo_sql
            }


class DatabaseManager:
    """Manages database connections with optimization and pooling."""
    
    def __init__(self, config: Optional[DatabaseConfig] = None):
        self.config = config or DatabaseConfig()
        self._engine: Optional[Engine] = None
        self._session_factory: Optional[sessionmaker] = None
        self._scoped_session: Optional[scoped_session] = None
        
    @property
    def engine(self) -> Engine:
        """Get or create database engine."""
        if self._engine is None:
            self._engine = self._create_engine()
            self._setup_listeners()
            self._create_tables()
        return self._engine
    
    @property
    def session_factory(self) -> sessionmaker:
        """Get session factory."""
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.engine,
                expire_on_commit=False,
                autoflush=False
            )
        return self._session_factory
    
    @property
    def scoped_session(self) -> scoped_session:
        """Get scoped session for thread-safe operations."""
        if self._scoped_session is None:
            self._scoped_session = scoped_session(self.session_factory)
        return self._scoped_session
    
    def _create_engine(self) -> Engine:
        """Create database engine with appropriate configuration."""
        try:
            engine_kwargs = self.config.get_engine_kwargs()
            engine = create_engine(self.config.database_url, **engine_kwargs)
            
            # Test connection
            with engine.connect() as conn:
                conn.execute("SELECT 1")
            
            logger.info(f"Database connected: {self._mask_url(self.config.database_url)}")
            return engine
            
        except OperationalError as e:
            logger.error(f"Failed to connect to database: {e}")
            
            # Fallback to SQLite if primary database fails
            if not self.config.database_url.startswith('sqlite'):
                logger.info("Falling back to SQLite database")
                self.config.database_url = self.config._get_default_url()
                return self._create_engine()
            raise
    
    def _setup_listeners(self):
        """Set up SQLAlchemy event listeners for optimization."""
        
        @event.listens_for(self._engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            """Optimize SQLite connections."""
            if self.config.database_url.startswith('sqlite'):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute("PRAGMA synchronous=NORMAL")
                cursor.execute("PRAGMA cache_size=10000")
                cursor.execute("PRAGMA temp_store=MEMORY")
                cursor.execute("PRAGMA mmap_size=30000000000")
                cursor.close()
        
        @event.listens_for(self._engine, "connect")
        def set_postgresql_options(dbapi_connection, connection_record):
            """Optimize PostgreSQL connections."""
            if self.config.database_url.startswith('postgresql'):
                cursor = dbapi_connection.cursor()
                cursor.execute("SET statement_timeout = '30s'")
                cursor.execute("SET lock_timeout = '10s'")
                cursor.execute("SET idle_in_transaction_session_timeout = '60s'")
                cursor.close()
    
    def _create_tables(self):
        """Create all tables if they don't exist."""
        try:
            Base.metadata.create_all(self.engine)
            logger.info("Database tables created/verified")
        except Exception as e:
            logger.error(f"Failed to create tables: {e}")
            raise
    
    def _mask_url(self, url: str) -> str:
        """Mask sensitive information in database URL."""
        if '@' in url:
            parts = url.split('@')
            protocol_and_creds = parts[0]
            rest = '@'.join(parts[1:])
            
            if '://' in protocol_and_creds:
                protocol, _ = protocol_and_creds.split('://', 1)
                return f"{protocol}://****:****@{rest}"
        return url
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Get a database session with automatic cleanup."""
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def get_scoped_session(self) -> Session:
        """Get a scoped session for use across multiple operations."""
        return self.scoped_session()
    
    def remove_scoped_session(self):
        """Remove the current scoped session."""
        if self._scoped_session:
            self._scoped_session.remove()
    
    def execute_query(self, query: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Execute a raw SQL query."""
        with self.get_session() as session:
            result = session.execute(query, params or {})
            return result.fetchall()
    
    def health_check(self) -> bool:
        """Check database connection health."""
        try:
            with self.engine.connect() as conn:
                conn.execute("SELECT 1")
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    def get_pool_status(self) -> Dict[str, Any]:
        """Get connection pool status."""
        pool = self.engine.pool
        return {
            'size': getattr(pool, 'size', None),
            'checked_in': getattr(pool, 'checkedin', None),
            'overflow': getattr(pool, 'overflow', None),
            'total': getattr(pool, 'total', None)
        }
    
    def close(self):
        """Close all database connections."""
        if self._scoped_session:
            self._scoped_session.remove()
        if self._engine:
            self._engine.dispose()
            logger.info("Database connections closed")


# Global database manager instance
_db_manager: Optional[DatabaseManager] = None


def get_db_manager() -> DatabaseManager:
    """Get the global database manager instance."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Convenience function to get a database session."""
    manager = get_db_manager()
    with manager.get_session() as session:
        yield session


def init_database(config: Optional[DatabaseConfig] = None):
    """Initialize the database with custom configuration."""
    global _db_manager
    _db_manager = DatabaseManager(config)
    return _db_manager


def close_database():
    """Close the database connections."""
    global _db_manager
    if _db_manager:
        _db_manager.close()
        _db_manager = None