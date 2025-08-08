"""
Database security measures including encryption and access control.
Implements field-level encryption, query sanitization, and audit logging.
"""

import os
import hashlib
import secrets
import logging
from typing import Any, Dict, Optional, List, Union
from datetime import datetime, timedelta
from functools import wraps
import json

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from sqlalchemy import event, inspect
from sqlalchemy.orm import Session
from sqlalchemy.ext.hybrid import hybrid_property

logger = logging.getLogger(__name__)


class EncryptionManager:
    """Manages field-level encryption for sensitive data."""
    
    def __init__(self, key: Optional[bytes] = None):
        self.key = key or self._get_or_create_key()
        self.cipher = Fernet(self.key)
    
    def _get_or_create_key(self) -> bytes:
        """Get or create encryption key."""
        key_path = os.path.join(os.path.dirname(__file__), '.encryption_key')
        
        if os.path.exists(key_path):
            with open(key_path, 'rb') as f:
                return f.read()
        else:
            # Generate new key
            key = Fernet.generate_key()
            
            # Save it securely
            os.makedirs(os.path.dirname(key_path), exist_ok=True)
            with open(key_path, 'wb') as f:
                f.write(key)
            
            # Set restrictive permissions
            os.chmod(key_path, 0o600)
            
            logger.info("Generated new encryption key")
            return key
    
    def encrypt(self, data: Union[str, bytes]) -> str:
        """Encrypt data."""
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        encrypted = self.cipher.encrypt(data)
        return encrypted.decode('utf-8')
    
    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt data."""
        try:
            decrypted = self.cipher.decrypt(encrypted_data.encode('utf-8'))
            return decrypted.decode('utf-8')
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise
    
    def derive_key_from_password(self, password: str, salt: bytes) -> bytes:
        """Derive encryption key from password."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return kdf.derive(password.encode())


class EncryptedField:
    """SQLAlchemy encrypted field descriptor."""
    
    def __init__(self, field_name: str):
        self.field_name = field_name
        self.encryption_manager = EncryptionManager()
    
    def __get__(self, obj, type=None):
        if obj is None:
            return self
        
        encrypted_value = getattr(obj, f'_{self.field_name}')
        if encrypted_value:
            return self.encryption_manager.decrypt(encrypted_value)
        return None
    
    def __set__(self, obj, value):
        if value is not None:
            encrypted_value = self.encryption_manager.encrypt(value)
            setattr(obj, f'_{self.field_name}', encrypted_value)
        else:
            setattr(obj, f'_{self.field_name}', None)


class QuerySanitizer:
    """Sanitizes queries to prevent SQL injection."""
    
    FORBIDDEN_KEYWORDS = [
        'DROP', 'DELETE', 'TRUNCATE', 'ALTER', 'CREATE',
        'GRANT', 'REVOKE', 'EXEC', 'EXECUTE'
    ]
    
    @staticmethod
    def sanitize_string(value: str) -> str:
        """Sanitize string input."""
        # Remove potentially dangerous characters
        sanitized = value.replace("'", "''")
        sanitized = sanitized.replace('"', '""')
        sanitized = sanitized.replace(';', '')
        sanitized = sanitized.replace('--', '')
        
        # Check for forbidden keywords
        upper_value = sanitized.upper()
        for keyword in QuerySanitizer.FORBIDDEN_KEYWORDS:
            if keyword in upper_value:
                raise ValueError(f"Forbidden keyword detected: {keyword}")
        
        return sanitized
    
    @staticmethod
    def sanitize_parameters(params: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize query parameters."""
        sanitized = {}
        
        for key, value in params.items():
            if isinstance(value, str):
                sanitized[key] = QuerySanitizer.sanitize_string(value)
            elif isinstance(value, (list, tuple)):
                sanitized[key] = [
                    QuerySanitizer.sanitize_string(v) if isinstance(v, str) else v
                    for v in value
                ]
            else:
                sanitized[key] = value
        
        return sanitized


class AuditLogger:
    """Logs database access and modifications for security auditing."""
    
    def __init__(self, log_file: Optional[str] = None):
        self.log_file = log_file or os.path.join(
            os.path.dirname(__file__), 'audit.log'
        )
        self._setup_logger()
    
    def _setup_logger(self):
        """Set up audit logger."""
        self.audit_logger = logging.getLogger('database_audit')
        self.audit_logger.setLevel(logging.INFO)
        
        # File handler
        handler = logging.FileHandler(self.log_file)
        handler.setFormatter(
            logging.Formatter('%(asctime)s - %(message)s')
        )
        self.audit_logger.addHandler(handler)
    
    def log_access(self, user: str, table: str, action: str, details: Dict[str, Any]):
        """Log database access."""
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'user': user,
            'table': table,
            'action': action,
            'details': details
        }
        self.audit_logger.info(json.dumps(log_entry))
    
    def log_modification(self, user: str, table: str, action: str, 
                        old_values: Dict[str, Any], new_values: Dict[str, Any]):
        """Log data modifications."""
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'user': user,
            'table': table,
            'action': action,
            'old_values': old_values,
            'new_values': new_values
        }
        self.audit_logger.info(json.dumps(log_entry))


class AccessControl:
    """Implements role-based access control for database operations."""
    
    ROLES = {
        'admin': {
            'read': ['*'],
            'write': ['*'],
            'delete': ['*']
        },
        'analyst': {
            'read': ['*'],
            'write': ['clip_performance', 'user_feedback', 'external_metrics'],
            'delete': []
        },
        'ml_engineer': {
            'read': ['*'],
            'write': ['ml_models', 'model_versions', 'training_datasets', 
                     'performance_benchmarks', 'pattern_library'],
            'delete': ['model_versions']
        },
        'viewer': {
            'read': ['clip_performance', 'pattern_library', 'aggregated_metrics'],
            'write': [],
            'delete': []
        }
    }
    
    def __init__(self, current_user: Optional[str] = None, current_role: Optional[str] = None):
        self.current_user = current_user or os.getenv('DB_USER', 'system')
        self.current_role = current_role or os.getenv('DB_ROLE', 'admin')
    
    def can_read(self, table: str) -> bool:
        """Check if current role can read from table."""
        permissions = self.ROLES.get(self.current_role, {}).get('read', [])
        return '*' in permissions or table in permissions
    
    def can_write(self, table: str) -> bool:
        """Check if current role can write to table."""
        permissions = self.ROLES.get(self.current_role, {}).get('write', [])
        return '*' in permissions or table in permissions
    
    def can_delete(self, table: str) -> bool:
        """Check if current role can delete from table."""
        permissions = self.ROLES.get(self.current_role, {}).get('delete', [])
        return '*' in permissions or table in permissions
    
    def check_permission(self, table: str, action: str) -> bool:
        """Check permission for an action."""
        if action == 'read':
            return self.can_read(table)
        elif action == 'write':
            return self.can_write(table)
        elif action == 'delete':
            return self.can_delete(table)
        else:
            return False
    
    def require_permission(self, table: str, action: str):
        """Decorator to require permission for database operations."""
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                if not self.check_permission(table, action):
                    raise PermissionError(
                        f"User {self.current_user} with role {self.current_role} "
                        f"does not have {action} permission for table {table}"
                    )
                return func(*args, **kwargs)
            return wrapper
        return decorator


class DatabaseSecurity:
    """Main database security manager."""
    
    def __init__(self):
        self.encryption_manager = EncryptionManager()
        self.query_sanitizer = QuerySanitizer()
        self.audit_logger = AuditLogger()
        self.access_control = AccessControl()
    
    def setup_security_listeners(self, session_factory):
        """Set up SQLAlchemy event listeners for security."""
        
        @event.listens_for(session_factory, "before_flush")
        def receive_before_flush(session, flush_context, instances):
            """Audit modifications before flush."""
            # Track new objects
            for obj in session.new:
                table_name = obj.__table__.name
                if self.access_control.can_write(table_name):
                    self.audit_logger.log_modification(
                        self.access_control.current_user,
                        table_name,
                        'INSERT',
                        {},
                        {c.name: getattr(obj, c.name) for c in obj.__table__.columns}
                    )
                else:
                    raise PermissionError(f"No write permission for {table_name}")
            
            # Track modified objects
            for obj in session.dirty:
                table_name = obj.__table__.name
                if self.access_control.can_write(table_name):
                    # Get changes
                    insp = inspect(obj)
                    old_values = {}
                    new_values = {}
                    
                    for attr in insp.attrs:
                        hist = attr.history
                        if hist.has_changes():
                            old_values[attr.key] = hist.deleted[0] if hist.deleted else None
                            new_values[attr.key] = hist.added[0] if hist.added else None
                    
                    if old_values or new_values:
                        self.audit_logger.log_modification(
                            self.access_control.current_user,
                            table_name,
                            'UPDATE',
                            old_values,
                            new_values
                        )
                else:
                    raise PermissionError(f"No write permission for {table_name}")
            
            # Track deleted objects
            for obj in session.deleted:
                table_name = obj.__table__.name
                if self.access_control.can_delete(table_name):
                    self.audit_logger.log_modification(
                        self.access_control.current_user,
                        table_name,
                        'DELETE',
                        {c.name: getattr(obj, c.name) for c in obj.__table__.columns},
                        {}
                    )
                else:
                    raise PermissionError(f"No delete permission for {table_name}")
    
    def encrypt_sensitive_fields(self, data: Dict[str, Any], 
                               sensitive_fields: List[str]) -> Dict[str, Any]:
        """Encrypt sensitive fields in data."""
        encrypted_data = data.copy()
        
        for field in sensitive_fields:
            if field in encrypted_data and encrypted_data[field]:
                encrypted_data[field] = self.encryption_manager.encrypt(
                    str(encrypted_data[field])
                )
        
        return encrypted_data
    
    def decrypt_sensitive_fields(self, data: Dict[str, Any], 
                               sensitive_fields: List[str]) -> Dict[str, Any]:
        """Decrypt sensitive fields in data."""
        decrypted_data = data.copy()
        
        for field in sensitive_fields:
            if field in decrypted_data and decrypted_data[field]:
                try:
                    decrypted_data[field] = self.encryption_manager.decrypt(
                        decrypted_data[field]
                    )
                except Exception:
                    # If decryption fails, leave as is
                    pass
        
        return decrypted_data
    
    def generate_api_key(self, user_id: str) -> str:
        """Generate secure API key for database access."""
        # Generate random token
        token = secrets.token_urlsafe(32)
        
        # Create hash for storage
        key_hash = hashlib.sha256(f"{user_id}:{token}".encode()).hexdigest()
        
        # Store the hash (in real implementation, store in database)
        # For now, just return the token
        return token
    
    def validate_api_key(self, user_id: str, api_key: str) -> bool:
        """Validate API key."""
        # In real implementation, check against stored hash
        key_hash = hashlib.sha256(f"{user_id}:{api_key}".encode()).hexdigest()
        
        # For now, just return True if key is not empty
        return bool(api_key)
    
    def rate_limit_check(self, user_id: str, action: str, 
                        limit: int = 100, window: int = 3600) -> bool:
        """Check rate limits for database operations."""
        # In real implementation, use Redis or similar for tracking
        # For now, just return True
        return True
    
    def sanitize_query(self, query: str, params: Optional[Dict[str, Any]] = None) -> tuple:
        """Sanitize query and parameters."""
        # Sanitize parameters
        safe_params = self.query_sanitizer.sanitize_parameters(params or {})
        
        # Log the query
        self.audit_logger.log_access(
            self.access_control.current_user,
            'QUERY',
            'EXECUTE',
            {'query': query, 'params': safe_params}
        )
        
        return query, safe_params