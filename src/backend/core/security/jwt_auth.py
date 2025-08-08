"""
JWT Authentication Implementation for Auriel AI
Provides secure token-based authentication with refresh tokens and revocation
"""

import jwt
import time
import secrets
import hashlib
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass
import redis
import json
import logging
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend

logger = logging.getLogger(__name__)


@dataclass
class TokenClaims:
    """JWT token claims structure"""
    user_id: str
    email: str
    roles: List[str]
    permissions: List[str]
    tier: str  # User subscription tier
    session_id: Optional[str] = None
    device_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "sub": self.user_id,  # Subject
            "email": self.email,
            "roles": self.roles,
            "permissions": self.permissions,
            "tier": self.tier,
            "session_id": self.session_id,
            "device_id": self.device_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TokenClaims':
        return cls(
            user_id=data.get("sub"),
            email=data.get("email"),
            roles=data.get("roles", []),
            permissions=data.get("permissions", []),
            tier=data.get("tier", "free"),
            session_id=data.get("session_id"),
            device_id=data.get("device_id")
        )


class JWTAuth:
    """JWT authentication manager with advanced security features"""
    
    def __init__(self,
                 redis_client: redis.Redis,
                 secret_key: Optional[str] = None,
                 algorithm: str = "HS256",
                 access_token_expire: int = 900,  # 15 minutes
                 refresh_token_expire: int = 2592000,  # 30 days
                 enable_refresh_rotation: bool = True,
                 enable_device_tracking: bool = True,
                 max_concurrent_sessions: int = 5):
        """
        Initialize JWT authentication
        
        Args:
            redis_client: Redis client for token storage
            secret_key: Secret key for signing (generated if not provided)
            algorithm: JWT algorithm
            access_token_expire: Access token expiry in seconds
            refresh_token_expire: Refresh token expiry in seconds
            enable_refresh_rotation: Rotate refresh tokens on use
            enable_device_tracking: Track device fingerprints
            max_concurrent_sessions: Maximum concurrent sessions per user
        """
        self.redis = redis_client
        self.algorithm = algorithm
        self.access_token_expire = access_token_expire
        self.refresh_token_expire = refresh_token_expire
        self.enable_refresh_rotation = enable_refresh_rotation
        self.enable_device_tracking = enable_device_tracking
        self.max_concurrent_sessions = max_concurrent_sessions
        
        # Initialize or load secret key
        if secret_key:
            self.secret_key = secret_key
        else:
            self.secret_key = self._get_or_create_secret_key()
        
        # Additional security settings
        self.max_refresh_token_reuse = 3  # Max times a refresh token can be reused
        self.token_family_tracking = True  # Track token families for security
    
    def _get_or_create_secret_key(self) -> str:
        """Get or create JWT secret key"""
        key = self.redis.get("jwt:secret_key")
        if not key:
            # Generate new key
            key = secrets.token_urlsafe(64)
            self.redis.set("jwt:secret_key", key)
            logger.info("Generated new JWT secret key")
        else:
            key = key.decode() if isinstance(key, bytes) else key
        return key
    
    def create_access_token(self, claims: TokenClaims) -> str:
        """Create access token"""
        now = datetime.now(timezone.utc)
        
        payload = {
            **claims.to_dict(),
            "iat": now,  # Issued at
            "exp": now + timedelta(seconds=self.access_token_expire),  # Expiry
            "nbf": now,  # Not before
            "jti": secrets.token_urlsafe(16),  # JWT ID
            "type": "access"
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        
        # Store token metadata for tracking
        self._store_token_metadata(payload["jti"], claims.user_id, "access")
        
        return token
    
    def create_refresh_token(self, claims: TokenClaims) -> Tuple[str, str]:
        """
        Create refresh token with family tracking
        
        Returns:
            Tuple of (refresh_token, family_id)
        """
        now = datetime.now(timezone.utc)
        family_id = secrets.token_urlsafe(16)
        
        payload = {
            **claims.to_dict(),
            "iat": now,
            "exp": now + timedelta(seconds=self.refresh_token_expire),
            "nbf": now,
            "jti": secrets.token_urlsafe(16),
            "type": "refresh",
            "family": family_id,
            "use_count": 0
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        
        # Store refresh token metadata
        self._store_refresh_token(payload["jti"], claims.user_id, family_id)
        
        return token, family_id
    
    def create_token_pair(self, claims: TokenClaims) -> Dict[str, Any]:
        """Create access and refresh token pair"""
        access_token = self.create_access_token(claims)
        refresh_token, family_id = self.create_refresh_token(claims)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "expires_in": self.access_token_expire,
            "refresh_expires_in": self.refresh_token_expire,
            "family_id": family_id
        }
    
    def verify_token(self, token: str, token_type: str = "access") -> Optional[Dict[str, Any]]:
        """Verify and decode token"""
        try:
            # Decode token
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                options={"verify_exp": True, "verify_nbf": True}
            )
            
            # Verify token type
            if payload.get("type") != token_type:
                logger.warning(f"Invalid token type: expected {token_type}, got {payload.get('type')}")
                return None
            
            # Check if token is revoked
            if self._is_token_revoked(payload["jti"]):
                logger.warning(f"Token {payload['jti']} is revoked")
                return None
            
            return payload
            
        except jwt.ExpiredSignatureError:
            logger.info("Token expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            return None
    
    def refresh_access_token(self, refresh_token: str) -> Optional[Dict[str, Any]]:
        """Refresh access token using refresh token"""
        # Verify refresh token
        payload = self.verify_token(refresh_token, "refresh")
        if not payload:
            return None
        
        # Check refresh token family
        family_id = payload.get("family")
        if self.token_family_tracking and not self._verify_token_family(payload["jti"], family_id):
            # Possible token reuse attack - revoke entire family
            self._revoke_token_family(family_id)
            logger.warning(f"Token family {family_id} revoked due to suspicious activity")
            return None
        
        # Check use count
        use_count = payload.get("use_count", 0)
        if use_count >= self.max_refresh_token_reuse and not self.enable_refresh_rotation:
            logger.warning(f"Refresh token {payload['jti']} exceeded max reuse")
            return None
        
        # Create new claims
        claims = TokenClaims.from_dict(payload)
        
        # Create new tokens
        new_tokens = self.create_token_pair(claims)
        
        # Handle refresh token rotation
        if self.enable_refresh_rotation:
            # Revoke old refresh token
            self.revoke_token(payload["jti"])
        else:
            # Increment use count
            self._increment_refresh_use_count(payload["jti"])
        
        return new_tokens
    
    def revoke_token(self, jti: str):
        """Revoke a specific token"""
        key = f"jwt:revoked:{jti}"
        # Store with expiry matching original token expiry
        self.redis.setex(key, self.refresh_token_expire, "1")
        
        # Remove from active tokens
        self.redis.delete(f"jwt:active:{jti}")
    
    def revoke_all_user_tokens(self, user_id: str):
        """Revoke all tokens for a user"""
        # Get all active tokens for user
        pattern = f"jwt:user:{user_id}:*"
        for key in self.redis.scan_iter(match=pattern):
            token_data = self.redis.get(key)
            if token_data:
                token_info = json.loads(token_data)
                self.revoke_token(token_info["jti"])
        
        # Clear user token references
        self.redis.delete(f"jwt:user:{user_id}:tokens")
    
    def _store_token_metadata(self, jti: str, user_id: str, token_type: str):
        """Store token metadata for tracking"""
        key = f"jwt:active:{jti}"
        metadata = {
            "jti": jti,
            "user_id": user_id,
            "type": token_type,
            "created_at": time.time()
        }
        
        # Store with expiry
        expire_time = self.access_token_expire if token_type == "access" else self.refresh_token_expire
        self.redis.setex(key, expire_time, json.dumps(metadata))
        
        # Add to user's token list
        self.redis.sadd(f"jwt:user:{user_id}:tokens", jti)
        self.redis.expire(f"jwt:user:{user_id}:tokens", self.refresh_token_expire)
    
    def _store_refresh_token(self, jti: str, user_id: str, family_id: str):
        """Store refresh token with family tracking"""
        # Store token metadata
        self._store_token_metadata(jti, user_id, "refresh")
        
        # Store family information
        family_key = f"jwt:family:{family_id}"
        family_data = {
            "family_id": family_id,
            "user_id": user_id,
            "created_at": time.time(),
            "tokens": [jti]
        }
        
        existing = self.redis.get(family_key)
        if existing:
            existing_data = json.loads(existing)
            existing_data["tokens"].append(jti)
            family_data = existing_data
        
        self.redis.setex(family_key, self.refresh_token_expire, json.dumps(family_data))
    
    def _is_token_revoked(self, jti: str) -> bool:
        """Check if token is revoked"""
        return self.redis.exists(f"jwt:revoked:{jti}") > 0
    
    def _verify_token_family(self, jti: str, family_id: str) -> bool:
        """Verify token belongs to family"""
        family_key = f"jwt:family:{family_id}"
        family_data = self.redis.get(family_key)
        
        if not family_data:
            return False
        
        family_info = json.loads(family_data)
        return jti in family_info.get("tokens", [])
    
    def _revoke_token_family(self, family_id: str):
        """Revoke entire token family"""
        family_key = f"jwt:family:{family_id}"
        family_data = self.redis.get(family_key)
        
        if family_data:
            family_info = json.loads(family_data)
            for token_jti in family_info.get("tokens", []):
                self.revoke_token(token_jti)
            
            self.redis.delete(family_key)
    
    def _increment_refresh_use_count(self, jti: str):
        """Increment refresh token use count"""
        key = f"jwt:refresh:use_count:{jti}"
        self.redis.incr(key)
        self.redis.expire(key, self.refresh_token_expire)
    
    def get_active_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        """Get active sessions for user"""
        sessions = []
        token_set = self.redis.smembers(f"jwt:user:{user_id}:tokens")
        
        for token_jti in token_set:
            token_data = self.redis.get(f"jwt:active:{token_jti}")
            if token_data:
                sessions.append(json.loads(token_data))
        
        return sessions
    
    def validate_permissions(self, token_payload: Dict[str, Any], required_permissions: List[str]) -> bool:
        """Validate token has required permissions"""
        token_permissions = token_payload.get("permissions", [])
        return all(perm in token_permissions for perm in required_permissions)
    
    def validate_roles(self, token_payload: Dict[str, Any], required_roles: List[str]) -> bool:
        """Validate token has required roles"""
        token_roles = token_payload.get("roles", [])
        return any(role in token_roles for role in required_roles)
    
    def validate_device_fingerprint(self, token_payload: Dict[str, Any], device_fingerprint: str) -> bool:
        """Validate device fingerprint against token"""
        if not self.enable_device_tracking:
            return True
        
        token_device = token_payload.get("device_id")
        if not token_device:
            return True  # No device tracking in token
        
        # Generate device hash for comparison
        device_hash = hashlib.sha256(device_fingerprint.encode()).hexdigest()[:16]
        return token_device == device_hash
    
    def check_concurrent_sessions(self, user_id: str) -> bool:
        """Check if user has exceeded concurrent session limit"""
        active_sessions = len(self.get_active_sessions(user_id))
        return active_sessions < self.max_concurrent_sessions
    
    def log_security_event(self, event_type: str, user_id: str, details: Dict[str, Any]):
        """Log security events for monitoring"""
        event = {
            "timestamp": time.time(),
            "type": event_type,
            "user_id": user_id,
            "details": details
        }
        
        # Store in Redis for real-time monitoring
        key = f"security:events:{int(time.time())}"
        self.redis.setex(key, 86400, json.dumps(event))  # 24 hour retention
        
        # Add to user's security log
        user_log_key = f"security:user:{user_id}"
        self.redis.lpush(user_log_key, json.dumps(event))
        self.redis.ltrim(user_log_key, 0, 99)  # Keep last 100 events
        self.redis.expire(user_log_key, 2592000)  # 30 days
    
    def detect_suspicious_activity(self, user_id: str, request_info: Dict[str, Any]) -> bool:
        """Detect suspicious authentication patterns"""
        # Check for rapid login attempts from different IPs
        recent_logins_key = f"security:logins:{user_id}"
        recent_logins = self.redis.lrange(recent_logins_key, 0, 9)
        
        if len(recent_logins) >= 5:
            # Check for different IP addresses
            ip_addresses = set()
            for login_data in recent_logins:
                login_info = json.loads(login_data)
                ip_addresses.add(login_info.get("ip_address"))
            
            if len(ip_addresses) > 3:  # More than 3 different IPs in recent attempts
                return True
        
        # Check for unusual user agent patterns
        user_agent = request_info.get("user_agent", "")
        if len(user_agent) < 20 or "bot" in user_agent.lower():
            return True
        
        return False


class JWTBearer:
    """JWT Bearer token dependency for FastAPI"""
    
    def __init__(self, 
                 jwt_auth: JWTAuth,
                 required_permissions: Optional[List[str]] = None,
                 required_roles: Optional[List[str]] = None,
                 auto_error: bool = True):
        self.jwt_auth = jwt_auth
        self.required_permissions = required_permissions or []
        self.required_roles = required_roles or []
        self.auto_error = auto_error
    
    async def __call__(self, authorization: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Validate JWT token from Authorization header"""
        if not authorization:
            if self.auto_error:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=401,
                    detail="Authorization header missing",
                    headers={"WWW-Authenticate": "Bearer"}
                )
            return None
        
        # Extract token
        try:
            scheme, token = authorization.split()
            if scheme.lower() != "bearer":
                raise ValueError("Invalid authentication scheme")
        except ValueError:
            if self.auto_error:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=401,
                    detail="Invalid authorization header format",
                    headers={"WWW-Authenticate": "Bearer"}
                )
            return None
        
        # Verify token
        payload = self.jwt_auth.verify_token(token)
        if not payload:
            if self.auto_error:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=401,
                    detail="Invalid or expired token",
                    headers={"WWW-Authenticate": "Bearer"}
                )
            return None
        
        # Check permissions
        if self.required_permissions:
            if not self.jwt_auth.validate_permissions(payload, self.required_permissions):
                if self.auto_error:
                    from fastapi import HTTPException
                    raise HTTPException(
                        status_code=403,
                        detail="Insufficient permissions"
                    )
                return None
        
        # Check roles
        if self.required_roles:
            if not self.jwt_auth.validate_roles(payload, self.required_roles):
                if self.auto_error:
                    from fastapi import HTTPException
                    raise HTTPException(
                        status_code=403,
                        detail="Insufficient role privileges"
                    )
                return None
        
        return payload


# Password hashing utilities
class PasswordHasher:
    """Secure password hashing using PBKDF2"""
    
    def __init__(self, iterations: int = 100000):
        self.iterations = iterations
        self.algorithm = hashes.SHA256()
        self.salt_length = 32
    
    def hash_password(self, password: str) -> str:
        """Hash password with salt"""
        salt = secrets.token_bytes(self.salt_length)
        
        kdf = PBKDF2HMAC(
            algorithm=self.algorithm,
            length=32,
            salt=salt,
            iterations=self.iterations,
            backend=default_backend()
        )
        
        key = kdf.derive(password.encode())
        
        # Combine salt and hash
        return f"{salt.hex()}${key.hex()}"
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        try:
            salt_hex, key_hex = hashed.split('$')
            salt = bytes.fromhex(salt_hex)
            expected_key = bytes.fromhex(key_hex)
            
            kdf = PBKDF2HMAC(
                algorithm=self.algorithm,
                length=32,
                salt=salt,
                iterations=self.iterations,
                backend=default_backend()
            )
            
            try:
                kdf.verify(password.encode(), expected_key)
                return True
            except:
                return False
                
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False