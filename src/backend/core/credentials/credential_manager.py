"""
Windows Credential Manager backend.
Uses Windows Credential Manager for secure credential storage.
"""

import json
import ctypes
import ctypes.wintypes
from typing import Dict, List, Optional
from datetime import datetime
from .interface import CredentialInterface, Credential
from ..platform.imports import import_manager


# Windows API constants
CRED_TYPE_GENERIC = 0x1
CRED_PERSIST_LOCAL_MACHINE = 0x2
CRED_PERSIST_ENTERPRISE = 0x3


class CREDENTIAL_ATTRIBUTE(ctypes.Structure):
    _fields_ = [
        ('Keyword', ctypes.c_wchar_p),
        ('Flags', ctypes.wintypes.DWORD),
        ('ValueSize', ctypes.wintypes.DWORD),
        ('Value', ctypes.POINTER(ctypes.c_byte))
    ]


class CREDENTIAL(ctypes.Structure):
    _fields_ = [
        ('Flags', ctypes.wintypes.DWORD),
        ('Type', ctypes.wintypes.DWORD),
        ('TargetName', ctypes.c_wchar_p),
        ('Comment', ctypes.c_wchar_p),
        ('LastWritten', ctypes.wintypes.FILETIME),
        ('CredentialBlobSize', ctypes.wintypes.DWORD),
        ('CredentialBlob', ctypes.POINTER(ctypes.c_byte)),
        ('Persist', ctypes.wintypes.DWORD),
        ('AttributeCount', ctypes.wintypes.DWORD),
        ('Attributes', ctypes.POINTER(CREDENTIAL_ATTRIBUTE)),
        ('TargetAlias', ctypes.c_wchar_p),
        ('UserName', ctypes.c_wchar_p)
    ]


class CredentialManagerBackend(CredentialInterface):
    """Windows Credential Manager implementation."""
    
    TARGET_PREFIX = "AurielAI"
    
    def __init__(self):
        """Initialize Credential Manager backend."""
        super().__init__()
        self._keyring = None
        self._advapi32 = None
    
    def initialize(self) -> None:
        """Initialize Credential Manager access."""
        try:
            # Try to use keyring library if available
            self._keyring = import_manager.import_optional('keyring', 'Credential Manager support')
            self._initialized = True
        except ImportError:
            # Fall back to direct Windows API
            self._keyring = None
            try:
                self._advapi32 = ctypes.windll.advapi32
                self._initialized = True
            except:
                self._initialized = False
    
    def shutdown(self) -> None:
        """Shutdown Credential Manager backend."""
        self._initialized = False
    
    def _get_target_name(self, service: str, username: Optional[str] = None) -> str:
        """Get the target name for credential storage."""
        if username:
            return f"{self.TARGET_PREFIX}:{service}:{username}"
        return f"{self.TARGET_PREFIX}:{service}"
    
    def store_credential(self, credential: Credential) -> None:
        """Store credential in Windows Credential Manager."""
        target_name = self._get_target_name(credential.service, credential.username)
        
        # Prepare value to store
        value_dict = {
            'password': credential.password,
            'api_key': credential.api_key,
            'metadata': credential.metadata,
            'created_at': credential.created_at.isoformat() if credential.created_at else None,
            'updated_at': datetime.now().isoformat()
        }
        value = json.dumps(value_dict)
        
        if self._keyring:
            # Use keyring library
            self._keyring.set_password(target_name, credential.username, value)
        elif self._advapi32:
            # Use Windows API directly
            self._store_with_api(target_name, credential.username, value)
        else:
            raise RuntimeError("Credential Manager not available")
    
    def _store_with_api(self, target_name: str, username: str, value: str) -> None:
        """Store credential using Windows API."""
        cred = CREDENTIAL()
        cred.Type = CRED_TYPE_GENERIC
        cred.TargetName = target_name
        cred.UserName = username
        cred.Comment = "Auriel AI Credential"
        cred.CredentialBlob = ctypes.cast(
            ctypes.create_string_buffer(value.encode('utf-8')),
            ctypes.POINTER(ctypes.c_byte)
        )
        cred.CredentialBlobSize = len(value)
        cred.Persist = CRED_PERSIST_LOCAL_MACHINE
        cred.AttributeCount = 0
        cred.Attributes = None
        
        success = self._advapi32.CredWriteW(
            ctypes.byref(cred),
            0  # Flags
        )
        
        if not success:
            error = ctypes.get_last_error()
            raise RuntimeError(f"Failed to store credential: Error {error}")
    
    def retrieve_credential(self, service: str, username: Optional[str] = None) -> Optional[Credential]:
        """Retrieve credential from Windows Credential Manager."""
        if username:
            # Specific credential
            target_name = self._get_target_name(service, username)
            
            if self._keyring:
                value = self._keyring.get_password(target_name, username)
                if value:
                    return self._parse_credential(service, username, value)
            elif self._advapi32:
                return self._retrieve_with_api(target_name, service, username)
        else:
            # Find any credential for the service
            credentials = self.list_credentials(service)
            return credentials[0] if credentials else None
        
        return None
    
    def _retrieve_with_api(self, target_name: str, service: str, username: str) -> Optional[Credential]:
        """Retrieve credential using Windows API."""
        pcred = ctypes.POINTER(CREDENTIAL)()
        
        success = self._advapi32.CredReadW(
            target_name,
            CRED_TYPE_GENERIC,
            0,  # Flags
            ctypes.byref(pcred)
        )
        
        if success and pcred:
            try:
                cred = pcred.contents
                # Extract credential blob
                blob_size = cred.CredentialBlobSize
                blob_data = ctypes.string_at(cred.CredentialBlob, blob_size)
                value = blob_data.decode('utf-8')
                
                result = self._parse_credential(service, username, value)
                
                # Free the credential
                self._advapi32.CredFree(pcred)
                
                return result
            except:
                if pcred:
                    self._advapi32.CredFree(pcred)
                return None
        
        return None
    
    def _parse_credential(self, service: str, username: str, value: str) -> Credential:
        """Parse stored credential value."""
        try:
            value_dict = json.loads(value)
            return Credential(
                service=service,
                username=username,
                password=value_dict.get('password'),
                api_key=value_dict.get('api_key'),
                metadata=value_dict.get('metadata', {}),
                created_at=datetime.fromisoformat(value_dict['created_at']) if value_dict.get('created_at') else None,
                updated_at=datetime.fromisoformat(value_dict['updated_at']) if value_dict.get('updated_at') else None
            )
        except (json.JSONDecodeError, KeyError):
            # Handle old format or plain passwords
            return Credential(
                service=service,
                username=username,
                password=value
            )
    
    def delete_credential(self, service: str, username: Optional[str] = None) -> bool:
        """Delete credential from Windows Credential Manager."""
        if username:
            target_name = self._get_target_name(service, username)
            
            if self._keyring:
                try:
                    self._keyring.delete_password(target_name, username)
                    return True
                except:
                    return False
            elif self._advapi32:
                return self._delete_with_api(target_name)
        else:
            # Delete all credentials for the service
            credentials = self.list_credentials(service)
            deleted = 0
            for cred in credentials:
                if self.delete_credential(cred.service, cred.username):
                    deleted += 1
            return deleted > 0
        
        return False
    
    def _delete_with_api(self, target_name: str) -> bool:
        """Delete credential using Windows API."""
        success = self._advapi32.CredDeleteW(
            target_name,
            CRED_TYPE_GENERIC,
            0  # Flags
        )
        return bool(success)
    
    def list_credentials(self, service: Optional[str] = None) -> List[Credential]:
        """List credentials from Windows Credential Manager."""
        credentials = []
        
        if self._advapi32:
            # Use CredEnumerate to list credentials
            count = ctypes.wintypes.DWORD()
            pcreds = ctypes.POINTER(ctypes.POINTER(CREDENTIAL))()
            
            filter_str = f"{self.TARGET_PREFIX}:*"
            success = self._advapi32.CredEnumerateW(
                filter_str,
                0,  # Flags
                ctypes.byref(count),
                ctypes.byref(pcreds)
            )
            
            if success and pcreds:
                try:
                    for i in range(count.value):
                        cred = pcreds[i].contents
                        target = cred.TargetName
                        
                        # Parse target name
                        if target.startswith(self.TARGET_PREFIX):
                            parts = target.split(':', 2)
                            if len(parts) >= 2:
                                cred_service = parts[1]
                                cred_username = parts[2] if len(parts) > 2 else cred.UserName
                                
                                # Filter by service if specified
                                if service is None or cred_service == service:
                                    # Retrieve full credential
                                    retrieved = self.retrieve_credential(cred_service, cred_username)
                                    if retrieved:
                                        credentials.append(retrieved)
                finally:
                    # Free the credential array
                    self._advapi32.CredFree(pcreds)
        
        return credentials
    
    def update_credential(self, credential: Credential) -> bool:
        """Update existing credential."""
        if self.exists(credential.service, credential.username):
            credential.updated_at = datetime.now()
            self.store_credential(credential)
            return True
        return False
    
    def exists(self, service: str, username: Optional[str] = None) -> bool:
        """Check if credential exists."""
        return self.retrieve_credential(service, username) is not None
    
    def clear_all(self) -> int:
        """Clear all Auriel AI credentials."""
        credentials = self.list_credentials()
        count = 0
        
        for cred in credentials:
            if self.delete_credential(cred.service, cred.username):
                count += 1
        
        return count