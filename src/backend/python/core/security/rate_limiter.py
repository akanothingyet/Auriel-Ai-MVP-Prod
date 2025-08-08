"""Rate limiting implementation for API security."""

import logging
import threading
import time
from collections import defaultdict
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class RateLimiter:
    """Thread-safe rate limiter for API calls."""

    def __init__(self, max_calls: int = 100, time_window: int = 60) -> None:
        """Initialize rate limiter.

        Args:
            max_calls: Maximum number of calls allowed
            time_window: Time window in seconds
        """
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls: Dict[str, list[float]] = defaultdict(list)
        self.lock = threading.Lock()

    def is_allowed(self, identifier: str) -> bool:
        """Check if a call is allowed for the given identifier.

        Args:
            identifier: Unique identifier (e.g., API key, IP address)

        Returns:
            True if call is allowed, False otherwise
        """
        with self.lock:
            now = time.time()

            # Clean up old calls
            self.calls[identifier] = [
                call_time for call_time in self.calls[identifier] if now - call_time < self.time_window
            ]

            # Check if limit is exceeded
            if len(self.calls[identifier]) >= self.max_calls:
                logger.warning(f"Rate limit exceeded for {identifier}")
                return False

            # Record the call
            self.calls[identifier].append(now)
            return True

    def get_remaining_calls(self, identifier: str) -> int:
        """Get number of remaining calls for identifier.

        Args:
            identifier: Unique identifier

        Returns:
            Number of remaining calls
        """
        with self.lock:
            now = time.time()
            recent_calls = [call_time for call_time in self.calls[identifier] if now - call_time < self.time_window]
            return max(0, self.max_calls - len(recent_calls))

    def reset_time(self, identifier: str) -> Optional[float]:
        """Get time until rate limit resets.

        Args:
            identifier: Unique identifier

        Returns:
            Seconds until reset, or None if no calls made
        """
        with self.lock:
            if not self.calls[identifier]:
                return None

            oldest_call = min(self.calls[identifier])
            reset_time = oldest_call + self.time_window - time.time()
            return max(0, reset_time)