"""Secure session management for Auriel AI."""

import logging
import secrets
import threading
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class Session:
    """Represents a user session."""

    def __init__(self, session_id: str, user_id: str, expires_at: datetime) -> None:
        """Initialize session.

        Args:
            session_id: Unique session identifier
            user_id: User identifier
            expires_at: Session expiration time
        """
        self.session_id = session_id
        self.user_id = user_id
        self.expires_at = expires_at
        self.created_at = datetime.utcnow()
        self.last_accessed = datetime.utcnow()
        self.data: Dict[str, Any] = {}

    def is_expired(self) -> bool:
        """Check if session has expired."""
        return datetime.utcnow() > self.expires_at

    def touch(self) -> None:
        """Update last accessed time."""
        self.last_accessed = datetime.utcnow()


class SessionManager:
    """Thread-safe session manager."""

    def __init__(self, session_timeout: int = 3600) -> None:
        """Initialize session manager.

        Args:
            session_timeout: Session timeout in seconds
        """
        self.session_timeout = session_timeout
        self.sessions: Dict[str, Session] = {}
        self.lock = threading.Lock()

    def create_session(self, user_id: str) -> str:
        """Create a new session.

        Args:
            user_id: User identifier

        Returns:
            Session ID
        """
        session_id = secrets.token_urlsafe(32)  # noqa: S105 - Generating secure token, not hardcoding
        expires_at = datetime.utcnow() + timedelta(seconds=self.session_timeout)

        with self.lock:
            session = Session(session_id, user_id, expires_at)
            self.sessions[session_id] = session
            logger.info(f"Created session for user {user_id}")

        return session_id

    def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID.

        Args:
            session_id: Session identifier

        Returns:
            Session object or None if not found/expired
        """
        with self.lock:
            session = self.sessions.get(session_id)

            if session is None:
                return None

            if session.is_expired():
                del self.sessions[session_id]
                logger.info(f"Session {session_id} expired")
                return None

            session.touch()
            return session

    def delete_session(self, session_id: str) -> bool:
        """Delete a session.

        Args:
            session_id: Session identifier

        Returns:
            True if deleted, False if not found
        """
        with self.lock:
            if session_id in self.sessions:
                del self.sessions[session_id]
                logger.info(f"Deleted session {session_id}")
                return True
            return False

    def cleanup_expired(self) -> int:
        """Remove expired sessions.

        Returns:
            Number of sessions removed
        """
        with self.lock:
            expired_sessions = [sid for sid, session in self.sessions.items() if session.is_expired()]

            for sid in expired_sessions:
                del self.sessions[sid]

            if expired_sessions:
                logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")

            return len(expired_sessions)

    def get_active_session_count(self) -> int:
        """Get number of active sessions."""
        with self.lock:
            return len(self.sessions)