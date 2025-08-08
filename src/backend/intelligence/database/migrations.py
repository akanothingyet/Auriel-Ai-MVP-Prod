"""
Database migration system using Alembic.
Handles schema evolution and version control.
"""

import os
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from alembic.runtime.migration import MigrationContext
from sqlalchemy import inspect, text

from .connection import get_db_manager
from .schema import Base

logger = logging.getLogger(__name__)


class DatabaseMigration:
    """Manages database migrations using Alembic."""
    
    def __init__(self, migrations_dir: Optional[str] = None):
        self.db_manager = get_db_manager()
        self.migrations_dir = migrations_dir or self._get_default_migrations_dir()
        self.alembic_cfg = self._create_alembic_config()
        
    def _get_default_migrations_dir(self) -> str:
        """Get default migrations directory."""
        return os.path.join(os.path.dirname(__file__), 'migrations')
    
    def _create_alembic_config(self) -> Config:
        """Create Alembic configuration."""
        cfg = Config()
        
        # Set migrations directory
        cfg.set_main_option('script_location', self.migrations_dir)
        
        # Set database URL
        cfg.set_main_option('sqlalchemy.url', self.db_manager.config.database_url)
        
        # Additional options
        cfg.set_main_option('compare_type', 'true')
        cfg.set_main_option('compare_server_default', 'true')
        
        return cfg
    
    def init_migrations(self):
        """Initialize migrations directory."""
        if not os.path.exists(self.migrations_dir):
            logger.info(f"Creating migrations directory: {self.migrations_dir}")
            command.init(self.alembic_cfg, self.migrations_dir)
            
            # Update alembic.ini template
            self._update_alembic_env()
    
    def _update_alembic_env(self):
        """Update the env.py file for our setup."""
        env_path = os.path.join(self.migrations_dir, 'env.py')
        
        env_content = '''"""Alembic environment configuration."""
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context

# Import our models
from backend.intelligence.database.schema import Base
from backend.intelligence.database.connection import get_db_manager

# this is the Alembic Config object
config = context.config

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set target metadata
target_metadata = Base.metadata

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    db_manager = get_db_manager()
    
    with db_manager.engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
'''
        
        with open(env_path, 'w') as f:
            f.write(env_content)
    
    def create_migration(self, message: str) -> str:
        """Create a new migration."""
        logger.info(f"Creating migration: {message}")
        
        # Generate migration
        revision = command.revision(
            self.alembic_cfg,
            message=message,
            autogenerate=True
        )
        
        logger.info(f"Created migration: {revision}")
        return revision
    
    def upgrade(self, revision: str = 'head'):
        """Upgrade database to a revision."""
        logger.info(f"Upgrading database to: {revision}")
        command.upgrade(self.alembic_cfg, revision)
        logger.info("Database upgrade completed")
    
    def downgrade(self, revision: str):
        """Downgrade database to a revision."""
        logger.info(f"Downgrading database to: {revision}")
        command.downgrade(self.alembic_cfg, revision)
        logger.info("Database downgrade completed")
    
    def get_current_revision(self) -> Optional[str]:
        """Get current database revision."""
        with self.db_manager.engine.connect() as connection:
            context = MigrationContext.configure(connection)
            return context.get_current_revision()
    
    def get_pending_migrations(self) -> List[str]:
        """Get list of pending migrations."""
        script_dir = ScriptDirectory.from_config(self.alembic_cfg)
        current = self.get_current_revision()
        
        pending = []
        for revision in script_dir.iterate_revisions(current, 'heads'):
            if revision.revision != current:
                pending.append(revision.revision)
        
        return pending
    
    def get_migration_history(self) -> List[Dict[str, Any]]:
        """Get migration history."""
        script_dir = ScriptDirectory.from_config(self.alembic_cfg)
        history = []
        
        for revision in script_dir.iterate_revisions():
            history.append({
                'revision': revision.revision,
                'message': revision.doc,
                'branch_labels': revision.branch_labels,
                'down_revision': revision.down_revision
            })
        
        return history
    
    def check_migration_status(self) -> Dict[str, Any]:
        """Check migration status."""
        current = self.get_current_revision()
        pending = self.get_pending_migrations()
        
        return {
            'current_revision': current,
            'pending_migrations': pending,
            'is_up_to_date': len(pending) == 0
        }
    
    def create_initial_migration(self):
        """Create initial migration from current schema."""
        # First, ensure migrations are initialized
        self.init_migrations()
        
        # Check if we already have migrations
        if self.get_migration_history():
            logger.info("Migrations already exist")
            return
        
        # Create initial migration
        self.create_migration("Initial intelligence database schema")
        
        # Apply it
        self.upgrade()
    
    def auto_upgrade(self):
        """Automatically upgrade to latest version."""
        pending = self.get_pending_migrations()
        
        if pending:
            logger.info(f"Found {len(pending)} pending migrations")
            self.upgrade()
        else:
            logger.info("Database is up to date")
    
    def validate_schema(self) -> Dict[str, Any]:
        """Validate current schema against models."""
        inspector = inspect(self.db_manager.engine)
        
        # Get existing tables
        existing_tables = set(inspector.get_table_names())
        
        # Get expected tables from models
        expected_tables = set(Base.metadata.tables.keys())
        
        # Find differences
        missing_tables = expected_tables - existing_tables
        extra_tables = existing_tables - expected_tables
        
        # Check columns for existing tables
        column_issues = {}
        for table_name in expected_tables & existing_tables:
            existing_columns = {col['name'] for col in inspector.get_columns(table_name)}
            expected_columns = {
                col.name for col in Base.metadata.tables[table_name].columns
            }
            
            missing_columns = expected_columns - existing_columns
            extra_columns = existing_columns - expected_columns
            
            if missing_columns or extra_columns:
                column_issues[table_name] = {
                    'missing_columns': list(missing_columns),
                    'extra_columns': list(extra_columns)
                }
        
        return {
            'is_valid': not (missing_tables or extra_tables or column_issues),
            'missing_tables': list(missing_tables),
            'extra_tables': list(extra_tables),
            'column_issues': column_issues
        }
    
    def backup_before_migration(self, backup_path: Optional[str] = None):
        """Create backup before migration (SQLite only)."""
        if not self.db_manager.config.database_url.startswith('sqlite'):
            logger.warning("Backup only supported for SQLite databases")
            return
        
        import shutil
        
        # Get database file path
        db_path = self.db_manager.config.database_url.replace('sqlite:///', '')
        
        if not backup_path:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_path = f"{db_path}.backup_{timestamp}"
        
        # Create backup
        shutil.copy2(db_path, backup_path)
        logger.info(f"Database backed up to: {backup_path}")
        
        return backup_path


class MigrationRunner:
    """Convenience class for running migrations."""
    
    @staticmethod
    def ensure_migrations():
        """Ensure database is migrated to latest version."""
        migration = DatabaseMigration()
        
        # Initialize migrations if needed
        if not os.path.exists(migration.migrations_dir):
            migration.create_initial_migration()
        else:
            # Auto-upgrade to latest
            migration.auto_upgrade()
        
        # Validate schema
        validation = migration.validate_schema()
        if not validation['is_valid']:
            logger.warning(f"Schema validation issues: {validation}")
    
    @staticmethod
    def create_migration(message: str):
        """Create a new migration."""
        migration = DatabaseMigration()
        return migration.create_migration(message)
    
    @staticmethod
    def upgrade(revision: str = 'head'):
        """Upgrade database."""
        migration = DatabaseMigration()
        migration.upgrade(revision)
    
    @staticmethod
    def downgrade(revision: str):
        """Downgrade database."""
        migration = DatabaseMigration()
        migration.downgrade(revision)
    
    @staticmethod
    def status():
        """Get migration status."""
        migration = DatabaseMigration()
        return migration.check_migration_status()