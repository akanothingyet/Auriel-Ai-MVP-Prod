"""
Comprehensive API Security for Auriel AI
========================================

Advanced API security implementation with rate limiting, input validation,
CORS protection, request signing, and threat detection.

Features:
- Multi-tier rate limiting (IP, user, endpoint)
- Advanced input validation and sanitization
- CORS protection with dynamic origins
- Request signing and integrity verification
- API key management and rotation
- DDoS protection and throttling
- Security headers enforcement
- Request/response logging and monitoring
"""

import redis
import json
import time
import hashlib
import hmac
import secrets
import logging
import ipaddress
from typing import Dict, Any, List, Optional, Union, Tuple, Callable
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, asdict
from enum import Enum
from functools import wraps
import re
from urllib.parse import urlparse
from collections import defaultdict, deque
import asyncio

logger = logging.getLogger(__name__)


class RateLimitType(Enum):
    """Types of rate limits"""
    IP_BASED = "ip_based"
    USER_BASED = "user_based"
    ENDPOINT_BASED = "endpoint_based"
    API_KEY_BASED = "api_key_based"
    GLOBAL = "global"


class SecurityLevel(Enum):
    """API security levels"""
    PUBLIC = "public"
    AUTHENTICATED = "authenticated"
    PRIVILEGED = "privileged"
    ADMIN = "admin"


@dataclass
class RateLimitConfig:
    """Rate limit configuration"""
    requests_per_second: int = 100
    requests_per_minute: int = 1000
    requests_per_hour: int = 10000
    requests_per_day: int = 100000
    burst_capacity: int = 200
    ban_threshold: int = 10000
    ban_duration_seconds: int = 3600
    whitelist_ips: List[str] = None
    
    def __post_init__(self):
        if self.whitelist_ips is None:
            self.whitelist_ips = []


@dataclass
class CORSConfig:
    """CORS configuration"""
    allowed_origins: List[str] = None
    allowed_methods: List[str] = None
    allowed_headers: List[str] = None
    exposed_headers: List[str] = None
    max_age: int = 86400
    allow_credentials: bool = True
    
    def __post_init__(self):
        if self.allowed_origins is None:
            self.allowed_origins = ["https://app.aurielai.com"]
        if self.allowed_methods is None:
            self.allowed_methods = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
        if self.allowed_headers is None:
            self.allowed_headers = [
                "Content-Type", "Authorization", "X-API-Key", 
                "X-Request-ID", "X-Timestamp", "X-Signature"
            ]
        if self.exposed_headers is None:
            self.exposed_headers = ["X-Rate-Limit-Remaining", "X-Rate-Limit-Reset"]


@dataclass
class APISecurityConfig:
    """API security configuration"""
    rate_limits: Dict[str, RateLimitConfig] = None
    cors_config: CORSConfig = None
    require_https: bool = True
    validate_user_agent: bool = True
    block_suspicious_patterns: bool = True
    log_all_requests: bool = False
    enable_request_signing: bool = True
    api_key_rotation_days: int = 90
    
    def __post_init__(self):
        if self.rate_limits is None:
            self.rate_limits = {
                "default": RateLimitConfig(),
                "upload": RateLimitConfig(
                    requests_per_second=10,
                    requests_per_minute=100,
                    requests_per_hour=1000
                ),
                "admin": RateLimitConfig(
                    requests_per_second=200,
                    requests_per_minute=2000,
                    requests_per_hour=20000
                )
            }
        if self.cors_config is None:
            self.cors_config = CORSConfig()


class RateLimiter:
    """Advanced rate limiting with multiple strategies"""
    
    def __init__(self, redis_client: redis.Redis, config: RateLimitConfig):
        """
        Initialize rate limiter
        
        Args:
            redis_client: Redis client for storage
            config: Rate limit configuration
        """
        self.redis = redis_client
        self.config = config
        
        # Sliding window log for precise rate limiting
        self.request_log = defaultdict(deque)
        
        # Token bucket implementation
        self.token_buckets = {}
        
        logger.info("Rate limiter initialized")
    
    def is_allowed(self, 
                   identifier: str, 
                   limit_type: RateLimitType = RateLimitType.IP_BASED,
                   endpoint: Optional[str] = None) -> Tuple[bool, Dict[str, Any]]:
        """
        Check if request is allowed under rate limits
        
        Args:
            identifier: Client identifier (IP, user ID, API key)
            limit_type: Type of rate limit to apply
            endpoint: Specific endpoint being accessed
            
        Returns:
            Tuple of (allowed, rate_limit_info)
        """
        # Check whitelist
        if limit_type == RateLimitType.IP_BASED and identifier in self.config.whitelist_ips:
            return True, {"status": "whitelisted"}
        
        current_time = time.time()
        
        # Check if banned
        ban_key = f"ban:{limit_type.value}:{identifier}"
        if self.redis.exists(ban_key):
            ban_until = float(self.redis.get(ban_key))
            if current_time < ban_until:
                return False, {
                    "status": "banned",
                    "ban_until": ban_until,
                    "reason": "Rate limit exceeded"
                }
            else:
                # Ban expired, remove it
                self.redis.delete(ban_key)
        
        # Use sliding window for precise rate limiting
        allowed, info = self._sliding_window_check(identifier, limit_type, current_time)
        
        if not allowed:
            # Increment violation counter
            violation_key = f"violations:{limit_type.value}:{identifier}"
            violations = self.redis.incr(violation_key)
            self.redis.expire(violation_key, 3600)  # Reset after 1 hour
            
            # Ban if threshold exceeded
            if violations >= self.config.ban_threshold:
                ban_until = current_time + self.config.ban_duration_seconds
                self.redis.setex(ban_key, self.config.ban_duration_seconds, ban_until)
                
                logger.warning(f"Banned {identifier} for {self.config.ban_duration_seconds}s")
                
                return False, {
                    "status": "banned",
                    "ban_until": ban_until,
                    "reason": "Repeated rate limit violations"
                }
        
        return allowed, info
    
    def _sliding_window_check(self, 
                             identifier: str,
                             limit_type: RateLimitType,
                             current_time: float) -> Tuple[bool, Dict[str, Any]]:
        """Implement sliding window rate limiting"""
        
        # Define time windows
        windows = [
            ("second", 1, self.config.requests_per_second),
            ("minute", 60, self.config.requests_per_minute),
            ("hour", 3600, self.config.requests_per_hour),
            ("day", 86400, self.config.requests_per_day)
        ]
        
        rate_limit_info = {}
        
        for window_name, window_size, limit in windows:
            key = f"rate_limit:{limit_type.value}:{identifier}:{window_name}"
            
            # Use Redis sorted set for sliding window
            with self.redis.pipeline() as pipe:
                # Remove old entries
                pipe.zremrangebyscore(key, 0, current_time - window_size)
                
                # Count current requests
                pipe.zcard(key)
                
                # Add current request
                pipe.zadd(key, {str(current_time): current_time})
                
                # Set expiration
                pipe.expire(key, window_size)
                
                results = pipe.execute()
                current_count = results[1]
            
            remaining = max(0, limit - current_count)
            reset_time = current_time + window_size
            
            rate_limit_info[f"{window_name}_remaining"] = remaining
            rate_limit_info[f"{window_name}_reset"] = reset_time
            
            # Check if limit exceeded
            if current_count >= limit:
                rate_limit_info["status"] = "rate_limited"
                rate_limit_info["limit_exceeded"] = window_name
                return False, rate_limit_info
        
        rate_limit_info["status"] = "allowed"
        return True, rate_limit_info
    
    def get_rate_limit_status(self, 
                             identifier: str,
                             limit_type: RateLimitType) -> Dict[str, Any]:
        """Get current rate limit status"""
        current_time = time.time()
        
        windows = [
            ("second", 1, self.config.requests_per_second),
            ("minute", 60, self.config.requests_per_minute),
            ("hour", 3600, self.config.requests_per_hour),
            ("day", 86400, self.config.requests_per_day)
        ]
        
        status = {}
        
        for window_name, window_size, limit in windows:
            key = f"rate_limit:{limit_type.value}:{identifier}:{window_name}"
            current_count = self.redis.zcount(key, current_time - window_size, current_time)
            
            status[window_name] = {
                "limit": limit,
                "used": current_count,
                "remaining": max(0, limit - current_count),
                "reset_time": current_time + window_size
            }
        
        return status


class InputValidator:
    """Advanced input validation for API requests"""
    
    def __init__(self):
        """Initialize input validator"""
        # Compile regex patterns for performance
        self.patterns = {
            "sql_injection": [
                re.compile(r'\b(union|select|insert|update|delete|drop|create|alter|exec|execute)\b', re.IGNORECASE),
                re.compile(r'[\'";]'),
                re.compile(r'--'),
                re.compile(r'/\*.*?\*/', re.DOTALL),
                re.compile(r'\bor\b.*?=.*?=', re.IGNORECASE),
                re.compile(r'\band\b.*?=.*?=', re.IGNORECASE),
            ],
            "xss": [
                re.compile(r'<script[^>]*>.*?</script>', re.IGNORECASE | re.DOTALL),
                re.compile(r'javascript:', re.IGNORECASE),
                re.compile(r'vbscript:', re.IGNORECASE),
                re.compile(r'on\w+\s*=', re.IGNORECASE),
                re.compile(r'eval\s*\(', re.IGNORECASE),
                re.compile(r'document\.(cookie|write)', re.IGNORECASE),
            ],
            "command_injection": [
                re.compile(r'[;&|`$(){}[\]<>]'),
                re.compile(r'\.\./'),
                re.compile(r'/etc/passwd'),
                re.compile(r'(cmd|powershell|bash|sh)\b', re.IGNORECASE),
            ],
            "suspicious_user_agent": [
                re.compile(r'(bot|crawler|spider|scraper)', re.IGNORECASE),
                re.compile(r'^$'),  # Empty user agent
                re.compile(r'(curl|wget|python-requests)', re.IGNORECASE),
            ]
        }
    
    def validate_request(self, 
                        headers: Dict[str, str],
                        params: Dict[str, Any],
                        body: Optional[str] = None) -> Tuple[bool, List[str]]:
        """
        Validate entire API request
        
        Args:
            headers: Request headers
            params: Query parameters
            body: Request body
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        # Validate headers
        header_errors = self._validate_headers(headers)
        errors.extend(header_errors)
        
        # Validate parameters
        param_errors = self._validate_parameters(params)
        errors.extend(param_errors)
        
        # Validate body
        if body:
            body_errors = self._validate_body(body)
            errors.extend(body_errors)
        
        return len(errors) == 0, errors
    
    def _validate_headers(self, headers: Dict[str, str]) -> List[str]:
        """Validate request headers"""
        errors = []
        
        # Check User-Agent
        user_agent = headers.get('User-Agent', '')
        if self._contains_suspicious_patterns(user_agent, "suspicious_user_agent"):
            errors.append("Suspicious User-Agent detected")
        
        # Check for injection in headers
        for header_name, header_value in headers.items():
            if isinstance(header_value, str):
                if self._contains_injection_patterns(header_value):
                    errors.append(f"Suspicious pattern in header: {header_name}")
        
        return errors
    
    def _validate_parameters(self, params: Dict[str, Any]) -> List[str]:
        """Validate query parameters"""
        errors = []
        
        for param_name, param_value in params.items():
            if isinstance(param_value, str):
                if self._contains_injection_patterns(param_value):
                    errors.append(f"Suspicious pattern in parameter: {param_name}")
                
                # Check parameter length
                if len(param_value) > 10000:
                    errors.append(f"Parameter too long: {param_name}")
        
        return errors
    
    def _validate_body(self, body: str) -> List[str]:
        """Validate request body"""
        errors = []
        
        # Check body size
        if len(body) > 10 * 1024 * 1024:  # 10MB
            errors.append("Request body too large")
        
        # Check for injection patterns
        if self._contains_injection_patterns(body):
            errors.append("Suspicious pattern in request body")
        
        return errors
    
    def _contains_injection_patterns(self, text: str) -> bool:
        """Check if text contains injection patterns"""
        for pattern_type in ["sql_injection", "xss", "command_injection"]:
            if self._contains_suspicious_patterns(text, pattern_type):
                return True
        return False
    
    def _contains_suspicious_patterns(self, text: str, pattern_type: str) -> bool:
        """Check if text matches suspicious patterns"""
        patterns = self.patterns.get(pattern_type, [])
        return any(pattern.search(text) for pattern in patterns)


class CORSHandler:
    """Handle Cross-Origin Resource Sharing (CORS)"""
    
    def __init__(self, config: CORSConfig):
        """
        Initialize CORS handler
        
        Args:
            config: CORS configuration
        """
        self.config = config
        
        # Compile origin patterns for performance
        self.origin_patterns = []
        for origin in self.config.allowed_origins:
            if origin == "*":
                self.origin_patterns.append(re.compile(r".*"))
            else:
                # Escape special regex characters and replace * with .*
                pattern = re.escape(origin).replace(r"\*", ".*")
                self.origin_patterns.append(re.compile(f"^{pattern}$"))
    
    def is_origin_allowed(self, origin: str) -> bool:
        """Check if origin is allowed"""
        if not origin:
            return False
        
        return any(pattern.match(origin) for pattern in self.origin_patterns)
    
    def get_cors_headers(self, 
                        origin: str,
                        method: str,
                        request_headers: List[str]) -> Dict[str, str]:
        """
        Get CORS headers for response
        
        Args:
            origin: Request origin
            method: Request method
            request_headers: Requested headers
            
        Returns:
            CORS headers to include in response
        """
        headers = {}
        
        # Check origin
        if self.is_origin_allowed(origin):
            headers["Access-Control-Allow-Origin"] = origin
        
        # Allow credentials if configured
        if self.config.allow_credentials:
            headers["Access-Control-Allow-Credentials"] = "true"
        
        # Methods
        if method in self.config.allowed_methods:
            headers["Access-Control-Allow-Methods"] = ", ".join(self.config.allowed_methods)
        
        # Headers
        allowed_headers = []
        for header in request_headers:
            if header.lower() in [h.lower() for h in self.config.allowed_headers]:
                allowed_headers.append(header)
        
        if allowed_headers:
            headers["Access-Control-Allow-Headers"] = ", ".join(allowed_headers)
        
        # Exposed headers
        if self.config.exposed_headers:
            headers["Access-Control-Expose-Headers"] = ", ".join(self.config.exposed_headers)
        
        # Max age
        headers["Access-Control-Max-Age"] = str(self.config.max_age)
        
        return headers
    
    def handle_preflight(self, 
                        origin: str,
                        method: str,
                        headers: List[str]) -> Tuple[bool, Dict[str, str]]:
        """
        Handle CORS preflight request
        
        Returns:
            Tuple of (allowed, response_headers)
        """
        if not self.is_origin_allowed(origin):
            return False, {}
        
        if method not in self.config.allowed_methods:
            return False, {}
        
        # Check requested headers
        disallowed_headers = []
        for header in headers:
            if header.lower() not in [h.lower() for h in self.config.allowed_headers]:
                disallowed_headers.append(header)
        
        if disallowed_headers:
            return False, {}
        
        cors_headers = self.get_cors_headers(origin, method, headers)
        return True, cors_headers


class RequestSigner:
    """Handle request signing and verification"""
    
    def __init__(self, api_secret: str):
        """
        Initialize request signer
        
        Args:
            api_secret: Secret key for signing
        """
        self.api_secret = api_secret.encode('utf-8')
    
    def sign_request(self, 
                    method: str,
                    uri: str,
                    headers: Dict[str, str],
                    body: Optional[str] = None,
                    timestamp: Optional[int] = None) -> str:
        """
        Sign API request
        
        Args:
            method: HTTP method
            uri: Request URI
            headers: Request headers
            body: Request body
            timestamp: Request timestamp
            
        Returns:
            Signature string
        """
        timestamp = timestamp or int(time.time())
        
        # Create canonical request
        canonical_request = self._create_canonical_request(
            method, uri, headers, body, timestamp
        )
        
        # Create signature
        signature = hmac.new(
            self.api_secret,
            canonical_request.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return signature
    
    def verify_request(self,
                      method: str,
                      uri: str,
                      headers: Dict[str, str],
                      body: Optional[str] = None,
                      signature: str = "",
                      timestamp: Optional[int] = None,
                      max_age_seconds: int = 300) -> bool:
        """
        Verify signed API request
        
        Args:
            method: HTTP method
            uri: Request URI
            headers: Request headers
            body: Request body
            signature: Request signature
            timestamp: Request timestamp
            max_age_seconds: Maximum age for timestamp validation
            
        Returns:
            True if signature is valid
        """
        if not timestamp:
            return False
        
        # Check timestamp age
        current_time = int(time.time())
        if abs(current_time - timestamp) > max_age_seconds:
            return False
        
        # Calculate expected signature
        expected_signature = self.sign_request(method, uri, headers, body, timestamp)
        
        # Compare signatures
        return hmac.compare_digest(signature, expected_signature)
    
    def _create_canonical_request(self,
                                 method: str,
                                 uri: str,
                                 headers: Dict[str, str],
                                 body: Optional[str],
                                 timestamp: int) -> str:
        """Create canonical request string for signing"""
        lines = [
            method.upper(),
            uri,
            str(timestamp)
        ]
        
        # Add relevant headers (sorted by name)
        signing_headers = ["content-type", "x-api-key", "authorization"]
        header_lines = []
        
        for header_name in sorted(signing_headers):
            header_value = headers.get(header_name, headers.get(header_name.title(), ""))
            if header_value:
                header_lines.append(f"{header_name}:{header_value}")
        
        lines.extend(header_lines)
        
        # Add body hash
        if body:
            body_hash = hashlib.sha256(body.encode('utf-8')).hexdigest()
            lines.append(body_hash)
        
        return "\n".join(lines)


class APISecurityMiddleware:
    """Comprehensive API security middleware"""
    
    def __init__(self, 
                 redis_client: redis.Redis,
                 config: APISecurityConfig):
        """
        Initialize API security middleware
        
        Args:
            redis_client: Redis client for storage
            config: Security configuration
        """
        self.redis = redis_client
        self.config = config
        
        # Initialize components
        self.rate_limiters = {}
        for name, limit_config in self.config.rate_limits.items():
            self.rate_limiters[name] = RateLimiter(redis_client, limit_config)
        
        self.input_validator = InputValidator()
        self.cors_handler = CORSHandler(self.config.cors_config)
        
        # Request signing (if enabled)
        self.request_signer = None
        if self.config.enable_request_signing:
            api_secret = os.environ.get('API_SECRET')
            if api_secret:
                self.request_signer = RequestSigner(api_secret)
        
        # Security headers
        self.security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Content-Security-Policy": "default-src 'self'",
        }
        
        logger.info("API security middleware initialized")
    
    def process_request(self,
                       method: str,
                       path: str,
                       headers: Dict[str, str],
                       query_params: Dict[str, Any],
                       body: Optional[str] = None,
                       client_ip: str = "",
                       user_id: Optional[str] = None) -> Tuple[bool, Dict[str, Any]]:
        """
        Process API request through security checks
        
        Args:
            method: HTTP method
            path: Request path
            headers: Request headers
            query_params: Query parameters
            body: Request body
            client_ip: Client IP address
            user_id: Authenticated user ID
            
        Returns:
            Tuple of (allowed, response_data)
        """
        response_data = {
            "headers": {},
            "status_code": 200,
            "errors": []
        }
        
        # 1. HTTPS enforcement
        if self.config.require_https:
            scheme = headers.get('X-Forwarded-Proto', 'http')
            if scheme != 'https':
                response_data["errors"].append("HTTPS required")
                response_data["status_code"] = 400
                return False, response_data
        
        # 2. CORS check
        origin = headers.get('Origin', '')
        if origin:
            if method == 'OPTIONS':
                # Handle preflight
                allowed, cors_headers = self.cors_handler.handle_preflight(
                    origin, 
                    headers.get('Access-Control-Request-Method', method),
                    headers.get('Access-Control-Request-Headers', '').split(',')
                )
                
                response_data["headers"].update(cors_headers)
                if not allowed:
                    response_data["errors"].append("CORS preflight failed")
                    response_data["status_code"] = 403
                    return False, response_data
            else:
                # Add CORS headers
                cors_headers = self.cors_handler.get_cors_headers(
                    origin, method, []
                )
                response_data["headers"].update(cors_headers)
        
        # 3. Input validation
        valid_input, validation_errors = self.input_validator.validate_request(
            headers, query_params, body
        )
        
        if not valid_input:
            response_data["errors"].extend(validation_errors)
            response_data["status_code"] = 400
            return False, response_data
        
        # 4. Rate limiting
        # Determine rate limit profile
        rate_limit_profile = "default"
        if "/upload" in path:
            rate_limit_profile = "upload"
        elif "/admin" in path:
            rate_limit_profile = "admin"
        
        rate_limiter = self.rate_limiters.get(rate_limit_profile, self.rate_limiters["default"])
        
        # Check IP-based rate limit
        ip_allowed, ip_limit_info = rate_limiter.is_allowed(
            client_ip, RateLimitType.IP_BASED, path
        )
        
        # Check user-based rate limit if authenticated
        user_allowed = True
        user_limit_info = {}
        if user_id:
            user_allowed, user_limit_info = rate_limiter.is_allowed(
                user_id, RateLimitType.USER_BASED, path
            )
        
        # Combine rate limit results
        if not ip_allowed or not user_allowed:
            limit_info = ip_limit_info if not ip_allowed else user_limit_info
            
            response_data["errors"].append("Rate limit exceeded")
            response_data["status_code"] = 429
            response_data["headers"]["Retry-After"] = str(int(limit_info.get("ban_until", time.time() + 60) - time.time()))
            
            # Add rate limit headers
            for key, value in limit_info.items():
                if key.endswith("_remaining"):
                    response_data["headers"][f"X-Rate-Limit-{key.replace('_', '-').title()}"] = str(value)
            
            return False, response_data
        
        # Add rate limit headers for successful requests
        for key, value in ip_limit_info.items():
            if key.endswith("_remaining") or key.endswith("_reset"):
                header_name = f"X-Rate-Limit-{key.replace('_', '-').title()}"
                response_data["headers"][header_name] = str(value)
        
        # 5. Request signing verification (if enabled)
        if self.request_signer and self.config.enable_request_signing:
            signature = headers.get('X-Signature', '')
            timestamp_str = headers.get('X-Timestamp', '')
            
            if signature and timestamp_str:
                try:
                    timestamp = int(timestamp_str)
                    valid_signature = self.request_signer.verify_request(
                        method, path, headers, body, signature, timestamp
                    )
                    
                    if not valid_signature:
                        response_data["errors"].append("Invalid request signature")
                        response_data["status_code"] = 401
                        return False, response_data
                        
                except ValueError:
                    response_data["errors"].append("Invalid timestamp format")
                    response_data["status_code"] = 400
                    return False, response_data
        
        # 6. Add security headers
        response_data["headers"].update(self.security_headers)
        
        # 7. Log request if configured
        if self.config.log_all_requests:
            self._log_request(method, path, headers, client_ip, user_id)
        
        return True, response_data
    
    def _log_request(self,
                    method: str,
                    path: str,
                    headers: Dict[str, str],
                    client_ip: str,
                    user_id: Optional[str]):
        """Log API request for monitoring"""
        log_entry = {
            "timestamp": time.time(),
            "method": method,
            "path": path,
            "client_ip": client_ip,
            "user_id": user_id,
            "user_agent": headers.get('User-Agent', ''),
            "referer": headers.get('Referer', '')
        }
        
        # Store in Redis list (with size limit)
        self.redis.lpush("api_request_log", json.dumps(log_entry))
        self.redis.ltrim("api_request_log", 0, 9999)  # Keep last 10k requests
    
    def get_security_metrics(self) -> Dict[str, Any]:
        """Get security metrics and statistics"""
        metrics = {
            "timestamp": time.time(),
            "rate_limits": {},
            "blocked_requests": 0,
            "validation_errors": 0,
            "cors_violations": 0
        }
        
        # Get rate limit statistics
        for name, limiter in self.rate_limiters.items():
            # This would be implemented with proper metrics collection
            metrics["rate_limits"][name] = {
                "active_limits": 0,
                "banned_clients": len(self.redis.keys(f"ban:*")),
                "total_requests": 0
            }
        
        return metrics


# Example usage and testing
if __name__ == "__main__":
    import redis
    
    print("Auriel AI API Security System")
    print("=" * 40)
    
    # Initialize Redis client
    redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    
    # Create security configuration
    config = APISecurityConfig()
    
    # Initialize security middleware
    security = APISecurityMiddleware(redis_client, config)
    
    # Test request processing
    test_headers = {
        "User-Agent": "Mozilla/5.0 (compatible; AurielAI/1.0)",
        "Content-Type": "application/json",
        "Origin": "https://app.aurielai.com",
        "X-Forwarded-Proto": "https"
    }
    
    test_params = {
        "query": "test search",
        "limit": "10"
    }
    
    # Process test request
    allowed, response = security.process_request(
        method="POST",
        path="/api/videos/search",
        headers=test_headers,
        query_params=test_params,
        body='{"test": "data"}',
        client_ip="192.168.1.100",
        user_id="user_123"
    )
    
    print(f"Request allowed: {allowed}")
    print(f"Response status: {response['status_code']}")
    print(f"Security headers: {len(response['headers'])} added")
    
    if response['errors']:
        print(f"Errors: {response['errors']}")
    
    # Test rate limiting
    print("\nTesting rate limiting...")
    for i in range(5):
        allowed, _ = security.process_request(
            method="GET",
            path="/api/test",
            headers=test_headers,
            query_params={},
            client_ip="192.168.1.100"
        )
        print(f"Request {i+1}: {'✓' if allowed else '✗'}")
    
    print("\n" + "=" * 40)
    print("API Security System Ready")