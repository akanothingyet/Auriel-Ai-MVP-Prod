"""
macOS Keychain credential backend.
Uses the macOS Keychain for secure credential storage.
"""

import json
import subprocess
from typing import Dict, List, Optional
from datetime import datetime
from .interface import CredentialInterface, Credential
from ..platform.imports import import_manager


class KeychainBackend(CredentialInterface):
    """macOS Keychain implementation for credential storage."""
    
    SERVICE_PREFIX = "com.auriel-ai"
    
    def __init__(self):
        """Initialize Keychain backend."""
        super().__init__()
        self._keyring = None
    
    def initialize(self) -> None:
        """Initialize Keychain access."""
        try:
            # Try to use keyring library if available
            self._keyring = import_manager.import_optional('keyring', 'Keychain support')
            self._initialized = True
        except ImportError:
            # Fall back to using security command directly
            self._keyring = None
            self._initialized = True
    
    def shutdown(self) -> None:
        """Shutdown Keychain backend."""
        self._initialized = False
    
    def _get_service_name(self, service: str) -> str:
        """Get the full service name with prefix."""
        return f"{self.SERVICE_PREFIX}.{service}"
    
    def _run_security_command(self, args: List[str]) -> subprocess.CompletedProcess:
        """Run the macOS security command."""
        return subprocess.run(
            ['security'] + args,
            capture_output=True,
            text=True,
            check=False
        )
    
    def store_credential(self, credential: Credential) -> None:
        """Store credential in Keychain."""
        service_name = self._get_service_name(credential.service)
        
        # Prepare value to store (combine password and metadata)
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
            self._keyring.set_password(service_name, credential.username, value)
        else:
            # Use security command
            # First delete existing if any
            self._run_security_command([
                'delete-generic-password',
                '-s', service_name,
                '-a', credential.username
            ])
            
            # Add new password
            result = self._run_security_command([
                'add-generic-password',
                '-s', service_name,
                '-a', credential.username,
                '-w', value,
                '-U'  # Update if exists
            ])
            
            if result.returncode != 0:
                raise RuntimeError(f"Failed to store credential: {result.stderr}")
    
    def retrieve_credential(self, service: str, username: Optional[str] = None) -> Optional[Credential]:
        """Retrieve credential from Keychain."""
        service_name = self._get_service_name(service)
        
        if self._keyring:
            # Use keyring library
            if username:
                value = self._keyring.get_password(service_name, username)
                if value:
                    return self._parse_credential(service, username, value)
            else:
                # keyring doesn't support listing, use security command
                return self._retrieve_with_security_command(service, username)
        else:
            return self._retrieve_with_security_command(service, username)
    
    def _retrieve_with_security_command(self, service: str, username: Optional[str]) -> Optional[Credential]:
        """Retrieve using security command."""
        service_name = self._get_service_name(service)
        
        args = [
            'find-generic-password',
            '-s', service_name
        ]
        
        if username:
            args.extend(['-a', username])
        
        args.append('-w')  # Only output password
        
        result = self._run_security_command(args)
        
        if result.returncode == 0 and result.stdout:
            # Get account name if not provided
            if not username:
                # Run again without -w to get full output
                result_full = self._run_security_command(args[:-1])
                for line in result_full.stdout.split('\n'):
                    if '"acct"' in line:
                        username = line.split('"')[3]
                        break
            
            return self._parse_credential(service, username or "unknown", result.stdout.strip())
        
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
        """Delete credential from Keychain."""
        service_name = self._get_service_name(service)
        
        if self._keyring and username:
            # Use keyring library
            try:
                self._keyring.delete_password(service_name, username)
                return True
            except Exception:
                return False
        else:
            # Use security command
            args = [
                'delete-generic-password',
                '-s', service_name
            ]
            
            if username:
                args.extend(['-a', username])
            
            result = self._run_security_command(args)
            return result.returncode == 0
    
    def list_credentials(self, service: Optional[str] = None) -> List[Credential]:
        """List credentials from Keychain."""
        credentials = []
        
        # Use security command to list
        args = ['dump-keychain']
        result = self._run_security_command(args)
        
        if result.returncode != 0:
            return credentials
        
        # Parse output
        current_service = None
        current_account = None
        
        for line in result.stdout.split('\n'):
            if 'svce' in line and self.SERVICE_PREFIX in line:
                # Extract service name
                parts = line.split('"')
                if len(parts) > 1:
                    full_service = parts[1]
                    if full_service.startswith(self.SERVICE_PREFIX):
                        current_service = full_service[len(self.SERVICE_PREFIX) + 1:]
            
            elif 'acct' in line and current_service:
                # Extract account name
                parts = line.split('"')
                if len(parts) > 1:
                    current_account = parts[1]
                    
                    # Check if we should include this credential
                    if service is None or current_service == service:
                        # Retrieve the full credential
                        cred = self.retrieve_credential(current_service, current_account)
                        if cred:
                            credentials.append(cred)
        
        return credentials
    
    def update_credential(self, credential: Credential) -> bool:
        """Update existing credential in Keychain."""
        # Check if exists
        if self.exists(credential.service, credential.username):
            credential.updated_at = datetime.now()
            self.store_credential(credential)
            return True
        return False
    
    def exists(self, service: str, username: Optional[str] = None) -> bool:
        """Check if credential exists in Keychain."""
        return self.retrieve_credential(service, username) is not None
    
    def clear_all(self) -> int:
        """Clear all Auriel AI credentials from Keychain."""
        credentials = self.list_credentials()
        count = 0
        
        for cred in credentials:
            if self.delete_credential(cred.service, cred.username):
                count += 1
        
        return count