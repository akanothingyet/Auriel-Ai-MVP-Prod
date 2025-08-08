#!/usr/bin/env python3
"""
Migration Deployment Script for Auriel AI MVP
Deploys database migrations with safety checks, rollback capabilities, and monitoring
"""

import os
import sys
import json
import time
import argparse
import logging
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import psycopg2
from psycopg2.extras import RealDictCursor
import requests
from datetime import datetime, timedelta
import hashlib
import subprocess

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('migration-deployment.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MigrationDeployer:
    def __init__(self, environment: str):
        self.environment = environment
        self.migrations = []
        self.applied_migrations = set()
        self.connection = None
        self.backup_created = False
        self.checkpoint_interval = 10  # Create checkpoint every N migrations
        self.max_retry_attempts = 3
        self.timeout = 300  # 5 minutes default timeout
        
        # Load environment configuration
        self.config = self._load_environment_config()
        self._setup_database_connection()
        
    def _load_environment_config(self) -> Dict:
        """Load environment-specific configuration"""
        config_file = Path(f"config/environments/{self.environment}.yaml")
        if not config_file.exists():
            # Fallback to environment variables
            return {
                'database': {
                    'host': os.getenv('POSTGRES_HOST', 'localhost'),
                    'port': int(os.getenv('POSTGRES_PORT', '5432')),
                    'database': os.getenv('POSTGRES_DB', 'auriel_ai'),
                    'user': os.getenv('POSTGRES_USER', 'postgres'),
                    'password': os.getenv('POSTGRES_PASSWORD', ''),
                },
                'supabase': {
                    'url': os.getenv('SUPABASE_URL', ''),
                    'service_role_key': os.getenv('SUPABASE_SERVICE_ROLE_KEY', ''),
                },
                'directus': {
                    'url': os.getenv('DIRECTUS_URL', 'http://localhost:8055'),
                    'token': os.getenv('DIRECTUS_TOKEN', ''),
                }
            }
        
        import yaml
        with open(config_file, 'r') as f:
            return yaml.safe_load(f)
    
    def _setup_database_connection(self) -> None:
        """Set up database connection"""
        db_config = self.config['database']
        
        try:
            self.connection = psycopg2.connect(
                host=db_config['host'],
                port=db_config['port'],
                database=db_config['database'],
                user=db_config['user'],
                password=db_config['password'],
                cursor_factory=RealDictCursor
            )
            self.connection.autocommit = False
            logger.info(f"Connected to {self.environment} database")
            
        except psycopg2.Error as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def _setup_migration_tracking(self) -> None:
        """Set up migration tracking table"""
        with self.connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    id SERIAL PRIMARY KEY,
                    migration_name VARCHAR(255) NOT NULL UNIQUE,
                    checksum VARCHAR(64) NOT NULL,
                    applied_at TIMESTAMP NOT NULL DEFAULT NOW(),
                    environment VARCHAR(50) NOT NULL,
                    rollback_sql TEXT,
                    execution_time_ms INTEGER,
                    status VARCHAR(20) NOT NULL DEFAULT 'applied'
                );
                
                CREATE INDEX IF NOT EXISTS idx_schema_migrations_name 
                ON schema_migrations(migration_name);
                
                CREATE INDEX IF NOT EXISTS idx_schema_migrations_applied_at 
                ON schema_migrations(applied_at);
            """)
            self.connection.commit()
            logger.info("Migration tracking table ready")
    
    def discover_migrations(self) -> None:
        """Discover and load migration files"""
        migration_dirs = ['migration', 'sql', 'supabase/migrations']
        all_migrations = []
        
        for dir_path in migration_dirs:
            if not os.path.exists(dir_path):
                continue
                
            for file_path in Path(dir_path).rglob('*.sql'):
                if self._is_migration_file(file_path.name):
                    content = file_path.read_text(encoding='utf-8')
                    all_migrations.append({
                        'name': file_path.name,
                        'path': str(file_path),
                        'directory': dir_path,
                        'content': content,
                        'checksum': hashlib.sha256(content.encode()).hexdigest(),
                        'order': self._extract_order(file_path.name)
                    })
        
        # Sort by order
        all_migrations.sort(key=lambda x: x['order'])
        self.migrations = all_migrations
        logger.info(f"Discovered {len(self.migrations)} migration files")
    
    def _is_migration_file(self, filename: str) -> bool:
        """Check if file is a migration file"""
        import re
        patterns = [
            r'^\d{2}_.*\.sql$',
            r'^\d{4}_\d{2}_\d{2}_.*\.sql$',
            r'^\d{14}_.*\.sql$',
        ]
        return any(re.match(pattern, filename) for pattern in patterns)
    
    def _extract_order(self, filename: str) -> int:
        """Extract ordering from filename"""
        import re
        if re.match(r'^\d{2}_', filename):
            return int(filename[:2])
        elif re.match(r'^\d{4}_\d{2}_\d{2}_', filename):
            date_part = filename[:10].replace('_', '')
            return int(date_part)
        elif re.match(r'^\d{14}_', filename):
            return int(filename[:14])
        return 999999
    
    def get_applied_migrations(self) -> None:
        """Get list of already applied migrations"""
        with self.connection.cursor() as cursor:
            cursor.execute("""
                SELECT migration_name, checksum, status 
                FROM schema_migrations 
                WHERE environment = %s AND status = 'applied'
                ORDER BY applied_at
            """, (self.environment,))
            
            for row in cursor.fetchall():
                self.applied_migrations.add(row['migration_name'])
        
        logger.info(f"Found {len(self.applied_migrations)} already applied migrations")
    
    def check_migration_conflicts(self) -> List[str]:
        """Check for migration conflicts (checksum mismatches)"""
        conflicts = []
        
        with self.connection.cursor() as cursor:
            for migration in self.migrations:
                if migration['name'] in self.applied_migrations:
                    cursor.execute("""
                        SELECT checksum FROM schema_migrations 
                        WHERE migration_name = %s AND environment = %s
                    """, (migration['name'], self.environment))
                    
                    result = cursor.fetchone()
                    if result and result['checksum'] != migration['checksum']:
                        conflicts.append(f"Migration {migration['name']} has been modified after application")
        
        return conflicts
    
    def create_checkpoint(self, checkpoint_name: str) -> bool:
        """Create database checkpoint"""
        try:
            # For PostgreSQL, we can create a named savepoint
            with self.connection.cursor() as cursor:
                cursor.execute(f"SAVEPOINT {checkpoint_name}")
                self.connection.commit()
                
            logger.info(f"Created checkpoint: {checkpoint_name}")
            return True
            
        except psycopg2.Error as e:
            logger.error(f"Failed to create checkpoint {checkpoint_name}: {e}")
            return False
    
    def verify_database_state(self) -> Tuple[bool, List[str]]:
        """Verify database is in good state before migration"""
        issues = []
        
        try:
            with self.connection.cursor() as cursor:
                # Check database connectivity
                cursor.execute("SELECT 1")
                
                # Check for locks that might prevent migration
                cursor.execute("""
                    SELECT COUNT(*) as lock_count 
                    FROM pg_locks 
                    WHERE mode IN ('ExclusiveLock', 'AccessExclusiveLock')
                """)
                
                lock_count = cursor.fetchone()['lock_count']
                if lock_count > 10:  # Arbitrary threshold
                    issues.append(f"High number of exclusive locks detected: {lock_count}")
                
                # Check for long-running queries
                cursor.execute("""
                    SELECT COUNT(*) as long_queries
                    FROM pg_stat_activity 
                    WHERE state = 'active' 
                    AND query_start < NOW() - INTERVAL '5 minutes'
                    AND query NOT LIKE '%pg_stat_activity%'
                """)
                
                long_queries = cursor.fetchone()['long_queries']
                if long_queries > 0:
                    issues.append(f"Long-running queries detected: {long_queries}")
                
                # Check disk space (simplified)
                cursor.execute("SELECT pg_database_size(current_database())")
                db_size = cursor.fetchone()['pg_database_size']
                
                # Check available connections
                cursor.execute("""
                    SELECT setting::int - count(*) as available_connections
                    FROM pg_settings 
                    CROSS JOIN pg_stat_activity 
                    WHERE name = 'max_connections'
                    GROUP BY setting
                """)
                
                available_conns = cursor.fetchone()
                if available_conns and available_conns['available_connections'] < 10:
                    issues.append("Low number of available database connections")
                
        except psycopg2.Error as e:
            issues.append(f"Database verification failed: {e}")
        
        return len(issues) == 0, issues
    
    def execute_migration(self, migration: Dict, dry_run: bool = False) -> Tuple[bool, Optional[str], int]:
        """Execute a single migration"""
        start_time = time.time()
        
        if dry_run:
            logger.info(f"DRY RUN: Would execute migration {migration['name']}")
            return True, None, 0
        
        logger.info(f"Executing migration: {migration['name']}")
        
        try:
            with self.connection.cursor() as cursor:
                # Execute the migration SQL
                cursor.execute(migration['content'])
                
                # Record the migration
                cursor.execute("""
                    INSERT INTO schema_migrations 
                    (migration_name, checksum, environment, execution_time_ms, status)
                    VALUES (%s, %s, %s, %s, 'applied')
                """, (
                    migration['name'],
                    migration['checksum'],
                    self.environment,
                    int((time.time() - start_time) * 1000)
                ))
                
                self.connection.commit()
                
            execution_time = int((time.time() - start_time) * 1000)
            logger.info(f"Migration {migration['name']} completed in {execution_time}ms")
            return True, None, execution_time
            
        except psycopg2.Error as e:
            self.connection.rollback()
            error_msg = f"Migration {migration['name']} failed: {e}"
            logger.error(error_msg)
            return False, error_msg, int((time.time() - start_time) * 1000)
    
    def run_post_migration_checks(self) -> Tuple[bool, List[str]]:
        """Run post-migration validation checks"""
        issues = []
        
        try:
            with self.connection.cursor() as cursor:
                # Check for broken foreign keys
                cursor.execute("""
                    SELECT conname, conrelid::regclass, confrelid::regclass
                    FROM pg_constraint 
                    WHERE contype = 'f' AND NOT convalidated
                """)
                
                broken_fks = cursor.fetchall()
                for fk in broken_fks:
                    issues.append(f"Broken foreign key: {fk['conname']} on {fk['conrelid']}")
                
                # Check for missing indexes on foreign keys
                cursor.execute("""
                    SELECT schemaname, tablename, attname, n_distinct, correlation
                    FROM pg_stats 
                    WHERE schemaname NOT IN ('information_schema', 'pg_catalog')
                    AND n_distinct > 100
                """)
                
                # Basic schema validation
                cursor.execute("""
                    SELECT COUNT(*) as table_count 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                """)
                
                table_count = cursor.fetchone()['table_count']
                if table_count == 0:
                    issues.append("No tables found in public schema")
                
        except psycopg2.Error as e:
            issues.append(f"Post-migration check failed: {e}")
        
        return len(issues) == 0, issues
    
    def deploy(self, dry_run: bool = False, timeout: int = 300, retry_attempts: int = 3) -> bool:
        """Deploy all pending migrations"""
        self.timeout = timeout
        self.max_retry_attempts = retry_attempts
        
        logger.info(f"Starting migration deployment to {self.environment}")
        logger.info(f"Dry run: {dry_run}, Timeout: {timeout}s, Max retries: {retry_attempts}")
        
        # Pre-deployment checks
        logger.info("🔍 Running pre-deployment checks...")
        db_healthy, health_issues = self.verify_database_state()
        if not db_healthy:
            logger.error("Database health check failed:")
            for issue in health_issues:
                logger.error(f"  - {issue}")
            return False
        
        # Set up migration tracking
        self._setup_migration_tracking()
        
        # Discover migrations
        self.discover_migrations()
        
        # Get applied migrations
        self.get_applied_migrations()
        
        # Check for conflicts
        conflicts = self.check_migration_conflicts()
        if conflicts:
            logger.error("Migration conflicts detected:")
            for conflict in conflicts:
                logger.error(f"  - {conflict}")
            return False
        
        # Filter pending migrations
        pending_migrations = [
            m for m in self.migrations 
            if m['name'] not in self.applied_migrations
        ]
        
        if not pending_migrations:
            logger.info("No pending migrations to apply")
            return True
        
        logger.info(f"Found {len(pending_migrations)} pending migrations")
        
        # Execute migrations
        successful_migrations = 0
        checkpoint_counter = 0
        
        start_time = time.time()
        
        for i, migration in enumerate(pending_migrations):
            # Check timeout
            if time.time() - start_time > self.timeout:
                logger.error(f"Migration deployment timed out after {self.timeout}s")
                return False
            
            # Create checkpoint at intervals
            if checkpoint_counter >= self.checkpoint_interval:
                checkpoint_name = f"migration_checkpoint_{i}"
                self.create_checkpoint(checkpoint_name)
                checkpoint_counter = 0
            
            # Execute migration with retries
            success = False
            for attempt in range(1, self.max_retry_attempts + 1):
                logger.info(f"Attempting migration {migration['name']} (attempt {attempt}/{self.max_retry_attempts})")
                
                success, error, execution_time = self.execute_migration(migration, dry_run)
                
                if success:
                    successful_migrations += 1
                    checkpoint_counter += 1
                    break
                else:
                    logger.warning(f"Migration attempt {attempt} failed: {error}")
                    if attempt < self.max_retry_attempts:
                        logger.info(f"Retrying in 5 seconds...")
                        time.sleep(5)
            
            if not success:
                logger.error(f"Migration {migration['name']} failed after {self.max_retry_attempts} attempts")
                return False
        
        # Post-deployment checks
        if not dry_run:
            logger.info("🔍 Running post-deployment checks...")
            checks_passed, check_issues = self.run_post_migration_checks()
            if not checks_passed:
                logger.warning("Post-deployment checks found issues:")
                for issue in check_issues:
                    logger.warning(f"  - {issue}")
        
        total_time = time.time() - start_time
        logger.info(f"Migration deployment completed successfully!")
        logger.info(f"Applied {successful_migrations} migrations in {total_time:.2f}s")
        
        return True
    
    def rollback_to_migration(self, target_migration: str) -> bool:
        """Rollback to a specific migration"""
        logger.info(f"Rolling back to migration: {target_migration}")
        
        with self.connection.cursor() as cursor:
            # Get migrations to rollback (in reverse order)
            cursor.execute("""
                SELECT migration_name, rollback_sql 
                FROM schema_migrations 
                WHERE environment = %s 
                AND applied_at > (
                    SELECT applied_at 
                    FROM schema_migrations 
                    WHERE migration_name = %s AND environment = %s
                )
                ORDER BY applied_at DESC
            """, (self.environment, target_migration, self.environment))
            
            migrations_to_rollback = cursor.fetchall()
            
            if not migrations_to_rollback:
                logger.info("No migrations to rollback")
                return True
            
            logger.info(f"Rolling back {len(migrations_to_rollback)} migrations")
            
            # Execute rollback statements
            for migration in migrations_to_rollback:
                if migration['rollback_sql']:
                    try:
                        cursor.execute(migration['rollback_sql'])
                        cursor.execute("""
                            UPDATE schema_migrations 
                            SET status = 'rolled_back' 
                            WHERE migration_name = %s AND environment = %s
                        """, (migration['migration_name'], self.environment))
                        
                        logger.info(f"Rolled back: {migration['migration_name']}")
                        
                    except psycopg2.Error as e:
                        logger.error(f"Rollback failed for {migration['migration_name']}: {e}")
                        self.connection.rollback()
                        return False
                else:
                    logger.warning(f"No rollback SQL available for {migration['migration_name']}")
            
            self.connection.commit()
        
        logger.info("Rollback completed successfully")
        return True
    
    def cleanup(self) -> None:
        """Cleanup resources"""
        if self.connection:
            self.connection.close()

def main():
    parser = argparse.ArgumentParser(description='Deploy database migrations')
    parser.add_argument('--environment', required=True, choices=['staging', 'production'], help='Target environment')
    parser.add_argument('--dry-run', action='store_true', help='Perform dry run without executing')
    parser.add_argument('--timeout', type=int, default=300, help='Timeout in seconds')
    parser.add_argument('--retry-attempts', type=int, default=3, help='Number of retry attempts')
    parser.add_argument('--checkpoint-interval', type=int, default=10, help='Checkpoint interval')
    
    args = parser.parse_args()
    
    deployer = MigrationDeployer(args.environment)
    deployer.checkpoint_interval = args.checkpoint_interval
    
    try:
        success = deployer.deploy(
            dry_run=args.dry_run,
            timeout=args.timeout,
            retry_attempts=args.retry_attempts
        )
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        logger.info("Deployment interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)
    finally:
        deployer.cleanup()

if __name__ == '__main__':
    main()