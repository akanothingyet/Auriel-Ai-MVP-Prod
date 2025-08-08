"""
Unified credential storage interface.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional
from datetime import datetime


@dataclass
class Credential:
    """Represents a stored credential."""
    service: str
    username: str
    password: Optional[str] = None
    api_key: Optional[str] = None
    metadata: Optional[Dict[str, str]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def __post_init__(self):
        """Validate credential fields and set defaults."""
        # Validation
        if not self.service or not isinstance(self.service, str):
            raise ValueError("Service name must be a non-empty string")
        if not self.username or not isinstance(self.username, str):
            raise ValueError("Username must be a non-empty string")
        
        # Sanitize service and username to prevent injection
        self.service = self.service.strip()[:256]  # Limit length
        self.username = self.username.strip()[:256]  # Limit length
        
        # Set defaults
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = self.created_at
        if self.metadata is None:
            self.metadata = {}


class CredentialInterface(ABC):
    """Abstract base class for credential storage backends."""
    
    def __init__(self):
        """Initialize credential backend."""
        self._initialized = False
    
    @abstractmethod
    def initialize(self) -> None:
        """Initialize the credential backend."""
        pass
    
    @abstractmethod
    def shutdown(self) -> None:
        """Shutdown the credential backend."""
        pass
    
    @abstractmethod
    def store_credential(self, credential: Credential) -> None:
        """Store a credential securely."""
        pass
    
    @abstractmethod
    def retrieve_credential(self, service: str, username: Optional[str] = None) -> Optional[Credential]:
        """Retrieve a credential by service and optionally username."""
        pass
    
    @abstractmethod
    def delete_credential(self, service: str, username: Optional[str] = None) -> bool:
        """Delete a credential. Returns True if deleted, False if not found."""
        pass
    
    @abstractmethod
    def list_credentials(self, service: Optional[str] = None) -> List[Credential]:
        """List all credentials, optionally filtered by service."""
        pass
    
    @abstractmethod
    def update_credential(self, credential: Credential) -> bool:
        """Update an existing credential. Returns True if updated, False if not found."""
        pass
    
    @abstractmethod
    def exists(self, service: str, username: Optional[str] = None) -> bool:
        """Check if a credential exists."""
        pass
    
    @abstractmethod
    def clear_all(self) -> int:
        """Clear all stored credentials. Returns number of credentials deleted."""
        pass
    
    # Convenience methods
    def store_password(self, service: str, username: str, password: str, 
                      metadata: Optional[Dict[str, str]] = None) -> None:
        """Store a username/password credential."""
        credential = Credential(
            service=service,
            username=username,
            password=password,
            metadata=metadata
        )
        self.store_credential(credential)
    
    def store_api_key(self, service: str, api_key: str, 
                     metadata: Optional[Dict[str, str]] = None) -> None:
        """Store an API key credential."""
        credential = Credential(
            service=service,
            username="api_key",
            api_key=api_key,
            metadata=metadata
        )
        self.store_credential(credential)
    
    def get_password(self, service: str, username: str) -> Optional[str]:
        """Get a password for a service and username."""
        credential = self.retrieve_credential(service, username)
        return credential.password if credential else None
    
    def get_api_key(self, service: str) -> Optional[str]:
        """Get an API key for a service."""
        credential = self.retrieve_credential(service, "api_key")
        return credential.api_key if credential else None
    
    def __enter__(self):
        """Context manager entry."""
        if not self._initialized:
            self.initialize()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.shutdown()