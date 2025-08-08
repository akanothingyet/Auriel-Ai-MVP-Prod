"""
Service Authentication Manager for Auriel AI

Provides centralized authentication for service-to-service communication
with JWT token management and validation.
"""

import os
import jwt
import time
import logging
from typing import Dict, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ServiceRole(Enum):
    """Service roles for access control."""
    AI_ORCHESTRATOR = "ai_orchestrator"
    MCP_SERVER = "mcp_server"
    DIRECTUS = "directus"
    SUPABASE = "supabase"
    EDGE_FUNCTION = "edge_function"
    MONITORING = "monitoring"
    ADMIN = "admin"


@dataclass
class ServiceToken:
    """Service authentication token."""
    service_name: str
    role: ServiceRole
    token: str
    expires_at: datetime
    permissions: Dict[str, bool]


class ServiceAuthManager:
    """Manages service-to-service authentication."""
    
    def __init__(self):
        self.jwt_secret = os.environ.get('JWT_SECRET', 'auriel-ai-default-secret')
        self.service_tokens: Dict[str, ServiceToken] = {}
        self.token_expiry_hours = 24
        
        # Service permissions matrix
        self.service_permissions = {
            ServiceRole.AI_ORCHESTRATOR: {
                'database.read': True,
                'database.write': True,
                'cache.read': True,
                'cache.write': True,
                'mcp.call': True,
                'directus.webhook': True
            },
            ServiceRole.MCP_SERVER: {
                'database.read': True,
                'database.write': True,
                'supabase.read': True,
                'supabase.write': True,
                'cache.read': True,
                'cache.write': True
            },
            ServiceRole.DIRECTUS: {
                'database.read': True,
                'database.write': True,
                'cache.read': True,
                'cache.write': True,
                'ai.trigger': True
            },
            ServiceRole.SUPABASE: {
                'database.read': True,
                'database.write': True,
                'realtime.publish': True,
                'storage.read': True,
                'storage.write': True
            },
            ServiceRole.EDGE_FUNCTION: {
                'ai.call': True,
                'database.read': True,
                'cache.read': True,
                'supabase.read': True
            },
            ServiceRole.MONITORING: {
                'health.check': True,
                'metrics.read': True,
                'logs.read': True
            },
            ServiceRole.ADMIN: {
                'database.read': True,
                'database.write': True,
                'cache.read': True,
                'cache.write': True,
                'ai.call': True,
                'mcp.call': True,
                'health.check': True,
                'metrics.read': True,
                'logs.read': True,
                'admin.access': True
            }
        }
    
    def generate_service_token(self, service_name: str, role: ServiceRole) -> ServiceToken:
        """Generate a JWT token for service authentication."""
        try:
            expires_at = datetime.utcnow() + timedelta(hours=self.token_expiry_hours)
            permissions = self.service_permissions.get(role, {})
            
            payload = {
                'service_name': service_name,
                'role': role.value,
                'permissions': permissions,
                'iat': int(time.time()),
                'exp': int(expires_at.timestamp()),
                'iss': 'auriel-ai-auth'
            }
            
            token = jwt.encode(payload, self.jwt_secret, algorithm='HS256')
            
            service_token = ServiceToken(
                service_name=service_name,
                role=role,
                token=token,
                expires_at=expires_at,
                permissions=permissions
            )
            
            # Cache the token
            self.service_tokens[service_name] = service_token
            
            logger.info(f"Generated service token for {service_name} with role {role.value}")
            return service_token
            
        except Exception as e:
            logger.error(f"Failed to generate service token for {service_name}: {e}")
            raise
    
    def validate_service_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Validate a service JWT token."""
        try:
            # Decode and validate token
            payload = jwt.decode(token, self.jwt_secret, algorithms=['HS256'])
            
            # Check if token is expired
            if payload.get('exp', 0) < time.time():
                logger.warning("Service token expired")
                return None
            
            # Validate required fields
            required_fields = ['service_name', 'role', 'permissions']
            if not all(field in payload for field in required_fields):
                logger.warning("Service token missing required fields")
                return None
            
            logger.debug(f"Validated service token for {payload.get('service_name')}")
            return payload
            
        except jwt.ExpiredSignatureError:
            logger.warning("Service token expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid service token: {e}")
            return None
        except Exception as e:
            logger.error(f"Error validating service token: {e}")
            return None
    
    def check_permission(self, token: str, permission: str) -> bool:
        """Check if a service token has a specific permission."""
        payload = self.validate_service_token(token)
        if not payload:
            return False
        
        permissions = payload.get('permissions', {})
        return permissions.get(permission, False)
    
    def get_service_token(self, service_name: str) -> Optional[str]:
        """Get cached service token if still valid."""
        if service_name in self.service_tokens:
            service_token = self.service_tokens[service_name]
            
            # Check if token is still valid (with 1 hour buffer)
            if service_token.expires_at > datetime.utcnow() + timedelta(hours=1):
                return service_token.token
            else:
                # Token expired, remove from cache
                del self.service_tokens[service_name]
        
        return None
    
    def get_or_create_service_token(self, service_name: str, role: ServiceRole) -> str:
        """Get existing token or create new one."""
        # Try to get existing token
        token = self.get_service_token(service_name)
        if token:
            return token
        
        # Generate new token
        service_token = self.generate_service_token(service_name, role)
        return service_token.token
    
    def revoke_service_token(self, service_name: str) -> bool:
        """Revoke a service token."""
        if service_name in self.service_tokens:
            del self.service_tokens[service_name]
            logger.info(f"Revoked service token for {service_name}")
            return True
        return False
    
    def get_auth_headers(self, service_name: str, role: ServiceRole) -> Dict[str, str]:
        """Get authentication headers for service requests."""
        token = self.get_or_create_service_token(service_name, role)
        return {
            'Authorization': f'Bearer {token}',
            'X-Service-Name': service_name,
            'X-Service-Role': role.value
        }
    
    def create_middleware_validator(self):
        """Create middleware function for request validation."""
        def validate_request(request_headers: Dict[str, str]) -> Optional[Dict[str, Any]]:
            """Validate incoming service request."""
            auth_header = request_headers.get('Authorization', '')
            
            if not auth_header.startswith('Bearer '):
                return None
            
            token = auth_header[7:]  # Remove 'Bearer ' prefix
            return self.validate_service_token(token)
        
        return validate_request
    
    def get_service_config(self) -> Dict[str, Any]:
        """Get service authentication configuration."""
        return {
            'jwt_secret_configured': bool(self.jwt_secret and self.jwt_secret != 'auriel-ai-default-secret'),
            'token_expiry_hours': self.token_expiry_hours,
            'active_tokens': len(self.service_tokens),
            'supported_roles': [role.value for role in ServiceRole],
            'permissions_matrix': {
                role.value: permissions 
                for role, permissions in self.service_permissions.items()
            }
        }


# Global service auth manager instance
service_auth = ServiceAuthManager()


def get_service_auth_headers(service_name: str, role: ServiceRole) -> Dict[str, str]:
    """Convenience function to get auth headers."""
    return service_auth.get_auth_headers(service_name, role)


def validate_service_request(headers: Dict[str, str]) -> Optional[Dict[str, Any]]:
    """Convenience function to validate service requests."""
    validator = service_auth.create_middleware_validator()
    return validator(headers)


def check_service_permission(token: str, permission: str) -> bool:
    """Convenience function to check permissions."""
    return service_auth.check_permission(token, permission)