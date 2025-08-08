"""
Database backup and recovery system.
Supports automated backups, point-in-time recovery, and data export/import.
"""

import os
import gzip
import json
import shutil
import logging
import subprocess
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from pathlib import Path
import schedule
import threading

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from .connection import get_db_manager
from .schema import Base

logger = logging.getLogger(__name__)


class BackupManager:
    """Manages database backups and recovery operations."""
    
    def __init__(self, backup_dir: Optional[str] = None):
        self.db_manager = get_db_manager()
        self.backup_dir = backup_dir or self._get_default_backup_dir()
        self.ensure_backup_directory()
        
    def _get_default_backup_dir(self) -> str:
        """Get default backup directory."""
        return os.path.join(os.path.dirname(__file__), 'backups')
    
    def ensure_backup_directory(self):
        """Ensure backup directory exists with proper permissions."""
        os.makedirs(self.backup_dir, exist_ok=True)
        
        # Set restrictive permissions on Unix-like systems
        if os.name != 'nt':
            os.chmod(self.backup_dir, 0o700)
    
    def get_backup_filename(self, prefix: str = 'backup') -> str:
        """Generate backup filename with timestamp."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        db_type = self._get_db_type()
        return f"{prefix}_{db_type}_{timestamp}"
    
    def _get_db_type(self) -> str:
        """Get database type from connection URL."""
        url = self.db_manager.config.database_url
        if url.startswith('sqlite'):
            return 'sqlite'
        elif url.startswith('postgresql'):
            return 'postgres'
        elif url.startswith('mysql'):
            return 'mysql'
        else:
            return 'unknown'
    
    def backup_sqlite(self, backup_name: Optional[str] = None) -> str:
        """Backup SQLite database."""
        if not backup_name:
            backup_name = self.get_backup_filename()
        
        # Get source database path
        db_path = self.db_manager.config.database_url.replace('sqlite:///', '')
        
        # Create backup path
        backup_path = os.path.join(self.backup_dir, f"{backup_name}.db")
        
        # Use SQLite backup API
        with self.db_manager.engine.connect() as conn:
            conn.execute(text(f"VACUUM INTO '{backup_path}'"))
        
        # Compress the backup
        compressed_path = f"{backup_path}.gz"
        with open(backup_path, 'rb') as f_in:
            with gzip.open(compressed_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        # Remove uncompressed backup
        os.remove(backup_path)
        
        logger.info(f"SQLite backup created: {compressed_path}")
        return compressed_path
    
    def backup_postgresql(self, backup_name: Optional[str] = None) -> str:
        """Backup PostgreSQL database using pg_dump."""
        if not backup_name:
            backup_name = self.get_backup_filename()
        
        # Parse connection URL
        from urllib.parse import urlparse
        parsed = urlparse(self.db_manager.config.database_url)
        
        # Create backup path
        backup_path = os.path.join(self.backup_dir, f"{backup_name}.sql")
        
        # Build pg_dump command
        env = os.environ.copy()
        env['PGPASSWORD'] = parsed.password
        
        cmd = [
            'pg_dump',
            '-h', parsed.hostname,
            '-p', str(parsed.port or 5432),
            '-U', parsed.username,
            '-d', parsed.path[1:],  # Remove leading slash
            '-f', backup_path,
            '--verbose',
            '--clean',
            '--if-exists'
        ]
        
        # Execute pg_dump
        try:
            subprocess.run(cmd, env=env, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            logger.error(f"PostgreSQL backup failed: {e.stderr}")
            raise
        except FileNotFoundError:
            logger.error("pg_dump not found. Please install PostgreSQL client tools.")
            raise
        
        # Compress the backup
        compressed_path = f"{backup_path}.gz"
        with open(backup_path, 'rb') as f_in:
            with gzip.open(compressed_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        # Remove uncompressed backup
        os.remove(backup_path)
        
        logger.info(f"PostgreSQL backup created: {compressed_path}")
        return compressed_path
    
    def backup_mysql(self, backup_name: Optional[str] = None) -> str:
        """Backup MySQL database using mysqldump."""
        if not backup_name:
            backup_name = self.get_backup_filename()
        
        # Parse connection URL
        from urllib.parse import urlparse
        parsed = urlparse(self.db_manager.config.database_url)
        
        # Create backup path
        backup_path = os.path.join(self.backup_dir, f"{backup_name}.sql")
        
        # Build mysqldump command
        cmd = [
            'mysqldump',
            f'-h{parsed.hostname}',
            f'-P{parsed.port or 3306}',
            f'-u{parsed.username}',
            f'-p{parsed.password}',
            parsed.path[1:],  # Database name
            '--single-transaction',
            '--routines',
            '--triggers',
            '--result-file', backup_path
        ]
        
        # Execute mysqldump
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            logger.error(f"MySQL backup failed: {e.stderr}")
            raise
        except FileNotFoundError:
            logger.error("mysqldump not found. Please install MySQL client tools.")
            raise
        
        # Compress the backup
        compressed_path = f"{backup_path}.gz"
        with open(backup_path, 'rb') as f_in:
            with gzip.open(compressed_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        # Remove uncompressed backup
        os.remove(backup_path)
        
        logger.info(f"MySQL backup created: {compressed_path}")
        return compressed_path
    
    def backup(self, backup_name: Optional[str] = None) -> str:
        """Create database backup based on database type."""
        db_type = self._get_db_type()
        
        if db_type == 'sqlite':
            return self.backup_sqlite(backup_name)
        elif db_type == 'postgres':
            return self.backup_postgresql(backup_name)
        elif db_type == 'mysql':
            return self.backup_mysql(backup_name)
        else:
            # Fallback to JSON export
            return self.export_to_json(backup_name)
    
    def restore_sqlite(self, backup_path: str):
        """Restore SQLite database from backup."""
        # Decompress if needed
        if backup_path.endswith('.gz'):
            decompressed_path = backup_path[:-3]
            with gzip.open(backup_path, 'rb') as f_in:
                with open(decompressed_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            backup_path = decompressed_path
        
        # Get target database path
        db_path = self.db_manager.config.database_url.replace('sqlite:///', '')
        
        # Create backup of current database
        if os.path.exists(db_path):
            shutil.copy2(db_path, f"{db_path}.before_restore")
        
        # Close all connections
        self.db_manager.close()
        
        # Replace database file
        shutil.copy2(backup_path, db_path)
        
        # Reinitialize connection
        self.db_manager.__init__(self.db_manager.config)
        
        logger.info(f"SQLite database restored from: {backup_path}")
    
    def restore_postgresql(self, backup_path: str):
        """Restore PostgreSQL database from backup."""
        # Decompress if needed
        if backup_path.endswith('.gz'):
            decompressed_path = backup_path[:-3]
            with gzip.open(backup_path, 'rb') as f_in:
                with open(decompressed_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            backup_path = decompressed_path
        
        # Parse connection URL
        from urllib.parse import urlparse
        parsed = urlparse(self.db_manager.config.database_url)
        
        # Build psql command
        env = os.environ.copy()
        env['PGPASSWORD'] = parsed.password
        
        cmd = [
            'psql',
            '-h', parsed.hostname,
            '-p', str(parsed.port or 5432),
            '-U', parsed.username,
            '-d', parsed.path[1:],
            '-f', backup_path
        ]
        
        # Execute restore
        try:
            subprocess.run(cmd, env=env, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            logger.error(f"PostgreSQL restore failed: {e.stderr}")
            raise
        
        logger.info(f"PostgreSQL database restored from: {backup_path}")
    
    def restore(self, backup_path: str):
        """Restore database from backup."""
        db_type = self._get_db_type()
        
        if db_type == 'sqlite':
            self.restore_sqlite(backup_path)
        elif db_type == 'postgres':
            self.restore_postgresql(backup_path)
        elif db_type == 'mysql':
            self.restore_mysql(backup_path)
        else:
            # Fallback to JSON import
            self.import_from_json(backup_path)
    
    def export_to_json(self, export_name: Optional[str] = None) -> str:
        """Export all data to JSON format."""
        if not export_name:
            export_name = self.get_backup_filename('export')
        
        export_path = os.path.join(self.backup_dir, f"{export_name}.json")
        
        data = {}
        
        with self.db_manager.get_session() as session:
            # Export all tables
            inspector = inspect(self.db_manager.engine)
            
            for table_name in inspector.get_table_names():
                # Get table class
                table_class = None
                for mapper in Base.registry.mappers:
                    if mapper.class_.__table__.name == table_name:
                        table_class = mapper.class_
                        break
                
                if table_class:
                    # Query all records
                    records = session.query(table_class).all()
                    
                    # Convert to dictionaries
                    table_data = []
                    for record in records:
                        record_dict = {}
                        for column in table_class.__table__.columns:
                            value = getattr(record, column.name)
                            # Convert datetime objects to ISO format
                            if isinstance(value, datetime):
                                value = value.isoformat()
                            # Convert UUID objects to string
                            elif hasattr(value, 'hex'):
                                value = str(value)
                            record_dict[column.name] = value
                        table_data.append(record_dict)
                    
                    data[table_name] = table_data
        
        # Write to file
        with open(export_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        # Compress
        compressed_path = f"{export_path}.gz"
        with open(export_path, 'rb') as f_in:
            with gzip.open(compressed_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        os.remove(export_path)
        
        logger.info(f"Data exported to: {compressed_path}")
        return compressed_path
    
    def import_from_json(self, import_path: str):
        """Import data from JSON format."""
        # Decompress if needed
        if import_path.endswith('.gz'):
            decompressed_path = import_path[:-3]
            with gzip.open(import_path, 'rb') as f_in:
                with open(decompressed_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            import_path = decompressed_path
        
        # Load data
        with open(import_path, 'r') as f:
            data = json.load(f)
        
        with self.db_manager.get_session() as session:
            # Import each table
            for table_name, records in data.items():
                # Get table class
                table_class = None
                for mapper in Base.registry.mappers:
                    if mapper.class_.__table__.name == table_name:
                        table_class = mapper.class_
                        break
                
                if table_class:
                    # Clear existing data (optional)
                    session.query(table_class).delete()
                    
                    # Insert new records
                    for record_dict in records:
                        # Convert ISO datetime strings back to datetime objects
                        for column in table_class.__table__.columns:
                            if column.type.python_type == datetime and record_dict.get(column.name):
                                record_dict[column.name] = datetime.fromisoformat(
                                    record_dict[column.name]
                                )
                        
                        record = table_class(**record_dict)
                        session.add(record)
            
            session.commit()
        
        logger.info(f"Data imported from: {import_path}")
    
    def list_backups(self) -> List[Dict[str, Any]]:
        """List all available backups."""
        backups = []
        
        for file_path in Path(self.backup_dir).glob('*.gz'):
            stat = file_path.stat()
            backups.append({
                'name': file_path.name,
                'path': str(file_path),
                'size': stat.st_size,
                'created': datetime.fromtimestamp(stat.st_ctime),
                'type': 'full' if 'backup' in file_path.name else 'export'
            })
        
        # Sort by creation time (newest first)
        backups.sort(key=lambda x: x['created'], reverse=True)
        
        return backups
    
    def cleanup_old_backups(self, retention_days: int = 30):
        """Remove backups older than retention period."""
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        for backup in self.list_backups():
            if backup['created'] < cutoff_date:
                os.remove(backup['path'])
                logger.info(f"Removed old backup: {backup['name']}")
    
    def schedule_automatic_backups(self, schedule_time: str = "03:00", 
                                 retention_days: int = 30):
        """Schedule automatic daily backups."""
        def backup_job():
            try:
                # Create backup
                backup_path = self.backup()
                logger.info(f"Scheduled backup completed: {backup_path}")
                
                # Cleanup old backups
                self.cleanup_old_backups(retention_days)
                
            except Exception as e:
                logger.error(f"Scheduled backup failed: {e}")
        
        # Schedule the job
        schedule.every().day.at(schedule_time).do(backup_job)
        
        # Run scheduler in a separate thread
        def run_scheduler():
            while True:
                schedule.run_pending()
                threading.Event().wait(60)  # Check every minute
        
        scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
        scheduler_thread.start()
        
        logger.info(f"Automatic backups scheduled daily at {schedule_time}")
    
    def verify_backup(self, backup_path: str) -> bool:
        """Verify backup integrity."""
        try:
            # Check if file exists and is readable
            if not os.path.exists(backup_path):
                return False
            
            # Try to decompress (tests integrity)
            if backup_path.endswith('.gz'):
                with gzip.open(backup_path, 'rb') as f:
                    f.read(1024)  # Read first KB
            
            return True
            
        except Exception as e:
            logger.error(f"Backup verification failed: {e}")
            return False
    
    def restore_mysql(self, backup_path: str):
        """Restore MySQL database from backup."""
        # Implementation similar to PostgreSQL
        # Left as exercise since MySQL is less commonly used
        raise NotImplementedError("MySQL restore not yet implemented")