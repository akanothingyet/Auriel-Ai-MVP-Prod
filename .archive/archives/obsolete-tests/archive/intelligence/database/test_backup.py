"""
Tests for database backup and recovery system.
"""

import os
import json
import gzip
import tempfile
import shutil
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock, call
import pytest

from backend.intelligence.database.backup import BackupManager
from backend.intelligence.database.schema import Base, ClipPerformance, Platform, ContentType
from backend.intelligence.database.connection import DatabaseConfig, DatabaseManager


class TestBackupManager:
    """Test backup manager functionality."""
    
    @pytest.fixture
    def backup_manager(self):
        """Create backup manager with temporary directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(backup_dir=tmpdir)
            yield manager
    
    @pytest.fixture
    def temp_db(self):
        """Create temporary database."""
        fd, path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        
        # Initialize database with test data
        config = DatabaseConfig()
        config.database_url = f"sqlite:///{path}"
        db_manager = DatabaseManager(config)
        
        with db_manager.get_session() as session:
            clip = ClipPerformance(
                clip_id="test-backup-clip",
                platform=Platform.YOUTUBE,
                content_type=ContentType.GAMING,
                views=5000
            )
            session.add(clip)
            session.commit()
        
        yield path, db_manager
        
        # Cleanup
        db_manager.close()
        os.unlink(path)
    
    def test_backup_filename_generation(self, backup_manager):
        """Test backup filename generation."""
        filename = backup_manager.get_backup_filename()
        
        assert filename.startswith('backup_')
        assert datetime.now().strftime('%Y%m%d') in filename
        
        # Custom prefix
        filename = backup_manager.get_backup_filename('custom')
        assert filename.startswith('custom_')
    
    def test_sqlite_backup(self, backup_manager, temp_db):
        """Test SQLite database backup."""
        db_path, db_manager = temp_db
        backup_manager.db_manager = db_manager
        
        # Create backup
        backup_path = backup_manager.backup_sqlite()
        
        # Verify backup exists and is compressed
        assert os.path.exists(backup_path)
        assert backup_path.endswith('.db.gz')
        
        # Verify backup contains data
        with gzip.open(backup_path, 'rb') as f:
            data = f.read()
            assert len(data) > 0
    
    @patch('subprocess.run')
    def test_postgresql_backup(self, mock_run, backup_manager):
        """Test PostgreSQL backup."""
        # Configure for PostgreSQL
        backup_manager.db_manager.config.database_url = "postgresql://user:pass@localhost/testdb"
        
        # Mock successful pg_dump
        mock_run.return_value = MagicMock(returncode=0)
        
        # Create backup
        backup_path = backup_manager.backup_postgresql()
        
        # Verify pg_dump was called correctly
        mock_run.assert_called_once()
        call_args = mock_run.call_args[0][0]
        
        assert 'pg_dump' in call_args
        assert '-h' in call_args
        assert 'localhost' in call_args
        assert '-d' in call_args
        assert 'testdb' in call_args
    
    def test_export_to_json(self, backup_manager, temp_db):
        """Test JSON export functionality."""
        db_path, db_manager = temp_db
        backup_manager.db_manager = db_manager
        
        # Export to JSON
        export_path = backup_manager.export_to_json()
        
        # Verify export exists and is compressed
        assert os.path.exists(export_path)
        assert export_path.endswith('.json.gz')
        
        # Decompress and verify content
        with gzip.open(export_path, 'rt') as f:
            data = json.load(f)
        
        assert 'clip_performance' in data
        assert len(data['clip_performance']) == 1
        assert data['clip_performance'][0]['clip_id'] == 'test-backup-clip'
    
    def test_import_from_json(self, backup_manager):
        """Test JSON import functionality."""
        # Create test data
        test_data = {
            'clip_performance': [{
                'id': 'test-uuid',
                'clip_id': 'imported-clip',
                'platform': 'youtube',
                'content_type': 'gaming',
                'views': 10000,
                'likes': 500,
                'shares': 100,
                'comments': 50
            }]
        }
        
        # Create compressed JSON file
        with tempfile.NamedTemporaryFile(suffix='.json.gz', delete=False) as f:
            with gzip.open(f.name, 'wt') as gz:
                json.dump(test_data, gz)
            import_path = f.name
        
        try:
            # Import data
            backup_manager.import_from_json(import_path)
            
            # Verify data was imported
            with backup_manager.db_manager.get_session() as session:
                clip = session.query(ClipPerformance).filter_by(
                    clip_id='imported-clip'
                ).first()
                assert clip is not None
                assert clip.views == 10000
        finally:
            os.unlink(import_path)
    
    def test_restore_sqlite(self, backup_manager, temp_db):
        """Test SQLite restore functionality."""
        db_path, db_manager = temp_db
        backup_manager.db_manager = db_manager
        
        # Create backup first
        backup_path = backup_manager.backup_sqlite()
        
        # Modify database
        with db_manager.get_session() as session:
            clip = session.query(ClipPerformance).first()
            clip.views = 999999
            session.commit()
        
        # Restore from backup
        backup_manager.restore_sqlite(backup_path)
        
        # Verify restore worked
        with backup_manager.db_manager.get_session() as session:
            clip = session.query(ClipPerformance).first()
            assert clip.views == 5000  # Original value
    
    def test_list_backups(self, backup_manager):
        """Test listing available backups."""
        # Create some test backups
        for i in range(3):
            filename = f"backup_test_{i}.gz"
            filepath = os.path.join(backup_manager.backup_dir, filename)
            with gzip.open(filepath, 'wt') as f:
                f.write("test")
        
        # List backups
        backups = backup_manager.list_backups()
        
        assert len(backups) == 3
        assert all('name' in b for b in backups)
        assert all('size' in b for b in backups)
        assert all('created' in b for b in backups)
        
        # Should be sorted by creation time (newest first)
        assert backups[0]['created'] >= backups[1]['created']
    
    def test_cleanup_old_backups(self, backup_manager):
        """Test cleaning up old backups."""
        # Create old backup
        old_backup = os.path.join(backup_manager.backup_dir, "old_backup.gz")
        with gzip.open(old_backup, 'wt') as f:
            f.write("old data")
        
        # Set modification time to 40 days ago
        old_time = (datetime.now() - timedelta(days=40)).timestamp()
        os.utime(old_backup, (old_time, old_time))
        
        # Create recent backup
        new_backup = os.path.join(backup_manager.backup_dir, "new_backup.gz")
        with gzip.open(new_backup, 'wt') as f:
            f.write("new data")
        
        # Cleanup with 30 day retention
        backup_manager.cleanup_old_backups(retention_days=30)
        
        # Old backup should be removed
        assert not os.path.exists(old_backup)
        assert os.path.exists(new_backup)
    
    @patch('schedule.every')
    def test_schedule_automatic_backups(self, mock_schedule, backup_manager):
        """Test scheduling automatic backups."""
        backup_manager.schedule_automatic_backups(
            schedule_time="02:00",
            retention_days=7
        )
        
        # Verify schedule was set up
        mock_schedule.assert_called_once()
        mock_schedule().day.at.assert_called_with("02:00")
    
    def test_verify_backup(self, backup_manager):
        """Test backup verification."""
        # Create valid backup
        valid_backup = os.path.join(backup_manager.backup_dir, "valid.gz")
        with gzip.open(valid_backup, 'wt') as f:
            f.write("valid data")
        
        # Create invalid backup
        invalid_backup = os.path.join(backup_manager.backup_dir, "invalid.gz")
        with open(invalid_backup, 'wb') as f:
            f.write(b"not gzipped")
        
        # Test verification
        assert backup_manager.verify_backup(valid_backup) is True
        assert backup_manager.verify_backup(invalid_backup) is False
        assert backup_manager.verify_backup("nonexistent.gz") is False
    
    def test_backup_type_detection(self, backup_manager):
        """Test database type detection."""
        # SQLite
        backup_manager.db_manager.config.database_url = "sqlite:///test.db"
        assert backup_manager._get_db_type() == 'sqlite'
        
        # PostgreSQL
        backup_manager.db_manager.config.database_url = "postgresql://localhost/test"
        assert backup_manager._get_db_type() == 'postgres'
        
        # MySQL
        backup_manager.db_manager.config.database_url = "mysql://localhost/test"
        assert backup_manager._get_db_type() == 'mysql'
    
    def test_backup_fallback_to_json(self, backup_manager):
        """Test fallback to JSON export for unknown database types."""
        # Set unknown database type
        backup_manager.db_manager.config.database_url = "unknown://localhost/test"
        
        # Mock export_to_json
        backup_manager.export_to_json = MagicMock(return_value="export.json.gz")
        
        # Should fallback to JSON export
        result = backup_manager.backup()
        
        assert result == "export.json.gz"
        backup_manager.export_to_json.assert_called_once()
    
    def test_ensure_backup_directory(self, backup_manager):
        """Test backup directory creation and permissions."""
        # Remove directory
        shutil.rmtree(backup_manager.backup_dir)
        
        # Ensure directory
        backup_manager.ensure_backup_directory()
        
        # Directory should exist
        assert os.path.exists(backup_manager.backup_dir)
        
        # Check permissions on Unix-like systems
        if os.name != 'nt':
            stat_info = os.stat(backup_manager.backup_dir)
            # Should be 700 (owner read/write/execute only)
            assert oct(stat_info.st_mode)[-3:] == '700'


class TestBackupErrors:
    """Test error handling in backup operations."""
    
    @pytest.fixture
    def backup_manager(self):
        """Create backup manager."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield BackupManager(backup_dir=tmpdir)
    
    @patch('subprocess.run')
    def test_postgresql_backup_failure(self, mock_run, backup_manager):
        """Test PostgreSQL backup failure handling."""
        backup_manager.db_manager.config.database_url = "postgresql://localhost/test"
        
        # Mock pg_dump failure
        mock_run.side_effect = subprocess.CalledProcessError(
            1, 'pg_dump', stderr='Connection failed'
        )
        
        # Should raise error
        with pytest.raises(subprocess.CalledProcessError):
            backup_manager.backup_postgresql()
    
    @patch('subprocess.run')
    def test_postgresql_backup_missing_tool(self, mock_run, backup_manager):
        """Test handling missing pg_dump tool."""
        backup_manager.db_manager.config.database_url = "postgresql://localhost/test"
        
        # Mock missing pg_dump
        mock_run.side_effect = FileNotFoundError()
        
        # Should raise with helpful message
        with pytest.raises(FileNotFoundError):
            backup_manager.backup_postgresql()
    
    def test_restore_mysql_not_implemented(self, backup_manager):
        """Test MySQL restore not implemented."""
        with pytest.raises(NotImplementedError):
            backup_manager.restore_mysql("backup.sql.gz")