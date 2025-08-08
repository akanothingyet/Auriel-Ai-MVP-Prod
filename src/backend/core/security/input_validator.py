"""
Comprehensive Input Validation and Sanitization for Auriel AI
============================================================

Provides secure input validation with XSS protection, SQL injection prevention,
and file security validation for all user inputs.
"""

import re
import html
import logging
import magic
import hashlib
import json
from typing import Any, Dict, List, Optional, Union, Tuple
from pathlib import Path
from urllib.parse import urlparse
from dataclasses import dataclass
import bleach
from email_validator import validate_email, EmailNotValidError

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of input validation"""
    is_valid: bool
    sanitized_value: Any = None
    errors: List[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.warnings is None:
            self.warnings = []


class InputValidator:
    """Comprehensive input validator with security-first approach."""
    
    # XSS patterns to detect
    XSS_PATTERNS = [
        r'<script[^>]*>.*?</script>',
        r'javascript:',
        r'vbscript:',
        r'onload\s*=',
        r'onerror\s*=',
        r'onclick\s*=',
        r'onmouseover\s*=',
        r'eval\s*\(',
        r'document\.cookie',
        r'document\.write',
        r'innerHTML',
        r'<iframe[^>]*>',
        r'<object[^>]*>',
        r'<embed[^>]*>',
    ]
    
    # SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r'\b(union|select|insert|update|delete|drop|create|alter|exec|execute)\b',
        r'[\'";]',
        r'--',
        r'/\*.*?\*/',
        r'\bor\b.*?=.*?=',
        r'\band\b.*?=.*?=',
        r'1\s*=\s*1',
        r'1\s*=\s*2',
    ]
    
    # Command injection patterns
    COMMAND_INJECTION_PATTERNS = [
        r'[;&|`$(){}[\]<>]',
        r'\.\.//',
        r'/etc/passwd',
        r'/bin/',
        r'cmd\.exe',
        r'powershell',
        r'bash',
        r'sh\s',
    ]
    
    def __init__(self):
        """Initialize the input validator."""
        # File security settings
        self.max_file_size = 5 * 1024 * 1024 * 1024  # 5GB
        self.max_video_file_size = 10 * 1024 * 1024 * 1024  # 10GB for videos
        self.allowed_video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm', '.m4v'}
        self.allowed_image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff'}
        self.allowed_audio_extensions = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a'}
        
        # MIME type validation
        self.allowed_video_mimes = {
            'video/mp4', 'video/avi', 'video/quicktime', 'video/x-msvideo',
            'video/x-matroska', 'video/webm', 'video/x-flv'
        }
        self.allowed_image_mimes = {
            'image/jpeg', 'image/png', 'image/gif', 'image/webp',
            'image/bmp', 'image/tiff'
        }
        
        # String validation limits
        self.max_string_length = 10000
        self.max_array_length = 1000
        self.max_json_depth = 10
        
        # Bleach configuration for HTML sanitization
        self.allowed_tags = ['b', 'i', 'u', 'em', 'strong', 'p', 'br']
        self.allowed_attributes = {}
        
        # Compile regex patterns for performance
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile regex patterns for better performance"""
        self.xss_regex = [re.compile(pattern, re.IGNORECASE | re.DOTALL) for pattern in self.XSS_PATTERNS]
        self.sql_regex = [re.compile(pattern, re.IGNORECASE) for pattern in self.SQL_INJECTION_PATTERNS]
        self.cmd_regex = [re.compile(pattern, re.IGNORECASE) for pattern in self.COMMAND_INJECTION_PATTERNS]
    
    def validate_string(self, value: str, field_name: str = "input", 
                       max_length: Optional[int] = None, 
                       allow_html: bool = False) -> ValidationResult:
        """
        Validate and sanitize string input
        
        Args:
            value: String to validate
            field_name: Name of the field for error reporting
            max_length: Maximum allowed length
            allow_html: Whether to allow HTML tags
            
        Returns:
            ValidationResult with sanitized string
        """
        result = ValidationResult(is_valid=True)
        
        if not isinstance(value, str):
            result.is_valid = False
            result.errors.append(f"{field_name} must be a string")
            return result
        
        # Check length
        max_len = max_length or self.max_string_length
        if len(value) > max_len:
            result.is_valid = False
            result.errors.append(f"{field_name} exceeds maximum length of {max_len}")
            return result
        
        # Check for XSS patterns
        if self._contains_xss(value):
            result.is_valid = False
            result.errors.append(f"{field_name} contains potential XSS content")
            return result
        
        # Check for SQL injection patterns
        if self._contains_sql_injection(value):
            result.is_valid = False
            result.errors.append(f"{field_name} contains potential SQL injection")
            return result
        
        # Check for command injection patterns
        if self._contains_command_injection(value):
            result.is_valid = False
            result.errors.append(f"{field_name} contains potential command injection")
            return result
        
        # Sanitize the value
        if allow_html:
            # Use bleach to sanitize HTML
            result.sanitized_value = bleach.clean(
                value, 
                tags=self.allowed_tags, 
                attributes=self.allowed_attributes,
                strip=True
            )
        else:
            # HTML escape the value
            result.sanitized_value = html.escape(value)
        
        return result
    
    def validate_email(self, email: str) -> ValidationResult:
        """Validate email address"""
        result = ValidationResult(is_valid=True)
        
        try:
            # Use email-validator library
            validated_email = validate_email(email)
            result.sanitized_value = validated_email.email
        except EmailNotValidError as e:
            result.is_valid = False
            result.errors.append(f"Invalid email: {str(e)}")
        
        return result
    
    def validate_url(self, url: str) -> ValidationResult:
        """Validate URL for security"""
        result = ValidationResult(is_valid=True)
        
        try:
            parsed = urlparse(url)
            
            # Check for valid scheme
            if parsed.scheme not in ['http', 'https']:
                result.is_valid = False
                result.errors.append("URL must use http or https scheme")
                return result
            
            # Check for localhost/private IP access (security risk)
            if parsed.hostname in ['localhost', '127.0.0.1', '0.0.0.0']:
                result.warnings.append("URL points to localhost")
            
            # Check for suspicious patterns
            if any(pattern in url.lower() for pattern in ['javascript:', 'data:', 'vbscript:']):
                result.is_valid = False
                result.errors.append("URL contains suspicious protocol")
                return result
            
            result.sanitized_value = url
        except Exception as e:
            result.is_valid = False
            result.errors.append(f"Invalid URL format: {str(e)}")
        
        return result
    
    def validate_json(self, json_string: str, max_depth: Optional[int] = None) -> ValidationResult:
        """Validate JSON string"""
        result = ValidationResult(is_valid=True)
        
        try:
            data = json.loads(json_string)
            
            # Check depth
            depth = self._calculate_json_depth(data)
            max_d = max_depth or self.max_json_depth
            
            if depth > max_d:
                result.is_valid = False
                result.errors.append(f"JSON exceeds maximum depth of {max_d}")
                return result
            
            # Recursively validate string values in JSON
            sanitized_data = self._sanitize_json_values(data)
            result.sanitized_value = sanitized_data
            
        except json.JSONDecodeError as e:
            result.is_valid = False
            result.errors.append(f"Invalid JSON: {str(e)}")
        
        return result
    
    def validate_integer(self, value: Any, field_name: str = "input", 
                        min_value: Optional[int] = None, 
                        max_value: Optional[int] = None) -> ValidationResult:
        """Validate integer input"""
        result = ValidationResult(is_valid=True)
        
        try:
            int_value = int(value)
            
            if min_value is not None and int_value < min_value:
                result.is_valid = False
                result.errors.append(f"{field_name} must be >= {min_value}")
                return result
            
            if max_value is not None and int_value > max_value:
                result.is_valid = False
                result.errors.append(f"{field_name} must be <= {max_value}")
                return result
            
            result.sanitized_value = int_value
            
        except (ValueError, TypeError):
            result.is_valid = False
            result.errors.append(f"{field_name} must be a valid integer")
        
        return result
    
    def validate_array(self, value: List[Any], field_name: str = "input",
                      max_length: Optional[int] = None,
                      item_validator: Optional[callable] = None) -> ValidationResult:
        """Validate array input"""
        result = ValidationResult(is_valid=True)
        
        if not isinstance(value, list):
            result.is_valid = False
            result.errors.append(f"{field_name} must be an array")
            return result
        
        max_len = max_length or self.max_array_length
        if len(value) > max_len:
            result.is_valid = False
            result.errors.append(f"{field_name} exceeds maximum length of {max_len}")
            return result
        
        sanitized_items = []
        
        # Validate each item if validator provided
        if item_validator:
            for i, item in enumerate(value):
                item_result = item_validator(item, f"{field_name}[{i}]")
                if not item_result.is_valid:
                    result.is_valid = False
                    result.errors.extend(item_result.errors)
                else:
                    sanitized_items.append(item_result.sanitized_value)
        else:
            sanitized_items = value
        
        result.sanitized_value = sanitized_items
        return result
    
    def validate_video_file(self, file_path: Union[str, Path]) -> ValidationResult:
        """
        Comprehensive video file validation
        
        Args:
            file_path: Path to the video file
            
        Returns:
            ValidationResult with validation status
        """
        result = ValidationResult(is_valid=True)
        
        try:
            path = Path(file_path)
            
            # Check if file exists
            if not path.exists():
                result.is_valid = False
                result.errors.append(f"File does not exist: {file_path}")
                return result
            
            # Check file extension
            if path.suffix.lower() not in self.allowed_video_extensions:
                result.is_valid = False
                result.errors.append(f"Invalid file extension: {path.suffix}")
                return result
            
            # Check file size
            file_size = path.stat().st_size
            if file_size > self.max_video_file_size:
                result.is_valid = False
                result.errors.append(f"File too large: {file_size} bytes (max: {self.max_video_file_size})")
                return result
            
            # Validate MIME type using python-magic
            try:
                mime_type = magic.from_file(str(path), mime=True)
                if mime_type not in self.allowed_video_mimes:
                    result.is_valid = False
                    result.errors.append(f"Invalid MIME type: {mime_type}")
                    return result
            except Exception as e:
                result.warnings.append(f"Could not verify MIME type: {str(e)}")
            
            # Calculate file hash for integrity
            file_hash = self._calculate_file_hash(path)
            result.sanitized_value = {
                "path": str(path),
                "size": file_size,
                "mime_type": mime_type if 'mime_type' in locals() else None,
                "hash": file_hash
            }
            
        except Exception as e:
            result.is_valid = False
            result.errors.append(f"File validation error: {str(e)}")
            
        return result
    
    def _contains_xss(self, value: str) -> bool:
        """Check if string contains XSS patterns"""
        return any(regex.search(value) for regex in self.xss_regex)
    
    def _contains_sql_injection(self, value: str) -> bool:
        """Check if string contains SQL injection patterns"""
        return any(regex.search(value) for regex in self.sql_regex)
    
    def _contains_command_injection(self, value: str) -> bool:
        """Check if string contains command injection patterns"""
        return any(regex.search(value) for regex in self.cmd_regex)
    
    def _calculate_json_depth(self, obj: Any, depth: int = 0) -> int:
        """Calculate maximum depth of JSON object"""
        if isinstance(obj, dict):
            if not obj:
                return depth
            return max(self._calculate_json_depth(value, depth + 1) for value in obj.values())
        elif isinstance(obj, list):
            if not obj:
                return depth
            return max(self._calculate_json_depth(item, depth + 1) for item in obj)
        else:
            return depth
    
    def _sanitize_json_values(self, obj: Any) -> Any:
        """Recursively sanitize string values in JSON object"""
        if isinstance(obj, dict):
            return {key: self._sanitize_json_values(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._sanitize_json_values(item) for item in obj]
        elif isinstance(obj, str):
            # Sanitize string values
            result = self.validate_string(obj)
            return result.sanitized_value if result.is_valid else obj
        else:
            return obj
    
    def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA-256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
    
    def validate_batch_input(self, data: Dict[str, Any], 
                           validation_schema: Dict[str, Dict[str, Any]]) -> ValidationResult:
        """
        Validate multiple inputs according to schema
        
        Args:
            data: Dictionary of field_name -> value
            validation_schema: Dictionary of field_name -> validation_config
            
        Example schema:
            {
                "username": {"type": "string", "max_length": 50},
                "email": {"type": "email"},
                "age": {"type": "integer", "min_value": 0, "max_value": 150}
            }
        """
        result = ValidationResult(is_valid=True)
        sanitized_data = {}
        
        for field_name, field_config in validation_schema.items():
            if field_name not in data:
                if field_config.get("required", False):
                    result.is_valid = False
                    result.errors.append(f"Required field '{field_name}' is missing")
                continue
            
            field_value = data[field_name]
            field_type = field_config.get("type", "string")
            
            # Validate based on type
            if field_type == "string":
                field_result = self.validate_string(
                    field_value, 
                    field_name, 
                    max_length=field_config.get("max_length"),
                    allow_html=field_config.get("allow_html", False)
                )
            elif field_type == "email":
                field_result = self.validate_email(field_value)
            elif field_type == "url":
                field_result = self.validate_url(field_value)
            elif field_type == "integer":
                field_result = self.validate_integer(
                    field_value,
                    field_name,
                    min_value=field_config.get("min_value"),
                    max_value=field_config.get("max_value")
                )
            elif field_type == "array":
                field_result = self.validate_array(
                    field_value,
                    field_name,
                    max_length=field_config.get("max_length")
                )
            elif field_type == "json":
                field_result = self.validate_json(
                    field_value,
                    max_depth=field_config.get("max_depth")
                )
            else:
                # Default string validation
                field_result = self.validate_string(field_value, field_name)
            
            if not field_result.is_valid:
                result.is_valid = False
                result.errors.extend(field_result.errors)
            else:
                sanitized_data[field_name] = field_result.sanitized_value
            
            result.warnings.extend(field_result.warnings)
        
        result.sanitized_value = sanitized_data
        return result
    
    def validate_video_file(self, file_path: str) -> bool:
        """
        Validate video file for security.
        
        Args:
            file_path: Path to video file
            
        Returns:
            True if valid, False otherwise
        """
        try:
            path = Path(file_path)
            
            # Check if file exists
            if not path.exists():
                logger.warning(f"File does not exist: {file_path}")
                return False
            
            # Check file extension
            if path.suffix.lower() not in self.allowed_extensions:
                logger.warning(f"Invalid file extension: {path.suffix}")
                return False
            
            # Check file size
            if path.stat().st_size > self.max_file_size:
                logger.warning(f"File too large: {path.stat().st_size} bytes")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating video file: {e}")
            return False
    
    def validate_text_input(self, text: str, max_length: int = 10000) -> bool:
        """
        Validate text input for security.
        
        Args:
            text: Text to validate
            max_length: Maximum allowed length
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Check length
            if len(text) > max_length:
                logger.warning(f"Text too long: {len(text)} characters")
                return False
            
            # Check for potentially malicious content
            dangerous_patterns = [
                r'<script[^>]*>.*?</script>',  # Script tags
                r'javascript:',               # JavaScript URLs
                r'on\w+\s*=',                # Event handlers
                r'exec\s*\(',                # Exec calls
                r'eval\s*\(',                # Eval calls
            ]
            
            for pattern in dangerous_patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    logger.warning(f"Potentially dangerous pattern found: {pattern}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating text input: {e}")
            return False
    
    def validate_json_input(self, data: Dict[str, Any]) -> bool:
        """
        Validate JSON input for security.
        
        Args:
            data: JSON data to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Check for dangerous keys
            dangerous_keys = ['__proto__', 'constructor', 'prototype', 'eval', 'exec']
            
            def check_dict(d):
                if isinstance(d, dict):
                    for key in d.keys():
                        if key in dangerous_keys:
                            return False
                        if not check_dict(d[key]):
                            return False
                elif isinstance(d, list):
                    for item in d:
                        if not check_dict(item):
                            return False
                elif isinstance(d, str):
                    if not self.validate_text_input(d):
                        return False
                
                return True
            
            return check_dict(data)
            
        except Exception as e:
            logger.error(f"Error validating JSON input: {e}")
            return False


# Global instance
input_validator = InputValidator()