"""
Security validation and protection for feedback system.
"""

import re
import hashlib
import hmac
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging
from collections import defaultdict
import json

logger = logging.getLogger(__name__)


class SecurityValidator:
    """Validates and sanitizes input for security."""
    
    # Patterns for SQL injection detection
    SQL_INJECTION_PATTERNS = [
        r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|CREATE|ALTER)\b)",
        r"(--|\||;|\/\*|\*\/)",
        r"(\bOR\b\s*\d+\s*=\s*\d+)",
        r"(\bAND\b\s*\d+\s*=\s*\d+)",
        r"(\'|\"|`)(;|--)",
    ]
    
    # Patterns for XSS detection
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"on\w+\s*=",
        r"<iframe[^>]*>",
        r"<object[^>]*>",
        r"<embed[^>]*>",
    ]
    
    # Maximum input lengths
    MAX_LENGTHS = {
        'comment': 5000,
        'tag': 50,
        'platform': 50,
        'metric_type': 100,
        'user_id': 100,
        'webhook_endpoint': 200
    }
    
    @classmethod
    def validate_text_input(
        cls,
        text: str,
        field_name: str,
        max_length: Optional[int] = None
    ) -> str:
        """Validate and sanitize text input.
        
        Args:
            text: Input text
            field_name: Name of field for context
            max_length: Maximum allowed length
            
        Returns:
            Sanitized text
            
        Raises:
            ValueError: If input is invalid or malicious
        """
        if not isinstance(text, str):
            raise ValueError(f"{field_name} must be a string")
        
        # Check length
        if max_length is None:
            max_length = cls.MAX_LENGTHS.get(field_name, 1000)
        
        if len(text) > max_length:
            raise ValueError(
                f"{field_name} exceeds maximum length of {max_length} characters"
            )
        
        # Check for SQL injection
        for pattern in cls.SQL_INJECTION_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                logger.warning(f"Potential SQL injection in {field_name}: {text[:100]}")
                raise ValueError(f"Invalid characters in {field_name}")
        
        # Check for XSS
        for pattern in cls.XSS_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                logger.warning(f"Potential XSS in {field_name}: {text[:100]}")
                raise ValueError(f"Invalid content in {field_name}")
        
        # Sanitize
        # Remove control characters
        text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
        
        # Normalize whitespace
        text = ' '.join(text.split())
        
        return text
    
    @classmethod
    def validate_numeric_input(
        cls,
        value: float,
        field_name: str,
        min_value: Optional[float] = None,
        max_value: Optional[float] = None
    ) -> float:
        """Validate numeric input.
        
        Args:
            value: Numeric value
            field_name: Name of field
            min_value: Minimum allowed value
            max_value: Maximum allowed value
            
        Returns:
            Validated value
            
        Raises:
            ValueError: If value is invalid
        """
        if not isinstance(value, (int, float)):
            raise ValueError(f"{field_name} must be numeric")
        
        if min_value is not None and value < min_value:
            raise ValueError(f"{field_name} must be at least {min_value}")
        
        if max_value is not None and value > max_value:
            raise ValueError(f"{field_name} must be at most {max_value}")
        
        # Check for special float values
        if not (-1e308 < value < 1e308):
            raise ValueError(f"{field_name} value out of range")
        
        return value
    
    @classmethod
    def validate_uuid(cls, uuid_str: str, field_name: str) -> str:
        """Validate UUID format.
        
        Args:
            uuid_str: UUID string
            field_name: Field name
            
        Returns:
            Validated UUID
            
        Raises:
            ValueError: If UUID is invalid
        """
        uuid_pattern = re.compile(
            r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
            re.IGNORECASE
        )
        
        if not uuid_pattern.match(uuid_str):
            raise ValueError(f"Invalid UUID format for {field_name}")
        
        return uuid_str.lower()
    
    @classmethod
    def validate_json_input(
        cls,
        json_data: Any,
        max_depth: int = 10,
        max_size: int = 1024 * 1024  # 1MB
    ) -> Any:
        """Validate JSON input for security.
        
        Args:
            json_data: JSON data to validate
            max_depth: Maximum nesting depth
            max_size: Maximum serialized size
            
        Returns:
            Validated JSON data
            
        Raises:
            ValueError: If JSON is invalid or too complex
        """
        # Check size
        json_str = json.dumps(json_data)
        if len(json_str) > max_size:
            raise ValueError(f"JSON data exceeds maximum size of {max_size} bytes")
        
        # Check depth
        def check_depth(obj, depth=0):
            if depth > max_depth:
                raise ValueError(f"JSON nesting exceeds maximum depth of {max_depth}")
            
            if isinstance(obj, dict):
                for value in obj.values():
                    check_depth(value, depth + 1)
            elif isinstance(obj, list):
                for item in obj:
                    check_depth(item, depth + 1)
        
        check_depth(json_data)
        
        return json_data


class RateLimiter:
    """Rate limiting for API endpoints."""
    
    def __init__(
        self,
        max_requests: int = 100,
        time_window: int = 60,  # seconds
        max_burst: int = 10
    ):
        """Initialize rate limiter.
        
        Args:
            max_requests: Maximum requests per time window
            time_window: Time window in seconds
            max_burst: Maximum burst requests
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.max_burst = max_burst
        self.requests = defaultdict(list)
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def check_rate_limit(self, identifier: str) -> bool:
        """Check if request is within rate limit.
        
        Args:
            identifier: Unique identifier (e.g., user_id, IP)
            
        Returns:
            True if within limit, False if exceeded
        """
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=self.time_window)
        
        # Clean old requests
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier]
            if req_time > cutoff
        ]
        
        # Check burst limit
        recent_cutoff = now - timedelta(seconds=1)
        recent_requests = sum(
            1 for req_time in self.requests[identifier]
            if req_time > recent_cutoff
        )
        
        if recent_requests >= self.max_burst:
            self.logger.warning(f"Burst limit exceeded for {identifier}")
            return False
        
        # Check rate limit
        if len(self.requests[identifier]) >= self.max_requests:
            self.logger.warning(f"Rate limit exceeded for {identifier}")
            return False
        
        # Record request
        self.requests[identifier].append(now)
        return True
    
    def get_remaining_requests(self, identifier: str) -> int:
        """Get remaining requests for identifier."""
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=self.time_window)
        
        current_requests = sum(
            1 for req_time in self.requests[identifier]
            if req_time > cutoff
        )
        
        return max(0, self.max_requests - current_requests)


class WebhookSecurity:
    """Security for webhook endpoints."""
    
    @staticmethod
    def generate_webhook_secret() -> str:
        """Generate secure webhook secret."""
        import secrets
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def compute_signature(
        payload: bytes,
        secret: str,
        algorithm: str = 'sha256'
    ) -> str:
        """Compute webhook signature.
        
        Args:
            payload: Request payload
            secret: Webhook secret
            algorithm: Hash algorithm
            
        Returns:
            Hex signature
        """
        if algorithm == 'sha256':
            hash_func = hashlib.sha256
        elif algorithm == 'sha1':
            hash_func = hashlib.sha1
        else:
            raise ValueError(f"Unsupported algorithm: {algorithm}")
        
        return hmac.new(
            secret.encode(),
            payload,
            hash_func
        ).hexdigest()
    
    @staticmethod
    def verify_signature(
        payload: bytes,
        signature: str,
        secret: str,
        algorithm: str = 'sha256'
    ) -> bool:
        """Verify webhook signature.
        
        Args:
            payload: Request payload
            signature: Provided signature
            secret: Webhook secret
            algorithm: Hash algorithm
            
        Returns:
            True if signature is valid
        """
        expected_signature = WebhookSecurity.compute_signature(
            payload, secret, algorithm
        )
        
        return hmac.compare_digest(signature, expected_signature)


class InputSanitizer:
    """Sanitizes various input types."""
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize filename for security.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove path components
        filename = filename.replace('/', '').replace('\\', '')
        
        # Remove dangerous characters
        filename = re.sub(r'[^\w\s.-]', '', filename)
        
        # Limit length
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        if ext:
            # Validate extension
            allowed_extensions = {'csv', 'json', 'txt', 'log'}
            if ext.lower() not in allowed_extensions:
                raise ValueError(f"File extension .{ext} not allowed")
            filename = f"{name[:200]}.{ext}"
        else:
            filename = name[:200]
        
        return filename
    
    @staticmethod
    def sanitize_url(url: str) -> str:
        """Sanitize URL for security.
        
        Args:
            url: Original URL
            
        Returns:
            Sanitized URL
            
        Raises:
            ValueError: If URL is invalid
        """
        # Basic URL validation
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
            r'localhost|'  # localhost
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE
        )
        
        if not url_pattern.match(url):
            raise ValueError("Invalid URL format")
        
        # Check for suspicious patterns
        suspicious_patterns = [
            r'\.\./',  # Directory traversal
            r'<.*?>',  # HTML tags
            r'javascript:',  # JavaScript protocol
            r'data:',  # Data protocol
        ]
        
        for pattern in suspicious_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                raise ValueError("Suspicious URL pattern detected")
        
        return url


class FeedbackSecurityMiddleware:
    """Security middleware for feedback system."""
    
    def __init__(self):
        """Initialize security middleware."""
        self.validator = SecurityValidator()
        self.rate_limiter = RateLimiter()
        self.sanitizer = InputSanitizer()
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def validate_feedback_input(
        self,
        feedback_data: Dict[str, Any],
        user_identifier: str
    ) -> Dict[str, Any]:
        """Validate and sanitize feedback input.
        
        Args:
            feedback_data: Raw feedback data
            user_identifier: User ID or IP for rate limiting
            
        Returns:
            Sanitized feedback data
            
        Raises:
            ValueError: If validation fails
        """
        # Check rate limit
        if not self.rate_limiter.check_rate_limit(user_identifier):
            raise ValueError("Rate limit exceeded")
        
        # Validate required fields
        if 'video_clip_id' in feedback_data:
            feedback_data['video_clip_id'] = self.validator.validate_uuid(
                feedback_data['video_clip_id'],
                'video_clip_id'
            )
        
        # Validate and sanitize text fields
        if 'comments' in feedback_data:
            feedback_data['comments'] = self.validator.validate_text_input(
                feedback_data['comments'],
                'comment'
            )
        
        if 'tags' in feedback_data:
            if not isinstance(feedback_data['tags'], list):
                raise ValueError("Tags must be a list")
            
            sanitized_tags = []
            for tag in feedback_data['tags'][:20]:  # Limit number of tags
                sanitized_tag = self.validator.validate_text_input(
                    str(tag),
                    'tag'
                )
                sanitized_tags.append(sanitized_tag)
            feedback_data['tags'] = sanitized_tags
        
        # Validate numeric fields
        if 'rating' in feedback_data:
            feedback_data['rating'] = self.validator.validate_numeric_input(
                feedback_data['rating'],
                'rating',
                min_value=1,
                max_value=10
            )
        
        return feedback_data
    
    def validate_import_data(
        self,
        import_data: List[Dict[str, Any]],
        max_records: int = 10000
    ) -> List[Dict[str, Any]]:
        """Validate bulk import data.
        
        Args:
            import_data: List of records to import
            max_records: Maximum allowed records
            
        Returns:
            Validated import data
            
        Raises:
            ValueError: If validation fails
        """
        if len(import_data) > max_records:
            raise ValueError(f"Import exceeds maximum of {max_records} records")
        
        validated_data = []
        
        for i, record in enumerate(import_data):
            try:
                # Validate each record
                if 'platform' in record:
                    record['platform'] = self.validator.validate_text_input(
                        record['platform'],
                        'platform'
                    )
                
                if 'metrics' in record:
                    record['metrics'] = self.validator.validate_json_input(
                        record['metrics'],
                        max_depth=3
                    )
                
                validated_data.append(record)
                
            except ValueError as e:
                self.logger.warning(f"Invalid record {i}: {e}")
                # Skip invalid records
        
        return validated_data