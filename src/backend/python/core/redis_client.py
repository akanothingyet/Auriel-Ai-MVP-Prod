"""Redis client for message queue and caching with 3-tier cluster support."""

import json
import logging
from typing import Any, Optional, Dict, Union
from contextlib import contextmanager

import redis

from .config import config
from ...core.cache.redis_connection_pool import (
    CacheTier, redis_pool_manager,
    get_video_cache_connection, get_ai_cache_connection, get_session_cache_connection
)

logger = logging.getLogger(__name__)


class AurielRedisClient:
    """
    Advanced Redis client with 3-tier cluster support for Auriel AI.
    Automatically routes operations to the appropriate Redis tier based on key patterns.
    """

    # Key routing patterns for automatic tier selection
    KEY_ROUTING_PATTERNS = {
        # Video processing cache patterns
        CacheTier.VIDEO: [
            "video:", "frame:", "clip:", "upload:", "processing:",
            "thumbnail:", "metadata:", "encoding:", "stream:"
        ],
        
        # AI model results cache patterns  
        CacheTier.AI: [
            "ai:", "model:", "prediction:", "inference:", "feature:",
            "classification:", "detection:", "analysis:", "score:",
            "embedding:", "neural:", "ml:", "recommendation:"
        ],
        
        # Session and real-time cache patterns
        CacheTier.SESSION: [
            "session:", "user:", "auth:", "realtime:", "websocket:",
            "notification:", "chat:", "collaboration:", "presence:",
            "rate_limit:", "temp:", "lock:", "queue:"
        ]
    }

    def __init__(self, default_tier: CacheTier = CacheTier.SESSION,
                 fallback_url: Optional[str] = None):
        """Initialize Auriel Redis client.

        Args:
            default_tier: Default tier for unmatched keys
            fallback_url: Fallback Redis URL for legacy compatibility
        """
        self.default_tier = default_tier
        self.fallback_url = fallback_url or config.redis_url
        self._fallback_client = None
        
        # Statistics
        self.stats = {
            "operations": 0,
            "tier_usage": {tier: 0 for tier in CacheTier},
            "errors": 0,
            "fallback_usage": 0
        }

    def _route_key_to_tier(self, key: str) -> CacheTier:
        """Route key to appropriate Redis tier based on patterns."""
        
        key_lower = key.lower()
        
        # Check each tier's patterns
        for tier, patterns in self.KEY_ROUTING_PATTERNS.items():
            for pattern in patterns:
                if key_lower.startswith(pattern):
                    return tier
        
        # Default tier for unmatched keys
        return self.default_tier

    def _get_connection(self, key: str, operation: str = "read") -> redis.Redis:
        """Get Redis connection for the appropriate tier."""
        
        tier = self._route_key_to_tier(key)
        self.stats["tier_usage"][tier] += 1
        
        try:
            connection = redis_pool_manager.get_connection(tier, operation, key)
            return connection
        except Exception as e:
            logger.warning(f"Failed to get {tier.value} connection, using fallback: {e}")
            self.stats["fallback_usage"] += 1
            return self._get_fallback_client()

    def _get_fallback_client(self) -> redis.Redis:
        """Get fallback Redis client for legacy compatibility."""
        
        if self._fallback_client is None:
            self._fallback_client = redis.from_url(
                self.fallback_url,
                decode_responses=True,
                max_connections=int(config.get("REDIS_MAX_CONNECTIONS", 50))
            )
        return self._fallback_client

    def set(self, key: str, value: Any, expire: Optional[int] = None,
           tier: Optional[CacheTier] = None) -> bool:
        """Set a value in Redis.

        Args:
            key: Key to set
            value: Value to store (will be JSON serialized)
            expire: Expiration time in seconds
            tier: Specific tier to use (overrides auto-routing)

        Returns:
            True if successful
        """
        self.stats["operations"] += 1
        
        try:
            # Use specified tier or auto-route
            if tier:
                connection = redis_pool_manager.get_connection(tier, "write", key)
                self.stats["tier_usage"][tier] += 1
            else:
                connection = self._get_connection(key, "write")
            
            # Serialize value
            serialized = json.dumps(value) if not isinstance(value, str) else value
            
            # Set with optional expiration
            if expire:
                return connection.setex(key, expire, serialized)
            else:
                return connection.set(key, serialized)
                
        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Redis SET error for key '{key}': {e}")
            return False

    def get(self, key: str, tier: Optional[CacheTier] = None) -> Optional[Any]:
        """Get a value from Redis.

        Args:
            key: Key to retrieve
            tier: Specific tier to use (overrides auto-routing)

        Returns:
            Deserialized value or None
        """
        self.stats["operations"] += 1
        
        try:
            # Use specified tier or auto-route
            if tier:
                connection = redis_pool_manager.get_connection(tier, "read", key)
                self.stats["tier_usage"][tier] += 1
            else:
                connection = self._get_connection(key, "read")
            
            value = connection.get(key)
            if value is None:
                return None

            # Try to deserialize JSON
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
                
        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Redis GET error for key '{key}': {e}")
            return None

    def delete(self, key: str, tier: Optional[CacheTier] = None) -> bool:
        """Delete a key from Redis.

        Args:
            key: Key to delete
            tier: Specific tier to use (overrides auto-routing)

        Returns:
            True if key was deleted
        """
        self.stats["operations"] += 1
        
        try:
            # Use specified tier or auto-route
            if tier:
                connection = redis_pool_manager.get_connection(tier, "write", key)
                self.stats["tier_usage"][tier] += 1
            else:
                connection = self._get_connection(key, "write")
            
            return bool(connection.delete(key))
            
        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Redis DELETE error for key '{key}': {e}")
            return False

    def exists(self, key: str, tier: Optional[CacheTier] = None) -> bool:
        """Check if key exists in Redis.

        Args:
            key: Key to check
            tier: Specific tier to use (overrides auto-routing)

        Returns:
            True if key exists
        """
        self.stats["operations"] += 1
        
        try:
            if tier:
                connection = redis_pool_manager.get_connection(tier, "read", key)
                self.stats["tier_usage"][tier] += 1
            else:
                connection = self._get_connection(key, "read")
            
            return bool(connection.exists(key))
            
        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Redis EXISTS error for key '{key}': {e}")
            return False

    def expire(self, key: str, seconds: int, tier: Optional[CacheTier] = None) -> bool:
        """Set key expiration.

        Args:
            key: Key to set expiration for
            seconds: Expiration time in seconds
            tier: Specific tier to use (overrides auto-routing)

        Returns:
            True if expiration was set
        """
        self.stats["operations"] += 1
        
        try:
            if tier:
                connection = redis_pool_manager.get_connection(tier, "write", key)
                self.stats["tier_usage"][tier] += 1
            else:
                connection = self._get_connection(key, "write")
            
            return bool(connection.expire(key, seconds))
            
        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Redis EXPIRE error for key '{key}': {e}")
            return False

    def publish(self, channel: str, message: Any, tier: Optional[CacheTier] = None) -> int:
        """Publish a message to a channel.

        Args:
            channel: Channel name
            message: Message to publish
            tier: Specific tier to use (defaults to SESSION for pub/sub)

        Returns:
            Number of subscribers that received the message
        """
        self.stats["operations"] += 1
        
        try:
            # Default to session tier for pub/sub operations
            target_tier = tier or CacheTier.SESSION
            connection = redis_pool_manager.get_connection(target_tier, "pubsub", channel)
            self.stats["tier_usage"][target_tier] += 1
            
            serialized = json.dumps(message) if not isinstance(message, str) else message
            return connection.publish(channel, serialized)
            
        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Redis PUBLISH error for channel '{channel}': {e}")
            return 0

    def subscribe(self, *channels: str, tier: Optional[CacheTier] = None):
        """Subscribe to channels.

        Args:
            *channels: Channel names to subscribe to
            tier: Specific tier to use (defaults to SESSION for pub/sub)

        Yields:
            Messages from subscribed channels
        """
        try:
            # Default to session tier for pub/sub operations
            target_tier = tier or CacheTier.SESSION
            pubsub = redis_pool_manager.get_pubsub(target_tier)
            pubsub.subscribe(*channels)
            
            self.stats["tier_usage"][target_tier] += 1

            for message in pubsub.listen():
                if message["type"] == "message":
                    try:
                        data = json.loads(message["data"])
                    except json.JSONDecodeError:
                        data = message["data"]

                    yield {"channel": message["channel"], "data": data}
        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Redis SUBSCRIBE error: {e}")
        finally:
            try:
                pubsub.close()
            except:
                pass

    @contextmanager
    def pipeline(self, key: str, transaction: bool = True, tier: Optional[CacheTier] = None):
        """Get Redis pipeline for batch operations.

        Args:
            key: Representative key for tier routing
            transaction: Whether to use transactions
            tier: Specific tier to use (overrides auto-routing)

        Yields:
            Redis pipeline object
        """
        try:
            if tier:
                target_tier = tier
                self.stats["tier_usage"][tier] += 1
            else:
                target_tier = self._route_key_to_tier(key)
                self.stats["tier_usage"][target_tier] += 1
            
            with redis_pool_manager.get_pipeline(target_tier, transaction) as pipeline:
                yield pipeline
                
        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Redis PIPELINE error: {e}")
            raise

    def ping(self, tier: Optional[CacheTier] = None) -> Dict[str, bool]:
        """Check Redis connection health.

        Args:
            tier: Specific tier to ping (pings all tiers if None)

        Returns:
            Dictionary of tier health status
        """
        results = {}
        
        tiers_to_check = [tier] if tier else list(CacheTier)
        
        for check_tier in tiers_to_check:
            try:
                connection = redis_pool_manager.get_connection(check_tier, "read")
                results[check_tier.value] = connection.ping()
            except Exception as e:
                results[check_tier.value] = False
                logger.error(f"Ping failed for {check_tier.value} tier: {e}")
        
        return results

    def get_stats(self) -> Dict[str, Any]:
        """Get client usage statistics."""
        
        # Get pool manager stats
        pool_stats = redis_pool_manager.get_stats()
        
        return {
            "client_stats": self.stats,
            "pool_stats": pool_stats,
            "routing_patterns": {
                tier.value: patterns 
                for tier, patterns in self.KEY_ROUTING_PATTERNS.items()
            }
        }

    def close(self) -> None:
        """Close Redis connections."""
        if self._fallback_client:
            self._fallback_client.close()
            self._fallback_client = None
        
        # Pool manager handles its own cleanup
        logger.info("Closed Auriel Redis client")


# Backward compatible Redis client (legacy wrapper)
class RedisClient:
    """Legacy Redis client wrapper for backward compatibility."""

    def __init__(self, url: Optional[str] = None):
        """Initialize legacy Redis client wrapper."""
        self._auriel_client = AurielRedisClient(fallback_url=url)
        logger.warning("Using legacy RedisClient - consider upgrading to AurielRedisClient")

    @property
    def client(self) -> redis.Redis:
        """Get fallback Redis client for legacy compatibility."""
        return self._auriel_client._get_fallback_client()

    def set(self, key: str, value: Any, expire: Optional[int] = None) -> bool:
        """Legacy set method."""
        return self._auriel_client.set(key, value, expire)

    def get(self, key: str) -> Optional[Any]:
        """Legacy get method."""
        return self._auriel_client.get(key)

    def delete(self, key: str) -> bool:
        """Legacy delete method."""
        return self._auriel_client.delete(key)

    def publish(self, channel: str, message: Any) -> int:
        """Legacy publish method."""
        return self._auriel_client.publish(channel, message)

    def subscribe(self, *channels: str):
        """Legacy subscribe method."""
        return self._auriel_client.subscribe(*channels)

    def ping(self) -> bool:
        """Legacy ping method."""
        results = self._auriel_client.ping()
        return any(results.values())

    def close(self) -> None:
        """Legacy close method."""
        self._auriel_client.close()


# Global instances
auriel_redis_client = AurielRedisClient()
redis_client = RedisClient()  # Legacy compatibility


# Convenience functions for tier-specific operations
def video_cache() -> AurielRedisClient:
    """Get Redis client optimized for video operations."""
    client = AurielRedisClient(default_tier=CacheTier.VIDEO)
    return client


def ai_cache() -> AurielRedisClient:
    """Get Redis client optimized for AI operations."""
    client = AurielRedisClient(default_tier=CacheTier.AI)
    return client


def session_cache() -> AurielRedisClient:
    """Get Redis client optimized for session operations."""
    client = AurielRedisClient(default_tier=CacheTier.SESSION)
    return client