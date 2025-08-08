"""
Tests for database connection management.
"""

import os
import tempfile
import pytest
from unittest.mock import patch, MagicMock

from backend.intelligence.database.connection import (
    DatabaseConfig, DatabaseManager, get_db_manager, 
    get_db_session, init_database, close_database
)
from backend.intelligence.database.schema import Base, ClipPerformance, Platform, ContentType


class TestDatabaseConfig:
    """Test database configuration."""
    
    def test_default_config(self):
        """Test default configuration."""
        config = DatabaseConfig()
        
        assert config.pool_size == 20
        assert config.max_overflow == 40
        assert config.pool_timeout == 30
        assert config.pool_recycle == 3600
        assert config.echo_sql is False
    
    def test_environment_config(self):
        """Test configuration from environment variables."""
        with patch.dict(os.environ, {
            'DB_POOL_SIZE': '50',
            'DB_MAX_OVERFLOW': '100',
            'DB_ECHO_SQL': 'true'
        }):
            config = DatabaseConfig()
            
            assert config.pool_size == 50
            assert config.max_overflow == 100
            assert config.echo_sql is True
    
    def test_production_database_url(self):
        """Test production database URL generation."""
        with patch.dict(os.environ, {
            'ENVIRONMENT': 'production',
            'DB_HOST': 'localhost',
            'DB_PORT': '5432',
            'DB_USER': 'testuser',
            'DB_PASSWORD': 'testpass',
            'DB_NAME': 'testdb'
        }):
            config = DatabaseConfig()
            expected = "postgresql://testuser:testpass@localhost:5432/testdb"
            assert config.database_url == expected
    
    def test_development_database_url(self):
        """Test development database URL generation."""
        with patch.dict(os.environ, {'ENVIRONMENT': 'development'}):
            config = DatabaseConfig()
            assert config.database_url.startswith('sqlite:///')
            assert 'intelligence.db' in config.database_url
    
    def test_engine_kwargs_sqlite(self):
        """Test engine kwargs for SQLite."""
        config = DatabaseConfig()
        config.database_url = "sqlite:///test.db"
        
        kwargs = config.get_engine_kwargs()
        assert kwargs['poolclass'].__name__ == 'StaticPool'
        assert kwargs['connect_args']['check_same_thread'] is False
    
    def test_engine_kwargs_postgresql(self):
        """Test engine kwargs for PostgreSQL."""
        config = DatabaseConfig()
        config.database_url = "postgresql://user:pass@localhost/db"
        
        kwargs = config.get_engine_kwargs()
        assert kwargs['pool_size'] == 20
        assert kwargs['pool_pre_ping'] is True
        assert 'application_name' in kwargs['connect_args']


class TestDatabaseManager:
    """Test database manager."""
    
    @pytest.fixture
    def temp_db(self):
        """Create temporary database file."""
        fd, path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        yield path
        os.unlink(path)
    
    def test_sqlite_connection(self, temp_db):
        """Test SQLite database connection."""
        config = DatabaseConfig()
        config.database_url = f"sqlite:///{temp_db}"
        
        manager = DatabaseManager(config)
        
        # Test engine creation
        assert manager.engine is not None
        assert manager.engine.dialect.name == 'sqlite'
        
        # Test table creation
        assert len(Base.metadata.tables) > 0
        
        # Test health check
        assert manager.health_check() is True
        
        manager.close()
    
    def test_session_management(self, temp_db):
        """Test session creation and management."""
        config = DatabaseConfig()
        config.database_url = f"sqlite:///{temp_db}"
        
        manager = DatabaseManager(config)
        
        # Test session creation
        with manager.get_session() as session:
            # Add test data
            clip = ClipPerformance(
                clip_id="test-123",
                platform=Platform.YOUTUBE,
                content_type=ContentType.GAMING,
                views=1000
            )
            session.add(clip)
        
        # Verify data was saved
        with manager.get_session() as session:
            saved = session.query(ClipPerformance).filter_by(clip_id="test-123").first()
            assert saved is not None
            assert saved.views == 1000
        
        manager.close()
    
    def test_scoped_session(self, temp_db):
        """Test scoped session functionality."""
        config = DatabaseConfig()
        config.database_url = f"sqlite:///{temp_db}"
        
        manager = DatabaseManager(config)
        
        # Get scoped session
        session1 = manager.get_scoped_session()
        session2 = manager.get_scoped_session()
        
        # Should be the same session
        assert session1 is session2
        
        # Remove scoped session
        manager.remove_scoped_session()
        
        # New session should be different
        session3 = manager.get_scoped_session()
        assert session3 is not session1
        
        manager.close()
    
    def test_execute_query(self, temp_db):
        """Test raw query execution."""
        config = DatabaseConfig()
        config.database_url = f"sqlite:///{temp_db}"
        
        manager = DatabaseManager(config)
        
        # Execute query
        result = manager.execute_query("SELECT 1 as test")
        assert result[0][0] == 1
        
        manager.close()
    
    def test_pool_status(self, temp_db):
        """Test connection pool status."""
        config = DatabaseConfig()
        config.database_url = f"sqlite:///{temp_db}"
        
        manager = DatabaseManager(config)
        
        status = manager.get_pool_status()
        assert isinstance(status, dict)
        assert 'size' in status
        
        manager.close()
    
    @patch('src.intelligence.database.connection.create_engine')
    def test_fallback_to_sqlite(self, mock_create_engine):
        """Test fallback to SQLite when primary database fails."""
        # First call fails (PostgreSQL), second succeeds (SQLite)
        mock_engine1 = MagicMock()
        mock_engine1.connect.side_effect = Exception("Connection failed")
        
        mock_engine2 = MagicMock()
        mock_engine2.connect.return_value.__enter__ = MagicMock()
        mock_engine2.connect.return_value.__exit__ = MagicMock()
        mock_engine2.dialect.name = 'sqlite'
        
        mock_create_engine.side_effect = [mock_engine1, mock_engine2]
        
        config = DatabaseConfig()
        config.database_url = "postgresql://localhost/test"
        
        manager = DatabaseManager(config)
        engine = manager.engine
        
        # Should have fallen back to SQLite
        assert config.database_url.startswith('sqlite:///')
        assert mock_create_engine.call_count == 2
    
    def test_session_rollback_on_error(self, temp_db):
        """Test session rollback on error."""
        config = DatabaseConfig()
        config.database_url = f"sqlite:///{temp_db}"
        
        manager = DatabaseManager(config)
        
        # Try to add invalid data
        try:
            with manager.get_session() as session:
                # This should cause an error
                clip = ClipPerformance(clip_id=None)  # clip_id is required
                session.add(clip)
                session.flush()  # Force the error
        except Exception:
            pass
        
        # Verify no data was saved
        with manager.get_session() as session:
            count = session.query(ClipPerformance).count()
            assert count == 0
        
        manager.close()


class TestGlobalFunctions:
    """Test global database functions."""
    
    def test_get_db_manager_singleton(self):
        """Test database manager singleton."""
        manager1 = get_db_manager()
        manager2 = get_db_manager()
        
        assert manager1 is manager2
        
        close_database()
    
    def test_get_db_session(self):
        """Test get_db_session convenience function."""
        with get_db_session() as session:
            assert session is not None
            # Should be able to execute queries
            result = session.execute("SELECT 1")
            assert result.scalar() == 1
        
        close_database()
    
    def test_init_database_custom_config(self):
        """Test initializing database with custom config."""
        config = DatabaseConfig()
        config.pool_size = 100
        
        manager = init_database(config)
        assert manager.config.pool_size == 100
        
        close_database()


class TestDatabaseOptimizations:
    """Test database optimization features."""
    
    def test_sqlite_pragmas(self, temp_db):
        """Test SQLite pragma settings."""
        config = DatabaseConfig()
        config.database_url = f"sqlite:///{temp_db}"
        
        manager = DatabaseManager(config)
        
        # Check pragma settings
        with manager.get_session() as session:
            result = session.execute("PRAGMA journal_mode")
            assert result.scalar() == 'wal'
            
            result = session.execute("PRAGMA synchronous")
            assert result.scalar() in [1, 'NORMAL']
        
        manager.close()
    
    @patch('src.intelligence.database.connection.create_engine')
    def test_postgresql_options(self, mock_create_engine):
        """Test PostgreSQL connection options."""
        mock_engine = MagicMock()
        mock_engine.connect.return_value.__enter__ = MagicMock()
        mock_engine.connect.return_value.__exit__ = MagicMock()
        mock_engine.dialect.name = 'postgresql'
        mock_create_engine.return_value = mock_engine
        
        config = DatabaseConfig()
        config.database_url = "postgresql://localhost/test"
        
        manager = DatabaseManager(config)
        _ = manager.engine
        
        # Verify pool configuration
        call_kwargs = mock_create_engine.call_args[1]
        assert call_kwargs['pool_pre_ping'] is True
        assert call_kwargs['pool_size'] == 20
        assert call_kwargs['pool_recycle'] == 3600


class TestErrorHandling:
    """Test error handling in database operations."""
    
    def test_invalid_database_url(self):
        """Test handling of invalid database URL."""
        config = DatabaseConfig()
        config.database_url = "invalid://url"
        
        manager = DatabaseManager(config)
        
        # Should fall back to SQLite
        assert config.database_url.startswith('sqlite:///')
    
    def test_mask_url(self):
        """Test URL masking for security."""
        config = DatabaseConfig()
        manager = DatabaseManager(config)
        
        # Test PostgreSQL URL
        url = "postgresql://user:password@localhost:5432/db"
        masked = manager._mask_url(url)
        assert "password" not in masked
        assert "****:****" in masked
        
        # Test SQLite URL (no credentials)
        url = "sqlite:///test.db"
        masked = manager._mask_url(url)
        assert masked == url