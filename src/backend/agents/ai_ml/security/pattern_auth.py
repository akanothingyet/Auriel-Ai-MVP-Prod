"""
Pattern Recognition Authentication and Authorization
===================================================

Implements JWT-based authentication and RBAC for pattern recognition APIs.
"""

import jwt
import time
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import logging
from functools import wraps

from backend.core.security.audit_logger import AuditLogger, AuditEventType
from backend.python.core.security.session_manager import SessionManager

logger = logging.getLogger(__name__)


class PatternAccessRole(Enum):
    """Roles for pattern recognition access"""
    VIEWER = "viewer"  # Read-only access
    ANALYST = "analyst"  # Can run pattern analysis
    DEVELOPER = "developer"  # Can modify configurations
    ADMIN = "admin"  # Full access


class PatternPermission(Enum):
    """Granular permissions for pattern operations"""
    # Read permissions
    VIEW_PATTERNS = "patterns.view"
    VIEW_RESULTS = "results.view"
    VIEW_METRICS = "metrics.view"
    
    # Analysis permissions
    ANALYZE_CONTENT = "content.analyze"
    BATCH_ANALYZE = "batch.analyze"
    EXPORT_RESULTS = "results.export"
    
    # Configuration permissions
    MODIFY_CONFIG = "config.modify"
    TRAIN_MODELS = "models.train"
    
    # Admin permissions
    MANAGE_USERS = "users.manage"
    VIEW_AUDIT_LOGS = "audit.view"
    SYSTEM_ADMIN = "system.admin"


class PatternAuthManager:
    """Manages authentication and authorization for pattern recognition"""
    
    # Role-permission mapping
    ROLE_PERMISSIONS = {
        PatternAccessRole.VIEWER: [
            PatternPermission.VIEW_PATTERNS,
            PatternPermission.VIEW_RESULTS,
            PatternPermission.VIEW_METRICS
        ],
        PatternAccessRole.ANALYST: [
            PatternPermission.VIEW_PATTERNS,
            PatternPermission.VIEW_RESULTS,
            PatternPermission.VIEW_METRICS,
            PatternPermission.ANALYZE_CONTENT,
            PatternPermission.EXPORT_RESULTS
        ],
        PatternAccessRole.DEVELOPER: [
            PatternPermission.VIEW_PATTERNS,
            PatternPermission.VIEW_RESULTS,
            PatternPermission.VIEW_METRICS,
            PatternPermission.ANALYZE_CONTENT,
            PatternPermission.BATCH_ANALYZE,
            PatternPermission.EXPORT_RESULTS,
            PatternPermission.MODIFY_CONFIG,
            PatternPermission.TRAIN_MODELS
        ],
        PatternAccessRole.ADMIN: [
            # All permissions
            permission for permission in PatternPermission
        ]
    }
    
    def __init__(self,
                 secret_key: Optional[str] = None,
                 token_expiry_minutes: int = 30,
                 refresh_token_days: int = 7,
                 enable_mfa: bool = False):
        """
        Initialize authentication manager.
        
        Args:
            secret_key: JWT secret key (generated if not provided)
            token_expiry_minutes: Access token expiry time
            refresh_token_days: Refresh token expiry time
            enable_mfa: Enable multi-factor authentication
        """
        self.secret_key = secret_key or secrets.token_urlsafe(32)
        self.token_expiry_minutes = token_expiry_minutes
        self.refresh_token_days = refresh_token_days
        self.enable_mfa = enable_mfa
        
        self.audit_logger = AuditLogger()
        self.session_manager = SessionManager()
        
        # Token blacklist for revoked tokens
        self.revoked_tokens = set()
        
        # API key storage (in production, use secure storage)
        self.api_keys = {}
        
    def generate_token(self,
                      user_id: str,
                      role: PatternAccessRole,
                      additional_claims: Optional[Dict[str, Any]] = None) -> Tuple[str, str]:
        """
        Generate access and refresh tokens.
        
        Args:
            user_id: User identifier
            role: User role
            additional_claims: Additional JWT claims
            
        Returns:
            Tuple of (access_token, refresh_token)
        """
        # Access token payload
        access_payload = {
            'user_id': user_id,
            'role': role.value,
            'permissions': [p.value for p in self.ROLE_PERMISSIONS[role]],
            'exp': datetime.now(timezone.utc) + timedelta(minutes=self.token_expiry_minutes),
            'iat': datetime.now(timezone.utc),
            'jti': secrets.token_urlsafe(16)  # Unique token ID
        }
        
        # Add additional claims
        if additional_claims:
            access_payload.update(additional_claims)
            
        # Refresh token payload
        refresh_payload = {
            'user_id': user_id,
            'role': role.value,
            'exp': datetime.now(timezone.utc) + timedelta(days=self.refresh_token_days),
            'iat': datetime.now(timezone.utc),
            'jti': secrets.token_urlsafe(16),
            'type': 'refresh'
        }
        
        # Generate tokens
        access_token = jwt.encode(access_payload, self.secret_key, algorithm='HS256')
        refresh_token = jwt.encode(refresh_payload, self.secret_key, algorithm='HS256')
        
        # Log token generation
        self.audit_logger.log_security_event(
            AuditEventType.AUTH_SUCCESS,
            {
                'user_id': user_id,
                'role': role.value,
                'token_id': access_payload['jti']
            }
        )
        
        return access_token, refresh_token
        
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Verify and decode JWT token.
        
        Args:
            token: JWT token to verify
            
        Returns:
            Decoded token payload or None if invalid
        """
        try:
            # Decode token
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            
            # Check if token is revoked
            if payload.get('jti') in self.revoked_tokens:
                logger.warning(f"Revoked token used: {payload.get('jti')}")
                return None
                
            # Verify token type
            if payload.get('type') == 'refresh':
                logger.warning("Refresh token used as access token")
                return None
                
            return payload
            
        except jwt.ExpiredSignatureError:
            logger.info("Token expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            return None
            
    def revoke_token(self, token: str) -> bool:
        """Revoke a token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'], 
                               options={"verify_exp": False})
            jti = payload.get('jti')
            
            if jti:
                self.revoked_tokens.add(jti)
                
                self.audit_logger.log_security_event(
                    AuditEventType.AUTH_REVOKED,
                    {
                        'user_id': payload.get('user_id'),
                        'token_id': jti
                    }
                )
                return True
                
        except Exception as e:
            logger.error(f"Error revoking token: {e}")
            
        return False
        
    def refresh_access_token(self, refresh_token: str) -> Optional[str]:
        """Generate new access token from refresh token"""
        try:
            # Decode refresh token
            payload = jwt.decode(refresh_token, self.secret_key, algorithms=['HS256'])
            
            # Verify it's a refresh token
            if payload.get('type') != 'refresh':
                return None
                
            # Check if revoked
            if payload.get('jti') in self.revoked_tokens:
                return None
                
            # Generate new access token
            role = PatternAccessRole(payload['role'])
            access_token, _ = self.generate_token(payload['user_id'], role)
            
            return access_token
            
        except Exception as e:
            logger.error(f"Error refreshing token: {e}")
            return None
            
    def check_permission(self, 
                        token_payload: Dict[str, Any],
                        required_permission: PatternPermission) -> bool:
        """Check if user has required permission"""
        user_permissions = token_payload.get('permissions', [])
        return required_permission.value in user_permissions
        
    def create_api_key(self,
                      user_id: str,
                      name: str,
                      role: PatternAccessRole,
                      expires_days: int = 90) -> str:
        """Create API key for programmatic access"""
        # Generate API key
        api_key = f"auriel_{secrets.token_urlsafe(32)}"
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        
        # Store API key info
        self.api_keys[key_hash] = {
            'user_id': user_id,
            'name': name,
            'role': role.value,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'expires_at': (datetime.now(timezone.utc) + timedelta(days=expires_days)).isoformat(),
            'last_used': None,
            'usage_count': 0
        }
        
        self.audit_logger.log_security_event(
            AuditEventType.AUTH_SUCCESS,
            {
                'user_id': user_id,
                'api_key_name': name,
                'role': role.value
            }
        )
        
        return api_key
        
    def verify_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        """Verify API key and return associated info"""
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        
        if key_hash not in self.api_keys:
            return None
            
        key_info = self.api_keys[key_hash]
        
        # Check expiry
        expires_at = datetime.fromisoformat(key_info['expires_at'])
        if datetime.now(timezone.utc) > expires_at:
            return None
            
        # Update usage info
        key_info['last_used'] = datetime.now(timezone.utc).isoformat()
        key_info['usage_count'] += 1
        
        return {
            'user_id': key_info['user_id'],
            'role': key_info['role'],
            'permissions': [p.value for p in self.ROLE_PERMISSIONS[PatternAccessRole(key_info['role'])]]
        }
        
    def enforce_mfa(self, user_id: str, mfa_code: str) -> bool:
        """Verify MFA code for user"""
        if not self.enable_mfa:
            return True
            
        # In production, integrate with actual MFA provider
        # For now, simulate MFA verification
        expected_code = hashlib.sha256(f"{user_id}:{time.time()//30}".encode()).hexdigest()[:6]
        
        return mfa_code == expected_code


def require_auth(required_permission: Optional[PatternPermission] = None):
    """Decorator for protecting API endpoints"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Get auth manager instance
            auth_manager = PatternAuthManager()
            
            # Extract token from request (framework-specific)
            # This is a placeholder - adapt to your web framework
            token = kwargs.get('auth_token') or args[0].headers.get('Authorization', '').replace('Bearer ', '')
            
            if not token:
                # Check for API key
                api_key = kwargs.get('api_key') or args[0].headers.get('X-API-Key')
                if api_key:
                    auth_info = auth_manager.verify_api_key(api_key)
                    if not auth_info:
                        return {'error': 'Invalid API key'}, 401
                    kwargs['auth_info'] = auth_info
                else:
                    return {'error': 'Authentication required'}, 401
            else:
                # Verify JWT token
                payload = auth_manager.verify_token(token)
                if not payload:
                    return {'error': 'Invalid or expired token'}, 401
                    
                # Check permission if required
                if required_permission and not auth_manager.check_permission(payload, required_permission):
                    auth_manager.audit_logger.log_security_event(
                        AuditEventType.ACCESS_DENIED,
                        {
                            'user_id': payload.get('user_id'),
                            'required_permission': required_permission.value
                        }
                    )
                    return {'error': 'Insufficient permissions'}, 403
                    
                kwargs['auth_info'] = payload
                
            return func(*args, **kwargs)
            
        return wrapper
    return decorator


def get_current_user_permissions(auth_info: Dict[str, Any]) -> List[str]:
    """Get list of permissions for current user"""
    return auth_info.get('permissions', [])