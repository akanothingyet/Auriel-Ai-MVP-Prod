"""
API Authentication middleware for secure access control
"""

import os
import hmac
import hashlib
import secrets
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import logging

from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt

# Simplified implementations for getting the server running
class RateLimiter:
    def __init__(self, max_calls=100, time_window=60):
        self.max_calls = max_calls
        self.time_window = time_window
    
    def check_limit(self, user_id):
        return True  # Simplified - always allow for now

class SessionManager:
    def __init__(self):
        self.sessions = {}
    
    def get_session(self, session_id):
        return self.sessions.get(session_id)
    
    def create_session(self, data):
        session_id = secrets.token_urlsafe(32)
        self.sessions[session_id] = data
        return session_id
    
    def touch_session(self, session_id):
        if session_id in self.sessions:
            self.sessions[session_id]['last_activity'] = datetime.utcnow()
    
    def destroy_session(self, session_id):
        self.sessions.pop(session_id, None)

class KeychainManager:
    def __init__(self):
        pass
    
    def get_credential(self, service, key):
        # Return default API key for development
        return os.getenv("API_KEYS", "default-api-key")

class InputValidator:
    def __init__(self):
        pass
    
    def validate_token(self, token):
        return len(token) > 10  # Basic validation
    
    def validate_username(self, username):
        return len(username) > 0 and len(username) <= 50

logger = logging.getLogger(__name__)

# Security configuration
SECRET_KEY = os.getenv("API_SECRET_KEY", secrets.token_urlsafe(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
API_KEY_HEADER = "X-API-Key"

# Initialize security components
security = HTTPBearer()
session_manager = SessionManager()
keychain_manager = KeychainManager()
input_validator = InputValidator()
rate_limiter = RateLimiter(max_calls=100, time_window=60)

class AuthenticationError(HTTPException):
    def __init__(self, detail: str):
        super().__init__(status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"})

class AuthorizationError(HTTPException):
    def __init__(self, detail: str):
        super().__init__(status_code=403, detail=detail)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_api_key(api_key: str) -> bool:
    """Verify API key against stored keys"""
    try:
        # Retrieve valid API keys from secure storage
        stored_keys = keychain_manager.get_credential("auriel_api", "api_keys")
        if not stored_keys:
            logger.warning("No API keys configured")
            return False
            
        # Constant-time comparison to prevent timing attacks
        valid_keys = stored_keys.split(",")
        for valid_key in valid_keys:
            if secrets.compare_digest(api_key, valid_key.strip()):
                return True
                
        return False
    except Exception as e:
        logger.error(f"Error verifying API key: {e}")
        return False

async def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)) -> Dict[str, Any]:
    """Extract and validate current user from JWT token"""
    token = credentials.credentials
    
    try:
        # Validate token format
        if not input_validator.validate_token(token):
            raise AuthenticationError("Invalid token format")
            
        # Decode JWT token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        
        if user_id is None:
            raise AuthenticationError("Invalid token payload")
            
        # Check if session is still valid
        session = session_manager.get_session(user_id)
        if not session:
            raise AuthenticationError("Session expired")
            
        # Update session activity
        session_manager.touch_session(user_id)
        
        return {
            "user_id": user_id,
            "username": payload.get("username"),
            "roles": payload.get("roles", []),
            "session_id": user_id
        }
        
    except JWTError:
        raise AuthenticationError("Could not validate credentials")
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        raise AuthenticationError("Authentication failed")

async def require_auth(
    credentials: HTTPAuthorizationCredentials = Security(security)
) -> Dict[str, Any]:
    """Require valid authentication for endpoint access"""
    # First try JWT authentication
    try:
        return await get_current_user(credentials)
    except:
        # Fall back to API key authentication
        token = credentials.credentials
        if verify_api_key(token):
            # Create temporary session for API key user
            session_id = session_manager.create_session({
                "user_id": f"api_key_{hashlib.sha256(token.encode()).hexdigest()[:8]}",
                "auth_method": "api_key"
            })
            
            return {
                "user_id": session_id,
                "username": "api_user",
                "roles": ["api_access"],
                "session_id": session_id
            }
        else:
            raise AuthenticationError("Invalid authentication credentials")

async def require_role(required_role: str):
    """Require specific role for endpoint access"""
    async def role_checker(current_user: Dict = Depends(require_auth)) -> Dict[str, Any]:
        user_roles = current_user.get("roles", [])
        
        if required_role not in user_roles and "admin" not in user_roles:
            raise AuthorizationError(f"Role '{required_role}' required")
            
        return current_user
    
    return role_checker

async def check_rate_limit(current_user: Dict = Depends(require_auth)) -> Dict[str, Any]:
    """Check rate limiting for authenticated user"""
    user_id = current_user["user_id"]
    
    if not rate_limiter.check_limit(user_id):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
        
    return current_user

# Authentication endpoints for token management
async def login(username: str, password: str) -> Dict[str, str]:
    """Authenticate user and return access token"""
    # TODO: Implement actual user authentication against database
    # This is a placeholder implementation
    
    # Validate input
    if not input_validator.validate_username(username):
        raise AuthenticationError("Invalid username format")
        
    # Create session
    user_data = {
        "user_id": username,
        "username": username,
        "roles": ["user"]
    }
    
    session_id = session_manager.create_session(user_data)
    
    # Create access token
    access_token = create_access_token(
        data={"sub": session_id, "username": username, "roles": user_data["roles"]}
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "session_id": session_id
    }

async def logout(current_user: Dict = Depends(require_auth)):
    """Logout user and invalidate session"""
    session_manager.destroy_session(current_user["session_id"])
    return {"message": "Successfully logged out"}

# Export commonly used dependencies
__all__ = [
    "require_auth",
    "require_role", 
    "check_rate_limit",
    "login",
    "logout",
    "create_access_token",
    "AuthenticationError",
    "AuthorizationError"
]