"""
Credential Manager that automatically selects the best backend.
"""

import logging
from typing import Optional, Type
from .interface import CredentialInterface
from .file_storage import FileStorageBackend
from ..platform.detector import PlatformDetector
from ..platform.capabilities import PlatformCapabilities


logger = logging.getLogger(__name__)


class CredentialManager:
    """Manages credential backend selection and operations."""
    
    def __init__(self, prefer_system: bool = True, storage_path: Optional[str] = None):
        """Initialize credential manager."""
        self.detector = PlatformDetector()
        self.capabilities = PlatformCapabilities()
        self.prefer_system = prefer_system
        self.storage_path = storage_path
        self._backend: Optional[CredentialInterface] = None
        self._backend_name: Optional[str] = None
    
    def get_backend(self) -> CredentialInterface:
        """Get the appropriate credential backend for the current platform."""
        if self._backend is not None:
            return self._backend
        
        # Determine which backend to use
        backend_class, backend_name = self._select_backend_class()
        
        # Create and initialize backend
        try:
            if backend_class == FileStorageBackend and self.storage_path:
                self._backend = backend_class(self.storage_path)
            else:
                self._backend = backend_class()
            
            self._backend.initialize()
            self._backend_name = backend_name
            
            logger.info(f"Initialized {backend_name} credential backend")
            
        except Exception as e:
            logger.warning(f"Failed to initialize {backend_name} backend: {e}")
            
            # Fall back to file storage
            if backend_class != FileStorageBackend:
                logger.info("Falling back to file-based credential storage")
                self._backend_name = "file"
                self._backend = FileStorageBackend(self.storage_path)
                self._backend.initialize()
        
        return self._backend
    
    def _select_backend_class(self) -> tuple[Type[CredentialInterface], str]:
        """Select the appropriate backend class based on platform and availability."""
        # Check if user wants file storage only
        if not self.prefer_system:
            return FileStorageBackend, "file"
        
        # Check platform capabilities
        credential_backend = self.capabilities.get_credential_backend()
        
        if credential_backend == "keychain" and self.detector.is_macos:
            # Try Keychain on macOS
            try:
                from .keychain import KeychainBackend
                return KeychainBackend, "keychain"
            except ImportError:
                logger.warning("Keychain backend not available")
        
        elif credential_backend == "credential_manager" and self.detector.is_windows:
            # Try Credential Manager on Windows
            try:
                from .credential_manager import CredentialManagerBackend
                return CredentialManagerBackend, "credential_manager"
            except ImportError:
                logger.warning("Credential Manager backend not available")
        
        # Default to file storage
        return FileStorageBackend, "file"
    
    def shutdown(self) -> None:
        """Shutdown the current backend."""
        if self._backend:
            self._backend.shutdown()
            self._backend = None
            self._backend_name = None
    
    def get_backend_name(self) -> Optional[str]:
        """Get the name of the current backend."""
        return self._backend_name
    
    def is_system_backend(self) -> bool:
        """Check if using system credential storage."""
        return self._backend_name in ["keychain", "credential_manager"]
    
    def is_encrypted(self) -> bool:
        """Check if credentials are encrypted."""
        # All backends provide encryption
        return True
    
    def migrate_credentials(self, from_backend: CredentialInterface, 
                          to_backend: Optional[CredentialInterface] = None) -> int:
        """Migrate credentials between backends."""
        if to_backend is None:
            to_backend = self.get_backend()
        
        # Get all credentials from source
        credentials = from_backend.list_credentials()
        
        # Store in destination
        migrated = 0
        for credential in credentials:
            try:
                to_backend.store_credential(credential)
                migrated += 1
            except Exception as e:
                logger.error(f"Failed to migrate credential {credential.service}: {e}")
        
        return migrated
    
    def get_info(self) -> dict:
        """Get information about the current credential setup."""
        backend = self.get_backend()
        
        info = {
            'backend': self._backend_name,
            'initialized': backend._initialized,
            'is_system': self.is_system_backend(),
            'is_encrypted': self.is_encrypted(),
            'credential_count': len(backend.list_credentials())
        }
        
        return info
    
    def __enter__(self):
        """Context manager entry."""
        self.get_backend()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.shutdown()