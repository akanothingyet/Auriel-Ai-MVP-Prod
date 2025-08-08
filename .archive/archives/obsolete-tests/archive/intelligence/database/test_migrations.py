"""
Tests for database migration system.
"""

import os
import tempfile
import shutil
from unittest.mock import patch, MagicMock, call
import pytest

from backend.intelligence.database.migrations import (
    DatabaseMigration, MigrationRunner
)
from backend.intelligence.database.schema import Base
from backend.intelligence.database.connection import DatabaseConfig, DatabaseManager


class TestDatabaseMigration:
    """Test database migration functionality."""
    
    @pytest.fixture
    def temp_migrations_dir(self):
        """Create temporary migrations directory."""
        tmpdir = tempfile.mkdtemp()
        yield tmpdir
        shutil.rmtree(tmpdir)
    
    @pytest.fixture
    def migration(self, temp_migrations_dir):
        """Create migration instance with temporary directory."""
        with patch('src.intelligence.database.migrations.get_db_manager') as mock_get_db:
            mock_db = MagicMock()
            mock_db.config.database_url = "sqlite:///test.db"
            mock_db.engine = MagicMock()
            mock_get_db.return_value = mock_db
            
            migration = DatabaseMigration(migrations_dir=temp_migrations_dir)
            yield migration
    
    def test_init_migrations(self, migration, temp_migrations_dir):
        """Test initializing migrations directory."""
        # Directory should not exist initially
        assert not os.path.exists(os.path.join(temp_migrations_dir, 'alembic.ini'))
        
        # Initialize migrations
        with patch('alembic.command.init') as mock_init:
            migration.init_migrations()
            mock_init.assert_called_once()
        
        # Verify env.py was created
        env_path = os.path.join(temp_migrations_dir, 'env.py')
        assert os.path.exists(env_path)
        
        # Verify env.py content
        with open(env_path, 'r') as f:
            content = f.read()
        assert 'from backend.intelligence.database.schema import Base' in content
        assert 'target_metadata = Base.metadata' in content
    
    def test_create_alembic_config(self, migration):
        """Test Alembic configuration creation."""
        config = migration._create_alembic_config()
        
        # Verify configuration
        assert config.get_main_option('script_location') == migration.migrations_dir
        assert config.get_main_option('sqlalchemy.url') == migration.db_manager.config.database_url
        assert config.get_main_option('compare_type') == 'true'
    
    @patch('alembic.command.revision')
    def test_create_migration(self, mock_revision, migration):
        """Test creating a new migration."""
        mock_revision.return_value = "abc123"
        
        revision = migration.create_migration("Add new feature")
        
        assert revision == "abc123"
        mock_revision.assert_called_once()
        call_args = mock_revision.call_args
        assert call_args[1]['message'] == "Add new feature"
        assert call_args[1]['autogenerate'] is True
    
    @patch('alembic.command.upgrade')
    def test_upgrade(self, mock_upgrade, migration):
        """Test upgrading database."""
        migration.upgrade('head')
        
        mock_upgrade.assert_called_once_with(migration.alembic_cfg, 'head')
    
    @patch('alembic.command.downgrade')
    def test_downgrade(self, mock_downgrade, migration):
        """Test downgrading database."""
        migration.downgrade('base')
        
        mock_downgrade.assert_called_once_with(migration.alembic_cfg, 'base')
    
    def test_get_current_revision(self, migration):
        """Test getting current database revision."""
        # Mock connection and context
        mock_conn = MagicMock()
        migration.db_manager.engine.connect.return_value.__enter__.return_value = mock_conn
        
        with patch('alembic.runtime.migration.MigrationContext.configure') as mock_configure:
            mock_context = MagicMock()
            mock_context.get_current_revision.return_value = "abc123"
            mock_configure.return_value = mock_context
            
            revision = migration.get_current_revision()
            
            assert revision == "abc123"
    
    @patch('alembic.script.ScriptDirectory.from_config')
    def test_get_pending_migrations(self, mock_script_dir, migration):
        """Test getting pending migrations."""
        # Mock script directory
        mock_dir = MagicMock()
        mock_script_dir.return_value = mock_dir
        
        # Mock revisions
        mock_rev1 = MagicMock(revision="rev1")
        mock_rev2 = MagicMock(revision="rev2")
        mock_dir.iterate_revisions.return_value = [mock_rev1, mock_rev2]
        
        # Mock current revision
        with patch.object(migration, 'get_current_revision', return_value="base"):
            pending = migration.get_pending_migrations()
        
        assert len(pending) == 2
        assert "rev1" in pending
        assert "rev2" in pending
    
    @patch('alembic.script.ScriptDirectory.from_config')
    def test_get_migration_history(self, mock_script_dir, migration):
        """Test getting migration history."""
        # Mock revisions
        mock_dir = MagicMock()
        mock_script_dir.return_value = mock_dir
        
        mock_rev = MagicMock()
        mock_rev.revision = "abc123"
        mock_rev.doc = "Initial migration"
        mock_rev.branch_labels = None
        mock_rev.down_revision = None
        
        mock_dir.iterate_revisions.return_value = [mock_rev]
        
        history = migration.get_migration_history()
        
        assert len(history) == 1
        assert history[0]['revision'] == "abc123"
        assert history[0]['message'] == "Initial migration"
    
    def test_check_migration_status(self, migration):
        """Test checking migration status."""
        with patch.object(migration, 'get_current_revision', return_value="abc123"):
            with patch.object(migration, 'get_pending_migrations', return_value=["def456"]):
                status = migration.check_migration_status()
        
        assert status['current_revision'] == "abc123"
        assert status['pending_migrations'] == ["def456"]
        assert status['is_up_to_date'] is False
    
    def test_validate_schema(self, migration):
        """Test schema validation."""
        # Mock inspector
        mock_inspector = MagicMock()
        mock_inspector.get_table_names.return_value = ['clip_performance', 'pattern_library']
        
        # Mock table columns
        mock_inspector.get_columns.return_value = [
            {'name': 'id'},
            {'name': 'clip_id'}
        ]
        
        with patch('sqlalchemy.inspect', return_value=mock_inspector):
            validation = migration.validate_schema()
        
        # Should detect missing tables
        assert not validation['is_valid']
        assert len(validation['missing_tables']) > 0
    
    def test_backup_before_migration_sqlite(self, migration, temp_migrations_dir):
        """Test creating backup before migration for SQLite."""
        # Create a fake database file
        db_path = os.path.join(temp_migrations_dir, 'test.db')
        with open(db_path, 'w') as f:
            f.write("test data")
        
        migration.db_manager.config.database_url = f"sqlite:///{db_path}"
        
        # Create backup
        backup_path = migration.backup_before_migration()
        
        assert backup_path is not None
        assert os.path.exists(backup_path)
        assert 'backup' in backup_path
    
    def test_backup_before_migration_non_sqlite(self, migration):
        """Test backup warning for non-SQLite databases."""
        migration.db_manager.config.database_url = "postgresql://localhost/test"
        
        # Should return None and log warning
        result = migration.backup_before_migration()
        assert result is None
    
    @patch.object(DatabaseMigration, 'init_migrations')
    @patch.object(DatabaseMigration, 'create_migration')
    @patch.object(DatabaseMigration, 'upgrade')
    def test_create_initial_migration(self, mock_upgrade, mock_create, mock_init, migration):
        """Test creating initial migration."""
        # No existing migrations
        with patch.object(migration, 'get_migration_history', return_value=[]):
            migration.create_initial_migration()
        
        mock_init.assert_called_once()
        mock_create.assert_called_once_with("Initial intelligence database schema")
        mock_upgrade.assert_called_once()
    
    def test_create_initial_migration_already_exists(self, migration):
        """Test skipping initial migration if already exists."""
        # Existing migrations
        with patch.object(migration, 'get_migration_history', return_value=[{'revision': 'abc123'}]):
            with patch.object(migration, 'create_migration') as mock_create:
                migration.create_initial_migration()
        
        # Should not create new migration
        mock_create.assert_not_called()
    
    @patch.object(DatabaseMigration, 'upgrade')
    def test_auto_upgrade(self, mock_upgrade, migration):
        """Test automatic upgrade."""
        # Pending migrations exist
        with patch.object(migration, 'get_pending_migrations', return_value=['rev1', 'rev2']):
            migration.auto_upgrade()
        
        mock_upgrade.assert_called_once()
    
    def test_auto_upgrade_no_pending(self, migration):
        """Test auto upgrade when already up to date."""
        # No pending migrations
        with patch.object(migration, 'get_pending_migrations', return_value=[]):
            with patch.object(migration, 'upgrade') as mock_upgrade:
                migration.auto_upgrade()
        
        # Should not upgrade
        mock_upgrade.assert_not_called()


class TestMigrationRunner:
    """Test migration runner convenience class."""
    
    @patch('src.intelligence.database.migrations.DatabaseMigration')
    def test_ensure_migrations(self, mock_migration_class):
        """Test ensuring migrations are up to date."""
        mock_migration = MagicMock()
        mock_migration.migrations_dir = "/tmp/migrations"
        mock_migration_class.return_value = mock_migration
        
        # Test when migrations don't exist
        with patch('os.path.exists', return_value=False):
            MigrationRunner.ensure_migrations()
        
        mock_migration.create_initial_migration.assert_called_once()
        
        # Test when migrations exist
        mock_migration.reset_mock()
        with patch('os.path.exists', return_value=True):
            MigrationRunner.ensure_migrations()
        
        mock_migration.auto_upgrade.assert_called_once()
    
    @patch('src.intelligence.database.migrations.DatabaseMigration')
    def test_create_migration(self, mock_migration_class):
        """Test creating migration via runner."""
        mock_migration = MagicMock()
        mock_migration.create_migration.return_value = "new_rev"
        mock_migration_class.return_value = mock_migration
        
        result = MigrationRunner.create_migration("New feature")
        
        assert result == "new_rev"
        mock_migration.create_migration.assert_called_once_with("New feature")
    
    @patch('src.intelligence.database.migrations.DatabaseMigration')
    def test_upgrade(self, mock_migration_class):
        """Test upgrade via runner."""
        mock_migration = MagicMock()
        mock_migration_class.return_value = mock_migration
        
        MigrationRunner.upgrade('head')
        
        mock_migration.upgrade.assert_called_once_with('head')
    
    @patch('src.intelligence.database.migrations.DatabaseMigration')
    def test_downgrade(self, mock_migration_class):
        """Test downgrade via runner."""
        mock_migration = MagicMock()
        mock_migration_class.return_value = mock_migration
        
        MigrationRunner.downgrade('base')
        
        mock_migration.downgrade.assert_called_once_with('base')
    
    @patch('src.intelligence.database.migrations.DatabaseMigration')
    def test_status(self, mock_migration_class):
        """Test getting status via runner."""
        mock_migration = MagicMock()
        mock_migration.check_migration_status.return_value = {
            'current_revision': 'abc123',
            'is_up_to_date': True
        }
        mock_migration_class.return_value = mock_migration
        
        status = MigrationRunner.status()
        
        assert status['current_revision'] == 'abc123'
        assert status['is_up_to_date'] is True


class TestMigrationEdgeCases:
    """Test edge cases and error handling in migrations."""
    
    @pytest.fixture
    def migration(self):
        """Create migration instance."""
        with patch('src.intelligence.database.migrations.get_db_manager'):
            yield DatabaseMigration()
    
    def test_normalize_query_edge_cases(self, migration):
        """Test query normalization edge cases."""
        migration.query_profiler = MagicMock()
        
        # Empty query
        normalized = migration.query_profiler._normalize_query("")
        assert normalized == ""
        
        # Query with multiple quote types
        query = "SELECT * FROM users WHERE name = 'test' AND email = \"test@example.com\""
        normalized = migration.query_profiler._normalize_query(query)
        assert normalized.count('?') == 2