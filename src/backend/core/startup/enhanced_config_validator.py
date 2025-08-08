"""
Enhanced Configuration Validator with Schema Enforcement
Provides comprehensive validation, type checking, and security scanning
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, Set, Tuple
from datetime import datetime
import ipaddress
import urllib.parse
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Configuration validation error"""
    pass


class ConfigType(Enum):
    """Supported configuration value types"""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    LIST = "list"
    DICT = "dict"
    PATH = "path"
    URL = "url"
    EMAIL = "email"
    IP = "ip"
    REGEX = "regex"
    ENUM = "enum"
    DATETIME = "datetime"


class SchemaRule:
    """Schema validation rule"""
    
    def __init__(
        self,
        type: ConfigType,
        required: bool = False,
        default: Any = None,
        min_value: Optional[Union[int, float]] = None,
        max_value: Optional[Union[int, float]] = None,
        min_length: Optional[int] = None,
        max_length: Optional[int] = None,
        pattern: Optional[str] = None,
        allowed_values: Optional[List[Any]] = None,
        custom_validator: Optional[callable] = None,
        description: str = ""
    ):
        self.type = type
        self.required = required
        self.default = default
        self.min_value = min_value
        self.max_value = max_value
        self.min_length = min_length
        self.max_length = max_length
        self.pattern = re.compile(pattern) if pattern else None
        self.allowed_values = set(allowed_values) if allowed_values else None
        self.custom_validator = custom_validator
        self.description = description


class EnhancedConfigValidator:
    """
    Enhanced configuration validator with comprehensive schema enforcement
    """
    
    # Security patterns to detect
    SUSPICIOUS_PATTERNS = [
        r'__\w+__',  # Dunder methods
        r'eval\s*\(',
        r'exec\s*\(',
        r'compile\s*\(',
        r'globals\s*\(',
        r'locals\s*\(',
        r'__import__',
        r'open\s*\(',
        r'file\s*\(',
        r'input\s*\(',
        r'raw_input',
        r'os\.\w+',
        r'subprocess\.\w+',
        r'sys\.\w+',
        r'\$\{.*\}',  # Variable expansion
        r'`.*`',  # Command substitution
    ]
    
    # Common configuration schemas
    COMMON_SCHEMAS = {
        'database': {
            'host': SchemaRule(ConfigType.STRING, required=True),
            'port': SchemaRule(ConfigType.INTEGER, required=True, min_value=1, max_value=65535),
            'username': SchemaRule(ConfigType.STRING, required=True, min_length=1),
            'password': SchemaRule(ConfigType.STRING, required=True, min_length=8),
            'database': SchemaRule(ConfigType.STRING, required=True),
            'ssl_mode': SchemaRule(ConfigType.ENUM, default='prefer', 
                                 allowed_values=['disable', 'allow', 'prefer', 'require']),
        },
        'security': {
            'session_timeout': SchemaRule(ConfigType.INTEGER, default=3600, min_value=60, max_value=86400),
            'max_login_attempts': SchemaRule(ConfigType.INTEGER, default=5, min_value=1, max_value=10),
            'password_min_length': SchemaRule(ConfigType.INTEGER, default=12, min_value=8),
            'enable_2fa': SchemaRule(ConfigType.BOOLEAN, default=False),
            'allowed_origins': SchemaRule(ConfigType.LIST, default=[]),
        },
        'rate_limiting': {
            'enabled': SchemaRule(ConfigType.BOOLEAN, default=True),
            'requests_per_minute': SchemaRule(ConfigType.INTEGER, default=60, min_value=1),
            'burst_size': SchemaRule(ConfigType.INTEGER, default=10, min_value=1),
            'strategy': SchemaRule(ConfigType.ENUM, default='sliding_window',
                                 allowed_values=['fixed_window', 'sliding_window', 'token_bucket']),
        }
    }
    
    def __init__(self):
        """Initialize the enhanced config validator"""
        self.schemas: Dict[str, Dict[str, SchemaRule]] = {}
        self.validation_errors: List[str] = []
        self.warnings: List[str] = []
        
        # Compile suspicious patterns
        self._suspicious_regex = [re.compile(p, re.IGNORECASE) for p in self.SUSPICIOUS_PATTERNS]
    
    def register_schema(self, name: str, schema: Dict[str, SchemaRule]):
        """
        Register a validation schema
        
        Args:
            name: Schema name
            schema: Dictionary of field rules
        """
        self.schemas[name] = schema
        logger.info(f"Registered schema: {name}")
    
    def validate_config(
        self,
        config: Dict[str, Any],
        schema_name: Optional[str] = None,
        schema: Optional[Dict[str, SchemaRule]] = None,
        strict: bool = False
    ) -> Tuple[Dict[str, Any], List[str], List[str]]:
        """
        Validate configuration against schema
        
        Args:
            config: Configuration dictionary to validate
            schema_name: Name of registered schema to use
            schema: Direct schema dictionary (overrides schema_name)
            strict: If True, unknown fields cause errors
            
        Returns:
            Tuple of (validated_config, errors, warnings)
        """
        self.validation_errors = []
        self.warnings = []
        
        # Get schema
        if schema:
            validation_schema = schema
        elif schema_name:
            if schema_name not in self.schemas:
                # Check common schemas
                if schema_name in self.COMMON_SCHEMAS:
                    validation_schema = self.COMMON_SCHEMAS[schema_name]
                else:
                    self.validation_errors.append(f"Unknown schema: {schema_name}")
                    return config, self.validation_errors, self.warnings
            else:
                validation_schema = self.schemas[schema_name]
        else:
            # No schema specified, just do security validation
            self._security_scan(config)
            return config, self.validation_errors, self.warnings
        
        # Validate against schema
        validated_config = self._validate_against_schema(config, validation_schema, strict)
        
        # Security scan
        self._security_scan(validated_config)
        
        return validated_config, self.validation_errors, self.warnings
    
    def _validate_against_schema(
        self,
        config: Dict[str, Any],
        schema: Dict[str, SchemaRule],
        strict: bool,
        path: str = ""
    ) -> Dict[str, Any]:
        """Validate configuration against schema rules"""
        validated = {}
        
        # Check required fields
        for field, rule in schema.items():
            field_path = f"{path}.{field}" if path else field
            
            if field not in config:
                if rule.required:
                    self.validation_errors.append(f"Required field missing: {field_path}")
                elif rule.default is not None:
                    validated[field] = rule.default
                continue
            
            # Validate field
            value = config[field]
            validated_value = self._validate_field(value, rule, field_path)
            if validated_value is not None:
                validated[field] = validated_value
        
        # Check for unknown fields
        if strict:
            for field in config:
                if field not in schema:
                    self.validation_errors.append(f"Unknown field: {field}")
        else:
            # Include unknown fields with warning
            for field in config:
                if field not in schema:
                    self.warnings.append(f"Unknown field included: {field}")
                    validated[field] = config[field]
        
        return validated
    
    def _validate_field(self, value: Any, rule: SchemaRule, path: str) -> Any:
        """Validate a single field against its rule"""
        # Type validation
        if not self._validate_type(value, rule.type):
            self.validation_errors.append(
                f"Invalid type for {path}: expected {rule.type.value}, got {type(value).__name__}"
            )
            return None
        
        # Type-specific validation
        if rule.type == ConfigType.STRING:
            return self._validate_string(value, rule, path)
        elif rule.type == ConfigType.INTEGER:
            return self._validate_integer(value, rule, path)
        elif rule.type == ConfigType.FLOAT:
            return self._validate_float(value, rule, path)
        elif rule.type == ConfigType.BOOLEAN:
            return bool(value)
        elif rule.type == ConfigType.LIST:
            return self._validate_list(value, rule, path)
        elif rule.type == ConfigType.DICT:
            return self._validate_dict(value, rule, path)
        elif rule.type == ConfigType.PATH:
            return self._validate_path(value, rule, path)
        elif rule.type == ConfigType.URL:
            return self._validate_url(value, rule, path)
        elif rule.type == ConfigType.EMAIL:
            return self._validate_email(value, rule, path)
        elif rule.type == ConfigType.IP:
            return self._validate_ip(value, rule, path)
        elif rule.type == ConfigType.REGEX:
            return self._validate_regex(value, rule, path)
        elif rule.type == ConfigType.ENUM:
            return self._validate_enum(value, rule, path)
        elif rule.type == ConfigType.DATETIME:
            return self._validate_datetime(value, rule, path)
        
        # Custom validator
        if rule.custom_validator:
            try:
                if not rule.custom_validator(value):
                    self.validation_errors.append(f"Custom validation failed for {path}")
                    return None
            except Exception as e:
                self.validation_errors.append(f"Custom validator error for {path}: {e}")
                return None
        
        return value
    
    def _validate_type(self, value: Any, expected_type: ConfigType) -> bool:
        """Check if value matches expected type"""
        type_map = {
            ConfigType.STRING: str,
            ConfigType.INTEGER: int,
            ConfigType.FLOAT: (int, float),
            ConfigType.BOOLEAN: bool,
            ConfigType.LIST: list,
            ConfigType.DICT: dict,
            ConfigType.PATH: str,
            ConfigType.URL: str,
            ConfigType.EMAIL: str,
            ConfigType.IP: str,
            ConfigType.REGEX: str,
            ConfigType.ENUM: (str, int, float),
            ConfigType.DATETIME: (str, datetime),
        }
        
        expected = type_map.get(expected_type, object)
        return isinstance(value, expected)
    
    def _validate_string(self, value: str, rule: SchemaRule, path: str) -> str:
        """Validate string value"""
        # Length validation
        if rule.min_length is not None and len(value) < rule.min_length:
            self.validation_errors.append(
                f"{path}: string length {len(value)} is less than minimum {rule.min_length}"
            )
            return None
        
        if rule.max_length is not None and len(value) > rule.max_length:
            self.validation_errors.append(
                f"{path}: string length {len(value)} exceeds maximum {rule.max_length}"
            )
            return None
        
        # Pattern validation
        if rule.pattern and not rule.pattern.match(value):
            self.validation_errors.append(
                f"{path}: string does not match required pattern"
            )
            return None
        
        # Security check
        for regex in self._suspicious_regex:
            if regex.search(value):
                self.validation_errors.append(
                    f"{path}: string contains suspicious pattern"
                )
                return None
        
        return value.strip()
    
    def _validate_integer(self, value: int, rule: SchemaRule, path: str) -> int:
        """Validate integer value"""
        if rule.min_value is not None and value < rule.min_value:
            self.validation_errors.append(
                f"{path}: value {value} is less than minimum {rule.min_value}"
            )
            return None
        
        if rule.max_value is not None and value > rule.max_value:
            self.validation_errors.append(
                f"{path}: value {value} exceeds maximum {rule.max_value}"
            )
            return None
        
        return value
    
    def _validate_float(self, value: Union[int, float], rule: SchemaRule, path: str) -> float:
        """Validate float value"""
        value = float(value)
        
        if rule.min_value is not None and value < rule.min_value:
            self.validation_errors.append(
                f"{path}: value {value} is less than minimum {rule.min_value}"
            )
            return None
        
        if rule.max_value is not None and value > rule.max_value:
            self.validation_errors.append(
                f"{path}: value {value} exceeds maximum {rule.max_value}"
            )
            return None
        
        return value
    
    def _validate_list(self, value: list, rule: SchemaRule, path: str) -> list:
        """Validate list value"""
        if rule.min_length is not None and len(value) < rule.min_length:
            self.validation_errors.append(
                f"{path}: list length {len(value)} is less than minimum {rule.min_length}"
            )
            return None
        
        if rule.max_length is not None and len(value) > rule.max_length:
            self.validation_errors.append(
                f"{path}: list length {len(value)} exceeds maximum {rule.max_length}"
            )
            return None
        
        # Validate each item
        validated_list = []
        for i, item in enumerate(value):
            # Basic type checking for list items
            if isinstance(item, str):
                # Check for suspicious patterns
                for regex in self._suspicious_regex:
                    if regex.search(item):
                        self.validation_errors.append(
                            f"{path}[{i}]: contains suspicious pattern"
                        )
                        continue
                validated_list.append(item.strip())
            else:
                validated_list.append(item)
        
        return validated_list
    
    def _validate_dict(self, value: dict, rule: SchemaRule, path: str) -> dict:
        """Validate dictionary value"""
        # Recursive validation for nested configs
        validated_dict = {}
        
        for key, val in value.items():
            # Validate key
            if not isinstance(key, str):
                self.validation_errors.append(
                    f"{path}: non-string key found: {key}"
                )
                continue
            
            # Check for suspicious key patterns
            key_lower = key.lower()
            if any(pattern in key_lower for pattern in ['__', 'eval', 'exec', 'compile']):
                self.validation_errors.append(
                    f"{path}: suspicious key found: {key}"
                )
                continue
            
            validated_dict[key] = val
        
        return validated_dict
    
    def _validate_path(self, value: str, rule: SchemaRule, path: str) -> str:
        """Validate file path"""
        try:
            # Normalize path
            normalized = Path(value).resolve()
            
            # Check for path traversal
            if '..' in str(value):
                self.validation_errors.append(
                    f"{path}: path traversal detected"
                )
                return None
            
            # Check if path exists (warning only)
            if not normalized.exists():
                self.warnings.append(f"{path}: path does not exist: {value}")
            
            return str(normalized)
            
        except Exception as e:
            self.validation_errors.append(f"{path}: invalid path: {e}")
            return None
    
    def _validate_url(self, value: str, rule: SchemaRule, path: str) -> str:
        """Validate URL"""
        try:
            parsed = urllib.parse.urlparse(value)
            
            # Check scheme
            if parsed.scheme not in ['http', 'https', 'ftp', 'ftps']:
                self.validation_errors.append(
                    f"{path}: invalid URL scheme: {parsed.scheme}"
                )
                return None
            
            # Check for suspicious URLs
            if not parsed.netloc or parsed.netloc == 'localhost':
                self.warnings.append(f"{path}: URL points to localhost")
            
            return value
            
        except Exception as e:
            self.validation_errors.append(f"{path}: invalid URL: {e}")
            return None
    
    def _validate_email(self, value: str, rule: SchemaRule, path: str) -> str:
        """Validate email address"""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if not re.match(email_pattern, value):
            self.validation_errors.append(f"{path}: invalid email format")
            return None
        
        return value.lower()
    
    def _validate_ip(self, value: str, rule: SchemaRule, path: str) -> str:
        """Validate IP address"""
        try:
            # Try IPv4
            ipaddress.IPv4Address(value)
            return value
        except:
            try:
                # Try IPv6
                ipaddress.IPv6Address(value)
                return value
            except:
                self.validation_errors.append(f"{path}: invalid IP address")
                return None
    
    def _validate_regex(self, value: str, rule: SchemaRule, path: str) -> str:
        """Validate regex pattern"""
        try:
            re.compile(value)
            return value
        except re.error as e:
            self.validation_errors.append(f"{path}: invalid regex pattern: {e}")
            return None
    
    def _validate_enum(self, value: Any, rule: SchemaRule, path: str) -> Any:
        """Validate enum value"""
        if rule.allowed_values and value not in rule.allowed_values:
            self.validation_errors.append(
                f"{path}: value '{value}' not in allowed values: {rule.allowed_values}"
            )
            return None
        
        return value
    
    def _validate_datetime(self, value: Union[str, datetime], rule: SchemaRule, path: str) -> str:
        """Validate datetime value"""
        if isinstance(value, datetime):
            return value.isoformat()
        
        # Try common datetime formats
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y-%m-%d',
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(value, fmt)
                return dt.isoformat()
            except ValueError:
                continue
        
        self.validation_errors.append(f"{path}: invalid datetime format")
        return None
    
    def _security_scan(self, config: Dict[str, Any], path: str = ""):
        """Perform security scan on configuration"""
        if isinstance(config, dict):
            for key, value in config.items():
                current_path = f"{path}.{key}" if path else key
                
                # Check key
                if any(pattern in key.lower() for pattern in ['password', 'secret', 'key', 'token']):
                    if isinstance(value, str) and len(value) < 12:
                        self.warnings.append(
                            f"{current_path}: sensitive field has weak value"
                        )
                
                # Recursive scan
                self._security_scan(value, current_path)
                
        elif isinstance(config, list):
            for i, item in enumerate(config):
                self._security_scan(item, f"{path}[{i}]")
        
        elif isinstance(config, str):
            # Check for hardcoded secrets
            if re.match(r'^[A-Za-z0-9+/]{20,}={0,2}$', config):
                self.warnings.append(
                    f"{path}: possible hardcoded secret detected"
                )
    
    def generate_schema_documentation(self, schema_name: str) -> str:
        """Generate documentation for a schema"""
        if schema_name not in self.schemas:
            return f"Schema '{schema_name}' not found"
        
        schema = self.schemas[schema_name]
        doc = f"# Schema: {schema_name}\n\n"
        
        for field, rule in schema.items():
            doc += f"## {field}\n"
            doc += f"- Type: {rule.type.value}\n"
            doc += f"- Required: {rule.required}\n"
            
            if rule.default is not None:
                doc += f"- Default: {rule.default}\n"
            
            if rule.min_value is not None:
                doc += f"- Min Value: {rule.min_value}\n"
            
            if rule.max_value is not None:
                doc += f"- Max Value: {rule.max_value}\n"
            
            if rule.allowed_values:
                doc += f"- Allowed Values: {list(rule.allowed_values)}\n"
            
            if rule.description:
                doc += f"- Description: {rule.description}\n"
            
            doc += "\n"
        
        return doc