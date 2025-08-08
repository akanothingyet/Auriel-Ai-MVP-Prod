#!/usr/bin/env python3
"""
Automated Rollback System for Auriel AI MVP
Provides comprehensive rollback capabilities for migrations and deployments
"""

import os
import sys
import json
import time
import argparse
import logging
import subprocess
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
import psycopg2
from psycopg2.extras import RealDictCursor
import yaml
from datetime import datetime, timedelta
import glob
import shutil

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('rollback-operations.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RollbackManager:
    def __init__(self, environment: str):
        self.environment = environment
        self.connection = None
        self.rollback_plan = {}
        self.backup_info = {}
        self.rollback_history = []
        self.safety_checks_enabled = True
        
        # Load configuration
        self.config = self._load_environment_config()
        self._setup_database_connection()
        self._initialize_rollback_tracking()
    
    def _load_environment_config(self) -> Dict:
        """Load environment-specific configuration"""
        config_file = Path(f"config/environments/{self.environment}.yaml")
        if not config_file.exists():
            return {
                'database': {
                    'host': os.getenv('POSTGRES_HOST', 'localhost'),
                    'port': int(os.getenv('POSTGRES_PORT', '5432')),
                    'database': os.getenv('POSTGRES_DB', 'auriel_ai'),
                    'user': os.getenv('POSTGRES_USER', 'postgres'),
                    'password': os.getenv('POSTGRES_PASSWORD', ''),
                },
                'backup': {
                    'storage_path': os.getenv('BACKUP_STORAGE_PATH', './backups'),
                    'retention_days': int(os.getenv('BACKUP_RETENTION_DAYS', '30')),
                    'compression': True,
                    'encryption_key': os.getenv('BACKUP_ENCRYPTION_KEY', ''),
                },
                'rollback': {
                    'max_rollback_window_hours': 72,
                    'require_approval': self.environment == 'production',
                    'safety_checks': ['backup_verified', 'no_active_users', 'data_integrity_check'],
                    'notification_channels': ['slack', 'email'],
                }
            }
        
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
            logger.info(f"Connected to {self.environment} database for rollback operations")
            
        except psycopg2.Error as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def _initialize_rollback_tracking(self) -> None:
        """Initialize rollback tracking system"""
        with self.connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS rollback_history (
                    id SERIAL PRIMARY KEY,
                    rollback_id VARCHAR(255) NOT NULL UNIQUE,
                    environment VARCHAR(50) NOT NULL,
                    rollback_type VARCHAR(50) NOT NULL,
                    target_state VARCHAR(255),
                    initiated_at TIMESTAMP NOT NULL DEFAULT NOW(),
                    completed_at TIMESTAMP,
                    initiated_by VARCHAR(255),
                    status VARCHAR(50) NOT NULL DEFAULT 'initiated',
                    rollback_plan TEXT,
                    execution_log TEXT,
                    verification_results TEXT,
                    metadata JSONB
                );
                
                CREATE INDEX IF NOT EXISTS idx_rollback_history_environment 
                ON rollback_history(environment);
                
                CREATE INDEX IF NOT EXISTS idx_rollback_history_initiated_at 
                ON rollback_history(initiated_at);
            """)
            self.connection.commit()
    
    def discover_available_backups(self) -> List[Dict]:
        """Discover available backups for rollback"""
        backup_path = Path(self.config['backup']['storage_path'])
        backups = []
        
        if not backup_path.exists():
            logger.warning(f"Backup directory not found: {backup_path}")
            return backups
        
        # Search for backup files
        backup_patterns = [
            f"{self.environment}_backup_*.sql",
            f"{self.environment}_backup_*.sql.gz",
            f"{self.environment}_full_backup_*.tar.gz",
        ]
        
        for pattern in backup_patterns:
            for backup_file in backup_path.glob(pattern):
                backup_info = self._analyze_backup(backup_file)
                if backup_info:
                    backups.append(backup_info)
        
        # Sort by creation time (newest first)
        backups.sort(key=lambda x: x['created_at'], reverse=True)
        
        logger.info(f"Found {len(backups)} available backups")
        return backups
    
    def _analyze_backup(self, backup_file: Path) -> Optional[Dict]:
        """Analyze backup file and extract metadata"""
        try:
            stat = backup_file.stat()
            
            # Extract timestamp from filename
            import re
            timestamp_match = re.search(r'(\d{4}_\d{2}_\d{2}_\d{2}_\d{2}_\d{2})', backup_file.name)
            if timestamp_match:
                timestamp_str = timestamp_match.group(1)
                created_at = datetime.strptime(timestamp_str, '%Y_%m_%d_%H_%M_%S')
            else:
                created_at = datetime.fromtimestamp(stat.st_mtime)
            
            backup_info = {
                'file_path': str(backup_file),
                'file_name': backup_file.name,
                'file_size': stat.st_size,
                'created_at': created_at,
                'age_hours': (datetime.now() - created_at).total_seconds() / 3600,
                'backup_type': self._determine_backup_type(backup_file.name),
                'compression': backup_file.suffix in ['.gz', '.bz2', '.xz'],
                'verified': self._verify_backup_integrity(backup_file),
            }
            
            return backup_info
            
        except Exception as e:
            logger.warning(f"Could not analyze backup {backup_file}: {e}")
            return None
    
    def _determine_backup_type(self, filename: str) -> str:
        """Determine backup type from filename"""
        if 'full_backup' in filename:
            return 'full'
        elif 'schema_only' in filename:
            return 'schema'
        elif 'data_only' in filename:
            return 'data'
        elif 'pre_migration' in filename:
            return 'pre_migration'
        elif 'pre_deployment' in filename:
            return 'pre_deployment'
        else:
            return 'unknown'
    
    def _verify_backup_integrity(self, backup_file: Path) -> bool:
        """Verify backup file integrity"""
        try:
            if backup_file.suffix == '.gz':
                # Quick gzip integrity check
                result = subprocess.run(['gzip', '-t', str(backup_file)], 
                                      capture_output=True, check=True)
                return result.returncode == 0
            elif backup_file.suffix == '.sql':
                # Basic SQL file check
                with open(backup_file, 'r') as f:
                    header = f.read(1024)
                    return 'PostgreSQL database dump' in header or 'CREATE' in header.upper()
            elif backup_file.suffix == '.tar.gz':
                # Tar file integrity check
                result = subprocess.run(['tar', '-tzf', str(backup_file)], 
                                      capture_output=True, check=True)
                return result.returncode == 0
            
            return True
            
        except Exception as e:
            logger.warning(f"Backup integrity check failed for {backup_file}: {e}")
            return False
    
    def get_migration_rollback_plan(self, target_migration: Optional[str] = None) -> Dict:
        """Generate migration rollback plan"""
        with self.connection.cursor() as cursor:
            if target_migration:
                # Rollback to specific migration
                cursor.execute("""
                    SELECT migration_name, rollback_sql, applied_at, execution_time_ms
                    FROM schema_migrations
                    WHERE environment = %s 
                    AND applied_at > (
                        SELECT applied_at 
                        FROM schema_migrations 
                        WHERE migration_name = %s AND environment = %s
                    )
                    AND status = 'applied'
                    ORDER BY applied_at DESC
                """, (self.environment, target_migration, self.environment))
            else:
                # Get all migrations from last 24 hours for rollback
                cursor.execute("""
                    SELECT migration_name, rollback_sql, applied_at, execution_time_ms
                    FROM schema_migrations
                    WHERE environment = %s 
                    AND applied_at >= NOW() - INTERVAL '24 hours'
                    AND status = 'applied'
                    ORDER BY applied_at DESC
                """, (self.environment,))
            
            migrations_to_rollback = cursor.fetchall()
        
        rollback_plan = {
            'rollback_type': 'migration',
            'target_migration': target_migration,
            'migrations_to_rollback': len(migrations_to_rollback),
            'estimated_time_minutes': sum(m['execution_time_ms'] for m in migrations_to_rollback) / 60000,
            'rollback_steps': [],
            'risks': [],
            'prerequisites': []
        }
        
        for migration in migrations_to_rollback:
            step = {
                'migration_name': migration['migration_name'],
                'rollback_sql': migration['rollback_sql'],
                'applied_at': migration['applied_at'],
                'execution_time_ms': migration['execution_time_ms']
            }
            
            # Analyze rollback risks
            if not migration['rollback_sql']:
                rollback_plan['risks'].append(f"No rollback SQL available for {migration['migration_name']}")
                step['risk_level'] = 'high'
            elif 'DROP' in migration['rollback_sql'].upper():
                rollback_plan['risks'].append(f"Migration {migration['migration_name']} rollback involves DROP operations")
                step['risk_level'] = 'medium'
            else:
                step['risk_level'] = 'low'
            
            rollback_plan['rollback_steps'].append(step)
        
        return rollback_plan
    
    def get_application_rollback_plan(self, target_version: str) -> Dict:
        """Generate application rollback plan"""
        rollback_plan = {
            'rollback_type': 'application',
            'target_version': target_version,
            'current_version': self._get_current_version(),
            'rollback_strategy': 'blue_green',  # or 'rolling', 'recreate'
            'estimated_time_minutes': 5,
            'rollback_steps': [
                {
                    'step': 'health_check',
                    'description': 'Check current application health',
                    'timeout_seconds': 30
                },
                {
                    'step': 'backup_current_state',
                    'description': 'Create backup of current application state',
                    'timeout_seconds': 120
                },
                {
                    'step': 'deploy_previous_version',
                    'description': f'Deploy application version {target_version}',
                    'timeout_seconds': 300
                },
                {
                    'step': 'verify_rollback',
                    'description': 'Verify rollback was successful',
                    'timeout_seconds': 60
                },
                {
                    'step': 'cleanup',
                    'description': 'Clean up failed deployment artifacts',
                    'timeout_seconds': 30
                }
            ],
            'risks': [],
            'prerequisites': ['target_version_available', 'backup_verified']
        }
        
        return rollback_plan
    
    def _get_current_version(self) -> str:
        """Get current application version"""
        # This would typically read from a deployment file or API
        try:
            with open('version.txt', 'r') as f:
                return f.read().strip()
        except FileNotFoundError:
            return 'unknown'
    
    def perform_safety_checks(self, rollback_plan: Dict) -> Tuple[bool, List[str]]:
        """Perform comprehensive safety checks before rollback"""
        checks_passed = True
        issues = []
        
        # Check 1: Verify backup availability and integrity
        if rollback_plan['rollback_type'] == 'migration':
            backups = self.discover_available_backups()
            recent_backups = [b for b in backups if b['age_hours'] < 24]
            
            if not recent_backups:
                checks_passed = False
                issues.append("No recent backups available for rollback")
            elif not any(b['verified'] for b in recent_backups):
                checks_passed = False
                issues.append("No verified backups available")
        
        # Check 2: Check for active users/connections
        if self.safety_checks_enabled:
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    SELECT COUNT(*) as active_connections
                    FROM pg_stat_activity
                    WHERE state = 'active' 
                    AND query NOT LIKE '%pg_stat_activity%'
                    AND pid != pg_backend_pid()
                """)
                
                active_connections = cursor.fetchone()['active_connections']
                if active_connections > 5:  # Threshold for "busy" system
                    issues.append(f"High number of active connections: {active_connections}")
        
        # Check 3: Verify rollback window
        max_rollback_hours = self.config['rollback']['max_rollback_window_hours']
        if rollback_plan['rollback_type'] == 'migration' and rollback_plan['rollback_steps']:
            oldest_migration = min(step['applied_at'] for step in rollback_plan['rollback_steps'])
            age_hours = (datetime.now() - oldest_migration).total_seconds() / 3600
            
            if age_hours > max_rollback_hours:
                checks_passed = False
                issues.append(f"Rollback window exceeded: {age_hours:.1f}h > {max_rollback_hours}h")
        
        # Check 4: Verify sufficient disk space
        backup_path = Path(self.config['backup']['storage_path'])
        if backup_path.exists():
            free_space = shutil.disk_usage(backup_path).free
            if free_space < 1024 * 1024 * 1024:  # Less than 1GB
                issues.append(f"Low disk space: {free_space / (1024**3):.1f}GB available")
        
        # Check 5: Verify no critical processes running
        if self.environment == 'production':
            # Check for running batch jobs, migrations, etc.
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    SELECT COUNT(*) as long_running_queries
                    FROM pg_stat_activity
                    WHERE state = 'active'
                    AND query_start < NOW() - INTERVAL '10 minutes'
                    AND query NOT LIKE '%pg_stat_activity%'
                """)
                
                long_running = cursor.fetchone()['long_running_queries']
                if long_running > 0:
                    issues.append(f"Long-running queries detected: {long_running}")
        
        return checks_passed, issues
    
    def execute_migration_rollback(self, rollback_plan: Dict, dry_run: bool = False) -> bool:
        """Execute migration rollback according to plan"""
        rollback_id = f"migration_rollback_{int(time.time())}"
        
        # Record rollback initiation
        with self.connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO rollback_history 
                (rollback_id, environment, rollback_type, target_state, initiated_by, rollback_plan, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                rollback_id,
                self.environment,
                'migration',
                rollback_plan.get('target_migration', 'latest'),
                os.getenv('USER', 'system'),
                json.dumps(rollback_plan),
                'initiated'
            ))
            self.connection.commit()
        
        if dry_run:
            logger.info("DRY RUN: Migration rollback simulation")
            for step in rollback_plan['rollback_steps']:
                logger.info(f"Would rollback: {step['migration_name']}")
            return True
        
        try:
            logger.info(f"Starting migration rollback: {rollback_id}")
            
            # Execute rollback steps in order
            for i, step in enumerate(rollback_plan['rollback_steps']):
                logger.info(f"Rolling back migration {i+1}/{len(rollback_plan['rollback_steps'])}: {step['migration_name']}")
                
                if not step['rollback_sql']:
                    logger.error(f"No rollback SQL available for {step['migration_name']}")
                    return False
                
                with self.connection.cursor() as cursor:
                    try:
                        # Execute rollback SQL
                        cursor.execute(step['rollback_sql'])
                        
                        # Update migration status
                        cursor.execute("""
                            UPDATE schema_migrations 
                            SET status = 'rolled_back'
                            WHERE migration_name = %s AND environment = %s
                        """, (step['migration_name'], self.environment))
                        
                        self.connection.commit()
                        logger.info(f"Successfully rolled back: {step['migration_name']}")
                        
                    except psycopg2.Error as e:
                        logger.error(f"Failed to rollback {step['migration_name']}: {e}")
                        self.connection.rollback()
                        return False
            
            # Update rollback status to completed
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE rollback_history 
                    SET status = 'completed', completed_at = NOW()
                    WHERE rollback_id = %s
                """, (rollback_id,))
                self.connection.commit()
            
            logger.info(f"Migration rollback completed successfully: {rollback_id}")
            return True
            
        except Exception as e:
            logger.error(f"Migration rollback failed: {e}")
            
            # Update rollback status to failed
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE rollback_history 
                    SET status = 'failed', execution_log = %s
                    WHERE rollback_id = %s
                """, (str(e), rollback_id))
                self.connection.commit()
            
            return False
    
    def execute_backup_restore(self, backup_file: str, verify_restore: bool = True) -> bool:
        """Execute database restore from backup"""
        rollback_id = f"backup_restore_{int(time.time())}"
        
        logger.info(f"Starting backup restore: {backup_file}")
        
        try:
            # Create current state backup before restore
            current_backup = f"pre_restore_backup_{int(time.time())}.sql"
            self._create_current_backup(current_backup)
            
            # Record restore initiation
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO rollback_history 
                    (rollback_id, environment, rollback_type, target_state, initiated_by, status, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    rollback_id,
                    self.environment,
                    'backup_restore',
                    backup_file,
                    os.getenv('USER', 'system'),
                    'initiated',
                    json.dumps({'backup_file': backup_file, 'pre_restore_backup': current_backup})
                ))
                self.connection.commit()
            
            # Close current connection for restore
            self.connection.close()
            
            # Execute restore
            db_config = self.config['database']
            
            if backup_file.endswith('.gz'):
                restore_cmd = [
                    'gunzip', '-c', backup_file, '|',
                    'psql',
                    '-h', db_config['host'],
                    '-p', str(db_config['port']),
                    '-U', db_config['user'],
                    '-d', db_config['database']
                ]
                restore_cmd = ' '.join(restore_cmd)
            else:
                restore_cmd = [
                    'psql',
                    '-h', db_config['host'],
                    '-p', str(db_config['port']),
                    '-U', db_config['user'],
                    '-d', db_config['database'],
                    '-f', backup_file
                ]
            
            # Set PGPASSWORD environment variable
            env = os.environ.copy()
            env['PGPASSWORD'] = db_config['password']
            
            result = subprocess.run(restore_cmd, shell=isinstance(restore_cmd, str), env=env, 
                                  capture_output=True, text=True)
            
            if result.returncode != 0:
                logger.error(f"Backup restore failed: {result.stderr}")
                return False
            
            # Reconnect to database
            self._setup_database_connection()
            
            # Verify restore if requested
            if verify_restore:
                if not self._verify_restore_success():
                    logger.error("Restore verification failed")
                    return False
            
            # Update restore status to completed
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE rollback_history 
                    SET status = 'completed', completed_at = NOW()
                    WHERE rollback_id = %s
                """, (rollback_id,))
                self.connection.commit()
            
            logger.info(f"Backup restore completed successfully: {rollback_id}")
            return True
            
        except Exception as e:
            logger.error(f"Backup restore failed: {e}")
            return False
    
    def _create_current_backup(self, backup_filename: str) -> bool:
        """Create backup of current database state"""
        try:
            db_config = self.config['database']
            backup_path = Path(self.config['backup']['storage_path']) / backup_filename
            
            backup_cmd = [
                'pg_dump',
                '-h', db_config['host'],
                '-p', str(db_config['port']),
                '-U', db_config['user'],
                '-d', db_config['database'],
                '-f', str(backup_path),
                '--verbose'
            ]
            
            env = os.environ.copy()
            env['PGPASSWORD'] = db_config['password']
            
            result = subprocess.run(backup_cmd, env=env, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"Current state backup created: {backup_path}")
                return True
            else:
                logger.error(f"Failed to create current backup: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Backup creation failed: {e}")
            return False
    
    def _verify_restore_success(self) -> bool:
        """Verify that restore was successful"""
        try:
            with self.connection.cursor() as cursor:
                # Basic connectivity test
                cursor.execute("SELECT 1")
                
                # Check critical tables exist
                cursor.execute("""
                    SELECT COUNT(*) as table_count
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                """)
                
                table_count = cursor.fetchone()['table_count']
                if table_count == 0:
                    logger.error("No tables found after restore")
                    return False
                
                # Check for critical data
                cursor.execute("SELECT COUNT(*) as user_count FROM users")
                user_count = cursor.fetchone()['user_count']
                
                logger.info(f"Restore verification: {table_count} tables, {user_count} users")
                return True
                
        except psycopg2.Error as e:
            logger.error(f"Restore verification failed: {e}")
            return False
    
    def get_rollback_history(self, limit: int = 10) -> List[Dict]:
        """Get recent rollback history"""
        with self.connection.cursor() as cursor:
            cursor.execute("""
                SELECT rollback_id, environment, rollback_type, target_state,
                       initiated_at, completed_at, initiated_by, status,
                       metadata
                FROM rollback_history
                WHERE environment = %s
                ORDER BY initiated_at DESC
                LIMIT %s
            """, (self.environment, limit))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def cleanup_old_rollback_records(self, retention_days: int = 90) -> None:
        """Clean up old rollback history records"""
        with self.connection.cursor() as cursor:
            cursor.execute("""
                DELETE FROM rollback_history
                WHERE environment = %s
                AND initiated_at < NOW() - INTERVAL '%s days'
            """, (self.environment, retention_days))
            
            deleted_count = cursor.rowcount
            self.connection.commit()
            
            logger.info(f"Cleaned up {deleted_count} old rollback records")

def main():
    parser = argparse.ArgumentParser(description='Automated rollback system')
    parser.add_argument('--environment', required=True, choices=['staging', 'production'], help='Target environment')
    parser.add_argument('--rollback-type', required=True, choices=['migration', 'backup', 'application'], help='Type of rollback')
    parser.add_argument('--target', help='Target migration name or backup file')
    parser.add_argument('--use-backup', help='Specific backup file to use')
    parser.add_argument('--dry-run', action='store_true', help='Perform dry run without executing')
    parser.add_argument('--verify-rollback', action='store_true', default=True, help='Verify rollback success')
    parser.add_argument('--skip-safety-checks', action='store_true', help='Skip safety checks (dangerous)')
    parser.add_argument('--timeout', type=int, default=300, help='Timeout in seconds')
    
    args = parser.parse_args()
    
    rollback_manager = RollbackManager(args.environment)
    rollback_manager.safety_checks_enabled = not args.skip_safety_checks
    
    try:
        if args.rollback_type == 'migration':
            # Generate migration rollback plan
            rollback_plan = rollback_manager.get_migration_rollback_plan(args.target)
            
            if not rollback_plan['rollback_steps']:
                logger.info("No migrations to rollback")
                sys.exit(0)
            
            logger.info(f"Migration rollback plan: {len(rollback_plan['rollback_steps'])} migrations")
            
            # Perform safety checks
            if not args.skip_safety_checks:
                checks_passed, issues = rollback_manager.perform_safety_checks(rollback_plan)
                if not checks_passed:
                    logger.error("Safety checks failed:")
                    for issue in issues:
                        logger.error(f"  - {issue}")
                    sys.exit(1)
            
            # Execute rollback
            success = rollback_manager.execute_migration_rollback(rollback_plan, args.dry_run)
            
        elif args.rollback_type == 'backup':
            # Use specific backup or find latest
            if args.use_backup:
                backup_file = args.use_backup
            else:
                backups = rollback_manager.discover_available_backups()
                if not backups:
                    logger.error("No backups available for rollback")
                    sys.exit(1)
                
                backup_file = backups[0]['file_path']
                logger.info(f"Using latest backup: {backup_file}")
            
            # Execute backup restore
            success = rollback_manager.execute_backup_restore(backup_file, args.verify_rollback)
            
        elif args.rollback_type == 'application':
            if not args.target:
                logger.error("Target version required for application rollback")
                sys.exit(1)
            
            rollback_plan = rollback_manager.get_application_rollback_plan(args.target)
            logger.info(f"Application rollback plan: {rollback_plan['target_version']}")
            
            # This would integrate with container orchestration system
            logger.info("Application rollback not yet implemented - requires container orchestration")
            success = False
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        logger.info("Rollback interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Rollback failed with error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()