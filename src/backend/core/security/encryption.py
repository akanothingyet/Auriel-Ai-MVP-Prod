"""
Column-Level Encryption Implementation for Auriel AI
Provides field-level encryption for sensitive data using AES-256-GCM
"""

import os
import base64
import json
from typing import Any, Dict, Optional, Union, List
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.backends import default_backend
from dataclasses import dataclass
import hashlib
import hmac
import logging
from functools import lru_cache
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass
class EncryptionConfig:
    """Configuration for encryption settings"""
    algorithm: str = "AES-256-GCM"
    key_derivation_iterations: int = 100000
    salt_length: int = 32
    nonce_length: int = 12
    tag_length: int = 16
    key_rotation_days: int = 90


class ColumnEncryption:
    """Handles column-level encryption for sensitive data"""
    
    def __init__(self, 
                 master_key: Optional[str] = None,
                 config: Optional[EncryptionConfig] = None):
        """
        Initialize encryption handler
        
        Args:
            master_key: Base64-encoded master key (generated if not provided)
            config: Encryption configuration
        """
        self.config = config or EncryptionConfig()
        
        # Initialize or load master key
        if master_key:
            self.master_key = base64.b64decode(master_key)
        else:
            self.master_key = self._generate_master_key()
        
        # Key cache for performance
        self._key_cache = {}
        
        # Initialize key versioning
        self.current_key_version = 1
        self.key_versions = {
            1: self.master_key
        }
    
    def _generate_master_key(self) -> bytes:
        """Generate a new master key"""
        return os.urandom(32)  # 256 bits
    
    def get_master_key_base64(self) -> str:
        """Get master key as base64 string for storage"""
        return base64.b64encode(self.master_key).decode('utf-8')
    
    @lru_cache(maxsize=100)
    def _derive_column_key(self, table_name: str, column_name: str, version: int = 1) -> bytes:
        """Derive a column-specific key from master key"""
        # Create unique salt for this column
        salt = hashlib.sha256(f"{table_name}:{column_name}:v{version}".encode()).digest()
        
        # Derive key using PBKDF2
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=self.config.key_derivation_iterations,
            backend=default_backend()
        )
        
        master_key = self.key_versions.get(version, self.master_key)
        return kdf.derive(master_key)
    
    def encrypt_value(self, 
                     value: Any,
                     table_name: str,
                     column_name: str,
                     key_version: Optional[int] = None) -> Dict[str, Any]:
        """
        Encrypt a value for storage
        
        Returns:
            Dictionary with encrypted data and metadata
        """
        if value is None:
            return None
        
        # Convert value to bytes
        if isinstance(value, str):
            plaintext = value.encode('utf-8')
        elif isinstance(value, (int, float, bool)):
            plaintext = str(value).encode('utf-8')
        elif isinstance(value, (dict, list)):
            plaintext = json.dumps(value).encode('utf-8')
        else:
            plaintext = str(value).encode('utf-8')
        
        # Get column-specific key
        key_version = key_version or self.current_key_version
        column_key = self._derive_column_key(table_name, column_name, key_version)
        
        # Generate nonce
        nonce = os.urandom(self.config.nonce_length)
        
        # Create cipher
        cipher = Cipher(
            algorithms.AES(column_key),
            modes.GCM(nonce),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        
        # Add authenticated data
        auth_data = f"{table_name}:{column_name}".encode('utf-8')
        encryptor.authenticate_additional_data(auth_data)
        
        # Encrypt
        ciphertext = encryptor.update(plaintext) + encryptor.finalize()
        
        # Return encrypted package
        return {
            "v": key_version,  # Version
            "n": base64.b64encode(nonce).decode('utf-8'),  # Nonce
            "c": base64.b64encode(ciphertext).decode('utf-8'),  # Ciphertext
            "t": base64.b64encode(encryptor.tag).decode('utf-8'),  # Tag
            "type": type(value).__name__  # Original type for deserialization
        }
    
    def decrypt_value(self,
                     encrypted_data: Dict[str, Any],
                     table_name: str,
                     column_name: str) -> Any:
        """Decrypt a value from storage"""
        if encrypted_data is None:
            return None
        
        # Extract components
        key_version = encrypted_data.get("v", 1)
        nonce = base64.b64decode(encrypted_data["n"])
        ciphertext = base64.b64decode(encrypted_data["c"])
        tag = base64.b64decode(encrypted_data["t"])
        original_type = encrypted_data.get("type", "str")
        
        # Get column-specific key
        column_key = self._derive_column_key(table_name, column_name, key_version)
        
        # Create cipher
        cipher = Cipher(
            algorithms.AES(column_key),
            modes.GCM(nonce, tag),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        
        # Add authenticated data
        auth_data = f"{table_name}:{column_name}".encode('utf-8')
        decryptor.authenticate_additional_data(auth_data)
        
        # Decrypt
        plaintext = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Convert back to original type
        value = plaintext.decode('utf-8')
        
        if original_type == "int":
            return int(value)
        elif original_type == "float":
            return float(value)
        elif original_type == "bool":
            return value.lower() == "true"
        elif original_type in ["dict", "list"]:
            return json.loads(value)
        else:
            return value
    
    def rotate_keys(self) -> int:
        """
        Rotate encryption keys
        
        Returns:
            New key version number
        """
        # Generate new master key
        new_master_key = self._generate_master_key()
        
        # Increment version
        self.current_key_version += 1
        
        # Store new key version
        self.key_versions[self.current_key_version] = new_master_key
        self.master_key = new_master_key
        
        # Clear key cache
        self._key_cache.clear()
        
        logger.info(f"Rotated to key version {self.current_key_version}")
        
        return self.current_key_version
    
    def re_encrypt_value(self,
                        encrypted_data: Dict[str, Any],
                        table_name: str,
                        column_name: str,
                        new_version: Optional[int] = None) -> Dict[str, Any]:
        """Re-encrypt value with new key version"""
        # Decrypt with old key
        value = self.decrypt_value(encrypted_data, table_name, column_name)
        
        # Encrypt with new key
        new_version = new_version or self.current_key_version
        return self.encrypt_value(value, table_name, column_name, new_version)
    
    def hash_value(self, value: str, salt: Optional[str] = None) -> str:
        """Create searchable hash of value (for indexes)"""
        if salt is None:
            salt = os.urandom(16)
        else:
            salt = salt.encode('utf-8')
        
        # Use HMAC for secure hashing
        h = hmac.new(
            self.master_key,
            value.encode('utf-8') + salt,
            hashlib.sha256
        )
        
        return base64.b64encode(salt + h.digest()).decode('utf-8')
    
    def verify_hash(self, value: str, hash_value: str) -> bool:
        """Verify a hashed value"""
        try:
            decoded = base64.b64decode(hash_value)
            salt = decoded[:16]
            expected_hash = decoded[16:]
            
            h = hmac.new(
                self.master_key,
                value.encode('utf-8') + salt,
                hashlib.sha256
            )
            
            return hmac.compare_digest(h.digest(), expected_hash)
        except:
            return False


class FieldEncryptionMixin:
    """Mixin for SQLAlchemy models to add encryption support"""
    
    _encryption_handler = None
    _encrypted_columns = []  # Override in subclass
    
    @classmethod
    def get_encryption_handler(cls) -> ColumnEncryption:
        """Get or create encryption handler"""
        if cls._encryption_handler is None:
            # Load from environment or config
            master_key = os.environ.get('ENCRYPTION_MASTER_KEY')
            cls._encryption_handler = ColumnEncryption(master_key)
        return cls._encryption_handler
    
    def encrypt_fields(self):
        """Encrypt all designated fields"""
        handler = self.get_encryption_handler()
        table_name = self.__tablename__
        
        for column_name in self._encrypted_columns:
            value = getattr(self, column_name, None)
            if value is not None and not isinstance(value, dict):
                # Only encrypt if not already encrypted
                encrypted = handler.encrypt_value(value, table_name, column_name)
                setattr(self, column_name, encrypted)
    
    def decrypt_fields(self):
        """Decrypt all designated fields"""
        handler = self.get_encryption_handler()
        table_name = self.__tablename__
        
        for column_name in self._encrypted_columns:
            value = getattr(self, column_name, None)
            if isinstance(value, dict) and "c" in value:
                # Only decrypt if encrypted
                decrypted = handler.decrypt_value(value, table_name, column_name)
                setattr(self, f"_{column_name}_decrypted", decrypted)
    
    def get_decrypted(self, column_name: str) -> Any:
        """Get decrypted value for a column"""
        # Check cache first
        cached_attr = f"_{column_name}_decrypted"
        if hasattr(self, cached_attr):
            return getattr(self, cached_attr)
        
        # Decrypt on demand
        handler = self.get_encryption_handler()
        table_name = self.__tablename__
        
        encrypted_value = getattr(self, column_name, None)
        if isinstance(encrypted_value, dict) and "c" in encrypted_value:
            decrypted = handler.decrypt_value(encrypted_value, table_name, column_name)
            setattr(self, cached_attr, decrypted)
            return decrypted
        
        return encrypted_value


# Database encryption utilities
class DatabaseEncryption:
    """Utilities for database-level encryption"""
    
    @staticmethod
    def create_encrypted_column_type():
        """Create custom SQLAlchemy type for encrypted columns"""
        from sqlalchemy.types import TypeDecorator, JSON
        
        class EncryptedType(TypeDecorator):
            impl = JSON
            cache_ok = True
            
            def __init__(self, table_name: str, column_name: str):
                self.table_name = table_name
                self.column_name = column_name
                self.encryption = ColumnEncryption()
                super().__init__()
            
            def process_bind_param(self, value, dialect):
                if value is not None:
                    return self.encryption.encrypt_value(
                        value, self.table_name, self.column_name
                    )
                return value
            
            def process_result_value(self, value, dialect):
                if value is not None and isinstance(value, dict) and "c" in value:
                    return self.encryption.decrypt_value(
                        value, self.table_name, self.column_name
                    )
                return value
        
        return EncryptedType
    
    @staticmethod
    def setup_transparent_encryption(engine):
        """Setup transparent data encryption for PostgreSQL"""
        # This would typically involve:
        # 1. Enabling TDE at the database level
        # 2. Setting up key management
        # 3. Configuring automatic encryption
        
        # For PostgreSQL with TDE extension:
        with engine.connect() as conn:
            # Check if TDE is available
            result = conn.execute(
                "SELECT * FROM pg_extension WHERE extname = 'pg_tde'"
            )
            
            if not result.fetchone():
                logger.warning("TDE extension not available")
                return False
            
            # Enable TDE (example - actual implementation depends on extension)
            # conn.execute("SELECT pg_tde_enable()")
            
            return True


# Key management service integration
class KeyManagementService:
    """Integration with external KMS (AWS KMS, Azure Key Vault, etc.)"""
    
    def __init__(self, provider: str = "local"):
        self.provider = provider
        
    def get_master_key(self) -> bytes:
        """Retrieve master key from KMS"""
        if self.provider == "aws":
            # AWS KMS integration
            import boto3
            kms = boto3.client('kms')
            # Implementation here
            pass
        elif self.provider == "azure":
            # Azure Key Vault integration
            pass
        else:
            # Local key storage
            key_file = os.environ.get('KEY_FILE', '.encryption_key')
            if os.path.exists(key_file):
                with open(key_file, 'rb') as f:
                    return f.read()
            else:
                # Generate new key
                key = os.urandom(32)
                with open(key_file, 'wb') as f:
                    f.write(key)
                os.chmod(key_file, 0o600)
                return key