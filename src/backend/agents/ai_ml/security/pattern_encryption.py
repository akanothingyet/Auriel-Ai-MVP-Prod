"""
Pattern Data Encryption
=======================

Encrypts and protects sensitive pattern recognition data.
"""

import os
import io
import base64
import hashlib
import secrets
from typing import Dict, Any, Optional, Union, Tuple
import logging
from pathlib import Path
import json
from datetime import datetime, timezone
import torch
import numpy as np
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend

from backend.python.core.security.keychain_manager import KeychainManager
from backend.core.security.audit_logger import AuditLogger, AuditEventType

logger = logging.getLogger(__name__)


class PatternDataEncryption:
    """Handles encryption of pattern recognition data"""
    
    def __init__(self,
                 enable_at_rest_encryption: bool = True,
                 enable_in_memory_encryption: bool = False,
                 key_rotation_days: int = 30):
        """
        Initialize pattern data encryption.
        
        Args:
            enable_at_rest_encryption: Encrypt data when stored
            enable_in_memory_encryption: Encrypt data in memory (performance impact)
            key_rotation_days: Days before key rotation
        """
        self.enable_at_rest_encryption = enable_at_rest_encryption
        self.enable_in_memory_encryption = enable_in_memory_encryption
        self.key_rotation_days = key_rotation_days
        
        self.keychain = KeychainManager()
        self.audit_logger = AuditLogger()
        
        # Initialize encryption keys
        self._initialize_keys()
        
        # Encrypted data cache
        self.encrypted_cache = {}
        
    def _initialize_keys(self):
        """Initialize or retrieve encryption keys"""
        # Master key for pattern data
        self.master_key = self._get_or_create_key('pattern_master_key')
        
        # Separate keys for different data types
        self.model_key = self._get_or_create_key('pattern_model_key')
        self.feature_key = self._get_or_create_key('pattern_feature_key')
        self.result_key = self._get_or_create_key('pattern_result_key')
        
    def _get_or_create_key(self, key_name: str) -> bytes:
        """Get existing key or create new one"""
        try:
            # Try to get from keychain
            key_data = self.keychain.get_credential(
                service='auriel_pattern_encryption',
                account=key_name
            )
            
            if key_data:
                return base64.b64decode(key_data['password'])
            else:
                # Generate new key
                key = Fernet.generate_key()
                
                # Store in keychain
                self.keychain.set_credential(
                    service='auriel_pattern_encryption',
                    account=key_name,
                    password=base64.b64encode(key).decode()
                )
                
                self.audit_logger.log_security_event(
                    AuditEventType.CONFIG_CHANGED,
                    {
                        'action': 'key_created',
                        'key_name': key_name
                    }
                )
                
                return key
                
        except Exception as e:
            logger.error(f"Error managing encryption key: {e}")
            # Fallback to generated key
            return Fernet.generate_key()
            
    def encrypt_pattern_data(self,
                           data: Union[Dict[str, Any], torch.Tensor, np.ndarray],
                           data_type: str = 'general') -> Tuple[bytes, str]:
        """
        Encrypt pattern recognition data.
        
        Args:
            data: Data to encrypt
            data_type: Type of data (general, model, feature, result)
            
        Returns:
            Tuple of (encrypted_data, encryption_metadata)
        """
        try:
            # Select appropriate key
            key = self._select_key(data_type)
            cipher = Fernet(key)
            
            # Serialize data
            serialized_data = self._serialize_data(data)
            
            # Add metadata
            metadata = {
                'data_type': data_type,
                'timestamp': str(datetime.now(timezone.utc)),
                'version': '1.0',
                'compression': 'none'
            }
            
            # Encrypt
            encrypted = cipher.encrypt(serialized_data)
            
            # Generate unique ID for this encryption
            encryption_id = secrets.token_urlsafe(16)
            
            # Cache if in-memory encryption is enabled
            if self.enable_in_memory_encryption:
                self.encrypted_cache[encryption_id] = {
                    'data': encrypted,
                    'metadata': metadata,
                    'access_count': 0
                }
                
            return encrypted, encryption_id
            
        except Exception as e:
            logger.error(f"Encryption error: {e}")
            raise
            
    def decrypt_pattern_data(self,
                           encrypted_data: bytes,
                           encryption_id: Optional[str] = None,
                           data_type: str = 'general') -> Any:
        """
        Decrypt pattern recognition data.
        
        Args:
            encrypted_data: Encrypted data bytes
            encryption_id: Optional encryption ID for cached data
            data_type: Type of data for key selection
            
        Returns:
            Decrypted data
        """
        try:
            # Check cache first
            if encryption_id and encryption_id in self.encrypted_cache:
                cached = self.encrypted_cache[encryption_id]
                cached['access_count'] += 1
                encrypted_data = cached['data']
                
            # Select appropriate key
            key = self._select_key(data_type)
            cipher = Fernet(key)
            
            # Decrypt
            decrypted = cipher.decrypt(encrypted_data)
            
            # Deserialize
            data = self._deserialize_data(decrypted)
            
            # Log access
            self.audit_logger.log_security_event(
                AuditEventType.DATA_READ,
                {
                    'data_type': data_type,
                    'encryption_id': encryption_id
                }
            )
            
            return data
            
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise
            
    def _select_key(self, data_type: str) -> bytes:
        """Select appropriate encryption key based on data type"""
        key_map = {
            'model': self.model_key,
            'feature': self.feature_key,
            'result': self.result_key,
            'general': self.master_key
        }
        
        return key_map.get(data_type, self.master_key)
        
    def _serialize_data(self, data: Any) -> bytes:
        """Serialize data for encryption"""
        if isinstance(data, torch.Tensor):
            # Serialize tensor
            buffer = {
                'type': 'tensor',
                'data': data.cpu().numpy().tolist(),
                'shape': list(data.shape),
                'dtype': str(data.dtype)
            }
            return json.dumps(buffer).encode()
            
        elif isinstance(data, np.ndarray):
            # Serialize numpy array
            buffer = {
                'type': 'numpy',
                'data': data.tolist(),
                'shape': list(data.shape),
                'dtype': str(data.dtype)
            }
            return json.dumps(buffer).encode()
            
        elif isinstance(data, dict):
            # Serialize dictionary
            return json.dumps(data).encode()
            
        else:
            # General serialization
            return str(data).encode()
            
    def _deserialize_data(self, data: bytes) -> Any:
        """Deserialize decrypted data"""
        try:
            decoded = json.loads(data.decode())
            
            if isinstance(decoded, dict) and 'type' in decoded:
                if decoded['type'] == 'tensor':
                    # Reconstruct tensor
                    array = np.array(decoded['data']).reshape(decoded['shape'])
                    return torch.from_numpy(array)
                    
                elif decoded['type'] == 'numpy':
                    # Reconstruct numpy array
                    return np.array(decoded['data']).reshape(decoded['shape'])
                    
            return decoded
            
        except:
            # Fallback to string
            return data.decode()
            
    def encrypt_model_weights(self, model_state: Dict[str, torch.Tensor]) -> bytes:
        """Encrypt model weights for secure storage"""
        # Convert state dict to bytes
        buffer = io.BytesIO()
        torch.save(model_state, buffer)
        model_bytes = buffer.getvalue()
        
        # Encrypt with model key
        cipher = Fernet(self.model_key)
        encrypted = cipher.encrypt(model_bytes)
        
        # Add integrity check
        integrity_hash = hashlib.sha256(model_bytes).hexdigest()
        
        package = {
            'encrypted_weights': base64.b64encode(encrypted).decode(),
            'integrity_hash': integrity_hash,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        
        return json.dumps(package).encode()
        
    def decrypt_model_weights(self, encrypted_package: bytes) -> Dict[str, torch.Tensor]:
        """Decrypt model weights"""
        package = json.loads(encrypted_package.decode())
        
        # Decrypt weights
        encrypted = base64.b64decode(package['encrypted_weights'])
        cipher = Fernet(self.model_key)
        decrypted = cipher.decrypt(encrypted)
        
        # Verify integrity
        integrity_hash = hashlib.sha256(decrypted).hexdigest()
        if integrity_hash != package['integrity_hash']:
            raise ValueError("Model integrity check failed")
            
        # Load state dict
        buffer = io.BytesIO(decrypted)
        model_state = torch.load(buffer)
        
        return model_state
        
    def secure_pattern_storage(self, 
                             patterns: Dict[str, Any],
                             storage_path: Path) -> bool:
        """Securely store pattern data to disk"""
        try:
            # Encrypt patterns
            encrypted, encryption_id = self.encrypt_pattern_data(patterns, 'feature')
            
            # Create secure storage structure
            storage_data = {
                'version': '1.0',
                'encrypted_data': base64.b64encode(encrypted).decode(),
                'encryption_id': encryption_id,
                'checksum': hashlib.sha256(encrypted).hexdigest(),
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
            # Write to file with restricted permissions
            storage_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(storage_path, 'w') as f:
                json.dump(storage_data, f)
                
            # Set file permissions (Unix-like systems)
            if os.name != 'nt':
                os.chmod(storage_path, 0o600)  # Owner read/write only
                
            self.audit_logger.log_security_event(
                AuditEventType.DATA_WRITE,
                {
                    'action': 'pattern_stored',
                    'path': str(storage_path),
                    'encryption_id': encryption_id
                }
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error storing patterns: {e}")
            return False
            
    def load_secure_patterns(self, storage_path: Path) -> Optional[Dict[str, Any]]:
        """Load and decrypt stored patterns"""
        try:
            # Read storage file
            with open(storage_path, 'r') as f:
                storage_data = json.load(f)
                
            # Verify checksum
            encrypted = base64.b64decode(storage_data['encrypted_data'])
            checksum = hashlib.sha256(encrypted).hexdigest()
            
            if checksum != storage_data['checksum']:
                logger.error("Pattern data integrity check failed")
                return None
                
            # Decrypt
            patterns = self.decrypt_pattern_data(
                encrypted,
                storage_data.get('encryption_id'),
                'feature'
            )
            
            return patterns
            
        except Exception as e:
            logger.error(f"Error loading patterns: {e}")
            return None
            
    def rotate_keys(self) -> bool:
        """Rotate encryption keys"""
        try:
            # Generate new keys
            new_keys = {
                'pattern_master_key': Fernet.generate_key(),
                'pattern_model_key': Fernet.generate_key(),
                'pattern_feature_key': Fernet.generate_key(),
                'pattern_result_key': Fernet.generate_key()
            }
            
            # Re-encrypt cached data with new keys
            # (In production, this would re-encrypt all stored data)
            
            # Update keys in keychain
            for key_name, key_value in new_keys.items():
                self.keychain.set_credential(
                    service='auriel_pattern_encryption',
                    account=key_name,
                    password=base64.b64encode(key_value).decode()
                )
                
            # Reload keys
            self._initialize_keys()
            
            self.audit_logger.log_security_event(
                AuditEventType.SECURITY_SETTING_CHANGED,
                {
                    'action': 'keys_rotated',
                    'timestamp': datetime.now(timezone.utc).isoformat()
                }
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error rotating keys: {e}")
            return False
            
    def clear_encrypted_cache(self):
        """Clear in-memory encrypted cache"""
        self.encrypted_cache.clear()
        logger.info("Encrypted cache cleared")