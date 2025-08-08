
import time
from functools import wraps
from flask import request, jsonify, g
from typing import Dict, Any
import redis
import hashlib

class SecurityMiddleware:
    def __init__(self, redis_client=None):
        self.redis_client = redis_client or redis.Redis(host='localhost', port=6379, db=0)
        self.rate_limits = {
            'default': {'requests': 100, 'window': 3600},  # 100 requests per hour
            'upload': {'requests': 10, 'window': 3600},    # 10 uploads per hour
            'api': {'requests': 1000, 'window': 3600}      # 1000 API calls per hour
        }
    
    def rate_limit(self, limit_type='default'):
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                client_ip = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
                key = f"rate_limit:{limit_type}:{client_ip}"
                
                limit_config = self.rate_limits.get(limit_type, self.rate_limits['default'])
                current_requests = self.redis_client.get(key)
                
                if current_requests and int(current_requests) >= limit_config['requests']:
                    return jsonify({
                        'error': 'Rate limit exceeded',
                        'retry_after': limit_config['window']
                    }), 429
                
                # Increment counter
                pipe = self.redis_client.pipeline()
                pipe.incr(key)
                pipe.expire(key, limit_config['window'])
                pipe.execute()
                
                return f(*args, **kwargs)
            return decorated_function
        return decorator
    
    def security_headers(self, response):
        """Add security headers to response"""
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Content-Security-Policy'] = "default-src 'self'"
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        return response

# Usage example:
# from security_middleware import SecurityMiddleware
# security = SecurityMiddleware()
# app.after_request(security.security_headers)
