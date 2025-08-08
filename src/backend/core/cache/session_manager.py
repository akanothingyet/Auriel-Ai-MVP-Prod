"""
Redis-based Session Management for Auriel AI
Provides secure, scalable session handling with automatic expiration
"""

import redis
from typing import Any, Dict, Optional, List
import json
import secrets
import hashlib
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import logging
from functools import wraps
import time

logger = logging.getLogger(__name__)


@dataclass
class SessionData:
    """Session data structure"""
    session_id: str
    user_id: str
    created_at: float
    last_accessed: float
    ip_address: str
    user_agent: str
    data: Dict[str, Any]
    is_active: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SessionData':
        return cls(**data)


class RedisSessionManager:
    """Manages user sessions with Redis backend"""
    
    def __init__(self, 
                 redis_client: redis.Redis,
                 session_prefix: str = "session",
                 default_ttl: int = 3600,  # 1 hour
                 max_sessions_per_user: int = 5,
                 enable_session_tracking: bool = True):
        """
        Initialize session manager
        
        Args:
            redis_client: Redis client instance
            session_prefix: Prefix for session keys
            default_ttl: Default session TTL in seconds
            max_sessions_per_user: Maximum concurrent sessions per user
            enable_session_tracking: Track session analytics
        """
        self.redis = redis_client
        self.prefix = session_prefix
        self.default_ttl = default_ttl
        self.max_sessions_per_user = max_sessions_per_user
        self.enable_tracking = enable_session_tracking
    
    def _generate_session_id(self) -> str:
        """Generate secure session ID"""
        # Generate 32 bytes of random data
        random_bytes = secrets.token_bytes(32)
        # Add timestamp for uniqueness
        timestamp = str(time.time()).encode()
        # Create SHA256 hash
        return hashlib.sha256(random_bytes + timestamp).hexdigest()
    
    def _get_session_key(self, session_id: str) -> str:
        """Get Redis key for session"""
        return f"{self.prefix}:{session_id}"
    
    def _get_user_sessions_key(self, user_id: str) -> str:
        """Get Redis key for user's session set"""
        return f"user:{user_id}:sessions"
    
    def create_session(self,
                      user_id: str,
                      ip_address: str,
                      user_agent: str,
                      data: Optional[Dict[str, Any]] = None,
                      ttl: Optional[int] = None) -> str:
        """
        Create new session for user
        
        Returns:
            Session ID
        """
        # Check concurrent session limit
        self._enforce_session_limit(user_id)
        
        # Generate session ID
        session_id = self._generate_session_id()
        session_key = self._get_session_key(session_id)
        
        # Create session data
        session_data = SessionData(
            session_id=session_id,
            user_id=user_id,
            created_at=time.time(),
            last_accessed=time.time(),
            ip_address=ip_address,
            user_agent=user_agent,
            data=data or {},
            is_active=True
        )
        
        # Store in Redis with TTL
        ttl = ttl or self.default_ttl
        pipeline = self.redis.pipeline()
        
        # Store session data
        pipeline.setex(
            session_key,
            ttl,
            json.dumps(session_data.to_dict())
        )
        
        # Add to user's session set
        user_sessions_key = self._get_user_sessions_key(user_id)
        pipeline.sadd(user_sessions_key, session_id)
        pipeline.expire(user_sessions_key, ttl)
        
        # Track session creation
        if self.enable_tracking:
            pipeline.hincrby("session:stats", "created", 1)
            pipeline.hincrby(f"session:stats:user:{user_id}", "created", 1)
            
            # Store session metadata for analytics
            session_meta_key = f"session:meta:{session_id}"
            pipeline.hset(session_meta_key, mapping={
                "user_id": user_id,
                "created_at": session_data.created_at,
                "ip_address": ip_address,
                "user_agent": user_agent
            })
            pipeline.expire(session_meta_key, ttl)
        
        pipeline.execute()
        
        logger.info(f"Created session {session_id} for user {user_id}")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[SessionData]:
        """Get session data by ID"""
        session_key = self._get_session_key(session_id)
        
        # Get session data
        data = self.redis.get(session_key)
        if not data:
            return None
        
        try:
            session_dict = json.loads(data)
            session = SessionData.from_dict(session_dict)
            
            # Update last accessed time
            session.last_accessed = time.time()
            self._update_session(session)
            
            # Track access
            if self.enable_tracking:
                self.redis.hincrby("session:stats", "accessed", 1)
            
            return session
            
        except Exception as e:
            logger.error(f"Error loading session {session_id}: {e}")
            return None
    
    def _update_session(self, session: SessionData):
        """Update session data in Redis"""
        session_key = self._get_session_key(session.session_id)
        
        # Get current TTL
        ttl = self.redis.ttl(session_key)
        if ttl <= 0:
            ttl = self.default_ttl
        
        # Update session
        self.redis.setex(
            session_key,
            ttl,
            json.dumps(session.to_dict())
        )
    
    def update_session_data(self, session_id: str, data: Dict[str, Any]) -> bool:
        """Update session data"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        # Update data
        session.data.update(data)
        self._update_session(session)
        
        return True
    
    def extend_session(self, session_id: str, additional_ttl: int = None) -> bool:
        """Extend session TTL"""
        session_key = self._get_session_key(session_id)
        
        if not self.redis.exists(session_key):
            return False
        
        # Extend TTL
        ttl = additional_ttl or self.default_ttl
        self.redis.expire(session_key, ttl)
        
        # Track extension
        if self.enable_tracking:
            self.redis.hincrby("session:stats", "extended", 1)
        
        return True
    
    def destroy_session(self, session_id: str) -> bool:
        """Destroy session"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session_key = self._get_session_key(session_id)
        user_sessions_key = self._get_user_sessions_key(session.user_id)
        
        pipeline = self.redis.pipeline()
        
        # Delete session
        pipeline.delete(session_key)
        
        # Remove from user's session set
        pipeline.srem(user_sessions_key, session_id)
        
        # Track destruction
        if self.enable_tracking:
            pipeline.hincrby("session:stats", "destroyed", 1)
            pipeline.delete(f"session:meta:{session_id}")
        
        pipeline.execute()
        
        logger.info(f"Destroyed session {session_id}")
        return True
    
    def destroy_user_sessions(self, user_id: str) -> int:
        """Destroy all sessions for a user"""
        user_sessions_key = self._get_user_sessions_key(user_id)
        
        # Get all user sessions
        session_ids = self.redis.smembers(user_sessions_key)
        if not session_ids:
            return 0
        
        pipeline = self.redis.pipeline()
        
        # Delete all sessions
        for session_id in session_ids:
            session_key = self._get_session_key(session_id)
            pipeline.delete(session_key)
            
            if self.enable_tracking:
                pipeline.delete(f"session:meta:{session_id}")
        
        # Delete user session set
        pipeline.delete(user_sessions_key)
        
        # Track destruction
        if self.enable_tracking:
            pipeline.hincrby("session:stats", "destroyed", len(session_ids))
        
        pipeline.execute()
        
        logger.info(f"Destroyed {len(session_ids)} sessions for user {user_id}")
        return len(session_ids)
    
    def _enforce_session_limit(self, user_id: str):
        """Enforce maximum concurrent sessions per user"""
        user_sessions_key = self._get_user_sessions_key(user_id)
        
        # Get current sessions
        session_ids = list(self.redis.smembers(user_sessions_key))
        
        if len(session_ids) >= self.max_sessions_per_user:
            # Get session details to find oldest
            sessions = []
            for session_id in session_ids:
                session_key = self._get_session_key(session_id)
                data = self.redis.get(session_key)
                if data:
                    try:
                        session_dict = json.loads(data)
                        sessions.append((session_id, session_dict.get('created_at', 0)))
                    except:
                        pass
            
            # Sort by creation time and remove oldest
            sessions.sort(key=lambda x: x[1])
            sessions_to_remove = len(sessions) - self.max_sessions_per_user + 1
            
            for i in range(sessions_to_remove):
                self.destroy_session(sessions[i][0])
    
    def get_user_sessions(self, user_id: str) -> List[SessionData]:
        """Get all active sessions for a user"""
        user_sessions_key = self._get_user_sessions_key(user_id)
        session_ids = self.redis.smembers(user_sessions_key)
        
        sessions = []
        for session_id in session_ids:
            session = self.get_session(session_id)
            if session:
                sessions.append(session)
        
        return sessions
    
    def get_active_sessions_count(self) -> int:
        """Get total number of active sessions"""
        count = 0
        for key in self.redis.scan_iter(match=f"{self.prefix}:*"):
            count += 1
        return count
    
    def get_session_stats(self) -> Dict[str, Any]:
        """Get session statistics"""
        stats = self.redis.hgetall("session:stats")
        return {k: int(v) for k, v in stats.items()}
    
    def cleanup_expired_sessions(self):
        """Clean up expired sessions from user sets"""
        # Redis automatically deletes expired keys, but we need to clean up sets
        for key in self.redis.scan_iter(match="user:*:sessions"):
            user_id = key.split(':')[1]
            session_ids = self.redis.smembers(key)
            
            pipeline = self.redis.pipeline()
            removed = 0
            
            for session_id in session_ids:
                session_key = self._get_session_key(session_id)
                if not self.redis.exists(session_key):
                    pipeline.srem(key, session_id)
                    removed += 1
            
            if removed > 0:
                pipeline.execute()
                logger.info(f"Cleaned up {removed} expired sessions for user {user_id}")
    
    def session_required(self, f):
        """Decorator to require valid session"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Extract session_id from kwargs or first arg
            session_id = kwargs.get('session_id') or (args[0] if args else None)
            
            if not session_id:
                raise ValueError("Session ID required")
            
            session = self.get_session(session_id)
            if not session or not session.is_active:
                raise ValueError("Invalid or expired session")
            
            # Add session to kwargs
            kwargs['session'] = session
            
            return f(*args, **kwargs)
        
        return decorated_function


class SessionMiddleware:
    """Flask/FastAPI middleware for session management"""
    
    def __init__(self, session_manager: RedisSessionManager):
        self.session_manager = session_manager
    
    def process_request(self, request, session_id: Optional[str] = None):
        """Process incoming request and attach session"""
        if not session_id:
            # Try to get from cookie or header
            session_id = (request.cookies.get('session_id') or 
                         request.headers.get('X-Session-ID'))
        
        if session_id:
            session = self.session_manager.get_session(session_id)
            if session:
                request.session = session
                return True
        
        request.session = None
        return False
    
    def create_session_response(self, response, session_id: str, secure: bool = True):
        """Add session to response"""
        response.set_cookie(
            'session_id',
            session_id,
            max_age=self.session_manager.default_ttl,
            secure=secure,
            httponly=True,
            samesite='Lax'
        )
        response.headers['X-Session-ID'] = session_id
        return response