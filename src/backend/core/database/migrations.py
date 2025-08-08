"""
Database Migrations
===================

Database schema migrations for the Auriel AI system.
"""

import logging
from typing import List, Callable
from .connection import get_database

logger = logging.getLogger(__name__)


class DatabaseMigrations:
    """Database migration management."""
    
    def __init__(self):
        self.db = get_database()
        self.migrations = []
        self._register_migrations()
    
    def _register_migrations(self):
        """Register all available migrations."""
        # Migration 001: Initial schema
        self.migrations.append({
            'version': '001',
            'description': 'Initial schema',
            'up': self._migration_001_up,
            'down': self._migration_001_down
        })
        
        # Migration 002: Add indexes
        self.migrations.append({
            'version': '002', 
            'description': 'Add performance indexes',
            'up': self._migration_002_up,
            'down': self._migration_002_down
        })
    
    def _migration_001_up(self):
        """Initial schema migration."""
        with self.db.transaction() as conn:
            cursor = conn.cursor()
            
            # Create migration tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version TEXT PRIMARY KEY,
                    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
    
    def _migration_001_down(self):
        """Rollback initial schema."""
        with self.db.transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("DROP TABLE IF EXISTS schema_migrations")
    
    def _migration_002_up(self):
        """Add performance indexes."""
        with self.db.transaction() as conn:
            cursor = conn.cursor()
            
            # Additional indexes for better performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_priority ON jobs(priority)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_platform ON jobs(platform_target)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_results_confidence ON results(confidence)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON system_metrics(timestamp)")
    
    def _migration_002_down(self):
        """Remove performance indexes."""
        with self.db.transaction() as conn:
            cursor = conn.cursor()
            
            cursor.execute("DROP INDEX IF EXISTS idx_jobs_priority")
            cursor.execute("DROP INDEX IF EXISTS idx_jobs_platform")
            cursor.execute("DROP INDEX IF EXISTS idx_results_confidence")
            cursor.execute("DROP INDEX IF EXISTS idx_metrics_timestamp")
    
    def get_current_version(self) -> str:
        """Get current migration version."""
        try:
            row = self.db.fetch_one("""
                SELECT version FROM schema_migrations 
                ORDER BY version DESC LIMIT 1
            """)
            return row['version'] if row else '000'
        except:
            return '000'
    
    def is_migration_applied(self, version: str) -> bool:
        """Check if a migration has been applied."""
        try:
            row = self.db.fetch_one(
                "SELECT version FROM schema_migrations WHERE version = ?",
                (version,)
            )
            return row is not None
        except:
            return False
    
    def apply_migration(self, version: str) -> bool:
        """Apply a specific migration."""
        try:
            migration = next(
                (m for m in self.migrations if m['version'] == version),
                None
            )
            
            if not migration:
                logger.error(f"Migration {version} not found")
                return False
            
            if self.is_migration_applied(version):
                logger.info(f"Migration {version} already applied")
                return True
            
            logger.info(f"Applying migration {version}: {migration['description']}")
            
            # Apply migration
            migration['up']()
            
            # Record migration
            with self.db.transaction() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO schema_migrations (version) VALUES (?)",
                    (version,)
                )
            
            logger.info(f"Migration {version} applied successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error applying migration {version}: {e}")
            return False
    
    def rollback_migration(self, version: str) -> bool:
        """Rollback a specific migration."""
        try:
            migration = next(
                (m for m in self.migrations if m['version'] == version),
                None
            )
            
            if not migration:
                logger.error(f"Migration {version} not found")
                return False
            
            if not self.is_migration_applied(version):
                logger.info(f"Migration {version} not applied")
                return True
            
            logger.info(f"Rolling back migration {version}: {migration['description']}")
            
            # Rollback migration
            migration['down']()
            
            # Remove migration record
            with self.db.transaction() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "DELETE FROM schema_migrations WHERE version = ?",
                    (version,)
                )
            
            logger.info(f"Migration {version} rolled back successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error rolling back migration {version}: {e}")
            return False
    
    def migrate_up(self, target_version: str = None) -> bool:
        """Apply all migrations up to target version."""
        try:
            current_version = self.get_current_version()
            
            # Apply migrations in order
            for migration in self.migrations:
                version = migration['version']
                
                # Skip if already applied
                if version <= current_version:
                    continue
                
                # Stop if we've reached target version
                if target_version and version > target_version:
                    break
                
                if not self.apply_migration(version):
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error migrating up: {e}")
            return False
    
    def migrate_down(self, target_version: str = '000') -> bool:
        """Rollback migrations down to target version."""
        try:
            current_version = self.get_current_version()
            
            # Rollback migrations in reverse order
            for migration in reversed(self.migrations):
                version = migration['version']
                
                # Skip if not applied
                if version > current_version:
                    continue
                
                # Stop if we've reached target version
                if version <= target_version:
                    break
                
                if not self.rollback_migration(version):
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error migrating down: {e}")
            return False
    
    def get_migration_status(self) -> List[dict]:
        """Get status of all migrations."""
        status = []
        
        for migration in self.migrations:
            version = migration['version']
            applied = self.is_migration_applied(version)
            
            status.append({
                'version': version,
                'description': migration['description'],
                'applied': applied
            })
        
        return status


# Global migrations instance
_migrations_instance = None


def get_database_migrations() -> DatabaseMigrations:
    """Get the global database migrations instance."""
    global _migrations_instance
    
    if _migrations_instance is None:
        _migrations_instance = DatabaseMigrations()
    
    return _migrations_instance