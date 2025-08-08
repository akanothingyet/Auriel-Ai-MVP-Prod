"""
Advanced API Rate Limiting Implementation for Auriel AI
Provides flexible rate limiting with Redis backend and multiple strategies
"""

import time
import json
import hashlib
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import redis
from functools import wraps
import asyncio
import logging

logger = logging.getLogger(__name__)


class RateLimitStrategy(Enum):
    """Rate limiting strategies"""
    FIXED_WINDOW = "fixed_window"
    SLIDING_WINDOW = "sliding_window"
    TOKEN_BUCKET = "token_bucket"
    LEAKY_BUCKET = "leaky_bucket"
    ADAPTIVE = "adaptive"  # Adjusts based on system load


@dataclass
class RateLimitConfig:
    """Rate limit configuration"""
    requests: int  # Number of requests allowed
    window: int  # Time window in seconds
    strategy: RateLimitStrategy = RateLimitStrategy.SLIDING_WINDOW
    burst_size: Optional[int] = None  # For token bucket
    cost: int = 1  # Request cost (for weighted limits)
    
    # Tier-based limits
    tier_multipliers: Dict[str, float] = None
    
    def __post_init__(self):
        if self.tier_multipliers is None:
            self.tier_multipliers = {
                "free": 1.0,
                "basic": 2.0,
                "pro": 5.0,
                "enterprise": 10.0
            }


class RateLimiter:
    """Advanced rate limiter with multiple strategies"""
    
    # Default limits for different endpoints
    DEFAULT_LIMITS = {
        # Authentication endpoints (strict)
        "/api/auth/login": RateLimitConfig(5, 300),  # 5 per 5 minutes
        "/api/auth/register": RateLimitConfig(3, 3600),  # 3 per hour
        "/api/auth/reset-password": RateLimitConfig(3, 900),  # 3 per 15 minutes
        
        # Video processing (resource intensive)
        "/api/videos/upload": RateLimitConfig(10, 3600, burst_size=3),  # 10 per hour
        "/api/videos/process": RateLimitConfig(5, 3600, cost=10),  # 5 per hour
        "/api/videos/analyze": RateLimitConfig(20, 3600, cost=5),  # 20 per hour
        
        # API endpoints (normal)
        "/api/*": RateLimitConfig(100, 60),  # 100 per minute
        
        # Search (can be expensive)
        "/api/search": RateLimitConfig(30, 60, cost=2),  # 30 per minute
        
        # ML inference
        "/api/ml/predict": RateLimitConfig(50, 3600, cost=5),  # 50 per hour
        "/api/ml/train": RateLimitConfig(2, 86400, cost=100),  # 2 per day
    }
    
    # DDoS protection thresholds
    DDOS_THRESHOLDS = {
        "requests_per_second": 100,  # Trigger if > 100 req/sec from single IP
        "unique_ips_threshold": 1000,  # Alert if > 1000 unique IPs in window
        "error_rate_threshold": 0.5,  # Alert if error rate > 50%
    }
    
    def __init__(self,
                 redis_client: redis.Redis,
                 default_limit: Optional[RateLimitConfig] = None,
                 enable_adaptive: bool = True):
        """
        Initialize rate limiter
        
        Args:
            redis_client: Redis client for storage
            default_limit: Default rate limit config
            enable_adaptive: Enable adaptive rate limiting
        """
        self.redis = redis_client
        self.default_limit = default_limit or RateLimitConfig(60, 60)  # 60/min default
        self.enable_adaptive = enable_adaptive
        
        # Load custom limits
        self.custom_limits = {}
        self._load_custom_limits()
        
        # Track system metrics for adaptive limiting
        self.system_metrics = {
            "cpu_usage": 0.0,
            "memory_usage": 0.0,
            "active_requests": 0,
            "error_rate": 0.0
        }
    
    def _load_custom_limits(self):
        """Load custom rate limits from Redis"""
        try:
            custom_data = self.redis.get("rate_limits:custom")
            if custom_data:
                self.custom_limits = json.loads(custom_data)
        except Exception as e:
            logger.error(f"Failed to load custom limits: {e}")
    
    def get_limit_config(self, endpoint: str, user_tier: str = "free") -> RateLimitConfig:
        """Get rate limit configuration for endpoint"""
        # Check custom limits first
        if endpoint in self.custom_limits:
            config_data = self.custom_limits[endpoint]
            config = RateLimitConfig(**config_data)
        else:
            # Find matching pattern
            config = None
            for pattern, limit_config in self.DEFAULT_LIMITS.items():
                if self._match_endpoint(endpoint, pattern):
                    config = limit_config
                    break
            
            if not config:
                config = self.default_limit
        
        # Apply tier multiplier
        if user_tier in config.tier_multipliers:
            multiplier = config.tier_multipliers[user_tier]
            config.requests = int(config.requests * multiplier)
            if config.burst_size:
                config.burst_size = int(config.burst_size * multiplier)
        
        # Apply adaptive scaling if enabled
        if self.enable_adaptive:
            config = self._apply_adaptive_scaling(config)
        
        return config
    
    def _match_endpoint(self, endpoint: str, pattern: str) -> bool:
        """Check if endpoint matches pattern"""
        if pattern.endswith("*"):
            return endpoint.startswith(pattern[:-1])
        return endpoint == pattern
    
    def _apply_adaptive_scaling(self, config: RateLimitConfig) -> RateLimitConfig:
        """Apply adaptive scaling based on system metrics"""
        # Calculate scaling factor based on system load
        cpu_factor = 1.0 - (self.system_metrics["cpu_usage"] / 100.0) * 0.5
        memory_factor = 1.0 - (self.system_metrics["memory_usage"] / 100.0) * 0.5
        error_factor = 1.0 - min(self.system_metrics["error_rate"], 0.5)
        
        scaling_factor = min(cpu_factor, memory_factor, error_factor)
        scaling_factor = max(0.1, scaling_factor)  # Minimum 10% of original
        
        # Apply scaling
        config.requests = int(config.requests * scaling_factor)
        if config.burst_size:
            config.burst_size = int(config.burst_size * scaling_factor)
        
        return config
    
    def check_rate_limit(self,
                        identifier: str,
                        endpoint: str,
                        user_tier: str = "free",
                        cost: Optional[int] = None) -> Tuple[bool, Dict[str, Any]]:
        """
        Check if request is within rate limit
        
        Args:
            identifier: User/IP identifier
            endpoint: API endpoint
            user_tier: User subscription tier
            cost: Custom cost for this request
            
        Returns:
            Tuple of (allowed, info_dict)
        """
        config = self.get_limit_config(endpoint, user_tier)
        
        # Use custom cost if provided
        request_cost = cost or config.cost
        
        # Generate key
        key = self._generate_key(identifier, endpoint)
        
        # Check based on strategy
        if config.strategy == RateLimitStrategy.FIXED_WINDOW:
            return self._check_fixed_window(key, config, request_cost)
        elif config.strategy == RateLimitStrategy.SLIDING_WINDOW:
            return self._check_sliding_window(key, config, request_cost)
        elif config.strategy == RateLimitStrategy.TOKEN_BUCKET:
            return self._check_token_bucket(key, config, request_cost)
        elif config.strategy == RateLimitStrategy.LEAKY_BUCKET:
            return self._check_leaky_bucket(key, config, request_cost)
        else:
            return self._check_sliding_window(key, config, request_cost)
    
    def _generate_key(self, identifier: str, endpoint: str) -> str:
        """Generate Redis key for rate limit"""
        endpoint_hash = hashlib.md5(endpoint.encode()).hexdigest()[:8]
        return f"rate_limit:{identifier}:{endpoint_hash}"
    
    def _check_fixed_window(self,
                           key: str,
                           config: RateLimitConfig,
                           cost: int) -> Tuple[bool, Dict[str, Any]]:
        """Fixed window rate limiting"""
        # Get current window
        window_start = int(time.time() / config.window) * config.window
        window_key = f"{key}:{window_start}"
        
        # Check current count
        current = self.redis.get(window_key)
        current_count = int(current) if current else 0
        
        if current_count + cost > config.requests:
            return False, {
                "limit": config.requests,
                "remaining": max(0, config.requests - current_count),
                "reset": window_start + config.window,
                "retry_after": window_start + config.window - int(time.time())
            }
        
        # Increment counter
        pipe = self.redis.pipeline()
        pipe.incrby(window_key, cost)
        pipe.expire(window_key, config.window)
        pipe.execute()
        
        return True, {
            "limit": config.requests,
            "remaining": config.requests - (current_count + cost),
            "reset": window_start + config.window
        }
    
    def _check_sliding_window(self,
                             key: str,
                             config: RateLimitConfig,
                             cost: int) -> Tuple[bool, Dict[str, Any]]:
        """Sliding window rate limiting using sorted sets"""
        now = time.time()
        window_start = now - config.window
        
        # Remove old entries
        self.redis.zremrangebyscore(key, 0, window_start)
        
        # Count requests in window
        current_count = self.redis.zcard(key)
        
        # Calculate weighted count if costs vary
        if cost > 1:
            # Get all entries and sum their scores (costs)
            entries = self.redis.zrange(key, 0, -1, withscores=True)
            current_count = sum(score for _, score in entries)
        
        if current_count + cost > config.requests:
            # Get oldest entry for retry calculation
            oldest = self.redis.zrange(key, 0, 0, withscores=True)
            retry_after = int(oldest[0][1] + config.window - now) if oldest else 0
            
            return False, {
                "limit": config.requests,
                "remaining": max(0, config.requests - current_count),
                "reset": int(now + config.window),
                "retry_after": max(0, retry_after)
            }
        
        # Add new request
        # Use timestamp as score and cost as member value
        self.redis.zadd(key, {f"{now}:{cost}": now})
        self.redis.expire(key, config.window)
        
        return True, {
            "limit": config.requests,
            "remaining": config.requests - (current_count + cost),
            "reset": int(now + config.window)
        }
    
    def _check_token_bucket(self,
                           key: str,
                           config: RateLimitConfig,
                           cost: int) -> Tuple[bool, Dict[str, Any]]:
        """Token bucket rate limiting"""
        now = time.time()
        bucket_key = f"{key}:bucket"
        
        # Get current bucket state
        bucket_data = self.redis.get(bucket_key)
        if bucket_data:
            bucket = json.loads(bucket_data)
            tokens = bucket["tokens"]
            last_update = bucket["last_update"]
        else:
            tokens = config.burst_size or config.requests
            last_update = now
        
        # Calculate tokens to add
        time_passed = now - last_update
        refill_rate = config.requests / config.window
        tokens_to_add = time_passed * refill_rate
        
        # Update tokens (capped at burst size)
        max_tokens = config.burst_size or config.requests
        tokens = min(max_tokens, tokens + tokens_to_add)
        
        if tokens < cost:
            # Calculate when enough tokens will be available
            tokens_needed = cost - tokens
            retry_after = int(tokens_needed / refill_rate)
            
            return False, {
                "limit": config.requests,
                "burst": max_tokens,
                "remaining": int(tokens),
                "retry_after": retry_after
            }
        
        # Consume tokens
        tokens -= cost
        
        # Save bucket state
        bucket = {
            "tokens": tokens,
            "last_update": now
        }
        self.redis.setex(bucket_key, config.window * 2, json.dumps(bucket))
        
        return True, {
            "limit": config.requests,
            "burst": max_tokens,
            "remaining": int(tokens)
        }
    
    def _check_leaky_bucket(self,
                           key: str,
                           config: RateLimitConfig,
                           cost: int) -> Tuple[bool, Dict[str, Any]]:
        """Leaky bucket rate limiting"""
        now = time.time()
        bucket_key = f"{key}:leaky"
        
        # Get current water level
        water_data = self.redis.get(bucket_key)
        if water_data:
            bucket = json.loads(water_data)
            water_level = bucket["level"]
            last_leak = bucket["last_leak"]
        else:
            water_level = 0
            last_leak = now
        
        # Calculate water leaked
        time_passed = now - last_leak
        leak_rate = config.requests / config.window
        water_leaked = time_passed * leak_rate
        
        # Update water level
        water_level = max(0, water_level - water_leaked)
        
        # Check if bucket would overflow
        if water_level + cost > config.requests:
            # Calculate when there will be enough space
            overflow = (water_level + cost) - config.requests
            retry_after = int(overflow / leak_rate)
            
            return False, {
                "limit": config.requests,
                "current_level": water_level,
                "retry_after": retry_after
            }
        
        # Add water
        water_level += cost
        
        # Save bucket state
        bucket = {
            "level": water_level,
            "last_leak": now
        }
        self.redis.setex(bucket_key, config.window * 2, json.dumps(bucket))
        
        return True, {
            "limit": config.requests,
            "current_level": water_level,
            "remaining": config.requests - water_level
        }
    
    def reset_limits(self, identifier: str, endpoint: Optional[str] = None):
        """Reset rate limits for identifier"""
        if endpoint:
            key = self._generate_key(identifier, endpoint)
            self.redis.delete(key)
            self.redis.delete(f"{key}:*")
        else:
            # Reset all limits for identifier
            pattern = f"rate_limit:{identifier}:*"
            for key in self.redis.scan_iter(match=pattern):
                self.redis.delete(key)
    
    def get_usage_stats(self, identifier: str) -> Dict[str, Any]:
        """Get usage statistics for identifier"""
        stats = {}
        pattern = f"rate_limit:{identifier}:*"
        
        for key in self.redis.scan_iter(match=pattern):
            # Extract endpoint from key
            parts = key.split(":")
            if len(parts) >= 3:
                endpoint_hash = parts[2]
                
                # Get current usage
                if key.endswith(":bucket") or key.endswith(":leaky"):
                    data = self.redis.get(key)
                    if data:
                        stats[endpoint_hash] = json.loads(data)
                else:
                    # For sliding window
                    count = self.redis.zcard(key)
                    stats[endpoint_hash] = {"requests": count}
        
        return stats
    
    def update_system_metrics(self, metrics: Dict[str, float]):
        """Update system metrics for adaptive limiting"""
        self.system_metrics.update(metrics)
        
        # Store in Redis for distributed systems
        self.redis.setex(
            "rate_limit:system_metrics",
            60,
            json.dumps(self.system_metrics)
        )
    
    def set_custom_limit(self, endpoint: str, config: RateLimitConfig):
        """Set custom rate limit for endpoint"""
        self.custom_limits[endpoint] = {
            "requests": config.requests,
            "window": config.window,
            "strategy": config.strategy.value,
            "burst_size": config.burst_size,
            "cost": config.cost
        }
        
        # Save to Redis
        self.redis.set(
            "rate_limits:custom",
            json.dumps(self.custom_limits)
        )
    
    def detect_ddos_attack(self, ip_address: str) -> Tuple[bool, Dict[str, Any]]:
        """
        Detect potential DDoS attack patterns
        
        Returns:
            Tuple of (is_attack, attack_info)
        """
        now = time.time()
        window_start = now - 60  # 1 minute window
        
        # Check requests per second from this IP
        ip_key = f"ddos:ip:{ip_address}"
        requests = self.redis.zcount(ip_key, window_start, now)
        rps = requests / 60.0
        
        attack_info = {
            "ip_address": ip_address,
            "requests_per_second": rps,
            "timestamp": now,
            "severity": "low"
        }
        
        # Check if exceeds threshold
        if rps > self.DDOS_THRESHOLDS["requests_per_second"]:
            attack_info["severity"] = "high"
            attack_info["reason"] = "high_request_rate"
            
            # Log the attack
            self._log_ddos_event(ip_address, attack_info)
            
            return True, attack_info
        
        # Check for distributed attack (many IPs)
        unique_ips = self._count_unique_ips_in_window(60)
        if unique_ips > self.DDOS_THRESHOLDS["unique_ips_threshold"]:
            attack_info["severity"] = "medium"
            attack_info["reason"] = "distributed_attack"
            attack_info["unique_ips"] = unique_ips
            
            return True, attack_info
        
        # Check error rate
        error_rate = self._calculate_error_rate(60)
        if error_rate > self.DDOS_THRESHOLDS["error_rate_threshold"]:
            attack_info["severity"] = "medium"
            attack_info["reason"] = "high_error_rate"
            attack_info["error_rate"] = error_rate
            
            return True, attack_info
        
        return False, attack_info
    
    def _log_ddos_event(self, ip_address: str, attack_info: Dict[str, Any]):
        """Log DDoS attack event"""
        event = {
            "type": "ddos_attack",
            "ip_address": ip_address,
            "timestamp": time.time(),
            **attack_info
        }
        
        # Store for monitoring
        event_key = f"ddos:events:{int(time.time())}"
        self.redis.setex(event_key, 3600, json.dumps(event))  # 1 hour retention
        
        # Add to global alert stream
        self.redis.lpush("ddos:alerts", json.dumps(event))
        self.redis.ltrim("ddos:alerts", 0, 999)  # Keep last 1000 alerts
        
        logger.warning(f"DDoS attack detected from {ip_address}: {attack_info}")
    
    def _count_unique_ips_in_window(self, window_seconds: int) -> int:
        """Count unique IP addresses in time window"""
        now = time.time()
        window_start = now - window_seconds
        
        # Get all request keys in window
        pattern = "rate_limit:*"
        unique_ips = set()
        
        for key in self.redis.scan_iter(match=pattern):
            # Extract IP from key
            parts = key.decode().split(":")
            if len(parts) >= 2:
                ip = parts[1]
                
                # Check if this IP had requests in window
                if self.redis.zcount(key, window_start, now) > 0:
                    unique_ips.add(ip)
        
        return len(unique_ips)
    
    def _calculate_error_rate(self, window_seconds: int) -> float:
        """Calculate error rate in time window"""
        now = time.time()
        window_start = now - window_seconds
        
        # Get error and success counts from metrics
        errors = self.redis.zcount("metrics:errors", window_start, now)
        total = self.redis.zcount("metrics:requests", window_start, now)
        
        if total == 0:
            return 0.0
        
        return errors / total
    
    def block_ip(self, ip_address: str, duration: int = 3600, reason: str = "DDoS protection"):
        """Block IP address for specified duration"""
        block_key = f"blocked:ip:{ip_address}"
        block_info = {
            "blocked_at": time.time(),
            "duration": duration,
            "reason": reason
        }
        
        self.redis.setex(block_key, duration, json.dumps(block_info))
        
        # Log blocking event
        logger.info(f"Blocked IP {ip_address} for {duration}s: {reason}")
    
    def is_ip_blocked(self, ip_address: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Check if IP address is blocked"""
        block_key = f"blocked:ip:{ip_address}"
        block_data = self.redis.get(block_key)
        
        if block_data:
            block_info = json.loads(block_data)
            return True, block_info
        
        return False, None
    
    def track_request_metrics(self, endpoint: str, status_code: int, response_time: float):
        """Track request metrics for DDoS detection"""
        now = time.time()
        
        # Track total requests
        self.redis.zadd("metrics:requests", {f"{now}:{endpoint}": now})
        
        # Track errors (4xx, 5xx)
        if status_code >= 400:
            self.redis.zadd("metrics:errors", {f"{now}:{endpoint}": now})
        
        # Track response times
        self.redis.zadd("metrics:response_times", {f"{now}:{endpoint}": response_time})
        
        # Clean old metrics (keep 1 hour)
        hour_ago = now - 3600
        self.redis.zremrangebyscore("metrics:requests", 0, hour_ago)
        self.redis.zremrangebyscore("metrics:errors", 0, hour_ago)
        self.redis.zremrangebyscore("metrics:response_times", 0, hour_ago)


# Decorator for rate limiting
def rate_limit(endpoint: Optional[str] = None,
               cost: int = 1,
               key_func: Optional[callable] = None):
    """
    Decorator for rate limiting functions/endpoints
    
    Args:
        endpoint: Override endpoint name
        cost: Request cost
        key_func: Function to extract identifier from args
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Get rate limiter instance
            from backend.core.dependencies import get_rate_limiter
            limiter = get_rate_limiter()
            
            # Get identifier
            if key_func:
                identifier = key_func(*args, **kwargs)
            else:
                # Try to get from request
                request = kwargs.get('request') or (args[0] if args else None)
                identifier = getattr(request, 'client', {}).get('host', 'unknown')
            
            # Get endpoint
            ep = endpoint or func.__name__
            
            # Check rate limit
            allowed, info = limiter.check_rate_limit(identifier, ep, cost=cost)
            
            if not allowed:
                # Rate limit exceeded
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded",
                    headers={
                        "X-RateLimit-Limit": str(info.get("limit", 0)),
                        "X-RateLimit-Remaining": str(info.get("remaining", 0)),
                        "X-RateLimit-Reset": str(info.get("reset", 0)),
                        "Retry-After": str(info.get("retry_after", 0))
                    }
                )
            
            # Add rate limit info to response
            response = await func(*args, **kwargs)
            if hasattr(response, 'headers'):
                response.headers["X-RateLimit-Limit"] = str(info.get("limit", 0))
                response.headers["X-RateLimit-Remaining"] = str(info.get("remaining", 0))
                response.headers["X-RateLimit-Reset"] = str(info.get("reset", 0))
            
            return response
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Similar logic for sync functions
            from backend.core.dependencies import get_rate_limiter
            limiter = get_rate_limiter()
            
            if key_func:
                identifier = key_func(*args, **kwargs)
            else:
                identifier = "unknown"
            
            ep = endpoint or func.__name__
            allowed, info = limiter.check_rate_limit(identifier, ep, cost=cost)
            
            if not allowed:
                raise Exception(f"Rate limit exceeded. Retry after {info.get('retry_after', 0)} seconds")
            
            return func(*args, **kwargs)
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator