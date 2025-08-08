"""Distributed rate limiting implementation with Redis support."""

import json
import logging
import time
from typing import Dict, Optional, Union, Tuple
from datetime import datetime, timedelta
import hashlib

logger = logging.getLogger(__name__)

# Import Redis client if available
try:
    from ...core.redis_client import get_redis_client
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available, falling back to in-memory rate limiting")

from .rate_limiter import RateLimiter


class DistributedRateLimiter:
    """
    Distributed rate limiter with Redis backend and local fallback.
    Supports multiple rate limiting strategies and configurable windows.
    """
    
    def __init__(
        self,
        max_calls: int = 100,
        time_window: int = 60,
        burst_size: Optional[int] = None,
        namespace: str = "rate_limit",
        use_redis: bool = True
    ):
        """
        Initialize distributed rate limiter.
        
        Args:
            max_calls: Maximum number of calls allowed in time window
            time_window: Time window in seconds
            burst_size: Optional burst allowance (defaults to max_calls/10)
            namespace: Redis key namespace
            use_redis: Whether to use Redis (falls back to local if False or unavailable)
        """
        self.max_calls = max_calls
        self.time_window = time_window
        self.burst_size = burst_size or max(1, max_calls // 10)
        self.namespace = namespace
        self.use_redis = use_redis and REDIS_AVAILABLE
        
        # Local fallback
        self.local_limiter = RateLimiter(max_calls, time_window)
        
        # Redis client
        self._redis_client = None
        if self.use_redis:
            try:
                self._redis_client = get_redis_client()
                # Test connection
                self._redis_client.ping()
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                self.use_redis = False
        
        # Configuration for different rate limiting strategies
        self.strategies = {
            'fixed_window': self._fixed_window_check,
            'sliding_window': self._sliding_window_check,
            'token_bucket': self._token_bucket_check
        }
        self.strategy = 'sliding_window'  # Default strategy
    
    def _get_redis_key(self, identifier: str, suffix: str = "") -> str:
        """Generate Redis key for identifier."""
        # Hash identifier for consistent key length
        hashed_id = hashlib.sha256(identifier.encode()).hexdigest()[:16]
        key = f"{self.namespace}:{hashed_id}"
        if suffix:
            key += f":{suffix}"
        return key
    
    def is_allowed(
        self,
        identifier: str,
        cost: int = 1,
        strategy: Optional[str] = None
    ) -> bool:
        """
        Check if request is allowed for the given identifier.
        
        Args:
            identifier: Unique identifier (e.g., user ID, IP address)
            cost: Cost of this request (default 1)
            strategy: Rate limiting strategy to use
            
        Returns:
            True if request is allowed, False otherwise
        """
        if not self.use_redis or not self._redis_client:
            # Fall back to local rate limiter
            return self.local_limiter.is_allowed(identifier)
        
        try:
            strategy = strategy or self.strategy
            if strategy not in self.strategies:
                raise ValueError(f"Unknown strategy: {strategy}")
            
            return self.strategies[strategy](identifier, cost)
            
        except Exception as e:
            logger.error(f"Redis rate limit check failed: {e}")
            # Fall back to local limiter
            return self.local_limiter.is_allowed(identifier)
    
    def _fixed_window_check(self, identifier: str, cost: int) -> bool:
        """Fixed window rate limiting."""
        key = self._get_redis_key(identifier, "fixed")
        now = int(time.time())
        window_start = now - (now % self.time_window)
        
        # Use pipeline for atomic operations
        pipe = self._redis_client.pipeline()
        pipe.zadd(key, {f"{now}:{cost}": now})
        pipe.zremrangebyscore(key, 0, window_start - 1)
        pipe.zrange(key, 0, -1, withscores=True)
        pipe.expire(key, self.time_window * 2)
        
        results = pipe.execute()
        entries = results[2]
        
        # Calculate total cost in window
        total_cost = sum(int(member.decode().split(':')[1]) for member, _ in entries)
        
        if total_cost > self.max_calls:
            logger.warning(f"Rate limit exceeded for {identifier} (fixed window)")
            return False
        
        return True
    
    def _sliding_window_check(self, identifier: str, cost: int) -> bool:
        """Sliding window rate limiting with millisecond precision."""
        key = self._get_redis_key(identifier, "sliding")
        now = time.time()
        window_start = now - self.time_window
        
        # Lua script for atomic sliding window check
        lua_script = """
        local key = KEYS[1]
        local now = tonumber(ARGV[1])
        local window_start = tonumber(ARGV[2])
        local max_calls = tonumber(ARGV[3])
        local cost = tonumber(ARGV[4])
        local ttl = tonumber(ARGV[5])
        
        -- Remove old entries
        redis.call('ZREMRANGEBYSCORE', key, 0, window_start)
        
        -- Count current entries
        local current_count = 0
        local entries = redis.call('ZRANGE', key, 0, -1, 'WITHSCORES')
        for i = 1, #entries, 2 do
            local entry_cost = tonumber(string.match(entries[i], ':(%d+)$') or '1')
            current_count = current_count + entry_cost
        end
        
        -- Check if adding new request would exceed limit
        if current_count + cost > max_calls then
            return 0
        end
        
        -- Add new entry
        redis.call('ZADD', key, now, now .. ':' .. cost)
        redis.call('EXPIRE', key, ttl)
        
        return 1
        """
        
        try:
            # Register script if not already done
            if not hasattr(self, '_sliding_window_script'):
                self._sliding_window_script = self._redis_client.register_script(lua_script)
            
            result = self._sliding_window_script(
                keys=[key],
                args=[now, window_start, self.max_calls, cost, self.time_window * 2]
            )
            
            if not result:
                logger.warning(f"Rate limit exceeded for {identifier} (sliding window)")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Sliding window check failed: {e}")
            return False
    
    def _token_bucket_check(self, identifier: str, cost: int) -> bool:
        """Token bucket rate limiting with burst support."""
        key = self._get_redis_key(identifier, "bucket")
        now = time.time()
        
        # Lua script for atomic token bucket
        lua_script = """
        local key = KEYS[1]
        local now = tonumber(ARGV[1])
        local capacity = tonumber(ARGV[2])
        local refill_rate = tonumber(ARGV[3])
        local cost = tonumber(ARGV[4])
        local burst_size = tonumber(ARGV[5])
        local ttl = tonumber(ARGV[6])
        
        -- Get current bucket state
        local bucket = redis.call('HMGET', key, 'tokens', 'last_refill')
        local tokens = tonumber(bucket[1] or capacity)
        local last_refill = tonumber(bucket[2] or now)
        
        -- Calculate tokens to add based on time passed
        local time_passed = now - last_refill
        local new_tokens = time_passed * refill_rate
        tokens = math.min(capacity + burst_size, tokens + new_tokens)
        
        -- Check if enough tokens
        if tokens < cost then
            return 0
        end
        
        -- Deduct tokens
        tokens = tokens - cost
        
        -- Update bucket
        redis.call('HMSET', key, 'tokens', tokens, 'last_refill', now)
        redis.call('EXPIRE', key, ttl)
        
        return 1
        """
        
        try:
            # Register script if not already done
            if not hasattr(self, '_token_bucket_script'):
                self._token_bucket_script = self._redis_client.register_script(lua_script)
            
            # Calculate refill rate (tokens per second)
            refill_rate = self.max_calls / self.time_window
            
            result = self._token_bucket_script(
                keys=[key],
                args=[
                    now,
                    self.max_calls,  # capacity
                    refill_rate,
                    cost,
                    self.burst_size,
                    self.time_window * 2  # TTL
                ]
            )
            
            if not result:
                logger.warning(f"Rate limit exceeded for {identifier} (token bucket)")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Token bucket check failed: {e}")
            return False
    
    def get_limit_info(self, identifier: str) -> Dict[str, Union[int, float, str]]:
        """
        Get current rate limit information for identifier.
        
        Args:
            identifier: Unique identifier
            
        Returns:
            Dictionary with limit information
        """
        info = {
            'limit': self.max_calls,
            'window': self.time_window,
            'strategy': self.strategy
        }
        
        if not self.use_redis or not self._redis_client:
            # Use local limiter info
            info['remaining'] = self.local_limiter.get_remaining_calls(identifier)
            info['reset_time'] = self.local_limiter.reset_time(identifier)
            return info
        
        try:
            if self.strategy == 'sliding_window':
                key = self._get_redis_key(identifier, "sliding")
                now = time.time()
                window_start = now - self.time_window
                
                # Count current usage
                pipe = self._redis_client.pipeline()
                pipe.zremrangebyscore(key, 0, window_start)
                pipe.zrange(key, 0, -1)
                results = pipe.execute()
                
                entries = results[1]
                current_usage = sum(
                    int(entry.decode().split(':')[1] if ':' in entry.decode() else '1')
                    for entry in entries
                )
                
                info['remaining'] = max(0, self.max_calls - current_usage)
                info['current_usage'] = current_usage
                
                # Get oldest entry for reset time
                if entries:
                    oldest_score = self._redis_client.zscore(key, entries[0])
                    if oldest_score:
                        info['reset_time'] = max(0, oldest_score + self.time_window - now)
                
            elif self.strategy == 'token_bucket':
                key = self._get_redis_key(identifier, "bucket")
                bucket_info = self._redis_client.hgetall(key)
                
                if bucket_info:
                    tokens = float(bucket_info.get(b'tokens', self.max_calls))
                    last_refill = float(bucket_info.get(b'last_refill', time.time()))
                    
                    # Calculate current tokens
                    time_passed = time.time() - last_refill
                    refill_rate = self.max_calls / self.time_window
                    current_tokens = min(
                        self.max_calls + self.burst_size,
                        tokens + (time_passed * refill_rate)
                    )
                    
                    info['remaining'] = int(current_tokens)
                    info['burst_remaining'] = max(0, int(current_tokens - self.max_calls))
                else:
                    info['remaining'] = self.max_calls
                    info['burst_remaining'] = self.burst_size
            
        except Exception as e:
            logger.error(f"Failed to get limit info: {e}")
            
        return info
    
    def reset_limit(self, identifier: str):
        """
        Reset rate limit for identifier.
        
        Args:
            identifier: Unique identifier
        """
        if not self.use_redis or not self._redis_client:
            # Reset local limiter
            if identifier in self.local_limiter.calls:
                del self.local_limiter.calls[identifier]
            return
        
        try:
            # Delete all keys for this identifier
            keys = [
                self._get_redis_key(identifier, suffix)
                for suffix in ["fixed", "sliding", "bucket"]
            ]
            self._redis_client.delete(*keys)
            logger.info(f"Reset rate limit for {identifier}")
            
        except Exception as e:
            logger.error(f"Failed to reset limit: {e}")
    
    def set_custom_limit(
        self,
        identifier: str,
        max_calls: int,
        time_window: int,
        duration: Optional[int] = None
    ):
        """
        Set a custom rate limit for a specific identifier.
        
        Args:
            identifier: Unique identifier
            max_calls: Custom max calls
            time_window: Custom time window
            duration: How long the custom limit should last (seconds)
        """
        if not self.use_redis or not self._redis_client:
            logger.warning("Custom limits require Redis")
            return
        
        try:
            custom_key = self._get_redis_key(identifier, "custom")
            custom_config = {
                'max_calls': max_calls,
                'time_window': time_window,
                'created_at': time.time()
            }
            
            self._redis_client.hset(
                custom_key,
                mapping={k: str(v) for k, v in custom_config.items()}
            )
            
            if duration:
                self._redis_client.expire(custom_key, duration)
            
            logger.info(f"Set custom limit for {identifier}: {max_calls}/{time_window}s")
            
        except Exception as e:
            logger.error(f"Failed to set custom limit: {e}")
    
    def get_usage_stats(self, identifier: str) -> Dict[str, any]:
        """
        Get detailed usage statistics for an identifier.
        
        Args:
            identifier: Unique identifier
            
        Returns:
            Dictionary with usage statistics
        """
        stats = {
            'identifier': identifier,
            'timestamp': datetime.now().isoformat(),
            'strategy': self.strategy
        }
        
        if not self.use_redis or not self._redis_client:
            return stats
        
        try:
            # Get usage pattern over last hour
            key = self._get_redis_key(identifier, "sliding")
            now = time.time()
            hour_ago = now - 3600
            
            # Get all entries in the last hour
            entries = self._redis_client.zrangebyscore(
                key, hour_ago, now, withscores=True
            )
            
            if entries:
                # Calculate usage statistics
                usage_times = [score for _, score in entries]
                usage_costs = [
                    int(member.decode().split(':')[1] if ':' in member.decode() else '1')
                    for member, _ in entries
                ]
                
                stats['total_requests_hour'] = len(entries)
                stats['total_cost_hour'] = sum(usage_costs)
                stats['average_cost'] = sum(usage_costs) / len(usage_costs)
                stats['peak_usage_window'] = self._calculate_peak_usage(entries)
                
                # Usage distribution
                stats['usage_distribution'] = self._calculate_usage_distribution(usage_times)
            
        except Exception as e:
            logger.error(f"Failed to get usage stats: {e}")
        
        return stats
    
    def _calculate_peak_usage(self, entries: list) -> Dict[str, any]:
        """Calculate peak usage window."""
        if not entries:
            return {}
        
        # Group by time windows
        window_usage = {}
        for member, score in entries:
            window_key = int(score // self.time_window) * self.time_window
            cost = int(member.decode().split(':')[1] if ':' in member.decode() else '1')
            window_usage[window_key] = window_usage.get(window_key, 0) + cost
        
        if window_usage:
            peak_window = max(window_usage, key=window_usage.get)
            return {
                'start': datetime.fromtimestamp(peak_window).isoformat(),
                'end': datetime.fromtimestamp(peak_window + self.time_window).isoformat(),
                'requests': window_usage[peak_window]
            }
        
        return {}
    
    def _calculate_usage_distribution(self, usage_times: list) -> Dict[str, int]:
        """Calculate usage distribution by time periods."""
        distribution = {
            'last_minute': 0,
            'last_5_minutes': 0,
            'last_15_minutes': 0,
            'last_30_minutes': 0,
            'last_hour': 0
        }
        
        now = time.time()
        for timestamp in usage_times:
            age = now - timestamp
            if age <= 60:
                distribution['last_minute'] += 1
            if age <= 300:
                distribution['last_5_minutes'] += 1
            if age <= 900:
                distribution['last_15_minutes'] += 1
            if age <= 1800:
                distribution['last_30_minutes'] += 1
            if age <= 3600:
                distribution['last_hour'] += 1
        
        return distribution