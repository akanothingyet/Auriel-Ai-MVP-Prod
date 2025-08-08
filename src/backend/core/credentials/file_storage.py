"""
Secure file-based credential storage with encryption.
Fallback for systems without native credential managers.
"""

import json
import base64
import hashlib
import secrets
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from .interface import CredentialInterface, Credential
from ..platform.imports import import_manager
from ..filesystem.paths import PathManager
from ..filesystem.operations import FileOperations
from ..filesystem.permissions import PermissionManager


class FileStorageBackend(CredentialInterface):
    """Encrypted file-based credential storage."""
    
    STORAGE_FILENAME = "credentials.enc"
    SALT_SIZE = 32
    KEY_ITERATIONS = 100000
    
    def __init__(self, storage_path: Optional[Path] = None):
        """Initialize file storage backend."""
        super().__init__()
        self.path_manager = PathManager()
        self.file_ops = FileOperations()
        self.perm_manager = PermissionManager()
        
        # Set storage path
        if storage_path:
            self.storage_path = Path(storage_path)
        else:
            self.storage_path = self.path_manager.get_config_dir() / self.STORAGE_FILENAME
        
        self._master_key = None
        self._credentials_cache = {}
        self._cryptography = None
    
    def initialize(self) -> None:
        """Initialize file storage backend."""
        try:
            # Try to import cryptography
            self._cryptography = import_manager.import_optional('cryptography', 'Encryption support')
            from cryptography.fernet import Fernet
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
            
            self._fernet_class = Fernet
            self._pbkdf2_class = PBKDF2HMAC
            self._hashes = hashes
            
        except ImportError:
            # Fall back to basic obfuscation
            self._cryptography = None
        
        # Ensure storage directory exists
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Set file permissions to private
        if self.storage_path.exists():
            self.perm_manager.set_private(self.storage_path)
        
        # Initialize master key
        self._init_master_key()
        
        # Load existing credentials
        self._load_credentials()
        
        self._initialized = True
    
    def shutdown(self) -> None:
        """Shutdown file storage backend."""
        # Save any cached changes
        self._save_credentials()
        self._credentials_cache.clear()
        self._master_key = None
        self._initialized = False
    
    def _init_master_key(self) -> None:
        """Initialize or load the master encryption key."""
        key_file = self.storage_path.parent / ".key"
        
        if self._cryptography:
            if key_file.exists():
                # Load existing key
                key_data = self.file_ops.safe_read(key_file, 'rb')
                self._master_key = key_data
            else:
                # Generate new key
                from cryptography.fernet import Fernet
                self._master_key = Fernet.generate_key()
                self.file_ops.safe_write(key_file, self._master_key, 'wb')
                self.perm_manager.set_private(key_file)
        else:
            # Simple obfuscation key
            if key_file.exists():
                self._master_key = self.file_ops.safe_read(key_file, 'rb')
            else:
                self._master_key = secrets.token_bytes(32)
                self.file_ops.safe_write(key_file, self._master_key, 'wb')
                self.perm_manager.set_private(key_file)
    
    def _encrypt_data(self, data: str) -> bytes:
        """Encrypt data using the master key."""
        if self._cryptography:
            f = self._fernet_class(self._master_key)
            return f.encrypt(data.encode())
        else:
            # Simple XOR obfuscation
            data_bytes = data.encode()
            key_bytes = self._master_key * (len(data_bytes) // len(self._master_key) + 1)
            encrypted = bytes(a ^ b for a, b in zip(data_bytes, key_bytes))
            return base64.b64encode(encrypted)
    
    def _decrypt_data(self, encrypted_data: bytes) -> str:
        """Decrypt data using the master key."""
        if self._cryptography:
            f = self._fernet_class(self._master_key)
            return f.decrypt(encrypted_data).decode()
        else:
            # Simple XOR deobfuscation
            encrypted = base64.b64decode(encrypted_data)
            key_bytes = self._master_key * (len(encrypted) // len(self._master_key) + 1)
            decrypted = bytes(a ^ b for a, b in zip(encrypted, key_bytes))
            return decrypted.decode()
    
    def _load_credentials(self) -> None:
        """Load credentials from encrypted file."""
        if not self.storage_path.exists():
            self._credentials_cache = {}
            return
        
        try:
            encrypted_data = self.file_ops.safe_read(self.storage_path, 'rb')
            decrypted_json = self._decrypt_data(encrypted_data)
            credentials_data = json.loads(decrypted_json)
            
            # Convert to Credential objects
            self._credentials_cache = {}
            for key, cred_data in credentials_data.items():
                credential = Credential(
                    service=cred_data['service'],
                    username=cred_data['username'],
                    password=cred_data.get('password'),
                    api_key=cred_data.get('api_key'),
                    metadata=cred_data.get('metadata', {}),
                    created_at=datetime.fromisoformat(cred_data['created_at']) if cred_data.get('created_at') else None,
                    updated_at=datetime.fromisoformat(cred_data['updated_at']) if cred_data.get('updated_at') else None
                )
                self._credentials_cache[key] = credential
                
        except Exception as e:
            # If decryption fails, start fresh
            self._credentials_cache = {}
    
    def _save_credentials(self) -> None:
        """Save credentials to encrypted file."""
        # Convert credentials to JSON-serializable format
        credentials_data = {}
        for key, credential in self._credentials_cache.items():
            credentials_data[key] = {
                'service': credential.service,
                'username': credential.username,
                'password': credential.password,
                'api_key': credential.api_key,
                'metadata': credential.metadata,
                'created_at': credential.created_at.isoformat() if credential.created_at else None,
                'updated_at': credential.updated_at.isoformat() if credential.updated_at else None
            }
        
        # Encrypt and save
        json_data = json.dumps(credentials_data)
        encrypted_data = self._encrypt_data(json_data)
        self.file_ops.safe_write(self.storage_path, encrypted_data, 'wb')
        self.perm_manager.set_private(self.storage_path)
    
    def _get_key(self, service: str, username: str) -> str:
        """Get the cache key for a credential."""
        return f"{service}:{username}"
    
    def store_credential(self, credential: Credential) -> None:
        """Store credential in encrypted file."""
        key = self._get_key(credential.service, credential.username)
        credential.updated_at = datetime.now()
        self._credentials_cache[key] = credential
        self._save_credentials()
    
    def retrieve_credential(self, service: str, username: Optional[str] = None) -> Optional[Credential]:
        """Retrieve credential from encrypted file."""
        if username:
            key = self._get_key(service, username)
            return self._credentials_cache.get(key)
        else:
            # Find first credential for service
            for key, credential in self._credentials_cache.items():
                if credential.service == service:
                    return credential
        return None
    
    def delete_credential(self, service: str, username: Optional[str] = None) -> bool:
        """Delete credential from encrypted file."""
        deleted = False
        
        if username:
            key = self._get_key(service, username)
            if key in self._credentials_cache:
                del self._credentials_cache[key]
                deleted = True
        else:
            # Delete all credentials for service
            keys_to_delete = [
                key for key, cred in self._credentials_cache.items()
                if cred.service == service
            ]
            for key in keys_to_delete:
                del self._credentials_cache[key]
                deleted = True
        
        if deleted:
            self._save_credentials()
        
        return deleted
    
    def list_credentials(self, service: Optional[str] = None) -> List[Credential]:
        """List credentials from encrypted file."""
        credentials = []
        
        for credential in self._credentials_cache.values():
            if service is None or credential.service == service:
                credentials.append(credential)
        
        return credentials
    
    def update_credential(self, credential: Credential) -> bool:
        """Update existing credential."""
        key = self._get_key(credential.service, credential.username)
        if key in self._credentials_cache:
            credential.updated_at = datetime.now()
            self._credentials_cache[key] = credential
            self._save_credentials()
            return True
        return False
    
    def exists(self, service: str, username: Optional[str] = None) -> bool:
        """Check if credential exists."""
        if username:
            key = self._get_key(service, username)
            return key in self._credentials_cache
        else:
            return any(cred.service == service for cred in self._credentials_cache.values())
    
    def clear_all(self) -> int:
        """Clear all stored credentials."""
        count = len(self._credentials_cache)
        self._credentials_cache.clear()
        self._save_credentials()
        return count