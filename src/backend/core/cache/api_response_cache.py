"""
API Response Cache - HTTP-level caching for API responses
========================================================

Advanced HTTP response caching with cache headers, conditional requests,
and intelligent cache control for REST APIs and GraphQL endpoints.
"""

import logging
import hashlib
import json
import gzip
from typing import Dict, Optional, Any, List, Tuple, Union
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import re
from urllib.parse import urlparse, parse_qs

# Import existing cache infrastructure
from .redis_cache import RedisCache
from ..security.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class CacheStrategy(Enum):
    """API response cache strategies"""
    NO_CACHE = "no-cache"                    # Never cache
    PRIVATE = "private"                      # Cache in browser only
    PUBLIC = "public"                        # Cache in proxies and browsers
    IMMUTABLE = "immutable"                  # Never changes (static assets)
    REVALIDATE = "must-revalidate"          # Always revalidate
    PROXY_REVALIDATE = "proxy-revalidate"   # Proxies must revalidate


@dataclass
class CacheRule:
    """Cache rule configuration for API endpoints"""
    pattern: str                            # URL pattern (regex)
    strategy: CacheStrategy
    max_age: int                           # Max age in seconds
    stale_while_revalidate: int = 0        # Serve stale while revalidating
    stale_if_error: int = 0               # Serve stale if error
    vary_headers: List[str] = None         # Headers to vary cache on
    ignore_query_params: List[str] = None  # Query params to ignore
    compress_response: bool = True         # Enable compression
    conditional_requests: bool = True      # Support If-None-Match, If-Modified-Since


class APIResponseCache:
    """
    HTTP-level API response caching with intelligent cache control,
    compression, and conditional request support.
    """
    
    def __init__(self, redis_cache: RedisCache, rate_limiter: Optional[RateLimiter] = None):
        self.redis_cache = redis_cache
        self.rate_limiter = rate_limiter
        
        # Cache rules by priority (first match wins)
        self.cache_rules: List[CacheRule] = []
        
        # Statistics
        self.stats = {
            'cache_hits': 0,
            'cache_misses': 0,
            'conditional_hits': 0,  # 304 Not Modified responses
            'compressed_responses': 0,
            'cache_bypasses': 0
        }
        
        # Compiled regex cache
        self._pattern_cache: Dict[str, re.Pattern] = {}
        
        # Setup default rules
        self._setup_default_rules()
        
        logger.info("APIResponseCache initialized")
    
    def _setup_default_rules(self):
        """Setup default caching rules for common endpoints"""
        default_rules = [
            # Static assets - cache aggressively
            CacheRule(
                pattern=r"^/static/.*\.(js|css|png|jpg|jpeg|gif|svg|ico|woff|woff2)$",
                strategy=CacheStrategy.IMMUTABLE,
                max_age=31536000,  # 1 year
                compress_response=True,
                conditional_requests=True
            ),
            
            # API documentation - cache for 1 hour
            CacheRule(
                pattern=r"^/api/docs/.*$",
                strategy=CacheStrategy.PUBLIC,
                max_age=3600,
                stale_while_revalidate=1800,
                conditional_requests=True
            ),
            
            # User profile data - private cache for 15 minutes
            CacheRule(
                pattern=r"^/api/users/[^/]+/profile$",
                strategy=CacheStrategy.PRIVATE,
                max_age=900,
                vary_headers=["Authorization"],
                conditional_requests=True
            ),
            
            # Video metadata - public cache for 30 minutes
            CacheRule(
                pattern=r"^/api/videos/[^/]+/metadata$",
                strategy=CacheStrategy.PUBLIC,
                max_age=1800,
                stale_while_revalidate=900,
                conditional_requests=True
            ),
            
            # Analytics data - cache for 5 minutes
            CacheRule(
                pattern=r"^/api/analytics/.*$",
                strategy=CacheStrategy.PRIVATE,
                max_age=300,
                vary_headers=["Authorization", "Accept-Encoding"],
                ignore_query_params=["_t", "timestamp"],  # Ignore cache busters
                conditional_requests=True
            ),
            
            # Pattern recognition results - cache for 2 hours
            CacheRule(
                pattern=r"^/api/patterns/.*$",
                strategy=CacheStrategy.PUBLIC,
                max_age=7200,
                stale_while_revalidate=3600,
                conditional_requests=True
            ),
            
            # Real-time data - no cache
            CacheRule(
                pattern=r"^/api/realtime/.*$",
                strategy=CacheStrategy.NO_CACHE,
                max_age=0
            ),
            
            # Upload endpoints - no cache
            CacheRule(
                pattern=r"^/api/.*/upload$",
                strategy=CacheStrategy.NO_CACHE,
                max_age=0
            )
        ]
        
        for rule in default_rules:
            self.add_cache_rule(rule)
    
    def add_cache_rule(self, rule: CacheRule):
        """Add a cache rule"""
        # Compile regex pattern
        try:
            compiled_pattern = re.compile(rule.pattern)
            self._pattern_cache[rule.pattern] = compiled_pattern
        except re.error as e:
            logger.error(f"Invalid regex pattern {rule.pattern}: {e}")
            return
        
        self.cache_rules.append(rule)
        logger.debug(f"Added cache rule for pattern: {rule.pattern}")
    
    def _find_matching_rule(self, url_path: str) -> Optional[CacheRule]:
        """Find the first matching cache rule for a URL path"""
        for rule in self.cache_rules:
            pattern = self._pattern_cache.get(rule.pattern)
            if pattern and pattern.match(url_path):
                return rule
        return None
    
    def _generate_cache_key(self, request_data: Dict[str, Any], rule: CacheRule) -> str:
        """Generate cache key for API response"""
        url_path = request_data.get('path', '')
        method = request_data.get('method', 'GET')
        query_params = request_data.get('query_params', {})
        headers = request_data.get('headers', {})
        
        # Base key components
        key_parts = [f"api_response:{method}:{url_path}"]
        
        # Add query parameters (excluding ignored ones)
        if query_params:
            ignored_params = rule.ignore_query_params or []
            filtered_params = {
                k: v for k, v in query_params.items()
                if k not in ignored_params
            }
            if filtered_params:
                param_str = json.dumps(filtered_params, sort_keys=True)
                param_hash = hashlib.md5(param_str.encode()).hexdigest()[:8]
                key_parts.append(f"params:{param_hash}")
        
        # Add vary headers
        if rule.vary_headers:
            vary_values = []
            for header in rule.vary_headers:
                value = headers.get(header.lower(), '')
                vary_values.append(f"{header}:{value}")
            
            if vary_values:
                vary_str = "|".join(vary_values)
                vary_hash = hashlib.md5(vary_str.encode()).hexdigest()[:8]
                key_parts.append(f"vary:{vary_hash}")
        
        return ":".join(key_parts)
    
    def _generate_etag(self, content: Union[str, bytes, Dict]) -> str:
        """Generate ETag for response content"""
        if isinstance(content, dict):
            content_str = json.dumps(content, sort_keys=True)
        elif isinstance(content, bytes):
            content_str = content.decode('utf-8', errors='ignore')
        else:
            content_str = str(content)
        
        return f'"{hashlib.md5(content_str.encode()).hexdigest()}"'
    
    def _compress_response(self, content: Union[str, bytes]) -> bytes:
        """Compress response content using gzip"""
        if isinstance(content, str):
            content = content.encode('utf-8')
        
        return gzip.compress(content, compresslevel=6)
    
    def get_cached_response(self, request_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Get cached API response if available
        
        Returns:
            Dict with 'content', 'headers', 'status_code' if cached, None otherwise
        """
        url_path = request_data.get('path', '')
        method = request_data.get('method', 'GET')
        
        # Only cache GET requests by default
        if method != 'GET':
            return None
        
        # Find matching cache rule
        rule = self._find_matching_rule(url_path)
        if not rule or rule.strategy == CacheStrategy.NO_CACHE:
            self.stats['cache_bypasses'] += 1
            return None
        
        cache_key = self._generate_cache_key(request_data, rule)
        
        # Check for cached response
        cached_data = self.redis_cache.get("api_response", cache_key)
        
        if cached_data is None:
            self.stats['cache_misses'] += 1
            return None
        
        # Check if we should serve stale content
        cached_at = datetime.fromisoformat(cached_data['cached_at'])
        age = (datetime.now() - cached_at).total_seconds()
        
        if age > rule.max_age:
            # Check stale-while-revalidate
            if rule.stale_while_revalidate and age <= rule.max_age + rule.stale_while_revalidate:
                # Serve stale content but trigger background revalidation
                logger.debug(f"Serving stale content for {url_path} (age: {age}s)")
                # TODO: Trigger background revalidation
            elif rule.stale_if_error:
                # Keep stale content for error scenarios
                logger.debug(f"Keeping stale content for error fallback: {url_path}")
            else:
                # Content is too old
                self.stats['cache_misses'] += 1
                return None
        
        # Check conditional request headers
        request_headers = request_data.get('headers', {})
        if rule.conditional_requests:
            # Check If-None-Match (ETag)
            if_none_match = request_headers.get('if-none-match')
            if if_none_match and if_none_match == cached_data.get('etag'):
                self.stats['conditional_hits'] += 1
                return {
                    'status_code': 304,  # Not Modified
                    'headers': {
                        'ETag': cached_data['etag'],
                        'Cache-Control': self._build_cache_control_header(rule),
                        'Last-Modified': cached_data.get('last_modified', '')
                    },
                    'content': b''
                }
            
            # Check If-Modified-Since
            if_modified_since = request_headers.get('if-modified-since')
            if if_modified_since:
                try:
                    if_modified_dt = datetime.fromisoformat(if_modified_since.replace('Z', '+00:00'))
                    if cached_at <= if_modified_dt:
                        self.stats['conditional_hits'] += 1
                        return {
                            'status_code': 304,
                            'headers': {
                                'ETag': cached_data.get('etag', ''),
                                'Cache-Control': self._build_cache_control_header(rule),
                                'Last-Modified': cached_data.get('last_modified', '')
                            },
                            'content': b''
                        }
                except ValueError:
                    pass  # Invalid date format, ignore
        
        # Return cached response
        self.stats['cache_hits'] += 1
        
        response_headers = dict(cached_data.get('headers', {}))
        response_headers.update({
            'ETag': cached_data.get('etag', ''),
            'Cache-Control': self._build_cache_control_header(rule),
            'Last-Modified': cached_data.get('last_modified', ''),
            'Age': str(int(age))
        })
        
        # Handle compression
        content = cached_data['content']
        if cached_data.get('compressed', False):
            accept_encoding = request_headers.get('accept-encoding', '')
            if 'gzip' in accept_encoding.lower():
                response_headers['Content-Encoding'] = 'gzip'
            else:
                # Client doesn't support gzip, decompress
                content = gzip.decompress(content).decode('utf-8')
        
        return {
            'status_code': cached_data.get('status_code', 200),
            'headers': response_headers,
            'content': content
        }
    
    def cache_response(self, request_data: Dict[str, Any], response_data: Dict[str, Any]) -> bool:
        """
        Cache API response
        
        Args:
            request_data: Request information (path, method, headers, etc.)
            response_data: Response to cache (content, status_code, headers)
        
        Returns:
            True if response was cached, False otherwise
        """
        url_path = request_data.get('path', '')
        method = request_data.get('method', 'GET')
        status_code = response_data.get('status_code', 200)
        
        # Only cache successful GET requests
        if method != 'GET' or status_code >= 400:
            return False
        
        # Find matching cache rule
        rule = self._find_matching_rule(url_path)
        if not rule or rule.strategy == CacheStrategy.NO_CACHE:
            return False
        
        cache_key = self._generate_cache_key(request_data, rule)
        content = response_data.get('content', '')
        
        # Generate ETag
        etag = self._generate_etag(content)
        
        # Prepare cache data
        now = datetime.now()
        cache_data = {
            'content': content,
            'status_code': status_code,
            'headers': response_data.get('headers', {}),
            'etag': etag,
            'last_modified': now.strftime('%a, %d %b %Y %H:%M:%S GMT'),
            'cached_at': now.isoformat(),
            'url_path': url_path,
            'compressed': False
        }
        
        # Compress if enabled and beneficial
        if rule.compress_response and len(str(content)) > 1024:  # Only compress if >1KB
            try:
                compressed_content = self._compress_response(content)
                if len(compressed_content) < len(str(content)) * 0.9:  # 10% compression benefit
                    cache_data['content'] = compressed_content
                    cache_data['compressed'] = True
                    self.stats['compressed_responses'] += 1
            except Exception as e:
                logger.warning(f"Failed to compress response: {e}")
        
        # Store in cache
        ttl = rule.max_age + rule.stale_while_revalidate + rule.stale_if_error
        success = self.redis_cache.set("api_response", cache_key, cache_data, ttl=ttl)
        
        if success:
            logger.debug(f"Cached API response: {url_path} (TTL: {ttl}s)")
        
        return success
    
    def _build_cache_control_header(self, rule: CacheRule) -> str:
        """Build Cache-Control header value"""
        directives = []
        
        if rule.strategy == CacheStrategy.NO_CACHE:
            directives.append("no-cache")
        elif rule.strategy == CacheStrategy.PRIVATE:
            directives.append("private")
        elif rule.strategy == CacheStrategy.PUBLIC:
            directives.append("public")
        elif rule.strategy == CacheStrategy.IMMUTABLE:
            directives.extend(["public", "immutable"])
        
        if rule.max_age > 0:
            directives.append(f"max-age={rule.max_age}")
        
        if rule.stale_while_revalidate > 0:
            directives.append(f"stale-while-revalidate={rule.stale_while_revalidate}")
        
        if rule.stale_if_error > 0:
            directives.append(f"stale-if-error={rule.stale_if_error}")
        
        if rule.strategy == CacheStrategy.REVALIDATE:
            directives.append("must-revalidate")
        elif rule.strategy == CacheStrategy.PROXY_REVALIDATE:
            directives.append("proxy-revalidate")
        
        return ", ".join(directives)
    
    def invalidate_api_cache(self, url_pattern: str, reason: str = "manual"):
        """Invalidate cached API responses matching URL pattern"""
        pattern = f"api_response:*{url_pattern}*"
        self.redis_cache.invalidate(pattern, reason=f"api_cache_{reason}")
        logger.info(f"Invalidated API cache for pattern: {url_pattern}")
    
    def invalidate_cache_by_tag(self, tag: str):
        """Invalidate cache by tag (for tagged caching strategies)"""
        # This would be enhanced to support cache tags
        pattern = f"*tag:{tag}*"
        self.redis_cache.invalidate(pattern, reason=f"tag_invalidation_{tag}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get API cache statistics"""
        total_requests = self.stats['cache_hits'] + self.stats['cache_misses'] + self.stats['cache_bypasses']
        
        stats = dict(self.stats)
        if total_requests > 0:
            stats['hit_rate'] = self.stats['cache_hits'] / total_requests
            stats['miss_rate'] = self.stats['cache_misses'] / total_requests
            stats['bypass_rate'] = self.stats['cache_bypasses'] / total_requests
        else:
            stats['hit_rate'] = 0.0
            stats['miss_rate'] = 0.0
            stats['bypass_rate'] = 0.0
        
        stats['total_requests'] = total_requests
        stats['active_rules'] = len(self.cache_rules)
        
        return stats
    
    def clear_expired_responses(self):
        """Clear expired API responses (relies on Redis TTL)"""
        # Redis automatically expires keys, but we could add manual cleanup here
        logger.info("API response cache cleanup completed (using Redis TTL)")


def create_cache_middleware(api_cache: APIResponseCache):
    """
    Create middleware function for web frameworks
    
    Example usage with Flask:
        app.wsgi_app = create_cache_middleware(api_cache)(app.wsgi_app)
    """
    def cache_middleware(app):
        def middleware(environ, start_response):
            # Extract request information
            request_data = {
                'method': environ.get('REQUEST_METHOD', 'GET'),
                'path': environ.get('PATH_INFO', ''),
                'query_params': parse_qs(environ.get('QUERY_STRING', '')),
                'headers': {
                    k.lower().replace('_', '-'): v 
                    for k, v in environ.items() 
                    if k.startswith('HTTP_')
                }
            }
            
            # Try to get cached response
            cached_response = api_cache.get_cached_response(request_data)
            
            if cached_response:
                # Return cached response
                status = f"{cached_response['status_code']} {cached_response.get('status_text', 'OK')}"
                headers = list(cached_response['headers'].items())
                start_response(status, headers)
                return [cached_response['content']]
            
            # No cache, proceed with normal request processing
            # This would need to be integrated with the specific web framework
            return app(environ, start_response)
        
        return middleware
    return cache_middleware