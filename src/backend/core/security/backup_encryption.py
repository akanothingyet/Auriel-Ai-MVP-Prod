"""
Secure Backup and Storage Encryption for Auriel AI
=================================================

Provides encrypted backup solutions with automated rotation,
integrity verification, and secure cloud storage integration.
"""

import os
import gzip
import tarfile
import shutil
import hashlib
import json
import time
import logging
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.backends import default_backend
import base64
import secrets
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


@dataclass
class BackupConfig:
    """Configuration for backup operations"""
    backup_directory: str
    encryption_key: Optional[str] = None
    compression_enabled: bool = True
    retention_days: int = 30
    max_backups: int = 100
    
    # Cloud storage settings
    cloud_enabled: bool = False
    cloud_provider: str = "aws"  # aws, gcp, azure
    cloud_bucket: Optional[str] = None
    cloud_region: Optional[str] = None
    
    # Verification settings
    integrity_check: bool = True
    checksum_algorithm: str = "sha256"


@dataclass
class BackupMetadata:
    """Metadata for backup files"""
    backup_id: str
    timestamp: float
    source_path: str
    backup_path: str
    file_size: int
    compressed_size: Optional[int]
    checksum: str
    encryption_key_id: str
    compression_used: bool
    cloud_location: Optional[str] = None
    verified: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "backup_id": self.backup_id,
            "timestamp": self.timestamp,
            "source_path": self.source_path,
            "backup_path": self.backup_path,
            "file_size": self.file_size,
            "compressed_size": self.compressed_size,
            "checksum": self.checksum,
            "encryption_key_id": self.encryption_key_id,
            "compression_used": self.compression_used,
            "cloud_location": self.cloud_location,
            "verified": self.verified
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BackupMetadata':
        return cls(**data)


class BackupEncryption:
    """Secure backup and encryption system"""
    
    def __init__(self, config: BackupConfig):
        """
        Initialize backup encryption system
        
        Args:
            config: Backup configuration
        """
        self.config = config
        self.backup_dir = Path(config.backup_directory)
        self.metadata_file = self.backup_dir / "backup_metadata.json"
        
        # Create backup directory
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize encryption key
        self.encryption_key = self._get_or_create_encryption_key()
        
        # Load existing metadata
        self.metadata = self._load_metadata()
        
        # Initialize cloud storage if enabled
        self.cloud_client = None
        if config.cloud_enabled:
            self.cloud_client = self._initialize_cloud_storage()
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Get or create encryption key"""
        key_file = self.backup_dir / ".encryption_key"
        
        if self.config.encryption_key:
            # Use provided key
            return base64.b64decode(self.config.encryption_key)
        elif key_file.exists():
            # Load existing key
            with open(key_file, 'rb') as f:
                return f.read()
        else:
            # Generate new key
            key = secrets.token_bytes(32)  # 256-bit key
            
            # Save key securely
            with open(key_file, 'wb') as f:
                f.write(key)
            
            # Set restrictive permissions
            os.chmod(key_file, 0o600)
            
            logger.info("Generated new backup encryption key")
            return key
    
    def _load_metadata(self) -> Dict[str, BackupMetadata]:
        """Load backup metadata"""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r') as f:
                    data = json.load(f)
                
                return {
                    backup_id: BackupMetadata.from_dict(meta)
                    for backup_id, meta in data.items()
                }
            except Exception as e:
                logger.error(f"Failed to load backup metadata: {e}")
        
        return {}
    
    def _save_metadata(self):
        """Save backup metadata"""
        try:
            data = {
                backup_id: meta.to_dict()
                for backup_id, meta in self.metadata.items()
            }
            
            with open(self.metadata_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save backup metadata: {e}")
    
    def _initialize_cloud_storage(self):
        """Initialize cloud storage client"""
        try:
            if self.config.cloud_provider == "aws":
                return boto3.client(
                    's3',
                    region_name=self.config.cloud_region
                )
            # Add other cloud providers as needed
            else:
                logger.warning(f"Unsupported cloud provider: {self.config.cloud_provider}")
                return None
        except Exception as e:
            logger.error(f"Failed to initialize cloud storage: {e}")
            return None
    
    def create_backup(self, 
                     source_path: str,
                     backup_name: Optional[str] = None) -> Optional[BackupMetadata]:
        """
        Create encrypted backup of source path
        
        Args:
            source_path: Path to backup
            backup_name: Optional custom backup name
            
        Returns:
            BackupMetadata if successful, None otherwise
        """
        try:
            source = Path(source_path)
            
            if not source.exists():
                logger.error(f"Source path does not exist: {source_path}")
                return None
            
            # Generate backup ID and paths
            backup_id = self._generate_backup_id(source_path)
            backup_name = backup_name or f"backup_{backup_id}"
            
            timestamp = time.time()
            backup_file = self.backup_dir / f"{backup_name}.tar.gz.enc"
            
            logger.info(f"Creating backup: {source_path} -> {backup_file}")
            
            # Create compressed archive if needed
            if self.config.compression_enabled:
                temp_archive = self.backup_dir / f"temp_{backup_id}.tar.gz"
                self._create_compressed_archive(source, temp_archive)
                source_for_encryption = temp_archive
            else:
                source_for_encryption = source
            
            # Encrypt the file/archive
            encrypted_size = self._encrypt_file(source_for_encryption, backup_file)
            
            # Calculate checksums
            source_checksum = self._calculate_checksum(source_for_encryption)
            backup_checksum = self._calculate_checksum(backup_file)
            
            # Get file sizes
            original_size = self._get_size(source)
            compressed_size = self._get_size(source_for_encryption) if self.config.compression_enabled else None
            
            # Clean up temporary file
            if self.config.compression_enabled and temp_archive.exists():
                temp_archive.unlink()
            
            # Create metadata
            metadata = BackupMetadata(
                backup_id=backup_id,
                timestamp=timestamp,
                source_path=str(source),
                backup_path=str(backup_file),
                file_size=original_size,
                compressed_size=compressed_size,
                checksum=source_checksum,
                encryption_key_id="default",
                compression_used=self.config.compression_enabled
            )
            
            # Upload to cloud if enabled
            if self.config.cloud_enabled and self.cloud_client:
                cloud_location = self._upload_to_cloud(backup_file, backup_name)
                metadata.cloud_location = cloud_location
            
            # Verify backup integrity
            if self.config.integrity_check:
                metadata.verified = self._verify_backup(metadata)
            
            # Store metadata
            self.metadata[backup_id] = metadata
            self._save_metadata()
            
            # Clean up old backups
            self._cleanup_old_backups()
            
            logger.info(f"Backup created successfully: {backup_id}")
            return metadata
            
        except Exception as e:
            logger.error(f"Failed to create backup: {e}")
            return None
    
    def restore_backup(self, 
                      backup_id: str,
                      restore_path: str,
                      verify_integrity: bool = True) -> bool:
        """
        Restore backup to specified path
        
        Args:
            backup_id: ID of backup to restore
            restore_path: Path to restore to
            verify_integrity: Whether to verify backup integrity
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if backup_id not in self.metadata:
                logger.error(f"Backup not found: {backup_id}")
                return False
            
            metadata = self.metadata[backup_id]
            backup_file = Path(metadata.backup_path)
            restore_dest = Path(restore_path)
            
            logger.info(f"Restoring backup: {backup_id} -> {restore_path}")
            
            # Download from cloud if needed
            if metadata.cloud_location and not backup_file.exists():
                if not self._download_from_cloud(metadata.cloud_location, backup_file):
                    logger.error("Failed to download backup from cloud")
                    return False
            
            if not backup_file.exists():
                logger.error(f"Backup file not found: {backup_file}")
                return False
            
            # Verify integrity if requested
            if verify_integrity and not self._verify_backup(metadata):
                logger.error("Backup integrity verification failed")
                return False
            
            # Decrypt the backup
            temp_decrypted = self.backup_dir / f"temp_decrypt_{backup_id}"
            if not self._decrypt_file(backup_file, temp_decrypted):
                logger.error("Failed to decrypt backup")
                return False
            
            try:
                # Extract if compressed
                if metadata.compression_used:
                    with tarfile.open(temp_decrypted, "r:gz") as tar:
                        tar.extractall(path=restore_dest.parent)
                else:
                    # Simple file copy
                    if restore_dest.is_dir():
                        shutil.copytree(temp_decrypted, restore_dest, dirs_exist_ok=True)
                    else:
                        shutil.copy2(temp_decrypted, restore_dest)
                
                logger.info(f"Backup restored successfully: {backup_id}")
                return True
                
            finally:
                # Clean up temporary file
                if temp_decrypted.exists():
                    temp_decrypted.unlink()
            
        except Exception as e:
            logger.error(f"Failed to restore backup: {e}")
            return False
    
    def _create_compressed_archive(self, source_path: Path, archive_path: Path):
        """Create compressed tar.gz archive"""
        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(source_path, arcname=source_path.name)
    
    def _encrypt_file(self, source_path: Path, dest_path: Path) -> int:
        """
        Encrypt file using AES-256-GCM
        
        Returns:
            Size of encrypted file
        """
        # Generate IV
        iv = secrets.token_bytes(12)  # 96-bit IV for GCM
        
        # Create cipher
        cipher = Cipher(
            algorithms.AES(self.encryption_key),
            modes.GCM(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        
        # Encrypt file
        with open(source_path, 'rb') as src, open(dest_path, 'wb') as dst:
            # Write IV at the beginning
            dst.write(iv)
            
            # Encrypt in chunks
            while True:
                chunk = src.read(8192)
                if not chunk:
                    break
                
                encrypted_chunk = encryptor.update(chunk)
                dst.write(encrypted_chunk)
            
            # Finalize and write authentication tag
            encryptor.finalize()
            dst.write(encryptor.tag)
        
        return dest_path.stat().st_size
    
    def _decrypt_file(self, source_path: Path, dest_path: Path) -> bool:
        """
        Decrypt file using AES-256-GCM
        
        Returns:
            True if successful, False otherwise
        """
        try:
            with open(source_path, 'rb') as src:
                # Read IV
                iv = src.read(12)
                
                # Read all remaining data
                encrypted_data = src.read()
                
                # Split data and tag (last 16 bytes)
                ciphertext = encrypted_data[:-16]
                tag = encrypted_data[-16:]
            
            # Create cipher
            cipher = Cipher(
                algorithms.AES(self.encryption_key),
                modes.GCM(iv, tag),
                backend=default_backend()
            )
            decryptor = cipher.decryptor()
            
            # Decrypt
            plaintext = decryptor.update(ciphertext)
            decryptor.finalize()
            
            # Write decrypted data
            with open(dest_path, 'wb') as dst:
                dst.write(plaintext)
            
            return True
            
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            return False
    
    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate file checksum"""
        hash_algo = hashlib.new(self.config.checksum_algorithm)
        
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hash_algo.update(chunk)
        
        return hash_algo.hexdigest()
    
    def _get_size(self, path: Path) -> int:
        """Get size of file or directory"""
        if path.is_file():
            return path.stat().st_size
        elif path.is_dir():
            return sum(f.stat().st_size for f in path.rglob('*') if f.is_file())
        else:
            return 0
    
    def _generate_backup_id(self, source_path: str) -> str:
        """Generate unique backup ID"""
        timestamp = str(time.time())
        source_hash = hashlib.md5(source_path.encode()).hexdigest()[:8]
        return f"{timestamp}_{source_hash}"
    
    def _upload_to_cloud(self, file_path: Path, backup_name: str) -> Optional[str]:
        """Upload backup to cloud storage"""
        if not self.cloud_client or not self.config.cloud_bucket:
            return None
        
        try:
            cloud_key = f"backups/{backup_name}.tar.gz.enc"
            
            if self.config.cloud_provider == "aws":
                self.cloud_client.upload_file(
                    str(file_path),
                    self.config.cloud_bucket,
                    cloud_key
                )
            
            logger.info(f"Uploaded backup to cloud: {cloud_key}")
            return cloud_key
            
        except ClientError as e:
            logger.error(f"Failed to upload to cloud: {e}")
            return None
    
    def _download_from_cloud(self, cloud_key: str, local_path: Path) -> bool:
        """Download backup from cloud storage"""
        if not self.cloud_client or not self.config.cloud_bucket:
            return False
        
        try:
            if self.config.cloud_provider == "aws":
                self.cloud_client.download_file(
                    self.config.cloud_bucket,
                    cloud_key,
                    str(local_path)
                )
            
            logger.info(f"Downloaded backup from cloud: {cloud_key}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to download from cloud: {e}")
            return False
    
    def _verify_backup(self, metadata: BackupMetadata) -> bool:
        """Verify backup integrity"""
        try:
            backup_file = Path(metadata.backup_path)
            
            if not backup_file.exists():
                logger.error(f"Backup file missing: {backup_file}")
                return False
            
            # Decrypt to temporary location for verification
            temp_decrypted = self.backup_dir / f"verify_{metadata.backup_id}"
            
            try:
                if not self._decrypt_file(backup_file, temp_decrypted):
                    return False
                
                # Calculate checksum of decrypted content
                actual_checksum = self._calculate_checksum(temp_decrypted)
                
                # Compare with stored checksum
                if actual_checksum != metadata.checksum:
                    logger.error(f"Checksum mismatch for backup {metadata.backup_id}")
                    return False
                
                logger.info(f"Backup verification successful: {metadata.backup_id}")
                return True
                
            finally:
                # Clean up
                if temp_decrypted.exists():
                    temp_decrypted.unlink()
            
        except Exception as e:
            logger.error(f"Backup verification failed: {e}")
            return False
    
    def _cleanup_old_backups(self):
        """Remove old backups based on retention policy"""
        try:
            current_time = time.time()
            retention_seconds = self.config.retention_days * 86400
            
            backups_to_remove = []
            
            # Check age-based retention
            for backup_id, metadata in self.metadata.items():
                if current_time - metadata.timestamp > retention_seconds:
                    backups_to_remove.append(backup_id)
            
            # Check count-based retention
            if len(self.metadata) > self.config.max_backups:
                # Sort by timestamp (oldest first)
                sorted_backups = sorted(
                    self.metadata.items(),
                    key=lambda x: x[1].timestamp
                )
                
                excess_count = len(self.metadata) - self.config.max_backups
                for backup_id, _ in sorted_backups[:excess_count]:
                    if backup_id not in backups_to_remove:
                        backups_to_remove.append(backup_id)
            
            # Remove old backups
            for backup_id in backups_to_remove:
                self._remove_backup(backup_id)
            
            if backups_to_remove:
                logger.info(f"Cleaned up {len(backups_to_remove)} old backups")
                
        except Exception as e:
            logger.error(f"Failed to cleanup old backups: {e}")
    
    def _remove_backup(self, backup_id: str):
        """Remove a specific backup"""
        try:
            if backup_id not in self.metadata:
                return
            
            metadata = self.metadata[backup_id]
            
            # Remove local file
            backup_file = Path(metadata.backup_path)
            if backup_file.exists():
                backup_file.unlink()
            
            # Remove from cloud if exists
            if metadata.cloud_location and self.cloud_client:
                try:
                    if self.config.cloud_provider == "aws":
                        self.cloud_client.delete_object(
                            Bucket=self.config.cloud_bucket,
                            Key=metadata.cloud_location
                        )
                except ClientError as e:
                    logger.warning(f"Failed to delete cloud backup: {e}")
            
            # Remove from metadata
            del self.metadata[backup_id]
            self._save_metadata()
            
            logger.info(f"Removed backup: {backup_id}")
            
        except Exception as e:
            logger.error(f"Failed to remove backup {backup_id}: {e}")
    
    def list_backups(self) -> List[Dict[str, Any]]:
        """List all available backups"""
        backups = []
        
        for backup_id, metadata in sorted(
            self.metadata.items(),
            key=lambda x: x[1].timestamp,
            reverse=True
        ):
            backup_info = metadata.to_dict()
            backup_info["age_days"] = (time.time() - metadata.timestamp) / 86400
            backup_info["formatted_timestamp"] = datetime.fromtimestamp(
                metadata.timestamp
            ).strftime("%Y-%m-%d %H:%M:%S")
            
            backups.append(backup_info)
        
        return backups
    
    def get_backup_info(self, backup_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific backup"""
        if backup_id not in self.metadata:
            return None
        
        metadata = self.metadata[backup_id]
        info = metadata.to_dict()
        
        # Add computed fields
        info["age_days"] = (time.time() - metadata.timestamp) / 86400
        info["formatted_timestamp"] = datetime.fromtimestamp(
            metadata.timestamp
        ).strftime("%Y-%m-%d %H:%M:%S")
        
        # Check file existence
        backup_file = Path(metadata.backup_path)
        info["local_exists"] = backup_file.exists()
        
        if info["local_exists"]:
            info["current_size"] = backup_file.stat().st_size
        
        return info
    
    def verify_all_backups(self) -> Dict[str, bool]:
        """Verify integrity of all backups"""
        results = {}
        
        for backup_id, metadata in self.metadata.items():
            logger.info(f"Verifying backup: {backup_id}")
            results[backup_id] = self._verify_backup(metadata)
        
        return results
    
    def rotate_encryption_key(self) -> bool:
        """
        Rotate encryption key and re-encrypt all backups
        
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info("Starting encryption key rotation")
            
            # Generate new key
            new_key = secrets.token_bytes(32)
            old_key = self.encryption_key
            
            # Re-encrypt all backups
            for backup_id, metadata in self.metadata.items():
                backup_file = Path(metadata.backup_path)
                
                if not backup_file.exists():
                    logger.warning(f"Backup file missing during rotation: {backup_file}")
                    continue
                
                # Decrypt with old key
                temp_decrypted = self.backup_dir / f"temp_rotate_{backup_id}"
                
                # Temporarily use old key for decryption
                self.encryption_key = old_key
                if not self._decrypt_file(backup_file, temp_decrypted):
                    logger.error(f"Failed to decrypt backup during rotation: {backup_id}")
                    continue
                
                # Encrypt with new key
                self.encryption_key = new_key
                temp_encrypted = self.backup_dir / f"temp_new_{backup_id}"
                self._encrypt_file(temp_decrypted, temp_encrypted)
                
                # Replace old backup
                backup_file.unlink()
                temp_encrypted.rename(backup_file)
                temp_decrypted.unlink()
                
                logger.info(f"Re-encrypted backup: {backup_id}")
            
            # Save new key
            key_file = self.backup_dir / ".encryption_key"
            with open(key_file, 'wb') as f:
                f.write(new_key)
            
            self.encryption_key = new_key
            
            logger.info("Encryption key rotation completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Encryption key rotation failed: {e}")
            # Restore old key
            self.encryption_key = old_key
            return False