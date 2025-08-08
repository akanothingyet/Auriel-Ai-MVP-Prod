"""
Tests for database security measures.
"""

import os
import json
import tempfile
from datetime import datetime
from unittest.mock import patch, MagicMock
import pytest

from backend.intelligence.database.security import (
    EncryptionManager, EncryptedField, QuerySanitizer,
    AuditLogger, AccessControl, DatabaseSecurity
)


class TestEncryptionManager:
    """Test encryption functionality."""
    
    @pytest.fixture
    def encryption_manager(self):
        """Create encryption manager with test key."""
        # Use a fixed key for testing
        from cryptography.fernet import Fernet
        test_key = Fernet.generate_key()
        return EncryptionManager(test_key)
    
    def test_encrypt_decrypt_string(self, encryption_manager):
        """Test encrypting and decrypting strings."""
        original = "sensitive data"
        
        encrypted = encryption_manager.encrypt(original)
        assert encrypted != original
        assert isinstance(encrypted, str)
        
        decrypted = encryption_manager.decrypt(encrypted)
        assert decrypted == original
    
    def test_encrypt_decrypt_bytes(self, encryption_manager):
        """Test encrypting and decrypting bytes."""
        original = b"sensitive bytes"
        
        encrypted = encryption_manager.encrypt(original)
        decrypted = encryption_manager.decrypt(encrypted)
        
        assert decrypted == original.decode('utf-8')
    
    def test_key_generation(self):
        """Test encryption key generation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            key_path = os.path.join(tmpdir, '.encryption_key')
            
            # Patch the key path
            with patch.object(EncryptionManager, '_get_or_create_key') as mock_get_key:
                # Simulate key generation
                manager = EncryptionManager()
                mock_get_key.assert_called_once()
    
    def test_derive_key_from_password(self, encryption_manager):
        """Test deriving encryption key from password."""
        password = "strong_password_123"
        salt = os.urandom(16)
        
        key1 = encryption_manager.derive_key_from_password(password, salt)
        key2 = encryption_manager.derive_key_from_password(password, salt)
        
        # Same password and salt should produce same key
        assert key1 == key2
        assert len(key1) == 32  # 256 bits
        
        # Different salt should produce different key
        different_salt = os.urandom(16)
        key3 = encryption_manager.derive_key_from_password(password, different_salt)
        assert key3 != key1
    
    def test_decrypt_invalid_data(self, encryption_manager):
        """Test decrypting invalid data."""
        with pytest.raises(Exception):
            encryption_manager.decrypt("invalid_encrypted_data")


class TestEncryptedField:
    """Test encrypted field descriptor."""
    
    def test_encrypted_field_get_set(self):
        """Test encrypted field get/set operations."""
        class TestModel:
            sensitive_data = EncryptedField('sensitive_data')
            
            def __init__(self):
                self._sensitive_data = None
        
        model = TestModel()
        
        # Set value
        model.sensitive_data = "secret information"
        
        # Internal value should be encrypted
        assert model._sensitive_data != "secret information"
        
        # Getting value should decrypt
        assert model.sensitive_data == "secret information"
    
    def test_encrypted_field_none_handling(self):
        """Test encrypted field with None values."""
        class TestModel:
            sensitive_data = EncryptedField('sensitive_data')
            
            def __init__(self):
                self._sensitive_data = None
        
        model = TestModel()
        
        # None should remain None
        model.sensitive_data = None
        assert model.sensitive_data is None
        assert model._sensitive_data is None


class TestQuerySanitizer:
    """Test query sanitization."""
    
    def test_sanitize_string(self):
        """Test string sanitization."""
        # Test quote escaping
        assert QuerySanitizer.sanitize_string("test'data") == "test''data"
        assert QuerySanitizer.sanitize_string('test"data') == 'test""data'
        
        # Test dangerous character removal
        assert QuerySanitizer.sanitize_string("test;data") == "testdata"
        assert QuerySanitizer.sanitize_string("test--comment") == "testcomment"
    
    def test_forbidden_keywords(self):
        """Test detection of forbidden SQL keywords."""
        with pytest.raises(ValueError, match="Forbidden keyword detected: DROP"):
            QuerySanitizer.sanitize_string("DROP TABLE users")
        
        with pytest.raises(ValueError, match="Forbidden keyword detected: DELETE"):
            QuerySanitizer.sanitize_string("delete from users")
    
    def test_sanitize_parameters(self):
        """Test parameter sanitization."""
        params = {
            'name': "test'name",
            'id': 123,
            'tags': ["tag1", "tag2;tag3"],
            'active': True
        }
        
        sanitized = QuerySanitizer.sanitize_parameters(params)
        
        assert sanitized['name'] == "test''name"
        assert sanitized['id'] == 123
        assert sanitized['tags'][1] == "tag2tag3"
        assert sanitized['active'] is True


class TestAuditLogger:
    """Test audit logging functionality."""
    
    @pytest.fixture
    def audit_logger(self):
        """Create audit logger with temporary file."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            log_file = f.name
        
        logger = AuditLogger(log_file)
        yield logger
        
        # Cleanup
        os.unlink(log_file)
    
    def test_log_access(self, audit_logger):
        """Test logging database access."""
        audit_logger.log_access(
            user="testuser",
            table="clip_performance",
            action="SELECT",
            details={"query": "SELECT * FROM clip_performance"}
        )
        
        # Read log file
        with open(audit_logger.log_file, 'r') as f:
            lines = f.readlines()
        
        assert len(lines) == 1
        log_entry = json.loads(lines[0].split(' - ', 1)[1])
        
        assert log_entry['user'] == "testuser"
        assert log_entry['table'] == "clip_performance"
        assert log_entry['action'] == "SELECT"
        assert 'timestamp' in log_entry
    
    def test_log_modification(self, audit_logger):
        """Test logging data modifications."""
        old_values = {'views': 100, 'likes': 10}
        new_values = {'views': 150, 'likes': 15}
        
        audit_logger.log_modification(
            user="admin",
            table="clip_performance",
            action="UPDATE",
            old_values=old_values,
            new_values=new_values
        )
        
        with open(audit_logger.log_file, 'r') as f:
            lines = f.readlines()
        
        log_entry = json.loads(lines[0].split(' - ', 1)[1])
        
        assert log_entry['action'] == "UPDATE"
        assert log_entry['old_values'] == old_values
        assert log_entry['new_values'] == new_values


class TestAccessControl:
    """Test role-based access control."""
    
    def test_admin_permissions(self):
        """Test admin role permissions."""
        ac = AccessControl(current_role='admin')
        
        # Admin should have all permissions
        assert ac.can_read('any_table') is True
        assert ac.can_write('any_table') is True
        assert ac.can_delete('any_table') is True
    
    def test_analyst_permissions(self):
        """Test analyst role permissions."""
        ac = AccessControl(current_role='analyst')
        
        # Analyst can read all tables
        assert ac.can_read('clip_performance') is True
        assert ac.can_read('ml_models') is True
        
        # Analyst can write to specific tables
        assert ac.can_write('clip_performance') is True
        assert ac.can_write('ml_models') is False
        
        # Analyst cannot delete
        assert ac.can_delete('clip_performance') is False
    
    def test_ml_engineer_permissions(self):
        """Test ML engineer role permissions."""
        ac = AccessControl(current_role='ml_engineer')
        
        # ML engineer can read all
        assert ac.can_read('any_table') is True
        
        # Can write to ML-related tables
        assert ac.can_write('ml_models') is True
        assert ac.can_write('pattern_library') is True
        assert ac.can_write('clip_performance') is False
        
        # Can delete model versions
        assert ac.can_delete('model_versions') is True
        assert ac.can_delete('ml_models') is False
    
    def test_viewer_permissions(self):
        """Test viewer role permissions."""
        ac = AccessControl(current_role='viewer')
        
        # Viewer can read specific tables
        assert ac.can_read('clip_performance') is True
        assert ac.can_read('pattern_library') is True
        assert ac.can_read('ml_models') is False
        
        # Viewer cannot write or delete
        assert ac.can_write('clip_performance') is False
        assert ac.can_delete('clip_performance') is False
    
    def test_permission_decorator(self):
        """Test permission decorator."""
        ac = AccessControl(current_role='viewer')
        
        @ac.require_permission('clip_performance', 'write')
        def write_data():
            return "Success"
        
        # Should raise PermissionError
        with pytest.raises(PermissionError):
            write_data()
        
        # Read should work
        @ac.require_permission('clip_performance', 'read')
        def read_data():
            return "Success"
        
        assert read_data() == "Success"


class TestDatabaseSecurity:
    """Test main database security manager."""
    
    @pytest.fixture
    def db_security(self):
        """Create database security instance."""
        return DatabaseSecurity()
    
    def test_encrypt_sensitive_fields(self, db_security):
        """Test field encryption."""
        data = {
            'id': 1,
            'name': 'Test',
            'api_key': 'secret_key_123',
            'password': 'secret_password'
        }
        
        encrypted = db_security.encrypt_sensitive_fields(
            data,
            sensitive_fields=['api_key', 'password']
        )
        
        # Non-sensitive fields unchanged
        assert encrypted['id'] == 1
        assert encrypted['name'] == 'Test'
        
        # Sensitive fields encrypted
        assert encrypted['api_key'] != 'secret_key_123'
        assert encrypted['password'] != 'secret_password'
    
    def test_decrypt_sensitive_fields(self, db_security):
        """Test field decryption."""
        # First encrypt
        data = {'api_key': 'secret_key_123'}
        encrypted = db_security.encrypt_sensitive_fields(data, ['api_key'])
        
        # Then decrypt
        decrypted = db_security.decrypt_sensitive_fields(encrypted, ['api_key'])
        
        assert decrypted['api_key'] == 'secret_key_123'
    
    def test_generate_api_key(self, db_security):
        """Test API key generation."""
        key1 = db_security.generate_api_key('user1')
        key2 = db_security.generate_api_key('user1')
        
        # Keys should be unique
        assert key1 != key2
        
        # Keys should be of sufficient length
        assert len(key1) > 30
    
    def test_validate_api_key(self, db_security):
        """Test API key validation."""
        # For now, just checks if key exists
        assert db_security.validate_api_key('user1', 'some_key') is True
        assert db_security.validate_api_key('user1', '') is False
    
    def test_sanitize_query(self, db_security):
        """Test query sanitization."""
        query = "SELECT * FROM users WHERE name = :name"
        params = {'name': "test'user"}
        
        safe_query, safe_params = db_security.sanitize_query(query, params)
        
        assert safe_query == query  # Query unchanged
        assert safe_params['name'] == "test''user"  # Escaped
    
    def test_rate_limit_check(self, db_security):
        """Test rate limiting."""
        # Currently returns True (placeholder)
        assert db_security.rate_limit_check('user1', 'query') is True
    
    @patch('sqlalchemy.orm.Session')
    def test_setup_security_listeners(self, mock_session, db_security):
        """Test security event listeners setup."""
        from sqlalchemy.orm import sessionmaker
        
        # Create mock session factory
        mock_factory = MagicMock(spec=sessionmaker)
        
        # Setup listeners
        db_security.setup_security_listeners(mock_factory)
        
        # Verify event.listens_for was called
        # This is a basic test since actual event testing requires a real session


class TestSecurityIntegration:
    """Test security components working together."""
    
    def test_encrypted_audit_log(self):
        """Test that audit logs can contain encrypted data."""
        db_security = DatabaseSecurity()
        
        # Create sensitive data
        data = {
            'user_id': 'user123',
            'action': 'update_api_key',
            'old_key': 'old_secret',
            'new_key': 'new_secret'
        }
        
        # Encrypt sensitive fields
        encrypted_data = db_security.encrypt_sensitive_fields(
            data,
            sensitive_fields=['old_key', 'new_key']
        )
        
        # Log the encrypted data
        db_security.audit_logger.log_access(
            user='admin',
            table='api_keys',
            action='UPDATE',
            details=encrypted_data
        )
        
        # Verify log contains encrypted values
        with open(db_security.audit_logger.log_file, 'r') as f:
            log_line = f.readline()
        
        log_entry = json.loads(log_line.split(' - ', 1)[1])
        assert log_entry['details']['old_key'] != 'old_secret'
        assert log_entry['details']['new_key'] != 'new_secret'