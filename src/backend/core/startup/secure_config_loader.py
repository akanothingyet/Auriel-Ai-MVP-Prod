"""
Secure Configuration Loader with Encryption Support
Provides secure loading, validation, and encryption of configuration files
"""

import os
import json
import yaml
import hashlib
import secrets
from pathlib import Path
from typing import Dict, Any, Optional, Union, List
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    """Base exception for configuration errors"""
    pass


class ConfigurationSecurityError(ConfigurationError):
    """Security-related configuration error"""
    pass


class SecureConfigLoader:
    """
    Secure configuration loader with encryption, validation, and integrity checking
    """
    
    def __init__(self, config_dir: Path, key_file: Optional[Path] = None):
        """
        Initialize secure config loader
        
        Args:
            config_dir: Directory containing configuration files
            key_file: Optional path to encryption key file
        """
        self.config_dir = Path(config_dir)
        self.key_file = key_file or self.config_dir / ".config_key"
        self._encryption_key = None
        self._config_cache = {}
        self._integrity_cache = {}
        self._last_validation = {}
        
        # Security configuration
        self.max_config_size = 10 * 1024 * 1024  # 10MB max
        self.allowed_extensions = {'.json', '.yaml', '.yml', '.enc'}
        self.validation_interval = timedelta(minutes=5)
        
        # Initialize encryption
        self._init_encryption()
    
    def _init_encryption(self):
        """Initialize encryption key"""
        if self.key_file.exists():
            # Load existing key
            try:
                with open(self.key_file, 'rb') as f:
                    key_data = f.read()
                self._encryption_key = base64.urlsafe_b64decode(key_data)
                # Validate key
                Fernet(self._encryption_key)
            except Exception as e:
                logger.error(f"Failed to load encryption key: {e}")
                raise ConfigurationSecurityError("Invalid encryption key")
        else:
            # Generate new key
            self._generate_encryption_key()
    
    def _generate_encryption_key(self):
        """Generate and save a new encryption key"""
        # Generate key using PBKDF2
        password = secrets.token_bytes(32)
        salt = secrets.token_bytes(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password))
        
        # Save key with restricted permissions
        self.key_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.key_file, 'wb') as f:
            f.write(key)
        
        # Set restrictive permissions (owner read/write only)
        os.chmod(self.key_file, 0o600)
        
        self._encryption_key = base64.urlsafe_b64decode(key)
        logger.info("Generated new encryption key")
    
    def _validate_path(self, config_path: Path) -> Path:
        """
        Validate configuration file path for security
        
        Args:
            config_path: Path to validate
            
        Returns:
            Validated absolute path
            
        Raises:
            ConfigurationSecurityError: If path is invalid or insecure
        """
        # Resolve to absolute path
        abs_path = config_path.resolve()
        
        # Check if path is within config directory
        try:
            abs_path.relative_to(self.config_dir.resolve())
        except ValueError:
            raise ConfigurationSecurityError(
                f"Path {config_path} is outside configuration directory"
            )
        
        # Check extension
        if abs_path.suffix not in self.allowed_extensions:
            raise ConfigurationSecurityError(
                f"File extension {abs_path.suffix} not allowed"
            )
        
        # Check file size
        if abs_path.exists() and abs_path.stat().st_size > self.max_config_size:
            raise ConfigurationSecurityError(
                f"Configuration file exceeds maximum size of {self.max_config_size} bytes"
            )
        
        return abs_path
    
    def _calculate_integrity_hash(self, data: Union[str, bytes]) -> str:
        """Calculate SHA-256 hash for integrity checking"""
        if isinstance(data, str):
            data = data.encode('utf-8')
        return hashlib.sha256(data).hexdigest()
    
    def _validate_config_schema(self, config: Dict[str, Any], schema: Optional[Dict] = None):
        """
        Validate configuration against schema
        
        Args:
            config: Configuration dictionary
            schema: Optional schema dictionary
        """
        # Basic validation - ensure it's a dictionary
        if not isinstance(config, dict):
            raise ConfigurationError("Configuration must be a dictionary")
        
        # Check for suspicious keys
        suspicious_patterns = [
            '__', 'eval', 'exec', 'compile', 'globals', 'locals',
            'import', 'file', 'open', 'input', 'raw_input'
        ]
        
        def check_keys(obj, path=""):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if not isinstance(key, str):
                        raise ConfigurationSecurityError(
                            f"Non-string key found at {path}: {key}"
                        )
                    
                    # Check for suspicious patterns
                    key_lower = key.lower()
                    for pattern in suspicious_patterns:
                        if pattern in key_lower:
                            raise ConfigurationSecurityError(
                                f"Suspicious key pattern '{pattern}' found in '{key}' at {path}"
                            )
                    
                    # Recursive check
                    check_keys(value, f"{path}.{key}" if path else key)
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    check_keys(item, f"{path}[{i}]")
        
        check_keys(config)
        
        # Apply schema validation if provided
        if schema:
            self._validate_against_schema(config, schema)
    
    def _validate_against_schema(self, config: Dict, schema: Dict):
        """Validate configuration against a schema"""
        # This is a simplified schema validation
        # In production, use jsonschema or similar library
        required_fields = schema.get('required', [])
        for field in required_fields:
            if field not in config:
                raise ConfigurationError(f"Required field '{field}' missing")
    
    def _sanitize_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize configuration values
        
        Args:
            config: Configuration dictionary
            
        Returns:
            Sanitized configuration
        """
        def sanitize_value(value):
            if isinstance(value, str):
                # Remove potentially dangerous characters
                value = value.strip()
                # Remove null bytes
                value = value.replace('\x00', '')
                # Limit string length
                max_length = 1000
                if len(value) > max_length:
                    value = value[:max_length]
            elif isinstance(value, dict):
                return {k: sanitize_value(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [sanitize_value(item) for item in value]
            
            return value
        
        return {key: sanitize_value(value) for key, value in config.items()}
    
    def encrypt_config(self, config: Dict[str, Any]) -> bytes:
        """
        Encrypt configuration data
        
        Args:
            config: Configuration dictionary
            
        Returns:
            Encrypted configuration bytes
        """
        # Serialize configuration
        config_json = json.dumps(config, sort_keys=True)
        
        # Encrypt
        fernet = Fernet(self._encryption_key)
        encrypted = fernet.encrypt(config_json.encode('utf-8'))
        
        return encrypted
    
    def decrypt_config(self, encrypted_data: bytes) -> Dict[str, Any]:
        """
        Decrypt configuration data
        
        Args:
            encrypted_data: Encrypted configuration bytes
            
        Returns:
            Decrypted configuration dictionary
        """
        try:
            fernet = Fernet(self._encryption_key)
            decrypted = fernet.decrypt(encrypted_data)
            config = json.loads(decrypted.decode('utf-8'))
            return config
        except Exception as e:
            logger.error(f"Failed to decrypt configuration: {e}")
            raise ConfigurationSecurityError("Failed to decrypt configuration")
    
    def load_config(
        self, 
        filename: str, 
        encrypted: bool = False,
        schema: Optional[Dict] = None,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Load and validate configuration file
        
        Args:
            filename: Configuration filename
            encrypted: Whether the file is encrypted
            schema: Optional schema for validation
            use_cache: Whether to use cached configuration
            
        Returns:
            Configuration dictionary
        """
        # Validate path
        config_path = self._validate_path(self.config_dir / filename)
        
        # Check cache
        cache_key = str(config_path)
        if use_cache and cache_key in self._config_cache:
            # Validate cache integrity
            last_check = self._last_validation.get(cache_key, datetime.min)
            if datetime.now() - last_check < self.validation_interval:
                return self._config_cache[cache_key]
        
        # Load file
        try:
            with open(config_path, 'rb' if encrypted else 'r') as f:
                if encrypted:
                    # Decrypt configuration
                    encrypted_data = f.read()
                    config = self.decrypt_config(encrypted_data)
                else:
                    # Load based on extension
                    if config_path.suffix in ['.yaml', '.yml']:
                        config = yaml.safe_load(f)
                    else:
                        content = f.read()
                        config = json.loads(content)
            
            # Validate configuration
            self._validate_config_schema(config, schema)
            
            # Sanitize configuration
            config = self._sanitize_config(config)
            
            # Calculate integrity hash
            config_str = json.dumps(config, sort_keys=True)
            integrity_hash = self._calculate_integrity_hash(config_str)
            
            # Update cache
            self._config_cache[cache_key] = config
            self._integrity_cache[cache_key] = integrity_hash
            self._last_validation[cache_key] = datetime.now()
            
            logger.info(f"Loaded configuration from {filename}")
            return config
            
        except Exception as e:
            logger.error(f"Failed to load configuration {filename}: {e}")
            raise ConfigurationError(f"Failed to load configuration: {e}")
    
    def save_config(
        self,
        config: Dict[str, Any],
        filename: str,
        encrypt: bool = False,
        schema: Optional[Dict] = None
    ):
        """
        Save configuration file with validation
        
        Args:
            config: Configuration dictionary
            filename: Output filename
            encrypt: Whether to encrypt the file
            schema: Optional schema for validation
        """
        # Validate configuration
        self._validate_config_schema(config, schema)
        
        # Sanitize configuration
        config = self._sanitize_config(config)
        
        # Validate output path
        config_path = self._validate_path(self.config_dir / filename)
        
        # Create parent directory if needed
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            if encrypt:
                # Encrypt and save
                encrypted_data = self.encrypt_config(config)
                with open(config_path, 'wb') as f:
                    f.write(encrypted_data)
            else:
                # Save based on extension
                with open(config_path, 'w') as f:
                    if config_path.suffix in ['.yaml', '.yml']:
                        yaml.safe_dump(config, f, default_flow_style=False)
                    else:
                        json.dump(config, f, indent=2)
            
            # Set restrictive permissions
            os.chmod(config_path, 0o600)
            
            # Update cache
            cache_key = str(config_path)
            self._config_cache[cache_key] = config
            self._last_validation[cache_key] = datetime.now()
            
            logger.info(f"Saved configuration to {filename}")
            
        except Exception as e:
            logger.error(f"Failed to save configuration {filename}: {e}")
            raise ConfigurationError(f"Failed to save configuration: {e}")
    
    def verify_integrity(self, filename: str) -> bool:
        """
        Verify configuration file integrity
        
        Args:
            filename: Configuration filename
            
        Returns:
            True if integrity check passes
        """
        try:
            # Load configuration
            config = self.load_config(filename, use_cache=False)
            
            # Calculate current hash
            config_str = json.dumps(config, sort_keys=True)
            current_hash = self._calculate_integrity_hash(config_str)
            
            # Compare with cached hash
            cache_key = str(self.config_dir / filename)
            cached_hash = self._integrity_cache.get(cache_key)
            
            if cached_hash and cached_hash != current_hash:
                logger.warning(f"Integrity check failed for {filename}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Integrity verification failed for {filename}: {e}")
            return False
    
    def rotate_encryption_key(self, backup_dir: Optional[Path] = None):
        """
        Rotate encryption key and re-encrypt all encrypted files
        
        Args:
            backup_dir: Optional directory for backing up old encrypted files
        """
        logger.info("Starting encryption key rotation")
        
        # Backup old key
        old_key = self._encryption_key
        
        # Generate new key
        self._generate_encryption_key()
        new_key = self._encryption_key
        
        # Find all encrypted files
        encrypted_files = list(self.config_dir.glob("**/*.enc"))
        
        for enc_file in encrypted_files:
            try:
                # Decrypt with old key
                self._encryption_key = old_key
                with open(enc_file, 'rb') as f:
                    encrypted_data = f.read()
                config = self.decrypt_config(encrypted_data)
                
                # Backup if requested
                if backup_dir:
                    backup_path = backup_dir / enc_file.relative_to(self.config_dir)
                    backup_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(backup_path, 'wb') as f:
                        f.write(encrypted_data)
                
                # Re-encrypt with new key
                self._encryption_key = new_key
                encrypted_data = self.encrypt_config(config)
                
                # Save
                with open(enc_file, 'wb') as f:
                    f.write(encrypted_data)
                
                logger.info(f"Re-encrypted {enc_file}")
                
            except Exception as e:
                logger.error(f"Failed to rotate key for {enc_file}: {e}")
                # Restore old key on failure
                self._encryption_key = old_key
                raise ConfigurationSecurityError(f"Key rotation failed: {e}")
        
        logger.info("Encryption key rotation completed")
    
    def clear_cache(self):
        """Clear all cached configurations"""
        self._config_cache.clear()
        self._integrity_cache.clear()
        self._last_validation.clear()
        logger.info("Configuration cache cleared")